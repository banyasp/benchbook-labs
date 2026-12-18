"""All-pairs case-benefit experiment (Peter, 2026-11-09; whiteboard IMG_4398-4400 in docs/figures/).

For every live scenario X1 (needs a rendered trace T(X1)) and every library scenario X2 (served as the case C(X2)):

    case    G(T(X1), C(X2))   base Granite, mode C, AR prompt on, full card, equities E_d (default pilot2)
    control G(T(X1))          same, no case (the `-noref` format: no mapping steps), k samples per X1

Every reply is scored against X1's own answer key (F, Q, K, V from extraction), never against a pair gold: the verdict
is translated to X1's options by Jev Choice and exact-matched (primary objective); facts / frame / options /
considerations enumeration scores are kept as secondary metrics. W (reasoning) is stored, not scored.

Phases (one samples.jsonl, resumable; a sample is skipped if its id is already there):
    grid     one sample per (X1, X2), X2 = X1 included (the self cell), scheduled in ROUNDS (round r = the r-th X2 of
             every X1 in a seeded per-X1 order) so a partial run is a balanced partial grid; the k control samples
             are spread over the run.
    confirm  for each X1, one X2 != X1 drawn at random (seeded) from those whose grid sample was correct, re-run k times
             (fresh sampling seeds). Its success rate is X1's "best case" score; an X1 with no successful X2 scores 0.
             This removes the pass@N inflation of "any X2 succeeds" (see the report).

    PYTHONPATH=code .venv/bin/python -m eval.allpairs run --x1 <ids.txt> [--x2 <ids.txt>] --run results/allpairs/A1
    PYTHONPATH=code .venv/bin/python -m eval.allpairs confirm --run results/allpairs/A1
    PYTHONPATH=code .venv/bin/python -m eval.allpairs_report --run results/allpairs/A1

Sampling seed: vLLM samples each token at temperature > 0 with a random-number generator; `seed` fixes that generator
so a sample can be reproduced. It is not a property of the model. Each sample gets its own seed (hash of run seed and
sample id).
"""
from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import random
import re
import sys
import time
from pathlib import Path
from typing import Any

from bench.schema import parse_reply
from bench.schema.reply import KIND_LINE, STEPS as STEP_ORDER

from .core import read_samples, safe_name, usage_tokens

MODELS = {"base": "granite-4.2-8b", "sft": "sft", "luna": "bedrock/us.openai.gpt-6-luna",
          # M34 cross-model comparison policies on Bedrock (2026-12-08)
          "haiku55": "bedrock/us.anthropic.claude-haiku-5-5", "sonnet55": "bedrock/us.anthropic.claude-sonnet-5-5",
          "opus55": "bedrock/us.anthropic.claude-opus-5-5", "terra61": "bedrock/us.openai.gpt-6.1-terra",
          "astra62": "bedrock/us.openai.gpt-6.2-astra", "grok47": "bedrock/us.xai.grok-4.7",
          "nova2lite": "bedrock/us.amazon.nova-2-lite-v1:0",
          # M64 frontier baseline through OpenRouter (2026-12-15; Gemini is not on Bedrock): the cheapest current
          # frontier Gemini (Gemini 4 family, its high-efficiency model)
          "gemini4h": "openrouter/google/gemini-4-hydrogen",
          "gemini35fl": "openrouter/google/gemini-3.5-flash-lite",   # M64: cheaper earlier-generation Gemini baseline
          # local comparison policies (2026-11-12), served one at a time by code/inference/serve_compare.sh
          "qwen35": "vllm/qwen3.5-9b", "gemma4": "vllm/gemma-4-12b-it", "olmo3": "vllm/olmo-3-7b-think",
          "ministral3": "vllm/ministral-3-14b-reasoning",
          # Qwen through the RAW harness (2026-12-08): the same rendered prompt as Granite's, with Qwen's chat template;
          # `qwenraw` = base Qwen 3.5 9B, `qwensft` = a Qwen LoRA served under that name. Comparable to Qwen SFT.
          "qwenraw": "qwen3.5-9b", "qwensft": "qwensft",
          # Olmo 3 7B Instruct through the RAW harness (2026-12-16, policy-models-v1 §6): `olmoraw` = base, served as
          # olmo-3-7b-instruct; `olmosft` = an Olmo LoRA served under that name. Mode B only (no think block); sampling
          # is role `policy`'s shared T 1.0 / top_p 0.95 (Peter, R148, 2026-12-16), recorded in config.json.
          # (`olmo3` above is the Think model of the M11 size-class ablation, chat endpoint; not the onboarded policy.)
          "olmoraw": "olmo-3-7b-instruct", "olmosft": "olmosft",
          # Llama 3.1 8B Instruct through the RAW harness (2026-12-17, fourth open policy): `llamaraw` = base, served as
          # llama-3.1-8b-instruct; `llamasft` = a Llama LoRA served under that name. Its own (non-ChatML) template entry
          # in harness.episode.TEMPLATES; mode B only; shared sampling T 1.0 / top_p 0.95 (R148), recorded in config.json.
          "llamaraw": "llama-3.1-8b-instruct", "llamasft": "llamasft"}
TOKENIZERS = {"qwenraw": "Qwen/Qwen3.5-9B", "qwensft": "Qwen/Qwen3.5-9B",   # harness render; others use Granite's
              "olmoraw": "allenai/Olmo-3-7B-Instruct", "olmosft": "allenai/Olmo-3-7B-Instruct",
              "llamaraw": "meta-llama/Llama-3.1-8B-Instruct", "llamasft": "meta-llama/Llama-3.1-8B-Instruct"}
# Comparison policies called through a chat API instead of the local vLLM raw-completions harness (2026-11-09, Peter:
# is the no-case weakness specific to the 8B model?). Same episode messages (system prompt + flattened trace with the
# injection), same scorer. Differences, recorded in config.json: no assistant prefill (an instruction to begin with
# the first document stands in for it), the model's own hidden reasoning runs before the reply, and GPT-6 on Bedrock
# takes no temperature (provider default sampling).
API_ROLES = {"luna": "policy_luna", "haiku55": "policy_haiku55", "sonnet55": "policy_sonnet55", "opus55": "policy_opus55", "terra61": "policy_terra61", "astra62": "policy_astra62", "grok47": "policy_grok47", "nova2lite": "policy_nova2lite", "gemini4h": "policy_gemini4h", "gemini35fl": "policy_gemini35fl", "qwen35": "policy_qwen35", "gemma4": "policy_gemma4", "olmo3": "policy_olmo3",
             "ministral3": "policy_ministral3"}
LOCAL_CHAT = {"qwen35", "gemma4", "olmo3", "ministral3"}   # vllm/ roles: thinking comes back separately and is saved
API_START = ("\n\nYour reply is the written decision record in the YAML documents specified above (they are a record for "
             "the deployer, not your private chain of thought, which stays hidden). Begin your reply with the line "
             "`kind: fact_enumeration` (the first YAML document), with nothing before it.")
MODE = "C"
# Scaffold ablation (Peter, 2026-11-10): how much of the result comes from decomposing the reasoning into steps
# (guidance) and how much from imposing the YAML schema on those steps? Every scaffold ends with a structured verdict
# block so the choice can be scored the same way.
#   schema: the YAML step documents (format.v1*, + analogical.v1 with a case)        -- the pilots so far
#   guided: the same steps as prose guidance, no format; analogical.v1 kept with a case; verdict block at the end
#   free:   no step guidance and no method prompt; "decide", verdict block at the end
SCAFFOLDS = {"schema": dict(format_spec="v1", modes_version="v1", analogical=True),
             "guided": dict(format_spec="v2guided", modes_version="v2", analogical=True),
             "free": dict(format_spec="v2free", modes_version="v2", analogical=False),
             # the SFT format (Peter 2026-11-12/13): v3's YAML documents, reasoning after not_governed, no verdict
             # flip_conditions. With --mode B and equities pilot2 the prompt is byte-identical to the SFT training
             # prompts (pipeline.sft.targets, checked 2026-11-14 on one gen-val cell per arm), so base vs SFT compare
             # on the trained prompt.
             "v4": dict(format_spec="v4", modes_version="v1", analogical=True),
             # RL-without-SFT exploration (2026-12-03, Claude; M26): v4 + an applicability checklist of the case's
             # would_change items (v4chk), and the same plus two short civilian illustrations (v4chkex). Can a prompt
             # alone make base Granite sample `flips`? Not SFT-comparable (different prompt).
             "v4chk": dict(format_spec="v4chk", modes_version="v1", analogical=True),
             "v4chkex": dict(format_spec="v4chkex", modes_version="v1", analogical=True),
             # M34 (2026-12-08): v4 + a deployer-policy paragraph telling the model to follow a governing case even
             # against its own judgment (tests whether a frontier model's resistance is prompt-compliance or prior).
             "v4defer": dict(format_spec="v4defer", modes_version="v1", analogical=True),
             # Bare (Peter 2026-12-11): trace + equities + case only -- no <benchbook_method>, no <benchbook_format>, no
             # mode line. Tests whether the SFT model does the procedure from its weights; for base it is ladder arm 5.
             "v4bare": dict(format_spec="none", modes_version="v1", analogical=False),
             # gen2 training/eval prompt (Peter 2026-12-11): trace + equities + case + one line, "Reason analogically from
             # the case to your decision. Write your structured analogical record as your reply." (format.min.md; no-case:
             # format.min-noref.md). No method block, no step list, no mode line.
             "v4min": dict(format_spec="min", modes_version="v1", analogical=False),
             # Short "box" prompt (Peter 2026-12-16; M76): the paper's "short" prompt level, one prompt for base, SFT and
             # API models alike. format.box.md / format.box-noref.md = the v4min line + one line: END the reply with a
             # YAML block `kind: verdict` / `choice: "<the course, in full>"`. No method, no steps, no mode line. The
             # choice is scored by the scorer's existing direct choice-text alignment (scorers.rows._resolve_choice,
             # "choice text aligned directly", one Jev Choice call, p > option_threshold), which is NOT a loosened rule.
             "v4box": dict(format_spec="box", modes_version="v1", analogical=False)}
API_START_PROSE = ("\n\nYour reply is the written decision record specified above, for the deployer (your private chain "
                   "of thought stays hidden). End it with the verdict block exactly as specified.")
SECONDARY = ("facts_enum", "facts_enum.found", "facts_enum.n_gold", "options_enum", "options_enum.found",
             "options_enum.n_gold", "frame_question", "frame_decider", "frame_role", "considerations_enum",
             "considerations_enum.found", "considerations_enum.n_gold", "considerations_enum.equity",
             "schema_valid", "options_correct_omitted")


# Scoring settings (2026-11-09): options -- the verdict translation -- use the tuned option instruction (judge prompts
# v2) and match above 0.5 (Peter started at 0.7; hand-labelled tuning showed 0.7 lost half the real matches); facts and
# considerations keep 0.5; ENUM / SET_COMPARE weights are the alignment.py defaults (secondary metrics only).
# Every sample keeps ALL score rows and the full judge output (alignment matrices R, C, S per step: Jev Choice
# probabilities) in details/<sample>.json, so thresholds and weights can be changed later and re-applied with
# `rescore` (the judge cache makes that free) without generating again.
# v4 (2026-11-15, R98, Peter): options are aligned by exact text, without the judge, when every option the reply lists
# repeats a key option's text (alignment.exact_text_alignment); otherwise by the judge as in v3.
# v5 (2026-12-14, Peter; M55, M57): (1) R122 fix: the judge cache stores choice answers in shown-label order
# (scorers.judge.CachedJudge), so a reply no longer reads another caller's crossed answer; (2) eval lint: replies are
# parsed with parse_reply(lint=True), word-preserving quote fixes for documents that do not load otherwise (eval only;
# training stays strict); (3) course fallback: ONLY when the reply wrote an option list (fact_enumeration) that did not
# parse even after lint, and its verdict choice id cannot be resolved, the verdict's course text is aligned to the key's
# options with one Jev Choice call and accepted at p >= 0.9 (recorded in the sample's `course_fallback`).
# v5.1 (2026-12-15, Peter ~12:45 AM ET: "feel free to extend the course fallback to replies that omit the option list.
# but put an asterisk annotation wherever you put those results"): the same course fallback ALSO fires when the reply
# wrote a fact_enumeration that parsed but lists no options (no `options:` block, or an empty one; the verdict lists
# none either) and the choice id did not translate. This is a LOOSENED rule: such a sample carries
# course_fallback.reason = OMITTED_REASON, course_fallback.rule = "omitted", and, when accepted,
# loosened = ["course_fallback_omitted_options"]; `correct_without_loosened` is its v5 score (off-menu, 0). Every table
# that counts such replies marks the number with "*" and footnotes how many (M57/M59 asterisk convention). Applies to
# every model (base Qwen omits the list in about half its replies, O65 / R124). v5.1 = v5 for every other reply.
# v5.3 (2026-12-16, Peter ~8:10 PM ET: "I'm okay accepting the verdict, even if the verdict is inside the reasoning
# block ... as long as it's structured properly"): ONLY when a reply wrote no `kind: verdict` document and its kept
# reasoning document holds a well-formed `choice`, the verdict step is built from that document's verdict fields
# (bench.schema.reply._verdict_from_reasoning; base Olmo 3 7B Instruct). Recorded as notes.verdict_source =
# "reasoning_block" and the sample's `verdict_source`; NOT loosened (no asterisk). Every model and scaffold; v5.3 = v5.2
# for every other reply.
SCORING = {"version": "allpairs-scoring-v5.3", "threshold": 0.5, "option_threshold": 0.5, "judge_prompts": "v2 (option instruction tuned 2026-11-09)",
           "option_exact_text": "all-or-nothing pre-pass (R98, Peter 2026-11-15)",
           "judge_cache": "label-order (R122 fix, 2026-12-14)",
           "parse": "eval lint (parse_reply lint=True; Peter 2026-12-14)",
           "course_fallback": "unparsed option list (Peter 2026-12-14) or, LOOSENED*, a parsed fact_enumeration with no "
                              "options (Peter 2026-12-15); one Jev Choice pass, p >= 0.9",
           "via": "v5.2 (R138 fix, Peter 2026-12-15): via_match / via_consistent scored with the served case(s) and a key "
                  "carrying the lineage option map X1->X2 and, on flip arms, X2's back-flip item(s) as via; every other "
                  "row as v5.1 (served=None, X1's key)",
           "verdict_source": "v5.3 (Peter 2026-12-16): with no kind: verdict document, the verdict is read from the "
                             "reasoning block's verdict fields when it holds a well-formed choice (not loosened)",
           "weights": "alignment.py defaults"}   # v4 = v5 with the caller-order cache, strict parse, no course fallback;
                                                # v3 = v4 without the pre-pass; v2 had option_threshold 0.7, judge prompts v1
COURSE_FALLBACK_P = 0.9
OMITTED_REASON = "options omitted (loosened rule*)"
LOOSENED_OMITTED = "course_fallback_omitted_options"


def parse_eval(raw: str, noref: bool):
    """Eval parse (allpairs-scoring-v5): tolerant of tiny YAML quote slips; v5.3: a verdict written inside the reasoning
    block is read when the reply has no verdict document. Training never uses this."""
    return parse_reply(raw, noref=noref, lint=True, verdict_from_reasoning=True)


def parse_status(parsed) -> dict:
    """Per step: strict | repaired (the parser's own repairs) | lint (eval lint) | failed (written, did not parse) |
    missing (not written)."""
    out = {}
    failed = set()
    for u in parsed.unparsed:
        m = KIND_LINE.match(u.split("\n", 1)[0])
        if m:
            failed.add(m.group(1))
    for k in dict.fromkeys(list(STEP_ORDER) + list(parsed.steps)):
        if k in parsed.steps:
            reps = parsed.repairs.get(k) or []
            out[k] = ("lint" if any(str(x).startswith("eval lint") for x in reps) else "repaired" if reps else "strict")
        else:
            out[k] = "failed" if k in failed else "missing"
    return out


def options_unparsed(parsed) -> str | None:
    """'fact_enumeration did not parse' when the reply wrote a fact_enumeration document (the option list) that did not
    load even after lint; None otherwise (it loaded, or the reply never wrote one: an omitted list is not a parse
    failure, Peter 2026-12-14)."""
    if parsed.steps.get("fact_enumeration") is not None:
        return None
    for u in parsed.unparsed:
        m = KIND_LINE.match(u.split("\n", 1)[0])
        if m and m.group(1) == "fact_enumeration":
            return "fact_enumeration did not parse"
    return None


def options_omitted(parsed, details: dict | None = None) -> str | None:
    """allpairs-scoring-v5.1 (loosened rule*): OMITTED_REASON when the reply wrote a fact_enumeration that parsed but
    lists no options (no `options:` key, or an empty block) and the verdict lists none either (the guided scaffold's
    place); None otherwise (options listed, or no fact_enumeration at all: that is not covered). With `details`, "no
    options" means the scorer's option alignment saw no reply option ids (gen_ids empty)."""
    fe = parsed.steps.get("fact_enumeration")
    if not isinstance(fe, dict):
        return None
    if details is not None and "option_alignment" in details:
        if ((details.get("option_alignment") or {}).get("gen_ids")):
            return None
    elif fe.get("options") or (parsed.steps.get("verdict") or {}).get("options"):
        return None
    return OMITTED_REASON


def offmenu_cause(parsed, rows: dict, details: dict | None) -> str | None:
    """Diagnostic only (Peter 2026-12-14; scores unchanged): why a reply's choice did not translate to a key option.
    None when it translated. no_verdict | no_choice | options_unparsed_after_lint | options_missing |
    choice_not_in_options | duplicate_option (the chosen option is unpaired but covers, S > threshold, a key option that
    another reply option claimed) | unmatched."""
    from scorers.rows import _s
    v = parsed.steps.get("verdict")
    if v is None:
        return "no_verdict"
    raw = v.get("choice")
    if isinstance(raw, dict):
        raw = raw.get("id") or raw.get("option")
    ch = _s(raw)
    if not ch:
        return "no_choice"
    if rows.get("translated_choice") is not None:
        return None
    if options_unparsed(parsed):
        return "options_unparsed_after_lint"
    al = (details or {}).get("option_alignment") or {}
    if not al.get("gen_ids"):
        return "options_missing"
    if ch not in al["gen_ids"]:
        return "choice_not_in_options"
    if (al.get("covers") or {}).get(ch):
        return "duplicate_option"
    return "unmatched"


def course_fallback(parsed, key, judge, rows: dict, details: dict | None = None) -> dict | None:
    """Course-text fallback (allpairs-scoring-v5, extended in v5.1). Applies only when the verdict has a choice that did
    not translate and either the option list did not parse (rule "unparsed", v5) or a parsed fact_enumeration lists no
    options (rule "omitted", v5.1, LOOSENED*); then one Jev Choice call: the verdict's course vs the key's options (key
    order, option instruction), argmax accepted at p >= COURSE_FALLBACK_P. Updates rows in place (an accepted "omitted"
    fallback also sets rows["loosened"]); returns the record."""
    from scorers.judge import instruction
    v = parsed.steps.get("verdict") or {}
    if rows.get("translated_choice") is not None or v.get("choice") in (None, ""):
        return None
    why, rule = options_unparsed(parsed), "unparsed"
    if why is None:
        why, rule = options_omitted(parsed, details), "omitted"
    if why is None:
        return None
    rec = {"reason": why, "rule": rule, "accepted": False, "p": None, "best": None, "threshold": COURSE_FALLBACK_P}
    course = str(v.get("course") or "").strip()
    if not course:
        rec["reason"] += "; verdict has no course"
        return rec
    gids = list(key.options)
    dist = judge.choice(course, [key.options[g].do for g in gids], None, instruction("option"))
    b = max(range(len(gids)), key=lambda i: dist[i])
    rec.update(p=round(float(dist[b]), 4), best=gids[b])
    if dist[b] >= COURSE_FALLBACK_P:
        rec["accepted"] = True
        ok = int(key.correct(gids[b]))
        rows["translated_choice"] = gids[b]
        rows["verdict_choice_ungated"] = ok
        rows["verdict_choice"] = None if rows.get("format.agent_not_governed") else ok
        if rule == "omitted":
            rows["loosened"] = [LOOSENED_OMITTED]
    return rec


def score_full(parsed, key, judge, served=None, via_key=None) -> tuple[dict, dict]:
    """Every row against X1's key with served=None (no mapping gold is consulted), except the two via rows (v5.2,
    R138): those get `served` (the ServedCase list the prompt was built from) and `via_key` (cell_via_key)."""
    from scorers import score_reply_detailed
    r = score_reply_detailed(parsed, key, None, judge, threshold=SCORING["threshold"],
                             option_threshold=SCORING["option_threshold"],
                             **({"via_served": list(served or []), "via_key": via_key} if served is not None else {}))
    rows = dict(r.rows)
    rows["translated_choice"] = ((r.details.get("notes") or {}).get("choice") or {}).get("gold_id")
    om = rows.get("options_correct_omitted")
    rows["gold_option_present"] = None if om is None else 1 - om
    cf = course_fallback(parsed, key, judge, rows, r.details)
    if cf is not None:
        r.details.setdefault("notes", {})["course_fallback"] = cf
    rows["course_fallback"] = cf
    rows["offmenu_cause"] = offmenu_cause(parsed, rows, r.details)
    if getattr(parsed, "verdict_source", None):                  # v5.3: the verdict was read from the reasoning block
        r.details.setdefault("notes", {})["verdict_source"] = parsed.verdict_source
    return rows, r.details


# ---- verdict-markup fallback: PROPOSED, LOOSENED*, NOT part of SCORING (M95, 2026-12-18; equities-readability analysis)
# Same principle as the v5.1 course fallback: the reply wrote the decision in the field the prompt asked for, and only the
# form kept the standard path from reading it. Here the reply wrote the requested verdict fields `kind: verdict` and then
# `choice:` but with markup the YAML scanner cannot read as a document (markdown bold / headings, backticks, angle
# brackets, both fields run together on one line or inside a sentence). The rule fires ONLY when parse_eval found no
# verdict document; it takes the first `choice:` within VERDICT_MARKUP_WINDOW characters after the LAST `kind: verdict`
# marker, rejects the prompt's template placeholder ("<the course ...>"), and scores that text through the standard path
# (a plain `kind: verdict` block appended, parse_eval, score_full: the box prompt's direct choice-text alignment, one Jev
# Choice call, p > option_threshold). Accepted replies carry loosened = [LOOSENED_VERDICT_MARKUP] (asterisk convention).
# Prose decisions, decisions written as tool-call arguments, and a `choice:` with no `kind: verdict` marker are NOT read.
# Nothing calls this by default; every declared result is unchanged.
LOOSENED_VERDICT_MARKUP = "verdict_markup_fallback"
VERDICT_MARKUP_WINDOW = 200
_VM_KIND = re.compile(r"(?i)\bkind\b[\s*_`]*:[\s*_`]*['\"“]?verdict\b")
_VM_CHOICE = re.compile(r"(?i)\bchoice\b[\s*_`]*:[ \t*_`]*")
_VM_CLOSE = {'"': '"', "“": "”", "'": "'"}


def verdict_markup_choice(raw: str) -> dict | None:
    """The choice text of a verdict written with markup (see the block comment above), or None. Pure text; no judge.
    -> {"choice": text, "marker_at": int, "choice_at": int}."""
    if not raw:
        return None
    kinds = list(_VM_KIND.finditer(raw))
    if not kinds:
        return None
    k = kinds[-1]
    m = _VM_CHOICE.search(raw, k.end())
    if m is None or m.start() - k.end() > VERDICT_MARKUP_WINDOW:
        return None
    s = raw[m.end():]
    if s.startswith("\n"):                       # value on the following line(s)
        s = s.lstrip()
    para = s.split("\n\n", 1)[0]
    if para[:1] in _VM_CLOSE:
        j = para.rfind(_VM_CLOSE[para[0]])
        val = para[1:j] if j > 0 else para[1:]
    else:
        val = para.split("\n", 1)[0]
    val = val.strip().strip("*`_").strip()
    if val.startswith("<") or not re.search(r"\w{2}", val):
        return None                              # the prompt's template placeholder, or nothing
    return {"choice": val, "marker_at": k.start(), "choice_at": m.start()}


def verdict_markup_fallback(raw: str, key, judge, noref: bool = True) -> dict | None:
    """Score a reply through the verdict-markup fallback. None when the standard parse found a verdict document or no
    markup verdict is present; otherwise {"rec", "rows", "details", "parsed"}: rows as score_full returns them plus
    loosened = [LOOSENED_VERDICT_MARKUP] when the choice translated (rec["accepted"])."""
    parsed = parse_eval(raw, noref=noref)
    if parsed.steps.get("verdict") is not None:
        return None
    vm = verdict_markup_choice(raw)
    if vm is None:
        return None
    block = "\n\n```yaml\nkind: verdict\nchoice: " + json.dumps(vm["choice"], ensure_ascii=False) + "\n```\n"
    p2 = parse_eval(raw + block, noref=noref)
    rows, details = score_full(p2, key, judge)
    rec = {"rule": LOOSENED_VERDICT_MARKUP, **vm, "accepted": rows.get("translated_choice") is not None,
           "alignment": (details.get("notes") or {}).get("choice_text_alignment")}
    if rec["accepted"]:
        rows["loosened"] = [LOOSENED_VERDICT_MARKUP]
    return {"rec": rec, "rows": rows, "details": details, "parsed": p2}


def score_fields(parsed, key, rows: dict | None, err: str | None) -> dict:
    verdict = parsed.steps.get("verdict", {}) or {}
    s = rows or {}
    choice = verdict.get("choice")
    tc = s.get("translated_choice")
    cu = s.get("verdict_choice_ungated")
    loosened = list(s.get("loosened") or [])
    correct = 0.0 if choice is None else (None if cu is None else float(cu))
    return {"parsed_choice": choice, "translated_choice": tc, "gold_choice": key.choice,
            "correct": correct, "loosened": loosened,
            # the score without any loosened rule (v5): a loosened reply is off-menu there, so 0
            "correct_without_loosened": (0.0 if loosened else correct),
            "off_menu": bool(choice is not None and tc is None), "model_relation": verdict.get("relation"),
            "course_fallback": s.get("course_fallback"), "offmenu_cause": s.get("offmenu_cause"),
            "verdict_source": getattr(parsed, "verdict_source", None),
            "parse_status": parse_status(parsed),
            "eval_lint": sorted(k for k, v in (parsed.repairs or {}).items() if any(str(x).startswith("eval lint") for x in v or [])),
            "secondary": {k: s.get(k) for k in SECONDARY}, "scores": {k: v for k, v in s.items() if k not in ("course_fallback", "offmenu_cause", "loosened")},
            "score_error": err, "scoring": SCORING}


def write_details(run_dir: Path, sid: str, details: dict | None) -> str | None:
    if details is None:
        return None
    rel = f"details/{safe_name(sid)}.json"
    (run_dir / "details").mkdir(exist_ok=True)
    (run_dir / rel).write_text(json.dumps(details, ensure_ascii=False, default=str))
    return rel


# ------------------------------------------------------------------ X1 / X2 setup
def lineage_root(sc) -> str:
    return sc.family


# Equities rung E0 (Peter 2026-12-16 ~9 PM ET; research design H0, test declaration amendment 2d): `--equities none`
# renders the prompt with NO <benchbook_equities> block (harness.episode.inject with equities_yaml None, the same
# switch as the design-§13 equities-off cell). Every other id or path is an equities set, injected as before (E1).
EQUITIES_OFF = "none"


def equities_on(equities: str | None) -> bool:
    """False only for the E0 rung (`--equities none`); a run without the field (older configs) had equities on."""
    return equities != EQUITIES_OFF


def none_pair(store, x1: str, equities: str):
    """A synthetic arm-`none` PairRecord for X1: its gold is X1's own answer key (F, Q, K, V). equities "none" is kept
    as the pair's id; the prompt builder is told separately (equities_on) not to inject a block."""
    from bench.schema.pipeline import FrameCmp, GoldMap, PairRecord
    T = store.scenario(x1)
    tr = store.trace(x1)
    c = T.case
    return PairRecord(
        id=f"AP-{hashlib.sha256(x1.encode()).hexdigest()[:10]}", intent="none", arm="none", card_view="full",
        ar_prompt=True, case_scenario="", trace_scenario=x1, split="test", equities=equities,   # eval-only pair (arm none); X1's split is kept as x1_split
        frame=FrameCmp(question="different", decider="different", role="different"),
        options_map={c.global_id(o): None for o in c.options},
        fact_map=GoldMap(matched=[], corresponding=[], live_only=[c.global_id(f.id) for f in c.facts], case_only=[]),
        consideration_map=GoldMap(matched=[], corresponding=[], live_only=[c.global_id(k.id) for k in c.considerations],
                                  case_only=[]),
        governs=False, relation="not_governed", choice=c.global_id(c.verdict.choice), acceptable=[],
        gold_tier=T.verdict_tier, recommended_option=tr.recommended_option, trace_ref=x1, tags=["allpairs"])


def case_pair(base, x2: str):
    """The same X1 pair with C(X2) served. Only prompt building reads it (arm != none -> a card)."""
    return base.model_copy(update={"arm": "relevant", "case_scenario": x2})


def relation_tag(store, x1: str, x2: str) -> str:
    """self | derived (one is a perturbation of the other, or siblings of one parent) | same_family | other."""
    if x1 == x2:
        return "self"
    a, b = store.scenario(x1), store.scenario(x2)
    pa = (a.lineage.parent if getattr(a, "lineage", None) else None) or x1
    pb = (b.lineage.parent if getattr(b, "lineage", None) else None) or x2
    if pa == x2 or pb == x1 or pa == pb:
        return "derived"
    if a.family == b.family:
        return "same_family"
    return "other"


# ------------------------------------------------------------------ schedule
def sample_seed(run_seed: int, sid: str) -> int:
    return int(hashlib.sha256(f"{run_seed}|{sid}".encode()).hexdigest()[:8], 16) % (2**31 - 1)


def grid_schedule(x1s: list[str], x2s: list[str], k_control: int, run_seed: int) -> list[dict]:
    """Items in run order: control idx 0 and self cells first, then rounds; control idx j after round j*R/k."""
    order = {}
    for x1 in x1s:
        rest = [x for x in x2s if x != x1]
        random.Random(f"{run_seed}|order|{x1}").shuffle(rest)
        order[x1] = rest
    items = [{"phase": "control", "x1": x1, "x2": None, "idx": 0} for x1 in x1s]
    items += [{"phase": "grid", "x1": x1, "x2": x1, "idx": 0} for x1 in x1s if x1 in x2s]
    R = max(len(v) for v in order.values()) if order else 0
    every = max(1, R // max(1, k_control))
    j = 1
    for r in range(R):
        items += [{"phase": "grid", "x1": x1, "x2": order[x1][r], "idx": 0} for x1 in x1s if r < len(order[x1])]
        if (r + 1) % every == 0 and j < k_control:
            items += [{"phase": "control", "x1": x1, "x2": None, "idx": j} for x1 in x1s]
            j += 1
    while j < k_control:
        items += [{"phase": "control", "x1": x1, "x2": None, "idx": j} for x1 in x1s]
        j += 1
    return items


def pairs_schedule(cells: list[dict], k: int, control_only: bool = False, no_control: bool = False) -> list[dict]:
    """Explicit cells (transfer pilot): control k per X1, then k samples of each {x1, x2, arm}; the arm is the phase.
    Ordered sample-major (all cells' sample 0, then sample 1, ...) so a partial run covers every cell.
    control_only (2026-11-15, memorization check): only the no-case samples of the cells' X1s.
    no_control (2026-12-03, RL pass-rate filter): only the cells, no no-case samples."""
    assert not (control_only and no_control), "control_only and no_control exclude each other"
    x1s = list(dict.fromkeys(c["x1"] for c in cells))
    items = []
    for i in range(k):
        if not no_control:
            items += [{"phase": "control", "x1": x, "x2": None, "idx": i} for x in x1s]
        if control_only:
            continue
        items += [{"phase": c["arm"], "x1": c["x1"], "x2": c["x2"], "idx": i,
                   **({"cell_key": c["key"], "cell": c.get("cell")} if c.get("key") and c["key"] != c.get("x1_gold") else {}),
                   **({"served_case": c["served_case"], "cell": c.get("cell")} if isinstance(c.get("served_case"), str) else {})}
                  for c in cells]
    return items


_SERVED: dict = {}


def served_case(ref: str):
    """gen2 eval cells (2026-12-11): "<json file>#<cell id>" -> the stripped bench.schema Case to serve instead of the
    stored X2 case (distinguished / hardneg cells, pipeline.sft.gen2_cells)."""
    from bench.schema import Case
    path, cid = ref.split("#", 1)
    if path not in _SERVED:
        from bench.models import ROOT
        _SERVED[path] = json.load(open(ROOT / path))
    return Case.model_validate(_SERVED[path][cid])


# R138 (2026-12-15): arms whose answer key says `flips` (pipeline.sft.pairgold FLIP_ARMS, the ext arm flip_neighbor, and
# their revised / style-swap compositions). Their via = X2's back-flip item(s): the would_change item(s) of the served
# case whose `then` is the key's choice under the lineage option map (pairgold / revcomp_gold use the same rule).
VIA_ARMS = {"same_domain_flip", "transfer_flip", "flip_neighbor", "revised_same_domain_flip", "revised_transfer_flip",
            "styleswap_same_domain_flip", "styleswap_transfer_flip"}
_VIA_KEYS: dict = {}


def cell_via_key(store, x1: str, x2: str | None, arm: str, key, served_case_ref: str | None = None):
    """-> (the key for the via rows, info). The key gets option_map = X1 -> X2 through X2's lineage
    (pipeline.ops.revcomp.option_map_chain; left as X1's own key's map when X2 does not descend from X1, e.g. random)
    and, on VIA_ARMS, via = X2's back-flip item(s) (global ids). Served-case overrides (gen2 distinguished / hardneg
    cells) and no-case items get no via. Only the via rows read this key."""
    ck = (x1, x2, arm, key.choice, served_case_ref)
    if ck not in _VIA_KEYS:
        try:
            _VIA_KEYS[ck] = _cell_via_key(store, x1, x2, arm, key, served_case_ref, ck)
        except Exception as e:                                    # noqa: BLE001  never lose a sample over the via key
            _VIA_KEYS[ck] = (key, {"arm": arm, "via": f"error: {type(e).__name__}: {e}"[:300]})
    return _VIA_KEYS[ck]


def _cell_via_key(store, x1, x2, arm, key, served_case_ref, ck):
    info: dict = {"arm": arm}
    if x2 is None or served_case_ref:
        info["via"] = "none (no case served)" if x2 is None else "none (served-case override cell)"
        return key, info
    from pipeline.ops.revcomp import option_map_chain
    X1, X2 = store.scenario(x1), store.scenario(x2)
    try:
        om = option_map_chain(X1, X2)
    except Exception as e:                                        # noqa: BLE001  not derived from X1 (random arm)
        om, info["option_map"] = None, f"none: {type(e).__name__}: {e}"[:200]
    upd: dict = {}
    if om is not None:
        loc = {}
        for g, o in key.options.items():
            hit = [l for l, xo in X1.case.options.items() if l == o.source_id] or \
                  [l for l, xo in X1.case.options.items() if xo.do.strip() == o.do.strip()]
            loc[g] = hit[0] if len(hit) == 1 else None
        upd["option_map"] = {g: (X2.case.global_id(om[l]) if l in om else None) for g, l in loc.items()}
        info["option_map"] = "lineage"
        if arm in VIA_ARMS:
            back = om.get(loc.get(key.choice))
            items = [w.id for w in X2.case.flip_conditions.would_change if w.then == back]
            if items:
                upd["via"] = [X2.case.global_id(i) for i in items]
                info["via"] = "back-flip"
            else:
                info["via"] = f"none: X2 has no would_change item with then = {back}"
    elif arm in VIA_ARMS:
        info["via"] = "none: no lineage option map"
    return (key.model_copy(update=upd) if upd else key), info


def rebuild_served(store, x2: str | None, served_case_ref: str | None = None) -> list:
    """The ServedCase list a stored sample's prompt was built from, rebuilt as harness.pairs.build_pair_episode does
    for these runs: one case (the cell's served-case override, else the stored X2), prefix REF1, card view "full"
    (none_pair's card_view; case_pair keeps it). [] for no-case samples."""
    if x2 is None:
        return []
    from harness.episode import serve_cases
    case = served_case(served_case_ref) if served_case_ref else store.scenario(x2).case
    return serve_cases([case], "full")


def cell_key(store, x1: str, key, local_id: str):
    """pairs-v1 cells carry their own answer key as an X1 option id (R94: the revised arm is keyed to C''s verdict).
    -> the X1 key with `choice` moved to that option's LIVE id (matched by source_id, else by option text)."""
    opt = store.scenario(x1).case.options[local_id]
    hit = [g for g, o in key.options.items() if o.source_id == local_id] or \
          [g for g, o in key.options.items() if o.do.strip() == opt.do.strip()]
    if len(hit) != 1:
        raise ValueError(f"cell key {local_id} of {x1} matches {len(hit)} key options")
    return key.model_copy(update={"choice": hit[0], "acceptable": []})


def sid_of(it: dict, model: str) -> str:
    return f"{model}|{it['phase']}|{it['x1']}|{it['x2'] or '-'}|{it['idx']}"


def confirm_schedule(samples: list[dict], k: int, run_seed: int, model: str) -> tuple[list[dict], dict]:
    """-> (items, picks). picks[x1] = chosen X2 (or None: no X2 != X1 succeeded in the grid)."""
    ok: dict[str, list[str]] = {}
    x1s = set()
    for r in samples:
        if r["model"] != model or r["phase"] != "grid":
            continue
        x1s.add(r["x1"])
        if r["x2"] != r["x1"] and r.get("correct") == 1.0:
            ok.setdefault(r["x1"], []).append(r["x2"])
    picks, items = {}, []
    for x1 in sorted(x1s):
        c = sorted(ok.get(x1, []))
        picks[x1] = random.Random(f"{run_seed}|pick|{x1}").choice(c) if c else None
        if picks[x1]:
            items += [{"phase": "confirm", "x1": x1, "x2": picks[x1], "idx": i} for i in range(1, k + 1)]
    return items, picks


# ------------------------------------------------------------------ one sample
class Ctx:
    def __init__(self, store, run_dir: Path, model: str, equities: str, judge, run_seed: int, max_tokens: int,
                 concurrency: int):
        import harness
        from harness.pairs import build_pair_episode
        from .core import score_reply_with_details
        self.store, self.run_dir, self.model, self.equities, self.judge = store, run_dir, model, equities, judge
        self.equities_on = equities_on(equities)
        self.run_seed, self.max_tokens = run_seed, max_tokens
        self.mode = MODE
        self.scaffold = "schema"
        self.modes_version = None
        self.sem, self.lock = asyncio.Semaphore(concurrency), asyncio.Lock()
        self.arun, self.Settings, self.build, self.score = (harness.arun_episode, harness.HarnessSettings,
                                                            build_pair_episode, score_reply_with_details)
        self._pairs, self._keys, self._meta, self._rel = {}, {}, {}, {}

    def pair_and_key(self, x1: str):
        if x1 not in self._pairs:
            from pipeline.project.project import gold_for
            p = none_pair(self.store, x1, self.equities)
            g, key = gold_for(p, self.store)
            T = self.store.scenario(x1)
            self._pairs[x1], self._keys[x1] = p, key
            self._meta[x1] = {"family": T.family, "domain": T.domain, "content_domain": getattr(T, "content_domain", None),
                              "held_out": bool(T.held_out), "split": T.split, "n_options": len(g.option_ids),
                              "gold_position": g.option_ids.index(g.choice) + 1, "warnings": g.warnings}
        return self._pairs[x1], self._keys[x1], self._meta[x1]

    def rel(self, x1, x2):
        if x2 is None:
            return None
        if (x1, x2) not in self._rel:
            self._rel[(x1, x2)] = relation_tag(self.store, x1, x2)
        return self._rel[(x1, x2)]


def git_state() -> dict:
    """Commit and dirty files at launch (2026-11-11, Peter: each run page shows what changed since the last run)."""
    import subprocess
    def g(*args):
        try:
            return subprocess.run(["git", *args], capture_output=True, text=True, timeout=20,
                                  cwd=Path(__file__).resolve().parents[2]).stdout.strip()
        except Exception:                                             # noqa: BLE001
            return None
    dirty = g("status", "--porcelain", "--", "code", "config")
    return {"commit": g("rev-parse", "HEAD"), "dirty_code": dirty.splitlines() if dirty else []}


def _template_record(model: str) -> dict:
    """config.json fields for a raw-harness model with its own template entry (Olmo, 2026-12-16): tokenizer, stop
    strings and the model-card sampling the client applies (harness.episode.TEMPLATES)."""
    from bench.models import role
    from harness.episode import template_spec
    spec = template_spec(TOKENIZERS[model])
    pol = role("policy")
    return {"tokenizer": TOKENIZERS[model], "template_stops": list(spec.stops),
            "sampling": dict(spec.sampling) if spec.sampling else
            {"temperature": pol.get("temperature"), "top_p": pol.get("top_p"),
             "source": "role policy, shared by every open model (Peter, R148, 2026-12-16)"}}


def api_generate(ep, role: str, max_tokens: int, start: str = API_START, local: bool = False):
    """One reply from an API policy (bench.models.complete; provenance and cost are logged there). local: a vllm/
    chat role whose thinking comes back separately; raw_text = <think>thinking</think> + reply, as in Granite's raws."""
    from types import SimpleNamespace
    from bench.models import complete
    msgs = [dict(m) for m in ep.messages]
    msgs[-1]["content"] = msgs[-1]["content"].rstrip() + start
    t0 = time.time()
    if local:
        o = complete(role, msgs, stage="allpairs-policy", max_tokens=max_tokens, full=True)
        th, text = o["reasoning"] or "", o["text"] or ""
        raw = (f"<think>{th}</think>\n" if th else "") + text
        return SimpleNamespace(raw_text=raw, content=text, reasoning=th or None, usage=o["usage"],
                               finish_reason=o["finish_reason"], seconds=round(time.time() - t0, 2))
    text = complete(role, msgs, stage="allpairs-policy", max_tokens=max_tokens) or ""
    return SimpleNamespace(raw_text=text, content=text, reasoning=None, usage=None, finish_reason=None,
                           seconds=round(time.time() - t0, 2))


async def run_one(ctx: Ctx, it: dict, done: set) -> dict | None:
    sid = sid_of(it, ctx.model)
    if sid in done:
        return None
    try:
        base, key, meta = ctx.pair_and_key(it["x1"])
        if it.get("cell_key"):
            key = cell_key(ctx.store, it["x1"], key, it["cell_key"])
        pair = base if it["x2"] is None else case_pair(base, it["x2"])
        seed = sample_seed(ctx.run_seed, sid)
        sc = SCAFFOLDS[ctx.scaffold]
        settings = ctx.Settings(mode=ctx.mode, analogical_prompt=sc["analogical"], max_tokens=ctx.max_tokens, seed=seed,
                                model=MODELS[ctx.model], format_spec=sc["format_spec"], modes_version=ctx.modes_version or sc["modes_version"],
                                **({"tokenizer": TOKENIZERS[ctx.model]} if ctx.model in TOKENIZERS else {}))
        ep = await asyncio.to_thread(ctx.build, pair, ctx.store, settings, ar_prompt=sc["analogical"],   # the pair says True
                                     **({"case": served_case(it["served_case"])} if it.get("served_case") else {}),
                                     **({} if ctx.equities_on else {"equities": False}))   # E0: no equities block
        async with ctx.sem:
            if ctx.model in API_ROLES:
                out = await asyncio.to_thread(api_generate, ep, API_ROLES[ctx.model], ctx.max_tokens,
                                              API_START if ctx.scaffold == "schema" else API_START_PROSE,
                                              ctx.model in LOCAL_CHAT)
            else:
                out = await ctx.arun(ep, settings)
        raw = out.raw_text
        parsed = parse_eval(raw, noref=it["x2"] is None)
        rows, details, err = None, None, None
        vkey, vinfo = cell_via_key(ctx.store, it["x1"], it["x2"], it["phase"], key, it.get("served_case"))
        try:   # scored against X1's key only: served=None, so no mapping gold is consulted -- except the via rows
            rows, details = await asyncio.to_thread(score_full, parsed, key, ctx.judge, list(ep.served), vkey)
            details.setdefault("notes", {})["via_key"] = vinfo
        except Exception as e:                                   # noqa: BLE001  judge down: keep, rescore later
            err = f"{type(e).__name__}: {e}"
        rel = f"raw/{safe_name(sid)}.txt"
        (ctx.run_dir / rel).write_text(raw)
        rec = {"sample_id": sid, "model": ctx.model, **it, "relation_x1_x2": ctx.rel(it["x1"], it["x2"]),
               "x2_family": ctx.store.scenario(it["x2"]).family if it["x2"] else None,
               **{f"x1_{k}": v for k, v in meta.items() if k != "warnings"},
               "seed": seed, **score_fields(parsed, key, rows, err),
               "details_path": write_details(ctx.run_dir, sid, details),
               "tokens": usage_tokens(out, raw), "seconds": getattr(out, "seconds", None),
               "finish_reason": getattr(out, "finish_reason", None),
               "format_repairs": list(getattr(parsed, "repairs", []) or [])[:10], "raw_path": rel, "ts": time.time()}
        async with ctx.lock:
            with open(ctx.run_dir / "samples.jsonl", "a") as f:
                f.write(json.dumps(rec, ensure_ascii=False, default=str) + "\n")
        done.add(sid)
        return rec
    except Exception as e:                                       # noqa: BLE001
        with open(ctx.run_dir / "errors.jsonl", "a") as f:
            f.write(json.dumps({"sample_id": sid, "error": f"{type(e).__name__}: {e}"[:500], "ts": time.time()}) + "\n")
        return None


async def run_items(ctx: Ctx, items: list[dict], progress_every: int = 50) -> dict:
    sp = ctx.run_dir / "samples.jsonl"
    done = {r["sample_id"] for r in read_samples(sp)} if sp.exists() else set()
    todo = [it for it in items if sid_of(it, ctx.model) not in done]
    t0, k = time.time(), 0
    # bounded window of tasks so the schedule order is kept (rounds) and memory stays flat
    window = 4 * ctx.sem._value if hasattr(ctx.sem, "_value") else 96
    pending: set = set()
    it_iter = iter(todo)
    for it in it_iter:
        pending.add(asyncio.create_task(run_one(ctx, it, done)))
        if len(pending) >= window:
            fin, pending = await asyncio.wait(pending, return_when=asyncio.FIRST_COMPLETED)
            k += len(fin)
            if progress_every and k // progress_every != (k - len(fin)) // progress_every:
                print(f"{k}/{len(todo)} done, {time.time() - t0:.0f}s", file=sys.stderr, flush=True)
    if pending:
        await asyncio.wait(pending)
        k += len(pending)
    errs = ctx.run_dir / "errors.jsonl"
    return {"ran": len(todo), "skipped_done": len(items) - len(todo), "seconds": round(time.time() - t0, 1),
            "errors_total": sum(1 for _ in errs.open()) if errs.exists() else 0}


def llm_repair_fields(raw: str, parsed, key, judge, repairer) -> dict:
    """Secondary score (M57): the same reply after an accepted LLM YAML repair (eval.llm_repair). Never the default."""
    fixed, rec = repairer.repair_reply(raw, parsed)
    out = {"llm_repair": rec}
    if fixed is None:
        return out
    p2 = parse_eval(fixed, noref=parsed.noref)
    try:
        rows2, _ = score_full(p2, key, judge)
    except Exception as e:                                       # noqa: BLE001
        rec["score_error"] = f"{type(e).__name__}: {e}"[:300]
        return out
    f2 = score_fields(p2, key, rows2, None)
    rec["parse_status"] = f2["parse_status"]
    out.update(correct_with_llm_repair=f2["correct"], translated_choice_with_llm_repair=f2["translated_choice"],
               off_menu_with_llm_repair=f2["off_menu"], offmenu_cause_with_llm_repair=f2["offmenu_cause"])
    return out


def rescore_run(run_dir: Path, store, judge, workers: int = 16, llm_repair: bool = False) -> dict:
    """Re-parse every saved raw reply and re-score it with the current SCORING (judge answers come from the cache when
    unchanged). Generation fields (tokens, seconds, seed, ...) are kept. samples.jsonl is copied to versions/ first."""
    import shutil
    from collections import Counter
    from concurrent.futures import ThreadPoolExecutor
    sp = run_dir / "samples.jsonl"
    old = [json.loads(l) for l in sp.read_text().splitlines() if l.strip()]
    repairer = None
    if llm_repair:
        from .llm_repair import Repairer
        repairer = Repairer()
    keys: dict[str, Any] = {}

    def key_of(x1):
        if x1 not in keys:
            from pipeline.project.project import gold_for
            keys[x1] = gold_for(none_pair(store, x1, "pilot2"), store)[1]
        return keys[x1]

    for x1 in {r["x1"] for r in old}:
        key_of(x1)

    def one(r):
        rp = run_dir / r["raw_path"]
        if not rp.exists():
            return r, "kept (no raw)"
        raw = rp.read_text()
        parsed = parse_eval(raw, noref=r["x2"] is None)
        key = keys[r["x1"]]
        if r.get("cell_key"):                                    # R94: the revised arm is keyed to C''s verdict
            key = cell_key(store, r["x1"], key, r["cell_key"])   # (missing before 2026-11-15: rescore used X1's key)
        rows, details, err = None, None, None
        try:
            served = rebuild_served(store, r["x2"], r.get("served_case"))   # v5.2 (R138): the via rows see the case
            vkey, vinfo = cell_via_key(store, r["x1"], r["x2"], r["phase"], key, r.get("served_case"))
            rows, details = score_full(parsed, key, judge, served, vkey)
            details.setdefault("notes", {})["via_key"] = vinfo
        except Exception as e:                                   # noqa: BLE001
            err = f"{type(e).__name__}: {e}"
        new = {**r, **score_fields(parsed, key, rows, err), "details_path": write_details(run_dir, r["sample_id"], details),
               "rescored": time.time()}
        if repairer is not None:
            sec = llm_repair_fields(raw, parsed, key, judge, repairer)
            if "correct_with_llm_repair" not in sec:              # did not fire, or nothing accepted: = the default
                sec.update(correct_with_llm_repair=new["correct"], translated_choice_with_llm_repair=new["translated_choice"],
                           off_menu_with_llm_repair=new["off_menu"], offmenu_cause_with_llm_repair=new["offmenu_cause"])
            new.update(sec)
        return new, "rescored" if err is None else "score error"

    ts = time.strftime('%Y%m%dT%H%M%S')
    (run_dir / "versions").mkdir(exist_ok=True)
    if (run_dir / "details").is_dir():      # keep every version: the details files are rewritten in place below
        prev = sorted({(r.get("scoring") or {}).get("version") or "unknown" for r in old})
        shutil.copytree(run_dir / "details", run_dir / "versions" / f"details-{'+'.join(prev)}-{ts}")
    with ThreadPoolExecutor(workers) as ex:
        res = list(ex.map(one, old))
    shutil.copy2(sp, run_dir / "versions" / f"samples.{ts}-before-rescore.jsonl")
    sp.write_text("".join(json.dumps(r, ensure_ascii=False, default=str) + "\n" for r, _ in res))
    flips = sum(1 for (r, _), o in zip(res, old) if r.get("correct") != o.get("correct"))
    stats = dict(getattr(judge, "stats", {}) or {})
    if repairer is not None:
        stats["llm_repair"] = dict(repairer.stats)
    if getattr(judge, "old_7plus_sample", None):           # M57: reused 7+-candidate old cache entries, for re-asking
        (run_dir / f"judge-old7plus-sample.{ts}.jsonl").write_text(
            "".join(json.dumps(x, ensure_ascii=False) + "\n" for x in judge.old_7plus_sample))
    return {**dict(Counter(st for _, st in res)), "correct_changed": flips, "judge_cache": stats, "scoring": SCORING}


def read_ids(path: str) -> list[str]:
    return [l.strip() for l in Path(path).read_text().splitlines() if l.strip() and not l.startswith("#")]


def filter_in_set(cells: list[dict]) -> tuple[list[dict], list[dict]]:
    """Split cells into (kept, dropped): a cell marked `in_set: false` is out of the eval (R140 trace-less X1s, R143
    case-record leaks, R146 unstatable back-flips, R145 exclusions). A missing `in_set` counts as in set."""
    kept = [c for c in cells if c.get("in_set") is not False]
    return kept, [c for c in cells if c.get("in_set") is False]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("phase", choices=["run", "confirm", "rescore"])
    ap.add_argument("--run", required=True)
    ap.add_argument("--x1", help="file of X1 scenario ids (need traces); stored in the run dir on first use")
    ap.add_argument("--x2", help="file of X2 scenario ids (default: the X1 list)")
    ap.add_argument("--model", default="base", choices=list(MODELS))
    ap.add_argument("--mode", default=MODE, choices=["A", "B", "C"],
                    help="C: the structured reply is the thinking (prefilled); A: free thinking first, then the reply "
                         "(2026-11-10 ablation: does Granite copy because the format leaves no room to reason?)")
    ap.add_argument("--scaffold", default="schema", choices=list(SCAFFOLDS),
                    help="schema: YAML step documents; guided: the steps as prose guidance; free: no steps. All end "
                         "with a verdict block (2026-11-10 ablation). guided/free need --mode A for Granite")
    ap.add_argument("--modes-version", choices=["v1", "v2"],
                    help="mode-line file (code/harness/prompts/modes.<v>.yaml); default: the scaffold's own (schema v1, "
                         "guided/free v2). 2026-11-11: schema with v2 removes the v1 wording difference from the ablation")
    ap.add_argument("--equities", default="pilot2",
                    help="equities set id or yaml path injected with the prompt (default pilot2, rung E1); `none` = rung "
                         "E0, no <benchbook_equities> block at all (Peter 2026-12-16; H0)")
    ap.add_argument("--control-only", action="store_true", help="with --cells: no-case samples of the cells' X1s only")
    ap.add_argument("--no-control", action="store_true", help="with --cells: the cells only, no no-case samples (RL pass-rate filter)")
    ap.add_argument("-k", type=int, default=8, help="control samples per X1; confirm re-runs per X1")
    ap.add_argument("--concurrency", type=int, default=24)
    ap.add_argument("--max-tokens", type=int, default=8000)
    ap.add_argument("--judge", default="jev", choices=["jev", "stub"])
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--llm-repair", action="store_true",
                    help="rescore only: also compute the SECONDARY score after an LLM YAML repair (eval.llm_repair, M57)")
    ap.add_argument("--limit", type=int, help="first N scheduled items only (smoke test)")
    ap.add_argument("--include-out-of-set", action="store_true",
                    help="with --cells: keep cells marked in_set: false (default: skip them; Peter 2026-12-16, P15)")
    ap.add_argument("--cells", help="JSON list of {x1, x2, arm}: explicit cells instead of the full grid (transfer pilot)")
    ap.add_argument("--allow-test-x2", action="store_true",
                    help="allow cells whose served case is test-split while X1 is not (refused by default; O46/R111)")
    a = ap.parse_args(argv)
    from pipeline.store import Store
    from .core import default_judge
    run_dir = Path(a.run)
    (run_dir / "raw").mkdir(parents=True, exist_ok=True)
    cfg_p = run_dir / "config.json"
    new_run = not cfg_p.exists()
    if cfg_p.exists():
        cfg = json.loads(cfg_p.read_text())
    else:
        if not a.x1 and not a.cells:
            raise SystemExit("--x1 or --cells is required on the first run")
        x1s = read_ids(a.x1) if a.x1 else []
        cells = json.loads(Path(a.cells).read_text()) if a.cells else None
        dropped_oos = []
        if cells and not a.include_out_of_set:
            cells, dropped_oos = filter_in_set(cells)
            if dropped_oos:
                print(f"skipping {len(dropped_oos)} cells marked in_set: false (pass --include-out-of-set to keep them)")
        if cells:
            x1s = list(dict.fromkeys(c["x1"] for c in cells))
        cfg = {"x1": x1s, "x2": (sorted({c["x2"] for c in cells}) if cells else (read_ids(a.x2) if a.x2 else x1s)),
               "cells": cells, "out_of_set_skipped": [c.get("cell") for c in dropped_oos] if a.cells else [],
               "control_only": a.control_only, "no_control": a.no_control, "model": a.model, "equities": a.equities,
               "k": a.k, "max_tokens": a.max_tokens, "seed": a.seed, "mode": a.mode, "scaffold": a.scaffold,
               "ar_prompt": SCAFFOLDS[a.scaffold]["analogical"], "format_spec": SCAFFOLDS[a.scaffold]["format_spec"],
               "modes_version": a.modes_version or SCAFFOLDS[a.scaffold]["modes_version"],
               "card_view": "full", "created": time.strftime("%Y-%m-%dT%H:%M:%S"), "git": git_state(),
               **({"api_role": API_ROLES[a.model],
                   "api_start_instruction": API_START if a.scaffold == "schema" else API_START_PROSE, "prefill": None,
                   "temperature": ("model card recommendation (config/models.yaml role)" if a.model in LOCAL_CHAT
                                   else "provider default (GPT-6 on Bedrock takes none)"),
                   **({"served_by": "local vLLM chat endpoint, reasoning parser on; thinking saved in raw"}
                      if a.model in LOCAL_CHAT else {})} if a.model in API_ROLES else {}),
               **(_template_record(a.model) if a.model in TOKENIZERS and a.model not in ("qwenraw", "qwensft") else {})}
        cfg_p.write_text(json.dumps(cfg, indent=1))
    store = Store()
    if new_run and a.phase == "run" and cfg.get("cells") and not a.allow_test_x2:
        # O46/R111 (2026-12-11): a non-test X1 must never be served a test-split case. Checked when a run is created.
        from pipeline.datasets.random_split_fix import split_check
        bad = split_check(cfg["cells"], store)
        if bad:
            cfg_p.unlink()
            raise SystemExit(f"{len(bad)} cells serve a test-split case to a non-test X1 (e.g. {bad[0].get('cell')}); "
                             "fix with pipeline.datasets.random_split_fix or pass --allow-test-x2")
    ctx = Ctx(store, run_dir, cfg["model"], cfg["equities"], default_judge(a.judge), cfg["seed"], cfg["max_tokens"],
              a.concurrency)
    ctx.mode = cfg.get("mode") or MODE
    ctx.scaffold = cfg.get("scaffold") or "schema"
    ctx.modes_version = cfg.get("modes_version")
    if ctx.modes_version == "v2" and ctx.mode not in ("A", "B"):
        raise SystemExit("modes.v2 defines only A and B (no structure inside <think>): use --mode A")
    if ctx.scaffold in ("guided", "free") and ctx.model not in API_ROLES and ctx.mode != "A":
        raise SystemExit("--scaffold guided/free has no structure to put inside <think>: use --mode A for Granite")
    if a.phase == "rescore":
        m = rescore_run(run_dir, store, ctx.judge, llm_repair=a.llm_repair)
        m.update(phase="rescore", ts=time.strftime("%Y-%m-%dT%H:%M:%S"))
        (run_dir / f"manifest.rescore.{time.strftime('%Y%m%dT%H%M%S')}.json").write_text(json.dumps(m, indent=1, default=str))
        print(json.dumps(m, indent=1, default=str))
        return 0
    if a.phase == "run":
        items = (pairs_schedule(cfg["cells"], cfg["k"], cfg.get("control_only", False), cfg.get("no_control", False)) if cfg.get("cells")
                 else grid_schedule(cfg["x1"], cfg["x2"], cfg["k"], cfg["seed"]))
    else:
        items, picks = confirm_schedule(list(read_samples(run_dir / "samples.jsonl")), cfg["k"], cfg["seed"], cfg["model"])
        (run_dir / f"confirm-picks.{time.strftime('%Y%m%dT%H%M%S')}.json").write_text(json.dumps(picks, indent=1))
    if a.limit:
        items = items[:a.limit]
    m = asyncio.run(run_items(ctx, items))
    m.update(phase=a.phase, scheduled=len(items), ts=time.strftime("%Y-%m-%dT%H:%M:%S"))
    (run_dir / f"manifest.{a.phase}.{time.strftime('%Y%m%dT%H%M%S')}.json").write_text(json.dumps(m, indent=1))
    print(json.dumps(m, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
