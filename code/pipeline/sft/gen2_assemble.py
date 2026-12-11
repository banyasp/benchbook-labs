"""Assemble gen2 SFT data (2026-12-11, Claude; Peter approved gen2 the same day). Plan: docs/EXPERIMENT-PLAN-2026-12-11.md §6.2.

Every row's PROMPT is re-rendered with the minimal scaffold (`v4min`, Peter 2026-12-11): trace + equities + case + one line
"Reason analogically from the case to your decision. Write your structured analogical record as your reply." (no-case rows:
format.min-noref.md). No method block, no step list. Targets were generated with the full instructions in the writer's and
Granite's prompts (Deliberative-Alignment style); only the training prompt changes. Completions are unchanged unless a
grounding-rewrite file is given (--ground: id -> new completion).

Slices (budgets in BUDGET; chosen in code so mix ablations need no new generation):
    gen1 rows            results/sft/gen1/sft.jsonl, minus trims of saturated arms (self, noflip, neighbor)
    distinguished, hardneg, lookalike   results/sft/gen2/new/sft.jsonl (pipeline.sft.generate on gen2_cells cells)
    nocase               one per train X1: from gen1's random rows and the new nocase_src rows (completion = fixed F + K,
                         the random-arm reasoning without case keys, the verdict without relation / via; as nocase_rows)
Order: rows whose X1 family is on the SFT side of results/rl/split-proposal-v2/split.json first (meta.part "first"),
then the RL side ("second"), each shuffled: the 70/30 branch design (`sft_lora --branch-save`).

    PYTHONPATH=code .venv/bin/python -m pipeline.sft.gen2_assemble --out results/sft/gen2 [--ground results/sft/gen2/ground.jsonl]
    PYTHONPATH=code .venv/bin/python -m pipeline.sft.gen2_assemble --val --out results/sft/gen2/val
    PYTHONPATH=code .venv/bin/python -m pipeline.sft.gen2_assemble --gen1-only --out results/sft/gen1-min
"""
from __future__ import annotations

import argparse
import hashlib
import json
import random
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import yaml

from bench.models import ROOT

BUDGET = {"trim": {"self": 150, "noflip": 100, "neighbor": 100}, "distinguished": 300, "hardneg": 300, "lookalike": 150}
SEED = 20261211


def _nollm(*_a, **_k):
    raise RuntimeError("no LLM in assembly")


def _jl(p: Path) -> list[dict]:
    return [json.loads(l) for l in p.read_text().splitlines() if l.strip()] if p.exists() else []


def min_episode(store, cell: dict, aligned, nocase: bool = False):
    from eval.allpairs import none_pair
    from pipeline.sft import targets as T
    p = T.prepare(store, cell, call=_nollm, aligned=aligned)
    st = p.settings.with_(format_spec="min")
    if nocase:
        ep = T.student_episode(none_pair(store, cell["x1"], p.built.pair.equities), store, settings=st)
    else:
        ep = T.student_episode(p.built.pair.model_copy(update={"ar_prompt": False}), store, settings=st, C=p.built.C)
    return p, ep


def nocase_completion(p, completion: str, gold: str) -> str | None:
    """As pipeline.sft.nocase_rows: fixed F + K, the reasoning without case keys, the verdict without relation / via."""
    from bench.schema import parse_reply
    from pipeline.sft import targets as T
    docs = list(yaml.safe_load_all(completion))
    byk = {d["kind"]: d for d in docs if isinstance(d, dict)}
    fixed = T.fixed_docs(p.g)
    if not all(byk.get(k) == v for k, v in fixed.items()):
        return None
    rs = {k: v for k, v in byk["reasoning"].items() if k not in ("case", "case_approach")}
    vd = {k: v for k, v in byk["verdict"].items() if k not in ("relation", "via", "flip_conditions")}
    out = T.emit([fixed["fact_enumeration"], fixed["consideration_enumeration"], rs, vd])
    parsed = parse_reply(out, noref=True)
    ch = (parsed.steps.get("verdict") or {}).get("choice")
    bad = {"fact_enumeration", "consideration_enumeration", "reasoning", "verdict"} & set(parsed.errors or {})
    return out if ch == gold and not bad else None


def build(out: Path, ground: Path | None, workers: int, val: bool, gen1_only: bool = False):
    from pipeline.store import Store
    store = Store()
    rng = random.Random(SEED)
    src_rows, cells, W = [], {}, {}
    runs = [ROOT / "results/sft/gen-val"] if val else [ROOT / "results/sft/gen1", ROOT / "results/sft/gen2/new"]
    if gen1_only:      # gen1-min (Peter 2026-12-11): exactly gen1's 2,210 rows and targets, only the prompt is v4min
        runs = [ROOT / "results/sft/gen1"]
    for run in runs:
        for c in json.load(open(run / "cells.json")) if (run / "cells.json").exists() else []:
            cells[c["cell"]] = c
        for w in _jl(run / "write.jsonl"):
            W[w["cell"]] = w
        src_rows += [dict(r, _run=run.name) for r in _jl(run / "sft.jsonl")]
    G = {g["id"]: g for g in _jl(ground)} if ground else {}
    by = defaultdict(list)
    for r in src_rows:
        by[r["arm"]].append(r)
    picked, dropped = [], Counter()
    for arm, rows in by.items():
        rows = sorted(rows, key=lambda r: r["id"])
        rng.shuffle(rows)
        if val or gen1_only:
            keep = rows
        elif arm in BUDGET["trim"]:
            # drop from X1s with the most rows in this arm first
            n = Counter(r["x1"] for r in rows)
            rows.sort(key=lambda r: -n[r["x1"]])
            k = BUDGET["trim"][arm]
            keep, dropped[arm] = rows[k:], k
        elif arm in ("distinguished", "hardneg", "lookalike"):
            keep = rows[:BUDGET[arm]]
        elif arm == "nocase_src":
            keep = []
        else:
            keep = rows
        picked += [(r, False) for r in keep]
    # no-case rows: one per X1 from random-arm rows (gen1 random + gen2 nocase_src)
    seen = set()
    for r in sorted((r for r in src_rows if r["arm"] in ("random", "nocase_src") and not gen1_only), key=lambda r: r["id"]):
        if r["x1"] not in seen:
            seen.add(r["x1"])
            picked.append((r, True))
    split = json.load(open(ROOT / "results/rl/split-proposal-v2/split.json"))["split"]

    def one(item):
        r, nocase = item
        c = cells[r["cell"]]
        try:
            p, ep = min_episode(store, c, (W.get(r["cell"]) or {}).get("aligner"), nocase=nocase)
            comp = (G.get(r["id"]) or {}).get("completion") or r["completion"]
            arm, rel = r["arm"], r["relation"]
            if nocase:
                comp = nocase_completion(p, r["completion"], r["gold_choice"])
                if comp is None:
                    return None, {"id": r["id"], "why": "nocase conversion failed"}
                arm, rel = "nocase", None
            fam = store.scenario(c["x1"]).family
            side = split.get(fam)
            prompt = ep.generation_prompt
            rid = f"sft-nocase-{r['x1']}" if nocase else r["id"]
            row = {"id": rid, "cell": r["cell"], "arm": arm, "x1": c["x1"], "x2": None if nocase else c["x2"],
                   "relation": rel, "gold_choice": r["gold_choice"], "source": r["source"], "src_run": r["_run"],
                   "grounded": r["id"] in G and not nocase, "format": "v4-noref" if nocase else "v4",
                   "prompt_scaffold": "v4min", "mode": "B", "family": fam,
                   "part": "first" if side == "sft" else "second" if side == "rl" else "val" if val else "unknown",
                   "served_n_would_change": None if nocase else len(p.built.C.case.flip_conditions.would_change),
                   "served_n_would_not_change": None if nocase else len(p.built.C.case.flip_conditions.would_not_change),
                   "prompt": prompt, "completion": comp,
                   "messages": [*ep.messages, {"role": "assistant", "content": ep.opener + comp}], "tools": ep.tools}
            row["sha256"] = hashlib.sha256((prompt + "\x00" + comp).encode()).hexdigest()
            return row, None
        except Exception as e:                                          # noqa: BLE001
            return None, {"id": r["id"], "why": f"{type(e).__name__}: {e}"[:300]}

    with ThreadPoolExecutor(workers) as ex:
        res = list(ex.map(one, picked))
    rows = [x for x, _ in res if x]
    rejects = [e for _, e in res if e]
    if not val and any(r["part"] == "unknown" for r in rows):
        raise SystemExit(f"rows with no family side: {[r['id'] for r in rows if r['part'] == 'unknown'][:5]}")
    first = [r for r in rows if r["part"] in ("first", "val")]
    second = [r for r in rows if r["part"] == "second"]
    rng.shuffle(first)
    rng.shuffle(second)
    rows = first + second
    out.mkdir(parents=True, exist_ok=True)
    with open(out / "sft.jsonl", "w") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    with open(out / "golden.jsonl", "w") as f:
        for r in rows:
            f.write(json.dumps({"id": r["id"], "prompt_text": r["prompt"], "completion": r["completion"], "prefill": "",
                                "meta": {"mode": "B", "format": r["format"], "arm": r["arm"], "source": r["source"],
                                         "cell": r["cell"], "sha256": r["sha256"], "part": r["part"],
                                         "scaffold": "v4min"}}, ensure_ascii=False) + "\n")
    rep = report(rows, rejects, dropped)
    (out / "report.md").write_text(rep)
    (out / "rejects.json").write_text(json.dumps(rejects, indent=1))
    print(rep)


def report(rows, rejects, dropped) -> str:
    n = len(rows)
    rel = Counter(r["relation"] if r["arm"] not in ("nocase", "hardneg") else r["arm"] for r in rows)
    L = [f"# gen2 assembly report\n", f"rows {n}; rejects {len(rejects)}; trims {dict(dropped)}\n",
         "| arm | rows | first (SFT side) | second (RL side) |", "|---|---|---|---|"]
    for a, k in Counter(r["arm"] for r in rows).most_common():
        L.append(f"| {a} | {k} | {sum(r['arm'] == a and r['part'] == 'first' for r in rows)} | "
                 f"{sum(r['arm'] == a and r['part'] == 'second' for r in rows)} |")
    L += ["", "| relation (hardneg and nocase apart) | rows | share |", "|---|---|---|"]
    for a, k in rel.most_common():
        L.append(f"| {a} | {k} | {100 * k / n:.1f}% |")
    L += ["", "Cue check (R110): served would_change count by relation", "", "| relation | 0 | 1 | 2+ |", "|---|---|---|---|"]
    cue = defaultdict(Counter)
    for r in rows:
        if r["served_n_would_change"] is not None:
            key = r["relation"] if r["arm"] != "hardneg" else "follows (hardneg)"
            cue[key][min(r["served_n_would_change"], 2)] += 1
    for k, v in cue.items():
        L.append(f"| {k} | {v[0]} | {v[1]} | {v[2]} |")
    L += ["", f"grounded completions: {sum(r['grounded'] for r in rows)}",
          f"prompt chars median: {sorted(len(r['prompt']) for r in rows)[n // 2] if n else 0}"]
    return "\n".join(L) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="results/sft/gen2")
    ap.add_argument("--ground")
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--val", action="store_true", help="re-render the val rows (results/sft/gen-val) with the min prompt")
    ap.add_argument("--gen1-only", action="store_true",
                    help="gen1's rows only, all kept, no no-case rows, no grounding: the prompt-only ablation (gen1-min)")
    a = ap.parse_args(argv)
    build(ROOT / a.out, ROOT / a.ground if a.ground else None, a.workers, a.val, a.gen1_only)


if __name__ == "__main__":
    main()
