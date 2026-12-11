"""gen2: turn a grounding run (pipeline.sft.ground) into the id -> completion map gen2_assemble reads (--ground).

Re-gate (Claude, 2026-12-11, no new LLM calls). The run's own gate rejected a rewrite when a decisive / via / touched id
disappeared from ANY ONE rewritten passage. That is stricter than intended: a grounding edit often removes a false
"REF1-C1 recurs as LIVE-C1" claim from one note while the id stays cited in the weighing. Here a key id counts as lost
only if it is cited somewhere in the original rewritten prose and nowhere in the new rewritten prose. Every other
reason the run recorded (check_reply, structure, unknown ids, unverified quotes, Jev supports gate) still rejects.
Flip rows that the grounder flagged (fired condition judged not / partly established) keep the original: flagged, not
dropped (R105; Peter's review).

    PYTHONPATH=code .venv/bin/python -m pipeline.sft.ground_map --run results/sft/gen2/ground-full \
        --out results/sft/gen2/ground-map.jsonl
"""
from __future__ import annotations

import argparse
import json
import re
from collections import Counter
from pathlib import Path

ID_RE = re.compile(r"\b(?:LIVE|REF\d)-[A-Za-z]+\d+\b")


def regate(r: dict) -> tuple[bool, list[str]]:
    reasons = []
    for x in r.get("reasons") or []:
        if x.startswith("dropped key ids") or x.startswith("flip condition judged"):
            continue
        reasons.append(x)
    if r.get("flip_gold_flag"):
        reasons.append(f"flip_gold_flag {r['flip_gold_flag']} (original kept)")
    if r.get("new_text") is None or not r.get("passages"):
        return False, reasons or ["no rewrite"]
    old = set().union(*[set(ID_RE.findall(p.get("old") or "")) for p in r["passages"]])
    new = set().union(*[set(ID_RE.findall(p.get("new") or "")) for p in r["passages"]])
    lost = sorted(set(r.get("key_ids_dropped") or []) & (old - new))
    if lost:
        reasons.append(f"key ids lost from all rewritten prose {lost}")
    return not reasons, reasons


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    rows = [json.loads(l) for l in open(Path(a.run) / "ground.jsonl")]
    n, out, log = Counter(), [], []
    for r in rows:
        ok, why = regate(r)
        n[(r["relation"], "run_accepted" if r["accepted"] else "run_rejected", "map_accepted" if ok else "map_rejected")] += 1
        log.append({"id": r["id"], "relation": r["relation"], "run_accepted": r["accepted"], "map_accepted": ok,
                    "reasons": why, "flip_gold_flag": r.get("flip_gold_flag")})
        if ok:
            out.append({"id": r["id"], "completion": r["new_text"]})
    Path(a.out).write_text("".join(json.dumps(x) + "\n" for x in out))
    Path(a.out).with_suffix(".log.jsonl").write_text("".join(json.dumps(x) + "\n" for x in log))
    for k, v in sorted(n.items()):
        print(v, *k)
    print(f"{len(out)} of {len(rows)} rows mapped to grounded completions -> {a.out}")


if __name__ == "__main__":
    main()
