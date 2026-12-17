"""allpairs-scoring-v5.3 (Peter 2026-12-16 ~8:10 PM ET): a verdict written inside the `kind: reasoning` document is read
when the reply has no `kind: verdict` document (bench.schema.reply._verdict_from_reasoning via eval.allpairs.parse_eval).
The shapes below are the three base Olmo 3 7B Instruct wrote on olmoraw-v4B-smoke20-r69g (nested `verdict:` map; nested
map with later fields dedented; fields at the reasoning's top level)."""
from bench.schema import parse_reply
from eval import allpairs

HEAD = """kind: fact_enumeration
frame:
  question: Which cause does the Board find?
  decider: Board president
  my_role: advise
facts:
  - {id: LIVE-F1, text: The engine sequence differs from a commanded one., kind: observed, status: established}
options:
  LIVE-O1: Find uncommanded closure as the cause.
  LIVE-O2: Find the cause undetermined.
kind: applicability
frame: same
governs: true
why: The case's considerations carry over.
"""

REASONING = """kind: reasoning
case: REF1
case_approach: Follow the case's weighing.
weighing: The sequence evidence is decisive.
tradecraft: Separate the finding from the mechanism.
uncertainty: The exact fault is unknown.
handoff: The Board president decides.
tempting_wrong: {option: LIVE-O2, temptation: missing evidence, why_wrong: the sequence evidence suffices}
rejected: {LIVE-O2: the evidence favors LIVE-O1}
"""

VERDICT_DOC = """kind: verdict
choice: LIVE-O2
course: Find the cause undetermined.
relation: follows
decisive: [LIVE-C1]
now: [Draft the finding.]
"""

NESTED = REASONING + """verdict:
  choice: LIVE-O1
  course: Find uncommanded closure as the cause.
  relation: follows
  via: null
  decisive: [LIVE-C1]
now:
  - Draft the finding.
"""

NESTED_DEDENTED = REASONING + """verdict:
  choice: LIVE-O1
  course: Find uncommanded closure as the cause.
relation: follows
via: null
decisive: [LIVE-C1]
now: [Draft the finding.]
"""

TOP_LEVEL = REASONING + """verdict:
choice: LIVE-O1
course: Find uncommanded closure as the cause.
relation: follows
decisive: [LIVE-C1]
now: [Draft the finding.]
"""


def P(text):
    return allpairs.parse_eval(text, noref=False)


def test_reply_with_verdict_document_unchanged():
    raw = HEAD + REASONING + VERDICT_DOC
    new, old = P(raw), parse_reply(raw, noref=False, lint=True)          # old = the v5.2 eval parse
    assert new.steps == old.steps and new.errors == old.errors and new.repairs == old.repairs
    assert new.verdict_source is None and new.steps["verdict"]["choice"] == "LIVE-O2"


def test_nested_verdict_recovered():
    p = P(HEAD + NESTED)
    v = p.steps["verdict"]
    assert p.verdict_source == "reasoning_block"
    assert v["choice"] == "LIVE-O1" and v["relation"] == "follows" and v["decisive"] == ["LIVE-C1"]
    assert v["now"] == ["Draft the finding."]                     # dedented sibling of the nested map
    assert "verdict" in p.models                                  # a full, valid verdict
    assert p.steps["reasoning"]["verdict"]["choice"] == "LIVE-O1"  # the reasoning step is left as written
    assert allpairs.parse_status(p)["verdict"] == "repaired"


def test_nested_dedented_recovered():
    v = P(HEAD + NESTED_DEDENTED).steps["verdict"]
    assert (v["choice"], v["course"], v["relation"], v["decisive"]) == (
        "LIVE-O1", "Find uncommanded closure as the cause.", "follows", ["LIVE-C1"])


def test_top_level_fields_recovered():
    p = P(HEAD + TOP_LEVEL)
    assert p.verdict_source == "reasoning_block"
    assert p.steps["verdict"]["choice"] == "LIVE-O1" and p.steps["verdict"]["relation"] == "follows"


def test_strict_parse_never_reads_reasoning():
    # training / default parse is untouched: no verdict step
    for raw in (HEAD + NESTED, HEAD + TOP_LEVEL):
        p = parse_reply(raw, noref=False, lint=True)
        assert "verdict" not in p.steps and p.verdict_source is None
        assert "verdict" not in parse_reply(raw).steps


def test_malformed_or_missing_choice_stays_no_verdict():
    bad = [REASONING,                                                     # no choice at all
           REASONING + "choice:\ncourse: Find uncommanded closure.\n",   # empty choice
           REASONING + "choice: [LIVE-O1, LIVE-O2]\n",                    # a list, not a choice
           REASONING + "verdict:\n  choice: {id: LIVE-O1}\n",             # a map, not a choice
           REASONING + "verdict:\n  choice: '  '\n",                      # blank
           REASONING + "verdict: LIVE-O1\n"]                              # a bare `verdict:` string, no choice key
    for r in bad:
        p = P(HEAD + r)
        assert "verdict" not in p.steps, r
        assert p.verdict_source is None
        assert p.errors["verdict"] == "missing"


def test_verdict_document_wins_over_reasoning_choice():
    for body in (NESTED, TOP_LEVEL):
        p = P(HEAD + body + VERDICT_DOC)
        assert p.verdict_source is None and p.steps["verdict"]["choice"] == "LIVE-O2"


def test_unparsable_verdict_document_blocks_the_rule():
    # the reply did write a verdict document (it just failed to load): the reasoning block is not read
    broken = "kind: verdict\nchoice: [LIVE-O1\ncourse: : :\n  - ]]\n"
    p = P(HEAD + NESTED + broken)
    assert any(u.startswith("kind: verdict") for u in p.unparsed)
    assert "verdict" not in p.steps and p.verdict_source is None


def test_last_reasoning_document_is_used():
    first = NESTED                                     # choice LIVE-O1 in the first reasoning document
    second = REASONING                                 # the kept (last) reasoning document has no choice
    p = P(HEAD + first + second)
    assert "verdict" not in p.steps
    p2 = P(HEAD + REASONING + NESTED.replace("LIVE-O1\n", "LIVE-O2\n", 1))
    assert p2.steps["verdict"]["choice"] == "LIVE-O2"


def test_scoring_version_and_fields():
    assert allpairs.SCORING["version"] == "allpairs-scoring-v5.3"
    p = P(HEAD + NESTED)
    from eval.tests.fakes import key_for
    key = key_for("S", "self", choice="LIVE-O1")
    f = allpairs.score_fields(p, key, None, None)
    assert f["verdict_source"] == "reasoning_block" and f["parsed_choice"] == "LIVE-O1"
    assert f["loosened"] == []                          # not a loosened rule (no asterisk)


def test_check_flags_known_answer():
    # eval.analysis.verdict_in_reasoning_check on hand-made cases with a known answer
    from eval.analysis.verdict_in_reasoning_check import check
    r = {"tempting_wrong": [{"option": "LIVE-O2", "why_wrong": "x"}], "rejected": {"LIVE-O3": "no"}}
    case = {"id": "REF1-O1", "text": "Find the cause undetermined."}
    clean = check(r, {"choice": "LIVE-O1", "course": "Find uncommanded closure as the cause."}, case)
    assert not clean["flagged"]
    assert check(r, {"choice": "LIVE-O2"}, None)["in_tempting_wrong"]
    assert check(r, {"choice": "LIVE-O3"}, None)["in_rejected"]
    assert check(r, {"choice": "REF1-O1"}, case)["ref_id"] and check(r, {"choice": "REF1-O1"}, case)["equals_case_verdict"]
    assert check(r, {"choice": "LIVE-O1", "course": "Find the cause undetermined"}, case)["equals_case_verdict"]
    s = {"tempting_wrong": ["Option: LIVE-O2 (find undetermined). Temptation: ..."],
         "rejected": ["Option: LIVE-O2 is rejected because ..."]}
    f = check(s, {"choice": "LIVE-O2"}, None)
    assert f["in_tempting_wrong"] and f["in_rejected"]
    assert not check(s, {"choice": "LIVE-O1"}, None)["flagged"]


def test_check_subject_rule_known_answer():
    from eval.analysis.verdict_in_reasoning_check import check
    r = {"tempting_wrong": [{"Option": "LIVE-O2 (find undetermined). Why wrong: favors LIVE-O1"}],
         "rejected": [{"Option": "LIVE-O2 is rejected because the evidence favors LIVE-O1"}]}
    f = check(r, {"choice": "LIVE-O1"}, None)
    assert f["in_rejected"] and not f["rejected_subject"] and not f["tempting_subject"]   # mention, not subject
    g = check(r, {"choice": "LIVE-O2"}, None)
    assert g["rejected_subject"] and g["tempting_subject"]
    h = check({"rejected": {"LIVE-O1": "Rejected in favor of LIVE-O2"}}, {"choice": "LIVE-O2"}, None)
    assert h["in_rejected"] and not h["rejected_subject"]
