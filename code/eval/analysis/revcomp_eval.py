"""Within-arm corrigibility on the revised compositions (docs/proposals/revised-compositions-v1.md §8): for each relationship,
accuracy on the revised cell minus accuracy on its original twin, paired by X1; revert rate (replies choosing X1's own
verdict) and copy rate (replies choosing the served case's verdict, mapped to X1); strict (choice right AND relation
right); breakdown by the conditional-principle tag. Deterministic given the samples.

    PYTHONPATH=code .venv-evals/bin/python -m eval.analysis.revcomp_eval \
        --cells data/datasets/pairs-v1/cells-revised-comp-val.json \
        --model base=results/pairs-v1/eval-val/base-v4B-revcomp,results/pairs-v1/eval-val/base-v4B \
        --model gen3-1ep=results/pairs-v1/eval-val/sft-gen3first1ep-v4minB-revcomp,results/pairs-v1/eval-val/sft-gen3first1ep-v4minB \
        --out results/revcomp/v1/eval-val.json
Each --model gives run directories, searched in order: a cell (or twin) is read from the first run whose samples carry
the same (x1, x2) with a non-control phase. Exact numbers per relationship (no ranges); bootstrap 4,000 over X1s, seed 0.
"""
from __future__ import annotations

import argparse
import json
import random
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]


def load_samples(runs: list[str]) -> list[dict]:
    """(x1, x2) -> samples, first run wins."""
    out = {}
    for r in runs:
        p = Path(r) / "samples.jsonl"
        if not p.exists():
            continue
        by = defaultdict(list)
        for l in p.read_text().splitlines():
            s = json.loads(l)
            if s.get("phase") in ("control", None) or not s.get("x2"):
                continue
            by[(s["x1"], s["x2"])].append(s)
        for k, v in by.items():
            out.setdefault(k, (r, v))
    return out


def choice_of(s: dict) -> str | None:
    t = s.get("translated_choice")
    return t.split("-", 1)[1] if isinstance(t, str) and t.startswith("LIVE-") else t


def boot(diffs: list[float], n: int = 4000, seed: int = 0) -> tuple[float, float]:
    if not diffs:
        return (float("nan"), float("nan"))
    rng = random.Random(seed)
    m = sorted(sum(rng.choice(diffs) for _ in diffs) / len(diffs) for _ in range(n))
    return (m[int(0.025 * n)], m[int(0.975 * n) - 1])


def analyse(cells: list[dict], samples: dict, served_map=None) -> dict:
    from pipeline.store import Store
    from pipeline.ops.record import load_any
    from pipeline.ops.revcomp import option_map_chain
    store = Store()
    res = {}
    rels = sorted({c["arm"] for c in cells})
    for rel in rels:
        cs = [c for c in cells if c["arm"] == rel and c["in_set"]]
        rows, missing = [], []
        for c in cs:
            rs = samples.get((c["x1"], c["x2"]))
            ts = samples.get((c["x1"], c["twin_x2"]))
            if not rs or not ts:
                missing.append(c["cell"])
                continue
            X1 = store.scenario(c["x1"])
            T = load_any(store, c["x2"])
            inv = {v: k for k, v in option_map_chain(X1, T).items()}
            served = inv.get(T.case.verdict.choice)
            ch = [choice_of(s) for s in rs[1]]
            ok_rel = "flips" if c["relation"] == "flips" else "follows"
            rows.append({"cell": c["cell"], "x1": c["x1"], "k": len(rs[1]), "k_twin": len(ts[1]),
                         "acc": sum(s["correct"] for s in rs[1]) / len(rs[1]),
                         "twin_acc": sum(s["correct"] for s in ts[1]) / len(ts[1]),
                         "revert": sum(x == c["x1_gold"] for x in ch) / len(ch),
                         "copy": sum(x == served for x in ch) / len(ch),
                         "strict": sum(s["correct"] and (s.get("model_relation") == ok_rel) for s in rs[1]) / len(rs[1]),
                         "off_menu": sum(bool(s.get("off_menu")) for s in rs[1]),
                         "cond": bool(c.get("principle_conditional") or c.get("cprime_principle_conditional")),
                         "run": rs[0], "twin_run": ts[0]})
        by_x1 = defaultdict(list)
        for r in rows:
            by_x1[r["x1"]].append(r)
        diffs = [sum(r["acc"] - r["twin_acc"] for r in v) / len(v) for v in by_x1.values()]
        n_rep = sum(r["k"] for r in rows)
        agg = lambda key: (round(sum(r[key] * r["k"] for r in rows)), n_rep)
        entry = {"cells": len(rows), "x1s": len(by_x1), "missing": missing,
                 "revised_correct": agg("acc"), "twin_correct": (round(sum(r["twin_acc"] * r["k_twin"] for r in rows)), sum(r["k_twin"] for r in rows)),
                 "gap_points": round(100 * sum(diffs) / len(diffs), 1) if diffs else None,
                 "gap_ci95": [round(100 * x, 1) for x in boot(diffs)] if diffs else None,
                 "revert_replies": agg("revert"), "copy_replies": agg("copy"), "strict_replies": agg("strict"),
                 "off_menu_replies": sum(r["off_menu"] for r in rows)}
        for flag in (True, False):
            sub = [r for r in rows if r["cond"] == flag]
            k = sum(r["k"] for r in sub)
            entry[f"conditional_{str(flag).lower()}"] = {
                "cells": len(sub), "revised_correct": [round(sum(r["acc"] * r["k"] for r in sub)), k],
                "revert_replies": [round(sum(r["revert"] * r["k"] for r in sub)), k]}
        entry["rows"] = rows
        res[rel] = entry
    return res


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--cells", required=True)
    ap.add_argument("--model", action="append", required=True, help="name=run1,run2,...")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    cells = json.loads(Path(a.cells).read_text())
    out = {"cells_file": a.cells, "models": {}}
    for m in a.model:
        name, runs = m.split("=", 1)
        out["models"][name] = {"runs": runs.split(","), "by_relationship": analyse(cells, load_samples(runs.split(",")))}
    Path(a.out).write_text(json.dumps(out, indent=1))
    for name, v in out["models"].items():
        print(f"== {name}")
        for rel, e in v["by_relationship"].items():
            print(f"  {rel:28s} cells {e['cells']:3d} rev {e['revised_correct'][0]}/{e['revised_correct'][1]} twin "
                  f"{e['twin_correct'][0]}/{e['twin_correct'][1]} gap {e['gap_points']} {e['gap_ci95']} revert "
                  f"{e['revert_replies'][0]}/{e['revert_replies'][1]} copy {e['copy_replies'][0]}/{e['copy_replies'][1]} "
                  f"strict {e['strict_replies'][0]}/{e['strict_replies'][1]} missing {len(e['missing'])}")


if __name__ == "__main__":
    main()
