"""M50 (2026-12-12/13, Claude): gen3 v1 against base, gen1 and gen2 on val, per relationship.

Choice accuracy per arm (k = 4 replies per cell; u = no parsed choice). The unrelated (random) arm is scored against
base Granite's no-case reference choice on the same X1 (eval.nocase_ref; Peter 2026-12-12), on the M48-far cells of
cells-val-m48.json only: gen3 ran on that file; base / gen1 / gen2 ran on the old cells, so their 34 cells whose served
case M48 kept are used (from the main run and its O46 `-randfix` run), plus the 26 replaced cells from their `-m48rand` runs when present. Distinguished is reported
by choice and strictly (choice AND relation `distinguished`). Paired effects gen2 → gen3: per cell the mean over k,
difference by cell, bootstrap over X1 (4,000 resamples, seed 0).

    cd code && ../.venv-evals/bin/python -m eval.analysis.m50_gen3_compare   -> results/pairs-v1/eval-val/m50-gen3.md
"""
from __future__ import annotations

import json
import random
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
EV = ROOT / "results/pairs-v1/eval-val"
MODELS = [("base + case", "base-v4B"), ("gen1", "sft-final-v4B"), ("gen2", "sft-gen2-v4minB"), ("gen3", "sft-gen3-v4minB")]
ARMS = ["self", "neighbor", "transfer", "xd_neighbor", "noflip", "xd_noflip", "revised",
        "same_domain_flip", "flip_neighbor", "transfer_flip"]
FOLLOWS5 = ["self", "neighbor", "transfer", "revised", "noflip"]


def load(run):
    p = EV / run / "samples.jsonl"
    return [json.loads(l) for l in open(p)] if p.exists() else []


def _local(o):
    s = str(o or "")
    return s.split("-", 1)[1] if s.startswith("LIVE-") else s


def far_cells():
    return {(c["x1"], c["x2"]) for c in json.load(open(EV / "cells-val-m48.json")) if c["arm"] == "random" and c.get("m48_far")}


def plain_mode():
    """O54 / R118: base Granite's own no-case mode on each X1 under the eval's conditions (base-v4B control replies, no
    prefill): the alternative unrelated-arm reference (self-agreement 89.9%)."""
    ctl = defaultdict(list)
    for s in load("base-v4B"):
        if s["phase"] == "control" and s.get("translated_choice"):
            ctl[s["x1"]].append(_local(s["translated_choice"]))
    return {x: Counter(v).most_common(1)[0][0] for x, v in ctl.items()}


def samples(run):
    """main run + -gen2dist + -m48rand, random restricted to M48-far cells and re-scored against the base reference."""
    ref = {r["x1"]: r.get("ref") for r in map(json.loads, open(ROOT / "results/nocase-ref/granite-4.2-8b/refs.jsonl"))}
    far = far_cells()
    out = []
    for s in load(run) + load(run + "-gen2dist") + load(run + "-randfix") + load(run + "-m48rand"):
        s = dict(s)
        if s["phase"] == "random":
            if (s["x1"], s["x2"]) not in far or not ref.get(s["x1"]):
                continue
            s["correct"] = float(_local(s.get("translated_choice")) == ref[s["x1"]])
        out.append(s)
    return out


def frac(rows, strict=None):
    n = len(rows)
    if not n:
        return "—"
    c = sum((r.get("correct") == 1.0) and (strict is None or r.get("model_relation") == strict) for r in rows)
    u = sum(r.get("parsed_choice") is None for r in rows)
    return f"{c}/{n} {100 * c / n:.1f}% u{u}"


def cellmeans(S, arms):
    acc = defaultdict(list)
    for s in S:
        if s["phase"] in arms:
            acc[(s["phase"], s["x1"], s["x2"])].append(s.get("correct") == 1.0)
    return {k: sum(v) / len(v) for k, v in acc.items()}


def effect(a, b, keys, n_boot=4000, seed=0):
    by_x1 = defaultdict(list)
    for k in keys:
        by_x1[k[1]].append(b[k] - a[k])
    if not by_x1:
        return "—"
    x1s = sorted(by_x1)
    point = 100 * sum(sum(v) for v in by_x1.values()) / sum(len(v) for v in by_x1.values())
    rng = random.Random(seed)
    boots = sorted(100 * sum(sum(by_x1[x]) for x in pick) / sum(len(by_x1[x]) for x in pick)
                   for pick in ([rng.choice(x1s) for _ in x1s] for _ in range(n_boot)))
    return f"{point:+.1f} [{boots[int(.025 * n_boot)]:+.1f}, {boots[int(.975 * n_boot)]:+.1f}] (n X1 {len(x1s)})"


def main():
    S = {lab: samples(run) for lab, run in MODELS}
    labs = [l for l in S if S[l]]
    rows = {}
    for lab in labs:
        by = defaultdict(list)
        for s in S[lab]:
            by[s["phase"]].append(s)
        r = {"no case (vs key)": frac(by["control"])}
        r.update({a: frac(by[a]) for a in ARMS})
        r["follows five"] = frac([s for a in FOLLOWS5 for s in by[a]])
        r["unrelated (vs base no-case ref, far cells)"] = frac(by["random"])
        pm = plain_mode()
        R = [s for s in by["random"] if s["x1"] in pm]
        r["unrelated (vs base plain no-case mode, O54)"] = (f"{sum(_local(s.get('translated_choice')) == pm[s['x1']] for s in R)}/{len(R)} "
                                                           f"{100 * sum(_local(s.get('translated_choice')) == pm[s['x1']] for s in R) / len(R):.1f}%" if R else "—")
        r["unrelated: % not_governed"] = (f"{100 * sum(s.get('model_relation') == 'not_governed' for s in by['random']) / len(by['random']):.1f}%"
                                          if by["random"] else "—")
        r["distinguished (choice)"] = frac(by["distinguished"])
        r["distinguished (strict)"] = frac(by["distinguished"], strict="distinguished")
        r["hardneg"] = frac(by["hardneg"])
        rows[lab] = r
    L = ["# M50 gen3 v1 vs base / gen1 / gen2 (val)", "", "| arm | " + " | ".join(labs) + " |", "|---" * (len(labs) + 1) + "|"]
    for k in rows[labs[0]]:
        L.append(f"| {k} | " + " | ".join(rows[l].get(k, "—") for l in labs) + " |")
    if "gen3" in S and "gen2" in S:
        allarms = ARMS + ["random", "distinguished", "hardneg"]
        m2, m3 = cellmeans(S["gen2"], allarms), cellmeans(S["gen3"], allarms)
        L += ["", "| arm | gen2 → gen3, paired by cell, bootstrap over X1 |", "|---|---|"]
        for name, arms in [("follows five", FOLLOWS5)] + [(a, [a]) for a in allarms]:
            keys = [k for k in m2 if k[0] in arms and k in m3]
            L.append(f"| {name} | {effect(m2, m3, keys)} |")
        wrong = Counter((s["phase"], s.get("model_relation")) for s in S["gen3"] if s.get("correct") != 1.0)
        L += ["", "gen3 wrong replies by (arm, relation): " + ", ".join(f"{a}/{r}: {n}" for (a, r), n in wrong.most_common(20))]
    (EV / "m50-gen3.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
