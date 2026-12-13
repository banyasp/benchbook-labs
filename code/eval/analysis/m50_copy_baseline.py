"""M50: the copy-the-case baseline (Peter, 2026-12-12: "copy as a baseline is fine").

Answer = the served case's own verdict, mapped to the live options through the cell key's option map (lineage-built,
results/pairs-v1/eval-val/cellkeys/keys.jsonl, M23). Distinguished and hard-negative cells use their source cell's map
(same trace, same served case options). A cell whose case verdict maps to no live option (always: unrelated cases)
counts as a wrong answer, and is reported separately. No model, no sampling: one answer per cell.

    python3 code/eval/analysis/m50_copy_baseline.py     -> results/pairs-v1/eval-val/m50-copy-baseline.{json,md}
"""
from __future__ import annotations

import glob
import json
from collections import defaultdict
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[3]
EV = ROOT / "results/pairs-v1/eval-val"
IDX = {p.rsplit("/", 1)[1][:-5]: p for p in glob.glob(str(ROOT / "data/store/scenarios/*/*.yaml"))}


def verdict(x2):
    return yaml.safe_load(open(IDX[x2]))["case"]["verdict"]["choice"]


def main():
    K = {k["cell"]: k for k in map(json.loads, open(EV / "cellkeys/keys.jsonl"))}
    cells = json.load(open(EV / "cells-val-m48.json")) + json.load(open(EV / "cells-val-gen2dist.json"))
    res = defaultdict(lambda: {"n": 0, "correct": 0, "unmapped": 0, "no_key": 0})
    for c in cells:
        src = K.get(c.get("src_cell") or c["cell"])
        r = res[c["arm"]]
        if src is None or src["x2"] != c["x2"]:
            r["no_key"] += 1
            continue
        key = src["key"]
        want = f"{c['x2']}/{verdict(c['x2'])}"
        live = next((lo for lo, co in (key.get("option_map") or {}).items() if co == want), None)
        r["n"] += 1
        if live is None:
            r["unmapped"] += 1
            continue
        gold = c.get("key") or key["choice"]
        gold = gold if str(gold).startswith("LIVE-") else f"LIVE-{gold}"
        r["correct"] += live == gold
    out = {a: {**r, "acc": round(100 * r["correct"] / r["n"], 1) if r["n"] else None} for a, r in res.items()}
    (EV / "m50-copy-baseline.json").write_text(json.dumps(out, indent=1))
    md = ["# M50 copy-the-case baseline (val)", "", "| arm | cells scored | copy accuracy % | verdict maps to no live option | no key |",
          "|---|---|---|---|---|"]
    md += [f"| {a} | {r['n']} | {r['acc']} | {r['unmapped']} | {r['no_key']} |" for a, r in sorted(out.items())]
    (EV / "m50-copy-baseline.md").write_text("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
