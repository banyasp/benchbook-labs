"""Copy check for the paper val read (Claude, 2026-12-17; M80): on the in-domain flip arms (same_domain_flip,
flip_neighbor) of the .r69h val cells, how often a reply's chosen option is the served case's own verdict, matched by
identical option text (X2's gold option `do` == one of X1's option `do`; cells where no X1 option has that exact text
are counted as unmatchable). Also the option `move` (act / ask / hold / ...) of chosen options vs keys, per run.
No LLM, no GPU, val only.

    PYTHONPATH=code .venv/bin/python -m eval.analysis.paper_val_copy [run ...]  -> results/pairs-v1/eval-val/paper-val/copy.json
"""
import glob
import json
import sys
from collections import Counter
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[3]
EV = ROOT / "results/pairs-v1/eval-val"
BF = ROOT / "data/datasets/pairs-v1/backflip-repair"
D = ("same_domain_flip", "flip_neighbor", "transfer_flip", "distinguished")
F = ("neighbor", "transfer", "noflip", "xd_neighbor", "xd_noflip", "hardneg")
_c = {}


def opts(x):
    if x not in _c:
        p = glob.glob(str(ROOT / f"data/store/scenarios/*/{x}.yaml"))
        _c[x] = yaml.safe_load(open(p[0]))["case"]["options"] if p else {}
    return _c[x]


def main(runs):
    T = {}
    for f in ("cells-val-m48.r69h.json", "cells-val-gen2dist.r69h.json"):
        for c in json.load(open(BF / f)):
            if c.get("in_set") is not False:
                T[(c["arm"], c["x1"], c["x2"])] = c
    out = {}
    for run in runs:
        cp = Counter()
        mv = {"D": Counter(), "D_wrong": Counter(), "D_key": Counter(), "F_wrong": Counter()}
        for l in open(EV / run / "samples.jsonl"):
            s = json.loads(l)
            k = (s["phase"], s["x1"], s["x2"])
            if k not in T:
                continue
            cell = T[k]
            o1 = opts(s["x1"])
            ch = (s.get("translated_choice") or "").replace("LIVE-", "")
            m = o1.get(ch, {}).get("move") if ch else "no choice"
            if s["phase"] in D:
                mv["D"][m] += 1
                mv["D_key"][o1.get(cell["key"], {}).get("move")] += 1
                if s.get("correct") != 1.0:
                    mv["D_wrong"][m] += 1
            elif s["phase"] in F and s.get("correct") != 1.0:
                mv["F_wrong"][m] += 1
            if s["phase"] in ("same_domain_flip", "flip_neighbor") and cell.get("x2_gold"):
                t2 = (opts(s["x2"]).get(cell["x2_gold"]) or {}).get("do")
                match = [i for i, v in o1.items() if v.get("do") == t2]
                if len(match) != 1:
                    cp["unmatchable"] += 1
                    continue
                cp["replies"] += 1
                cp["case_verdict_is_key"] += match[0] == cell["key"]
                cp["chose_case_verdict"] += ch == match[0]
                cp["correct"] += s.get("correct") == 1.0
                cp["no_choice"] += not ch
        out[run] = {"copy_in_domain_flip_arms": dict(cp), "moves": {k: dict(v) for k, v in mv.items()}}
        print(run, json.dumps(out[run]))
    (EV / "paper-val").mkdir(exist_ok=True)
    (EV / "paper-val" / "copy.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main(sys.argv[1:] or ["base-v4boxB-r69h", "base-v4boxB-r69h-gen2dist", "sft-gen5-v4boxB-r69h", "sft-gen5-v4boxB-r69h-gen2dist",
                          "sft-gen5-v4B-r69h", "sft-gen5-v4B-r69h-gen2dist", "sft-gen5-v4minB-r69h", "sft-gen5-v4minB-r69h-gen2dist"])
