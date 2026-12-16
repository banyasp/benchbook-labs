"""in_set filter in eval.allpairs (Peter 2026-12-16, P15): cells marked in_set: false are skipped on new runs."""
import json

from eval import allpairs


def test_filter_in_set_known_answer():
    cells = [{"cell": "a", "x1": "X@v1", "x2": "Y@v1"}, {"cell": "b", "x1": "X@v1", "x2": "Z@v1", "in_set": True},
             {"cell": "c", "x1": "X@v1", "x2": "W@v1", "in_set": False}]
    kept, dropped = allpairs.filter_in_set(cells)
    assert [c["cell"] for c in kept] == ["a", "b"]
    assert [c["cell"] for c in dropped] == ["c"]


def test_real_file_counts():
    # cells-val-m48.r69b.json: every in_set false cell is dropped, nothing else
    p = "data/datasets/pairs-v1/backflip-repair/cells-val-m48.r69b.json"
    cells = json.load(open(p))
    kept, dropped = allpairs.filter_in_set(cells)
    assert len(kept) + len(dropped) == len(cells)
    assert all(c.get("in_set") is False for c in dropped)
    assert len(dropped) == sum(1 for c in cells if c.get("in_set") is False)
