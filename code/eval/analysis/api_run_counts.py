"""Counts only, never results (Claude subagent 2026-12-17, M83): for eval.allpairs API runs, per run dir:
scheduled items, answered samples (unique ids, duplicates), no-case samples, samples with a score_error (judge or
scoring failure), block_events (every RefusalError row, including items blocked once and answered when the
run was resumed), provider-blocked items (RefusalError in errors.jsonl and never answered; split no-case / case cell),
other unanswered errors, and items still missing. Safe on test runs (no correctness field is read).

    PYTHONPATH=code .venv/bin/python -m eval.analysis.api_run_counts <run dir> ... [--json out.json]
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from eval import allpairs as ap


def counts(run: Path) -> dict:
    cfg = json.loads((run / "config.json").read_text())
    items = ap.pairs_schedule(cfg["cells"], cfg["k"], cfg.get("control_only", False), cfg.get("no_control", False))
    sched = {ap.sid_of(it, cfg["model"]): it["phase"] for it in items}
    ids, n, nc, se = set(), 0, 0, 0
    if (run / "samples.jsonl").exists():
        for line in open(run / "samples.jsonl"):
            if not line.strip():
                continue
            r = json.loads(line)
            n += 1
            ids.add(r["sample_id"])
            nc += r.get("phase") == "control"
            se += bool(r.get("score_error"))
    blocked, other, rows, block_events = {}, set(), 0, 0
    if (run / "errors.jsonl").exists():
        for line in open(run / "errors.jsonl"):
            e = json.loads(line)
            rows += 1
            block_events += e["error"].startswith("RefusalError")
            if e["sample_id"] in ids:
                continue
            if e["error"].startswith("RefusalError"):
                blocked[e["sample_id"]] = sched.get(e["sample_id"], "?")
            else:
                other.add(e["sample_id"])
    other -= set(blocked)
    return {"run": str(run), "model": cfg["model"], "scaffold": cfg["scaffold"], "max_tokens": cfg["max_tokens"],
            "scheduled": len(sched), "answered": len(ids), "duplicate_rows": n - len(ids), "answered_nocase": nc,
            "score_error": se, "blocked": len(blocked), "block_events": block_events,
            "blocked_nocase": sum(1 for p in blocked.values() if p == "control"),
            "blocked_case": sum(1 for p in blocked.values() if p != "control"),
            "other_error_unanswered": len(other), "error_rows": rows,
            "missing": len(set(sched) - ids - set(blocked) - other)}


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("runs", nargs="+")
    a.add_argument("--json")
    args = a.parse_args()
    out = [counts(Path(r)) for r in args.runs if Path(r, "config.json").exists()]
    for o in out:
        print(json.dumps(o))
    if args.json:
        Path(args.json).write_text(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
