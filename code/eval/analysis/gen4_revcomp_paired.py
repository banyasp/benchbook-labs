"""gen4 ablation: paired gen4 − gen3-first 1-epoch differences on the revised compositions and the style-swap probe, with
the M63 estimator (eval.analysis.seed_ci.paired: X1-cluster ratio bootstrap, 4,000 draws, seed 0, + the training-seed
term). Val only; no LLM, no GPU. (Claude subagent, 2026-12-15; M60 "gen4 results".)

    PYTHONPATH=code .venv/bin/python -m eval.analysis.gen4_revcomp_paired      (.venv read-only, for scipy via seed_ci)
    -> results/pairs-v1/eval-val/gen4-ablation/revcomp-paired.{json,md}

Cells: in-set cells of data/datasets/pairs-v1/cells-revised-comp-val.json (no-trace X1s are in_set false since M66);
style-swap probe cells of results/pairs-v1/eval-val/cells-val-styleswap.json present in both runs. Accuracy = `correct`.
Checks run first (printed and saved): (1) A − A = 0 with a zero-width X1 interval; (2) the main-run arms built here
reproduce seed-ci.json's paired gen4-gen3first rows (same function, same inputs) exactly.
"""
from __future__ import annotations

import json
import math
from collections import defaultdict
from pathlib import Path

from eval.analysis.seed_ci import ARMS, paired

ROOT = Path(__file__).resolve().parents[3]
EV = ROOT / "results/pairs-v1/eval-val"
OUT = EV / "gen4-ablation"


def cells_of(run, keep=None, phases=None):
    out = defaultdict(lambda: defaultdict(list))
    for l in open(EV / run / "samples.jsonl"):
        r = json.loads(l)
        if r["phase"] == "control" or (phases and r["phase"] not in phases):
            continue
        if keep is not None and (r["x1"], r["x2"]) not in keep:
            continue
        out[r["phase"]][(r["x1"], r["x2"])].append(float(r.get("correct") == 1.0))
    return out


def main():
    sc = json.load(open(EV / "seed-ci/seed-ci.json"))
    s2, s2u = (sc["sigma_seed_pts"] / 100) ** 2, (sc["sigma_seed_upper95_pts"] / 100) ** 2
    res = {"sigma_seed_upper95_pts": sc["sigma_seed_upper95_pts"], "checks": {}, "revcomp": {}, "styleswap": {}}
    # check 2: main-run arms (no random: seed_ci scores it against the base reference, not `correct`)
    g4m, g3m = cells_of("sft-gen4-v4minB"), cells_of("sft-gen3first1ep-v4minB")
    rep = {}
    for arm, _ in ARMS:
        if arm in ("random", "distinguished", "hardneg") or arm not in g4m:
            continue
        mine = paired([g4m[arm]], [g3m[arm]], s2)
        ref = sc["paired"]["gen4-gen3first"][arm]
        rep[arm] = {"diff": [round(mine["diff"], 6), round(ref["diff"], 6)],
                    "ci_x1": [[round(v, 6) for v in mine["ci_x1"]], [round(v, 6) for v in ref["ci_x1"]]]}
    ok2 = all(v["diff"][0] == v["diff"][1] and v["ci_x1"][0] == v["ci_x1"][1] for v in rep.values())
    a = paired([g4m["revised"]], [g4m["revised"]], 0.0)
    res["checks"] = {"self_minus_self": a, "self_minus_self_ok": a["diff"] == 0 and a["ci_x1"] == [0.0, 0.0],
                     "reproduces_seed_ci_main_arms": ok2, "detail": rep}
    print("checks:", res["checks"]["self_minus_self_ok"], ok2)
    inset = {(c["x1"], c["x2"]) for c in json.load(open(ROOT / "data/datasets/pairs-v1/cells-revised-comp-val.json"))
             if c["in_set"]}
    g4 = cells_of("sft-gen4-v4minB-revcomp", inset)
    g3 = cells_of("sft-gen3first1ep-v4minB-revcomp", inset)
    for arm in sorted(set(g4) | set(g3)):
        A, B = g4.get(arm, {}), g3.get(arm, {})
        common = set(A) & set(B)
        A = {k: v for k, v in A.items() if k in common}
        B = {k: v for k, v in B.items() if k in common}
        p = paired([A], [B], s2)
        pu = paired([A], [B], s2u)
        k = lambda D: (int(sum(sum(v) for v in D.values())), sum(len(v) for v in D.values()))
        res["revcomp"][arm] = {"gen4": k(A), "gen3first": k(B), "cells": len(common), "x1s": p["x1s"],
                               "diff": p["diff"], "ci_x1": p["ci_x1"], "ci_total_upper": pu["ci_total"]}
    ss = {(c["x1"], c["x2"]) for c in json.load(open(EV / "cells-val-styleswap.json"))}
    g4s, g3s = cells_of("sft-gen4-v4minB-styleswap", ss), cells_of("sft-gen3first1ep-v4minB-styleswap", ss)
    allA = {k: v for arm in g4s for k, v in g4s[arm].items()}
    allB = {k: v for arm in g3s for k, v in g3s[arm].items()}
    common = set(allA) & set(allB)
    pu = paired([{k: allA[k] for k in common}], [{k: allB[k] for k in common}], s2u)
    res["styleswap"]["all probes, gen4 - gen3first"] = {
        "gen4": (int(sum(sum(allA[k]) for k in common)), sum(len(allA[k]) for k in common)),
        "gen3first": (int(sum(sum(allB[k]) for k in common)), sum(len(allB[k]) for k in common)),
        "cells": len(common), "x1s": pu["x1s"], "diff": pu["diff"], "ci_x1": pu["ci_x1"], "ci_total_upper": pu["ci_total"]}
    # flip arms of the main run split by the R123 back-flip audit flag (as eval.analysis.flip_flag_split)
    flag = {(c["x1"], c["x2"]): c["status"] == "ok" for c in json.load(open(ROOT / "results/revcomp/backflip-audit/cells.json"))
            if c["split"] == "val"}
    res["flip_by_flag"] = {}
    for arm in ("same_domain_flip", "flip_neighbor", "transfer_flip", "ALL"):
        arms = ["same_domain_flip", "flip_neighbor", "transfer_flip"] if arm == "ALL" else [arm]
        for g in (True, False):
            A = {k: v for a_ in arms for k, v in g4m[a_].items() if flag.get(k) is g}
            B = {k: v for a_ in arms for k, v in g3m[a_].items() if flag.get(k) is g}
            pu = paired([A], [B], s2u)
            res["flip_by_flag"][f"{arm} {'clean' if g else 'flagged'}"] = {
                "gen4": (int(sum(sum(v) for v in A.values())), sum(len(v) for v in A.values())),
                "gen3first": (int(sum(sum(v) for v in B.values())), sum(len(v) for v in B.values())),
                "cells": len(A), "x1s": pu["x1s"], "diff": pu["diff"], "ci_x1": pu["ci_x1"], "ci_total_upper": pu["ci_total"]}
    # R132 monitor: flip and distinguished arms by the served case's support margin (pipeline.sft.gen4_assemble
    # item_features: support(verdict) - max support(other option), as in the gen4 mixture audit, O68)
    from pipeline.sft.gen4_assemble import item_features
    cache = {}
    g4d, g3d = cells_of("sft-gen4-v4minB-gen2dist"), cells_of("sft-gen3first1ep-v4minB-gen2dist")
    res["by_margin"] = {}
    for arm, A0, B0 in [(a_, g4m[a_], g3m[a_]) for a_ in ("same_domain_flip", "flip_neighbor", "transfer_flip")] + \
                       [("distinguished", g4d["distinguished"], g3d["distinguished"])]:
        mg = {}
        for (x1, x2) in A0:
            f = item_features({"arm": arm, "x1": x1, "x2": x2, "relation": "flips", "key": "O1"}, cache)
            mg[(x1, x2)] = f.get("margin")
        for band, test in (("margin<=0", lambda m: m is not None and m <= 0), ("margin>0", lambda m: m is not None and m > 0)):
            A = {k: v for k, v in A0.items() if test(mg.get(k))}
            B = {k: v for k, v in B0.items() if test(mg.get(k))}
            if not A:
                continue
            pu = paired([A], [B], s2u)
            res["by_margin"][f"{arm} {band}"] = {
                "gen4": (int(sum(sum(v) for v in A.values())), sum(len(v) for v in A.values())),
                "gen3first": (int(sum(sum(v) for v in B.values())), sum(len(v) for v in B.values())),
                "cells": len(A), "x1s": pu["x1s"], "diff": pu["diff"], "ci_x1": pu["ci_x1"], "ci_total_upper": pu["ci_total"]}
        res["by_margin"][f"{arm} margin unknown (cells)"] = sum(1 for k in A0 if mg.get(k) is None)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "revcomp-paired.json").write_text(json.dumps(res, indent=1))
    L = ["# gen4 − gen3-first 1-epoch, paired, on the revised compositions (val, in-set cells)", "",
         "Code: `eval.analysis.gen4_revcomp_paired` (M63 estimator `seed_ci.paired`). Interval: X1-cluster bootstrap, and "
         f"with the training-seed term at the upper-bound SD {sc['sigma_seed_upper95_pts']:.2f} pts. Checks: self − self "
         f"= 0 ({res['checks']['self_minus_self_ok']}); reproduces seed-ci.json's main-arm paired rows exactly ({ok2}).", "",
         "| relationship | gen4 | gen3-first | cells / X1s | difference (pts) | X1 only | + seed (upper) |", "|---|---|---|---|---|---|---|"]
    for arm, e in (list(res["revcomp"].items()) + list(res["styleswap"].items())
                   + [("main-run " + k + " (R123 flag)", v) for k, v in res["flip_by_flag"].items()]
                   + [(k + " (served margin, R132)", v) for k, v in res["by_margin"].items() if isinstance(v, dict)]):
        L.append(f"| {arm} | {e['gen4'][0]}/{e['gen4'][1]} | {e['gen3first'][0]}/{e['gen3first'][1]} | {e['cells']} / "
                 f"{e['x1s']} | {e['diff']:+.1f} | [{e['ci_x1'][0]:+.1f}, {e['ci_x1'][1]:+.1f}] | "
                 f"[{e['ci_total_upper'][0]:+.1f}, {e['ci_total_upper'][1]:+.1f}] |")
    L.append("")
    L.append("Cells with no computable served margin (left out of the margin rows): " +
             json.dumps({k: v for k, v in res["by_margin"].items() if not isinstance(v, dict)}))
    (OUT / "revcomp-paired.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
