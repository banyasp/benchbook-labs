"""Two cross-tabs for M96 (Claude, 2026-12-18; post hoc, descriptive, no LLM). Re-uses olmo_test_read's copy targets via
paper_val's loader: (1) trained Olmo (o-PminC1T1) should-depart: relation label x outcome (correct / copied / other);
(2) completion tokens, correct vs wrong, on should-depart for o-P0C1T0 and o-PminC1T1; (3) trained no-case (o-P0C0T1)
vs base (o-P0C0T0): completion tokens and finish_reason=length share.
    PYTHONPATH=code .venv/bin/python -m eval.analysis.olmo_test_read_extra -> paper-test-2n-olmo/depart-read-extra.json"""
import json
from collections import Counter
from statistics import median

from eval.analysis import paper_val as pv


def main():
    pv.configure("test", model="olmo")
    from pipeline.store import Store
    from pipeline.ops.revcomp import option_map_chain
    store = Store()
    T, changed, ctl = pv.targets()
    conds = {c.id: c for c in pv.olmo_test_conditions()}
    DEP = pv.FAM["D"][1]
    sf = {}

    def served(ref):
        f, key = ref.split("#", 1)
        if f not in sf:
            sf[f] = json.load(open(pv.ROOT / f))
        return sf[f][key]
    cp = {}
    for k, cell in T.items():
        if cell["arm"] in DEP:
            om = {v: u for u, v in option_map_chain(store.scenario(k[1]), store.scenario(k[2])).items()}
            v2 = served(cell["served_case"])["verdict"]["choice"] if cell.get("served_case") else store.scenario(k[2]).case.verdict.choice
            cp[k] = om.get(v2)
    out = {}
    for cid in ("o-P0C1T0", "o-P1C1T0", "o-PminC1T1"):
        D = pv.load_cond(conds[cid], T, changed, ctl)
        tab, tok = Counter(), {"correct": [], "wrong": []}
        for k, rows in D.case.items():
            if T[k]["arm"] not in DEP:
                continue
            for r in rows:
                ch = pv.local(r.get("translated_choice"))
                o = "correct" if r.get("correct") == 1.0 else "copied" if ch and ch == cp[k] else "no choice" if not ch else "other option"
                rel = str(r.get("model_relation"))
                rel = rel if rel in ("flips", "follows", "distinguished", "not_governed", "None") else "other text"
                tab[f"{rel} | {o}"] += 1
                tok["correct" if o == "correct" else "wrong"].append((r.get("tokens") or {}).get("completion") or 0)
        out[cid] = {"relation_x_outcome": dict(sorted(tab.items())),
                    "completion_tokens_median": {k: median(v) for k, v in tok.items() if v}}
    for cid in ("o-P0C0T0", "o-P0C0T1"):
        D = pv.load_cond(conds[cid], T, changed, ctl)
        rows = [r for rs in D.ctl.values() for r in rs]
        toks = [(r.get("tokens") or {}).get("completion") or 0 for r in rows]
        out[cid] = {"replies": len(rows), "finish_length": sum(r.get("finish_reason") == "length" for r in rows),
                    "completion_tokens_median": median(toks), "completion_tokens_max": max(toks),
                    "no_choice": sum(not pv.local(r.get("translated_choice")) for r in rows)}
    p = pv.ROOT / "results/pairs-v1/eval-test/paper-test-2n-olmo/depart-read-extra.json"
    p.write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
