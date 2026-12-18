"""Val accuracy per category for each Granite SFT training generation (gen1 .. gen5): the appendix's ablation record.

Every number goes through eval.analysis.paper_val's own functions (targets, load_cond, case_view, estimate, FAMILIES,
the balanced F/D/U/R grouping, the seed term), so it is scored exactly as the paper's val tables. No LLM, no GPU.

Cell sets:
  unchanged  the .r69h in-set val cells minus the 53 cells the flip-condition repair changed (537 scored cells, 61 X1s);
             every adapter answered these, so this is the like-for-like table.
  all        every in-set val cell (590 scored); only gen3-first, gen4 and gen5 have the 53 changed cells.
Outputs (--out): gen-history-<set>.json for both sets, and checks.json:
  - known-answer check: gen5 on "all" must reproduce paper-val.json's g-PminC1T1 family accuracies exactly;
  - two reads of the gen5 adapter on the same unrelated cells (sft-gen5-v4minB vs sft-gen5-v4minB-r69h).

    PYTHONPATH=code .venv/bin/python -m eval.analysis.gen_history_val --out results/pairs-v1/analysis/gen-history
(M92; first computed 2026-12-18 ~2:50 AM ET as a scratch script, moved here unchanged in substance.)
"""
from __future__ import annotations

import argparse
import json
import math
from collections import Counter
from pathlib import Path

from eval.analysis import paper_val as pv
from eval.analysis.seed_var import seed_sd

C = pv.Cond
GENS = [   # id, label, runs (role "orig" = original cells + patch roles as paper_val uses them)
    ("gen1", "gen1 (v4 detailed prompt, final 2-epoch adapter)",
     [("sft-final-v4B", "orig"), ("sft-final-v4B-gen2dist", "orig")]),
    ("gen1min", "gen1-min (gen1 rows, v4min, 1 epoch)",
     [("sft-gen1min-v4minB", "orig"), ("sft-gen1min-v4minB-gen2dist", "orig"), ("sft-gen1min-v4minB-m48rand", "orig")]),
    ("gen2", "gen2",
     [("sft-gen2-v4minB", "orig"), ("sft-gen2-v4minB-gen2dist", "orig"), ("sft-gen2-v4minB-m48rand", "orig"),
      ("sft-gen2-v4minB-randfix", "orig")]),
    ("gen3", "gen3 v1 (all 2,946 rows)", [("sft-gen3-v4minB", "orig"), ("sft-gen3-v4minB-gen2dist", "orig")]),
    ("gen3first", "gen3-first, 1 epoch (2,059 rows)",
     [("sft-gen3first1ep-v4minB", "orig"), ("sft-gen3first1ep-v4minB-gen2dist", "orig"),
      ("sft-gen3first1ep-v4minB-r69hval", "patch"), ("sft-gen3first1ep-v4minB-r69hval-gen2dist", "patch")]),
    ("gen3first2ep", "gen3-first, 2 epochs",
     [("sft-gen3first2ep-v4minB", "orig"), ("sft-gen3first2ep-v4minB-gen2dist", "orig")]),
    ("gen4", "gen4",
     [("sft-gen4-v4minB", "orig"), ("sft-gen4-v4minB-gen2dist", "orig"),
      ("sft-gen4-v4minB-r69hval", "patch"), ("sft-gen4-v4minB-r69hval-gen2dist", "patch")]),
    ("gen5", "gen5 (as paper-val g-PminC1T1)",
     [("sft-gen5-v4minB-r69h", "r69h"), ("sft-gen5-v4minB-r69h-gen2dist", "r69h")]),
]
CONTRASTS = [("gen4", "gen3first"), ("gen5", "gen4"), ("gen3first2ep", "gen3first"), ("gen2", "gen1min"),
             ("gen3", "gen2"), ("gen3first", "gen3")]
FKS = ("O", "F", "D", "U", "R", "BAL")


def run_set(which: str, B: int) -> dict:
    T, changed, ctl = pv.targets()
    if which == "unchanged":
        T = {k: v for k, v in T.items() if k not in changed}
        changed = set()
    REF = pv.load_refs("granite")
    s2 = seed_sd("upper") ** 2
    BAL = [pv.FAM[k][1] for k in ("F", "D", "U", "R")]
    out, views = {}, {}
    tgt = {k for k, cell in T.items() if pv.target_of(cell, REF) is not None}
    for gid, label, runs in GENS:
        c = C(gid, "granite", "Pmin", "C1", "T1", "E1", label, runs)
        D = pv.load_cond(c, T, changed, ctl)
        have = {k for k in tgt if D.case.get(k)}
        V, mism = pv.case_view(D, T, REF)
        views[gid] = V
        e = {"label": label, "runs": D.runs_present, "missing_runs": D.runs_missing,
             "scoring": {str(k): v for k, v in D.scoring.items()}, "target_cells": len(tgt),
             "cells_with_replies": len(have), "cells_k4": sum(1 for k in have if len(D.case[k]) >= 4),
             "missing_by_arm": dict(Counter(k[0] for k in tgt - have)), "mismatch": mism, "ignored": dict(D.ignored),
             "fam": {}, "rels": {}}
        for fk in FKS:
            rels = [r for g in BAL for r in g] if fk == "BAL" else pv.FAM[fk][1]
            have_r = [r for r in rels if r in V]
            if not have_r:
                continue
            kw = {"groups": [[r for r in g if r in V] for g in BAL]} if fk == "BAL" else {}
            x = pv.estimate(V, rels=have_r, seed_var=s2, B=B, clip=True, **kw)
            e["fam"][fk] = {"acc": round(x["est"], 1), "ci": [round(v, 1) for v in x["ci"]],
                            "missing_rels": [r for r in rels if r not in V]}
        for rel, _, _ in pv.RELS:
            if rel in V:
                S = sum(s for cells in V[rel].values() for s, _, _ in cells.values())
                N = sum(n for cells in V[rel].values() for _, n, _ in cells.values())
                e["rels"][rel] = f"{S:g}/{N}"
        out[gid] = e
    out["_contrasts"] = {}
    for A, Bc in CONTRASTS:   # paired by cell; two distinct adapters -> 2 sigma^2 seed term (paper_val.seed_var_pair)
        row = {}
        for fk in FKS:
            kw = {"groups": BAL} if fk == "BAL" else {}
            rels = [r for g in BAL for r in g] if fk == "BAL" else pv.FAM[fk][1]
            x = pv.estimate(views[A], views[Bc], rels, mode="cells", seed_var=2 * s2, B=B, **kw)
            if x:
                row[fk] = {"est": round(x["est"], 1), "ci": [round(v, 1) for v in x["ci"]], "p_two": round(x["p_two"], 4)}
        out["_contrasts"][f"{A}-{Bc}"] = row
    out["_meta"] = {"set": which, "scored_cells": len(tgt), "x1s": len({k[1] for k in tgt}),
                    "seed_sd_pts": 100 * math.sqrt(s2), "B": B}
    return out


def gen5_two_reads() -> dict:
    T, changed, ctl = pv.targets()
    REF = pv.load_refs("granite")
    res = {}
    for run in ("sft-gen5-v4minB", "sft-gen5-v4minB-r69h"):
        D = pv.load_cond(C("x", "granite", "Pmin", "C1", "T1", "E1", "x", [(run, "r69h")]), T, changed, ctl)
        V, _ = pv.case_view(D, T, REF)
        S = sum(s for cells in V["random"].values() for s, _, _ in cells.values())
        N = sum(n for cells in V["random"].values() for _, n, _ in cells.values())
        res[run] = {"S": S, "N": N, "acc": round(100 * S / N, 1), "cells": sum(len(v) for v in V["random"].values())}
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="results/pairs-v1/analysis/gen-history")
    ap.add_argument("--B", type=int, default=10000)
    a = ap.parse_args()
    pv.configure("val")
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    sets = {}
    for which in ("unchanged", "all"):
        sets[which] = run_set(which, a.B)
        (out / f"gen-history-{which}.json").write_text(json.dumps(sets[which], indent=1))
        for g, e in sets[which].items():
            if not g.startswith("_"):
                print(which, g, e["cells_k4"], "/", e["target_cells"], {k: v["acc"] for k, v in e["fam"].items()})
    pvj = json.loads((pv.OUT / "paper-val.json").read_text())
    ref = {k: round(v["acc"], 1) for k, v in pvj["conditions"]["g-PminC1T1"]["families"].items() if k in FKS}
    got = {k: sets["all"]["gen5"]["fam"][k]["acc"] for k in ref}
    checks = {"known_answer": {"paper_val_generated_et": pvj.get("generated_et"), "paper_val_g-PminC1T1": ref,
                               "gen5_all": got, "pass": ref == got},
              "gen5_two_reads_unrelated": gen5_two_reads()}
    (out / "checks.json").write_text(json.dumps(checks, indent=1))
    print(json.dumps(checks, indent=1))
    if not checks["known_answer"]["pass"]:
        raise SystemExit("known-answer check FAILED: gen5 does not reproduce paper-val g-PminC1T1")


if __name__ == "__main__":
    main()
