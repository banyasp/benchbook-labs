"""M57: tables that were ad-hoc queries before the rescore, recomputed from the rescored samples (and, for comparison,
from the allpairs-scoring-v4 copies that `allpairs rescore` left in each run's versions/).

  1. M54: revised C′ v1 vs v2, base Granite + case and gen3 v1, on the 28 val cells with a v2 candidate (paired by
     v1_cell; k = 4). v1 = phase `revised` of base-v4B / sft-gen3-v4minB on those cells; v2 = the -revv2 runs.
  2. Base own case (phase `self`) and gen3 own case, before/after. Since M59 (v5.1) "after" carries the asterisk convention
     for the loosened omitted-option-list fallback (eval.analysis.loosened).
    PYTHONPATH=code .venv-evals/bin/python -m eval.analysis.m57_tables  -> results/pairs-v1/eval-val/rescore-r122/m57-tables.md
"""
from __future__ import annotations

import json
from pathlib import Path

from eval.analysis.loosened import FOOTNOTE, frac_star
from eval.analysis.m57_rescore_compare import before_file

EV = Path("results/pairs-v1/eval-val")
OUT = EV / "rescore-r122"


def load(run: str, before: bool = False) -> list[dict]:
    rd = EV / run
    f = before_file(rd) if before else rd / "samples.jsonl"
    return [json.loads(l) for l in f.open() if l.strip()] if f else []


def frac(rows) -> str:
    """k/n (p%), with the asterisk convention for the v5.1 loosened rule (eval.analysis.loosened)."""
    return frac_star(rows)


def main():
    cells = json.loads((EV / "cells-val-revised-v2.json").read_text())
    v1cells = {c["v1_cell"] for c in cells}
    L = ["# M57 recomputed tables (allpairs-scoring-v4 as scored -> v5.1 after the rescores, M57 + M59)\n",
         FOOTNOTE + "\n",
         "## M54: revised C′ v1 vs v2 on the 28 val cells with a v2 candidate (k = 4)\n",
         "| model | v1 C′ (v4) | v1 C′ (v5.1) | v2 C′ (v4) | v2 C′ (v5.1) |", "|---|---|---|---|---|"]
    for name, run in (("base Granite + case", "base-v4B"), ("gen3 v1", "sft-gen3-v4minB")):
        vals = []
        for before in (True, False):
            v1 = [r for r in load(run, before) if r["phase"] == "revised" and r.get("cell") in v1cells]
            v2 = load(f"{run}-revv2", before)
            vals.append((frac(v1), frac(v2)))
        L.append(f"| {name} | {vals[0][0]} | {vals[1][0]} | {vals[0][1]} | {vals[1][1]} |")
    L += ["\n## Own case (phase `self`, k = 4)\n", "| model | v4 | v5.1 |", "|---|---|---|"]
    for name, run in (("base Granite + case", "base-v4B"), ("gen1", "sft-final-v4B"), ("gen2", "sft-gen2-v4minB"),
                      ("gen3 v1", "sft-gen3-v4minB"), ("gen3 1 epoch", "sft-gen3first1ep-v4minB"),
                      ("gen3 2 epochs", "sft-gen3first2ep-v4minB"), ("base Qwen", "qwenraw-v4B"),
                      ("Luna", "luna-v4"), ("Haiku 5.5", "haiku55-v4-16k")):
        b = [r for r in load(run, True) if r["phase"] == "self"]
        a = [r for r in load(run) if r["phase"] == "self"]
        L.append(f"| {name} (`{run}`) | {frac(b)} | {frac(a)} |")
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "m57-tables.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
