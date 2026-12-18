"""Read of Olmo 3 7B Instruct's TEST replies on should-depart cells and of the trained model's no-case replies (Claude,
2026-12-18; M96). POST-HOC, descriptive. No LLM, no GPU. Modelled on llama_v4_depart_read.py (M91 v2): reads the stored
v5.3-scored replies through eval.analysis.paper_val's own loader on the amendment-2n cells (configure("test", "olmo")).

    PYTHONPATH=code .venv/bin/python -m eval.analysis.olmo_test_read
        -> results/pairs-v1/eval-test/paper-test-2n-olmo/depart-read.json

Should-depart (same_domain_flip, flip_neighbor, transfer_flip, distinguished), for untrained box (o-P0C1T0), untrained
detailed (o-P1C1T0) and trained (o-PminC1T1): correct (= stored `correct`, as paper_val.case_view), chosen X1 option, copy
target = the served case's own verdict mapped to X1's options through the lineage option map (option_map_chain; for gen2
cells the served-case override's verdict), as granite_findings_load / llama_v4_depart_read. Copy rate = replies whose choice
is the copy target / replies on cells with a copy target. Wrong replies are split: copied the served case / no readable
choice (translated_choice empty) / another option. Sample (seed 20261218): 10 wrong + 5 right for o-P0C1T0 and for
o-PminC1T1. Known-answer check: per-relationship S/N equal paper-test-2n-olmo.json exactly.

No-case cost of training: o-P0C0T1 (trained, box) vs o-P0C0T0 (base, box), plain no-case vs X1's key: counts of correct /
no readable choice / another option, verdict_source, finish_reason; sample of 8 wrong trained replies (seed 20261218).
Known-answer check: correct counts equal paper-test-2n-olmo.json nocase_plain S/N.
"""
from __future__ import annotations

import json
import random
from collections import Counter, defaultdict

from eval.analysis import paper_val as pv
from eval.analysis.granite_findings_load import sample_dirs

DEP = pv.FAM["D"][1]
OUTD = pv.ROOT / "results/pairs-v1/eval-test/paper-test-2n-olmo"


def rawp(where, r):
    d = where.get(r["sample_id"])
    return str((d / r["raw_path"]).relative_to(pv.ROOT)) if d and r.get("raw_path") else None


def main():
    pv.configure("test", model="olmo")
    from pipeline.store import Store
    from pipeline.ops.revcomp import option_map_chain
    store = Store()
    T, changed, ctl = pv.targets()
    decl = json.load(open(OUTD / "paper-test-2n-olmo.json"))
    conds = {c.id: c for c in pv.olmo_test_conditions()}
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
    out = {"copy_target_cells": dict(Counter("ok" if v else "none" for v in cp_of.values())), "conds": {}, "checks": {},
           "sample": {}, "nocase": {}}
    rnd = random.Random(20261218)
    for cid in ("o-P0C1T0", "o-P1C1T0", "o-PminC1T1"):
        c = conds[cid]
        D = pv.load_cond(c, T, changed, ctl)
        where = sample_dirs(c) if cid in ("o-P0C1T0", "o-PminC1T1") else {}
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
                p["no choice (all)"] += not ch
                if cp:
                    p["with_copy_target"] += 1
                    p["copy"] += ch == cp
                    p["copy_target_is_key"] += cp == cell["key"]
                if not ok:
                    p["wrong"] += 1
                    kind = ("no choice" if not ch else "copied the served case" if (cp and ch == cp) else "another option")
                    p["wrong: " + kind] += 1
                rows_all.append({"sample_id": r["sample_id"], "arm": cell["arm"], "x1": k[1], "x2": k[2], "ok": ok,
                                 "choice": ch, "parsed": r.get("parsed_choice"), "key": cell["key"], "copy_tgt": cp,
                                 "relation": r.get("model_relation"), "offmenu": r.get("offmenu_cause"),
                                 "off_menu": r.get("off_menu"), "loose": bool(pv.is_loose(r)),
                                 "verdict_source": r.get("verdict_source"), "finish": r.get("finish_reason"),
                                 "parse_status": r.get("parse_status"), "raw": rawp(where, r)})
        tot = Counter()
        for p in per.values():
            tot.update(p)
        out["conds"][cid] = {"per_rel": {a: dict(v) for a, v in per.items()}, "total": dict(tot),
                             "copy_rate": tot["copy"] / tot["with_copy_target"] if tot["with_copy_target"] else None,
                             "relation_labels": dict(Counter(x["relation"] for x in rows_all)),
                             "relation_labels_wrong": dict(Counter(x["relation"] for x in rows_all if not x["ok"])),
                             "offmenu_cause_wrong": dict(Counter(str(x["offmenu"]) for x in rows_all if not x["ok"])),
                             "finish_wrong": dict(Counter(str(x["finish"]) for x in rows_all if not x["ok"])),
                             "verdict_source": dict(Counter(str(x["verdict_source"]) for x in rows_all))}
        dr = decl["conditions"][cid]["rels"]
        diffs = [a for a in S_N if (S_N[a][0], S_N[a][1]) != (dr[a]["S"], dr[a]["N"])]
        out["checks"][cid] = {"compared": "per-relationship S/N vs paper-test-2n-olmo.json", "differences": diffs,
                              "mine": {a: v for a, v in S_N.items()}}
        if where:
            wrong = [x for x in rows_all if not x["ok"]]
            right = [x for x in rows_all if x["ok"]]
            out["sample"][cid] = {"wrong": rnd.sample(wrong, min(10, len(wrong))), "right": rnd.sample(right, min(5, len(right)))}
    # ---- no-case cost of training ----
    key = {}
    for cell in T.values():
        key.setdefault(cell["x1"], cell["x1_gold"])
    for cid in ("o-P0C0T0", "o-P0C0T1"):
        c = conds[cid]
        D = pv.load_cond(c, T, changed, ctl)
        where = sample_dirs(c) if cid == "o-P0C0T1" else {}
        cnt, rows_all = Counter(), []
        for x1, rows in D.ctl.items():
            for r in rows:
                ok = r.get("correct") == 1.0
                ch = pv.local(r.get("translated_choice"))
                cnt["replies"] += 1
                cnt["correct"] += ok
                cnt["loose"] += bool(pv.is_loose(r))
                cnt["finish=" + str(r.get("finish_reason"))] += 1
                cnt["verdict_source=" + str(r.get("verdict_source"))] += 1
                if not ok:
                    cnt["wrong: " + ("no choice" if not ch else "another option")] += 1
                    cnt["wrong offmenu_cause=" + str(r.get("offmenu_cause"))] += 1
                    rows_all.append({"sample_id": r["sample_id"], "x1": x1, "choice": ch, "parsed": r.get("parsed_choice"),
                                     "key": key.get(x1), "offmenu": r.get("offmenu_cause"), "finish": r.get("finish_reason"),
                                     "verdict_source": r.get("verdict_source"), "out_tokens": (r.get("tokens") or {}).get("completion"),
                                     "raw": rawp(where, r)})
        npl = decl["conditions"][cid]["nocase_plain"]
        out["nocase"][cid] = {"counts": dict(cnt)}
        out["checks"][cid + " nocase"] = {"compared": "correct/replies vs nocase_plain S/N",
                                          "mine": [cnt["correct"], cnt["replies"]], "declared": [npl["S"], npl["N"]],
                                          "differences": [] if [cnt["correct"], cnt["replies"]] == [npl["S"], npl["N"]] else ["S/N"]}
        if where:
            out["sample"][cid] = {"wrong": rnd.sample(rows_all, min(8, len(rows_all)))}
    (OUTD / "depart-read.json").write_text(json.dumps(out, indent=1))
    print(json.dumps({k: v for k, v in out.items() if k != "sample"}, indent=1))
    for cid, kinds in out["sample"].items():
        for kind, xs in kinds.items():
            for x in xs:
                print(cid, kind, x.get("arm"), x["choice"], "key", x["key"], "copy", x.get("copy_tgt"), x.get("relation"), x["raw"])


if __name__ == "__main__":
    main()
