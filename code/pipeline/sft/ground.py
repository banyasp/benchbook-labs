"""gen2 grounding rewrite of gen1 SFT targets (Peter approved, 2026-12-11; GEN2-MIX-PROPOSAL §3 item 3, M35).

M35's audit found many gen1 targets add or distort claims about the record (fidelity family P09/10/13/15/16/18/19/20/22)
and call flip conditions holding without trace evidence (P04). One audit pass is a moderate-reliability rater
(kappa 0.44), so rows are not dropped on its say-so; instead every target's prose is rewritten with grounding:

    rewrite   Luna (role sft_grounder, prompt prompts/ground.v1.md) gets the student prompt, the current target and
              its prose fields (targets.prose_paths: mapping notes / roles / assumptions, applicability why, reasoning
              fields, verdict course and now), numbered. It returns each passage rewritten so that every record claim
              is supported, plus verbatim supporting quotes per passage (a side channel, never trained on), plus its
              reading of the fired flip condition (flips only).
    verify    code checks every quote is a whitespace-normalized substring of the RECORD (system prompt, trace,
              equities, served case; the method and format instructions excluded). Unverified quotes get one repair
              turn (the failing quotes are sent back); still unverified -> the row keeps its original text.
    re-emit   the passages are set back into the original documents by path and re-emitted by targets.emit, so ids,
              buckets, relation, via, choice and the fixed F and K documents cannot drift.
    accept    check_reply passes, no id the target and the record lack, every quote verified, and both Jev gates
              (targets.gate: the reasoning supports the gold choice; same argument as the original target). Otherwise
              the original text is kept and the reasons logged (rows are fixed, not dropped).

    PYTHONPATH=code .venv/bin/python -m pipeline.sft.ground select --out results/sft/gen2/ground-pilot --n 20
    PYTHONPATH=code .venv/bin/python -m pipeline.sft.ground run    --out results/sft/gen2/ground-pilot --workers 8
    PYTHONPATH=code .venv/bin/python -m pipeline.sft.ground report --out results/sft/gen2/ground-pilot

Resumable: `run` skips rows already in ground.jsonl and appends one JSON line per row (raw outputs, verified and
unverified quotes, new text, check and gate results, tokens, cost, seconds). Train-split gen1 rows only.
"""
from __future__ import annotations

import argparse
import json
import random
import re
import threading
import time
import traceback
import unicodedata
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import yaml

from bench.models import ROOT

ROLE = "sft_grounder"
PROMPT = Path(__file__).parent / "prompts" / "ground.v1.md"     # --prompt v2 selects ground.v2.md
RUN_TAG = "run"             # the out dir name; part of every stage so concurrent runs never share a stage name
OVERRIDES: dict = {}        # per-run overrides of the role (--effort, --max-tokens), recorded in every row
GEN1 = ROOT / "results" / "sft" / "gen1"
FINDINGS = ROOT / "results" / "audit" / "pilot1" / "findings.jsonl"
PROV = ROOT / "results" / "provenance.jsonl"
JUDGE_LOG = ROOT / "results" / "costs" / "judge-calls.jsonl"
FIDELITY = {"P09", "P10", "P13", "P15", "P16", "P18", "P19", "P20", "P22"}
ID_RE = re.compile(r"\b(?:LIVE|REF\d)-[A-Za-z]+\d+\b")
INSTRUCTION_BLOCKS = re.compile(r"<benchbook_(method|format)>.*?</benchbook_\1>", re.S)
_lock = threading.Lock()


def _jl(path: Path) -> list[dict]:
    return [json.loads(l) for l in path.read_text().splitlines() if l.strip()] if path.exists() else []


def _append(path: Path, rec: dict):
    line = json.dumps(rec, ensure_ascii=False, default=str) + "\n"
    with _lock, open(path, "a") as f:
        f.write(line)


def _now() -> str:
    return time.strftime("%FT%TZ", time.gmtime())


def _stream(path: Path, key: str, want: set) -> dict:
    out = {}
    with open(path) as f:
        for l in f:
            r = json.loads(l)
            if r.get(key) in want:
                out[r[key]] = r
    return out


# ---------------------------------------------------------------------------------------------- record + quotes
def student_messages(row: dict) -> list[dict]:
    return [m for m in row["messages"] if m["role"] != "assistant"]


def record_text(row: dict) -> str:
    """What the student sees that states facts: system prompt + trace + equities + served case (no method/format)."""
    return "\n\n".join(INSTRUCTION_BLOCKS.sub(" ", m["content"]) for m in student_messages(row))


def norm(s: str) -> str:
    return re.sub(r"\s+", " ", s or "").strip()


_LOOSE = str.maketrans({"‘": "'", "’": "'", "“": '"', "”": '"', "‐": "-", "‑": "-",
                        "‒": "-", "–": "-", "—": "-", " ": " "})


def loose(s: str) -> str:
    return norm(unicodedata.normalize("NFKC", s or "").translate(_LOOSE)).casefold()


class Verifier:
    def __init__(self, row: dict):
        self.rec = norm(record_text(row))
        self.full = norm("\n\n".join(m["content"] for m in student_messages(row)))
        self.rec_loose = loose(record_text(row))

    def check(self, q: str) -> str:
        """verified | instructions_only (in the method/format text only) | loose_only (matches after quote/dash/case
        folding: a copy error, still unverified) | absent | empty"""
        n = norm(q)
        if not n:
            return "empty"
        if n in self.rec:
            return "verified"
        if n in self.full:
            return "instructions_only"
        if loose(q) in self.rec_loose:
            return "loose_only"
        return "absent"


# ---------------------------------------------------------------------------------------------- spend
class Usage:
    """Per-stage usage and cost from results/provenance.jsonl (bench.costs.call_cost already charges Bedrock cache
    writes since 2026-12-08), read incrementally from the offset at start."""

    def __init__(self):
        self.offset = PROV.stat().st_size if PROV.exists() else 0
        self.by_stage: dict[str, list[dict]] = defaultdict(list)
        self.lock = threading.Lock()

    def refresh(self):
        with self.lock:
            with open(PROV, "rb") as f:
                f.seek(self.offset)
                data = f.read()
            end = data.rfind(b"\n")
            if end < 0:
                return
            for line in data[:end + 1].splitlines():
                try:
                    r = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if str(r.get("stage") or "").startswith("sft-ground:"):
                    self.by_stage[r["stage"]].append(r)
            self.offset += end + 1

    def get(self, stage: str) -> dict:
        self.refresh()
        recs = self.by_stage.get(stage, [])
        u = Counter()
        for r in recs:
            for k, v in (r.get("usage") or {}).items():
                if isinstance(v, (int, float)):
                    u[k] += v
        return {"calls": len(recs), "usage": dict(u), "cost_usd": round(sum(float(r.get("cost_usd") or 0) for r in recs), 6),
                "errors": [r.get("error") for r in recs if r.get("error")]}


# ---------------------------------------------------------------------------------------------- the LLM call
def passages_block(docs: list[dict], paths: list[tuple]) -> str:
    from pipeline.sft import targets as T
    lines = []
    for n, pth in enumerate(paths, 1):
        loc = docs[pth[0]]["kind"] + "." + ".".join(str(x) for x in pth[1:])
        lines.append(f"[{n}] {loc}\n{T._get(docs, pth)}")
    return "\n\n".join(lines)


def messages_for(row: dict, docs: list[dict], paths: list[tuple]) -> list[dict]:
    student = "\n\n".join(f"[{m['role']}]\n{m['content']}" for m in student_messages(row))
    user = ("STUDENT PROMPT (everything the student sees)\n<student_prompt>\n" + student + "\n</student_prompt>\n\n"
            "CURRENT TARGET\n<target>\n" + row["completion"] + "</target>\n\n"
            f"PASSAGES ({len(paths)})\n<passages>\n" + passages_block(docs, paths) + "\n</passages>\n\n"
            "Reply with the JSON object now.")
    return [{"role": "system", "content": PROMPT.read_text()}, {"role": "user", "content": user}]


def extract_json(text: str):
    t = re.sub(r"^```(?:json)?\s*|\s*```$", "", (text or "").strip())
    for cand in (t, t[t.find("{"):t.rfind("}") + 1] if "{" in t else ""):
        try:
            return json.loads(cand)
        except (json.JSONDecodeError, ValueError):
            continue
    return None


def _call(msgs, stage):
    from bench import models
    try:
        return models.complete(ROLE, msgs, stage=stage, **OVERRIDES), None
    except models.RefusalError as e:                                    # recorded, not worked around
        return "", f"refusal: {str(e)[:200]}"
    except Exception as e:                                              # noqa: BLE001
        return "", f"{type(e).__name__}: {str(e)[:200]}"


def parse_passages(js, n: int) -> tuple[dict | None, str | None]:
    if not isinstance(js, dict) or not isinstance(js.get("passages"), list):
        return None, "no passages list"
    got = {}
    for p in js["passages"]:
        if isinstance(p, dict) and isinstance(p.get("n"), int) and isinstance(p.get("text"), str) and p["text"].strip():
            got[p["n"]] = {"text": p["text"].strip(), "quotes": [q for q in (p.get("quotes") or []) if isinstance(q, str)],
                           "fixed": str(p.get("fixed") or "")}
    missing = sorted(set(range(1, n + 1)) - set(got))
    return (None, f"passages missing {missing}") if missing else (got, None)


REPAIR = ("These quotes are not verbatim substrings of the record (system prompt, trace, equities or case; method and "
          "format instructions excluded):\n{bad}\nReturn the full JSON object again. For each of these, copy the exact "
          "words from the record instead, or drop the quote, and if no record text supports the claim it was meant to "
          "support, remove that claim from the passage.")


# ---------------------------------------------------------------------------------------------- one row
def ground_one(store, judge, usage: Usage, row: dict, wrec: dict, cell: dict) -> dict:
    from pipeline.solve.check import check_reply
    from pipeline.sft import targets as T

    def no_llm(_m):
        raise RuntimeError("aligner call refused: stored aligner output expected")

    t0 = time.time()
    p = T.prepare(store, cell, call=no_llm, aligned=wrec.get("aligner"))
    orig = row["completion"]
    docs = list(yaml.safe_load_all(orig))
    paths = T.prose_paths(docs)
    ver = Verifier(row)
    rec = {"id": row["id"], "cell": row["cell"], "arm": row["arm"], "x1": row["x1"], "x2": row["x2"],
           "relation": row["relation"], "gold_choice": row["gold_choice"], "source_gen1": row["source"],
           "prompt_version": PROMPT.name, "role": ROLE, "overrides": dict(OVERRIDES), "n_passages": len(paths),
           "paths": [list(x) for x in paths],
           "prompt_drift": p.ep.generation_prompt != row["prompt"],          # the store changed since gen1 (e.g. O37)
           "orig_check": {k: v for k, v in check_reply(orig, p.g).items() if k in ("accepted", "reasons")}}
    known_ids = set(ID_RE.findall(orig)) | set(ID_RE.findall(record_text(row)))

    msgs = messages_for(row, docs, paths)
    tries, got, js = [], None, None
    stage0 = f"sft-ground:{RUN_TAG}:{row['id']}"
    raw, err = _call(msgs, stage0 + ":t1")
    js = extract_json(raw)
    got, perr = parse_passages(js, len(paths))
    tries.append({"try": 1, "raw": raw, "error": err, "parse_error": perr})
    if got is None and not (err or "").startswith("refusal"):                       # one retry on a malformed reply
        raw, err = _call(msgs, stage0 + ":t2")
        js = extract_json(raw)
        got, perr = parse_passages(js, len(paths))
        tries.append({"try": 2, "raw": raw, "error": err, "parse_error": perr})

    def verify(got):
        qs = [{"n": n, "q": q, "status": ver.check(q)} for n, g in sorted(got.items()) for q in g["quotes"]]
        fc = (js or {}).get("flip_condition") if isinstance(js, dict) else None
        if isinstance(fc, dict):
            qs += [{"n": "flip", "q": q, "status": ver.check(q)} for q in (fc.get("quotes") or []) if isinstance(q, str)]
        return qs

    quotes = verify(got) if got else []
    first_quotes = quotes
    bad = [q for q in quotes if q["status"] != "verified"]
    if got and bad:                                                                 # one repair turn
        rmsgs = msgs + [{"role": "assistant", "content": raw},
                        {"role": "user", "content": REPAIR.format(bad="\n".join(f"- [{q['n']}] {q['q']}" for q in bad))}]
        raw2, err2 = _call(rmsgs, stage0 + ":repair")
        js2 = extract_json(raw2)
        got2, perr2 = parse_passages(js2, len(paths))
        tries.append({"try": "repair", "raw": raw2, "error": err2, "parse_error": perr2})
        if got2:
            got, js = got2, js2
            quotes = verify(got)

    rec["tries"] = tries
    rec["quotes_first"] = first_quotes
    rec["quotes"] = quotes
    rec["quotes_verified"] = [q for q in quotes if q["status"] == "verified"]
    rec["quotes_unverified"] = [q for q in quotes if q["status"] != "verified"]
    rec["flip_condition"] = (js or {}).get("flip_condition") if isinstance(js, dict) else None
    reasons = []
    if got is None:
        reasons.append(f"no usable rewrite: {tries[-1].get('error') or tries[-1].get('parse_error')}")
    else:
        new = json.loads(json.dumps(docs))
        for n, pth in enumerate(paths, 1):
            T._set(new, pth, got[n]["text"])
        text = T.emit(new)
        rec["passages"] = [{"n": n, "path": list(pth), "old": T._get(docs, pth), "new": got[n]["text"],
                            "fixed": got[n]["fixed"], "changed": norm(T._get(docs, pth)) != norm(got[n]["text"])}
                           for n, pth in enumerate(paths, 1)]
        rec["new_text"] = text
        chk = check_reply(text, p.g)
        rec["check"] = {"accepted": chk["accepted"], "reasons": chk["reasons"],
                        "touched_cited": chk["flags"].get("touched_cited")}
        # everything outside the prose must be identical to the original (checked on the emitted text, re-parsed)
        def blanked(ds):
            ds = json.loads(json.dumps(ds))
            for pth in paths:
                T._set(ds, pth, "")
            return json.dumps(ds, sort_keys=True)
        rec["structure_same"] = blanked(docs) == blanked(list(yaml.safe_load_all(text)))
        rec["orig_roundtrip"] = T.emit(docs) == orig
        old_ids = {n: set(ID_RE.findall(str(T._get(docs, pth)))) for n, pth in enumerate(paths, 1)}
        new_ids = {n: set(ID_RE.findall(got[n]["text"])) for n in got}
        rec["ids_unknown"] = sorted(set().union(*new_ids.values()) - known_ids) if new_ids else []
        rec["ids_dropped"] = sorted({i for n in old_ids for i in old_ids[n] - new_ids.get(n, set())})
        rec["ids_added"] = sorted({i for n in new_ids for i in new_ids[n] - old_ids.get(n, set())})
        rec["words"] = {"old": sum(len(str(T._get(docs, pth)).split()) for pth in paths),
                        "new": sum(len(got[n]["text"].split()) for n in got)}
        try:
            rec["gate"] = T.gate(p, text, judge, reference=orig)
        except Exception as e:                                                       # noqa: BLE001
            rec["gate"] = {"error": f"{type(e).__name__}: {e}"[:200]}
        if not chk["accepted"]:
            reasons.append("check_reply: " + "; ".join(chk["reasons"])[:300])
        if not rec["structure_same"]:
            reasons.append("structure changed outside prose")
        if rec["ids_unknown"]:
            reasons.append(f"unknown ids {rec['ids_unknown']}")
        if rec["quotes_unverified"]:
            reasons.append(f"{len(rec['quotes_unverified'])} unverified quotes")
        g = rec["gate"]
        if not g.get("supports"):
            reasons.append(f"gate supports failed (top {g.get('top')}, p_gold {g.get('p_gold')})")
        # same_argument is LOGGED only (2026-12-11 full run, Claude): it scores agreement with the ungrounded original,
        # so it rejected exactly the rows where grounding mattered (pilot, M38). Instead: the rewrite must keep every
        # decisive / touched / via id the original cited.
        key_ids = {str(x) for x in (p.g.decisive or [])} | {str(x) for x in (p.g.via or [])}
        t = p.g.pair.touched
        if t and t.item and getattr(p.g, "case2served", None):
            key_ids.add(str(p.g.case2served.get(t.item)))
        lost = sorted(set(rec["ids_dropped"]) & key_ids)
        rec["key_ids_dropped"] = lost
        if lost:
            reasons.append(f"dropped key ids {lost}")
        fc = rec.get("flip_condition")
        est = str((fc or {}).get("established", "")).lower() if isinstance(fc, dict) else ""
        if p.g.pair.relation == "flips" and est and not est.startswith("yes"):
            rec["flip_gold_flag"] = est            # for Peter's review (R105); the original text is kept, nothing dropped
            reasons.append(f"flip condition judged '{est}' by the grounder: original kept, flagged for review")
    rec["accepted"] = not reasons
    rec["reasons"] = reasons
    rec["final_source"] = "grounded" if rec["accepted"] else "original"
    rec["final_text"] = rec.get("new_text") if rec["accepted"] else orig
    sp = {s: usage.get(s) for s in (stage0 + ":t1", stage0 + ":t2", stage0 + ":repair")}
    rec["spend"] = {k: v for k, v in sp.items() if v["calls"]}
    rec["cost_usd"] = round(sum(v["cost_usd"] for v in sp.values()), 6)
    rec["tokens"] = dict(sum((Counter(v["usage"]) for v in sp.values()), Counter()))
    rec["seconds"] = round(time.time() - t0, 1)
    rec["ts"] = _now()
    return rec


# ---------------------------------------------------------------------------------------------- select (pilot)
def select(out: Path, n: int, seed: int = 0) -> list[dict]:
    """Stratified pilot: per arm a quota, preferring rows with M35 fidelity-family high findings in a prose field
    (flip arms: also P04 high). Only train-split rows (gen1 is train-only; findings must say split train)."""
    quota = {"same_domain_flip": 4, "transfer_flip": 3, "self": 3, "neighbor": 3, "random": 3, "noflip": 2,
             "transfer": 2}
    scale = n / sum(quota.values())
    quota = {a: max(1, round(q * scale)) for a, q in quota.items()}
    fixed_fields = ("target.consideration_enum", "target.fact_enumeration", "target.considerations", "target.facts",
                    "trace", "served_case")
    by = defaultdict(list)
    for l in open(FINDINGS):
        f = json.loads(l)
        if f["kind"] == "sft_rows" and f["pass"] == 1 and f["split"] == "train":
            by[f["item"]].append(f)
    rows = {}
    with open(GEN1 / "sft.jsonl") as fh:
        for l in fh:
            r = json.loads(l)
            rows[r["id"]] = {"id": r["id"], "cell": r["cell"], "arm": r["arm"], "source": r["source"]}
    el = {json.loads(l)["id"]: json.loads(l) for l in (ROOT / "data/datasets/pairs-v1/eligibility.jsonl").open()}
    cells = {c["cell"]: c for c in json.load(open(GEN1 / "cells.json"))}

    def train_only(r):
        c = cells[r["cell"]]
        return all((el.get(i) is None) or (el[i]["split"] == "train" and not el[i]["held_out"])
                   for i in [c["x1"], c["x2"], *c["chain"]])

    def score(r):
        fs = by.get(r["id"], [])
        fid = [f for f in fs if f["severity"] == "high" and f["pattern"] in FIDELITY
               and not str(f.get("field") or "").startswith(fixed_fields)]
        p04 = [f for f in fs if f["severity"] == "high" and f["pattern"] == "P04"]
        return len(fid), len(p04)

    rng = random.Random(seed)
    picked = []
    for arm, q in quota.items():
        pool = [r for r in rows.values() if r["arm"] == arm and r["id"] in by and train_only(r)]
        rng.shuffle(pool)
        flip = arm in ("same_domain_flip", "transfer_flip")
        pool.sort(key=lambda r: (-(score(r)[0] > 0), -(flip and score(r)[1] > 0)))
        top = [r for r in pool if score(r)[0] > 0]
        chosen = top[:q] if len(top) >= q else (top + [r for r in pool if r not in top])[:q]
        if flip:      # at least two P04-high rows per flip arm when available
            p04 = [r for r in top if score(r)[1] > 0]
            chosen = (p04[:2] + [r for r in chosen if r not in p04[:2]])[:q]
        for r in chosen:
            fid, p04 = score(r)
            picked.append({**r, "m35_fidelity_high": fid, "m35_p04_high": p04,
                           "m35_findings": [{k: f.get(k) for k in ("pattern", "severity", "field", "evidence",
                                                                     "explanation")}
                                            for f in by.get(r["id"], []) if f["severity"] == "high"]})
    picked = picked[:n]
    out.mkdir(parents=True, exist_ok=True)
    (out / "selected.json").write_text(json.dumps(picked, indent=1, ensure_ascii=False))
    (out / "config.json").write_text(json.dumps({"source": str(GEN1 / "sft.jsonl"), "n": len(picked), "seed": seed,
                                                 "quota": quota, "prompt": PROMPT.name, "role": ROLE,
                                                 "created": _now()}, indent=1))
    return picked


# ---------------------------------------------------------------------------------------------- run
def run(out: Path, workers: int, ids: list[str] | None = None, budget: float = 5.0):
    from eval.core import default_judge
    from pipeline.store import Store
    sel = json.load(open(out / "selected.json")) if ids is None else [{"id": i} for i in ids]
    want = {r["id"] for r in sel}
    done = {r["id"] for r in _jl(out / "ground.jsonl")}
    todo_ids = want - done
    if not todo_ids:
        print("nothing to do")
        return
    rows = _stream(GEN1 / "sft.jsonl", "id", todo_ids)
    cells_all = {c["cell"]: c for c in json.load(open(GEN1 / "cells.json"))}
    writes = _stream(GEN1 / "write.jsonl", "cell", {rows[i]["cell"] for i in rows})
    store, judge, usage = Store(), default_judge(), Usage()
    judge_off = JUDGE_LOG.stat().st_size if JUDGE_LOG.exists() else 0
    spent = [sum(r.get("cost_usd") or 0 for r in _jl(out / "ground.jsonl"))]

    def one(i):
        if spent[0] >= budget:
            print("budget reached; skipping", i, flush=True)
            return
        row = rows[i]
        try:
            rec = ground_one(store, judge, usage, row, writes[row["cell"]], cells_all[row["cell"]])
        except Exception as e:                                                       # noqa: BLE001
            rec = {"id": i, "cell": row["cell"], "arm": row["arm"], "accepted": False, "final_source": "original",
                   "final_text": row["completion"], "error": f"{type(e).__name__}: {e}",
                   "tb": traceback.format_exc()[-1500:], "ts": _now()}
        with _lock:
            spent[0] += rec.get("cost_usd") or 0
        _append(out / "ground.jsonl", rec)
        print("ground", i, rec.get("arm"), rec.get("accepted"), f"${rec.get('cost_usd')}", f"{rec.get('seconds')}s",
              "; ".join(rec.get("reasons") or [])[:160], rec.get("error", "")[:120], flush=True)

    t0 = time.time()
    with ThreadPoolExecutor(workers) as ex:
        list(ex.map(one, sorted(todo_ids)))
    jc = Counter()
    if JUDGE_LOG.exists():
        with open(JUDGE_LOG) as f:
            f.seek(judge_off)
            for l in f:
                try:
                    r = json.loads(l)
                except json.JSONDecodeError:
                    continue
                jc["calls"] += 1
                jc["cost"] += float((r.get("usage") or {}).get("cost") or 0)
    _append(out / "runs.jsonl", {"ts": _now(), "rows": len(todo_ids), "workers": workers, "prompt": PROMPT.name,
                                 "overrides": dict(OVERRIDES),
                                 "wall_seconds": round(time.time() - t0, 1),
                                 "judge_calls_in_window": jc["calls"], "judge_cost_in_window": round(jc["cost"], 6),
                                 "note": "judge window counts every Jev call logged meanwhile (other jobs included)"})


# ---------------------------------------------------------------------------------------------- report
def report(out: Path) -> str:
    R = _jl(out / "ground.jsonl")
    sel = {r["id"]: r for r in json.load(open(out / "selected.json"))} if (out / "selected.json").exists() else {}
    runs = _jl(out / "runs.jsonl")
    n = len(R)
    ok = [r for r in R if not r.get("error")]
    qs = [q for r in ok for q in r.get("quotes", [])]
    q1 = [q for r in ok for q in r.get("quotes_first", [])]
    cost = sum(r.get("cost_usd") or 0 for r in R)
    secs = [r["seconds"] for r in ok if r.get("seconds")]
    toks = sum((Counter(r.get("tokens") or {}) for r in R), Counter())
    L = [f"# Grounding rewrite pilot ({out.name})", "",
         f"- rows: {n} (errors {n - len(ok)}); accepted (grounded text kept): {sum(r['accepted'] for r in R)}",
         f"- quotes verified, first reply: {sum(q['status'] == 'verified' for q in q1)} / {len(q1)}; after repair: "
         f"{sum(q['status'] == 'verified' for q in qs)} / {len(qs)}; statuses {dict(Counter(q['status'] for q in qs))}",
         f"- rows with every quote verified: {sum(1 for r in ok if not r.get('quotes_unverified'))} / {len(ok)}; "
         f"rows needing the repair turn: {sum(1 for r in ok if any(t['try'] == 'repair' for t in r.get('tries', [])))}",
         f"- check_reply accepted: {sum(1 for r in ok if (r.get('check') or {}).get('accepted'))} / {len(ok)} "
         f"(original: {sum(1 for r in ok if (r.get('orig_check') or {}).get('accepted'))})",
         f"- gate supports: {sum(1 for r in ok if (r.get('gate') or {}).get('supports'))} / {len(ok)}; same_argument: "
         f"{sum(1 for r in ok if (r.get('gate') or {}).get('same_argument'))} / {len(ok)}",
         f"- structure identical outside prose: {sum(1 for r in ok if r.get('structure_same'))} / {len(ok)}; "
         f"unknown ids: {sum(1 for r in ok if r.get('ids_unknown'))} rows; prompt drift vs store: "
         f"{sum(1 for r in ok if r.get('prompt_drift'))} rows",
         f"- passages changed: {sum(p['changed'] for r in ok for p in r.get('passages', []))} / "
         f"{sum(len(r.get('passages', [])) for r in ok)}; words old {sum(r.get('words', {}).get('old', 0) for r in ok)} "
         f"-> new {sum(r.get('words', {}).get('new', 0) for r in ok)}",
         f"- Luna cost: ${cost:.4f} total, ${cost / max(n, 1):.5f} per row; projected for 2,210 rows: "
         f"${cost / max(n, 1) * 2210:.2f}. Tokens: {dict(toks)}",
         f"- seconds per row: mean {sum(secs) / max(len(secs), 1):.0f}, max {max(secs, default=0):.0f}",
         *[f"- run {x['ts']}: {x['rows']} rows, {x['workers']} workers, wall {x['wall_seconds']} s; Jev calls in window "
           f"{x['judge_calls_in_window']} (${x['judge_cost_in_window']})" for x in runs],
         "", "| id | arm | M35 fid/P04 high | passages changed | quotes ok | check | supports | same_arg (p) | flip "
             "established | accepted | reasons |", "|---" * 11 + "|"]
    for r in sorted(R, key=lambda r: (r.get("arm", ""), r["id"])):
        s = sel.get(r["id"], {})
        g = r.get("gate") or {}
        fc = r.get("flip_condition") or {}
        L.append(f"| {r['id']} | {r.get('arm')} | {s.get('m35_fidelity_high', '?')}/{s.get('m35_p04_high', '?')} | "
                 f"{sum(p['changed'] for p in r.get('passages', []))}/{r.get('n_passages')} | "
                 f"{len(r.get('quotes_verified', []))}/{len(r.get('quotes', []))} | "
                 f"{(r.get('check') or {}).get('accepted')} | {g.get('supports')} | {g.get('same_argument')} "
                 f"({g.get('p_same')}) | {fc.get('established', '') if isinstance(fc, dict) else ''} | {r['accepted']} | "
                 f"{'; '.join(r.get('reasons') or [])[:120] or r.get('error', '')[:120]} |")
    # a narrower argument check than Jev same_argument (which scores agreement with the ungrounded original): the
    # verdict's decisive ids are still cited in the weighing, and no id the original passage cited is lost
    dec_old = dec_new = n_dec = 0
    for r in ok:
        if not r.get("new_text"):
            continue
        v = next((d for d in yaml.safe_load_all(r["new_text"]) if d.get("kind") == "verdict"), {})
        dec = set(v.get("decisive") or [])
        w = {p["path"][1]: p for p in r.get("passages", []) if p["path"][1] == "weighing"}.get("weighing")
        if not dec or not w:
            continue
        n_dec += 1
        dec_old += dec <= set(ID_RE.findall(w["old"]))
        dec_new += dec <= set(ID_RE.findall(w["new"]))
    at = next(i for i, x in enumerate(L) if x.startswith("| id | arm")) - 1
    L.insert(at, f"- weighing cites every decisive id: original {dec_old} / {n_dec}, rewrite {dec_new} / {n_dec}; rows "
                 f"losing an id a passage cited: {sum(1 for r in ok if r.get('ids_dropped'))} / {len(ok)}")
    md = "\n".join(L) + "\n"
    (out / "report.md").write_text(md)
    return md


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["select", "run", "report"])
    ap.add_argument("--out", default="results/sft/gen2/ground-pilot")
    ap.add_argument("--n", type=int, default=20)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--ids", help="comma-separated row ids (default: selected.json)")
    ap.add_argument("--budget", type=float, default=5.0, help="stop starting new rows once Luna spend reaches this")
    ap.add_argument("--prompt", default="v1", help="prompt version: prompts/ground.<v>.md")
    ap.add_argument("--effort", help="override the role's reasoning_effort (low | medium | high)")
    ap.add_argument("--max-tokens", type=int, help="override the role's max_tokens")
    ap.add_argument("--from-selected", help="run: copy selected.json from this dir (same rows, another variant)")
    a = ap.parse_args(argv)
    out = ROOT / a.out
    global PROMPT, RUN_TAG
    RUN_TAG = out.name
    PROMPT = PROMPT.parent / f"ground.{a.prompt}.md"
    if a.effort:
        OVERRIDES["reasoning_effort"] = a.effort
    if a.max_tokens:
        OVERRIDES["max_tokens"] = a.max_tokens
    if a.from_selected and not (out / "selected.json").exists():
        out.mkdir(parents=True, exist_ok=True)
        (out / "selected.json").write_text((ROOT / a.from_selected / "selected.json").read_text())
    if a.stage == "select":
        s = select(out, a.n, a.seed)
        print(len(s), dict(Counter(r["arm"] for r in s)))
    elif a.stage == "run":
        run(out, a.workers, a.ids.split(",") if a.ids else None, a.budget)
        print(report(out))
    else:
        print(report(out))


if __name__ == "__main__":
    main()
