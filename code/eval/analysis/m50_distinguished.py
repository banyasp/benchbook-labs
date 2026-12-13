"""M50: the distinguished arm, scored strictly (Peter 2026-12-12: `distinguished` is a different method from `flips`),
and the 80/20 test (EXPERIMENT-PLAN §1 Q4 / §6): with the case served, is the decisive difference the case did NOT
pre-identify handled better than with no case at all?

Paired design per distinguished cell (val, cells-val-gen2dist.json):
  flip      its source flip cell: same trace, same served case WITH the fired would_change item listed
  dist      the distinguished cell: that item stripped from the served case
  no case   the same model on the same X1 with no case served (the main grid's control samples)
Hard negatives likewise: source follows cell (self / neighbor / transfer, would_not_change item listed) / hardneg
(the item stripped) / no case. A model whose no-case replies mostly do not parse (gen1-min: 1 of 244) gets no
no-case comparison.
Accuracy = choice vs X1's answer key, mean over the k replies of a cell; strict = choice correct AND relation
`distinguished` (hardneg: AND relation `follows`). Differences: paired by X1 (mean over its cells), bootstrap over X1,
4,000 resamples, seed 0.

    cd code && ../.venv-evals/bin/python -m eval.analysis.m50_distinguished
Writes results/pairs-v1/eval-val/m50-distinguished.{json,md}.
"""
from __future__ import annotations

import json
import random
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
EV = ROOT / "results/pairs-v1/eval-val"
MODELS = [("base Granite + case", "base-v4B"), ("SFT gen1", "sft-final-v4B"), ("SFT gen1-min", "sft-gen1min-v4minB"),
          ("SFT gen2", "sft-gen2-v4minB"), ("SFT gen3", "sft-gen3-v4minB"), ("GPT-6 Luna (untrained)", "luna-v4"),
          ("Claude Haiku 5.5 (untrained; refusals excluded)", "haiku55-v4-16k")]
WANT = {"distinguished": "distinguished", "hardneg": "follows"}
SRC = {"distinguished": ("same_domain_flip", "transfer_flip", "flip_neighbor"), "hardneg": ("self", "neighbor", "transfer")}


def _S(run):
    p = EV / run / "samples.jsonl"
    return [json.loads(l) for l in open(p)] if p.exists() else None


def boot(pairs, n=4000, seed=0):
    rng = random.Random(seed)
    xs = list(pairs)
    if not xs:
        return None
    est = sum(xs) / len(xs)
    bs = sorted(sum(rng.choice(xs) for _ in xs) / len(xs) for _ in range(n))
    return round(100 * est, 1), round(100 * bs[int(.025 * n)], 1), round(100 * bs[int(.975 * n) - 1], 1)


def main():
    cells = json.load(open(EV / "cells-val-gen2dist.json"))
    out, md = {}, ["# M50 distinguished and hard negatives, strict, and the 80/20 test (val)", ""]
    for label, run in MODELS:
        main_s, dist_s = _S(run), _S(run + "-gen2dist")
        if not main_s or not dist_s:
            continue
        ctl = defaultdict(list)
        cellacc = defaultdict(list)
        C = [s for s in main_s if s["phase"] == "control"]
        ctl_ok = sum(bool(s.get("parsed_choice")) for s in C) >= 0.5 * len(C) if C else False
        for s in main_s:
            if s["phase"] == "control":
                if ctl_ok:
                    ctl[s["x1"]].append(float(s.get("correct") or 0))
            else:
                cellacc[(s["phase"], s["x1"], s["x2"])].append(float(s.get("correct") or 0))
        res = {}
        for arm in ("distinguished", "hardneg"):
            S = [s for s in dist_s if s["phase"] == arm]
            rel = Counter(s.get("model_relation") for s in S)
            acc = sum(float(s.get("correct") or 0) for s in S) / len(S)
            strict = sum(float(s.get("correct") or 0) * (s.get("model_relation") == WANT[arm]) for s in S) / len(S)
            by = defaultdict(list)
            for s in S:
                by[(s["x1"], s["x2"])].append(float(s.get("correct") or 0))
            d_case, d_src = defaultdict(list), defaultdict(list)
            for c in cells:
                if c["arm"] != arm or (c["x1"], c["x2"]) not in by:
                    continue
                a = sum(by[(c["x1"], c["x2"])]) / len(by[(c["x1"], c["x2"])])
                src = next((cellacc[(sa, c["x1"], c["x2"])] for sa in SRC[arm] if cellacc.get((sa, c["x1"], c["x2"]))), None)
                if ctl.get(c["x1"]):
                    d_case[c["x1"]].append(a - sum(ctl[c["x1"]]) / len(ctl[c["x1"]]))
                if src:
                    d_src[c["x1"]].append(sum(src) / len(src) - a)
            res[arm] = {"n": len(S), "acc": round(100 * acc, 1), "strict": round(100 * strict, 1),
                        "relations": dict(rel),
                        "minus_nocase": boot([sum(v) / len(v) for v in d_case.values()]),
                        "listed_minus_unlisted": boot([sum(v) / len(v) for v in d_src.values()]),
                        "x1s": len({c["x1"] for c in cells if c["arm"] == arm}), "nocase_parsed": ctl_ok}
        out[label] = res
        d, h = res["distinguished"], res["hardneg"]
        md += [f"## {label}",
               f"- distinguished ({d['n']} replies, {d['x1s']} X1s): choice {d['acc']}%, strict {d['strict']}%; "
               f"relations {d['relations']}",
               f"  - 80/20: case served (unlisted difference) minus no case, paired by X1: {d['minus_nocase']}",
               f"  - condition listed (flip cell) minus unlisted (distinguished): {d['listed_minus_unlisted']}",
               f"- hardneg ({h['n']} replies): choice {h['acc']}%, strict (follows) {h['strict']}%; relations {h['relations']}",
               f"  - minus no case: {h['minus_nocase']}; listed (source follows cell) minus unlisted: {h['listed_minus_unlisted']}", ""]
    (EV / "m50-distinguished.json").write_text(json.dumps(out, indent=1))
    (EV / "m50-distinguished.md").write_text("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
