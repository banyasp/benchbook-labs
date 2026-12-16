"""Out-of-set count (Peter's ruling, 2026-12-16 ~4 PM ET): cells whose gold `via` is a back-flip route (i) could not
repair go out of set. Counts, per split x cell file x arm, the source cells (data/datasets/pairs-v1 and the val / test eval
files) that pipeline.ops.backflip_repair_cells.mark_cell marks: flip arms whose chain holds the flip of an unrepaired
unit (out of set), and distinguished cells built on one (flag only; whether the stripped condition is the unrepaired
back-flip). Rebuilds main's ad hoc query (cells-full same_domain_flip 80, transfer_flip 27; full-ext flip_neighbor 57)
as saved code. No LLM.

    PYTHONPATH=code .venv/bin/python -m eval.analysis.backflip_oos_count [--era current|r69]
Output: results/backflip-repair/oos-count.<era>.json
"""
from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]


def main(argv=None):
    from pipeline.ops.backflip_repair_cells import SPLIT_FILES, _load_cells, _split_of, mark_cell, unrepaired_units
    from pipeline.store import Store
    ap = argparse.ArgumentParser()
    ap.add_argument("--era", default="current")
    a = ap.parse_args(argv)
    store = Store()
    out = {"era": a.era, "units": {}, "cells": {}, "distinguished": {}}
    for split in ("train", "val", "test"):
        us = unrepaired_units(split, a.era)
        out["units"][split] = {"n": len(us), "by_route_i": dict(Counter(u["route_i"] for u in us)),
                               "by_kind": dict(Counter(u["P_kind"] for u in us))}
        by_xf = defaultdict(list)
        for u in us:
            by_xf[u["xf"]].append(u)
        for name, (path, _) in SPLIT_FILES[split].items():
            cnt, dist = Counter(), Counter()
            for c in _load_cells(path):
                if not any(x in by_xf for x in (c.get("chain") or [])) and c.get("chain"):
                    continue
                if _split_of(store, c) != split:
                    continue
                oos, flag = mark_cell(c, by_xf)
                if oos:
                    cnt[c.get("arm")] += 1
                if flag:
                    dist[str(flag["stripped_is_the_unrepaired_back_flip"])] += 1
            if cnt:
                out["cells"][f"{split}|{name}"] = dict(cnt)
            if dist:
                out["distinguished"][f"{split}|{name}"] = dict(dist)
    tot = Counter()
    for k, v in out["cells"].items():
        if k.split("|")[1] in ("full", "full-ext"):
            tot.update(v)
    out["pairs_v1_full_and_ext_all_splits"] = dict(tot)
    p = ROOT / "results" / "backflip-repair" / f"oos-count.{a.era}.json"
    p.write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
