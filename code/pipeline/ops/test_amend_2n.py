"""Test declaration amendment 2n (Peter, 2026-12-17): drop the 5 eval-only (hand-drafted) scenarios from the test set.

Writes NEW frozen cell files next to the old ones (the old files are never modified):
    cells-test-m49.r69h-rf4.json   -> cells-test-m49.r69h-rf4-2n.json
    cells-test-gen2dist.r69h.json  -> cells-test-gen2dist.r69h-2n.json
An in-set cell is marked in_set: false, out_reason: "amendment-2n eval-only" if its X1 or its served X2 belongs to one
of the eval-only families (AUT-001, INT-301, OVS-301, REL-301). Family = the scenario's folder under
data/store/scenarios/. Expected (amendment 2n, counted by main): 56 of 2,249 and 1 of 547.

    PYTHONPATH=code .venv/bin/python -m pipeline.ops.test_amend_2n build    # writes, asserts 56 / 1
    PYTHONPATH=code .venv/bin/python -m pipeline.ops.test_amend_2n check    # recounts the written files
"""
import hashlib
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[3]
BF = ROOT / "data/datasets/pairs-v1/backflip-repair"
EVAL_ONLY_FAMILIES = {"AUT-001", "INT-301", "OVS-301", "REL-301"}
REASON = "amendment-2n eval-only"
PAIRS = [("cells-test-m49.r69h-rf4.json", "cells-test-m49.r69h-rf4-2n.json", 56, 2249),
         ("cells-test-gen2dist.r69h.json", "cells-test-gen2dist.r69h-2n.json", 1, 547)]


def family_map():
    return {p.stem: p.parent.name for p in (ROOT / "data/store/scenarios").glob("*/*.yaml")}


def excluded(c, fam):
    for k in ("x1", "x2"):
        if c[k] not in fam:
            raise KeyError(f"{c['cell']}: {k} {c[k]} not in the store")
    return fam[c["x1"]] in EVAL_ONLY_FAMILIES or fam[c["x2"]] in EVAL_ONLY_FAMILIES


def build():
    fam = family_map()
    for src, dst, want, want_in in PAIRS:
        cells = json.load(open(BF / src))
        n_in = sum(c.get("in_set") is not False for c in cells)
        n = 0
        for c in cells:
            if c.get("in_set") is not False and excluded(c, fam):
                c["in_set"] = False
                c["out_reason"] = REASON
                n += 1
        assert (n_in, n) == (want_in, want), (src, n_in, n)
        out = BF / dst
        assert not out.exists(), f"{out} exists (frozen; not overwritten)"
        out.write_text(json.dumps(cells, indent=1) + "\n")
        print(f"{dst}: {n} of {n_in} excluded -> {n_in - n} in set; sha256 "
              f"{hashlib.sha256(out.read_bytes()).hexdigest()}")


def check():
    fam = family_map()
    for src, dst, want, want_in in PAIRS:
        a, b = json.load(open(BF / src)), json.load(open(BF / dst))
        assert len(a) == len(b) and all(x["cell"] == y["cell"] for x, y in zip(a, b))
        ex = [y for y in b if y.get("out_reason") == REASON]
        changed = [y for x, y in zip(a, b) if x != y]
        assert len(ex) == want == len(changed) and all(excluded(y, fam) for y in ex)
        n_in = sum(y.get("in_set") is not False for y in b)
        assert not any(excluded(y, fam) for y in b if y.get("in_set") is not False)
        print(f"{dst}: excluded {len(ex)}, in set {n_in}, X1s in set {len({y['x1'] for y in b if y.get('in_set') is not False})}; ok")


if __name__ == "__main__":
    {"build": build, "check": check}[sys.argv[1]]()
