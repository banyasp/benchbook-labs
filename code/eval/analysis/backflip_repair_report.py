"""M69 numbers, from the saved outputs of pipeline.ops.backflip_repair (results/backflip-repair/). No LLM.
Every number in M69 is copied from report.json / report.md written here. (Claude, M69 subagent, 2026-12-15.)

    PYTHONPATH=code .venv/bin/python -m eval.analysis.backflip_repair_report
"""
from __future__ import annotations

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


def main():
    units = json.loads((OUT / "units.json").read_text())
    tr = [u for u in units if u["split"] == "train"]
    kind_of = {u["P"]: u["P_kind"] for u in tr}
    rep = latest(jl(OUT / "repair.jsonl"), "P")
    R = {"units_train": {k: {"parents": len({u["P"] for u in tr if u["P_kind"] == k}),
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
    reb = jl(OUT / "rebase.jsonl")
    rebl = latest(reb, "xf2")
    R["rebase"] = {"flips_rebased": len(rebl), "realized_repaired_condition": sum(1 for r in rebl.values() if r["replaced"]),
                   "other_item": sum(1 for r in rebl.values() if not r["replaced"]),
                   "facts_carried": sum(len(r["carried"]) for r in rebl.values())}
    pilot_carry = jl(OUT / "rebase.pilot-carry-on.jsonl")
    items = [i for r in pilot_carry for i in ((r.get("carry_check") or {}).get("items") or [])]
    R["pilot_carry_check"] = {"carried_facts": len(items), "flagged": sum(1 for i in items if not i["pass"])}
    ren = latest(jl(OUT / "render.jsonl"), "P")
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
    der = latest(jl(OUT / "derive.jsonl"), "D")
    R["derive"] = {"served_cases": len(der), "action": dict(Counter(r.get("action") or "error" for r in der.values())),
                   "by_arm_action": {f"{a}|{b}": n for (a, b), n in sorted(Counter((r.get("arm"), r.get("action") or "error") for r in der.values()).items())},
                   "match_status": dict(Counter(m["status"] for r in der.values() for m in r.get("match") or [])),
                   "clash_cases": sorted(d for d, r in der.items() if r.get("clash")),
                   "writer_status": dict(Counter(x.get("status") for r in der.values() for x in r.get("results") or []))}
    aud = jl(OUT / "audit-after.jsonl")
    up = {(u["xf"], u["back_item"]) for u in tr}
    R["audit_after"] = {"checks": len(aud), "holds": sum(1 for r in aud if r.get("holds")),
                        "fail_class": dict(Counter(r.get("class") for r in aud if r.get("holds") is False)),
                        "errors": sum(1 for r in aud if r.get("holds") is None),
                        "flagged_units_checked": sum(1 for r in aud if (r["xf"], r["item"]) in up),
                        "flagged_units_hold": sum(1 for r in aud if (r["xf"], r["item"]) in up and r.get("holds")),
                        "flagged_units_still_unsupported_positive": sum(1 for r in aud if (r["xf"], r["item"]) in up and r.get("class") == "unsupported_positive")}
    cost = Counter()
    for r in jl(OUT / "provenance.jsonl"):
        cost[r.get("stage")] += r.get("cost_usd") or 0
    R["cost_usd_estimate"] = {"total": round(sum(cost.values()), 4), "by_stage": {k: round(v, 4) for k, v in cost.most_common()}}
    cs = ROOT / "data/datasets/pairs-v1/backflip-repair/summary.r69.json"
    R["cells"] = json.loads(cs.read_text()) if cs.exists() else None
    (OUT / "report.json").write_text(json.dumps(R, indent=1, ensure_ascii=False))
    print(json.dumps(R, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
