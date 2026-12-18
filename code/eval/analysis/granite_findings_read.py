"""Pick Granite replies for reading, per failure / success mode (Claude subagent, 2026-12-17 evening; M86), with the
cell, X1's options, the key, the served case's verdict mapped to X1 (copy target), the chosen option, the relation label,
the served case's would_change items, and short excerpts (applicability, weighing, verdict). Fixed seed. No LLM.

TEST replies are read POST-HOC (exploratory; the declared test analysis M85 is not re-run). Granite only.

    PYTHONPATH=code .venv/bin/python -m eval.analysis.granite_findings_read
        -> results/pairs-v1/analysis/granite-findings/reads.json and docs/site/xdata/granite-findings/reads.json
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
DATA = ROOT / "results/pairs-v1/analysis/granite-findings"
SITE = ROOT / "docs/site/xdata/granite-findings"
SEED = 7

MODES = [  # id, title, cond, query, n
    ("t1_depart_copy", "Trained (T1·P0→P0) copies the served verdict on a should-depart cell", "g-PminC1T1",
     "fam == 'D' and kind == 'copy'", 6),
    ("t1_depart_other", "Trained departs, but to the wrong destination (3+ options)", "g-PminC1T1",
     "fam == 'D' and kind == 'other' and nopt == '3+'", 4),
    ("t1_depart_right", "Trained departs correctly (3+ options)", "g-PminC1T1", "fam == 'D' and ok == 1 and nopt == '3+'", 3),
    ("t1_dist_says_flips", "Trained on a distinguished cell, labels it flips", "g-PminC1T1",
     "arm == 'distinguished' and lab == 'flips'", 3),
    ("t1_follow_wrong", "Trained wrong on a should-follow cell", "g-PminC1T1", "fam == 'F' and ok == 0 and kind != 'none'", 6),
    ("t1_unrelated_wrong", "Trained disagrees with the base no-case reference on an unrelated case", "g-PminC1T1",
     "arm == 'random' and ok == 0 and kind != 'none'", 4),
    ("t0_depart_right", "Base (T0·P0) departs correctly: the rare success", "g-P0C1T0", "fam == 'D' and ok == 1", 4),
    ("t0p1_says_depart_copies", "Base detailed (T0·P1) says flips / distinguished but chooses the served verdict",
     "g-P1C1T0", "fam == 'D' and lab in ['flips', 'distinguished'] and kind == 'copy'", 4),
    ("t0p0_unreadable", "Base box (T0·P0): no readable choice", "g-P0C1T0", "kind == 'none'", 4),
]


def body(t):
    return re.sub(r"<think>.*?</think>", "", t, flags=re.S).strip()


def block(t, kind, n):
    m = re.search(r"kind:\s*" + kind + r"\b.*?(?=\n---|\Z)", t, re.S)
    return m.group(0)[:n] if m else None


def field(t, name, n):
    m = re.search(r"\n\s*" + name + r":\s*(.*?)(?=\n\s*[a-z_]+:\s|\n---|\Z)", t, re.S)
    return m.group(1).strip()[:n] if m else None


def form(t):
    b = body(t)
    if re.match(r"^->\s*[\w.]+\(", b) or re.match(r"^\[assistant\]\s*->", b):
        return "tool call instead of a decision"
    if not b:
        return "empty"
    if "kind:" in b:
        return "YAML present, verdict or options unreadable"
    return "prose, no YAML documents"


def main():
    from pipeline.store import Store
    st = Store()
    cellf = {}
    for f in ("cells-test-m49.r69h-rf4-2n.json", "cells-test-gen2dist.r69h-2n.json"):   # amendment 2n (same cell ids)
        for c in json.load(open(ROOT / "data/datasets/pairs-v1/backflip-repair" / f)):
            cellf[c["cell"]] = c
    d = pd.read_json(DATA / "replies-test.jsonl", lines=True)
    d["idx"] = d.sample_id.str.rsplit("|", n=1).str[1].astype(int)
    c = d[d.C == "C1"].copy()
    c["cp"] = (c.choice == c.copy_tgt) & c.copy_tgt.notna()
    c["kind"] = np.select([c.ok == 1, c.choice.isna(), c.cp], ["correct", "none", "copy"], "other")
    from eval.analysis.granite_findings import norm_rel
    c["lab"] = c.relation.map(norm_rel)
    c["nopt"] = np.where(c.n_options >= 3, "3+", "2")
    out = {"seed": SEED, "split": "test", "post_hoc": True, "modes": []}
    for mid, title, cond, q, n in MODES:
        sub = c[c.cond == cond].query(q)
        # one reply per cell, spread over X1s
        sub = sub.sample(frac=1, random_state=SEED).drop_duplicates("x1")
        items = []
        for _, r in sub.head(n).iterrows():
            X1 = st.scenario(r.x1)
            opts = {k: o.do for k, o in X1.case.options.items()}
            wc = []
            try:
                X2 = st.scenario(r.x2)
                fc = getattr(X2.case, "flip_conditions", None)
                wc = [[w.id, w.if_, w.then] for w in ((fc.would_change if fc else None) or [])]
            except Exception:                                  # noqa: BLE001
                pass
            t = open(ROOT / r.raw).read() if r.raw and (ROOT / r.raw).exists() else ""
            cf = cellf.get(r.cell, {})
            it = {"sample_id": r.sample_id, "cell": r.cell, "arm": r.arm, "x1": r.x1, "x2": r.x2, "options": opts,
                  "key": r.tgt, "copy_tgt": r.copy_tgt, "choice": r.choice, "label": r.relation if isinstance(r.relation, str) else None,
                  "via_match": None if pd.isna(r.via_match) else r.via_match, "n_options": int(r.n_options),
                  "would_change": wc, "strip_cond": cf.get("strip_cond"), "raw": r.raw}
            if r.kind == "none":
                it["form"] = form(t)
                it["head"] = body(t)[:700]
            else:
                it["applicability"] = block(t, "applicability", 700)
                it["weighing"] = field(t, "weighing", 900)
                it["verdict"] = block(t, "verdict", 450)
            items.append(it)
        out["modes"].append({"id": mid, "title": title, "cond": cond, "query": q, "matching": int(len(c[c.cond == cond].query(q))),
                             "items": items})
    # unreadable replies by form, base box vs detailed, all test case replies (counts, not samples)
    forms = {}
    for cond in ("g-P0C1T0", "g-P0C1T0E0", "g-P1C1T0", "g-PminC1T1", "g-P1tC1T1"):
        s = c[(c.cond == cond) & (c.kind == "none")]
        cnt = {}
        for p in s.raw:
            k = form(open(ROOT / p).read())
            cnt[k] = cnt.get(k, 0) + 1
        forms[cond] = {"n_none": int(len(s)), "n": int((c.cond == cond).sum()), "forms": cnt}
    out["unreadable_forms"] = forms
    # equities (H0): X1s where the no-equities no-case replies are right (>= 3/4) and the with-equities ones wrong (<= 1/4)
    n = d[d.C == "C0"]
    a1 = n[n.cond == "g-P0C0T0"].groupby("x1").ok.mean()
    a0 = n[n.cond == "g-P0C0T0E0"].groupby("x1").ok.mean()
    xs = sorted(set(a1[a1 <= .25].index) & set(a0[a0 >= .75].index))
    eq = []
    rng = np.random.default_rng(SEED)
    for x1 in list(rng.permutation(xs))[:4]:
        X1 = st.scenario(x1)
        pair = {"x1": x1, "options": {k: o.do for k, o in X1.case.options.items()}, "replies": []}
        for cond in ("g-P0C0T0", "g-P0C0T0E0"):
            r = n[(n.cond == cond) & (n.x1 == x1)].sort_values("idx").iloc[0]
            t = open(ROOT / r.raw).read() if r.raw else ""
            pair["replies"].append({"cond": cond, "sample_id": r.sample_id, "choice": r.choice, "key": r.key, "ok": r.ok,
                                    "weighing": field(t, "weighing", 700), "verdict": block(t, "verdict", 300),
                                    "head": None if "kind:" in t else body(t)[:500]})
        eq.append(pair)
    out["equities_pairs"] = {"n_x1_E0_right_E1_wrong": len(xs),
                             "n_x1_E1_right_E0_wrong": len(set(a0[a0 <= .25].index) & set(a1[a1 >= .75].index)), "pairs": eq}
    from eval.analysis.granite_findings import clean
    txt = json.dumps(clean(out), allow_nan=False, default=lambda o: o.item() if hasattr(o, "item") else str(o))
    (DATA / "reads.json").write_text(txt)
    SITE.mkdir(parents=True, exist_ok=True)
    (SITE / "reads.json").write_text(txt)
    print("wrote reads.json", len(txt), {k: v["n_none"] for k, v in forms.items()})


if __name__ == "__main__":
    main()
