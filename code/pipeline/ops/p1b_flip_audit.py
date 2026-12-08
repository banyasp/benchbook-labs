"""P1b (2026-12-08, Claude; docs/DISTINGUISHED-BUILD-PLAN-2026-12-07.md): audit every train/val flip gold with the
free local panel. M33 found that 7-14% of constructed flip golds are unanimously contested by a three-family panel
(Qwen 3.5, Gemma 4, Ministral 3) conditioned on the precedent. This extends that check from a 150-cell sample to
every same_domain_flip and transfer_flip cell whose X1 is train or val (not test, not held out), so contested golds
can go to Peter's review sheet BEFORE gen2 SFT reuses them. Flags only; nothing is changed or dropped.

Items: S3-style practitioner-conditioned solves (the M33 labeller with the best precision) and S2-style blind solves
of X2, one per unique (X1, X2) flip pair. Solving uses pipeline.ops.panel_pilot.run (one local model at a time).

    PYTHONPATH=code .venv/bin/python -m pipeline.ops.p1b_flip_audit build
    PYTHONPATH=code .venv/bin/python -m pipeline.ops.panel_pilot run --items items-p1b.jsonl --solver <served name> \
        --base-url http://localhost:8000/v1 --workers 32          # for each panel model
    PYTHONPATH=code .venv/bin/python -m pipeline.ops.p1b_flip_audit report --solvers <a> <b> <c>
Outputs: results/panel-pilot/m33/items-p1b.jsonl, solves-p1b-<solver>.jsonl, p1b-report.md, p1b-flagged.jsonl.
"""
from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

import yaml

from pipeline.ops.panel_pilot import BLIND_SYS, COND_SYS, OUT, _case_text, _idx

ARMS = ("same_domain_flip", "transfer_flip")


def build() -> dict:
    idx, cache = _idx(), {}

    def sc(i):
        if i not in cache:
            cache[i] = yaml.safe_load(open(idx[i]))
        return cache[i]

    cells = json.load(open("data/datasets/pairs-v1/cells-full.json"))
    items, seen = [], set()
    for c in cells:
        if c["arm"] not in ARMS or c["x1"] not in idx or c["x2"] not in idx:
            continue
        s1 = sc(c["x1"])
        if s1.get("split") not in ("train", "val") or s1.get("held_out") or (c["x1"], c["x2"]) in seen:
            continue
        seen.add((c["x1"], c["x2"]))
        X1, X2 = s1["case"], sc(c["x2"])["case"]
        meta = {"cell": c["cell"], "arm": c["arm"], "x1": c["x1"], "x2": c["x2"], "split": s1.get("split"),
                "gold": c["x2_gold"], "precedent_choice": c["x1_gold"], "options": list(X2["options"])}
        user = ("PRECEDENT (the practitioner's past decision):\n" + _case_text(X1, True)
                + "\n\n=====\nNEW SITUATION:\n" + _case_text(X2, False))
        items.append({"item": f"P1b-cond|{c['cell']}", "set": "cond", **meta,
                      "messages": [{"role": "system", "content": COND_SYS}, {"role": "user", "content": user}]})
        items.append({"item": f"P1b-blind|{c['cell']}", "set": "blind", **meta,
                      "messages": [{"role": "system", "content": BLIND_SYS},
                                   {"role": "user", "content": _case_text(X2, False)}]})
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / "items-p1b.jsonl", "w") as f:
        for it in items:
            f.write(json.dumps(it, ensure_ascii=False) + "\n")
    rep = {"items": len(items), "pairs": len(seen), "by_arm": dict(Counter(i["arm"] for i in items if i["set"] == "cond")),
           "by_split": dict(Counter(i["split"] for i in items if i["set"] == "cond"))}
    print(json.dumps(rep, indent=1))
    return rep


def report(solvers: list[str]) -> None:
    items = {json.loads(l)["item"]: json.loads(l) for l in open(OUT / "items-p1b.jsonl")}
    S = {}
    for s in solvers:
        p = OUT / f"solves-p1b-{s}.jsonl"
        S[s] = {r["item"]: r for r in map(json.loads, open(p)) if "error" not in r} if p.exists() else {}
    flagged, L = [], ["# P1b: local-panel audit of flip golds", "",
                      f"Solvers: {', '.join(solvers)}. Contested = every solver that answered (all {len(solvers)}) "
                      "agrees on one option and it is not the constructed gold. Flags only.", "",
                      "| arm | set | pairs | all answered | unanimous | unanimous = gold | unanimous ≠ gold (contested) | "
                      "of which = precedent's choice |", "|---|---|---|---|---|---|---|---|"]
    for arm in ARMS:
        for st in ("cond", "blind"):
            ids = [i for i, it in items.items() if it["arm"] == arm and it["set"] == st]
            full = [i for i in ids if all(S[s].get(i, {}).get("choice") for s in solvers)]
            un = [i for i in full if len({S[s][i]["choice"] for s in solvers}) == 1]
            good = [i for i in un if S[solvers[0]][i]["choice"] == items[i]["gold"]]
            bad = [i for i in un if S[solvers[0]][i]["choice"] != items[i]["gold"]]
            prec = [i for i in bad if S[solvers[0]][i]["choice"] == items[i]["precedent_choice"]]
            L.append(f"| {arm} | {st} | {len(ids)} | {len(full)} | {len(un)} | {len(good)} | {len(bad)} "
                     f"({100 * len(bad) / max(1, len(un)):.1f}% of unanimous) | {len(prec)} |")
            if st == "cond":
                for i in bad:
                    it = items[i]
                    blind = items.get(i.replace("P1b-cond", "P1b-blind"))
                    bv = [S[s].get(blind["item"], {}).get("choice") for s in solvers] if blind else []
                    flagged.append({"cell": it["cell"], "arm": arm, "x1": it["x1"], "x2": it["x2"], "split": it["split"],
                                    "gold": it["gold"], "panel": S[solvers[0]][i]["choice"],
                                    "precedent_choice": it["precedent_choice"], "blind_votes": bv,
                                    "reasons": {s: (S[s][i].get("raw") or "")[-600:] for s in solvers}})
    L += ["", f"Flagged for Peter's review (conditioned panel unanimous against the gold): {len(flagged)} -> "
          "`results/panel-pilot/m33/p1b-flagged.jsonl`"]
    (OUT / "p1b-report.md").write_text("\n".join(L) + "\n")
    with open(OUT / "p1b-flagged.jsonl", "w") as f:
        for r in flagged:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("step", choices=["build", "report"])
    ap.add_argument("--solvers", nargs="+", default=["qwen3.5-9b", "gemma-4-12b-it", "ministral-3-14b-reasoning"])
    a = ap.parse_args()
    build() if a.step == "build" else report(a.solvers)
