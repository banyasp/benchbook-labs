"""Test-split distinguished and hard-negative eval cells (Claude, 2026-12-13 night), the same construction as the val
cells of M39 (`results/pairs-v1/eval-val/cells-val-gen2dist.json`): every source cell whose code-only strip passed
the leak gate (`pipeline.sft.gen2_cells strip --align`, results/sft/gen-test-dist/strip-test.jsonl). All passing
strips are kept (val kept a balanced subset); gold = the source cell's key (distinguished: the flipped choice;
hardneg: the follows choice). New files only; the test split is not evaluated here.

    PYTHONPATH=code .venv/bin/python -m pipeline.datasets.test_dist_cells
-> data/datasets/pairs-v1/cells-test-gen2dist.json, data/datasets/pairs-v1/served-cases-test-gen2.json
"""
from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
STRIP = ROOT / "results/sft/gen-test-dist/strip-test.jsonl"
SERVED = "data/datasets/pairs-v1/served-cases-test-gen2.json"
OUT = ROOT / "data/datasets/pairs-v1/cells-test-gen2dist.json"


def main():
    src = {c["cell"]: c for c in json.load(open(ROOT / "results/sft/gen-test-dist/cells.json"))}
    cells, served = [], {}
    for l in open(STRIP):
        r = json.loads(l)
        if not r.get("pass"):
            continue
        s = src[r["src_cell"]]
        cid = f"G2T{'D' if r['arm'] == 'distinguished' else 'H'}-{r['src_cell']}"
        served[cid] = r["case"]
        cells.append({"arm": r["arm"], "src_arm": r["src_arm"], "src_cell": r["src_cell"], "x1": s["x1"], "x2": s["x2"],
                      "chain": s["chain"], "x1_gold": s.get("x1_gold"), "key": s.get("key"),
                      "key_source": s.get("key_source"), "x1_has_trace": True, "cell": cid,
                      "served_case": f"{SERVED}#{cid}", "strip_cond": r.get("cond"),
                      "leak_stripped": r.get("leak_stripped")})
    (ROOT / SERVED).write_text(json.dumps(served, ensure_ascii=False))
    OUT.write_text(json.dumps(cells, indent=1, ensure_ascii=False))
    print(len(cells), dict(Counter(c["arm"] for c in cells)), "X1s", len({c["x1"] for c in cells}), "->", OUT)


if __name__ == "__main__":
    main()
