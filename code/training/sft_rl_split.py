"""PROPOSAL (2026-12-03, Claude; Peter decides, docs/RL-RECIPE-2026-12-03.md §3.1 / D2): split the train anchors' FAMILIES
into an SFT part and an RL part, so GRPO trains on scenarios SFT never saw (no SFT/RL prompt overlap, R100).

Nothing is changed by running this: it writes a proposal file and a report. Families (not X1s) are split, so no
family's scenarios appear on both sides. A random cell (unrelated arm) is assigned by its X1's family; its served
anchor may come from the other part (it is unrelated by construction; flagged in the report).

    PYTHONPATH=code python -m training.sft_rl_split [--rl-share 0.3] [--seed 20261203] [--out results/rl/split-proposal-v1]

Writes <out>/split.json ({family: "sft" | "rl"}, plus parameters), <out>/report.md (per part: families, X1s, gen1 SFT
rows, RL pool cells by arm, and the train cells of the revised and extension arms that would join the RL part).
"""
from __future__ import annotations

import argparse
import json
import random
import time
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def _jl(p) -> list[dict]:
    return [json.loads(l) for l in Path(p).read_text().splitlines() if l.strip()]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--rl-share", type=float, default=0.3)
    ap.add_argument("--seed", type=int, default=20261203)
    ap.add_argument("--out", default="results/rl/split-proposal-v1")
    a = ap.parse_args(argv)
    el = {r["id"]: r for r in _jl(ROOT / "data/datasets/pairs-v1/eligibility.jsonl")}
    sft = _jl(ROOT / "results/sft/gen1/sft.jsonl")
    pool = _jl(ROOT / "results/rl/pool-gen1/pool.jsonl")
    fam_of = {x: el[x]["family"] for x in {r["x1"] for r in sft} | {r["x1"] for r in pool} if x in el}
    fams = sorted(set(fam_of.values()))
    rng = random.Random(a.seed)
    rng.shuffle(fams)
    n_rl = round(a.rl_share * len(fams))
    part = {f: ("rl" if i < n_rl else "sft") for i, f in enumerate(fams)}
    # extra RL candidates: train cells of revised + extension arms (never in SFT)
    from training.rl_data import eligible
    extra = []
    for f in ("cells-full.json", "cells-full-ext.json"):
        c = json.loads((ROOT / "data/datasets/pairs-v1" / f).read_text())
        c = c["cells"] if isinstance(c, dict) else c
        extra += eligible(c, ["revised", "xd_neighbor", "xd_noflip", "flip_neighbor"], ["train"])
    out = ROOT / a.out
    out.mkdir(parents=True, exist_ok=True)
    (out / "split.json").write_text(json.dumps({"created": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                                                "status": "PROPOSAL (Peter has not approved)", "rl_share": a.rl_share,
                                                "seed": a.seed, "families": part}, indent=1))

    def p_of(x1):
        return part.get(el.get(x1, {}).get("family"), "?")
    L = [f"# SFT/RL family split — PROPOSAL (`code/training/sft_rl_split.py`, seed {a.seed}, RL share {a.rl_share})", "",
         "Peter has not approved this. Nothing in the data or training changes until he does.", "",
         "| | SFT part | RL part |", "|---|---|---|",
         f"| families | {sum(v == 'sft' for v in part.values())} | {sum(v == 'rl' for v in part.values())} |",
         f"| train X1s | {len({x for x in fam_of if p_of(x) == 'sft'})} | {len({x for x in fam_of if p_of(x) == 'rl'})} |",
         f"| gen1 SFT rows (would train) | {sum(p_of(r['x1']) == 'sft' for r in sft)} | ({sum(p_of(r['x1']) == 'rl' for r in sft)} dropped from SFT) |",
         f"| gen1 RL pool cells (would train RL) | ({sum(p_of(r['x1']) == 'sft' for r in pool)} not used for RL) | {sum(p_of(r['x1']) == 'rl' for r in pool)} |",
         ""]
    by = Counter((p_of(r["x1"]), r["arm"]) for r in pool)
    L += ["RL pool cells by arm (gen1 arms):", "", "| arm | SFT part | RL part |", "|---|---|---|"]
    L += [f"| {arm} | {by[('sft', arm)]} | {by[('rl', arm)]} |" for arm in sorted({r['arm'] for r in pool})]
    bx = Counter((p_of(c["x1"]), c["arm"]) for c in extra)
    L += ["", "Train cells of arms never in SFT (candidates; revised recommended for RL, extension arms recommended held out):",
          "", "| arm | in SFT-part families | in RL-part families |", "|---|---|---|"]
    L += [f"| {arm} | {bx[('sft', arm)]} | {bx[('rl', arm)]} |" for arm in ["revised", "xd_neighbor", "xd_noflip", "flip_neighbor"]]
    cross = sum(1 for r in pool if r["arm"] == "random" and p_of(r["x1"]) != p_of(r["x2"]))
    L += ["", f"Random cells whose served anchor is in the other part: {cross} (unrelated by construction; acceptable).",
          f"X1s with no family in eligibility: {len({r['x1'] for r in sft} - set(fam_of))}."]
    (out / "report.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
