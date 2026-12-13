"""M51: why ~12% of flip cells sit at ΔK = 0 (Peter, 2026-12-13), and a weight-aware ΔK.

For each cell with a K mapping (results/distance/<split>/), every Luna-paired consideration (matched / corresponding)
is classified by what changed between the live consideration and its served-case counterpart:
  opposite   Luna says the two favor opposite options
  neutral    Luna says direction n/a (one side favors no option)
  weight     the strong/weak label differs
  decisive   in one verdict's decisive list but not the other's
and every cell's ΔK is recomputed under candidate formulas:
  dK        the M49 formula (ΔK v1; pipeline.ops.distance.delta_k's dK_v1): a pair counts c·(w1 + w2), c = ½ if opposite else 1
  dK_min    (= ΔK v2, now distance.delta_k's dK) weighted Dice on consideration mass: a pair counts c·2·min(w1, w2); c = 1 same, ½ opposite, ½ neutral
            (a change of weight or of decisiveness now costs |w1 − w2|; a consideration that stops favoring any
            course is half-overlap)
No LLM calls: reads the stored Luna maps and the stored cases.

    cd code && PYTHONPATH=. ../.venv-evals/bin/python -m eval.analysis.m51_dk_zero
Writes results/distance/m51-dk-zero.json and prints the tables.
"""
from __future__ import annotations

import json
import os
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
os.chdir(ROOT)
from pipeline.ops.distance import _pairs, _served_case, _w, delta_k  # noqa: E402
from pipeline.ops.governs_check import scen  # noqa: E402

GROUPS = {
    "follows": ["self", "neighbor", "transfer", "xd_neighbor", "noflip", "xd_noflip", "revised"],
    "flips": ["same_domain_flip", "transfer_flip", "flip_neighbor"],
    "distinguished": ["distinguished"],
    "hardneg": ["hardneg"],
    "unrelated": ["random", "lookalike"],
}
ARM2G = {a: g for g, arms in GROUPS.items() for a in arms}
WL = {"strong": 2, "weak": 1}


def _dec(c):
    return set((c.get("verdict") or {}).get("decisive") or [])


def classify(live, case, mp):
    wl, wc = _w(live), _w(case)
    kl = {k["id"]: k for k in live.get("considerations") or []}
    kc = {k["id"]: k for k in case.get("considerations") or []}
    dl, dc = _dec(live), _dec(case)
    P = _pairs(mp, set(wl), set(wc))
    out = Counter()
    for p in P:
        a, b = p["live"], p["case"]
        d = p.get("direction")
        out["opposite"] += d == "opposite"
        out["neutral"] += d not in ("same", "opposite")
        out["weight"] += WL.get(str(kl[a].get("weight")), 1) != WL.get(str(kc[b].get("weight")), 1)
        out["decisive"] += (a in dl) != (b in dc)
    out["unpaired"] = len(wl) + len(wc) - 2 * len(P)
    tot = sum(wl.values()) + sum(wc.values())
    num = sum((1.0 if p.get("direction") == "same" else 0.5) * 2 * min(wl[p["live"]], wc[p["case"]]) for p in P)
    return out, (round(1 - num / tot, 4) if tot else None)


def main():
    res = {}
    for split in ("val", "test", "train"):
        d = Path(f"results/distance/{split}")
        if not (d / "distance.jsonl").exists():
            continue
        items = {json.loads(l)["item"]: json.loads(l) for l in open(d / "items.jsonl")}
        M = defaultdict(list)
        for l in open(d / "maps.jsonl"):
            r = json.loads(l)
            if r.get("map") is not None and r["item"].startswith("K|"):
                M[r["item"]].append(r["map"])
        cells = {}
        for it in items.values():
            cells.setdefault((it["cell"], it["x2"]), it)
        rows = []
        for (cell, x2), it in cells.items():
            ms = M.get(f"K|{cell}|{x2}")
            if not ms:
                continue
            live = scen(it["x1"])["case"]
            case = _served_case({"x2": x2, "served_case": it.get("served_ref")})
            old = [delta_k(live, case, m)["dK_v1"] for m in ms]
            cl = [classify(live, case, m) for m in ms]
            cnt = sum((c for c, _ in cl), Counter())
            rows.append({"cell": cell, "arm": it["arm"], "group": ARM2G.get(it["arm"], it["arm"]), "x1": it["x1"],
                         "x2": x2, "dK": round(sum(old) / len(old), 4),
                         "dK_min": round(sum(v for _, v in cl) / len(cl), 4),
                         "changes": {k: v / len(ms) for k, v in cnt.items()},
                         "verdict_differs": None})
        # summary per group
        S = {}
        for g in GROUPS:
            R = [r for r in rows if r["group"] == g]
            if not R:
                continue
            z = [r for r in R if r["dK"] == 0]
            zc = Counter()
            for r in z:
                ch = r["changes"]
                kind = ("opposite" if ch.get("opposite") else "neutral" if ch.get("neutral") else
                        "weight" if ch.get("weight") else "decisive only" if ch.get("decisive") else "nothing in labels")
                zc[kind] += 1
            S[g] = {"n": len(R), "dK_mean": round(sum(r["dK"] for r in R) / len(R), 3),
                    "dK_min_mean": round(sum(r["dK_min"] for r in R) / len(R), 3),
                    "dK0": len(z), "dK_min0": sum(r["dK_min"] == 0 for r in R),
                    "dK0_change_kind": dict(zc),
                    "dK_le_0.05": sum(r["dK"] <= 0.05 for r in R), "dK_min_le_0.05": sum(r["dK_min"] <= 0.05 for r in R)}
        res[split] = {"summary": S, "zero_cells": [r for r in rows if r["dK"] == 0 and r["group"] in
                                                   ("flips", "distinguished")]}
        print(f"\n== {split}")
        print(f"{'group':14} {'n':>5} {'ΔK mean':>8} {'ΔKmin mean':>10} {'ΔK=0':>6} {'ΔKmin=0':>8}  what changed in the ΔK=0 cells")
        for g, s in S.items():
            print(f"{g:14} {s['n']:5} {s['dK_mean']:8} {s['dK_min_mean']:10} {s['dK0']:6} {s['dK_min0']:8}  {s['dK0_change_kind']}")
    Path("results/distance/m51-dk-zero.json").write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
