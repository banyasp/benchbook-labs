"""Flat per-reply table for the VAL data exploration (Claude, 2026-12-17; Peter: "look at the numbers in different
ways"). VAL ONLY: reads results/pairs-v1/eval-val/ through eval.analysis.paper_val (its conditions, target cells, run
roles and scoring rules), never results/pairs-v1/eval-test/. No GPU, no LLM call.

    PYTHONPATH=code .venv/bin/python -m eval.analysis.explore_load
        -> results/pairs-v1/eval-val/explore/replies.jsonl   (one row per scored reply; data, NOT committed)
           results/pairs-v1/eval-val/explore/load-check.json (known-answer checks of the copy-target map + counts)

Per with-case reply: condition (model, P, C, T, E), arm, family, x1, x2, `ok` (exactly paper_val.case_view's score:
the stored `correct` for every arm but unrelated; unrelated = translated choice == the model family's base no-case
reference, M48-far cells only), `ok_strict`, chosen X1 option, target, and:
- `copy_tgt`: the served case's own verdict mapped to X1's options (inverse of pipeline.ops.revcomp.option_map_chain
  X1 -> X2; for gen2 cells the served-case override's verdict, whose option ids are X2's). None for unrelated cells
  and when the lineage map fails. Known-answer check (load-check.json): copy_tgt == key on every should-follow / own /
  revised cell, and != key on every should-depart cell.
- option features of X1: has_defer_opt (an option whose `move` is ask or hold), copy_move, n_options, target position (1-based, in X1's option order), target and chosen `move`,
  whether the target is the longest option text, model relation label, completion tokens.
Per no-case reply (C0 conditions): x1, chosen option, ok vs X1's key.
"""
from __future__ import annotations

import json
from collections import Counter, defaultdict
from pathlib import Path

from eval.analysis import paper_val as pv

OUT = pv.EV / "explore"
FAMOF = {a: f for a, _, f in pv.RELS}


def main():
    assert "eval-test" not in str(pv.EV)
    OUT.mkdir(parents=True, exist_ok=True)
    from pipeline.store import Store
    from pipeline.ops.revcomp import option_map_chain
    store = Store()
    T, changed, ctl_x1 = pv.targets()
    served = json.load(open(pv.EV / "served-cases-gen2.json"))
    sc = {}

    def scen(x):
        if x not in sc:
            sc[x] = store.scenario(x)
        return sc[x]

    # ---- per target cell: copy target and X1 option features
    cellinfo, check = {}, defaultdict(Counter)
    for k, cell in T.items():
        arm, x1, x2 = k
        X1 = scen(x1)
        opts = list(X1.case.options)
        lens = {o: len(X1.case.options[o].do) for o in opts}
        cp, why = None, None
        if arm != "random":
            try:
                om = option_map_chain(X1, scen(x2))           # X1 id -> X2 id
                inv = {v: u for u, v in om.items()}
                if cell.get("served_case"):
                    v2 = served[cell["served_case"].split("#", 1)[1]]["verdict"]["choice"]
                else:
                    v2 = scen(x2).case.verdict.choice
                cp = inv.get(v2)
                why = "ok" if cp else f"verdict {v2} not in map"
            except Exception as e:                              # noqa: BLE001
                why = f"map error: {type(e).__name__}"
        fam = FAMOF[arm]
        if arm != "random":
            check[fam]["copy==key" if cp == cell["key"] else ("copy!=key" if cp else f"no copy target ({why})")] += 1
        cellinfo[k] = {"copy_tgt": cp, "n_options": len(opts), "opts": opts,
                       "move": {o: X1.case.options[o].move for o in opts}, "longest": max(lens, key=lens.get),
                       "shortest": min(lens, key=lens.get), "lens": lens, "domain": getattr(X1, "domain", None)}

    refs = {m: pv.load_refs(m) for m in pv.REFS}
    out = open(OUT / "replies.jsonl", "w")
    counts = Counter()
    for c in pv.conditions():
        D = pv.load_cond(c, T, changed, ctl_x1)
        R = refs.get(c.model, {})
        base = {"cond": c.id, "model": c.model, "P": c.P, "C": c.C, "T": c.T, "E": c.E, "records_only": c.records_only}
        if c.C == "C1":
            for k, rows in D.case.items():
                cell = T[k]
                tgt = pv.target_of(cell, R)
                if tgt is None:
                    continue
                ci = cellinfo[k]
                for r in rows:
                    ch = pv.local(r.get("translated_choice"))
                    if cell["arm"] == "random":
                        ok, oks = pv.ok_reply(r, tgt), pv.ok_reply(r, tgt, strict=True)
                    else:
                        ok = float(r.get("correct") == 1.0)
                        oks = float(r.get("correct_without_loosened") or 0.0) if pv.is_loose(r) else ok
                    opts = ci["opts"]
                    out.write(json.dumps({**base, "arm": cell["arm"], "fam": FAMOF[cell["arm"]], "x1": k[1], "x2": k[2],
                        "cell": cell["cell"], "sample_id": r["sample_id"], "ok": ok, "ok_strict": oks, "loose": pv.is_loose(r),
                        "choice": ch, "tgt": tgt, "key": cell["key"], "copy_tgt": ci["copy_tgt"],
                        "n_options": ci["n_options"], "tgt_pos": (opts.index(tgt) + 1) if tgt in opts else None,
                        "choice_pos": (opts.index(ch) + 1) if ch in opts else None,
                        "tgt_move": ci["move"].get(tgt), "choice_move": ci["move"].get(ch),
                        "tgt_longest": tgt == ci["longest"], "choice_longest": (ch == ci["longest"]) if ch else None,
                        "tgt_shortest": tgt == ci["shortest"],
                        "has_defer_opt": any(v in ("ask", "hold") for v in ci["move"].values()),
                        "copy_move": ci["move"].get(ci["copy_tgt"]),
                        "relation": r.get("model_relation"), "domain": r.get("x1_domain"),
                        "ctoks": (r.get("tokens") or {}).get("completion"), "finish": r.get("finish_reason"),
                        "verdict_source": r.get("verdict_source")}) + "\n")
                    counts[c.id] += 1
        else:
            key = {}
            for cell in T.values():
                key.setdefault(cell["x1"], cell["x1_gold"])
            for x1, rows in D.ctl.items():
                for r in rows:
                    ch = pv.local(r.get("translated_choice"))
                    out.write(json.dumps({**base, "arm": "nocase", "fam": "N", "x1": x1, "x2": None, "cell": None,
                        "sample_id": r["sample_id"], "ok": float(r.get("correct") == 1.0),
                        "ok_strict": 0.0 if pv.is_loose(r) else float(r.get("correct") == 1.0), "loose": pv.is_loose(r),
                        "choice": ch, "tgt": key.get(x1), "key": key.get(x1), "domain": r.get("x1_domain"),
                        "ctoks": (r.get("tokens") or {}).get("completion")}) + "\n")
                    counts[c.id] += 1
    out.close()
    (OUT / "load-check.json").write_text(json.dumps({"copy_target_vs_key_by_family": {f: dict(v) for f, v in check.items()},
                                                     "replies_by_condition": dict(counts)}, indent=1))
    print(json.dumps({f: dict(v) for f, v in check.items()}, indent=1))


if __name__ == "__main__":
    main()
