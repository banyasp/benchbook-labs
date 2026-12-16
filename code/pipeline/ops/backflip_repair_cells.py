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

    PYTHONPATH=code .venv/bin/python -m pipeline.ops.backflip_repair_cells derive [--split train|val|test] [--workers 8]
    PYTHONPATH=code .venv/bin/python -m pipeline.ops.backflip_repair cells [--split train|val|test]
    PYTHONPATH=code .venv/bin/python -m pipeline.ops.backflip_repair plan

2026-12-16 (val / test, Peter's standing rule: reversible work proceeds, new versions only): `derive` and `cells` take a
split. Per split two kinds of output, both under data/datasets/pairs-v1/backflip-repair/:
  - the pairs-v1 source files (full, full-ext, lookalike, revised-comp-<split>): CHANGED cells only, as for train
    (cells-<name>-<split>.r69.json + mapping-<name>-<split>.r69.jsonl);
  - the eval cell files a run reads (val: results/pairs-v1/eval-val/cells-val-{m48,revcomp,styleswap,gen2dist,
    followsarms}.json; test: data/datasets/pairs-v1/cells-test-{m49,random-m48,gen2dist}.json): COMPLETE files, every
    cell kept, changed ones swapped and renamed <cell>-r69 (<stem>.r69.json + mapping-<stem>.r69.jsonl).
A cell with an inline `served_case` (gen2dist: distinguished / hardneg) swaps only its X1 (trace); the served case stays
the v1 strip it was built from (noted in the cell). Summary per split: summary.r69.<split>.json (train keeps
summary.r69.json). Old version of this file: versions/backflip_repair_cells.v1-train-only-m69.py.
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
EVAL_VAL = ROOT / "results" / "pairs-v1" / "eval-val"
SPLIT_FILES = {   # name -> (path, complete): complete files keep every cell of the split (eval inputs)
    "train": {k: (v, False) for k, v in CELL_FILES.items()},
    "val": {"full": (CELL_FILES["full"], False), "full-ext": (CELL_FILES["full-ext"], False),
            "lookalike": (CELL_FILES["lookalike"], False), "revised-comp-val": (DS / "cells-revised-comp-val.json", False),
            **{f"cells-val-{k}": (EVAL_VAL / f"cells-val-{k}.json", True)
               for k in ("m48", "revcomp", "styleswap", "gen2dist", "followsarms")}},
    "test": {"full": (CELL_FILES["full"], False), "full-ext": (CELL_FILES["full-ext"], False),
             "revised-comp-test": (DS / "cells-revised-comp-test.json", False),
             **{f"cells-test-{k}": (DS / f"cells-test-{k}.json", True) for k in ("m49", "random-m48", "gen2dist")}},
}
FLIP_OPS = {("structural_edit", "flip")}
UNRELATED_ARMS = {"random", "lookalike", "nocase_src"}
MATCH_PROMPT = "state_fact_match.v1.md"


def _load_cells(name: str | Path) -> list[dict]:
    d = json.loads((CELL_FILES[name] if isinstance(name, str) else name).read_text())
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
    """v1 id -> current version for every scenario this job versioned and did not withdraw: parents (repair.jsonl,
    pipeline.ops.backflip_repair.repaired: latest saved row; a v3 redo that saved nothing keeps the earlier version),
    rebased flips (rebase.jsonl rows rebased onto the parent's current version; legacy M69 rows: onto @v2), derived
    served cases (derive.jsonl, latest row; a failed redo keeps the earlier repaired version)."""
    from .backflip_repair import repaired
    out = dict(repaired(None))
    reb = {}
    for r in jl(OUT / "rebase.jsonl"):
        if r.get("P") in out and (r.get("onto") or v2_id(r["P"])) == out[r["P"]]:
            reb[r["xf"]] = r["xf2"]
    out.update(reb)
    last = {}
    for r in jl(OUT / "derive.jsonl"):
        if r["D"] in last and last[r["D"]].get("v2") and (r.get("error") or r.get("action") == "failed"):
            continue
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
def leaf_jobs(store, split: str = "train") -> list[dict]:
    """Served cases (X2) of the split's cells that inherit a repaired parent's facts with no flip in between."""
    from .backflip_repair import repaired
    rep = repaired(split)                                     # parents (anchors and transfer cases) with a v2
    added = {p: store.scenario(v).lineage.steps[-1]["added"] for p, v in rep.items()}
    jobs = {}
    srcs_files = ([CELL_FILES[n] for n in ("full", "full-ext", "revised-comp-train", "gen3-m49")] if split == "train" else
                  [p for n, (p, _) in SPLIT_FILES[split].items() if n != "lookalike" and "gen2dist" not in n])
    for name in srcs_files:
        for c in _load_cells(name):
            arm = c.get("arm")
            if arm in UNRELATED_ARMS or arm == "self" or c.get("served_case") or _split_of(store, c) != split:
                continue
            x2, chain = c.get("x2"), c.get("chain") or []
            if not x2 or x2 in rep or x2 in jobs or not chain or _chain_has_flip(store, chain):
                continue
            anc = set(_ancestors(store, x2)) | set(chain)
            srcs = [p for p in rep if p in anc]
            if not srcs:
                continue
            jobs[x2] = {"D": x2, "arm": arm, "sources": srcs, "file": str(name), "source_versions": {p: rep[p] for p in srcs},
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
    row = {"D": D.id, "arm": job["arm"], "sources": job["sources"], "ts": now(), "matcher": prompt_tag(MATCH_PROMPT),
           "split": job.get("split"), "source_versions": job.get("source_versions")}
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


def cmd_derive(workers: int = 8, split: str = "train"):
    from pipeline.store import Store
    store = Store()
    jobs = [dict(j, split=split) for j in leaf_jobs(store, split)]
    last = {}
    for r in jl(OUT / "derive.jsonl"):
        last[r["D"]] = r

    def current(j):                  # done iff the latest row was made from the sources' current versions (legacy: @v2)
        r = last.get(j["D"])
        if r is None or r.get("error"):
            return False
        sv = r.get("source_versions") or {p: v2_id(p) for p in r.get("sources") or []}
        return all(sv.get(p) == v for p, v in j["source_versions"].items())
    todo = [j for j in jobs if not current(j)]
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
def new_cell(store, c: dict, vmap: dict[str, str], ok_traces: set[str], fallback_id: str = "", tag: str = "r69") -> tuple[dict, dict]:
    c = dict(c, cell=c.get("cell") or fallback_id)             # lookalike cells carry no id: <file>#<index>
    n = copy.deepcopy(c)
    ch = []
    x1v2 = vmap.get(c["x1"])
    if x1v2 and x1v2 not in ok_traces:
        ch.append(f"x1 {c['x1']}: repaired but its trace did not pass the re-render; kept v1")
        x1v2 = None
    chain = list(c.get("chain") or [])
    if c.get("served_case"):                                  # gen2dist: the served case is an inline v1 strip; keep it
        vmap = {c["x1"]: x1v2} if x1v2 else {}
        if x1v2:
            ch.append("inline served_case kept (the v1 strip it was built from); only X1 swapped")
    newchain = []
    for i, s in enumerate(chain):
        if i == 0 and s == c["x1"] and c.get("arm") != "random":
            newchain.append(x1v2 or s)
            continue
        v = vmap.get(s)
        if v is None or (s == c["x1"] and not x1v2):
            newchain.append(s)
        elif v.rsplit("@", 1)[0] == s.rsplit("@", 1)[0] and _load(store, v).lineage.steps[-1].get("op") == "state_fact_add":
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
    if c.get("served_case") and x2 and n.get("x2") != x2 and x2 != c["x1"]:
        ch.append("served_case inline is the v1 strip (stale: rebuild with pipeline.sft.strip)")
        n["served_case_stale"] = True
    diff = {k: (c.get(k), n.get(k)) for k in ("x1", "x2", "chain", "cprime") if c.get(k) != n.get(k)}
    if diff:
        n["cell"] = f"{c['cell']}-{tag}"
        n["repair_m69"] = {"from_cell": c["cell"], "changed": diff, "notes": ch, "key_unchanged": True, "tag": tag}
    return n, {"old": c["cell"], "new": n["cell"], "changed": bool(diff), "fields": sorted(diff), "notes": ch,
               "arm": c.get("arm")}


# ------------------------------------------------------------------ out of set (Peter, 2026-12-16 ~4 PM ET)
OOS_REASON = "back-flip not statable as X1 fact (Peter 2026-12-16)"


def is_flip_arm(arm: str | None) -> bool:
    a = arm or ""
    return "flip" in a and "noflip" not in a


def unrepaired_units(split: str, era: str = "current") -> list[dict]:
    """Units (flip parent P, item phi, flip xf, back item) whose back-flip route (i) did not repair. era "r69": as the
    .r69 cells were built (v2-wording rows only); "current": latest saved version (a v3 redo that saved nothing keeps
    the earlier one)."""
    from .backflip_repair import load_units
    last = {}
    for r in jl(OUT / "repair.jsonl"):
        if r.get("split") != split:
            continue
        v3 = str(r.get("version_prompt", "")).startswith("state_fact.v3")
        if era == "r69" and (v3 or r.get("redo")):
            continue
        if era == "current" and v3 and not r.get("v2") and r["P"] in last:
            continue
        last[r["P"]] = r
    out = []
    for u in load_units(split, None):
        r = last.get(u["P"])
        res = next((x for x in (r or {}).get("results") or [] if x["phi"] == u["phi"]), None)
        if r and r.get("v2") and res and res["status"] == "pass":
            continue
        out.append(dict(u, route_i=(res or {}).get("status") or ("error" if (r or {}).get("error") else "not run"),
                        route_i_row_ts=(r or {}).get("ts")))
    return out


_CHAINS: dict | None = None
_GEN2: dict | None = None
GEN2_CELLS = ROOT / "results" / "sft" / "gen2" / "new" / "cells.json"


def gen2_of(cid: str | None) -> dict:
    """The gen2 cell (chain, strip_cond, src_cell) of a G2D-/G2H- id; gen3 m49 rows carry only arm, cell, x1, x2."""
    global _GEN2
    if _GEN2 is None:
        _GEN2 = {x["cell"]: x for x in json.loads(GEN2_CELLS.read_text())} if GEN2_CELLS.exists() else {}
    return _GEN2.get(cid or "", {})


def chain_of(c: dict) -> list[str]:
    """A cell's chain; gen3 m49 cells carry none, so it is looked up in cells-full / cells-full-ext by cell id, or for
    gen2 ids (G2D- / G2H-, fixed 2026-12-16 after the gen5 subagent found the gap) in the gen2 cells file."""
    global _CHAINS
    if c.get("chain"):
        return c["chain"]
    if _CHAINS is None:
        _CHAINS = {x["cell"]: x.get("chain") or [] for n in ("full", "full-ext") for x in _load_cells(n)}
    return _CHAINS.get(c.get("cell"), []) or gen2_of(c.get("cell")).get("chain") or []


def oos_hits(c: dict, by_xf: dict) -> list[dict]:
    return [u for x in chain_of(c) for u in by_xf.get(x, [])]


def mark_cell(c: dict, by_xf: dict) -> tuple[dict | None, dict | None]:
    """(out-of-set record for a flip-arm cell whose chain holds an unrepaired flip, flag for a distinguished cell built
    on one). Flip arms: any arm with "flip" but not "noflip" (same_domain_flip, transfer_flip, flip_neighbor,
    revised_*flip, styleswap_*flip)."""
    hits = oos_hits(c, by_xf)
    if not hits:
        return None, None
    us = [{"P": u["P"], "phi": u["phi"], "xf": u["xf"], "back_item": u["back_item"], "route_i": u["route_i"]} for u in hits]
    if is_flip_arm(c.get("arm")):
        return {"reason": OOS_REASON, "units": us}, None
    if c.get("arm") == "distinguished":
        norm = lambda t: " ".join((t or "").split()).lower()
        sc = c.get("strip_cond") or gen2_of(c.get("cell")).get("strip_cond")
        dep = any(norm(sc) == norm(u["back_if"]) for u in hits)
        return None, {"units": us, "stripped_is_the_unrepaired_back_flip": dep,
                      "note": "distinguished gold assumes X1 differs from the flip by the stripped back-flip state; X1's "
                              "facts do not establish it (flag only, Peter 2026-12-16)"}
    return None, None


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


def cmd_cells(split: str = "train", tag: str = "r69"):
    """tag r69: route (i) only. tag r69ii: route (i) + route (ii) (the back-flip rewrites of pipeline.ops.backflip_rewrite
    override the rebased flips they were made from) + the C′ carry (pipeline.ops.cprime_carry; overrides a C′@v2 that
    derive gave its own fact)."""
    from pipeline.store import Store, write_json
    store = Store()
    vmap = repaired_all()
    if tag != "r69":                                      # r69b: current versions (v3 wording redo) + the C′ carry;
        from .cprime_carry import carry_map              # route (ii) is withdrawn (Peter 2026-12-16): never mapped
        vmap.update(carry_map())
    oks = trace_ok()
    NEW.mkdir(parents=True, exist_ok=True)
    summary = {}
    rc = [] if split not in ("train", "val", "test") else _load_cells(DS / f"cells-revised-comp-{split}.json")
    cprimes = {c["cell"]: c["cprime"] for c in rc if c.get("cprime")}
    rels = {c["cell"]: c.get("relation") for c in rc}
    era = "r69" if tag == "r69" else "current"
    by_xf = defaultdict(list)
    for u in unrepaired_units(split, era):
        by_xf[u["xf"]].append(u)
    mark = tag != "r69"                                   # r69 stays as built; r69m / r69b carry the out-of-set marks
    for name, (path, complete) in SPLIT_FILES[split].items():
        rows, maps, kept = [], [], []
        for i, c in enumerate(_load_cells(path)):
            if _split_of(store, c) != split:
                if complete:
                    rows.append(c)                                # a complete file keeps every cell (none expected)
                continue
            n, m = new_cell(store, c, vmap, oks, f"{name}#{i}", tag)
            if m["changed"] and tag == "r69" and str(c.get("arm") or "").startswith("revised"):
                # revised family (2026-12-16): C′ lacks X1@v2's new fact until the C′ carry (tag r69ii); M69 kept these v1
                # through pairgold, and the eval files carry no `cprime`, so pairgold cannot gate them: keep v1 explicitly
                m.update(changed=False, kept_v1="revised family: C′ lacks X1@v2's fact (C′ carry: tag r69ii)")
                kept.append(m)
            elif m["changed"] and name != "gen3-m49":
                gn, go = n, dict(c, cell=m["old"])
                if str(c.get("arm") or "").startswith("revised") and not c.get("cprime") and cprimes.get(c.get("cell")):
                    cp = cprimes[c["cell"]]                       # an eval file without `cprime`: gate with the revcomp
                    gn = dict(n, cprime=vmap.get(cp, cp), relation=n.get("relation") or rels.get(c["cell"]))   # builder;
                    go = dict(go, cprime=cp, relation=c.get("relation") or rels.get(c["cell"]))     # the cell is not changed
                    m["gold_check_with_cprime"] = True
                g_new = gold_check(store, gn)
                m["gold_check"] = g_new
                if not (g_new in ("ok", "aligner")):
                    g_old = gold_check(store, go)
                    m["gold_check_v1"] = g_old
                    if g_old in ("ok", "aligner"):            # the swap broke pairgold: keep the v1 cell, flag it
                        m.update(changed=False, kept_v1=f"pairgold on the rebuilt cell: {g_new}")
                        kept.append(m)
            if mark:
                oos, flag = mark_cell(c, by_xf)
                if oos or flag:
                    if m in kept:
                        kept.remove(m)
                    if not m["changed"]:
                        n = copy.deepcopy(dict(c, cell=c.get("cell") or f"{name}#{i}"))
                        n["cell"] = f"{n['cell']}-{tag}"
                        m.update(changed=True, new=n["cell"])
                    if oos:
                        n.update(in_set=False, oos_reason=oos["reason"], oos_units=oos["units"])
                        m["out_of_set"] = oos["units"]
                    if flag:
                        n["flag_backflip_unrepaired"] = flag
                        m["flag_backflip_unrepaired"] = flag["stripped_is_the_unrepaired_back_flip"]
            if m["changed"]:
                rows.append(n)
                maps.append(m)
            elif complete:
                rows.append(c)
        stem = name if complete else f"cells-{name}-{split}"
        write_json(NEW / f"{stem}.{tag}.json", rows)
        (NEW / f"mapping-{stem.removeprefix('cells-')}.{tag}.jsonl").write_text("".join(json.dumps(m, ensure_ascii=False) + "\n" for m in maps + kept))
        summary[name] = {"source": str(path.relative_to(ROOT)), "complete": complete, "cells_written": len(rows),
                         "out_of_set": dict(Counter(m["arm"] for m in maps if m.get("out_of_set"))),
                         "distinguished_flagged": dict(Counter(str(m["flag_backflip_unrepaired"]) for m in maps
                                                               if "flag_backflip_unrepaired" in m)),
                         "changed_cells": len(maps), "by_arm": dict(Counter(m["arm"] for m in maps)),
                         "x1_swapped": sum(1 for m in maps if "x1" in m["fields"]),
                         "x2_swapped": sum(1 for m in maps if "x2" in m["fields"]),
                         "gold_check": dict(Counter((m.get("gold_check") or "not run").split(":")[0] for m in maps)),
                         "kept_v1_pairgold": dict(Counter((m.get("arm"), m["kept_v1"][:90]) for m in kept).most_common()) and
                         {f"{a}|{w}": n for (a, w), n in Counter((m.get("arm"), m["kept_v1"][:90]) for m in kept).most_common()},
                         "notes": dict(Counter(n for m in maps for n in m["notes"]))}
    write_json(NEW / ("summary.r69.json" if (split, tag) == ("train", "r69") else f"summary.{tag}.{split}.json"), summary)
    print(json.dumps(summary, indent=1))


def cmd_mark(split: str, src: str = "r69", out: str = "r69m"):
    """<file>.r69 -> <file>.r69m: the .r69 cells as built, plus Peter's out-of-set marks (2026-12-16) for the units
    route (i) had not repaired when .r69 was built. Changed-only files also gain the source cells .r69 left unchanged
    that now go out of set. Nothing is rebuilt; the .r69 files are untouched."""
    from pipeline.store import Store, write_json
    store = Store()
    by_xf = defaultdict(list)
    for u in unrepaired_units(split, "r69"):
        by_xf[u["xf"]].append(u)
    summary = {}
    for name, (path, complete) in SPLIT_FILES[split].items():
        stem = name if complete else f"cells-{name}-{split}"
        f_in = NEW / f"{stem}.{src}.json"
        if not f_in.exists():
            continue
        r69 = json.loads(f_in.read_text())
        old_maps = [json.loads(l) for l in (NEW / f"mapping-{stem.removeprefix('cells-')}.{src}.jsonl").read_text().splitlines() if l.strip()]
        by_old = {m["old"]: m for m in old_maps}
        rows, maps = [], []
        seen = set()
        for c in r69:
            orig = (c.get("repair_m69") or {}).get("from_cell") or c.get("cell")
            seen.add(orig)
            cc = dict(c, cell=orig)                        # the source id: chainless gen3 cells look their chain up by it
            if c.get("repair_m69"):
                cc["chain"] = [*(c.get("chain") or []), *_v1_chain(store, c)] or None
            oos, flag = mark_cell(cc, by_xf)
            n = copy.deepcopy(c)
            m = dict(by_old.get(orig) or {"old": orig, "new": c.get("cell"), "changed": bool(c.get("repair_m69")), "arm": c.get("arm")})
            if oos or flag:
                n["cell"] = f"{orig}-{out}"
                m.update(new=n["cell"], changed=True)
                if oos:
                    n.update(in_set=False, oos_reason=oos["reason"], oos_units=oos["units"])
                    m["out_of_set"] = oos["units"]
                if flag:
                    n["flag_backflip_unrepaired"] = flag
                    m["flag_backflip_unrepaired"] = flag["stripped_is_the_unrepaired_back_flip"]
            rows.append(n)
            if m.get("changed"):
                maps.append(m)
        if not complete:                                  # unchanged source cells that go out of set
            for i, c in enumerate(_load_cells(path)):
                cid = c.get("cell") or f"{name}#{i}"
                if cid in seen or _split_of(store, c) != split:
                    continue
                oos, flag = mark_cell(c, by_xf)
                if oos or flag:
                    n = copy.deepcopy(dict(c, cell=f"{cid}-{out}"))
                    m = {"old": cid, "new": n["cell"], "changed": True, "arm": c.get("arm"), "fields": []}
                    if oos:
                        n.update(in_set=False, oos_reason=oos["reason"], oos_units=oos["units"])
                        m["out_of_set"] = oos["units"]
                    if flag:
                        n["flag_backflip_unrepaired"] = flag
                        m["flag_backflip_unrepaired"] = flag["stripped_is_the_unrepaired_back_flip"]
                    rows.append(n)
                    maps.append(m)
        write_json(NEW / f"{stem}.{out}.json", rows)
        (NEW / f"mapping-{stem.removeprefix('cells-')}.{out}.jsonl").write_text("".join(json.dumps(m, ensure_ascii=False) + "\n" for m in maps))
        summary[name] = {"from": f_in.name, "cells_written": len(rows),
                         "out_of_set": dict(Counter(m["arm"] for m in maps if m.get("out_of_set"))),
                         "distinguished_flagged": dict(Counter(str(m["flag_backflip_unrepaired"]) for m in maps
                                                               if "flag_backflip_unrepaired" in m))}
    write_json(NEW / f"summary.{out}.{split}.json", summary)
    print(json.dumps(summary, indent=1))


def _v1_chain(store, c: dict) -> list[str]:
    """The v1 ids of a rebuilt cell's chain (its mapping-time source), so marks keyed by v1 flip ids still match."""
    ch = (c.get("repair_m69") or {}).get("changed", {}).get("chain")
    return list(ch[0]) if ch and ch[0] else []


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
    d.add_argument("--split", default="train")
    c = sub.add_parser("cells")
    c.add_argument("--split", default="train")
    c.add_argument("--tag", default="r69")
    mk = sub.add_parser("mark")
    mk.add_argument("--split", default="train")
    sub.add_parser("plan")
    a = ap.parse_args(argv)
    if a.cmd == "derive":
        cmd_derive(a.workers, a.split)
    elif a.cmd == "cells":
        cmd_cells(a.split, a.tag)
    elif a.cmd == "mark":
        cmd_mark(a.split)
    else:
        cmd_plan()


if __name__ == "__main__":
    main()
