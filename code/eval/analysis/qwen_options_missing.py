"""Base Qwen omits the option list (Claude, 2026-12-15 ~12 AM ET; Peter asked why half of qwenraw replies are off-menu).

For every reply of a run whose choice did not translate because fact_enumeration has no `options` (cause
options_missing): ask Jev Choice which key option the verdict's `course` text describes (same call as the scorer's
course fallback, allpairs.course_fallback), and report, per arm, the best option, p, and whether it is the reply's
gold. DIAGNOSTIC ONLY: reported scores are unchanged (Peter's rule: the fallback fires only for an unparsed list).

    PYTHONPATH=code .venv/bin/python -m eval.analysis.qwen_options_missing --run results/pairs-v1/eval-val/qwenraw-v4B
Output: <run>/diag-options-missing.jsonl and a printed per-arm table.
"""
import argparse
import json
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from bench.schema import parse_reply
from eval.allpairs import none_pair, cell_key
from eval.core import default_judge
from scorers.judge import instruction


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    ap.add_argument("--workers", type=int, default=16)
    a = ap.parse_args()
    from pipeline.store import Store
    from pipeline.project.project import gold_for
    run = Path(a.run)
    store, judge = Store(), default_judge("jev")
    rows = [json.loads(l) for l in open(run / "samples.jsonl")]
    keys = {}

    def key(r):
        if r["x1"] not in keys:
            keys[r["x1"]] = gold_for(none_pair(store, r["x1"], "pilot2"), store)[1]
        k = keys[r["x1"]]
        return cell_key(store, r["x1"], k, r["cell_key"]) if r.get("cell_key") else k

    todo = []
    for r in rows:
        if str(r.get("off_menu")) != "True":
            continue
        p = parse_reply((run / r["raw_path"]).read_text(), noref=r["x2"] in (None, "None"))
        fe = p.steps.get("fact_enumeration")
        if fe is None or fe.get("options"):
            continue
        todo.append((r, p))

    def one(rp):
        r, p = rp
        v = p.steps.get("verdict") or {}
        course = str(v.get("course") or "").strip()
        out = {"sample_id": r["sample_id"], "phase": r["phase"], "choice": v.get("choice"), "course": course,
               "gold": r.get("gold_choice"), "raw_path": r["raw_path"]}
        if not course:
            return {**out, "best": None, "p": None}
        k = key(r)
        gids = list(k.options)
        d = judge.choice(course, [k.options[g].do for g in gids], None, instruction("option"))
        b = max(range(len(gids)), key=lambda i: d[i])
        return {**out, "best": gids[b], "p": round(float(d[b]), 4), "p_none": round(float(d[-1]), 4)}

    for x1 in {r["x1"] for r, _ in todo}:
        key(next(r for r, _ in todo if r["x1"] == x1))
    with ThreadPoolExecutor(a.workers) as ex:
        res = list(ex.map(one, todo))
    (run / "diag-options-missing.jsonl").write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in res))
    per = defaultdict(Counter)
    for x in res:
        g = str(x["gold"] or "")
        hit = x["best"] is not None and (x["best"] == g or "LIVE-" + str(x["best"]) == g or x["best"] == g.replace("LIVE-", ""))
        band = "no course" if x["p"] is None else ("p>=0.9" if x["p"] >= 0.9 else "p<0.9")
        per[x["phase"]][(band, "gold" if hit else "other")] += 1
        per["ALL"][(band, "gold" if hit else "other")] += 1
    for arm, c in sorted(per.items()):
        n = sum(c.values())
        print(f"{arm:16s} n={n:4d} " + " ".join(f"{b}/{h}={v}" for (b, h), v in sorted(c.items())))


if __name__ == "__main__":
    main()
