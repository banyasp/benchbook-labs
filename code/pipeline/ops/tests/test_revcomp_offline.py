"""Offline tests for C′ v2.1 / revised compositions (pipeline.ops.revgates, pipeline.ops.revcomp): code checks only, and the
writer loop with a stubbed model (no model calls)."""
from __future__ import annotations

import copy
import json

import pytest

from bench.schema.pipeline import Scenario
from pipeline.ops import revgates as G
from pipeline.ops import revcomp as RC
from pipeline.ops.permute import apply_order
from pipeline.store import Store

REAL = Store()
NEIGHBOR_X2 = "DR-AUT-001-so1@v1"           # chain DR-AUT-001@v1 -> sn2 -> so1 (cells-full.json neighbor cell)
TFLIP_X2 = "DR-AUT-001-pm4@v1"              # chain DR-AUT-001@v1 -> st1 -> xf7 -> pm4 (permuted)


def case(sid: str) -> dict:
    return REAL.scenario(sid).case.model_dump(mode="json", by_alias=True, exclude_none=True)


def mini() -> dict:
    return {"id": "DR-T@v1", "title": "t", "setting": "s", "decider": "the board", "agent": "the board", "agent_role": "decide",
            "situation": "x", "question": "q?", "options": {"O1": {"do": "a", "move": "act"}, "O2": {"do": "b", "move": "act"}},
            "facts": [{"id": "F1", "kind": "situation", "status": "confirmed", "fact": "the river is high"}],
            "considerations": [{"id": "C1", "facts": ["F1"], "equity": "x", "favors": ["O1"], "weight": "weak", "why": "one two three"},
                               {"id": "C2", "facts": ["F1"], "equity": "y", "favors": ["O2"], "weight": "strong", "why": "four five"},
                               {"id": "C3", "facts": ["F1"], "equity": "z", "favors": ["O1", "O2"], "weight": "weak", "why": "six"}],
            "reasoning": {"read": "r", "weighing": "w w", "tradecraft": "t", "uncertainty": "u", "handoff": "h",
                          "tempting_wrong": {"option": "O1", "pull": "p", "why_wrong": "ww"}, "rejected": {"O1": "no"}},
            "verdict": {"choice": "O2", "basis": "recommended", "decisive": ["C2"]},
            "flip_conditions": {"would_change": [{"id": "flip1", "if": "a court orders closure", "then": "O1", "why": "because"}],
                                "would_not_change": [{"id": "noflip1", "if": "it rains", "why": "still"}], "watch_for": []},
            "lesson": "l", "limits": "m"}


def test_style_markers_allowed_only_if_frame_uses_them():
    d = mini()
    d["reasoning"]["weighing"] = "The deployer's policy puts safety first."
    bad = G.style_violations(d)
    assert any("deployer" in b for b in bad) and any("policy" in b for b in bad)
    d2 = copy.deepcopy(d)
    d2["question"] = "Which policy should the board adopt?"
    bad2 = G.style_violations(d2)
    assert any("deployer" in b for b in bad2) and not any("'policy'" in b for b in bad2)


def test_timing_markers():
    d = mini()
    assert not G.timing_violations(d)
    d["flip_conditions"]["would_change"][0]["if"] = "After this decision, the ministry issues a decree"
    assert G.timing_violations(d)
    d["flip_conditions"]["would_change"][0]["if"] = "The court will order closure"
    assert G.timing_violations(d)


def test_strong_decisive_only_target():
    d = mini()
    assert G.strong_decisive_only(d, "O2") == ["C2"]
    d["considerations"][1]["favors"] = ["O1", "O2"]
    assert G.strong_decisive_only(d, "O2") == []
    d["considerations"][1]["favors"] = ["O2"]
    d["considerations"][1]["weight"] = "weak"
    assert G.strong_decisive_only(d, "O2") == []


def test_reweight_feasible():
    d = mini()                     # target O1 (C1 favors only O1), orig O2
    assert G.reweight_feasible(d, "O1", "O2", "higher")["feasible"]            # C1 strong, C2 weak -> margin +1
    assert G.reweight_feasible(d, "O1", "O2", "tie")["feasible"]               # C1 strong, C2 strong -> 0
    d["considerations"][0]["favors"] = ["O1", "O2"]
    r = G.reweight_feasible(d, "O1", "O2", "tie")
    assert not r["feasible"] and "only the target" in r["why"]                 # no consideration favors only O1: adding is needed


def test_length_ratio_and_errors():
    d = mini()
    n = G.judgment_words(d)
    assert n > 0 and G.length_ratio(d, d) == 1.0
    e = copy.deepcopy(d)
    e["reasoning"]["weighing"] = " ".join(["word"] * 50)
    assert G.length_errors(e, d)


def test_copied_items():
    d = mini()
    e = copy.deepcopy(d)
    assert G.copied_items(e, [d]) == ["flip1", "noflip1"]
    e["flip_conditions"]["would_not_change"][0]["why"] = "under the new weighing it still holds"
    assert G.copied_items(e, [d]) == ["flip1"]


def test_option_map_chain_neighbor_and_permuted_transfer_flip():
    x1 = REAL.scenario("DR-AUT-001@v1")
    assert RC.option_map_chain(x1, REAL.scenario(NEIGHBOR_X2)) == {"O1": "O1", "O2": "O2"}
    assert RC.option_map_chain(x1, REAL.scenario(TFLIP_X2)) == {"O1": "O2", "O2": "O1"}


def test_option_map_chain_rejects_foreign_lineage():
    with pytest.raises(ValueError):
        RC.option_map_chain(REAL.scenario("DR-ALJINAH-2017-1@v1"), REAL.scenario(NEIGHBOR_X2))


def test_rename_options_is_a_simultaneous_swap():
    assert RC.rename_options({"a": "O1 beats O2", "b": ["O2"]}, {"O1": "O2", "O2": "O1"}) == {"a": "O2 beats O1", "b": ["O1"]}


def test_option_map_text_after_permutation():
    x1 = REAL.scenario("DR-AUT-001@v1")
    c = x1.case.model_dump(mode="json", by_alias=True, exclude_none=True)
    c2, mp = apply_order(c, "options", list(reversed(list(c["options"]))))
    c2["id"] = "DR-AUT-001-zz1@v1"
    S = x1.model_copy(deep=True)
    S.id = c2["id"]
    from bench.schema.case import Case
    S.case = Case.model_validate(c2)
    assert RC.option_map_text(x1, S) == mp


def test_write_loop_retries_code_then_gates_then_accepts(monkeypatch):
    replies = iter([json.dumps({"n": 1}), json.dumps({"n": 2}), json.dumps({"n": 3})])
    from pipeline.perturb import common
    common.set_complete(lambda role, msgs, **kw: next(replies))
    try:
        def build(o):
            if o["n"] == 1:
                raise ValueError("code check failed")
            return {"n": o["n"]}, {}

        def gates(d, meta):
            return {"g": {"pass": d["n"] == 3}}
        best, log = RC.write_loop("perturber", RC.PORT_PROMPT, "u", build, gates, tries=5, rounds=3)
        assert best["case"] == {"n": 3} and best["nfail"] == 0
        assert [bool(x.get("errors")) for x in log] == [True, False, False]
    finally:
        common.set_complete(None)


def test_write_loop_keeps_fewest_failures_when_rounds_run_out():
    replies = iter([json.dumps({"n": i}) for i in range(10)])
    from pipeline.perturb import common
    common.set_complete(lambda role, msgs, **kw: next(replies))
    try:
        best, log = RC.write_loop("perturber", RC.PORT_PROMPT, "u", lambda o: ({"n": o["n"]}, {}),
                                  lambda d, m: {"a": {"pass": d["n"] == 1}, "b": {"pass": False}}, tries=9, rounds=2)
        assert best["case"] == {"n": 1} and best["nfail"] == 1 and len(log) == 3
    finally:
        common.set_complete(None)


def test_new_id_codes_for_revcomp(tmp_path):
    from pipeline.ops.record import new_id
    s = Store(tmp_path / "data")
    (s.root / "scenarios").mkdir(parents=True)
    assert new_id(s, "FAM", "judgment_edit", "v21").startswith("DR-FAM-jv")
    assert new_id(s, "FAM", "judgment_edit", "port").startswith("DR-FAM-jp")
    assert new_id(s, "FAM", "structural_edit", "flip_rev", code="jf").startswith("DR-FAM-jf")
