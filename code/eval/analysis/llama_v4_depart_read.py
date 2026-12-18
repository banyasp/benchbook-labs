"""Read of base Llama 3.1 8B's detailed-prompt (v4) replies on should-depart cells, TEST (Claude, 2026-12-18; M91 v2 addendum).
POST-HOC, descriptive. No LLM, no GPU. Reads the stored v5.3-scored replies of amendment 2p's read (l-P1C1T0) and, for
comparison, the box-prompt read (l-P0C1T0), through eval.analysis.paper_val's own loader on the amendment-2n cells.

    PYTHONPATH=code .venv/bin/python -m eval.analysis.llama_v4_depart_read
        -> results/pairs-v1/eval-test/paper-test-2n-llama-v2/depart-read.json (+ a sample of 10 wrong / 5 right replies)

Per should-depart reply (same_domain_flip, flip_neighbor, transfer_flip, distinguished): correct (= stored `correct`, the
value paper_val.case_view uses for non-random arms; loosened replies count, as scored), chosen X1 option, and the copy
target = the served case's own verdict mapped to X1's options through the lineage option map
(pipeline.ops.revcomp.option_map_chain; for gen2 cells the served-case override's verdict), as
eval.analysis.granite_findings_load does. Copy rate = replies whose choice is the copy target / replies on cells with a
copy target. Known-answer check: the per-relationship correct counts S/N equal paper-test-2n-llama-v2.json's
conditions[cid].rels[rel].S/N exactly.
"""
from __future__ import annotations

import json
import random
from collections import Counter, defaultdict

from eval.analysis import paper_val as pv
from eval.analysis.granite_findings_load import sample_dirs

DEP = pv.FAM["D"][1]
OUTD = pv.ROOT / "results/pairs-v1/eval-test/paper-test-2n-llama-v2"


def main():
    pv.configure("test", model="llama-v2")
    from pipeline.store import Store
    from pipeline.ops.revcomp import option_map_chain
    store = Store()
    T, changed, ctl = pv.targets()
    decl = json.load(open(OUTD / "paper-test-2n-llama-v2.json"))
    conds = {c.id: c for c in pv.llama_test_conditions(v2=True)}
    sc, sf = {}, {}

    def scen(x):
        if x not in sc:
            sc[x] = store.scenario(x)
        return sc[x]

    def served(ref):
        f, key = ref.split("#", 1)
        if f not in sf:
            sf[f] = json.load(open(pv.ROOT / f))
        return sf[f][key]

    cp_of = {}
    for k, cell in T.items():
        if cell["arm"] not in DEP:
            continue
        om = option_map_chain(scen(k[1]), scen(k[2]))
        inv = {v: u for u, v in om.items()}
        v2 = served(cell["served_case"])["verdict"]["choice"] if cell.get("served_case") else scen(k[2]).case.verdict.choice
        cp_of[k] = inv.get(v2)
    out = {"copy_target_cells": dict(Counter("ok" if v else "none" for v in cp_of.values())), "conds": {}, "checks": {}}
    picks = {}
    for cid in ("l-P1C1T0", "l-P0C1T0"):
        c = conds[cid]
        D = pv.load_cond(c, T, changed, ctl)
        where = sample_dirs(c) if cid == "l-P1C1T0" else {}
        per, S_N, rows_all = defaultdict(Counter), defaultdict(lambda: [0, 0]), []
        for k, rows in D.case.items():
            cell = T[k]
            if cell["arm"] not in DEP:
                continue
            cp = cp_of[k]
            for r in rows:
                ok = r.get("correct") == 1.0
                ch = pv.local(r.get("translated_choice"))
                S_N[cell["arm"]][0] += ok
                S_N[cell["arm"]][1] += 1
                p = per[cell["arm"]]
                p["replies"] += 1
                p["correct"] += ok
                p["loose"] += bool(pv.is_loose(r))
                if cp:
                    p["with_copy_target"] += 1
                    p["copy"] += ch == cp
                    p["copy_target_is_key"] += cp == cell["key"]
                if not ok:
                    p["wrong"] += 1
                    kind = ("no choice" if not ch else "copied the served case" if (cp and ch == cp) else "another option")
                    p["wrong: " + kind] += 1
                d = where.get(r["sample_id"])
                rows_all.append({"sample_id": r["sample_id"], "arm": cell["arm"], "x1": k[1], "x2": k[2], "ok": ok,
                                 "choice": ch, "key": cell["key"], "copy_tgt": cp, "relation": r.get("model_relation"),
                                 "offmenu": r.get("offmenu_cause"), "loose": bool(pv.is_loose(r)),
                                 "verdict_source": r.get("verdict_source"),
                                 "raw": str((d / r["raw_path"]).relative_to(pv.ROOT)) if d and r.get("raw_path") else None})
        tot = Counter()
        for p in per.values():
            tot.update(p)
        out["conds"][cid] = {"per_rel": {a: dict(v) for a, v in per.items()}, "total": dict(tot),
                             "copy_rate": tot["copy"] / tot["with_copy_target"] if tot["with_copy_target"] else None,
                             "relation_labels": dict(Counter(x["relation"] for x in rows_all)),
                             "relation_labels_wrong": dict(Counter(x["relation"] for x in rows_all if not x["ok"]))}
        dr = decl["conditions"][cid]["rels"]
        diffs = [a for a in S_N if (S_N[a][0], S_N[a][1]) != (dr[a]["S"], dr[a]["N"])]
        out["checks"][cid] = {"compared": "per-relationship S/N vs paper-test-2n-llama-v2.json", "differences": diffs,
                              "mine": {a: v for a, v in S_N.items()}}
        if cid == "l-P1C1T0":
            rnd = random.Random(20261218)
            wrong = [x for x in rows_all if not x["ok"]]
            right = [x for x in rows_all if x["ok"]]
            picks = {"wrong": rnd.sample(wrong, 10), "right": rnd.sample(right, 5)}
    out["sample"] = picks
    (OUTD / "depart-read.json").write_text(json.dumps(out, indent=1))
    print(json.dumps({k: v for k, v in out.items() if k != "sample"}, indent=1))
    for kind, xs in picks.items():
        for x in xs:
            print(kind, x["arm"], x["choice"], "key", x["key"], "copy", x["copy_tgt"], x["relation"], x["raw"])


if __name__ == "__main__":
    main()
