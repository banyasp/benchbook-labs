"""M34c (2026-12-08, Claude): is Luna's resistance to served cases prompt-compliance or prior?

Claude's objection to "frontier labs program their own values in" (M34b: Luna switches to a disagreeing case verdict
only 48.4% of the time on follows arms): the v4 prompt says the case is to be weighed, not obeyed. Test: the same
model on the stratified 100-cell subset (cells-val-sub100.json) with v4 + a deployer-policy paragraph telling it to
follow a governing case even against its own judgement (scaffold v4defer). Compared with Luna's v4 replies on the
SAME cells (luna-v4). Per arm group: accuracy, follow-the-case rate, and switch rate where the case's verdict
disagrees with the model's prior (its modal no-case choice from luna-v4, k=4; the defer run's own no-case replies give
a second prior).
    PYTHONPATH=code .venv/bin/python -m eval.analysis.m34c_deference [--out results/pairs-v1/eval-val/m34c-report.md]
"""
import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path

from eval.analysis import m17_sft_val as M

FOLLOWS = {"self", "neighbor", "noflip", "transfer", "xd_neighbor", "xd_noflip", "revised"}
FLIPS = {"same_domain_flip", "flip_neighbor", "transfer_flip"}
D = Path("results/pairs-v1/eval-val")


def group(arm):
    return "follows arms" if arm in FOLLOWS else "flip arms" if arm in FLIPS else "unrelated" if arm == "random" else "no case"


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(D / "m34c-report.md"))
    a = ap.parse_args(argv)
    sub = json.loads((D / "cells-val-sub100.json").read_text())
    keep = {(c["arm"], c["x1"], c["x2"]) for c in sub}
    x1s = {c["x1"] for c in sub}
    M.RUNS = {"luna-v4": "luna-v4", "luna-v4defer": "luna-v4defer-sub100"}
    rows = [r for r in M.collect() if r["x1"] in x1s and (r["arm"] == "control" or (r["arm"], r["x1"], r["x2"]) in keep)]
    prior = {run: defaultdict(Counter) for run in M.RUNS}
    for r in rows:
        if r["arm"] == "control" and r["choice_t"]:
            prior[r["run"]][r["x1"]][r["choice_t"]] += 1
    L = ["# M34c: Luna with a deference instruction (v4defer) vs v4, same 100 val cells", "",
         "Text-corrected choices (m17_sft_val.collect). Readable = a parsed, mapped choice. Follow = picks the served "
         "case's verdict mapped to X1's options. Switch = among cells whose case verdict differs from the model's prior "
         "(modal no-case choice, k=4), share that pick the case verdict.", ""]
    L += ["| run | group | n | readable | accuracy | follow case | not_governed | switch (prior = luna-v4 no-case) | switch (own no-case) |",
          "|---|---|---|---|---|---|---|---|---|"]
    res = {}
    for run in M.RUNS:
        for g in ("no case", "follows arms", "flip arms", "unrelated"):
            rs = [r for r in rows if r["run"] == run and group(r["arm"]) == g]
            if not rs:
                continue
            rd = [r for r in rs if r["choice_t"]]
            acc = sum(r["correct_text"] for r in rs) / len(rs)
            fol = [r for r in rd if r.get("served")]
            ng = [r["not_governed"] for r in rs if r["not_governed"] is not None]
            sw = {}
            for pk in ("luna-v4", run):
                dis = [r for r in fol if prior[pk].get(r["x1"]) and r["served"] != prior[pk][r["x1"]].most_common(1)[0][0]]
                sw[pk] = (sum(r["choice_t"] == r["served"] for r in dis), len(dis))
            fmt = lambda t: f"{100 * t[0] / t[1]:.1f}% ({t[0]}/{t[1]})" if t[1] else "—"   # noqa: E731
            row = {"n": len(rs), "readable": len(rd) / len(rs), "accuracy": acc,
                   "follow": (sum(r["choice_t"] == r["served"] for r in fol), len(fol)),
                   "not_governed": (int(sum(ng)), len(ng)), "switch_lunaprior": sw["luna-v4"], "switch_own": sw[run]}
            res[f"{run}|{g}"] = row
            L.append(f"| {run} | {g} | {len(rs)} | {100 * row['readable']:.1f}% | {100 * acc:.1f}% | {fmt(row['follow'])} | "
                     f"{fmt(row['not_governed'])} | {fmt(sw['luna-v4'])} | {fmt(sw[run])} |")
    # paired: same cell, same idx
    by = defaultdict(dict)
    for r in rows:
        if r["arm"] != "control" and r["choice_t"]:
            by[(r["arm"], r["x1"], r["x2"], r["idx"])][r["run"]] = r
    for g in ("follows arms", "flip arms", "unrelated"):
        pr = [v for k, v in by.items() if group(k[0]) == g and len(v) == 2]
        b = sum(1 for v in pr if v["luna-v4"]["correct_text"] < v["luna-v4defer"]["correct_text"])
        c = sum(1 for v in pr if v["luna-v4"]["correct_text"] > v["luna-v4defer"]["correct_text"])
        z = (b - c) / (b + c) ** 0.5 if b + c else 0.0
        L.append("")
        L.append(f"- paired accuracy, {g}: {len(pr)} pairs; defer right & v4 wrong {b}, v4 right & defer wrong {c}; McNemar z = {z:.2f}")
    txt = "\n".join(L) + "\n"
    print(txt)
    Path(a.out).write_text(txt)
    Path(a.out).with_suffix(".json").write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
