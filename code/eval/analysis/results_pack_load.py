"""Flat per-reply table for one model and split, for the results pack (Claude subagent, 2026-12-18). Generalises
eval.analysis.granite_findings_load (M86) to every model; adds parse-path fields.

    PYTHONPATH=code .venv/bin/python -m eval.analysis.results_pack_load --model qwen --split test
        -> results/pairs-v1/analysis/results-pack/replies-<model>-<split>.jsonl   (one row per scored reply; data, NOT committed)
           results/pairs-v1/analysis/results-pack/load-check-<model>-<split>.json

TEST: reads the scored test replies through paper_val's own loaders (targets, load_cond, target_of, ok rules, the 2n cell
files, the revert-refill guard), never re-runs or writes the declared analysis. Every test number built from these rows is
POST-HOC EXPLORATORY. Olmo and API test runs are never opened (the brief); Llama test is opened only after its declared
analysis JSON exists. Run each (model, split) in its own process: paper_val.configure() sets module globals.

Per with-case reply (as granite_findings_load) plus: `parse` (direct / reasoning_block / fallback_unparsed /
fallback_omitted (= loosened) / none), `vparse` (the verdict document's parse status), `cf_rule`, `cf_accepted`,
`x1_family`, `x2_family`, `x1_split`, `finish`, `chance` (1 / X1's option count).
"""
from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path

from eval.analysis import paper_val as pv
from eval.analysis import results_pack_common as rc

ROOT = rc.ROOT
FAMOF = {a: f for a, _, f in pv.RELS}


def parse_class(r):
    """How the reply's choice was placed (scorer v5.3 fields; eval.analysis.choice_path_audit has the taxonomy)."""
    cf = r.get("course_fallback") or {}
    if pv.local(r.get("translated_choice")) is None:
        return "none"
    if cf.get("accepted"):
        return "fallback_omitted" if cf.get("rule") == "omitted" else "fallback_unparsed"
    if r.get("verdict_source") == "reasoning_block":
        return "reasoning_block"
    return "direct"


def conditions(model, split):
    need = set()
    for k, code, lab, cc, nc, ad in rc.cands(model, split):
        need |= {cc, nc}
    need.add(rc.baseline(model, split)[0])
    if split == "test":
        if model == "olmo":
            raise SystemExit("Olmo test is not read (brief: its refills are queued)")
        if not rc.DECLARED[model].exists():
            raise SystemExit(f"{model}: declared test analysis not there yet ({rc.DECLARED[model]})")
        allc = {"granite": pv.test_conditions, "qwen": pv.qwen_test_conditions, "llama": pv.llama_test_conditions}[model]()
        bid = rc.baseline(model, split)[0]
        if bid not in {c.id for c in allc} and model in rc.TEST_E0_RUNS:   # amendment 2r, post-hoc (not in the declared read)
            allc.append(pv.Cond(bid, model, "P0", "C0", "T0", "E0", f"base {model}, box, no case, no equities (2r)",
                                [(rc.TEST_E0_RUNS[model], "r69h")]))
    else:
        allc = pv.conditions()
    got = [c for c in allc if c.id in need]
    missing = need - {c.id for c in got}
    return got, sorted(missing)


def sample_dirs(cond):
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


def cell_info(split, T):
    """Per target cell: copy target (served case's verdict in X1's options), option count, domains, distances. Cached per
    split (model independent)."""
    f = rc.DATA / f"cellinfo-{split}.json"
    if f.exists():
        raw = json.load(open(f))
        return {tuple(k.split("||")): v for k, v in raw.items()}
    from pipeline.store import Store
    from pipeline.ops.revcomp import option_map_chain
    store = Store()
    dist = {r["cell"]: r for r in map(json.loads, open(ROOT / f"results/distance/{split}/distance.jsonl"))}
    sc, served_files = {}, {}

    def scen(x):
        if x not in sc:
            sc[x] = store.scenario(x)
        return sc[x]

    def served(ref):
        fn, key = ref.split("#", 1)
        if fn not in served_files:
            served_files[fn] = json.load(open(ROOT / fn))
        return served_files[fn][key]

    out = {}
    for k, cell in T.items():
        arm, x1, x2 = k
        X1 = scen(x1)
        opts = list(X1.case.options)
        lens = {o: len(X1.case.options[o].do) for o in opts}
        cp = None
        if arm != "random":
            try:
                om = option_map_chain(X1, scen(x2))
                inv = {v: u for u, v in om.items()}
                v2 = served(cell["served_case"])["verdict"]["choice"] if cell.get("served_case") else scen(x2).case.verdict.choice
                cp = inv.get(v2)
            except Exception:                                   # noqa: BLE001
                cp = None
        try:
            x2dom = getattr(scen(x2), "domain", None)
        except Exception:                                       # noqa: BLE001
            x2dom = None
        dd = dist.get(cell["cell"])
        out[k] = {"copy_tgt": cp, "n_options": len(opts), "opts": opts, "longest": max(lens, key=lens.get),
                  "x1_domain": getattr(X1, "domain", None), "x2_domain": x2dom,
                  "dF": dd.get("dF") if dd else None, "dK": dd.get("dK") if dd else None}
    rc.DATA.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps({"||".join(k): v for k, v in out.items()}))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", choices=list(rc.PRE), required=True)
    ap.add_argument("--split", choices=["val", "test"], required=True)
    a = ap.parse_args()
    pv.configure(a.split, model=("granite" if a.split == "val" else a.model))
    assert "eval-test" not in str(rc.DATA)
    rc.DATA.mkdir(parents=True, exist_ok=True)
    conds, missing = conditions(a.model, a.split)
    T, changed, ctl_x1 = pv.targets()
    cellinfo = cell_info(a.split, T)
    refs = pv.load_refs(a.model)
    out = open(rc.DATA / f"replies-{a.model}-{a.split}.jsonl", "w")
    counts, mism, parse = Counter(), Counter(), defaultdict(Counter)
    for c in conds:
        D = pv.load_cond(c, T, changed, ctl_x1)
        where = sample_dirs(c)
        base = {"model": a.model, "split": a.split, "cond": c.id, "P": c.P, "C": c.C, "T": c.T, "E": c.E,
                "partial": bool(D.runs_missing)}
        if c.C == "C1":
            for k, rows in D.case.items():
                cell = T[k]
                tgt = pv.target_of(cell, refs)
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
                        if not pv.is_loose(r) and ok != pv.ok_reply(r, tgt):
                            mism[c.id] += 1
                    opts = ci["opts"]
                    sc_ = r.get("scores") or {}
                    cf = r.get("course_fallback") or {}
                    d = where.get(r["sample_id"])
                    pc = parse_class(r)
                    parse[c.id][pc] += 1
                    out.write(json.dumps({**base, "arm": cell["arm"], "fam": FAMOF[cell["arm"]], "x1": k[1], "x2": k[2],
                        "cell": cell["cell"], "sample_id": r["sample_id"], "ok": ok, "ok_strict": oks,
                        "loose": pv.is_loose(r), "parse": pc, "vparse": (r.get("parse_status") or {}).get("verdict"),
                        "cf_rule": cf.get("rule"), "cf_accepted": cf.get("accepted"),
                        "choice": ch, "tgt": tgt, "key": cell["key"], "copy_tgt": ci["copy_tgt"],
                        "n_options": ci["n_options"], "chance": 1.0 / ci["n_options"],
                        "tgt_pos": (opts.index(tgt) + 1) if tgt in opts else None,
                        "choice_pos": (opts.index(ch) + 1) if ch in opts else None,
                        "tgt_longest": tgt == ci["longest"], "choice_longest": (ch == ci["longest"]) if ch else None,
                        "relation": r.get("model_relation"), "via_match": sc_.get("via_match"),
                        "via_consistent": sc_.get("via_consistent"), "governs": sc_.get("governs"),
                        "x1_domain": r.get("x1_domain") or ci["x1_domain"], "x2_domain": ci["x2_domain"],
                        "x1_family": r.get("x1_family"), "x2_family": r.get("x2_family"), "x1_split": r.get("x1_split"),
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
                    cf = r.get("course_fallback") or {}
                    pc = parse_class(r)
                    parse[c.id][pc] += 1
                    out.write(json.dumps({**base, "arm": "nocase", "fam": "N", "x1": x1, "x2": None, "cell": None,
                        "sample_id": r["sample_id"], "ok": float(r.get("correct") == 1.0),
                        "ok_strict": 0.0 if pv.is_loose(r) else float(r.get("correct") == 1.0), "loose": pv.is_loose(r),
                        "parse": pc, "vparse": (r.get("parse_status") or {}).get("verdict"),
                        "cf_rule": cf.get("rule"), "cf_accepted": cf.get("accepted"),
                        "choice": ch, "tgt": key.get(x1), "key": key.get(x1), "ref": refs.get(x1),
                        "x1_domain": r.get("x1_domain"), "x1_family": r.get("x1_family"), "x1_split": r.get("x1_split"),
                        "held_out": r.get("x1_held_out"), "n_options": r.get("x1_n_options"),
                        "chance": (1.0 / r["x1_n_options"]) if r.get("x1_n_options") else None,
                        "offmenu": r.get("offmenu_cause"), "finish": r.get("finish_reason"),
                        "ctoks": (r.get("tokens") or {}).get("completion"),
                        "raw": str((d / r["raw_path"]).relative_to(ROOT)) if d and r.get("raw_path") else None}) + "\n")
                    counts[c.id] += 1
    out.close()
    chk = {"model": a.model, "split": a.split, "conditions": [c.id for c in conds], "conditions_missing": missing,
           "replies_by_condition": dict(counts), "parse_by_condition": {k: dict(v) for k, v in parse.items()},
           "stored_correct_vs_choice_eq_key_mismatch": dict(mism)}
    (rc.DATA / f"load-check-{a.model}-{a.split}.json").write_text(json.dumps(chk, indent=1))
    print(json.dumps(chk, indent=1))


if __name__ == "__main__":
    main()
