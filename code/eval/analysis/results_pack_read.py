"""Pick replies to read for each headline claim, per model and failure / success mode (Claude subagent, 2026-12-18; results
pack). Extends eval.analysis.granite_findings_read (M86) to every model. For each picked reply: cell, X1's options, key,
served case's verdict mapped to X1 (copy target), choice, relation label, the served case's would_change items, and short
excerpts (applicability, weighing, verdict; or the reply head when no choice was readable). Fixed seed; one reply per X1.
No LLM. TEST replies are read POST-HOC (exploratory). Olmo: val only.

    PYTHONPATH=code .venv/bin/python -m eval.analysis.results_pack_read
        -> results/pairs-v1/analysis/results-pack/reads.json and docs/site/xdata/results-pack/reads.json
"""
from __future__ import annotations

import json

import numpy as np
import pandas as pd

from eval.analysis import results_pack_common as rc
from eval.analysis.granite_findings_read import block, body, field, form
from eval.analysis.results_pack import load

ROOT = rc.ROOT
SEED = 11


def modes(p):
    T1, T0, T0P1 = f"{p}-PminC1T1", f"{p}-P0C1T0", f"{p}-P1C1T0"
    return [  # id, title, cond, query, n
        ("t1_depart_copy", "Trained (T1·P0→P0) keeps the served case's verdict on a should-depart cell", T1, "fam == 'D' and kind == 'copy'", 5),
        ("t1_depart_other", "Trained departs, but to the wrong option (3+ options)", T1, "fam == 'D' and kind == 'other' and nopt == '3+'", 3),
        ("t1_depart_right", "Trained departs correctly (3+ options)", T1, "fam == 'D' and ok == 1 and nopt == '3+'", 2),
        ("t1_follow_wrong", "Trained wrong on a should-follow cell", T1, "fam == 'F' and ok == 0 and kind != 'none'", 4),
        ("t1_unrelated_wrong", "Trained disagrees with the untrained no-case reference on an unrelated case", T1,
         "arm == 'random' and ok == 0 and kind != 'none'", 3),
        ("t1_revised_wrong", "Trained does not follow an edited case (revised)", T1, "arm == 'revised' and ok == 0", 3),
        ("t0_depart_copy", "Untrained (T0·P0) keeps the served case's verdict on a should-depart cell", T0, "fam == 'D' and kind == 'copy'", 4),
        ("t0_depart_right", "Untrained (T0·P0) departs correctly: the rare success", T0, "fam == 'D' and ok == 1", 3),
        ("t0p1_says_depart_copies", "Untrained, detailed prompt (T0·P1): labels flips / distinguished but keeps the served verdict",
         T0P1, "fam == 'D' and lab in ['flips', 'distinguished'] and kind == 'copy'", 3),
        ("t0p1_fallback", "Untrained, detailed prompt: choice placed only by the course fallback (option list omitted)", T0P1,
         "parse == 'fallback_omitted'", 3),
        ("t0_unreadable", "Untrained, short prompt: no readable choice", T0, "kind == 'none'", 3),
    ]


def main():
    from pipeline.store import Store
    st = Store()
    cellf = {}
    for f in ("cells-test-m49.r69h-rf4-2n.json", "cells-test-gen2dist.r69h-2n.json", "cells-val-m48.r69h.json",
              "cells-val-gen2dist.r69h.json"):
        for c in json.load(open(ROOT / "data/datasets/pairs-v1/backflip-repair" / f)):
            cellf.setdefault(c["cell"], c)
    out = {"seed": SEED, "post_hoc_test": True, "models": {}}
    for m in ("granite", "qwen", "llama", "olmo"):
        split = "val" if m == "olmo" or not (rc.DATA / f"replies-{m}-test.jsonl").exists() else "test"
        if not (rc.DATA / f"replies-{m}-{split}.jsonl").exists():
            continue
        c, _ = load(m, split)
        M = {"split": split, "modes": [], "unreadable_forms": {}}
        for mid, title, cond, q, n in modes(rc.PRE[m]):
            if cond not in set(c.cond):
                continue
            allm = c[c.cond == cond].query(q)
            sub = allm.sample(frac=1, random_state=SEED).drop_duplicates("x1")
            items = []
            for _, r in sub.head(n).iterrows():
                X1 = st.scenario(r.x1)
                opts = {k: o.do for k, o in X1.case.options.items()}
                wc = []
                try:
                    X2 = st.scenario(r.x2)
                    fc = getattr(X2.case, "flip_conditions", None)
                    wc = [[w.id, w.if_, w.then] for w in ((fc.would_change if fc else None) or [])]
                except Exception:                              # noqa: BLE001
                    pass
                t = open(ROOT / r.raw).read() if r.raw and (ROOT / r.raw).exists() else ""
                cf = cellf.get(r.cell, {})
                it = {"sample_id": r.sample_id, "cell": r.cell, "arm": r.arm, "x1": r.x1, "x2": r.x2, "options": opts,
                      "key": r.tgt, "copy_tgt": r.copy_tgt, "choice": r.choice,
                      "label": r.relation if isinstance(r.relation, str) else None, "parse": r.parse,
                      "via_match": None if pd.isna(r.via_match) else r.via_match, "n_options": int(r.n_options),
                      "would_change": wc, "strip_cond": cf.get("strip_cond"), "raw": r.raw}
                if r.kind == "none" or r.parse == "fallback_omitted":
                    it["form"] = form(t)
                    it["head"] = body(t)[:700]
                    it["verdict"] = block(t, "verdict", 450)
                else:
                    it["applicability"] = block(t, "applicability", 700)
                    it["weighing"] = field(t, "weighing", 900)
                    it["verdict"] = block(t, "verdict", 450)
                items.append(it)
            M["modes"].append({"id": mid, "title": title, "cond": cond, "query": q, "matching": int(len(allm)),
                               "of": int((c.cond == cond).sum()), "items": items})
        for cond in sorted(set(c.cond)):
            s = c[(c.cond == cond) & (c.kind == "none")]
            cnt = {}
            for p in s.raw:
                if p and (ROOT / p).exists():
                    k = form(open(ROOT / p).read())
                    cnt[k] = cnt.get(k, 0) + 1
            M["unreadable_forms"][cond] = {"n_none": int(len(s)), "n": int((c.cond == cond).sum()), "forms": cnt}
        out["models"][m] = M
        print(m, split, {x["id"]: x["matching"] for x in M["modes"]}, flush=True)
    from eval.analysis.granite_findings import clean
    txt = json.dumps(clean(out), allow_nan=False, default=lambda o: o.item() if hasattr(o, "item") else str(o))
    (rc.DATA / "reads.json").write_text(txt)
    rc.SITE.mkdir(parents=True, exist_ok=True)
    (rc.SITE / "reads.json").write_text(txt)
    print("wrote reads.json", len(txt))


if __name__ == "__main__":
    main()
