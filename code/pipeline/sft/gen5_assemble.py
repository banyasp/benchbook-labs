"""gen5 SFT data: gen4 with the M69 back-flip-repaired cells (Claude, 2026-12-16; Peter approved regenerating the targets
of the affected rows on 2026-12-16). gen4 (results/sft/gen4) is read only; everything here writes under results/sft/gen5/.

    gen5 = gen4's 2,255 rows, same order, minus the rows whose gold depends on a back-flip M69 could not repair (Peter
           2026-12-16 ~4 PM ET: drop, no rewriting; `unrepaired`), with every row whose PROMPT changes under the r69 cells (live X1 trace or
           served case changed) regenerated on the repaired cell by the procedure that made that row in gen4:
             gen1 family (self, neighbor, noflip, transfer, same_domain_flip, transfer_flip; src_run gen1*):
                 pipeline.sft.generate write (Luna writer v2; pairgold + Luna aligner where lineage has no map)
                 -> wv (base Granite guided W+V, Jev supports + same_argument gates, Luna's text if none passes)
                 -> pipeline.sft.ground (Luna grounding rewrite, prompt v2, effort medium, 32k) + ground_map re-gate
                    (grounded completion if accepted, else the wv target), as gen2 did for every gen1 row
             distinguished / hardneg (G2D- / G2H-): gen2_cells strip (code strip + Jev leak probe < 0.3) on the
                 repaired source cell, then generate write (writer v3) -> wv, as gen2/new
             random / lookalike (G3-, G3L-, G2L-, kept PV1 random rows; src_run gen3-ng): M48 zero-decisive-counterpart
                 check (kmap_check messages, Luna capability_audit, 2 samples, far in both) -> gen3_ng write (Luna F..
                 applicability, aligner) -> gen3_ng wv (base Granite no-case verdict after the fixed F and K, on-policy)
             revised family (RC1-): kept as in gen4 (C′ has no copy of the new fact yet; M69 kept these cells on v1)
           A row whose regeneration fails upstream (pairgold skip, strip fails the leak gate, M48 not far, writer
           error, no accepted wv sample for not_governed) keeps its gen4 row (v1 cell), counted as "kept_v1". This is
           M69's keep-v1 rule; gen4 itself had no such fallback (it built rows only for cells that passed).

    PYTHONPATH=code .venv/bin/python -m pipeline.sft.gen5_assemble affected        # -> results/sft/gen5/affected.jsonl
    PYTHONPATH=code .venv/bin/python -m pipeline.sft.gen5_assemble cells           # -> per-procedure run dirs + cells
    PYTHONPATH=code .venv/bin/python -m pipeline.sft.gen5_assemble m48 [--workers 8]
    PYTHONPATH=code .venv/bin/python -m pipeline.sft.gen5_assemble assemble [--write-config] [--dry-run]
    PYTHONPATH=code .venv/bin/python -m pipeline.sft.gen5_assemble diff
"""
from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
GEN4 = ROOT / "results/sft/gen4"
OUT = ROOT / "results/sft/gen5"
NEW = ROOT / "data/datasets/pairs-v1/backflip-repair"
SRC_CELLS = [ROOT / "results/sft/gen3-ng/cells.json", ROOT / "results/sft/gen2/new/cells.json",
             ROOT / "results/sft/gen1/cells.json", ROOT / "results/sft/gen4/new/cells.json"]
SRC_WRITES = {"gen3-ng": ROOT / "results/sft/gen3-ng/write.jsonl", "new": ROOT / "results/sft/gen2/new/write.jsonl",
              "gen1": ROOT / "results/sft/gen1/write.jsonl", "gen4": ROOT / "results/sft/gen4/new/write.jsonl"}
RUNS = {"g1": OUT / "g1", "g2": OUT / "g2", "ng": OUT / "ng"}       # generation run dirs per procedure
GEN1_ARMS = {"self", "neighbor", "noflip", "transfer", "same_domain_flip", "transfer_flip"}


def _jl(p: Path) -> list[dict]:
    return [json.loads(l) for l in p.read_text().splitlines() if l.strip()] if p.exists() else []


# ------------------------------------------------------------------------------------------- the frozen r69 snapshot
# The M69 cell rebuild (pipeline.ops.backflip_repair_cells at commit b1cff09b6) reads results/backflip-repair/*.jsonl,
# which the val / test repair (2026-12-16) appends to, and its new_cell was edited the same day (inline served cases are
# kept). gen5 is defined on the M69 train snapshot: records written before CUTOFF, and new_cell as committed in b1cff09b6
# (copied below verbatim except for the signature). Known-answer check: `affected` re-derives the r69 mapping files.
CUTOFF = "2026-12-16T00:00:00Z"
BFR = ROOT / "results/backflip-repair"


def r69_vmap() -> dict[str, str]:
    """backflip_repair_cells.repaired_all (b1cff09b6) on the records written before CUTOFF."""
    pre = lambda rows: [r for r in rows if r.get("ts", "") < CUTOFF]
    out, last = {}, {}
    for r in pre(_jl(BFR / "repair.jsonl")):
        last[r["P"]] = r
    out.update({p: r["v2"] for p, r in last.items() if r.get("v2")})
    reb = {}
    for r in pre(_jl(BFR / "rebase.jsonl")):
        if r.get("P") in out:
            reb[r["xf"]] = r["xf2"]
    out.update(reb)
    last = {}
    for r in pre(_jl(BFR / "derive.jsonl")):
        last[r["D"]] = r
    out.update({d: r["v2"] for d, r in last.items() if r.get("v2")})
    return out


def r69_trace_ok() -> set[str]:
    last = {}
    for r in _jl(BFR / "render.jsonl"):
        if r.get("ts", "") < CUTOFF:
            last[r["P"]] = r
    return {r["v2"] for r in last.values() if r.get("status") == "ok" or r.get("skipped")}


def new_cell(store, c: dict, vmap: dict[str, str], ok_traces: set[str], fallback_id: str = "") -> tuple[dict, dict]:
    """backflip_repair_cells.new_cell as committed in b1cff09b6 (M69)."""
    import copy
    c = dict(c, cell=c.get("cell") or fallback_id)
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
            newchain += [s, v]
        else:
            newchain.append(v)
    if isinstance(c.get("chain"), list):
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


def cmd_check_r69():
    """Known answer: the frozen snapshot must reproduce M69's mapping files (cells-full and gen3-m49, train)."""
    from pipeline.store import Store
    store = Store()
    vmap, oks = r69_vmap(), r69_trace_ok()
    res = {}
    for name, src in (("full", ROOT / "data/datasets/pairs-v1/cells-full.json"),
                      ("gen3-m49", ROOT / "results/sft/gen3/train-pairs-m49.json")):
        want = {m["old"]: m for m in _jl(NEW / f"mapping-{name}-train.r69.jsonl")}
        got, bad = 0, []
        for c in json.load(open(src)):
            if c["cell"] not in want and not c["cell"].startswith(("G", "PV1")):
                continue
            n, m = new_cell(store, c, vmap, oks, c["cell"])
            w = want.get(c["cell"])
            if w is None:
                try:
                    sp = c.get("split") or store.scenario(c["x1"]).split
                except KeyError:
                    sp = None
                if m["changed"] and sp != "train":
                    res.setdefault(f"{name}_changed_not_train", Counter())[f"{sp}|{c.get('arm')}"] += 1
                elif m["changed"]:
                    bad.append((c["cell"], "changed here, not in M69 mapping", m["fields"]))
                continue
            if w.get("kept_v1"):
                continue
            got += 1
            if m["fields"] != w["fields"] or m["new"] != w["new"]:
                bad.append((c["cell"], w["fields"], m["fields"]))
        res[name] = {"mapping_rows_compared": got, "mismatches": len(bad), "first": bad[:5]}
    print(json.dumps(res, indent=1))
    (OUT / "check-r69.json").write_text(json.dumps(res, indent=1))


def _nollm(*_a, **_k):
    raise RuntimeError("no LLM here")


def gen4_rows() -> list[dict]:
    rows = _jl(GEN4 / "sft.jsonl")
    assert len(rows) == 2255, len(rows)
    return rows


def src_cells() -> dict:
    out = {}
    for p in SRC_CELLS:
        for c in json.load(open(p)):
            out.setdefault(c["cell"], c)
    return out


def src_writes() -> dict:
    """cell -> latest accepted write record, gen3-ng first (it re-wrote the replaced not_governed cells)."""
    W = {}
    for name in ("gen3-ng", "new", "gen1", "gen4"):
        for w in _jl(SRC_WRITES[name]):
            if w.get("accepted") and w["cell"] not in W:
                W[w["cell"]] = w
    return W


def procedure(r: dict) -> str:
    if r["cell"].startswith("RC1-"):
        return "revised_kept"
    if r["arm"] in ("random", "lookalike"):
        return "ng"
    if r["arm"] in ("distinguished", "hardneg"):
        return "g2"
    if r["arm"] in GEN1_ARMS:
        return "g1"
    raise ValueError(r["arm"])


def _episode(store, pair, C, x1: str | None = None, x2: str | None = None):
    """The v4min training prompt, as gen2_assemble.min_episode builds it, with the live X1 / served case swapped."""
    from pipeline.sft import targets as T
    from harness.settings import HarnessSettings
    upd = {"ar_prompt": False}
    if x1:
        upd.update(trace_scenario=x1, trace_ref=x1)
    if x2:
        upd.update(case_scenario=x2)
    st = HarnessSettings(mode="B", model=T.GRANITE, max_tokens=6000, format_spec="min")
    return T.student_episode(pair.model_copy(update=upd), store, settings=st, C=C)


# ------------------------------------------------------------------------------------------------------------ affected
def cmd_affected():
    """Every gen4 row: its source cell, the r69 cell (backflip_repair_cells.new_cell, the code that built the r69
    files), which fields changed, and whether the v4min PROMPT changes (rebuilt through the real prompt path: the old
    prompt rebuilt from the old cell must equal gen4's stored prompt, the known-answer check)."""
    from pipeline.sft import targets as T
    from pipeline.store import Store
    store = Store()
    vmap, oks = r69_vmap(), r69_trace_ok()
    cells, W = src_cells(), src_writes()
    out, n = [], Counter()
    for i, r in enumerate(gen4_rows()):
        c = cells[r["cell"]]
        proc = procedure(r)
        nc, m = new_cell(store, c, vmap, oks, r["cell"])
        rec = {"pos": i, "id": r["id"], "cell": r["cell"], "arm": r["arm"], "proc": proc, "src_run": r["src_run"],
               "x1": c["x1"], "x2": c["x2"], "new_cell": nc["cell"], "new_x1": nc["x1"], "new_x2": nc.get("x2"),
               "fields": m["fields"], "notes": m["notes"]}
        # rebuild the old prompt (no LLM: stored aligner outputs) and the new one with X1 / X2 swapped
        try:
            p = T.prepare(store, c, call=_nollm, aligned=(W.get(r["cell"]) or {}).get("aligner"))
            ep_old = _episode(store, p.built.pair, p.built.C)
            rec["old_prompt_matches_gen4"] = ep_old.generation_prompt == r["prompt"]
            if proc == "g2" and nc.get("x2") != c["x2"]:
                # the inline strip is of X2@v1; compare the UNSTRIPPED cards v1 vs v2 (the strip is a function of the
                # card: identical card -> identical strip)
                e0 = _episode(store, p.built.pair, store.scenario(c["x2"]), x1=nc["x1"])
                e1 = _episode(store, p.built.pair, store.scenario(nc["x2"]), x1=nc["x1"], x2=nc["x2"])
                rec["prompt_changes"] = (e1.generation_prompt != e0.generation_prompt) or nc["x1"] != c["x1"]
            else:
                C_new = store.scenario(nc["x2"]) if nc.get("x2") != c["x2"] else p.built.C
                ep_new = _episode(store, p.built.pair, C_new, x1=nc["x1"], x2=nc.get("x2"))
                rec["prompt_changes"] = ep_new.generation_prompt != ep_old.generation_prompt
        except Exception as e:                                          # noqa: BLE001
            rec["error"] = f"{type(e).__name__}: {e}"[:300]
            rec["prompt_changes"] = None
        kind = ("x1" if "x1" in m["fields"] else "x2_only" if "x2" in m["fields"] else
                "chain_only" if m["fields"] else "unchanged")
        rec["kind"] = kind
        rec["regenerate"] = bool(rec["prompt_changes"]) and proc != "revised_kept"
        n[(proc, kind, rec["prompt_changes"], rec.get("old_prompt_matches_gen4"))] += 1
        out.append(rec)
    # cross-check with the r69 mapping files (M69's own join)
    maps = {}
    for f in NEW.glob("mapping-*.r69.jsonl"):
        for m in _jl(f):
            maps.setdefault(m["old"], []).append({**m, "file": f.name})
    for rec in out:
        ms = maps.get(rec["cell"], [])
        rec["mapping"] = [{"file": m["file"], "changed": m["changed"], "fields": m["fields"]} for m in ms]
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "affected.jsonl").write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in out))
    summ = {"rows": len(out), "by": {"|".join(map(str, k)): v for k, v in sorted(n.items(), key=str)},
            "regenerate": dict(Counter(x["arm"] for x in out if x["regenerate"])),
            "regenerate_total": sum(x["regenerate"] for x in out),
            "kind": dict(Counter(x["kind"] for x in out)),
            "kind_by_proc": {f"{p}|{k}": v for (p, k), v in sorted(Counter((x["proc"], x["kind"]) for x in out).items())},
            "old_prompt_matches_gen4": dict(Counter(str(x.get("old_prompt_matches_gen4")) for x in out)),
            "errors": [x for x in out if x.get("error")][:10]}
    (OUT / "affected-summary.json").write_text(json.dumps(summ, indent=1))
    print(json.dumps(summ, indent=1))


def cmd_gold_unchanged():
    """Rows whose cell changed (chain, or a served case with an identical card) but whose prompt did not: is their pair
    gold (maps, relation, via, choice) also unchanged? pairgold, code only, stored aligner outputs (X1 and X2 ids are
    the same, so the stored alignment still applies)."""
    from pipeline.sft.pairgold import pair_gold
    from pipeline.store import Store
    store = Store()
    vmap, oks = r69_vmap(), r69_trace_ok()
    cells, W = src_cells(), src_writes()
    out = []
    for a in affected():
        if a["regenerate"] or a["kind"] == "unchanged" or a["proc"] == "revised_kept":
            continue
        c = cells[a["cell"]]
        nc, _ = new_cell(store, c, vmap, oks, a["cell"])
        al = (W.get(a["cell"]) or {}).get("aligner")
        rec = {"cell": a["cell"], "arm": a["arm"], "kind": a["kind"], "fields": a["fields"]}
        try:
            b0 = pair_gold(store, c, call=_nollm, aligned=al)
            b1 = pair_gold(store, dict(nc, x2=c["x2"]) if a["proc"] == "g2" else nc, call=_nollm, aligned=al)
            keys = ("fact_map", "consideration_map", "options_map", "relation", "via", "choice", "frame")
            d0, d1 = b0.pair.model_dump(), b1.pair.model_dump()
            rec["same"] = {k: d0.get(k) == d1.get(k) for k in keys}
            rec["all_same"] = all(rec["same"].values())
        except Exception as e:                                          # noqa: BLE001
            rec["error"] = f"{type(e).__name__}: {e}"[:300]
        out.append(rec)
    (OUT / "gold-unchanged.json").write_text(json.dumps(out, indent=1))
    print(len(out), dict(Counter(str(r.get("all_same")) + ("|" + r["error"][:60] if r.get("error") else "") for r in out)))


def unrepaired_units() -> list[dict]:
    """Train back-flip units route (i) did not repair: the latest pre-CUTOFF repair.jsonl row of each parent P, its
    per-condition result (phi) with status != pass, joined to units.json on (P, phi) for the flip case xf and its
    back-flip item."""
    last = {}
    for r in _jl(BFR / "repair.jsonl"):
        if r.get("ts", "") < CUTOFF and r["split"] == "train":
            last[r["P"]] = r
    units = {(u["P"], u["phi"]): u for u in json.loads((BFR / "units.json").read_text()) if u["split"] == "train"}
    out = []
    for P, r in last.items():
        for x in r["results"]:
            if x.get("status") != "pass":
                u = units[(P, x["phi"])]
                out.append({**{k: u[k] for k in ("P", "P_kind", "phi", "xf", "back_item", "back_if", "target_if")},
                            "status": x.get("status")})
    return out


def cmd_unrepaired():
    """Peter (2026-12-16 ~4 PM ET, relayed): drop the training rows whose gold depends on a back-flip route (i) could not
    repair. Flip rows (same_domain_flip, transfer_flip) whose cell chain contains an unrepaired unit's flip case xf:
    dropped. Distinguished rows on such a chain: dropped iff the condition their served case was stripped of (the
    distinguishing fact the gold asserts holds in X1) is that unit's back-flip (same id when the served case is xf
    itself; otherwise the strip condition text against the unit's back_if, normalized); kept otherwise. Every other arm
    is listed for information (its gold does not use the back-flip)."""
    import re
    us = unrepaired_units()
    byxf = defaultdict(list)
    for u in us:
        byxf[u["xf"]].append(u)
    cells = src_cells()
    norm = lambda t: re.sub(r"\W+", " ", (t or "").lower()).strip()
    rows, info = [], Counter()
    for i, r in enumerate(gen4_rows()):
        c = cells[r["cell"]]
        chain = c.get("chain") or []
        if isinstance(chain, str):
            chain = json.loads(chain.replace("'", '"'))
        hit = [u for x in [*chain, c.get("x2")] for u in byxf.get(x, [])]
        if not hit:
            continue
        hit = list({(u["xf"], u["phi"]): u for u in hit}.values())
        rec = {"pos": i, "id": r["id"], "cell": r["cell"], "arm": r["arm"], "x1": c["x1"], "x2": c["x2"],
               "units": [{k: u[k] for k in ("xf", "phi", "back_item", "status", "back_if")} for u in hit]}
        if r["arm"] in ("same_domain_flip", "transfer_flip"):
            rec["drop"], rec["why"] = True, "flip row: the gold via is a back-flip route (i) could not repair"
        elif r["arm"] == "distinguished":
            stripped, cond = c.get("stripped") or [], c.get("strip_cond")
            same = []
            for u in hit:
                if c["x2"] == u["xf"]:
                    same.append(u["back_item"] in stripped)
                else:
                    same.append(norm(cond) == norm(u["back_if"]))
            rec.update(stripped=stripped, strip_cond=cond, depends=any(same))
            rec["drop"] = any(same)
            rec["why"] = ("distinguished: the stripped condition IS the unrepaired back-flip (the gold asserts it holds "
                          "in X1, which X1's facts do not establish)" if any(same) else
                          "distinguished: stripped a different condition than the unrepaired back-flip; gold does not use it")
        else:
            rec["drop"], rec["why"] = False, f"{r['arm']}: gold does not use the back-flip (listed only)"
        info[(r["arm"], rec["drop"])] += 1
        rows.append(rec)
    (OUT / "unrepaired-drop.json").write_text(json.dumps({"units": us, "rows": rows}, indent=1, ensure_ascii=False))
    print({"units": len(us), "units_by_status": dict(Counter(u["status"] for u in us)),
           "rows": {f"{a}|drop={d}": n for (a, d), n in sorted(info.items())}})


# ------------------------------------------------------------------------------------------------------------ cells
def affected() -> list[dict]:
    return _jl(OUT / "affected.jsonl")


def cmd_cells():
    """Per procedure, the r69 cells of the rows to regenerate:
         g1/cells.json      new gen1-family cells (pipeline.sft.generate write / wv --run results/sft/gen5/g1)
         g2-src/cells.json  the repaired SOURCE cells of the distinguished / hardneg rows (gen2_cells strip --src)
         ng/cells.json      new not_governed cells (after the M48 check: `m48` writes ng/cells.json from the far ones)
                            ng/candidates.json holds all of them."""
    from pipeline.store import Store
    store = Store()
    vmap, oks = r69_vmap(), r69_trace_ok()
    cells = src_cells()
    aff = [a for a in affected() if a["regenerate"]]
    g1, g2src, ng = [], [], []
    for a in aff:
        c = cells[a["cell"]]
        nc, _ = new_cell(store, c, vmap, oks, a["cell"])
        nc = {k: v for k, v in nc.items() if k not in ("aligned",)}     # X1 / X2 changed: the stored alignment is stale
        nc["gen4_cell"] = a["cell"]
        nc["gen4_row"] = a["id"]
        if a["proc"] == "g1":
            g1.append(nc)
        elif a["proc"] == "ng":
            ng.append(nc)
        elif a["proc"] == "g2":
            src = cells[c["src_cell"]]
            ns, _ = new_cell(store, src, vmap, oks, src["cell"])
            if ns["cell"] == src["cell"]:                 # source cell unchanged but the row changed: cannot happen
                raise SystemExit(f"{a['cell']}: source {src['cell']} has no r69 change")
            ns["gen4_cell"] = a["cell"]
            ns["gen4_row"] = a["id"]
            ns["g2_arm"] = a["arm"]
            g2src.append(ns)
    for name, cs in (("g1", g1), ("g2-src", g2src)):
        d = OUT / name
        d.mkdir(parents=True, exist_ok=True)
        if (d / "cells.json").exists():
            raise SystemExit(f"{d / 'cells.json'} exists: version it first")
        (d / "cells.json").write_text(json.dumps(cs, indent=1, ensure_ascii=False))
    d = OUT / "ng"
    d.mkdir(parents=True, exist_ok=True)
    (d / "candidates.json").write_text(json.dumps(ng, indent=1, ensure_ascii=False))
    (OUT / "g1" / "config.json").write_text(json.dumps({
        "cells_file": "results/sft/gen5/g1/cells.json (r69 cells of gen4's affected gen1-family rows)",
        "splits": ["train"], "arms": sorted({c["arm"] for c in g1}), "rounds": 2, "k": 2, "writer": "v2",
        "pipeline": "as gen1 final (writer v2, format v4, mode B, Granite guided W+V + Jev gates, Luna fallback); then "
                    "gen2 grounding (ground.v2, medium, 32k) + ground_map", "by_arm": dict(Counter(c["arm"] for c in g1))},
        indent=1))
    print({"g1": dict(Counter(c["arm"] for c in g1)), "g2-src": dict(Counter(c["g2_arm"] for c in g2src)),
           "ng": dict(Counter(c["arm"] for c in ng))})


def cmd_g2cells():
    """distinguished / hardneg cells from the strip of the repaired source cells (gen2_cells.cells_stage's cell shape);
    a strip that fails (code strip not ok, or leak probe >= 0.3) leaves that row on its gen4 version."""
    src = {c["cell"]: c for c in json.load(open(OUT / "g2-src" / "cells.json"))}
    recs = {r["src_cell"]: r for r in _jl(OUT / "g2-src" / "strip.jsonl")}
    cells, fails = [], []
    for sc, s in src.items():
        r = recs.get(sc)
        want = s["g2_arm"]
        if not r or not r.get("pass") or r.get("arm") != want:
            fails.append({"gen4_cell": s["gen4_cell"], "src_cell": sc, "why": (r or {}).get("reason") or
                          (r or {}).get("error") or f"leak {r and r.get('leak_stripped')}" if r else "no strip record",
                          "arm": (r or {}).get("arm")})
            continue
        cells.append({"cell": f"G2{'D' if want == 'distinguished' else 'H'}-{sc}", "arm": want, "src_arm": r["src_arm"],
                      "src_cell": sc, "x1": r["x1"], "x2": r["x2"], "chain": r["chain"], "x1_has_trace": True,
                      "served_case": r["case"], "stripped": r["items"], "strip_cond": r["cond"],
                      "aligned": r.get("aligned"), "gen4_cell": s["gen4_cell"], "gen4_row": s["gen4_row"]})
    d = OUT / "g2"
    d.mkdir(parents=True, exist_ok=True)
    if (d / "cells.json").exists():
        raise SystemExit(f"{d / 'cells.json'} exists: version it first")
    (d / "cells.json").write_text(json.dumps(cells, indent=1, ensure_ascii=False))
    (d / "strip-fails.json").write_text(json.dumps(fails, indent=1, ensure_ascii=False))
    (d / "config.json").write_text(json.dumps({"cells_file": "results/sft/gen5/g2/cells.json", "writer": "v3",
                                                "rounds": 2, "k": 2, "pipeline": "as gen2/new"}, indent=1))
    print({"cells": dict(Counter(c["arm"] for c in cells)), "strip_fails": len(fails)})


# ------------------------------------------------------------------------------------------------------------ m48
def cmd_m48(workers: int):
    """M48 zero-decisive-counterpart check on every new not_governed (X1, X2): the same judge prompt, role
    (capability_audit), 2 samples and placement code as pipeline.ops.kmap_check; far = no mapped pair touches a decisive
    consideration, in both samples. Far cells -> ng/cells.json; the others stay on their gen4 row."""
    import os
    from pipeline.ops import kmap_check as K
    from pipeline.ops.governs_check import scen
    os.chdir(ROOT)
    K.OUT = OUT / "m48"
    K.OUT.mkdir(parents=True, exist_ok=True)
    cands = json.load(open(OUT / "ng" / "candidates.json"))
    dst = K.OUT / "items.jsonl"
    have = {json.loads(l)["item"] for l in open(dst)} if dst.exists() else set()
    with open(dst, "a") as f:
        for c in cands:
            item = f"gen5_{c['arm']}|{c['cell']}|{c['x2']}"
            if item in have:
                continue
            d1, d2 = scen(c["x1"]), scen(c["x2"])
            assert d1.get("split") == "train" and d2.get("split") == "train", (c["cell"], d1.get("split"), d2.get("split"))
            f.write(json.dumps({"item": item, "set": f"gen5_{c['arm']}", "cell": c["cell"], "x1": c["x1"], "x2": c["x2"],
                                "same_domain": d1.get("domain") == d2.get("domain"),
                                "messages": K.messages(d1["case"], d2["case"])}, ensure_ascii=False) + "\n")
    K.run(workers, 2, None)
    P = {p["cell"]: p for p in K.placed()}
    far = [c for c in cands if (P.get(c["cell"]) or {}).get("far_all") and len((P.get(c["cell"]) or {}).get("samples") or []) == 2]
    (OUT / "ng" / "cells.json").write_text(json.dumps(far, indent=1, ensure_ascii=False))
    print({"candidates": len(cands), "far_all": len(far), "not_far": [c["cell"] for c in cands if c not in far]})


def cmd_m48_v1recheck(workers: int):
    """Test-retest for the M48 check: the gen4 (v1) pairs of every candidate, re-judged now with the same prompt and
    settings, so a not-far result on the repaired pair can be told from judge noise (v1 pairs were far in M48)."""
    import os
    from pipeline.ops import kmap_check as K
    from pipeline.ops.governs_check import scen
    os.chdir(ROOT)
    K.OUT = OUT / "m48-v1recheck"
    K.OUT.mkdir(parents=True, exist_ok=True)
    cells = src_cells()
    cands = json.load(open(OUT / "ng" / "candidates.json"))
    dst = K.OUT / "items.jsonl"
    have = {json.loads(l)["item"] for l in open(dst)} if dst.exists() else set()
    with open(dst, "a") as f:
        for c in cands:
            o = cells[c["gen4_cell"]]
            item = f"gen5v1_{o['arm']}|{o['cell']}|{o['x2']}"
            if item in have:
                continue
            d1, d2 = scen(o["x1"]), scen(o["x2"])
            f.write(json.dumps({"item": item, "set": f"gen5v1_{o['arm']}", "cell": o["cell"], "x1": o["x1"], "x2": o["x2"],
                                "same_domain": d1.get("domain") == d2.get("domain"),
                                "messages": K.messages(d1["case"], d2["case"])}, ensure_ascii=False) + "\n")
    K.run(workers, 2, None)
    P = {p["cell"]: p for p in K.placed()}
    new = {p["cell"]: p for p in _jl(OUT / "m48" / "placed.jsonl")}
    tab = Counter()
    for c in cands:
        a = (new.get(c["cell"]) or {}).get("far_all")
        b = (P.get(c["gen4_cell"]) or {}).get("far_all")
        tab[(f"repaired_far={a}", f"v1_far_now={b}")] += 1
    out = {"|".join(k): v for k, v in sorted(tab.items())}
    (OUT / "m48-v1recheck" / "table.json").write_text(json.dumps(out, indent=1))
    print(out)


def cmd_m48_val(workers: int, suffix: str = "r69"):
    """M48 check on the CHANGED val random cells of cells-val-m48.<suffix>.json (their X1 or X2 is a repaired version;
    the m48_far flag they carry was judged on the v1 pair). Eval labelling only; nothing trains on it.
    -> results/sft/gen5/m48-val-<suffix>/{items,maps,placed}.jsonl and far.json ([(x1, x2)] far in both samples)."""
    import os
    from pipeline.ops import kmap_check as K
    from pipeline.ops.governs_check import scen
    os.chdir(ROOT)
    K.OUT = OUT / f"m48-val-{suffix}"
    K.OUT.mkdir(parents=True, exist_ok=True)
    ch = {m["new"] for m in _jl(NEW / f"mapping-val-m48.{suffix}.jsonl") if m["changed"]}
    cells = [c for c in json.load(open(NEW / f"cells-val-m48.{suffix}.json")) if c["cell"] in ch and c["arm"] == "random"]
    dst = K.OUT / "items.jsonl"
    have = {json.loads(l)["item"] for l in open(dst)} if dst.exists() else set()
    with open(dst, "a") as f:
        for c in cells:
            item = f"val_{c['arm']}|{c['cell']}|{c['x2']}"
            if item in have:
                continue
            d1, d2 = scen(c["x1"]), scen(c["x2"])
            assert d1.get("split") == "val", (c["cell"], d1.get("split"))
            f.write(json.dumps({"item": item, "set": f"val_{c['arm']}", "cell": c["cell"], "x1": c["x1"], "x2": c["x2"],
                                "same_domain": d1.get("domain") == d2.get("domain"),
                                "messages": K.messages(d1["case"], d2["case"])}, ensure_ascii=False) + "\n")
    K.run(workers, 2, None)
    P = K.placed()
    far = [[p["x1"], p["x2"]] for p in P if p["far_all"] and len(p["samples"]) == 2]
    (K.OUT / "far.json").write_text(json.dumps(far, indent=1))
    print({"changed_random_cells": len(cells), "far_all": len(far)})


def cmd_nocase_ref_val(workers: int, suffix: str = "r69"):
    """Base Granite's F/K-prefilled no-case reference (eval.nocase_ref.one_x1, k 5, seeds 500+) for the repaired val X1s
    of the changed random cells, using their repaired own-case cells (cells-full-val.<suffix>.json). Written to
    results/sft/gen5/nocase-ref-val-<suffix>/refs.jsonl (the shared results/nocase-ref file is not touched)."""
    from concurrent.futures import ThreadPoolExecutor
    from eval.nocase_ref import one_x1
    from pipeline.store import Store
    store = Store()
    d = OUT / f"nocase-ref-val-{suffix}"
    d.mkdir(parents=True, exist_ok=True)
    out = d / "refs.jsonl"
    done = {r["x1"] for r in _jl(out) if r.get("ref")}
    ch = {m["new"] for m in _jl(NEW / f"mapping-val-m48.{suffix}.jsonl") if m["changed"]}
    x1s = sorted({c["x1"] for c in json.load(open(NEW / f"cells-val-m48.{suffix}.json"))
                  if c["cell"] in ch and c["arm"] == "random"} - done)
    selfc = {c["x1"]: c for c in json.load(open(NEW / f"cells-full-val.{suffix}.json")) if c["arm"] == "self"}

    def go(x):
        if x not in selfc:
            return {"x1": x, "error": "no repaired self cell"}
        try:
            return one_x1(store, selfc[x], "granite-4.2-8b", 5)
        except Exception as e:                                          # noqa: BLE001
            return {"x1": x, "error": f"{type(e).__name__}: {e}"[:300]}

    with ThreadPoolExecutor(workers) as ex:
        for r in ex.map(go, x1s):
            with open(out, "a") as f:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
            print("ref", r["x1"], r.get("ref"), r.get("votes"), r.get("error", ""), flush=True)


def cmd_val_subsets(suffix: str = "r69b"):
    """Eval cell files for the changed-cells comparison: the CHANGED cells of each repaired val file, minus in_set false
    (eval.allpairs does not read in_set). -> results/sft/gen5/val-<suffix>/cells-val-<name>-changed.json + counts.json"""
    d = OUT / f"val-{suffix}"
    d.mkdir(parents=True, exist_ok=True)
    counts = {}
    import re
    for name in ("m48", "gen2dist", "styleswap", "revcomp"):
        cells = json.load(open(NEW / f"cells-val-{name}.{suffix}.json"))
        if suffix in ("r69", "r69b"):
            ch = {m["new"] for m in _jl(NEW / f"mapping-val-{name}.{suffix}.jsonl") if m["changed"]}
            sel = [c for c in cells if c["cell"] in ch]
        else:   # r69g (complete files; its mapping lists reverts only): changed = X1 or served case id differs from the
            #     original val cell with the same stem id (results/pairs-v1/eval-val/cells-val-<name>.json)
            orig = {c["cell"]: c for c in json.load(open(ROOT / f"results/pairs-v1/eval-val/cells-val-{name}.json"))}
            stem = lambda i: re.sub(r"-r69[a-z]*$", "", i)
            sel = [c for c in cells if (c["x1"], c["x2"]) != (orig[stem(c["cell"])]["x1"], orig[stem(c["cell"])]["x2"])]
        keep = [c for c in sel if c.get("in_set") is not False]
        counts[name] = {"cells": len(cells), "changed": len(sel), "changed_out_of_set_dropped": len(sel) - len(keep),
                        "eval": len(keep), "by_arm": dict(Counter(c["arm"] for c in keep))}
        (d / f"cells-val-{name}-changed.json").write_text(json.dumps(keep, indent=1, ensure_ascii=False))
    (d / "counts.json").write_text(json.dumps(counts, indent=1))
    print(json.dumps(counts, indent=1))


def cmd_run_assemble(proc: str):
    """pipeline.sft.generate.assemble for a gen5 run dir, row by row: a row whose prompt cannot be built (its X1@v2 trace
    was moved out of the store by the val/test repair on 2026-12-16, results/backflip-repair/render-moved.jsonl) is
    skipped and logged in <run>/assemble-skipped.json (its gen4 row is kept). Same row fields as generate.assemble."""
    import traceback
    from pipeline.sft import generate as G
    from pipeline.sft import targets as T
    from pipeline.store import Store
    store = Store()
    run = OUT / proc
    cells = {c["cell"]: c for c in json.load(open(run / "cells.json"))}
    W = {r["cell"]: r for r in _jl(run / "write.jsonl")}
    V = {r["cell"]: r for r in _jl(run / "wv.jsonl")}
    rows, skipped = [], []
    for cid, v in V.items():
        if not v.get("target"):
            skipped.append({"cell": cid, "why": v.get("error") or "no target"})
            continue
        c, w = cells[cid], W[cid]
        try:
            p = T.prepare(store, c, aligned=w.get("aligner"))
        except Exception as e:                                          # noqa: BLE001
            skipped.append({"cell": cid, "why": f"{type(e).__name__}: {e}"[:300], "tb": traceback.format_exc()[-600:]})
            continue
        prompt = p.ep.generation_prompt
        target = T.drop_flips(v["target"])
        row = {"id": f"sft-{cid}", "cell": cid, "arm": c["arm"], "x1": c["x1"], "x2": c["x2"], "chain": c["chain"],
               "relation": v["relation"], "gold_choice": v["choice"], "target_choice": v.get("target_choice"),
               "source": v["source"], "gate": v.get("gate"), "format": "v4", "mode": "B", "policy": T.GRANITE,
               "prompt": prompt, "completion": target,
               "messages": [*p.ep.messages, {"role": "assistant", "content": p.ep.opener + target}], "tools": p.ep.tools}
        row["sha256"] = hashlib.sha256((prompt + "\x00" + target).encode()).hexdigest()
        rows.append(row)
    with open(run / "sft.jsonl", "w") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    (run / "assemble-skipped.json").write_text(json.dumps(skipped, indent=1))
    print(G.report(run))
    print({"rows": len(rows), "skipped": len(skipped)})


def cmd_delta_r69b():
    """Coordinator 2026-12-16 ~4:30 PM ET: move gen5's train cells from .r69 to .r69b (v3 rewording, route (ii)
    rewrites, out-of-set marks, C′ carry) as a DELTA: only rows whose live X1 or served case id differs between my r69
    cell and the r69b cell are regenerated (into results/sft/gen5/delta/<proc>/); rows marked in_set false are listed
    for dropping. Per row: r69b x1 / x2 from the gen3-m49 (or revised-comp) r69b file; full cells (with chain) from
    cells-full-train.r69b.json (g1, g2 sources, PV1 random) or the revised-comp file (RC1); G3- / G2L- / G3L- not_governed
    cells keep chain [x2]. -> results/sft/gen5/delta/delta.json"""
    import os
    tag = os.environ.get("GEN5_TAG", "r69b")
    D = OUT / os.environ.get("GEN5_DELTA_DIR", "delta")

    def mp(name):
        return {m["old"]: m for m in _jl(NEW / f"mapping-{name}-train.{tag}.jsonl")}

    def cl(name):
        return {c["cell"]: c for c in json.load(open(NEW / f"cells-{name}-train.{tag}.json"))}

    M49, C49 = mp("gen3-m49"), cl("gen3-m49")
    MRC, CRC = mp("revised-comp-train"), cl("revised-comp-train")
    MF, CF = mp("full"), cl("full")
    cells = src_cells()
    aff = {a["cell"]: a for a in affected()}
    out = {"g1": [], "g2": [], "ng": [], "rc": []}
    rows, oos = [], []
    for cell, a in aff.items():
        rc = cell.startswith("RC1-")
        m = (MRC if rc else M49).get(cell)
        n = (CRC if rc else C49).get(m["new"]) if m and m["changed"] else None
        if n is not None and n.get("flag_backflip_unrepaired") and n["flag_backflip_unrepaired"].get(
                "stripped_is_the_unrepaired_back_flip"):
            oos.append({"cell": cell, "arm": a["arm"], "reason": "distinguished: strips an unrepaired back-flip (r69b flag; "
                        "Peter 2026-12-16: drop when the gold depends on it)", "units": n["flag_backflip_unrepaired"].get("units")})
            continue
        if n is not None and n.get("in_set") is False:
            oos.append({"cell": cell, "arm": a["arm"], "reason": n.get("oos_reason"), "units": n.get("oos_units")})
            continue
        bx = (n["x1"], n["x2"]) if n else (a["x1"], a["x2"])
        mine = (a["new_x1"], a["new_x2"]) if not rc else (a["x1"], a["x2"])
        c = cells[cell]
        if a["proc"] == "g2":
            # r69b keeps the inline v1 strip as the served case and swaps X1 only (backflip_repair_cells.new_cell,
            # 2026-12-16). Compare what the prompt shows: X1, and the served card (minus its id) vs the one I trained.
            served_b = (n or c).get("served_case")
            g2c = {x["gen4_cell"]: x for x in json.load(open(OUT / "g2" / "cells.json"))} if (OUT / "g2" / "cells.json").exists() else {}
            served_mine = (g2c.get(cell) or {}).get("served_case") if a["regenerate"] else c.get("served_case")
            strip_id = lambda d: {k: v for k, v in (d or {}).items() if k != "id"}
            if bx[0] == mine[0] and strip_id(served_b) == strip_id(served_mine):
                continue
            rec = {"cell": cell, "arm": a["arm"], "proc": a["proc"], "r69": mine, "r69b": bx,
                   "why": "x1" if bx[0] != mine[0] else "served card"}
            if rec["why"] == "served card":
                # r69b keeps the v1 inline strip where my r69 re-stripped the repaired served case (X1@v2 itself for
                # self-sourced hard negatives; derived cases given the fact under Peter's rule). The re-strip follows
                # the gen2 recipe on the repaired case, so the r69 row is kept (flagged in delta.json).
                rec["skip"] = "kept r69 re-strip (r69b keeps the v1 inline strip)"
                rows.append(rec)
                continue
            nc = {k: v for k, v in (n or c).items()}
            src = cells[c["src_cell"]]
            nc.update(src_arm=c["src_arm"], src_cell=c["src_cell"], chain=src["chain"] if bx[1] == c["x2"] else None,
                      stripped=c.get("stripped"), strip_cond=c.get("strip_cond"), cell=f"{cell}-{tag}")
            if nc["chain"] is None:
                rec["skip"] = "r69b served case id differs from gen4's: no chain"
                rows.append(rec)
                continue
            nc["chain"] = [bx[0]] + list(nc["chain"][1:]) if nc["chain"][0] == c["x1"] else nc["chain"]
            nc.update(gen4_cell=cell, gen4_row=a["id"])
            out["g2"].append(nc)
            rows.append(rec)
            continue
        if bx == mine:
            continue
        rec = {"cell": cell, "arm": a["arm"], "proc": a["proc"], "r69": mine, "r69b": bx}
        if rc:
            nc = dict(n)
        elif cell.startswith("PV1-full") and a["proc"] in ("g1", "ng"):
            fm = MF.get(cell)
            nc = dict(CF[fm["new"]])
            assert (nc["x1"], nc["x2"]) == bx, (cell, nc["x1"], nc["x2"], bx)
        else:                                                 # G3- / G2L- / G3L- not_governed cells
            nc = {k: v for k, v in c.items() if k not in ("aligned",)}
            nc.update(cell=f"{cell}-{tag}", x1=bx[0], x2=bx[1], chain=[bx[1]], x1_has_trace=True)
        nc.update(gen4_cell=cell, gen4_row=a["id"])
        nc.pop("aligned", None)
        out[{"g1": "g1", "ng": "ng", "revised_kept": "rc"}[a["proc"]]].append(nc)
        rows.append(rec)
    for k, cs in out.items():
        (D / k).mkdir(parents=True, exist_ok=True)
        f = D / k / ("candidates.json" if k == "ng" else "cells.json")
        if f.exists():
            raise SystemExit(f"{f} exists")
        f.write_text(json.dumps(cs, indent=1, ensure_ascii=False))
    summ = {"delta_rows": {k: len(v) for k, v in out.items()}, "by_arm": dict(Counter(r["arm"] for r in rows if not r.get("skip"))),
            "skipped": [r for r in rows if r.get("skip")], "out_of_set": len(oos),
            "out_of_set_by_arm": dict(Counter(o["arm"] for o in oos))}
    (D / "delta.json").write_text(json.dumps({**summ, "rows": rows, "oos": oos}, indent=1, ensure_ascii=False))
    print(json.dumps(summ, indent=1))


def cmd_option_a():
    """Option (a) (main, 2026-12-16 evening, from audit RF2; Peter has not decided): distinguished rows whose stripped
    condition is a back-flip M69 REPAIRED (status pass) take their repaired-X1 cell (.r69f), as flip cells do under
    .r69g. Re-derives the rows (the matching rule of `unrepaired`, on repaired units), classifies them (parent = X1 or
    another parent; X1 repaired in .r69f or not), builds each changeable row's .r69f cell and its v4min prompt (the gen4
    pair with the live X1 swapped and the .r69f served card), and looks for an already generated target with exactly
    that prompt (results/sft/gen5/{g2,delta/g2}/sft.jsonl rebuilt to v4min). -> results/sft/gen5/option-a/"""
    import re
    from bench.schema import Case
    from pipeline.sft import targets as T
    from pipeline.store import Store
    store = Store()
    D = OUT / "option-a"
    D.mkdir(parents=True, exist_ok=True)
    last = {}
    for r in _jl(BFR / "repair.jsonl"):
        if r.get("ts", "") < CUTOFF and r["split"] == "train":
            last[r["P"]] = r
    units = {(u["P"], u["phi"]): u for u in json.loads((BFR / "units.json").read_text()) if u["split"] == "train"}
    byxf = defaultdict(list)
    for P, r in last.items():
        for x in r["results"]:
            if x.get("status") == "pass":
                u = units[(P, x["phi"])]
                byxf[u["xf"]].append(u)
    norm = lambda t: re.sub(r"\W+", " ", (t or "").lower()).strip()
    g5 = [r for r in _jl(OUT / "sft.jsonl") if r["arm"] == "distinguished"]
    cells, W = src_cells(), src_writes()
    f69 = {re.sub(r"-r69[a-z]*$", "", c["cell"]): c for c in json.load(open(NEW / "cells-gen3-m49-train.r69f.json"))}
    newr, _ = new_rows()                                  # every generated row (all dirs, later dirs win), v4min prompts
    out, cls = [], Counter()
    for r in g5:
        c = cells[r["cell"]]
        src = cells[c["src_cell"]]
        hit = [u for x in [*src["chain"], c["x2"]] for u in byxf.get(x, [])
               if (c["x2"] == u["xf"] and u["back_item"] in (c.get("stripped") or []))
               or norm(c.get("strip_cond")) == norm(u["back_if"])]
        if not hit:
            cls["no repaired back-flip stripped"] += 1
            continue
        own = any(u["P"] == c["x1"] for u in hit)
        n = f69.get(r["cell"])
        x1f = n["x1"] if n else c["x1"]
        k = ("parent is X1" if own else "other parent") + ("; X1 repaired in r69f" if x1f != c["x1"] else "; X1 not repaired")
        cls[k] += 1
        rec = {"cell": r["cell"], "id": r["id"], "class": k, "x1_v1": c["x1"], "x1_r69f": x1f,
               "units": [[u["P"], u["phi"], u["xf"]] for u in hit]}
        if x1f != c["x1"]:
            served = n.get("served_case") or c.get("served_case")
            p = T.prepare(store, c, call=_nollm, aligned=(W.get(r["cell"]) or {}).get("aligner"))
            C = p.built.C.model_copy(update={"case": Case.model_validate(served)})
            prompt = _episode(store, p.built.pair, C, x1=x1f).generation_prompt
            g = newr.get(r["cell"])
            rec["r69f_prompt_sha"] = hashlib.sha256(prompt.encode()).hexdigest()
            rec["generated"] = None if not g else {"cell": g["cell"], "src_run": g["src_run"], "x1": g["x1"],
                                                    "same_prompt": g["prompt"] == prompt}
            rec["cell_r69f"] = {**{k2: v for k2, v in n.items() if k2 != "aligned"}, "src_arm": c["src_arm"],
                                "src_cell": c["src_cell"], "stripped": c.get("stripped"), "strip_cond": c.get("strip_cond"),
                                "chain": [x1f] + list(src["chain"][1:]), "cell": f"{r['cell']}-r69f",
                                "gen4_cell": r["cell"], "gen4_row": r["id"]}
        out.append(rec)
    (D / "rows.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
    reuse = [x for x in out if (x.get("generated") or {}).get("same_prompt")]
    need = [x for x in out if x.get("cell_r69f") and not (x.get("generated") or {}).get("same_prompt")]
    (D / "need-cells.json").write_text(json.dumps([x["cell_r69f"] for x in need], indent=1, ensure_ascii=False))
    print({"distinguished_rows": len(g5), **dict(cls), "changeable": sum(1 for x in out if x.get("cell_r69f")),
           "generated_target_with_identical_prompt": len(reuse), "need_generation": len(need)})


def cmd_option_a_stage(write_config: bool, final: bool = False):
    """Stage option (a): gen5's rows with the 42 changeable distinguished rows on their .r69f cell (repaired X1@v2).
    40 reuse a generated, gated target with the identical prompt; the rest come from results/sft/gen5/option-a/run
    (Luna write done here; Granite W+V needs the GPU) and stay on gen5's row until that run has a target (reported).
    -> results/sft/gen5/{sft,golden}.v-option-a.jsonl, option-a/stage.json, config sft_lora.v10a-gen5-option-a-1ep.yaml"""
    from pipeline.sft.gen2_assemble import min_episode
    from pipeline.sft import targets as T
    from pipeline.store import Store
    from pipeline.sft.gen4_assemble import sizing, spec
    store = Store()
    D = OUT / "option-a"
    rows5 = _jl(OUT / "sft.jsonl")
    recs = {x["cell"]: x for x in json.load(open(D / "rows.json")) if x.get("cell_r69f")}
    newr, _ = new_rows()
    run = D / "run"
    W = {w["cell"]: w for w in _jl(run / "write.jsonl") if w.get("accepted")}
    V = {v["cell"]: v for v in _jl(run / "wv.jsonl") if v.get("target")}
    split = json.load(open(ROOT / "results/rl/split-proposal-v2/split.json"))["split"]
    allrecs = {x["cell"]: x for x in json.load(open(D / "rows.json"))}
    out, st, dropped = [], Counter(), []
    for r in rows5:
        g4c = r.get("gen4_cell") or r["cell"]
        xa = allrecs.get(g4c)
        if final and xa and xa["class"] == "other parent; X1 not repaired":
            # Peter 2026-12-16 ~6:30 PM ET: the repaired fact went into a transfer parent; no X1@v2 states it -> drop
            dropped.append({"id": r["id"], "cell": g4c, "units": xa["units"],
                            "why": "stripped back-flip repaired only in a transfer parent; X1 does not state it (Peter: drop)"})
            continue
        x = recs.get(g4c)
        if not x:
            out.append(r)
            continue
        g = newr.get(x["cell"])
        if (x.get("generated") or {}).get("same_prompt") and g:
            out.append(g)
            st["reused generated target (identical prompt)"] += 1
            continue
        c = x["cell_r69f"]
        cid = c["cell"]
        if cid in W and cid in V:
            p, ep = min_episode(store, c, W[cid].get("aligner"))
            comp = T.drop_flips(V[cid]["target"])
            fam = store.scenario(c["x1"]).family
            n = {**{k: r[k] for k in ("arm", "format", "prompt_scaffold", "mode")}, "id": f"sft-{cid}", "cell": cid,
                 "x1": c["x1"], "x2": c["x2"], "relation": V[cid]["relation"], "gold_choice": V[cid]["choice"],
                 "target_choice": V[cid].get("target_choice"), "source": V[cid]["source"], "policy": "granite-4.2-8b",
                 "src_run": "gen5-option-a", "grounded": False, "family": fam,
                 "part": "first" if split.get(fam) == "sft" else "unknown", "gen4_cell": x["cell"], "gen4_row": x["id"],
                 "cells_tag": "r69f", "chain": c.get("chain"), "prompt": ep.generation_prompt, "completion": comp,
                 "messages": [*ep.messages, {"role": "assistant", "content": ep.opener + comp}], "tools": ep.tools}
            n["sha256"] = hashlib.sha256((n["prompt"] + "\x00" + comp).encode()).hexdigest()
            out.append(n)
            st["new target (option-a/run)"] += 1
        else:
            out.append(r)
            st["PENDING Granite W+V (gen5 row kept)"] += 1
    assert len(out) == len(rows5) - len(dropped)
    sp, gp = (OUT / "sft.jsonl", OUT / "golden.jsonl") if final else (OUT / "sft.v-option-a.jsonl", OUT / "golden.v-option-a.jsonl")
    if final:
        (OUT / "versions").mkdir(exist_ok=True)
        for f_ in ("sft.jsonl", "golden.jsonl", "audit.json", "diff.json", "diff.md"):
            if (OUT / f_).exists():
                (OUT / f_).rename(OUT / "versions" / f_.replace(".", ".r69g-before-option-a.", 1))
        (D / "dropped-transfer-parent.json").write_text(json.dumps(dropped, indent=1))
    with open(sp, "w") as f:
        for r in out:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    with open(gp, "w") as f:
        for r in out:
            f.write(json.dumps({"id": r["id"], "prompt_text": r["prompt"], "completion": r["completion"], "prefill": "",
                                "meta": {"mode": "B", "format": r["format"], "arm": r["arm"], "source": r["source"],
                                         "cell": r["cell"], "sha256": r["sha256"], "part": "first", "scaffold": "v4min"}},
                               ensure_ascii=False) + "\n")
    sz = sizing(spec(), len(out))
    (D / ("final.json" if final else "stage.json")).write_text(json.dumps({"status": dict(st), "rows": len(out),
                                                                          "dropped": len(dropped), "sizing": sz}, indent=1))
    if final:
        import re as _re
        cfg = ROOT / "code/training/configs/sft_lora.v10-gen5-1ep.yaml"
        vdir = ROOT / "code/training/configs/versions"
        vdir.mkdir(exist_ok=True)
        old = cfg.read_text()
        (vdir / "sft_lora.v10-gen5-1ep.v2-r69g-before-option-a.yaml").write_text(old)
        body = old.split("\n", 1)[1]
        body = _re.sub(r"warmup_steps: \d+", f"warmup_steps: {sz['warmup_steps']}", body)
        body = _re.sub(r"num_decay_steps: \d+", f"num_decay_steps: {sz['decay_steps']}", body)
        head = (f"# LoRA SFT, v10-gen5-1ep (Claude subagent, 2026-12-16; pipeline.sft.gen5_assemble, option (a), Peter ~6:30 PM ET): "
                f"results/sft/gen5 = gen4 with the M69-repaired FLIP-FAMILY rows on the repaired X1 (164 same_domain_flip / "
                f"transfer_flip regenerated on .r69g; 42 distinguished on .r69f: {dict(st)}), every other row gen4's; dropped "
                f"61 (47 unrepaired back-flip, 14 case-record leaks) + {len(dropped)} distinguished whose back-flip was repaired "
                f"only in a transfer parent. {len(out)} rows, one epoch -> {sz['steps']} steps (gen4 282); warmup "
                f"{sz['warmup_steps']}, decay {sz['decay_steps']}, seed 0, sequential. Everything else as v9 (M72).\n")
        cfg.write_text(head + body)
        print("wrote", cfg)
    if write_config and not final:
        src = ROOT / "code/training/configs/sft_lora.v10-gen5-1ep.yaml"
        dst = ROOT / "code/training/configs/sft_lora.v10a-gen5-option-a-1ep.yaml"
        head = (f"# LoRA SFT, v10a-gen5-option-a-1ep (Claude subagent, 2026-12-16; STAGED, not trained; Peter has not "
                f"decided): v10-gen5-1ep on results/sft/gen5/golden.v-option-a.jsonl = gen5 with the 42 distinguished "
                f"rows whose stripped back-flip M69 repaired and whose X1 has a repaired version moved to their .r69f "
                f"cell (audit RF2 option (a)); {len(out)} rows, {sz['steps']} steps. Status {dict(st)}.\n"
                f"# (v10 header follows.)\n")
        dst.write_text(head + src.read_text())
    print({"rows": len(out), **dict(st), "sizing": sz})


def cmd_dist_fallback_check():
    """Main's check (2026-12-16 ~6:30 PM ET): does any gen5 train distinguished row match a back-flip unit only through the
    'missing item' fallback (the would_change item the served case lacks vs its X2 equals the unit's back item), not
    through `stripped` / strip_cond? Over ALL train units (repaired or not). -> results/sft/gen5/dist-fallback-check.json"""
    import re
    from pipeline.store import Store
    store = Store()
    units = [u for u in json.loads((BFR / "units.json").read_text()) if u["split"] == "train"]
    byxf = defaultdict(list)
    for u in units:
        byxf[u["xf"]].append(u)
    norm = lambda t: re.sub(r"\W+", " ", (t or "").lower()).strip()
    cells = src_cells()
    out, n = [], Counter()
    for r in _jl(OUT / "sft.jsonl"):
        if r["arm"] != "distinguished":
            continue
        c = cells[r.get("gen4_cell") or r["cell"]]
        src = cells[c["src_cell"]]
        X2 = store.scenario(c["x2"]).case
        served = c.get("served_case") or {}
        sw = {w["id"]: w for w in (served.get("flip_conditions") or {}).get("would_change") or []}
        missing = [w for w in X2.flip_conditions.would_change if w.id not in sw]
        cand = [u for x in [*src["chain"], c["x2"]] for u in byxf.get(x, [])]
        rule = [u for u in cand if (c["x2"] == u["xf"] and u["back_item"] in (c.get("stripped") or []))
                or norm(c.get("strip_cond")) == norm(u["back_if"])]
        fb = [u for u in cand if any((c["x2"] == u["xf"] and w.id == u["back_item"]) or norm(w.if_) == norm(u["back_if"])
                                     for w in missing)]
        k = (bool(rule), bool(fb))
        n[f"rule={k[0]} fallback={k[1]}"] += 1
        if k[1] and not k[0]:
            out.append({"cell": c["cell"], "missing": [w.id for w in missing], "units": [(u["P"], u["phi"], u["xf"]) for u in fb]})
    (OUT / "dist-fallback-check.json").write_text(json.dumps({"counts": dict(n), "extra": out}, indent=1))
    print(dict(n), "extra (fallback only):", len(out))


# ------------------------------------------------------------------------------------------------------------ assemble
# Generation dirs, in precedence order (later wins): main r69 runs, the 14-row retry, then the r69b delta.
#   (dir under results/sft/gen5, procedure, grounding dir or None)
GEN_DIRS = [("g1", "g1", "g1-ground"), ("g2", "g2", None), ("ng", "ng", None),
            ("g1-retry", "g1", "g1-retry-ground"),
            ("delta/g1", "g1", "delta/g1-ground"), ("delta/g2", "g2", None), ("delta/ng", "ng", None)]
# delta/rc (25 revised-family rows regenerated for the C′ carry) is NOT used: Peter 2026-12-16 evening undid the carry;
# revised-family rows stay gen4's rows (.r69f).


def new_rows() -> tuple[dict, list[dict]]:
    """gen4 cell id -> the regenerated row (v4min prompt + target), and the per-row fallback log. A gen4 cell attempted
    in a later dir whose attempt failed falls back to the gen4 row (not to an earlier dir's row)."""
    from pipeline.sft import targets as T
    from pipeline.sft.gen2_assemble import min_episode
    from pipeline.store import Store
    store = Store()
    split = json.load(open(ROOT / "results/rl/split-proposal-v2/split.json"))["split"]
    out, log, src = {}, [], {}
    for sub, proc, gdir in GEN_DIRS:
        d = OUT / sub
        f = d / ("candidates.json" if (d / "candidates.json").exists() else "cells.json")   # ng: every M48 candidate
        if not f.exists():
            continue
        allc = json.load(open(f))
        cells = {c["cell"]: c for c in json.load(open(d / "cells.json"))} if (d / "cells.json").exists() else {}
        W = {w["cell"]: w for w in _jl(d / "write.jsonl") if w.get("accepted")}
        V = {v["cell"]: v for v in _jl(d / "wv.jsonl") if v.get("target")}
        G = {g["id"]: g["completion"] for g in _jl(OUT / gdir / "ground-map.jsonl")} if gdir else {}
        attempted = {c["gen4_cell"] for c in allc}
        for g4 in attempted:                       # a later attempt supersedes an earlier row, success or not
            out.pop(g4, None)
        for c in allc:
            cid = c["cell"]
            if cid not in cells:
                log.append({"gen4_cell": c["gen4_cell"], "cell": cid, "dir": sub, "why": "M48: not far in both samples"})
                continue
            w, v = W.get(cid), V.get(cid)
            if not (w and v):
                log.append({"gen4_cell": c["gen4_cell"], "cell": cid, "dir": sub,
                            "why": "no accepted write" if not w else "no wv target"})
                continue
            try:
                p, ep = min_episode(store, c, w.get("aligner"))
            except Exception as e:                                      # noqa: BLE001
                log.append({"gen4_cell": c["gen4_cell"], "cell": cid, "dir": sub, "why": f"prompt: {type(e).__name__}: {e}"[:200]})
                continue
            nocase = proc == "ng"
            comp = v["target"] if nocase else T.drop_flips(v["target"])
            grounded = False
            if gdir and f"sft-{cid}" in G:
                comp, grounded = G[f"sft-{cid}"], True
            fam = store.scenario(c["x1"]).family
            row = {"id": f"sft-{cid}", "cell": cid, "arm": c["arm"], "x1": c["x1"], "x2": c["x2"],
                   "relation": "not_governed" if nocase else v["relation"],
                   "gold_choice": v.get("gold_choice") if nocase else v["choice"],
                   "target_choice": v.get("target_choice"), "source": v["source"],
                   "policy": v.get("policy") or "granite-4.2-8b", "src_run": f"gen5-{sub}", "grounded": grounded,
                   "format": "v4", "prompt_scaffold": "v4min", "mode": "B", "family": fam,
                   "part": "first" if split.get(fam) == "sft" else "second" if split.get(fam) == "rl" else "unknown",
                   "gen4_cell": c["gen4_cell"], "gen4_row": c["gen4_row"], "repair_m69": c.get("repair_m69"),
                   "cells_tag": "r69b" if sub.startswith("delta") else "r69", "chain": c.get("chain"),
                   "served_n_would_change": len(p.built.C.case.flip_conditions.would_change),
                   "served_n_would_not_change": len(p.built.C.case.flip_conditions.would_not_change),
                   "prompt": ep.generation_prompt, "completion": comp,
                   "messages": [*ep.messages, {"role": "assistant", "content": ep.opener + comp}], "tools": ep.tools}
            row["sha256"] = hashlib.sha256((row["prompt"] + "\x00" + comp).encode()).hexdigest()
            out[c["gen4_cell"]] = row
    return out, log


def _verdict(text: str) -> dict:
    from pipeline.sft import targets as T
    return T.parse_docs(text).get("verdict") or {}


# Peter 2026-12-16 evening (.r69g): the repaired X1 is used ONLY in flip cells; every other arm stays on gen4's v1 row.
REGEN_ARMS = {"same_domain_flip", "transfer_flip"}


def cmd_assemble(write_config: bool, dry_run: bool):
    """gen4's rows in gen4's order; regenerated rows swapped in at their gen4 positions; rows whose gold depends on an
    unrepaired back-flip dropped (Peter 2026-12-16 ~4 PM ET; `unrepaired`)."""
    from pipeline.sft.gen4_assemble import _split, audit, base_items, sizing, spec
    base = gen4_rows()
    aff = {a["cell"]: a for a in affected()}
    drop = {r["cell"]: r for r in json.loads((OUT / "unrepaired-drop.json").read_text())["rows"] if r["drop"]}
    new, log = new_rows()
    attempted_delta = {c["gen4_cell"] for sub in ("delta/g1", "delta/g2", "delta/ng")
                       for f in ("cells.json", "candidates.json") if (OUT / sub / f).exists()
                       for c in json.load(open(OUT / sub / f))}
    rows, kept, dropped, unused = [], Counter(), Counter(), Counter()
    for r in base:
        a = aff[r["cell"]]
        if r["cell"] in drop:
            dropped[r["arm"]] += 1
            continue
        if r["cell"] in new and r["arm"] in REGEN_ARMS:
            n = new[r["cell"]]
            assert n["part"] == r["part"] == "first", (r["id"], n["part"])
            assert n["arm"] == r["arm"], (r["id"], n["arm"], r["arm"])
            rows.append(n)
        else:
            if r["arm"] in REGEN_ARMS and (a["regenerate"] or r["cell"] in attempted_delta):
                kept[r["arm"]] += 1
            elif r["cell"] in new:
                unused[r["arm"]] += 1
            rows.append(r)
    # exclusions (data/datasets/pairs-v1/exclusions.json; Peter 2026-12-16): the POW-execution family out of set, and the
    # case-record-leak scenarios (R143/O80/M66) with their listed gen4 rows. A row goes if its gen4 id is listed, or its
    # X1, served case or chain is (any version of) an excluded scenario or in an excluded family.
    EX = json.loads((ROOT / "data/datasets/pairs-v1/exclusions.json").read_text())
    fams = [e["family"] for e in EX.get("excluded_families", [])]
    leak = EX.get("case_record_leaks", {})
    leak_sc = {x.rsplit("@", 1)[0] for x in leak.get("scenarios", [])}
    leak_ids = set(leak.get("gen4_rows", []))
    scells = src_cells()
    excl = {}
    for r in rows:
        g4id = (aff.get(r.get("gen4_cell") or r["cell"]) or {}).get("id")
        ch = r.get("chain") if r.get("src_run", "").startswith("gen5") else (scells.get(r["cell"]) or {}).get("chain")
        ids = [r["x1"], r["x2"], *(ch if isinstance(ch, list) else [])]
        if g4id in leak_ids:
            excl[r["id"]] = "case_record_leaks.gen4_rows"
        elif any(str(i).rsplit("@", 1)[0] in leak_sc for i in ids):
            excl[r["id"]] = "case_record_leaks.scenarios"
        elif any(f in str(i) for f in fams for i in ids):
            excl[r["id"]] = "excluded_families"
    excluded_by = Counter(excl.values())
    excluded_arm = Counter(r["arm"] for r in rows if r["id"] in excl)
    print(f"excluded (exclusions.json): {len(excl)} {dict(excluded_by)} by arm {dict(excluded_arm)}; "
          f"listed gen4 leak rows present in gen4: {len(leak_ids & {x['id'] for x in base})} of {len(leak_ids)}")
    rows = [r for r in rows if r["id"] not in excl]
    for a_, n_ in excluded_arm.items():
        dropped[a_] += n_
    drop = {**drop, **{f"excl:{i}": None for i in excl}}
    assert len(rows) == len(base) - len(drop), (len(rows), len(base), len(drop))
    assert Counter(r["arm"] for r in rows) == Counter(r["arm"] for r in base) - dropped
    ids = Counter(r["id"] for r in rows)
    assert max(ids.values()) == 1
    for r in rows:
        if r.get("src_run", "").startswith("gen5"):
            for sid in {r["x1"], r["x2"]}:
                assert _split(sid) == "train", (r["id"], sid)
    regen = [r for r in rows if r.get("src_run", "").startswith("gen5")]
    sz = sizing(spec(), len(rows))
    print(f"rows {len(rows)} = gen4 {len(base)} - dropped (47 unrepaired back-flip + exclusions.json) {sum(dropped.values())} {dict(dropped)}; "
          f"regenerated {len(regen)} {dict(Counter(r['arm'] for r in regen))}; regeneration failed -> gen4 row kept "
          f"{sum(kept.values())} {dict(kept)}; regenerated but NOT used (non-flip arm, Peter's .r69g ruling) "
          f"{sum(unused.values())} {dict(unused)}; fallback log {len(log)}; training {sz}")
    if dry_run:
        return
    for p in (OUT / "sft.jsonl", OUT / "golden.jsonl"):
        if p.exists():
            raise SystemExit(f"{p} exists: version it before rewriting")
    with open(OUT / "sft.jsonl", "w") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    with open(OUT / "golden.jsonl", "w") as f:
        for r in rows:
            f.write(json.dumps({"id": r["id"], "prompt_text": r["prompt"], "completion": r["completion"], "prefill": "",
                                "meta": {"mode": "B", "format": r["format"], "arm": r["arm"], "source": r["source"],
                                         "cell": r["cell"], "sha256": r["sha256"], "part": "first", "scaffold": "v4min"}},
                               ensure_ascii=False) + "\n")
    cache = {}
    a4, a5 = audit(base_items(base), cache), audit(base_items(rows), cache)
    (OUT / "audit.json").write_text(json.dumps({"gen4": a4, "gen5": a5, "kept_gen4_row": dict(kept),
                                                "dropped": dict(dropped), "excluded": excl, "regenerated_unused_nonflip": dict(unused), "fallback_log": log,
                                                "sizing": sz}, indent=1))
    if write_config:
        import re
        src_cfg = ROOT / "code/training/configs/sft_lora.v9-gen4-1ep.yaml"
        dst = ROOT / "code/training/configs/sft_lora.v10-gen5-1ep.yaml"
        if dst.exists():
            raise SystemExit(f"{dst} exists: version it first")
        txt = src_cfg.read_text()
        txt = re.sub(r"warmup_steps: \d+", f"warmup_steps: {sz['warmup_steps']}", txt)
        txt = re.sub(r"num_decay_steps: \d+", f"num_decay_steps: {sz['decay_steps']}", txt)
        head = (f"# LoRA SFT, v10-gen5-1ep (Claude subagent, 2026-12-16; written by pipeline.sft.gen5_assemble): v9-gen4-1ep on "
                f"results/sft/gen5 = gen4 with the FLIP rows whose cell the M69 back-flip repair changed regenerated on "
                f".r69g ({len(regen)} rows: {dict(Counter(r['arm'] for r in regen))}; every other arm is gen4's row, Peter "
                f"2026-12-16 evening) and the "
                f"{sum(dropped.values())} rows dropped (Peter 2026-12-16): the 47 whose gold depends on a back-flip route (i) could "
                f"not repair (r69b out-of-set flips + flagged distinguished) and {len(excl)} under exclusions.json "
                f"({dict(excluded_by)}); by arm {dict(dropped)}. {len(rows)} rows, one epoch -> {sz['steps']} steps (gen4: 282); "
                f"warmup {sz['warmup_steps']} (5%), cosine decay over the last {sz['decay_steps']} (10%), seed 0, sequential "
                f"order. Everything else as v9 (M72).\n# (v9 header follows.)\n")
        dst.write_text(head + txt)
        print(f"wrote {dst}")


def cmd_diff():
    """gen5 vs gen4 row by row: rows changed per arm; verdict choice / relation changes (parsed from the completions)."""
    g4 = {r["cell"]: r for r in gen4_rows()}
    g5 = _jl(OUT / "sft.jsonl")
    by = defaultdict(Counter)
    det = []
    drop = json.loads((OUT / "unrepaired-drop.json").read_text())["rows"]
    for d in drop:
        if d["drop"]:
            by[d["arm"]]["dropped_unrepaired"] += 1
    for r in g5:
        src = g4.get(r.get("gen4_cell") or r["cell"])
        a = r["arm"]
        by[a]["rows"] += 1
        if r.get("src_run", "").startswith("gen5"):
            by[a]["regenerated"] += 1
            v4, v5 = _verdict(src["completion"]), _verdict(r["completion"])
            ch = str(v4.get("choice")) != str(v5.get("choice"))
            rl = str(v4.get("relation")) != str(v5.get("relation"))
            by[a]["choice_changed"] += ch
            by[a]["relation_changed"] += rl
            by[a]["completion_identical"] += src["completion"] == r["completion"]
            by[a][f"source:{r['source']}"] += 1
            by[a]["grounded"] += bool(r.get("grounded"))
            det.append({"gen4_cell": src["cell"], "cell": r["cell"], "arm": a, "choice4": v4.get("choice"),
                        "choice5": v5.get("choice"), "relation4": v4.get("relation"), "relation5": v5.get("relation"),
                        "target_is_gold4": src.get("target_choice") == src.get("gold_choice"),
                        "target_is_gold5": r.get("target_choice") == r.get("gold_choice"), "source": r["source"]})
        elif r["sha256"] != src["sha256"]:
            by[a]["unexpected_change"] += 1
    (OUT / "diff.json").write_text(json.dumps({"by_arm": {a: dict(c) for a, c in by.items()}, "rows": det}, indent=1))
    cols = ["rows", "dropped_unrepaired", "regenerated", "choice_changed", "relation_changed", "grounded", "completion_identical", "unexpected_change"]
    L = ["| arm | " + " | ".join(cols) + " |", "|---" * (len(cols) + 1) + "|"]
    tot = Counter()
    for a in sorted(by):
        L.append(f"| {a} | " + " | ".join(str(by[a][k]) for k in cols) + " |")
        tot.update(by[a])
    L.append("| **all** | " + " | ".join(str(tot[k]) for k in cols) + " |")
    (OUT / "diff.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["option-a-final", "dist-fallback-check", "option-a-stage", "option-a", "delta-r69b", "run-assemble", "val-subsets", "nocase-ref-val", "m48-val", "m48-v1recheck", "unrepaired", "check-r69", "gold-unchanged", "affected", "cells", "g2cells", "m48", "assemble", "diff"])
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--write-config", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--proc", default="g1", help="run-assemble: g1 | g2")
    ap.add_argument("--suffix", default="r69", help="m48-val / nocase-ref-val / val-subsets: val cell file suffix (r69 | r69b)")
    ap.add_argument("--base", default="", help="g2cells / m48 / run-assemble: a subfolder of results/sft/gen5 (e.g. delta)")
    a = ap.parse_args(argv)
    global OUT
    if a.base:
        OUT = OUT / a.base
    {"nocase-ref-val": lambda: cmd_nocase_ref_val(a.workers, a.suffix), "m48-val": lambda: cmd_m48_val(a.workers, a.suffix),
     "val-subsets": lambda: cmd_val_subsets(a.suffix), "run-assemble": lambda: cmd_run_assemble(a.proc), "delta-r69b": cmd_delta_r69b, "option-a": cmd_option_a, "dist-fallback-check": cmd_dist_fallback_check, "option-a-stage": lambda: cmd_option_a_stage(a.write_config), "option-a-final": lambda: cmd_option_a_stage(False, True), "m48-v1recheck": lambda: cmd_m48_v1recheck(a.workers), "unrepaired": cmd_unrepaired, "check-r69": cmd_check_r69, "gold-unchanged": cmd_gold_unchanged, "affected": cmd_affected, "cells": cmd_cells, "g2cells": cmd_g2cells, "m48": lambda: cmd_m48(a.workers),
     "assemble": lambda: cmd_assemble(a.write_config, a.dry_run), "diff": cmd_diff}[a.cmd]()


if __name__ == "__main__":
    main()
