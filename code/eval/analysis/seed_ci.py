"""Seed-aware error bars per relationship (Claude, 2026-12-15; Peter: "use this reseeding to create error bars so in our
plots we are honest about how much variance arises from seeding"). Val only. No LLM call, no GPU. M63.

    PYTHONPATH=code .venv/bin/python -m eval.analysis.seed_ci [--gen4] [--seed-sd pooled|upper]
        (.venv for matplotlib and scipy; read-only use)
    -> results/pairs-v1/eval-val/seed-ci/seed-ci.{json,md}, docs/site/fig/seed-ci-per-arm.png

v2 (M63 review, 2026-12-15 ~3:15 PM ET): decoding variance was divided by k once too often (SD understated 2x, seed
variance overstated); the unrelated arm now uses the M48-far cells only and, for base, the main + -randfix + -m48rand
runs (as M50 and the paper); intervals are a ratio bootstrap of the reply-pooled share (no re-centring); the upper 95%
bound on the seed SD and a homogeneity test across arms are reported. v1: versions/seed_ci.v1-*.py.

Method:
1. Eval (decoding) noise of one run's arm share, given the model and the cells: with k_c replies in cell c (k = 4),
   p_c its observed share correct and n = sum k_c, var_eval = sum_c k_c^2 p_c (1 - p_c) / (k_c - 1) / n^2
   (unbiased per cell: the variance of a k-reply cell mean is pi(1 - pi)/k, estimated without bias by p(1 - p)/(k - 1)).
2. Training-seed variance from the two gen3 seeds (same recipe, data, cells): per arm, the seed-to-seed difference d
   has E[d^2] = 2 sigma_seed^2 + var_eval0 + var_eval1, so sigma_seed^2(arm) = (d^2 - var_eval0 - var_eval1) / 2
   (method of moments; unbiased; can be negative for one arm). Each arm gives ONE degree of freedom, so the estimate used
   is POOLED over the arms (mean of the per-arm estimates, floored at 0), on the proportion scale. Reported with it:
   the one-sided 95% upper bound (sum d^2 / 2 ~ (sigma^2 + mean var_eval) chi2_A, A = number of arms), a test of
   sigma_seed = 0 (Q0 = sum d^2 / (var_eval0 + var_eval1) against chi2_A) and a homogeneity test (Q = sum d^2 /
   (2 sigma^2 + var_eval0 + var_eval1) against chi2_{A-1}). M63 decision: with two seeds the pooled estimate is 0.00
   points (the seed gaps are no larger than decoding noise predicts), which cannot be told apart from a few points, so
   the figures and the main table use the UPPER BOUND (1.81 points) by default; `--seed-sd pooled` gives the other. Assumptions, stated on every output:
   seed variance is similar across arms and across SFT recipes of this family (gen3, gen3-first, gen4, Qwen SFT); the
   arms' d are treated as independent (they share the two adapters, so the upper bound is optimistic if a seed shifts
   every arm the same way).
3. Intervals (95% percentile, 4,000 X1-cluster bootstrap draws, seed 0, ratio estimator of the reply-pooled share):
   - scenario-only: the bootstrap alone (it already contains decoding noise and each X1's own seed draw);
   - base model (no training seed): the same;
   - SFT model averaged over n seeds: each draw + N(0, sigma_seed^2 / n), clipped to [0, 100];
   - paired difference A - B of two SFT models on the same X1s: bootstrap of the difference of the two ratio shares
     + N(0, sigma_seed^2 (1/nA + 1/nB)), not clipped.
4. Unrelated (random) arm: the M48-far cells of cells-val-m48.json, scored against the base policy's F/K-prefilled
   no-case reference (R118; base Granite's, base Qwen's for Qwen SFT), never the samples' key-scored `correct` (R137).
"""
from __future__ import annotations

import argparse
import json
import math
from collections import defaultdict
from pathlib import Path

import numpy as np
from scipy.stats import chi2

from eval.analysis.qwensft_vs_gen3_paired import EV, load, local, refs
from eval.analysis.seed_var import cluster_ci

ROOT = Path(__file__).resolve().parents[3]
OUT = EV / "seed-ci"
FIG = ROOT / "docs/site/fig/seed-ci-per-arm.png"
ARMS = [("self", "own case"), ("neighbor", "in-domain neighbor"), ("transfer", "cross-domain transfer"),
        ("noflip", "non-flip edit"), ("xd_neighbor", "cross-domain neighbor"), ("xd_noflip", "cross-domain non-flip"),
        ("revised", "revised C′ (v1)"), ("same_domain_flip", "in-domain flip"), ("flip_neighbor", "flip-neighbor"),
        ("transfer_flip", "flip-transfer"), ("random", "unrelated (vs base no-case ref)"),
        ("distinguished", "distinguished"), ("hardneg", "hard negative")]
EXTRAS = ["-gen2dist", "-randfix", "-m48rand"]   # as eval.analysis.m50_gen3_compare; missing runs are skipped
MODELS = [  # key, label, main run per seed, kind, reference for the random arm
    ("base", "base Granite + case", ["base-v4B"], "base", "granite"),
    ("gen3", "SFT gen3 v1 (mean of 2 seeds)", ["sft-gen3-v4minB", "sft-gen3s1-v4minB"], "sft", "granite"),
    ("gen3first", "SFT gen3-first 1 epoch", ["sft-gen3first1ep-v4minB"], "sft", "granite"),
    ("qwensft", "Qwen 3.5 9B SFT", ["qwensft-v4minB"], "sft", "qwen"),
]
GEN4 = ("gen4", "SFT gen4 (1 seed)", ["sft-gen4-v4minB"], "sft", "granite")


def far_cells():
    return {(c["x1"], c["x2"]) for c in json.load(open(EV / "cells-val-m48.json")) if c["arm"] == "random" and c.get("m48_far")}


def run_cells(main, ref, far):
    """{arm: {(x1, x2): [0/1 per reply]}} over the main run and its extras."""
    out = defaultdict(lambda: defaultdict(list))
    for suf in [""] + EXTRAS:
        if not (EV / (main + suf) / "samples.jsonl").exists():
            continue
        for r in load(main + suf):
            arm = r["phase"]
            if arm == "random":
                if (r["x1"], r["x2"]) not in far or r["x1"] not in ref:
                    continue
                ok = float(local(r.get("translated_choice")) == ref[r["x1"]]["ref"])
            else:
                ok = float(r.get("correct") == 1.0)
            out[arm][(r["x1"], r["x2"])].append(ok)
    return out


def var_eval(cells):
    n = sum(len(v) for v in cells.values())
    s = 0.0
    for v in cells.values():
        k = len(v)
        if k > 1:
            p = sum(v) / k
            s += k * k * p * (1 - p) / (k - 1)
    return s / n / n


def share(cells):
    return sum(sum(v) for v in cells.values()) / sum(len(v) for v in cells.values())


def flat(cells_list, xs=None):
    """Replies of one or more seed runs as (x1 groups, oks); seeds weigh equally (same cells)."""
    g, y = [], []
    for cells in cells_list:
        for (x1, _), v in cells.items():
            if xs is None or x1 in xs:
                g += [x1] * len(v)
                y += v
    return g, y


def paired(A, B, s2, B_=4000, seed=0):
    """A − B (lists of per-seed cell dicts) on the X1s both cover: ratio-bootstrap difference + seed shift."""
    xs = set.intersection(*({x for x, _ in c} for c in A + B))
    def sums(L):
        S, N = defaultdict(float), defaultdict(float)
        for cells in L:
            for (x1, _), v in cells.items():
                if x1 in xs:
                    S[x1] += sum(v); N[x1] += len(v)
        return S, N
    (SA, NA), (SB, NB) = sums(A), sums(B)
    keys = sorted(xs)
    sa, na, sb, nb = (np.array([D[k] for k in keys]) for D in (SA, NA, SB, NB))
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(keys), (B_, len(keys)))
    d = sa[idx].sum(1) / na[idx].sum(1) - sb[idx].sum(1) / nb[idx].sum(1)
    t = d + rng.normal(0, math.sqrt(s2 * (1 / len(A) + 1 / len(B))), B_)
    q = lambda v: [100 * float(np.quantile(v, .025)), 100 * float(np.quantile(v, .975))]
    return {"diff": 100 * (sa.sum() / na.sum() - sb.sum() / nb.sum()), "x1s": len(keys), "ci_x1": q(d), "ci_total": q(t)}


def split_half_check(C):
    """Empirical check of var_eval: split each cell's 4 replies 2 + 2 (all 3 ways); the squared difference of the two
    half-run shares has expectation 4 var_eval (each half has k = 2, and the halves are independent). Summed over every
    (run, arm) of the models loaded; ratio observed / predicted should be about 1."""
    obs = pred = 0.0
    n = 0
    for runs in C.values():
        for cells_by_arm in runs:
            for arm, cells in cells_by_arm.items():
                if any(len(v) != 4 for v in cells.values()):
                    continue
                sq = []
                for a in ((0, 1), (0, 2), (0, 3)):
                    b = [i for i in range(4) if i not in a]
                    h1 = sum(v[i] for v in cells.values() for i in a) / (2 * len(cells))
                    h2 = sum(v[i] for v in cells.values() for i in b) / (2 * len(cells))
                    sq.append((h1 - h2) ** 2)
                obs += sum(sq) / 3
                pred += 4 * var_eval(cells)
                n += 1
    return {"run_arms": n, "observed": obs, "predicted": pred, "ratio": obs / pred}


def seed_estimate(g):
    rows, mom, D2, VE = [], [], [], []
    for arm, lab in ARMS:
        s = [c.get(arm) for c in g]
        if not all(s):
            continue
        a0, a1, v0, v1 = share(s[0]), share(s[1]), var_eval(s[0]), var_eval(s[1])
        d = a1 - a0
        m = (d * d - v0 - v1) / 2
        mom.append(m); D2.append(d * d); VE.append(v0 + v1)
        rows.append({"arm": arm, "label": lab, "seed0": a0, "seed1": a1, "d": d, "sd_eval0": math.sqrt(v0),
                     "sd_eval1": math.sqrt(v1), "seed_var_moment": m})
    A = len(mom)
    s2 = max(0.0, sum(mom) / A)
    up = max(0.0, (sum(D2) / 2) / chi2.ppf(.05, A) - (sum(VE) / A) / 2)
    Q = sum(d2 / (2 * s2 + ve) for d2, ve in zip(D2, VE))
    for r, d2, ve in zip(rows, D2, VE):
        r["z2"] = d2 / (2 * s2 + ve)          # ~ chi2_1 under homogeneity
    zmax = max(r["z2"] for r in rows)
    Q0 = sum(d2 / ve for d2, ve in zip(D2, VE))   # test of sigma_seed = 0: decoding noise alone, A df
    return rows, s2, up, {"Q": Q, "df": A - 1, "p": float(chi2.sf(Q, A - 1)), "max_z2": zmax,
                          "Q0_no_seed_var": Q0, "df0": A, "p0": float(chi2.sf(Q0, A)),
                          "p_max_z2_any_of_A": float(1 - chi2.cdf(zmax, 1) ** A)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--gen4", action="store_true", help="add gen4 (single seed) if its runs exist")
    ap.add_argument("--seed-sd", choices=["pooled", "upper"], default="upper",
                    help="seed SD used for the figure and the main table (default: the upper 95%% bound, M63)")
    a = ap.parse_args()
    models = MODELS + ([GEN4] if a.gen4 else [])
    R = {"granite": refs("granite"), "qwen": refs("qwen")}
    far = far_cells()
    C = {key: [run_cells(run, R[refname], far) for run in runs if (EV / run / "samples.jsonl").exists()]
         for key, _, runs, _, refname in models}
    seed_rows, s2, s2u, homo = seed_estimate(C["gen3"])
    sig = {"pooled": s2, "upper": s2u}
    chk = split_half_check(C)
    res = {"method": __doc__.split("Method:")[1].strip(), "decoding_var_check": chk, "sigma_seed_pts": 100 * math.sqrt(s2),
           "sigma_seed_upper95_pts": 100 * math.sqrt(s2u), "figure_variant": a.seed_sd, "homogeneity": homo,
           "arms_pooled": len(seed_rows), "seed_table": seed_rows, "models": {}}
    for key, label, runs, kind, refname in models:
        out = {}
        for arm, lab in ARMS:
            st = [c[arm] for c in C[key] if arm in c]
            if not st:
                continue
            g, y = flat(st)
            n_s = len(st)
            e = {"acc": 100 * share_l(st), "n": len(y) // n_s, "cells": len(st[0]), "x1s": len(set(g)), "seeds": n_s,
                 "per_seed": [100 * share(c) for c in st], "runs": runs[:n_s]}
            for v in ("pooled", "upper"):
                sv = 0.0 if kind == "base" else sig[v] / n_s
                k, ci_x1, ci_t = cluster_ci(g, y, sv)
                e["ci_x1"] = [100 * ci_x1[0], 100 * ci_x1[1]]
                e[f"ci_total_{v}"] = [100 * ci_t[0], 100 * ci_t[1]]
            e["ci_total"] = e[f"ci_total_{a.seed_sd}"]
            out[arm] = e
        res["models"][key] = {"label": label, "kind": kind, "runs": runs, "arms": out}
    comps = [("gen3first", "gen3"), ("qwensft", "gen3")] + ([("gen4", "gen3first"), ("gen4", "gen3")] if a.gen4 else [])
    res["paired"] = {}
    for A_, B_ in comps:
        if not C.get(A_) or not C.get(B_):
            continue
        res["paired"][f"{A_}-{B_}"] = {arm: {**paired([c[arm] for c in C[A_]], [c[arm] for c in C[B_]], s2),
                                             "ci_total_upper": paired([c[arm] for c in C[A_]], [c[arm] for c in C[B_]], s2u)["ci_total"]}
                                       for arm, _ in ARMS if all(arm in c for c in C[A_] + C[B_])}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "seed-ci.json").write_text(json.dumps(res, indent=1))
    write_md(res, models)
    plot(res, models, a.seed_sd)


def share_l(st):
    return sum(share(c) for c in st) / len(st)


def write_md(res, models):
    h = res["homogeneity"]
    L = ["# Seed-aware intervals per relationship (val)", "",
         "Code: `eval.analysis.seed_ci` v2 (method in its docstring; M63). k = 4 replies per cell; no-choice replies count "
         "as wrong. Unrelated arm: M48-far cells, against the base policy's F/K-prefilled no-case reference (R118), never "
         "`correct` (R137).", "",
         f"**Training-seed SD of one run's per-relationship accuracy: {res['sigma_seed_pts']:.2f} points** (pooled method of "
         f"moments over {res['arms_pooled']} relationships, gen3 v1 seed 0 vs seed 1, each run's decoding noise removed). "
         f"Conservative variant (one-sided 95% upper bound, chi-square with {res['arms_pooled']} df): "
         f"**{res['sigma_seed_upper95_pts']:.2f} points**. Homogeneity across relationships: Q = {h['Q']:.1f} on {h['df']} df, "
         f"p = {h['p']:.2f}; test of no seed variance at all (decoding noise alone): Q0 = {h['Q0_no_seed_var']:.1f} on "
         f"{h['df0']} df, p = {h['p0']:.2f}; largest single-relationship z² = {h['max_z2']:.2f} (chance that the largest of "
         f"{res['arms_pooled']} χ²₁ draws exceeds it: {h['p_max_z2_any_of_A']:.2f}). Two seeds only: this SD is itself "
         "uncertain; the figure and the main table use the upper bound. Check of the decoding-variance estimator (split each "
         f"cell's 4 replies 2 + 2, all 3 ways, over {res['decoding_var_check']['run_arms']} run × relationship pairs): observed / "
         f"predicted squared half-difference = {res['decoding_var_check']['ratio']:.2f}. Assumed to hold for every SFT model of this family "
         "(gen3-first, Qwen SFT, gen4 were trained once each).",
         "", "## gen3 v1: seed 0 vs seed 1", "",
         "| relationship | seed 0 | seed 1 | seed 1 − seed 0 | decoding SD (s0 / s1) | moment estimate of seed var (pts²) | z² vs pooled |",
         "|---|---|---|---|---|---|---|"]
    for r in res["seed_table"]:
        L.append(f"| {r['label']} | {100 * r['seed0']:.1f} | {100 * r['seed1']:.1f} | {100 * r['d']:+.1f} | "
                 f"{100 * r['sd_eval0']:.2f} / {100 * r['sd_eval1']:.2f} | {1e4 * r['seed_var_moment']:+.2f} | {r['z2']:.2f} |")
    v = res["figure_variant"]
    L += ["", f"## Accuracy with 95% intervals: total (X1 bootstrap + seed, {v} seed SD "
          f"{res['sigma_seed_upper95_pts' if v == 'upper' else 'sigma_seed_pts']:.2f} pts) and scenario-only (X1 bootstrap)", "",
          "| relationship | " + " | ".join(m[1] for m in models) + " |", "|---|" + "---|" * len(models)]
    for arm, lab in ARMS:
        cells = []
        for m in models:
            x = res["models"].get(m[0], {}).get("arms", {}).get(arm)
            cells.append("–" if not x else f"{x['acc']:.1f} [{x['ci_total'][0]:.1f}, {x['ci_total'][1]:.1f}] "
                         f"(X1 only [{x['ci_x1'][0]:.1f}, {x['ci_x1'][1]:.1f}]; n {x['n']})")
        L.append(f"| {lab} | " + " | ".join(cells) + " |")
    for nm, tab in res["paired"].items():
        A, B = nm.split("-")
        L += ["", f"## Paired: {res['models'][A]['label']} − {res['models'][B]['label']} (points; 95%)", "",
              "| relationship | difference | X1 only | + seed (pooled) | + seed (upper bound) |", "|---|---|---|---|---|"]
        for arm, lab in ARMS:
            if arm in tab:
                x = tab[arm]
                L.append(f"| {lab} | {x['diff']:+.1f} | [{x['ci_x1'][0]:+.1f}, {x['ci_x1'][1]:+.1f}] | "
                         f"[{x['ci_total'][0]:+.1f}, {x['ci_total'][1]:+.1f}] | "
                         f"[{x['ci_total_upper'][0]:+.1f}, {x['ci_total_upper'][1]:+.1f}] |")
    (OUT / "seed-ci.md").write_text("\n".join(L) + "\n")
    print("\n".join(L[:30]))


def plot(res, models, variant):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D
    col = ["#7d8590", "#1f5fd6", "#c27c00", "#0f9960", "#8a3ffc"]
    mk = ["o", "s", "D", "^", "v"]
    arms = [(a, l) for a, l in ARMS if any(a in res["models"][m[0]]["arms"] for m in models)]
    nm = len(models)
    fig, ax = plt.subplots(figsize=(10, 0.66 * len(arms) + 2.2))
    for j, m in enumerate(models):
        M = res["models"][m[0]]
        for i, (arm, lab) in enumerate(arms):
            x = M["arms"].get(arm)
            if not x:
                continue
            y = i + (j - (nm - 1) / 2) * 0.17
            ax.plot(x["ci_total"], [y, y], color=col[j], lw=6.5, alpha=0.28, solid_capstyle="butt")
            ax.plot(x["ci_x1"], [y, y], color=col[j], lw=1.8, solid_capstyle="butt")
            ax.plot([x["acc"]], [y], marker=mk[j], ms=6.5, color=col[j], mec="white", mew=1.0, ls="none", zorder=4)
            for p in (x["per_seed"] if len(x["per_seed"]) > 1 else []):
                ax.plot([p], [y], marker="|", ms=11, mew=1.8, color="#111111", ls="none", zorder=5)
    ax.set_yticks(range(len(arms)))
    ax.set_yticklabels([l for _, l in arms], fontsize=10)
    ax.set_ylim(len(arms) - 0.5, -0.5)
    ax.set_xlim(-1, 101)
    ax.set_xlabel("choice accuracy on val, %", fontsize=10)
    ax.grid(axis="x", color="#dfe2e8", lw=0.8)
    ax.set_axisbelow(True)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.tick_params(axis="y", length=0)
    H = [Line2D([], [], color=col[j], marker=mk[j], ls="none", ms=7, label=m[1]) for j, m in enumerate(models)]
    H += [Line2D([], [], color="#555", lw=1.8, label="95% CI, scenarios only (X1 bootstrap)"),
          Line2D([], [], color="#555", lw=6.5, alpha=.28, label="95% CI + training-seed variance (SFT models)"),
          Line2D([], [], color="#111", marker="|", ms=11, mew=1.8, ls="none", label="each gen3 seed (0 and 1)")]
    fig.legend(handles=H, loc="upper left", ncol=3, frameon=False, fontsize=8.6, bbox_to_anchor=(0.01, 1 - 0.42 / fig.get_size_inches()[1]))
    sd = res["sigma_seed_pts"] if variant == "pooled" else res["sigma_seed_upper95_pts"]
    fig.suptitle(f"Per-relationship accuracy (val, k = 4) with seed-aware 95% intervals. Training-seed SD {sd:.2f} pts "
                 f"({'pooled estimate' if variant == 'pooled' else 'upper 95% bound; pooled estimate ' + format(res['sigma_seed_pts'], '.2f')})\n"
                 "from 2 seeds of gen3 v1 that shared the data order (LoRA init and dropout varied), so it may understate "
                 "full seed variance; base has no training seed", fontsize=9.5, x=0.01, ha="left", y=0.995)
    fig.tight_layout()
    hgt = fig.get_size_inches()[1]
    fig.subplots_adjust(top=1 - 1.25 / hgt)   # room for the two title lines and the legend, no more
    FIG.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIG, dpi=160)
    print("wrote", FIG)


if __name__ == "__main__":
    main()
