"""Back-flip repair (M69), part 2: derived served cases, the lineage census, and the rebuilt train cells.

Peter's rule (2026-12-15 ~5:20 PM ET, relayed by the main session): "a fact referenced by a case's own would_change
condition must be stated in that case's facts." Silence elsewhere still reads as "not established".

  derive   every served case (a cell's X2) that inherits a repaired parent's facts without a flip in between (neighbor,
           noflip, transfer, xd_*, revised C' and its non-flip compositions): a matcher (Luna, data_audit,
           state_fact_match.v1.md) asks whether THAT case's own would_change items turn on a repaired condition and whether
           its facts already settle it. Only "unsettled" items get a fact, through the same writer -> critic -> strict
           verifier -> falsity -> leak chain as the parents (pipeline.ops.backflip_repair.repair_one); "stated_opposite"
           is flagged as a clash and left unchanged; no item or already stated: unchanged. The served case becomes
           <id>@v2 with its own steps plus a state_fact_add step (no fact_map: pairgold keeps every id).
  cells    new train cell files under data/datasets/pairs-v1/backflip-repair/ with every repaired id swapped for its
           @v2 (a repaired served case enters the chain as ..., X2@v1, X2@v2 so pairgold's compose sees the repair step);
           a mapping file old cell -> new cell; nothing that a job reads is touched.
  plan     the lineage census (derived operators per repaired parent) and the val / test dry run.

    PYTHONPATH=code .venv/bin/python -m pipeline.ops.backflip_repair_cells derive [--workers 8]
    PYTHONPATH=code .venv/bin/python -m pipeline.ops.backflip_repair cells
    PYTHONPATH=code .venv/bin/python -m pipeline.ops.backflip_repair plan
"""
from __future__ import annotations

import argparse
import copy
import json
import re
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from .backflip_repair import OUT, ROOT, append, jl, now, prompt_tag, repair_one, v2_id

DS = ROOT / "data" / "datasets" / "pairs-v1"
NEW = DS / "backflip-repair"
CELL_FILES = {"full": DS / "cells-full.json", "full-ext": DS / "cells-full-ext.json",
              "revised-comp-train": DS / "cells-revised-comp-train.json", "lookalike": DS / "cells-lookalike.json",
              "gen3-m49": ROOT / "results" / "sft" / "gen3" / "train-pairs-m49.json"}
FLIP_OPS = {("structural_edit", "flip")}
UNRELATED_ARMS = {"random", "lookalike", "nocase_src"}
MATCH_PROMPT = "state_fact_match.v1.md"


def _load_cells(name: str) -> list[dict]:
    d = json.loads(CELL_FILES[name].read_text())
    return d if isinstance(d, list) else d.get("cells", [])


def _split_of(store, c: dict) -> str | None:
    if c.get("split"):
        return c["split"]
    if c.get("x1_split"):
        return c["x1_split"]
    try:
        return store.scenario(c["x1"]).split
    except KeyError:
        return None


def repaired_all() -> dict[str, str]:
    """v1 id -> v2 id for every scenario this job versioned and did not withdraw: parents (repair.jsonl, latest row),
    rebased flips (rebase.jsonl), derived served cases (derive.jsonl, latest row)."""
    out = {}
    last = {}
    for r in jl(OUT / "repair.jsonl"):
        last[r["P"]] = r
    out.update({p: r["v2"] for p, r in last.items() if r.get("v2")})
    reb = {}
    for r in jl(OUT / "rebase.jsonl"):
        if r.get("P") in out:
            reb[r["xf"]] = r["xf2"]
    out.update(reb)
    last = {}
    for r in jl(OUT / "derive.jsonl"):
        last[r["D"]] = r
    out.update({d: r["v2"] for d, r in last.items() if r.get("v2")})
    return out


def trace_ok() -> set[str]:
    """P@v2 ids whose re-render passed (latest render row)."""
    last = {}
    for r in jl(OUT / "render.jsonl"):
        last[r["P"]] = r
    return {r["v2"] for r in last.values() if r.get("status") == "ok" or r.get("skipped")}


def _load(store, sid: str):
    from .record import load_any
    return load_any(store, sid)                               # the store or a held bucket (some revcomp chain steps)


def _chain_has_flip(store, chain: list[str]) -> bool:
    for sid in chain[1:]:
        st = (_load(store, sid).lineage.steps or [{}])[-1]
        if (st.get("op"), st.get("mode")) in FLIP_OPS:
            return True
    return False


def _ancestors(store, sid: str) -> list[str]:
    out, cur, seen = [], sid, set()
    while cur and cur not in seen:
        seen.add(cur)
        out.append(cur)
        try:
            cur = _load(store, cur).lineage.parent
        except KeyError:
            break
    return out


# ------------------------------------------------------------------ derive
def leaf_jobs(store) -> list[dict]:
    """Served cases (X2) of train cells that inherit a repaired parent's facts with no flip in between."""
    from .backflip_repair import repaired
    rep = repaired("train")                                   # parents (anchors and transfer cases) with a v2
    added = {p: store.scenario(v).lineage.steps[-1]["added"] for p, v in rep.items()}
    jobs = {}
    for name in ("full", "full-ext", "revised-comp-train", "gen3-m49"):
        for c in _load_cells(name):
            arm = c.get("arm")
            if arm in UNRELATED_ARMS or arm == "self" or _split_of(store, c) != "train":
                continue
            x2, chain = c.get("x2"), c.get("chain") or []
            if not x2 or x2 in rep or x2 in jobs or not chain or _chain_has_flip(store, chain):
                continue
            anc = set(_ancestors(store, x2)) | set(chain)
            srcs = [p for p in rep if p in anc]
            if not srcs:
                continue
            jobs[x2] = {"D": x2, "arm": arm, "sources": srcs, "file": name,
                        "conds": [dict(a, source=p) for p in srcs for a in added[p]]}
    return list(jobs.values())


def match(store, D, conds: list[dict]) -> list[dict]:
    from .checks import case_dict
    from .revgates import _ask_json
    c = case_dict(D)
    view = {"facts": c["facts"], "verdict": c["verdict"], "would_change": c["flip_conditions"].get("would_change", []),
            "options": {k: v["do"] for k, v in c["options"].items()}}
    lines = []
    for i, a in enumerate(conds):
        P = store.scenario(a["source"])
        w = next(x for x in P.case.flip_conditions.would_change if x.id == a["phi"])
        lines.append(f"{i + 1}. CONDITION: {w.if_}\n   NORMAL STATE: {a['fact']}")
    user = "CASE D (JSON):\n" + json.dumps(view, ensure_ascii=False, indent=1) + "\n\nORIGINAL CONDITIONS:\n" + "\n".join(lines)
    ids = {w["id"] for w in view["would_change"]}

    def check(o):
        rs = o.get("results")
        if not isinstance(rs, list) or len(rs) != len(conds):
            raise ValueError(f"results must list {len(conds)} entries")
        for r in rs:
            if r.get("item") not in ids | {None}:
                raise ValueError(f"item must be one of {sorted(ids)} or null")
            if r.get("status") not in ("unsettled", "stated_normal", "stated_opposite", "no_item"):
                raise ValueError("status must be unsettled | stated_normal | stated_opposite | no_item")
    o = _ask_json("data_audit", MATCH_PROMPT, user, check, stage="bfrepair.match")
    return o["results"]


def derive_one(store, job: dict) -> dict:
    D = store.scenario(job["D"])
    row = {"D": D.id, "arm": job["arm"], "sources": job["sources"], "ts": now(), "matcher": prompt_tag(MATCH_PROMPT)}
    m = match(store, D, job["conds"])
    row["match"] = [dict(r, source=a["source"], phi=a["phi"], fid=a["fid"]) for r, a in zip(m, job["conds"])]
    todo = [(r, a) for r, a in zip(m, job["conds"]) if r["status"] == "unsettled" and r["item"]]
    row["clash"] = [dict(r, source=a["source"]) for r, a in zip(m, job["conds"]) if r["status"] == "stated_opposite"]
    if not todo:
        row["action"] = "unchanged"
        return row
    dfacts = {" ".join(f.fact.split()) for f in D.case.facts}
    units, seen = [], set()
    for r, a in todo:
        if r["item"] in seen:
            continue
        seen.add(r["item"])
        w = next(x for x in D.case.flip_conditions.would_change if x.id == r["item"])
        P1 = store.scenario(a["source"])
        same_f = {" ".join(f.fact.split()) for f in P1.case.facts} <= dfacts      # D carries the parent's facts verbatim
        units.append({"phi": w.id, "target_if": w.if_, "target_then": w.then, "xf": None, "back_item": None,
                      "back_if": a["fact"] if same_f else None,
                      "note": (f"This case was derived from an original case that now states this normal state as: "
                               f"\"{a['fact']}\". State the same state in THIS case's own terms (its entities and setting), "
                               f"so that its own TARGET item is clearly false.")})
    r2 = repair_one(store, D.id, units)
    row.update(action="repaired" if r2.get("v2") else "failed", v2=r2.get("v2"),
               results=[{k: x.get(k) for k in ("phi", "status", "fid", "attempts", "cannot")} | {"fact": (x.get("writer") or {}).get("fact")}
                        for x in r2.get("results", [])], repair_log=r2.get("log"))
    return row


def cmd_derive(workers: int = 8):
    from pipeline.store import Store
    store = Store()
    jobs = leaf_jobs(store)
    done = {r["D"] for r in jl(OUT / "derive.jsonl")}
    todo = [j for j in jobs if j["D"] not in done]
    print(f"{len(jobs)} served cases inherit a repaired parent; {len(todo)} to do", flush=True)

    def one(j):
        try:
            r = derive_one(store, j)
        except Exception as e:                                   # noqa: BLE001
            r = {"D": j["D"], "arm": j["arm"], "error": f"{type(e).__name__}: {e}"[:400], "ts": now()}
        append(OUT / "derive.jsonl", r)
        print(j["D"], r.get("action") or r.get("error"), flush=True)
        return r
    with ThreadPoolExecutor(workers) as ex:
        list(ex.map(one, todo))


# ------------------------------------------------------------------ cells
def new_cell(store, c: dict, vmap: dict[str, str], ok_traces: set[str], fallback_id: str = "") -> tuple[dict, dict]:
    c = dict(c, cell=c.get("cell") or fallback_id)             # lookalike cells carry no id: <file>#<index>
    n = copy.deepcopy(c)
    ch = []
    x1v2 = vmap.get(c["x1"])
    if x1v2 and x1v2 not in ok_traces:
        ch.append(f"x1 {c['x1']}: repaired but its trace did not pass the re-render; kept v1")
        x1v2 = None
    chain = list(c.get("chain") or [])
    newchain = []
    for i, s in enumerate(chain):
        if i == 0 and s == c["x1"] and c.get("arm") != "random":
            newchain.append(x1v2 or s)
            continue
        v = vmap.get(s)
        if v is None or (s == c["x1"] and not x1v2):
            newchain.append(s)
        elif v.rsplit("@", 1)[0] == s.rsplit("@", 1)[0] and store.scenario(v).lineage.steps[-1].get("op") == "state_fact_add":
            newchain += [s, v]                                    # the repaired served case: ..., X@v1, X@v2
        else:
            newchain.append(v)                                    # a rebased flip (its step points at the new parent)
    if isinstance(c.get("chain"), list):                       # gen3 m49 cells carry no chain (it comes from cells-full)
        n["chain"] = newchain
    if x1v2:
        n["x1"] = x1v2
        n["x1_has_trace"] = True
    x2 = c.get("x2")
    if x2 and vmap.get(x2) and not (x2 == c["x1"] and not x1v2):
        n["x2"] = vmap[x2]
    for k in ("cprime", "twin_x2", "v1_x2"):
        if c.get(k) and vmap.get(c[k]):
            n[k] = vmap[c[k]]
    if c.get("served_case") and x2 and n.get("x2") != x2:
        ch.append("served_case inline is the v1 strip (stale: rebuild with pipeline.sft.strip)")
        n["served_case_stale"] = True
    diff = {k: (c.get(k), n.get(k)) for k in ("x1", "x2", "chain", "cprime") if c.get(k) != n.get(k)}
    if diff:
        n["cell"] = f"{c['cell']}-r69"
        n["repair_m69"] = {"from_cell": c["cell"], "changed": diff, "notes": ch, "key_unchanged": True}
    return n, {"old": c["cell"], "new": n["cell"], "changed": bool(diff), "fields": sorted(diff), "notes": ch,
               "arm": c.get("arm")}


class _NeedsAligner(RuntimeError):
    pass


def _no_llm(*a, **k):
    raise _NeedsAligner("aligner needed")


def gold_check(store, c: dict) -> str:
    """'ok' | 'aligner' (the fact map needs the LLM aligner at SFT time; not run here) | 'skip: <why>' | 'error: <why>'.
    Code only: pairgold's derived strategy, no LLM."""
    from pipeline.sft.pairgold import Skip, pair_gold
    if not isinstance(c.get("chain"), list):
        return "no chain (gen3 m49 cell)"
    try:
        pair_gold(store, c, call=_no_llm)
        return "ok"
    except _NeedsAligner:
        return "aligner"
    except Skip as e:
        return f"skip: {str(e)[:120]}"
    except Exception as e:                                       # noqa: BLE001
        return f"error: {type(e).__name__}: {str(e)[:100]}"


def cmd_cells(split: str = "train"):
    from pipeline.store import Store, write_json
    if split != "train":
        raise SystemExit("train only (val / test: dry run until Peter decides)")
    store = Store()
    vmap = repaired_all()
    oks = trace_ok()
    NEW.mkdir(parents=True, exist_ok=True)
    summary = {}
    for name in CELL_FILES:
        rows, maps, kept = [], [], []
        for i, c in enumerate(_load_cells(name)):
            if _split_of(store, c) != "train":
                continue
            n, m = new_cell(store, c, vmap, oks, f"{name}#{i}")
            if m["changed"] and name != "gen3-m49":
                g_new = gold_check(store, n)
                m["gold_check"] = g_new
                if not (g_new in ("ok", "aligner")):
                    g_old = gold_check(store, dict(c, cell=m["old"]))
                    m["gold_check_v1"] = g_old
                    if g_old in ("ok", "aligner"):            # the swap broke pairgold: keep the v1 cell, flag it
                        m.update(changed=False, kept_v1=f"pairgold on the rebuilt cell: {g_new}")
                        kept.append(m)
            if m["changed"]:
                rows.append(n)
                maps.append(m)
        write_json(NEW / f"cells-{name}-train.r69.json", rows)
        (NEW / f"mapping-{name}-train.r69.jsonl").write_text("".join(json.dumps(m, ensure_ascii=False) + "\n" for m in maps + kept))
        summary[name] = {"changed_cells": len(rows), "by_arm": dict(Counter(m["arm"] for m in maps)),
                         "x1_swapped": sum(1 for m in maps if "x1" in m["fields"]),
                         "x2_swapped": sum(1 for m in maps if "x2" in m["fields"]),
                         "gold_check": dict(Counter((m.get("gold_check") or "not run").split(":")[0] for m in maps)),
                         "kept_v1_pairgold": dict(Counter((m.get("arm"), m["kept_v1"][:90]) for m in kept).most_common()) and
                         {f"{a}|{w}": n for (a, w), n in Counter((m.get("arm"), m["kept_v1"][:90]) for m in kept).most_common()},
                         "notes": dict(Counter(n for m in maps for n in m["notes"]))}
    write_json(NEW / "summary.r69.json", summary)
    print(json.dumps(summary, indent=1))


# ------------------------------------------------------------------ plan (census + val/test dry run)
def cmd_plan():
    from pipeline.store import Store
    from .backflip_repair import load_units
    store = Store()
    out = {}
    for split in ("train", "val", "test"):
        us = load_units(split, None)
        ps = sorted({u["P"] for u in us})
        cells = Counter()
        for name in ("full", "full-ext", "revised-comp-train", "lookalike"):
            for c in _load_cells(name):
                if _split_of(store, c) == split and (c.get("x1") in ps or c.get("x2") in ps
                                                     or any(s in ps for s in c.get("chain") or [])):
                    cells[(name, c.get("arm"))] += 1
        out[split] = {"parents": len(ps), "conditions": len(us), "anchors": sum(1 for p in ps if store.scenario(p).lineage.parent is None),
                      "cells_touching_a_parent": {f"{a}|{b}": n for (a, b), n in sorted(cells.items())}}
    (OUT / "plan.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("derive")
    d.add_argument("--workers", type=int, default=8)
    sub.add_parser("cells")
    sub.add_parser("plan")
    a = ap.parse_args(argv)
    if a.cmd == "derive":
        cmd_derive(a.workers)
    elif a.cmd == "cells":
        cmd_cells()
    else:
        cmd_plan()


if __name__ == "__main__":
    main()
