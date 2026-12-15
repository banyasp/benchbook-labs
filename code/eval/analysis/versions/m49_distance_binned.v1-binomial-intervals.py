"""Paper candidate for the M49 distance figure (2026-12-13): accuracy against ΔK (v2) and ΔF per model, WITHOUT a fitted
curve. The parametric fit (logistic + quadratic) misfit base Granite on ΔF: 93% of its replies sit at the two ends and the
quadratic could not follow the cliff between ΔF = 0 and ΔF > 0.

Each point is a binned mean drawn at the bin's own mean distance (exact 0 and exact 1 are bins of their own), with a 95%
normal interval; marker area is proportional to the number of replies in the bin, so a sparse bin looks sparse. Lines join
a model's points. Dashed lines: the same model with no case (where it writes a parseable no-case reply). Same replies and
scoring as m49_distance_plot (unrelated cells scored against base Granite's prefilled no-case reference, R118).

    cd code && ../.venv/bin/python -m eval.analysis.m49_distance_binned   -> docs/figures/m49-accuracy-vs-distance-binned.png
"""
from __future__ import annotations

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from eval.analysis.m49_distance_plot import MODELS, controls, load

ROOT = Path(__file__).resolve().parents[3]
EDGES = np.array([0, .001, .15, .3, .45, .6, .75, .9, .999, 1.0001])


def bins(x, y):
    out = []
    for lo, hi in zip(EDGES[:-1], EDGES[1:]):
        m = (x >= lo) & (x < hi)
        if m.sum() >= 8:
            k = y[m].mean()
            out.append((x[m].mean(), k, 1.96 * np.sqrt(k * (1 - k) / m.sum()), int(m.sum())))
    return out


def main():
    _, rows = load()
    ctl = controls()
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.6), sharey=True)
    for ax, key, name in ((axes[0], "dK", "ΔK (consideration distance)"), (axes[1], "dF", "ΔF (fact distance)")):
        for label, _, col in MODELS:
            R = [r for r in rows if r["model"] == label and r[key] is not None]
            if not R:
                continue
            x, y = np.array([r[key] for r in R], float), np.array([r["ok"] for r in R], float)
            B = bins(x, y)
            xs, ks, ci, ns = (np.array(v) for v in zip(*B))
            ax.plot(xs, ks, "-", color=col, lw=1.5, alpha=.85, label=label)
            ax.errorbar(xs, ks, yerr=ci, fmt="none", ecolor=col, lw=1, alpha=.7, capsize=0)
            ax.scatter(xs, ks, s=np.clip(ns / 4, 8, 160), color=col, edgecolor="white", linewidth=.8, zorder=3)
            if ctl.get(label):
                ax.axhline(ctl[label][0], color=col, lw=1.1, ls=(0, (4, 3)), alpha=.8)
        ax.set_xlabel(name)
        ax.set_xlim(-0.03, 1.03)
        ax.set_ylim(0, 1.02)
        ax.grid(alpha=.25, lw=.6)
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
    axes[0].set_ylabel("choice accuracy")
    axes[1].legend(*axes[0].get_legend_handles_labels(), frameon=False, fontsize=8.5, loc="lower right")
    fig.suptitle("Val: choice accuracy against distance to the served case\n"
                 "points = binned means at each bin's mean distance (area ∝ replies; exact 0 and 1 are own bins), ±95% · "
                 "dashed = same model, no case", fontsize=10)
    fig.tight_layout()
    fig.savefig(ROOT / "docs/figures/m49-accuracy-vs-distance-binned.png", dpi=160)
    print("ok")


if __name__ == "__main__":
    main()
