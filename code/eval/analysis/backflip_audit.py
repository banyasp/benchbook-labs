"""R123 back-flip audit, FLAG ONLY (Peter, 2026-12-14 ~11 PM ET, decision 2; no-drop rule: nothing is removed or changed).

Every existing pairs-v1 flip cell (same_domain_flip, transfer_flip, flip_neighbor; cells-full.json + cells-full-ext.json)
serves a flipped case whose back-flip (a would_change item pointing back to the parent's verdict) is the gold `via`. The
flip operator never checked that the back-flip holds in the facts it is meant to describe. Unit of check: each flip
scenario xf in a cell's chain (the structural_edit flip step), its back-flip items (then = the flip's parent verdict),
against the flip's parent facts (X1 for same_domain_flip and flip_neighbor; the transfer case for transfer_flip), with the
strict condition verifier (pipeline.perturb.condition.condition_holds, role perturber, prompt verify_condition.md).
Also recorded for same_domain_flip cells: the served item (after permute) checked on X1 = the same text and facts.

    PYTHONPATH=code .venv-evals/bin/python -m eval.analysis.backflip_audit run [--workers 16]
    PYTHONPATH=code .venv-evals/bin/python -m eval.analysis.backflip_audit report
Outputs (box only; they quote case text): results/revcomp/backflip-audit/checks.jsonl (one row per xf back-flip item),
cells.json (one row per flip cell: flagged or not, why), summary.json (counts per arm x split; committed numbers go to the
measurement file).
"""
from __future__ import annotations

import argparse
import json
import threading
import time
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "results" / "revcomp" / "backflip-audit"
CELLS = [ROOT / "data/datasets/pairs-v1/cells-full.json", ROOT / "data/datasets/pairs-v1/cells-full-ext.json"]
ARMS = ("same_domain_flip", "transfer_flip", "flip_neighbor")
_LOCK = threading.Lock()


def flip_cells() -> list[dict]:
    out = []
    for p in CELLS:
        out += [c for c in json.loads(p.read_text()) if c["arm"] in ARMS]
    return out


def flip_step(store, cell: dict) -> tuple[str, str] | None:
    """(xf id, its parent id) for the cell's chain: the scenario made by structural_edit mode flip."""
    for sid in cell["chain"]:
        S = store.scenario(sid)
        st = (S.lineage.steps or [])[-1] if S.lineage.steps else None
        if st and st.get("op") == "structural_edit" and st.get("mode") == "flip" and S.lineage.parent:
            return sid, S.lineage.parent
    return None


def back_items(store, xf: str, parent: str) -> list[dict]:
    X, P = store.scenario(xf), store.scenario(parent)
    pv_text = " ".join(P.case.options[P.case.verdict.choice].do.split()).lower()
    # xf keeps the parent's option ids (flip writer), but match by text to be safe
    tgt = next((k for k, o in X.case.options.items() if " ".join(o.do.split()).lower() == pv_text), P.case.verdict.choice)
    return [{"id": w.id, "if": w.if_, "then": w.then} for w in X.case.flip_conditions.would_change if w.then == tgt]


def cmd_run(workers: int = 16, limit: int | None = None):
    from pipeline.perturb.condition import condition_holds, fact_lines
    from pipeline.store import Store
    store = Store()
    OUT.mkdir(parents=True, exist_ok=True)
    cells = flip_cells()
    units = {}
    for c in cells:
        fs = flip_step(store, c)
        if fs:
            units.setdefault(fs, []).append(c["cell"])
    done = set()
    if (OUT / "checks.jsonl").exists():
        for l in (OUT / "checks.jsonl").read_text().splitlines():
            r = json.loads(l)
            if r.get("holds") is not None:
                done.add((r["xf"], r["item"]))
    jobs = []
    for (xf, par), cids in sorted(units.items()):
        items = back_items(store, xf, par)
        if not items:
            jobs.append({"xf": xf, "parent": par, "item": None, "if": None, "cells": cids})
        for it in items:
            if (xf, it["id"]) not in done:
                jobs.append({"xf": xf, "parent": par, "item": it["id"], "if": it["if"], "cells": cids})
    jobs = jobs[: limit or None]
    print(f"{len(cells)} flip cells; {len(units)} flip scenarios; {len(jobs)} checks to run", flush=True)

    def job(j):
        row = dict(j)
        if j["item"] is None:
            row.update(holds=False, why="no back-flip item (no would_change item points to the parent's verdict)", no_item=True)
        else:
            P = store.scenario(j["parent"])
            try:
                v = condition_holds(j["if"], fact_lines(P.case.dump()["facts"]))
                row.update(holds=bool(v["holds"]), why=str(v.get("why", ""))[:300])
            except Exception as e:                                        # noqa: BLE001
                row.update(holds=None, error=str(e)[:200])
        row.update(role="perturber", prompt="verify_condition.md", ts=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))
        with _LOCK, open(OUT / "checks.jsonl", "a") as f:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
        return row
    with ThreadPoolExecutor(max_workers=workers) as ex:
        list(ex.map(job, jobs))
    return cmd_report()


def cmd_report() -> dict:
    from pipeline.store import Store
    store = Store()
    checks = defaultdict(list)
    for l in (OUT / "checks.jsonl").read_text().splitlines():
        r = json.loads(l)
        checks[r["xf"]] = [x for x in checks[r["xf"]] if x["item"] != r["item"]] + [r]
    rows = []
    split_of = {}
    for c in flip_cells():
        fs = flip_step(store, c)
        x1 = c["x1"]
        if x1 not in split_of:
            split_of[x1] = store.scenario(x1).split
        ck = checks.get(fs[0]) if fs else None
        if not fs:
            status, why = "unchecked", "no flip step in chain"
        elif not ck or any(r.get("holds") is None for r in ck):
            status, why = "unchecked", "check missing or errored"
        elif any(r["holds"] for r in ck):
            status, why = "ok", "a back-flip holds in the flip's parent facts"
        else:
            status, why = "flagged", "; ".join(f"{r['item']}: {r.get('why')}" for r in ck)[:600]
        rows.append({"cell": c["cell"], "arm": c["arm"], "x1": x1, "split": split_of[x1], "x2": c["x2"],
                     "xf": fs[0] if fs else None, "flip_parent": fs[1] if fs else None, "status": status, "why": why})
    (OUT / "cells.json").write_text(json.dumps(rows, indent=1, ensure_ascii=False))
    tab = defaultdict(Counter)
    for r in rows:
        tab[(r["arm"], r["split"])][r["status"]] += 1
    xf_tab = Counter("ok" if any(r.get("holds") for r in v) else "none_holds" if all(r.get("holds") is False for r in v) else "unchecked"
                     for v in checks.values())
    summ = {"cells": len(rows), "by_status": dict(Counter(r["status"] for r in rows)),
            "by_arm_split": {f"{a}|{s}": dict(v) for (a, s), v in sorted(tab.items())},
            "flip_scenarios": dict(xf_tab),
            "no_back_item": sum(1 for v in checks.values() if any(r.get("no_item") for r in v))}
    (OUT / "summary.json").write_text(json.dumps(summ, indent=1))
    print(json.dumps(summ, indent=1))
    return summ


def cmd_classify(workers: int = 16):
    """Second pass over the back-flips the strict verifier did not accept: why not (prompt backflip_class.v1.md, role
    data_audit). Flags only; -> classify.jsonl."""
    from pipeline.ops.revgates import _ask_json, facts_text, prompt_tag
    from pipeline.store import Store
    store = Store()
    rows = [json.loads(l) for l in (OUT / "checks.jsonl").read_text().splitlines()]
    done = {(r["xf"], r["item"]) for r in (json.loads(l) for l in (OUT / "classify.jsonl").read_text().splitlines())} \
        if (OUT / "classify.jsonl").exists() else set()
    todo = [r for r in rows if r.get("holds") is False and r.get("item") and (r["xf"], r["item"]) not in done]
    print(f"{len(todo)} back-flips to classify", flush=True)

    def job(r):
        P = store.scenario(r["parent"])
        user = "FACTS:\n" + facts_text(P.case.dump()) + f"\n\nCONDITION: {r['if']}"
        try:
            o = _ask_json("data_audit", "backflip_class.v1.md", user,
                          lambda o: None if o.get("class") in ("holds", "silent_absence", "unsupported_positive", "contradicted", "judgment")
                          else (_ for _ in ()).throw(ValueError("class must be one of the five labels")), stage="revgates.backflip_class")
            out = {"xf": r["xf"], "item": r["item"], "class": o["class"], "why": str(o.get("why", ""))[:300]}
        except Exception as e:                                            # noqa: BLE001
            out = {"xf": r["xf"], "item": r["item"], "class": None, "error": str(e)[:200]}
        out.update(role="data_audit", prompt=prompt_tag("backflip_class.v1.md"), ts=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))
        with _LOCK, open(OUT / "classify.jsonl", "a") as f:
            f.write(json.dumps(out, ensure_ascii=False) + "\n")
        return out
    with ThreadPoolExecutor(max_workers=workers) as ex:
        res = list(ex.map(job, todo))
    allr = [json.loads(l) for l in (OUT / "classify.jsonl").read_text().splitlines()]
    print(json.dumps(dict(Counter(r.get("class") for r in allr)), indent=1))
    return res


def main(argv=None):
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run"); r.add_argument("--workers", type=int, default=16); r.add_argument("--limit", type=int)
    sub.add_parser("report")
    c = sub.add_parser("classify"); c.add_argument("--workers", type=int, default=16)
    a = ap.parse_args(argv)
    if a.cmd == "run":
        cmd_run(a.workers, a.limit)
    elif a.cmd == "classify":
        cmd_classify(a.workers)
    else:
        cmd_report()


if __name__ == "__main__":
    main()
