"""Flat per-reply table of every Granite condition on VAL and TEST, for the Granite findings page (Claude subagent,
2026-12-17 evening; Peter: "go through ALL the Granite results and find the interesting things").

TEST NOTE. The declared single test analysis (`paper_val --split test --declared-test-read`, M85) ran once at 7:16 PM ET
on 2026-12-17; under amendment 2n it ran once more on the reduced cell set (M88, 10:19 PM ET). paper_val.configure("test")
now selects the 2n cell files (TEST_CELLS_2N), so this loader reads the 2n test cells. This script does NOT re-run it and never writes under results/pairs-v1/eval-test/: it only reads the
scored Granite test replies through paper_val's own loaders (targets, load_cond, target_of, ok rules), so every number
built from the test rows is POST-HOC EXPLORATORY, not part of the declared test. Only Granite conditions are read
(test_conditions() is Granite-only); Qwen / Llama / Olmo / API test runs are not opened.

    PYTHONPATH=code .venv/bin/python -m eval.analysis.granite_findings_load --split val
    PYTHONPATH=code .venv/bin/python -m eval.analysis.granite_findings_load --split test
        -> results/pairs-v1/analysis/granite-findings/replies-<split>.jsonl  (one row per scored reply; data, NOT committed)
           results/pairs-v1/analysis/granite-findings/load-check-<split>.json (known-answer checks)

Run each split in its own process: paper_val.configure() sets module globals.

Per with-case reply: condition, arm, family, x1, x2, cell, sample_id, `ok` (exactly paper_val.case_view's score),
`ok_strict`, chosen X1 option, target, key, `copy_tgt` (the served case's own verdict mapped to X1's options through the
lineage option map, as eval.analysis.explore_load; for gen2 cells the served-case override's verdict), n_options,
target/choice positions, model relation label, via_match / via_consistent (scorer v5.3), x1 domain, held-out flag,
x2 domain, dF / dK (results/distance/<split>/distance.jsonl, joined by cell id), offmenu cause, finish reason, tokens,
and the reply's raw file path (for the excerpt reader). Per no-case reply: x1, choice, ok vs X1's key.
"""
from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path

from eval.analysis import paper_val as pv

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "results/pairs-v1/analysis/granite-findings"
FAMOF = {a: f for a, _, f in pv.RELS}


def granite_conditions(split):
    if split == "test":
        return pv.test_conditions()
    return [c for c in pv.conditions() if c.model == "granite"]


def sample_dirs(cond):
    """sample_id -> run directory, over the condition's runs (for the raw reply path)."""
    m = {}
    for run, _ in cond.runs:
        for d in (pv.run_dirs(run) or []):
            for line in open(d / "samples.jsonl"):
                if not line.strip():
                    continue
                i = line.find('"sample_id": "')
                sid = json.loads(line)["sample_id"] if i < 0 else line[i + 14:line.index('"', i + 14)]
                m[sid] = d
    return m


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", choices=["val", "test"], required=True)
    a = ap.parse_args()
    pv.configure(a.split)
    assert "paper-test" not in str(OUT) and "eval-test" not in str(OUT)
    OUT.mkdir(parents=True, exist_ok=True)
    from pipeline.store import Store
    from pipeline.ops.revcomp import option_map_chain
    store = Store()
    T, changed, ctl_x1 = pv.targets()
    dist = {}
    for r in map(json.loads, open(ROOT / f"results/distance/{a.split}/distance.jsonl")):
        dist[r["cell"]] = r
    served_files = {}
    sc = {}

    def scen(x):
        if x not in sc:
            sc[x] = store.scenario(x)
        return sc[x]

    def served(ref):
        f, key = ref.split("#", 1)
        if f not in served_files:
            served_files[f] = json.load(open(ROOT / f))
        return served_files[f][key]

    cellinfo, check = {}, defaultdict(Counter)
    for k, cell in T.items():
        arm, x1, x2 = k
        X1 = scen(x1)
        opts = list(X1.case.options)
        lens = {o: len(X1.case.options[o].do) for o in opts}
        cp, why = None, None
        if arm != "random":
            try:
                om = option_map_chain(X1, scen(x2))
                inv = {v: u for u, v in om.items()}
                v2 = served(cell["served_case"])["verdict"]["choice"] if cell.get("served_case") else scen(x2).case.verdict.choice
                cp = inv.get(v2)
                why = "ok" if cp else f"verdict {v2} not in map"
            except Exception as e:                              # noqa: BLE001
                why = f"map error: {type(e).__name__}"
        fam = FAMOF[arm]
        if arm != "random":
            check[fam]["copy==key" if cp == cell["key"] else ("copy!=key" if cp else f"no copy target ({why})")] += 1
        try:
            x2dom = getattr(scen(x2), "domain", None)
        except Exception:                                       # noqa: BLE001
            x2dom = None
        dd = dist.get(cell["cell"])
        cellinfo[k] = {"copy_tgt": cp, "n_options": len(opts), "opts": opts, "longest": max(lens, key=lens.get),
                       "x1_domain": getattr(X1, "domain", None), "x2_domain": x2dom,
                       "dF": dd.get("dF") if dd else None, "dK": dd.get("dK") if dd else None}

    refs = pv.load_refs("granite")
    out = open(OUT / f"replies-{a.split}.jsonl", "w")
    counts, mism, dist_cov = Counter(), Counter(), Counter()
    for c in granite_conditions(a.split):
        D = pv.load_cond(c, T, changed, ctl_x1)
        where = sample_dirs(c)
        base = {"split": a.split, "cond": c.id, "P": c.P, "C": c.C, "T": c.T, "E": c.E, "records_only": c.records_only}
        if c.C == "C1":
            for k, rows in D.case.items():
                cell = T[k]
                tgt = pv.target_of(cell, refs)
                if tgt is None:
                    continue
                ci = cellinfo[k]
                dist_cov["with dF" if ci["dF"] is not None else "no dF"] += len(rows)
                for r in rows:
                    ch = pv.local(r.get("translated_choice"))
                    if cell["arm"] == "random":
                        ok, oks = pv.ok_reply(r, tgt), pv.ok_reply(r, tgt, strict=True)
                    else:
                        ok = float(r.get("correct") == 1.0)
                        oks = float(r.get("correct_without_loosened") or 0.0) if pv.is_loose(r) else ok
                        if not pv.is_loose(r) and ok != pv.ok_reply(r, tgt):
                            mism[c.id] += 1
                    opts = ci["opts"]
                    sc_ = r.get("scores") or {}
                    d = where.get(r["sample_id"])
                    out.write(json.dumps({**base, "arm": cell["arm"], "fam": FAMOF[cell["arm"]], "x1": k[1], "x2": k[2],
                        "cell": cell["cell"], "sample_id": r["sample_id"], "ok": ok, "ok_strict": oks,
                        "loose": pv.is_loose(r), "choice": ch, "tgt": tgt, "key": cell["key"], "copy_tgt": ci["copy_tgt"],
                        "n_options": ci["n_options"], "tgt_pos": (opts.index(tgt) + 1) if tgt in opts else None,
                        "choice_pos": (opts.index(ch) + 1) if ch in opts else None,
                        "tgt_longest": tgt == ci["longest"], "choice_longest": (ch == ci["longest"]) if ch else None,
                        "relation": r.get("model_relation"), "via_match": sc_.get("via_match"),
                        "via_consistent": sc_.get("via_consistent"), "governs": sc_.get("governs"),
                        "x1_domain": r.get("x1_domain") or ci["x1_domain"], "x2_domain": ci["x2_domain"],
                        "held_out": r.get("x1_held_out"), "dF": ci["dF"], "dK": ci["dK"],
                        "offmenu": r.get("offmenu_cause"), "finish": r.get("finish_reason"),
                        "ctoks": (r.get("tokens") or {}).get("completion"), "verdict_source": r.get("verdict_source"),
                        "raw": str((d / r["raw_path"]).relative_to(ROOT)) if d and r.get("raw_path") else None}) + "\n")
                    counts[c.id] += 1
        else:
            key = {}
            for cell in T.values():
                key.setdefault(cell["x1"], cell["x1_gold"])
            for x1, rows in D.ctl.items():
                for r in rows:
                    ch = pv.local(r.get("translated_choice"))
                    d = where.get(r["sample_id"])
                    out.write(json.dumps({**base, "arm": "nocase", "fam": "N", "x1": x1, "x2": None, "cell": None,
                        "sample_id": r["sample_id"], "ok": float(r.get("correct") == 1.0),
                        "ok_strict": 0.0 if pv.is_loose(r) else float(r.get("correct") == 1.0), "loose": pv.is_loose(r),
                        "choice": ch, "tgt": key.get(x1), "key": key.get(x1), "ref": refs.get(x1),
                        "x1_domain": r.get("x1_domain"), "held_out": r.get("x1_held_out"),
                        "n_options": r.get("x1_n_options"), "offmenu": r.get("offmenu_cause"),
                        "ctoks": (r.get("tokens") or {}).get("completion"),
                        "raw": str((d / r["raw_path"]).relative_to(ROOT)) if d and r.get("raw_path") else None}) + "\n")
                    counts[c.id] += 1
    out.close()
    chk = {"split": a.split, "copy_target_vs_key_by_family": {f: dict(v) for f, v in check.items()},
           "replies_by_condition": dict(counts), "stored_correct_vs_choice_eq_key_mismatch": dict(mism),
           "distance_join": dict(dist_cov)}
    (OUT / f"load-check-{a.split}.json").write_text(json.dumps(chk, indent=1))
    print(json.dumps(chk, indent=1))


if __name__ == "__main__":
    main()
