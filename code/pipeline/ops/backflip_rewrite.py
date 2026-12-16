"""Back-flip repair, route (ii) (2026-12-16; R146, R123, O69): rewrite the flip case's back-flip so that it states a
condition the flip parent's facts DO establish, for the back-flips route (i) (pipeline.ops.backflip_repair: add the
missing normal-state fact to the parent) could not repair ("cannot": the decider's judgment, a leak, a future outcome,
a contradiction; or the gates failed).

For one unit (flip parent P, its would_change item phi, the flip case XF, XF's back-flip item b):
  A  = the version of P the cells serve as the parent / live X1 (P@v2 if route (i) repaired another item of P and, for
       an X1 anchor, its re-render passed; else P@v1)
  B  = the version of XF the cells use (the rebased XF@v2 when P was repaired; else XF@v1)
  write  GPT-6 Luna (role perturber, prompts/backflip_rewrite.v1.md) rewrites b's `if` and `why` (`then` is kept);
         may answer "cannot". Up to 3 attempts with the failures as feedback.
  code   one sentence, <= 40 words, no ids, no new capitalized words (names), no timing preamble or future words, no
         R128 construction words ("the original", "again", "restore", "once more", "as before") in `if` or `why`,
         no run of >= 8 words copied from any fact of A (R53: a verbatim copy is a lexical cue); basis / false-in ids exist
  gates  strict verifier (role perturber, pipeline/perturb/prompts/verify_condition.md): the new `if` HOLDS on A's facts
         and does NOT hold on B's facts; falsity gate (role transfer_checker, verify_conditions.v1.md) on B@new's
         would_change items: none true, except items already true on B before the rewrite (recorded as pre-existing);
         critic (role data_audit, prompts/backflip_rewrite_critic.v1.md, never sees the writer's notes): not the
         decider's judgment, not future, no leak, THEN follows, self-contained, clear. The flip's verdict, facts and
         considerations are untouched, so B's verdict still follows from them by construction.
  served descendants  every served case D (a cell's X2) derived from XF (a permutation, a flip-neighbor, a transfer-flip
         permutation): the same item (same id) gets the same new text (D's own `then` kept); gated: the new `if` does
         not hold on D's facts and the falsity gate on D finds no new true item. A D that fails is listed (flag).
  save   new versions only: B -> next free version of XF (XF@v2 or @v3); each D -> next free version. The flip step keeps
         its op / delta (via ids unchanged); the rewrite is recorded in the step's `backflip_rewrite`, in provenance
         (operator backflip_rewrite) and in tags (repair:backflip-route-ii).
Fail or cannot -> nothing is written; the unit is listed with its reason (flag, never drop).

    BENCHBOOK_PROVENANCE=results/backflip-repair/provenance-route2-20261216.jsonl PYTHONPATH=code \\
      .venv/bin/python -m pipeline.ops.backflip_rewrite units --split train
    ... rewrite --split train [--ids FILE] [--no-save] [--workers 8]
    ... cells --split train|val|test      (cells with route (i) + route (ii): *.r69ii.json; pipeline.ops.backflip_repair_cells)

Outputs (box only; they quote case text): results/backflip-repair/route2/.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import re
import time
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from .backflip_repair import ID_RE, OUT, PROMPTS, TIMING_RE, append, case_view, jl, now, repaired

OUT2 = OUT / "route2"
WRITER_PROMPT, CRITIC_PROMPT = "backflip_rewrite.v2.md", "backflip_rewrite_critic.v2.md"   # v1: pilot round 1 (critic overstrict on risk / option subject / multi-part state)
WRITER_ROLE, CRITIC_ROLE = "perturber", "data_audit"
OP = "backflip_rewrite"
MAX_WORDS = 40
COPY_RUN = 8
TRIES = 3
R128_RE = re.compile(r"\bthe original\b|\bagain\b|\brestor(?:e|ed|es|ing|ation)\b|\bonce more\b|\bas before\b", re.I)
FUTURE_RE = re.compile(r"\bwill\b|\blater\b|\bin the future\b|\bgoing forward\b|\bafter (?:this|the) decision\b", re.I)
UNRELATED_ARMS = {"random", "lookalike", "nocase_src"}


def prompt_tag(name: str) -> str:
    from .record import file_sha
    return f"{name}@{file_sha(PROMPTS / name)}"


def base_id(sid: str) -> str:
    return sid.rsplit("@", 1)[0]


def next_version(store, sid: str) -> str:
    """The next free version id of sid's base (never an existing file)."""
    S = store.scenario(sid)
    fam = store.root / "scenarios" / S.family
    vs = [int(p.stem.rsplit("@v", 1)[1]) for p in fam.glob(f"{base_id(sid)}@v*.yaml") if p.stem.rsplit("@v", 1)[1].isdigit()]
    return f"{base_id(sid)}@v{max(vs, default=1) + 1}"


# ------------------------------------------------------------------ units: what route (i) left
def route_i_rows() -> dict[str, dict]:
    last = {}
    for r in jl(OUT / "repair.jsonl"):
        last[r["P"]] = r
    return last


def build_units(store, split: str) -> list[dict]:
    from .backflip_repair import load_units
    from .backflip_repair_cells import repaired_all, trace_ok
    base = {(u["P"], u["phi"], u["xf"]): u for u in load_units(split, None)}
    vmap, oks = repaired_all(), trace_ok()
    rows = route_i_rows()
    out = []
    for (pid, phi, xf), u in sorted(base.items()):
        r = rows.get(pid)
        if r is None:
            continue                                            # route (i) not run on this parent (yet)
        res = next((x for x in r.get("results") or [] if x["phi"] == phi), None)
        if res is not None and res["status"] == "pass":
            continue
        why_i = ("error: " + r["error"]) if res is None else (res.get("cannot") if res["status"] == "cannot" else
                                                               "; ".join(((res.get("last") or {}).get("critic") or {}).get("problems") or [])
                                                               or "gates failed")
        p2 = vmap.get(pid)
        a_id = p2 if p2 and (u["P_kind"] == "transfer" or p2 in oks) else pid
        out.append({**u, "split": split, "route_i": "error" if res is None else res["status"], "route_i_why": why_i,
                    "A": a_id, "B": vmap.get(xf, xf), "descendants": descendants(store, xf, split)})
    return out


def descendants(store, xf: str, split: str) -> list[dict]:
    """Served cases (cell X2) whose chain passes through xf after it (permutations, flip-neighbors), with their cells."""
    from .backflip_repair_cells import SPLIT_FILES, _load_cells, _split_of
    ds = defaultdict(set)
    for name, (path, _) in SPLIT_FILES[split].items():
        if name in ("lookalike", "gen3-m49"):
            continue
        for c in _load_cells(path):
            ch = c.get("chain") or []
            if c.get("arm") in UNRELATED_ARMS or xf not in ch or not c.get("x2") or c["x2"] == xf or c.get("served_case"):
                continue
            if ch.index(xf) < ch.index(c["x2"]) if c["x2"] in ch else False:
                if _split_of(store, c) == split:
                    ds[c["x2"]].add(c.get("cell") or "")
    return [{"D": d, "cells": sorted(cs)} for d, cs in sorted(ds.items())]


# ------------------------------------------------------------------ prompt inputs
def changed_ids(B) -> list[str]:
    st = B.lineage.steps[-1] if B.lineage.steps else {}
    fm = (st.get("delta") or {}).get("fact_map") or {}
    return [p.rpartition("/")[2] for p in fm.get("live_only") or []] + [p["live"].rpartition("/")[2] for p in fm.get("corresponding") or []]


def item_of(S, iid: str):
    return next((w for w in S.case.flip_conditions.would_change if w.id == iid), None)


def writer_user(store, u: dict, A, B) -> str:
    from .checks import case_dict
    a, b = case_dict(A), case_dict(B)
    av = {k: a[k] for k in ("title", "setting", "decider", "agent", "agent_role", "situation", "question") if k in a}
    av["options"] = {k: v["do"] for k, v in a["options"].items()}
    av["facts"] = a["facts"]
    av["verdict"] = {"choice": a["verdict"]["choice"]}
    ch = set(changed_ids(B))
    bv = case_view(b)
    bv["facts"] = [dict(f, CHANGED=True) if f["id"] in ch else f for f in b["facts"]]
    it = item_of(B, u["back_item"])
    P = store.scenario(u["P"])
    realized = next((w for w in P.case.flip_conditions.would_change if w.id == u["phi"]), None)
    return "\n".join([
        "CASE A (JSON):", json.dumps(av, ensure_ascii=False, indent=1), "",
        "CASE B (JSON; CHANGED marks the facts edited or added to make the REALIZED condition true):",
        json.dumps(bv, ensure_ascii=False, indent=1), "",
        f"REALIZED condition (one of A's would_change items, made true in B): {realized.if_ if realized else u['target_if']}",
        f"ITEM to rewrite: id {it.id}; if: {it.if_}; then: {it.then}; why: {it.why}",
        f"THEN (kept): {it.then} = \"{b['options'][it.then]['do']}\"", "",
        f"AUDIT NOTE (why a strict reader of A's facts could not find the ITEM): {u.get('class_why') or u.get('strict_why')}",
        f"REPAIR NOTE (why no fact could be added to A): {u.get('route_i_why')}"])


# ------------------------------------------------------------------ checks
def code_errors(o: dict, A, B) -> list[str]:
    from pipeline.render.gates import longest_run
    from .checks import case_dict
    f, w = o.get("if"), o.get("why")
    if not isinstance(f, str) or not f.strip():
        return ["`if` must be one sentence (or null with `cannot`)"]
    errs = []
    for name, t in (("if", f), ("why", w or "")):
        if not t.strip():
            errs.append(f"`{name}` is empty")
            continue
        n = len(t.split())
        if n > MAX_WORDS:
            errs.append(f"`{name}` has {n} words; at most {MAX_WORDS}")
        if len(re.findall(r"[.;!?](\s|$)", t.strip())) > 1:
            errs.append(f"`{name}`: one sentence only")
        if ID_RE.search(t):
            errs.append(f"`{name}`: no ids or labels")
        if R128_RE.search(t):
            errs.append(f"`{name}` uses a construction word ({R128_RE.search(t).group(0)!r}); state the fact state itself "
                        "(rule 6, R128)")
        if TIMING_RE.search(t):
            errs.append(f"`{name}`: no timing preamble (rule 7)")
    if FUTURE_RE.search(f):
        errs.append(f"`if` uses a future word ({FUTURE_RE.search(f).group(0)!r}); state a present or past state (rule 3)")
    if re.match(r"\s*if\b", f, re.I):
        errs.append("`if`: a plain statement, without a leading 'If' (rule 7)")
    a, b = case_dict(A), case_dict(B)
    known = json.dumps(case_view(a), ensure_ascii=False) + json.dumps(case_view(b), ensure_ascii=False)
    caps = [x for x in re.findall(r"(?<![.!?]\s)(?<!^)\b[A-Z][a-z]{2,}\b", f.strip()) if x not in known]
    if caps:
        errs.append(f"capitalized words not in the cases {caps}: no person names or new proper nouns (rule 5)")
    for x in a["facts"]:
        r = longest_run(f, x["fact"])
        if r >= COPY_RUN:
            errs.append(f"`if` copies a run of {r} words from fact {x['id']} of CASE A; reword it (rule 5)")
    aid, bid = {x["id"] for x in a["facts"]}, {x["id"] for x in b["facts"]}
    if not o.get("basis_a") or any(i not in aid for i in o.get("basis_a") or []):
        errs.append(f"basis_a must list CASE A fact ids ({sorted(aid)})")
    if not o.get("false_in_b") or any(i not in bid for i in o.get("false_in_b") or []):
        errs.append(f"false_in_b must list CASE B fact ids ({sorted(bid)})")
    return errs


def with_item(S, iid: str, if_: str, why: str):
    from bench.schema.pipeline import Scenario
    d = S.dump()
    for w in d["case"]["flip_conditions"]["would_change"]:
        if w["id"] == iid:
            w["if"], w["why"] = " ".join(if_.split()), " ".join(why.split())
    return Scenario.model_validate(d)


def critic(case: dict, iid: str) -> dict:
    from .revgates import _ask_json
    it = next(w for w in case["flip_conditions"]["would_change"] if w["id"] == iid)
    user = "\n".join(["CASE B (JSON):", json.dumps(case_view(case), ensure_ascii=False, indent=1), "",
                      f"ITEM: {iid}", f"if: {it['if']}", f"then: {it['then']}", f"why: {it['why']}"])

    def check(o):
        for k in ("judgment", "future", "leak", "then_follows", "self_contained", "clear"):
            if not isinstance(o.get(k), bool):
                raise ValueError(f"{k} must be true or false")
    o = _ask_json(CRITIC_ROLE, CRITIC_PROMPT, user, check, stage="bfrewrite.critic")
    bad = [m for k, m in (("judgment", "the condition turns on the decider's or agent's own judgment"),
                          ("future", "the condition turns on something after the decision point"),
                          ("leak", "the condition names an option or says the decision was made")) if o[k]]
    bad += [m for k, m in (("then_follows", "THEN does not follow if the condition were true"),
                           ("self_contained", "the condition refers to another version or a change"),
                           ("clear", "the condition is not one clear checkable state")) if not o[k]]
    return {"pass": not bad, "problems": bad, "raw": o, "role": CRITIC_ROLE, "prompt": prompt_tag(CRITIC_PROMPT)}


def falsity_new(case_new: dict, pre: dict) -> dict:
    from .revgates import falsity_gate
    g = falsity_gate(case_new, lists=("would_change",))
    pre_failed = set(pre.get("failed") or [])
    new_bad = [i for i in g.get("failed") or [] if i not in pre_failed]
    return {"pass": "error" not in g and not new_bad, "failed": g.get("failed"), "preexisting": sorted(pre_failed),
            "new_failed": new_bad, **({"error": g["error"]} if "error" in g else {})}


def gates(store, u: dict, A, B2, iid: str, pre_b: dict, Ds: list[tuple], pre_d: dict) -> dict:
    from .checks import case_dict
    from .revgates import holds_strict
    new_if = item_of(B2, iid).if_
    jobs = {"holds_on_A": lambda: holds_strict(new_if, case_dict(A)),
            "holds_on_B": lambda: holds_strict(new_if, case_dict(B2)),
            "falsity_B": lambda: falsity_new(case_dict(B2), pre_b),
            "critic": lambda: critic(case_dict(B2), iid)}
    for D, D2, did in Ds:
        jobs[f"holds_on_D:{D.id}"] = (lambda D2=D2, did=did: holds_strict(item_of(D2, did).if_, case_dict(D2)))
        jobs[f"falsity_D:{D.id}"] = (lambda D2=D2, D=D: falsity_new(case_dict(D2), pre_d[D.id]))
    with ThreadPoolExecutor(6) as ex:
        fut = {k: ex.submit(f) for k, f in jobs.items()}
        g = {k: f.result() for k, f in fut.items()}
    ok = (g["holds_on_A"]["pass"] and not g["holds_on_B"]["pass"] and "error" not in g["holds_on_B"]
          and g["falsity_B"]["pass"] and g["critic"]["pass"])
    d_ok = all((not g[f"holds_on_D:{D.id}"]["pass"]) and "error" not in g[f"holds_on_D:{D.id}"] and g[f"falsity_D:{D.id}"]["pass"]
               for D, _, _ in Ds)
    g["pass_B"], g["pass_D"], g["pass"] = ok, d_ok, ok and d_ok
    return g


def feedback(g: dict | None, errs: list[str]) -> str:
    out = list(errs)
    if g:
        if not g["holds_on_A"]["pass"]:
            out.append(f"strict check: the condition does not hold on CASE A's facts ({g['holds_on_A'].get('why')})")
        if g["holds_on_B"]["pass"]:
            out.append(f"strict check: the condition also holds on CASE B's facts; it must be false there ({g['holds_on_B'].get('why')})")
        if not g["falsity_B"]["pass"]:
            out.append(f"strict check: would_change item(s) {g['falsity_B'].get('new_failed')} of CASE B now hold; they must be false")
        if not g["critic"]["pass"]:
            out += g["critic"]["problems"] + ([f"(reviewer: {g['critic']['raw'].get('why')})"] if g["critic"]["raw"].get("why") else [])
        for k, v in g.items():
            if k.startswith("holds_on_D:") and v.get("pass"):
                out.append("strict check: the condition holds on a served variant of CASE B whose facts are close to B's; "
                           "it must be false wherever B's change is present")
    return "Rejected:\n- " + "\n- ".join(out) + "\nWrite the condition again (or null with `cannot`). Resend the complete JSON object."


# ------------------------------------------------------------------ one unit
def rewrite_one(store, u: dict, save: bool = True) -> dict:
    from pipeline.perturb.common import complete, model_of, parse_json
    from eval.analysis.backflip_audit import back_items
    from .checks import case_dict
    from .revgates import falsity_gate
    t0 = time.time()
    A, B = store.scenario(u["A"]), store.scenario(u["B"])
    iid = u["back_item"]
    old = item_of(B, iid)
    row = {"P": u["P"], "phi": u["phi"], "xf": u["xf"], "item": iid, "A": A.id, "B": B.id, "split": u["split"],
           "route_i": u["route_i"], "route_i_why": u["route_i_why"], "old": {"if": old.if_, "then": old.then, "why": old.why},
           "ts": now(), "writer": {"role": WRITER_ROLE, "model": model_of(WRITER_ROLE), "prompt": prompt_tag(WRITER_PROMPT)},
           "critic": {"role": CRITIC_ROLE, "model": model_of(CRITIC_ROLE), "prompt": prompt_tag(CRITIC_PROMPT)}}
    Dinfo = []
    for d in u["descendants"]:
        D = store.scenario(d["D"])
        cand = item_of(D, iid)
        if cand is None:
            bi = back_items(store, D.id, A.id)
            cand = item_of(D, bi[0]["id"]) if len(bi) == 1 else None
        Dinfo.append({"D": D.id, "cells": d["cells"], "item": cand.id if cand else None,
                      "verbatim": bool(cand and " ".join(cand.if_.split()) == " ".join(old.if_.split())), "S": D})
    row["descendants"] = [{k: v for k, v in x.items() if k != "S"} for x in Dinfo]
    pre_b = falsity_gate(case_dict(B), lists=("would_change",))
    pre_d = {x["D"]: falsity_gate(case_dict(x["S"]), lists=("would_change",)) for x in Dinfo if x["item"]}
    row["pre_falsity"] = {"B": pre_b.get("failed"), **{k: v.get("failed") for k, v in pre_d.items()}}
    msgs = [{"role": "system", "content": (PROMPTS / WRITER_PROMPT).read_text()},
            {"role": "user", "content": writer_user(store, u, A, B)}]
    log, res = [], None
    for attempt in range(TRIES):
        txt = complete(WRITER_ROLE, msgs, stage="bfrewrite.write")
        rec = {"attempt": attempt + 1}
        try:
            o = parse_json(txt)
        except ValueError as e:
            rec["error"] = str(e)
            log.append(rec)
            msgs += [{"role": "assistant", "content": txt[:6000]}, {"role": "user", "content": f"Rejected: {e}. Resend the JSON object."}]
            continue
        rec["writer"] = o
        if not o.get("if"):
            rec["cannot"] = o.get("cannot")
            log.append(rec)
            res = {"status": "cannot", "cannot": o.get("cannot"), "writer": o}
            break
        errs = code_errors(o, A, B)
        g = None
        if not errs:
            B2 = with_item(B, iid, o["if"], o.get("why") or old.why)
            Ds = [(x["S"], with_item(x["S"], x["item"], o["if"], o.get("why") or old.why), x["item"]) for x in Dinfo if x["item"]]
            g = gates(store, u, A, B2, iid, pre_b, Ds, pre_d)
            rec["gates"] = g
        rec["code_errors"] = errs
        log.append(rec)
        if not errs and g["pass"]:
            res = {"status": "pass", "writer": o, "gates": g, "attempts": attempt + 1}
            break
        msgs += [{"role": "assistant", "content": txt[:6000]}, {"role": "user", "content": feedback(g, errs)}]
    if res is None:
        last = next((r for r in reversed(log) if "gates" in r or r.get("code_errors")), None)
        res = {"status": "fail", "last": last}
    row.update(result={k: v for k, v in res.items() if k != "last"}, last=res.get("last"), log=log,
               seconds=round(time.time() - t0, 1), status=res["status"])
    row["descendants_unfixable"] = [x["D"] for x in Dinfo if not x["item"]]
    if res["status"] == "pass" and save:
        o = res["writer"]
        new = {"if": " ".join(o["if"].split()), "why": " ".join((o.get("why") or old.why).split())}
        rec = {"op": OP, "item": iid, "old": row["old"], "new": new, "basis_a": o.get("basis_a"), "a": A.id,
               "false_in_b": o.get("false_in_b"), "note": o.get("note"), "writer": row["writer"], "critic": row["critic"],
               "gates": {"holds_on_A": res["gates"]["holds_on_A"], "holds_on_B": res["gates"]["holds_on_B"],
                         "falsity_B": res["gates"]["falsity_B"], "critic": res["gates"]["critic"]["raw"]},
               "route_i": {"status": u["route_i"], "why": u["route_i_why"]},
               "audit": {"observation": "O69", "risk": ["R123", "R146"], "unit": {"P": u["P"], "phi": u["phi"], "xf": u["xf"]}},
               "ts": now()}
        saved = [save_version(store, B, iid, new, rec, "flip case")]
        for x in Dinfo:
            if x["item"]:
                r2 = dict(rec, served_descendant_of=B.id, verbatim_before=x["verbatim"],
                          gates_d={"holds_on_D": res["gates"][f"holds_on_D:{x['D']}"], "falsity_D": res["gates"][f"falsity_D:{x['D']}"]})
                saved.append(save_version(store, x["S"], x["item"], new, r2, "served descendant"))
        row["saved"] = saved
    return row


def save_version(store, S, iid: str, new: dict, rec: dict, what: str) -> dict:
    from pipeline.perturb.common import model_of
    nid = next_version(store, S.id)
    S2 = with_item(S, iid, new["if"], new["why"])
    S2.id = S2.case.id = nid
    st = S2.lineage.steps[-1]
    st["backflip_rewrite"] = rec                                 # the flip / permute step keeps its op and delta
    S2.tags = sorted(set(S2.tags) | {"repair:backflip-route-ii", "backflip-rewritten"})
    S2.provenance.authored.append(f"case.flip_conditions.would_change.{iid}")
    S2.provenance.fields[f"case.flip_conditions.would_change.{iid}"] = f"{OP}.{iid}"
    S2.provenance.step(id=f"{OP}.{iid}", operator=OP, model=model_of(WRITER_ROLE), role=WRITER_ROLE,
                       prompt_version=prompt_tag(WRITER_PROMPT),
                       inputs={"from": S.id, "sha": hashlib.sha256(store.scenario_path(S.id).read_bytes()).hexdigest()},
                       params={"critic_role": CRITIC_ROLE, "critic_prompt": prompt_tag(CRITIC_PROMPT), "what": what},
                       ts=now(), notes=f"route (ii) back-flip rewrite of {iid} (R146/R123); was: {rec['old']['if']}"[:900])
    if store.scenario_path(S2).exists():
        raise RuntimeError(f"{nid} exists already")
    path = store.save_scenario(S2)
    append(OUT2 / "versions.jsonl", {"from": S.id, "to": nid, "item": iid, "what": what, "ts": now(), "path": str(path)})
    return {"from": S.id, "to": nid, "what": what}


# ------------------------------------------------------------------ maps for the cells
def route_ii_map() -> dict[str, str]:
    """v1 id (as the source cell files name it) -> route (ii) version, from versions.jsonl (latest wins). The flip's
    rebased @v2 (route i) is mapped through to its @v3."""
    from .backflip_repair_cells import repaired_all
    vm = repaired_all()
    inv = {v: k for k, v in vm.items()}
    out = {}
    for r in jl(OUT2 / "versions.jsonl"):
        src = inv.get(r["from"], r["from"])
        out[src] = r["to"]
    return out


# ------------------------------------------------------------------ commands
def cmd_units(split: str):
    from pipeline.store import Store
    us = build_units(Store(), split)
    OUT2.mkdir(parents=True, exist_ok=True)
    (OUT2 / f"units-{split}.json").write_text(json.dumps(us, indent=1, ensure_ascii=False))
    print(json.dumps({"units": len(us), "by_route_i": dict(Counter(u["route_i"] for u in us)),
                      "by_kind": dict(Counter(u["P_kind"] for u in us)),
                      "descendants": sum(len(u["descendants"]) for u in us),
                      "A_is_v2": sum(1 for u in us if u["A"] != u["P"]), "B_is_rebased": sum(1 for u in us if u["B"] != u["xf"])}, indent=1))


def cmd_rewrite(split: str, ids: str | None, workers: int, save: bool, out_name: str):
    from pipeline.store import Store
    store = Store()
    us = json.loads((OUT2 / f"units-{split}.json").read_text())
    if ids:
        want = [l.strip() for l in Path(ids).read_text().splitlines() if l.strip() and not l.startswith("#")]
        us = [u for u in us if f"{u['xf']}|{u['back_item']}" in want or u["xf"] in want]
    outp = OUT2 / out_name
    done = {(r["xf"], r["item"]) for r in jl(outp)}
    todo = [u for u in us if (u["xf"], u["back_item"]) not in done]
    print(f"{len(todo)} back-flips to rewrite ({'save' if save else 'no save'})", flush=True)

    def one(u):
        try:
            r = rewrite_one(store, u, save=save)
        except Exception as e:                                  # noqa: BLE001
            r = {"xf": u["xf"], "item": u["back_item"], "P": u["P"], "split": split, "status": "error",
                 "error": f"{type(e).__name__}: {e}"[:400], "ts": now()}
        append(outp, r)
        print(u["xf"], u["back_item"], r.get("status"), [s["to"] for s in r.get("saved") or []], flush=True)
        return r
    with ThreadPoolExecutor(workers) as ex:
        list(ex.map(one, todo))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("units")
    s.add_argument("--split", default="train")
    s = sub.add_parser("rewrite")
    s.add_argument("--split", default="train")
    s.add_argument("--ids")
    s.add_argument("--workers", type=int, default=8)
    s.add_argument("--no-save", action="store_true")
    s.add_argument("--out", default="rewrite.jsonl")
    s = sub.add_parser("cells")
    s.add_argument("--split", default="train")
    a = ap.parse_args(argv)
    if a.cmd == "units":
        cmd_units(a.split)
    elif a.cmd == "rewrite":
        cmd_rewrite(a.split, a.ids, a.workers, not a.no_save, a.out)
    else:
        from .backflip_repair_cells import cmd_cells
        cmd_cells(a.split, tag="r69ii")


if __name__ == "__main__":
    main()
