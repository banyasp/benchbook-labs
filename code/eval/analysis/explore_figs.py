"""Figure for the VAL exploration (Claude, 2026-12-17): composition of should-depart replies per model x candidate
(correct / chose the served case's verdict / other wrong option / no readable choice), macro over the 4 depart
relationships, read from results/pairs-v1/eval-val/explore/explore.json (eval.analysis.explore_val). VAL only.

    PYTHONPATH=code .venv/bin/python -m eval.analysis.explore_figs   -> docs/paper/figs/val-depart-composition.png
"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]
J = ROOT / "results/pairs-v1/eval-val/explore/explore.json"
OUT = ROOT / "docs/paper/figs/val-depart-composition.png"
SEG = [("ok", "correct", "#257de0"), ("copy", "chose the served case's verdict", "#f47230"),
       ("other", "other wrong option", "#00b894"), ("nochoice", "no readable choice", "#f2a600")]
NAME = {"granite": "Granite 4.2 8B", "qwen": "Qwen 3.5 9B", "llama": "Llama 3.1 8B", "olmo": "Olmo 3 7B",
        "luna": "GPT-6 Luna", "nova": "Nova 2 Lite", "haiku": "Haiku 5.5"}
PARTIAL = {("granite", "T0·P0·E0"), ("luna", "T0·P1"), ("haiku", "T0·P0")}


def main():
    o = json.load(open(J))["depart_composition"]
    rows = []
    for m in ("granite", "qwen", "llama", "olmo", "luna", "nova", "haiku"):
        for lab, e in o.get(m, {}).items():
            tag = " (partial)" if (m, lab) in PARTIAL else (" [no distinguished run]" if m == "olmo" and "O92" in lab else "")
            rows.append((f"{NAME[m]}  {lab}{tag}", e))
    rows = rows[::-1]
    fig, ax = plt.subplots(figsize=(9.5, 0.34 * len(rows) + 1.6), dpi=160)
    for i, (lab, e) in enumerate(rows):
        left = 0.0
        for k, name, col in SEG:
            v = e[k]["est"]
            ax.barh(i, v, left=left, color=col, edgecolor="white", linewidth=1.5, height=0.72,
                    label=name if i == 0 else None)
            if k in ("ok", "copy") and v >= 8:
                ax.text(left + v / 2, i, f"{v:.0f}", ha="center", va="center", fontsize=7, color="#191919")
            left += v
    ax.set_yticks(range(len(rows)), [r[0] for r in rows], fontsize=7.5, color="#191919")
    ax.set_xlim(0, 100)
    ax.set_xlabel("% of replies on should-depart cells (macro over 4 relationships)", fontsize=8, color="#666666")
    ax.tick_params(axis="x", labelsize=7, colors="#666666")
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.spines["left"].set_color("#cccccc")
    ax.spines["bottom"].set_color("#cccccc")
    ax.legend(loc="lower center", bbox_to_anchor=(0.45, 1.0), ncol=4, fontsize=7, frameon=False)
    ax.set_title("VAL (exploratory): what models choose when the served case should be departed from",
                 fontsize=9, color="#191919", pad=22)
    fig.tight_layout()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT)
    print("wrote", OUT)


if __name__ == "__main__":
    main()
