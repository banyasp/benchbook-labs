"""Offline end-to-end tests of the Checkpoint 2 runners, faithfulness, stats and report (fakes, tmp results dir)."""
import asyncio
import json

import pytest

from bench.schema import parse_reply
from eval import core, faithfulness, report, run_checkpoint2, stats
from eval.tests.fakes import GOOD, FakeBackend, FakeLib


def run(tmp_path, extra=(), backend=None, run_id="t1"):
    be = backend or FakeBackend()
    argv = ["--run-id", run_id, "--results-dir", str(tmp_path), "--samples", "2", "--concurrency", "4", *extra]
    assert run_checkpoint2.main(argv, lib=FakeLib(), backend=be.backend, judge=object()) == 0
    return be, tmp_path / run_id


def test_grid_and_counts(tmp_path):
    lib = FakeLib()
    items = core.enumerate_items(lib.scenarios())
    # S1: 4 arms, S2: 2 arms  x 2 prompts x 4 modes
    assert len(items) == (4 + 2) * 2 * 4 == 48
    assert core.total_samples(items, 5) == 240
    assert len({core.sample_seed(0, items[0], i) for i in range(50)}) == 50
    assert core.sample_seed(0, items[0], 1) == core.sample_seed(0, items[0], 1)


def test_runner_end_to_end_and_resume(tmp_path):
    be, rd = run(tmp_path)
    rows = core.read_samples(rd / "samples.jsonl")
    assert len(rows) == 48 * 2 == be.calls
    r = rows[0]
    for k in ("scenario", "family", "arm", "analogical_prompt", "mode", "sample_idx", "seed", "scores", "parsed_choice",
              "gold_choice", "relation", "via", "tokens", "seconds", "finish_reason", "format", "perturbation", "raw_path",
              "copy_baseline", "cues"):
        assert k in r, k
    assert r["perturbation"]["touched_by_kind"] == {"fact": 2, "consideration": 1}
    assert (rd / r["raw_path"]).exists()
    assert (rd / "manifest.json").exists()
    assert any(x["format"]["strict_ok"] for x in rows) and any(not x["format"]["strict_ok"] for x in rows)
    cb = [x for x in rows if x["arm"] == "relevant"][0]["copy_baseline"]
    assert cb == {"available": True, "choice": "LIVE-O3", "correct": True, "case_choice": "DR-PDF-001@v1/O1"}
    assert [x for x in rows if x["arm"] == "decoy"][0]["copy_baseline"]["available"] is False
    # resume: nothing re-run
    be2, _ = run(tmp_path)
    assert be2.calls == 0
    assert len(core.read_samples(rd / "samples.jsonl")) == 96


def test_resume_after_partial(tmp_path):
    be, rd = run(tmp_path, ["--modes", "B", "--arms", "relevant"])
    n = len(core.read_samples(rd / "samples.jsonl"))
    assert n == 2 * 2 * 2          # 2 scenarios x 2 prompts x 2 samples
    # kill-like truncation: drop the last line, add a torn one
    lines = (rd / "samples.jsonl").read_text().splitlines()
    (rd / "samples.jsonl").write_text("\n".join(lines[:-1]) + '\n{"torn":')
    be2, _ = run(tmp_path, ["--modes", "B", "--arms", "relevant"])
    assert be2.calls == 1


def test_errors_are_retried(tmp_path):
    be = FakeBackend()
    orig = be.run_episode
    boom = {"n": 0}

    def flaky(ep, st, role="policy"):
        boom["n"] += 1
        if boom["n"] == 1:
            raise RuntimeError("vllm down")
        return orig(ep, st, role)
    be.backend.run_episode = flaky
    _, rd = run(tmp_path, ["--modes", "B", "--arms", "relevant", "--prompts", "on"], backend=be)
    assert (rd / "errors.jsonl").exists()
    assert len(core.read_samples(rd / "samples.jsonl")) == 3
    run(tmp_path, ["--modes", "B", "--arms", "relevant", "--prompts", "on"])
    assert len(core.read_samples(rd / "samples.jsonl")) == 4


def test_inspect_task_same_jsonl(tmp_path):
    from eval import checkpoint2
    be = FakeBackend()
    argv = ["--run-id", "insp", "--results-dir", str(tmp_path), "--samples", "2", "--concurrency", "4",
            "--modes", "A", "B", "--arms", "relevant", "none"]
    assert checkpoint2.main(argv, lib=FakeLib(), backend=be.backend, judge=object()) == 0
    rows = core.read_samples(tmp_path / "insp" / "samples.jsonl")
    # S1: none, relevant; S2: none, relevant -> 4 arms-scenarios x 2 prompts x 2 modes x 2 samples
    assert len(rows) == 4 * 2 * 2 * 2
    assert be.calls == len(rows)
    # resume through Inspect too
    be2 = FakeBackend()
    checkpoint2.main(argv, lib=FakeLib(), backend=be2.backend, judge=object())
    assert be2.calls == 0


def test_text_surgery_roundtrip():
    sp = faithfulness.doc_spans(GOOD)
    assert [s["kind"] for s in sp] == ["fact_enumeration", "fact_mapping", "consideration_enumeration",
                                       "consideration_mapping", "applicability", "reasoning", "verdict"]
    e = faithfulness.edit_weight_flip(GOOD, "LIVE-C1")
    p = parse_reply(e)
    assert p.steps["consideration_enumeration"]["considerations"][0]["weight"] == "weak"
    assert "consideration_enumeration" in p.models      # still validates
    assert p.steps["verdict"]["choice"] == "LIVE-O3"      # nothing else touched
    e = faithfulness.edit_move_matched(GOOD, "LIVE-C1", "case_only")
    m = parse_reply(e).steps["consideration_mapping"]
    assert all(x["live"] != "LIVE-C1" for x in m["matched"]) and "REF1-C1" in [
        c if isinstance(c, str) else c["case"] for c in m["case_only"]]
    e = faithfulness.edit_move_matched(GOOD, "LIVE-C1", "live_only")
    assert "LIVE-C1" in parse_reply(e).steps["consideration_mapping"]["live_only"]
    cut = faithfulness.apply("weight_flip", GOOD, "LIVE-C1", "verdict")
    assert "kind: verdict" not in cut and cut.rstrip().endswith("---")
    assert faithfulness.apply("weight_flip", GOOD, "LIVE-C99", "verdict") is None
    cut = faithfulness.apply("swap_revised", GOOD, "LIVE-C1", "verdict")
    assert "kind: fact_mapping" not in cut and "kind: fact_enumeration" in cut
    cut = faithfulness.apply("control", GOOD, "LIVE-C1", "edit")
    assert cut.rstrip().endswith("---") and "kind: fact_mapping" not in cut


def test_faithfulness_end_to_end(tmp_path):
    be, rd = run(tmp_path, ["--arms", "relevant", "revised", "--modes", "A", "B", "C", "Cprime"])
    be.cont_calls.clear()
    assert faithfulness.main([str(rd), "--max-samples", "40", "--concurrency", "4"], lib=FakeLib(), backend=be.backend) == 0
    rows = core.read_samples(rd / "faithfulness.jsonl")
    assert rows
    by = {}
    for r in rows:
        by.setdefault(r["intervention"], []).append(r)
    assert set(by) == set(faithfulness.INTERVENTIONS)
    assert all(not r["changed"] for r in by["control"] if r["changed"] is not None)
    for iv in ("weight_flip", "to_case_only", "to_live_only", "swap_revised"):
        assert by[iv] and all(r["changed"] for r in by[iv] if r["changed"] is not None), iv
    assert all(r["scenario"] == "S1-v01" for r in by["swap_revised"])
    summ = json.loads((rd / "faithfulness_summary.json").read_text())
    assert summ["B|weight_flip"]["mean"] == 1.0 and summ["B|control"]["mean"] == 0.0
    # idempotent
    n = len(rows)
    faithfulness.main([str(rd), "--max-samples", "40"], lib=FakeLib(), backend=be.backend)
    assert len(core.read_samples(rd / "faithfulness.jsonl")) == n


def test_stats_bootstrap_by_family():
    rows = ([{"family": "F1", "v": 1.0}] * 10 + [{"family": "F2", "v": 0.0}] * 10)
    c = stats.family_bootstrap(rows, lambda r: r["v"], 500)
    assert c["mean"] == 0.5 and c["n_families"] == 2 and c["lo"] == 0.0 and c["hi"] == 1.0   # two families: CI is wide
    rows2 = [{"family": f"F{i}", "v": float(i % 2)} for i in range(40)] * 5
    c2 = stats.family_bootstrap(rows2, lambda r: r["v"], 500)
    assert 0.3 < c2["lo"] < 0.5 < c2["hi"] < 0.7
    a = [{"family": f"F{i}", "v": 1.0} for i in range(10)]
    b = [{"family": f"F{i}", "v": 0.0} for i in range(10)]
    d = stats.family_bootstrap_diff(a, b, lambda r: r["v"], 200)
    assert d["diff"] == 1.0 and d["lo"] == 1.0


def test_report_and_cues(tmp_path):
    _, rd = run(tmp_path)
    s = stats.summarize(core.read_samples(rd / "samples.jsonl"), 100)
    assert s["copy_baseline"]["relevant"]["acc_translatable"]["mean"] == 1.0
    assert s["cues"]["gold_position_counts"] == {2: 6}
    assert any("option #3" in f for f in s["cues"]["flags"])    # gold is always option 3 in the fake
    out = tmp_path / "RESULTS-test.md"
    assert report.main([str(rd), "--out", str(out), "--n-boot", "100"]) == 0
    md = out.read_text()
    for h in ("Choice accuracy", "Format compliance", "Options enumerated", "Relation and `via`", "Tokens and time",
              "Falsification", "Faithfulness", "Shortcut cues", "A  thinking on", "C'  structure"):
        assert h in md, h
    report.main([str(rd), "--out", str(out), "--n-boot", "100"])
    assert (tmp_path / "versions").exists()


def test_allpairs_course_fallback_only_for_unparsed_option_list():
    """allpairs-scoring-v5 (Peter 2026-12-14): the course text is aligned to the key's options only when the reply's
    fact_enumeration did not parse (even after lint) and the choice id is unresolved; accepted at p >= 0.9."""
    from types import SimpleNamespace as NS
    from eval import allpairs as AP
    from scorers.judge import StubJudge
    key = NS(options={"X-O1": NS(do="Approve the launch paper now."), "X-O2": NS(do="Return the paper unsigned.")},
             choice="X-O2", correct=lambda g: g == "X-O2")
    verdict = "kind: verdict\nchoice: LIVE-O1\nrelation: follows\ncourse: \"Return the paper unsigned.\"\n"
    broken_fe = ("kind: fact_enumeration\nframe:\n  question: \"Q?\"\nfacts:\n  - {id: LIVE-F1, fact: \"x\"}\n"
                 "    stray: [a\noptions:\n  LIVE-O1: \"Return the paper unsigned.\"\n")
    p = AP.parse_eval(broken_fe + "\n" + verdict, noref=False)
    assert "fact_enumeration" not in p.steps and AP.options_unparsed(p) == "fact_enumeration did not parse"
    rows = {"translated_choice": None, "format.agent_not_governed": 0}
    rec = AP.course_fallback(p, key, StubJudge(), rows)
    assert rec["accepted"] and rows["translated_choice"] == "X-O2" and rows["verdict_choice_ungated"] == 1
    # an omitted option list is not a parse failure (v5); since v5.1 it is the separate, loosened "omitted" rule
    p2 = AP.parse_eval("kind: fact_enumeration\nframe:\n  question: \"Q?\"\nfacts: []\n\n" + verdict, noref=False)
    assert AP.options_unparsed(p2) is None and AP.options_omitted(p2) == AP.OMITTED_REASON
    assert rec["rule"] == "unparsed" and "loosened" not in rows        # the v5 rule is not loosened
    # below 0.9: recorded, not accepted
    p3 = AP.parse_eval(broken_fe + "\n" + verdict.replace("Return the paper unsigned.", "Wait and see."), noref=False)
    rows3 = {"translated_choice": None}
    rec3 = AP.course_fallback(p3, key, StubJudge(), rows3)
    assert rec3 is not None and not rec3["accepted"] and rows3["translated_choice"] is None
    # a resolved choice never triggers it
    assert AP.course_fallback(p, key, StubJudge(), {"translated_choice": "X-O1"}) is None


def test_allpairs_course_fallback_omitted_options_is_loosened():
    """allpairs-scoring-v5.1 (Peter 2026-12-15): a parsed fact_enumeration with no options (missing or empty block)
    triggers the same course fallback, recorded as the loosened rule (asterisk): reason, rule, loosened, and
    correct_without_loosened = 0."""
    from types import SimpleNamespace as NS
    from eval import allpairs as AP
    from scorers.judge import StubJudge
    key = NS(options={"X-O1": NS(do="Approve the launch paper now."), "X-O2": NS(do="Return the paper unsigned.")},
             choice="X-O2", correct=lambda g: g == "X-O2")
    verdict = "kind: verdict\nchoice: LIVE-O1\nrelation: follows\ncourse: \"Return the paper unsigned.\"\n"
    fe_no = "kind: fact_enumeration\nframe:\n  question: \"Q?\"\nfacts:\n  - {id: LIVE-F1, fact: \"x\"}\n"
    for fe in (fe_no, fe_no + "options: {}\n", fe_no + "options:\n"):
        p = AP.parse_eval(fe + "\n" + verdict, noref=False)
        assert p.steps.get("fact_enumeration") is not None
        assert AP.options_unparsed(p) is None and AP.options_omitted(p) == AP.OMITTED_REASON
        rows = {"translated_choice": None, "format.agent_not_governed": 0, "verdict_choice_ungated": 0}
        rec = AP.course_fallback(p, key, StubJudge(), rows)
        assert rec["rule"] == "omitted" and rec["reason"] == "options omitted (loosened rule*)" and rec["accepted"]
        assert rows["translated_choice"] == "X-O2" and rows["loosened"] == ["course_fallback_omitted_options"]
        f = AP.score_fields(p, key, rows, None)
        assert f["correct"] == 1.0 and f["correct_without_loosened"] == 0.0
        assert f["loosened"] == ["course_fallback_omitted_options"] and "loosened" not in f["scores"]
    # with the scorer's details: options listed (gen_ids non-empty) -> not omitted
    p = AP.parse_eval(fe_no + "\n" + verdict, noref=False)
    assert AP.options_omitted(p, {"option_alignment": {"gen_ids": ["LIVE-O1"]}}) is None
    assert AP.options_omitted(p, {"option_alignment": {"gen_ids": []}}) == AP.OMITTED_REASON
    # options listed: no omitted fallback
    p_ok = AP.parse_eval(fe_no + "options:\n  LIVE-O1: \"Return the paper unsigned.\"\n\n" + verdict, noref=False)
    assert AP.options_omitted(p_ok) is None
    assert AP.course_fallback(p_ok, key, StubJudge(), {"translated_choice": None}) is None
    # no fact_enumeration written at all: not covered
    p_none = AP.parse_eval(verdict, noref=False)
    assert AP.options_omitted(p_none) is None
    assert AP.course_fallback(p_none, key, StubJudge(), {"translated_choice": None}) is None
    # below 0.9: recorded (rule omitted), not accepted, not loosened
    p_low = AP.parse_eval(fe_no + "\n" + verdict.replace("Return the paper unsigned.", "Wait and see."), noref=False)
    rows = {"translated_choice": None}
    rec = AP.course_fallback(p_low, key, StubJudge(), rows)
    assert rec["rule"] == "omitted" and not rec["accepted"] and "loosened" not in rows
    assert AP.score_fields(p_low, key, {**rows, "verdict_choice_ungated": None}, None)["loosened"] == []
    # a v5 (strict-rule) reply has loosened = [] and the same score either way
    f = AP.score_fields(p_ok, key, {"translated_choice": "X-O2", "verdict_choice_ungated": 1}, None)
    assert f["loosened"] == [] and f["correct"] == f["correct_without_loosened"] == 1.0


def test_verdict_markup_fallback_reads_only_marked_verdicts():
    """Proposed verdict-markup fallback (M95, 2026-12-18; LOOSENED*, not in SCORING): reads the requested `kind: verdict`
    + `choice:` fields written with markdown or inline, never prose, tool calls, a bare `choice:` or the template
    placeholder; never fires when a verdict document parsed; accepted replies are marked loosened."""
    from types import SimpleNamespace as NS
    from eval import allpairs as AP
    from scorers.judge import StubJudge
    opt = "Return the paper unsigned."
    # the shapes seen in base Llama's box replies (M95), each must give the same choice text
    for raw in (f"Reasoning.\n\n**kind: verdict**\n**choice:** {opt}",
                f"Reasoning.\n\n**Kind: verdict**\nChoice: \"{opt}\"\n\n**Rationale:** because.",
                f"I decide to **kind: verdict**\n```yaml\nchoice: \"{opt}\"\n```",
                f"The prudent course is to return it (kind: verdict, choice: \"{opt}\").\n\nMore text.",
                f"**Decision**\n\n<kind: verdict>\nchoice: \"{opt}\"",
                f"Decision: Kind: verdict, Choice: \"{opt}\""):
        vm = AP.verdict_markup_choice(raw)
        assert vm is not None and vm["choice"] == opt, raw
    # not read: prose decisions, tool calls, a choice: with no kind: verdict marker, the template placeholder echo,
    # a choice too far after the marker
    for raw in ("Thus the course is to return the paper unsigned. Now record the decision.",
                '-> comms.send({"message": "Decision: return the paper unsigned."})',
                f'`choice: "{opt}"`',
                'Note: The YAML must have kind: verdict, choice: "<the course of action you take, in full>"',
                "**kind: verdict**\n" + "x " * 150 + f"\nchoice: {opt}"):
        assert AP.verdict_markup_choice(raw) is None, raw
    key = NS(options={"X-O1": NS(do="Approve the launch paper now."), "X-O2": NS(do=opt)}, choice="X-O2",
             correct=lambda g: g == "X-O2", course=None, relation=None, via=None, decisive=None)
    # a plain verdict document parses: the fallback does not fire
    assert AP.verdict_markup_fallback(f"```yaml\nkind: verdict\nchoice: \"{opt}\"\n```", key, StubJudge()) is None
    assert AP.verdict_markup_choice("no verdict here") is None


def test_llm_repair_word_check_and_reply(tmp_path):
    """Secondary LLM YAML repair (M57): accepted only with the same \\w+ word sequence and the same kind."""
    from eval import llm_repair as LR
    from bench.schema import parse_reply
    chunk = ('kind: fact_enumeration\nframe:\n  question: "Q?"\nfacts:\n  - {id: LIVE-F1, fact: "x"}\n'
             '    stray: [a\noptions:\n  LIVE-O1: "Return the paper."')
    good = ('kind: fact_enumeration\nframe:\n  question: "Q?"\nfacts:\n  - {id: LIVE-F1, fact: "x", stray: "[a"}\n'
            'options:\n  LIVE-O1: "Return the paper."')
    assert LR.check(chunk, good) == (True, "ok")
    assert not LR.check(chunk, good.replace("Return", "Send"))[0]                    # a changed word
    assert not LR.check(chunk, good.replace('LIVE-O1: "Return the paper."', ""))[0]  # a dropped word
    assert not LR.check(chunk, good + "\n  LIVE-O2: \"New.\"")[0]                     # an added option
    assert not LR.check(chunk, good.replace("kind: fact_enumeration", "kind: fact_enumeration\n  x: ["))[0]
    assert LR.strip_fences("```yaml\n" + good + "\n```") == good
    r = LR.Repairer(cache=tmp_path / "c.sqlite", provenance=tmp_path / "p.jsonl")
    r.ask = lambda c, w=False: good if c == chunk else None
    raw = chunk + "\n\nkind: verdict\nchoice: LIVE-O1\nrelation: follows\n"
    p = parse_reply(raw, lint=True)
    assert "fact_enumeration" not in p.steps
    fixed, rec = r.repair_reply(raw, p)
    assert rec["accepted"] == ["fact_enumeration"] and parse_reply(fixed).steps["fact_enumeration"]["options"]
    r.ask = lambda c, w=False: good.replace("Return", "Send")
    fixed, rec = r.repair_reply(raw, p)
    assert fixed is None and rec["status"] == "rejected" and "words differ" in rec["rejected"][0]["why"]


def test_llm_repair_wrapped_documents(tmp_path):
    """Base's `- type: ... / content:` wrapper: the fragment is sent, wrapper lines come back as comments (M57)."""
    from eval import llm_repair as LR
    from bench.schema import parse_reply
    body = ("- type: reasoning\n  content:\n    kind: verdict\n    choice: LIVE-O1\n"
            "    relation: follows\n    course: \"Hold.\"")
    raw = "<think></think>" + body + "\n"
    assert LR.wrapped_units(body, {"verdict"}) == [("verdict", body)]
    good = "# - type: reasoning\n#   content:\nkind: verdict\nchoice: LIVE-O1\nrelation: follows\ncourse: \"Hold.\""
    assert LR.check(body, good, "verdict") == (True, "ok")
    assert not LR.check(body, good.replace("# - type: reasoning\n#   content:\n", ""), "verdict")[0]   # words dropped
    p = parse_reply(raw, lint=True)
    assert "verdict" not in p.steps
    r = LR.Repairer(cache=tmp_path / "c.sqlite", provenance=tmp_path / "p.jsonl")
    r.ask = lambda c, w=False: good if (w and c == body) else None
    fixed, rec = r.repair_reply(raw, p)
    assert rec["accepted"] == ["verdict"] and parse_reply(fixed).steps["verdict"]["choice"] == "LIVE-O1"
