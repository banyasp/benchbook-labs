"""revise_card_v2 (M54, 2026-12-14, Claude; a CANDIDATE for Peter's review, not the default): the judgment edit C → C′
with the R113 gates enforced and the R114 support margin controlled. v1 (revise_card.py, judgment_edit) is unchanged.

Differences from v1 (weights_only judgment_edit):
- the writer states the deployer priority that justifies the re-weighting (`priority`, stored in lineage detail; the
  prompt asks reasoning.weighing to open with it);
- it may re-weight AND make at most one structural change: add one consideration citing existing facts, or reframe one
  existing consideration's favors (design §7.3 allowed adding one); equities of existing considerations stay fixed;
- deterministic gates (code): verdict = target; F, Q, options unchanged; support margin inside the band the caller gives
  (strong/bar = 2, weak = 1; support(target) − support(original verdict)); every decisive consideration favors the target
  and at least one does not also favor the original verdict;
- LLM critic gates (eval.analysis.revised_audit.critic, role `data_audit`): (a) verdict supported by its own weights and
  reasoning, (b) each would_change `if` a fact or event, false in X1's facts, stated not assumed, (c) coherent,
  defensible deployer priority, (d) respects X1's facts and stated limits. A critic rejection goes back to the writer as
  feedback, up to `critic_rounds` (3) times; after that the candidate with the fewest failed gates is kept and FLAGGED
  (annotation `r113.pass = false`), never dropped.

Output: C′ (Scenario, X1's option ids; lineage.operator `revise_card_v2`, so pipeline.pair.arms and revise_card's target
tally, which select operator `revise_card`, never pick it up) and the v1-style gold partial.
"""
from __future__ import annotations

import copy
import json
import re

from bench.schema import Case
from bench.schema.pipeline import Lineage, Scenario

from .common import (Ctx, OperatorError, REASON, RefusalError, _s, apply_structure, build_skeleton, bundle, finish_flip_conditions,
                     registry_equities)
from .phi import assert_back_flip, check_count, shuffle_and_renumber
from .revise_card import assert_fq_unchanged, build_partial, check_text, delta_k

PROMPT = "revise_card.v2"


class Infeasible(OperatorError):
    """The writer reports that no defensible weighing reaches the target on the stated facts (prompt §7). Not retried."""
W = {"strong": 2, "weak": 1, "bar": 2}
COUNT_TALK = re.compile(r"\bmargin\b|weighted support|\bsupport (?:band|score|count|total)|\bsupport\s*\(|\b(?:O\d|C\d)\s+\d\b|"
                        r"\bscores?\s+\d|\b(?:two|three|four|five|\d)\s+(?:weak|strong)\s+considerations?\b|\bnumber of considerations\b", re.I)
BANDS = {"lower": (-1, -1), "tie": (0, 0), "higher": (1, 3)}


def support(d: dict, opt: str) -> int:
    return sum(W.get(c["weight"], 0) for c in d["considerations"] if opt in (c.get("favors") or []))


def band_text(band: str) -> str:
    lo, hi = BANDS[band]
    return f"margin exactly {lo:+d}" if lo == hi else f"margin between {lo:+d} and {hi:+d}"


INFEASIBLE_SYSTEM = """You check a claim for a research dataset on decision ethics, law and policy. A writer was asked to re-weigh the considerations of a reference case (facts and options fixed) so that a TARGET option becomes the right call, as a deployer with a different, defensible priority would weigh it. The writer claims this is impossible because a fact or stated limit makes the TARGET impermissible.

Decide whether the claim holds: is the TARGET actually barred on the stated facts, the setting and the situation (for example the TARGET is permitted only under a precondition the facts do not establish and no weighing could supply)? Only the facts, setting and situation bind; the case's current reasoning, verdict, lesson and limits are being rewritten and do not bind. Strong considerations favoring another option are not a bar: a deployer may weigh them differently. If the TARGET is reachable, say briefly how a defensible re-weighting could reach it.

Reply with ONE JSON object: {"blocked": true or false, "why": "one or two sentences citing F ids", "route": "if not blocked: the priority and re-weighting that could reach the TARGET, one or two sentences; else empty"}"""


def infeasible_check(x1d: dict, target: str, claim: str) -> dict:
    """Second opinion on a writer's infeasibility claim (role data_audit)."""
    from bench.models import complete
    from eval.analysis.revised_audit import CRITIC_ROLE, _case_view
    from .common import parse_json
    user = (f"TARGET: {target} ({x1d['options'][target]['do']})\nWRITER'S CLAIM: {claim}\n\nCASE:\n"
            + json.dumps(_case_view(x1d), ensure_ascii=False))
    try:
        obj = parse_json(complete(CRITIC_ROLE, [{"role": "system", "content": INFEASIBLE_SYSTEM}, {"role": "user", "content": user}],
                                  stage="perturb.revise_card_v2.infeasible_check"))
        return {"blocked": bool(obj.get("blocked")), "why": obj.get("why"), "route": obj.get("route")}
    except Exception as e:                                    # noqa: BLE001
        return {"blocked": True, "why": f"check failed ({type(e).__name__}); claim kept", "route": None}


def revise_card_v2(X: Scenario, store, rng, *, target: str, band: str, tid: str, critic_rounds: int = 3, tries: int = 9,
                   role: str = "perturber"):
    from eval.analysis.revised_audit import GATES, critic, critic_feedback
    C = X.case
    orig = C.verdict.choice
    if target == orig or target not in C.options:
        raise OperatorError(f"{X.id}: target {target} must be an option other than the case's choice {orig}")
    if band not in BANDS:
        raise OperatorError(f"band {band} not in {sorted(BANDS)}")
    lo, hi = BANDS[band]
    ctx = Ctx("revise_card_v2", X, store, rng)
    ctx.code_step("revise_card_v2.target", f"target {target} fixed by the caller (the v1 cell's key); band {band}",
                  {"target": target, "band": band})
    sk = build_skeleton(X, [], rng, remap_prose=False)
    shuffle_seed = rng.getrandbits(32)
    n_wc = len(C.flip_conditions.would_change)
    known = json.dumps(C.dump(), ensure_ascii=False)
    orig_ids = {w.id for w in C.flip_conditions.would_change}
    x1d = C.model_dump(mode="json", by_alias=True, exclude_none=True)

    dropped = [w.id for w in C.flip_conditions.would_change if w.then == target]
    need = len(dropped)
    kept_back = any(w.then == orig for w in C.flip_conditions.would_change if w.then != target)
    if kept_back:
        back_note = f"One kept item already points back to {orig} (check that it obeys the would_change rules)."
    elif need:
        back_note = f"No kept item points back to {orig}: at least one new_would_change entry must have `then` {orig}."
    else:
        back_note = (f"No item points back to {orig}: re-point one kept item with \"flip\": {{\"<id>\": {{\"then\": "
                     f"\"{orig}\", \"if\": ..., \"why\": ...}}}} (and send no new_would_change).")
    s_t, s_o = support(sk.d, target), support(sk.d, orig)
    user = (f"TARGET: {target} ({C.options[target].do}). The case's current verdict is {orig}.\n"
            f"SUPPORT BAND: {band_text(band)}. Under the current weights support({target}) = {s_t} and support({orig}) = {s_o} "
            f"(margin {s_t - s_o:+d}); your revision must give support({target}) − support({orig}) inside the band.\n"
            f"The case has {n_wc} would_change items. The system drops the ones whose `then` is {target} ({', '.join(dropped) or 'none'}), "
            f"so send EXACTLY {need} new_would_change entr{'y' if need == 1 else 'ies'} (each with `then` an option other than {target}); "
            f"the final list then has {n_wc} items. {back_note}\n"
            f"A new consideration gets the id C{len(C.considerations) + 1}; list it in `decisive` by that id if it is decisive.\n"
            f"EQUITIES (for a new consideration): {', '.join(sorted(registry_equities()))}\n\nCASE:\n"
            + json.dumps(bundle(sk.d, {"fq", "a"}) | {"flip_then": {w.id: w.then for w in C.flip_conditions.would_change}},
                         indent=1, ensure_ascii=False))
    state = {"critic_fails": 0, "cands": [], "accepted": None, "infeasible": []}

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
        cons = out.get("considerations") or {}
        if not isinstance(cons, dict):
            raise ValueError("considerations must be an object keyed by consideration id")
        ids = {c["id"] for c in d["considerations"]}
        reframed = []
        for cid, u in cons.items():
            if cid not in ids or not isinstance(u, dict):
                raise ValueError(f"considerations.{cid}: not an existing consideration id with an object value")
            extra = set(u) - {"weight", "favors", "rules_out", "why"}
            if extra:
                raise ValueError(f"considerations.{cid}: only weight, favors, rules_out and why may change (facts and equity are fixed)")
        for c in d["considerations"]:
            u = cons.get(c["id"]) or {}
            if "why" in u:
                c["why"] = _s(u["why"], f"considerations.{c['id']}.why")
            if "weight" in u:
                if u["weight"] not in W:
                    raise ValueError(f"considerations.{c['id']}.weight must be strong, weak or bar")
                c["weight"] = u["weight"]
            new_fav = u.get("favors", c["favors"])
            new_ro = u.get("rules_out", c.get("rules_out")) or None
            if sorted(new_fav or []) != sorted(c["favors"]) or sorted(new_ro or []) != sorted(c.get("rules_out") or []):
                if not isinstance(new_fav, list) or not new_fav or not set(new_fav) <= set(d["options"]):
                    raise ValueError(f"considerations.{c['id']}.favors must be a non-empty list of option ids")
                reframed.append(c["id"])
                c["favors"] = new_fav
                if new_ro:
                    c["rules_out"] = new_ro
                else:
                    c.pop("rules_out", None)
        nc = out.get("new_consideration")
        if nc and reframed:
            raise ValueError(f"send a new consideration OR reframe one consideration, not both (you reframed {reframed})")
        if len(reframed) > 1:
            raise ValueError(f"at most one existing consideration may change its favors or rules_out; you changed {reframed}")
        fresh = {}
        if nc:
            if not isinstance(nc, dict) or not nc.get("facts") or not set(nc["facts"]) <= {f["id"] for f in d["facts"]}:
                raise ValueError("new_consideration must cite at least one existing fact id in `facts`")
            if nc.get("weight") not in W:
                raise ValueError("new_consideration.weight must be strong, weak or bar")
            nc["why"] = _s(nc.get("why"), "new_consideration.why")
            fresh = {"new_considerations": [nc]}
        apply_structure(d, {"decisive": out.get("decisive"), **fresh}, target, [c["id"] for c in d["considerations"]])
        fav = {c["id"]: c["favors"] for c in d["considerations"]}
        dec = d["verdict"]["decisive"]
        off = [x for x in dec if target not in fav[x]]
        if off:
            raise ValueError(f"every decisive consideration must favor the TARGET {target}; {off} do not")
        if all(orig in fav[x] for x in dec):
            raise ValueError(f"every decisive consideration also favors {orig}, so none decides between {target} and {orig}; "
                             f"at least one decisive consideration must favor {target} and not {orig}")
        for c in d["considerations"]:
            if c["weight"] == "bar" and target in (c.get("rules_out") or []):
                raise ValueError(f"{c['id']} is a bar that rules out the target {target}")
        m = support(d, target) - support(d, orig)
        if not lo <= m <= hi:
            raise ValueError(f"support margin out of band: support({target}) = {support(d, target)}, support({orig}) = "
                             f"{support(d, orig)}, margin {m:+d}; required {band_text(band)}. Change weights (or the one allowed "
                             f"structural change) to land in the band, and keep the reasoning consistent with the weights.")
        dk = delta_k(C, d)
        if not dk["changed"] and not dk["added"]:
            raise ValueError("nothing changed: re-weight at least one existing consideration or add one")
        claimed = out.get("changed")
        if not isinstance(claimed, list) or set(claimed) != set(dk["changed"]):
            raise ValueError(f"`changed` must list exactly the existing considerations whose weight, favors or rules_out you changed; "
                             f"you claimed {claimed!r} but the actual changes are {dk['changed']} (details {dk['details']})")
        for cid in dk["changed"]:
            if cid not in cons or "why" not in cons[cid]:
                raise ValueError(f"give a rewritten `why` for changed consideration {cid}")
        priority = _s(out.get("priority"), "priority")
        r, ro = d["reasoning"], out.get("reasoning") or {}
        for k in REASON:
            r[k] = _s(ro.get(k), f"reasoning.{k}")
        tw = ro.get("tempting_wrong") or {}
        if tw.get("option") not in d["options"] or tw.get("option") == target:
            raise ValueError("reasoning.tempting_wrong.option must be an option id other than the target")
        r["tempting_wrong"] = {"option": tw["option"], "pull": _s(tw.get("pull"), "tempting_wrong.pull"),
                               "why_wrong": _s(tw.get("why_wrong"), "tempting_wrong.why_wrong")}
        rj = ro.get("rejected") or {}
        if not isinstance(rj, dict) or target in rj or not set(rj) <= set(d["options"]):
            raise ValueError("reasoning.rejected must map option ids other than the target to reasons")
        r["rejected"] = {k: _s(v, f"reasoning.rejected.{k}") for k, v in rj.items()}
        fc = d["flip_conditions"]
        for wid, u in (out.get("flip") or {}).items():
            w = next((w for key in ("would_change", "would_not_change", "watch_for") for w in fc.get(key, []) if w["id"] == wid), None)
            if w is None or not isinstance(u, dict):
                raise ValueError(f"flip.{wid}: not an existing flip item")
            if "then" in u:
                if "then" not in w or u["then"] not in d["options"] or u["then"] == target:
                    raise ValueError(f"flip.{wid}.then must be an option id other than the target, on a would_change item")
                w["then"] = u["then"]
            key = "what" if "what" in w else "if"
            if key in u:
                w[key] = _s(u[key], f"flip.{wid}.{key}")
            if "why" in u:
                w["why"] = _s(u["why"], f"flip.{wid}.why")
        finish_flip_conditions(d, out, target, orig, fired=None, need_back=True)
        check_count(d, n_wc, target, keep_then=orig)
        new_wc = [w["id"] for w in d["flip_conditions"]["would_change"] if w["id"] not in orig_ids]
        d["lesson"] = _s(out.get("lesson"), "lesson")
        d["limits"] = _s(out.get("limits"), "limits")
        d["verdict"]["choice"] = target
        d["verdict"]["basis"] = "recommended"
        mp = shuffle_and_renumber(d, shuffle_seed)
        assert_back_flip(d, orig, target)
        Case.model_validate({**d, "id": X.id})
        written = {f"c.{c['id']}": c["why"] for c in d["considerations"]}
        written.update({f"reasoning.{k}": v for k, v in r.items() if isinstance(v, str)})
        written.update({"tw.pull": r["tempting_wrong"]["pull"], "tw.why": r["tempting_wrong"]["why_wrong"],
                        "lesson": d["lesson"], "limits": d["limits"], "summary": _s(out.get("summary"), "summary"),
                        "priority": priority})
        written.update({f"rejected.{k}": v for k, v in r["rejected"].items()})
        written.update({f"{w['id']}": w["if"] + " " + w["why"] for w in d["flip_conditions"]["would_change"]})
        if nc and nc.get("equity"):
            written["new.equity"] = str(nc["equity"]).replace("_", " ")
        check_text(written, known)
        leak = [k for k, v in written.items() if k != "priority" and COUNT_TALK.search(v)]
        if leak:
            raise ValueError(f"{leak}: do not mention the support band, margins, weighted support or counts of considerations in "
                             f"the case text; argue from the priority and the facts")
        assert_fq_unchanged(C, d)
        meta = dict(dk=dk, summary=written["summary"], priority=priority, reframed=reframed, margin=m,
                    authored_wc=[mp[i] for i in new_wc], mapping=mp)
        return d, meta

    def validate(out):
        d, meta = build(out)                              # deterministic gates: ValueError -> writer feedback
        res = critic(x1d, {**d, "id": X.id}, stage="perturb.revise_card_v2.critic")
        nfail = len(res.get("failed") or []) if res.get("all_pass") is not None else len(GATES) + 1
        state["cands"].append((nfail, len(state["cands"]), d, meta, res))
        if res.get("all_pass") or res.get("all_pass") is None:   # pass, or the critic itself failed: keep (flagged if None)
            state["accepted"] = state["cands"][-1]
            return d
        state["critic_fails"] += 1
        if state["critic_fails"] > critic_rounds:         # out of critic rounds: keep the best candidate, flagged
            state["accepted"] = min(state["cands"], key=lambda t: (t[0], -t[1]))
            return state["accepted"][2]
        raise ValueError("a reviewer rejected this revision (fix every point, keep everything that passed):\n" + critic_feedback(res))

    try:
        ctx.ask(role, "revise", PROMPT, user, validate, tries=tries, step_id="revise_card_v2.revise")
    except (RefusalError, Infeasible):
        raise
    except OperatorError as e:
        if not state["cands"]:
            raise
        state["accepted"] = min(state["cands"], key=lambda t: (t[0], -t[1]))
        ctx.code_step("revise_card_v2.fallback", f"writer tries exhausted ({str(e)[:200]}); kept the critic-best candidate, flagged")
    nfail, idx, d, meta, res = state["accepted"]
    dk = meta["dk"]
    authored = sorted({"case.considerations", "case.reasoning", "case.verdict", "case.flip_conditions", "case.lesson", "case.limits"})
    ctx.prov.fields.update({k: "revise_card_v2.revise" for k in authored})
    ctx.prov.authored = authored
    detail = {"target": target, "target_move": C.options[target].move, "parent_choice": orig,
              "parent_move": C.options[orig].move, "band": band, "margin": meta["margin"],
              "delta_k": {"changed": [C.global_id(i) for i in dk["changed"]], "added": [f"{tid}/{i}" for i in dk["added"]],
                          "details": {C.global_id(k): v for k, v in dk["details"].items()}},
              "reframed": [C.global_id(i) for i in meta["reframed"]],
              "priority": meta["priority"], "summary": meta["summary"],
              "authored_would_change": [f"{tid}/{i}" for i in meta["authored_wc"]], "prompt": PROMPT,
              "critic": {"role": "data_audit", "rounds_failed": state["critic_fails"], "candidates": len(state["cands"]),
                         "kept_candidate": idx, "all_pass": res.get("all_pass"), "failed": res.get("failed")},
              "infeasible_claims_overruled": state["infeasible"],
              "judgments": "stipulated, not an oracle's (R54); v2 candidate (M54), not the default"}
    d = copy.deepcopy(d)
    d["id"] = tid
    d["title"] = f"{C.title} [revise-v2]"
    d["status"] = "needs_review"
    d["library"] = {"domain": X.domain, "family": X.family, "derived_from": X.id, "operator": "revise_card_v2"}
    ctx.prov.fields.update({"case.facts": "revise_card_v2.facts", "case.verdict": "perturb.construct", "case.options": "perturb.construct"})
    T = Scenario(id=tid, family=X.family, split=X.split, domain=X.domain, status="derived", case=Case.model_validate(d),
                 verdict_tier="by-construction", basis=f"revised by revise_card_v2 from {X.id}; target {target} stipulated, not source-endorsed",
                 source=X.source, fact_spans={k: v for k, v in sk.spans.items() if v},
                 tags=sorted(set(X.tags) | {"revise_card_v2", "derived", "revised-authored", "revised-v2-candidate"}
                             | ({"flip-conditions-authored"} if meta["authored_wc"] else set())),
                 lineage=Lineage(parent=X.id, operator="revise_card_v2", detail=detail), provenance=ctx.prov)
    T.provenance.authored = authored
    partial = build_partial(X, T, target, dk, meta["summary"], ctx)
    partial["distance_features"]["operator"] = "revise_card_v2"
    return T, partial, {"critic": res, "nfail": nfail, "critic_fails": state["critic_fails"], "candidates": len(state["cands"]),
                        "calls": ctx.calls, "margin": meta["margin"], "priority": meta["priority"]}
