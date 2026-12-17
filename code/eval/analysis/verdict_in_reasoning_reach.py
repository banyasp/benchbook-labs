"""Reach of allpairs-scoring-v5.3 (verdict read from the reasoning block; Peter 2026-12-16) over existing runs, without
writing them: per run, every saved raw reply is parsed by the v5.2 eval parse (parse_reply lint=True) and by the v5.3
eval parse (eval.allpairs.parse_eval); the two parses must be identical except where v5.3 recorded
verdict_source = "reasoning_block". Each changed reply is then scored twice through the real scorer
(eval.allpairs.score_full + score_fields, keys / served case / via key built exactly as rescore_run builds them), once on
each parse, with the shared Jev cache (a cache miss is a new Jev call, counted). Writes nothing in the run dirs.

    PYTHONPATH=code .venv/bin/python -m eval.analysis.verdict_in_reasoning_reach <run dir> [...] --out f.json

Known answer (checked before use): on olmoraw-v4B-smoke20-r69g the in-place v5.3 rescore (2026-12-16 8:09 PM ET,
manifest.rescore.20261217T010908.json) recovered 7 verdicts and changed correct on 5 (0 -> 1), with no other sample's
correct, scores or parsed_choice changed; this script must report the same 7 and 5.
Val only: refuses a path containing "eval-test".
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path


def _sig(p):
    # plain == on the parse's dicts (YAML may give int and str keys side by side, so no sorted JSON)
    return (p.steps, p.errors, p.repairs, p.where, sorted(p.models), p.unparsed, p.unknown_kinds)


def _parse_pair(args):
    raw_path, noref = args
    from bench.schema import parse_reply
    from eval.allpairs import parse_eval
    raw = Path(raw_path).read_text()
    old = parse_reply(raw, noref=noref, lint=True)          # the v5.2 eval parse
    new = parse_eval(raw, noref=noref)                       # v5.3
    same = _sig(old) == _sig(new)
    return same, new.verdict_source


def scan(run: Path, pool) -> tuple[dict, list[dict]]:
    S = [json.loads(l) for l in open(run / "samples.jsonl") if l.strip()]
    todo = [(s, run / s["raw_path"]) for s in S if s.get("raw_path") and (run / s["raw_path"]).exists()]
    res = list(pool.map(_parse_pair, [(str(p), s["x2"] is None) for s, p in todo], chunksize=64))
    cfg = json.loads((run / "config.json").read_text())
    out = {"run": str(run), "model": cfg.get("model"), "scaffold": cfg.get("scaffold") or "schema",
           "mode": cfg.get("mode"), "n": len(S), "parsed": len(todo),
           "stored_scoring": dict(Counter((s.get("scoring") or {}).get("version") for s in S)),
           "parse_identical": 0, "verdict_from_reasoning": 0, "anomalies": 0}
    changed = []
    for (s, _), (same, vs) in zip(todo, res):
        if same:
            out["parse_identical"] += 1
        elif vs == "reasoning_block":
            out["verdict_from_reasoning"] += 1
            changed.append(s)
        else:
            out["anomalies"] += 1
    return out, changed


def score_changed(run: Path, recs: list[dict], store, judge) -> list[dict]:
    from bench.schema import parse_reply
    from pipeline.project.project import gold_for
    from eval.allpairs import (cell_key, cell_via_key, none_pair, parse_eval, rebuild_served, score_fields,
                               score_full)
    rows = []
    for r in recs:
        raw = (run / r["raw_path"]).read_text()
        key = gold_for(none_pair(store, r["x1"], "pilot2"), store)[1]
        if r.get("cell_key"):
            key = cell_key(store, r["x1"], key, r["cell_key"])
        served = rebuild_served(store, r["x2"], r.get("served_case"))
        vkey, _ = cell_via_key(store, r["x1"], r["x2"], r["phase"], key, r.get("served_case"))
        f = {}
        for tag, p in (("before", parse_reply(raw, noref=r["x2"] is None, lint=True)),
                       ("after", parse_eval(raw, noref=r["x2"] is None))):
            rr, _ = score_full(p, key, judge, served, vkey)
            f[tag] = score_fields(p, key, rr, None)
        b, a = f["before"], f["after"]
        rows.append({"sample_id": r["sample_id"], "phase": r["phase"], "stored_correct": r.get("correct"),
                     "before_correct": b["correct"], "after_correct": a["correct"],
                     "after_correct_without_loosened": a["correct_without_loosened"], "after_loosened": a["loosened"],
                     "parsed_choice": a["parsed_choice"], "translated_choice": a["translated_choice"],
                     "gold_choice": a["gold_choice"], "off_menu": a["off_menu"], "offmenu_cause": a["offmenu_cause"],
                     "model_relation": a["model_relation"]})
    return rows


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("runs", nargs="+")
    ap.add_argument("--out", required=True)
    ap.add_argument("--procs", type=int, default=4)
    a = ap.parse_args(argv)
    if any("eval-test" in r for r in a.runs):
        sys.exit("val only: refusing a test run")
    from pipeline.store import Store
    from eval.core import default_judge
    store, judge = Store(), default_judge("jev")
    report = {"generated_by": "eval.analysis.verdict_in_reasoning_reach", "runs": []}
    with ProcessPoolExecutor(a.procs) as pool:
        for r in a.runs:
            run = Path(r)
            summ, changed = scan(run, pool)
            summ["changed"] = score_changed(run, changed, store, judge)
            c = Counter((x["before_correct"], x["after_correct"]) for x in summ["changed"])
            summ["direction"] = {f"{k[0]}->{k[1]}": v for k, v in sorted(c.items(), key=str)}
            summ["gain_without_loosened"] = sum(1 for x in summ["changed"]
                                                if x["after_correct_without_loosened"] == 1.0 and x["before_correct"] != 1.0)
            report["runs"].append(summ)
            print(f"{summ['model']:>10} {summ['scaffold']:>7} n={summ['n']:>5} identical={summ['parse_identical']:>5} "
                  f"vfr={summ['verdict_from_reasoning']:>3} anomalies={summ['anomalies']} {summ['direction']} "
                  f"{run.name}", flush=True)
    report["judge_cache"] = dict(getattr(judge, "stats", {}) or {})
    Path(a.out).write_text(json.dumps(report, indent=1, default=str))
    print("judge_cache", report["judge_cache"])


if __name__ == "__main__":
    main()
