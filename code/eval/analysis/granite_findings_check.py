"""Known-answer checks for the estimators used on the Granite findings page (verify-before-briefing step 4; M86).

1. Identity: a condition against itself -> difference exactly 0, CI [0, 0].
2. Split-half null: replies 0,1 vs replies 2,3 of the same condition (true difference 0, same cells): over every
   candidate x family x metric (accuracy, readable share, accuracy among readable), the share of 95% CIs that cover 0
   should be near 0.95 (they are paired on the same cells, so slightly conservative is fine).
3. Injected effect: a copy of a condition in which a fixed share q of the correct replies is turned wrong at random
   (true accuracy difference = -q x accuracy, per relationship): estimate vs truth, and CI coverage over 200 draws.

    PYTHONPATH=code .venv/bin/python -m eval.analysis.granite_findings_check
        -> results/pairs-v1/analysis/granite-findings/estimator-check.json (+ docs/site/xdata/granite-findings/)
Uses the test replies (post-hoc, exploratory) and the val replies. No LLM.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from eval.analysis import paper_val as pv
from eval.analysis.granite_findings import CANDS, DATA, FAM_RELS, FAMS, SITE, load, view


def main():
    res = {}
    for split in ("val", "test"):
        pv.configure(split)
        c, _ = load(split)
        r = {"identity_max_abs": 0.0, "split_half": {"n": 0, "covers0": 0, "mean_est": [], "max_abs": 0.0}, "inject": {}}
        for key, code, lab, cc, nc, ad in CANDS:
            cr = c[c.cond == cc]
            if cr.empty:
                continue
            h1, h2 = cr[cr.idx.isin([0, 1])], cr[cr.idx.isin([2, 3])]
            for fk, _ in FAMS:
                rr = FAM_RELS[fk]
                V = view(cr[cr.arm.isin(rr)], cr[cr.arm.isin(rr)].ok == 1)
                x = pv.estimate(V, V, rels=[q for q in rr if q in V], mode="cells", B=2000)
                r["identity_max_abs"] = max(r["identity_max_abs"], abs(x["est"]), abs(x["ci"][0]), abs(x["ci"][1]))
                for nm, num, den in (("acc", lambda s: s.ok == 1, None), ("readable", lambda s: s.choice.notna(), None),
                                     ("acc_readable", lambda s: s.ok == 1, lambda s: s.choice.notna())):
                    a, b = h1[h1.arm.isin(rr)], h2[h2.arm.isin(rr)]
                    VA, VB = view(a, num(a), den(a) if den else None), view(b, num(b), den(b) if den else None)
                    common = [q for q in rr if q in VA and q in VB]
                    if not common:
                        continue
                    y = pv.estimate(VA, VB, rels=common, mode="cells", B=2000)
                    if y is None or not np.isfinite(y["est"]):
                        continue
                    r["split_half"]["n"] += 1
                    r["split_half"]["covers0"] += int(y["ci"][0] <= 0 <= y["ci"][1])
                    r["split_half"]["mean_est"].append(y["est"])
                    r["split_half"]["max_abs"] = max(r["split_half"]["max_abs"], abs(y["est"]))
        r["split_half"]["mean_est"] = round(float(np.mean(r["split_half"]["mean_est"])), 3)
        r["split_half"]["coverage"] = round(r["split_half"]["covers0"] / max(1, r["split_half"]["n"]), 3)
        # injected effect on T0·P0 should-follow and T1·P0→P0 should-depart
        rng = np.random.default_rng(11)
        for cc, fk, q in (("g-P0C1T0", "F", 0.10), ("g-PminC1T1", "D", 0.10)):
            cr = c[(c.cond == cc) & c.arm.isin(FAM_RELS[fk])]
            rr = [x for x in FAM_RELS[fk] if x in set(cr.arm)]
            truth = -q * float(np.mean([cr[cr.arm == x].ok.mean() for x in rr])) * 100
            ests, cov = [], 0
            for _ in range(200):
                ok2 = cr.ok.values.copy()
                idx = np.flatnonzero(ok2 == 1)
                kill = rng.choice(idx, size=int(round(q * len(idx))), replace=False)
                ok2[kill] = 0
                VA = view(cr, ok2 == 1)
                VB = view(cr, cr.ok == 1)
                y = pv.estimate(VA, VB, rels=rr, mode="cells", B=1000)
                ests.append(y["est"])
                cov += int(y["ci"][0] <= truth <= y["ci"][1])
            r["inject"][f"{cc}|{fk}"] = {"truth_pts": round(truth, 3), "mean_est_pts": round(float(np.mean(ests)), 3),
                                         "bias_pts": round(float(np.mean(ests)) - truth, 3), "ci_coverage": cov / 200}
        res[split] = r
        print(split, json.dumps(r))
    txt = json.dumps(res, indent=1)
    (DATA / "estimator-check.json").write_text(txt)
    (SITE / "estimator-check.json").write_text(txt)


if __name__ == "__main__":
    main()
