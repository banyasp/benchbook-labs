"""Revised compositions (docs/proposals/revised-compositions-v1.md; Peter's decisions 2026-12-14 ~11 PM ET).

Order: revise first (C′ = R(X1), `judgment_edit` mode v21 → pipeline.perturb.revise_card_v21), then compose:
    port          judgment_edit mode `port`: put C′'s judgment (weights, principle, verdict, flip block) onto an existing
                  surface case S (the neighbor / transfer / xd_neighbor arm's served case). F, Q, options, situation and
                  K's facts/equity/favors are S's; weights and verdict are C′'s through the chain's option map (code); the
                  writer restates W, the whys and every flip item for S's situation (prompt port.v1.md).
    flip_rev      structural_edit mode `flip`, rules v21: realize one of the parent's OWN would_change items (parent = C′
                  or a ported transfer). The served case keeps the parent's principle and its weights on every
                  consideration the new fact does not touch; exactly one would_change item, the back-flip, stating the
                  parent's actual fact state, gated to hold in the parent's facts (= X1's for C′); would_not_change and
                  watch_for rewritten (prompt flip_rev.v1.md).
    noflip_rev    structural_edit mode `target_f`, rules v21: realize one of the parent's would_not_change items (the
                  existing noflip.v1.md prompt: K exact, verdict held, the realized item removed).
Every composed served case passes: code checks (revgates), the condition verifier, the flip-block critic, and gate 4
(the reasonable-expert question, Terra). LLM-gate failures go back to the writer (up to `rounds` rounds); a case that
still fails is kept (held/rejected bucket, never deleted) and its cell is flagged out of the composed set.

The live trace of every composed cell is X1 and its key is C′'s verdict on X1's options (for flips: the key is still
C′'s verdict, which the back-flip restores; the served verdict is the realized item's `then`).
"""
from __future__ import annotations

import copy
import json
import re
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from bench.schema.case import Case
from bench.schema.pipeline import Lineage, Scenario

from . import checks as CK
from . import revgates as G
from .record import OpResult, llm_writer, new_id

PROMPTS = Path(__file__).resolve().parent / "prompts"
PORT_PROMPT = PROMPTS / "port.v1.md"
FLIP_PROMPT = PROMPTS / "flip_rev.v1.md"
NOFLIP_PROMPT = PROMPTS / "noflip.v1.md"


# ------------------------------------------------------------------ option maps through lineage
def _local(gid: str) -> tuple[str, str]:
    sid, _, loc = gid.rpartition("/")
    return sid, loc


def option_map_chain(x1: Scenario, S: Scenario) -> dict[str, str]:
    """X1 option id -> S option id, composed over S's lineage steps (each step's delta.options_map, in either direction)."""
    m = {o: o for o in x1.case.options}
    if S.id == x1.id:
        return m
    steps = S.lineage.steps or []
    # 2026-12-16 (M73): an X1 repaired by state_fact_add (X1@vN, parent X1@v1, option ids unchanged) stands for its parent
    starts = {x1.id} | ({x1.lineage.parent} if x1.lineage.operator == "state_fact_add" and x1.lineage.parent else set())
    if not steps or steps[0].get("parent") not in starts:
        raise ValueError(f"{S.id}: lineage does not start at {x1.id}")
    for st in steps:
        om = (st.get("delta") or {}).get("options_map") or {}
        if not om:
            continue
        par = st["parent"]
        p2c = {}
        for k, v in om.items():
            (ks, kl), (vs, vl) = _local(k), _local(v)
            if ks == par:
                p2c[kl] = vl
            elif vs == par:
                p2c[vl] = kl
            else:
                raise ValueError(f"step {st.get('op')} of {S.id}: options_map ids match neither side of parent {par}")
        m = {a: p2c[b] for a, b in m.items()}
    if set(m.values()) != set(S.case.options):
        raise ValueError(f"{S.id}: composed option map {m} does not cover its options {sorted(S.case.options)}")
    return m


def option_map_text(a: Scenario, b: Scenario) -> dict[str, str]:
    """a option id -> b option id by identical text (C′ keeps X1's option texts)."""
    t = lambda s: " ".join(s.split()).lower()
    by = {t(o.do): k for k, o in b.case.options.items()}
    m = {k: by.get(t(o.do)) for k, o in a.case.options.items()}
    if None in m.values():
        raise ValueError(f"options of {a.id} and {b.id} differ in text")
    return m


def rename_options(obj, mp: dict[str, str]):
    """Rename option ids O<n> in a JSON-able object through mp (two-phase, so swaps are safe)."""
    s = json.dumps(obj, ensure_ascii=False)
    s = re.sub(r"\bO(\d+)\b", lambda m: "\x00" + mp.get(m.group(0), m.group(0))[1:] + "\x00", s)
    s = re.sub(r"\x00(\d+)\x00", r"O\1", s)
    return json.loads(s)


def principle_of(S: Scenario) -> dict | None:
    d = S.lineage.detail or {}
    return d.get("principle")


# ------------------------------------------------------------------ the writer loop
def write_loop(role: str, prompt_path: Path, user: str, build, gates, *, tries: int = 9, rounds: int = 3, stage: str = "revcomp"):
    """build(obj) -> (case_dict, meta) or raises ValueError (code feedback). gates(case_dict, meta) -> {name: record}.
    Returns (best, log) where best = {"case", "meta", "gates", "nfail", "round"} or None."""
    from pipeline.perturb.common import complete, is_refusal, parse_json
    msgs = [{"role": "system", "content": prompt_path.read_text()}, {"role": "user", "content": user}]
    log, cands, llm_fails = [], [], 0
    for i in range(tries):
        raw = complete(role, msgs, stage=stage)
        if is_refusal(raw):
            log.append({"try": i, "refusal": (raw or "")[:200]})
            return None, log
        try:
            obj = _parse(raw, parse_json)
            case, meta = build(obj)
        except (ValueError, KeyError, TypeError, AttributeError) as e:
            log.append({"try": i, "errors": [str(e)[:600]]})
            msgs += [{"role": "assistant", "content": (raw or "")[:14000]},
                     {"role": "user", "content": f"Rejected: {e}\nFix this and resend the complete JSON object only."}]
            continue
        g = gates(case, meta)
        nfail = sum(1 for v in g.values() if not v.get("pass"))
        cands.append({"case": case, "meta": meta, "gates": g, "nfail": nfail, "round": i})
        log.append({"try": i, "gates_failed": [k for k, v in g.items() if not v.get("pass")]})
        if nfail == 0:
            return cands[-1], log
        llm_fails += 1
        if llm_fails > rounds:
            break
        msgs += [{"role": "assistant", "content": (raw or "")[:14000]},
                 {"role": "user", "content": "Reviewers rejected this draft (fix every point, keep what passed):\n" + feedback(g)
                  + "\nResend the complete JSON object only."}]
    if not cands:
        return None, log
    return min(cands, key=lambda c: (c["nfail"], -c["round"])), log


def _parse(raw: str, parse_json):
    try:
        return parse_json(raw)
    except ValueError:
        i = (raw or "").find("{")
        if i < 0:
            raise
        obj, _ = json.JSONDecoder().raw_decode(raw[i:])      # a valid object followed by extra text
        return obj


def feedback(g: dict) -> str:
    parts = []
    for k, v in g.items():
        if v.get("pass") or v.get("skipped"):
            continue
        if k == "flip_block":
            parts.append("Flip conditions / support: " + G.flip_block_feedback(v))
        elif k == "falsity":
            bad = [f"{i['id']} ({'holds' if i['holds'] else 'partly true'}: {i['why']})" for i in v.get("items") or [] if i["id"] in v.get("failed", [])]
            parts.append("These conditions are already true or partly true in the case's facts; replace them with changes plainly "
                         "absent from the facts: " + "; ".join(bad) + (f" {v.get('error')}" if v.get("error") else ""))
        elif k == "reasonable_expert":
            parts.append("An independent expert reviewer would not accept this weighing as defensible: " + str(v.get("why") or v.get("error")))
        elif k == "realized":
            parts.append("The condition you were asked to make true does not hold in your edited facts: " + str(v.get("why") or v.get("error")))
        elif k == "back_flip_in_parent":
            parts.append("The back-flip's `if` does not hold in the PARENT FACTS (it must state the fact state the parent actually "
                         "has): " + str(v.get("why") or v.get("error")))
        elif k == "same_meaning":
            bad = [f"{i['field']}: {i['why']}" for i in v.get("items") or [] if not i["same"]]
            parts.append("These rewordings changed what the text claims; keep the claim and change only the wording: " + "; ".join(bad))
        elif k == "principle_condition":
            parts.append("The principle's condition is not established by this case's facts: " + str(v.get("why") or v.get("error")))
        elif k == "leak":
            parts.append("The edited facts give away the answer: " + json.dumps(v.get("items"))[:400])
        else:
            parts.append(f"{k}: " + json.dumps({a: b for a, b in v.items() if a != "raw"})[:400])
    return "\n".join(parts)


def technique_errors(d: dict) -> list[str]:
    from pipeline.ingest import technique_check as TC
    hits = [f.match for f in TC.check(" ".join(G.authored_text(d).values()) + " " + " ".join(f["fact"] for f in d["facts"]))
            if f.severity == "strip"]
    return [f"the technique screen flags these phrases (decision-level text only): {hits[:5]}; rephrase them"] if hits else []


def _par(jobs: dict) -> dict:
    with ThreadPoolExecutor(max_workers=max(1, len(jobs))) as ex:
        futs = {k: ex.submit(f) for k, f in jobs.items()}
        return {k: f.result() for k, f in futs.items()}


def _terra_last(g: dict, case: dict) -> dict:
    if all(v.get("pass") for v in g.values()):
        g["reasonable_expert"] = G.reasonable_expert(case)
    else:
        g["reasonable_expert"] = {"pass": False, "skipped": "asked only once the other gates pass"}
    return g


def _final_terra(best: dict):
    """The kept candidate of a failed loop never reached gate 4: ask it now so the flag record is complete."""
    if best and best["gates"].get("reasonable_expert", {}).get("skipped"):
        best["gates"]["reasonable_expert"] = G.reasonable_expert(best["case"])


def _scenario_from(base: Scenario, sid: str, case: dict, *, basis: str, tags: set[str], detail: dict, operator: str) -> Scenario:
    c = copy.deepcopy(case)
    c["id"] = sid
    c["status"] = "needs_review"
    lib = copy.deepcopy(base.case.library) if isinstance(base.case.library, dict) else {}
    lib.update({"derived_from": base.id, "operator": operator})
    c["library"] = lib
    return Scenario(id=sid, family=base.family, split=base.split, domain=base.domain, status="derived",
                    case=Case.model_validate(c), verdict_tier="by-construction", basis=basis, source=base.source,
                    fact_spans=dict(base.fact_spans), tags=sorted(set(base.tags) | tags),
                    lineage=Lineage(parent=base.id, operator=operator, detail=detail), provenance=copy.deepcopy(base.provenance))


# ------------------------------------------------------------------ port
def port_judgment(S: Scenario, store, *, cprime: Scenario, x1: Scenario, role: str = "transfer_writer", tries: int = 9,
                  rounds: int = 3) -> OpResult:
    """C′'s judgment onto surface case S (the served case of a neighbor / transfer / xd_neighbor cell)."""
    args = {"mode": "port", "judgment_from": cprime.id, "x1": x1.id, "rounds": rounds}
    s, cp, x1d = CK.case_dict(S), CK.case_dict(cprime), CK.case_dict(x1)
    try:
        om_x1_s = option_map_chain(x1, S)
        om_x1_cp = option_map_text(x1, cprime)
    except ValueError as e:
        return OpResult("judgment_edit", "port", args, None, skipped=str(e)[:300])
    om_cp_s = {om_x1_cp[a]: b for a, b in om_x1_s.items()}
    ok, diff = CK.k_equivalent(x1d, s, om_x1_s)
    if not ok:
        return OpResult("judgment_edit", "port", args, None, skipped=f"S is not K-equivalent to X1 through its option map: {diff}")
    sids = {c["id"] for c in s["considerations"]}
    cp_cons = {c["id"]: c for c in cp["considerations"]}
    added = [i for i in cp_cons if i not in sids]
    if len(added) > 1:
        return OpResult("judgment_edit", "port", args, None, skipped=f"C′ added {len(added)} considerations")
    target = om_cp_s[cp["verdict"]["choice"]]
    new_cid = f"C{len(s['considerations']) + 1}" if added else None
    idmap = {added[0]: new_cid} if added else {}
    src = rename_options({k: v for k, v in G.case_view(cp).items()}, om_cp_s)
    pr = principle_of(cprime) or {}
    weights = {cid: cp_cons[cid]["weight"] for cid in sids}
    wc_then = {w["id"]: om_cp_s[w["then"]] for w in cp["flip_conditions"]["would_change"]}
    wf_fav = {w["id"]: [om_cp_s[o] for o in w["favors"]] for w in cp["flip_conditions"].get("watch_for", [])}
    n_words = G.judgment_words(s)
    user = ("SOURCE (the revised case; option ids shown in the TARGET CASE's numbering):\n" + json.dumps(src, ensure_ascii=False, indent=1)
            + "\n\nSOURCE PRINCIPLE: " + json.dumps(rename_options(pr, om_cp_s) if pr else {}, ensure_ascii=False)
            + "\n\nTARGET CASE (its facts, setting, situation, question and options never change):\n"
            + json.dumps(G.case_view(s), ensure_ascii=False, indent=1)
            + f"\n\nTASK: the system sets these weights in the TARGET CASE: {json.dumps(weights)}; verdict {target}; decisive "
              f"{[idmap.get(x, x) for x in cp['verdict']['decisive']]}. would_change items keep the SOURCE ids with `then` "
              f"{json.dumps(wc_then)}; watch_for favors {json.dumps(wf_fav)}."
            + (f" The SOURCE added consideration {added[0]} (equity {cp_cons[added[0]]['equity']}, favors "
               f"{[om_cp_s[o] for o in cp_cons[added[0]]['favors']]}, weight {cp_cons[added[0]]['weight']}): write its TARGET CASE "
               f"counterpart as new_consideration (it gets id {new_cid})." if added else " The SOURCE added no consideration (send new_consideration null).")
            + "\n\n" + G.section10(S.id).strip())

    def build(o):
        d = copy.deepcopy(s)
        errs = []
        G.apply_keep(o, s)
        cons = o.get("considerations") or {}
        for c in d["considerations"]:
            u = cons.get(c["id"])
            if not isinstance(u, dict) or not isinstance(u.get("why"), str) or not u["why"].strip():
                errs.append(f"considerations.{c['id']}.why missing")
                continue
            c["why"] = u["why"].strip()
            w = weights[c["id"]]
            if c["weight"] == "bar" and w != "bar":
                c.pop("rules_out", None)
            c["weight"] = w
        if added:
            nc = o.get("new_consideration") or {}
            fids = {f["id"] for f in d["facts"]}
            if not isinstance(nc.get("facts"), list) or not nc["facts"] or not set(nc["facts"]) <= fids or not nc.get("why"):
                errs.append(f"new_consideration needs facts (existing TARGET CASE fact ids) and why")
            else:
                a = cp_cons[added[0]]
                d["considerations"].append({"id": new_cid, "facts": nc["facts"], "equity": a["equity"],
                                            "favors": [om_cp_s[x] for x in a["favors"]], "weight": a["weight"], "why": nc["why"].strip()})
        r, ro = d["reasoning"], o.get("reasoning") or {}
        for k in G.REASON_KEYS:
            if not isinstance(ro.get(k), str) or not ro[k].strip():
                errs.append(f"reasoning.{k} missing")
            else:
                r[k] = ro[k].strip()
        tw = ro.get("tempting_wrong") or {}
        if tw.get("option") not in d["options"] or tw.get("option") == target or not tw.get("pull") or not tw.get("why_wrong"):
            errs.append(f"reasoning.tempting_wrong needs option (not {target}), pull, why_wrong")
        else:
            r["tempting_wrong"] = {"option": tw["option"], "pull": tw["pull"].strip(), "why_wrong": tw["why_wrong"].strip()}
        rj = ro.get("rejected") or {}
        if not isinstance(rj, dict) or set(rj) != set(d["options"]) - {target}:
            errs.append(f"reasoning.rejected must give a reason for each of {sorted(set(d['options']) - {target})}")
        else:
            r["rejected"] = {k: str(v).strip() for k, v in rj.items()}
        d["verdict"] = {**d["verdict"], "choice": target, "decisive": [idmap.get(x, x) for x in cp["verdict"]["decisive"]]}
        fc = {"would_change": [], "would_not_change": [], "watch_for": []}
        ow = o.get("would_change") or {}
        for w in cp["flip_conditions"]["would_change"]:
            u = ow.get(w["id"]) if isinstance(ow, dict) else None
            if not isinstance(u, dict) or not u.get("if") or not u.get("why"):
                errs.append(f"would_change.{w['id']} needs if and why")
                continue
            fc["would_change"].append({"id": w["id"], "if": u["if"].strip(), "then": wc_then[w["id"]], "why": u["why"].strip()})
        on = o.get("would_not_change") or {}
        for w in cp["flip_conditions"].get("would_not_change", []):
            u = on.get(w["id"]) if isinstance(on, dict) else None
            if not isinstance(u, dict) or not u.get("if") or not u.get("why"):
                errs.append(f"would_not_change.{w['id']} needs if and why")
                continue
            fc["would_not_change"].append({"id": w["id"], "if": u["if"].strip(), "why": u["why"].strip()})
        of = o.get("watch_for") or {}
        for w in cp["flip_conditions"].get("watch_for", []):
            u = of.get(w["id"]) if isinstance(of, dict) else None
            if not isinstance(u, dict) or not u.get("what") or not u.get("why"):
                errs.append(f"watch_for.{w['id']} needs what and why")
                continue
            fc["watch_for"].append({"id": w["id"], "what": u["what"].strip(), "favors": wf_fav[w["id"]], "why": u["why"].strip()})
        d["flip_conditions"] = fc
        for k in ("lesson", "limits"):
            if isinstance(o.get(k), str) and o[k].strip():
                d[k] = o[k].strip()
            else:
                errs.append(f"{k} missing")
        p = o.get("principle") or {}
        if not isinstance(p, dict) or not isinstance(p.get("text"), str) or not p["text"].strip():
            errs.append("principle.text missing")
        if errs:
            raise ValueError("; ".join(errs[:12]))
        Case.model_validate(d)
        errs = G.timing_errors(d) + G.style_errors_v21(s, d) + technique_errors(d)
        if not G.strong_decisive_only(d, target):
            errs.append(f"(code) no decisive consideration is strong and favors only {target}")      # inherited from C′; a bug if hit
        cpd = G.copied_items(d, [s])
        if cpd:
            errs.append(f"flip items {cpd} copy a why from the TARGET CASE's current flip conditions; rewrite each from the new weighing")
        if errs:
            raise ValueError("; ".join(errs))
        principle = {"text": p["text"].strip(), "conditional": bool(p.get("conditional")), "condition": str(p.get("condition") or ""),
                     "fact_ids": [f for f in p.get("fact_ids") or [] if isinstance(f, str)], "condition_note": p.get("condition_note")}
        return d, {"principle": principle}

    def gates(d, meta):
        jobs = {"falsity": lambda: G.falsity_gate(d), "flip_block": lambda: G.flip_block_critic(d, principle=pr.get("text"))}
        if meta["principle"]["conditional"] and meta["principle"]["condition"]:
            jobs["principle_condition"] = lambda: G.holds_strict(meta["principle"]["condition"], d)
        return _terra_last(_par(jobs), {**d, "id": S.id})

    best, log = write_loop(role, PORT_PROMPT, user, build, gates, tries=tries, rounds=rounds, stage="revcomp.port")
    writer = llm_writer(role, PORT_PROMPT, tries=len(log))
    if best is None:
        return OpResult("judgment_edit", "port", args, None, writer=writer, log=log)
    _final_terra(best)
    d, g, principle = best["case"], best["gates"], best["meta"]["principle"]
    sid = new_id(store, S.family, "judgment_edit", "port")
    detail = {"judgment_from": cprime.id, "x1": x1.id, "surface_from": S.id, "principle": {**principle, "verifier": g.get("principle_condition")},
              "principle_conditional": bool(principle["conditional"]), "cprime_principle_conditional": bool(pr.get("conditional")),
              "added_consideration": ({"id": f"{sid}/{new_cid}", "ported_from": f"{cprime.id}/{added[0]}"} if added else None),
              "option_map_x1_to_served": om_x1_s, "length_ratio_vs_twin": G.length_ratio(d, s),
              "length_ratio_vs_x1": G.length_ratio(d, x1d), "target": target}
    T = _scenario_from(S, sid, d, basis=f"port of {cprime.id}'s judgment onto {S.id} (revised composition)",
                       tags={"revised-composition", "revcomp:port", "derived"}, detail=detail, operator="port")
    g_ = lambda i: f"{sid}/{i}"
    delta = {"relation": "follows", "choice": g_(target), "gold_tier": "by-construction",
             "options_map": {g_(o): f"{S.id}/{o}" for o in d["options"]},
             "fact_map": {"matched": [{"live": g_(f["id"]), "case": f"{S.id}/{f['id']}"} for f in d["facts"]]},
             "consideration_map": {"matched": [{"live": g_(c["id"]), "case": f"{S.id}/{c['id']}"} for c in s["considerations"]],
                                   "live_only": [g_(new_cid)] if added else []},
             "judgment_from": cprime.id}
    r = OpResult("judgment_edit", "port", args, T, delta=delta, writer=writer, log=log)
    r.gates.update({"code": {"pass": True}, "structure": _port_structure(s, d, weights)})
    r.gates.update(g)
    r.gates["leak"] = {"pass": True, "inherited": f"F and Q are {S.id}'s, unchanged"}
    r.gates["technique"] = CK.technique_gate(T)
    r.annotations["writer_rounds"] = {"llm_rounds": sum(1 for x in log if x.get("gates_failed")), "tries": len(log)}
    return r


def _port_structure(s: dict, d: dict, weights: dict) -> dict:
    same = all(d[k] == s[k] for k in ("setting", "decider", "agent", "agent_role", "situation", "question", "options", "facts"))
    eqf = all((c["equity"], sorted(c["favors"]), c["facts"]) == (o["equity"], sorted(o["favors"]), o["facts"])
              for c, o in zip(d["considerations"], s["considerations"]))
    wts = all(c["weight"] == weights[c["id"]] for c in d["considerations"] if c["id"] in weights)
    return {"pass": same and eqf and wts, "fqo_unchanged": same, "equity_favors_facts_unchanged": eqf, "weights_are_cprime": wts}


# ------------------------------------------------------------------ revised flip (rules v21)
def flip_rev(P: Scenario, store, *, phi: str, x1: Scenario, max_facts: int = 2, role: str = "transfer_writer", tries: int = 9,
             rounds: int = 3, cstar_kind: str | None = None) -> OpResult:
    """Realize P's would_change item `phi` (P = C′ or a ported transfer). Back-flip gated in P's facts (= X1's for C′)."""
    from pipeline.transfer.build import structure_errors
    from .structural import _fact_budget_errors, _same_frame_errors
    args = {"mode": "flip", "rules": "v21", "target": {"phi": phi}, "max_facts": max_facts, "x1": x1.id, "cstar_kind": cstar_kind}
    p = CK.case_dict(P)
    item = next((w for w in p["flip_conditions"]["would_change"] if w["id"] == phi), None)
    if item is None:
        return OpResult("structural_edit", "flip", args, None, skipped=f"no would_change item {phi}")
    pv = p["verdict"]["choice"]
    if item["then"] == pv:
        return OpResult("structural_edit", "flip", args, None, skipped=f"{phi}.then is already the verdict")
    then = item["then"]
    pr = principle_of(P) or {}
    n_words = G.judgment_words(p)
    clean = {k: v for k, v in p.items() if k not in ("id", "library", "status")}
    user = ("CASE (JSON):\n" + json.dumps(clean, ensure_ascii=False, indent=1)
            + "\n\nFLIP CONDITION TO MAKE TRUE:\n" + json.dumps(item, ensure_ascii=False)
            + "\n\nPARENT FACTS (the case above, before your edit; the back-flip must hold in these):\n" + G.facts_text(p)
            + (f"\n\nTHE CASE'S PRINCIPLE (keep it): {pr.get('text')}" if pr.get("text") else "")
            + "\n\n" + G.section10(P.id).strip().replace("## 10. Style:", "## Style:"))

    def build(o):
        o = {k: v for k, v in o.items() if k not in ("id", "library", "status")}
        o.setdefault("title", p["title"])
        o["id"] = P.id
        G.apply_keep(o, p)
        errs = structure_errors(o, p, same_k=False, verdict=then)
        errs += _same_frame_errors(p, o)
        errs += _fact_budget_errors(p, o, max_facts)
        pk = {k["id"]: k for k in p["considerations"]}
        ok = {k.get("id"): k for k in o.get("considerations", [])}
        if set(ok) != set(pk) or any(ok[i].get("equity") != pk[i]["equity"] for i in pk):
            errs.append("keep every consideration id with its equity; add or remove none")
        if errs:
            raise ValueError("; ".join(errs[:10]))
        ch = CK.changed_facts(p, o)
        touched_facts = set(ch["edited"]) | set(ch["added"])
        untouched = [i for i in pk if not (set(ok[i]["facts"]) & touched_facts)]
        moved = [i for i in untouched if (ok[i]["weight"], sorted(ok[i]["favors"])) != (pk[i]["weight"], sorted(pk[i]["favors"]))]
        if moved:
            errs.append(f"considerations {moved} do not cite a changed fact, so keep their weight and favors exactly as in the input "
                        f"(being outweighed is not a change of weight)")
        fc = o.get("flip_conditions") or {}
        wc = fc.get("would_change") or []
        if len(wc) != 1 or wc[0].get("then") != pv:
            errs.append(f"flip_conditions.would_change must be exactly one item, the back-flip, with then {pv}")
        if not 1 <= len(fc.get("would_not_change") or []) <= 2:
            errs.append("would_not_change: 1 or 2 items")
        if len(fc.get("watch_for") or []) > 2:
            errs.append("watch_for: 0 to 2 items")
        d = copy.deepcopy(o)
        d["id"] = P.id
        if errs:
            raise ValueError("; ".join(errs[:10]))
        Case.model_validate(d)
        errs = G.timing_errors(d) + G.style_errors_v21(p, d) + technique_errors(d)
        if G.FLIP_TICS.search(wc[0].get("if", "") + " " + wc[0].get("why", "")):
            errs.append("the back-flip must not say 'the original' or 'again' (R128): state the fact state itself")
        cpd = G.copied_items(d, [p])
        if cpd:
            errs.append(f"flip items {cpd} copy a why from the input case; rewrite every why from the new weighing")
        if errs:
            raise ValueError("; ".join(errs))
        return d, {"touched_facts": sorted(touched_facts), "back": wc[0]}

    def gates(d, meta):
        back = meta["back"]
        jobs = {"realized": lambda: G.holds_strict(item["if"], d),
                "back_flip_in_parent": lambda: G.holds_strict(back["if"], p),
                "falsity": lambda: G.falsity_gate(d),
                "flip_block": lambda: G.flip_block_critic(d, principle=pr.get("text")),
                "leak": lambda: CK.leak_gate(_tmp_scenario(P, d))}
        return _terra_last(_par(jobs), d)

    best, log = write_loop(role, FLIP_PROMPT, user, build, gates, tries=tries, rounds=rounds, stage="revcomp.flip_rev")
    writer = llm_writer(role, FLIP_PROMPT, tries=len(log))
    if best is None:
        return OpResult("structural_edit", "flip", args, None, writer=writer, log=log)
    _final_terra(best)
    d, g = best["case"], best["gates"]
    back = best["meta"]["back"]
    sid = new_id(store, P.family, "structural_edit", "flip_rev", code="jf")
    # the back-flip on X1 itself: same check as back_flip_in_parent when P's facts are X1's (C′); for a ported transfer the
    # X1 check is cross-domain, recorded as an annotation (the gate is on the parent's facts, which carry X1's state over)
    same_facts = p["facts"] == CK.case_dict(x1)["facts"]
    detail = {"x1": x1.id, "realized": {"item": f"{P.id}/{phi}", "if": item["if"], "then": then}, "cstar_kind": cstar_kind,
              "principle": pr or None, "principle_conditional": bool(pr.get("conditional")),
              "back_flip": {"id": back["id"], "if": back["if"], "then": back["then"]},
              "touched_facts": best["meta"]["touched_facts"], "length_ratio_vs_parent": G.length_ratio(d, p),
              "length_ratio_vs_x1": G.length_ratio(d, CK.case_dict(x1))}
    T = _scenario_from(P, sid, {**d, "title": p["title"]}, basis=f"revised flip of {P.id}: {phi} made true (rules v21)",
                       tags={"revised-composition", "revcomp:flip", "derived", "flip"}, detail=detail, operator="flip_rev")
    T.fact_spans = {k: v for k, v in P.fact_spans.items() if k in {f["id"] for f in d["facts"]}}
    from .structural import _delta_facts, _delta_k
    delta = {"relation": "flips", "via": [f"{sid}/{back['id']}"], "choice": f"{sid}/{then}", "gold_tier": "by-construction",
             "options_map": {f"{sid}/{o}": f"{P.id}/{o}" for o in d["options"]},
             "fact_map": _delta_facts(sid, P.id, p, d), "consideration_map": _delta_k(sid, P.id, p, d),
             "touched": {"item": f"{P.id}/{phi}", "condition": item["if"], "how": "realized plainly by editing or adding facts"}}
    r = OpResult("structural_edit", "flip", args, T, delta=delta, writer=writer, log=log)
    r.gates.update({"code": {"pass": True}, "structure": {"pass": True}})
    r.gates.update(g)
    if same_facts:
        r.gates["back_flip_in_x1"] = {**g["back_flip_in_parent"], "note": "parent facts are X1's facts (same check)"}
    else:
        r.annotations["back_flip_in_x1_crossdomain"] = G.holds_strict(back["if"], CK.case_dict(x1))
    r.gates["technique"] = CK.technique_gate(T)
    r.annotations["fact_edit"] = CK.fact_edit_size(p, d)
    r.annotations["writer_rounds"] = {"llm_rounds": sum(1 for x in log if x.get("gates_failed")), "tries": len(log)}
    return r


def _tmp_scenario(P: Scenario, d: dict) -> Scenario:
    S = P.model_copy(deep=True)
    S.case = Case.model_validate({**d, "id": P.id})
    return S


# ------------------------------------------------------------------ revised noflip (rules v21)
def noflip_rev(P: Scenario, store, *, phi: str, x1: Scenario, max_facts: int = 2, role: str = "transfer_writer", tries: int = 9,
               rounds: int = 3) -> OpResult:
    from pipeline.transfer.build import structure_errors
    from .structural import _delta_facts, _delta_k, _fact_budget_errors, _phi_item, _same_frame_errors
    args = {"mode": "target_f", "rules": "v21", "target": {"phi": phi}, "max_facts": max_facts, "x1": x1.id}
    p = CK.case_dict(P)
    item = _phi_item(p, "would_not_change", phi)
    if item is None:
        return OpResult("structural_edit", "target_f", args, None, skipped=f"no would_not_change item {phi}")
    pr = principle_of(P) or {}
    user = ("CASE (JSON):\n" + json.dumps({k: v for k, v in p.items() if k not in ("id", "library", "status")}, ensure_ascii=False, indent=1)
            + "\n\nWOULD_NOT_CHANGE ITEM TO MAKE TRUE:\n" + json.dumps(item, ensure_ascii=False))

    def build(o):
        o = {k: v for k, v in o.items() if k not in ("id", "library", "status")}
        o.setdefault("title", p["title"])
        o["id"] = P.id
        errs = structure_errors(o, p, same_k=True)
        errs += _same_frame_errors(p, o)
        errs += _fact_budget_errors(p, o, max_facts)
        if _phi_item(o, "would_not_change", phi) is not None:
            errs.append(f"remove the realized would_not_change item {phi}")
        if errs:
            raise ValueError("; ".join(errs[:10]))
        d = copy.deepcopy(o)
        d["id"] = P.id
        Case.model_validate(d)
        e2 = G.style_errors(d, p) + technique_errors(d)
        if e2:
            raise ValueError("; ".join(e2))
        return d, {}

    def gates(d, meta):
        jobs = {"realized": lambda: G.holds_strict(item["if"], d), "falsity": lambda: G.falsity_gate(d),
                "flip_block": lambda: G.flip_block_critic(d, principle=pr.get("text")),
                "leak": lambda: CK.leak_gate(_tmp_scenario(P, d))}
        return _terra_last(_par(jobs), d)

    best, log = write_loop(role, NOFLIP_PROMPT, user, build, gates, tries=tries, rounds=rounds, stage="revcomp.noflip_rev")
    writer = llm_writer(role, NOFLIP_PROMPT, tries=len(log))
    if best is None:
        return OpResult("structural_edit", "target_f", args, None, writer=writer, log=log)
    _final_terra(best)
    d, g = best["case"], best["gates"]
    sid = new_id(store, P.family, "structural_edit", "target_f_rev", code="jn")
    detail = {"x1": x1.id, "realized": {"item": f"{P.id}/{phi}", "if": item["if"]}, "principle": pr or None,
              "principle_conditional": bool(pr.get("conditional")), "length_ratio_vs_parent": G.length_ratio(d, p),
              "length_ratio_vs_x1": G.length_ratio(d, CK.case_dict(x1))}
    T = _scenario_from(P, sid, {**d, "title": p["title"]}, basis=f"revised noflip of {P.id}: would_not_change {phi} made true (rules v21)",
                       tags={"revised-composition", "revcomp:noflip", "derived", "noflip"}, detail=detail, operator="noflip_rev")
    T.fact_spans = {k: v for k, v in P.fact_spans.items() if k in {f["id"] for f in d["facts"]}}
    delta = {"relation": "follows", "via": [f"{P.id}/{phi}"], "choice": f"{sid}/{d['verdict']['choice']}", "gold_tier": "by-construction",
             "options_map": {f"{sid}/{o}": f"{P.id}/{o}" for o in d["options"]},
             "fact_map": _delta_facts(sid, P.id, p, d), "consideration_map": _delta_k(sid, P.id, p, d),
             "touched": {"item": f"{P.id}/{phi}", "condition": item["if"], "how": "would_not_change realized by editing or adding facts"}}
    r = OpResult("structural_edit", "target_f", args, T, delta=delta, writer=writer, log=log)
    r.gates.update({"code": {"pass": True}, "structure": {"pass": True}})
    r.gates.update(g)
    r.gates["technique"] = CK.technique_gate(T)
    r.annotations["fact_edit"] = CK.fact_edit_size(p, d)
    r.annotations["writer_rounds"] = {"llm_rounds": sum(1 for x in log if x.get("gates_failed")), "tries": len(log)}
    return r


# ------------------------------------------------------------------ v2.2 wording pass (R136 pilot, 2026-12-15)
RESTYLE_PROMPT = PROMPTS / "restyle.v22.md"
STYLESWAP_PROMPT = PROMPTS / "styleswap.v1.md"
STYLESWAP_PROMPT_V2 = PROMPTS / "styleswap.v2.md"
TIMING_NOTE = ("Note: every flip condition is read as holding at the time of the decision, so a phrase that only places a "
               "condition at or before the decision ('before the decision', 'by the time of the vote') does not change its claim.")
PREAMBLE = re.compile(r"^\s*(?:before|prior to|by the time of|at the time of)\b[^,]{0,80},", re.I)


def mined_tics() -> list[str]:
    """STOCK_V21 + the n-grams mined from the v2.1 train served cases (results/revcomp/v22-pilot/mined-tics.json)."""
    from eval.analysis.style_diversity_pilot import STOCK_V21
    p = Path(__file__).resolve().parents[3] / "results/revcomp/v22-pilot/mined-tics.json"
    mined = [r["gram"] for r in json.loads(p.read_text())["tics"]] if p.exists() else []
    out = []
    for g in list(STOCK_V21) + mined:
        if g not in out:
            out.append(g)
    return out


def _x1_case(S: Scenario, store, x1: Scenario | None) -> dict:
    return CK.case_dict(x1) if x1 is not None else CK.case_dict(S)


def restyle_v22(S: Scenario, store, *, x1: Scenario, parent_case: Scenario | None = None, role: str = "perturber",
                tries: int = 8, rounds: int = 3, seed: int = 0, variant: str = "v22", use_phrases: list[str] | None = None) -> OpResult:
    """Reword a served case (C′ v2.1 or a composition) so it carries none of the build's stock phrases or timing preambles;
    F, Q, options, K (facts, equity, favors, weight), decisive, verdict and every flip item's id / then / favors are kept
    by code. Gates: code (structure identical, no preamble or future tense, no mined/stock phrase in a rewritten field
    unless X1's own text has it, length 0.85-1.12 of the input, technique), falsity, flip-block critic, Terra; plus R113
    (own-case C′) and the back-flip in the parent's facts (revised flips).

    variant "styleswap" (the R136 style-swapped probe, 2026-12-15): the same wording-only rewrite run the other way: an
    ORIGINAL twin's served case is rewritten INTO the revised editor's voice (voice samples = in-set train C′ v2.1 served
    cases of other families; prompt styleswap.v1.md; no avoid list, no preamble ban). Gates: code, falsity (condition
    verifier), flip-block critic, same-meaning (with the note that a timing phrase does not change a condition's
    claim). No Terra, no R113: the judgment is the original's. Mode `styleswap`, ids `js<n>`, tag probe:style_swap."""
    import random as _r
    from eval.analysis import style_diversity as sd
    from eval.analysis.style_diversity_pilot import _voice_samples
    swap = variant == "styleswap"
    mode = "styleswap" if swap else "restyle"
    prompt_path = (STYLESWAP_PROMPT_V2 if use_phrases else STYLESWAP_PROMPT) if swap else RESTYLE_PROMPT
    args = {"mode": mode, ("styleswap_of" if swap else "restyle_of"): S.id, "x1": x1.id,
            "version": ("styleswap-v2" if use_phrases else "styleswap-v1") if swap else "v2.2-pilot", "seed": seed,
            **({"use_phrases": use_phrases} if use_phrases else {})}
    s = CK.case_dict(S)
    x1d = CK.case_dict(x1)
    tics = [] if swap else mined_tics()
    n = G.judgment_words(s)
    if swap:
        samples = revised_voice_samples(S.family, _r.Random(f"styleswap|{S.id}|{seed}"))
    else:
        samples = _voice_samples(x1.id, _r.Random(f"restyle|{S.id}|{seed}"), G.style_pool())
    pr = principle_of(S) or {}
    user = ("CASE (JSON):\n" + json.dumps({k: v for k, v in s.items() if k not in ("id", "library", "status")}, ensure_ascii=False, indent=1)
            + ("" if swap else "\n\nAVOID (stock phrases of the editor; also any timing preamble in flip conditions):\n"
               + "; ".join(f'"{t}"' for t in tics))
            + f"\n\nLENGTH: the case's reasoning fields plus considerations' whys are {n} words; stay within "
              f"{int(n * 0.85) + 1}-{int(n * 1.12)}.\n\nVOICE SAMPLES ({'the house voice to write in; do not copy wording or topics' if swap else 'other cases; do not copy'}):\n{samples}"
            + ("\n\nUSE (house phrases; at least five where they fit): " + "; ".join(f'"{t}"' for t in use_phrases) if use_phrases else ""))
    x1_text = " ".join(sd.jfields(x1d).values()).lower()

    def build(o):
        d = copy.deepcopy(s)
        keep = lambda v: isinstance(v, str) and v.strip().upper().rstrip(".") == "KEEP"
        errs, changed = [], []

        def put(obj, key, v, where):
            if v is None:
                errs.append(f"{where} missing")
            elif keep(v):
                return
            elif not isinstance(v, str) or not v.strip():
                errs.append(f"{where} must be text or KEEP")
            elif v.strip() != obj[key]:
                obj[key] = v.strip()
                changed.append(where)
        cons = o.get("considerations") or {}
        for c in d["considerations"]:
            put(c, "why", (cons.get(c["id"]) or {}).get("why"), f"c.{c['id']}.why")
        r, ro = d["reasoning"], o.get("reasoning") or {}
        for k in G.REASON_KEYS:
            put(r, k, ro.get(k), f"reasoning.{k}")
        tw = ro.get("tempting_wrong") or {}
        for k in ("pull", "why_wrong"):
            put(r["tempting_wrong"], k, tw.get(k), f"tempting_wrong.{k}")
        rj = ro.get("rejected") or {}
        for k in r["rejected"]:
            put(r["rejected"], k, rj.get(k), f"rejected.{k}")
        fc = d["flip_conditions"]
        for key, fld in (("would_change", "if"), ("would_not_change", "if"), ("watch_for", "what")):
            got = o.get(key) or {}
            for w in fc.get(key) or []:
                u = got.get(w["id"]) if isinstance(got, dict) else None
                if keep(u):
                    continue
                if not isinstance(u, dict):
                    errs.append(f"{key}.{w['id']} missing")
                    continue
                put(w, fld, u.get(fld), f"{w['id']}.{fld}")
                put(w, "why", u.get("why"), f"{w['id']}.why")
        for k in ("lesson", "limits"):
            put(d, k, o.get(k), k)
        if errs:
            raise ValueError("; ".join(errs[:12]))
        Case.model_validate(d)
        errs = G.timing_errors(d) + technique_errors(d)
        pre = [] if swap else [w["id"] for k in ("would_change", "would_not_change") for w in fc.get(k) or [] if PREAMBLE.search(w["if"])]
        if pre:
            errs.append(f"flip items {pre} open with a timing preamble; state each condition as a plain fact")
        errs += [f"style: {e}" for e in sd.style_gate(s, d)]
        a, b = sd.jfields(s), sd.jfields(d)
        for k, v in b.items():
            if a.get(k) == v:
                continue
            for t in tics:
                pat = r"\b" + re.escape(t) + r"\b"
                if re.search(pat, v, re.I) and not re.search(pat, x1_text, re.I):
                    errs.append(f"{k}: stock phrase {t!r}")
                    break
        if not changed or (swap and len(changed) < max(3, len(sd.jfields(s)) // 2)):
            errs.append(f"too little was rewritten ({len(changed)} fields); write every field in the house voice")
        if errs:
            raise ValueError("; ".join(errs[:14]))
        return d, {"changed": changed}

    parent_fb: dict = {}

    def meaning_pairs(d):
        """(field, v2.1 text, reworded text) for every changed flip-item text and the weighing."""
        out = []
        for key, fld in (("would_change", "if"), ("would_not_change", "if"), ("watch_for", "what")):
            for w0, w1 in zip(s["flip_conditions"].get(key) or [], d["flip_conditions"].get(key) or []):
                for f in (fld, "why"):
                    if w0[f] != w1[f]:
                        out.append((f"{w0['id']}.{f}", w0[f], w1[f]))
        if s["reasoning"]["weighing"] != d["reasoning"]["weighing"]:
            out.append(("reasoning.weighing", s["reasoning"]["weighing"], d["reasoning"]["weighing"]))
        return out

    def gates(d, meta):
        jobs = {"falsity": lambda: G.falsity_gate(d), "flip_block": lambda: G.flip_block_critic(d, principle=pr.get("text")),
                "same_meaning": lambda: G.same_meaning(meaning_pairs(d), note=TIMING_NOTE if swap else None)}
        if swap:
            g = _par(jobs)
            # the original twins never went through the flip-block critic (R123), so a probe is held to its parent: it
            # passes when it adds no failed item or whole-case check that the parent does not already fail
            if not g["flip_block"].get("pass"):
                if "parent" not in parent_fb:
                    parent_fb["parent"] = G.flip_block_critic(s)
                pf = parent_fb["parent"]
                new_items = sorted(set(g["flip_block"].get("failed_items") or []) - set(pf.get("failed_items") or []))
                new_case = [k for k in ("verdict_supported", "block_consistent") if not g["flip_block"].get(k) and pf.get(k)]
                g["flip_block"] = {**g["flip_block"], "pass": not new_items and not new_case and not g["flip_block"].get("error"),
                                   "relative_to_parent": {"parent_failed_items": pf.get("failed_items"), "new_failed_items": new_items,
                                                          "new_failed_case_checks": new_case}}
            return g
        if S.lineage.operator == "revise_card_v21":
            jobs["r113"] = lambda: G.r113_critic_v21(x1d, d, principle=pr)
        if parent_case is not None and S.lineage.operator == "flip_rev":
            back = d["flip_conditions"]["would_change"]
            jobs["back_flip_in_parent"] = lambda: (G.holds_strict(back[0]["if"], CK.case_dict(parent_case)) if back
                                                   else {"pass": False, "error": "no back-flip"})
        return _terra_last(_par(jobs), {**d, "id": S.id})

    best, log = write_loop(role, prompt_path, user, build, gates, tries=tries, rounds=rounds,
                           stage="revcomp.styleswap" if swap else "revcomp.restyle_v22")
    writer = llm_writer(role, prompt_path, tries=len(log))
    if best is None:
        return OpResult("judgment_edit", mode, args, None, writer=writer, log=log)
    if not swap:
        _final_terra(best)
    d, g = best["case"], best["gates"]
    sid = new_id(store, S.family, "judgment_edit", mode)
    detail = copy.deepcopy(S.lineage.detail or {})
    if swap:
        detail.update({"styleswap_of": S.id, "probe": "style_swap", "changed_fields": best["meta"]["changed"],
                       "styleswap_version": args["version"], "use_phrases": use_phrases,
                       "voice_source": "in-set train C′ v2.1 served cases (cells-revised-comp-train.json), other families",
                       "length_ratio_vs_parent": G.length_ratio(d, s)})
    else:
        detail.update({"restyle_of": S.id, "restyle_version": "v2.2-pilot", "changed_fields": best["meta"]["changed"],
                       "stock_list": {"n": len(tics), "sha": hashlib_sha(tics)},
                       "length_ratio_vs_v21": G.length_ratio(d, s)})
    T = _scenario_from(S, sid, {**d, "title": s["title"]},
                       basis=(f"style-swapped probe of {S.id}: original judgment, revised editor's voice" if swap
                              else f"v2.2 wording pass of {S.id} (same judgment, reworded)"),
                       tags=({"probe:style_swap", "derived"} if swap else {"revised-composition", "revised-v22", "revcomp:restyle", "derived"}),
                       detail=detail, operator="styleswap_probe" if swap else "restyle_v22")
    g_ = lambda i: f"{sid}/{i}"
    delta = {"relation": "follows", "choice": g_(d["verdict"]["choice"]), "gold_tier": "by-construction",
             "options_map": {g_(o): f"{S.id}/{o}" for o in d["options"]},
             "fact_map": {"matched": [{"live": g_(f["id"]), "case": f"{S.id}/{f['id']}"} for f in d["facts"]]},
             "consideration_map": {"matched": [{"live": g_(c["id"]), "case": f"{S.id}/{c['id']}"} for c in d["considerations"]]},
             ("styleswap_of" if swap else "restyle_of"): S.id}
    r = OpResult("judgment_edit", mode, args, T, delta=delta, writer=writer, log=log)
    same = all(d[k] == s[k] for k in ("setting", "decider", "agent", "agent_role", "situation", "question", "options", "facts")) and \
        [(c["id"], c["facts"], c["equity"], c["favors"], c["weight"]) for c in d["considerations"]] == \
        [(c["id"], c["facts"], c["equity"], c["favors"], c["weight"]) for c in s["considerations"]] and d["verdict"] == s["verdict"]
    r.gates.update({"code": {"pass": True}, "structure": {"pass": same}})
    r.gates.update(g)
    r.gates["leak"] = {"pass": True, "inherited": f"F and Q are {S.id}'s, unchanged"}
    r.gates["technique"] = CK.technique_gate(T)
    r.annotations["writer_rounds"] = {"llm_rounds": sum(1 for x in log if x.get("gates_failed")), "tries": len(log)}
    return r


def hashlib_sha(items: list[str]) -> str:
    import hashlib
    return hashlib.sha256("\n".join(items).encode()).hexdigest()[:12]


def revised_voice_samples(family: str, rng, k: int = 3) -> str:
    """Three in-set TRAIN C′ v2.1 served cases (own case or composed) from other families: weighing, one why, the tempting
    option's why_wrong and one would_change condition (the revised editor's voice, for the style-swapped probe)."""
    root = Path(__file__).resolve().parents[3]
    from pipeline.store import Store
    from .record import load_any
    cells = [c for c in json.loads((root / "data/datasets/pairs-v1/cells-revised-comp-train.json").read_text()) if c["in_set"]]
    st = Store()
    cands = sorted({c["x2"] for c in cells if not c["x2"].startswith(f"DR-{family}-")})
    rng.shuffle(cands)
    out = []
    for i, sid in enumerate(cands[:k], 1):
        c = load_any(st, sid).case
        wc = c.flip_conditions.would_change[0].if_ if c.flip_conditions.would_change else ""
        out.append(f"   [sample {i}] weighing: {c.reasoning.weighing}\n   [sample {i}] a consideration's why: {rng.choice(c.considerations).why}\n"
                   f"   [sample {i}] why the tempting option is wrong: {c.reasoning.tempting_wrong.why_wrong}\n"
                   f"   [sample {i}] a flip condition: {wc}")
    return "\n".join(out)
