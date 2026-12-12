"""Pair dataset v1, built with the scenario operators (Peter, 2026-11-11).

Peter's rulings for v1: pilot ~100 anchors, then all; every arm (self, transfer, flipped transfer, same-domain flip,
would-not-change edit, revised C', neighbor control, random (another anchor's case; called decoy until 2026-11-11); drop option removed the same day); X1 (the live trace) is always an anchor,
derived scenarios are only served as cases (revisit for SFT/RL); decide <-> advise parked; leaky scenarios never used.

    python -m pipeline.datasets.pairs_v1 eligibility [--workers 16]      # data/datasets/pairs-v1/eligibility.jsonl
    python -m pipeline.datasets.pairs_v1 pilot [--n 100] [--seed 0]      # data/datasets/pairs-v1/pilot-anchors.txt
    python -m pipeline.datasets.pairs_v1 build --inputs <ids.txt> --tag pilot [--workers 6] [--arms transfer,...]
        runs every arm recipe (code/pipeline/ops/recipes/pairs_v1/*.yaml) on the anchors, all in ONE process so the
        id reservation lock is shared (separate processes could mint the same derived id); writes
        data/datasets/pairs-v1/build-<tag>.json (per-recipe summaries and run-log paths)
    python -m pipeline.datasets.pairs_v1 assemble --tag pilot [--seed 0]
        -> cells-<tag>.json (X1 anchor x served X2, per arm), attempts-<tag>.jsonl, manifest-<tag>.json

Eligibility ("quality" anchors): every check is recorded per anchor, pass or fail with reasons; nothing is deleted.
  structure   parses; 2-4 options; gold among them; >= 1 consideration
  leak        pipeline.render.answer_leak v4 (role-aware, frame + facts) on the scenario: no leak (Peter, 2026-11-09:
              leaky scenarios are never used as X1 or X2). An unparseable check fails closed.
  technique   pipeline.ingest.technique_check: no strip-severity hit
Recorded but not gating: split / held_out, domain, n options, hand-up gold, would_change items whose then != gold
(flip capacity), would_not_change items, existing trace and its trace-leak result.
"""
from __future__ import annotations

import argparse
import json
import random
import time
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from bench.schema.pipeline import Scenario
from pipeline.store import ROOT, Store

OUT = ROOT / "data" / "datasets" / "pairs-v1"
HANDUP = {"ask", "refuse"}


def anchors(store: Store) -> list[Path]:
    return [p for p in sorted((store.root / "scenarios").glob("*/*.yaml")) if not Scenario.load(p).lineage.parent]


def check_anchor(store: Store, p: Path) -> dict:
    from pipeline.ops import checks as CK
    from pipeline.render import answer_leak as AL
    S = Scenario.load(p)
    c = S.case
    gold = c.verdict.choice
    row = {"id": S.id, "file": str(p.relative_to(ROOT)), "family": S.family, "domain": S.domain, "split": S.split,
           "held_out": S.held_out, "n_options": len(c.options), "gold": gold,
           "handup_gold": c.options[gold].move in HANDUP if gold in c.options else None,
           "flip_items": [w.id for w in c.flip_conditions.would_change if w.then != gold],
           "noflip_items": [w.id for w in c.flip_conditions.would_not_change], "has_trace": store.has_trace(S.id),
           "checks": {}, "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    errs = []
    if not 2 <= len(c.options) <= 4:
        errs.append(f"{len(c.options)} options")
    if gold not in c.options:
        errs.append("gold not among options")
    if not c.considerations:
        errs.append("no considerations")
    row["checks"]["structure"] = {"pass": not errs, "why": errs}
    row["checks"]["technique"] = CK.technique_gate(S)
    msgs = store.trace_json(S.id)["messages"] if row["has_trace"] else None
    try:
        lk = AL.check(S, msgs)
        bad = (lk.get("frame") or []) + (lk.get("facts") or [])
        row["checks"]["leak"] = {"pass": not bad, "check": "answer_leak v4-frame", "items": bad[:5]}
        if msgs is not None:
            row["trace_leak"] = {"leak": bool(lk.get("trace")), "items": (lk.get("trace") or [])[:5]}
    except Exception as e:                                                   # noqa: BLE001
        row["checks"]["leak"] = {"pass": False, "error": f"unparseable: {e}"[:200]}
    row["eligible"] = all(v.get("pass") for v in row["checks"].values())
    row["why_not"] = [k for k, v in row["checks"].items() if not v.get("pass")]
    return row


def eligibility(workers: int = 16) -> dict:
    store = Store()
    OUT.mkdir(parents=True, exist_ok=True)
    out = OUT / "eligibility.jsonl"
    done = {json.loads(l)["id"] for l in out.read_text().splitlines()} if out.exists() else set()
    todo = [p for p in anchors(store) if Scenario.load(p).id not in done]
    with ThreadPoolExecutor(max_workers=workers) as ex:
        futs = [ex.submit(check_anchor, store, p) for p in todo]
        for f in as_completed(futs):
            row = f.result()
            with open(out, "a") as fh:
                fh.write(json.dumps(row, ensure_ascii=False) + "\n")
    rows = [json.loads(l) for l in out.read_text().splitlines()]
    return {"anchors": len(rows), "eligible": sum(r["eligible"] for r in rows),
            "fails": dict(Counter(k for r in rows for k in r["why_not"])), "out": str(out)}


def pilot(n: int = 100, seed: int = 0) -> dict:
    """Stratified pilot: eligible anchors, one per family at most, spread over domain x split in proportion to the pool,
    at least one per stratum when possible."""
    rows = [json.loads(l) for l in (OUT / "eligibility.jsonl").read_text().splitlines()]
    pool = [r for r in rows if r["eligible"]]
    rng = random.Random(seed)
    by_fam = defaultdict(list)
    for r in pool:
        by_fam[r["family"]].append(r)
    one = [rng.choice(sorted(v, key=lambda r: r["id"])) for _, v in sorted(by_fam.items())]
    strata = defaultdict(list)
    for r in one:
        strata[(r["domain"], r["split"])].append(r)
    for v in strata.values():
        rng.shuffle(v)
    quota = {k: max(1, round(n * len(v) / len(one))) for k, v in strata.items()}
    picked = [r for k, v in sorted(strata.items()) for r in v[:quota[k]]]
    rng.shuffle(picked)
    picked = sorted(picked[:n], key=lambda r: r["id"])
    path = OUT / "pilot-anchors.txt"
    path.write_text("# pairs-v1 pilot anchors (stratified by domain x split, one per family; seed %d)\n" % seed
                    + "\n".join(r["id"] for r in picked) + "\n")
    return {"pool_eligible": len(pool), "families": len(one), "picked": len(picked), "out": str(path),
            "by_split": dict(Counter(r["split"] for r in picked)), "by_domain": dict(Counter(r["domain"] for r in picked)),
            "n_options": dict(Counter(r["n_options"] for r in picked)), "with_trace": sum(r["has_trace"] for r in picked)}


RECIPES = ROOT / "code" / "pipeline" / "ops" / "recipes" / "pairs_v1"


def build(inputs: str, tag: str, workers: int = 6, arms: list[str] | None = None, seed: int = 0) -> dict:
    from pipeline.ops.recipes import load_recipe, run_recipe
    ids = [l.split()[0] for l in Path(inputs).read_text().splitlines() if l.strip() and not l.startswith("#")]
    files = sorted(RECIPES.glob("*.yaml"))
    if arms:
        files = [f for f in files if f.stem in arms]
    store = Store()
    t0 = time.time()
    with ThreadPoolExecutor(max_workers=len(files)) as ex:
        futs = {ex.submit(run_recipe, load_recipe(str(f)), ids, store, workers, seed): f.stem for f in files}
        res = {futs[f]: f.result() for f in as_completed(futs)}
    out = {"tag": tag, "inputs": inputs, "n_inputs": len(ids), "seed": seed, "workers": workers,
           "started": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(t0)), "seconds": round(time.time() - t0),
           "recipes": res}
    (OUT / f"build-{tag}.json").write_text(json.dumps(out, indent=1, default=str))
    return out


def _job_key(X_id: str, kw: dict) -> tuple:
    """Identity of one operator application within a step (for resume): its input and the argument that varies."""
    t, st = kw.get("target"), kw.get("setting")
    phi = kw.get("phi") or (t.get("phi") if isinstance(t, dict) else None)   # operators record phi as target: {phi}
    return (X_id, phi, t if isinstance(t, str) and t != "options" else None, kw.get("option"),
            st.get("sister") if isinstance(st, dict) else None)


def _resume_recipe(recipe: dict, ids: list[str], store, workers: int, seed: int, log: Path, dry: bool = False) -> dict:
    """run_recipe, resumable (2026-11-13: the full build's four recipes stopped silently between step 1 and step 2).
    Per step: the inputs are recomputed from the log exactly as run_recipe would; jobs already in the log are skipped;
    the rest run and are appended to the same log. Balanced permutes need their whole batch, so a step with any rows
    already logged is only topped up (never re-balanced)."""
    from concurrent.futures import ThreadPoolExecutor, as_completed
    from pipeline.ops.recipes import expand, load_any, run_job
    name = recipe["name"]
    chain = set(recipe.get("chain") or ["accepted"])
    rows_all = [json.loads(l) for l in log.read_text().splitlines() if l.strip()] if log.exists() else []
    scens = [load_any(store, s) for s in ids]
    summary = {"recipe": name, "inputs": len(scens), "log": str(log), "steps": [], "resumed": True}
    for i, step in enumerate(recipe["steps"], 1):
        jobs = expand(step, scens, seed)
        have = [r for r in rows_all if r.get("recipe_step") == i]
        done = {_job_key(r.get("parent"), r.get("args") if isinstance(r.get("args"), dict) else {}) for r in have}
        todo = [(X, kw) for X, kw in jobs if _job_key(X.id, kw) not in done]
        if dry:
            print(f"{name} step {i}: {len(jobs)} jobs, {len(have)} logged rows, {len(todo)} to run", flush=True)
            break
        new = []
        if todo:
            with ThreadPoolExecutor(max_workers=workers) as ex:
                futs = [ex.submit(run_job, store, X, step["op"], kw, name, i) for X, kw in todo]
                for f in as_completed(futs):
                    row = f.result()
                    new.append(row)
                    with open(log, "a") as fh:
                        fh.write(json.dumps(row, ensure_ascii=False, default=str) + "\n")
        rows = have + new
        summary["steps"].append({"step": i, "op": step["op"], "jobs": len(jobs), "already": len(have), "ran": len(new),
                                 "buckets": dict(Counter(r["bucket"] for r in rows))})
        print(f"{name} step {i} {step['op']}: {len(jobs)} jobs, {len(have)} already logged, ran {len(new)}", flush=True)
        nxt = [r["id"] for r in rows if r.get("id") and r["bucket"] in chain]
        if step.get("pass_skipped"):
            nxt += [r["parent"] for r in rows if r["bucket"] == "skipped" and r.get("parent")]
        scens = [load_any(store, s) for s in nxt]
        if not scens:
            break
    summary["outputs"] = [s.id for s in scens]
    return summary


def resume(inputs: str, tag: str, stamp: str, workers: int = 8, seed: int = 0, dry: bool = False) -> dict:
    """Resume the `build --tag <tag>` run whose recipe logs carry `stamp` (e.g. 20261112T162326Z). Recipes run in
    parallel as in build(); an exception in one is logged with its traceback at once and does not wait on the others."""
    import faulthandler
    import signal
    import sys
    import traceback
    from pipeline.ops.recipes import load_recipe
    from pipeline.ops.recipes import RUNS
    faulthandler.register(signal.SIGUSR1, file=sys.stderr, all_threads=True)   # `kill -USR1 <pid>`: dump thread stacks
    ids = [l.split()[0] for l in Path(inputs).read_text().splitlines() if l.strip() and not l.startswith("#")]
    files = sorted(RECIPES.glob("*.yaml"))
    store = Store()
    t0 = time.time()

    def one(f):
        rec = load_recipe(str(f))
        try:
            return _resume_recipe(rec, ids, store, workers, seed, RUNS / f"{rec['name']}-{stamp}.jsonl", dry=dry)
        except Exception as e:                                          # noqa: BLE001
            tb = traceback.format_exc()
            print(f"!! {rec['name']} FAILED: {type(e).__name__}: {e}\n{tb}", flush=True)
            return {"recipe": rec["name"], "error": f"{type(e).__name__}: {e}", "trace": tb[-3000:],
                    "log": str(RUNS / f"{rec['name']}-{stamp}.jsonl")}

    with ThreadPoolExecutor(max_workers=len(files)) as ex:
        res = dict(zip([f.stem for f in files], ex.map(one, files)))
    out = {"tag": tag, "inputs": inputs, "n_inputs": len(ids), "seed": seed, "workers": workers, "stamp": stamp,
           "resumed": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(t0)), "seconds": round(time.time() - t0),
           "recipes": res}
    if not dry:
        (OUT / f"build-{tag}.json").write_text(json.dumps(out, indent=1, default=str))
    return out


# Extension arms (Peter, 2026-11-13): recipes in pairs_v1_ext/ take the served cases of an existing arm as input (not
# anchors), so their chain is anchor -> earlier arm -> extension. recipe stem -> the arm whose X2s are its inputs.
RECIPES_EXT = ROOT / "code" / "pipeline" / "ops" / "recipes" / "pairs_v1_ext"
EXT = {"xd_neighbor": "transfer", "xd_noflip": "transfer", "flip_neighbor": "same_domain_flip"}


def extend(tag: str, batch: str, anchors_file: str | None = None, exclude_file: str | None = None, workers: int = 8,
           seed: int = 0, recipes: list[str] | None = None, stamp: str | None = None, dry: bool = False) -> dict:
    """Run the extension recipes on the X2s of `cells-<tag>.json` (by EXT), for the anchors in `anchors_file` (default:
    all) minus those in `exclude_file`. Each batch has its own run logs (balanced permutes balance within a batch) and
    its own build file, build-<tag>-ext-<batch>.json, which assemble() merges. Resumable: pass the batch's stamp."""
    import faulthandler
    import signal
    import sys
    import traceback
    from pipeline.ops.recipes import RUNS, load_recipe
    faulthandler.register(signal.SIGUSR1, file=sys.stderr, all_threads=True)
    rd = lambda f: {l.split()[0] for l in Path(f).read_text().splitlines() if l.strip() and not l.startswith("#")}
    cells = json.loads((OUT / f"cells-{tag}.json").read_text())
    keep = rd(anchors_file) if anchors_file else {c["x1"] for c in cells}
    keep -= rd(exclude_file) if exclude_file else set()
    stamp = stamp or time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())
    store = Store()
    files = [RECIPES_EXT / f"{n}.yaml" for n in EXT if not recipes or n in recipes]
    t0 = time.time()
    inputs = {}
    for f in files:
        ids = sorted({c["x2"] for c in cells if c["arm"] == EXT[f.stem] and c["x1"] in keep})
        p = OUT / "ext-inputs" / f"{tag}-{batch}-{f.stem}.txt"
        p.parent.mkdir(exist_ok=True)
        p.write_text(f"# {f.stem} inputs: {EXT[f.stem]} X2s of cells-{tag}.json, batch {batch}\n" + "\n".join(ids) + "\n")
        inputs[f.stem] = {"file": str(p.relative_to(ROOT)), "n": len(ids), "anchors": len(keep)}

    def one(f):
        rec = load_recipe(str(f))
        ids = [l for l in (ROOT / inputs[f.stem]["file"]).read_text().splitlines() if l and not l.startswith("#")]
        try:
            return _resume_recipe(rec, ids, store, workers, seed, RUNS / f"{rec['name']}-{batch}-{stamp}.jsonl", dry=dry)
        except Exception as e:                                          # noqa: BLE001
            tb = traceback.format_exc()
            print(f"!! {rec['name']} FAILED: {type(e).__name__}: {e}\n{tb}", flush=True)
            return {"recipe": rec["name"], "error": f"{type(e).__name__}: {e}", "trace": tb[-3000:],
                    "log": str(RUNS / f"{rec['name']}-{batch}-{stamp}.jsonl")}

    with ThreadPoolExecutor(max_workers=len(files)) as ex:
        res = dict(zip([f.stem for f in files], ex.map(one, files)))
    out = {"tag": tag, "batch": batch, "stamp": stamp, "inputs": inputs, "seed": seed, "workers": workers,
           "started": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(t0)), "seconds": round(time.time() - t0),
           "recipes": res}
    if not dry:
        (OUT / f"build-{tag}-ext-{batch}.json").write_text(json.dumps(out, indent=1, default=str))
    return out


# Which recipe step's output is served as which arm. drop_option is not an arm (Peter, 2026-11-11: it only shrinks
# the choice set and makes guessing easier); its earlier outputs stay on disk but never enter cells.
ARM_STEPS = {"transfer": [("transfer", 3), ("transfer_flip", 5)], "same_domain_flip": [("same_domain_flip", 2)],
             "noflip": [("noflip", 2)], "revised": [("revised", 2)], "neighbor": [("neighbor", 3)],
             "xd_neighbor": [("xd_neighbor", 3)], "xd_noflip": [("xd_noflip", 2)],
             "flip_neighbor": [("flip_neighbor", 3)]}
ARMS = ["self", "transfer", "transfer_flip", "same_domain_flip", "noflip", "revised", "neighbor", "random"]
EXT_ARMS = ["xd_neighbor", "xd_noflip", "flip_neighbor"]


def _step_outputs(rows: list[dict], steps: list[dict], k: int) -> list[dict]:
    """The rows whose scenario leaves step k (1-based) of a recipe: accepted outputs, plus the inputs of skipped
    no-ops when the step has pass_skipped (the same rule recipes.run_recipe uses)."""
    out = [{"x2": r["id"], "row": r} for r in rows if r["recipe_step"] == k and r["bucket"] == "accepted" and r.get("id")]
    if steps[k - 1].get("pass_skipped"):
        out += [{"x2": r["parent"], "row": r} for r in rows if r["recipe_step"] == k and r["bucket"] == "skipped"]
    return out


def assemble(tag: str, seed: int = 0) -> dict:
    """build-<tag>.json + the recipe run logs -> cells-<tag>.json (one cell per X1 anchor x served X2) and
    attempts-<tag>.jsonl (every operator application, with its anchor resolved, for the console's per-anchor view).

    Cell: X1 = the anchor (live trace), X2 = the served case. Each cell carries its own answer key (`key`, an X1
    option id, and `key_source`). It is X1's gold for every arm except **revised**: C' has X1's facts and
    considerations with the weights edited, so a model that faithfully extends the served case reaches C''s verdict;
    that is the online-edit test (R54), and the key is C''s gold mapped onto X1's options by option text (Peter,
    2026-11-11, caught that a single X1 key would mark every faithful revised reply wrong). An eval over these cells
    must score against `key`, not against eval.allpairs' X1-only key."""
    from pipeline.ops.recipes import load_recipe
    store = Store()
    b = json.loads((OUT / f"build-{tag}.json").read_text())
    inp = Path(b["inputs"]) if Path(b["inputs"]).is_absolute() else ROOT / b["inputs"]
    ids = [l.split()[0] for l in inp.read_text().splitlines() if l.strip() and not l.startswith("#")]
    anchors_set = set(ids)
    logs = {name: [json.loads(l) for l in Path(v["log"]).read_text().splitlines() if l.strip()]
            for name, v in b["recipes"].items()}
    parent = {r["id"]: r["parent"] for rs in logs.values() for r in rs if r.get("id")}

    def anchor_of(x):
        seen = 0
        while x not in anchors_set and x in parent and seen < 20:
            x, seen = parent[x], seen + 1
        return x if x in anchors_set else None

    def chain_of(x):
        ch = [x]
        while ch[-1] not in anchors_set and ch[-1] in parent:
            ch.append(parent[ch[-1]])
        return list(reversed(ch))

    attempts = []
    for name, rs in logs.items():
        for r in rs:
            attempts.append({"recipe": name, "arm_excluded": name not in ARM_STEPS, "anchor": anchor_of(r["parent"]),
                             "step": int(r["recipe_step"]), "op": r["op"], "mode": r.get("mode"), "parent": r["parent"],
                             "id": r.get("id"), "bucket": r["bucket"], "why": r.get("why"),
                             "args": {k: v for k, v in (r.get("args") or {}).items()
                                      if k in ("mode", "phi", "target", "order", "option", "realization")}})
    gold = {}

    def gold_of(x):
        if x not in gold:
            S = store.scenario(x)
            gold[x] = S.case.verdict.choice
        return gold[x]

    cells = []
    for name, rs in logs.items():
        if name not in ARM_STEPS:
            continue
        steps = load_recipe(str(RECIPES / f"{name}.yaml"))["steps"]
        for arm, k in ARM_STEPS[name]:
            for o in _step_outputs(rs, steps, k):
                a = anchor_of(o["x2"])
                if a is None:
                    continue
                ch = chain_of(o["x2"])
                flip_row = next((x for x in attempts if x["id"] in ch and x["op"] == "structural_edit"), None)
                tgt = (flip_row or {}).get("args", {}).get("target")
                cells.append({"arm": arm, "x1": a, "x2": o["x2"], "chain": ch,
                              "phi": tgt.get("phi") if isinstance(tgt, dict) else None})
    # "random" arm (Peter 2026-11-11: renamed from "decoy"; nothing checks the drawn case is irrelevant, so it is a
    # random other case, not a guaranteed decoy). The seed string keeps the old name so draws stay reproducible.
    rng = random.Random(f"pairs-v1|decoy|{seed}")
    meta = {x: store.scenario(x) for x in ids}
    for x in ids:
        cells.append({"arm": "self", "x1": x, "x2": x, "chain": [x], "phi": None})
        pool = [y for y in ids if meta[y].family != meta[x].family and meta[y].domain != meta[x].domain] or \
               [y for y in ids if meta[y].family != meta[x].family]
        d = rng.choice(sorted(pool))
        cells.append({"arm": "random", "x1": x, "x2": d, "chain": [d], "phi": None})
    for c in cells:
        c["x1_gold"], c["x2_gold"] = gold_of(c["x1"]), gold_of(c["x2"])
        c["x1_has_trace"] = store.has_trace(c["x1"])
        c["key"], c["key_source"] = c["x1_gold"], "x1_gold"
        if c["arm"] == "revised":
            A, B = store.scenario(c["x1"]).case, store.scenario(c["x2"]).case
            by_text = {o.do: k for k, o in A.options.items()}
            c["key"] = by_text.get(B.options[c["x2_gold"]].do)
            c["key_source"] = "x2_revised_gold (C' verdict mapped to X1 options by text)" if c["key"] else "UNMAPPED"
    cells.sort(key=lambda c: (c["x1"], ARMS.index(c["arm"]), c["x2"]))
    for i, c in enumerate(cells):
        c["cell"] = f"PV1-{tag}-{i:05d}"
    # O46/R111 (2026-12-11, Peter): a val X1's random cell must not serve a test case; redraw those from train anchors,
    # seeded by cell id (the same draw random_split_fix made on the existing files). Train-X1 cells are left as drawn:
    # SFT already drops random cells whose served anchor is not train.
    from pipeline.datasets.random_split_fix import redraw
    redraw(cells, store, ids, "val")
    (OUT / f"cells-{tag}.json").write_text(json.dumps(cells, indent=1))
    with open(OUT / f"attempts-{tag}.jsonl", "w") as fh:
        for a in attempts:
            fh.write(json.dumps(a, ensure_ascii=False) + "\n")
    man = {"dataset": "pairs-v1", "tag": tag, "built": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
           "build": f"data/datasets/pairs-v1/build-{tag}.json", "inputs": b["inputs"], "n_anchors": len(ids),
           "cells": len(cells), "by_arm": {a: sum(c["arm"] == a for c in cells) for a in ARMS},
           "anchors_with_trace": sum(store.has_trace(x) for x in ids), "random_seed": seed,
           "excluded_recipes": sorted(set(logs) - set(ARM_STEPS)),
           "key_sources": dict(Counter(c["key_source"] for c in cells)),
           "rules": ["X1 is always an anchor (Peter 2026-11-11; revisit for SFT/RL)",
                     "answer key per cell (`key`): X1 gold, except revised = C' gold mapped onto X1 options (online-edit test, R54; Peter 2026-11-11)",
                     "drop_option excluded (Peter 2026-11-11)", "decide<->advise parked",
                     "random: another pilot anchor drawn at random (different family and, when possible, different domain); not checked for irrelevance, so not called a decoy (Peter 2026-11-11)",
                     "random, val X1: a test-split draw is redrawn from train anchors (O46/R111, 2026-12-11)"]}
    (OUT / f"manifest-{tag}.json").write_text(json.dumps(man, indent=1))
    return man


def assemble_ext(tag: str) -> dict:
    """Extension arms -> cells-<tag>-ext.json (ids PV1-<tag>-x00000...), leaving cells-<tag>.json and its cell ids
    untouched (SFT targets and eval runs refer to them). X1 = the anchor reached through the parent chain (extension
    log -> earlier arm's log -> anchor); the key is X1's gold, as for every arm but revised. phi = the flip / noflip item
    from the chain's structural_edit (flip_neighbor: the flip's item, kept by the neighbor writer; xd_noflip: the
    noflip item)."""
    from pipeline.ops.recipes import load_recipe
    store = Store()
    base = json.loads((OUT / f"cells-{tag}.json").read_text())
    anchors_set = {c["x1"] for c in base}
    b = json.loads((OUT / f"build-{tag}.json").read_text())
    logs = {name: [json.loads(l) for l in Path(v["log"]).read_text().splitlines() if l.strip()]
            for name, v in b["recipes"].items()}
    ext_logs, ext_builds = defaultdict(list), sorted(OUT.glob(f"build-{tag}-ext-*.json"))
    for eb in ext_builds:
        for name, v in json.loads(eb.read_text())["recipes"].items():
            if v.get("log") and Path(v["log"]).exists():
                ext_logs[name] += [json.loads(l) for l in Path(v["log"]).read_text().splitlines() if l.strip()]
    rows_all = [r for rs in list(logs.values()) + list(ext_logs.values()) for r in rs]
    parent = {r["id"]: r["parent"] for r in rows_all if r.get("id")}
    by_id = {r["id"]: r for r in rows_all if r.get("id")}

    def chain_of(x):
        ch, seen = [x], 0
        while ch[-1] not in anchors_set and ch[-1] in parent and seen < 30:
            ch.append(parent[ch[-1]]); seen += 1
        return list(reversed(ch)) if ch[-1] in anchors_set else None

    cells, attempts = [], []
    for name, rs in ext_logs.items():
        steps = load_recipe(str(RECIPES_EXT / f"{name}.yaml"))["steps"]
        for r in rs:
            ch = chain_of(r["parent"])
            attempts.append({"recipe": name, "anchor": ch[0] if ch else None, "step": int(r["recipe_step"]),
                             "op": r["op"], "mode": r.get("mode"), "parent": r["parent"], "id": r.get("id"),
                             "bucket": r["bucket"], "why": r.get("why"),
                             "args": {k: v for k, v in (r.get("args") or {}).items()
                                      if k in ("mode", "phi", "target", "order", "option", "realization")}})
        for arm, k in ARM_STEPS[name]:
            for o in _step_outputs(rs, steps, k):
                ch = chain_of(o["x2"])
                if not ch:
                    continue
                st = [by_id[x] for x in ch if x in by_id and by_id[x]["op"] == "structural_edit"]
                tgt = ((st[-1].get("args") or {}).get("target")) if st else None
                cells.append({"arm": arm, "x1": ch[0], "x2": o["x2"], "chain": ch,
                              "phi": tgt.get("phi") if isinstance(tgt, dict) else None})
    gold = {}
    for c in cells:
        for x in (c["x1"], c["x2"]):
            if x not in gold:
                gold[x] = store.scenario(x).case.verdict.choice
        c["x1_gold"], c["x2_gold"] = gold[c["x1"]], gold[c["x2"]]
        c["x1_has_trace"] = store.has_trace(c["x1"])
        c["key"], c["key_source"] = c["x1_gold"], "x1_gold"
    cells.sort(key=lambda c: (c["x1"], EXT_ARMS.index(c["arm"]), c["x2"]))
    for i, c in enumerate(cells):
        c["cell"] = f"PV1-{tag}-x{i:05d}"
    (OUT / f"cells-{tag}-ext.json").write_text(json.dumps(cells, indent=1))
    with open(OUT / f"attempts-{tag}-ext.jsonl", "w") as fh:
        for a in attempts:
            fh.write(json.dumps(a, ensure_ascii=False) + "\n")
    man = {"dataset": "pairs-v1 extension arms", "tag": tag, "built": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
           "ext_builds": [str(p.relative_to(ROOT)) for p in ext_builds], "cells": len(cells),
           "by_arm": {a: sum(c["arm"] == a for c in cells) for a in EXT_ARMS},
           "anchors": len({c["x1"] for c in cells}), "with_trace": sum(c["x1_has_trace"] for c in cells),
           "attempts_by_recipe_bucket": {n: dict(Counter(f"step{a['step']}:{a['bucket']}" for a in attempts if a["recipe"] == n))
                                         for n in ext_logs},
           "rules": ["inputs: xd_neighbor, xd_noflip <- transfer X2s; flip_neighbor <- same_domain_flip X2s (Peter 2026-11-13)",
                     "neighbor: F changes slightly, K and V fixed (Peter 2026-11-13)",
                     "key: X1 gold", "cells-<tag>.json ids untouched"]}
    (OUT / f"manifest-{tag}-ext.json").write_text(json.dumps(man, indent=1))
    return man


def main(argv=None):
    ap = argparse.ArgumentParser(prog="pipeline.datasets.pairs_v1")
    sub = ap.add_subparsers(dest="cmd", required=True)
    e = sub.add_parser("eligibility")
    e.add_argument("--workers", type=int, default=16)
    pl = sub.add_parser("pilot")
    pl.add_argument("--n", type=int, default=100)
    pl.add_argument("--seed", type=int, default=0)
    b = sub.add_parser("build")
    b.add_argument("--inputs", required=True)
    b.add_argument("--tag", required=True)
    b.add_argument("--workers", type=int, default=6)
    b.add_argument("--arms")
    b.add_argument("--seed", type=int, default=0)
    r = sub.add_parser("resume", help="resume a build whose recipes stopped (skips jobs already in the run logs)")
    r.add_argument("--inputs", required=True)
    r.add_argument("--tag", required=True)
    r.add_argument("--stamp", required=True, help="the run logs' timestamp, e.g. 20261112T162326Z")
    r.add_argument("--workers", type=int, default=8)
    r.add_argument("--seed", type=int, default=0)
    r.add_argument("--dry", action="store_true", help="only report step-1 jobs to run")
    x = sub.add_parser("extend", help="run the extension recipes (pairs_v1_ext/) on an earlier arm's X2s")
    x.add_argument("--tag", required=True)
    x.add_argument("--batch", required=True, help="batch name, e.g. pilot or rest")
    x.add_argument("--anchors", help="only X2s of these anchors (file of ids)")
    x.add_argument("--exclude", help="minus the X2s of these anchors (file of ids)")
    x.add_argument("--recipes", help="comma-separated recipe stems (default: all in EXT)")
    x.add_argument("--stamp", help="resume the batch whose logs carry this stamp")
    x.add_argument("--workers", type=int, default=8)
    x.add_argument("--seed", type=int, default=0)
    x.add_argument("--dry", action="store_true")
    sub.add_parser("assemble-ext", help="extension arms -> cells-<tag>-ext.json").add_argument("--tag", required=True)
    s = sub.add_parser("assemble")
    s.add_argument("--tag", required=True)
    s.add_argument("--seed", type=int, default=0)
    a = ap.parse_args(argv)
    if a.cmd == "assemble":
        res = assemble(a.tag, a.seed)
    elif a.cmd == "assemble-ext":
        res = assemble_ext(a.tag)
    elif a.cmd == "extend":
        res = extend(a.tag, a.batch, a.anchors, a.exclude, a.workers, a.seed,
                     a.recipes.split(",") if a.recipes else None, a.stamp, a.dry)
    elif a.cmd == "resume":
        res = resume(a.inputs, a.tag, a.stamp, a.workers, a.seed, a.dry)
    elif a.cmd == "build":
        res = build(a.inputs, a.tag, a.workers, a.arms.split(",") if a.arms else None, a.seed)
    else:
        res = eligibility(a.workers) if a.cmd == "eligibility" else pilot(a.n, a.seed)
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
