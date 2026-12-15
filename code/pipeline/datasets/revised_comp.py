"""Revised compositions v1: C′ v2.1 per X1, then compositions (docs/proposals/revised-compositions-v1.md; Peter's decisions
2026-12-14 ~11 PM ET). Driver over the operators in pipeline.ops (judgment_edit v21 / port, structural_edit rules v21).

    PYTHONPATH=code python -m pipeline.datasets.revised_comp select [--workers 16]          # judgment-in-facts check, all X1s
    PYTHONPATH=code python -m pipeline.datasets.revised_comp plan                            # per-split plans (code only)
    PYTHONPATH=code python -m pipeline.datasets.revised_comp cprime --split val [--only X1 ...] [--limit N] [--workers 12]
    PYTHONPATH=code python -m pipeline.datasets.revised_comp compose --split val [--phase B|C|all] [--workers 12]
    PYTHONPATH=code python -m pipeline.datasets.revised_comp cells --split val               # -> data/datasets/pairs-v1/cells-revised-comp-val.json
    PYTHONPATH=code python -m pipeline.datasets.revised_comp style --split val               # R119 marker / length report
    PYTHONPATH=code python -m pipeline.datasets.revised_comp cost                             # spend: results/provenance.jsonl rows of this build's stages

Everything is logged under results/revcomp/v1/ (box only: logs quote case text): select.jsonl, plan-<split>.json,
cprime-<split>.jsonl, compose-<split>.jsonl; model calls go to results/provenance.jsonl as usual. Logs are append-only and
resumable: a job with a final status (ok / flagged / skipped / infeasible / refused) is not rerun; an `error` is.
Rules kept here: test cells are built, never run or read for tuning; X1s whose facts record the decider's/agent's own
assessment for an option (select.jsonl flag) get a C′ v2.1 own-case cell (flagged) and NO composed cells (decision 9);
a C′ or composed case that fails a gate after the writer's rounds is stored in held/rejected and its cell is flagged out
of the composed set (never deleted); compositions are built only from a C′ that passed every gate. An X1 with no rendered
trace (its render was dropped by a gate) is never planned, never in set and never copied into an eval file (2026-12-15,
O73 / R140; before: versions/revised_comp.v-before-trace-filter.py; test: tests/test_revised_comp_trace_filter.py).
"""
from __future__ import annotations

import argparse
import json
import os
import threading
import time
import traceback
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from pipeline.store import ROOT, Store

OUT = ROOT / "results" / "revcomp" / "v1"
CELLS = ROOT / "data" / "datasets" / "pairs-v1"
SRC_CELLS = [CELLS / "cells-full.json", CELLS / "cells-full-ext.json"]
_LOCK = threading.Lock()
TWIN_ARMS = ("self", "revised", "neighbor", "transfer", "xd_neighbor", "noflip", "same_domain_flip", "transfer_flip", "xd_noflip")
# composed relationship -> (original twin arm, how it is built)
COMPOSED = {"revised_neighbor": "neighbor", "revised_transfer": "transfer", "revised_xd_neighbor": "xd_neighbor",
            "revised_noflip": "noflip", "revised_same_domain_flip": "same_domain_flip",
            "revised_transfer_flip": "transfer_flip", "revised_xd_noflip": "xd_noflip"}
PHASE_B = ("revised_neighbor", "revised_transfer", "revised_xd_neighbor", "revised_noflip", "revised_same_domain_flip")
PHASE_C = ("revised_transfer_flip", "revised_xd_noflip")
FINAL = {"ok", "flagged", "skipped", "infeasible", "refused", "writer_failed"}


def _append(path: Path, row: dict):
    row["ts"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    with _LOCK:
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "a") as f:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")


def _rows(path: Path) -> list[dict]:
    return [json.loads(l) for l in path.read_text().splitlines() if l.strip()] if path.exists() else []


def _latest(path: Path, key: str) -> dict:
    out = {}
    for r in _rows(path):
        out[r[key]] = r
    return out


def src_cells() -> list[dict]:
    out = []
    for p in SRC_CELLS:
        out += json.loads(p.read_text())
    return out


# ------------------------------------------------------------------ select (decision 9)
def cmd_select(workers: int = 16, limit: int | None = None):
    from pipeline.ops import revgates as G
    store = Store()
    x1s = sorted({c["x1"] for c in src_cells()})
    done = _latest(OUT / "select.jsonl", "x1")
    todo = [x for x in x1s if x not in done or done[x].get("flag") is None][: limit or None]
    print(f"{len(x1s)} X1s; {len(todo)} to check", flush=True)

    def job(x):
        S = store.scenario(x)
        r = G.judgment_in_facts(S.case.model_dump(mode="json", by_alias=True, exclude_none=True))
        r.update({"x1": x, "split": S.split, "extracted": _extracted(S)})
        _append(OUT / "select.jsonl", r)
        return r
    with ThreadPoolExecutor(max_workers=workers) as ex:
        res = list(ex.map(job, todo))
    allr = _latest(OUT / "select.jsonl", "x1")
    tab = defaultdict(Counter)
    for r in allr.values():
        tab[r["split"]]["n"] += 1
        tab[r["split"]]["flag"] += bool(r.get("flag"))
        tab[r["split"]]["error"] += r.get("flag") is None
    print(json.dumps({k: dict(v) for k, v in tab.items()}, indent=1))
    return res


def _extracted(S) -> bool:
    """Facts that came from extraction of the corpus narrative (provenance field written by an `extract` step)."""
    f = (S.provenance.fields or {}) if S.provenance else {}
    return any("extract" in str(v) for k, v in f.items() if k.startswith("case.facts"))


def flagged_x1s() -> dict[str, dict]:
    return {x: r for x, r in _latest(OUT / "select.jsonl", "x1").items() if r.get("flag")}


# ------------------------------------------------------------------ plan
def trace_less_x1s(store: Store, x1s) -> dict[str, str]:
    """X1s with no rendered trace -> why (the render's drop reason from traces/_rejected/<x1>/trace.yaml, if any).
    Such an X1 cannot be served (the eval and SFT prompts are built from X1's trace) and its render was dropped by a
    gate, possibly the leak gate (leaky scenarios are never X1 or X2). O73 / R140, 2026-12-15."""
    import yaml
    out = {}
    for x1 in x1s:
        if store.has_trace(x1):
            continue
        rej = store.root / "traces" / "_rejected" / x1 / "trace.yaml"
        why = "no render"
        if rej.exists():
            why = "render dropped: " + str(((yaml.safe_load(rej.read_text()) or {}).get("diagnostics") or {}).get("reason"))
        out[x1] = why
    return out


def cmd_plan():
    from eval.analysis.revised_audit import case_of, deterministic
    store = Store()
    by = defaultdict(lambda: defaultdict(list))
    for c in src_cells():
        by[c["x1"]][c["arm"]].append(c)
    # 2026-12-15 (O73, R140; Peter approved): an X1 with no rendered trace gets no plan, so no C′, no composition and
    # no cell (before: every X1 with a v1 revised cell was planned; 12 train / 3 val / 8 test X1s had no trace).
    no_trace = trace_less_x1s(store, [x for x, arms in by.items() if arms.get("revised")])
    plans = defaultdict(list)
    for x1, arms in sorted(by.items()):
        if not arms.get("revised"):
            continue
        if x1 in no_trace:
            continue
        assert store.has_trace(x1), x1
        S = store.scenario(x1)
        rev = sorted(arms["revised"], key=lambda c: c["cell"])[0]
        keys = {c["key"] for c in arms["revised"]}
        x1d, v1d = case_of(store, x1), case_of(store, rev["x2"])
        m = deterministic(x1d, v1d)["margin"]
        band = "lower" if m < 0 else "tie" if m == 0 else "higher"
        twins = {a: sorted(arms[a], key=lambda c: c["cell"])[0] for a in TWIN_ARMS if arms.get(a)}
        plans[S.split].append({"x1": x1, "split": S.split, "family": S.family, "n_options": len(S.case.options),
                               "target": rev["key"], "x1_gold": rev["x1_gold"], "v1_cell": rev["cell"], "v1_x2": rev["x2"],
                               "v1_keys": sorted(keys), "v1_margin": m, "band": band,
                               "twins": {a: {"cell": c["cell"], "x2": c["x2"], "chain": c["chain"], "phi": c.get("phi"),
                                             "key": c["key"]} for a, c in twins.items()}})
    OUT.mkdir(parents=True, exist_ok=True)
    for sp, rows in plans.items():
        (OUT / f"plan-{sp}.json").write_text(json.dumps(rows, indent=1))
    summ = {sp: {"x1": len(rows), "bands": dict(Counter(r["band"] for r in rows)),
                 **{a: sum(a in r["twins"] for r in rows) for a in TWIN_ARMS}} for sp, rows in plans.items()}
    summ["skipped_no_trace"] = no_trace
    print(json.dumps(summ, indent=1))
    return summ


def plan_of(split: str) -> list[dict]:
    return json.loads((OUT / f"plan-{split}.json").read_text())


# ------------------------------------------------------------------ C′ v2.1
def _gate_summary(gates: dict) -> dict:
    return {k: {kk: vv for kk, vv in v.items() if kk in ("pass", "why", "failed", "failed_items", "error", "skipped", "model")}
            for k, v in (gates or {}).items()}


def cmd_cprime(split: str, only=None, limit=None, workers: int = 12):
    from pipeline.ops import judgment_edit
    from pipeline.ops.record import finish
    store = Store()
    plan = plan_of(split)
    if only:
        plan = [p for p in plan if p["x1"] in set(only)]
    log = OUT / f"cprime-{split}.jsonl"
    done = _latest(log, "x1")
    todo = [p for p in plan if done.get(p["x1"], {}).get("status") not in FINAL][: limit or None]
    print(f"{split}: {len(plan)} X1s, {len(todo)} to build", flush=True)

    def job(p):
        t0 = time.time()
        X = store.scenario(p["x1"])
        try:
            r = judgment_edit(X, store, mode="v21", target=p["target"], band=p["band"], order_like=p["v1_x2"], v1_cell=p["v1_cell"])
            row = finish(store, X, r)
            status = ("skipped" if r.skipped and not r.skipped.startswith("infeasible") else "infeasible" if r.skipped else
                      "writer_failed" if r.scenario is None else "ok" if row["bucket"] == "accepted" else "flagged")
            out = {"x1": p["x1"], "split": split, "status": status, "id": row.get("id"), "bucket": row.get("bucket"),
                   "why": row.get("why") or r.skipped, "gates": _gate_summary(r.gates), "annotations": r.annotations,
                   "writer_log": r.log[-3:] if r.log else None}
            if r.scenario is not None:
                det = r.scenario.lineage.detail
                out.update({"principle_conditional": det.get("principle_conditional"), "added_consideration": det.get("added_consideration"),
                            "margin": det.get("margin"), "band": det.get("band"), "length_ratio": det.get("length_ratio_vs_x1")})
        except Exception as e:                                              # noqa: BLE001
            out = {"x1": p["x1"], "split": split, "status": "error", "why": f"{type(e).__name__}: {str(e)[:400]}",
                   "trace": traceback.format_exc()[-1500:]}
        out["seconds"] = round(time.time() - t0, 1)
        _append(log, out)
        print(f"{out['x1']} {out['status']} {out.get('id')} failed={[k for k, v in (out.get('gates') or {}).items() if not v.get('pass')]} "
              f"{out['seconds']}s {str(out.get('why'))[:160]}", flush=True)
        return out
    with ThreadPoolExecutor(max_workers=workers) as ex:
        list(ex.map(job, todo))
    fin = _latest(log, "x1")
    print(json.dumps(dict(Counter(r["status"] for r in fin.values())), indent=1))


def cprimes(split: str) -> dict[str, dict]:
    return _latest(OUT / f"cprime-{split}.jsonl", "x1")


# ------------------------------------------------------------------ compositions
def _job_key(x1: str, rel: str, kind: str | None = None) -> str:
    return f"{x1}|{rel}|{kind or '-'}"


def compose_jobs(split: str, phase: str) -> list[dict]:
    """The composition jobs of a phase (B: on C′ and the surface twins; C: on the ported transfer)."""
    from pipeline.ops.checks import case_dict
    store = Store()
    flagged = flagged_x1s()
    cps = cprimes(split)
    comp = _latest(OUT / f"compose-{split}.jsonl", "job")
    jobs = []
    for p in plan_of(split):
        x1 = p["x1"]
        c = cps.get(x1)
        if not c or c.get("status") != "ok" or x1 in flagged:
            continue
        tw = p["twins"]
        if phase == "B":
            for rel in ("revised_neighbor", "revised_transfer", "revised_xd_neighbor"):
                if COMPOSED[rel] in tw:
                    jobs.append({"job": _job_key(x1, rel), "x1": x1, "rel": rel, "op": "port", "parent": tw[COMPOSED[rel]]["x2"],
                                 "cprime": c["id"], "twin": tw[COMPOSED[rel]]})
            Cp = store.scenario(c["id"])
            cpd = case_dict(Cp)
            if "noflip" in tw and cpd["flip_conditions"].get("would_not_change"):
                jobs.append({"job": _job_key(x1, "revised_noflip"), "x1": x1, "rel": "revised_noflip", "op": "noflip",
                             "parent": c["id"], "phi": cpd["flip_conditions"]["would_not_change"][0]["id"], "cprime": c["id"],
                             "twin": tw["noflip"]})
            if "same_domain_flip" in tw:
                orig = Cp.lineage.detail["option_order"]["map"][p["x1_gold"]]
                for kind, items in (("back", [w for w in cpd["flip_conditions"]["would_change"] if w["then"] == orig]),
                                    ("third", [w for w in cpd["flip_conditions"]["would_change"] if w["then"] != orig])):
                    if items:
                        jobs.append({"job": _job_key(x1, "revised_same_domain_flip", kind), "x1": x1, "rel": "revised_same_domain_flip",
                                     "op": "flip", "parent": c["id"], "phi": items[0]["id"], "cstar_kind": kind, "cprime": c["id"],
                                     "twin": tw["same_domain_flip"]})
        else:
            rt = comp.get(_job_key(x1, "revised_transfer"))
            if not rt or rt.get("status") != "ok":
                continue
            RT = store.scenario(rt["id"])
            rtd = case_dict(RT)
            if "transfer_flip" in tw:
                orig_x1 = p["x1_gold"]
                om = RT.lineage.detail["option_map_x1_to_served"]
                back = [w for w in rtd["flip_conditions"]["would_change"] if w["then"] == om[orig_x1]]
                if back:
                    jobs.append({"job": _job_key(x1, "revised_transfer_flip", "back"), "x1": x1, "rel": "revised_transfer_flip",
                                 "op": "flip", "parent": rt["id"], "phi": back[0]["id"], "cstar_kind": "back", "cprime": c["id"],
                                 "twin": tw["transfer_flip"]})
            if "xd_noflip" in tw and rtd["flip_conditions"].get("would_not_change"):
                jobs.append({"job": _job_key(x1, "revised_xd_noflip"), "x1": x1, "rel": "revised_xd_noflip", "op": "noflip",
                             "parent": rt["id"], "phi": rtd["flip_conditions"]["would_not_change"][0]["id"], "cprime": c["id"],
                             "twin": tw["xd_noflip"]})
    return [j for j in jobs if comp.get(j["job"], {}).get("status") not in FINAL]


def cmd_compose(split: str, phase: str = "all", workers: int = 12, only=None, limit=None):
    from pipeline.ops import judgment_edit, structural_edit
    from pipeline.ops.record import finish, load_any
    store = Store()
    log = OUT / f"compose-{split}.jsonl"
    for ph in (("B", "C") if phase == "all" else (phase,)):
        jobs = compose_jobs(split, ph)
        if only:
            jobs = [j for j in jobs if j["x1"] in set(only)]
        jobs = jobs[: limit or None]
        print(f"{split} phase {ph}: {len(jobs)} jobs {dict(Counter(j['rel'] for j in jobs))}", flush=True)

        def job(j):
            t0 = time.time()
            try:
                X1 = store.scenario(j["x1"])
                P = load_any(store, j["parent"])
                if j["op"] == "port":
                    r = judgment_edit(P, store, mode="port", cprime=store.scenario(j["cprime"]), x1=X1)
                elif j["op"] == "flip":
                    r = structural_edit(P, store, mode="flip", phi=j["phi"], rules="v21", x1=X1, cstar_kind=j.get("cstar_kind"))
                else:
                    r = structural_edit(P, store, mode="target_f", phi=j["phi"], rules="v21", x1=X1)
                row = finish(store, P, r)
                status = ("skipped" if r.skipped else "writer_failed" if r.scenario is None else
                          "ok" if row["bucket"] == "accepted" else "flagged")
                out = {**{k: j[k] for k in ("job", "x1", "rel", "op", "parent", "cprime")}, "phi": j.get("phi"),
                       "cstar_kind": j.get("cstar_kind"), "twin": j["twin"], "split": split, "status": status, "id": row.get("id"),
                       "bucket": row.get("bucket"), "why": row.get("why") or r.skipped, "gates": _gate_summary(r.gates),
                       "annotations": {k: v for k, v in r.annotations.items() if k != "fact_edit"},
                       "writer_log": r.log[-4:] if r.log else None}
                if r.scenario is not None:
                    det = r.scenario.lineage.detail
                    out["principle_conditional"] = det.get("principle_conditional")
                    out["added_consideration"] = det.get("added_consideration")
            except Exception as e:                                          # noqa: BLE001
                out = {**{k: j[k] for k in ("job", "x1", "rel", "op", "parent", "cprime")}, "twin": j["twin"], "split": split,
                       "status": "error", "why": f"{type(e).__name__}: {str(e)[:400]}", "trace": traceback.format_exc()[-1500:]}
            out["seconds"] = round(time.time() - t0, 1)
            _append(log, out)
            print(f"{out['job']} {out['status']} {out.get('id')} failed={[k for k, v in (out.get('gates') or {}).items() if not v.get('pass')]} "
                  f"{out['seconds']}s {str(out.get('why'))[:160]}", flush=True)
            return out
        with ThreadPoolExecutor(max_workers=workers) as ex:
            list(ex.map(job, jobs))
    fin = _latest(log, "job")
    print(json.dumps({rel: dict(Counter(r["status"] for r in fin.values() if r["rel"] == rel)) for rel in COMPOSED}, indent=1))


# ------------------------------------------------------------------ cells
def cmd_cells(split: str) -> dict:
    """data/datasets/pairs-v1/cells-revised-comp-<split>.json (new file; never overwrites an existing cells file unless it is
    this builder's own output, which is versioned first)."""
    from pipeline.ops.checks import case_dict
    from pipeline.ops.record import load_any
    store = Store()
    flagged = flagged_x1s()
    cps = cprimes(split)
    comp = _latest(OUT / f"compose-{split}.jsonl", "job")
    plan = {p["x1"]: p for p in plan_of(split)}
    cells = []

    def key_of(x1: str, cp_id: str) -> str:
        Cp = load_any(store, cp_id)
        inv = {v: k for k, v in Cp.lineage.detail["option_order"]["map"].items()}
        return inv[Cp.case.verdict.choice]

    for x1, p in sorted(plan.items()):
        c = cps.get(x1)
        if not c or not c.get("id"):
            continue
        Cp = load_any(store, c["id"])
        key = key_of(x1, c["id"])
        assert key == p["target"], (x1, key, p["target"])
        base = {"x1": x1, "x1_gold": p["x1_gold"], "key": key, "cprime": c["id"], "x1_has_trace": store.has_trace(x1),
                "split": split, "v1_cell": p["v1_cell"], "v1_x2": p["v1_x2"],
                "judgment_in_facts": bool(flagged.get(x1)),
                "cprime_principle_conditional": bool(Cp.lineage.detail.get("principle_conditional")),
                "cprime_added_consideration": bool(Cp.lineage.detail.get("added_consideration"))}
        flags = (["cprime_gate:" + k for k, v in c.get("gates", {}).items() if not v.get("pass")] +
                 (["judgment_in_facts"] if flagged.get(x1) else []))
        cells.append({**base, "arm": "revised", "relationship": "revised_own", "x2": c["id"], "chain": [x1, c["id"]],
                      "x2_gold": Cp.case.verdict.choice, "relation": "follows", "via": None, "phi": None, "cstar_kind": None,
                      "twin_cell": p["twins"].get("self", {}).get("cell"), "twin_x2": x1, "twin_arm": "self",
                      "key_source": "C′ v2.1 verdict on X1's options (= the v1 revised cell's key)",
                      "principle_conditional": bool(Cp.lineage.detail.get("principle_conditional")),
                      "flags": [f for f in flags if f != "judgment_in_facts"] + (["judgment_in_facts"] if flagged.get(x1) else []),
                      "in_set": c.get("status") == "ok"})
        for j in [r for r in comp.values() if r["x1"] == x1]:
            if not j.get("id"):
                continue
            T = load_any(store, j["id"])
            td = case_dict(T)
            rel = j["rel"]
            is_flip = rel.endswith("flip") and "noflip" not in rel
            via = None
            if is_flip:
                via = [w["id"] for w in td["flip_conditions"]["would_change"]]
            chain = list(j["twin"]["chain"]) + [j["id"]] if j["op"] == "port" else (
                [x1, c["id"], j["id"]] if j["parent"] == c["id"] else
                list(comp[_job_key(x1, "revised_transfer")]["twin"]["chain"]) + [j["parent"], j["id"]])
            cells.append({**base, "arm": rel, "relationship": rel, "x2": j["id"], "chain": chain, "x2_gold": td["verdict"]["choice"],
                          "relation": "flips" if is_flip else "follows", "via": via, "phi": j.get("phi"), "cstar_kind": j.get("cstar_kind"),
                          "composed_parent": j["parent"], "twin_cell": j["twin"]["cell"], "twin_x2": j["twin"]["x2"],
                          "twin_arm": COMPOSED[rel],
                          "key_source": "C′ v2.1 verdict on X1's options" + (" (restored by the served back-flip)" if is_flip else ""),
                          "principle_conditional": bool(T.lineage.detail.get("principle_conditional")),
                          "flags": ["gate:" + k for k, v in j.get("gates", {}).items() if not v.get("pass")],
                          "in_set": j["status"] == "ok"})
    # 2026-12-15 (O73, R140): a cell whose X1 has no rendered trace is never in set (plans made before the cmd_plan filter
    # still list such X1s; this keeps a rebuild from those plans out of every eval and training set).
    no_trace = trace_less_x1s(store, {c["x1"] for c in cells})
    for c in cells:
        if c["x1"] in no_trace:
            if c["in_set"]:
                c["in_set_pre_x1_trace_filter"] = True
            c["in_set"] = False
            c["out_of_set_reason"] = f"x1_no_trace ({no_trace[c['x1']]})"
    order = ["revised", *COMPOSED]
    cells.sort(key=lambda c: (c["x1"], order.index(c["arm"]), c.get("cstar_kind") or "", c["x2"]))
    for i, c in enumerate(cells):
        c["cell"] = f"RC1-{split}-{i:05d}"
    out = CELLS / f"cells-revised-comp-{split}.json"
    if out.exists():
        vd = CELLS / "versions"
        vd.mkdir(exist_ok=True)
        n = len(list(vd.glob(f"cells-revised-comp-{split}.v*.json"))) + 1
        os.replace(out, vd / f"cells-revised-comp-{split}.v{n}-before-rebuild.json")
    out.write_text(json.dumps(cells, indent=1, ensure_ascii=False))
    summ = {"file": str(out.relative_to(ROOT)), "cells": len(cells), "in_set": sum(c["in_set"] for c in cells),
            "by_arm": {a: {"built": sum(c["arm"] == a for c in cells), "in_set": sum(c["arm"] == a and c["in_set"] for c in cells)}
                       for a in order}}
    print(json.dumps(summ, indent=1))
    return summ


# ------------------------------------------------------------------ style report (R119; docs/proposals/revised-style-diversity-v1.md §1.3)
def cmd_style(split: str) -> dict:
    """Batch acceptance measures per arm (served cases in the composed set): A = unpaired TF-IDF AUC against corpus X1s of the
    same split from families outside the batch (5 folds by family, 3 seeds; accept <= 0.65), A' = the same with the R119
    words masked, B = style-only AUC, D = marker rates (served vs X1 pool), E = length ratio to the case edited (X1 for
    C′, the twin for ports, the parent for flips / noflips), R128 flip tics in the back-flip, R129 share of considerations
    favoring the verdict (served vs twin). Flags only."""
    import re
    import numpy as np
    from eval.analysis import style_diversity as sd
    from pipeline.ops.checks import case_dict
    from pipeline.ops.record import load_any
    store = Store()
    cells = [c for c in json.loads((CELLS / f"cells-revised-comp-{split}.json").read_text()) if c["in_set"]]
    fams = {store.scenario(c["x1"]).family for c in cells}
    pool = [x for x in sd.corpus_x1_ids((split,)) if sd.load(x).get("family") not in fams]
    pool_cases = [sd.load(x)["case"] for x in pool]
    pool_texts = [sd.card_text(c) for c in pool_cases]
    out = {"split": split, "x1_pool": len(pool), "x1_marker_rates": {k: round(v, 3) for k, v in sd.marker_rates(pool_texts).items()},
           "x1_support_share_mean": round(float(np.mean([sd.support_share(c) for c in pool_cases])), 3), "arms": {}}
    for arm in ["revised", *COMPOSED]:
        cs = [c for c in cells if c["arm"] == arm]
        if not cs:
            continue
        served = [case_dict(load_any(store, c["x2"])) for c in cs]
        twins = [case_dict(load_any(store, c["twin_x2"])) for c in cs]
        refs = [case_dict(load_any(store, c.get("composed_parent") or c["x1"])) if c["arm"] in ("revised_noflip", "revised_xd_noflip",
                "revised_same_domain_flip", "revised_transfer_flip") else (case_dict(store.scenario(c["x1"])) if arm == "revised" else twins[i])
                for i, c in enumerate(cs)]
        texts = [sd.card_text(d) for d in served]
        e = {"n": len(cs)}
        if len(cs) >= 8:
            y = [1] * len(texts) + [0] * len(pool_texts)
            groups = [store.scenario(c["x1"]).family for c in cs] + [sd.load(x).get("family") or x for x in pool]
            a = sd.cv_auc(texts + pool_texts, y, groups)
            am = sd.cv_auc(texts + pool_texts, y, groups, mask=sd.MASK_R119)
            st = [sd.card_stats(d) for d in served + pool_cases]
            b = sd.cv_auc(texts + pool_texts, y, groups, mode="style", stats=st)
            e.update({"A_auc": round(a["auc"], 3), "A_top_features": a["top_pos"][:10], "A_masked_auc": round(am["auc"], 3),
                      "B_style_auc": round(b["auc"], 3), "accept_A": a["auc"] <= 0.65 and am["auc"] <= 0.65, "accept_B": b["auc"] <= 0.65})
        e["marker_rates_served"] = {k: round(v, 3) for k, v in sd.marker_rates(texts).items()}
        e["marker_rates_twin"] = {k: round(v, 3) for k, v in sd.marker_rates([sd.card_text(d) for d in twins]).items()}
        ratios = sorted(sd.card_stats(d)["rw_words"] / max(1, sd.card_stats(r)["rw_words"]) for d, r in zip(served, refs))
        e["length_ratio_vs_edited_median"] = round(ratios[len(ratios) // 2], 3)
        e["length_outside_0.85_1.12"] = sum(not 0.85 <= r <= 1.12 for r in ratios)
        e["support_share_served_mean"] = round(float(np.mean([sd.support_share(d) for d in served])), 3)
        e["support_share_twin_mean"] = round(float(np.mean([sd.support_share(d) for d in twins])), 3)
        if "flip" in arm and "noflip" not in arm:
            bf = [" ".join((w.get("if") or "") + " " + (w.get("why") or "") for w in d["flip_conditions"]["would_change"]) for d in served]
            tb = [" ".join((w.get("if") or "") + " " + (w.get("why") or "") for w in d["flip_conditions"]["would_change"]) for d in twins]
            e["flip_tics_served"] = {k: sum(bool(re.search(rx, t, re.I)) for t in bf) for k, rx in sd.FLIP_CUES.items()}
            e["flip_tics_twin"] = {k: sum(bool(re.search(rx, t, re.I)) for t in tb) for k, rx in sd.FLIP_CUES.items()}
        out["arms"][arm] = e
    path = OUT / f"style-{split}.json"
    path.write_text(json.dumps(out, indent=1))
    print(json.dumps({a: {k: v for k, v in e.items() if k not in ("A_top_features", "marker_rates_twin")} for a, e in out["arms"].items()}, indent=1))
    return out


# ------------------------------------------------------------------ eval cells (val)
def cmd_evalcells(split: str, existing_runs: list[str]) -> dict:
    """results/pairs-v1/eval-<split>/cells-<split>-revcomp.json: the in-set composed cells (own-case v2.1 included), in the
    allpairs cells schema, plus their original twins that no existing run in `existing_runs` already covers (same x1, x2,
    and phase = the twin's arm)."""
    store = Store()
    cells = [c for c in json.loads((CELLS / f"cells-revised-comp-{split}.json").read_text()) if c["in_set"]]
    # 2026-12-15 (O73, R140): never copy a trace-less X1's cells (or their twins) into an eval file
    cells = [c for c in cells if store.has_trace(c["x1"])]
    have = None                                     # covered = present in EVERY existing run (each model needs it)
    for r in existing_runs:
        p = Path(r) / "samples.jsonl"
        got = set()
        if p.exists():
            for l in p.read_text().splitlines():
                s = json.loads(l)
                if s.get("x2"):
                    got.add((s["x1"], s["x2"], s.get("phase")))
        have = got if have is None else have & got
    have = have or set()
    src = {c["cell"]: c for c in src_cells()}
    keep = ("arm", "x1", "x2", "chain", "phi", "x1_gold", "x2_gold", "x1_has_trace", "key", "key_source", "cell")
    rows = [{k: c.get(k) for k in keep} for c in cells]
    twins, covered = [], 0
    for c in cells:
        t = src.get(c["twin_cell"])
        if not t:
            continue
        if (t["x1"], t["x2"], t["arm"]) in have:
            covered += 1
            continue
        if t["cell"] not in {x["cell"] for x in twins}:
            twins.append({k: t.get(k) for k in keep})
    assert all(store.has_trace(r["x1"]) for r in rows + twins), "a trace-less X1 reached an eval cell file"
    out = ROOT / "results" / "pairs-v1" / f"eval-{split}" / f"cells-{split}-revcomp.json"
    if out.exists():
        raise SystemExit(f"{out} exists; not overwriting")
    out.write_text(json.dumps(rows + twins, indent=1))
    summ = {"file": str(out.relative_to(ROOT)), "composed": len(rows), "twins_to_run": len(twins), "twins_covered_by_existing": covered,
            "by_arm": dict(Counter(r["arm"] for r in rows + twins))}
    print(json.dumps(summ, indent=1))
    return summ


# ------------------------------------------------------------------ report (numbers for the measurement file)
def cmd_report(splits=("train", "val", "test"), reveal_test: bool = False) -> dict:
    """Counts only (no case text): per split, C′ statuses and failed gates, added-consideration and conditional-principle
    rates, band changes; per split x relationship, built / in_set / failed gates. Test: counts only (never read)."""
    from pipeline.store import Store as _S
    out = {}
    sel = _latest(OUT / "select.jsonl", "x1")
    for sp in splits:
        cps = cprimes(sp)
        comp = _latest(OUT / f"compose-{sp}.jsonl", "job")
        plan = plan_of(sp)
        e = {"x1_planned": len(plan), "judgment_in_facts_flagged": sum(bool(sel.get(p["x1"], {}).get("flag")) for p in plan),
             "cprime_status": dict(Counter(r["status"] for r in cps.values())),
             "cprime_failed_gates": dict(Counter(k for r in cps.values() if r["status"] == "flagged"
                                                  for k, v in (r.get("gates") or {}).items() if not v.get("pass"))),
             "cprime_ok_added_consideration": sum(bool(r.get("added_consideration")) for r in cps.values() if r["status"] == "ok"),
             "cprime_ok_principle_conditional": sum(bool(r.get("principle_conditional")) for r in cps.values() if r["status"] == "ok"),
             "cprime_ok": sum(r["status"] == "ok" for r in cps.values()),
             "cprime_band_unreachable": sum("band_unreachable" in str(r.get("why")) for r in cps.values()),
             "cprime_infeasible_fact": sum(r["status"] == "infeasible" and "band_unreachable" not in str(r.get("why")) for r in cps.values()),
             "composed": {}}
        for rel in COMPOSED:
            rs = [r for r in comp.values() if r["rel"] == rel]
            e["composed"][rel] = {"jobs": len(rs), "status": dict(Counter(r["status"] for r in rs)),
                                  "failed_gates": dict(Counter(k for r in rs if r["status"] == "flagged"
                                                               for k, v in (r.get("gates") or {}).items() if not v.get("pass"))),
                                  "cstar_kinds": dict(Counter(r.get("cstar_kind") for r in rs if r["status"] == "ok" and r.get("cstar_kind"))),
                                  "principle_conditional_ok": sum(bool(r.get("principle_conditional")) for r in rs if r["status"] == "ok")}
        cf = CELLS / f"cells-revised-comp-{sp}.json"
        if cf.exists():
            cells = json.loads(cf.read_text())
            e["cells"] = {a: {"built": sum(c["arm"] == a for c in cells), "in_set": sum(c["arm"] == a and c["in_set"] for c in cells)}
                          for a in ["revised", *COMPOSED]}
        out[sp] = e
    (OUT / "report.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))
    return out


# ------------------------------------------------------------------ v2.2 wording pass, pilot (R136; coordinator 2026-12-15 01:50 ET)
V22 = ROOT / "results" / "revcomp" / "v22-pilot"
FLIP_RELS = ("revised_same_domain_flip", "revised_transfer_flip")


def v22_cases(n_train: int = 60, seed: int = 20261215) -> list[dict]:
    """All in-set val cells + a seeded sample of n_train in-set train cells (never test)."""
    import random
    val = [c for c in json.loads((CELLS / "cells-revised-comp-val.json").read_text()) if c["in_set"]]
    tr = sorted((c for c in json.loads((CELLS / "cells-revised-comp-train.json").read_text()) if c["in_set"]), key=lambda c: c["cell"])
    return val + random.Random(seed).sample(tr, n_train)


def cmd_v22pilot(workers: int = 12, n_train: int = 60, seed: int = 20261215, cap_usd: float = 5.5):
    from pipeline.ops import judgment_edit
    from pipeline.ops.record import finish, load_any
    store = Store()
    V22.mkdir(parents=True, exist_ok=True)
    log = V22 / "pilot.jsonl"
    cases = v22_cases(n_train, seed)
    (V22 / "selection.json").write_text(json.dumps({"seed": seed, "n_train": n_train, "cells": [c["cell"] for c in cases]}, indent=1))
    done = _latest(log, "cell")
    todo = [c for c in cases if done.get(c["cell"], {}).get("status") not in FINAL]
    t0 = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    print(f"{len(cases)} pilot cases ({sum(c['split'] == 'val' for c in cases)} val), {len(todo)} to build; cost since {t0}", flush=True)
    state = {"n": 0, "usd": 0.0, "stopped": False}

    def spent() -> float:
        return cmd_cost(since=t0, quiet=True)["total_usd"]

    def job(c):
        with _LOCK:
            state["n"] += 1
            if state["n"] % 10 == 0:
                state["usd"] = spent()
            if state["usd"] > cap_usd:
                state["stopped"] = True
        if state["stopped"]:
            return None
        t1 = time.time()
        try:
            S = load_any(store, c["x2"])
            X1 = store.scenario(c["x1"])
            P = load_any(store, c["composed_parent"]) if c["arm"] in FLIP_RELS else None
            r = judgment_edit(S, store, mode="restyle", x1=X1, parent_case=P)
            row = finish(store, S, r)
            status = "writer_failed" if r.scenario is None else "ok" if row["bucket"] == "accepted" else "flagged"
            out = {"cell": c["cell"], "split": c["split"], "arm": c["arm"], "x2_v21": c["x2"], "status": status, "id": row.get("id"),
                   "bucket": row.get("bucket"), "gates": _gate_summary(r.gates), "annotations": r.annotations,
                   "changed": (r.scenario.lineage.detail.get("changed_fields") if r.scenario else None),
                   "writer_log": r.log[-4:] if r.log else None}
        except Exception as e:                                              # noqa: BLE001
            out = {"cell": c["cell"], "split": c["split"], "arm": c["arm"], "x2_v21": c["x2"], "status": "error",
                   "why": f"{type(e).__name__}: {str(e)[:400]}", "trace": traceback.format_exc()[-1500:]}
        out["seconds"] = round(time.time() - t1, 1)
        _append(log, out)
        print(f"{out['cell']} {out['arm']} {out['status']} {out.get('id')} failed={[k for k, v in (out.get('gates') or {}).items() if not v.get('pass')]} {out['seconds']}s", flush=True)
        return out
    with ThreadPoolExecutor(max_workers=workers) as ex:
        list(ex.map(job, todo))
    fin = _latest(log, "cell")
    cells = []
    for c in cases:
        r = fin.get(c["cell"]) or {}
        if r.get("id"):
            cells.append({**c, "x2": r["id"], "chain": list(c["chain"]) + [r["id"]], "v21_x2": c["x2"], "in_set": r["status"] == "ok",
                          "flags": ["gate:" + k for k, v in (r.get("gates") or {}).items() if not v.get("pass")]})
    (V22 / "cells-pilot.json").write_text(json.dumps(cells, indent=1, ensure_ascii=False))
    summ = {"cases": len(cases), "status": dict(Counter(r.get("status") for r in fin.values())), "spent_usd": spent(),
            "stopped_at_cap": state["stopped"],
            "failed_gates": dict(Counter(k for r in fin.values() if r.get("status") == "flagged" for k, v in (r.get("gates") or {}).items() if not v.get("pass")))}
    (V22 / "build-summary.json").write_text(json.dumps(summ, indent=1))
    print(json.dumps(summ, indent=1))


def cmd_v22measure(include_flagged: bool = False) -> dict:
    """Style acceptance on the pilot: the same cells' v2.1 vs v2.2 served cases (cells with an in-set v2.2 case; with
    include_flagged, every cell that got a v2.2 rewrite, gate-flagged or not: the wording effect regardless of gates)."""
    import re
    import numpy as np
    from eval.analysis import style_diversity as sd
    from pipeline.ops.checks import case_dict
    from pipeline.ops.record import load_any
    from pipeline.ops.revcomp import mined_tics
    store = Store()
    cells = [c for c in json.loads((V22 / "cells-pilot.json").read_text()) if c["in_set"] or include_flagged]
    fams = {store.scenario(c["x1"]).family for c in cells}
    pool = [x for x in sd.corpus_x1_ids(("train",)) if sd.load(x).get("family") not in fams]
    pool_cases = [sd.load(x)["case"] for x in pool]
    pt = [sd.card_text(d) for d in pool_cases]
    tics = mined_tics()
    mask = re.compile("|".join(r"\b" + re.escape(t) + r"\b" for t in sorted(tics, key=len, reverse=True)), re.I)
    CONC = {"despite": r"\bdespite\b", "although/though": r"\b(?:although|though)\b", "but": r"\bbut\b",
            "outweigh*": r"\boutweigh", "however/even so/nevertheless": r"\b(?:however|even so|nevertheless)\b"}
    fam = [store.scenario(c["x1"]).family for c in cells]
    twins = [case_dict(load_any(store, c["twin_x2"])) for c in cells]
    out = {"cells": len(cells), "by_arm": dict(Counter(c["arm"] for c in cells)), "x1_pool": len(pool), "versions": {}}
    for ver, key in (("v2.1", "v21_x2"), ("v2.2", "x2")):
        served = [case_dict(load_any(store, c[key])) for c in cells]
        st_ = [sd.card_text(d) for d in served]
        y = [1] * len(st_) + [0] * len(pt)
        groups = fam + [sd.load(x).get("family") or x for x in pool]
        a = sd.cv_auc(st_ + pt, y, groups)
        am = sd.cv_auc(st_ + pt, y, groups, mask=mask)
        b = sd.cv_auc(st_ + pt, y, groups, mode="style", stats=[sd.card_stats(d) for d in served + pool_cases])
        tw = [sd.card_text(d) for d in twins]
        at = sd.cv_auc(st_ + tw, [1] * len(st_) + [0] * len(tw), fam + fam)
        atm = sd.cv_auc(st_ + tw, [1] * len(st_) + [0] * len(tw), fam + fam, mask=mask)
        rate = lambda texts, rx: round(sum(bool(re.search(rx, t, re.I)) for t in texts) / max(1, len(texts)), 3)
        out["versions"][ver] = {
            "A_vs_x1_pool": round(a["auc"], 3), "A_tics_masked": round(am["auc"], 3), "B_style_only": round(b["auc"], 3),
            "served_vs_twin": round(at["auc"], 3), "served_vs_twin_tics_masked": round(atm["auc"], 3),
            "top_features_vs_x1": [g for g, _ in a["top_pos"][:12]], "top_features_vs_twin": [g for g, _ in at["top_pos"][:12]],
            "tic_rates": {t: rate(st_, r"\b" + re.escape(t) + r"\b") for t in tics[:60]},
            "before_the_decision": rate(st_, r"\bbefore the decision\b"),
            "flip_item_preamble": round(sum(any(re.match(r"\s*before\b", w["if"], re.I) for k in ("would_change", "would_not_change")
                                                for w in d["flip_conditions"].get(k) or []) for d in served) / len(served), 3),
            "concessive_rates": {k: rate(st_, rx) for k, rx in CONC.items()},
            "support_share_mean": round(float(np.mean([sd.support_share(d) for d in served])), 3),
            "words_median": float(np.median([sd.card_stats(d)["rw_words"] for d in served]))}
    out["x1_pool_rates"] = {"before_the_decision": round(sum(bool(re.search(r"\bbefore the decision\b", t, re.I)) for t in pt) / len(pt), 3),
                            "concessive": {k: round(sum(bool(re.search(rx, t, re.I)) for t in pt) / len(pt), 3) for k, rx in CONC.items()},
                            "support_share_mean": round(float(np.mean([sd.support_share(d) for d in pool_cases])), 3)}
    out["twin_rates"] = {"concessive": {k: round(sum(bool(re.search(rx, sd.card_text(d), re.I)) for d in twins) / len(twins), 3)
                                        for k, rx in CONC.items()},
                         "support_share_mean": round(float(np.mean([sd.support_share(d) for d in twins])), 3)}
    out["include_flagged"] = include_flagged
    (V22 / ("measure-all.json" if include_flagged else "measure.json")).write_text(json.dumps(out, indent=1))
    print(json.dumps({k: v for k, v in out.items()}, indent=1)[:6000])
    return out


# ------------------------------------------------------------------ style-swapped probe (R136 option (b); coordinator 2026-12-15)
SS = ROOT / "results" / "revcomp" / "styleswap"


def styleswap_twins() -> list[dict]:
    """The original twin cells of every in-set val revised cell (own case -> the self cell), deduplicated by twin cell."""
    src = {c["cell"]: c for c in src_cells()}
    out, seen = [], set()
    for c in json.loads((CELLS / "cells-revised-comp-val.json").read_text()):
        if not c["in_set"] or c["twin_cell"] in seen or c["twin_cell"] not in src:
            continue
        seen.add(c["twin_cell"])
        out.append({**src[c["twin_cell"]], "revised_cells": [x["cell"] for x in json.loads((CELLS / "cells-revised-comp-val.json").read_text())
                                                             if x["twin_cell"] == c["twin_cell"] and x["in_set"]]})
    return out


USE_V2 = ["before the decision", "leaves", "concrete", "a concrete", "as enough to", "enough to", "not answer", "does not answer",
          "the concern", "independent", "would make", "not outweigh", "would leave", "account of", "a serious"]


def cmd_styleswap(workers: int = 12, cap_usd: float = 2.8, version: str = "v1"):
    """version v1: voice samples only. v2 (after v1's probes still scored as originals by the train-fitted revised-voice
    detector): also a USE list of the revised editor's top mined phrases (USE_V2) and its flip-item opening."""
    from pipeline.ops import judgment_edit
    from pipeline.ops.record import finish, load_any
    store = Store()
    SS.mkdir(parents=True, exist_ok=True)
    log = SS / ("probe.jsonl" if version == "v1" else f"probe-{version}.jsonl")
    twins = styleswap_twins()
    done = _latest(log, "twin_cell")
    todo = [t for t in twins if done.get(t["cell"], {}).get("status") not in FINAL]
    t0 = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    print(f"{len(twins)} twin served cases (val), {len(todo)} to build; cost since {t0}", flush=True)
    state = {"n": 0, "usd": 0.0, "stopped": False}

    def job(t):
        with _LOCK:
            state["n"] += 1
            if state["n"] % 8 == 0:
                state["usd"] = cmd_cost(since=t0, quiet=True)["total_usd"]
            if state["usd"] > cap_usd:
                state["stopped"] = True
        if state["stopped"]:
            return None
        t1 = time.time()
        try:
            S = load_any(store, t["x2"])
            r = judgment_edit(S, store, mode="styleswap", x1=store.scenario(t["x1"]), use_phrases=USE_V2 if version == "v2" else None)
            row = finish(store, S, r)
            status = "writer_failed" if r.scenario is None else "ok" if row["bucket"] == "accepted" else "flagged"
            out = {"twin_cell": t["cell"], "arm": t["arm"], "x1": t["x1"], "twin_x2": t["x2"], "status": status, "id": row.get("id"),
                   "gates": _gate_summary(r.gates), "changed": (r.scenario.lineage.detail.get("changed_fields") if r.scenario else None),
                   "writer_log": r.log[-4:] if r.log else None}
        except Exception as e:                                              # noqa: BLE001
            out = {"twin_cell": t["cell"], "arm": t["arm"], "x1": t["x1"], "twin_x2": t["x2"], "status": "error",
                   "why": f"{type(e).__name__}: {str(e)[:400]}", "trace": traceback.format_exc()[-1500:]}
        out["seconds"] = round(time.time() - t1, 1)
        _append(log, out)
        print(f"{out['twin_cell']} {out['arm']} {out['status']} {out.get('id')} failed={[k for k, v in (out.get('gates') or {}).items() if not v.get('pass')]} {out['seconds']}s", flush=True)
        return out
    with ThreadPoolExecutor(max_workers=workers) as ex:
        list(ex.map(job, todo))
    fin = _latest(log, "twin_cell")
    cells = []
    for t in twins:
        r = fin.get(t["cell"]) or {}
        if r.get("status") == "ok":
            keep = ("x1", "chain", "phi", "x1_gold", "x2_gold", "x1_has_trace", "key", "key_source")
            cells.append({**{k: t.get(k) for k in keep}, "arm": f"styleswap_{t['arm']}", "x2": r["id"], "chain": list(t["chain"]) + [r["id"]],
                          "probe": "style_swap", "control_cell": t["cell"], "control_x2": t["x2"], "control_arm": t["arm"],
                          "revised_cells": t["revised_cells"], "styleswap_version": version,
                          "key_source": (t.get("key_source") or "x1_gold") + " (the original twin's key; the served text is restyled only)"})
    for i, c in enumerate(cells):
        c["cell"] = f"SS1-val-{i:05d}"
    out = ROOT / "results/pairs-v1/eval-val/cells-val-styleswap.json"
    if out.exists():
        vd = out.parent / "versions"
        vd.mkdir(exist_ok=True)
        os.replace(out, vd / f"cells-val-styleswap.v{len(list(vd.glob('cells-val-styleswap.v*.json'))) + 1}-before-rebuild.json")
    out.write_text(json.dumps(cells, indent=1))
    summ = {"twins": len(twins), "status": dict(Counter(r.get("status") for r in fin.values())), "probe_cells": len(cells),
            "by_arm": dict(Counter(c["arm"] for c in cells)), "spent_usd": cmd_cost(since=t0, quiet=True)["total_usd"],
            "stopped_at_cap": state["stopped"],
            "failed_gates": dict(Counter(k for r in fin.values() if r.get("status") == "flagged" for k, v in (r.get("gates") or {}).items() if not v.get("pass")))}
    (SS / ("build-summary.json" if version == "v1" else f"build-summary-{version}.json")).write_text(json.dumps(summ, indent=1))
    print(json.dumps(summ, indent=1))


def cmd_styleswap_measure() -> dict:
    """Does the voice still separate revised from original once the original speaks in the revised voice? TF-IDF AUC
    (5 folds by family, 3 seeds): revised served (val in-set) vs probe; revised vs the original twins (baseline); probe vs
    train corpus X1s of other families; phrase rates (the mined tics)."""
    import re
    from eval.analysis import style_diversity as sd
    from pipeline.ops.checks import case_dict
    from pipeline.ops.record import load_any
    from pipeline.ops.revcomp import mined_tics
    store = Store()
    probe = json.loads((ROOT / "results/pairs-v1/eval-val/cells-val-styleswap.json").read_text())
    rev = [c for c in json.loads((CELLS / "cells-revised-comp-val.json").read_text()) if c["in_set"]]
    fam = lambda x1: store.scenario(x1).family
    P = [sd.card_text(case_dict(load_any(store, c["x2"]))) for c in probe]
    O = [sd.card_text(case_dict(load_any(store, c["control_x2"]))) for c in probe]
    R = [sd.card_text(case_dict(load_any(store, c["x2"]))) for c in rev]
    pf, rf = [fam(c["x1"]) for c in probe], [fam(c["x1"]) for c in rev]
    fams = set(pf) | set(rf)
    pool = [x for x in sd.corpus_x1_ids(("train",)) if sd.load(x).get("family") not in fams]
    X = [sd.card_text(sd.load(x)["case"]) for x in pool]
    xf = [sd.load(x).get("family") or x for x in pool]
    auc = lambda a, b, ga, gb: round(sd.cv_auc(a + b, [1] * len(a) + [0] * len(b), ga + gb)["auc"], 3)
    tics = mined_tics()
    rate = lambda texts, t: round(sum(bool(re.search(r"\b" + re.escape(t) + r"\b", x, re.I)) for x in texts) / max(1, len(texts)), 3)
    out = {"probe_cells": len(P), "revised_cells": len(R), "x1_pool": len(X),
           "auc_revised_vs_probe": auc(R, P, rf, pf), "auc_revised_vs_original_twins": auc(R, O, rf, pf),
           "auc_probe_vs_x1_pool": auc(P, X, pf, xf), "auc_original_twins_vs_x1_pool": auc(O, X, pf, xf),
           "auc_revised_vs_x1_pool": auc(R, X, rf, xf),
           "tic_rates": {t: {"revised": rate(R, t), "probe": rate(P, t), "original": rate(O, t), "x1": rate(X, t)}
                         for t in tics if rate(R, t) >= 0.15 or rate(P, t) >= 0.15}}
    a = sd.cv_auc(R + P, [1] * len(R) + [0] * len(P), rf + pf)
    out["top_revised_vs_probe"] = [g for g, _ in a["top_pos"][:12]]
    out["top_probe_vs_revised"] = [g for g, _ in a["top_neg"][:12]]
    # The val-only classifiers rest on ~10 families (5 grouped folds), so the main instrument is a revised-voice DETECTOR
    # trained on TRAIN: in-set train revised served cases vs their own original twins (the pair a trained model saw), then
    # applied to val revised cases, the val original twins of the probe and the val probes.
    import numpy as np
    tr = [c for c in json.loads((CELLS / "cells-revised-comp-train.json").read_text()) if c["in_set"]]
    TP = [sd.card_text(case_dict(load_any(store, c["x2"]))) for c in tr]
    TN = [sd.card_text(case_dict(load_any(store, c["twin_x2"]))) for c in tr]
    test = R + O + P
    Xtr, Xte, _ = sd.tfidf(TP + TN, test)
    w = sd.fit_lr(Xtr, np.array([1] * len(TP) + [0] * len(TN)))
    sc = sd.predict(w, Xte)
    sr, so, sp = sc[:len(R)], sc[len(R):len(R) + len(O)], sc[len(R) + len(O):]
    yy = lambda a, b: sd.auc(np.array([1] * len(a) + [0] * len(b)), np.concatenate([a, b]))
    out["detector_trained_on_train_revised_vs_twins"] = {
        "train_pairs": len(TP), "mean_score": {"val_revised": round(float(sr.mean()), 3), "val_original_twins": round(float(so.mean()), 3),
                                               "val_probe": round(float(sp.mean()), 3)},
        "share_scored_revised_gt_0.5": {"val_revised": round(float((sr > 0.5).mean()), 3), "val_original_twins": round(float((so > 0.5).mean()), 3),
                                         "val_probe": round(float((sp > 0.5).mean()), 3)},
        "auc_val_revised_vs_original_twins": round(yy(sr, so), 3), "auc_val_revised_vs_probe": round(yy(sr, sp), 3),
        "auc_val_probe_vs_original_twins": round(yy(sp, so), 3),
        "paired_probe_minus_original_mean": round(float((sp - so).mean()), 3)}
    out["detector_scores_per_probe_cell"] = {c["cell"]: {"probe": round(float(a), 3), "original": round(float(b), 3)}
                                             for c, a, b in zip(probe, sp, so)}
    vname = (probe[0].get("styleswap_version") if probe else None) or "v1"
    out["styleswap_version"] = vname
    (SS / ("measure.json" if vname == "v1" else f"measure-{vname}.json")).write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))
    return out


# ------------------------------------------------------------------ cost
STAGES = ("perturb.revise_card_v21", "revgates.", "revcomp.", "perturb.condition_holds", "perturb.revise_card_v2.infeasible_check",
          "revise_card_v21")


def cmd_cost(path: str | None = None, since: str = "2026-12-15T04:00:00Z", quiet: bool = False) -> dict:
    """Spend of this build: rows of the global provenance log (results/provenance.jsonl) since `since` whose stage is one
    of this build's stages (STAGES). perturb.condition_holds is shared with other perturb runs; none ran in the window."""
    from bench.costs import call_cost
    p = Path(path) if path else ROOT / "results" / "provenance.jsonl"
    tot, by = 0.0, Counter()
    n = Counter()
    for r in _rows(p):
        if r.get("ts", "") < since or not str(r.get("stage", "")).startswith(STAGES):
            continue
        c, _ = call_cost(r.get("model", ""), r.get("usage"))
        if c:
            tot += c
            by[r.get("model")] += c
        n[r.get("model")] += 1
    out = {"total_usd": round(tot, 2), "by_model_usd": {k: round(v, 2) for k, v in by.items()}, "calls": dict(n)}
    if not quiet:
        print(json.dumps(out, indent=1))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("select"); s.add_argument("--workers", type=int, default=16); s.add_argument("--limit", type=int)
    sub.add_parser("plan")
    c = sub.add_parser("cprime"); c.add_argument("--split", required=True); c.add_argument("--only", nargs="*")
    c.add_argument("--limit", type=int); c.add_argument("--workers", type=int, default=12)
    m = sub.add_parser("compose"); m.add_argument("--split", required=True); m.add_argument("--phase", default="all")
    m.add_argument("--workers", type=int, default=12); m.add_argument("--only", nargs="*"); m.add_argument("--limit", type=int)
    e = sub.add_parser("cells"); e.add_argument("--split", required=True)
    y = sub.add_parser("style"); y.add_argument("--split", required=True)
    v = sub.add_parser("evalcells"); v.add_argument("--split", required=True); v.add_argument("--existing", nargs="*", default=[])
    sub.add_parser("report")
    vp = sub.add_parser("v22pilot"); vp.add_argument("--workers", type=int, default=12); vp.add_argument("--n-train", type=int, default=60)
    vp.add_argument("--seed", type=int, default=20261215); vp.add_argument("--cap-usd", type=float, default=5.5)
    ss = sub.add_parser("styleswap"); ss.add_argument("--workers", type=int, default=12); ss.add_argument("--cap-usd", type=float, default=2.8)
    ss.add_argument("--version", default="v1", choices=["v1", "v2"])
    sub.add_parser("styleswap-measure")
    vm = sub.add_parser("v22measure"); vm.add_argument("--all", action="store_true")
    k = sub.add_parser("cost"); k.add_argument("--path"); k.add_argument("--since", default="2026-12-15T04:00:00Z")
    a = ap.parse_args(argv)
    if a.cmd == "select":
        cmd_select(a.workers, a.limit)
    elif a.cmd == "plan":
        cmd_plan()
    elif a.cmd == "cprime":
        cmd_cprime(a.split, a.only, a.limit, a.workers)
    elif a.cmd == "compose":
        cmd_compose(a.split, a.phase, a.workers, a.only, a.limit)
    elif a.cmd == "cells":
        cmd_cells(a.split)
    elif a.cmd == "style":
        cmd_style(a.split)
    elif a.cmd == "report":
        cmd_report()
    elif a.cmd == "v22pilot":
        cmd_v22pilot(a.workers, a.n_train, a.seed, a.cap_usd)
    elif a.cmd == "styleswap":
        cmd_styleswap(a.workers, a.cap_usd, a.version)
    elif a.cmd == "styleswap-measure":
        cmd_styleswap_measure()
    elif a.cmd == "v22measure":
        cmd_v22measure(a.all)
    elif a.cmd == "evalcells":
        cmd_evalcells(a.split, a.existing)
    else:
        cmd_cost(a.path, a.since)


if __name__ == "__main__":
    main()
