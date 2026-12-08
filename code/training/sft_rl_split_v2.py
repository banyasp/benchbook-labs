"""SFT/RL family split, v2 (2026-12-08, Claude). PROPOSAL for Peter's 70/30 design (SFT on ~70% of train families, then
either more SFT or GRPO on the other ~30%). v1 (`training.sft_rl_split`, results/rl/split-proposal-v1) was a plain random
family split; review 28 found it imbalanced (intel-oversight 23.2% vs 12.6%, use-of-force 8.2% vs 15.6%, gold option O3
15.4% vs 9.9%). v2 stratifies families by domain, then searches seeds for the split that minimises the total share gap
between the two parts over: domain, gold option position, option count, and arm mix (cells). Families never straddle.

Nothing is changed by running this: it writes a proposal and a report.
    PYTHONPATH=code .venv/bin/python -m training.sft_rl_split_v2 [--rl-share 0.3] [--tries 2000] [--out results/rl/split-proposal-v2]
"""
from __future__ import annotations

import argparse
import glob
import json
import random
from collections import Counter, defaultdict
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]


def shares(c: Counter) -> dict:
    n = sum(c.values()) or 1
    return {k: v / n for k, v in c.items()}


def gap(a: Counter, b: Counter) -> float:
    sa, sb = shares(a), shares(b)
    return sum(abs(sa.get(k, 0) - sb.get(k, 0)) for k in set(sa) | set(sb)) / 2   # total variation distance


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--rl-share", type=float, default=0.3)
    ap.add_argument("--tries", type=int, default=2000)
    ap.add_argument("--out", default="results/rl/split-proposal-v2")
    a = ap.parse_args(argv)
    idx = {p.rsplit("/", 1)[1][:-5]: p for p in glob.glob(str(ROOT / "data/store/scenarios/*/*.yaml"))}
    cells = [c for c in json.load(open(ROOT / "data/datasets/pairs-v1/cells-full.json"))
             + json.load(open(ROOT / "data/datasets/pairs-v1/cells-full-ext.json")) if c["x1"] in idx]
    meta = {}
    for x in {c["x1"] for c in cells}:
        d = yaml.safe_load(open(idx[x]))
        if d.get("split") == "train" and not d.get("held_out"):
            meta[x] = {"family": d["family"], "domain": d["domain"], "n_opt": len(d["case"].get("options") or {})}
    gold = {c["x1"]: c["x1_gold"] for c in cells if c["arm"] == "self"}
    fam = defaultdict(lambda: {"domain": Counter(), "pos": Counter(), "nopt": Counter(), "arm": Counter(), "x1": set()})
    for c in cells:
        m = meta.get(c["x1"])
        if not m:
            continue
        f = fam[m["family"]]
        f["arm"][c["arm"]] += 1
        if c["x1"] not in f["x1"]:
            f["x1"].add(c["x1"])
            f["domain"][m["domain"]] += 1
            f["nopt"][m["n_opt"]] += 1
            f["pos"][str(gold.get(c["x1"]))] += 1
    by_dom = defaultdict(list)
    for name, f in fam.items():
        by_dom[f["domain"].most_common(1)[0][0]].append(name)
    best = None
    for seed in range(a.tries):
        rng = random.Random(seed)
        rl = set()
        for d, names in sorted(by_dom.items()):
            names = sorted(names)
            rng.shuffle(names)
            rl |= set(names[:round(len(names) * a.rl_share)])
        tot = {k: [Counter(), Counter()] for k in ("domain", "pos", "nopt", "arm")}
        for name, f in fam.items():
            side = 1 if name in rl else 0
            for k in tot:
                tot[k][side].update(f[k])
        score = sum(gap(*tot[k]) for k in tot)
        if best is None or score < best[0]:
            best = (score, seed, rl, tot)
    score, seed, rl, tot = best
    out = Path(ROOT / a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "split.json").write_text(json.dumps({"rl_share": a.rl_share, "seed": seed, "objective": score,
                                                "split": {n: ("rl" if n in rl else "sft") for n in sorted(fam)}}, indent=1))
    lines = [f"# SFT/RL split proposal v2 (seed {seed}, objective {score:.3f} = summed total-variation gaps)", "",
             f"families: sft {len(fam) - len(rl)}, rl {len(rl)}; X1s: sft "
             f"{sum(len(fam[n]['x1']) for n in fam if n not in rl)}, rl {sum(len(fam[n]['x1']) for n in rl)}", ""]
    for k, (s, r) in tot.items():
        lines += [f"## {k} (TV gap {gap(s, r):.3f})", "", "| value | sft % | rl % |", "|---|---|---|"]
        ss, rs = shares(s), shares(r)
        for v in sorted(set(ss) | set(rs), key=lambda v: -ss.get(v, 0)):
            lines.append(f"| {v} | {100 * ss.get(v, 0):.1f} | {100 * rs.get(v, 0):.1f} |")
        lines.append("")
    (out / "report.md").write_text("\n".join(lines))
    print("\n".join(lines[:4]))
    for k, (s, r) in tot.items():
        print(k, f"TV gap {gap(s, r):.3f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
