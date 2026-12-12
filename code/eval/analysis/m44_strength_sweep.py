"""M44 (2026-12-12, Claude). Code only, over saved eval replies. gen2 adapter-strength sweep on the full val cells.

The sweep runs serve copies of the gen2 adapter with every lora_B scaled by s (0.85, 0.70, 0.50), k = 1, v4min,
mode B, on cells-val.json (the M42-fixed random cells). Reference ×1.0 = reply idx 0 of sft-gen2-v4minB (k = 4), with
its random arm on the 38 kept cells plus idx 0 of sft-gen2-v4minB-randfix on the 23 rebuilt cells. Also shown: ×1.0
over all 4 replies, for scale (k = 1 runs carry about ±1.4x the noise of a k = 4 column).

Counting rules as M40/M41: `u` = no parsed choice; random-arm agreement = reply with the unrelated case against the
same-idx reply with no case on the same X1, with a translated choice. Effects vs ×1.0 idx 0 are paired by cell, with
a 95% bootstrap CI over X1 (4,000 resamples, seed 0).

    cd code && ../.venv-evals/bin/python -m eval.analysis.m44_strength_sweep
"""
import json
import os
import random
from collections import defaultdict

ROOT = os.path.join(os.path.dirname(__file__), "..", "..", "..")
EV = os.path.join(ROOT, "results/pairs-v1/eval-val")
ARMS = ["self", "neighbor", "transfer", "xd_neighbor", "noflip", "xd_noflip", "revised",
        "same_domain_flip", "flip_neighbor", "transfer_flip"]
FOLLOWS5 = ["self", "neighbor", "transfer", "revised", "noflip"]
GROUPS = ([("follows five", FOLLOWS5),
           ("all governed arms", ARMS)] + [(a, [a]) for a in ARMS])


def load(run):
    return [json.loads(l) for l in open(os.path.join(EV, run, "samples.jsonl"))]


def gen2_reference(idx0=True):
    fixed_x1 = {c["x1"] for c in json.load(open(os.path.join(EV, "cells-val-randfix23.json")))}
    S = [s for s in load("sft-gen2-v4minB") if not (s["phase"] == "random" and s["x1"] in fixed_x1)]
    S += [s for s in load("sft-gen2-v4minB-randfix") if s["phase"] == "random"]
    return [s for s in S if s["idx"] == 0] if idx0 else S


def frac(rows):
    n = len(rows)
    c = sum(r["correct"] == 1.0 for r in rows)
    u = sum(r["parsed_choice"] is None for r in rows)
    return f"{c}/{n} {100 * c / n:.1f}% u{u}" if n else "—"


def random_metrics(S):
    nocase = {(s["x1"], s["idx"]): s["translated_choice"] for s in S if s["phase"] == "control"}
    R = [s for s in S if s["phase"] == "random"]
    n = len(R)
    key = sum(r["correct"] == 1.0 for r in R)
    agree = sum(r["translated_choice"] is not None and r["translated_choice"] == nocase.get((r["x1"], r["idx"]))
                for r in R)
    ng = sum(r["model_relation"] == "not_governed" for r in R)
    return {"random: % key": f"{key}/{n} {100 * key / n:.1f}%",
            "random: % agree with no-case": f"{agree}/{n} {100 * agree / n:.1f}%",
            "random: % not_governed": f"{ng}/{n} {100 * ng / n:.1f}%"}


def cellmeans(S, arms):
    acc = defaultdict(list)
    for s in S:
        if s["phase"] in arms:
            acc[(s["phase"], s["x1"], s["x2"])].append(s["correct"] == 1.0)
    return {k: sum(v) / len(v) for k, v in acc.items()}


def effect(a, b, keys, n_boot=4000, seed=0):
    by_x1 = defaultdict(list)
    for k in keys:
        by_x1[k[1]].append(b[k] - a[k])
    x1s = sorted(by_x1)
    point = 100 * sum(sum(v) for v in by_x1.values()) / sum(len(v) for v in by_x1.values())
    rng = random.Random(seed)
    boots = []
    for _ in range(n_boot):
        pick = [rng.choice(x1s) for _ in x1s]
        boots.append(100 * sum(sum(by_x1[x]) for x in pick) / sum(len(by_x1[x]) for x in pick))
    boots.sort()
    return f"{point:+.1f} [{boots[int(0.025 * n_boot)]:+.1f}, {boots[int(0.975 * n_boot)]:+.1f}]"


def main():
    cols = {"×1.0 (k=4)": gen2_reference(idx0=False), "×1.0 (idx 0)": gen2_reference()}
    for s in ["085", "070", "050"]:
        cols[f"×0.{s[1:]}" if s != "050" else "×0.50"] = load(f"sft-gen2s{s}-v4minB-k1")
    cols = {k.replace("×0.85", "×0.85"): v for k, v in cols.items()}
    names = list(cols)
    rows = {}
    for n, S in cols.items():
        by = defaultdict(list)
        for s in S:
            by[s["phase"]].append(s)
        r = {"control (no case)": frac(by["control"])}
        for g, arms in GROUPS:
            r[g] = frac([s for a in arms for s in by[a]])
        r.update(random_metrics(S))
        rows[n] = r
    print("| arm | " + " | ".join(names) + " |\n|---" * 1 + "|---" * len(names) + "|")
    for k in rows[names[0]]:
        print(f"| {k} | " + " | ".join(rows[n][k] for n in names) + " |")

    ref = cellmeans(cols["×1.0 (idx 0)"], ARMS + ["control"])
    print("\nEffect vs ×1.0 idx 0, points, paired by cell, 95% CI over X1\n")
    sweep = names[2:]
    print("| arm | " + " | ".join(sweep) + " |\n|---" + "|---" * len(sweep) + "|")
    for g, arms in GROUPS + [("control (no case)", ["control"])]:
        out = []
        for n in sweep:
            m = cellmeans(cols[n], ARMS + ["control"])
            keys = [k for k in ref if k[0] in arms and k in m]
            out.append(effect(ref, m, keys))
        print(f"| {g} | " + " | ".join(out) + " |")


if __name__ == "__main__":
    main()
