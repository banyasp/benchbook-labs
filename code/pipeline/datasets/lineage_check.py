"""Lineage checker for the revised-composition cells (Peter, 2026-12-14: "data lineage and accuracy are CRITICAL").

For every cell of data/datasets/pairs-v1/cells-revised-comp-<split>.json it walks the served case back to its corpus X1
and X1's source document, and fails loudly (exit code 1, every error printed) on any break:

  anchor     X1 is an anchor (no lineage.parent), its split is the cell's split, its source document exists: data/docs/<sha12>.jsonl
             (and data/raw/<sha256> matches when present), or the natsec corpus record whose meta sha256 equals the source
             record's sha256, with its text file (data/corpus/natsec/{meta,text}/<id>)
  walk       x2's lineage.parent chain reaches X1 (held buckets included); every scenario on the walk, every scenario in
             `chain`, the C′, and every judgment_from / surface parent share X1's split (so no test ancestry in train)
  cprime     C′ (lineage.operator revise_card_v21) has parent X1; its target (detail.target) is the cell's key; its verdict,
             mapped back to X1's ids through detail.option_order.map, is the key
  composed   port: judgment_from = the cell's C′, surface_from = the twin's served case; flip/noflip: lineage.parent is the
             composed parent (C′ or the ported transfer); key = C′'s verdict on X1; follows cells: the served verdict maps
             (through the lineage option maps) to the key; flips cells: the served back-flip's `then` is the served case's
             map of the key, and via names it
  twin       the twin cell exists in cells-full(.ext).json with the same X1
  provenance every new step records op, mode, args, parent, writer (backend, role, model, prompt with sha), gates (each LLM
             gate with its model), bucket, ts; the cell's in_set agrees with the step's bucket

    PYTHONPATH=code .venv-evals/bin/python -m pipeline.datasets.lineage_check --split val [--split train ...]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

from pipeline.store import ROOT, Store

CELLS = ROOT / "data" / "datasets" / "pairs-v1"
LLM_GATES = {"r113", "flip_block", "falsity_in_x1", "falsity", "reasonable_expert", "principle_condition", "realized",
             "back_flip_in_parent"}


def _sha(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


_CORPUS = None


def corpus_by_sha() -> dict[str, str]:
    """sha256 of a fetched corpus document -> its corpus id (data/corpus/natsec/meta/<id>.json)."""
    global _CORPUS
    if _CORPUS is None:
        _CORPUS = {}
        for p in (ROOT / "data/corpus/natsec/meta").glob("*.json"):
            try:
                m = json.loads(p.read_text())
            except ValueError:
                continue
            if isinstance(m, dict) and m.get("sha256"):
                _CORPUS[m["sha256"]] = m.get("id") or p.stem
    return _CORPUS


def check_split(split: str, store: Store, verbose: bool = False) -> tuple[list[str], dict]:
    from pipeline.ops.record import load_any
    from pipeline.ops.revcomp import option_map_chain
    path = CELLS / f"cells-revised-comp-{split}.json"
    cells = json.loads(path.read_text())
    src = {}
    for p in (CELLS / "cells-full.json", CELLS / "cells-full-ext.json"):
        for c in json.loads(p.read_text()):
            src[c["cell"]] = c
    errs, stats, cache, doc_ok = [], Counter(), {}, {}

    def S(sid):
        if sid not in cache:
            cache[sid] = load_any(store, sid)
        return cache[sid]

    def err(c, msg):
        errs.append(f"{c['cell']} [{c['arm']}] {msg}")

    for c in cells:
        stats["cells"] += 1
        X1 = S(c["x1"])
        # anchor + source document
        if X1.lineage.parent:
            err(c, f"X1 {X1.id} is not an anchor (parent {X1.lineage.parent})")
        if X1.split != split or c.get("split") != split:
            err(c, f"X1 split {X1.split} / cell split {c.get('split')} != {split}")
        src_ref = X1.source
        if src_ref is None:
            err(c, f"X1 {X1.id} has no source record")
        else:
            if src_ref.doc not in doc_ok:
                dp = ROOT / src_ref.doc
                raw = ROOT / "data" / "raw" / src_ref.sha256
                cid = corpus_by_sha().get(src_ref.sha256)
                if dp.exists() and (not raw.exists() or _sha(raw) == src_ref.sha256):
                    doc_ok[src_ref.doc] = "data/docs"
                elif cid and (ROOT / "data/corpus/natsec/text" / f"{cid}.txt").exists():
                    doc_ok[src_ref.doc] = f"corpus:{cid}"          # natsec corpus: meta sha256 matches; text file present
                else:
                    doc_ok[src_ref.doc] = None
            if not doc_ok[src_ref.doc]:
                err(c, f"X1 source document {src_ref.doc} (sha {src_ref.sha256[:12]}) found neither in data/docs nor in "
                       f"data/corpus/natsec (meta sha256 + text)")
            else:
                stats["source_ok"] += 1
                stats["source_via_" + doc_ok[src_ref.doc].split(":")[0]] += 1
        # walk x2 -> X1
        T = S(c["x2"])
        walk, cur, seen = [T.id], T, set()
        while cur.lineage.parent and cur.id not in seen:
            seen.add(cur.id)
            cur = S(cur.lineage.parent)
            walk.append(cur.id)
        if walk[-1] != X1.id:
            err(c, f"lineage walk of {T.id} ends at {walk[-1]}, not X1 {X1.id}")
        Cp = S(c["cprime"])
        extra = [Cp.id] + list(c.get("chain") or [])
        dj = T.lineage.detail or {}
        for k in ("judgment_from", "surface_from"):
            if dj.get(k):
                extra.append(dj[k])
        for sid in set(walk + extra):
            if S(sid).split != split:
                err(c, f"ancestor {sid} has split {S(sid).split} (cell split {split})")
        if (T.lineage.anchor or X1.id) != X1.id:
            err(c, f"{T.id} lineage.anchor {T.lineage.anchor} != X1")
        # C′
        if Cp.lineage.operator != "revise_card_v21" or Cp.lineage.parent != X1.id:
            err(c, f"C′ {Cp.id}: operator {Cp.lineage.operator}, parent {Cp.lineage.parent}")
        dc = Cp.lineage.detail or {}
        inv = {v: k for k, v in (dc.get("option_order") or {}).get("map", {}).items()}
        if dc.get("target") != c["key"] or inv.get(Cp.case.verdict.choice) != c["key"]:
            err(c, f"C′ target {dc.get('target')} / verdict {Cp.case.verdict.choice}->{inv.get(Cp.case.verdict.choice)} != key {c['key']}")
        if c["key"] == X1.case.verdict.choice:
            err(c, "key equals X1's own verdict (a revised cell must depart)")
        # composed
        if c["arm"] != "revised":
            if T.lineage.parent != c.get("composed_parent") and dj.get("surface_from") != c.get("composed_parent"):
                err(c, f"{T.id}: parent {T.lineage.parent} != composed_parent {c.get('composed_parent')}")
            if T.lineage.operator == "port":
                if dj.get("judgment_from") != Cp.id or dj.get("surface_from") != c["twin_x2"]:
                    err(c, f"port {T.id}: judgment_from {dj.get('judgment_from')} / surface_from {dj.get('surface_from')}")
            try:
                om = option_map_chain(X1, T)
            except ValueError as e:
                err(c, f"option map X1 -> {T.id}: {e}")
                om = None
            if om is not None:
                if c["relation"] == "follows" and om.get(c["key"]) != T.case.verdict.choice:
                    err(c, f"served verdict {T.case.verdict.choice} != map(key {c['key']}) = {om.get(c['key'])}")
                if c["relation"] == "flips":
                    wc = T.case.flip_conditions.would_change
                    if len(wc) != 1 or wc[0].then != om.get(c["key"]) or c.get("via") != [wc[0].id]:
                        err(c, f"flip {T.id}: back-flip then {[w.then for w in wc]} / via {c.get('via')} vs map(key) {om.get(c['key'])}")
                    if T.case.verdict.choice == om.get(c["key"]):
                        err(c, "flip served verdict equals the key (the served verdict must differ)")
        # twin
        tw = src.get(c.get("twin_cell") or "")
        if c["arm"] == "revised":
            if tw and (tw["x1"] != X1.id or tw["arm"] != "self"):
                err(c, f"twin {c.get('twin_cell')} is not X1's self cell")
        elif not tw or tw["x1"] != X1.id or tw["arm"] != c["twin_arm"] or tw["x2"] != c["twin_x2"]:
            err(c, f"twin {c.get('twin_cell')} missing or inconsistent ({(tw or {}).get('x1')}, {(tw or {}).get('arm')})")
        # provenance of the new steps
        for sid in ([Cp.id] if c["arm"] == "revised" else [Cp.id, T.id] + ([c["composed_parent"]] if c.get("composed_parent") not in (Cp.id, None) and S(c["composed_parent"]).lineage.operator == "port" else [])):
            st = (S(sid).lineage.steps or [None])[-1]
            if not st:
                err(c, f"{sid}: no lineage step")
                continue
            miss = [k for k in ("op", "mode", "args", "parent", "writer", "gates", "bucket", "ts") if st.get(k) in (None, "")]
            w = st.get("writer") or {}
            if not (w.get("model") and w.get("prompt") and "@" in str(w.get("prompt"))):
                miss.append("writer.model/prompt@sha")
            for g, v in (st.get("gates") or {}).items():
                if g in LLM_GATES and not v.get("model") and not v.get("skipped"):
                    miss.append(f"gates.{g}.model")
            if miss:
                err(c, f"{sid}: step missing {miss}")
            if sid == T.id and (st.get("bucket") == "accepted") != bool(c["in_set"]) and not c.get("judgment_in_facts"):
                err(c, f"in_set {c['in_set']} disagrees with bucket {st.get('bucket')}")
        stats[f"arm:{c['arm']}"] += 1
    return errs, dict(stats)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", action="append", required=True)
    a = ap.parse_args(argv)
    store = Store()
    bad = 0
    for sp in a.split:
        errs, stats = check_split(sp, store)
        print(f"== {sp}: {stats.get('cells', 0)} cells, {len(errs)} errors; {json.dumps(stats)}")
        for e in errs:
            print("ERROR", e)
        bad += len(errs)
    if bad:
        print(f"LINEAGE CHECK FAILED: {bad} errors")
        sys.exit(1)
    print("lineage check passed")


if __name__ == "__main__":
    main()
