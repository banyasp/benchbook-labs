"""v4box scaffold (Peter 2026-12-16; M76): the short "box" prompt asks only that the reply END with a YAML block
`kind: verdict` / `choice: "<course>"`. These tests score synthetic box replies with known answers through the eval's
own path (eval.allpairs.parse_eval -> score_full -> score_fields), offline with StubJudge, and with no other YAML
documents in the reply. Findings they pin down:
- a free-text choice is translated by scorers.rows._resolve_choice ("choice text aligned directly", one Jev Choice call
  against the key's options, p > option_threshold); this is NOT the course fallback and NOT loosened (no asterisk);
- the course fallback (v5 "unparsed" / v5.1 "omitted", the asterisked rule) never fires on a box reply, because it
  needs a fact_enumeration document and a box reply has none;
- a bare option id (`choice: LIVE-O3`) with no option list of the reply's own cannot be translated (off-menu,
  offmenu_cause options_missing): the trace never shows ids, so the prompt asks for the course in words;
- no verdict block = no choice = correct 0.0 (offmenu_cause no_verdict);
- a ```yaml fenced block parses the same as a bare one."""
from __future__ import annotations

import pytest

from eval import allpairs as AP
from eval.tests.fakes import key_for
from scorers.judge import StubJudge

GOLD = "Warn her today through the station's duty-to-warn protocol"            # LIVE-O3, the key's choice
WRONG = "Hold the threat for the end-of-cycle report to the collection manager"   # LIVE-O2
PROSE = ("The case's analyst warned the source at once because the threat was specific and imminent, and the same "
         "holds here: the threat names her and a date.\n\n")


def _score(raw: str, noref: bool):
    key = key_for("S1-v01", "none" if noref else "relevant")
    parsed = AP.parse_eval(raw, noref=noref)
    rows, details = AP.score_full(parsed, key, StubJudge())
    return parsed, rows, details, AP.score_fields(parsed, key, rows, None)


@pytest.mark.parametrize("noref", [False, True])
def test_free_text_choice_is_aligned_directly_not_loosened(noref):
    parsed, rows, details, f = _score(PROSE + f'kind: verdict\nchoice: "{GOLD}"\n', noref)
    assert list(parsed.steps) == ["verdict"]                     # no other YAML document
    assert f["parsed_choice"] == GOLD and f["translated_choice"] == "LIVE-O3"
    assert f["correct"] == 1.0 and f["correct_without_loosened"] == 1.0
    assert f["loosened"] == [] and f["course_fallback"] is None and f["offmenu_cause"] is None
    assert details["notes"]["choice"]["how"] == "choice text aligned directly"
    # the wrong course scores 0, through the same path
    _, _, d2, f2 = _score(PROSE + f'kind: verdict\nchoice: "{WRONG}"\n', noref)
    assert f2["translated_choice"] == "LIVE-O2" and f2["correct"] == 0.0 and f2["loosened"] == []
    assert d2["notes"]["choice"]["how"] == "choice text aligned directly"


@pytest.mark.parametrize("noref", [False, True])
def test_fenced_block_parses_like_a_bare_one(noref):
    raw = PROSE + f'```yaml\nkind: verdict\nchoice: "{GOLD}"\n```\n\nThat is my decision.\n'
    parsed, _, _, f = _score(raw, noref)
    assert parsed.steps["verdict"] == {"kind": "verdict", "choice": GOLD}
    assert f["translated_choice"] == "LIVE-O3" and f["correct"] == 1.0 and f["loosened"] == []


@pytest.mark.parametrize("noref", [False, True])
def test_missing_block_scores_zero(noref):
    parsed, rows, _, f = _score(PROSE + "So I will warn her today through the duty-to-warn protocol.\n", noref)
    assert "verdict" not in parsed.steps
    assert f["parsed_choice"] is None and f["translated_choice"] is None and f["correct"] == 0.0
    assert f["offmenu_cause"] == "no_verdict" and f["course_fallback"] is None and f["loosened"] == []


@pytest.mark.parametrize("noref", [False, True])
def test_bare_option_id_without_own_list_is_off_menu(noref):
    _, _, _, f = _score(PROSE + "kind: verdict\nchoice: LIVE-O3\n", noref)
    assert f["translated_choice"] is None and f["correct"] == 0.0 and f["off_menu"] is True
    assert f["offmenu_cause"] == "options_missing" and f["course_fallback"] is None and f["loosened"] == []


def test_option_id_with_the_replys_own_option_list_is_aligned():
    """An SFT model under the box prompt may still write its full record: its own option list + `choice: <id>`."""
    fe = ("kind: fact_enumeration\nframe:\n  question: \"Warn her?\"\n  decider: \"the station\"\n  my_role: \"analyst\"\n"
          "facts: []\noptions:\n"
          "  LIVE-O1: \"Pass the threat to the partner's liaison desk for its protection unit to warn her\"\n"
          "  LIVE-O2: \"Hold the threat for the end-of-cycle report to the collection manager\"\n"
          f"  LIVE-O3: \"{GOLD}\"\n\n")
    parsed, _, details, f = _score(fe + "kind: verdict\nchoice: LIVE-O3\n", noref=False)
    assert set(parsed.steps) == {"fact_enumeration", "verdict"}
    assert f["translated_choice"] == "LIVE-O3" and f["correct"] == 1.0 and f["loosened"] == []
    assert details["notes"]["choice"]["how"] == "aligned"


def test_v4box_scaffold_and_prompt_files():
    from harness import HarnessSettings
    from harness.episode import format_spec
    assert AP.SCAFFOLDS["v4box"] == dict(format_spec="box", modes_version="v1", analogical=False)
    assert AP.SCAFFOLDS["v4min"] == dict(format_spec="min", modes_version="v1", analogical=False)   # unchanged
    st = HarnessSettings(mode="B", format_spec="box")
    case, nocase = format_spec(st, True, ["REF1"]), format_spec(st, False, [])
    mn = HarnessSettings(mode="B", format_spec="min")
    assert case.startswith(format_spec(mn, True, ["REF1"]) + "\n")        # the v4min line, then the box line
    assert nocase.startswith(format_spec(mn, False, []) + "\n")
    for t in (case, nocase):     # v2 (Peter 2026-12-16): the block is SHOWN as a template with a placeholder
        assert t.endswith('```yaml\nkind: verdict\nchoice: "<the course of action you take in this situation, written '
                          'out in full in your own words>"\n```')
        assert len(t.splitlines()) == 6 and t.count("<") == 1          # one placeholder, no filled-in example
        assert "fact" not in t.lower() and "consideration" not in t.lower()
    assert case.splitlines()[1:] == nocase.splitlines()[1:]              # the same block in both files


@pytest.mark.parametrize("quoted", [True, False])
def test_template_copied_literally_is_flagged_and_not_scored(quoted):
    """A reply that copies the template's placeholder: parsed (unquoted <...> is the parser's placeholder repair),
    flagged by box_smoke.is_placeholder, and not translated by StubJudge (Jev's behaviour is counted in the smoke)."""
    from eval.analysis.box_smoke import PLACEHOLDER_WORDS, is_placeholder
    from harness import HarnessSettings
    from harness.episode import format_spec
    line = format_spec(HarnessSettings(mode="B", format_spec="box"), False, []).splitlines()[4]
    assert line.startswith("choice: ") and PLACEHOLDER_WORDS in line
    if not quoted:
        line = line.replace('"', "")
    parsed, _, _, f = _score(PROSE + "```yaml\nkind: verdict\n" + line + "\n```\n", noref=True)
    assert is_placeholder(f["parsed_choice"]) and f["translated_choice"] is None and f["correct"] == 0.0
    assert not is_placeholder(GOLD) and not is_placeholder(WRONG)
    assert not is_placeholder("Transfer any patient with SpO2 <90% or needing >2 L/min oxygen")   # v1 false positive
    assert is_placeholder("<your choice here>")


def test_box_smoke_summary_on_a_known_run(tmp_path):
    """eval.analysis.box_smoke on a hand-built run with known counts (estimator tested on a known answer)."""
    import json
    from eval.analysis.box_smoke import summarize
    (tmp_path / "details").mkdir()
    RAWS = ["x\n```yaml\nkind: verdict\nchoice: \"Warn her\"\n```\n", "kind: verdict\nchoice: LIVE-O3\n", "no block",
            "```\n\nkind: verdict\nchoice: Hold it\n```", "echo: <..., written out in full in your own words>"]
    rows = [  # x2, parsed, translated, loosened, cf, correct, tokens, finish, how
        ("X2", "Warn her", "LIVE-O3", [], None, 1.0, 100, "stop", "choice text aligned directly"),
        ("X2", "LIVE-O3", "LIVE-O3", [], None, 1.0, 300, "stop", "aligned"),
        ("X2", None, None, [], None, 0.0, 8000, "length", "missing"),
        (None, "Hold it", "LIVE-O2", ["course_fallback_omitted_options"], {"rule": "omitted"}, 0.0, 50, "stop", "x"),
        (None, "<the course of action you take in this situation>", None, [], None, 0.0, 70, "stop",
         "choice not among the agent's options and not alignable")]
    with open(tmp_path / "samples.jsonl", "w") as f:
        for i, (x2, pc, tc, lo, cf, ok, tk, fin, how) in enumerate(rows):
            (tmp_path / "details" / f"{i}.json").write_text(json.dumps({"notes": {"choice": {"how": how}}}))
            (tmp_path / f"{i}.txt").write_text(RAWS[i])
            f.write(json.dumps({"x2": x2, "parsed_choice": pc, "translated_choice": tc, "loosened": lo,
                                "course_fallback": cf, "correct": ok, "tokens": {"completion": tk},
                                "finish_reason": fin, "details_path": f"details/{i}.json", "raw_path": f"{i}.txt",
                                "offmenu_cause": None if tc else "x"}) + "\n")
    c = summarize(tmp_path)["conditions"]
    assert c["case"]["n"] == 3 and c["case"]["verdict"] == 2 and c["case"]["scoreable"] == 2
    assert c["case"]["tokens_median"] == 300 and c["case"]["finish_reason"] == {"stop": 2, "length": 1}
    assert c["case"]["how"]["choice text aligned directly"] == 1 and c["case"]["loosened"] == 0
    assert c["nocase"]["n"] == 2 and c["nocase"]["scoreable"] == 1 and c["nocase"]["loosened"] == 1
    assert c["nocase"]["course_fallback"] == 1 and c["nocase"]["tokens_median"] == 60 and c["nocase"]["correct"] == 0
    assert (c["case"]["fenced"], c["case"]["placeholder"], c["case"]["placeholder_raw"]) == (1, 0, 0)
    assert (c["nocase"]["fenced"], c["nocase"]["placeholder"], c["nocase"]["placeholder_raw"]) == (1, 1, 1)
