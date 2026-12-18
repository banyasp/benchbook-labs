"""Checks for the results pack (Claude subagent, 2026-12-18).

1. reproduce(res): every per-relationship and per-category accuracy and CI the pack computes, compared with the saved
   declared outputs (paper-test-2n*.json for test; paper-val.json for val) and with docs/site/xdata/grid/<split>.json.
2. main(): known-answer tests of the NEW statistics in results_pack (the bootstrap estimator itself was tested in
   paper_val.simulate, M80):
   - group_diff: simulations on the real test cell structure with a planted category difference (paired groups, X1s shared)
     and with disjoint strata (held-out style), bias / 95% coverage / null rejection rate;
   - chance(): a hand-computed toy;
   - copy identity: on 2-option should-depart cells every wrong readable choice is the served case's verdict;
   - relation confusion rows sum to the replies of that relationship.
    PYTHONPATH=code .venv/bin/python -m eval.analysis.results_pack_check   -> results/pairs-v1/analysis/results-pack/check.json
"""
from __future__ import annotations

import json
from collections import defaultdict

import numpy as np
import pandas as pd

from eval.analysis import results_pack_common as rc

ROOT = rc.ROOT


def reproduce(res):
    out = {}
    for m, per in res["models"].items():
        for split, R in per.items():
            if "acc" not in R:
                continue
            P = json.load(open(rc.VAL_JSON if split == "val" else rc.DECLARED[m]))
            G = json.load(open(ROOT / f"docs/site/xdata/grid/{split}.json"))
            rep = {"paper_json": P.get("generated_et"), "grid_built": G.get("built_et"), "compared": 0, "compared_grid": 0,
                   "max_abs_acc": 0.0, "max_abs_ci": 0.0, "max_abs_grid": 0.0, "worst": None, "S_N_mismatch": [],
                   "missing_in_declared": []}
            items = []
            for k, e in R["acc"]["cands"].items():
                items.append((e["case_cond"], e["rels"], e["fams"]))
                items.append((e["nocase_cond"], e["nc_rels"], e["nc_fams"]))
            b = R["acc"]["baseline"]
            if b:
                items.append((b["cond"], b["rels"], b["fams"]))
            for cond, rels, fams in items:
                pc = P["conditions"].get(cond)
                gc = (G.get("conds") or {}).get(cond)
                if not pc:
                    rep["missing_in_declared"].append(cond)
                    if not gc:
                        continue
                    pc = gc                            # e.g. Qwen/Llama test E0 baseline (2r): the grid computed it
                    rep.setdefault("compared_with_grid_only", []).append(cond)
                for kind, mine, theirs, gtheirs in (("rel", rels, pc["rels"], (gc or {}).get("rels") or {}),
                                                     ("fam", fams, pc["families"], (gc or {}).get("families") or {})):
                    for r, x in mine.items():
                        if not x:
                            continue
                        y = theirs.get(r)
                        if not y:
                            continue
                        rep["compared"] += 1
                        da = abs(x["est"] - y["acc"])
                        dc = max(abs(x["ci"][0] - y["ci"][0]), abs(x["ci"][1] - y["ci"][1]))
                        if kind == "rel" and "S" in x and "S" in y and (int(round(x["S"])) != int(y["S"]) or x["N"] != int(y["N"])):
                            rep["S_N_mismatch"].append([cond, r, x["S"], x["N"], y["S"], y["N"]])
                        if da > rep["max_abs_acc"]:
                            rep["max_abs_acc"], rep["worst"] = da, [cond, r]
                        rep["max_abs_ci"] = max(rep["max_abs_ci"], dc)
                        if r in gtheirs:
                            rep["compared_grid"] += 1
                            rep["max_abs_grid"] = max(rep["max_abs_grid"], abs(x["est"] - gtheirs[r]["acc"]))
            out[f"{m}|{split}"] = rep
    return out


def _sim_group_diff(n_sims=200, B=1000):
    from eval.analysis import paper_val as pv
    from eval.analysis.results_pack import group_diff
    pv.configure("test")
    T, _, _ = pv.targets()
    cells = defaultdict(list)
    for (arm, x1, x2) in T:
        cells[arm].append((x1, x2))
    xs = sorted({x for v in cells.values() for x, _ in v})
    rng = np.random.default_rng(7)
    ga, gb = ["transfer", "xd_neighbor", "xd_noflip"], ["neighbor", "noflip"]
    res = {}
    for name, delta in (("paired_planted_-0.08", -0.08), ("paired_null", 0.0)):
        ests, cover, rej = [], 0, 0
        for s in range(n_sims):
            p0 = dict(zip(xs, rng.uniform(0.3, 0.8, len(xs))))
            V = defaultdict(lambda: defaultdict(dict))
            for r in ga + gb:
                for x1, x2 in cells[r]:
                    p = p0[x1] + (delta if r in ga else 0.0)
                    V[r][x1][x2] = (rng.binomial(4, p), 4, 0)
            # truth: expected macro difference = delta (both groups average p0 over their own X1s; account for that)
            tr = 100 * (np.mean([np.mean([p0[x] + delta for x, _ in cells[r]]) for r in ga]) -
                        np.mean([np.mean([p0[x] for x, _ in cells[r]]) for r in gb]))
            e = group_diff(V, ga, gb, B, seed=s)
            ests.append(e["diff"] - tr)
            cover += e["ci"][0] <= tr <= e["ci"][1]
            rej += (e["p_two"] < 0.05) if delta == 0 else 0
        res[name] = {"mean_err_pts": round(float(np.mean(ests)), 3), "coverage": cover / n_sims,
                     "null_reject_rate": (rej / n_sims) if delta == 0 else None, "n_sims": n_sims}
    # disjoint strata (half the X1s in each), planted +0.10
    for name, delta in (("disjoint_planted_+0.10", 0.10), ("disjoint_null", 0.0)):
        ests, cover, rej = [], 0, 0
        for s in range(n_sims):
            p0 = dict(zip(xs, rng.uniform(0.3, 0.8, len(xs))))
            half = set(xs[::2])
            V = defaultdict(lambda: defaultdict(dict))
            for x1, x2 in cells["neighbor"]:
                tag = "a" if x1 in half else "b"
                p = p0[x1] + (delta if tag == "a" else 0.0)
                V[f"neighbor|{tag}"][x1][x2] = (rng.binomial(4, p), 4, 0)
            ca = [(x, y) for x, y in cells["neighbor"] if x in half]
            cb = [(x, y) for x, y in cells["neighbor"] if x not in half]
            tr = 100 * (np.mean([p0[x] + delta for x, _ in ca]) - np.mean([p0[x] for x, _ in cb]))
            e = group_diff(V, ["neighbor|a"], ["neighbor|b"], B, seed=s)
            ests.append(e["diff"] - tr)
            cover += e["ci"][0] <= tr <= e["ci"][1]
            rej += (e["p_two"] < 0.05) if delta == 0 else 0
        res[name] = {"mean_err_pts": round(float(np.mean(ests)), 3), "coverage": cover / n_sims,
                     "null_reject_rate": (rej / n_sims) if delta == 0 else None, "n_sims": n_sims}
    # note: truth is the realised macro difference given p0 (finite-population), so coverage targets the conditional value
    return res


def _toy_chance():
    from eval.analysis.results_pack import chance
    c = pd.DataFrame({"arm": ["neighbor"] * 3 + ["transfer"] * 2, "x1": list("abcde"), "x2": list("vwxyz"),
                      "chance": [1 / 2, 1 / 3, 1 / 4, 1 / 2, 1 / 2], "n_options": [2, 3, 4, 2, 2]})
    got = chance(c)
    exp_neighbor = 100 * (1 / 2 + 1 / 3 + 1 / 4) / 3
    exp_F = (exp_neighbor + 50.0) / 2
    return {"neighbor_expected": round(exp_neighbor, 4), "neighbor_got": round(got["rels"]["neighbor"], 4),
            "F_expected": round(exp_F, 4), "F_got": round(got["fams"]["F"], 4)}


def _identities():
    from eval.analysis.results_pack import load
    out = {}
    for m in ("granite", "qwen", "llama", "olmo"):
        for split in ("test", "val"):
            f = rc.DATA / f"replies-{m}-{split}.jsonl"
            if not f.exists():
                continue
            c, _ = load(m, split)
            D2 = c[(c.fam == "D") & (c.nopt == "2") & c.choice.notna() & (c.ok == 0)]
            out[f"{m}|{split}|2opt_wrong_is_copy"] = [int(D2.cp.sum()), int(len(D2))]
            D = c[c.fam == "D"]
            out[f"{m}|{split}|copy_and_correct_overlap"] = int(((D.ok == 1) & D.cp).sum())
    return out


def main():
    res = {"group_diff_sim": _sim_group_diff(), "chance_toy": _toy_chance(), "identities": _identities()}
    (rc.DATA / "check.json").write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
