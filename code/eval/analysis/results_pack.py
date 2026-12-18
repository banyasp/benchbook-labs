"""Results pack: every analysis behind docs/paper/RESULTS-PACK-20261218.md and docs/site/results-pack.html (Claude subagent,
2026-12-18; Peter is writing the paper's results section). Extends eval.analysis.granite_findings (M86) to every model.

Reads the flat reply tables written by eval.analysis.results_pack_load (replies-<model>-<split>.jsonl) and the saved
declared outputs (paper-test-2n*.json, paper-val.json, docs/site/xdata/grid/{val,test}.json). Writes
    results/pairs-v1/analysis/results-pack/results-pack.json     every number (data dir; not committed)
    docs/site/xdata/results-pack/results-pack.json                the same, for the page (committed)

    PYTHONPATH=code .venv/bin/python -m eval.analysis.results_pack [--B 10000]

Models: Granite, Qwen, Llama (test only once its declared JSON exists, else val only), Olmo (VAL ONLY). TEST numbers built
from replies are POST-HOC EXPLORATORY except where copied from a declared JSON (the replication table). Intervals:
paper_val.estimate (95% percentile X1-cluster bootstrap, seed 0; T1 sides add the seed term; categories macro over
relationships), so per-relationship and per-category accuracies equal the declared JSONs (checked in `checks.reproduce`).
New statistics (group differences, chance, copy rates) are tested on known answers in eval.analysis.results_pack_check.
No LLM, no GPU.
"""
from __future__ import annotations

import argparse
import json
import math
from collections import Counter, defaultdict
from datetime import datetime
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

from eval.analysis import granite_findings as gf
from eval.analysis import paper_val as pv
from eval.analysis import results_pack_common as rc

ROOT = rc.ROOT
RELS = gf.RELS
RLAB = gf.RLAB
FAMS = gf.FAMS
FAM_RELS = gf.FAM_RELS
BALG = [FAM_RELS[k] for k in ("F", "D", "U", "R")]
S2 = gf.S2
GROUPS = {  # cross-domain vs in-domain relationship groups
    "F_in": ["neighbor", "noflip"], "F_cross": ["transfer", "xd_neighbor", "xd_noflip"],
    "D_in": ["same_domain_flip", "flip_neighbor"], "D_cross": ["transfer_flip"],
}


def load(model, split):
    d = pd.read_json(rc.DATA / f"replies-{model}-{split}.jsonl", lines=True)
    c = d[d.C == "C1"].copy()
    c["cp"] = (c.choice == c.copy_tgt) & c.copy_tgt.notna()
    c["kind"] = np.select([c.ok == 1, c.choice.isna(), c.cp], ["correct", "none", "copy"], "other")
    c["lab"] = c.relation.map(gf.norm_rel)
    c["nopt"] = np.where(c.n_options >= 3, "3+", "2")
    n = d[d.C == "C0"].copy()
    return c, n


def sv(ad):
    return S2 if ad else 0.0


def bal(V, ad, B):
    have = [[r for r in g if r in V] for g in BALG]
    have = [g for g in have if g]
    if not have:
        return None
    x = pv.estimate(V, rels=[r for g in have for r in g], seed_var=sv(ad), B=B, clip=True, groups=have)
    return {"est": round(x["est"], 3), "ci": [round(v, 3) for v in x["ci"]]}


def chance(c):
    """Chance accuracy if a reply picked uniformly among X1's options: per relationship the mean of 1/n_options over
    cells (every cell has k = 4 replies, so cell and reply weighting agree), categories macro over relationships."""
    cells = c.drop_duplicates(["arm", "x1", "x2"])
    per = {r: float(cells[cells.arm == r].chance.mean()) * 100 for r in RELS if (cells.arm == r).any()}
    fam = {fk: float(np.mean([per[r] for r in FAM_RELS[fk] if r in per])) for fk, _ in FAMS
           if any(r in per for r in FAM_RELS[fk])}
    fam["BAL"] = float(np.mean([np.mean([per[r] for r in g if r in per]) for g in BALG if any(r in per for r in g)]))
    nopt = {r: dict(Counter(cells[cells.arm == r].n_options.astype(int))) for r in per}
    return {"rels": per, "fams": fam, "n_options": nopt}


def accuracy(c, n, model, split, B):
    """Per candidate: per relationship and category accuracy (with case), the candidate's own no-case replies viewed on
    the same cells, and the grey baseline (untrained, no case, short prompt, no equities list where run)."""
    cand = rc.cands(model, split)
    out = gf.per_rel(c, n, cand, B)
    for k, code, lab, cc, nc, ad in cand:
        if k not in out:
            continue
        cr = c[c.cond == cc]
        out[k]["fams"]["BAL"] = bal(gf.view(cr, cr.ok == 1), ad, B)
        out[k]["fams_strict"] = {fk: gf.est(gf.view(cr, cr.ok_strict == 1), FAM_RELS[fk], "T1" if ad else "T0", B)
                                 for fk, _ in FAMS}
        out[k]["loose_n"] = int(cr.loose.sum())
        nr = n[n.cond == nc]
        if not nr.empty:
            cells = c.drop_duplicates(["arm", "x1", "x2"])[["arm", "x1", "x2", "tgt"]]
            out[k]["nc_fams"]["BAL"] = bal(gf.nocase_cell_view(nr, cells), ad, B)
    bid, blab = rc.baseline(model, split)
    nb = n[n.cond == bid]
    base = None
    if not nb.empty:
        cells = c.drop_duplicates(["arm", "x1", "x2"])[["arm", "x1", "x2", "tgt"]]
        Vn = gf.nocase_cell_view(nb, cells)
        base = {"cond": bid, "label": blab, "rels": {}, "fams": {}}
        for r in RELS:
            x = gf.est(Vn, [r], "T0", B)
            if x:
                base["rels"][r] = x
        for fk, _ in FAMS:
            x = gf.est(Vn, FAM_RELS[fk], "T0", B)
            if x:
                base["fams"][fk] = x
        base["fams"]["BAL"] = bal(Vn, None, B)
        P = {x1: (float(g.ok.sum()), float(len(g)), 0) for x1, g in nb.groupby("x1")}
        pe = pv.estimate(pv.plain_view(P), rels=["nocase"], B=B, clip=True)
        base["nocase_plain"] = {"est": round(pe["est"], 3), "ci": [round(v, 3) for v in pe["ci"]], "S": int(nb.ok.sum()),
                                "N": int(len(nb))}
    return {"cands": out, "baseline": base, "chance": chance(c)}


def group_diff(V, ga, gb, B, seed=0, seed_var=0.0):
    """macro(ga) − macro(gb) of per-relationship ratio accuracies on one view, one X1 resample shared by both groups
    (paired at X1 level when groups share X1s; independent when they do not). Known-answer test: results_pack_check."""
    xs = sorted({x for r in ga + gb for x in V.get(r, {})})
    if not xs:
        return None
    xi = {x: i for i, x in enumerate(xs)}
    W, rng = pv._draws(len(xs), B, seed)

    def macro(g):
        pts, dr = [], []
        for r in g:
            if r not in V:
                continue
            S, N = np.zeros(len(xs)), np.zeros(len(xs))
            for x1, cells in V[r].items():
                for _, (s, n_, _) in cells.items():
                    S[xi[x1]] += s
                    N[xi[x1]] += n_
            if N.sum() == 0:
                continue
            pts.append(S.sum() / N.sum())
            with np.errstate(invalid="ignore", divide="ignore"):
                dr.append((W @ S) / (W @ N))
        if not pts:
            return None, None
        return float(np.mean(pts)), np.nanmean(np.stack(dr), axis=0)

    a, da = macro(ga)
    b, db = macro(gb)
    if a is None or b is None:
        return None
    d = da - db
    if seed_var:
        d = d + rng.normal(0, math.sqrt(2 * seed_var), B)
    q = lambda v: [round(100 * float(np.nanquantile(v, .025)), 3), round(100 * float(np.nanquantile(v, .975)), 3)]
    p = min(1.0, 2 * min((np.sum(d <= 0) + 1) / (B + 1), (np.sum(d >= 0) + 1) / (B + 1)))
    return {"a": round(100 * a, 3), "b": round(100 * b, 3), "diff": round(100 * (a - b), 3), "ci": q(d), "p_two": round(float(p), 4)}


def robustness(c, model, split, B):
    """Held-out domain vs in-domain X1s, 2 vs 3+ options, cross-domain vs in-domain relationships, per candidate and
    category. Strata differences: group_diff on a view whose arms carry the stratum."""
    out = {"held_out": {}, "milop": {}, "options": {}, "cross": {}, "counts": {}}
    for k, code, lab, cc, nc, ad in rc.cands(model, split):
        cr = c[c.cond == cc]
        if cr.empty:
            continue
        cr = cr.assign(milop=cr.x1_domain.eq("military-operational"))
        for sname, col, (va, vb) in (("held_out", "held_out", (True, False)), ("milop", "milop", (True, False)),
                                     ("options", "nopt", ("3+", "2"))):
            s = cr[cr[col].isin([va, vb])].copy()
            s["arm"] = s.arm + "|" + s[col].astype(str)
            V = gf.view(s, s.ok == 1)
            for fk in ("O", "F", "D", "U", "R"):
                ga = [f"{r}|{va}" for r in FAM_RELS[fk]]
                gb = [f"{r}|{vb}" for r in FAM_RELS[fk]]
                x = group_diff(V, ga, gb, B)
                if x:
                    x["n_a"] = int(cr[(cr[col] == va) & cr.fam.eq(fk)].shape[0])
                    x["n_b"] = int(cr[(cr[col] == vb) & cr.fam.eq(fk)].shape[0])
                    x["x1_a"] = int(cr[(cr[col] == va) & cr.fam.eq(fk)].x1.nunique())
                    x["x1_b"] = int(cr[(cr[col] == vb) & cr.fam.eq(fk)].x1.nunique())
                out[sname][f"{k}|{fk}"] = x
        V = gf.view(cr, cr.ok == 1)
        for fk in ("F", "D"):
            x = group_diff(V, GROUPS[f"{fk}_cross"], GROUPS[f"{fk}_in"], B)
            out["cross"][f"{k}|{fk}"] = x
    cells = c.drop_duplicates(["arm", "x1", "x2"])
    out["counts"] = {"held_out_x1s": int(cells[cells.held_out == True].x1.nunique()),   # noqa: E712
                     "in_domain_x1s": int(cells[cells.held_out == False].x1.nunique()),   # noqa: E712
                     "held_out_cells": int((cells.held_out == True).sum()),   # noqa: E712
                     "cells_2opt": int((cells.nopt == "2").sum()), "cells_3plus": int((cells.nopt == "3+").sum()),
                     "held_out_domains": sorted({str(x) for x in cells[cells.held_out == True].x1_domain.unique()}),   # noqa: E712
                     "milop_x1s": int(cells[cells.x1_domain == "military-operational"].x1.nunique()),
                     "held_out_not_milop_x1s": int(cells[(cells.held_out == True) & (cells.x1_domain != "military-operational")].x1.nunique())}   # noqa: E712
    return out


def parse_effects(c, n, model, split, B):
    """Parse path shares per condition (direct / verdict read from the reasoning block / course fallback on an unparsed
    list / course fallback on an omitted list (loosened) / no readable choice), and the H1 and H4 prompt effects split into
    readable share and accuracy among readable replies."""
    out = {"paths": {}, "decomp": {}}
    for cid, g in pd.concat([c, n]).groupby("cond"):
        vc = g.parse.value_counts()
        out["paths"][cid] = {"n": int(len(g)), **{p: int(vc.get(p, 0)) for p in
                             ("direct", "reasoning_block", "fallback_unparsed", "fallback_omitted", "none")},
                             "acc": round(100 * float(g.ok.mean()), 2), "acc_strict": round(100 * float(g.ok_strict.mean()), 2),
                             "length_stop": int((g.finish == "length").sum())}
    p = rc.PRE[model]
    pairs = {"H4": (f"{p}-P1C1T0", f"{p}-P0C1T0"), "H6": (f"{p}-P1tC1T1", f"{p}-PminC1T1"),
             "H5": (f"{p}-PminC1T1", f"{p}-P1C1T0"),
             "TRAIN_vs_T0P0": (f"{p}-PminC1T1", f"{p}-P0C1T0")}   # post hoc: trained vs untrained short prompt (every model)
    conds = set(c.cond)
    for h, (A, Bc) in pairs.items():
        if A in conds and Bc in conds:
            TA = "T1" if "T1" in A else "T0"
            TB = "T1" if "T1" in Bc else "T0"
            # seed term as paper_val.seed_var_pair: one sigma^2 per distinct trained adapter (H6 compares two adapters)
            seedv = 0.0 if TA == TB == "T0" else (2 * S2 if h == "H6" else S2)
            out["decomp"][h] = gf.readable_decomp(c, A, Bc, [f for f, _ in FAMS], B, TA, TB, seedv)
            out["decomp"][h]["_pair"] = [A, Bc]
    # H1: no case, detailed minus short prompt (plain, vs X1 key), split the same way
    A, Bc = f"{p}-P1C0T0", f"{p}-P0C0T0"
    nA, nB = n[n.cond == A], n[n.cond == Bc]
    if not nA.empty and not nB.empty:
        def pl(d, num, den=None):
            P = {}
            for x1, g in d.groupby("x1"):
                nn = float(den(g).sum()) if den else float(len(g))
                if nn > 0:
                    P[x1] = (float(num(g).sum()), nn, 0)
            return pv.plain_view(P)
        row = {}
        for nm, num, den in (("acc", lambda g: g.ok == 1, None), ("acc_strict", lambda g: g.ok_strict == 1, None),
                             ("readable", lambda g: g.choice.notna(), None),
                             ("readable_strict", lambda g: g.choice.notna() & ~g.loose, None),
                             ("acc_readable", lambda g: g.ok == 1, lambda g: g.choice.notna())):
            x = pv.estimate(pl(nA, num, den), pl(nB, num, den), rels=["nocase"], mode="cells", B=B)
            row[nm] = {"diff": round(x["est"], 3), "ci": [round(v, 3) for v in x["ci"]], "p_two": round(x["p_two"], 4),
                       "a": round(100 * float((num(nA)[den(nA)] if den else num(nA)).mean()), 2),
                       "b": round(100 * float((num(nB)[den(nB)] if den else num(nB)).mean()), 2)}
        row["_pair"] = [A, Bc]
        out["decomp"]["H1"] = {"NC": row}
    return out


def copying(c, model, split, B):
    cand = rc.cands(model, split)
    out = gf.copying(c, cand, B)
    # copy share among should-depart replies that HAVE a readable choice (removes the parse-failure share)
    for k, code, lab, cc, nc, ad in cand:
        cr = c[(c.cond == cc) & (c.fam == "D") & c.choice.notna()]
        if cr.empty or k not in out:
            continue
        x = gf.est(gf.view(cr, cr.cp), FAM_RELS["D"], "T1" if ad else "T0", B)
        out[k]["copy_given_readable"] = x
        # 2-option cells: every wrong readable choice IS the served verdict (identity; checked)
        w2 = cr[(cr.nopt == "2") & (cr.ok == 0)]
        out[k]["two_opt_wrong_is_copy"] = [int(w2.cp.sum()), int(len(w2))]
        # follow-type cells, for contrast: picks the served verdict (= key there)
        out[k]["by_rel_copy"] = {r: round(100 * float(cr[cr.arm == r].cp.mean()), 2) for r in FAM_RELS["D"]
                                 if (cr.arm == r).any()}
    return out


def val_test(model):
    """Per candidate x relationship: val and test accuracy, whether test falls inside val's 95% CI; correlation."""
    V = json.load(open(rc.VAL_JSON))
    if not rc.DECLARED[model].exists():
        return None
    T = json.load(open(rc.DECLARED[model]))
    rows = []
    for k, code, lab, cc, nc, ad in rc.cands(model, "test"):
        for cond, kind in ((cc, "case"), (nc, "nocase")):
            vc, tc = V["conditions"].get(cond), T["conditions"].get(cond)
            if not vc or not tc:
                continue
            for r in RELS:
                if r in vc["rels"] and r in tc["rels"]:
                    a, b = vc["rels"][r], tc["rels"][r]
                    rows.append({"cand": k, "cond": cond, "kind": kind, "rel": r, "val": round(a["acc"], 2),
                                 "val_ci": [round(q, 2) for q in a["ci"]], "test": round(b["acc"], 2),
                                 "test_ci": [round(q, 2) for q in b["ci"]], "val_n": a["N"], "test_n": b["N"],
                                 "inside": a["ci"][0] <= b["acc"] <= a["ci"][1],
                                 "overlap": not (a["ci"][1] < b["ci"][0] or b["ci"][1] < a["ci"][0])})
    if not rows:
        return None
    arr = np.array([[x["val"], x["test"]] for x in rows if x["kind"] == "case"])
    case = [x for x in rows if x["kind"] == "case"]
    return {"rows": rows, "r_case": round(float(np.corrcoef(arr.T)[0, 1]), 3),
            "mean_abs_gap_case": round(float(np.mean(np.abs(arr[:, 0] - arr[:, 1]))), 2),
            "inside_case": sum(x["inside"] for x in case), "overlap_case": sum(x["overlap"] for x in case), "n_case": len(case),
            "worst": sorted(case, key=lambda x: -abs(x["val"] - x["test"]))[:6]}


def replication():
    """The 16 declared contrasts x {Granite (Holm), Qwen, Llama (uncorrected)} from the saved declared JSONs, verdicts by
    the M89 rule (qwen_test_tables.verdict). Val beside, from paper-val.json."""
    G = json.load(open(rc.DECLARED["granite"]))
    V = json.load(open(rc.VAL_JSON))
    rep = {"granite_generated": G["generated_et"], "val_generated": V["generated_et"], "rows": []}
    other = {}
    for m, lab in (("qwen", "Qwen 3.5 9B"), ("llama", "Llama 3.1 8B")):
        if rc.DECLARED[m].exists():
            J = json.load(open(rc.DECLARED[m]))
            other[m] = J["contrasts_repl"][lab]
            rep[f"{m}_generated"] = J["generated_et"]
        else:
            other[m] = None

    def verdict(g, q):
        if q is None:
            return "pending (no declared read yet)"
        if q.get("status"):
            return "not tested"
        gs = g.get("p_holm", 1) < 0.05
        qs = q["p_declared"] < 0.05
        same = (g["est"] > 0) == (q["est"] > 0)
        if gs and qs:
            return "replicates" if same else "reversed"
        if gs:
            return "does not replicate"
        return "replication model only" if qs else "agrees: no effect"

    def pick(x):
        if not x or x.get("status"):
            return None
        return {"est": round(x["est"], 2), "ci": [round(v, 2) for v in x["ci"]], "p": x["p_declared"],
                "est_strict": round(x.get("est_strict", x["est"]), 2), "ci_strict": [round(v, 2) for v in x.get("ci_strict", x["ci"])],
                "x1s": x.get("x1s"), "A": x.get("A"), "B": x.get("B"), "star": x.get("star", "")}

    for hid, g in G["contrasts"].items():
        row = {"id": hid, "text": g["text"], "family": g["family"], "direction": g["direction"],
               "granite": {**pick(g), "p_holm": g["p_holm"]}}
        for m in ("qwen", "llama"):
            q = (other[m] or {}).get(hid) if other[m] is not None else None
            row[m] = pick(q)
            row[f"{m}_verdict"] = verdict(g, q if other[m] is not None else None)
        vv = {"granite": V["contrasts"].get(hid)}
        for m, lab in (("qwen", "Qwen 3.5 9B"), ("llama", "Llama 3.1 8B"), ("olmo", "Olmo 3 7B")):
            vv[m] = V["contrasts_repl"][lab].get(hid)
        row["val"] = {m: pick(x) for m, x in vv.items()}
        rep["rows"].append(row)
    cnt = {m: dict(Counter(r[f"{m}_verdict"] for r in rep["rows"])) for m in ("qwen", "llama")}
    rep["counts"] = cnt
    return rep


def leakage(model_splits):
    """Do test scenarios appear in any training row? Role-aware: (a) test X1s, (b) the served X2s of test cells other than
    unrelated, (c) the served X2s of unrelated test cells (by design a train-split anchor, so that no eval scenario appears in
    a training prompt; so (c) is EXPECTED to overlap). Checked by scenario id, by scenario family (the split unit), and by
    verbatim 40-character fact prefixes of the scenario's case in the Granite gen5 training prompts (positive control: the
    same probe on scenarios served in training must hit). Training rows: the gen5 SFT sets of every model."""
    files = {"granite gen5": ROOT / "results/sft/gen5/sft.jsonl", "qwen gen5": ROOT / "results/sft/gen5-qwen35/sft.jsonl",
             "llama gen5": ROOT / "results/sft/gen5-llama31/sft.jsonl"}
    for f in sorted((ROOT / "results/sft").glob("gen5-olmo3b*/sft.jsonl")) + sorted((ROOT / "results/sft").glob("gen5-*-p1/sft.jsonl")):
        files[f.parent.name] = f
    test_cells = []
    for f in pv.TEST_CELLS_2N.values():
        test_cells += [c for c in json.load(open(f)) if c.get("in_set") is not False]
    roles = {"x1": {c["x1"] for c in test_cells}, "x2_not_unrelated": {c["x2"] for c in test_cells if c["arm"] != "random"},
             "x2_unrelated": {c["x2"] for c in test_cells if c["arm"] == "random"}}
    from pipeline.store import Store
    st = Store()
    famc = {}

    def famof(x):
        if x not in famc:
            try:
                famc[x] = st.scenario(x).family
            except Exception:                                   # noqa: BLE001
                famc[x] = None
        return famc[x]

    out = {"test_cells": len(test_cells), "roles": {k: len(v) for k, v in roles.items()}, "files": {}}
    train_ids, prompts = set(), []
    for name, f in files.items():
        if not f.exists():
            continue
        ids, n = set(), 0
        for line in open(f):
            r = json.loads(line)
            n += 1
            ids |= {r.get("x1"), r.get("x2")}
            if name == "granite gen5":
                prompts.append(r.get("prompt") if isinstance(r.get("prompt"), str) else json.dumps(r.get("messages")))
        ids.discard(None)
        train_ids |= ids
        out["files"][name] = {"rows": n, "scenarios": len(ids), **{f"overlap_{k}": len(ids & v) for k, v in roles.items()}}
    train_fams = {famof(x) for x in train_ids} - {None}
    out["family_overlap"] = {k: sorted({famof(x) for x in v} & train_fams) for k, v in roles.items()}
    out["family_overlap_n"] = {k: len(v) for k, v in out["family_overlap"].items()}
    out["unrelated_cells_serving_a_training_scenario"] = sum(1 for c in test_cells if c["arm"] == "random" and c["x2"] in train_ids)
    out["unrelated_cells"] = sum(1 for c in test_cells if c["arm"] == "random")
    blob = "\n".join(p for p in prompts if p)

    def probe(xs):
        hits, probes, hit_s = 0, 0, set()
        for x in sorted(xs):
            try:
                facts = st.scenario(x).case.facts
            except Exception:                                   # noqa: BLE001
                continue
            for fv in facts:
                t = getattr(fv, "fact", None)
                if not t or len(t) < 40:
                    continue
                t = t[:40]
                if "'" in t or '"' in t or "\\" in t or ":" in t:      # YAML may quote/escape these: skip
                    continue
                probes += 1
                if t in blob:
                    hits += 1
                    hit_s.add(x)
        return {"probes": probes, "hits": hits, "scenarios_hit": len(hit_s), "examples": sorted(hit_s)[:8]}

    out["fact_text"] = {"x1": probe(roles["x1"]), "x2_not_unrelated": probe(roles["x2_not_unrelated"])}
    served = sorted({json.loads(l).get("x2") for l in open(files["granite gen5"])} - {None})[:40]
    out["positive_control"] = probe(served)
    return out


def part(m, split, B):
    """One (model, split) block, written to parts/<model>-<split>.json (run in parallel; merged by main)."""
    pv.configure(split)
    c, n = load(m, split)
    cand = rc.cands(m, split)
    refs = pv.load_refs(m)
    R = {"cands": [list(x[:5]) for x in cand], "baseline_cond": rc.baseline(m, split)}
    R["acc"] = accuracy(c, n, m, split, B)
    R["copying"] = copying(c, m, split, B)
    R["relations"] = gf.relation_labels(c, cand, B)
    R["unrelated"] = gf.unrelated(c, n, cand, B, refs)
    R["parse"] = parse_effects(c, n, m, split, B)
    R["robust"] = robustness(c, m, split, B)
    R["n"] = {"replies_case": int(len(c)), "replies_nocase": int(len(n)), "x1s": int(c.x1.nunique()),
              "cells": int(c.drop_duplicates(["arm", "x1", "x2"]).shape[0]),
              "partial_conds": sorted(set(pd.concat([c, n]).query("partial").cond))}
    (rc.DATA / "parts").mkdir(parents=True, exist_ok=True)
    (rc.DATA / "parts" / f"{m}-{split}.json").write_text(json.dumps(gf.clean(R), allow_nan=False,
                                                       default=lambda o: o.item() if hasattr(o, "item") else str(o)))
    print(m, split, "done", flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--B", type=int, default=10000)
    ap.add_argument("--part", help="model:split -> parts/<model>-<split>.json only")
    ap.add_argument("--skip-leakage", action="store_true")
    ap.add_argument("--redo-leakage", action="store_true")
    a = ap.parse_args()
    if a.part:
        m, split = a.part.split(":")
        part(m, split, a.B)
        return
    res = {"generated_et": datetime.now(ZoneInfo("America/New_York")).strftime("%Y-%m-%d %I:%M %p ET"), "B": a.B,
           "seed_sd_pts": round(100 * math.sqrt(S2), 3), "rel_labels": RLAB, "fams": FAMS, "fam_rels": FAM_RELS,
           "groups": GROUPS, "expect": gf.EXPECT, "labels": gf.LABELS, "models": {}, "checks": {}, "parts": {}}
    for split in ("test", "val"):
        for m in rc.models_for(split):
            f = rc.DATA / "parts" / f"{m}-{split}.json"
            if not f.exists():
                res["models"].setdefault(m, {})[split] = {"status": "not computed"}
                continue
            res["models"].setdefault(m, {})[split] = json.load(open(f))
            res["parts"][f"{m}-{split}"] = datetime.fromtimestamp(f.stat().st_mtime, ZoneInfo("America/New_York")).strftime("%Y-%m-%d %I:%M %p ET")
    res["replication"] = replication()
    res["val_test"] = {m: val_test(m) for m in ("granite", "qwen", "llama")}
    lf = rc.DATA / "leakage.json"
    if not a.skip_leakage:
        if a.redo_leakage or not lf.exists():
            pv.configure("test")
            lf.write_text(json.dumps(leakage(None)))
        res["leakage"] = json.load(open(lf))
    from eval.analysis.results_pack_check import reproduce
    res["checks"]["reproduce"] = reproduce(res)
    rc.DATA.mkdir(parents=True, exist_ok=True)
    rc.SITE.mkdir(parents=True, exist_ok=True)
    txt = json.dumps(gf.clean(res), separators=(",", ":"), allow_nan=False,
                     default=lambda o: o.item() if hasattr(o, "item") else str(o))
    (rc.DATA / "results-pack.json").write_text(txt)
    (rc.SITE / "results-pack.json").write_text(txt)
    print("wrote", rc.DATA / "results-pack.json", len(txt))
    print(json.dumps(res["checks"]["reproduce"], indent=1))


if __name__ == "__main__":
    main()
