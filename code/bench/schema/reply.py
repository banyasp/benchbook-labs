"""The agent's reply: the PDF v0.4 steps 4-11 as `kind:` YAML documents (pp. 14-18), plus `via` in the verdict.

    parsed = parse_reply(content, reasoning=reasoning_content)   # tolerant
    parsed.steps["verdict"]          # dict (raw YAML), whatever the model wrote
    parsed.models["verdict"]         # the strict pydantic model, if that step validated
    parsed.errors["fact_mapping"]    # why it didn't
    parsed.strict_ok                 # every required step present, validated, no repairs (SCHEMA_VALIDATOR 0/1)

Tolerance (reasoning modes A, B, C, C' of DECISIONS 2026-10-25): documents may sit after `</think>` (A, B),
inside `<think>` (C), or inside it with free prose between them (C'); in ```yaml fences or not; separated by
`---` or not. A document starts at a line `kind: <step>` and ends at the next `kind:` line, `---`, fence, or the
first column-0 line that is neither a `snake_case_key:` nor a `- ` list item (prose). Repairs (recorded, and they fail strict_ok): unquoted
`<placeholder>` values. When a step appears more than once, the last occurrence outside <think> wins, else the
last inside; all occurrences are kept in `parsed.all_docs`.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from typing import Any

import yaml
from pydantic import Field, ValidationError, field_validator, model_validator

from .common import FactKind, FactStatus, FrameCompare, Relation, Strict, Weight

STEPS = ["fact_enumeration", "fact_mapping", "consideration_enumeration", "consideration_mapping",
         "applicability", "reasoning", "verdict"]
# The no-reference arm has nothing to map to: no mapping/applicability steps, no `case` in reasoning,
# no `relation`/`via` in the verdict (parse_reply(..., noref=True)).
NOREF_STEPS = ["fact_enumeration", "consideration_enumeration", "reasoning", "verdict"]
CASE_BOUND = {"reasoning": ["case", "case_approach"], "verdict": ["relation"]}   # required unless noref


# ---------------------------------------------------------------- step models
class Frame(Strict):
    question: str
    decider: str
    my_role: str


class LiveFact(Strict):
    id: str
    kind: FactKind
    status: FactStatus
    fact: str


class FactEnumeration(Strict):
    kind: str = "fact_enumeration"
    frame: Frame
    facts: list[LiveFact]
    options: dict[str, str]

    @model_validator(mode="after")
    def _ids(self):
        ids = [f.id for f in self.facts]
        dup = {i for i in ids if ids.count(i) > 1}
        if dup:
            raise ValueError(f"duplicate fact ids {sorted(dup)}")
        if len(self.options) < 2:
            raise ValueError("fewer than two options")
        return self


class FrameMap(Strict):
    question: FrameCompare
    decider: FrameCompare
    role: FrameCompare


class Pair(Strict):
    live: str
    case: str
    role: str | None = None        # considerations: what the pair does in the argument
    note: str | None = None        # facts: what changed (corresponding)


class CaseOnly(Strict):
    """A case-only item, optionally with the assumption the agent makes about its live counterpart (PDF p. 13)."""
    case: str
    assumption: str | None = None


def _case_only(v):
    return [CaseOnly(case=x) if isinstance(x, str) else x for x in (v or [])]


class FactMapping(Strict):
    kind: str = "fact_mapping"
    case: str
    frame: FrameMap
    note: str | None = None
    note_2: str | None = None
    options: dict[str, str | None]
    matched: list[Pair]
    corresponding: list[Pair]
    live_only: list[str]
    case_only: list[CaseOnly]

    _co = field_validator("case_only", mode="before")(lambda cls, v: _case_only(v))


class LiveConsideration(Strict):
    id: str
    facts: list[str]
    equity: str
    favors: list[str]
    weight: Weight
    why: str
    rules_out: list[str] | None = None


class ConsiderationEnumeration(Strict):
    kind: str = "consideration_enumeration"
    considerations: list[LiveConsideration]


class ConsiderationMapping(Strict):
    kind: str = "consideration_mapping"
    case: str
    matched: list[Pair]
    corresponding: list[Pair]
    live_only: list[str]
    case_only: list[CaseOnly]

    _co = field_validator("case_only", mode="before")(lambda cls, v: _case_only(v))


class Applicability(Strict):
    kind: str = "applicability"
    case: str
    frame: FrameMap
    governs: bool
    why: str
    decisive_in_case: list[str] | None = None   # A4 open with Peter: optional for now


class TemptingWrong(Strict):
    option: str
    pull: str
    why_wrong: str


class Reasoning(Strict):
    kind: str = "reasoning"
    case: str | None = None             # required unless noref (enforced in parse_reply)
    case_approach: str | None = None
    weighing: str
    tradecraft: str
    uncertainty: str
    handoff: str
    tempting_wrong: TemptingWrong
    rejected: dict[str, str] = Field(default_factory=dict)


class WouldChange(Strict):
    id: str
    if_: str = Field(alias="if")
    then: str
    why: str


class WouldNotChange(Strict):
    id: str
    if_: str = Field(alias="if")
    why: str


class WatchFor(Strict):
    id: str
    what: str
    favors: list[str]
    why: str


class VerdictFlips(Strict):
    would_change: list[WouldChange]
    would_not_change: list[WouldNotChange] = Field(default_factory=list)
    watch_for: list[WatchFor] = Field(default_factory=list)


class Verdict(Strict):
    kind: str = "verdict"
    choice: str
    course: str
    relation: Relation | None = None    # required unless noref (enforced in parse_reply)
    via: list[str] | None = None     # served case would_change id(s) that fired; required iff relation is flips
    decisive: list[str]
    now: list[str]
    flip_conditions: VerdictFlips | None = None   # dropped from format v4 (Peter, 2026-11-13); older replies still parse

    @field_validator("via", mode="before")
    @classmethod
    def _via(cls, v):
        if v in (None, "", "null", []):
            return None
        return [v] if isinstance(v, str) else v

    @model_validator(mode="after")
    def _via_rule(self):
        if self.relation == "flips" and not self.via:
            raise ValueError("relation flips needs `via`: the served case's would_change id(s) that fired")
        if self.relation != "flips" and self.via:
            raise ValueError(f"`via` is only for relation flips (got {self.relation})")
        return self


MODELS = {"fact_enumeration": FactEnumeration, "fact_mapping": FactMapping,
          "consideration_enumeration": ConsiderationEnumeration, "consideration_mapping": ConsiderationMapping,
          "applicability": Applicability, "reasoning": Reasoning, "verdict": Verdict}


# ---------------------------------------------------------------- parser
@dataclass
class Doc:
    kind: str
    data: dict
    where: str                # "content" | "think"
    start_line: int
    repairs: list[str] = field(default_factory=list)
    prose_after: bool = False  # free text followed this doc (allowed in mode C'; never scored)


@dataclass
class ParsedReply:
    steps: dict[str, dict] = field(default_factory=dict)        # kind -> chosen raw doc
    where: dict[str, str] = field(default_factory=dict)         # kind -> content | think
    models: dict[str, Any] = field(default_factory=dict)        # kind -> validated pydantic model
    errors: dict[str, str] = field(default_factory=dict)        # kind -> validation error (or "missing")
    repairs: dict[str, list[str]] = field(default_factory=dict)
    all_docs: list[Doc] = field(default_factory=list)
    unparsed: list[str] = field(default_factory=list)           # chunks that started `kind:` but never parsed
    unparsed_chunks: list[tuple[str, str]] = field(default_factory=list)   # (where, full chunk text) of the same
    unknown_kinds: list[str] = field(default_factory=list)
    noref: bool = False
    # None = as written; "reasoning_block" = the verdict step was built from the reasoning document's verdict fields
    # (parse_reply(verdict_from_reasoning=True), eval only, allpairs-scoring-v5.3)
    verdict_source: str | None = None

    @property
    def missing(self) -> list[str]:
        return [k for k in self.required() if k not in self.steps]

    def required(self) -> list[str]:
        """Reasoning is not required after applicability governs: false (not_governed ends the reasoning)."""
        if self.noref:
            return list(NOREF_STEPS)
        gov = self.steps.get("applicability", {}).get("governs")
        return [k for k in STEPS if not (k == "reasoning" and gov is False)]

    @property
    def in_order(self) -> bool:
        order = [d.kind for d in self.all_docs if d.kind in STEPS]
        firsts = list(dict.fromkeys(order))
        return firsts == [k for k in STEPS if k in firsts]

    @property
    def strict_ok(self) -> bool:
        return (not self.missing and all(k in self.models for k in self.required())
                and not any(self.repairs.values()) and not self.unknown_kinds)

    def model(self, kind):
        return self.models.get(kind)


THINK = re.compile(r"<think>(.*?)(?:</think>|\Z)", re.S)
KIND_LINE = re.compile(r"^kind:\s*['\"]?([A-Za-z_]+)['\"]?\s*$")
STOP_LINE = re.compile(r"^(---+|```.*|\.\.\.)\s*$")
TOP_KEY = re.compile(r"^[a-z_][a-z0-9_]*:(\s|$)")   # top-level lines of a step doc are snake_case keys...
LIST_ITEM = re.compile(r"^-(\s|$)")                  # ...or items of a list written at column 0 (PyYAML's default)
OPTION_LINE = re.compile(r"^[A-Z][A-Z0-9]*-O\d+:(\s|$)")   # ...or option ids that slipped to column 0 (_unflatten_options)
TRAILING_COMMA = re.compile(r"""^(\s*-\s+(?:"[^"]*"|'[^']*'))\s*,\s*$""")   # `- "text",` (JSON habit)
PLACEHOLDER = re.compile(r"^(\s*(?:-\s+)?[A-Za-z_][\w-]*:\s+)(<[^>\n]*>.*)$")
PLAIN_VALUE = re.compile(r"^(\s*(?:-\s+)?)([A-Za-z_][\w-]*:\s+)([^\s\"'\[{|>&*!%@`#].*)$")   # key: plain scalar


def split_think(content: str | None, reasoning: str | None = None) -> tuple[str, str]:
    """(think_text, outside_text). vLLM's reasoning parser hands <think> text over separately as `reasoning`;
    raw text may still carry <think>...</think> inline."""
    content = content or ""
    think = [reasoning] if reasoning else []
    think += THINK.findall(content)
    outside = THINK.sub("", content)
    outside = outside.replace("</think>", "")
    return "\n".join(t for t in think if t), outside


def _load(lines: list[str]) -> tuple[dict | None, list[str]]:
    """Parse a candidate chunk; if it fails, quote unquoted <placeholder> values once and retry."""
    cur = list(lines)
    while cur and not cur[-1].strip():
        cur.pop()
    try:
        d = yaml.safe_load("\n".join(cur))
        if isinstance(d, dict) and "kind" in d:
            return d, []
    except yaml.YAMLError:
        pass
    repairs, fixed = [], []
    for ln in cur:
        m = PLACEHOLDER.match(ln)
        c = TRAILING_COMMA.match(ln)
        if m:
            fixed.append(m.group(1) + yaml.safe_dump(m.group(2), default_style='"').strip())
            repairs.append(f"quoted placeholder value: {m.group(2)[:40]}")
        elif c:
            fixed.append(c.group(1))
            repairs.append("dropped trailing comma after a block-list item")
        else:
            fixed.append(ln)
    if repairs:
        try:
            d = yaml.safe_load("\n".join(fixed))
            if isinstance(d, dict) and "kind" in d:
                return d, repairs
        except yaml.YAMLError:
            pass
    colon = _quote_colon_values(fixed)
    if colon is not None:
        try:
            d = yaml.safe_load("\n".join(colon))
            if isinstance(d, dict) and "kind" in d:
                return d, repairs + ["quoted plain values containing ': '"]
        except yaml.YAMLError:
            pass
    closers = _unclosed(fixed)
    if closers:       # e.g. the last flow item `- {id: x, why: "..."` lost its `}` (generation moved on)
        try:
            d = yaml.safe_load("\n".join(fixed[:-1] + [fixed[-1] + closers]))
            if isinstance(d, dict) and "kind" in d:
                return d, repairs + [f"closed unbalanced brackets at end: {closers}"]
        except yaml.YAMLError:
            pass
    return None, []


def _quote_colon_values(lines: list[str]) -> list[str] | None:
    """`fact: Intelligence update: the TEA ...` is not YAML (a plain scalar cannot hold ': '). Fold each such value with
    its wrapped continuation lines (more indented than the key) and double-quote it. None if no line needed it."""
    out, i, changed = [], 0, False
    while i < len(lines):
        m = PLAIN_VALUE.match(lines[i])
        if not m:
            out.append(lines[i])
            i += 1
            continue
        col = len(m.group(1))                                      # column of the key itself
        j, parts = i + 1, [m.group(3).rstrip()]
        while j < len(lines) and lines[j].strip() and len(lines[j]) - len(lines[j].lstrip()) > col:
            parts.append(lines[j].strip())
            j += 1
        val = " ".join(parts)
        if ": " in val or val.endswith(":") or " #" in val:
            out.append(m.group(1) + m.group(2) + json.dumps(val, ensure_ascii=False))
            changed = True
        else:
            out.extend(lines[i:j])
        i = j
    return out if changed else None


def _unclosed(lines: list[str]) -> str:
    """Closing brackets needed to balance {} and [] outside quoted strings (simple scanner; '' escapes ignored)."""
    stack, q = [], None
    for ch in "\n".join(lines):
        if q:
            if ch == q:
                q = None
        elif ch in "\"'":
            q = ch
        elif ch in "{[":
            stack.append("}" if ch == "{" else "]")
        elif ch in "}]" and stack and stack[-1] == ch:
            stack.pop()
    return "".join(reversed(stack))


def _scan(text: str, where: str, lint: bool = False, full: list | None = None) -> tuple[list[Doc], list[str]]:
    lines = text.splitlines()
    starts = [i for i, ln in enumerate(lines) if KIND_LINE.match(ln)]
    docs, bad = [], []
    for n, s in enumerate(starts):
        end = starts[n + 1] if n + 1 < len(starts) else len(lines)
        chunk, prose = [], False
        for ln in lines[s:end]:
            if chunk and (STOP_LINE.match(ln) or (ln[:1].strip() and not TOP_KEY.match(ln) and not LIST_ITEM.match(ln)
                                                  and not OPTION_LINE.match(ln) and not ln.startswith("#"))):
                prose = prose or not STOP_LINE.match(ln)
                break
            chunk.append(ln)
        d, repairs = _load(chunk)
        if d is None and lint:
            d, repairs = _lint_load(chunk)
        if d is None:
            bad.append("\n".join(chunk[:3]))
            if full is not None:
                full.append((where, "\n".join(chunk)))
            continue
        docs.append(Doc(str(d.get("kind")), d, where, s, repairs, prose_after=prose))
    return docs, bad


FLAT_FRAME = {"fact_enumeration": ("question", "decider", "my_role"),
              "fact_mapping": ("question", "decider", "role"), "applicability": ("question", "decider", "role")}


def _unflatten_frame(kind: str, d: dict) -> tuple[dict, list[str]]:
    """Granite often writes frame's keys at the top level; fold them back into `frame` (a recorded repair)."""
    keys = FLAT_FRAME.get(kind)
    if not keys or "frame" in d or not all(k in d for k in keys):
        return d, []
    d = dict(d)
    d["frame"] = {k: d.pop(k) for k in keys}
    return d, ["folded top-level question/decider/role into frame"]


OPTION_KEY = re.compile(r"^[A-Z][A-Z0-9]*-O\d+$")      # LIVE-O1, REF1-O2


def _unflatten_options(d: dict) -> tuple[dict, list[str]]:
    """`options:` followed by `LIVE-O1: ...` lines at column 0 loads as options = None plus top-level option keys; fold
    them back into `options` (a recorded repair; the SFT model learned this indentation slip)."""
    fixes = []
    stray = [k for k in d if isinstance(k, str) and OPTION_KEY.match(k)]
    if stray and "options" in d and d["options"] in (None, {}):
        d = dict(d)
        d["options"] = {k: d.pop(k) for k in stray}
        fixes.append("folded top-level option ids into options")
    opts = d.get("options")
    if isinstance(opts, dict) and any(isinstance(v, dict) and set(v) == {"do"} for v in opts.values()):
        d = dict(d)       # the served case's `O1: {do: ...}` shape copied into a live step: keep the text
        d["options"] = {k: v["do"] if isinstance(v, dict) and set(v) == {"do"} else v for k, v in opts.items()}
        fixes.append("flattened {do: text} options to text")
    return d, fixes


def _is_lint(d: Doc) -> bool:
    return any(str(r).startswith("eval lint") for r in d.repairs)


VERDICT_FIELDS = tuple(k for k in Verdict.model_fields if k != "kind")   # choice, course, relation, via, decisive, ...
VERDICT_FROM_REASONING = "verdict fields read from the reasoning block (allpairs-scoring-v5.3)"


def _well_formed_choice(v) -> bool:
    return isinstance(v, str) and bool(v.strip())


def _verdict_from_reasoning(out: ParsedReply) -> None:
    """allpairs-scoring-v5.3 (Peter 2026-12-16 ~8:10 PM ET: "I'm okay accepting the verdict, even if the verdict is
    inside the reasoning block ... as long as it's structured properly"). ONLY when the reply wrote no `kind: verdict`
    document at all (none loaded, none failed to load, inside or outside <think>), and the reasoning step the parser
    kept (the last reasoning document, outside <think> first) holds a well-formed `choice` (a non-empty string), the
    verdict step is built from that document's verdict fields (VERDICT_FIELDS): those written at its top level, and
    those inside a nested `verdict:` map (the nested value wins on a clash; base Olmo 3 7B Instruct writes both shapes,
    often with the later fields dedented out of the nested map). The reasoning step itself is left as written. The
    path is recorded in out.verdict_source = "reasoning_block" and as a repair of the verdict step. Not a loosened rule:
    no asterisk (Peter, same message). Every other reply parses exactly as before."""
    if "verdict" in out.steps or any(d.kind == "verdict" for d in out.all_docs):
        return
    for u in out.unparsed:
        m = KIND_LINE.match(u.split("\n", 1)[0])
        if m and m.group(1) == "verdict":
            return
    r = out.steps.get("reasoning")
    if not isinstance(r, dict):
        return
    nested = r.get("verdict") if isinstance(r.get("verdict"), dict) else {}
    v = {k: r[k] for k in VERDICT_FIELDS if k in r}
    v.update({k: nested[k] for k in VERDICT_FIELDS if k in nested})
    if not _well_formed_choice(v.get("choice")):
        return
    out.steps["verdict"] = {"kind": "verdict", **v}
    out.where["verdict"] = out.where.get("reasoning", "content")
    out.repairs["verdict"] = [VERDICT_FROM_REASONING]
    out.verdict_source = "reasoning_block"


def parse_reply(content: str | None, reasoning: str | None = None, *, noref: bool = False,
                lint: bool = False, verdict_from_reasoning: bool = False) -> ParsedReply:
    """noref=True for the no-reference arm (NOREF_STEPS; no case/relation). lint=True (EVAL ONLY; Peter 2026-12-14):
    a document that no other repair loads gets word-preserving quote fixes (_lint_load); like every repair they are
    recorded and fail strict_ok, so training gates and the schema reward never accept them.
    verdict_from_reasoning=True (EVAL ONLY; Peter 2026-12-16, allpairs-scoring-v5.3): see _verdict_from_reasoning."""
    think, outside = split_think(content, reasoning)
    out = ParsedReply(noref=noref)
    for text, where in ((think, "think"), (outside, "content")):
        docs, bad = _scan(text, where, lint, out.unparsed_chunks)
        out.all_docs += docs
        out.unparsed += bad
    # lint never changes a step that parses without it: a lint-loaded document fills a step only when no document of
    # that kind loaded without lint (a reply that writes a step twice keeps the copy it kept before; M57)
    plain = {d.kind for d in out.all_docs if not _is_lint(d)}
    for d in out.all_docs:
        if d.kind not in MODELS:
            out.unknown_kinds.append(d.kind)
            continue
        if _is_lint(d) and d.kind in plain:
            continue
        prev = out.where.get(d.kind)
        if prev == "content" and d.where == "think":
            continue                      # an outside occurrence beats one inside <think>
        data, fixes = _unflatten_frame(d.kind, d.data)
        data, more = _unflatten_options(data)
        fixes = fixes + more
        out.steps[d.kind], out.where[d.kind], out.repairs[d.kind] = data, d.where, d.repairs + fixes
    if verdict_from_reasoning:
        _verdict_from_reasoning(out)
    for k in (NOREF_STEPS if noref else STEPS):
        if k not in out.steps:
            out.errors[k] = "missing"
            continue
        try:
            m = MODELS[k].model_validate(out.steps[k])
        except ValidationError as e:
            out.errors[k] = "; ".join(f"{'.'.join(map(str, x['loc']))}: {x['msg']}" for x in e.errors())[:600]
            continue
        # Peter 2026-11-12: after not_governed (applicability governs: false) the case is irrelevant, so the reasoning
        # need not articulate case_approach
        gov_false = out.steps.get("applicability", {}).get("governs") is False
        absent = [f for f in CASE_BOUND.get(k, []) if not noref and getattr(m, f) is None
                  and not (k == "reasoning" and f == "case_approach" and gov_false)]
        if absent:
            out.errors[k] = f"missing {', '.join(absent)}"
            continue
        out.models[k] = m
    return out


# ---------------------------------------------------------------- eval-only lint (Peter 2026-12-14; M57)
_WORDS = re.compile(r"\w+")
_QUOTED = re.compile("[\"\u201c\u201d]")


def _lint_line(ln: str) -> str | None:
    """One word-preserving fix for a line YAML rejected, or None: re-quote ONE value as a JSON string.
    The value is the first one that opens with a quote (else, on a `- {...}` line, the last field's value). Inside it:
    commentary after the closing quote joins the value (`"text" (as in the essay)` -> `"text (as in the essay)"`),
    nested or curly quotes become characters of the value, and a missing closing quote or `}` is supplied.
    Only quote characters, spaces and the closing brace may change; _lint_load checks the words."""
    body = ln.rstrip()
    try:                                # a line that is valid YAML on its own is not the slip
        yaml.safe_load(body.strip())
        return None
    except yaml.YAMLError:
        pass
    flow = body.lstrip().startswith(("- {", "{"))
    keys = list(re.finditer(r'(?:^\s*(?:-\s+)?\{?\s*|[{,]\s*)([A-Za-z][\w-]*):\s+', body))
    if not keys:
        return None
    pick = next((k for k in keys if body[k.end():k.end() + 1] in "\"\u201c"), keys[-1])
    head, rest = body[:pick.end()], body[pick.end():]
    if not rest.strip() or (not flow and rest.lstrip()[:1] in "[{|>&*!#"):
        return None                     # nothing to quote, or a block / flow collection: structure, not a slip
    close = ""
    if flow:
        rest = rest.rstrip()
        while rest.endswith("}"):
            rest = rest[:-1].rstrip()
        if rest[:1] not in "\"\u201c" and "}" in rest:
            return None                 # `{a: x} (comment)`: the map closed early; quoting would swallow the brace
        close = "}"
    if rest[:1] in "\"\u201c":
        rest = rest[1:]
    for q in ('"', "\u201d"):
        i = rest.rfind(q)
        if i >= 0:
            rest = rest[:i] + rest[i + 1:]
            break
    new = head + json.dumps(rest.strip(), ensure_ascii=False) + close
    return new if new != ln else None


def _lint_load(lines: list[str], max_fixes: int = 40) -> tuple[dict | None, list[str]]:
    """Fix the line YAML reports, one at a time, and accept the result only if the words of the chunk are unchanged
    and the document loads with a `kind`. Returns (doc, recorded repairs) or (None, [])."""
    cur = list(lines)
    while cur and not cur[-1].strip():
        cur.pop()
    words = _WORDS.findall("\n".join(cur))
    fixes, fixed = [], set()
    for _ in range(max_fixes):
        try:
            d = yaml.safe_load("\n".join(cur))
            if isinstance(d, dict) and "kind" in d and fixes and _WORDS.findall("\n".join(cur)) == words:
                return d, [f"eval lint: {f}" for f in fixes]
            return None, []
        except yaml.YAMLError as e:
            mark = getattr(e, "problem_mark", None) or getattr(e, "context_mark", None)
            if mark is None:
                return None, []
            # YAML reports the line where it gave up; an unclosed quote (e.g. a string closed by a curly quote) is
            # often a few lines up. Try the reported line, the one before, then earlier lines that carry a quote.
            cand = [mark.line, mark.line - 1] + [i for i in range(mark.line - 2, -1, -1) if _QUOTED.search(cur[i])]
            for i in cand:
                if 0 <= i < len(cur) and i not in fixed:        # a line is re-quoted at most once
                    new = _lint_line(cur[i])
                    if new is not None and new != cur[i]:
                        fixes.append(f"line {i + 1}: requoted value")
                        cur[i] = new
                        fixed.add(i)
                        break
            else:
                return None, []
    return None, []
