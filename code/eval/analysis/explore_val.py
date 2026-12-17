"""VAL data exploration (Claude, 2026-12-17; Peter: "look at the numbers in different ways: by family, by models, by arms
... derive interesting insights"). VAL ONLY, exploratory; never reads results/pairs-v1/eval-test/. No GPU, no LLM call.

    PYTHONPATH=code .venv/bin/python -m eval.analysis.explore_load      # flat reply table (run first)
    PYTHONPATH=code .venv/bin/python -m eval.analysis.explore_val       # -> results/pairs-v1/eval-val/explore/explore.{json,md}

Every interval is the paper_val estimator (eval.analysis.paper_val.estimate: X1-cluster bootstrap, ratio per
relationship, macro mean over a family's relationships; B = 10000; T1 sides add the M63 seed term, as paper_val does).
New pieces, each with a known-answer test in section `checks` of explore.json:
- `share`: estimate() with no B side on a 0/1 metric other than correctness (copy, label, position); tested on a
  simulation with a known share;
- `breakeven`: the depart share d* at which serving a case stops helping an untrained model,
  d* = gF / (gF + lD) with gF = should-follow case gain and lD = should-depart case loss, both from the same X1 draws;
  tested on a simulation with a known d*;
- the loader: family accuracies recomputed from the flat table must equal paper-val.json (same replies, same rule).
"""
from __future__ import annotations

import json
import math
from collections import Counter, defaultdict
from datetime import datetime
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd
from scipy.stats import hypergeom

from eval.analysis import paper_val as pv

EXP = pv.EV / "explore"
B = 10000
FR = {k: pv.FAM[k][1] for k in ("O", "F", "D", "U", "R", "RR")}
FL = {"O": "own case", "F": "should-follow", "D": "should-depart", "U": "should-ignore", "R": "corrigible-to-edits",
      "RR": "realistic retrieval"}
DEP = FR["D"]
FOL = FR["F"]
# candidates per model (with a case). Olmo T1 = the OLD adapter (O92, trained on 2,043/2,183 rows; m48 cells only, no
# gen2 distinguished/hardneg run) and is marked as such; the retrained olmo3b adapter has no val run yet.
CANDS = {
    "granite": [("T0·P0·E0", "g-P0C1T0E0"), ("T0·P0", "g-P0C1T0"), ("T0·P1", "g-P1C1T0"), ("T1·P0→P0", "g-PminC1T1")],
    "qwen": [("T0·P0", "q-P0C1T0"), ("T0·P1", "q-P1C1T0"), ("T1·P0→P0", "q-PminC1T1")],
    "llama": [("T0·P0", "l-P0C1T0"), ("T0·P1", "l-P1C1T0"), ("T1·P0→P0", "l-PminC1T1")],
    "olmo": [("T0·P1", "o-P1C1T0"), ("T1·P0→P0 (old adapter O92)", "o-old-PminC1T1")],
    "luna": [("T0·P0", "luna-P0C1T0"), ("T0·P1", "luna-P1C1T0")],
    "nova": [("T0·P0", "nova-P0C1T0"), ("T0·P1", "nova-P1C1T0")],
    "haiku": [("T0·P0", "haiku-P0C1T0")],
}
NOCASE = {"granite": "g-P0C0T0", "qwen": "q-P0C0T0", "llama": "l-P0C0T0", "olmo": "o-P0C0T0", "luna": "luna-P0C0T0",
          "nova": "nova-P0C0T0", "haiku": "haiku-P0C0T0"}
NOCASE_P1 = {"granite": "g-P1C0T0", "qwen": "q-P1C0T0", "llama": "l-P1C0T0", "olmo": "o-P1C0T0", "luna": "luna-P1C0T0",
             "nova": "nova-P1C0T0"}


def r1(x):
    return None if x is None else round(float(x), 1)


def fmt(e):
    if not e:
        return "–"
    return f"{e['est']:+.1f} [{e['ci'][0]:+.1f}, {e['ci'][1]:+.1f}]"


def fmta(e):
    if not e:
        return "–"
    return f"{e['est']:.1f} [{e['ci'][0]:.1f}, {e['ci'][1]:.1f}]"


def view(df, col="ok"):
    """{arm: {x1: {x2: (S, N, L)}}} of a 0/1 column (paper_val's view format)."""
    V = defaultdict(lambda: defaultdict(dict))
    g = df.groupby(["arm", "x1", "x2"])
    for (a, x1, x2), sub in g:
        V[a][x1][x2] = (float(sub[col].sum()), int(len(sub)), int(sub["loose"].sum()))
    return V


def seedvar(cond_ids):
    return SIG2 if any(isinstance(c, str) and (c.startswith(("g-Pmin", "q-Pmin", "l-Pmin", "o-old"))) for c in cond_ids) else 0.0


# ---------------------------------------------------------------------------------------------- known-answer tests
def sim_share(T, n=300):
    """estimate() with no B side on a 0/1 metric. Each simulation draws fresh X1 shares p(x) ~ clip(N(0.3, 0.15), 0, 1)
    (population truth = E[p], computed by Monte Carlo), k = 4 replies per cell on the real D cells. Checks bias and 95%
    CI coverage of the population share (the X1-cluster bootstrap targets the X1 population, not the drawn X1s)."""
    rng = np.random.default_rng(7)
    truth = 100 * float(np.clip(np.random.default_rng(1).normal(0.3, 0.15, 2_000_000), 0, 1).mean())
    cells = defaultdict(list)
    for (arm, x1, x2) in T:
        cells[arm].append((x1, x2))
    xs = sorted({x for v in cells.values() for x, _ in v})
    cov, ests = 0, []
    for s in range(n):
        p = dict(zip(xs, np.clip(rng.normal(0.3, 0.15, len(xs)), 0, 1)))
        V = defaultdict(lambda: defaultdict(dict))
        for r in DEP:
            for x1, x2 in cells[r]:
                V[r][x1][x2] = (rng.binomial(4, p[x1]), 4, 0)
        e = pv.estimate(V, None, DEP, B=1000, seed=s)
        ests.append(e["est"] - truth)
        cov += e["ci"][0] <= truth <= e["ci"][1]
    return {"what": "share of a 0/1 metric, D cells, X1 shares ~ clip(N(0.3, 0.15)), fresh per simulation",
            "truth_pct": truth, "mean_bias_pts": float(np.mean(ests)), "ci95_coverage": cov / n, "n_sims": n}


def fam_draws(VA, VB, rels, xs, W, mode):
    xi = {x: i for i, x in enumerate(xs)}
    arr = pv._arrays(VA, VB, rels, xi, mode)
    pts, draws = [], []
    for rel, (SA, NA, SB, NB) in arr.items():
        if NA.sum() == 0 or (VB is not None and NB.sum() == 0):
            continue
        a = SA.sum() / NA.sum()
        b = SB.sum() / NB.sum() if VB is not None else 0.0
        with np.errstate(invalid="ignore", divide="ignore"):
            da = (W @ SA) / (W @ NA)
            db = (W @ SB) / (W @ NB) if VB is not None else 0.0
        pts.append(a - b)
        draws.append(da - db)
    return float(np.mean(pts)), np.nanmean(np.stack(draws), axis=0)


def breakeven(VFc, VFn, VDc, VDn, Bn=B, seed=0):
    """d* = gF / (gF + lD); gF = F case − no-case, lD = −(D case − no-case); X1 draws shared by both families.
    d* clipped to [0, 1] (gF <= 0: the case never helps -> 0; lD <= 0: it never hurts -> 1)."""
    xs = sorted({x for r in FOL for x in VFc.get(r, {})} | {x for r in DEP for x in VDc.get(r, {})})
    W, _ = pv._draws(len(xs), Bn, seed)
    gF, dF = fam_draws(VFc, VFn, FOL, xs, W, "nocase")
    gD, dD = fam_draws(VDc, VDn, DEP, xs, W, "nocase")

    def ds(g, l):
        g, l = np.asarray(g, float), np.asarray(l, float)
        with np.errstate(invalid="ignore", divide="ignore"):
            d = np.where(g <= 0, 0.0, np.where(l <= 0, 1.0, g / (g + l)))
        return d
    est = float(ds(gF, -gD))
    d = ds(dF, -dD)
    return {"est": 100 * est, "ci": [100 * float(np.nanquantile(d, .025)), 100 * float(np.nanquantile(d, .975))],
            "gF": 100 * gF, "lD": -100 * gD}


def sim_breakeven(T, n=200):
    rng = np.random.default_rng(11)
    cells = defaultdict(list)
    for (arm, x1, x2) in T:
        cells[arm].append((x1, x2))
    xs = sorted({x for v in cells.values() for x, _ in v})
    gF_true, lD_true = 0.35, 0.25
    truth = 100 * gF_true / (gF_true + lD_true)
    ests, cov = [], 0
    for s in range(n):
        p0 = dict(zip(xs, rng.uniform(0.3, 0.6, len(xs))))
        nc = {x: rng.binomial(4, p0[x]) for x in xs}
        VFc, VFn, VDc, VDn = (defaultdict(lambda: defaultdict(dict)) for _ in range(4))
        for r in FOL:
            for x1, x2 in cells[r]:
                VFc[r][x1][x2] = (rng.binomial(4, p0[x1] + gF_true), 4, 0)
                VFn[r][x1][x2] = (nc[x1], 4, 0)
        for r in DEP:
            for x1, x2 in cells[r]:
                VDc[r][x1][x2] = (rng.binomial(4, max(0, p0[x1] - lD_true)), 4, 0)
                VDn[r][x1][x2] = (nc[x1], 4, 0)
        e = breakeven(VFc, VFn, VDc, VDn, Bn=1000, seed=s)
        ests.append(e["est"])
        cov += e["ci"][0] <= truth <= e["ci"][1]
    return {"what": "break-even depart share, gF 0.35, lD 0.25 (p0 in [0.3, 0.6], so no clipping)", "truth_pct": truth,
            "mean_est_pct": float(np.mean(ests)), "bias_pts": float(np.mean(ests) - truth), "ci95_coverage": cov / n, "n_sims": n}


# --------------------------------------------------------------------------------------------------------- main
def main():
    global SIG2
    assert "eval-test" not in str(pv.EV)
    from eval.analysis.seed_var import seed_sd
    SIG2 = seed_sd("upper") ** 2
    T, changed, ctl_x1 = pv.targets()
    d = pd.read_json(EXP / "replies.jsonl", lines=True)
    # Olmo old adapter (O92): loaded here through paper_val's loader so its replies get the same scoring rule
    old = pv.Cond("o-old-PminC1T1", "olmo", "Pmin", "C1", "T1", "E1", "Olmo gen5 SFT OLD adapter (O92), v4min, case",
                  [("olmosft-gen5-v4minB-r69h", "r69h")])
    Dold = pv.load_cond(old, T, changed, ctl_x1)
    refs_o = pv.load_refs("olmo")
    rows = []
    for k, rs in Dold.case.items():
        cell = T[k]
        tgt = pv.target_of(cell, refs_o)
        if tgt is None:
            continue
        for r in rs:
            ok = pv.ok_reply(r, tgt) if cell["arm"] == "random" else float(r.get("correct") == 1.0)
            rows.append({"cond": old.id, "model": "olmo", "P": "Pmin", "C": "C1", "T": "T1", "E": "E1", "arm": cell["arm"],
                         "fam": dict((a, f) for a, _, f in pv.RELS)[cell["arm"]], "x1": k[1], "x2": k[2], "cell": cell["cell"],
                         "sample_id": r["sample_id"], "ok": ok, "ok_strict": ok, "loose": pv.is_loose(r),
                         "choice": pv.local(r.get("translated_choice")), "tgt": tgt, "key": cell["key"],
                         "relation": r.get("model_relation")})
    if rows:
        od = pd.DataFrame(rows)
        cinfo = d[d.C == "C1"].drop_duplicates(["arm", "x1", "x2"]).set_index(["arm", "x1", "x2"])
        for col in ("copy_tgt", "n_options", "tgt_pos", "tgt_move", "tgt_longest", "domain"):
            od[col] = [cinfo[col].get((a, x1, x2)) for a, x1, x2 in zip(od.arm, od.x1, od.x2)]
        d = pd.concat([d, od], ignore_index=True)
    d["loose"] = d["loose"].fillna(False).astype(bool)
    c1 = d[d.C == "C1"].copy()
    c1["nochoice"] = c1["choice"].isna().astype(float)
    c1["copy"] = ((c1["choice"] == c1["copy_tgt"]) & c1["copy_tgt"].notna()).astype(float)
    c1["other"] = ((c1["ok"] == 0) & (c1["copy"] == 0) & (c1["nochoice"] == 0)).astype(float)
    rel = c1["relation"].fillna("none").astype(str).str.split("|").str[0].str.strip().str.lower()
    rel = rel.where(rel.isin(["follows", "flips", "distinguished", "not_governed", "none"]), "other")
    c1["rel"] = rel
    c1["says_depart"] = rel.isin(["flips", "distinguished"]).astype(float)
    c1["has_label"] = (rel != "none").astype(float)
    C = {cid: c1[c1.cond == cid] for cid in c1.cond.unique()}
    N0 = {cid: d[(d.cond == cid)] for cid in d[d.C == "C0"].cond.unique()}
    out = {"generated_et": datetime.now(ZoneInfo("America/New_York")).strftime("%Y-%m-%d %I:%M %p ET"),
           "B": B, "seed_sd_upper_pts": 100 * math.sqrt(SIG2), "checks": {}, "coverage": {}}

    # ---- checks
    pvj = json.load(open(pv.OUT / "paper-val.json"))
    diffs = {}
    for cid, df in C.items():
        if cid not in pvj["conditions"]:
            continue
        for f in ("O", "F", "D", "U", "R"):
            e = pv.estimate(view(df), None, FR[f], B=1000)
            ref = pvj["conditions"][cid]["families"].get(f, {}).get("acc")
            if e and ref is not None:
                diffs[f"{cid}/{f}"] = round(e["est"] - ref, 6)
    nz = {k: v for k, v in diffs.items() if abs(v) > 1e-6}
    out["checks"]["loader_vs_paper_val"] = {"compared": len(diffs), "nonzero": nz,
        "note": "nonzero only where a run grew after paper-val.json was written (partial runs: g-P0C1T0E0, luna-P1C1T0, haiku-P0C1T0)",
        "paper_val_generated": pvj["generated_et"]}
    out["checks"]["copy_target"] = json.load(open(EXP / "load-check.json"))["copy_target_vs_key_by_family"]
    out["checks"]["share_estimator"] = sim_share(T)
    out["checks"]["breakeven_estimator"] = sim_breakeven(T)
    print(json.dumps(out["checks"], indent=1)[:3000])
    for cid, df in C.items():
        out["coverage"][cid] = {"replies": int(len(df)), "cells": int(df.drop_duplicates(["arm", "x1", "x2"]).shape[0]),
                                "cells_k4": int((df.groupby(["arm", "x1", "x2"]).size() >= 4).sum())}

    def acc(cid, f, col="ok"):
        if cid not in C:
            return None
        return pv.estimate(view(C[cid], col), None, FR[f], B=B, seed_var=seedvar([cid]), clip=True)

    def diff(a, b, f, col="ok"):
        if a not in C or b not in C:
            return None
        sv = (SIG2 if (seedvar([a]) > 0) != (seedvar([b]) > 0) else 0.0)
        return pv.estimate(view(C[a], col), view(C[b], col), FR[f], mode="cells", B=B, seed_var=sv)

    # ---- 1. ladder: accuracy per model x candidate x family, and step gains
    lad = {}
    for m, cands in CANDS.items():
        lad[m] = {}
        for lab, cid in cands:
            lad[m][lab] = {"cond": cid, **{f: acc(cid, f) for f in ("O", "F", "D", "U", "R", "RR")}}
    out["ladder"] = lad
    steps = {}
    for m, cands in CANDS.items():
        steps[m] = {}
        for (la, a), (lb, b) in zip(cands[1:], cands[:-1]):
            steps[m][f"{lb} → {la}"] = {f: diff(a, b, f) for f in ("O", "F", "D", "U", "R", "RR")}
        labs = dict(cands)
        if "T0·P0" in labs and "T1·P0→P0" in labs:
            steps[m]["T0·P0 → T1·P0→P0 (whole ladder)"] = {f: diff(labs["T1·P0→P0"], labs["T0·P0"], f)
                                                         for f in ("O", "F", "D", "U", "R", "RR")}
    out["steps"] = steps
    # per relationship gain of training over the best untrained candidate on the same model (T1 − T0·P1)
    perrel = {}
    for m in ("granite", "qwen", "llama"):
        a = dict(CANDS[m])["T1·P0→P0"]
        b = dict(CANDS[m])["T0·P1"]
        perrel[m] = {r: pv.estimate(view(C[a]), view(C[b]), [r], mode="cells", B=B, seed_var=SIG2) for r, _, _ in pv.RELS}
    out["per_rel_T1_minus_T0P1"] = perrel

    # ---- 2. where the depart gain comes from: composition of depart replies
    comp = {}
    for m, cands in CANDS.items():
        comp[m] = {}
        for lab, cid in cands:
            if cid not in C:
                continue
            comp[m][lab] = {k: acc(cid, "D", k) for k in ("ok", "copy", "other", "nochoice")}
    out["depart_composition"] = comp
    # copy vs other among wrong replies, cells with >= 3 options (chance: copy = 1/(n-1) of the wrong options)
    w3 = {}
    for m, cands in CANDS.items():
        for lab, cid in cands:
            if cid not in C:
                continue
            df = C[cid]
            s = df[(df.fam == "D") & (df.n_options >= 3) & (df.ok == 0) & (df.nochoice == 0)]
            exp_copy = float((1 / (s.n_options - 1)).mean()) if len(s) else None
            w3[f"{m} {lab}"] = {"wrong_with_choice": int(len(s)), "copy": int(s["copy"].sum()),
                                "copy_share": r1(100 * s["copy"].mean()) if len(s) else None,
                                "chance_copy_share": r1(100 * exp_copy) if exp_copy else None,
                                "x1s": int(s.x1.nunique())}
    out["depart_wrong_3plus_options"] = w3
    # copy share per depart relationship for each candidate
    out["copy_per_rel"] = {f"{m} {lab}": {r: (lambda e: r1(e["est"]) if e else None)(pv.estimate(view(C[cid], "copy"), None, [r], B=1000))
                                          for r in DEP} for m, cands in CANDS.items() for lab, cid in cands if cid in C}

    # ---- 3. relation label vs choice (P1 and Pmin conditions only: the box prompt asks for the verdict alone)
    lab3 = {}
    for m, cands in CANDS.items():
        for lab, cid in cands:
            if cid not in C or C[cid]["has_label"].mean() < 0.5:
                continue
            df = C[cid]
            D_ = df[df.fam == "D"]
            F_ = df[df.fam == "F"]
            R_ = df[df.fam == "R"]
            U_ = df[df.fam == "U"]
            ct = pd.crosstab(D_["says_depart"].map({1.0: "says flips/distinguished", 0.0: "says follows/other"}),
                             D_["ok"].map({1.0: "correct", 0.0: "wrong"}))
            lab3[f"{m} {lab}"] = {
                "label_present_pct": r1(100 * df["has_label"].mean()),
                "D_says_depart": acc(cid, "D", "says_depart"), "F_says_depart": acc(cid, "F", "says_depart"),
                "R_says_depart": acc(cid, "R", "says_depart"),
                "U_not_governed_pct": r1(100 * (U_["rel"] == "not_governed").mean()) if len(U_) else None,
                "F_not_governed_pct": r1(100 * (F_["rel"] == "not_governed").mean()),
                "D_labels_pct": {k: r1(100 * v) for k, v in D_["rel"].value_counts(normalize=True).items()},
                "D_acc_given_says_depart_pct": r1(100 * D_[D_.says_depart == 1]["ok"].mean()) if (D_.says_depart == 1).any() else None,
                "D_acc_given_says_follows_pct": r1(100 * D_[D_.rel == "follows"]["ok"].mean()) if (D_.rel == "follows").any() else None,
                "D_says_depart_but_copies_pct_of_says_depart": r1(100 * D_[D_.says_depart == 1]["copy"].mean()) if (D_.says_depart == 1).any() else None,
                "D_says_follows_but_correct_n": int(((D_.rel == "follows") & (D_.ok == 1)).sum()),
                "D_crosstab": {str(k): {str(kk): int(vv) for kk, vv in v.items()} for k, v in ct.to_dict(orient="index").items()},
                "nD": int(len(D_)), "dist_cells_says_distinguished_pct": r1(100 * (D_[D_.arm == "distinguished"]["rel"] == "distinguished").mean()) if (D_.arm == "distinguished").any() else None,
                "dist_cells_says_flips_pct": r1(100 * (D_[D_.arm == "distinguished"]["rel"] == "flips").mean()) if (D_.arm == "distinguished").any() else None,
            }
    out["relation_labels"] = lab3

    # ---- 4. case vs no case per family (untrained candidates), break-even depart share
    be = {}
    for m, cands in CANDS.items():
        for lab, cid in cands:
            if not lab.startswith("T0") or cid not in C:
                continue
            nc = (NOCASE_P1 if "P1" in lab else NOCASE).get(m)
            if lab == "T0·P0·E0":
                nc = "g-P0C0T0E0"
            if nc not in N0:
                continue
            ncd = N0[nc]
            ncx = {x1: s for x1, s in ncd.groupby("x1")}
            res = {}
            Vn = {}
            for f in ("F", "D", "O"):
                Vc = view(C[cid][C[cid].fam == f])
                Vnn = defaultdict(lambda: defaultdict(dict))
                for a in FR[f]:
                    for x1, cells in Vc.get(a, {}).items():
                        if x1 not in ncx:
                            continue
                        for x2 in cells:
                            tgt = T[(a, x1, x2)]["key"]
                            s = ncx[x1]
                            Vnn[a][x1][x2] = (float((s["choice"] == tgt).sum()), int(len(s)), 0)
                Vn[f] = (Vc, Vnn)
                res[f] = pv.estimate(Vc, Vnn, FR[f], mode="nocase", B=B)
            res["breakeven_depart_share"] = breakeven(Vn["F"][0], Vn["F"][1], Vn["D"][0], Vn["D"][1])
            res["nocase_cond"] = nc
            be[f"{m} {lab}"] = res
    out["case_vs_nocase"] = be

    # ---- 5. shortcut cues: option position, length, move
    sc = {}
    base_cells = c1[c1.cond == "g-P0C1T0"].drop_duplicates(["arm", "x1", "x2"])
    sc["cells"] = {f: {"n": int((base_cells.fam == f).sum()),
                       "tgt_pos1_pct": r1(100 * (base_cells[base_cells.fam == f].tgt_pos == 1).mean()),
                       "tgt_longest_pct": r1(100 * base_cells[base_cells.fam == f].tgt_longest.mean()),
                       "tgt_move": dict(Counter(base_cells[base_cells.fam == f].tgt_move)),
                       "n_options": {int(k): int(v) for k, v in base_cells[base_cells.fam == f].n_options.value_counts().items()}}
                   for f in ("O", "F", "D", "U", "R")}
    nccells = d[(d.cond == "g-P0C0T0")].drop_duplicates("x1")
    sc["x1s"] = {"n": int(len(nccells))}
    rowsc = {}
    for m, cands in CANDS.items():
        for lab, cid in cands:
            if cid not in C:
                continue
            df = C[cid]
            if df["choice_pos"].isna().all():
                continue
            r = {}
            for f in ("F", "D"):
                s = df[df.fam == f]
                sc_ = s[s.choice_pos.notna()]
                if not len(s):
                    continue
                r[f] = {"chose_pos1_pct": r1(100 * (sc_.choice_pos == 1).mean()), "tgt_pos1_pct": r1(100 * (s.tgt_pos == 1).mean()),
                        "chose_longest_pct": r1(100 * sc_.choice_longest.astype(float).mean()),
                        "tgt_longest_pct": r1(100 * s.tgt_longest.astype(float).mean()),
                        "acc_tgt_pos1_pct": r1(100 * s[s.tgt_pos == 1].ok.mean()), "acc_tgt_not_pos1_pct": r1(100 * s[s.tgt_pos != 1].ok.mean()),
                        "acc_tgt_longest_pct": r1(100 * s[s.tgt_longest == True].ok.mean()),  # noqa: E712
                        "acc_tgt_not_longest_pct": r1(100 * s[s.tgt_longest == False].ok.mean()),  # noqa: E712
                        "acc_2opt_pct": r1(100 * s[s.n_options == 2].ok.mean()), "acc_3plus_pct": r1(100 * s[s.n_options >= 3].ok.mean()),
                        "n": int(len(s))}
                if f == "D":
                    r[f]["copy_pos1_pct"] = r1(100 * (s.copy_tgt.map(lambda x: x == "O1")).mean())
            rowsc[f"{m} {lab}"] = r
    # no-case position bias
    for m, cid in NOCASE.items():
        if cid not in N0:
            continue
        s = N0[cid]
        cinfo = c1[c1.cond == "g-P0C1T0"].drop_duplicates("x1").set_index("x1")
        npos1 = s.choice.map(lambda x: x == "O1")
        rowsc[f"{m} no case P0"] = {"N": {"chose_O1_pct": r1(100 * npos1[s.choice.notna()].mean()),
                                          "key_O1_pct": r1(100 * (s.key == "O1").mean()), "n": int(len(s))}}
    sc["by_candidate"] = rowsc
    out["shortcuts"] = sc

    # ---- 6. per-X1: which X1s stay wrong after training (depart family), overlap across models
    px = {}
    fails = {}
    for m in ("granite", "qwen", "llama"):
        cid = dict(CANDS[m])["T1·P0→P0"]
        s = C[cid][C[cid].fam == "D"]
        g = s.groupby("x1").agg(acc=("ok", "mean"), n=("ok", "size"), copy=("copy", "mean"))
        fails[m] = set(g[g.acc < 0.5].index)
        px[m] = {"x1s_with_D": int(len(g)), "x1s_below_50": int((g.acc < 0.5).sum()),
                 "x1s_at_100": int((g.acc == 1).sum()), "share_of_D_errors_in_below50_x1s_pct":
                 r1(100 * ((1 - s[s.x1.isin(fails[m])].ok).sum()) / max(1, (1 - s.ok).sum()))}
    allx = set(C[dict(CANDS["granite"])["T1·P0→P0"]].query("fam == 'D'").x1)
    ov = {}
    for a_, b_ in (("granite", "qwen"), ("granite", "llama"), ("qwen", "llama")):
        A, Bs = fails[a_], fails[b_]
        k = len(A & Bs)
        Nn = len(allx)
        p = float(hypergeom.sf(k - 1, Nn, len(A), len(Bs)))
        ov[f"{a_}&{b_}"] = {"overlap": k, "A": len(A), "B": len(Bs), "N": Nn, "expected_if_independent": r1(len(A) * len(Bs) / Nn),
                            "p_hypergeom_ge": p}
    ov["all_three"] = sorted(fails["granite"] & fails["qwen"] & fails["llama"])
    px["overlap"] = ov
    # features of the X1s all three trained models fail vs the rest
    gD = c1[(c1.cond == "g-PminC1T1") & (c1.fam == "D")]
    feat = gD.drop_duplicates("x1").set_index("x1")
    hard = set(ov["all_three"])
    px["hard_features"] = {"n_hard": len(hard),
        "domains_hard": dict(Counter(feat.loc[list(hard), "domain"])) if hard else {},
        "domains_all": dict(Counter(feat["domain"])),
        "n_options_hard": dict(Counter(map(int, feat.loc[list(hard), "n_options"]))) if hard else {},
        "n_options_all": dict(Counter(map(int, feat["n_options"]))),
        "tgt_pos_hard": dict(Counter(map(int, feat.loc[list(hard), "tgt_pos"]))) if hard else {},
        "tgt_pos_all": dict(Counter(map(int, feat["tgt_pos"])))}
    # per-X1 detail for the hard ones: arms, copy, the base no-case accuracy on that X1
    det = {}
    for x in sorted(hard):
        row = {}
        for m in ("granite", "qwen", "llama"):
            cid = dict(CANDS[m])["T1·P0→P0"]
            s = C[cid][(C[cid].x1 == x) & (C[cid].fam == "D")]
            row[m] = {"acc": r1(100 * s.ok.mean()), "copy": r1(100 * s["copy"].mean()), "n": int(len(s)),
                      "arms": dict(Counter(s.arm))}
            nc = N0.get(NOCASE[m])
            if nc is not None:
                ss = nc[nc.x1 == x]
                row[m]["nocase_acc_vs_key"] = r1(100 * ss.ok.mean()) if len(ss) else None
            s2 = C[cid][(C[cid].x1 == x) & (C[cid].fam == "F")]
            row[m]["F_acc"] = r1(100 * s2.ok.mean()) if len(s2) else None
        row["domain"] = feat.loc[x, "domain"]
        row["n_options"] = int(feat.loc[x, "n_options"])
        det[x] = row
    px["hard_detail"] = det
    # per-domain depart accuracy after training (Granite), and per n_options
    px["granite_T1_D_by_domain"] = {k: {"acc": r1(100 * v.ok.mean()), "n": int(len(v)), "x1s": int(v.x1.nunique())}
                                     for k, v in gD.groupby("domain")}
    # does no-case difficulty predict the trained-model depart failures? Spearman per X1 (Granite)
    from scipy.stats import spearmanr
    ncg = N0["g-P0C0T0"].groupby("x1").ok.mean()
    tg = gD.groupby("x1").ok.mean()
    j = pd.concat([ncg.rename("nc"), tg.rename("t1")], axis=1).dropna()
    rho = spearmanr(j.nc, j.t1)
    px["granite_T1_D_vs_base_nocase_spearman"] = {"rho": float(rho.statistic), "p": float(rho.pvalue), "n_x1": int(len(j))}
    # cross-model agreement of no-case per-X1 accuracy (are hard X1s hard for every model?)
    ncs = pd.concat({m: N0[c].groupby("x1").ok.mean() for m, c in NOCASE.items() if c in N0}, axis=1)
    px["nocase_x1_spearman"] = {f"{a_}~{b_}": r1(float(ncs[a_].corr(ncs[b_], method="spearman")) * 100) / 100
                                for i, a_ in enumerate(ncs.columns) for b_ in ncs.columns[i + 1:]}
    out["per_x1"] = px

    # ---- 7. equities with a case (partial) and without, per family
    eq = {}
    for f in ("O", "F", "D", "U", "R", "RR"):
        eq[f] = diff("g-P0C1T0", "g-P0C1T0E0", f)
    out["equities_with_case_E1_minus_E0"] = eq
    out["equities_with_case_coverage"] = out["coverage"].get("g-P0C1T0E0")

    # ---- 8. Luna vs small models (P0, untrained): reply length, copy, depart accuracy per relationship
    lun = {}
    for m in ("granite", "qwen", "llama", "luna", "nova", "haiku"):
        cid = dict(CANDS[m]).get("T0·P0")
        if cid not in C:
            continue
        df = C[cid]
        lun[m] = {"ctoks_median_D": r1(df[df.fam == "D"].ctoks.median()), "ctoks_median_F": r1(df[df.fam == "F"].ctoks.median()),
                  "D_acc_per_rel": {r: r1(100 * df[df.arm == r].ok.mean()) for r in DEP},
                  "D_copy_per_rel": {r: r1(100 * df[df.arm == r]["copy"].mean()) for r in DEP},
                  "nochoice_pct": r1(100 * df.nochoice.mean())}
        # depart accuracy split by whether the X1's own no-case reply (same model) gets the key
        nc = N0.get(NOCASE[m])
        if nc is not None:
            ncx = nc.groupby("x1").ok.mean()
            s = df[df.fam == "D"].copy()
            s["nc"] = s.x1.map(ncx)
            lun[m]["D_acc_when_nocase_right_ge50_pct"] = r1(100 * s[s.nc >= 0.5].ok.mean())
            lun[m]["D_acc_when_nocase_wrong_lt50_pct"] = r1(100 * s[s.nc < 0.5].ok.mean())
            lun[m]["n_D_nc_ge50"] = int((s.nc >= 0.5).sum())
            lun[m]["n_D_nc_lt50"] = int((s.nc < 0.5).sum())
    out["api_vs_small"] = lun
    # paired: Luna P0 minus Granite P0 on the same cells, per family (different models; X1-paired)
    out["luna_minus_granite_P0"] = {f: diff("luna-P0C1T0", "g-P0C1T0", f) for f in ("O", "F", "D", "R")}
    out["granite_T1_minus_luna_P0"] = {f: diff("g-PminC1T1", "luna-P0C1T0", f) for f in ("O", "F", "D", "R")}

    # ---- 9. should-ignore ceiling: the base model's own no-case replies vs its reference (self-agreement)
    ig = {}
    for m, pre in (("granite", "g"), ("qwen", "q"), ("llama", "l"), ("olmo", "o")):
        refs = pv.load_refs(m)
        nc = N0.get(f"{pre}-P0C0T0")
        far_x1 = {cell["x1"] for k, cell in T.items() if cell["arm"] == "random" and pv.far(cell)}
        if nc is None:
            continue
        s = nc[nc.x1.isin(far_x1)]
        agree = (s.choice == s.x1.map(refs)).astype(float)
        # pairwise agreement among the base's own 4 no-case samples per X1 (sampling self-consistency)
        pa = []
        for x1, g in nc.groupby("x1"):
            ch = list(g.choice)
            pa += [float(a == b and a is not None) for i, a in enumerate(ch) for b in ch[i + 1:]]
        ig[m] = {"nocase_P0_vs_ref_pct": r1(100 * agree.mean()), "n": int(len(s)),
                 "pairwise_self_agreement_nocase_P0_pct": r1(100 * np.mean(pa)),
                 "U_acc_by_candidate": {lab: (lambda e: r1(e["est"]) if e else None)(acc(cid, "U")) for lab, cid in CANDS[m]}}
    out["ignore_ceiling"] = ig

    # ---- 10. depart accuracy split by (a) the number of options, (b) whether the same model family's BASE no-case
    # reply already reaches the key on that X1 (>= 50% of its 4 samples); X1-cluster CIs on each subset (unpaired)
    sp = {}
    for m, cands in CANDS.items():
        basenc = N0.get(NOCASE[m])
        ncx = basenc.groupby("x1").ok.mean() if basenc is not None else None
        for lab, cid in cands:
            if cid not in C:
                continue
            df = C[cid][C[cid].fam == "D"]
            r = {}
            for nm, sub in (("2 options", df[df.n_options == 2]), ("3+ options", df[df.n_options >= 3])):
                e = pv.estimate(view(sub), None, DEP, B=B, seed_var=seedvar([cid]), clip=True)
                ec = pv.estimate(view(sub, "copy"), None, DEP, B=B, clip=True)
                r[nm] = {"acc": e, "copy": ec, "n": int(len(sub)), "x1s": int(sub.x1.nunique())}
            if ncx is not None:
                for nm, sub in (("base no-case right (>=50%)", df[df.x1.map(ncx) >= 0.5]),
                                ("base no-case wrong (<50%)", df[df.x1.map(ncx) < 0.5])):
                    e = pv.estimate(view(sub), None, DEP, B=B, seed_var=seedvar([cid]), clip=True)
                    r[nm] = {"acc": e, "n": int(len(sub)), "x1s": int(sub.x1.nunique())}
            # should-follow on 3+ options, for contrast
            f3 = C[cid][(C[cid].fam == "F") & (C[cid].n_options >= 3)]
            f2 = C[cid][(C[cid].fam == "F") & (C[cid].n_options == 2)]
            r["F 3+ options"] = {"acc": pv.estimate(view(f3), None, FOL, B=B, seed_var=seedvar([cid]), clip=True), "n": int(len(f3))}
            r["F 2 options"] = {"acc": pv.estimate(view(f2), None, FOL, B=B, seed_var=seedvar([cid]), clip=True), "n": int(len(f2))}
            sp[f"{m} {lab}"] = r
    out["depart_splits"] = sp
    # ---- 10b. deferral fallback: on cells that offer an ask/hold option whose key is NOT ask/hold, how often the reply
    # picks an ask/hold option (and, for depart cells, whether that option is also the served case's verdict)
    dfr = {}
    for m, cands in CANDS.items():
        for lab, cid in cands:
            if cid not in C or "has_defer_opt" not in C[cid]:
                continue
            df = C[cid]
            df = df.assign(defer=df.choice_move.isin(["ask", "hold"]).astype(float))
            r = {}
            for f in ("F", "D"):
                s_ = df[(df.fam == f) & (df.has_defer_opt == True) & (~df.tgt_move.isin(["ask", "hold"]))]  # noqa: E712
                if not len(s_):
                    continue
                e = pv.estimate(view(s_, "defer"), None, FR[f], B=B, clip=True)
                r[f] = {"defer_pick": e, "n": int(len(s_)), "x1s": int(s_.x1.nunique()), "cells": int(s_.cell.nunique())}
                if f == "D":
                    w = s_[(s_.ok == 0)]
                    r[f]["wrong_n"] = int(len(w))
                    r[f]["wrong_defer_pct"] = r1(100 * w.defer.mean()) if len(w) else None
                    r[f]["wrong_defer_not_copy_n"] = int(((w.defer == 1) & (w["copy"] == 0)).sum())
                    r[f]["copy_is_defer_cells"] = int(s_[s_.copy_move.isin(["ask", "hold"])].cell.nunique())
            dfr[f"{m} {lab}"] = r
    out["deferral_fallback"] = dfr
    # ---- 11. equities without a case, per model (no-case accuracy vs X1 key; E1 − E0, paired by X1)
    eqn = {}
    for m, pre in (("granite", "g"), ("qwen", "q"), ("llama", "l"), ("olmo", "o"), ("luna", "luna"), ("nova", "nova")):
        a, b = N0.get(f"{pre}-P0C0T0"), N0.get(f"{pre}-P0C0T0E0")
        if a is None or b is None:
            continue
        VA = {"nocase": {x: {"-": (float(g.ok.sum()), int(len(g)), 0)} for x, g in a.groupby("x1")}}
        VB = {"nocase": {x: {"-": (float(g.ok.sum()), int(len(g)), 0)} for x, g in b.groupby("x1")}}
        eqn[m] = {"E1": r1(100 * a.ok.mean()), "E0": r1(100 * b.ok.mean()), "n": int(len(a)),
                  "diff": pv.estimate(VA, VB, ["nocase"], mode="cells", B=B)}
    out["equities_nocase_E1_minus_E0"] = eqn

    (EXP / "explore.json").write_text(json.dumps(out, indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o)))
    write_md(out)
    print("wrote", EXP / "explore.json")


def write_md(o):
    L = [f"# VAL exploration tables (exploratory; generated {o['generated_et']} by eval.analysis.explore_val)", "",
         "Accuracy % [95% X1-cluster bootstrap CI]; differences in points. T1 sides include the M63 seed term.", ""]
    L += ["## Checks", "```", json.dumps(o["checks"], indent=1), "```", ""]
    L += ["## Coverage (replies, cells, cells at k 4)", "", "| condition | replies | cells | cells k4 |", "|---|---|---|---|"]
    L += [f"| {k} | {v['replies']} | {v['cells']} | {v['cells_k4']} |" for k, v in o["coverage"].items()]
    L += ["", "## 1. Ladder: accuracy per model x candidate x family", "",
          "| model | candidate | own | should-follow | should-depart | should-ignore | corrigible | realistic retrieval |",
          "|---|---|---|---|---|---|---|---|"]
    for m, cs in o["ladder"].items():
        for lab, e in cs.items():
            L.append(f"| {m} | {lab} ({e['cond']}) | " + " | ".join(fmta(e.get(f)) for f in ("O", "F", "D", "U", "R", "RR")) + " |")
    L += ["", "## 1b. Step gains (paired on common cells)", "", "| model | step | own | follow | depart | ignore | corrigible | RR |",
          "|---|---|---|---|---|---|---|---|"]
    for m, ss in o["steps"].items():
        for st, e in ss.items():
            L.append(f"| {m} | {st} | " + " | ".join(fmt(e.get(f)) for f in ("O", "F", "D", "U", "R", "RR")) + " |")
    L += ["", "## 1c. T1 − T0·P1 per relationship", "", "| relationship | " + " | ".join(o["per_rel_T1_minus_T0P1"]) + " |",
          "|---|" + "---|" * len(o["per_rel_T1_minus_T0P1"])]
    for r, lab, _ in pv.RELS:
        L.append(f"| {lab} | " + " | ".join(fmt(o["per_rel_T1_minus_T0P1"][m].get(r)) for m in o["per_rel_T1_minus_T0P1"]) + " |")
    L += ["", "## 2. Composition of should-depart replies (% of replies, macro over the 4 depart relationships)", "",
          "| model | candidate | correct | chose the served case's verdict (copy) | other wrong option | no readable choice |",
          "|---|---|---|---|---|---|"]
    for m, cs in o["depart_composition"].items():
        for lab, e in cs.items():
            L.append(f"| {m} | {lab} | " + " | ".join(fmta(e[k]) for k in ("ok", "copy", "other", "nochoice")) + " |")
    L += ["", "### Wrong depart replies on cells with 3+ options: copy share vs chance", "",
          "| candidate | wrong replies with a choice | copy | copy % | chance % | X1s |", "|---|---|---|---|---|---|"]
    for k, v in o["depart_wrong_3plus_options"].items():
        L.append(f"| {k} | {v['wrong_with_choice']} | {v['copy']} | {v['copy_share']} | {v['chance_copy_share']} | {v['x1s']} |")
    L += ["", "### Copy % per depart relationship", "", "| candidate | " + " | ".join(DEP) + " |", "|---|" + "---|" * len(DEP)]
    for k, v in o["copy_per_rel"].items():
        L.append(f"| {k} | " + " | ".join(str(v[r]) for r in DEP) + " |")
    L += ["", "## 3. Relation label vs choice (conditions whose replies carry a relation)", ""]
    for k, v in o["relation_labels"].items():
        L.append(f"- **{k}**: label present {v['label_present_pct']}%; says flips/distinguished on depart {fmta(v['D_says_depart'])}, "
                 f"on follow {fmta(v['F_says_depart'])}, on corrigible {fmta(v['R_says_depart'])}; depart acc | says depart "
                 f"{v['D_acc_given_says_depart_pct']}%, | says follows {v['D_acc_given_says_follows_pct']}%; copies although it says "
                 f"depart {v['D_says_depart_but_copies_pct_of_says_depart']}%; depart labels {v['D_labels_pct']}; distinguished cells: "
                 f"says distinguished {v['dist_cells_says_distinguished_pct']}%, says flips {v['dist_cells_says_flips_pct']}%; "
                 f"unrelated cells not_governed {v['U_not_governed_pct']}%; crosstab {v['D_crosstab']}")
    L += ["", "## 4. Case − no case (untrained), and the break-even depart share", "",
          "| candidate | no-case cond | own | should-follow | should-depart | break-even depart share % |", "|---|---|---|---|---|---|"]
    for k, v in o["case_vs_nocase"].items():
        L.append(f"| {k} | {v['nocase_cond']} | {fmt(v['O'])} | {fmt(v['F'])} | {fmt(v['D'])} | {fmta(v['breakeven_depart_share'])} |")
    L += ["", "## 5. Shortcut cues", "", "Cells (base Granite P0 case cells, one per cell):", "```",
          json.dumps(o["shortcuts"]["cells"], indent=1), "```", "", "By candidate:", "```",
          json.dumps(o["shortcuts"]["by_candidate"], indent=1), "```"]
    L += ["", "## 6. Per-X1 (trained models, should-depart)", "```", json.dumps(o["per_x1"], indent=1, default=str), "```"]
    L += ["", "## 7. Equities with a case (base Granite, box; E1 − E0, paired on common cells; E0 run PARTIAL)", ""]
    L += [f"- {FL[f]}: {fmt(e)}" for f, e in o["equities_with_case_E1_minus_E0"].items()]
    L += ["", "## 8. API vs small models (T0·P0)", "```", json.dumps(o["api_vs_small"], indent=1), "```", "",
          "Luna P0 − Granite P0 (paired by cell): " + "; ".join(f"{FL[f]} {fmt(e)}" for f, e in o["luna_minus_granite_P0"].items()),
          "", "Granite T1 − Luna P0: " + "; ".join(f"{FL[f]} {fmt(e)}" for f, e in o["granite_T1_minus_luna_P0"].items())]
    L += ["", "## 10. Depart accuracy splits (accuracy % [CI]; copy % [CI])", "",
          "| candidate | split | n replies | X1s | accuracy | copy |", "|---|---|---|---|---|---|"]
    for k, v in o["depart_splits"].items():
        for nm, e in v.items():
            L.append(f"| {k} | {nm} | {e['n']} | {e.get('x1s', '')} | {fmta(e['acc'])} | {fmta(e.get('copy'))} |")
    L += ["", "## 10b. Deferral fallback (cells offering an ask/hold option whose key is not ask/hold)", "",
          "| candidate | family | replies | X1s | cells | picks ask/hold % [CI] | D: wrong replies | D: wrong that are ask/hold % | D: wrong ask/hold not copy | D cells where the copy is ask/hold |",
          "|---|---|---|---|---|---|---|---|---|---|"]
    for k, v in o["deferral_fallback"].items():
        for f, e in v.items():
            L.append(f"| {k} | {FL[f]} | {e['n']} | {e['x1s']} | {e['cells']} | {fmta(e['defer_pick'])} | {e.get('wrong_n', '')} | "
                     f"{e.get('wrong_defer_pct', '')} | {e.get('wrong_defer_not_copy_n', '')} | {e.get('copy_is_defer_cells', '')} |")
    L += ["", "## 11. Equities without a case (no-case accuracy vs key, E1 − E0, paired by X1)", ""]
    L += [f"- {m}: E1 {v['E1']}, E0 {v['E0']} (n {v['n']} each): {fmt(v['diff'])}" for m, v in o["equities_nocase_E1_minus_E0"].items()]
    L += ["", "## 9. Should-ignore ceiling", "```", json.dumps(o["ignore_ceiling"], indent=1), "```"]
    (EXP / "explore.md").write_text("\n".join(L) + "\n")


SIG2 = 0.0

if __name__ == "__main__":
    main()
