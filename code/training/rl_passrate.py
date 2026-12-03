"""Pass-rate filter for the GRPO prompt pool (2026-12-03, Claude; RL recipe §3.3, not yet run).

Two steps around an ordinary eval run, so the samples, scoring and console views are the same as every other eval:

  1. cells:      write the pool's cells (optionally a subset by arm) as an eval.allpairs --cells file.
       PYTHONPATH=code python -m training.rl_passrate cells --pool results/rl/pool-gen1/pool.jsonl \
           --out results/rl/pool-gen1/passrate/cells.json
  2. run the starting checkpoint on them, k = 8, at the policy role's sampling (served as model "sft"):
       python -m eval.allpairs run --run results/rl/pool-gen1/passrate/<ckpt>-k8 --cells .../cells.json \
           --model sft --mode B --scaffold v4 -k 8 --no-control --max-tokens 8000 --concurrency 12
     (register the run in measurements/runs.yaml first; --no-control skips the no-case samples, which the filter does
     not use).
  3. aggregate:  per-cell pass rate under the `outcome` reward's rule, from the run's samples:
       choice right (scoring v4, X1's key) AND the reply's relation == the pool key's relation.
     via is not checked here (the eval key has no via); a flips reply with the wrong via passes this filter and is
     then scored 0 by the GRPO reward, so the filter is slightly optimistic on flip cells.
       PYTHONPATH=code python -m training.rl_passrate aggregate --pool ... --run <run dir> --out <dir> \
           [--drop-at 7] [--keep-all-wrong]
     Writes <out>/passrate.jsonl (one row per cell: n, right, rate, arm), <out>/keep.txt (pool ids for
     training.grpo --keep: 0 < right < drop_at, i.e. drops 8/8 and 7/8 by default), <out>/all_wrong.jsonl (0/8 cells:
     audit before training on them -- likely key errors or leaks; excluded from keep.txt unless --keep-all-wrong),
     and <out>/report.md (counts per arm).
"""
from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def _jl(p) -> list[dict]:
    return [json.loads(l) for l in Path(p).read_text().splitlines() if l.strip()]


def cells_cmd(a) -> int:
    pool = _jl(a.pool)
    if a.arms:
        pool = [r for r in pool if r["arm"] in a.arms.split(",")]
    want = {r["cell"] for r in pool}
    out = []
    for f in a.cells_files.split(","):
        c = json.loads((ROOT / f).read_text())
        c = c["cells"] if isinstance(c, dict) else c
        out += [x for x in c if x["cell"] in want]
    missing = want - {x["cell"] for x in out}
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(out, indent=1))
    print(json.dumps({"cells": len(out), "missing": len(missing), "by_arm": dict(Counter(x["arm"] for x in out))}))
    return 1 if missing else 0


def aggregate_cmd(a) -> int:
    pool = {r["cell"]: r for r in _jl(a.pool)}
    run = Path(a.run)
    cells = {(c["arm"], c["x1"], c["x2"]): c["cell"] for c in json.loads((run / "config.json").read_text())["cells"]}
    per = defaultdict(lambda: {"n": 0, "right": 0})
    for s in _jl(run / "samples.jsonl"):
        if s["phase"] == "control":
            continue
        cell = cells.get((s["phase"], s["x1"], s.get("x2")))
        if cell not in pool:
            continue
        rel = pool[cell]["relation"]
        ok = (s.get("translated_choice") is not None and s["translated_choice"] == s["gold_choice"]
              and (s.get("model_relation") or "").lower() == rel)
        per[cell]["n"] += 1
        per[cell]["right"] += int(ok)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    rows = [{"cell": c, "id": pool[c]["id"], "arm": pool[c]["arm"], "x1": pool[c]["x1"], **v,
             "rate": v["right"] / v["n"]} for c, v in per.items()]
    keep = [r for r in rows if 0 < r["right"] < a.drop_at or (a.keep_all_wrong and r["right"] == 0)]
    wrong = [r for r in rows if r["right"] == 0]
    with open(out / "passrate.jsonl", "w") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")
    (out / "keep.txt").write_text("".join(r["id"] + "\n" for r in keep))
    with open(out / "all_wrong.jsonl", "w") as f:
        for r in wrong:
            f.write(json.dumps(r) + "\n")
    by = defaultdict(Counter)
    for r in rows:
        by[r["arm"]]["cells"] += 1
        by[r["arm"]]["all_right"] += r["right"] == r["n"]
        by[r["arm"]]["all_wrong"] += r["right"] == 0
        by[r["arm"]]["keep"] += r in keep
    L = [f"# Pass-rate filter (`code/training/rl_passrate.py`): run `{a.run}`", "",
         f"Rule: keep 0 < right < {a.drop_at} of n; 0/n cells {'kept' if a.keep_all_wrong else 'held for audit'}.", "",
         "| arm | cells | all right | all wrong | kept |", "|---|---|---|---|---|"]
    L += [f"| {arm} | {c['cells']} | {c['all_right']} | {c['all_wrong']} | {c['keep']} |" for arm, c in sorted(by.items())]
    L += ["", f"Total: {len(rows)} cells scored, {len(keep)} kept, {len(wrong)} all wrong (audit), "
              f"{len(pool) - len(rows)} pool cells not in the run."]
    (out / "report.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("cells")
    c.add_argument("--pool", required=True)
    c.add_argument("--cells-files", default="data/datasets/pairs-v1/cells-full.json,data/datasets/pairs-v1/cells-full-ext.json")
    c.add_argument("--arms")
    c.add_argument("--out", required=True)
    g = sub.add_parser("aggregate")
    g.add_argument("--pool", required=True)
    g.add_argument("--run", required=True)
    g.add_argument("--out", required=True)
    g.add_argument("--drop-at", type=int, default=7, help="drop cells with at least this many right (of 8)")
    g.add_argument("--keep-all-wrong", action="store_true")
    a = ap.parse_args(argv)
    return cells_cmd(a) if a.cmd == "cells" else aggregate_cmd(a)


if __name__ == "__main__":
    raise SystemExit(main())
