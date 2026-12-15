"""M49: accuracy against ΔK and ΔF (pipeline.ops.distance) on the val cells, per model, plus the (ΔF, ΔK) plane.

Accuracy per reply: the verdict's choice against X1's answer key (governed arms: self ... distinguished, hardneg), or
against base Granite's no-case reference choice on that X1 (random arm, Peter 2026-12-12; eval.nocase_ref). Random
cells count only where the served case is the M48-far one in cells-val-m48.json (the join on X2 does that).

    cd code && ../.venv/bin/python -m eval.analysis.m49_distance_plot   (matplotlib is in .venv)
Writes docs/figures/m49-accuracy-vs-distance.png, docs/figures/m49-fk-plane.png and results/distance/val/m49.json.

M63 (2026-12-15): binned dots carry seed-aware 95% intervals (eval.analysis.seed_var: X1-cluster bootstrap of the
bin's share, plus the training-seed term for SFT models; `--seed-sd upper|pooled|none`, default upper) instead of the
reply-level binomial interval, which ignored the 4 replies per cell and the clustering by X1. Base / gen1 / gen2 now read
their -randfix and -m48rand runs too, and the unrelated arm keeps only the M48-far cells (as M50 and the paper); before,
those models' unrelated points came from 22 far cells of the old cell file, and every model kept 1 non-far cell.
Previous version: versions/m49_distance_plot.v2-binomial-bins-no-randfix.py.
"""
from __future__ import annotations

import argparse
import json
from collections import defaultdict
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[3]
EV = ROOT / "results/pairs-v1/eval-val"
MODELS = [  # label, runs (main grid, distinguished/hardneg grid, unrelated-arm reruns), colour
    ("base Granite + case (harness)", ["base-v4B", "base-v4B-gen2dist", "base-v4B-randfix", "base-v4B-m48rand"], "#257de0"),
    ("SFT gen1", ["sft-final-v4B", "sft-final-v4B-gen2dist", "sft-final-v4B-randfix", "sft-final-v4B-m48rand"], "#f47230"),
    ("SFT gen2", ["sft-gen2-v4minB", "sft-gen2-v4minB-gen2dist", "sft-gen2-v4minB-randfix", "sft-gen2-v4minB-m48rand"], "#00b894"),
    ("SFT gen3", ["sft-gen3-v4minB", "sft-gen3-v4minB-gen2dist"], "#6a4ce2"),
]
BASE_MODELS = {"base Granite + case (harness)"}          # no training seed: scenario-only intervals
TWINS = [("SFT gen3 seed 1", ["sft-gen3s1-v4minB", "sft-gen3s1-v4minB-gen2dist"], "#6a4ce2")]   # drawn as hollow markers


def seed_var_for(label, variant):
    """Seed variance to add to a model's bin intervals (one run per model; base has none)."""
    from eval.analysis.seed_var import seed_sd
    return 0.0 if label in BASE_MODELS or label.endswith("seed 1") else seed_sd(variant) ** 2
GROUPS = [  # plane colours, by what the case asks of the model
    ("follow, same domain", {"self", "neighbor", "noflip", "revised", "hardneg"}, "#257de0"),
    ("follow, other domain", {"transfer", "xd_neighbor", "xd_noflip"}, "#00b894"),
    ("flip, same domain", {"same_domain_flip", "flip_neighbor"}, "#f47230"),
    ("flip, other domain", {"transfer_flip"}, "#f2a600"),
    ("distinguished", {"distinguished"}, "#6a4ce2"),
    ("unrelated (not_governed)", {"random"}, "#8a909b"),
]


def _local(o):
    s = str(o or "")
    return s.split("-", 1)[1] if s.startswith("LIVE-") else s


def seed_note(variant):
    from eval.analysis.seed_var import seed_sd
    if variant == "none":
        return ""
    return f" + training-seed SD {100 * seed_sd(variant):.2f} pts for SFT ({'upper 95% bound' if variant == 'upper' else 'pooled'}, 2 gen3 seeds)"


def far_cells():
    return {(c["x1"], c["x2"]) for c in json.load(open(EV / "cells-val-m48.json")) if c["arm"] == "random" and c.get("m48_far")}


def load(models=None):
    D = {(r["arm"], r["x1"], r["x2"]): r for r in map(json.loads, open(ROOT / "results/distance/val/distance.jsonl"))}
    ref = {r["x1"]: r.get("ref") for r in map(json.loads, open(ROOT / "results/nocase-ref/granite-4.2-8b/refs.jsonl"))}
    far = far_cells()
    rows = []
    for label, runs, _ in (models or MODELS):
        for run in runs:
            p = EV / run / "samples.jsonl"
            if not p.exists():
                continue
            for s in map(json.loads, open(p)):
                d = D.get((s["phase"], s["x1"], s["x2"]))
                if d is None or d["dK"] is None:
                    continue
                if s["phase"] == "random":
                    r = ref.get(s["x1"])
                    if not r or (s["x1"], s["x2"]) not in far:
                        continue
                    ok = float(_local(s.get("translated_choice") or s.get("parsed_choice")) == r)
                else:
                    ok = float(s.get("correct") or 0.0)
                rows.append({"model": label, "arm": s["phase"], "x1": s["x1"], "x2": s["x2"], "dF": d["dF"],
                             "dK": d["dK"], "ok": ok})
    return D, rows


def controls():
    """Each model's no-case accuracy (phase 'control', vs X1's answer key) on the val X1s: the dashed reference."""
    out = {}
    for label, runs, _ in MODELS:
        p = EV / runs[0] / "samples.jsonl"
        if not p.exists():
            continue
        S = [json.loads(l) for l in open(p)]
        C = [s for s in S if s["phase"] == "control"]
        c = [float(s.get("correct") or 0.0) for s in C]
        ok = sum(bool(s.get("parsed_choice")) for s in C) >= 0.5 * len(C) if C else False   # gen3: no no-case rows, unparsed
        out[label] = (float(np.mean(c)), len(c)) if c and ok else None
    return out


def _X(x):
    return np.c_[np.ones_like(x), x, x ** 2]


def logit_fit(x, y, iters=50):
    """Logistic fit with a quadratic term (base Granite is U-shaped in ΔK: the flip zone is its trough)."""
    X = _X(x)
    b = np.zeros(X.shape[1])
    for _ in range(iters):
        p = 1 / (1 + np.exp(-X @ b))
        W = p * (1 - p) + 1e-9
        b = b + np.linalg.solve(X.T @ (X * W[:, None]) + 1e-6 * np.eye(X.shape[1]), X.T @ (y - p))
    return b


def binned(x, y, g, edges, seed_var=0.0):
    """[(bin centre, share, lower error, upper error, n)]: seed-aware X1-cluster interval (eval.analysis.seed_var)."""
    from eval.analysis.seed_var import bin_ci
    return [((lo + hi) / 2, k, k - a, b - k, n) for (lo, hi), (_, k, a, b, n) in
            zip(_bins_present(x, edges), bin_ci(x, y, g, edges, seed_var))]


def _bins_present(x, edges, min_n=8):
    out = []
    for lo, hi in zip(edges[:-1], edges[1:]):
        m = (x >= lo) & (x < hi if hi < edges[-1] else x <= hi)
        if m.sum() >= min_n:
            out.append((lo, hi))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed-sd", choices=["upper", "pooled", "none"], default="upper",
                    help="training-seed term for SFT models' bin intervals (M63; default the upper 95%% bound)")
    a = ap.parse_args()
    D, rows = load()
    ctl = controls()
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.6), sharey=True)
    summary = {}
    for ax, key, name in ((axes[0], "dK", "ΔK (consideration distance)"), (axes[1], "dF", "ΔF (fact distance)")):
        for label, _, col in MODELS:
            R = [r for r in rows if r["model"] == label]
            if not R:
                continue
            x, y, grp = np.array([r[key] for r in R]), np.array([r["ok"] for r in R]), np.array([r["x1"] for r in R])
            b = logit_fit(x, y)
            g = np.linspace(0, 1, 101)
            ax.plot(g, 1 / (1 + np.exp(-(_X(g) @ b))), color=col, lw=2, label=label)
            if ctl.get(label):
                ax.axhline(ctl[label][0], color=col, lw=1.2, ls=(0, (4, 3)), alpha=.8)
            for xm, k, lo, hi, n in binned(x, y, grp, np.linspace(0, 1, 6), seed_var_for(label, a.seed_sd)):
                ax.errorbar(xm, k, yerr=[[lo], [hi]], fmt="o", color=col, ms=5, capsize=0, lw=1, alpha=.9)
            summary.setdefault(label, {})[key] = {"coef": [round(float(v), 3) for v in b], "n": len(R),
                                                  "acc": round(float(y.mean()), 4),
                                                  "nocase_acc": round(ctl[label][0], 4) if ctl.get(label) else None}
        ax.set_xlabel(name)
        ax.set_xlim(-0.02, 1.02)
        ax.set_ylim(0, 1.02)
        ax.grid(alpha=.25, lw=.6)
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
    axes[0].set_ylabel("choice accuracy")
    axes[0].legend(frameon=False, fontsize=9, loc="lower left")
    fig.suptitle("Val: choice accuracy against distance to the served case\nsolid: logistic fit with a quadratic term · "
                 "dashed: the same model with no case\n"
                 f"dots: binned mean, 95% CI over X1s{seed_note(a.seed_sd)}", fontsize=10)
    fig.tight_layout()
    out = ROOT / "docs/figures"
    fig.savefig(out / "m49-accuracy-vs-distance.png", dpi=160)

    fig, ax = plt.subplots(figsize=(6.4, 5.6))
    cells = list(D.values())
    for name, arms, col in GROUPS:
        P = [c for c in cells if c["arm"] in arms and c["dK"] is not None]
        if P:
            ax.scatter([c["dF"] for c in P], [c["dK"] for c in P], s=18, color=col, alpha=.75, lw=0,
                       label=f"{name} ({len(P)})")
    ax.set_xlabel("ΔF (fact distance)")
    ax.set_ylabel("ΔK (consideration distance)")
    ax.set_xlim(-0.02, 1.02)
    ax.set_ylim(-0.02, 1.02)
    ax.grid(alpha=.25, lw=.6)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.legend(frameon=False, fontsize=8.5, loc="upper left")
    ax.set_title("Val cells on the (ΔF, ΔK) plane", fontsize=11)
    fig.tight_layout()
    fig.savefig(out / "m49-fk-plane.png", dpi=160)

    per_arm = defaultdict(list)
    for c in cells:
        if c["dK"] is not None:
            per_arm[c["arm"]].append(c)
    arm_tab = {a: {"n": len(v), "dF_median": float(np.median([c["dF"] for c in v])),
                   "dK_median": float(np.median([c["dK"] for c in v])),
                   "dK_nodir_median": float(np.median([c["dK_nodir"] for c in v]))} for a, v in per_arm.items()}
    acc_tab = defaultdict(dict)
    for label, _, _ in MODELS:
        for a in per_arm:
            R = [r["ok"] for r in rows if r["model"] == label and r["arm"] == a]
            if R:
                acc_tab[label][a] = {"n": len(R), "acc": round(float(np.mean(R)), 4)}
    pts = [{"arm": c["arm"], "dF": c["dF"], "dK": c["dK"]} for c in cells if c["dK"] is not None]
    # ΔK v2 (M51): zones cut at ΔK ≤ 0.05 ("the same considerations"); v1 cut at ΔK = 0
    zones = [("ΔK ≤ 0.05, ΔF < 0.5", lambda r: r["dK"] <= .05 and r["dF"] < .5),
             ("ΔK ≤ 0.05, ΔF ≥ 0.5", lambda r: r["dK"] <= .05 and r["dF"] >= .5),
             ("0.05 < ΔK < 0.7, ΔF < 0.5", lambda r: .05 < r["dK"] < .7 and r["dF"] < .5),
             ("0.05 < ΔK < 0.7, ΔF ≥ 0.5", lambda r: .05 < r["dK"] < .7 and r["dF"] >= .5), ("ΔK ≥ 0.7", lambda r: r["dK"] >= .7)]
    worm = {}
    for label, _, _ in MODELS:
        R = [r for r in rows if r["model"] == label]
        worm[label] = {z: {"n": len(v), "acc": round(float(np.mean(v)), 4)} for z, f in zones
                       for v in [[r["ok"] for r in R if f(r)]] if v}
        if ctl.get(label):
            worm[label]["no case"] = {"n": ctl[label][1], "acc": round(ctl[label][0], 4)}
    (ROOT / "results/distance/val/m49.json").write_text(json.dumps(
        {"fits": summary, "arms": arm_tab, "acc": acc_tab, "zones": worm, "points": pts}, indent=1))
    for a, t in sorted(arm_tab.items(), key=lambda kv: kv[1]["dK_median"]):
        print(f"{a:18s} n={t['n']:3d}  ΔF med {t['dF_median']:.2f}  ΔK med {t['dK_median']:.2f}  (no dir {t['dK_nodir_median']:.2f})")
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()
