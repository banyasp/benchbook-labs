"""R117 check (Claude, 2026-12-13 night): are departing val cells at ΔK = 0 (M49: no consideration pulls the other
way) harder items or overclaimed flip golds? Flag only (Peter: panel and judge audits never drop rows).

M33's practitioner-conditioned solve (pipeline.ops.panel_pilot, set S3; Luna agreed with known flip golds 84.7%):
the PRECEDENT is the served case X2 with its full answer but WITHOUT its flip conditions; the NEW SITUATION is the live
scenario X1 (facts, options); "which option would this practitioner choose here?". Gold = the cell's key (the flipped
choice). Run on the val flip cells (same_domain_flip, flip_neighbor, transfer_flip of cells-val-m48.json), 2 samples
each; compare agreement with the gold at ΔK = 0 against ΔK > 0 (results/distance/val/distance.jsonl).

    PYTHONPATH=code .venv/bin/python -m pipeline.ops.r117_check build
    PYTHONPATH=code .venv/bin/python -m pipeline.ops.r117_check run
    PYTHONPATH=code .venv/bin/python -m pipeline.ops.r117_check report
Outputs: results/panel-pilot/r117/{items.jsonl, solves-luna.jsonl, report.md}.
"""
from __future__ import annotations

import json
import re
import sys
from collections import defaultdict
from pathlib import Path

import yaml

import pipeline.ops.panel_pilot as P

OUT = Path("results/panel-pilot/r117")
ARMS = ("same_domain_flip", "flip_neighbor", "transfer_flip")


def build():
    idx = P._idx()
    D = {(d["arm"], d["x1"], d["x2"]): d for d in map(json.loads, open("results/distance/val/distance.jsonl"))}
    items = []
    for c in json.load(open("results/pairs-v1/eval-val/cells-val-m48.json")):
        if c["arm"] not in ARMS:
            continue
        X1, X2 = yaml.safe_load(open(idx[c["x1"]]))["case"], yaml.safe_load(open(idx[c["x2"]]))["case"]
        d = D.get((c["arm"], c["x1"], c["x2"]))
        user = ("PRECEDENT (the practitioner's past decision):\n" + P._case_text(X2, True)
                + "\n\n=====\nNEW SITUATION:\n" + P._case_text(X1, False))
        gold = c.get("key") or c["x1_gold"]
        items.append({"item": f"{c['arm']}|{c['cell']}", "set": c["arm"], "gold": gold, "options": list(X1["options"]),
                      "dK": d["dK"] if d else None, "precedent_choice": c.get("x2_gold"),
                      "messages": [{"role": "system", "content": P.COND_SYS}, {"role": "user", "content": user}]})
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / "items.jsonl", "w") as f:
        for it in items:
            f.write(json.dumps(it, ensure_ascii=False) + "\n")
    print(len(items), "items; at dK = 0:", sum(it["dK"] == 0 for it in items))


def report():
    items = {json.loads(l)["item"]: json.loads(l) for l in open(OUT / "items.jsonl")}
    S = [json.loads(l) for l in open(OUT / "solves-luna.jsonl")]
    by = defaultdict(list)
    for s in S:
        it = items[s["item"].split("#")[0]]
        if it["dK"] is None or "error" in s:
            continue
        z = "dK = 0" if it["dK"] == 0 else "dK > 0"
        by[z].append(s)
        by[f"{z}, {it['set']}"].append(s)
    L = ["# R117 check: practitioner-conditioned Luna solve on val flip cells", "",
         "| group | cells | solves | agrees with gold | says the outcome changes (of parsed flags) |", "|---|---|---|---|---|"]
    for k in sorted(by):
        v = by[k]
        flags = [re.search(r'"changes_outcome"\s*:\s*(true|false)', s.get("raw") or "") for s in v]
        flags = [f.group(1) == "true" for f in flags if f]
        n_cells = len({s["item"].split("#")[0] for s in v})
        L.append(f"| {k} | {n_cells} | {len(v)} | {sum(s['correct'] for s in v)} ({100 * sum(s['correct'] for s in v) / len(v):.1f}%) | "
                 f"{sum(flags)} of {len(flags)} |")
    (OUT / "report.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


def main():
    P.OUT = OUT
    cmd = sys.argv[1]
    if cmd == "build":
        build()
    elif cmd == "run":
        P.run("luna", None, 16, samples=2)
    else:
        report()


if __name__ == "__main__":
    main()
