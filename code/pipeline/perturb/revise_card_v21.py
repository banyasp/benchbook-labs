"""revise_card_v21 (C′ v2.1; docs/proposals/revised-compositions-v1.md §6, Peter's decisions 2026-12-14 ~11 PM ET): the
judgment edit C → C′ as a RE-WEIGHING. v1 (revise_card.py) and v2 (revise_card_v2.py) are unchanged and stay the record.

What may change: K's weights (and the whys), W (reasoning), V (= the target), lesson, limits, and the WHOLE flip_conditions
block (would_change, would_not_change and watch_for are all written fresh under the new weighing). What never changes: F,
Q, options, and every existing consideration's facts, equity and favors (decision 4). At most ONE added consideration,
built only from existing facts, and only when re-weighting alone cannot meet the support band together with decision 8
(checked in code by `revgates.reweight_feasible`); logged in lineage (`added_consideration`).

Deterministic gates (code; a failure is writer feedback): verdict = target; F/Q/options/equities/favors unchanged; band
(R114, v2's bands); ≥ 1 decisive consideration strong and favoring ONLY the target (decision 8); every decisive favors
the target; exactly n_wc would_change items, none pointing at the target, ≥ 1 back to the original verdict; no timing
markers in would_change (decision 7); no marker words (R119, decision 6); length within ±15% of X1's reasoning + whys
(decision 6); no flip item why copied verbatim from X1; no count/margin talk; v1's text checks (names, narration).
LLM gates (each failure goes back to the writer, up to `critic_rounds` rounds; then the candidate with the fewest failed
gates is kept and FLAGGED, never dropped): R113 critic v2.1 (data_audit), flip-block critic (data_audit), condition
verifier (every would_change / would_not_change `if` false in X1's facts; transfer_checker), principle condition holds
in X1's facts if the principle is conditional (strict verifier), and gate 4, the reasonable-expert question (Terra;
asked only once the Luna gates pass, to save calls).
Conditional principles are allowed (decision 5) and TAGGED: lineage.detail.principle = {text, conditional, condition,
fact_ids, verifier}.
"""
from __future__ import annotations

import copy
import json
from concurrent.futures import ThreadPoolExecutor

from bench.schema import Case
from bench.schema.pipeline import Lineage, Scenario

from .common import (Ctx, OperatorError, REASON, RefusalError, _s, apply_structure, build_skeleton, registry_equities)
from .phi import shuffle_and_renumber
from .revise_card import assert_fq_unchanged, build_partial, check_text, delta_k
from .revise_card_v2 import COUNT_TALK, Infeasible, band_text, infeasible_check

PROMPT = "revise_card.v2.1"
W = {"strong": 2, "weak": 1, "bar": 2}


def _case_for_writer(X: Scenario) -> dict:
    c = X.case.model_dump(mode="json", by_alias=True, exclude_none=True)
    for k in ("library", "id", "status"):
        c.pop(k, None)
    return c


def llm_gates(x1d: dict, d: dict, principle: dict, run_terra: bool = True) -> dict:
    """The LLM gates on a C′ candidate (d = case dict in X1's option ids). Returns {name: gate record}."""
    from pipeline.ops import revgates as G
    jobs = {"r113": lambda: G.r113_critic_v21(x1d, d, principle=principle), "flip_block": lambda: G.flip_block_critic(d),
            "falsity_in_x1": lambda: G.falsity_gate(d, x1d)}
    if principle.get("conditional"):
        jobs["principle_condition"] = lambda: G.holds_strict(principle.get("condition") or "", x1d)
    with ThreadPoolExecutor(max_workers=len(jobs)) as ex:
        futs = {k: ex.submit(f) for k, f in jobs.items()}
        out = {k: f.result() for k, f in futs.items()}
    if run_terra and all(g.get("pass") for g in out.values()):
        out["reasonable_expert"] = G.reasonable_expert(d)
    return out


def gates_feedback(g: dict) -> str:
    from pipeline.ops import revgates as G
    parts = []
    if "r113" in g and not g["r113"].get("pass"):
        parts.append("Reviewer A:\n" + G.r113_feedback(g["r113"]))
    if "flip_block" in g and not g["flip_block"].get("pass"):
        parts.append("Reviewer B (flip conditions):\n" + G.flip_block_feedback(g["flip_block"]))
    f = g.get("falsity_in_x1")
    if f and not f.get("pass"):
        bad = [f"{i['id']} ({'holds' if i['holds'] else 'partly true'}: {i['why']})" for i in f.get("items") or [] if i["id"] in f.get("failed", [])]
        parts.append("These conditions are already true or partly true in the facts; replace them with changes plainly absent "
                     "from the facts: " + "; ".join(bad) + (f" {f.get('error')}" if f.get("error") else ""))
    pc = g.get("principle_condition")
    if pc and not pc.get("pass"):
        parts.append("The principle's condition is not established by the facts (" + str(pc.get("why")) + "). Either cite facts "
                     "that establish it, state the principle without that condition, or make the exception a would_change item.")
    re_ = g.get("reasonable_expert")
    if re_ and not re_.get("pass"):
        parts.append("An independent expert reviewer would not accept this weighing as defensible: " + str(re_.get("why") or re_.get("error")))
    return "\n".join(parts)


def revise_card_v21(X: Scenario, store, rng, *, target: str, band: str, tid: str, critic_rounds: int = 3, tries: int = 10,
                    role: str = "perturber"):
    from pipeline.ops import revgates as G
    C = X.case
    orig = C.verdict.choice
    if target == orig or target not in C.options:
        raise OperatorError(f"{X.id}: target {target} must be an option other than the case's choice {orig}")
    if band not in G.BANDS:
        raise OperatorError(f"band {band} not in {sorted(G.BANDS)}")
    x1d0 = C.model_dump(mode="json", by_alias=True, exclude_none=True)
    band_requested = band
    band = G.nearest_reachable_band(x1d0, target, orig, band)
    if band is None:
        raise Infeasible(f"{X.id}: no support band is reachable for target {target} under decision 4 (weights only, favors fixed, "
                         f"at most one added consideration favoring the target) with decision 8 (a strong decisive consideration "
                         f"favoring only the target) [band_unreachable]")
    lo, hi = G.BANDS[band]
    ctx = Ctx("revise_card_v21", X, store, rng)
    ctx.code_step("revise_card_v21.target", f"target {target} fixed by the caller (the v1 cell's key); band {band}"
                  + (f" (requested {band_requested}, unreachable under decision 4 + 8)" if band != band_requested else ""),
                  {"target": target, "band": band, "band_requested": band_requested})
    sk = build_skeleton(X, [], rng, remap_prose=False)
    shuffle_seed = rng.getrandbits(32)
    x1d = C.model_dump(mode="json", by_alias=True, exclude_none=True)
    n_wc = len(C.flip_conditions.would_change)
    thirds = [o for o in C.options if o not in (target, orig)]
    feas = G.reweight_feasible(x1d, target, orig, band)
    x1_words = G.judgment_words(x1d)
    known = json.dumps(C.dump(), ensure_ascii=False)
    s_t, s_o = G.support(x1d, target), G.support(x1d, orig)
    third_note = (f"The case has a third option ({', '.join(thirds)}): if you write two or more would_change items, make one point "
                  f"to {' or '.join(thirds)} where a change of facts would defensibly lead there under your weighing.\n") if thirds else ""
    user = (f"TARGET: {target} ({C.options[target].do}). The case's current verdict is {orig}.\n"
            f"SUPPORT BAND: {band_text(band)}. Under the current weights support({target}) = {s_t} and support({orig}) = {s_o} "
            f"(margin {s_t - s_o:+d}); your revision must give support({target}) − support({orig}) inside the band.\n"
            f"Adding a consideration: {'NOT allowed: re-weighting the existing considerations can meet the band and rule 2c' if feas['feasible'] else 'allowed (at most one, citing existing facts): re-weighting alone cannot meet the band with a strong consideration favoring only the target'}.\n"
            f"would_change: write EXACTLY {n_wc} item{'s' if n_wc != 1 else ''} (none with `then` {target}; at least one with `then` {orig}).\n"
            f"{third_note}"

            f"A new consideration gets the id C{len(C.considerations) + 1}.\n"
            f"EQUITIES (for a new consideration): {', '.join(sorted(registry_equities()))}\n\nCASE (JSON):\n"
            + json.dumps(_case_for_writer(X), indent=1, ensure_ascii=False)
            + "\n\n" + G.section10(X.id).strip())
    state = {"llm_fails": 0, "cands": [], "accepted": None, "infeasible": []}

    def build(out):
        if out.get("infeasible"):
            claim = str(out["infeasible"])
            chk = infeasible_check(x1d, target, claim)
            state["infeasible"].append({"claim": claim, "check": chk})
            if chk.get("blocked") or len(state["infeasible"]) > 1:
                raise Infeasible(f"{X.id}: writer reports the target {target} infeasible: {claim[:400]} || reviewer "
                                 f"{'agrees' if chk.get('blocked') else 'disagrees (second claim kept)'}: {str(chk.get('why'))[:300]}")
            raise ValueError("a reviewer finds the TARGET reachable on the stated facts, so write the revision: "
                             + str(chk.get("why")) + (" Suggested route: " + str(chk.get("route")) if chk.get("route") else ""))
        d = copy.deepcopy(sk.d)
        errs = []
        kept = G.apply_keep(out, x1d)
        cons = out.get("considerations") or {}
        if not isinstance(cons, dict):
            raise ValueError("considerations must be an object keyed by consideration id")
        ids = {c["id"] for c in d["considerations"]}
        for cid, u in cons.items():
            if cid not in ids or not isinstance(u, dict):
                raise ValueError(f"considerations.{cid}: not an existing consideration id with an object value")
            extra = set(u) - {"weight", "why"}
            if extra:
                errs.append(f"considerations.{cid}: only weight and why may change (facts, equity and favors are fixed); you sent {sorted(extra)}")
        for c in d["considerations"]:
            u = cons.get(c["id"]) or {}
            if "why" in u:
                c["why"] = _s(u["why"], f"considerations.{c['id']}.why")
            if "weight" in u:
                if u["weight"] not in W:
                    raise ValueError(f"considerations.{c['id']}.weight must be strong, weak or bar")
                if u["weight"] == "bar" and not c.get("rules_out"):
                    raise ValueError(f"considerations.{c['id']}: `bar` needs rules_out, which may not change; use strong or weak")
                if c["weight"] == "bar" and u["weight"] != "bar":
                    c.pop("rules_out", None)
                c["weight"] = u["weight"]
        nc = out.get("new_consideration")
        fresh, added = {}, None
        if nc:
            if feas["feasible"]:
                errs.append("do not add a consideration: re-weighting the existing considerations can meet the band with a strong "
                            "consideration favoring only the TARGET (send new_consideration null)")
            elif not isinstance(nc, dict) or not nc.get("facts") or not set(nc["facts"]) <= {f["id"] for f in d["facts"]}:
                errs.append("new_consideration must cite at least one existing fact id in `facts`")
            elif nc.get("weight") not in ("strong", "weak"):
                errs.append("new_consideration.weight must be strong or weak")
            elif not isinstance(nc.get("favors"), list) or target not in nc["favors"] or not set(nc["favors"]) <= set(d["options"]):
                errs.append(f"new_consideration.favors must be a list of option ids including the TARGET {target}")
            else:
                nc = {k: nc[k] for k in ("facts", "equity", "favors", "weight", "why") if k in nc}
                nc["why"] = _s(nc.get("why"), "new_consideration.why")
                fresh = {"new_considerations": [nc]}
        if errs:
            raise ValueError("; ".join(errs))
        new_ids = apply_structure(d, {"decisive": out.get("decisive"), **fresh}, target, [c["id"] for c in d["considerations"]])
        if new_ids:
            added = new_ids[0]
        fav = {c["id"]: c["favors"] for c in d["considerations"]}
        dec = d["verdict"]["decisive"]
        off = [x for x in dec if target not in fav[x]]
        if off:
            errs.append(f"every decisive consideration must favor the TARGET {target}; {off} do not")
        if not G.strong_decisive_only(d, target):
            errs.append(f"at least one decisive consideration must be strong and favor ONLY the TARGET {target}")
        for c in d["considerations"]:
            if c["weight"] == "bar" and target in (c.get("rules_out") or []):
                errs.append(f"{c['id']} is a bar that rules out the target {target}")
        m = G.support(d, target) - G.support(d, orig)
        if not lo <= m <= hi:
            errs.append(f"support margin out of band: support({target}) = {G.support(d, target)}, support({orig}) = "
                        f"{G.support(d, orig)}, margin {m:+d}; required {band_text(band)}. Change weights to land in the band and "
                        f"keep the reasoning consistent with the weights.")
        dk = delta_k(C, d)
        if not dk["changed"] and not dk["added"]:
            errs.append("nothing changed: re-weight at least one existing consideration")
        claimed = out.get("changed")
        if not isinstance(claimed, list) or set(claimed) != set(dk["changed"]):
            errs.append(f"`changed` must list exactly the existing considerations whose weight you changed; you claimed "
                        f"{claimed!r} but the actual changes are {dk['changed']}")
        for cid in dk["changed"]:
            if cid not in cons or "why" not in cons[cid]:
                errs.append(f"give a rewritten `why` for changed consideration {cid}")
        pr = out.get("principle")
        if not isinstance(pr, dict) or not isinstance(pr.get("text"), str) or not isinstance(pr.get("conditional"), bool):
            raise ValueError('principle must be {"text": "...", "conditional": true|false, "condition": "...", "fact_ids": [...]}')
        principle = {"text": _s(pr["text"], "principle.text"), "conditional": pr["conditional"],
                     "condition": str(pr.get("condition") or "").strip(), "fact_ids": [f for f in pr.get("fact_ids") or [] if isinstance(f, str)]}
        if principle["conditional"] and (not principle["condition"] or not principle["fact_ids"]):
            errs.append("a conditional principle needs its `condition` and the `fact_ids` that establish it")
        if principle["fact_ids"] and not set(principle["fact_ids"]) <= {f["id"] for f in d["facts"]}:
            errs.append(f"principle.fact_ids {principle['fact_ids']} must be existing fact ids")
        r, ro = d["reasoning"], out.get("reasoning") or {}
        for k in REASON:
            r[k] = _s(ro.get(k), f"reasoning.{k}")
        tw = ro.get("tempting_wrong") or {}
        if tw.get("option") not in d["options"] or tw.get("option") == target:
            raise ValueError("reasoning.tempting_wrong.option must be an option id other than the target")
        r["tempting_wrong"] = {"option": tw["option"], "pull": _s(tw.get("pull"), "tempting_wrong.pull"),
                               "why_wrong": _s(tw.get("why_wrong"), "tempting_wrong.why_wrong")}
        rj = ro.get("rejected") or {}
        if not isinstance(rj, dict) or target in rj or not set(rj) <= set(d["options"]) or not rj:
            raise ValueError("reasoning.rejected must map option ids other than the target to reasons")
        r["rejected"] = {k: _s(v, f"reasoning.rejected.{k}") for k, v in rj.items()}
        # flip block: written fresh
        wc = out.get("would_change")
        if not isinstance(wc, list) or not all(isinstance(w, dict) for w in wc):
            raise ValueError("would_change must be a list of {if, then, why} objects")
        if len(wc) != n_wc:
            errs.append(f"write exactly {n_wc} would_change items; you wrote {len(wc)}")
        for w in wc:
            if w.get("then") not in d["options"] or w.get("then") == target:
                errs.append(f"would_change `then` must be an option other than the TARGET {target} (got {w.get('then')!r})")
        if not any(w.get("then") == orig for w in wc):
            errs.append(f"at least one would_change item must have `then` {orig} (the case's original verdict)")
        wn = out.get("would_not_change") or []
        wf = out.get("watch_for") or []
        if not isinstance(wn, list) or not 1 <= len(wn) <= 2:
            errs.append("would_not_change: write 1 or 2 items")
        if not isinstance(wf, list) or len(wf) > 2:
            errs.append("watch_for: write 0 to 2 items")
        if errs:
            raise ValueError("; ".join(errs))
        d["flip_conditions"] = {
            "would_change": [{"id": f"flip{i}", "if": _s(w.get("if"), "would_change.if"), "then": w["then"],
                              "why": _s(w.get("why"), "would_change.why")} for i, w in enumerate(wc, 1)],
            "would_not_change": [{"id": f"noflip{i}", "if": _s(w.get("if"), "would_not_change.if"),
                                  "why": _s(w.get("why"), "would_not_change.why")} for i, w in enumerate(wn, 1)],
            "watch_for": []}
        for i, w in enumerate(wf, 1):
            fv = w.get("favors")
            if not isinstance(fv, list) or not fv or not set(fv) <= set(d["options"]):
                raise ValueError("watch_for.favors must be a non-empty list of option ids")
            d["flip_conditions"]["watch_for"].append({"id": f"watch{i}", "what": _s(w.get("what"), "watch_for.what"),
                                                      "favors": fv, "why": _s(w.get("why"), "watch_for.why")})
        d["lesson"] = _s(out.get("lesson"), "lesson")
        d["limits"] = _s(out.get("limits"), "limits")
        d["verdict"]["choice"] = target
        d["verdict"]["basis"] = "recommended"
        mp = shuffle_and_renumber(d, shuffle_seed)
        Case.model_validate({**d, "id": X.id})
        errs = G.timing_errors(d) + G.style_errors_v21(x1d, d)
        cp = G.copied_items(d, [x1d])
        if cp:
            errs.append(f"flip items {cp} copy a why from the input case; rewrite every why from your weighing")
        written = {f"c.{c['id']}": c["why"] for c in d["considerations"]}
        written.update({f"reasoning.{k}": v for k, v in r.items() if isinstance(v, str)})
        written.update({"tw.pull": r["tempting_wrong"]["pull"], "tw.why": r["tempting_wrong"]["why_wrong"],
                        "lesson": d["lesson"], "limits": d["limits"], "summary": _s(out.get("summary"), "summary"),
                        "principle": principle["text"]})
        written.update({f"rejected.{k}": v for k, v in r["rejected"].items()})
        for key in ("would_change", "would_not_change", "watch_for"):
            for w in d["flip_conditions"][key]:
                written[w["id"]] = (w.get("if") or w.get("what")) + " " + w["why"]
        if added:
            written["new.equity"] = str(next(c for c in d["considerations"] if c["id"] == added)["equity"]).replace("_", " ")
        check_text(written, known)
        from pipeline.ingest import technique_check as TC
        hits = [f.match for f in TC.check(" ".join(written.values())) if f.severity == "strip"]
        if hits:
            errs.append(f"the technique screen flags these phrases (decision-level text only): {hits[:5]}; rephrase them")
        leak = [k for k, v in written.items() if COUNT_TALK.search(v)]
        if leak:
            errs.append(f"{leak}: do not mention the support band, margins, weighted support or counts of considerations; argue "
                        f"from the principle and the facts")
        if errs:
            raise ValueError("; ".join(errs))
        assert_fq_unchanged(C, d)
        meta = dict(dk=dk, summary=written["summary"], principle=principle, margin=m, mapping=mp, added=added,
                    feasibility=feas, length_ratio=G.length_ratio(d, x1d), kept=kept)
        return d, meta

    def validate(out):
        d, meta = build(out)                      # deterministic gates: ValueError -> writer feedback
        g = llm_gates(x1d, {**d, "id": X.id}, meta["principle"])
        nfail = sum(1 for v in g.values() if not v.get("pass")) + (0 if "reasonable_expert" in g else 1)
        state["cands"].append((nfail, len(state["cands"]), d, meta, g))
        if nfail == 0:
            state["accepted"] = state["cands"][-1]
            return d
        state["llm_fails"] += 1
        if state["llm_fails"] > critic_rounds:
            state["accepted"] = min(state["cands"], key=lambda t: (t[0], -t[1]))
            return state["accepted"][2]
        raise ValueError("reviewers rejected this revision (fix every point, keep everything that passed):\n" + gates_feedback(g))

    try:
        ctx.ask(role, "revise", PROMPT, user, validate, tries=tries, step_id="revise_card_v21.revise")
    except (RefusalError, Infeasible):
        raise
    except OperatorError as e:
        if not state["cands"]:
            raise
        state["accepted"] = min(state["cands"], key=lambda t: (t[0], -t[1]))
        ctx.code_step("revise_card_v21.fallback", f"writer tries exhausted ({str(e)[:200]}); kept the gate-best candidate, flagged")
    nfail, idx, d, meta, g = state["accepted"]
    if "reasonable_expert" not in g:                       # the kept candidate never reached gate 4: ask it now (flag record)
        g = dict(g)
        g["reasonable_expert"] = G.reasonable_expert({**d, "id": X.id})
    dk = meta["dk"]
    authored = sorted({"case.considerations", "case.reasoning", "case.verdict", "case.flip_conditions", "case.lesson", "case.limits"})
    ctx.prov.fields.update({k: "revise_card_v21.revise" for k in authored})
    ctx.prov.authored = authored
    pr = dict(meta["principle"])
    pr["verifier"] = g.get("principle_condition")
    pr["critic_says_conditional"] = (g.get("r113") or {}).get("principle_conditional")
    pr["critic_condition_established"] = (g.get("r113") or {}).get("condition_established")
    detail = {"target": target, "target_move": C.options[target].move, "parent_choice": orig,
              "parent_move": C.options[orig].move, "band": band, "band_requested": band_requested, "margin": meta["margin"],
              "delta_k": {"changed": [C.global_id(i) for i in dk["changed"]], "added": [f"{tid}/{i}" for i in dk["added"]],
                          "details": {C.global_id(k): v for k, v in dk["details"].items()}},
              "added_consideration": ({"id": f"{tid}/{meta['added']}", "reweight_feasibility": meta["feasibility"]}
                                      if meta["added"] else None),
              "principle": pr, "principle_conditional": bool(pr["conditional"]), "summary": meta["summary"],
              "length_ratio_vs_x1": meta["length_ratio"], "prompt": PROMPT, "kept_fields": meta["kept"],
              "style_recipe": "revised-style-diversity-v1 §1 (STYLE_SECTION_V21, STOCK_V21, style_gate 0.85-1.12)",
              "gate_rounds": {"llm_rounds_failed": state["llm_fails"], "candidates": len(state["cands"]), "kept_candidate": idx,
                              "failed_gates": [k for k, v in g.items() if not v.get("pass")]},
              "infeasible_claims_overruled": state["infeasible"],
              "judgments": "stipulated, not an oracle's (R54); C′ v2.1 (revised compositions v1)"}
    d = copy.deepcopy(d)
    d["id"] = tid
    d["title"] = f"{C.title} [revise-v2.1]"
    d["status"] = "needs_review"
    d["library"] = {"domain": X.domain, "family": X.family, "derived_from": X.id, "operator": "revise_card_v21"}
    ctx.prov.fields.update({"case.facts": "revise_card_v21.facts", "case.verdict": "perturb.construct", "case.options": "perturb.construct"})
    T = Scenario(id=tid, family=X.family, split=X.split, domain=X.domain, status="derived", case=Case.model_validate(d),
                 verdict_tier="by-construction", basis=f"revised by revise_card_v21 from {X.id}; target {target} stipulated, not source-endorsed",
                 source=X.source, fact_spans={k: v for k, v in sk.spans.items() if v},
                 tags=sorted(set(X.tags) | {"revise_card_v21", "derived", "revised-authored", "revised-v21", "flip-conditions-authored"}),
                 lineage=Lineage(parent=X.id, operator="revise_card_v21", detail=detail), provenance=ctx.prov)
    T.provenance.authored = authored
    partial = build_partial(X, T, target, dk, meta["summary"], ctx)
    partial["distance_features"]["operator"] = "revise_card_v21"
    return T, partial, {"gates": g, "nfail": nfail, "llm_fails": state["llm_fails"], "candidates": len(state["cands"]),
                        "calls": ctx.calls, "margin": meta["margin"], "principle": pr, "added": meta["added"]}
