"""pairgold for the revised-composition cells (pipeline.sft.revcomp_gold): no model calls (own-case and flip cells need no
aligner). Uses the val cells file of the build (data/datasets/pairs-v1/cells-revised-comp-val.json) when present."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from pipeline.sft.pairgold import Skip, pair_gold
from pipeline.store import Store

ROOT = Path(__file__).resolve().parents[4]
CELLS = ROOT / "data/datasets/pairs-v1/cells-revised-comp-val.json"


def cells(arm: str) -> list[dict]:
    if not CELLS.exists():
        pytest.skip("no revised-composition cells file")
    out = [c for c in json.loads(CELLS.read_text()) if c["arm"] == arm and c["in_set"]]
    if not out:
        pytest.skip(f"no in-set {arm} cell")
    return out


def no_llm(_):
    raise AssertionError("the aligner must not be called for this arm")


def test_own_case_revised_live_side_is_cprime_in_x1_ids():
    st = Store()
    for c in cells("revised")[:5]:
        b = pair_gold(st, c, call=no_llm)
        assert b.pair.relation == "follows" and b.pair.choice.endswith("/" + c["key"])
        assert b.T.case.verdict.choice == c["key"]                       # C′'s verdict renamed into X1's option ids
        X1 = st.scenario(c["x1"])
        assert {o: x.do for o, x in b.T.case.options.items()} == {o: x.do for o, x in X1.case.options.items()}
        assert not b.pair.consideration_map.corresponding                # live K is C′'s K
        assert b.strategy["F"] == "identity"


def test_revised_flip_via_is_the_back_flip_and_maps_to_the_key():
    from pipeline.ops.record import load_any
    from pipeline.ops.revcomp import option_map_chain
    st = Store()
    for c in cells("revised_same_domain_flip")[:5]:
        b = pair_gold(st, c, call=no_llm)
        X1, X2 = st.scenario(c["x1"]), load_any(st, c["x2"])
        om = option_map_chain(X1, X2)
        assert b.pair.relation == "flips" and b.pair.choice.endswith("/" + c["key"])
        backs = [w.id for w in X2.case.flip_conditions.would_change if w.then == om[c["key"]]]
        assert [v.rpartition("/")[2] for v in b.pair.via] == backs and backs
        assert X2.case.verdict.choice != om[c["key"]]                    # the served verdict departs from the key


def test_follows_composition_checks_served_verdict():
    st = Store()
    c = dict(cells("revised_noflip")[0])
    b = pair_gold(st, c, call=no_llm)
    assert b.pair.relation == "follows"
    bad = dict(c, key=c["x1_gold"])                                       # a wrong key must not pass silently
    with pytest.raises(Skip):
        pair_gold(st, bad, call=no_llm)
