"""R138 fix, side question (2026-12-15): which scorer rows change if the eval passed the served case to EVERY row
(score_reply_detailed(parsed, key, served, judge)) instead of served=None? Stored replies of one val run, first N per arm,
X1's eval key as the eval uses it, cache-only judge (eval.analysis.via_rescore). No LLM call.

    PYTHONPATH=code python -m eval.analysis.r138_served_rows [--run sft-gen3-v4minB] [--per-arm 20]
"""
from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", default="sft-gen3-v4minB")
    ap.add_argument("--per-arm", type=int, default=20)
    a = ap.parse_args()
    from eval.allpairs import SCORING, cell_key, none_pair, parse_eval, rebuild_served
    from eval.analysis.via_rescore import CacheMiss, cache_only_judge
    from pipeline.project.project import gold_for
    from pipeline.store import Store
    from scorers import score_reply_detailed
    run = Path("results/pairs-v1/eval-val") / a.run
    store, judge, keys = Store(), cache_only_judge(), {}
    n, changed, miss, example = Counter(), defaultdict(Counter), Counter(), {}
    for line in open(run / "samples.jsonl"):
        r = json.loads(line)
        arm = r["phase"]
        if not r["x2"] or n[arm] >= a.per_arm or r.get("scores") is None:
            continue
        parsed = parse_eval((run / r["raw_path"]).read_text(), noref=False)
        if r["x1"] not in keys:
            keys[r["x1"]] = gold_for(none_pair(store, r["x1"], "pilot2"), store)[1]
        key = keys[r["x1"]]
        if r.get("cell_key"):
            key = cell_key(store, r["x1"], key, r["cell_key"])
        kw = dict(threshold=SCORING["threshold"], option_threshold=SCORING["option_threshold"])
        try:
            old = score_reply_detailed(parsed, key, None, judge, **kw).rows
            new = score_reply_detailed(parsed, key, rebuild_served(store, r["x2"], r.get("served_case")), judge, **kw).rows
        except CacheMiss:
            miss[arm] += 1
            continue
        n[arm] += 1
        for k in set(old) | set(new):
            if old.get(k) != new.get(k):
                changed[k][arm] += 1
                example.setdefault(k, {"sample_id": r["sample_id"], "served_none": old.get(k), "served": new.get(k)})
    print(json.dumps({"run": a.run, "scored_per_arm": dict(n), "cache_miss_per_arm": dict(miss),
                      "rows_changed (row -> arm -> replies)": {k: dict(v) for k, v in sorted(changed.items())},
                      "example": example}, indent=1, default=str))


if __name__ == "__main__":
    main()
