"""R138 reproduction (AAR subagent, 2026-12-15 4:02 PM ET; M67): why `via_consistent` is 0 on every eval `flips` reply.

Scores the `flips` replies of one run and arm with `scorers.rows.via_consistent` three ways, through the real code:
  1. served=[]: what `eval.allpairs.score_full` does (it passes served=None)
  2. the stored X2 served as `Case.serve('REF1')`: what the agent saw
  3. the RL column round trip: `trl_adapter.served_column` -> `to_served`, as `training.rl_data` writes it
Keys are the real X1 keys (`gold_for(none_pair(...))`). No LLM call: via_consistent does not use the judge on the
agent-options-map path; a reply that would need the judge raises and is counted as `error`.

    PYTHONPATH=code python -m eval.analysis.r138_via_repro [--run sft-gen3-v4minB] [--arm same_domain_flip]
"""
from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", default="sft-gen3-v4minB")
    ap.add_argument("--arm", default="same_domain_flip")
    a = ap.parse_args()
    from eval.allpairs import none_pair, parse_eval
    from pipeline.project.project import gold_for
    from pipeline.store import Store
    from scorers import rows as R
    from scorers.trl_adapter import served_column, to_served

    run = Path("results/pairs-v1/eval-val") / a.run
    store, keys, tally, example = Store(), {}, {k: Counter() for k in ("eval_none", "served", "rl_column")}, None
    for line in open(run / "samples.jsonl"):
        r = json.loads(line)
        if r["model_relation"] != "flips" or not r["x2"] or f"|{a.arm}|" not in r["sample_id"]:
            continue
        parsed = parse_eval((run / r["raw_path"]).read_text(), noref=False)
        if r["x1"] not in keys:
            keys[r["x1"]] = gold_for(none_pair(store, r["x1"], "pilot2"), store)[1]
        sc = store.scenario(r["x2"]).case.serve("REF1")
        for name, served in (("eval_none", []), ("served", [sc]), ("rl_column", to_served(served_column(sc)))):
            ctx = R.ScoringContext(parsed, keys[r["x1"]], served, None)
            try:
                v = R.via_consistent(ctx)
            except Exception as e:                                   # noqa: BLE001
                v = f"error {type(e).__name__}"
            tally[name][str(v)] += 1
            if example is None and name == "served":
                example = {"sample_id": r["sample_id"], "stored_via_consistent": r["scores"].get("via_consistent"),
                           "served_would_change": ctx.served_would_change, "note": ctx.notes.get("via_consistent")}
    print(json.dumps({"run": a.run, "arm": a.arm, "example": example,
                      "via_consistent_counts": {k: dict(v) for k, v in tally.items()}}, indent=1, default=str))


if __name__ == "__main__":
    main()
