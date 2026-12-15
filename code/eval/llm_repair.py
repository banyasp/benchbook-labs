"""LLM YAML repair: a SECONDARY eval score only (Peter 2026-12-14 ~10:30 PM ET; M57). Reported scores never use it.

It fires only on a YAML step document that still fails after the parser's own repairs and the eval lint
(`ParsedReply.unparsed_chunks`), and only when no document of that kind parsed elsewhere in the reply (a repair never
replaces a step that parsed). GPT-6 Luna (code/datagen/llm.py) is asked to fix formatting only and return the
document; the repair is accepted only if

  1. the `\\w+` word sequence of the returned document equals the original chunk's (code fences around the reply are
     removed first; nothing else is), and
  2. the returned document loads as YAML with the same `kind`.

Rejected repairs are recorded with the reason. The accepted text replaces the chunk in the raw reply, and the standard
parse (eval lint) and scoring run on the result. Answers are cached on disk (sqlite under results/, never in git), keyed
by sha256(prompt version, model, chunk), so reruns are free.

Environment for Bedrock: BENCHBOOK_AWS_REGION=us-east-1 BENCHBOOK_AWS_ALLOW_INSTANCE_ROLE=1; provenance goes to
BENCHBOOK_PROVENANCE (default here: results/pairs-v1/eval-val/rescore-r122/llm-repair-provenance.jsonl).
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import sqlite3
import threading
import time
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
MODEL = "bedrock/us.openai.gpt-6-luna"
PROMPT_VERSION = "llm-yaml-repair.v2"   # v1 (one test call, 2026-12-15 03:14 UTC) returned the document unchanged
CACHE = ROOT / "results" / "pairs-v1" / "eval-val" / "rescore-r122" / "llm-repair-cache.sqlite"
PROVENANCE = ROOT / "results" / "pairs-v1" / "eval-val" / "rescore-r122" / "llm-repair-provenance.jsonl"
WORDS = re.compile(r"\w+")
KIND = re.compile(r"^kind:\s*['\"]?([A-Za-z_]+)['\"]?\s*$")
FENCE = re.compile(r"^\s*```[A-Za-z]*\s*$")

SYSTEM = """You repair YAML formatting. The user gives you one YAML document that a YAML parser rejects, and the
parser's error message. Change the FORMATTING ONLY, so that the document parses as YAML:
- indentation: a key or list item indented where YAML cannot accept it gets the indentation that makes it valid
  (for example a stray key under a list becomes a key of the enclosing mapping or a top-level key); keep it on its
  own line, in the same position;
- quoting: put string values that contain colons, quotes, '#' or other special characters in double quotes, and
  escape double quotes inside them as \\";
- a missing closing quote, bracket or brace: add it;
- remove wrappers such as code fences or stray markers that are not YAML.
Do NOT add, remove, change, reorder or translate any word, number or identifier, and do not move lines: every word
of the input must appear in your output, in the same order. Do not add keys, values or comments. Do not summarize.
Return only the repaired YAML document, with no explanation and no code fence."""


# Wrapped documents (base Granite's `- type: reasoning` / `content:` list shape, M54/M55): the step document is indented
# under a wrapper, so the parser never sees a `kind:` line at column 0 and nothing is "unparsed". Such a fragment goes to
# the model with its own prompt; wrapper lines must become YAML comments so the word check still holds.
WRAP_PROMPT_VERSION = "llm-yaml-repair-wrapped.v2"   # v1 (trial on 2 replies, 03:25 UTC): echoed a label, half-dedented
INDENTED_KIND = re.compile(r"^(\s+)kind:\s*['\"]?([A-Za-z_]+)['\"]?\s*$")
WRAP_SYSTEM = """You repair YAML formatting. The user gives you a fragment of a reply in which one YAML step document
(the one with the line `kind: <name>`) is nested inside another structure, for example a list item `- type: ...`
with the document under `content:`, so a parser cannot read it as its own document. Rewrite the fragment so that:
- the step document starts at column 0: `kind:` AND the document's other top-level keys (for example `frame`,
  `facts`, `options`, `considerations`, `case`, `matched`, `governs`, `weighing`, `choice`, `course`) all start at the
  very beginning of their lines; nested lists and values keep their structure, indented below their key;
- every line that is not part of the step document (wrapper lines such as `- type: reasoning` or `content:`,
  separators such as `---`, or other text) becomes a YAML comment line starting with `#`, kept in place;
- quoting, if a value needs it to parse: double quotes, inner double quotes escaped as \\".
Do NOT add, remove, change, reorder or translate any word, number or identifier: every word of the input must appear
in your output, in the same order. Do not add keys or values. Do not summarize.
Return only the rewritten fragment, with no explanation and no code fence."""


def wrapped_units(text: str, steps) -> list[tuple[str, str]]:
    """(kind, fragment) for every step document indented under a wrapper: from the wrapper's column-0 line (if any)
    to the line before the next column-0 line or the next indented `kind:` line."""
    lines = text.splitlines()
    out = []
    for i, ln in enumerate(lines):
        m = INDENTED_KIND.match(ln)
        if not m or m.group(2) not in steps:
            continue
        w = i
        for j in range(i - 1, -1, -1):
            if INDENTED_KIND.match(lines[j]) or KIND.match(lines[j]):
                break
            if lines[j].strip() and not lines[j][:1].isspace():
                w = j
                break
        e = len(lines)
        for j in range(i + 1, len(lines)):
            if INDENTED_KIND.match(lines[j]) or (lines[j].strip() and not lines[j][:1].isspace()):
                e = j
                break
        out.append((m.group(2), "\n".join(lines[w:e]).rstrip()))
    return out


def words(text: str) -> list[str]:
    return WORDS.findall(text)


def strip_fences(text: str) -> str:
    lines = (text or "").strip("\n").splitlines()
    while lines and FENCE.match(lines[0]):
        lines = lines[1:]
    while lines and FENCE.match(lines[-1]):
        lines = lines[:-1]
    return "\n".join(lines)


def check(original: str, fixed: str, kind: str | None = None) -> tuple[bool, str]:
    """The acceptance rule. -> (accepted, reason). The repaired text must keep the original's \\w+ word sequence and
    load as exactly one YAML document with the same kind (comment lines are allowed)."""
    if words(fixed) != words(original):
        a, b = words(original), words(fixed)
        i = next((k for k in range(min(len(a), len(b))) if a[k] != b[k]), min(len(a), len(b)))
        return False, f"words differ at word {i} ({len(a)} vs {len(b)} words)"
    try:
        docs = [d for d in yaml.safe_load_all(fixed) if d is not None]
    except yaml.YAMLError as e:
        return False, f"does not load: {str(e).splitlines()[0][:120]}"
    if kind is None:
        m = KIND.match(original.splitlines()[0]) if original.strip() else None
        kind = m.group(1) if m else None
    if len(docs) != 1 or not isinstance(docs[0], dict) or (kind and str(docs[0].get("kind")) != kind):
        return False, "does not load as one document of the same kind"
    if not any(KIND.match(ln) for ln in fixed.splitlines()):
        return False, "no `kind:` line at column 0"
    return True, "ok"


class Repairer:
    """Thread-safe; one sqlite cache; spend summed from llm.complete's provenance records."""

    def __init__(self, cache: Path = CACHE, model: str = MODEL, provenance: Path = PROVENANCE):
        self.model = model
        cache.parent.mkdir(parents=True, exist_ok=True)
        self._db = sqlite3.connect(str(cache), check_same_thread=False, timeout=60)
        self._db.execute("CREATE TABLE IF NOT EXISTS repair (key TEXT PRIMARY KEY, model TEXT, prompt_version TEXT, "
                         "chunk TEXT, reply TEXT, created REAL)")
        self._db.commit()
        self._lock = threading.Lock()
        self.provenance = provenance
        self.stats = {"cached": 0, "called": 0, "errors": 0}

    def _key(self, chunk: str, version: str = PROMPT_VERSION) -> str:
        return hashlib.sha256(json.dumps([version, self.model, chunk]).encode()).hexdigest()

    def ask(self, chunk: str, wrapped: bool = False) -> str | None:
        version = WRAP_PROMPT_VERSION if wrapped else PROMPT_VERSION
        k = self._key(chunk, version)
        with self._lock:
            row = self._db.execute("SELECT reply FROM repair WHERE key=?", (k,)).fetchone()
        if row:
            self.stats["cached"] += 1
            return row[0]
        os.environ.setdefault("BENCHBOOK_AWS_REGION", "us-east-1")
        os.environ.setdefault("BENCHBOOK_AWS_ALLOW_INSTANCE_ROLE", "1")
        from datagen.llm import complete
        try:
            try:
                yaml.safe_load(chunk)
                err = "(none reported)"
            except yaml.YAMLError as e:
                err = " ".join(str(e).split())[:400]
            user = chunk if wrapped else f"Parser error: {err}\n\nDocument:\n{chunk}"
            text = complete(self.model, [{"role": "system", "content": WRAP_SYSTEM if wrapped else SYSTEM},
                                         {"role": "user", "content": user}],
                            temperature=0, max_tokens=8000, stage="eval-llm-yaml-repair", provenance=str(self.provenance),
                            refusal_check=False)
        except Exception as e:                                   # noqa: BLE001 - recorded, never breaks scoring
            self.stats["errors"] += 1
            return f"__ERROR__ {type(e).__name__}: {str(e)[:200]}"
        self.stats["called"] += 1
        with self._lock:
            self._db.execute("INSERT OR REPLACE INTO repair VALUES (?,?,?,?,?,?)",
                             (k, self.model, version, chunk, text, time.time()))
            self._db.commit()
        return text

    def repair_reply(self, raw: str, parsed) -> tuple[str | None, dict | None]:
        """-> (repaired raw text or None when nothing was accepted, record or None when it did not fire)."""
        todo = []
        for where, chunk in parsed.unparsed_chunks:
            chunk = chunk.rstrip()                 # trailing blank lines are separators, not part of the document
            m = KIND.match(chunk.splitlines()[0]) if chunk.strip() else None
            kind = m.group(1) if m else None
            if kind is None or kind in parsed.steps:
                continue                       # unknown kind, or that step parsed elsewhere: never replaced
            todo.append((where, kind, chunk, False))
        from bench.schema.reply import STEPS
        from bench.schema.reply import split_think
        for part in split_think(raw, None):
            for kind, frag in wrapped_units(part or "", set(STEPS)):
                if kind not in parsed.steps and frag.strip():
                    todo.append(("wrapped", kind, frag, True))
        if not todo:
            return None, None
        rec = {"fired": len(todo), "accepted": [], "rejected": [], "model": self.model,
               "prompt": sorted({WRAP_PROMPT_VERSION if w else PROMPT_VERSION for *_, w in todo})}
        new = raw
        for where, kind, chunk, wrapped in todo:
            reply = self.ask(chunk, wrapped)
            if reply is None or reply.startswith("__ERROR__"):
                rec["rejected"].append({"kind": kind, "where": where, "why": (reply or "no reply")[:200]})
                continue
            fixed = strip_fences(reply)
            ok, why = check(chunk, fixed, kind)
            if not ok:
                rec["rejected"].append({"kind": kind, "where": where, "why": why})
                continue
            if chunk not in new:
                rec["rejected"].append({"kind": kind, "where": where, "why": "chunk not found in the raw reply"})
                continue
            new = new.replace(chunk, fixed, 1)
            rec["accepted"].append(kind)
        rec["status"] = "accepted" if rec["accepted"] else "rejected"
        return (new if rec["accepted"] else None), rec


def spend(provenance: Path = PROVENANCE, since: str | None = None) -> dict:
    n, usd = 0, 0.0
    if provenance.exists():
        for line in provenance.open():
            r = json.loads(line)
            if since and r.get("ts", "") < since:
                continue
            n += 1
            usd += float(r.get("cost_usd") or 0.0)
    return {"calls": n, "usd": round(usd, 4)}
