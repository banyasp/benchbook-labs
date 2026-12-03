"""M23 (2026-12-03): score the M17 val replies against each cell's FULL answer key (relation, via, maps), not X1's
no-case key. eval.allpairs scores every reply against X1's no-case key (except revised), which has no relation, via,
fact/option/consideration maps or applicability, so those rows were never measured per relationship. The RL pool's
keys have them (training.rl_data); this builds the same keys for the val cells and rescores the saved raw replies --
no generation. Answers: how good is the reasoning structure (not just the choice) for base vs SFT, per relationship,
and what would the RL `outcome` reward (choice AND relation AND via) have paid on val?

Keys: training.rl_data.build_row per cell of results/pairs-v1/eval-val/cells-val.json (gen1 arms + revised), with the
aligner outputs stored by SFT val target generation (results/sft/gen-val/write.jsonl). Cached to
results/pairs-v1/eval-val/cellkeys/keys.jsonl (data; not in git).

Rows (scorers.score_reply with the cell key, scoring v4 thresholds), X1-averaged with a 95% family bootstrap:
  outcome           choice (ungated) AND relation AND via (where the key has one): the RL reward `outcome`
  facts_pairs_f1,   bucket-agnostic mapping F1 (added 2026-12-03 after a Claude-read audit): the (live, case) pairs the
  cons_pairs_f1     reply maps, pooled over matched + corresponding, vs the key's pooled pairs. The scorer's
                    *_mapping rows also require the bucket (matched vs corresponding) to agree, and a right pair in the
                    wrong bucket counts as both missed and extra. Analysis-only; the scorer is unchanged.
  relation, via_match, via_consistent, governs, facts_mapping, options_mapping, considerations_mapping, decisive

    PYTHONPATH=code .venv/bin/python -m eval.analysis.m23_cellkey_rescore [--limit N] [--workers 16]
"""
from __future__ import annotations

import argparse
import json
import random
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from statistics import mean

D = Path("results/pairs-v1/eval-val")
RUNS = {"base": "base-v4B", "sft-ckpt300": "sft-ckpt300-v4B", "sft-final": "sft-final-v4B"}
ARMS = ["self", "revised", "neighbor", "noflip", "transfer", "same_domain_flip", "transfer_flip", "random"]
ROWS = ["outcome", "choice", "relation", "via_match", "via_consistent", "governs", "facts_mapping", "options_mapping",
        "considerations_mapping", "decisive", "facts_pairs_f1", "cons_pairs_f1"]
KEYS = D / "cellkeys" / "keys.jsonl"


def build_keys() -> dict:
    if KEYS.exists():
        return {json.loads(l)["cell"]: json.loads(l) for l in KEYS.read_text().splitlines() if l.strip()}
    from pipeline.store import Store
    from training.rl_data import _jl, build_row
    store = Store()
    cells = json.loads((D / "cells-val.json").read_text())
    cells = cells["cells"] if isinstance(cells, dict) else cells
    al = {r["cell"]: r.get("aligner") for r in _jl(Path("results/sft/gen-val/write.jsonl"))}
    KEYS.parent.mkdir(parents=True, exist_ok=True)
    out = {}
    with open(KEYS, "w") as f:
        for c in cells:
            if c["arm"] not in ARMS:
                continue
            try:
                r = build_row(store, c, al.get(c["cell"]))
                row = {"cell": c["cell"], "arm": c["arm"], "x1": c["x1"], "x2": c["x2"], "key": r["key"],
                       "served": r["served"]}
            except Exception as e:                                  # noqa: BLE001
                row = {"cell": c["cell"], "arm": c["arm"], "x1": c["x1"], "x2": c["x2"], "error": f"{type(e).__name__}: {e}"[:300]}
            out[c["cell"]] = row
            f.write(json.dumps(row) + "\n")
    return out


def score_one(raw_text: str, key: dict, served: str, judge) -> dict:
    from bench.schema import parse_reply
    from scorers.score import score_reply
    from scorers.trl_adapter import to_key, to_served
    k = to_key(key)
    parsed = parse_reply(raw_text, None, noref=False)
    rows = score_reply(parsed, k, to_served(served), judge, threshold=0.5, option_threshold=0.5)
    out = {r: rows.get(r) for r in ROWS if r in rows}
    ch = rows.get("verdict_choice_ungated")
    out["choice"] = 0 if ch is None else int(ch)
    rel, via = rows.get("relation"), rows.get("via_match")
    has_v = (parsed.steps.get("verdict") or {}).get("choice") is not None
    out["outcome"] = float(has_v and bool(ch) and (rel is None or bool(rel)) and (not k.via or bool(via)))
    out.update(pairs_f1(parsed, k, served, judge))
    return out


def pairs_f1(parsed, k, served, judge) -> dict:
    """Bucket-agnostic mapping F1 for facts and considerations (see the module docstring)."""
    from scorers import rows as R
    from scorers.trl_adapter import to_served
    ctx = R.ScoringContext(parsed, k, to_served(served), judge, threshold=0.5, option_threshold=0.5)
    out = {}
    for kind, name in (("fact", "facts_pairs_f1"), ("consideration", "cons_pairs_f1")):
        gold_m = k.fact_mapping if kind == "fact" else k.consideration_mapping
        al = ctx.fact_al if kind == "fact" else ctx.cons_al
        if gold_m is None or not ctx.served or al is None:
            out[name] = None
            continue
        tr = ctx.fact_tr if kind == "fact" else ctx.cons_tr
        agent = R._translate_mapping(ctx, ctx.step("fact_mapping" if kind == "fact" else "consideration_mapping"), tr)
        gold = R._gold_mapping(gold_m)
        a = set(agent.get("matched", [])) | set(agent.get("corresponding", []))
        g = set(gold.get("matched", [])) | set(gold.get("corresponding", []))
        out[name] = (2 * len(a & g) / (len(a) + len(g))) if (a or g) else None
    return out


def boot(per: dict, fam: dict, B=2000, seed=0):
    by = defaultdict(list)
    for x, v in per.items():
        by[fam[x]].append(v)
    fams, rng, vals = list(by), random.Random(seed), []
    for _ in range(B):
        vals.append(mean(v for f in (rng.choice(fams) for _ in fams) for v in by[f]))
    vals.sort()
    return mean(per.values()), vals[int(0.025 * B)], vals[int(0.975 * B) - 1]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, help="first N replies per run (smoke)")
    ap.add_argument("--workers", type=int, default=16)
    ap.add_argument("--judge", default="jev", choices=["jev", "stub"])
    ap.add_argument("--out", default=str(D / "m23-cellkey-report.md"))
    a = ap.parse_args(argv)
    from eval.core import default_judge
    judge = default_judge(a.judge)
    keys = build_keys()
    print(f"keys: {sum('key' in v for v in keys.values())} built, {sum('error' in v for v in keys.values())} failed",
          flush=True)
    res, fam = [], {}
    for run, rd in RUNS.items():
        d = D / rd
        cells = {(c["arm"], c["x1"], c["x2"]): c["cell"] for c in json.loads((d / "config.json").read_text())["cells"]}
        todo = []
        for line in (d / "samples.jsonl").read_text().splitlines():
            s = json.loads(line)
            if s["phase"] not in ARMS:
                continue
            kc = keys.get(cells.get((s["phase"], s["x1"], s.get("x2"))))
            if not kc or "key" not in kc:
                continue
            fam[s["x1"]] = s["x1_family"]
            todo.append((s, kc))
        todo = todo[: a.limit] if a.limit else todo

        def one(t):
            s, kc = t
            try:
                return {"run": run, "arm": s["phase"], "x1": s["x1"], "sample_id": s["sample_id"],
                        **score_one((d / s["raw_path"]).read_text(), kc["key"], kc["served"], judge)}
            except Exception as e:                                  # noqa: BLE001
                return {"run": run, "arm": s["phase"], "x1": s["x1"], "sample_id": s["sample_id"],
                        "error": f"{type(e).__name__}: {e}"[:200]}
        with ThreadPoolExecutor(a.workers) as ex:
            got = list(ex.map(one, todo))
        res += got
        print(f"{run}: {len(got)} replies scored, {sum('error' in g for g in got)} errors", flush=True)
    (D / "cellkeys").mkdir(exist_ok=True)
    with open(D / "cellkeys" / "m23-rows.jsonl", "w") as f:
        for r in res:
            f.write(json.dumps(r) + "\n")
    S, L = {}, ["# M23 tables (generated by `code/eval/analysis/m23_cellkey_rescore.py`)", "",
                "M17 val replies scored against each cell's full answer key. X1-averaged %, 95% family bootstrap. "
                "`outcome` = choice AND relation AND via (the RL reward preset). Mapping rows are scores in [0, 1] x 100.", ""]
    for row in ROWS:
        L += [f"## {row}", "", "| Relationship | " + " | ".join(RUNS) + " |", "|---|" + "---|" * len(RUNS)]
        for arm in ARMS:
            cells_out = []
            for run in RUNS:
                per = defaultdict(list)
                for r in res:
                    if r["run"] == run and r["arm"] == arm and r.get(row) is not None and "error" not in r:
                        per[r["x1"]].append(float(r[row]))
                if not per:
                    cells_out.append("—")
                    continue
                m, lo, hi = boot({x: mean(v) for x, v in per.items()}, fam)
                S[f"{run}|{arm}|{row}"] = {"m": m, "lo": lo, "hi": hi, "n": sum(len(v) for v in per.values())}
                cells_out.append(f"{100 * m:.1f} [{100 * lo:.1f}, {100 * hi:.1f}]")
            if any(c != "—" for c in cells_out):
                L.append(f"| {arm} | " + " | ".join(cells_out) + " |")
        L.append("")
    Path(a.out).write_text("\n".join(L) + "\n")
    Path(a.out).with_suffix(".json").write_text(json.dumps(S, indent=1))
    print("\n".join(L[:40]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
