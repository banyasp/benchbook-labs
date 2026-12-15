"""M63: seed-aware 95% intervals for the val numbers in paper/sections/results.tex that involve an SFT model (Claude,
2026-12-15). Same replies, scoring and pooling as eval.analysis.m50_gen3_compare (main run + -gen2dist + -randfix +
-m48rand; unrelated = M48-far cells vs base Granite's F/K-prefilled no-case reference, R118). No LLM, no GPU.

    PYTHONPATH=code .venv/bin/python -m eval.analysis.seed_ci_paper   -> results/pairs-v1/eval-val/seed-ci/paper-seed-ci.md

Per number: the X1-cluster bootstrap interval (4,000 draws, numpy seed 0; m50 used python's random, so its printed
intervals differ in the last digit) and the same with the training-seed term added per draw (eval.analysis.seed_var):
sigma^2 for one SFT run, 2 sigma^2 for a difference of two single-seed SFT models (gen2 -> gen3), 0 for base. Two
sigmas: the pooled moment estimate and its upper 95% bound (the default in the figures). The seed SD is an arm-level
quantity; applied to a pooled group of arms (the five follow relationships) it is conservative (if the arms' seed
effects were independent it would shrink by about sqrt(5)). Within-model contrasts (with case vs no case, same adapter)
get no seed term here: their seed-by-condition variance is not identified by two seeds of one recipe.
"""
from __future__ import annotations

import numpy as np

from eval.analysis.m50_gen3_compare import FOLLOWS5, cellmeans, samples
from eval.analysis.seed_ci import OUT
from eval.analysis.seed_var import cluster_ci, seed_sd

GROUPS = [("in-domain flip", ["same_domain_flip"]), ("flip-neighbor", ["flip_neighbor"]),
          ("flip-transfer", ["transfer_flip"]), ("follows, five pooled (self, neighbor, transfer, revised, noflip)", FOLLOWS5),
          ("revised C′ (v1)", ["revised"]), ("distinguished (choice)", ["distinguished"]), ("hard negative", ["hardneg"]),
          ("unrelated (vs base no-case ref)", ["random"])]


def acc_ci(S, arms, sv):
    R = [s for s in S if s["phase"] in arms]
    k, x1, tot = cluster_ci([s["x1"] for s in R], [float(s.get("correct") == 1.0) for s in R], sv)
    return 100 * k, len(R), [100 * v for v in x1], [100 * v for v in tot]


def diff_ci(a, b, keys, sv, B=4000, seed=0):
    """b − a, per-cell mean differences, ratio bootstrap over X1 (as m50 effect), + N(0, sv) per draw."""
    x1s = sorted({k[1] for k in keys})
    ix = {x: i for i, x in enumerate(x1s)}
    S, N = np.zeros(len(x1s)), np.zeros(len(x1s))
    for k in keys:
        S[ix[k[1]]] += b[k] - a[k]; N[ix[k[1]]] += 1
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(x1s), (B, len(x1s)))
    d = S[idx].sum(1) / N[idx].sum(1)
    t = d + rng.normal(0, np.sqrt(sv), B) if sv else d
    q = lambda v: [100 * float(np.quantile(v, .025)), 100 * float(np.quantile(v, .975))]
    return 100 * S.sum() / N.sum(), len(x1s), q(d), q(t)


def main():
    sp, su = seed_sd("pooled") ** 2, seed_sd("upper") ** 2
    S = {lab: samples(run) for lab, run in [("base", "base-v4B"), ("gen2", "sft-gen2-v4minB"), ("gen3", "sft-gen3-v4minB")]}
    L = ["# Seed-aware intervals for the paper's val numbers (M63)", "",
         f"Code `eval.analysis.seed_ci_paper` (method in its docstring). Seed SD: pooled {100 * sp ** .5:.2f} pts, upper 95% "
         f"bound {100 * su ** .5:.2f} pts (gen3 v1 seeds 0 and 1, which shared the data order). gen3 = seed 0 "
         "(`sft-gen3-v4minB`), as in the paper.", "",
         "## Accuracy (one run each)", "", "| number | model | share (n) | X1 only | + seed (pooled) | + seed (upper bound) |",
         "|---|---|---|---|---|---|"]
    for name, arms in GROUPS:
        for lab in ("base", "gen2", "gen3"):
            sv = 0.0 if lab == "base" else 1.0
            k, n, x1, tp = acc_ci(S[lab], arms, sv * sp)
            _, _, _, tu = acc_ci(S[lab], arms, sv * su)
            L.append(f"| {name} | {lab} | {k:.1f}% ({n}) | [{x1[0]:.1f}, {x1[1]:.1f}] | [{tp[0]:.1f}, {tp[1]:.1f}] | "
                     f"[{tu[0]:.1f}, {tu[1]:.1f}] |")
    allarms = sorted({a for _, arms in GROUPS for a in arms})
    m2, m3 = cellmeans(S["gen2"], allarms), cellmeans(S["gen3"], allarms)
    L += ["", "## gen2 → gen3 (paired by cell; two single-seed models, seed term 2σ²)", "",
          "| number | difference (pts) | X1s | X1 only | + seed (pooled) | + seed (upper bound) |", "|---|---|---|---|---|---|"]
    for name, arms in GROUPS[:5]:
        keys = [k for k in m2 if k[0] in arms and k in m3]
        d, nx, x1, tp = diff_ci(m2, m3, keys, 2 * sp)
        _, _, _, tu = diff_ci(m2, m3, keys, 2 * su)
        L.append(f"| {name} | {d:+.1f} | {nx} | [{x1[0]:+.1f}, {x1[1]:+.1f}] | [{tp[0]:+.1f}, {tp[1]:+.1f}] | "
                 f"[{tu[0]:+.1f}, {tu[1]:+.1f}] |")
    m3s1 = cellmeans(samples("sft-gen3s1-v4minB"), allarms)
    L += ["", "## gen2 → gen3 seed 1 (`sft-gen3s1-v4minB`): the same comparison with the other gen3 seed (X1 only)", "",
          "| number | difference (pts) | X1s | X1 only |", "|---|---|---|---|"]
    for name, arms in GROUPS[:5]:
        keys = [k for k in m2 if k[0] in arms and k in m3s1]
        d, nx, x1, _ = diff_ci(m2, m3s1, keys, 0.0)
        L.append(f"| {name} | {d:+.1f} | {nx} | [{x1[0]:+.1f}, {x1[1]:+.1f}] |")
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "paper-seed-ci.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
