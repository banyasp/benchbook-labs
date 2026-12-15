"""Mark revised-composition cells whose X1 has no rendered trace OUT OF SET (O73, R140; Peter approved 2026-12-15 ~3:40 PM ET).

No cell is deleted: each such cell gets in_set false, out_of_set_reason "x1_no_trace (render dropped: <gate>)", the prior
in_set value (in_set_pre_x1_trace_filter) and an audit note. Every file is copied to its versions/ folder first.
Files: data/datasets/pairs-v1/cells-revised-comp-{train,val,test}.json and the val eval cell files built from them
(results/pairs-v1/eval-val/cells-val-revcomp.json, cells-val-styleswap.json). Test RESULTS are never read; only test cell
metadata is edited. gen4's training data (results/sft/gen4/) is not touched (its selection already excluded these X1s).

    PYTHONPATH=code .venv/bin/python -m pipeline.datasets.revcomp_trace_filter [--dry-run]
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
from collections import Counter
from pathlib import Path

from pipeline.datasets.revised_comp import trace_less_x1s
from pipeline.store import ROOT, Store

FILES = ["data/datasets/pairs-v1/cells-revised-comp-train.json", "data/datasets/pairs-v1/cells-revised-comp-val.json",
         "data/datasets/pairs-v1/cells-revised-comp-test.json", "results/pairs-v1/eval-val/cells-val-revcomp.json",
         "results/pairs-v1/eval-val/cells-val-styleswap.json"]
NOTE = ("2026-12-15: marked out of set by pipeline.datasets.revcomp_trace_filter (O73, R140; Peter approved): X1 has no "
        "rendered trace, so the cell cannot be run; never deleted")
TAG = "before-x1-trace-filter-20261215"


def mark(path: Path, store: Store, dry: bool) -> dict:
    cells = json.loads(path.read_text())
    why = trace_less_x1s(store, {c["x1"] for c in cells})
    n = Counter()
    for c in cells:
        if c["x1"] not in why:
            continue
        n["cells"] += 1
        if c.get("out_of_set_reason", "").startswith("x1_no_trace"):
            n["already"] += 1
            continue
        prior = c.get("in_set", True)
        n["were_in_set"] += bool(prior)
        c["in_set_pre_x1_trace_filter"] = prior
        c["in_set"] = False
        c["out_of_set_reason"] = f"x1_no_trace ({why[c['x1']]})"
        c["out_of_set_note"] = NOTE
    out = {"file": str(path.relative_to(ROOT)), "total": len(cells), "x1_no_trace_cells": n["cells"],
           "were_in_set": n["were_in_set"], "already_marked": n["already"],
           "x1s": {x: why[x] for x in sorted({c["x1"] for c in cells if c["x1"] in why})},
           "by_arm": dict(Counter(c["arm"] for c in cells if c["x1"] in why))}
    if not dry and n["cells"] > n["already"]:
        vd = path.parent / "versions"
        vd.mkdir(exist_ok=True)
        dst = vd / f"{path.stem}.v-{TAG}{path.suffix}"
        if not dst.exists():
            shutil.copy2(path, dst)
        tmp = path.with_suffix(path.suffix + ".tmp")
        tmp.write_text(json.dumps(cells, indent=1, ensure_ascii=False))
        os.replace(tmp, path)                       # atomic: a reader never sees a half-written file
        out["version_copy"] = str(dst.relative_to(ROOT))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args(argv)
    store = Store()
    res = [mark(ROOT / f, store, a.dry_run) for f in FILES]
    print(json.dumps(res, indent=1, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
