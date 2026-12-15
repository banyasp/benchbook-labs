"""Seed-aware intervals, shared by the per-relationship and distance figures (M63, Claude 2026-12-15; Peter: "use this
reseeding to create error bars so in our plots we are honest about how much variance arises from seeding").

The training-seed SD comes from eval.analysis.seed_ci (gen3 seed 0 vs seed 1, method of moments, pooled over the 13
relationships), read from results/pairs-v1/eval-val/seed-ci/seed-ci.json. Two variants:
  upper  : the one-sided 95% upper confidence bound (chi-square, one df per relationship): DEFAULT (M63: with two seeds
           the pooled estimate is 0.00 points, i.e. the seed gaps are no larger than decoding noise predicts, but two
           seeds cannot exclude an SD of about 1.8 points, so honest error bars use the bound);
  pooled : the pooled moment estimate;
  none   : no seed term (scenario-only intervals).

cluster_ci() is the interval every figure uses: a percentile bootstrap over X1 clusters of the reply-pooled share
(ratio estimator: resampled correct / resampled replies, so it is centred on the share the tables print), plus, for a
trained model, an independent N(0, seed_var) shift per draw, clipped to [0, 1]. Why the arm-level seed variance is added
unscaled to a bin of any size: the X1 bootstrap already resamples each X1's own seed draw (the cell-specific part of seed
noise), so what it misses is the part shared across cells, which does not shrink with the number of cells; the arm-level
moment estimate contains that shared part plus a small cell-specific remainder, so adding it is slightly conservative.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
SEED_JSON = ROOT / "results/pairs-v1/eval-val/seed-ci/seed-ci.json"


def seed_sd(variant: str = "upper") -> float:
    """Training-seed SD of one run's arm accuracy, proportion scale (0.0145 = 1.45 points)."""
    if variant == "none":
        return 0.0
    J = json.loads(SEED_JSON.read_text())
    return {"pooled": J["sigma_seed_pts"], "upper": J["sigma_seed_upper95_pts"]}[variant] / 100


def cluster_ci(groups, oks, seed_var: float = 0.0, B: int = 4000, seed: int = 0, clip: bool = True):
    """(share, scenario-only (lo, hi), total (lo, hi)); 95% percentile intervals, proportion scale.

    groups: the X1 of each reply; oks: 0/1 per reply; seed_var: variance of the training-seed shift (0 for a base model,
    sigma^2 / n_seeds for a model averaged over n_seeds runs)."""
    g = np.asarray(groups)
    y = np.asarray(oks, float)
    keys, inv = np.unique(g, return_inverse=True)
    S = np.bincount(inv, weights=y)
    N = np.bincount(inv).astype(float)
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(keys), (B, len(keys)))
    b = S[idx].sum(1) / N[idx].sum(1)
    t = b + rng.normal(0, np.sqrt(seed_var), B) if seed_var > 0 else b.copy()
    if clip:
        b, t = np.clip(b, 0, 1), np.clip(t, 0, 1)
    q = lambda v: (float(np.quantile(v, .025)), float(np.quantile(v, .975)))
    return float(y.mean()), q(b), q(t)


def bin_ci(x, y, groups, edges, seed_var: float = 0.0, min_n: int = 8, **kw):
    """Binned shares on a distance axis: [(mean x, share, lo, hi, n replies)], lo/hi from cluster_ci (total interval).
    The last edge is inclusive."""
    x, y, groups = np.asarray(x, float), np.asarray(y, float), np.asarray(groups)
    out = []
    for lo, hi in zip(edges[:-1], edges[1:]):
        m = (x >= lo) & ((x < hi) if hi < edges[-1] else (x <= hi))
        if m.sum() >= min_n:
            k, _, (a, b) = cluster_ci(groups[m], y[m], seed_var, **kw)
            out.append((float(x[m].mean()), k, a, b, int(m.sum())))
    return out
