"""gen5 vs gen4 (and gen3-first 1 epoch) on val, per relationship, with seed-aware intervals (Claude, 2026-12-16; M72).
Val only. No LLM call, no GPU. Reuses eval.analysis.seed_ci's tested pieces (run_cells, paired, cluster_ci,
seed_estimate: M63) without touching its shared outputs.

    PYTHONPATH=code .venv/bin/python -m eval.analysis.gen5_compare [--check] [--changed-only <cells json> ...]
    -> results/pairs-v1/eval-val/gen5-compare/{compare.json, compare.md, flip-flag-split.md}

--check: the known-answer test: recompute seed_ci's saved gen4 − gen3-first paired differences
(results/pairs-v1/eval-val/seed-ci/seed-ci.json) through this module's code path and compare.

Each model: the main run (cells-val-m48 + control) and its -gen2dist / -randfix / -m48rand runs (as seed_ci), plus
-revcomp (revised compositions and twins) and -styleswap (R136 probe), each phase its own relationship. One seed per
model; seed SD = the M63 upper 95% bound from gen3's two seeds (recomputed here, same function).
"""
from __future__ import annotations

import argparse
import json
import math
from collections import defaultdict
from pathlib import Path

from eval.analysis import seed_ci as S
from eval.analysis.qwensft_vs_gen3_paired import load, local, refs
from eval.analysis.seed_var import cluster_ci

EV = S.EV
OUT = EV / "gen5-compare"
MODELS = [("gen3first", "gen3-first 1ep", "sft-gen3first1ep-v4minB"), ("gen4", "gen4", "sft-gen4-v4minB"),
          ("gen5", "gen5", "sft-gen5-v4minB")]
SUFFIXES = [""] + S.EXTRAS + ["-revcomp", "-styleswap"]
EXTRA_ARMS = [("revised_neighbor", "revised neighbor"), ("revised_transfer", "revised transfer"),
              ("revised_noflip", "revised non-flip"), ("revised_same_domain_flip", "revised in-domain flip"),
              ("revised_transfer_flip", "revised flip-transfer (held out)"), ("revised_xd_neighbor", "revised xd neighbor"),
              ("revised_xd_noflip", "revised xd non-flip")]
STYLE = ["self", "neighbor", "transfer", "noflip", "same_domain_flip", "transfer_flip", "xd_neighbor", "xd_noflip"]


def arms():
    out = [(a, l) for a, l in S.ARMS if a != "revised"] + [("revised", "revised C′ v1"), ("revised_v21", "revised C′ v2.1 own case")] + EXTRA_ARMS
    return out + [(f"styleswap_{a}", f"style-swap {a}") for a in STYLE]


def cells_of(main: str, ref: dict, far: set, keep: set | None = None) -> dict:
    """{arm: {(x1, x2): [0/1 per reply]}}; as seed_ci.run_cells, over more suffixes. keep: (x1, x2) subset."""
    out = defaultdict(lambda: defaultdict(list))
    for suf in SUFFIXES:
        p = EV / (main + suf) / "samples.jsonl"
        if not p.exists():
            continue
        for r in load(main + suf):
            arm = r["phase"]
            if suf == "-revcomp" and arm == "revised":
                arm = "revised_v21"                      # C′ v2.1 own case, kept apart from the main run's C′ v1
            if arm == "control":
                continue
            if keep is not None and (r["x1"], r["x2"]) not in keep:
                continue
            if arm == "random":
                if (r["x1"], r["x2"]) not in far or r["x1"] not in ref:
                    continue
                ok = float(local(r.get("translated_choice")) == ref[r["x1"]]["ref"])
            else:
                ok = float(r.get("correct") == 1.0)
            out[arm][(r["x1"], r["x2"])].append(ok)
    return out


def sigma2():
    R = refs("granite")
    far = S.far_cells()
    g = [S.run_cells(run, R, far) for run in ("sft-gen3-v4minB", "sft-gen3s1-v4minB")]
    _, s2, s2u, _ = S.seed_estimate(g)
    return s2, s2u


def check():
    """Recompute seed_ci's saved gen4 − gen3first paired rows with seed_ci's own loader (S.run_cells) and S.paired."""
    saved = json.load(open(EV / "seed-ci/seed-ci.json"))["paired"]["gen4-gen3first"]
    R, far = refs("granite"), S.far_cells()
    s2, _ = sigma2()
    A, B = S.run_cells("sft-gen4-v4minB", R, far), S.run_cells("sft-gen3first1ep-v4minB", R, far)
    bad = []
    for arm, x in saved.items():
        y = S.paired([A[arm]], [B[arm]], s2)
        if abs(y["diff"] - x["diff"]) > 1e-9 or any(abs(a - b) > 1e-9 for a, b in zip(y["ci_x1"], x["ci_x1"])):
            bad.append((arm, x["diff"], y["diff"]))
    # and this module's loader on the main run's arms must equal seed_ci's for the arms seed_ci covers
    mine = cells_of("sft-gen4-v4minB", R, far)
    diff_loader = [a for a in A if dict(A[a]) != dict(mine.get(a, {}))]
    res = {"arms_compared": len(saved), "paired_mismatches": bad, "loader_mismatch_arms": diff_loader}
    print(json.dumps(res, indent=1))
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--changed-only", nargs="*", help="cells json file(s): restrict to their (x1, x2) pairs; output "
                                                      "suffix -changed")
    ap.add_argument("--inset", help="suffix (e.g. r69g): keep only cells in set in data/datasets/pairs-v1/backflip-repair/"
                                    "cells-val-*.<suffix>.json (audit RF3); outputs compare-inset.*")
    ap.add_argument("--runs", nargs="*", help="override main runs: key=run (e.g. gen5=sft-gen5-v4minB-r69val)")
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    if a.check:
        (OUT / "check.json").write_text(json.dumps(check(), indent=1))
        return
    keep = None
    if a.inset:
        import re
        keep, dropped = set(), []
        for name in ("m48", "gen2dist", "styleswap", "revcomp"):
            orig = {c["cell"]: c for c in json.load(open(EV / f"cells-val-{name}.json"))}
            for c in json.load(open(S.ROOT / f"data/datasets/pairs-v1/backflip-repair/cells-val-{name}.{a.inset}.json")):
                o = orig[re.sub(r"-r69[a-z]*$", "", c["cell"])]
                (dropped.append((name, o["cell"], c.get("oos_reason"))) if c.get("in_set") is False
                 else keep.add((o["x1"], o["x2"])))
        drop_keys = set()
        for name in ("m48", "gen2dist", "styleswap", "revcomp"):
            orig = {c["cell"]: c for c in json.load(open(EV / f"cells-val-{name}.json"))}
            drop_keys |= {(orig[cid]["x1"], orig[cid]["x2"]) for n_, cid, _ in dropped if n_ == name}
        keep -= drop_keys                                  # a (x1, x2) out of set in any file is out everywhere
        (OUT / "inset-dropped.json").write_text(json.dumps(dropped, indent=1))
    if a.changed_only:
        keep = set()
        for f in a.changed_only:
            for c in json.load(open(f)):
                keep.add((c["x1"], c["x2"]))
    models = list(MODELS)
    if a.runs:
        ov = dict(x.split("=", 1) for x in a.runs)
        models = [(k, l, ov.get(k, r)) for k, l, r in models]
    R, far = refs("granite"), S.far_cells()
    s2, s2u = sigma2()
    C = {k: cells_of(run, R, far, keep) for k, _, run in models if (EV / run / "samples.jsonl").exists()}
    res = {"sigma_seed_pts": 100 * math.sqrt(s2), "sigma_seed_upper95_pts": 100 * math.sqrt(s2u),
           "runs": {k: r for k, _, r in models}, "models": {}, "paired": {}}
    for k, lab, run in models:
        if k not in C:
            continue
        out = {}
        for arm, _ in arms():
            cells = C[k].get(arm)
            if not cells:
                continue
            g, y = S.flat([cells])
            _, ci_x1, ci_t = cluster_ci(g, y, s2u)
            out[arm] = {"correct": sum(y), "n": len(y), "acc": 100 * sum(y) / len(y), "cells": len(cells),
                        "x1s": len(set(g)), "ci_x1": [100 * ci_x1[0], 100 * ci_x1[1]], "ci_total_upper": [100 * ci_t[0], 100 * ci_t[1]]}
        res["models"][k] = {"label": lab, "run": run, "arms": out}
    for A_, B_ in (("gen5", "gen4"), ("gen5", "gen3first"), ("gen4", "gen3first")):
        if A_ in C and B_ in C:
            res["paired"][f"{A_}-{B_}"] = {arm: {**S.paired([C[A_][arm]], [C[B_][arm]], s2),
                                                 "ci_total_upper": S.paired([C[A_][arm]], [C[B_][arm]], s2u)["ci_total"]}
                                           for arm, _ in arms() if arm in C[A_] and arm in C[B_]}
    suf = "-inset" if a.inset else "-changed" if keep is not None else ""
    (OUT / f"compare{suf}.json").write_text(json.dumps(res, indent=1))
    L = [f"# gen5 vs gen4 vs gen3-first 1ep, val, per relationship{' (in-set cells only, ' + a.inset + ')' if a.inset else ' (changed val cells only)' if keep else ''}", "",
         "Code: `eval.analysis.gen5_compare` (seed_ci's estimator, M63). k = 4. Unrelated: M48-far cells vs the base "
         f"F/K-prefilled no-case reference (R118). Intervals: 95% X1-cluster bootstrap + training-seed SD (upper bound "
         f"{res['sigma_seed_upper95_pts']:.2f} pts, gen3's two seeds), one seed per model.", "",
         "| relationship | " + " | ".join(f"{l} correct/n (%)" for _, l, _ in models) + " | gen5 − gen4 [95% total] | gen5 − gen3-first [95% total] |",
         "|---|" + "---|" * (len(models) + 2)]
    for arm, lab in arms():
        row = []
        for k, _, _ in models:
            x = res["models"].get(k, {}).get("arms", {}).get(arm)
            row.append("–" if not x else f"{x['correct']:.0f}/{x['n']} ({x['acc']:.1f})")
        if all(c == "–" for c in row):
            continue
        for nm in ("gen5-gen4", "gen5-gen3first"):
            x = res["paired"].get(nm, {}).get(arm)
            row.append("–" if not x else f"{x['diff']:+.1f} [{x['ci_total_upper'][0]:+.1f}, {x['ci_total_upper'][1]:+.1f}]")
        L.append(f"| {lab} | " + " | ".join(row) + " |")
    (OUT / f"compare{suf}.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))
    if keep is None or a.inset:
        flip_split(models, keep if a.inset else None, suf)


def flip_split(models, keep=None, suf=""):
    """eval.analysis.flip_flag_split's split (R123 audit: clean = a back-flip item holds in X1's facts) for these models."""
    from eval.analysis import flip_flag_split as F
    flag = {(c["x1"], c["x2"]): c["status"] == "ok" for c in json.load(open(F.AUDIT)) if c["split"] == "val"}
    L = ["# Flip arms on val split by the back-flip audit flag (R123, O69): gen3-first 1ep, gen4, gen5", "",
         "Code: `eval.analysis.gen5_compare` (the counting of `eval.analysis.flip_flag_split`). clean = a back-flip "
         "item's condition holds in X1's facts (audit status ok); flagged = it does not. Accuracy = `correct`, k = 4. "
         "Val cells are NOT repaired (the M69 repair is train only).", "",
         "| model | arm | clean: correct/n (%) | flagged: correct/n (%) | cells clean / flagged | unmatched replies |",
         "|---|---|---|---|---|---|"]
    for k, lab, run in models:
        p = EV / run / "samples.jsonl"
        if not p.exists():
            continue
        acc, cells, miss = defaultdict(lambda: [0.0, 0]), defaultdict(set), defaultdict(int)
        for l in open(p):
            s = json.loads(l)
            if s.get("phase") not in F.ARMS:
                continue
            key = (s["x1"], s["x2"])
            if keep is not None and key not in keep:
                continue
            if key not in flag:
                miss[s["phase"]] += 1
                continue
            g = "clean" if flag[key] else "flagged"
            acc[(s["phase"], g)][0] += float(s.get("correct") or 0)
            acc[(s["phase"], g)][1] += 1
            cells[(s["phase"], g)].add(key)
        for arm in F.ARMS:
            c, f = acc[(arm, "clean")], acc[(arm, "flagged")]
            pc = f"{c[0]:.0f}/{c[1]} ({100 * c[0] / c[1]:.1f})" if c[1] else "–"
            pf = f"{f[0]:.0f}/{f[1]} ({100 * f[0] / f[1]:.1f})" if f[1] else "–"
            L.append(f"| {lab} | {arm} | {pc} | {pf} | {len(cells[(arm, 'clean')])} / {len(cells[(arm, 'flagged')])} | {miss[arm]} |")
    (OUT / f"flip-flag-split{suf}.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


# ------------------------------------------------------------------------------------------------- changed val cells
CHANGED_SETS = [("m48", "cells-val-m48.json", ""), ("gen2dist", "cells-val-gen2dist.json", "-gen2dist"),
                ("styleswap", "cells-val-styleswap.json", "-styleswap"), ("revcomp", "cells-val-revcomp.json", "-revcomp")]


def changed(suffix: str, runs_new: dict, out_name: str):
    """Before / after the repair on the CHANGED val cells only: per model, the original cells as scored in its main val
    runs (v1 X1 / served case) and the repaired cells (runs_new[key] = main run name of its r69 runs; -gen2dist /
    -styleswap suffixes as the main runs). Unrelated arm: cells far in the re-run M48 check (results/sft/gen5/
    m48-val-<suffix>/far.json) against base Granite's no-case reference of that X1 (shared refs for v1 X1s,
    results/sft/gen5/nocase-ref-val-<suffix>/refs.jsonl for repaired ones)."""
    NEW = S.ROOT / "data/datasets/pairs-v1/backflip-repair"
    G5 = S.ROOT / "results/sft/gen5"
    old_keys, new_keys = defaultdict(set), defaultdict(set)
    for name, f, _ in CHANGED_SETS:
        old = {c["cell"]: c for c in json.load(open(EV / f))}
        # the eval subset: changed AND in set (pipeline.sft.gen5_assemble val-subsets)
        new = {c["cell"]: c for c in json.load(open(G5 / f"val-{suffix}" / f"cells-val-{name}-changed.json"))}
        import re
        for cid, n in new.items():                         # the original cell: the same id without the -r69* tag
            o = old[re.sub(r"-r69[a-z]*$", "", cid)]
            old_keys[name].add((o["x1"], o["x2"]))
            new_keys[name].add((n["x1"], n["x2"]))
    R = refs("granite")
    p = G5 / f"nocase-ref-val-{suffix}" / "refs.jsonl"
    if p.exists():
        R.update({r["x1"]: r for r in map(json.loads, open(p)) if r.get("ref")})
    far_old = S.far_cells()
    fp = G5 / f"m48-val-{suffix}" / "far.json"
    far_new = {tuple(x) for x in json.load(open(fp))} if fp.exists() else set()
    s2, s2u = sigma2()

    def load_set(main, keys_by, far):
        out = defaultdict(lambda: defaultdict(list))
        for name, _, suf in CHANGED_SETS:
            pth = EV / (main + suf) / "samples.jsonl"
            if not pth.exists():
                continue
            for r in load(main + suf):
                k = (r["x1"], r["x2"])
                if k not in keys_by[name] or r["phase"] == "control":
                    continue
                arm = r["phase"]
                if suf == "-revcomp" and arm == "revised":
                    arm = "revised_v21"
                if arm == "random":
                    if k not in far or r["x1"] not in R:
                        continue
                    ok = float(local(r.get("translated_choice")) == R[r["x1"]]["ref"])
                else:
                    ok = float(r.get("correct") == 1.0)
                out[arm][k].append(ok)
        return out

    res = {"suffix": suffix, "changed_cells": {k: len(v) for k, v in new_keys.items()}, "models": {}}
    for k, lab, run in MODELS:
        A = load_set(run, old_keys, far_old)
        B = load_set(runs_new[k], new_keys, far_new) if k in runs_new else {}
        arms_ = {}
        for arm, _ in arms():
            e = {}
            for tag, C in (("before", A), ("after", B)):
                if arm in C:
                    ys = [v for vs in C[arm].values() for v in vs]
                    e[tag] = {"correct": sum(ys), "n": len(ys), "cells": len(C[arm]), "acc": 100 * sum(ys) / len(ys)}
            if e:
                arms_[arm] = e
        res["models"][k] = {"label": lab, "run_before": run, "run_after": runs_new.get(k), "arms": arms_, "_B": B}
    for A_, B_ in (("gen5", "gen4"), ("gen5", "gen3first")):
        if res["models"].get(A_, {}).get("_B") and res["models"].get(B_, {}).get("_B"):
            CA, CB = res["models"][A_]["_B"], res["models"][B_]["_B"]
            res.setdefault("paired_after", {})[f"{A_}-{B_}"] = {
                arm: {**S.paired([CA[arm]], [CB[arm]], s2), "ci_total_upper": S.paired([CA[arm]], [CB[arm]], s2u)["ci_total"]}
                for arm, _ in arms() if arm in CA and arm in CB}
    for m in res["models"].values():
        m.pop("_B", None)
    (OUT / f"{out_name}.json").write_text(json.dumps(res, indent=1))
    L = [f"# Changed val cells only ({suffix}): before (original cells) vs after (repaired cells), per model", "",
         f"Changed cells: {res['changed_cells']}. Code: `eval.analysis.gen5_compare --changed {suffix}`. k = 4.", "",
         "| relationship | " + " | ".join(f"{l} before | {l} after" for _, l, _ in MODELS) + " | gen5 − gen4 after [95% total] |",
         "|---|" + "---|" * (2 * len(MODELS) + 1)]
    for arm, lab in arms():
        row = []
        for k, _, _ in MODELS:
            e = res["models"].get(k, {}).get("arms", {}).get(arm, {})
            for tag in ("before", "after"):
                x = e.get(tag)
                row.append("–" if not x else f"{x['correct']:.0f}/{x['n']} ({x['acc']:.1f})")
        if all(c == "–" for c in row):
            continue
        x = res.get("paired_after", {}).get("gen5-gen4", {}).get(arm)
        row.append("–" if not x else f"{x['diff']:+.1f} [{x['ci_total_upper'][0]:+.1f}, {x['ci_total_upper'][1]:+.1f}]")
        L.append(f"| {lab} | " + " | ".join(row) + " |")
    (OUT / f"{out_name}.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    import sys
    if "--changed" in sys.argv:
        i = sys.argv.index("--changed")
        suf = sys.argv[i + 1]
        rn = {k: f"{r}-{suf}val" for k, _, r in MODELS}
        rn["gen5"] = f"sft-gen5-v4minB-{suf}"          # gen5 ran the full frozen files (its changed cells are a subset)
        OUT.mkdir(parents=True, exist_ok=True)
        changed(suf, rn, f"changed-{suf}")
    else:
        main()
