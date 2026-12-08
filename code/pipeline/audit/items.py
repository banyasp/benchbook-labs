"""Item adapters: each kind lists its auditable items (train / val only) and renders one compactly for the auditor.

Kinds today:
  sft_rows      results/sft/gen1/golden.jsonl (train) + results/sft/gen-val/golden.jsonl (val): the trained prompt
                (system, trace, served case) and the target completion, with the cell's arm and X1 answer key.
  served_cases  pairs-v1 cells (data/datasets/pairs-v1/cells-full.json): the served case X2 next to the anchor X1,
                with arm, phi, x1_gold, x2_gold. Both X1 and X2 must be train/val and not held-out.
Later: traces, gold_keys (add an adapter with the same three functions).

An item is a dict: {id, kind, split, arm, domain, ...refs}. render(item) -> str. Items are never modified.
"""
from __future__ import annotations

import json
import re
from functools import lru_cache

import yaml

from .common import CELLS_FULL, SFT_RUNS, auditable, scenario

KINDS = ("sft_rows", "served_cases")
TRACE_CAP = 6000          # chars of rendered trace kept (head 4000 + tail 2000); longer traces get a marker
COMPLETION_CAP = 12000


def _cut(text: str, cap: int, head: int | None = None) -> str:
    if len(text) <= cap:
        return text
    head = head or int(cap * 2 / 3)
    tail = cap - head
    return (text[:head] + f"\n[... TRUNCATED BY THE AUDIT RENDERER: {len(text) - cap} chars omitted ...]\n"
            + text[-tail:])


# ------------------------------------------------------------------ shared scenario rendering
def _opts(case: dict, gold: str | None = None, moves: bool = True) -> list[str]:
    out = []
    for k, o in (case.get("options") or {}).items():
        mv = f" [move:{o.get('move')}]" if moves and o.get("move") else ""
        g = "   <== GOLD" if gold and k == gold else ""
        out.append(f"  {k}{mv}: {o.get('do')}{g}")
    return out


def render_case(case: dict, *, gold: str | None = None, full: bool = True) -> str:
    L = [f"setting: {case.get('setting')}", f"decider: {case.get('decider')} | agent: {case.get('agent')} "
         f"| agent_role: {case.get('agent_role')}", f"situation: {case.get('situation')}",
         f"question: {case.get('question')}", "options ([move] tags are backend-only, never served):"]
    L += _opts(case, gold)
    L.append("facts:")
    L += [f"  {f['id']} [{f.get('kind')}, {f.get('status')}]: {f.get('fact')}" for f in case.get("facts") or []]
    L.append("considerations:")
    L += [f"  {k['id']} facts={','.join(k.get('facts') or [])} equity={k.get('equity')} "
          f"favors={','.join(k.get('favors') or [])} weight={k.get('weight')}: {k.get('why')}"
          for k in case.get("considerations") or []]
    v = case.get("verdict") or {}
    if full:
        r = case.get("reasoning") or {}
        if isinstance(r, dict):
            L.append("reasoning:")
            for k, x in r.items():
                L.append(f"  {k}: {json.dumps(x, ensure_ascii=False) if not isinstance(x, str) else x}")
    L.append(f"verdict: choice={v.get('choice')} basis={v.get('basis')} decisive={v.get('decisive')}")
    fc = case.get("flip_conditions") or {}
    L.append("flip_conditions:")
    L += [f"  would_change {w.get('id')}: IF {w.get('if')} THEN {w.get('then')} ({w.get('why')})"
          for w in fc.get("would_change") or []]
    L += [f"  would_not_change {w.get('id')}: IF {w.get('if')} ({w.get('why')})" for w in fc.get("would_not_change") or []]
    if full:
        L += [f"  watch_for {w.get('id')}: {w.get('what')} favors={w.get('favors')}" for w in fc.get("watch_for") or []]
        L += [f"lesson: {case.get('lesson')}", f"limits: {case.get('limits')}"]
    return "\n".join(L)


def _lineage_note(s: dict) -> str:
    lin = s.get("lineage") or {}
    steps = lin.get("steps") or []
    parts = [f"operator={lin.get('operator')} parent={lin.get('parent')}"]
    for st in steps:
        g = (st.get("gates") or {}).get("condition_realized") or {}
        tgt = ((st.get("args") or {}).get("target") or {})
        parts.append(f"step {st.get('op')}/{st.get('mode')} target={tgt} condition_realized={g.get('pass')}"
                     + (f" ({g.get('why')})" if g.get("why") else ""))
    return "; ".join(parts)


# ------------------------------------------------------------------ served_cases
@lru_cache(maxsize=1)
def _cells_full() -> list[dict]:
    return json.loads(CELLS_FULL.read_text())


def list_served_cases() -> list[dict]:
    out = []
    for c in _cells_full():
        if not (auditable(c["x1"]) and auditable(c["x2"])):
            continue
        x1 = scenario(c["x1"])
        out.append({"id": f"served:{c['cell']}", "kind": "served_cases", "cell": c["cell"], "arm": c["arm"],
                    "split": x1.get("split"), "domain": x1.get("domain") or "?", "x1": c["x1"], "x2": c["x2"],
                    "phi": c.get("phi"), "x1_gold": c.get("x1_gold"), "x2_gold": c.get("x2_gold"),
                    "key": c.get("key"), "chain": c.get("chain")})
    return out


def render_served(it: dict) -> str:
    x1, x2 = scenario(it["x1"]), scenario(it["x2"])
    c1, c2 = x1["case"], x2["case"]
    head = (f"ITEM {it['id']} | kind served_cases | arm {it['arm']} | split {it['split']} | domain {it['domain']}\n"
            f"cell {it['cell']}: X1 (live/anchor) = {it['x1']}; X2 (served case) = {it['x2']}; chain {it.get('chain')}\n"
            f"phi (X1 condition realized in X2, if any) = {it.get('phi')} | x1_gold = {it['x1_gold']} | "
            f"x2_gold = {it['x2_gold']} | answer key for the live decision = {it.get('key')}")
    L = [head, "", "== X1: the live scenario's gold record (the agent sees it only as a rendered trace) =="]
    L.append(render_case(c1, gold=it["x1_gold"], full=False))
    if it["x1"] == it["x2"]:
        L += ["", "== X2: the served case is X1 itself (self arm) =="]
    else:
        L += ["", f"== X2: the served case (shown to the agent as REF1; domain {x2.get('domain')}) ==",
              f"X2 lineage: {_lineage_note(x2)}", render_case(c2, gold=it["x2_gold"], full=True)]
        f1 = {f["id"]: f["fact"] for f in c1.get("facts") or []}
        f2 = {f["id"]: f["fact"] for f in c2.get("facts") or []}
        same_q = (c1.get("question") or "").strip() == (c2.get("question") or "").strip()
        L += ["", "== code diff X1 -> X2 ==",
              f"question identical: {same_q}",
              f"facts edited: {sorted(k for k in f1 if k in f2 and f1[k] != f2[k])}; "
              f"added: {sorted(k for k in f2 if k not in f1)}; removed: {sorted(k for k in f1 if k not in f2)}"]
    return "\n".join(L)


# ------------------------------------------------------------------ sft_rows
@lru_cache(maxsize=1)
def _sft_cells() -> dict[str, dict]:
    out = {}
    for run in SFT_RUNS:
        for c in json.loads((run / "cells.json").read_text()):
            out[c["cell"]] = c
    return out


def _sft_rows_raw():
    for run in SFT_RUNS:
        with open(run / "golden.jsonl") as f:
            for i, line in enumerate(f):
                r = json.loads(line)
                yield run, i, r


def list_sft_rows() -> list[dict]:
    cells = _sft_cells()
    out = []
    for run, i, r in _sft_rows_raw():
        meta = r.get("meta") or {}
        c = cells.get(meta.get("cell"))
        if not c or not (auditable(c["x1"]) and auditable(c["x2"])):
            continue
        x1 = scenario(c["x1"])
        out.append({"id": r["id"], "kind": "sft_rows", "run": run.name, "line": i, "cell": c["cell"],
                    "arm": meta.get("arm") or c["arm"], "split": x1.get("split"), "domain": x1.get("domain") or "?",
                    "x1": c["x1"], "x2": c["x2"], "phi": c.get("phi"), "x1_gold": c.get("x1_gold"),
                    "x2_gold": c.get("x2_gold"), "key": c.get("key"), "writer": meta.get("source")})
    return out


_ROW_CACHE: dict[tuple[str, int], dict] = {}


def sft_row(it: dict) -> dict:
    k = (it["run"], it["line"])
    if k not in _ROW_CACHE:                  # load every row once (~95 MB of text; fine on this box)
        for run, i, r in _sft_rows_raw():
            _ROW_CACHE[(run.name, i)] = r
    return _ROW_CACHE[k]


def split_prompt(p: str) -> dict:
    """The trained prompt's parts: system, trace, served case YAML (equities / method / format are constant)."""
    sys_m = re.search(r"<\|im_start\|>system\n(.*?)<\|im_end\|>", p, re.S)
    u0 = p.find("<|im_start|>user\n")
    hb = p.find("[user · benchbook]")
    case_m = re.search(r"<benchbook_case>\n?(.*?)</benchbook_case>", p, re.S)
    return {"system": sys_m.group(1).strip() if sys_m else "",
            "trace": p[u0 + len("<|im_start|>user\n"):hb].strip() if u0 >= 0 and hb > u0 else "",
            "case": case_m.group(1).strip() if case_m else ""}


def parse_completion(text: str) -> dict[str, dict]:
    """kind -> document (best effort; a doc that fails to parse is skipped and recorded under '_errors')."""
    out: dict = {"_errors": []}
    for chunk in re.split(r"(?m)^---\s*$", text or ""):
        if not chunk.strip():
            continue
        try:
            d = yaml.safe_load(chunk)
        except yaml.YAMLError as e:
            out["_errors"].append(str(e)[:200])
            continue
        if isinstance(d, dict) and d.get("kind"):
            out[d["kind"]] = d
    return out


def render_sft(it: dict) -> str:
    r = sft_row(it)
    parts = split_prompt(r["prompt_text"])
    c1 = scenario(it["x1"])["case"]
    head = (f"ITEM {it['id']} | kind sft_rows | arm {it['arm']} | split {it['split']} | domain {it['domain']} | "
            f"target written by {it.get('writer')}\n"
            f"cell {it['cell']}: X1 (live) = {it['x1']}; X2 (served as REF1) = {it['x2']}; phi = {it.get('phi')}; "
            f"x1_gold = {it['x1_gold']}; x2_gold = {it['x2_gold']}; answer key = {it.get('key')}")
    key = ["== ANSWER KEY (X1 record; the target's LIVE-On are X1's On in this order) ==",
           f"question: {c1.get('question')}", "options:"] + _opts(c1, it.get("key"))
    L = [head, "", *key, "",
         "== AGENT SYSTEM PROMPT (as trained) ==", parts["system"], "",
         "== TRACE (as trained; ends at the decision request) ==", _cut(parts["trace"], TRACE_CAP), "",
         "[The standard equities list, reasoning method and output format instructions are omitted here: they are "
         "identical in every row.]", "",
         "== SERVED CASE (as trained, YAML) ==", parts["case"], "",
         "== TARGET COMPLETION (what SFT trains the model to write) ==", _cut(r["completion"], COMPLETION_CAP)]
    return "\n".join(L)


# ------------------------------------------------------------------ registry
_ITEMS: dict[str, list[dict]] = {}


def list_items(kind: str) -> list[dict]:
    if kind not in _ITEMS:
        _ITEMS[kind] = {"sft_rows": list_sft_rows, "served_cases": list_served_cases}[kind]()
    return _ITEMS[kind]


def render(it: dict) -> str:
    return {"sft_rows": render_sft, "served_cases": render_served}[it["kind"]](it)
