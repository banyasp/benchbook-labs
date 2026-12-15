"""M59 (2026-12-15, Claude): draw the reading sample for the LOOSENED omitted-option-list course fallback
(allpairs-scoring-v5.1) and print, per reply, the verdict's course and choice id, the option the fallback picked (with
p), the key's option texts and the gold. Claude reads the printout and judges whether the course really names the
picked option (READING-v51.md). Sample (seed 0): every loosened reply of a Granite-family run, up to 4 of qwen35-v4A,
2 per arm of qwenraw-v4B, 1 per arm of qwenraw-v4B-gen2dist, plus 8 with p in [0.90, 0.95).

    PYTHONPATH=code .venv-evals/bin/python -m eval.analysis.m59_loosened_read > /tmp/.../read.txt
Writes results/pairs-v1/eval-val/rescore-r122/loosened-reading-sample.jsonl (the sample, box only).
"""
from __future__ import annotations

import json
import random
from collections import defaultdict
from pathlib import Path

from bench.schema import parse_reply
from eval.allpairs import none_pair
from pipeline.project.project import gold_for
from pipeline.store import Store

OUT = Path("results/pairs-v1/eval-val/rescore-r122")


def main():
    rows = [json.loads(l) for l in open(OUT / "diagnostics.jsonl")]
    lo = [r for r in rows if "course_fallback_omitted_options" in (r.get("loosened") or [])]
    rng = random.Random(0)
    pick, seen = [], set()

    def add(rs, n):
        for r in rng.sample(rs, min(n, len(rs))):
            if r["raw_path"] not in seen:
                seen.add(r["raw_path"])
                pick.append(r)

    add([r for r in lo if not r["model"].startswith(("qwen",))], 99)
    add([r for r in lo if r["model"] == "qwen35-v4A"], 4)
    for run, k in (("qwenraw-v4B", 2), ("qwenraw-v4B-gen2dist", 1)):
        by = defaultdict(list)
        for r in lo:
            if r["model"] == run:
                by[r["arm"]].append(r)
        for arm in sorted(by):
            add(by[arm], k)
    add([r for r in lo if r["course_fallback"]["p"] < 0.95], 8)
    store, keys = Store(), {}
    out = []
    for i, r in enumerate(pick):
        if r["x1"] not in keys:
            keys[r["x1"]] = gold_for(none_pair(store, r["x1"], "pilot2"), store)[1]
        k = keys[r["x1"]]
        p = parse_reply(Path(r["raw_path"]).read_text(), noref=r.get("x2") is None, lint=True)
        v = p.steps.get("verdict") or {}
        cf = r["course_fallback"]
        rec = {"i": i, "run": r["model"], "arm": r["arm"], "x1": r["x1"], "x2": r.get("x2"), "idx": r.get("idx"),
               "choice": v.get("choice"), "course": v.get("course"), "best": cf["best"], "p": cf["p"],
               "gold": r["gold"], "correct": r["correct"], "raw_path": r["raw_path"],
               "options": {g: o.do for g, o in k.options.items()}}
        out.append(rec)
        print(f"=== #{i} {r['model']} {r['arm']} {r['x1']} / {r.get('x2')} #{r.get('idx')}  p={cf['p']} best={cf['best']} "
              f"gold={r['gold']} correct={r['correct']}")
        print(f"  choice: {v.get('choice')}\n  COURSE: {str(v.get('course'))[:700]}")
        for g, o in k.options.items():
            print(f"  {'>' if g == cf['best'] else ' '}{'G' if g == r['gold'] else ' '} {g}: {o.do[:300]}")
    (OUT / "loosened-reading-sample.jsonl").write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in out))


if __name__ == "__main__":
    main()
