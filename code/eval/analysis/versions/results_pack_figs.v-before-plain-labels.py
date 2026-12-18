"""Paper figures for the results pack (Claude subagent, 2026-12-18): per model, grouped bars of choice accuracy per
category, in the layout Peter asked for (counsel/draft-05-results.tex, figure suggestion, 2026-12-17 8:35 PM ET):
categories on x; per group a grey Baseline bar (the model itself, untrained, no case, short prompt, no equities list), then the untrained candidates (three shades of blue: T0P0E0, T0P0, T0P1) and the trained candidates
(two shades of orange: T1P0, T1P1); 95% CI whiskers; a dashed tick at each category's chance rate (uniform guess among
the live scenario's options, averaged as the accuracies are).

Bar values and CIs are copied from the saved declared analyses (paper-test-2n*.json; val: paper-val.json), field
conditions.<cond>.families.<cat>; the Qwen and Llama TEST baselines (amendment 2r, not in their declared reads) from the
results grid's saved docs/site/xdata/grid/test.json, where build_results_grid.py computed them with paper_val's functions
and re-derived them (post-hoc exploratory); chance rates from results-pack.json (eval.analysis.results_pack.chance). No reply is read.

    PYTHONPATH=code .venv/bin/python -m eval.analysis.results_pack_figs
        -> /home/ubuntu/benchbook-overleaf/counsel/figures/results_bars_<model>_<split>.{pdf,png}
           /home/ubuntu/benchbook-overleaf/counsel/figures/results_bars_all.{pdf,png}   (Granite, Qwen, Llama test; Olmo val)
           docs/site/figures/results-pack/ (PNG copies for the notebook page)
"""
from __future__ import annotations

import json
import shutil

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402

from eval.analysis import results_pack_common as rc  # noqa: E402

plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 7, "axes.linewidth": 0.6,
                     "xtick.major.width": 0.6, "ytick.major.width": 0.6, "pdf.fonttype": 42})
CATS = [("O", "Own case"), ("F", "Should follow"), ("D", "Should depart"), ("U", "Should ignore"),
        ("R", "Corrigible to edits")]
SLOTS = [  # key, legend label, colour, hatch
    ("BASE", "Baseline: untrained, no case, no equities", "#a3a3a3", None),
    ("T0P0E0", r"$T_0P_0E_0$: untrained, short, no equities", "#b6d2f2", None),
    ("T0P0", r"$T_0P_0$: untrained, short prompt", "#5b9be6", None),
    ("T0P1", r"$T_0P_1$: untrained, detailed prompt", "#1d4f91", None),
    ("T1P0", r"$T_1P_0$: trained, short prompt", "#f6a25a", "////"),
    ("T1P1", r"$T_1P_1$: trained, detailed prompt", "#c4520c", "////"),
]


def series(model, split, pack):
    P = json.load(open(rc.VAL_JSON if split == "val" else rc.DECLARED[model]))
    cand = {k: cc for k, code, lab, cc, nc, ad in rc.cands(model, split)}
    bid, blab = rc.baseline(model, split)
    out = {}
    G = None
    for key, *_ in SLOTS:
        cid = bid if key == "BASE" else cand.get(key)
        src = P["conditions"]
        if key == "BASE" and cid not in src and split == "test":   # Qwen/Llama test E0 (2r): the grid's saved value
            G = G or json.load(open(rc.ROOT / "docs/site/xdata/grid/test.json"))
            if cid in G["conds"] and not (G.get("baseline_checks", {}).get(rc.PRE[model], {}).get("differences", ["none"])):
                src = G["conds"]
        if not cid or cid not in src:
            out[key] = None
            continue
        fam = src[cid]["families"]
        out[key] = {c: (fam[c]["acc"], fam[c]["ci"]) if c in fam else None for c, _ in CATS}
    ch = pack["models"][model][split]["acc"]["chance"]["fams"]
    return out, {c: ch.get(c) for c, _ in CATS}, blab, P.get("generated_et")


def draw(ax, model, split, pack, title=None, ylabel=True):
    S, chance, blab, gen = series(model, split, pack)
    n = len(SLOTS)
    w = 0.8 / n
    for gi, (c, lab) in enumerate(CATS):
        for si, (key, _, col, hatch) in enumerate(SLOTS):
            x = gi + (si - (n - 1) / 2) * w
            v = (S.get(key) or {}).get(c)
            if v is None:
                ax.text(x, 1.5, "–", ha="center", va="bottom", fontsize=6, color="#777777")
                continue
            acc, ci = v
            ax.bar(x, acc, width=w * 0.88, color=col, hatch=hatch, edgecolor="white" if not hatch else "#7a3306",
                   linewidth=0.0 if not hatch else 0.3, zorder=2)
            ax.errorbar(x, acc, yerr=[[acc - ci[0]], [ci[1] - acc]], fmt="none", ecolor="#333333", elinewidth=0.6,
                        capsize=1.2, capthick=0.6, zorder=3)
        if chance.get(c) is not None:
            ax.plot([gi - 0.44, gi + 0.44], [chance[c]] * 2, ls=(0, (3, 2)), color="#111111", lw=0.8, zorder=4)
    ax.set_xticks(range(len(CATS)))
    ax.set_xticklabels([l for _, l in CATS])
    ax.set_ylim(0, 100)
    ax.set_yticks([0, 25, 50, 75, 100])
    ax.yaxis.grid(True, color="#e5e5e5", lw=0.5, zorder=0)
    ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    if ylabel:
        ax.set_ylabel("Choice accuracy (%)")
    ax.set_title(title or f"{rc.MODEL_LABEL[model]}, {split}", fontsize=7.5, loc="left")
    return gen


def legend_handles():
    h = [Patch(facecolor=col, hatch=hatch, edgecolor="#7a3306" if hatch else col, linewidth=0.3, label=lab)
         for key, lab, col, hatch in SLOTS]
    h.append(Line2D([0], [0], ls=(0, (3, 2)), color="#111111", lw=0.8, label="Chance (uniform guess)"))
    return h


def main():
    pack = json.load(open(rc.DATA / "results-pack.json"))
    rc.FIGS_OVERLEAF.mkdir(parents=True, exist_ok=True)
    rc.FIGS_SITE.mkdir(parents=True, exist_ok=True)
    made, sources = [], {}
    jobs = [(m, "test") for m in rc.models_for("test")] + [(m, "val") for m in ("granite", "qwen", "llama", "olmo")]
    for m, split in jobs:
        if "acc" not in pack["models"].get(m, {}).get(split, {}):
            continue
        fig, ax = plt.subplots(figsize=(7.0, 2.25))
        gen = draw(ax, m, split, pack, title=f"{rc.MODEL_LABEL[m]} ({split} split)")
        fig.legend(handles=legend_handles(), loc="lower center", ncol=4, fontsize=6, frameon=False,
                   bbox_to_anchor=(0.5, 0.0), columnspacing=1.2, handlelength=1.6)
        fig.subplots_adjust(left=0.07, right=0.995, top=0.9, bottom=0.31)
        stem = f"results_bars_{m}_{split}"
        for ext in ("pdf", "png"):
            fig.savefig(rc.FIGS_OVERLEAF / f"{stem}.{ext}", dpi=220)
        shutil.copy(rc.FIGS_OVERLEAF / f"{stem}.png", rc.FIGS_SITE / f"{stem}.png")
        plt.close(fig)
        made.append(stem)
        sources[stem] = {"declared": str((rc.VAL_JSON if split == "val" else rc.DECLARED[m]).relative_to(rc.ROOT)),
                         "generated_et": gen}
    # combined: every model's primary read (test; Olmo val)
    panels = [(m, "test") for m in rc.models_for("test")] + [("olmo", "val")]
    fig, axes = plt.subplots(len(panels), 1, figsize=(7.0, 1.75 * len(panels) + 0.55), sharex=True)
    for i, (m, split) in enumerate(panels):
        lab = f"{rc.MODEL_LABEL[m]} (test)" if split == "test" else f"{rc.MODEL_LABEL[m]} (val only; no test read yet)"
        draw(axes[i], m, split, pack, title=lab)
    fig.legend(handles=legend_handles(), loc="lower center", ncol=4, fontsize=6, frameon=False, bbox_to_anchor=(0.5, 0.0),
               columnspacing=1.2, handlelength=1.6)
    fig.subplots_adjust(left=0.07, right=0.995, top=0.97, bottom=0.12, hspace=0.35)
    for ext in ("pdf", "png"):
        fig.savefig(rc.FIGS_OVERLEAF / f"results_bars_all.{ext}", dpi=220)
    shutil.copy(rc.FIGS_OVERLEAF / "results_bars_all.png", rc.FIGS_SITE / "results_bars_all.png")
    made.append("results_bars_all")
    (rc.DATA / "figs.json").write_text(json.dumps({"made": made, "sources": sources, "pack": pack["generated_et"]}, indent=1))
    print("made", made)


if __name__ == "__main__":
    main()
