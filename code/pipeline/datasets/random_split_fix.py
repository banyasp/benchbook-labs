"""Redraw the served case of `random` cells whose X2 is a test-split scenario (O46 / R111, Peter 2026-12-11:
"rebuild them").

`pairs_v1.assemble` draws a random cell's X2 from every pilot anchor regardless of split. SFT dropped random cells
whose served anchor was not train, but the val cells kept theirs, so 23 of 61 val random cells served a test case.

This redraws X2 for every random cell whose X1 is val (`--x1-split`) and whose X2 is test. The pool is the train-split anchors of
the same build, with the same rule as `assemble` (different family and, when possible, different domain). Each redraw
is seeded by the cell id, so it is reproducible and independent of file order. The cell id, X1, key and arm stay the
same; `x2_replaced` records the old X2 and why.

Usage (writes a versions/ copy of each file before rewriting it):
  PYTHONPATH=code .venv-evals/bin/python -m pipeline.datasets.random_split_fix \
      data/datasets/pairs-v1/cells-full.json results/pairs-v1/eval-val/cells-val.json ...
  --check only reports (no writes).
"""
from __future__ import annotations

import argparse
import json
import random
import shutil
import sys
from pathlib import Path

from pipeline.datasets.pairs_v1 import OUT, ROOT
from pipeline.store import Store

WHY = "O46/R111 (2026-12-11): old X2 was test-split; redrawn from train anchors (Peter: rebuild)"


def anchors(tag: str = "full") -> list[str]:
    b = json.loads((OUT / f"build-{tag}.json").read_text())
    inp = Path(b["inputs"]) if Path(b["inputs"]).is_absolute() else ROOT / b["inputs"]
    return [l.split()[0] for l in inp.read_text().splitlines() if l.strip() and not l.startswith("#")]


_SPLIT: dict[str, str] = {}


def split_check(cells: list[dict], store: Store, x1_split: str | None = None) -> list[dict]:
    """Every served X2 that is test-split while its X1 is not (only X1s of `x1_split`, if given). Empty = clean."""
    def split(x):
        if x not in _SPLIT:
            _SPLIT[x] = store.scenario(x).split
        return _SPLIT[x]
    return [c for c in cells if c.get("x2") and (x1_split is None or split(c["x1"]) == x1_split)
            and split(c["x2"]) == "test" and split(c["x1"]) != "test"]


def redraw(cells: list[dict], store: Store, ids: list[str], x1_split: str | None = None) -> list[dict]:
    meta = {x: store.scenario(x) for x in ids}
    train = sorted(x for x in ids if meta[x].split == "train")
    changed = []
    for c in split_check(cells, store, x1_split):
        if c["arm"] != "random":
            raise SystemExit(f"non-random cell serves a test case: {c['cell']} ({c['arm']}); not handled here")
        x = store.scenario(c["x1"])
        pool = [y for y in train if meta[y].family != x.family and meta[y].domain != x.domain] or \
               [y for y in train if meta[y].family != x.family]
        new = random.Random(f"pairs-v1|random-trainonly|{c['cell']}").choice(pool)
        c["x2_replaced"] = {"old_x2": c["x2"], "old_x2_gold": c.get("x2_gold"), "why": WHY}
        c["x2"], c["chain"], c["x2_gold"] = new, [new], meta[new].case.verdict.choice
        changed.append(c)
    return changed


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="+")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--tag", default="full")
    ap.add_argument("--x1-split", default="val", help="redraw only cells whose X1 has this split (default val: train-X1"
                    " random cells with a non-train X2 were already excluded from SFT; rewriting them would change what"
                    " a rebuild of the SFT data picks up). 'any' = all non-test X1s")
    a = ap.parse_args(argv)
    store, ids = Store(), anchors(a.tag)
    xs = None if a.x1_split == "any" else a.x1_split
    draws = {}
    bad_total = 0
    for f in a.files:
        p = Path(f)
        cells = json.loads(p.read_text())
        bad = split_check(cells, store, xs)
        bad_total += len(bad)
        print(f"{f}: {len(cells)} cells, {len(bad)} serve a test case to a non-test X1"
              f" ({sorted({c['arm'] for c in bad})})")
        if a.check or not bad:
            continue
        changed = redraw(cells, store, ids, xs)
        for c in changed:  # the same cell id must get the same X2 in every file
            if draws.setdefault(c["cell"], c["x2"]) != c["x2"]:
                raise SystemExit(f"inconsistent redraw for {c['cell']}")
        vdir = p.parent / "versions"
        vdir.mkdir(exist_ok=True)
        shutil.copy2(p, vdir / f"{p.stem}.v-before-random-split-fix{p.suffix}")
        p.write_text(json.dumps(cells, indent=1))
        assert not split_check(json.loads(p.read_text()), store, xs)
        print(f"  rewrote {len(changed)} cells; old copy in {vdir.name}/")
    return 0 if (a.check and bad_total == 0) or not a.check else 1


if __name__ == "__main__":
    sys.exit(main())
