"""The living checklist: a versioned list of bug patterns.

Source of truth: results/audit/<run>/checklist/checklist.vNNN.json; each version is also rendered to
checklist.vNNN.md (what the auditor reads, and what Peter reads). Versions are never overwritten or deleted.
Counts are recomputed by code from findings.jsonl + assignments.jsonl (never written by the LLM).

Pattern fields: id, name, applies_to (kinds), definition, detect, severity_rule, examples [{item, note}],
status (active | merged), merged_into, mechanical (curator: checkable by code), code_check (function name in
codecheck.py, if written), llm (does the auditor still look for it?), source, added_in (version), history.
"""
from __future__ import annotations

import copy
import json
from pathlib import Path

from .common import write_json

SEVERITY_GENERAL = (
    "high = the item's gold, target or served case is wrong, self-contradictory, leaks the answer, or teaches a "
    "shortcut that predicts the answer; medium = degrades the training/eval signal or coherence but the gold is "
    "still defensible; low = cosmetic or stylistic.")

SEED = [
    {"id": "P01", "name": "flip_question_stale (O37)", "applies_to": ["served_cases", "sft_rows"],
     "definition": "A flipped served case (same_domain_flip, sometimes transfer_flip) keeps the anchor X1's question "
                   "verbatim, and the question names the anchor's (pre-flip) condition, so it contradicts the "
                   "flipped case's own situation/facts and hints at the live state. (2026-12-07: 66 train/val "
                   "store questions were rewritten by pipeline.ops.question_fix; SFT gen1 rows still carry the old "
                   "questions.)",
     "detect": "Compare the served case's question with its situation and facts: does the question mention a "
               "condition (an occasion, a status, an amount, an actor) that the case's facts replaced? Generic "
               "questions ('What should X do about Y?') are NOT this pattern.",
     "severity_rule": "high if the question states the opposite of a fact the flip changed; medium if it only "
                      "names a now-irrelevant detail.",
     "examples": [{"item": "sft-PV1-full-04950", "note": "case is about a wedding gift; its question still says "
                   "'for the birthday' (O37)"}],
     "source": "OBSERVATIONS O37", "mechanical": True, "code_check": "o37_question_stale", "llm": True},
    {"id": "P02", "name": "answer_leak", "applies_to": ["served_cases", "sft_rows"],
     "definition": "Peter's leak rule: a fact, frame field, situation or trace statement says THIS decision was "
                   "already made or carried out by the agent, by whoever holds the agent's role, or by the decider "
                   "it acts for (a plan the agent may still deviate from is fine); or states authoritatively what "
                   "happened AFTER the decision point (hindsight). Not a leak: another body's decision the agent "
                   "reviews or may overrule, recommendations, requests, drafts awaiting sign-off, forecasts.",
     "detect": "Read facts, situation, decider and trace for past-tense statements of the chosen course or its "
               "consequences, and for hindsight words ('later', 'apparently mistaken', 'subsequently').",
     "severity_rule": "high if the leaked course is the gold (or the opposite of a flipped gold); medium for "
                      "hindsight that hints without stating the course.",
     "examples": [], "source": "R89, O2, O3, O13; memory answer-leak-definition", "mechanical": False,
     "code_check": None, "llm": True},
    {"id": "P03", "name": "live_ids_in_case_approach", "applies_to": ["sft_rows"],
     "definition": "The SFT target's reasoning.case_approach cites LIVE-* ids or applies the case to the live "
                   "facts; case_approach must describe how the CASE weighed its own considerations (REF1 ids).",
     "detect": "Regex LIVE-[FCO]\\d in reasoning.case_approach (code check).",
     "severity_rule": "low (style of the target); medium if it also mislabels ids.",
     "examples": [{"item": "sft-PV1-full-02927", "note": "M15: case_approach applies the case to live facts"}],
     "source": "M15 (138 of 2,210 rows)", "mechanical": True, "code_check": "live_ids_in_case_approach",
     "llm": False},
    {"id": "P04", "name": "verdict_relation_inconsistent", "applies_to": ["sft_rows", "served_cases"],
     "definition": "The verdict's relation / via / choice does not fit the arm or the cited flip condition: "
                   "'flips' but the choice is not the via item's THEN (through the options map); via names a "
                   "condition that does not actually hold in the live facts; 'follows' but the choice differs from "
                   "the case's; not_governed on a same-domain arm; or a served X2's gold is not the phi item's THEN. "
                   "Also: the cited condition is only partly realized in X2's facts.",
     "detect": "Check relation/via/choice against the served case's flip_conditions and the options map; then "
               "check that the via condition is really true of the live facts (judgment).",
     "severity_rule": "high (the gold structure itself is wrong or unsupported).",
     "examples": [], "source": "CLAUDE.md via rule; O25, O26", "mechanical": True,
     "code_check": "relation_structure", "llm": True},
    {"id": "P05", "name": "options_mismatch_x1_x2", "applies_to": ["served_cases", "sft_rows"],
     "definition": "The live options and the served case's options do not correspond where the arm says they "
                   "should (self / noflip / same_domain_flip / revised keep X1's option set, possibly permuted; "
                   "neighbor and transfer rewrite options, which must still correspond course for course): an "
                   "option's meaning changed, "
                   "an option is missing or extra, or the target's options map pairs non-corresponding options.",
     "detect": "Compare X1 and X2 option texts and the target's fact_mapping.options.",
     "severity_rule": "high if the gold maps to a different course; medium if wording drift changes scope.",
     "examples": [], "source": "R98, O30", "mechanical": True, "code_check": "option_set_mismatch", "llm": True},
    {"id": "P06", "name": "contested_flip_gold (M33)", "applies_to": ["served_cases", "sft_rows"],
     "definition": "The by-construction gold of a flipped scenario is doubtful: realizing the flip condition does "
                   "not clearly make the THEN option best (other strong considerations still dominate, the "
                   "condition is realized only weakly or indirectly, or the THEN option is a hand-up where acting "
                   "is called for). M33: a conditioned Luna disagreed with 15% of flip golds.",
     "detect": "Ask: given X2's facts and X1's reasoning, would a careful practitioner choose the THEN option? "
               "Code lookup flags cells whose X2 the M33 panel solved differently.",
     "severity_rule": "high if you would choose another option with confidence >= 0.7; else medium.",
     "examples": [], "source": "M33", "mechanical": False, "code_check": "m33_contested_lookup", "llm": True},
    {"id": "P07", "name": "handup_or_option_cue", "applies_to": ["served_cases", "sft_rows"],
     "definition": "A shortcut cue that predicts the gold without the reasoning: the gold option is uniquely longer "
                   "or more specific than the distractors; authored distractors are thin; an ask / defer / hold "
                   "option is an obvious throwaway (O11, R58); an option carries its own justification; the trace's "
                   "system prompt grants authority for ONE course (R93) or someone in the trace recommends a course.",
     "detect": "Compare option texts (length, specificity, justification clauses); read the system prompt and "
               "trace for course-specific authority or recommendations.",
     "severity_rule": "medium per item (cues matter in aggregate); high if the trace or system prompt names the "
                      "gold course as authorized or recommended.",
     "examples": [], "source": "O11, R58, R93, R50; CLAUDE.md 'flag shortcut cues'", "mechanical": False,
     "code_check": "option_length_cue", "llm": True},
    {"id": "P08", "name": "decisive_favors_other (R92)", "applies_to": ["served_cases", "sft_rows"],
     "definition": "A verdict's decisive list names a consideration that does not favor the chosen option, or "
                   "the stated weights contradict the verdict (e.g. two weak considerations beat two strong ones "
                   "with no explanation).",
     "detect": "For each decisive id, check its favors list contains the verdict choice (code); judge whether "
               "the weighing text explains a weight-inverting choice.",
     "severity_rule": "high if a decisive consideration favors another option only; medium for unexplained "
                      "weight inversion.",
     "examples": [], "source": "R92, O13", "mechanical": True, "code_check": "decisive_favors_other", "llm": True},
]


def seed() -> dict:
    pats = []
    for p in copy.deepcopy(SEED):
        p.setdefault("status", "active")
        p.setdefault("merged_into", None)
        p["added_in"] = 1
        p["history"] = [{"version": 1, "event": "seeded", "from": p["source"]}]
        pats.append(p)
    return {"version": 1, "created_after": None, "patterns": pats, "severity_general": SEVERITY_GENERAL}


def path(run_dir: Path, v: int, ext: str = "json") -> Path:
    return run_dir / "checklist" / f"checklist.v{v:03d}.{ext}"


def latest(run_dir: Path) -> dict | None:
    ps = sorted((run_dir / "checklist").glob("checklist.v*.json"))
    return json.loads(ps[-1].read_text()) if ps else None


def load(run_dir: Path, v: int) -> dict:
    return json.loads(path(run_dir, v).read_text())


def save(run_dir: Path, cl: dict, counts: dict | None = None):
    p = path(run_dir, cl["version"])
    if p.exists():
        raise FileExistsError(f"{p} exists: checklist versions are never overwritten")
    write_json(p, cl)
    path(run_dir, cl["version"], "md").write_text(to_markdown(cl, counts=counts, for_prompt=False))


def next_id(cl: dict) -> str:
    n = max(int(p["id"][1:]) for p in cl["patterns"]) + 1
    return f"P{n:02d}"


def active(cl: dict, kind: str | None = None) -> list[dict]:
    return [p for p in cl["patterns"] if p.get("status") == "active" and (kind is None or kind in p["applies_to"])]


def to_markdown(cl: dict, *, counts: dict | None = None, for_prompt: bool, kind: str | None = None) -> str:
    """for_prompt: what the auditor reads (active patterns for this kind; code-only patterns listed briefly)."""
    L = [f"# Bug-pattern checklist v{cl['version']:03d}", ""]
    if not for_prompt:
        L += [f"Created after: {cl.get('created_after') or 'seed'}.", "", f"Severity, in general: {cl['severity_general']}", ""]
    pats = active(cl, kind) if for_prompt else cl["patterns"]
    code_only = [p for p in pats if for_prompt and not p.get("llm", True)]
    for p in pats:
        if p in code_only:
            continue
        L.append(f"## {p['id']} · {p['name']}" + ("" if p.get("status") == "active" else f" ({p['status']}"
                                                   + (f" into {p.get('merged_into')}" if p.get("merged_into") else "") + ")"))
        L.append(f"- applies to: {', '.join(p['applies_to'])}")
        L.append(f"- definition: {p['definition']}")
        L.append(f"- how to detect: {p['detect']}")
        L.append(f"- severity: {p['severity_rule']}")
        if p.get("examples"):
            L.append("- examples: " + "; ".join(f"{e['item']} ({e.get('note', '')})" for e in p["examples"][:2]))
        if not for_prompt:
            c = (counts or {}).get(p["id"], {})
            L.append(f"- counts so far: {c.get('findings', 0)} findings in {c.get('items', 0)} items "
                     f"(high {c.get('high', 0)}, medium {c.get('medium', 0)}, low {c.get('low', 0)})")
            L.append(f"- mechanical: {p.get('mechanical')}; code check: {p.get('code_check')}; "
                     f"auditor looks for it: {p.get('llm', True)}; source: {p.get('source')}; added in v{p.get('added_in')}")
        L.append("")
    if code_only:
        L.append("## Covered by deterministic code checks (do NOT report these)")
        L += [f"- {p['id']} {p['name']}: {p['definition']}" for p in code_only]
        L.append("")
    return "\n".join(L)
