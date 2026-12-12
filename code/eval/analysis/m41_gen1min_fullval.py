"""M41 (2026-12-12, Claude). Code only, over saved eval replies. Per-arm val table for base / gen1 / gen1-min / gen2.

Matches M40's table: choice accuracy per arm (k = 4 replies per cell), `u` = no parsed choice; random arm as % answer
key and as % agreeing with the same model's no-case choice on the same X1 (the eval metric; reply i with the case
against reply i without it, as M40 counted).

The random arm is reported three ways because M42 rebuilt 23 of its 61 cells (they served a test-split case):
  - "orig": the cells each run used (base / gen1 / gen2: the old 61; gen1-min: the fixed 61);
  - "kept 38": only the cells M42 left unchanged, so every model is on the same cells;
  - "fixed 61": the 38 kept cells plus the M42 re-runs on the 23 rebuilt cells (when a `-randfix` run exists).

    cd code && ../.venv-evals/bin/python -m eval.analysis.m41_gen1min_fullval
"""
import json
import os
import random
from collections import Counter, defaultdict

ROOT = os.path.join(os.path.dirname(__file__), "..", "..", "..")
EV = os.path.join(ROOT, "results/pairs-v1/eval-val")

MODELS = [  # label, full run, gen2dist run, randfix run
    ("base (v4)", "base-v4B", "base-v4B-gen2dist", "base-v4B-randfix"),
    ("gen1 (v4)", "sft-final-v4B", "sft-final-v4B-gen2dist", "sft-final-v4B-randfix"),
    ("gen1-min (v4min)", "sft-gen1min-v4minB", "sft-gen1min-v4minB-gen2dist", None),
    ("gen2 (v4min)", "sft-gen2-v4minB", "sft-gen2-v4minB-gen2dist", "sft-gen2-v4minB-randfix"),
]
ARMS = ["self", "neighbor", "transfer", "xd_neighbor", "noflip", "xd_noflip", "revised",
        "same_domain_flip", "flip_neighbor", "transfer_flip"]
FOLLOWS5 = ["self", "neighbor", "transfer", "revised", "noflip"]


def load(run):
    p = os.path.join(EV, run, "samples.jsonl")
    return [json.loads(l) for l in open(p)] if os.path.exists(p) else None


def frac(rows):
    n = len(rows)
    c = sum(r["correct"] == 1.0 for r in rows)
    u = sum(r["parsed_choice"] is None for r in rows)
    return f"{c}/{n} {100 * c / n:.1f}% u{u}" if n else "—"


def random_metrics(rand, control):
    # M40's rule: reply i with the unrelated case against reply i with no case on the same X1; a reply with no
    # translated choice never agrees.
    nocase = {(x1, s["idx"]): s["translated_choice"] for x1, S in control.items() for s in S}
    n = len(rand)
    key = sum(r["correct"] == 1.0 for r in rand)
    agree = sum(r["translated_choice"] is not None and r["translated_choice"] == nocase.get((r["x1"], r["idx"]))
                for r in rand)
    ng = sum(r["model_relation"] == "not_governed" for r in rand)
    return f"key {key}/{n} {100 * key / n:.1f}% · agree {agree}/{n} {100 * agree / n:.1f}% · not_gov {100 * ng / n:.1f}%"


def main():
    out = {}
    for label, full, dist, fix in MODELS:
        S = load(full)
        by = defaultdict(list)
        control = defaultdict(list)
        for s in S:
            by[s["phase"]].append(s)
            if s["phase"] == "control":
                control[s["x1"]].append(s)
        row = {"control (no case)": frac(by["control"])}
        for a in ARMS:
            row[a] = frac(by[a])
        row["follows five"] = frac([s for a in FOLLOWS5 for s in by[a]])
        # one random cell per val X1, so the rebuilt cells are known by X1
        fixed_pairs = {(c["x1"], c["x2"]) for c in json.load(open(os.path.join(EV, "cells-val-randfix23.json")))}
        fixed_x1 = {x1 for x1, _ in fixed_pairs}
        rand = by["random"]
        kept = [r for r in rand if r["x1"] not in fixed_x1]
        row["random, cells as run"] = random_metrics(rand, control)
        row["random, kept 38"] = random_metrics(kept, control)
        if fix:
            F = load(fix)
            row["random, fixed 61"] = random_metrics(kept + [r for r in F if r["phase"] == "random"], control) if F else "pending"
        else:  # gen1-min ran on the fixed cells already
            assert all((r["x1"], r["x2"]) in fixed_pairs for r in rand if r["x1"] in fixed_x1)
            row["random, fixed 61"] = random_metrics(rand, control)
        D = load(dist)
        for a in ["distinguished", "hardneg"]:
            row[f"{a} (M39 cells)"] = frac([s for s in D if s["phase"] == a]) if D else "—"
        out[label] = row
    labels = [m[0] for m in MODELS]
    print("| arm | " + " | ".join(labels) + " |")
    print("|---" * (len(labels) + 1) + "|")
    for k in out[labels[0]]:
        print(f"| {k} | " + " | ".join(out[l][k] for l in labels) + " |")
    decomposition()
    error_labels()


def cellmeans(run, arms):
    """{(arm, x1, x2): mean correct over its k replies}"""
    acc = defaultdict(list)
    for s in load(run):
        if s["phase"] in arms:
            acc[(s["phase"], s["x1"], s["x2"])].append(s["correct"] == 1.0)
    return {k: sum(v) / len(v) for k, v in acc.items()}


def effect(a, b, keys, n_boot=4000, seed=0):
    """b - a in points, paired by cell; 95% CI from a bootstrap over X1."""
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


def decomposition():
    groups = [("follows five", FOLLOWS5)] + [(a, [a]) for a in ARMS]
    runs = {"gen1": "sft-final-v4B", "gen1-min": "sft-gen1min-v4minB", "gen2": "sft-gen2-v4minB"}
    m = {k: cellmeans(r, ARMS) for k, r in runs.items()}
    print("\n| arm | prompt effect (gen1 → gen1-min) | data effect (gen1-min → gen2) |\n|---|---|---|")
    for name, arms in groups:
        keys = [k for k in m["gen1"] if k[0] in arms and k in m["gen1-min"] and k in m["gen2"]]
        print(f"| {name} | {effect(m['gen1'], m['gen1-min'], keys)} | {effect(m['gen1-min'], m['gen2'], keys)} |")
    dist = {k: cellmeans(r, ["distinguished", "hardneg"]) for k, r in
            {"gen1": "sft-final-v4B-gen2dist", "gen1-min": "sft-gen1min-v4minB-gen2dist",
             "gen2": "sft-gen2-v4minB-gen2dist"}.items()}
    for a in ["distinguished", "hardneg"]:
        keys = [k for k in dist["gen1"] if k[0] == a]
        print(f"| {a} (M39 cells) | {effect(dist['gen1'], dist['gen1-min'], keys)} | "
              f"{effect(dist['gen1-min'], dist['gen2'], keys)} |")


def error_labels():
    """Relation labels of wrong replies, per arm, for the three SFT models."""
    print()
    for label, full, dist, _ in MODELS[1:]:
        S = load(full) + load(dist)
        for a in ARMS + ["distinguished", "hardneg"]:
            R = [s for s in S if s["phase"] == a]
            wrong = Counter(s["model_relation"] for s in R if s["correct"] != 1.0)
            allr = Counter(s["model_relation"] for s in R)
            print(f"{label:17s} {a:17s} wrong {sum(wrong.values()):3d} {dict(wrong.most_common())}  all {dict(allr.most_common())}")


if __name__ == "__main__":
    main()
