"""R136 style-swap probe (M60): does a model depart from an ORIGINAL twin's verdict when that twin is rewritten in the
revised editor's voice (same weights, same verdict)? Paired per probe cell: accuracy on the probe (key = the original
twin's key) vs accuracy on the unedited twin (control cell), same X1, same model; split by the train-fit voice
detector's score on the probe (results/revcomp/styleswap/measure-v2.json). Deterministic given the samples.
(Claude, 2026-12-15 ~1 PM ET.)

    PYTHONPATH=code .venv-evals/bin/python -m eval.analysis.styleswap_eval \
        --model base=results/pairs-v1/eval-val/base-v4B-styleswap:results/pairs-v1/eval-val/base-v4B-revcomp,results/pairs-v1/eval-val/base-v4B \
        --model gen3-1ep=results/pairs-v1/eval-val/sft-gen3first1ep-v4minB-styleswap:results/pairs-v1/eval-val/sft-gen3first1ep-v4minB-revcomp,results/pairs-v1/eval-val/sft-gen3first1ep-v4minB \
        --out results/revcomp/styleswap/eval-val.json
--model name=PROBE_RUN:CONTROL_RUN1,CONTROL_RUN2 (control runs searched in order for (x1, control_x2)).
"""
from __future__ import annotations

import argparse
import json
import random
from collections import defaultdict
from pathlib import Path

CELLS = "results/pairs-v1/eval-val/cells-val-styleswap.json"
MEASURE = "results/revcomp/styleswap/measure-v2.json"


def samples(run: str) -> dict:
    by = defaultdict(list)
    p = Path(run) / "samples.jsonl"
    for l in p.read_text().splitlines():
        s = json.loads(l)
        if s.get("x2") and s.get("phase") not in ("control", None):
            by[(s["x1"], s["x2"])].append(s)
    return by


def acc(ss):
    return sum(float(s.get("correct") or 0) for s in ss), len(ss)


def boot(diffs, n=4000, seed=0):
    if not diffs:
        return None
    r = random.Random(seed)
    m = []
    for _ in range(n):
        d = [diffs[r.randrange(len(diffs))] for _ in diffs]
        m.append(sum(d) / len(d))
    m.sort()
    return round(100 * m[int(.025 * n)], 1), round(100 * m[int(.975 * n)], 1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cells", default=CELLS)
    ap.add_argument("--measure", default=MEASURE)
    ap.add_argument("--model", action="append", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    cells = json.load(open(a.cells))
    det = json.load(open(a.measure)).get("detector_scores_per_probe_cell", {})
    out = {"cells": len(cells), "models": {}}
    for spec in a.model:
        name, rest = spec.split("=", 1)
        probe_run, ctrl = rest.split(":", 1)
        P = samples(probe_run)
        C = [samples(r) for r in ctrl.split(",")]
        rows = []
        for c in cells:
            ps = P.get((c["x1"], c["x2"]), [])
            cs = next((cc[(c["x1"], c["control_x2"])] for cc in C if (c["x1"], c["control_x2"]) in cc), [])
            if not ps or not cs:
                rows.append({"cell": c.get("cell"), "arm": c["arm"], "missing": True})
                continue
            pk, pn = acc(ps)
            ck, cn = acc(cs)
            rows.append({"cell": c.get("cell"), "arm": c["arm"], "x1": c["x1"], "probe": [pk, pn], "control": [ck, cn],
                         "det": (det.get(c.get("cell")) or {}).get("probe"),
                         "probe_relations": sorted({s.get("model_relation") or "" for s in ps})})
        ok = [r for r in rows if not r.get("missing")]
        med = sorted(r["det"] for r in ok if r["det"] is not None)
        med = med[len(med) // 2] if med else None

        def summ(rs):
            pk = sum(r["probe"][0] for r in rs); pn = sum(r["probe"][1] for r in rs)
            ck = sum(r["control"][0] for r in rs); cn = sum(r["control"][1] for r in rs)
            # pair by X1: mean over cells of (probe acc - control acc), bootstrap over X1s
            byx = defaultdict(list)
            for r in rs:
                byx[r["x1"]].append(r["probe"][0] / r["probe"][1] - r["control"][0] / r["control"][1])
            diffs = [sum(v) / len(v) for v in byx.values()]
            return {"cells": len(rs), "x1s": len(byx), "probe": f"{pk:g}/{pn}", "control": f"{ck:g}/{cn}",
                    "diff_pts": round(100 * (pk / pn - ck / cn), 1) if pn and cn else None,
                    "diff_x1_mean": round(100 * sum(diffs) / len(diffs), 1) if diffs else None, "ci_by_x1": boot(diffs)}
        res = {"all": summ(ok), "missing": sum(1 for r in rows if r.get("missing")), "detector_median": med}
        if med is not None:
            res["det_high"] = summ([r for r in ok if r["det"] is not None and r["det"] >= med])
            res["det_low"] = summ([r for r in ok if r["det"] is not None and r["det"] < med])
        arms = defaultdict(list)
        for r in ok:
            arms[r["arm"]].append(r)
        res["by_arm"] = {k: summ(v) for k, v in sorted(arms.items())}
        res["rows"] = rows
        out["models"][name] = res
        print(f"== {name}: all {res['all']}  missing {res['missing']}")
        for k in ("det_high", "det_low"):
            if k in res:
                print(f"   {k} (median {med}): {res[k]}")
        for k, v in res["by_arm"].items():
            print(f"   {k:32s} {v}")
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
