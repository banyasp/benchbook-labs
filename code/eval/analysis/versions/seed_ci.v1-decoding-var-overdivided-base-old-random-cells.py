"""Seed-aware error bars per relationship (Claude, 2026-12-15 ~3:20 PM ET; Peter: "use this reseeding to create error
bars so in our plots we are honest about how much variance arises from seeding"). Val only. No LLM call, no GPU.

    PYTHONPATH=code .venv/bin/python -m eval.analysis.seed_ci [--gen4]   (.venv for matplotlib; read-only use)
    -> results/pairs-v1/eval-val/seed-ci/seed-ci.{json,md}, docs/site/fig/seed-ci-per-arm.png

Method (pre-declared here, before gen4's numbers exist):
1. Eval (decoding) noise of one run's arm accuracy, given the model and the cells: with k samples per cell and p_c the
   cell's observed share correct, var_eval = sum_c p_c (1 - p_c) / (k - 1) / (k C^2)   (C cells, unbiased per cell).
2. Training-seed variance from the two gen3 seeds (same recipe, data and cells): per arm, the seed-to-seed difference d
   has E[d^2] = 2 sigma_seed^2 + var_eval0 + var_eval1, so sigma_seed^2(arm) = (d^2 - var_eval0 - var_eval1) / 2
   (method of moments; can be negative for one arm). With two seeds each arm gives one degree of freedom, so the
   estimate used for intervals is POOLED over the arms (mean of the per-arm moment estimates, floored at 0), on the
   proportion scale. Assumption, stated on every output: seed variance is similar across arms and across SFT recipes of
   this family (gen3, gen3-first, gen4, Qwen SFT).
3. Intervals (normal approximation, 95% = 1.96 SE):
   - scenario sampling: SE_x1 = bootstrap SD over X1 clusters (4,000 resamples, seed 0) of the X1-mean accuracy
     (the per-X1 mean over the arm's cells and samples; for a two-seed model, of the seed-averaged per-X1 accuracy);
   - base model (no training seed): SE = SE_x1;
   - single-seed SFT run: SE = sqrt(SE_x1^2 + sigma_seed^2);
   - two-seed mean: SE = sqrt(SE_x1^2 + sigma_seed^2 / 2);
   - paired difference of two SFT models (same cells): SE = sqrt(SE_pair_x1^2 + sigma_seed^2 (1/nA + 1/nB)), nA, nB =
     seeds per model; the scenario part cancels largely in a paired difference, so the seed term matters most here.
   Implemented as a percentile interval: each of 4,000 X1-cluster bootstrap draws gets an independent N(0, seed var)
   shift, accuracies clipped to [0, 100]; the scenario-only interval is the same bootstrap without the shift.
   Point estimates are pooled over replies (the arm's share correct), as in every other table.
4. Unrelated (random) arm: scored against the base-Granite F/K-prefilled no-case reference (R118); Qwen SFT against the
   base-Qwen reference; never the samples' key-scored `correct` (R137).
"""
from __future__ import annotations

import argparse
import json
import math
import random
from collections import defaultdict
from pathlib import Path

from eval.analysis.qwensft_vs_gen3_paired import EV, load, local, refs

ROOT = Path(__file__).resolve().parents[3]
OUT = EV / "seed-ci"
FIG = ROOT / "docs/site/fig/seed-ci-per-arm.png"
ARMS = [("self", "own case"), ("neighbor", "neighbor"), ("transfer", "transfer"), ("noflip", "non-flip edit"),
        ("xd_neighbor", "cross-domain neighbor"), ("xd_noflip", "cross-domain non-flip"), ("revised", "revised (C′ v1)"),
        ("same_domain_flip", "same-domain flip"), ("flip_neighbor", "flip neighbor"), ("transfer_flip", "transfer flip"),
        ("random", "unrelated case (vs base ref)"), ("distinguished", "distinguished"), ("hardneg", "hard negative")]
GEN2DIST = {"distinguished", "hardneg"}
MODELS = [  # key, label, runs (main, gen2dist) per seed, kind, reference for the random arm
    ("base", "base Granite", [("base-v4B", "base-v4B-gen2dist")], "base", "granite"),
    ("gen3", "gen3 v1 (2 seeds)", [("sft-gen3-v4minB", "sft-gen3-v4minB-gen2dist"),
                                   ("sft-gen3s1-v4minB", "sft-gen3s1-v4minB-gen2dist")], "sft", "granite"),
    ("gen3first", "gen3-first 1 epoch", [("sft-gen3first1ep-v4minB", "sft-gen3first1ep-v4minB-gen2dist")], "sft", "granite"),
    ("qwensft", "Qwen 3.5 9B SFT", [("qwensft-v4minB", "qwensft-v4minB-gen2dist")], "sft", "qwen"),
]
GEN4 = ("gen4", "gen4 (1 seed)", [("sft-gen4-v4minB", "sft-gen4-v4minB-gen2dist")], "sft", "granite")


def _rows(run_pair, arm):
    run = run_pair[1] if arm in GEN2DIST else run_pair[0]
    if not (EV / run / "samples.jsonl").exists():
        return None
    return [r for r in load(run) if r["phase"] == arm]


def _ok(r, arm, ref):
    if arm == "random":
        return local(r.get("translated_choice")) == ref[r["x1"]]["ref"] if r["x1"] in ref else None
    return bool(r.get("correct"))


def arm_stats(rows, arm, ref):
    """Share correct, per-X1 means, eval (decoding) variance, n replies, cells."""
    cell = defaultdict(list)
    for r in rows:
        v = _ok(r, arm, ref)
        if v is not None:
            cell[(r["x1"], r["x2"])].append(float(v))
    if not cell:
        return None
    n = sum(len(v) for v in cell.values())
    acc = sum(sum(v) for v in cell.values()) / n
    C = len(cell)
    ve = 0.0
    for v in cell.values():
        k = len(v)
        if k > 1:
            p = sum(v) / k
            ve += p * (1 - p) / (k - 1) / k
    ve /= C * C
    per = defaultdict(list)
    for (x1, _), v in cell.items():
        per[x1] += v
    return {"acc": acc, "n": n, "cells": C, "var_eval": ve, "per_x1": {x: sum(v) / len(v) for x, v in per.items()}}


def boot_sd(per_x1: dict, B=4000, seed=0):
    xs = list(per_x1)
    rng = random.Random(seed)
    m = []
    for _ in range(B):
        s = [per_x1[rng.choice(xs)] for _ in xs]
        m.append(sum(s) / len(s))
    mu = sum(m) / B
    return math.sqrt(sum((v - mu) ** 2 for v in m) / (B - 1))


def boot_ci(per_x1: dict, seedv: float, B=4000, seed=0, clip=True):
    """Percentile 95% intervals: (scenario-only, scenario + seed). per_x1 values are proportions or differences."""
    xs = list(per_x1)
    rng = random.Random(seed)
    a, b = [], []
    sd = math.sqrt(seedv)
    for _ in range(B):
        m = sum(per_x1[rng.choice(xs)] for _ in xs) / len(xs)
        t = m + rng.gauss(0, sd) if sd else m
        if clip:
            m, t = min(1, max(0, m)), min(1, max(0, t))
        a.append(m)
        b.append(t)
    a.sort(); b.sort()
    q = lambda v: (v[int(0.025 * B)], v[int(0.975 * B) - 1])
    return q(a), q(b)


def paired_diff(stA, stB, s2):
    """A − B on the X1s both cover: per-X1 difference of seed-averaged accuracies; seed term s2 (1/nA + 1/nB)."""
    xs = set.intersection(*(set(x["per_x1"]) for x in stA + stB))
    pa = {x: sum(s["per_x1"][x] for s in stA) / len(stA) for x in xs}
    pb = {x: sum(s["per_x1"][x] for s in stB) / len(stB) for x in xs}
    acc = lambda st: sum(s["acc"] for s in st) / len(st)
    d0 = {x: pa[x] - pb[x] for x in xs}
    mu = sum(d0.values()) / len(d0)
    d = {x: v - mu + acc(stA) - acc(stB) for x, v in d0.items()}   # centred on the pooled difference, as the per-model CIs
    ci_x1, ci_tot = boot_ci(d, s2 * (1 / len(stA) + 1 / len(stB)), clip=False)
    return {"diff": 100 * (acc(stA) - acc(stB)), "x1s": len(xs), "ci_x1": [100 * ci_x1[0], 100 * ci_x1[1]],
            "ci_total": [100 * ci_tot[0], 100 * ci_tot[1]]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--gen4", action="store_true", help="add gen4 (single seed) if its runs exist")
    a = ap.parse_args()
    models = MODELS + ([GEN4] if a.gen4 else [])
    R = {"granite": refs("granite"), "qwen": refs("qwen")}
    # 1-2. seed variance from the two gen3 seeds
    g = models[1]
    seed_rows, mom = [], []
    for arm, lab in ARMS:
        s = [arm_stats(_rows(rp, arm), arm, R["granite"]) for rp in g[2]]
        if None in s:
            continue
        d = s[1]["acc"] - s[0]["acc"]
        m = (d * d - s[0]["var_eval"] - s[1]["var_eval"]) / 2
        mom.append(m)
        seed_rows.append({"arm": arm, "label": lab, "seed0": s[0]["acc"], "seed1": s[1]["acc"], "d": d,
                          "sd_eval0": math.sqrt(s[0]["var_eval"]), "sd_eval1": math.sqrt(s[1]["var_eval"]),
                          "seed_var_moment": m})
    s2 = max(0.0, sum(mom) / len(mom))
    sigma = math.sqrt(s2)
    # 3. intervals
    res = {"method": __doc__.split("Method (pre-declared here, before gen4's numbers exist):")[1].strip(),
           "sigma_seed_pts": 100 * sigma, "arms_pooled": len(mom), "seed_table": seed_rows, "models": {}}
    for key, label, runs, kind, refname in models:
        out = {}
        for arm, lab in ARMS:
            st = [arm_stats(rows, arm, R[refname]) for rows in (_rows(rp, arm) for rp in runs) if rows]
            st = [x for x in st if x]
            if not st:
                continue
            acc = sum(x["acc"] for x in st) / len(st)
            xs = set.intersection(*(set(x["per_x1"]) for x in st))
            per = {x1: sum(x["per_x1"][x1] for x in st) / len(st) for x1 in xs}
            se_x1 = boot_sd(per)
            seedv = 0.0 if kind == "base" else s2 / len(st)
            se = math.sqrt(se_x1 ** 2 + seedv)
            mean_x1 = sum(per.values()) / len(per)
            ci_x1, ci_tot = boot_ci({x: per[x] - mean_x1 + acc for x in per}, seedv)   # centred on the pooled share
            out[arm] = {"acc": 100 * acc, "n": sum(x["n"] for x in st), "seeds": len(st),
                        "per_seed": [100 * x["acc"] for x in st],
                        "ci_x1": [100 * ci_x1[0], 100 * ci_x1[1]], "ci_total": [100 * ci_tot[0], 100 * ci_tot[1]],
                        "se_x1_pts": 100 * se_x1, "se_seed_pts": 100 * math.sqrt(seedv), "se_total_pts": 100 * se,
                        "_st": st}
        res["models"][key] = {"label": label, "kind": kind, "runs": runs, "arms": out}
    # paired comparisons between SFT models (same cells)
    comps = [("gen3first", "gen3"), ("qwensft", "gen3")] + ([("gen4", "gen3first"), ("gen4", "gen3")] if a.gen4 else [])
    res["paired"] = {}
    for A, B in comps:
        if A not in res["models"] or B not in res["models"]:
            continue
        res["paired"][f"{A}-{B}"] = {arm: paired_diff(res["models"][A]["arms"][arm]["_st"], res["models"][B]["arms"][arm]["_st"], s2)
                                     for arm, _ in ARMS if arm in res["models"][A]["arms"] and arm in res["models"][B]["arms"]}
    for m in res["models"].values():
        for x in m["arms"].values():
            x.pop("_st", None)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "seed-ci.json").write_text(json.dumps(res, indent=1))
    # markdown
    L = ["# Seed-aware intervals per relationship (val)", "",
         "Code: `eval.analysis.seed_ci` (method in its docstring). Unrelated arm vs the base model's F/K-prefilled no-case "
         "reference (R118), never `correct` (R137).", "",
         f"**Pooled training-seed SD: {100 * sigma:.2f} points** (method of moments over {len(mom)} arms from gen3 seed 0 "
         "vs seed 1, after removing each run's decoding noise). Assumed the same for every SFT model of this family.", "",
         "## Seed 0 vs seed 1 (gen3 v1)", "", "| arm | seed 0 | seed 1 | seed 1 − seed 0 | decoding SD (s0 / s1) | moment estimate of seed var (pts²) |",
         "|---|---|---|---|---|---|"]
    for r in seed_rows:
        L.append(f"| {r['label']} | {100 * r['seed0']:.1f} | {100 * r['seed1']:.1f} | {100 * r['d']:+.1f} | "
                 f"{100 * r['sd_eval0']:.2f} / {100 * r['sd_eval1']:.2f} | {1e4 * r['seed_var_moment']:+.2f} |")
    L += ["", "## Accuracy with intervals (95%: scenario-only [X1 bootstrap] and total [+ seed])", ""]
    hdr = "| arm | " + " | ".join(m[1] for m in models) + " |"
    L += [hdr, "|---|" + "---|" * len(models)]
    for arm, lab in ARMS:
        cells = []
        for m in models:
            x = res["models"][m[0]]["arms"].get(arm)
            cells.append("–" if not x else f"{x['acc']:.1f} [{x['ci_total'][0]:.1f}, {x['ci_total'][1]:.1f}] "
                         f"(X1 only [{x['ci_x1'][0]:.1f}, {x['ci_x1'][1]:.1f}])")
        L.append(f"| {lab} | " + " | ".join(cells) + " |")
    for nm, tab in res["paired"].items():
        A, B = nm.split("-")
        L += ["", f"## Paired: {res['models'][A]['label']} − {res['models'][B]['label']} (points; 95% scenario-only / with seed)", "",
              "| arm | difference | X1 only | with seed |", "|---|---|---|---|"]
        for arm, lab in ARMS:
            if arm in tab:
                x = tab[arm]
                L.append(f"| {lab} | {x['diff']:+.1f} | [{x['ci_x1'][0]:+.1f}, {x['ci_x1'][1]:+.1f}] | "
                         f"[{x['ci_total'][0]:+.1f}, {x['ci_total'][1]:+.1f}] |")
    (OUT / "seed-ci.md").write_text("\n".join(L) + "\n")
    print("\n".join(L[:12]))
    plot(res, models)


def plot(res, models):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    col = ["#8a909b", "#0a5cff", "#c98a00", "#00a05a", "#7a3cff"]
    mk = ["o", "s", "D", "^", "v"]
    arms = [(a, l) for a, l in ARMS if any(a in res["models"][m[0]]["arms"] for m in models)]
    fig, ax = plt.subplots(figsize=(9.5, 0.62 * len(arms) + 1.6))
    nm = len(models)
    for j, m in enumerate(models):
        M = res["models"][m[0]]
        for i, (arm, lab) in enumerate(arms):
            x = M["arms"].get(arm)
            if not x:
                continue
            y = i + (j - (nm - 1) / 2) * 0.16
            ax.plot(x["ci_total"], [y, y], color=col[j], lw=1.6, solid_capstyle="round", alpha=0.55)
            ax.plot(x["ci_x1"], [y, y], color=col[j], lw=3.2, solid_capstyle="round")
            ax.plot([x["acc"]], [y], marker=mk[j], ms=6.5, color=col[j], mec="white", mew=1.2, ls="none",
                    label=M["label"] if i == 0 or arm == arms[0][0] else None)
            for p in (x["per_seed"] if len(x["per_seed"]) > 1 else []):
                ax.plot([p], [y], marker="|", ms=9, color=col[j], ls="none")
    ax.set_yticks(range(len(arms)))
    ax.set_yticklabels([l for _, l in arms])
    ax.invert_yaxis()
    ax.set_xlabel("accuracy on val, % (thick: scenario-only 95% CI; thin: + training-seed variance; ticks: each seed)")
    ax.grid(axis="x", color="#dfe2e8", lw=0.8)
    ax.set_axisbelow(True)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.tick_params(axis="y", length=0)
    h, l = ax.get_legend_handles_labels()
    seen = {}
    for hh, ll in zip(h, l):
        seen.setdefault(ll, hh)
    ax.legend(seen.values(), seen.keys(), loc="lower left", frameon=False, ncol=min(nm, 3), bbox_to_anchor=(0, 1.0))
    ax.set_title(f"Per-relationship accuracy with seed-aware intervals (pooled seed SD {res['sigma_seed_pts']:.2f} pts, "
                 "from gen3 seeds 0 and 1)", fontsize=10, loc="left", pad=28)
    fig.tight_layout()
    FIG.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIG, dpi=160)
    print("wrote", FIG)


if __name__ == "__main__":
    main()
