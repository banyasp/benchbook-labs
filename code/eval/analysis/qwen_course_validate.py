"""Validate the course match on base Qwen (Claude, 2026-12-15 ~12 AM ET): on replies whose option list parsed and whose
choice translated, does Jev's course -> key-option match (p >= 0.9) agree with the translated choice? Random sample of
300, seed 0. DIAGNOSTIC ONLY.
    PYTHONPATH=code .venv/bin/python -m eval.analysis.qwen_course_validate --run results/pairs-v1/eval-val/qwenraw-v4B
"""
import argparse, json, random
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from bench.schema import parse_reply
from eval.allpairs import none_pair, cell_key
from eval.core import default_judge
from scorers.judge import instruction


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--run", required=True); ap.add_argument("-n", type=int, default=300)
    a = ap.parse_args()
    from pipeline.store import Store
    from pipeline.project.project import gold_for
    run, store, judge = Path(a.run), Store(), default_judge("jev")
    rows = [json.loads(l) for l in open(run / "samples.jsonl")]
    rows = [r for r in rows if r.get("translated_choice") not in (None, "None")]
    random.Random(0).shuffle(rows); rows = rows[:a.n]
    keys = {}
    for r in rows:
        if r["x1"] not in keys:
            keys[r["x1"]] = gold_for(none_pair(store, r["x1"], "pilot2"), store)[1]

    def one(r):
        k = keys[r["x1"]]
        k = cell_key(store, r["x1"], k, r["cell_key"]) if r.get("cell_key") else k
        v = parse_reply((run / r["raw_path"]).read_text(), noref=r["x2"] in (None, "None")).steps.get("verdict") or {}
        course = str(v.get("course") or "").strip()
        if not course:
            return "no course", r, None, None
        gids = list(k.options)
        d = judge.choice(course, [k.options[g].do for g in gids], None, instruction("option"))
        b = max(range(len(gids)), key=lambda i: d[i])
        tc = str(r["translated_choice"]).replace("LIVE-", "")
        if d[b] < 0.9:
            return "abstain (p<0.9)", r, gids[b], d[b]
        return ("agree" if gids[b].replace("LIVE-", "") == tc else "DISAGREE"), r, gids[b], d[b]

    with ThreadPoolExecutor(16) as ex:
        res = list(ex.map(one, rows))
    print(Counter(x[0] for x in res))
    for s, r, b, p in res:
        if s == "DISAGREE":
            print(" ", r["sample_id"], "translated", r["translated_choice"], "course->", b, round(p, 3))


if __name__ == "__main__":
    main()
