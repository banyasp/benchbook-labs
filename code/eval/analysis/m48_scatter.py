"""M48 figure (2026-12-12, Claude): every judged pair placed on the consideration plane, one panel per set.

x = case_only share: the share of the served CASE's decisive weight (strong 2, weak 1) with no counterpart in LIVE.
y = live_only share: the share of LIVE's decisive weight with no counterpart in CASE.
Both are the mean of the two judge samples (pipeline.ops.kmap_check). (1, 1) is "far": the two decisions share no
decisive consideration. Orange crosses = far in both samples (zero decisive counterparts: Peter's not_governed rule);
blue dots = at least one decisive counterpart in some sample. Small jitter so stacked points show.

    .venv/bin/python code/eval/analysis/m48_scatter.py [results/governs-check/m48/placed.jsonl] [docs/figures/m48-kspace-scatter.png]
"""
import json
import random
import sys
from collections import defaultdict

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

SRC = sys.argv[1] if len(sys.argv) > 1 else "results/governs-check/m48/placed.jsonl"
DST = sys.argv[2] if len(sys.argv) > 2 else "docs/figures/m48-kspace-scatter.png"
ORDER = [("ctrl_self", "own case (control)"), ("ctrl_noflip", "non-flip edit"), ("ctrl_neighbor", "in-domain neighbor"),
         ("ctrl_transfer", "cross-domain transfer"), ("ctrl_xd_neighbor", "cross-domain neighbor (val)"),
         ("ctrl_hardneg", "hard negative"), ("ctrl_same_domain_flip", "in-domain flip"),
         ("ctrl_transfer_flip", "flip transfer"), ("ctrl_flip_neighbor", "flip neighbor (val)"),
         ("ctrl_distinguished", "distinguished"), ("lookalike_top1", "lookalike, TF-IDF rank 1 (trained)"),
         ("lookalike_top2", "lookalike, rank 2"), ("lookalike_top3", "lookalike, rank 3"),
         ("lookalike_top4", "lookalike, rank 4"), ("lookalike_top5", "lookalike, rank 5"),
         ("lookalike_top6", "lookalike, rank 6"), ("random_train", "random (trained)"),
         ("random_redraw", "random, redraws"), ("random_val", "random (val cells)"),
         ("random_val_redraw", "random val, redraws")]
BLUE, ORANGE, INK, INK2, GRID = "#257de0", "#f47230", "#191919", "#666666", "#e6e6e6"


def main():
    P = [json.loads(l) for l in open(SRC)]
    by = defaultdict(list)
    for r in P:
        by[r["set"]].append(r)
    panels = [(s, t) for s, t in ORDER if by.get(s)]
    cols = 5
    rows = (len(panels) + cols - 1) // cols
    fig, axes = plt.subplots(rows, cols, figsize=(3.1 * cols, 3.0 * rows + 0.8), squeeze=False)
    rng = random.Random(0)
    for ax in axes.flat:
        ax.set_visible(False)
    for ax, (s, title) in zip(axes.flat, panels):
        ax.set_visible(True)
        R = by[s]
        far = [r for r in R if r["far_all"]]
        near = [r for r in R if not r["far_all"]]

        def xy(r):
            S = r["samples"]
            x = sum(p["case_only_dec"] if p["case_only_dec"] is not None else 1 for p in S) / len(S)
            y = sum(p["live_only_dec"] if p["live_only_dec"] is not None else 1 for p in S) / len(S)
            return x + rng.uniform(-0.025, 0.025), y + rng.uniform(-0.025, 0.025)

        if near:
            xs, ys = zip(*map(xy, near))
            ax.scatter(xs, ys, s=16, color=BLUE, alpha=0.7, edgecolors="white", linewidths=0.6, zorder=3)
        if far:
            xs, ys = zip(*map(xy, far))
            ax.scatter(xs, ys, s=22, color=ORANGE, marker="x", linewidths=1.2, alpha=0.8, zorder=4)
        ax.set_xlim(-0.08, 1.08)
        ax.set_ylim(-0.08, 1.08)
        ax.set_xticks([0, 0.5, 1])
        ax.set_yticks([0, 0.5, 1])
        ax.tick_params(labelsize=7, colors=INK2, length=0)
        ax.grid(color=GRID, linewidth=0.6)
        for sp in ax.spines.values():
            sp.set_visible(False)
        n = len(R)
        ax.set_title(f"{title}\nfar {len(far)}/{n} ({100 * len(far) / n:.0f}%)", fontsize=8.5, color=INK, loc="left")
    for ax in axes[:, 0]:
        if ax.get_visible():
            ax.set_ylabel("live_only share\n(of X1's decisive weight)", fontsize=7.5, color=INK2)
    for ax in axes[-1, :]:
        if ax.get_visible():
            ax.set_xlabel("case_only share (of X2's decisive weight)", fontsize=7.5, color=INK2)
    fig.suptitle("Where each served case sits relative to the live decision (M48 consideration mapping, GPT-6 Luna, "
                 "2 samples)\nx: CASE's decisive considerations with no counterpart in LIVE · y: LIVE's decisive "
                 "considerations with no counterpart in CASE · (1, 1) = no shared decisive consideration",
                 fontsize=9.5, color=INK, x=0.01, ha="left")
    from matplotlib.lines import Line2D
    fig.legend(handles=[Line2D([], [], marker="x", color=ORANGE, linestyle="", label="far: zero decisive counterparts "
                               "in both samples (not_governed rule)"),
                        Line2D([], [], marker="o", color=BLUE, linestyle="", markeredgecolor="white",
                               label="has a decisive counterpart in at least one sample")],
               loc="lower left", fontsize=8, frameon=False, ncol=2, bbox_to_anchor=(0.01, 0.0))
    fig.tight_layout(rect=(0, 0.03, 1, 0.93))
    fig.savefig(DST, dpi=150)
    print("->", DST)


if __name__ == "__main__":
    main()
