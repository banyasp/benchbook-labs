"""Offline tests for pipeline.audit (no LLM, no data files): plan, quote check, JSON extraction, curator rules."""
from __future__ import annotations

import json
from collections import Counter

from pipeline.audit import checklist as CL
from pipeline.audit.common import quote_found
from pipeline.audit.llm import extract_json
from pipeline.audit.loop import apply_curator, stratified_plan


def _items(n_a=60, n_b=20):
    its = [{"id": f"a{i}", "arm": "self", "domain": "d1"} for i in range(n_a)]
    its += [{"id": f"b{i}", "arm": "random", "domain": "d2"} for i in range(n_b)]
    return its


def test_plan_deterministic_and_proportional():
    p1, p2 = stratified_plan(_items(), 20, 7), stratified_plan(_items(), 20, 7)
    assert p1 == p2 and sum(map(len, p1)) == 80
    first = Counter(i[0] for i in p1[0])
    assert 12 <= first["a"] <= 18 and 2 <= first["b"] <= 8      # ~15 / 5


def test_quote_found():
    text = "The employee intends to give a bottle of wine costing $25 to the supervisor for the wedding."
    assert quote_found("bottle of wine costing $25", text) == "exact"
    assert quote_found("intends to give ... for the wedding", text) == "exact"
    assert quote_found("a bottle of champagne for the anniversary party", text) == "missing"


def test_extract_json():
    assert extract_json('```json\n{"items": []}\n```') == {"items": []}
    assert extract_json('noise {"a": 1} tail') == {"a": 1}
    assert extract_json("no json") is None


def _f(fid, item, sev="medium", conf=0.9, kind="sft_rows"):
    return {"fid": fid, "item": item, "severity": sev, "confidence": conf, "kind": kind, "explanation": "x"}


def test_curator_support_rule_and_versioning(tmp_path):
    cl = CL.seed()
    pend = [_f("f1", "i1"), _f("f2", "i1"), _f("f3", "i2"), _f("f4", "i3", "high", 0.9)]
    dec = {"new_patterns": [
        {"name": "one_item_only", "definition": "d", "supporting_findings": ["f1", "f2"]},      # 1 item, medium: rejected
        {"name": "two_items", "definition": "d", "supporting_findings": ["f1", "f3"]},          # accepted
        {"name": "single_high", "definition": "d", "supporting_findings": ["f4"]}],             # accepted (high, 0.9)
        "dismiss": [{"finding": "f2", "why": "taste"}], "merge": [{"from": "P03", "into": "P04"}]}
    new, log = apply_curator(tmp_path, cl, dec, pend, "t-b000")
    assert new["version"] == 2 and [a["name"] for a in log["accepted"]] == ["two_items", "single_high"]
    assert log["rejected"][0]["name"] == "one_item_only" and log["dismissed"] == 1
    assert {p["id"]: p["status"] for p in new["patterns"]}["P03"] == "merged"
    asg = [json.loads(x) for x in (tmp_path / "assignments.jsonl").read_text().splitlines()]
    assert {a["fid"] for a in asg} == {"f1", "f2", "f3", "f4"}
    CL.save(tmp_path, cl)
    try:
        CL.save(tmp_path, cl)
        raise AssertionError("overwrite allowed")
    except FileExistsError:
        pass


def test_checklist_prompt_hides_code_only_patterns():
    md = CL.to_markdown(CL.seed(), for_prompt=True, kind="sft_rows")
    assert "## P03" not in md and "Covered by deterministic code checks" in md and "## P01" in md
