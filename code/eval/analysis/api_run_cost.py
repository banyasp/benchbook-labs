"""Per-run Bedrock usage and cost of eval.allpairs API runs, by matching provenance records to a run's prompts.

Written 2026-12-17 (Claude subagent, M83). eval.allpairs' API path does not store usage per sample, and several runs of
one model run at once, so provenance cannot be split by time. This rebuilds the exact messages each scheduled item
sends (as eval.allpairs.api_generate does: the episode's messages plus the start line), hashes them with
llm.prompt_hash (the `prompt_sha256` written to results/provenance.jsonl), and sums the usage of the matching
provenance records (stage allpairs-policy, the run's model, ts >= --since).

Known-answer check (printed): matched calls per run vs. the run's samples + error rows (each attempt makes one call).

    PYTHONPATH=code .venv/bin/python -m eval.analysis.api_run_cost --since 2026-12-17T16:34 <run dir> ...
"""
from __future__ import annotations

import argparse
import collections
import json
import sys
from pathlib import Path

from eval import allpairs as ap

ROOT = Path(__file__).resolve().parents[3]
# USD per 1M tokens (M83): Nova 2 Lite from the AWS Pricing API (us-east-1 on-demand); Haiku 5.5 Anthropic list
# price (Bedrock may differ); Luna config/prices.yaml (OpenRouter list price; Bedrock unconfirmed). Cache writes at
# the input price (Haiku: 1.25x input), cache reads as listed.
PRICES = {"bedrock/us.openai.gpt-6-luna": dict(i=0.10, o=0.50, cr=0.01, cw=0.10),
          "bedrock/us.amazon.nova-2-lite-v1:0": dict(i=0.33, o=2.75, cr=0.0825, cw=0.33),
          "bedrock/us.anthropic.claude-haiku-5-5": dict(i=0.10, o=0.50, cr=0.01, cw=0.125)}


def run_hashes(run: Path, store) -> tuple[dict, str, int, int]:
    sys.path.insert(0, str(ROOT / "code" / "datagen"))
    import llm
    cfg = json.loads((run / "config.json").read_text())
    model = cfg["model"]
    items = ap.pairs_schedule(cfg["cells"], cfg["k"], cfg.get("control_only", False), cfg.get("no_control", False))
    ctx = ap.Ctx(store, run, model, cfg["equities"], None, cfg["seed"], cfg["max_tokens"], 1)
    sc = ap.SCAFFOLDS[cfg["scaffold"]]
    start = ap.API_START if cfg["scaffold"] == "schema" else ap.API_START_PROSE
    hashes: dict = {}
    for it in items:
        if it["idx"] != 0:          # k samples of an item send identical messages
            continue
        base, key, meta = ctx.pair_and_key(it["x1"])
        pair = base if it["x2"] is None else ap.case_pair(base, it["x2"])
        st = ctx.Settings(mode=cfg["mode"], analogical_prompt=sc["analogical"], max_tokens=cfg["max_tokens"], seed=0,
                          model=ap.MODELS[model], format_spec=sc["format_spec"],
                          modes_version=cfg.get("modes_version") or sc["modes_version"])
        ep = ctx.build(pair, store, st, ar_prompt=sc["analogical"],
                       **({"case": ap.served_case(it["served_case"])} if it.get("served_case") else {}),
                       **({} if ctx.equities_on else {"equities": False}))
        msgs = [dict(m) for m in ep.messages]
        msgs[-1]["content"] = msgs[-1]["content"].rstrip() + start
        hashes[llm.prompt_hash(msgs)] = it["phase"]
    n_s = sum(1 for _ in open(run / "samples.jsonl")) if (run / "samples.jsonl").exists() else 0
    n_e = sum(1 for _ in open(run / "errors.jsonl")) if (run / "errors.jsonl").exists() else 0
    return hashes, ap.MODELS[model], n_s, n_e


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("runs", nargs="+")
    a.add_argument("--since", required=True, help="UTC ts prefix, e.g. 2026-12-17T16:34")
    a.add_argument("--json", help="write the per-run table here")
    args = a.parse_args()
    from pipeline.store import Store
    store = Store()
    want = {}
    meta = {}
    for r in args.runs:
        h, m, n_s, n_e = run_hashes(Path(r), store)
        meta[r] = dict(model=m, samples=n_s, error_rows=n_e, prompts=len(h))
        for x in h:
            if (m, x) in want:
                print(f"!! prompt hash shared by {want[(m, x)][0]} and {r}", file=sys.stderr)
            want[(m, x)] = (r, h[x])
    agg = collections.defaultdict(collections.Counter)
    with open(ROOT / "results" / "provenance.jsonl") as f:
        for line in f:
            if "allpairs-policy" not in line or '"bedrock/' not in line:
                continue
            rec = json.loads(line)
            if rec.get("ts", "") < args.since:
                continue
            hit = want.get((rec.get("model"), rec.get("prompt_sha256")))
            if hit is None:
                continue
            r, phase = hit
            u = rec.get("usage") or {}
            p = PRICES[rec["model"]]
            i, o = int(u.get("inputTokens") or 0), int(u.get("outputTokens") or 0)
            cr, cw = int(u.get("cacheReadInputTokens") or 0), int(u.get("cacheWriteInputTokens") or 0)
            c = agg[r]
            c["calls"] += 1
            c["refusals"] += bool(rec.get("refusal"))
            c["in"] += i; c["out"] += o; c["cr"] += cr; c["cw"] += cw
            c["usd_e6"] += i * p["i"] + o * p["o"] + cr * p["cr"] + cw * p["cw"]
            ph = agg[(r, phase)]
            ph["calls"] += 1
            ph["usd_e6"] += i * p["i"] + o * p["o"] + cr * p["cr"] + cw * p["cw"]
    out = {}
    for r in args.runs:
        c = agg[r]; n = c["calls"] or 1
        out[r] = {**meta[r], "calls_matched": c["calls"], "refusals": c["refusals"],
                  "in_per_call": round((c["in"] + c["cr"] + c["cw"]) / n), "out_per_call": round(c["out"] / n),
                  "usd": round(c["usd_e6"] / 1e6, 3), "usd_per_call": round(c["usd_e6"] / 1e6 / n, 5),
                  "by_phase": {k[1]: {"calls": v["calls"], "usd_per_call": round(v["usd_e6"] / 1e6 / v["calls"], 5)}
                               for k, v in agg.items() if isinstance(k, tuple) and k[0] == r}}
        print(json.dumps({"run": r, **out[r]}))
    if args.json:
        Path(args.json).write_text(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
