"""revised_comp never plans, keeps in set, or copies into an eval file an X1 with no rendered trace (O73, R140; 2026-12-15).
Code only: a fake store and stub scoring, no data files, no LLM."""
from __future__ import annotations

import json
import sys
import types
from pathlib import Path

import pytest

from pipeline.datasets import revised_comp as rc


class FakeStore:
    def __init__(self, root: Path, traced: set[str]):
        self.root = root
        self.traced = traced

    def has_trace(self, x1: str) -> bool:
        return x1 in self.traced

    def scenario(self, x1: str):
        case = types.SimpleNamespace(options={"O1": None, "O2": None})
        return types.SimpleNamespace(split="val", family=x1.split("-")[0], case=case)


def _cells():
    out = []
    for x1 in ("A-E1@v1", "B-E1@v1"):
        out.append({"cell": f"{x1}-rev", "x1": x1, "arm": "revised", "x2": f"{x1}-revise1", "key": "O2", "x1_gold": "O1",
                    "chain": [x1, f"{x1}-revise1"]})
        out.append({"cell": f"{x1}-self", "x1": x1, "arm": "self", "x2": x1, "key": "O1", "x1_gold": "O1", "chain": [x1]})
    return out


@pytest.fixture
def env(tmp_path, monkeypatch):
    root = tmp_path / "store"
    (root / "traces" / "_rejected" / "B-E1@v1").mkdir(parents=True)
    (root / "traces" / "_rejected" / "B-E1@v1" / "trace.yaml").write_text("diagnostics:\n  reason: 'gates: leak'\n")
    store = FakeStore(root, traced={"A-E1@v1"})
    monkeypatch.setattr(rc, "Store", lambda: store)
    monkeypatch.setattr(rc, "src_cells", _cells)
    monkeypatch.setattr(rc, "OUT", tmp_path / "out")
    stub = types.ModuleType("eval.analysis.revised_audit")
    stub.case_of = lambda store, sid: sid
    stub.deterministic = lambda a, b: {"margin": 1}
    monkeypatch.setitem(sys.modules, "eval.analysis.revised_audit", stub)
    return tmp_path, store


def test_plan_skips_trace_less_x1(env):
    tmp, _ = env
    summ = rc.cmd_plan()
    plan = json.loads((tmp / "out" / "plan-val.json").read_text())
    assert [p["x1"] for p in plan] == ["A-E1@v1"]
    assert summ["skipped_no_trace"] == {"B-E1@v1": "render dropped: gates: leak"}


def test_evalcells_never_copies_trace_less_x1(env, monkeypatch):
    tmp, _ = env
    cells_dir = tmp / "cells"
    cells_dir.mkdir()
    rows = [{"cell": "RC1-val-00000", "x1": "A-E1@v1", "arm": "revised", "x2": "A-c", "chain": ["A-E1@v1", "A-c"],
             "in_set": True, "twin_cell": "A-E1@v1-self", "key": "O2", "x1_gold": "O1"},
            {"cell": "RC1-val-00001", "x1": "B-E1@v1", "arm": "revised", "x2": "B-c", "chain": ["B-E1@v1", "B-c"],
             "in_set": True, "twin_cell": "B-E1@v1-self", "key": "O2", "x1_gold": "O1"}]
    (cells_dir / "cells-revised-comp-val.json").write_text(json.dumps(rows))
    monkeypatch.setattr(rc, "CELLS", cells_dir)
    monkeypatch.setattr(rc, "ROOT", tmp)
    (tmp / "results" / "pairs-v1" / "eval-val").mkdir(parents=True)
    rc.cmd_evalcells("val", [])
    got = json.loads((tmp / "results" / "pairs-v1" / "eval-val" / "cells-val-revcomp.json").read_text())
    assert {c["x1"] for c in got} == {"A-E1@v1"}
    assert {c["cell"] for c in got} == {"RC1-val-00000", "A-E1@v1-self"}
