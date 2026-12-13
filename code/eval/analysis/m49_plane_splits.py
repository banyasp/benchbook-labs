"""M49: the (ΔF, ΔK) plane for the gen3 training pairs, the val cells and the test cells, side by side.

    .venv/bin/python code/eval/analysis/m49_plane_splits.py      -> docs/figures/m49-plane-splits.png
"""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[3]
GROUPS = [("follow, same domain", {"self", "neighbor", "noflip", "revised", "hardneg"}, "#257de0"),
          ("follow, other domain", {"transfer", "xd_neighbor", "xd_noflip"}, "#00b894"),
          ("flip, same domain", {"same_domain_flip", "flip_neighbor"}, "#f47230"),
          ("flip, other domain", {"transfer_flip"}, "#f2a600"),
          ("distinguished", {"distinguished"}, "#6a4ce2"),
          ("unrelated / look-alike", {"random", "lookalike"}, "#8a909b")]
fig, axes = plt.subplots(1, 3, figsize=(14, 4.8), sharey=True)
for ax, (name, sub) in zip(axes, [("train (gen3 v1 rows)", "train"), ("val", "val"), ("test (labels only)", "test")]):
    D = [json.loads(l) for l in open(ROOT / f"results/distance/{sub}/distance.jsonl")]
    D = [d for d in D if d["dK"] is not None]
    for lab, arms, col in GROUPS:
        P = [d for d in D if d["arm"] in arms]
        if P:
            ax.scatter([d["dF"] for d in P], [d["dK"] for d in P], s=9, color=col, alpha=.55, lw=0, label=f"{lab} ({len(P)})")
    ax.set_title(f"{name}: {len(D)} pairs", fontsize=11)
    ax.set_xlabel("ΔF (fact distance)")
    ax.set_xlim(-0.02, 1.02); ax.set_ylim(-0.02, 1.02); ax.grid(alpha=.25, lw=.6)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.legend(frameon=False, fontsize=7.5, loc="upper center", bbox_to_anchor=(0.45, 0.97))
axes[0].set_ylabel("ΔK (consideration distance)")
fig.tight_layout()
fig.savefig(ROOT / "docs/figures/m49-plane-splits.png", dpi=150)
print("ok")
