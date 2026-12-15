"""R138 fix (2026-12-15): via-key coverage per arm. For every cell of the given cell files, `eval.allpairs.cell_via_key`
on X1's eval key (cell key applied as the eval does) -> did the arm get a lineage option map and a via? Also checks that
the lineage chain (X2's lineage steps) starts at X1 where the cell has a chain. No LLM call.

    PYTHONPATH=code python -m eval.analysis.r138_via_coverage results/pairs-v1/eval-val/cells-val-m48.json ...
"""
from __future__ import annotations

import json
import sys
from collections import Counter, defaultdict


def main(paths):
    from eval.allpairs import cell_key, cell_via_key, none_pair
    from pipeline.project.project import gold_for
    from pipeline.store import Store
    store, keys = Store(), {}
    out = {}
    for p in paths:
        cells = json.load(open(p))
        cells = cells["cells"] if isinstance(cells, dict) else cells
        tab = defaultdict(Counter)
        for c in cells:
            x1, x2, arm = c["x1"], c["x2"], c["arm"]
            if x1 not in keys:
                try:
                    keys[x1] = gold_for(none_pair(store, x1, "pilot2"), store)[1]
                except FileNotFoundError:                 # no rendered trace: the eval cannot run this cell either
                    keys[x1] = None
            key = keys[x1]
            if key is None:
                tab[arm]["skipped (X1 has no trace)"] += 1
                continue
            if c.get("key") and c["key"] != c.get("x1_gold"):
                key = cell_key(store, x1, key, c["key"])
            sref = c["served_case"] if isinstance(c.get("served_case"), str) else None
            vk, info = cell_via_key(store, x1, x2, arm, key, sref)
            tab[arm]["cells"] += 1
            tab[arm][f"option_map={'lineage' if info.get('option_map') == 'lineage' else 'none'}"] += 1
            tab[arm][f"via={info.get('via', 'not a flip arm')[:60]}"] += 1
            if vk.via:
                tab[arm][f"via items={len(vk.via)}"] += 1
        out[p] = {a: dict(v) for a, v in sorted(tab.items())}
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main(sys.argv[1:])
