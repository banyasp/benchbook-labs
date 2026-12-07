"""Review 26 P0 report (2026-12-07, Claude): does each add_fact pilot job's v1 label survive a with/without-fact check?
For each job and labeller (blind / conditioned), 2 samples each on T (with the new fact) and T' (without):
  baseline holds = both T' samples choose C's choice; moves = both T samples choose the same non-C option.
  v2 distinguished = baseline holds AND moves;  v2 follows = both T' and T choose C;  else unresolved.
    PYTHONPATH=code .venv/bin/python -m pipeline.ops.p0_report [solver]
"""
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

OUT = Path("results/panel-pilot/m33")


def main(solver="luna"):
    items = {json.loads(l)["item"]: json.loads(l) for l in open(OUT / "items-p0.jsonl")}
    R = [json.loads(l) for l in open(OUT / f"solves-p0-{solver}.jsonl")]
    ch = defaultdict(list)                         # (labeller, tag, job) -> choices
    for r in R:
        base = r["item"].split("#")[0]
        lab, tag, job = base.split("|")
        ch[(lab, tag, job)].append(r.get("choice"))
    jobs = sorted({it["job"] for it in items.values()})
    meta = {it["job"]: it for it in items.values()}
    table = Counter()
    rows = []
    for lab in ("P0blind", "P0cond"):
        for j in jobs:
            c = meta[j]["c_choice"]
            tp, t = ch[(lab, "Tp", j)], ch[(lab, "T", j)]
            holds = len(tp) == 2 and all(x == c for x in tp)
            moves = len(t) == 2 and t[0] == t[1] and t[0] not in (None, c)
            stays = len(t) == 2 and all(x == c for x in t)
            v2 = "distinguished" if holds and moves else "follows" if holds and stays else \
                 "baseline-disagrees" if not holds else "unresolved"
            table[(lab, meta[j]["relation_v1"], v2)] += 1
            rows.append((lab, j, meta[j]["relation_v1"], v2, tp, t, c))
    print(f"solver {solver}: v1 label -> v2 label (with/without check), per labeller")
    for lab in ("P0blind", "P0cond"):
        for v1 in ("distinguished", "follows"):
            d = {k[2]: n for k, n in table.items() if k[0] == lab and k[1] == v1}
            print(f"  {lab:8s} v1={v1:13s} -> {d}")
    agree = Counter()
    for j in jobs:
        a = next(r[3] for r in rows if r[0] == "P0blind" and r[1] == j)
        b = next(r[3] for r in rows if r[0] == "P0cond" and r[1] == j)
        agree[(meta[j]["relation_v1"], a, b)] += 1
    print("blind v2 x conditioned v2:", dict(agree))
    (OUT / f"p0-report-{solver}.json").write_text(json.dumps([list(map(str, r)) for r in rows], indent=1))


if __name__ == "__main__":
    main(*(sys.argv[1:2] or ["luna"]))
