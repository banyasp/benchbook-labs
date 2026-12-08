"""Order SFT rows for the 70/30 branch design (2026-12-08, Claude; Peter's design, reviews 27/28).

Rows whose X1 family is on the SFT side of the split come first (shuffled among themselves), then the RL-side
families' rows (shuffled). Each row gets meta.part = "first" | "second". Train with a config that uses
`train_sampling_strategy: sequential` (e.g. sft_lora.v5-wsd-branch.yaml) and `--branch-save`, so the trainer keeps the
order and saves a checkpoint exactly where "second" begins (the RL branch point, before the LR decay).

    PYTHONPATH=code .venv/bin/python -m training.order_for_branch --data results/sft/<gen>/golden.jsonl \
        --split results/rl/split-proposal-v2/split.json --out results/sft/<gen>/golden.branch.jsonl [--seed 0]
Writes the ordered JSONL and <out>.order.json (counts per part, seed, split file).
"""
from __future__ import annotations

import argparse
import glob
import json
import random
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True)
    ap.add_argument("--split", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args(argv)
    split = json.load(open(a.split))["split"]
    cells = {c["cell"]: c for f in ("cells-full.json", "cells-full-ext.json")
             for c in json.load(open(ROOT / "data/datasets/pairs-v1" / f))}
    idx = {p.rsplit("/", 1)[1][:-5]: p for p in glob.glob(str(ROOT / "data/store/scenarios/*/*.yaml"))}
    fam_cache: dict[str, str] = {}

    def family(x1):
        if x1 not in fam_cache:
            fam_cache[x1] = yaml.safe_load(open(idx[x1]))["family"]
        return fam_cache[x1]

    first, second, unknown = [], [], []
    for line in open(a.data):
        r = json.loads(line)
        m = r.get("meta") or {}
        m = m if isinstance(m, dict) else eval(m)  # noqa: S307 (our own repr)
        c = cells.get(m.get("cell"))
        side = split.get(family(c["x1"])) if c else None
        r["meta"] = {**m, "part": "first" if side == "sft" else "second" if side == "rl" else "unknown"}
        (first if side == "sft" else second if side == "rl" else unknown).append(r)
    if unknown:
        raise SystemExit(f"{len(unknown)} rows have no family on either side of the split (first: {unknown[0].get('id')})")
    rng = random.Random(a.seed)
    rng.shuffle(first)
    rng.shuffle(second)
    out = Path(a.out)
    with open(out, "w") as f:
        for r in first + second:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    Path(str(out) + ".order.json").write_text(json.dumps({"first": len(first), "second": len(second), "seed": a.seed,
                                                          "split": a.split, "data": a.data}, indent=1))
    print(f"first {len(first)} rows, second {len(second)} rows -> {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
