"""R138 fix (allpairs-scoring-v5.2, 2026-12-15): the via rows are scored through eval.allpairs.score_full with the served
case and the lineage via key. Uses the real store and one stored val reply (M67's example); skipped when the box data
is absent. Offline: StubJudge (the via rows on the agent-options-map path never ask the judge)."""
from __future__ import annotations

from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
RUN = ROOT / "results/pairs-v1/eval-val/sft-gen3-v4minB"
X1 = "DR-CORPUS-INC-ANONYMOUS-LETTER-ALLEGING-SOVIET-TREACHE-NX-8567d8c4-E8@v1"
X2 = "DR-CORPUS-INC-ANONYMOUS-LETTER-ALLEGING-SOVIET-TREACHE-pm1@v1"
RAW = RUN / "raw" / ("sft_same_domain_flip_DR-CORPUS-INC-ANONYMOUS-LETTER-ALLEGING-SOVIET-TREACHE-NX-8567d8c4-E8_v1_"
                     "DR-CORPUS-INC-ANONYMOUS-LETTER-ALLEGING-SOVIET-TREACHE-pm1_v1_0.txt")

pytestmark = pytest.mark.skipif(not RAW.is_file(), reason="M67 example reply not on this box")


@pytest.fixture(scope="module")
def env():
    from eval import allpairs as AP
    from pipeline.project.project import gold_for
    from pipeline.store import Store
    from scorers.judge import StubJudge
    store = Store()
    key = gold_for(AP.none_pair(store, X1, "pilot2"), store)[1]
    return AP, store, key, StubJudge()


def _score(env, raw: str, served=True):
    AP, store, key, judge = env
    parsed = AP.parse_eval(raw, noref=False)
    vkey, info = AP.cell_via_key(store, X1, X2, "same_domain_flip", key)
    sv = AP.rebuild_served(store, X2) if served else None
    rows, details = AP.score_full(parsed, key, judge, sv, vkey if served else None)
    return rows, details, info


def test_via_key_from_lineage(env):
    AP, store, key, _ = env
    vkey, info = AP.cell_via_key(store, X1, X2, "same_domain_flip", key)
    assert info == {"arm": "same_domain_flip", "option_map": "lineage", "via": "back-flip"}
    assert vkey.via == [f"{X2}/flip1"]
    assert vkey.option_map[key.choice] == f"{X2}/O3"
    assert key.via is None                       # X1's own key is untouched
    _, info_r = AP.cell_via_key(store, X1, X2, "random", key)
    assert "via" not in info_r                   # non-flip arm: no via in the key


def test_rebuild_served_matches_episode(env):
    """The rescore's rebuilt case = what build_pair_episode served (prefix REF1, card view full)."""
    AP, store, _, _ = env
    from harness import HarnessSettings
    from harness.pairs import build_pair_episode
    pair = AP.case_pair(AP.none_pair(store, X1, "pilot2"), X2)
    ep = build_pair_episode(pair, store, HarnessSettings(mode="B"), ar_prompt=True)
    a, b = list(ep.served), AP.rebuild_served(store, X2)
    assert [s.prefix for s in a] == [s.prefix for s in b] == ["REF1"]
    assert a[0].table == b[0].table and a[0].yaml() == b[0].yaml()


def test_m67_example_consistent(env):
    rows, details, _ = _score(env, RAW.read_text())
    assert rows["via_consistent"] == 1 and rows["via_match"] == 1
    assert details["notes"]["via_consistent"]["path"] == "agent options map"
    before, _, _ = _score(env, RAW.read_text(), served=False)     # v5.1 behaviour: the R138 symptom
    assert before["via_consistent"] == 0 and before["via_match"] is None


def test_other_rows_unchanged(env):
    """Passing the served case changes only the two via rows."""
    new, _, _ = _score(env, RAW.read_text())
    old, _, _ = _score(env, RAW.read_text(), served=False)
    diff = {k for k in set(new) | set(old) if new.get(k) != old.get(k)}
    assert diff == {"via_match", "via_consistent"}


def test_inconsistent_choice_scores_0(env):
    raw = RAW.read_text().replace("kind: verdict\nchoice: LIVE-O3", "kind: verdict\nchoice: LIVE-O1")
    assert "choice: LIVE-O1" in raw
    rows, details, _ = _score(env, raw)
    assert rows["via_consistent"] == 0
    assert details["notes"]["via_consistent"]["choice_maps_to"] == f"{X2}/O1"


def test_nonexistent_via_scores_0(env):
    raw = RAW.read_text().replace("via: [REF1-flip1]", "via: [REF1-flip9]")
    assert "REF1-flip9" in raw
    rows, details, _ = _score(env, raw)
    assert rows["via_consistent"] == 0 and rows["via_match"] == 0
    assert details["notes"]["via_consistent"]["path"] == "invalid via"
