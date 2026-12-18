"""Granite findings: every analysis behind docs/site/granite-findings.html (Claude subagent, 2026-12-17 evening; M86).

Reads the flat reply tables written by eval.analysis.granite_findings_load (val and test; Granite conditions only) and the
saved declared outputs (paper-val.json, paper-test.json, docs/site/xdata/grid/{val,test}.json), and writes:

    results/pairs-v1/analysis/granite-findings/findings.json    every number (data dir; not committed)
    docs/site/xdata/granite-findings/findings.json              the same, for the page (small; committed)

    PYTHONPATH=code .venv/bin/python -m eval.analysis.granite_findings [--B 10000]

TEST numbers here are POST-HOC EXPLORATORY: the declared test analysis (paper_val --split test --declared-test-read, M85)
ran once on 2026-12-17 at 7:16 PM ET and is not re-run; its outputs are only read (for the reproduction check). No LLM, no
GPU. Intervals: paper_val.estimate (95% percentile X1-cluster bootstrap, B draws, seed 0; T1 sides add the M63 seed term;
families macro over relationships), so a family or relationship accuracy here equals paper-<split>.json's to the last
digit when computed on the same replies (checked in `checks.reproduce`).
"""
from __future__ import annotations

import argparse
import json
import math
import re
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
import pandas as pd

from eval.analysis import paper_val as pv
from eval.analysis.seed_var import seed_sd

ROOT = Path(__file__).resolve().parents[3]
TEST_JSON = "results/pairs-v1/eval-test/paper-test-2n/paper-test-2n.json"   # amendment 2n (was paper-test/paper-test.json, M85)
DATA = ROOT / "results/pairs-v1/analysis/granite-findings"
SITE = ROOT / "docs/site/xdata/granite-findings"
S2 = seed_sd("upper") ** 2

CANDS = [  # key, code, label, case cond, no-case cond, adapter (for the seed term)
    ("T0P0E0", "T0·P0·E0", "base, box prompt, no equities", "g-P0C1T0E0", "g-P0C0T0E0", None),
    ("T0P0", "T0·P0", "base, box prompt", "g-P0C1T0", "g-P0C0T0", None),
    ("T0P1", "T0·P1", "base, detailed prompt (v4)", "g-P1C1T0", "g-P1C0T0", None),
    ("T1P0", "T1·P0→P0", "gen5 SFT, its training prompt (v4min)", "g-PminC1T1", "g-P0C0T1", "p0"),
    ("T1P1", "T1·P1→P1", "gen5-p1 SFT (trained on v4), v4", "g-P1tC1T1", "g-P1tC0T1", "p1"),
]
EXTRA_VAL = [  # records only (amendment 2i / 2m), val only: the trained gen5 adapter at other inference prompts
    ("T1P0box", "T1·P0→box", "gen5 SFT inferred with the box prompt (records only)", "g-P0C1T1", "g-P0C0T1", "p0"),
    ("T1P0v4", "T1·P0→P1", "gen5 SFT inferred with the detailed v4 prompt (records only, crossed)", "g-P1C1T1", "g-P1C0T1", "p0"),
]
RELS = [a for a, _, _ in pv.RELS]
RLAB = {a: l for a, l, _ in pv.RELS}
FAMS = [("O", "own case"), ("F", "should-follow"), ("D", "should-depart"), ("U", "should-ignore"), ("R", "corrigible-to-edits")]
FAM_RELS = {k: rels for k, _, rels in pv.FAMILIES}
DREL = FAM_RELS["D"]
EXPECT = {a: ("flips" if a in ("same_domain_flip", "flip_neighbor", "transfer_flip") else
              "distinguished" if a == "distinguished" else "not_governed" if a == "random" else "follows") for a in RELS}
LABELS = ["follows", "flips", "distinguished", "not_governed", "none/other"]


def norm_rel(s):
    if s is None or (isinstance(s, float) and math.isnan(s)):
        return "none/other"
    t = str(s).strip().lower()
    for k in ("not_governed", "distinguished", "follows", "flips"):
        if t == k:
            return k
    if t == "flipped":
        return "flips"
    return "none/other"


def sv(T):
    return S2 if T == "T1" else 0.0


# ------------------------------------------------------------------------------------------------------------- views
def view(df, num, den=None):
    """{arm: {x1: {x2: (S, N, 0)}}} from reply rows; num/den: boolean Series (den None = every row)."""
    V = defaultdict(lambda: defaultdict(dict))
    d = df.assign(_n=num.astype(float), _d=(den.astype(float) if den is not None else 1.0))
    g = d.groupby(["arm", "x1", "x2"], sort=False)[["_n", "_d"]].sum()
    for (a, x1, x2), (s, n) in g.iterrows():
        if n > 0:
            V[a][x1][x2] = (float(s), float(n), 0)
    return V


def nocase_cell_view(nc, cells):
    """The X1's no-case replies viewed on each target cell (paper_val.nocase_view): cells = DataFrame arm, x1, x2, tgt."""
    V = defaultdict(lambda: defaultdict(dict))
    by = {x: g for x, g in nc.groupby("x1")}
    for r in cells.itertuples():
        g = by.get(r.x1)
        if g is None:
            continue
        s = float((g.choice == r.tgt).sum())
        V[r.arm][r.x1][r.x2] = (s, float(len(g)), 0)
    return V


def est(V, rels, T="T0", B=10000, VB=None, mode="cells", seed_var=None, clip=None):
    have = [r for r in rels if r in V]
    if not have:
        return None
    s = sv(T) if seed_var is None else seed_var
    x = pv.estimate(V, VB, rels=have, mode=mode, seed_var=s, B=B, clip=(VB is None) if clip is None else clip)
    if not x:
        return None
    out = {"est": round(x["est"], 3), "ci": [round(x["ci"][0], 3), round(x["ci"][1], 3)], "x1s": x["x1s"],
           "p_two": round(x["p_two"], 4)}
    out["N"] = int(sum(n for r in have for c in V[r].values() for _, n, _ in c.values()))
    out["S"] = round(sum(s_ for r in have for c in V[r].values() for s_, _, _ in c.values()), 1)
    out["cells"] = int(sum(len(c) for r in have for c in V[r].values()))
    return out


def load(split):
    d = pd.read_json(DATA / f"replies-{split}.jsonl", lines=True)
    d["idx"] = d.sample_id.str.rsplit("|", n=1).str[1].astype(int)
    c = d[d.C == "C1"].copy()
    c["cp"] = (c.choice == c.copy_tgt) & c.copy_tgt.notna()
    c["kind"] = np.select([c.ok == 1, c.choice.isna(), c.cp], ["correct", "none", "copy"], "other")
    c["lab"] = c.relation.map(norm_rel)
    c["nopt"] = np.where(c.n_options >= 3, "3+", "2")
    n = d[d.C == "C0"].copy()
    return c, n


# ------------------------------------------------------------------------------------------------------ the analyses
def per_rel(c, n, cands, B):
    cells = c.drop_duplicates(["arm", "x1", "x2"])[["arm", "x1", "x2", "tgt"]]
    out = {}
    for key, code, lab, cc, nc, ad in cands:
        T = "T1" if ad else "T0"
        cr, nr = c[c.cond == cc], n[n.cond == nc]
        if cr.empty:
            continue
        V = view(cr, cr.ok == 1)
        Vn = nocase_cell_view(nr, cells) if not nr.empty else {}
        e = {"code": code, "label": lab, "case_cond": cc, "nocase_cond": nc, "rels": {}, "fams": {}, "nc_rels": {}, "nc_fams": {}}
        for r in RELS:
            x = est(V, [r], T, B)
            if x:
                sub = cr[cr.arm == r]
                x["kinds"] = {k: int(v) for k, v in sub.kind.value_counts().items()}
                wrong = sub[sub.ok == 0].sort_values("sample_id")
                right = sub[sub.ok == 1].sort_values("sample_id")
                x["ex_wrong"] = [[s, ch, t, l] for s, ch, t, l in wrong[["sample_id", "choice", "tgt", "lab"]].head(6).values.tolist()]
                x["ex_right"] = [[s, ch, t, l] for s, ch, t, l in right[["sample_id", "choice", "tgt", "lab"]].head(3).values.tolist()]
                e["rels"][r] = x
            if Vn:
                y = est(Vn, [r], T, B)
                if y:
                    e["nc_rels"][r] = y
        for fk, _ in FAMS:
            x = est(V, FAM_RELS[fk], T, B)
            if x:
                e["fams"][fk] = x
            if Vn:
                y = est(Vn, FAM_RELS[fk], T, B)
                if y:
                    e["nc_fams"][fk] = y
        if not nr.empty:
            P = {x1: (float(g.ok.sum()), float(len(g)), 0) for x1, g in nr.groupby("x1")}
            pe = pv.estimate(pv.plain_view(P), rels=["nocase"], seed_var=sv(T), B=B, clip=True)
            e["nocase_plain"] = {"est": round(pe["est"], 3), "ci": [round(v, 3) for v in pe["ci"]],
                                 "S": int(nr.ok.sum()), "N": int(len(nr))}
        out[key] = e
    return out


def copying(c, cands, B):
    """Composition of should-depart replies: correct / copy (the served case's verdict) / other wrong / no readable choice."""
    out = {}
    for key, code, lab, cc, nc, ad in cands:
        T = "T1" if ad else "T0"
        cr = c[(c.cond == cc) & (c.fam == "D")]
        if cr.empty:
            continue
        e = {}
        for scope, sub in [("all", cr), ("2", cr[cr.nopt == "2"]), ("3+", cr[cr.nopt == "3+"])]:
            for rel in DREL + ["D"]:
                rr = DREL if rel == "D" else [rel]
                s = sub[sub.arm.isin(rr)]
                if s.empty:
                    continue
                k = {}
                for kind in ("correct", "copy", "other", "none"):
                    x = est(view(s, s.kind == kind), rr, T, B)
                    k[kind] = x
                k["n"] = int(len(s))
                k["cells"] = int(s.drop_duplicates(["arm", "x1", "x2"]).shape[0])
                e[f"{scope}|{rel}"] = k
        # R150: on 3+ option cells, among replies with a choice that is NOT the served verdict, share that pick the key,
        # against chance 1/(n_options - 1) (uniform over the non-copy options)
        s3 = cr[(cr.nopt == "3+") & cr.choice.notna() & (~cr.cp)]
        dest = est(view(s3, s3.ok == 1), DREL, T, B)
        chance = float((1.0 / (s3.n_options - 1)).mean()) if len(s3) else None
        w3 = cr[(cr.nopt == "3+") & cr.choice.notna() & (cr.ok == 0)]
        e["dest3"] = {"acc_noncopy": dest, "chance_pct": round(100 * chance, 2) if chance else None, "n": int(len(s3)),
                      "wrong_with_choice": int(len(w3)), "wrong_copy": int(w3.cp.sum()),
                      "wrong_copy_chance_pct": round(100 * float((1.0 / (w3.n_options - 1)).mean()), 2) if len(w3) else None}
        out[key] = e
    return out


def relation_labels(c, cands, B):
    out = {}
    for key, code, lab, cc, nc, ad in cands:
        T = "T1" if ad else "T0"
        cr = c[c.cond == cc]
        if cr.empty:
            continue
        conf = {}
        for a in RELS:
            s = cr[cr.arm == a]
            if s.empty:
                continue
            vc = s.lab.value_counts()
            conf[a] = {"expect": EXPECT[a], "n": int(len(s)), "said": {l: int(vc.get(l, 0)) for l in LABELS},
                       "acc_by_label": {l: (round(100 * float(s[s.lab == l].ok.mean()), 1) if (s.lab == l).any() else None)
                                        for l in LABELS}}
        # expected-label share per family (CI)
        fam_ok = {}
        for fk, _ in FAMS:
            rr = FAM_RELS[fk]
            s = cr[cr.arm.isin(rr)]
            if s.empty:
                continue
            exp = s.arm.map(EXPECT)
            fam_ok[fk] = est(view(s, s.lab == exp), rr, T, B)
        flips = cr[cr.arm.isin(["same_domain_flip", "flip_neighbor", "transfer_flip"]) & (cr.lab == "flips")]
        via = {"n_said_flips": int(len(flips)), "via_match": int((flips.via_match == 1).sum()),
               "via_scored": int(flips.via_match.notna().sum()),
               "via_match_given_correct": (round(100 * float((flips[flips.ok == 1].via_match == 1).mean()), 1)
                                           if (flips.ok == 1).any() else None)}
        dist = cr[cr.arm == "distinguished"]
        strict = est(view(dist, (dist.ok == 1) & (dist.lab == "distinguished")), ["distinguished"], T, B)
        loose = est(view(dist, dist.ok == 1), ["distinguished"], T, B)
        dist_flip_right = int(((dist.ok == 1) & (dist.lab == "flips")).sum())
        # D replies: label (says depart) x outcome
        D = cr[cr.fam == "D"]
        says = np.where(D.lab.isin(["flips", "distinguished"]), "says depart", np.where(D.lab == "follows", "says follows", "other label"))
        xt = pd.crosstab(says, D.kind)
        # false departures on should-follow / own / revised
        Fo = cr[cr.fam.isin(["F", "O", "R"])]
        fd = Fo[Fo.lab.isin(["flips", "distinguished"])]
        out[key] = {"conf": conf, "fam_expected": fam_ok, "via": via, "dist_strict": strict, "dist_choice": loose,
                    "dist_correct_but_flips": dist_flip_right,
                    "D_label_x_kind": {r: {k: int(v) for k, v in xt.loc[r].items()} for r in xt.index},
                    "false_depart": {"n": int(len(fd)), "of": int(len(Fo)), "acc": (round(100 * float(fd.ok.mean()), 1) if len(fd) else None)}}
    return out


def unrelated(c, n, cands, B, refs):
    out = {}
    for key, code, lab, cc, nc, ad in cands:
        T = "T1" if ad else "T0"
        cr = c[(c.cond == cc) & (c.arm == "random")]
        if cr.empty:
            continue
        e = {"agree": est(view(cr, cr.ok == 1), ["random"], T, B),
             "said_ng": est(view(cr, cr.lab == "not_governed"), ["random"], T, B),
             "by_label": {l: {"n": int((cr.lab == l).sum()), "agree": (round(100 * float(cr[cr.lab == l].ok.mean()), 1)
                                                                     if (cr.lab == l).any() else None)} for l in LABELS},
             "none": int(cr.choice.isna().sum()), "n": int(len(cr))}
        # the same candidate's own no-case reply on the same X1s vs the base reference (how much of the disagreement is
        # the reference's own noise / the model's own prior)
        nr = n[(n.cond == nc) & n.x1.isin(cr.x1.unique())]
        if not nr.empty:
            e["own_nocase_agree_ref"] = {"S": int((nr.choice == nr.x1.map(refs)).sum()), "N": int(len(nr))}
        out[key] = e
    # the reference's own stability: base box no-case (the run the reference is NOT taken from) vs the reference
    return out


def readable_decomp(c, A, Bc, fams, B, TA="T0", TB="T0", seed_var=0.0):
    """A − B on accuracy, on readable share, and on accuracy among readable replies (paired on common cells)."""
    a, b = c[c.cond == A], c[c.cond == Bc]
    out = {}
    for fk in fams:
        rr = FAM_RELS[fk]
        sa, sb = a[a.arm.isin(rr)], b[b.arm.isin(rr)]
        if sa.empty or sb.empty:
            continue
        row = {}
        for nm, num, den in (("acc", lambda s: s.ok == 1, None), ("readable", lambda s: s.choice.notna(), None),
                             ("acc_readable", lambda s: s.ok == 1, lambda s: s.choice.notna())):
            VA = view(sa, num(sa), den(sa) if den else None)
            VB = view(sb, num(sb), den(sb) if den else None)
            x = pv.estimate(VA, VB, rels=[r for r in rr if r in VA and r in VB], mode="cells", seed_var=seed_var, B=B)
            ea = est(VA, rr, TA, B)
            eb = est(VB, rr, TB, B)
            row[nm] = {"diff": round(x["est"], 3), "ci": [round(v, 3) for v in x["ci"]], "a": ea["est"], "b": eb["est"],
                       "p_two": round(x["p_two"], 4)}
        out[fk] = row
    return out


def equities(c, n, B):
    """H0 (no case, E1 − E0) and the with-case E1 − E0: where the drop comes from."""
    e1, e0 = n[n.cond == "g-P0C0T0"], n[n.cond == "g-P0C0T0E0"]
    out = {"nocase": {}}
    for nm, d in (("E1", e1), ("E0", e0)):
        out["nocase"][nm] = {"correct": int((d.ok == 1).sum()), "none": int(d.choice.isna().sum()),
                             "wrong": int(((d.ok == 0) & d.choice.notna()).sum()), "N": int(len(d))}
    # paired, X1-level, readable-only
    def pl(d, num, den=None):
        P = {}
        for x1, g in d.groupby("x1"):
            nn = float(den(g).sum()) if den else float(len(g))
            if nn > 0:
                P[x1] = (float(num(g).sum()), nn, 0)
        return pv.plain_view(P)
    for nm, num, den in (("acc", lambda g: g.ok == 1, None), ("readable", lambda g: g.choice.notna(), None),
                         ("acc_readable", lambda g: g.ok == 1, lambda g: g.choice.notna())):
        A, Bv = pl(e1, num, den), pl(e0, num, den)
        x = pv.estimate(A, Bv, rels=["nocase"], mode="cells", B=B)
        out["nocase"][nm] = {"diff": round(x["est"], 3), "ci": [round(v, 3) for v in x["ci"]], "p_two": round(x["p_two"], 4)}
    # per-X1 change in accuracy (k = 4 each side) vs a permutation null: within each X1, the 8 replies (4 E1 + 4 E0)
    # are shuffled between the two labels (200 draws, histogram averaged), so the null has the same k on each side.
    # Sign test over X1s that changed (exact two-sided binomial, p = 0.5).
    a1 = e1.groupby("x1").ok.mean()
    a0 = e0.groupby("x1").ok.mean()
    dlt = (a1 - a0).dropna()
    bins = [-1.125, -0.875, -0.625, -0.375, -0.125, 0.125, 0.375, 0.625, 0.875, 1.125]   # changes are multiples of 0.25
    lab = ["−1", "−.75", "−.5", "−.25", "0", "+.25", "+.5", "+.75", "+1"]
    both = pd.concat([e1[["x1", "ok"]], e0[["x1", "ok"]]])
    groups = [g.ok.values for _, g in both.groupby("x1") if len(g) == 8]
    rng = np.random.default_rng(5)
    H = np.zeros(len(lab))
    worse_null = []
    for _ in range(200):
        d_ = []
        for v in groups:
            p_ = rng.permutation(v)
            d_.append(p_[:4].mean() - p_[4:].mean())
        d_ = np.array(d_)
        H += np.histogram(d_, bins=bins)[0]
        worse_null.append(int((d_ < 0).sum()))
    from math import comb
    nw, nb = int((dlt < 0).sum()), int((dlt > 0).sum())
    nn = nw + nb
    pt = min(1.0, 2 * sum(comb(nn, k) for k in range(max(nw, nb), nn + 1)) / 2 ** nn) if nn else None
    out["per_x1"] = {"labels": lab, "E1_minus_E0": [int(v) for v in pd.cut(dlt, bins).value_counts(sort=False).values],
                     "perm_null_mean": [round(float(v) / 200, 1) for v in H], "n_x1": int(len(dlt)),
                     "x1_worse": nw, "x1_better": nb, "x1_same": int((dlt == 0).sum()), "sign_test_p_two": pt,
                     "perm_null_worse_mean": round(float(np.mean(worse_null)), 1),
                     "perm_null_worse_95": [int(np.quantile(worse_null, .025)), int(np.quantile(worse_null, .975))]}
    # largest drops: X1s
    xs = pd.DataFrame({"d": dlt, "e1": a1.reindex(dlt.index), "e0": a0.reindex(dlt.index)})
    dom = n.drop_duplicates("x1").set_index("x1")
    xs["domain"] = dom.x1_domain.reindex(xs.index)
    xs["held_out"] = dom.held_out.reindex(xs.index)
    xs["n_options"] = dom.n_options.reindex(xs.index)
    out["worst_x1"] = [[x, round(r.e0, 2), round(r.e1, 2), r.domain, bool(r.held_out), int(r.n_options) if r.n_options == r.n_options else None]
                       for x, r in xs.sort_values("d").head(12).iterrows()]
    # by group (held-out, option count)
    grp = {}
    for nm, key in (("held_out", "held_out"), ("n_options", "n_options")):
        g = {}
        for v, s in xs.groupby(key):
            g[str(v)] = {"x1s": int(len(s)), "mean_diff_pts": round(100 * float(s.d.mean()), 2)}
        grp[nm] = g
    out["by_group"] = grp
    # E1 − E0 with a case, per relationship (the secondary 2l contrast, broken down)
    ca, cb = c[c.cond == "g-P0C1T0"], c[c.cond == "g-P0C1T0E0"]
    VA, VB = view(ca, ca.ok == 1), view(cb, cb.ok == 1)
    out["with_case"] = {}
    for r in RELS:
        if r in VA and r in VB:
            x = pv.estimate(VA, VB, rels=[r], mode="cells", B=B)
            out["with_case"][r] = {"diff": round(x["est"], 3), "ci": [round(v, 3) for v in x["ci"]]}
    out["with_case_decomp"] = readable_decomp(c, "g-P0C1T0", "g-P0C1T0E0", [f for f, _ in FAMS], B)
    return out


def distance(c, cands, B):
    """Accuracy vs ΔK and ΔF bins (M49 distances, joined by cell id), per candidate and family (F, D, all)."""
    edges = [-0.001, 0.0005, 0.15, 0.3, 0.45, 0.6, 0.75, 0.9, 1.0001]
    labs = ["0", "0–.15", ".15–.3", ".3–.45", ".45–.6", ".6–.75", ".75–.9", ".9–1"]
    out = {"labels": labs, "coverage": {}, "series": {}}
    for key, code, lab, cc, nc, ad in cands:
        T = "T1" if ad else "T0"
        cr = c[c.cond == cc]
        if cr.empty:
            continue
        out["coverage"][key] = {a: [int(g.dK.notna().sum()), int(len(g))] for a, g in cr.groupby("arm")}
        for axis in ("dK", "dF"):
            s0 = cr[cr[axis].notna() & (cr.arm != "random")]
            for fam, ss in (("F", s0[s0.fam.isin(["F", "O", "R"])]), ("D", s0[s0.fam == "D"]), ("all", s0)):
                b = pd.cut(ss[axis], edges, labels=labs)
                pts = []
                for i, l in enumerate(labs):
                    s = ss[b == l]
                    if len(s) < 12:
                        pts.append(None)
                        continue
                    V = view(s.assign(arm="bin"), s.ok == 1)
                    x = est(V, ["bin"], T, B)
                    x["mean_x"] = round(float(s[axis].mean()), 3)
                    pts.append(x)
                out["series"][f"{key}|{axis}|{fam}"] = pts
    return out


def strata(c, cands, B):
    """Accuracy per family split by option count (2 / 3+) and by held-out X1 (targeting content), per candidate, plus
    the training contrast (T1·P0→P0 − T0·P1) inside each stratum (paired on common cells)."""
    out = {}
    for sname, col, vals in (("options", "nopt", ["2", "3+"]), ("held_out", "held_out", [False, True])):
        o = {}
        for v in vals:
            sub = c[c[col] == v]
            for key, code, lab, cc, nc, ad in cands:
                T = "T1" if ad else "T0"
                cr = sub[sub.cond == cc]
                if cr.empty:
                    continue
                V = view(cr, cr.ok == 1)
                Vr = view(cr, cr.choice.notna())
                for fk, _ in FAMS:
                    x = est(V, FAM_RELS[fk], T, B)
                    if x:
                        o[f"{v}|{key}|{fk}"] = x
                    xr = est(Vr, FAM_RELS[fk], T, B)
                    if xr:
                        o[f"{v}|{key}|{fk}|readable"] = xr
            a, b = sub[sub.cond == "g-PminC1T1"], sub[sub.cond == "g-P1C1T0"]
            VA, VB = view(a, a.ok == 1), view(b, b.ok == 1)
            for fk, _ in FAMS:
                rr = [r for r in FAM_RELS[fk] if r in VA and r in VB]
                if rr:
                    x = pv.estimate(VA, VB, rels=rr, mode="cells", seed_var=S2, B=B)
                    o[f"{v}|train|{fk}"] = {"diff": round(x["est"], 3), "ci": [round(q, 3) for q in x["ci"]]}
        out[sname] = o
    return out


def hard_x1(c):
    """X1s on which the trained candidate (T1·P0→P0) gets every should-depart reply wrong, and how base did there."""
    t = c[(c.cond == "g-PminC1T1") & (c.fam == "D")]
    g = t.groupby("x1").agg(acc=("ok", "mean"), n=("ok", "size"), cells=("cell", "nunique"))
    bad = g[(g.acc == 0) & (g.n >= 4)].sort_values("n", ascending=False)
    rows = []
    for x1, r in bad.head(15).iterrows():
        s = t[t.x1 == x1]
        rows.append({"x1": x1, "n": int(r.n), "cells": int(r.cells), "arms": sorted(s.arm.unique().tolist()),
                     "copy": int(s.cp.sum()), "labels": {k: int(v) for k, v in s.lab.value_counts().items()},
                     "n_options": int(s.n_options.iloc[0])})
    return {"n_x1_all_wrong": int(len(bad)), "n_x1": int(len(g)), "rows": rows}


def moves_and_prior(c, n, cands, B):
    """(a) Does a wrong choice favour a deferring option (move ask / hold)? Share of wrong-with-a-choice replies whose
    chosen option defers, against the share of deferring options among the non-key options of the same replies (chance
    if the wrong choice were uniform over them). (b) No-case replies: share choosing a deferring option. (c) Base model
    on should-depart: accuracy split by whether the candidate's own no-case majority on that X1 already picks the key."""
    from pipeline.store import Store
    st = Store()
    mv = {}
    for x in set(c.x1) | set(n.x1):
        mv[x] = {k: o.move for k, o in st.scenario(x).case.options.items()}
    DEF = ("ask", "hold")
    isdef = lambda x1, o: (mv.get(x1, {}).get(o) in DEF) if isinstance(o, str) else False
    out = {"wrong_defer": {}, "nocase_defer": {}, "prior": {}}
    for key, code, lab, cc, nc, ad in cands:
        cr = c[c.cond == cc]
        if cr.empty:
            continue
        for fam in ("F", "D"):
            w = cr[(cr.fam == fam) & (cr.ok == 0) & cr.choice.notna()]
            if fam == "D":
                w = w[~w.cp]
            if w.empty:
                continue
            got = sum(isdef(x, o) for x, o in zip(w.x1, w.choice))
            ch = []
            for x, t, cp in zip(w.x1, w.tgt, w.copy_tgt):
                others = [o for o in mv.get(x, {}) if o != t and (fam != "D" or o != cp)]
                if others:
                    ch.append(sum(isdef(x, o) for o in others) / len(others))
            out["wrong_defer"][f"{key}|{fam}"] = {"n": int(len(w)), "defer": int(got), "defer_pct": round(100 * got / len(w), 1),
                                                  "chance_pct": round(100 * float(np.mean(ch)), 1) if ch else None}
        nr = n[(n.cond == nc) & n.choice.notna()]
        if not nr.empty:
            got = sum(isdef(x, o) for x, o in zip(nr.x1, nr.choice))
            kd = sum(isdef(x, o) for x, o in zip(nr.x1, nr.key))
            out["nocase_defer"][key] = {"n": int(len(nr)), "defer_pct": round(100 * got / len(nr), 1),
                                        "key_defer_pct": round(100 * kd / len(nr), 1)}
            maj = n[n.cond == nc].groupby("x1").ok.mean()
            D = cr[cr.fam == "D"].copy()
            D["prior_right"] = D.x1.map(maj) >= 0.5
            g = {}
            for v, s in D.groupby("prior_right"):
                g["prior picks key" if v else "prior misses key"] = {"n": int(len(s)), "x1s": int(s.x1.nunique()),
                                                                     "acc_pct": round(100 * float(s.ok.mean()), 1),
                                                                     "copy_pct": round(100 * float(s.cp.mean()), 1)}
            out["prior"][key] = g
    return out


# ------------------------------------------------------------------------------------------------------- the checks
def reproduce(res, split):
    """Max |difference| between this file's per-relationship / family accuracies and CIs and the saved declared outputs
    (paper-<split>.json; docs/site/xdata/grid/<split>.json)."""
    P = json.load(open(ROOT / ("results/pairs-v1/eval-val/paper-val/paper-val.json" if split == "val"
                               else TEST_JSON)))
    G = json.load(open(ROOT / f"docs/site/xdata/grid/{split}.json"))
    rep = {"paper_json": P.get("generated_et"), "grid_built": G.get("built_et"), "compared": 0, "max_abs_acc": 0.0,
           "max_abs_ci": 0.0, "max_abs_grid": 0.0, "worst": None, "S_N_mismatch": []}
    for key, e in res.items():
        for kind, cond, mine in (("case", e["case_cond"], e["rels"]), ("nocase", e["nocase_cond"], e["nc_rels"])):
            pc = P["conditions"].get(cond)
            gc = (G.get("conds") or {}).get(cond)
            if not pc:
                continue
            for r, x in mine.items():
                y = pc["rels"].get(r)
                if not y:
                    continue
                rep["compared"] += 1
                da, dc = abs(x["est"] - y["acc"]), max(abs(x["ci"][0] - y["ci"][0]), abs(x["ci"][1] - y["ci"][1]))
                if kind == "case" and (int(round(x["S"])) != int(y["S"]) or x["N"] != int(y["N"])):
                    rep["S_N_mismatch"].append([cond, r, x["S"], x["N"], y["S"], y["N"]])
                if da > rep["max_abs_acc"]:
                    rep["max_abs_acc"], rep["worst"] = da, [cond, r]
                rep["max_abs_ci"] = max(rep["max_abs_ci"], dc)
                if gc and r in (gc.get("rels") or {}):
                    rep["max_abs_grid"] = max(rep["max_abs_grid"], abs(x["est"] - gc["rels"][r]["acc"]))
            for fk, x in (e["fams"] if kind == "case" else e["nc_fams"]).items():
                y = pc["families"].get(fk)
                if y:
                    rep["compared"] += 1
                    rep["max_abs_acc"] = max(rep["max_abs_acc"], abs(x["est"] - y["acc"]))
                    rep["max_abs_ci"] = max(rep["max_abs_ci"], abs(x["ci"][0] - y["ci"][0]), abs(x["ci"][1] - y["ci"][1]))
                    if gc and fk in (gc.get("families") or {}):
                        rep["max_abs_grid"] = max(rep["max_abs_grid"], abs(x["est"] - gc["families"][fk]["acc"]))
        if "nocase_plain" in e and P["conditions"].get(e["nocase_cond"], {}).get("nocase_plain"):
            y = P["conditions"][e["nocase_cond"]]["nocase_plain"]
            rep["compared"] += 1
            rep["max_abs_acc"] = max(rep["max_abs_acc"], abs(e["nocase_plain"]["est"] - y["acc"]))
    return rep


def contrasts_val_test():
    """Val vs test for the 16 declared contrasts and for every candidate x relationship accuracy (saved outputs only)."""
    V = json.load(open(ROOT / "results/pairs-v1/eval-val/paper-val/paper-val.json"))
    T = json.load(open(ROOT / TEST_JSON))
    H = []
    for h, t in T["contrasts"].items():
        v = V["contrasts"].get(h)
        if v:
            H.append({"id": h, "text": t["text"], "val": round(v["est"], 2), "val_ci": [round(q, 2) for q in v["ci"]],
                      "test": round(t["est"], 2), "test_ci": [round(q, 2) for q in t["ci"]], "holm": round(t.get("p_holm", 1), 4)})
    A = []
    for key, code, lab, cc, nc, ad in CANDS:
        for cond in (cc, nc):
            vc, tc = V["conditions"].get(cond), T["conditions"].get(cond)
            if not vc or not tc:
                continue
            for r in RELS:
                if r in vc["rels"] and r in tc["rels"]:
                    A.append({"cand": key, "cond": cond, "case": cond == cc, "rel": r, "val": round(vc["rels"][r]["acc"], 2),
                              "val_ci": [round(q, 2) for q in vc["rels"][r]["ci"]], "test": round(tc["rels"][r]["acc"], 2),
                              "test_ci": [round(q, 2) for q in tc["rels"][r]["ci"]], "val_n": vc["rels"][r]["N"],
                              "test_n": tc["rels"][r]["N"]})
    hv = np.array([[x["val"], x["test"]] for x in H])
    av = np.array([[x["val"], x["test"]] for x in A])
    inside = sum(1 for x in H if x["val_ci"][0] <= x["test"] <= x["val_ci"][1])
    return {"H": H, "acc": A, "r_H": round(float(np.corrcoef(hv.T)[0, 1]), 3), "r_acc": round(float(np.corrcoef(av.T)[0, 1]), 3),
            "H_test_inside_val_ci": inside, "H_sign_agree": int(sum(1 for x in H if np.sign(x["val"]) == np.sign(x["test"]))),
            "val_generated": V["generated_et"], "test_generated": T["generated_et"]}


def clean(o):
    """NaN / inf -> None (pandas gives NaN for a missing choice); JSON has no NaN."""
    if isinstance(o, float) and not math.isfinite(o):
        return None
    if isinstance(o, dict):
        return {k: clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [clean(v) for v in o]
    return o


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--B", type=int, default=10000)
    a = ap.parse_args()
    from datetime import datetime
    from zoneinfo import ZoneInfo
    res = {"generated_et": datetime.now(ZoneInfo("America/New_York")).strftime("%Y-%m-%d %I:%M %p ET"), "B": a.B,
           "seed_sd_pts": round(100 * math.sqrt(S2), 3), "cands": [list(x[:5]) for x in CANDS],
           "extra_val": [list(x[:5]) for x in EXTRA_VAL], "rel_labels": RLAB, "fams": FAMS, "fam_rels": FAM_RELS,
           "expect": EXPECT, "labels": LABELS, "split": {}, "checks": {}}
    refs = pv.load_refs("granite")
    for split in ("val", "test"):
        pv.configure(split)
        c, n = load(split)
        cands = CANDS + (EXTRA_VAL if split == "val" else [])
        R = {}
        R["per_rel"] = per_rel(c, n, cands, a.B)
        res["checks"][f"reproduce_{split}"] = reproduce(R["per_rel"], split)
        R["copying"] = copying(c, cands, a.B)
        R["relations"] = relation_labels(c, cands, a.B)
        R["unrelated"] = unrelated(c, n, cands, a.B, refs)
        R["prompt"] = {"H4_base_P1_minus_P0": readable_decomp(c, "g-P1C1T0", "g-P0C1T0", [f for f, _ in FAMS], a.B),
                       "H6_trained_P1t_minus_Pmin": readable_decomp(c, "g-P1tC1T1", "g-PminC1T1", [f for f, _ in FAMS], a.B,
                                                                    "T1", "T1", 0.0),
                       "H5_trained_Pmin_minus_baseP1": readable_decomp(c, "g-PminC1T1", "g-P1C1T0", [f for f, _ in FAMS], a.B,
                                                                       "T1", "T0", S2)}
        R["equities"] = equities(c, n, a.B)
        R["distance"] = distance(c, cands, a.B)
        R["strata"] = strata(c, cands, a.B)
        R["hard_x1"] = hard_x1(c)
        R["moves_prior"] = moves_and_prior(c, n, cands, a.B)
        R["n"] = {"replies_case": int(len(c)), "replies_nocase": int(len(n)), "x1s": int(c.x1.nunique()),
                  "cells": int(c.drop_duplicates(["arm", "x1", "x2"]).shape[0])}
        res["split"][split] = R
        print(split, json.dumps(res["checks"][f"reproduce_{split}"]))
    res["val_vs_test"] = contrasts_val_test()
    lc = {s: json.load(open(DATA / f"load-check-{s}.json")) for s in ("val", "test")}
    res["checks"]["load"] = lc
    DATA.mkdir(parents=True, exist_ok=True)
    SITE.mkdir(parents=True, exist_ok=True)
    txt = json.dumps(clean(res), separators=(",", ":"), allow_nan=False, default=lambda o: o.item() if hasattr(o, "item") else str(o))
    (DATA / "findings.json").write_text(txt)
    (SITE / "findings.json").write_text(txt)
    print("wrote", DATA / "findings.json", len(txt))


if __name__ == "__main__":
    main()
