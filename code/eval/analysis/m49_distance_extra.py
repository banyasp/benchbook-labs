"""M49 / M51 extra figures (Peter, 2026-12-13):

1. docs/figures/m49-arm-distributions.png: where each arm's cells fall on ΔF and on ΔK (ΔK v2), val and test, one row
   per arm, every cell a dot (jittered vertically), the median as a black tick.
2. docs/figures/m49-accuracy-follow-depart.png: choice accuracy against ΔK and ΔF per model, split into cells where the
   case should be followed (self, neighbor, transfer, noflip, xd_neighbor, xd_noflip, revised, hardneg; the copy
   baseline scores 100% on all of them) and cells where it should be departed from (same_domain_flip, transfer_flip,
   flip_neighbor, distinguished; copy baseline 0%). Unrelated cells are left out. Binned means drawn at each bin's mean
   distance, bins with ≥ 8 replies. No fitted curves. Exploratory, not the paper figure.
   M63 (2026-12-15): seed-aware 95% intervals (eval.analysis.seed_var: X1-cluster bootstrap + training-seed SD for SFT
   models, default its upper 95% bound) instead of reply-level binomial ones; v1 in versions/.

    PYTHONPATH=code .venv/bin/python -m eval.analysis.m49_distance_extra [follow_depart|distributions] [--seed-sd upper]
"""
from __future__ import annotations

import json
import argparse
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from eval.analysis.m49_distance_plot import MODELS, load, seed_note, seed_var_for
from eval.analysis.seed_var import bin_ci

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "docs/figures"
ARMS = [  # display order, label, colour (same families as the plane figure)
    ("self", "own case", "#257de0"), ("neighbor", "in-domain neighbor", "#257de0"),
    ("noflip", "non-flip edit", "#257de0"), ("hardneg", "hard negative", "#257de0"),
    ("transfer", "cross-domain transfer", "#00b894"), ("xd_neighbor", "cross-domain neighbor", "#00b894"),
    ("xd_noflip", "cross-domain non-flip", "#00b894"),
    ("revised", "revised C′", "#c2477e"),
    ("same_domain_flip", "in-domain flip", "#f47230"), ("flip_neighbor", "flip-neighbor", "#f47230"),
    ("transfer_flip", "flip-transfer", "#f2a600"),
    ("distinguished", "distinguished", "#6a4ce2"),
    ("random", "unrelated", "#8a909b"),
]
FOLLOW = {"self", "neighbor", "transfer", "noflip", "xd_neighbor", "xd_noflip", "revised", "hardneg"}
DEPART = {"same_domain_flip", "transfer_flip", "flip_neighbor", "distinguished"}


def _style(ax):
    ax.grid(axis="x", alpha=.25, lw=.6)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)


def distributions():
    splits = [("val", "val"), ("test (labels only)", "test")]
    fig, axes = plt.subplots(1, 4, figsize=(15, 6.2), sharey=True)
    rng = np.random.default_rng(0)
    for j, (title, sub) in enumerate(splits):
        D = [json.loads(l) for l in open(ROOT / f"results/distance/{sub}/distance.jsonl")]
        D = [d for d in D if d["dK"] is not None]
        present = [a for a in ARMS if any(d["arm"] == a[0] for d in D)]
        for k, key in enumerate(("dF", "dK")):
            ax = axes[2 * j + k]
            for i, (arm, lab, col) in enumerate(ARMS):
                v = np.array([d[key] for d in D if d["arm"] == arm])
                if not len(v):
                    continue
                y = len(ARMS) - 1 - i
                ax.scatter(v, y + rng.uniform(-.28, .28, len(v)), s=6, color=col, alpha=.45, lw=0)
                ax.plot([np.median(v)] * 2, [y - .38, y + .38], color="#1a1a1a", lw=1.6)
            ax.set_xlim(-0.03, 1.03)
            ax.set_xlabel("ΔF (fact distance)" if key == "dF" else "ΔK (consideration distance, v2)")
            ax.set_title(f"{title}: {'ΔF' if key == 'dF' else 'ΔK'}", fontsize=10.5)
            _style(ax)
        del present
    ylabels = []
    for i, (arm, lab, _) in enumerate(ARMS):
        nv = sum(1 for l in open(ROOT / "results/distance/val/distance.jsonl") if json.loads(l)["arm"] == arm)
        ylabels.append(f"{lab} ({nv} val)")
    axes[0].set_yticks(range(len(ARMS)))
    axes[0].set_yticklabels(list(reversed(ylabels)), fontsize=9)
    axes[0].set_ylim(-.6, len(ARMS) - .4)
    fig.suptitle("Where each relationship's cells fall: every cell a dot, black tick = median", fontsize=11.5)
    fig.tight_layout()
    fig.savefig(OUT / "m49-arm-distributions.png", dpi=150)


def _bins(x, y, g, edges, seed_var):
    """[(mean x, share, lower error, upper error, n)], seed-aware X1-cluster intervals."""
    return [(xm, k, k - lo, hi - k, n) for xm, k, lo, hi, n in bin_ci(x, y, g, edges, seed_var)]


def follow_depart(variant="upper"):
    _, rows = load()
    edges = np.array([0, .001, .2, .4, .6, .8, .999, 1.0001])   # exact 0 and exact 1 get their own bins
    fig, axes = plt.subplots(2, 2, figsize=(11, 7.6), sharey=True, sharex=True)
    for c, key in enumerate(("dK", "dF")):
        for r, (name, arms) in enumerate((("case should be followed", FOLLOW), ("case should be departed from", DEPART))):
            ax = axes[r, c]
            for label, _, col in MODELS:
                R = [w for w in rows if w["model"] == label and w["arm"] in arms and w[key] is not None]
                if not R:
                    continue
                x, y = np.array([w[key] for w in R], float), np.array([w["ok"] for w in R], float)
                B = _bins(x, y, np.array([w["x1"] for w in R]), edges, seed_var_for(label, variant))
                ax.errorbar([b[0] for b in B], [b[1] for b in B], yerr=[[b[2] for b in B], [b[3] for b in B]], fmt="-o", color=col,
                            ms=4.5, lw=1.4, capsize=0, label=f"{label} (n={len(R)})")
            ax.set_ylim(0, 1.03)
            ax.set_title(f"{name}", fontsize=10.5)
            ax.grid(alpha=.25, lw=.6)
            for s in ("top", "right"):
                ax.spines[s].set_visible(False)
            if r == 1:
                ax.set_xlabel("ΔK (consideration distance, v2)" if key == "dK" else "ΔF (fact distance)")
            if c == 0:
                ax.set_ylabel("choice accuracy (vs X1's key)")
    axes[0, 0].legend(frameon=False, fontsize=8, loc="lower left")
    fig.suptitle("Val, exploratory: accuracy by distance, split by what the case asks of the model\n"
                 "points = binned means at each bin's mean distance (exact 0 and exact 1 are their own bins); "
                 f"unrelated cells excluded\nbars = 95% CI over X1s{seed_note(variant)}", fontsize=10)
    fig.tight_layout()
    fig.savefig(OUT / "m49-accuracy-follow-depart.png", dpi=150)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("which", nargs="*", default=["distributions", "follow_depart"])
    ap.add_argument("--seed-sd", choices=["upper", "pooled", "none"], default="upper")
    a = ap.parse_args()
    if "distributions" in a.which:
        distributions()
    if "follow_depart" in a.which:
        follow_depart(a.seed_sd)
    print("ok")
