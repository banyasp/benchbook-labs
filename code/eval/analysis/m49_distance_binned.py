"""Paper candidate for the M49 distance figure (2026-12-13): accuracy against ΔK (v2) and ΔF per model, WITHOUT a fitted
curve. The parametric fit (logistic + quadratic) misfit base Granite on ΔF: 93% of its replies sit at the two ends and the
quadratic could not follow the cliff between ΔF = 0 and ΔF > 0.

Each point is a binned mean drawn at the bin's own mean distance (exact 0 and exact 1 are bins of their own), with a
seed-aware 95% interval (M63, eval.analysis.seed_var: X1-cluster bootstrap of the bin's share, plus, for SFT models, the
training-seed SD from gen3's two seeds, default its upper 95% bound; `--seed-sd upper|pooled|none`; v1 drew a reply-level
binomial interval, versions/m49_distance_binned.v1-binomial-intervals.py). gen3 seed 1's bin means are drawn as hollow
markers on the gen3 line, so the seed-to-seed spread is visible per bin; marker area is proportional to the number of replies in the bin, so a sparse bin looks sparse. Lines join
a model's points. Dashed lines: the same model with no case (where it writes a parseable no-case reply). Same replies and
scoring as m49_distance_plot (unrelated cells scored against base Granite's prefilled no-case reference, R118).

    PYTHONPATH=code .venv/bin/python -m eval.analysis.m49_distance_binned [--seed-sd upper]
        -> docs/figures/m49-accuracy-vs-distance-binned.png (copy to docs/site/fig/ with docs/site/build_distance.py)
"""
from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from eval.analysis.m49_distance_plot import MODELS, TWINS, controls, load, seed_note, seed_var_for
from eval.analysis.seed_var import bin_ci

ROOT = Path(__file__).resolve().parents[3]
MARKERS = ["o", "s", "D", "^"]   # one shape per model, so the lines read without colour
EDGES = np.array([0, .001, .15, .3, .45, .6, .75, .9, .999, 1.0001])


def bins(x, y, g, seed_var):
    """[(mean x, share, lower error, upper error, n)] per bin with >= 8 replies (last edge 1.0001, so x = 1 is in)."""
    return [(xm, k, k - lo, hi - k, n) for xm, k, lo, hi, n in bin_ci(x, y, g, EDGES, seed_var)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed-sd", choices=["upper", "pooled", "none"], default="upper")
    a = ap.parse_args()
    _, rows = load()
    _, twin = load(TWINS)
    ctl = controls()
    table = []
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 5.1), sharey=True)
    for ax, key, name in ((axes[0], "dK", "ΔK (consideration distance)"), (axes[1], "dF", "ΔF (fact distance)")):
        for j, (label, _, col) in enumerate(MODELS):
            mk = MARKERS[j % len(MARKERS)]
            R = [r for r in rows if r["model"] == label and r[key] is not None]
            if not R:
                continue
            x, y = np.array([r[key] for r in R], float), np.array([r["ok"] for r in R], float)
            g = np.array([r["x1"] for r in R])
            B = bins(x, y, g, seed_var_for(label, a.seed_sd))
            xs, ks, lo, hi, ns = (np.array(v) for v in zip(*B))
            ax.plot(xs, ks, "-", color=col, lw=1.5, alpha=.85)
            ax.errorbar(xs, ks, yerr=[lo, hi], fmt="none", ecolor=col, lw=1, alpha=.7, capsize=0)
            ax.scatter(xs, ks, s=np.clip(ns / 4, 8, 160), color=col, marker=mk, edgecolor="white", linewidth=.8, zorder=3)
            table += [(key, label, *b) for b in B]
            for tl, _, tcol in TWINS:
                if tl.startswith(label):
                    T = [r for r in twin if r["model"] == tl and r[key] is not None]
                    tx, ty = np.array([r[key] for r in T], float), np.array([r["ok"] for r in T], float)
                    TB = bins(tx, ty, np.array([r["x1"] for r in T]), 0.0)
                    ax.scatter([b[0] for b in TB], [b[1] for b in TB], s=30, facecolor="white", edgecolor=tcol,
                               linewidth=1.3, zorder=4)
                    table += [(key, tl, *b) for b in TB]
            if ctl.get(label):
                ax.axhline(ctl[label][0], color=col, lw=1.1, ls=(0, (4, 3)), alpha=.8)
        ax.set_xlabel(name)
        ax.set_xlim(-0.03, 1.03)
        ax.set_ylim(0, 1.02)
        ax.grid(alpha=.25, lw=.6)
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
    axes[0].set_ylabel("choice accuracy")
    from matplotlib.lines import Line2D
    H = [Line2D([], [], color=col, lw=1.5, marker=MARKERS[j % len(MARKERS)], ms=6, mec="white", label=lab)
         for j, (lab, _, col) in enumerate(MODELS)]
    H.append(Line2D([], [], ls="none", marker="o", ms=6, mfc="white", mec=TWINS[0][2], mew=1.3, label=TWINS[0][0] + " (bin means)"))
    axes[1].legend(handles=H, frameon=False, fontsize=8.5, loc="lower right")
    fig.suptitle("Val: choice accuracy against distance to the served case\n"
                 "points = binned means at each bin's mean distance (area ∝ replies; exact 0 and 1 are own bins); "
                 "dashed = same model, no case\n"
                 f"bars = 95% CI over X1s{seed_note(a.seed_sd)}\n"
                 "hollow = gen3 seed 1's bin means. The two seeds shared the data order, so seed variance may be understated",
                 fontsize=9.5)
    fig.tight_layout()
    fig.savefig(ROOT / "docs/figures/m49-accuracy-vs-distance-binned.png", dpi=160)
    for t in table:
        print(f"{t[0]}  {t[1]:32s} x={t[2]:.3f}  {100 * t[3]:5.1f}  [{100 * (t[3] - t[4]):5.1f}, {100 * (t[3] + t[5]):5.1f}]  n={t[6]}")
    print("ok")


if __name__ == "__main__":
    main()
