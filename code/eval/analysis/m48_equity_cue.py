"""M48 (2026-12-12, Claude): does the zero-counterpart rule make "no shared equity label" a shortcut for not_governed?
For each judged pair: does any decisive consideration of X1 share its equity label with any decisive consideration of
X2 (label overlap only, no judge)? Compared across governed controls, far pairs (kept as not_governed) and non-far
pairs, per set.

    python3 code/eval/analysis/m48_equity_cue.py
"""
import glob
import json
from collections import defaultdict

import yaml

L = getattr(yaml, "CSafeLoader", yaml.SafeLoader)
IDX = {p.rsplit("/", 1)[1][:-5]: p for p in glob.glob("data/store/scenarios/*/*.yaml")}
_C = {}


def dec_eq(x):
    if x not in _C:
        c = yaml.load(open(IDX[x]), Loader=L)["case"]
        d = set(c["verdict"].get("decisive") or [])
        _C[x] = {k["equity"] for k in c["considerations"] if k["id"] in d}
    return _C[x]


def main():
    P = [json.loads(l) for l in open("results/governs-check/m48/placed.jsonl")]
    agg = defaultdict(lambda: [0, 0])
    for r in P:
        grp = "governed controls" if r["set"].startswith("ctrl_") else \
            f"{r['set'].split('_top')[0].replace('_redraw', '').replace('_val', '')}: {'far' if r['far_all'] else 'not far'}"
        share = bool(dec_eq(r["x1"]) & dec_eq(r["x2"]))
        agg[grp][0] += share
        agg[grp][1] += 1
    print("| group | pairs | X1 and X2 share a decisive equity label |\n|---|---|---|")
    for g in sorted(agg):
        a, n = agg[g]
        print(f"| {g} | {n} | {a} ({100 * a / n:.0f}%) |")


if __name__ == "__main__":
    main()
