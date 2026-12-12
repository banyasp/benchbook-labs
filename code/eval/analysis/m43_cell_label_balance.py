"""M43 (2026-12-12, Claude). Code only, over the SFT training files. Gold-relation balance WITHIN the context the model can
see: is the served case from the same domain as the live scenario or another one?

A model trained with cross-entropy learns P(relation | what it sees). Whether the served case is same-domain or
cross-domain is visible in the prompt, so the label prior that matters is the relation mix inside each of those cells,
not an arm's share of the whole mix (the pie charts). This script reports, per generation:
  - arm counts and shares;
  - for case-served rows, the relation mix among same-domain and among cross-domain served cases (all rows, and only
    rows where the case governs, i.e. excluding not_governed);
  - each flip arm against its follows counterparts;
  - how many X1s with a same_domain_flip row keep a follows sibling (self / neighbor / noflip).
Domain: the scenario store's `domain` field of X1 and X2 (as in m30_sft_mix_inventory).

    cd code && ../.venv-evals/bin/python -m eval.analysis.m43_cell_label_balance
"""
import glob
import json
import os
from collections import Counter, defaultdict

import yaml

ROOT = os.path.join(os.path.dirname(__file__), "..", "..", "..")
L = getattr(yaml, "CSafeLoader", yaml.SafeLoader)
GENS = [("gen1", "results/sft/gen1/golden.jsonl"), ("gen2", "results/sft/gen2/golden.jsonl")]
CELL_FILES = ["results/sft/gen1/cells.json", "results/sft/gen2/new/cells.json", "data/datasets/pairs-v1/cells-full.json"]
REL = {"self": "follows", "neighbor": "follows", "transfer": "follows", "noflip": "follows", "hardneg": "follows",
       "same_domain_flip": "flips", "transfer_flip": "flips", "distinguished": "distinguished",
       "random": "not_governed", "lookalike": "not_governed", "nocase": None}
FOLLOWS_OF = {"same_domain_flip": ["self", "neighbor", "noflip"], "transfer_flip": ["transfer"]}

_dom = {}


def domain(sid):
    if sid not in _dom:
        ps = glob.glob(os.path.join(ROOT, "data/store/scenarios/*", f"{sid}.yaml"))
        _dom[sid] = yaml.load(open(ps[0]), Loader=L).get("domain") if ps else None
    return _dom[sid]


def pct(c, n):
    return f"{100 * c / n:.1f}%" if n else "—"


def mix(rows):
    n = len(rows)
    c = Counter(r["rel"] for r in rows)
    return f"{n:,} rows: " + ", ".join(f"{k} {pct(v, n)}" for k, v in c.most_common())


def main():
    cells = {}
    for f in CELL_FILES:
        p = os.path.join(ROOT, f)
        if os.path.exists(p):
            for c in json.load(open(p)):
                cells.setdefault(c["cell"], c)
    for gen, f in GENS:
        rows, miss = [], 0
        for l in open(os.path.join(ROOT, f)):
            m = json.loads(l)["meta"]
            arm = m["arm"]
            c = cells.get(m.get("cell")) or cells.get(m.get("cell", "").replace("G2D-", "").replace("G2H-", ""))
            if arm == "nocase" or c is None or not c.get("x2"):
                rows.append({"arm": arm, "rel": REL.get(arm), "same": None, "x1": c and c.get("x1")})
                miss += c is None
                continue
            same = domain(c["x1"]) == domain(c["x2"])
            rows.append({"arm": arm, "rel": REL[arm], "same": same, "x1": c["x1"]})
        n = len(rows)
        print(f"\n## {gen}: {n:,} rows" + (f" ({miss} rows with no cell found)" if miss else ""))
        print("arms: " + ", ".join(f"{a} {k} ({pct(k, n)})" for a, k in Counter(r["arm"] for r in rows).most_common()))
        served = [r for r in rows if r["same"] is not None]
        for lab, sub in [("same-domain served case", [r for r in served if r["same"]]),
                         ("cross-domain served case", [r for r in served if not r["same"]])]:
            print(f"- {lab}: {mix(sub)}")
            gov = [r for r in sub if r["rel"] != "not_governed"]
            dep = sum(r["rel"] in ("flips", "distinguished") for r in gov)
            print(f"  - case governs: {mix(gov)}; departs from the case {pct(dep, len(gov))}")
            hard = Counter(r["arm"] for r in sub if r["arm"] in ("hardneg", "distinguished"))
            if hard:
                print(f"  - of which gen2 strips: {dict(hard)}")
        for fa, fol in FOLLOWS_OF.items():
            a = sum(r["arm"] == fa for r in rows)
            b = sum(r["arm"] in fol for r in rows)
            print(f"- {fa} vs {'+'.join(fol)}: {a} vs {b} -> flips {pct(a, a + b)}")
        by_x1 = defaultdict(set)
        for r in rows:
            by_x1[r["x1"]].add(r["arm"])
        fx = [x for x, s in by_x1.items() if "same_domain_flip" in s]
        kept = sum(bool(by_x1[x] & {"self", "neighbor", "noflip"}) for x in fx)
        print(f"- X1s with a same_domain_flip row that keep a self/neighbor/noflip row: {kept} of {len(fx)}")


if __name__ == "__main__":
    main()
