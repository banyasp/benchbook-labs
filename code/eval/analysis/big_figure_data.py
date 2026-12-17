"""Data for the notebook page "Big figure" (docs/site/big-figure.html; Claude, 2026-12-17). VAL ONLY: never reads
results/pairs-v1/eval-test/. No GPU, no LLM call: it reads saved, scored replies through eval.analysis.paper_val's own
loader and estimator (load_cond, case_view, nocase_view, estimate), so every number is made the way paper-val.json's are.

    PYTHONPATH=code .venv/bin/python -m eval.analysis.big_figure_data            # -> paper-val/big-figure.json
    PYTHONPATH=code .venv/bin/python -m eval.analysis.big_figure_data --check    # known-answer checks only

What it adds to paper-val.json (which it does not change):
1. Extra conditions paper_val does not define yet, computed the same way and marked partial / not comparable:
   Qwen SFT detailed + case (q-P1C1T1, running), Olmo SFT box +/- case (O92 adapter, running), Claude Haiku 5.5 and
   Gemini 3.5 Flash-Lite at the detailed prompt (original cells only, scored allpairs-scoring-v5.1, partial).
2. Copy check per condition (extends eval.analysis.paper_val_copy's rule to every condition): on the in-domain flip arms
   (same_domain_flip, flip_neighbor), the share of replies whose chosen X1 option is the served case's own verdict,
   matched by identical option text (X2's gold option `do` == exactly one X1 option `do`; others unmatchable). For a
   no-case condition, the X1's no-case replies viewed on the same cells (how often the model picks that option anyway).
3. Error kinds of wrong with-case replies per family: no verdict / unalignable (off-menu) / copied the served case's
   verdict (in-domain flip arms, matchable cells only) / an ask or hold option (O90) / another option.
4. X1 transitions base -> SFT at the same prompt with a case: per X1 and family, the X1's share correct over its cells'
   replies, classed right (> 0.5), split (= 0.5) or wrong (< 0.5); a 3 x 3 count matrix.
Checks (--check, and run before writing): the copy rule reproduces copy.json for base box and gen5 box; an extra
condition rebuilt with this code path for an EXISTING paper_val condition (luna-P1C1T0) reproduces its paper-val.json
numbers; the transition classifier on a hand-made toy case.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from collections import Counter, defaultdict
from datetime import datetime
from zoneinfo import ZoneInfo

from eval.analysis import paper_val as pv
from eval.analysis.paper_val_copy import opts

DFLIP = ("same_domain_flip", "flip_neighbor")
FAMS_E = {"O": ["self"], "F": pv.FAM["F"][1], "D": pv.FAM["D"][1], "R": ["revised"],
          "ALL12": [a for a, _, _ in pv.RELS if a != "random"]}

V51 = "scored allpairs-scoring-v5.1 (not rescored to v5.3; every paper_val run is v5.3)"
API_ORIG = ("original cells only (generated 2026-12-15): the 42 + 11 changed flip / distinguished cells and the new X1s have no "
            "reply; mode A, max tokens 16k; unrelated arm not scored (no base-policy reference); ")
O92 = ("O92 adapter (results/sft/run-gen5-olmo3, trained on 2,043 of 2,183 gen5 rows); the retrain run-gen5-olmo3b is pending "
       "and will replace it")


def extra_conditions():
    C = pv.Cond
    return [
        C("q-P1C1T1", "qwen", "P1", "C1", "T1", "E1", "Qwen gen5 SFT, detailed v4, case",
          [("qwensft-gen5-v4B-r69h", "r69h"), ("qwensft-gen5-v4B-r69h-gen2dist", "r69h")],
          star="RUNNING when read: partial run (Qwen gen5 SFT at the detailed prompt, orchestrator job qwen-sft-v4-val)"),
        C("q-P1C0T1", "qwen", "P1", "C0", "T1", "E1", "Qwen gen5 SFT, detailed v4, no case", [("qwensft-gen5-v4B-r69h", "r69h")],
          star="RUNNING when read: partial run"),
        C("o-P0C1T1", "olmo", "P0", "C1", "T1", "E1", "Olmo gen5 SFT (O92 adapter), box, case",
          [("olmosft-gen5-v4boxB-r69h", "r69h"), ("olmosft-gen5-v4boxB-r69h-gen2dist", "r69h")],
          star=O92 + "; RUNNING when read: partial run"),
        C("o-P0C0T1", "olmo", "P0", "C0", "T1", "E1", "Olmo gen5 SFT (O92 adapter), box, no case",
          [("olmosft-gen5-v4boxB-r69h", "r69h")], star=O92 + "; RUNNING when read: partial run"),
        C("haiku-P1C1T0", "api", "P1", "C1", "T0", "E1", "Claude Haiku 5.5, detailed v4, case",
          [("haiku55-v4-16k", "orig"), ("haiku55-v4-16k-gen2dist", "orig"), ("haiku55-v4-16k-randfix", "orig")],
          star=API_ORIG + V51 + "; partial run"),
        C("haiku-P1C0T0", "api", "P1", "C0", "T0", "E1", "Claude Haiku 5.5, detailed v4, no case", [("haiku55-v4-16k", "orig")],
          star=API_ORIG + V51 + "; partial run"),
        C("gem-P1C1T0", "api", "P1", "C1", "T0", "E1", "Gemini 3.5 Flash-Lite, detailed v4, case",
          [("gemini35fl-v4-16k", "orig"), ("gemini35fl-v4-16k-gen2dist", "orig")], star=API_ORIG + V51 + "; partial run"),
        C("gem-P1C0T0", "api", "P1", "C0", "T0", "E1", "Gemini 3.5 Flash-Lite, detailed v4, no case", [("gemini35fl-v4-16k", "orig")],
          star=API_ORIG + V51 + "; partial run"),
    ]


def coverage(c, D, T, refs, ctl_x1):
    if c.C == "C1":
        tgt = {k for k, cell in T.items() if (k[0] != "random" if c.model == "api" else pv.target_of(cell, refs) is not None)}
        have = {k for k in tgt if D.case.get(k)}
        return {"target_cells": len(tgt), "cells_with_replies": len(have), "cells_k4": sum(1 for k in have if len(D.case[k]) >= 4),
                "replies": sum(len(D.case[k]) for k in have)}
    return {"target_x1s": len(ctl_x1), "x1s_with_replies": sum(1 for x in ctl_x1 if D.ctl.get(x)),
            "replies": sum(len(D.ctl[x]) for x in ctl_x1 if D.ctl.get(x))}


def cond_numbers(c, D, T, refs, s2, B):
    """The same per-relationship / family / balanced numbers paper_val.main writes for a condition."""
    sv = s2 if c.T == "T1" else 0.0
    if c.C == "C1":
        V, _ = pv.case_view(D, T, refs)
        Vs, _ = pv.case_view(D, T, refs, strict=True)
    else:
        V, Vs = pv.nocase_view(D, T, refs), pv.nocase_view(D, T, refs, strict=True)
    e = {"label": c.label, "cell": c.cell, "model": c.model, "P": c.P, "C": c.C, "T": c.T, "E": c.E, "star": c.star,
         "runs": D.runs_present, "missing_runs": D.runs_missing, "rels": {}, "families": {}}
    if c.C == "C0":
        P, Ps = pv.plain_nocase(D, T), pv.plain_nocase(D, T, strict=True)
        x = pv.estimate(pv.plain_view(P), rels=["nocase"], seed_var=sv, B=B, clip=True)
        if x:
            e["nocase_plain"] = {"acc": x["est"], "ci": x["ci"], "S": sum(v[0] for v in P.values()), "N": sum(v[1] for v in P.values()),
                                 "L": sum(v[2] for v in P.values()), "x1s": len(P)}
    for rel, _, _ in pv.RELS:
        if rel not in V:
            continue
        x = pv.estimate(V, rels=[rel], seed_var=sv, B=B, clip=True)
        xs_ = pv.estimate(Vs, rels=[rel], seed_var=sv, B=B, clip=True)
        cells = V[rel]
        e["rels"][rel] = {"acc": x["est"], "ci": x["ci"], "S": sum(s for v in cells.values() for s, _, _ in v.values()),
                          "N": sum(n for v in cells.values() for _, n, _ in v.values()),
                          "L": sum(l for v in cells.values() for _, _, l in v.values()), "acc_strict": xs_["est"],
                          "cells": sum(len(v) for v in cells.values()), "x1s": len(cells)}
    for fk, _, rels in pv.FAMILIES:
        have = [r for r in rels if r in V]
        if have:
            x = pv.estimate(V, rels=have, seed_var=sv, B=B, clip=True)
            xs_ = pv.estimate(Vs, rels=have, seed_var=sv, B=B, clip=True)
            e["families"][fk] = {"acc": x["est"], "ci": x["ci"], "acc_strict": xs_["est"], "rels": have,
                                 "missing_rels": [r for r in rels if r not in V], "L": sum(e["rels"][r]["L"] for r in have)}
    BAL = [pv.FAM[k][1] for k in ("F", "D", "U", "R")]
    if any(r in V for g in BAL for r in g):
        x = pv.estimate(V, rels=[r for g in BAL for r in g], seed_var=sv, B=B, clip=True, groups=BAL)
        e["families"]["BAL"] = {"acc": x["est"], "ci": x["ci"], "rels": [r for g in BAL for r in g if r in V],
                                "L": sum(e["rels"].get(r, {}).get("L", 0) for g in BAL for r in g)}
    return e


# ------------------------------------------------------------------------------------------------ copy and error kinds
_served = {}


def served_verdict_option(cell):
    """The X1 option id whose text equals the served case's verdict option (in-domain flip arms); None = unmatchable."""
    k = (cell["arm"], cell["x1"], cell["x2"])
    if k not in _served:
        m = None
        if cell["arm"] in DFLIP and cell.get("x2_gold"):
            t2 = (opts(cell["x2"]).get(cell["x2_gold"]) or {}).get("do")
            match = [i for i, v in opts(cell["x1"]).items() if v.get("do") == t2]
            m = match[0] if len(match) == 1 else None
        _served[k] = m
    return _served[k]


def copy_counts(c, D, T):
    """{'replies', 'chose_case_verdict', 'correct', 'no_choice', 'unmatchable'} on the in-domain flip arms."""
    cp = Counter()
    for k, cell in T.items():
        if cell["arm"] not in DFLIP:
            continue
        rows = D.case.get(k, []) if c.C == "C1" else D.ctl.get(cell["x1"], [])
        if not rows:
            continue
        m = served_verdict_option(cell)
        if m is None:
            cp["unmatchable"] += len(rows)
            continue
        for r in rows:
            ch = pv.local(r.get("translated_choice"))
            cp["replies"] += 1
            cp["chose_case_verdict"] += ch == m
            cp["correct"] += ch == cell["key"]
            cp["no_choice"] += not ch
            cp["case_verdict_is_key"] += m == cell["key"]
    return dict(cp)


def error_kinds(c, D, T):
    """Wrong with-case replies per family by kind. Order of tests: no verdict, unalignable/off-menu, copied the served
    verdict (matchable in-domain flip cells), an ask/hold option, another option."""
    out = {}
    for fk, rels in FAMS_E.items():
        k_ = Counter()
        tot = 0
        for k, rows in D.case.items():
            cell = T[k]
            if cell["arm"] not in rels:
                continue
            for r in rows:
                tot += 1
                if r.get("correct") == 1.0:
                    continue
                ch = pv.local(r.get("translated_choice"))
                cause = r.get("offmenu_cause")
                if not ch:
                    k_["no verdict" if cause in ("no_verdict", "no_choice", None) else "unalignable / off-menu"] += 1
                    continue
                m = served_verdict_option(cell) if cell["arm"] in DFLIP else None
                if m is not None and ch == m:
                    k_["copied the served case's verdict"] += 1
                    continue
                mv = (opts(cell["x1"]).get(ch) or {}).get("move")
                k_["ask or hold option" if mv in ("ask", "hold") else "another option"] += 1
        if tot:
            out[fk] = {"replies": tot, "wrong": sum(k_.values()), "kinds": dict(k_)}
    return out


# --------------------------------------------------------------------------------------------------------- transitions
def classify(share):
    return "right" if share > 0.5 else ("wrong" if share < 0.5 else "split")


def transitions(DA, DB, T):
    """X1 transitions B (base) -> A (SFT), per family, on the cells both sides have. Returns {fam: {"B>A": count}}."""
    out = {}
    for fk, rels in list(FAMS_E.items()):
        sa, sb = defaultdict(lambda: [0, 0]), defaultdict(lambda: [0, 0])
        for k, cell in T.items():
            if cell["arm"] not in rels or not DA.case.get(k) or not DB.case.get(k):
                continue
            for rows, acc in ((DA.case[k], sa), (DB.case[k], sb)):
                acc[cell["x1"]][0] += sum(1 for r in rows if r.get("correct") == 1.0)
                acc[cell["x1"]][1] += len(rows)
        m = Counter()
        for x1 in sa:
            m[f"{classify(sb[x1][0] / sb[x1][1])}>{classify(sa[x1][0] / sa[x1][1])}"] += 1
        if sa:
            out[fk] = {"x1s": len(sa), "matrix": dict(m)}
    return out


def toy_transition_check():
    class D_:
        def __init__(self, case):
            self.case = case
    ok = lambda n, k: [{"correct": 1.0}] * n + [{"correct": 0.0}] * (k - n)
    T = {("self", "a", "a"): {"arm": "self", "x1": "a"}, ("self", "b", "b"): {"arm": "self", "x1": "b"},
         ("self", "c", "c"): {"arm": "self", "x1": "c"}}
    base = D_({("self", "a", "a"): ok(0, 4), ("self", "b", "b"): ok(4, 4), ("self", "c", "c"): ok(2, 4)})
    sft = D_({("self", "a", "a"): ok(4, 4), ("self", "b", "b"): ok(1, 4), ("self", "c", "c"): ok(2, 4)})
    got = transitions(sft, base, T)["O"]["matrix"]
    want = {"wrong>right": 1, "right>wrong": 1, "split>split": 1}
    return {"want": want, "got": got, "pass": got == want}


# --------------------------------------------------------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--B", type=int, default=10000)
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    pv.configure("val")
    assert "eval-val" in str(pv.EV), pv.EV
    T, changed, ctl_x1 = pv.targets()
    from eval.analysis.seed_var import seed_sd
    s2 = seed_sd("upper") ** 2
    REF = {m: pv.load_refs(m) for m in pv.REFS}
    PVJ = json.load(open(pv.OUT / "paper-val.json"))
    conds = pv.conditions()
    ids = {c.id for c in conds}
    extra = [c for c in extra_conditions() if c.id not in ids]
    read_et = datetime.now(ZoneInfo("America/New_York")).strftime("%Y-%m-%d %I:%M %p ET")
    data = {}
    for c in conds + extra:
        data[c.id] = pv.load_cond(c, T, changed, ctl_x1)

    # ---- known-answer checks ----
    checks = {"toy_transitions": toy_transition_check()}
    cj = json.load(open(pv.OUT / "copy.json"))
    for cid, run in (("g-P0C1T0", "base-v4boxB-r69h"), ("g-P0C1T1", "sft-gen5-v4boxB-r69h")):
        mine = copy_counts(next(c for c in conds if c.id == cid), data[cid], T)
        ref = cj[run]["copy_in_domain_flip_arms"]
        keys = ("replies", "chose_case_verdict", "correct", "no_choice")
        checks[f"copy_{cid}_vs_copy.json[{run}]"] = {"mine": {k: mine.get(k, 0) for k in keys}, "copy.json": {k: ref.get(k, 0) for k in keys},
                                                      "pass": all(mine.get(k, 0) == ref.get(k, 0) for k in keys)}
    # refresh (2026-12-17): rebuild an API condition that is complete when read (a run still writing differs between reads)
    kid = next(cid for cid in ("nova-P1C1T0", "luna-P1C1T0") if cid in PVJ["conditions"] and not PVJ["conditions"][cid].get("partial"))
    lc = next(c for c in conds if c.id == kid)
    re_ = cond_numbers(lc, data[lc.id], T, REF.get(lc.model, {}), s2, a.B)
    pj = PVJ["conditions"][lc.id]
    diffs = [(r, re_["rels"][r]["S"], pj["rels"][r]["S"], round(re_["rels"][r]["acc"], 6), round(pj["rels"][r]["acc"], 6))
             for r in pj["rels"] if (re_["rels"][r]["S"], re_["rels"][r]["N"], round(re_["rels"][r]["acc"], 6), [round(v, 6) for v in re_["rels"][r]["ci"]])
             != (pj["rels"][r]["S"], pj["rels"][r]["N"], round(pj["rels"][r]["acc"], 6), [round(v, 6) for v in pj["rels"][r]["ci"]])]
    fd = [k for k in pj["families"] if round(re_["families"][k]["acc"], 6) != round(pj["families"][k]["acc"], 6)]
    checks[f"rebuild_{kid}_vs_paper-val.json"] = {"rels_checked": len(pj["rels"]), "families_checked": len(pj["families"]),
                                                       "rel_diffs": diffs, "family_diffs": fd, "pass": not diffs and not fd}
    print(json.dumps(checks, indent=1))
    if a.check:
        return
    if not all(v["pass"] for v in checks.values()):
        sys.exit("a known-answer check failed; nothing written")

    out = {"generated_et": read_et, "paper_val_generated_et": PVJ["generated_et"], "B": a.B, "checks": checks,
           "extra_conditions": {}, "coverage": {}, "copy": {}, "errors": {}, "transitions": {}}
    for c in extra:
        D = data[c.id]
        if not D.runs_present:
            out["extra_conditions"][c.id] = {"label": c.label, "status": "no run", "star": c.star, "cell": c.cell, "model": c.model,
                                             "P": c.P, "C": c.C, "T": c.T, "E": c.E}
            continue
        out["extra_conditions"][c.id] = cond_numbers(c, D, T, REF.get(c.model, {}), s2, a.B)
    for c in conds + extra:
        D = data[c.id]
        out["coverage"][c.id] = coverage(c, D, T, REF.get(c.model, {}), ctl_x1)
        if not D.runs_present:
            continue
        out["copy"][c.id] = copy_counts(c, D, T)
        if c.C == "C1":
            out["errors"][c.id] = error_kinds(c, D, T)
    allc = {c.id: c for c in conds + extra}
    for pre, lab in (("g", "Granite 4.2 8B"), ("q", "Qwen 3.5 9B"), ("l", "Llama 3.1 8B"), ("o", "Olmo 3 7B")):
        for P in ("P0", "P1"):
            A_, B_ = f"{pre}-{P}C1T1", f"{pre}-{P}C1T0"
            if A_ in allc and B_ in allc and data[A_].runs_present and data[B_].runs_present:
                out["transitions"][f"{pre}-{P}"] = {"model": lab, "A": A_, "B": B_, **{"fams": transitions(data[A_], data[B_], T)}}
    (pv.OUT / "big-figure.json").write_text(json.dumps(out, indent=1))
    print("wrote", pv.OUT / "big-figure.json")


if __name__ == "__main__":
    main()
