"""Automatic format-smoke gate (Claude subagent, 2026-12-17; main: "a broken adapter must still stop test early").

Reads eval.analysis.format_smoke's JSON for one run and exits 0 (pass) or 1 (fail), so an orchestrator job that runs it
last is `done` only when the adapter's replies are readable; jobs that depend on it stay blocked otherwise.

Pass iff: n_replies >= --min-n; verdict_parsed share >= --min-verdict (default 0.95); refusals <= --max-refusal (1);
finish_reason "length" share <= --max-length-share (0.05); errors.jsonl lines <= --max-errors (5).
Known answers (2026-12-17, format_smoke outputs): gen5 + v4 on val gen2dist (488 replies: verdict 488, length 1)
passes; base Olmo v4 smoke (verdict 35/40) and base Llama v4 smoke (37/40) fail.

    PYTHONPATH=code .venv/bin/python -m eval.analysis.smoke_gate <format-smoke.json> [--min-n 90]
"""
from __future__ import annotations

import argparse
import json
import sys


def verdict(rep: dict, min_n: int, min_verdict: float, max_refusal: int, max_length_share: float, max_errors: int) -> dict:
    n = rep["n_replies"]
    vp = rep["verdict_parsed"][0]
    ref = rep["refusal"][0]
    ln = (rep.get("finish_reason") or {}).get("length", 0)
    checks = {"n": n >= min_n, "verdict_parsed": n > 0 and vp / n >= min_verdict, "refusal": ref <= max_refusal,
              "length": n > 0 and ln / n <= max_length_share, "errors": rep.get("errors_jsonl", 0) <= max_errors}
    return {"pass": all(checks.values()), "checks": checks, "n": n, "verdict_parsed": vp, "refusal": ref, "length": ln,
            "errors_jsonl": rep.get("errors_jsonl", 0),
            "thresholds": dict(min_n=min_n, min_verdict=min_verdict, max_refusal=max_refusal,
                               max_length_share=max_length_share, max_errors=max_errors)}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("report")
    ap.add_argument("--min-n", type=int, default=90)
    ap.add_argument("--min-verdict", type=float, default=0.95)
    ap.add_argument("--max-refusal", type=int, default=1)
    ap.add_argument("--max-length-share", type=float, default=0.05)
    ap.add_argument("--max-errors", type=int, default=5)
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    res = verdict(json.load(open(a.report)), a.min_n, a.min_verdict, a.max_refusal, a.max_length_share, a.max_errors)
    txt = json.dumps(res, indent=1)
    if a.out:
        open(a.out, "w").write(txt)
    print(txt)
    return 0 if res["pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
