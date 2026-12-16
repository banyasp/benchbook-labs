"""M69 numbers, from the saved outputs of pipeline.ops.backflip_repair (results/backflip-repair/). No LLM.
Every number in M69 is copied from report.json / report.md written here. (Claude, M69 subagent, 2026-12-15.)

    PYTHONPATH=code .venv/bin/python -m eval.analysis.backflip_repair_report [--split train|val|test]

2026-12-16: --split. Every row is filtered to the split's flip parents (the logs now hold val / test rows too); output
report.json for the M69 train call without --split (unchanged), report.<split>.json with --split, plus route (ii) and
the C′ carry when their logs exist. Old version: versions/backflip_repair_report.v1-train-m69.py.
"""
from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "results" / "backflip-repair"


def jl(p: Path) -> list[dict]:
    return [json.loads(l) for l in p.read_text().splitlines() if l.strip()] if p.exists() else []


def latest(rows: list[dict], key: str) -> dict:
    d = {}
    for r in rows:
        d[r[key]] = r
    return d


def wording_check(split: str, limit: float = 1.5) -> dict:
    """Batch-level code check (2026-12-16, main's instruction after Peter's question): the share of assessment-like
    added facts (regex of eval.analysis.backflip_fact_wording) among the CURRENT versions' added facts must be at most
    `limit` x the share among the existing (v1) facts of the same parents. Also the same for the facts as first written
    (all v2-prompt passes), for the before/after."""
    import sys
    sys.path.insert(0, str(ROOT / "code"))
    from eval.analysis.backflip_fact_wording import ASSESS, PAT
    from pipeline.ops.backflip_repair import OP, repaired
    from pipeline.store import Store
    st = Store()
    rep = repaired(split)
    cur, base = [], []
    for p, v in rep.items():
        S = st.scenario(v)
        step = S.lineage.steps[-1]
        if step.get("op") != OP:
            continue
        cur += [a["fact"] for a in step["added"]]
        base += [f.fact for f in st.scenario(p).case.facts]
    firstrows = [(r["P"], y) for r in jl(OUT / "repair.jsonl") if r.get("split") == split and not r.get("redo")
                 and str(r.get("version_prompt", "state_fact.v2.md")).startswith("state_fact.v2") and r.get("v2")
                 for y in r.get("results") or [] if y["status"] == "pass"]
    first = [y["writer"]["fact"] for _, y in firstrows]
    from pipeline.ops.backflip_repair import FINDING_COND_RE, load_units
    us = load_units(split, None)
    cond = lambda p, phi: " ".join([u["target_if"] for u in us if u["P"] == p and u["phi"] == phi][:1]
                                   + [u["back_if"] or "" for u in us if u["P"] == p and u["phi"] == phi])
    hits = [(p, y) for p, y in firstrows if PAT.search(y["writer"]["fact"])]
    decomp = {"assess_like_first_written": len(hits),
              "condition_has_assess_like_word": sum(1 for p, y in hits if PAT.search(cond(p, y["phi"]))),
              "condition_has_finding_word_v3_rule": sum(1 for p, y in hits if FINDING_COND_RE.search(cond(p, y["phi"]))),
              "condition_has_neither (redo set)": sum(1 for p, y in hits if not FINDING_COND_RE.search(cond(p, y["phi"])))}
    sh = lambda xs, rx: (sum(bool(rx.search(t)) for t in xs), len(xs), round(sum(bool(rx.search(t)) for t in xs) / max(len(xs), 1), 4))
    b = sh(base, PAT)
    c = sh(cur, PAT)
    return {"existing_v1_facts": {"assess_like": b[0], "n": b[1], "share": b[2], "assess": sh(base, ASSESS)[0]},
            "added_current": {"assess_like": c[0], "n": c[1], "share": c[2], "assess": sh(cur, ASSESS)[0]},
            "added_first_written_v2": {"assess_like": sh(first, PAT)[0], "n": len(first), "assess": sh(first, ASSESS)[0]},
            "first_written_decomposition": decomp,
            "ratio": round(c[2] / b[2], 3) if b[2] else None, "limit": limit,
            "pass": bool(b[2]) and c[2] <= limit * b[2]}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--split")
    a = ap.parse_args(argv)
    split = a.split or "train"
    units = json.loads((OUT / "units.json").read_text())
    tr = [u for u in units if u["split"] == split]
    kind_of = {u["P"]: u["P_kind"] for u in tr}
    ps = set(kind_of)
    rep = {}
    for r in jl(OUT / "repair.jsonl"):             # same rule as pipeline.ops.backflip_repair.repaired: a v3 redo that
        if str(r.get("version_prompt", "")).startswith("state_fact.v3") and not r.get("v2") and r["P"] in rep:
            continue                                # saved nothing leaves the earlier (gated) version standing
        rep[r["P"]] = r
    R = {"split": split,
         "redo_v3": {"parents": sum(1 for r in jl(OUT / "repair.jsonl") if r.get("redo") and r["P"] in kind_of),
                     "saved": sum(1 for r in jl(OUT / "repair.jsonl") if r.get("redo") and r["P"] in kind_of and r.get("v2"))}, "units_train": {k: {"parents": len({u["P"] for u in tr if u["P_kind"] == k}),
                             "conditions": sum(1 for u in tr if u["P_kind"] == k)} for k in ("anchor", "transfer")}}
    res = {k: Counter() for k in ("anchor", "transfer")}
    att, sup = {k: Counter() for k in ("anchor", "transfer")}, {k: Counter() for k in ("anchor", "transfer")}
    parents = {k: Counter() for k in ("anchor", "transfer")}
    for p, r in rep.items():
        k = kind_of.get(p)
        if k is None:
            continue
        parents[k]["v2_saved" if r.get("v2") else ("error" if r.get("error") else "no_v2")] += 1
        for x in r.get("results", []):
            res[k][x["status"]] += 1
            if x["status"] == "pass":
                att[k][x["attempts"]] += 1
                sup[k][(x.get("writer") or {}).get("source_support")] += 1
    R["repair"] = {k: {"parents": dict(parents[k]), "conditions": dict(res[k]), "attempts_of_pass": dict(sorted(att[k].items())),
                       "source_support_of_pass": dict(sup[k])} for k in res}
    R["withdrawn"] = [r["id"] for r in jl(OUT / "withdrawn.jsonl")]
    reb = [r for r in jl(OUT / "rebase.jsonl") if r["P"] in ps]
    rebl = latest(reb, "xf2")
    R["rebase"] = {"flips_rebased": len(rebl), "realized_repaired_condition": sum(1 for r in rebl.values() if r["replaced"]),
                   "other_item": sum(1 for r in rebl.values() if not r["replaced"]),
                   "facts_carried": sum(len(r["carried"]) for r in rebl.values())}
    pilot_carry = jl(OUT / "rebase.pilot-carry-on.jsonl")
    items = [i for r in pilot_carry for i in ((r.get("carry_check") or {}).get("items") or [])]
    R["pilot_carry_check"] = {"carried_facts": len(items), "flagged": sum(1 for i in items if not i["pass"])}
    ren = {p: r for p, r in latest(jl(OUT / "render.jsonl"), "P").items() if p in ps}
    st = Counter(r.get("status") or ("error" if r.get("error") else r.get("skipped")) for r in ren.values())
    bt = [x for r in ren.values() if r.get("status") == "ok" for x in r.get("backflip_on_trace") or []]
    R["render"] = {"parents": len(ren), "status": dict(st), "reasons": dict(Counter(r.get("reason") for r in ren.values() if r.get("status") != "ok")),
                   "first_try_ok": sum(1 for r in ren.values() if r.get("status") == "ok" and r.get("attempts") == 1),
                   "retried_after_trace_fail": sum(1 for r in ren.values() if r.get("retry_of")),
                   "new_fact_located_in_ok": sum(1 for r in ren.values() if r.get("status") == "ok" and r.get("new_fact_located")),
                   "backflip_on_trace": dict(Counter(str(x.get("holds")) for x in bt)),
                   "rejected": sorted(p for p, r in ren.items() if r.get("status") != "ok"),
                   "trace_fail": sorted({p for p, r in ren.items() if r.get("status") == "ok"
                                         and any(x.get("holds") is not True for x in r.get("backflip_on_trace") or [])})}
    der = {d: r for d, r in latest(jl(OUT / "derive.jsonl"), "D").items() if (r.get("split") or "train") == split}
    R["derive"] = {"served_cases": len(der), "action": dict(Counter(r.get("action") or "error" for r in der.values())),
                   "by_arm_action": {f"{a}|{b}": n for (a, b), n in sorted(Counter((r.get("arm"), r.get("action") or "error") for r in der.values()).items())},
                   "match_status": dict(Counter(m["status"] for r in der.values() for m in r.get("match") or [])),
                   "clash_cases": sorted(d for d, r in der.items() if r.get("clash")),
                   "writer_status": dict(Counter(x.get("status") for r in der.values() for x in r.get("results") or []))}
    aud = jl(OUT / ("audit-after.jsonl" if split == "train" else f"audit-after-{split}.jsonl"))
    lt = jl(OUT / ("audit-live-trace-transfer.jsonl" if split == "train" else f"audit-live-trace-transfer-{split}.jsonl"))
    R["live_trace_transfer"] = {v: dict(Counter(str(r.get("holds")) for r in lt if r["trace"] == v)) for v in ("v1", "v2")}
    up = {(u["xf"], u["back_item"]) for u in tr}
    R["audit_after"] = {"checks": len(aud), "holds": sum(1 for r in aud if r.get("holds")),
                        "fail_class": dict(Counter(r.get("class") for r in aud if r.get("holds") is False)),
                        "errors": sum(1 for r in aud if r.get("holds") is None),
                        "flagged_units_checked": sum(1 for r in aud if (r["xf"], r["item"]) in up),
                        "flagged_units_hold": sum(1 for r in aud if (r["xf"], r["item"]) in up and r.get("holds")),
                        "flagged_units_still_unsupported_positive": sum(1 for r in aud if (r["xf"], r["item"]) in up and r.get("class") == "unsupported_positive")}
    pf = {"train": "provenance.jsonl"}.get(split, "provenance-valtest-20261216.jsonl")
    cost = Counter()
    for r in jl(OUT / pf):
        cost[r.get("stage")] += r.get("cost_usd") or 0
    R["cost_usd_estimate"] = {"file": pf, "note": "val and test share one provenance file" if split != "train" else "",
                              "total": round(sum(cost.values()), 4), "by_stage": {k: round(v, 4) for k, v in cost.most_common()}}
    D = ROOT / "data/datasets/pairs-v1/backflip-repair"
    cs = D / ("summary.r69.json" if split == "train" else f"summary.r69.{split}.json")
    R["cells"] = json.loads(cs.read_text()) if cs.exists() else None
    r2 = OUT / "route2"
    rw = latest([dict(r, unit=f"{r['xf']}|{r['item']}") for r in jl(r2 / "rewrite.jsonl") if r.get("split") == split], "unit")
    if rw:
        R["route_ii"] = {"units": len(rw), "status": dict(Counter(r["status"] for r in rw.values())),
                         "by_route_i": {f"{a}|{b}": n for (a, b), n in Counter((r.get("route_i"), r["status"]) for r in rw.values()).items()},
                         "attempts_of_pass": dict(Counter(r["result"].get("attempts") for r in rw.values() if r["status"] == "pass")),
                         "versions_saved": sum(len(r.get("saved") or []) for r in rw.values()),
                         "descendants_rewritten": sum(len(r.get("saved") or []) - 1 for r in rw.values() if r.get("saved")),
                         "descendants_not_verbatim": sum(1 for r in rw.values() if r["status"] == "pass" for d in r.get("descendants") or [] if not d["verbatim"]),
                         "pass": sorted(r["xf"] for r in rw.values() if r["status"] == "pass")}
        cost2 = Counter()
        for r in jl(OUT / "provenance-route2-20261216.jsonl"):
            cost2[r.get("stage")] += r.get("cost_usd") or 0
        R["route_ii"]["cost_usd_estimate_all_splits_and_carry"] = round(sum(cost2.values()), 4)
    cc = [r for r in jl(OUT / "cprime-carry" / "carry.jsonl") if r.get("split") == split]
    if cc:
        R["cprime_carry"] = {"pairs": len(cc), "status": dict(Counter(r["status"] for r in cc)),
                             "skip_why": dict(Counter(r.get("why") for r in cc if r["status"] == "skip")),
                             "fail_critic": sum(1 for r in cc if r["status"] == "fail" and not (r.get("critic") or {}).get("pass")),
                             "fail_falsity": sum(1 for r in cc if r["status"] == "fail" and not (r.get("falsity") or {}).get("pass"))}
    c2 = D / f"summary.r69ii.{split}.json"
    R["cells_r69ii"] = json.loads(c2.read_text()) if c2.exists() else None
    R["wording_check"] = wording_check(split)
    from pipeline.store import Store
    st, nf, ch = Store(), 0, 0
    for r in jl(OUT / "repair.jsonl"):
        if r.get("redo") and r["P"] in kind_of and r.get("v2"):
            new = {x["phi"]: x["fact"] for x in st.scenario(r["v2"]).lineage.steps[-1]["added"]}
            old = {x["phi"]: x["fact"] for x in st.scenario(r["redo_of"]).lineage.steps[-1]["added"]}
            nf += len(new)
            ch += sum(1 for k in new if new[k] != old.get(k))
    R["redo_v3"].update(facts_in_saved=nf, facts_changed=ch,
                        not_saved=[(r["P"], r.get("not_saved")) for r in jl(OUT / "repair.jsonl")
                                   if r.get("redo") and r["P"] in kind_of and not r.get("v2")])
    (OUT / ("report.json" if a.split is None else f"report.{split}.json")).write_text(json.dumps(R, indent=1, ensure_ascii=False))
    print(json.dumps(R, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
