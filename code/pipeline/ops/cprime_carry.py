"""C′ carry (2026-12-16; M69 follow-up, R123/R146): give the revised arm's C′ the normal-state fact(s) route (i) added
to its X1, with the SAME id and the SAME text, so the revised-family cells can move to X1@v2.

Why: pairgold's revised builders (`pairgold._with_A`, `revcomp_gold.live_side`) put C′'s judgment on X1's facts and need
C′ to keep X1's fact ids exactly. After M69, X1@v2 has one more fact than C′@v1, so every revised-family cell kept the v1
X1 (M69 `summary.r69.json` kept_v1_pairgold). A C′ is a judgment edit of X1: same F, Q, options, equities and favors,
new weights / W / V / flip conditions (CLAUDE.md, revise operator), so X1's facts are C′'s facts.

For one (X1@v2, C′):
  precondition  C′'s fact ids == X1@v1's fact ids (else listed, not carried)
  carry         append X1@v2's added facts (id, kind, status, text) to C′; link each to the consideration ids X1@v2 linked
                it to (`supports`), when C′ has them (judgment edits keep consideration ids and favors)
  gates         critic on the carried fact in C′ (pipeline.ops.backflip_repair.carried_check: state_fact_critic.v2.md, role
                data_audit; contradiction / leak / judgment / extra / future / verdict_follows / other_items_true); falsity
                gate (verify_conditions.v1.md, role transfer_checker) on C′@new's would_change items: no item true that
                was not already true on C′ before; pairgold (in `cells`): a rebuilt cell whose gold breaks keeps v1.
  save          next free version of C′ (never overwrites), beside the original (store or held bucket); the last
                lineage step (judgment_edit / revcomp) keeps its op and gets a `cprime_carry` record.

    BENCHBOOK_PROVENANCE=results/backflip-repair/provenance-carry-20261216.jsonl PYTHONPATH=code \\
      .venv/bin/python -m pipeline.ops.cprime_carry run --split train|val|test [--workers 8] [--limit N]
Outputs: results/backflip-repair/cprime-carry/{carry.jsonl, versions.jsonl}. Cells: pipeline.ops.backflip_rewrite cells
(tag r69ii = route (i) + route (ii) + this carry).
"""
from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

from .backflip_repair import OUT, append, carried_check, jl, now

OUT3 = OUT / "cprime-carry"
OP = "cprime_carry"


def jobs(store, split: str) -> list[dict]:
    from .backflip_repair_cells import CELL_FILES, DS, _load_cells, _split_of, repaired_all, trace_ok
    vm, oks = repaired_all(), trace_ok()
    out = {}
    srcs = [("full", CELL_FILES["full"]), (f"revised-comp-{split}", DS / f"cells-revised-comp-{split}.json")]
    for name, path in srcs:
        for c in _load_cells(path):
            arm = c.get("arm") or ""
            if not arm.startswith("revised"):
                continue
            x1v2 = vm.get(c["x1"])
            if not x1v2 or x1v2 not in oks or _split_of(store, c) != split:
                continue
            cp = c.get("cprime") or (c.get("chain") or [None, None])[1]
            if not cp:
                continue
            j = out.setdefault((x1v2, cp), {"x1": c["x1"], "x1v2": x1v2, "cprime": cp, "cells": [], "split": split})
            j["cells"].append(c.get("cell"))
    return list(out.values())


def _where(store, sid: str):
    try:
        return store.scenario_path(sid)
    except KeyError:
        for b in ("held/hard", "held/rejected", "transfer-hard", "transfer-rejected"):
            p = store.root / b / f"{sid}.yaml"
            if p.exists():
                return p
    raise KeyError(sid)


def _next_version(store, sid: str) -> str:
    base = sid.rsplit("@", 1)[0]
    p = _where(store, sid)
    dirs = {p.parent, *(store.root / b for b in ("held/hard", "held/rejected"))}
    try:
        dirs.add(store.scenario_path(sid).parent)
    except KeyError:
        pass
    vs = []
    for d in dirs:
        vs += [int(q.stem.rsplit("@v", 1)[1]) for q in d.glob(f"{base}@v*.yaml") if q.stem.rsplit("@v", 1)[1].isdigit()]
    return f"{base}@v{max(vs, default=1) + 1}"


def carry_one(store, j: dict, save: bool = True) -> dict:
    from bench.schema.pipeline import Scenario
    from pipeline.store import write_yaml
    from .backflip_rewrite import falsity_new
    from .checks import case_dict
    from .record import load_any
    from .revgates import falsity_gate
    X1, X2 = store.scenario(j["x1"]), store.scenario(j["x1v2"])
    C = load_any(store, j["cprime"])
    row = {**j, "ts": now()}
    if [f.id for f in C.case.facts] != [f.id for f in X1.case.facts]:
        return dict(row, status="skip", why="C′ fact ids differ from X1@v1's")
    added = X2.lineage.steps[-1]["added"]
    d = C.dump()
    carried = []
    for a in added:
        f = next(x for x in X2.case.facts if x.id == a["fid"])
        if any(x["id"] == f.id for x in d["case"]["facts"]):
            return dict(row, status="skip", why=f"C′ already has an id {f.id}")
        d["case"]["facts"].append({"id": f.id, "kind": f.kind, "status": f.status, "fact": f.fact})
        linked = []
        for k in d["case"]["considerations"]:
            if k["id"] in (a.get("supports") or []):
                k["facts"] = list(k["facts"]) + [f.id]
                linked.append(k["id"])
        d.setdefault("fact_spans", {})[f.id] = list((X2.fact_spans or {}).get(f.id) or [])
        carried.append({"fid": f.id, "fact": f.fact, "linked": linked, "phi": a["phi"]})
    C2 = Scenario.model_validate(d)
    c2 = case_dict(C2)
    cr = carried_check(c2, carried)
    pre = falsity_gate(case_dict(C), lists=("would_change",))
    fg = falsity_new(c2, pre)
    ok = cr["pass"] and fg["pass"] and [f.id for f in C2.case.facts] == [f.id for f in X2.case.facts]
    row.update(carried=carried, critic=cr, falsity=fg, status="pass" if ok else "fail")
    if ok and save:
        nid = _next_version(store, C.id)
        C2.id = C2.case.id = nid
        rec = {"op": OP, "from": C.id, "x1v2": X2.id, "carried": carried, "critic": [x["raw"] for x in cr["items"]],
               "falsity": {"failed": fg.get("failed"), "preexisting": fg.get("preexisting")}, "ts": now(),
               "why": "pairgold's revised builders need C′ to keep X1's fact ids; X1@v2 got a normal-state fact (M69)"}
        C2.lineage.steps[-1]["cprime_carry"] = rec
        C2.tags = sorted(set(C2.tags) | {"repair:backflip-O69", "cprime-carry"})
        for x in carried:
            C2.provenance.fields[f"case.facts.{x['fid']}"] = f"{OP}.{x['fid']}"
        C2.provenance.step(id=f"{OP}", operator=OP, model=None, role="code", prompt_version=None,
                           inputs={"from": C.id, "sha": hashlib.sha256(_where(store, C.id).read_bytes()).hexdigest(), "x1v2": X2.id},
                           params={"critic_role": cr.get("role"), "critic_prompt": cr.get("prompt")}, ts=now(),
                           notes=f"carried {[x['fid'] for x in carried]} from {X2.id} verbatim (same id, same text)")
        src = _where(store, C.id)
        dst = src.parent / f"{nid}.yaml"
        if dst.exists():
            raise RuntimeError(f"{nid} exists already")
        Scenario.model_validate(C2.dump())
        write_yaml(dst, C2.dump())
        row["v_new"] = nid
        append(OUT3 / "versions.jsonl", {"from": C.id, "to": nid, "x1v2": X2.id, "path": str(dst), "ts": now()})
    return row


def carry_map() -> dict[str, str]:
    last = {}
    for r in jl(OUT3 / "versions.jsonl"):
        last[r["from"]] = r["to"]
    return last


def cmd_run(split: str, workers: int, limit: int | None, save: bool):
    from pipeline.store import Store
    store = Store()
    js = jobs(store, split)
    done = {(r["x1v2"], r["cprime"]) for r in jl(OUT3 / "carry.jsonl") if r.get("status") in ("pass", "skip", "fail")}
    todo = [j for j in js if (j["x1v2"], j["cprime"]) not in done][: limit or None]
    print(f"{len(js)} (X1@v2, C′) pairs in {split}; {len(todo)} to do", flush=True)

    def one(j):
        try:
            r = carry_one(store, j, save)
        except Exception as e:                                  # noqa: BLE001
            r = dict(j, status="error", error=f"{type(e).__name__}: {e}"[:400], ts=now())
        append(OUT3 / "carry.jsonl", r)
        print(j["cprime"], r["status"], r.get("v_new") or r.get("why") or r.get("error") or "", flush=True)
        return r
    with ThreadPoolExecutor(workers) as ex:
        rs = list(ex.map(one, todo))
    print(json.dumps(dict(Counter(r["status"] for r in rs))))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("run")
    s.add_argument("--split", default="train")
    s.add_argument("--workers", type=int, default=8)
    s.add_argument("--limit", type=int)
    s.add_argument("--no-save", action="store_true")
    a = ap.parse_args(argv)
    cmd_run(a.split, a.workers, a.limit, not a.no_save)


if __name__ == "__main__":
    main()
