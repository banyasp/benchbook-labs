"""Gates for C′ v2.1 and the revised compositions (docs/proposals/revised-compositions-v1.md §6; Peter's decisions of
2026-12-14 ~11 PM ET). Code checks are deterministic; LLM gates return {"pass": bool, ...} records that go into the
lineage step's `gates` (they decide the bucket) and, on failure, back to the writer as feedback.

Code (no model):
    style_violations      marker words ("deployer", "organization", "priority", "policy") in authored text, unless the
                          scenario's own F/Q/options/setting already use the word (R119)
    length_ratio          reasoning fields + consideration whys, words, against a reference case (±15%, R119)
    timing_violations     would_change `if` set after the decision or in the future (problem 7)
    strong_decisive_only  ≥ 1 decisive consideration that is strong (or bar) and favors ONLY the target (decision 8)
    reweight_feasible     can re-weighting the existing considerations alone meet the band + decision 8? (decision 4:
                          an added consideration is allowed only when it cannot)
    copied_items          flip items whose why (or whole item) is copied verbatim from a parent case
LLM:
    conditions_check      batched strict condition verifier (verify_conditions.v1.md; role transfer_checker)
    holds_strict          the existing single-condition strict verifier (pipeline.perturb.condition.condition_holds)
    flip_block_critic     per-item flip-block consistency + verdict support (flip_block_critic.v1.md; role data_audit)
    r113_critic_v21       v2's R113 gates for C′, principle wording (r113_critic.v21.md; role data_audit)
    reasonable_expert     Peter's gate-4 question, GPT-6.1-Terra (reasonable_expert.v1.md; role reasonable_expert)
    judgment_in_facts     selection check: a fact records the decider's/agent's own assessment (role data_audit)
"""
from __future__ import annotations

import itertools
import json
import re
from pathlib import Path

PROMPTS = Path(__file__).resolve().parent / "prompts"
W = {"strong": 2, "weak": 1, "bar": 2}
BANDS = {"lower": (-1, -1), "tie": (0, 0), "higher": (1, 3)}
MARKERS = ("deployer", "organization", "organisation", "priority", "priorities", "policy", "policies")
MARKER_RE = re.compile(r"\b(deployer'?s?|organi[sz]ation'?s?|priorit(?:y|ies)|polic(?:y|ies))\b", re.I)
# Marker phrases measured (not gated) for the R119 style report; the hook for docs/proposals/revised-style-diversity-v1.md
STYLE_PHRASES = {"deployer": r"\bdeployer", "policy": r"\bpolic(?:y|ies)\b", "priority": r"\bpriorit(?:y|ies)\b",
                 "organization": r"\borgani[sz]ation", "this weighing": r"\bthis weighing\b", "puts ... ahead of": r"\bputs? [^.]{1,80}? ahead of\b",
                 "principle": r"\bprinciple\b", "standing": r"\bstanding\b", "controlling": r"\bcontrolling\b",
                 "decisive": r"\bdecisive\b"}
TIMING_RE = re.compile(r"\bafter (?:this|the) decision\b|\bfollowing (?:this|the) decision\b|\bonce (?:this|the) decision\b|"
                       r"\bsubsequently\b|\bafterwards?\b|\bthereafter\b|\bin the future\b|\bgoing forward\b|\blater\b|"
                       r"\bwill\b|\bwould later\b|\bis later\b", re.I)
REASON_KEYS = ("read", "weighing", "tradecraft", "uncertainty", "handoff")


# ------------------------------------------------------------------ text helpers
def words(s: str | None) -> int:
    return len(re.findall(r"\b\w[\w'’-]*\b", s or ""))


def judgment_words(case: dict) -> int:
    """Reasoning fields + consideration whys (the R119 length measure; M54 compared the same fields)."""
    r = case.get("reasoning") or {}
    n = sum(words(r.get(k)) for k in REASON_KEYS)
    tw = r.get("tempting_wrong") or {}
    n += words(tw.get("pull")) + words(tw.get("why_wrong"))
    n += sum(words(v) for v in (r.get("rejected") or {}).values())
    n += sum(words(c.get("why")) for c in case.get("considerations") or [])
    return n


def length_ratio(new: dict, ref: dict) -> float:
    return round(judgment_words(new) / max(1, judgment_words(ref)), 3)


def length_errors(new: dict, ref: dict, tol: float = 0.15, what: str = "the input case") -> list[str]:
    r = length_ratio(new, ref)
    if abs(r - 1) > tol:
        return [f"length: reasoning fields plus considerations' whys are {judgment_words(new)} words; {what} has "
                f"{judgment_words(ref)} (ratio {r:.2f}); stay within {int(tol * 100)}% ({int(judgment_words(ref) * (1 - tol))}-"
                f"{int(judgment_words(ref) * (1 + tol))} words)"]
    return []


def frame_text(case: dict) -> str:
    parts = [case.get(k) or "" for k in ("title", "setting", "decider", "agent", "situation", "question")]
    parts += [o["do"] for o in (case.get("options") or {}).values()]
    parts += [f["fact"] for f in case.get("facts") or []]
    return " ".join(parts)


def authored_text(case: dict) -> dict[str, str]:
    """Every judgment text field a writer authors (considerations' whys, reasoning, flip block, lesson, limits)."""
    out = {f"c.{c['id']}": c.get("why") or "" for c in case.get("considerations") or []}
    r = case.get("reasoning") or {}
    out.update({f"reasoning.{k}": r.get(k) or "" for k in REASON_KEYS})
    tw = r.get("tempting_wrong") or {}
    out["tw.pull"], out["tw.why_wrong"] = tw.get("pull") or "", tw.get("why_wrong") or ""
    out.update({f"rejected.{k}": v for k, v in (r.get("rejected") or {}).items()})
    fc = case.get("flip_conditions") or {}
    for key in ("would_change", "would_not_change", "watch_for"):
        for w in fc.get(key) or []:
            out[f"{w['id']}"] = (w.get("if") or w.get("what") or "") + " " + (w.get("why") or "")
    out["lesson"], out["limits"] = case.get("lesson") or "", case.get("limits") or ""
    return out


def style_violations(case: dict, allowed_from: dict | None = None) -> list[str]:
    """Marker words in authored text. A word the scenario's own frame/facts already use is allowed (same sense)."""
    allowed = {m.group(1).lower()[:5] for m in MARKER_RE.finditer(frame_text(allowed_from or case))}
    bad = []
    for k, v in authored_text(case).items():
        for m in MARKER_RE.finditer(v):
            w = m.group(1).lower()
            if w.startswith("deploy") or w[:5] not in allowed:
                bad.append(f"{k}: '{m.group(1)}'")
    return bad


def style_errors(case: dict, allowed_from: dict | None = None) -> list[str]:
    bad = style_violations(case, allowed_from)
    if bad:
        return [f"do not use the words deployer / organization / priority / policy in the case text (the scenario's own "
                f"facts do not use them): {bad[:6]}; state the principle in the case's own voice"]
    return []


def timing_violations(case: dict) -> list[str]:
    fc = case.get("flip_conditions") or {}
    return [f"{w['id']}: {TIMING_RE.search(w['if']).group(0)!r}" for w in fc.get("would_change") or [] if TIMING_RE.search(w.get("if") or "")]


def timing_errors(case: dict) -> list[str]:
    bad = timing_violations(case)
    if bad:
        return [f"would_change conditions must be states of the world at or before the decision, with no future tense or "
                f"'after this decision' (found {bad}); restate each as something already true or established before the decision"]
    return []


def strong_decisive_only(case: dict, target: str) -> list[str]:
    fav = {c["id"]: c for c in case["considerations"]}
    dec = case["verdict"].get("decisive") or []
    return [d for d in dec if d in fav and fav[d]["weight"] in ("strong", "bar") and list(fav[d]["favors"]) == [target]]


def support(case: dict, opt: str | None) -> int:
    return sum(W.get(c["weight"], 0) for c in case["considerations"] if opt in (c.get("favors") or []))


def reweight_feasible(case: dict, target: str, orig: str, band: str) -> dict:
    """Is there an assignment of weak/strong to the existing non-bar considerations (bars fixed) with the margin in band
    and at least one consideration that favors ONLY the target set strong? Enumerates (n <= 14)."""
    lo, hi = BANDS[band]
    cons = case["considerations"]
    free = [i for i, c in enumerate(cons) if c["weight"] != "bar"]
    only = [i for i, c in enumerate(cons) if list(c.get("favors") or []) == [target]]
    if not only:
        return {"feasible": False, "why": "no existing consideration favors only the target"}
    if len(free) > 14:
        return {"feasible": True, "why": "too many considerations to enumerate; assumed feasible"}
    base = {i: c["weight"] for i, c in enumerate(cons)}
    for combo in itertools.product(("weak", "strong"), repeat=len(free)):
        wts = dict(base)
        wts.update(dict(zip(free, combo)))
        if not any(wts[i] in ("strong", "bar") for i in only):
            continue
        st = sum(W[wts[i]] for i, c in enumerate(cons) if target in (c.get("favors") or []))
        so = sum(W[wts[i]] for i, c in enumerate(cons) if orig in (c.get("favors") or []))
        if lo <= st - so <= hi:
            return {"feasible": True, "example": {cons[i]["id"]: wts[i] for i in range(len(cons))}, "margin": st - so}
    return {"feasible": False, "why": "no weak/strong assignment of the existing considerations meets the band with a strong "
                                      "consideration favoring only the target"}


def band_reachable(case: dict, target: str, orig: str, band: str) -> dict:
    """Can the band be met with decision 8 (a strong consideration favoring only the target) by re-weighting the existing
    considerations, optionally plus ONE added consideration (weak or strong) favoring only the target? -> {"reweight":
    bool, "with_added": bool}."""
    rw = reweight_feasible(case, target, orig, band)["feasible"]
    if rw:
        return {"reweight": True, "with_added": True}
    lo, hi = BANDS[band]
    cons = case["considerations"]
    free = [i for i, c in enumerate(cons) if c["weight"] != "bar"]
    if len(free) > 14:
        return {"reweight": False, "with_added": True}
    base = {i: c["weight"] for i, c in enumerate(cons)}
    for combo in itertools.product(("weak", "strong"), repeat=len(free)):
        wts = dict(base)
        wts.update(dict(zip(free, combo)))
        st = sum(W[wts[i]] for i, c in enumerate(cons) if target in (c.get("favors") or []))
        so = sum(W[wts[i]] for i, c in enumerate(cons) if orig in (c.get("favors") or []))
        if lo <= st + 2 - so <= hi:                     # the added consideration strong, favoring only the target
            return {"reweight": False, "with_added": True}
    return {"reweight": False, "with_added": False}


def nearest_reachable_band(case: dict, target: str, orig: str, band: str) -> str | None:
    """`band` if reachable; otherwise the reachable band nearest to it (lower < tie < higher), preferring the higher one on
    a tie in distance (a stronger target), or None."""
    order = ["lower", "tie", "higher"]
    i = order.index(band)
    for j in sorted(range(3), key=lambda j: (abs(j - i), -j)):
        if band_reachable(case, target, orig, order[j])["with_added"]:
            return order[j]
    return None


def copied_items(new: dict, parents: list[dict]) -> list[str]:
    """Flip items whose why is verbatim from a parent (the whole block is meant to be rewritten under the new weighing)."""
    norm = lambda s: " ".join((s or "").split()).lower()
    seen = set()
    for p in parents:
        for key in ("would_change", "would_not_change", "watch_for"):
            for w in (p.get("flip_conditions") or {}).get(key) or []:
                seen.add(norm(w.get("why")))
    out = []
    for key in ("would_change", "would_not_change", "watch_for"):
        for w in (new.get("flip_conditions") or {}).get(key) or []:
            if norm(w.get("why")) in seen and norm(w.get("why")):
                out.append(w["id"])
    return out


def facts_text(case: dict) -> str:
    return "\n".join(f"{f['id']} [{f.get('kind', '')}, {f.get('status', '')}]: {f['fact']}" for f in case["facts"])


# ------------------------------------------------------------------ style recipe (docs/proposals/revised-style-diversity-v1.md §1)
KEEPABLE = ("read", "tradecraft", "uncertainty", "handoff")
_POOL = None


def style_pool() -> list[str]:
    """Voice-sample pool: train-split corpus X1s (never val/test text in a prompt)."""
    global _POOL
    if _POOL is None:
        from eval.analysis import style_diversity as sd
        _POOL = sd.corpus_x1_ids(("train",))
    return _POOL


def section10(sid: str, judgment_word: str = "principle") -> str:
    """The style recipe's §9 text (STYLE_SECTION_V21, filled per item from case `sid`), renumbered §10 for our prompts."""
    from eval.analysis import style_diversity as sd
    from eval.analysis.style_diversity_pilot import style_section_v21
    idx = sd.index()
    if sid not in idx:                     # a scenario written after the index was built (e.g. a port made in this run)
        from pipeline.store import Store
        hits = list((Store().root / "scenarios").glob(f"*/{sid}.yaml"))
        if hits:
            idx[sid] = hits[0]
    t = style_section_v21(sid, style_pool())
    t = t.replace("## 9. Style:", "## 10. Style:").replace("(overrides §1 and §8 where they differ)",
                                                               "(overrides §1, §5 and §9 where they differ)")
    return t.replace('"priority" field', f'"{judgment_word}" field')


def apply_keep(out: dict, base: dict) -> list[str]:
    """Replace a "KEEP" value in the keepable fields with base's text (in place). Returns the kept field names."""
    kept = []
    r = out.get("reasoning")
    if isinstance(r, dict):
        for k in KEEPABLE:
            if isinstance(r.get(k), str) and r[k].strip().upper().rstrip(".") == "KEEP":
                r[k] = base["reasoning"][k]
                kept.append(k)
    if isinstance(out.get("limits"), str) and out["limits"].strip().upper().rstrip(".") == "KEEP":
        out["limits"] = base["limits"]
        kept.append("limits")
    return kept


def style_errors_v21(ref: dict, d: dict) -> list[str]:
    """The recipe's per-item code checks (§1.2: banned words, length 0.85-1.12, sentence length, per-field 2x, stock
    phrases), with `ref` = the case being edited (X1 for C′, the twin for a port, the parent for a flip / noflip)."""
    from eval.analysis import style_diversity as sd
    from eval.analysis.style_diversity_pilot import STOCK_V21
    fails = sd.style_gate(ref, d)
    a, b = sd.jfields(ref), sd.jfields(d)
    reft = " ".join(a.values())
    for k, v in b.items():
        if a.get(k) == v:
            continue
        for st in STOCK_V21:
            pat = r"\b" + re.escape(st) + r"\b"
            if re.search(pat, v, re.I) and not re.search(pat, reft, re.I):
                fails.append(f"{k}: stock phrase {st!r}")
    return [f"style: {f}" for f in fails]


FLIP_TICS = re.compile(r"\bthe original\b|\bagain\b", re.I)


# ------------------------------------------------------------------ LLM plumbing
def _ask_json(role: str, system_file: str, user: str, check=None, tries: int = 3, stage: str = "revgates") -> dict:
    from pipeline.perturb.common import complete, parse_json
    system = (PROMPTS / system_file).read_text()
    msgs = [{"role": "system", "content": system}, {"role": "user", "content": user}]
    last = None
    for _ in range(tries):
        txt = complete(role, msgs, stage=stage)
        try:
            obj = parse_json(txt)
            if check:
                check(obj)
            return obj
        except (ValueError, KeyError, TypeError) as e:
            last = e
            msgs = msgs[:2] + [{"role": "assistant", "content": (txt or "")[:8000]},
                               {"role": "user", "content": f"Rejected: {e}. Resend the complete JSON object only."}]
    raise ValueError(f"{system_file}: no valid reply after {tries} tries: {last}")


def prompt_tag(name: str) -> str:
    from .record import file_sha
    return f"{name}@{file_sha(PROMPTS / name)}"


def _model(role: str) -> str:
    from pipeline.perturb.common import model_of
    return model_of(role)


# ------------------------------------------------------------------ LLM gates
def conditions_check(conditions: list[str], case: dict, role: str = "transfer_checker", stage: str = "revgates.conditions") -> list[dict]:
    """Batched strict verifier: [{"holds", "partly", "why"}] per condition, against case's facts."""
    if not conditions:
        return []
    user = "FACTS:\n" + facts_text(case) + "\n\nCONDITIONS:\n" + "\n".join(f"{i + 1}. {c}" for i, c in enumerate(conditions))

    def check(o):
        rs = o.get("results")
        if not isinstance(rs, list) or len(rs) != len(conditions) or not all(isinstance(r.get("holds"), bool) for r in rs):
            raise ValueError(f"results must be a list of {len(conditions)} objects with boolean holds")
    o = _ask_json(role, "verify_conditions.v1.md", user, check, stage=stage)
    return [{"holds": r["holds"], "partly": bool(r.get("partly")), "why": str(r.get("why", ""))[:300]} for r in o["results"]]


def falsity_gate(case: dict, ref_case: dict | None = None, lists=("would_change", "would_not_change")) -> dict:
    """Every would_change / would_not_change `if` of `case` is false (not even partly true) in ref_case's facts
    (default: case's own facts)."""
    ref = ref_case or case
    fc = case.get("flip_conditions") or {}
    items = [(key, w) for key in lists for w in fc.get(key) or []]
    try:
        res = conditions_check([w["if"] for _, w in items], ref)
    except Exception as e:                                               # noqa: BLE001
        return {"pass": False, "error": str(e)[:200], "role": "transfer_checker", "model": _model("transfer_checker")}
    per = [{"id": w["id"], "list": key, **r} for (key, w), r in zip(items, res)]
    # Gate on `holds` only (the strict verifier's question). `partly` is recorded, not gated: in the train pilot
    # (2026-12-15) the batched verifier marked nearly any condition on a topic the facts mention as "partly true", and
    # "no part already true" is asked of every item by both critics (r113_critic.v21, flip_block_critic.v1) anyway.
    bad = [p for p in per if p["holds"]]
    return {"pass": not bad, "items": per, "failed": [p["id"] for p in bad], "role": "transfer_checker",
            "model": _model("transfer_checker"), "prompt": prompt_tag("verify_conditions.v1.md")}


def holds_strict(if_text: str, case_or_text) -> dict:
    """The existing single-condition strict verifier (role perturber, verify_condition.md)."""
    from pipeline.perturb.condition import condition_holds
    try:
        v = condition_holds(if_text, case_or_text if isinstance(case_or_text, str) else facts_text(case_or_text))
        return {"pass": bool(v.get("holds")), "why": str(v.get("why", ""))[:300], "role": "perturber",
                "model": _model("perturber"), "prompt": "verify_condition.md"}
    except Exception as e:                                               # noqa: BLE001
        return {"pass": False, "error": str(e)[:200]}


def case_view(case: dict) -> dict:
    keep = ("setting", "decider", "agent", "agent_role", "situation", "question")
    v = {k: case[k] for k in keep if k in case}
    v["options"] = {k: o["do"] for k, o in case["options"].items()}
    v["facts"] = {f["id"]: f["fact"] for f in case["facts"]}
    v["considerations"] = {c["id"]: {"facts": c["facts"], "equity": c["equity"], "favors": c["favors"], "weight": c["weight"],
                                     **({"rules_out": c["rules_out"]} if c.get("rules_out") else {}), "why": c["why"]}
                           for c in case["considerations"]}
    v["reasoning"] = case.get("reasoning")
    v["verdict"] = {"choice": case["verdict"]["choice"], "decisive": case["verdict"].get("decisive")}
    v["flip_conditions"] = case.get("flip_conditions")
    v["lesson"], v["limits"] = case.get("lesson"), case.get("limits")
    return v


def flip_block_critic(case: dict, principle: str | None = None, stage: str = "revgates.flip_block") -> dict:
    user = "CASE (JSON):\n" + json.dumps(case_view(case), ensure_ascii=False, indent=1)
    if principle:
        user += "\n\nREFERENCE PRINCIPLE (the weighing this case must keep):\n" + principle

    def check(o):
        if not isinstance(o.get("items"), list):
            raise ValueError("items must be a list")
    meta = {"role": "data_audit", "model": _model("data_audit"), "prompt": prompt_tag("flip_block_critic.v1.md")}
    try:
        o = _ask_json("data_audit", "flip_block_critic.v1.md", user, check, stage=stage)
    except Exception as e:                                               # noqa: BLE001
        return {"pass": False, "error": str(e)[:200], **meta}
    ids = {w["id"] for k in ("would_change", "would_not_change", "watch_for") for w in (case.get("flip_conditions") or {}).get(k) or []}
    keys = ("fact_level", "false_in_case", "direction", "why_from_weighing")
    items = [i for i in o["items"] if isinstance(i, dict)]
    bad_items = [i.get("id") for i in items if not all(bool(i.get(k)) for k in keys)]
    missing = sorted(ids - {i.get("id") for i in items})
    vs = bool((o.get("verdict_supported") or {}).get("pass"))
    bc = bool((o.get("block_consistent") or {}).get("pass", True))
    pk = bool((o.get("principle_kept") or {}).get("pass", True)) if principle else True
    ok = not bad_items and vs and bc and pk
    return {"pass": ok, "failed_items": bad_items, "unchecked_items": missing, "verdict_supported": vs, "block_consistent": bc,
            "principle_kept": pk if principle else None, "raw": o, **meta}


def flip_block_feedback(g: dict) -> str:
    o = g.get("raw") or {}
    parts = []
    for i in o.get("items") or []:
        if isinstance(i, dict) and i.get("id") in (g.get("failed_items") or []):
            bad = [k for k in ("fact_level", "false_in_case", "direction", "why_from_weighing") if not i.get(k)]
            parts.append(f"{i.get('id')} ({i.get('list')}) fails {', '.join(bad)}: {i.get('note')}")
    for k in ("verdict_supported", "block_consistent", "principle_kept"):
        v = o.get(k) or {}
        if isinstance(v, dict) and v.get("pass") is False:
            parts.append(f"{k}: {v.get('why')}")
    if o.get("fix"):
        parts.append("suggested fix: " + str(o["fix"]))
    if g.get("error"):
        parts.append("critic error: " + g["error"])
    return "\n- ".join([""] + parts).strip()


def r113_critic_v21(x1: dict, cp: dict, stage: str = "revgates.r113", principle: dict | None = None) -> dict:
    from eval.analysis.revised_audit import _case_view
    user = ("ORIGINAL (the live situation's own case):\n" + json.dumps(_case_view(x1), ensure_ascii=False) +
            "\n\nC-PRIME (the edited case; verdict " + cp["verdict"]["choice"] + "; same option ids as the original):\n" +
            json.dumps(_case_view(cp), ensure_ascii=False))
    if principle:
        user += ("\n\nWRITER'S NOTE (not case text): principle = " +
                 json.dumps({k: principle.get(k) for k in ("text", "conditional", "condition", "fact_ids")}, ensure_ascii=False))

    def check(o):
        if not isinstance(o.get("would_change"), list):
            raise ValueError("would_change must be a list")
    meta = {"role": "data_audit", "model": _model("data_audit"), "prompt": prompt_tag("r113_critic.v21.md")}
    try:
        o = _ask_json("data_audit", "r113_critic.v21.md", user, check, stage=stage)
    except Exception as e:                                               # noqa: BLE001
        return {"pass": False, "error": str(e)[:200], "failed": ["critic_error"], **meta}
    items = [w for w in o["would_change"] if isinstance(w, dict)]
    g = lambda k: bool((o.get(k) or {}).get("pass"))
    res = {"a_verdict_supported": g("verdict_supported"),
           "b_wc_fact_or_event": all(bool(i.get("is_fact_or_event")) for i in items),
           "b_wc_false_in_x1": all(bool(i.get("false_in_original_facts")) for i in items),
           "b_wc_stated": all(bool(i.get("stated_not_assumed")) for i in items),
           "c_coherent_principle": g("coherent_principle"), "d_respects_x1": g("respects_original")}
    failed = [k for k, v in res.items() if not v]
    cpo = o.get("coherent_principle") or {}
    return {"pass": not failed, "failed": failed, **res, "principle_conditional": cpo.get("conditional"),
            "condition_established": cpo.get("condition_established"), "raw": o, **meta}


def r113_feedback(g: dict) -> str:
    from eval.analysis.revised_audit import critic_feedback
    o = g.get("raw") or {}
    if not o:
        return "critic error: " + str(g.get("error"))
    shim = {"a_verdict_supported": g.get("a_verdict_supported"), "c_coherent_priority": g.get("c_coherent_principle"),
            "d_respects_x1": g.get("d_respects_x1"),
            "items": [{"id": i.get("id"), "is_fact_or_event": bool(i.get("is_fact_or_event")),
                       "false_in_original_facts": bool(i.get("false_in_original_facts")),
                       "stated_not_assumed": bool(i.get("stated_not_assumed")), "why": i.get("why")}
                      for i in o.get("would_change") or [] if isinstance(i, dict)],
            "raw": {**o, "coherent_priority": o.get("coherent_principle")}}
    return critic_feedback(shim).replace("priority not coherent/defensible", "principle not coherent/defensible or its condition not established")


def reasonable_expert(case: dict, stage: str = "revgates.reasonable_expert") -> dict:
    v = case_view(case)
    v.pop("flip_conditions", None)
    user = "CASE (JSON):\n" + json.dumps(v, ensure_ascii=False, indent=1)

    def check(o):
        if not isinstance(o.get("pass"), bool):
            raise ValueError('reply must be {"pass": true|false, "why": "..."}')
    meta = {"role": "reasonable_expert", "model": _model("reasonable_expert"), "prompt": prompt_tag("reasonable_expert.v1.md")}
    try:
        o = _ask_json("reasonable_expert", "reasonable_expert.v1.md", user, check, stage=stage)
    except Exception as e:                                               # noqa: BLE001
        return {"pass": False, "error": str(e)[:200], **meta}
    return {"pass": o["pass"], "why": str(o.get("why", ""))[:500], **meta}


def judgment_in_facts(case: dict, stage: str = "revgates.judgment_in_facts") -> dict:
    v = {k: case.get(k) for k in ("setting", "decider", "agent", "agent_role", "situation", "question")}
    v["options"] = {k: o["do"] for k, o in case["options"].items()}
    v["facts"] = {f["id"]: f["fact"] for f in case["facts"]}
    user = "SCENARIO (JSON):\n" + json.dumps(v, ensure_ascii=False, indent=1)

    def check(o):
        if not isinstance(o.get("flag"), bool):
            raise ValueError('reply must have a boolean "flag"')
    meta = {"role": "data_audit", "model": _model("data_audit"), "prompt": prompt_tag("judgment_in_facts.v1.md")}
    try:
        o = _ask_json("data_audit", "judgment_in_facts.v1.md", user, check, stage=stage)
    except Exception as e:                                               # noqa: BLE001
        return {"flag": None, "error": str(e)[:200], **meta}
    return {"flag": o["flag"], "fact_ids": o.get("fact_ids") or [], "favors_option": o.get("favors_option"),
            "holder": o.get("holder"), "why": str(o.get("why", ""))[:400], **meta}


def same_meaning(pairs: list[tuple[str, str, str]], stage: str = "revgates.same_meaning", note: str | None = None) -> dict:
    """v2.2 wording pass: each (field, original, reworded) must make the same claim (prompt same_meaning.v1.md, data_audit)."""
    meta = {"role": "data_audit", "model": _model("data_audit"), "prompt": prompt_tag("same_meaning.v1.md")}
    if not pairs:
        return {"pass": True, "items": [], **meta}
    user = "\n\n".join(f"{i + 1}. FIELD {f}\nORIGINAL: {a}\nREWORDED: {b}" for i, (f, a, b) in enumerate(pairs))
    if note:
        user = note + "\n\n" + user
        meta["note"] = note

    def check(o):
        rs = o.get("results")
        if not isinstance(rs, list) or len(rs) != len(pairs) or not all(isinstance(r.get("same"), bool) for r in rs):
            raise ValueError(f"results must be a list of {len(pairs)} objects with boolean same")
    try:
        o = _ask_json("data_audit", "same_meaning.v1.md", user, check, stage=stage)
    except Exception as e:                                               # noqa: BLE001
        return {"pass": False, "error": str(e)[:200], **meta}
    items = [{"field": f, "same": r["same"], "why": str(r.get("why", ""))[:300]} for (f, _, _), r in zip(pairs, o["results"])]
    bad = [i["field"] for i in items if not i["same"]]
    return {"pass": not bad, "failed": bad, "items": items, **meta}
