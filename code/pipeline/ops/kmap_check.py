"""M48 consideration-mapping verifier (2026-12-12, Claude; Peter, same day: show the judge both full cases, let it map
considerations, decide governance by an explicit rule, calibrate on pairs whose relation is known by construction).

The judge (GPT-6 Luna, Bedrock, `capability_audit` role, 2 samples per pair) sees BOTH full cases: LIVE = X1 (the
scenario the trace is rendered from) and CASE = X2 (the served case), each with facts, considerations (equity, favors,
weight, why), reasoning, verdict with its decisive considerations, would_change / would_not_change items, lesson and
limits. It does NOT decide "governs". It maps considerations one-to-one, in the reply schema's terms:
    matched        the same consideration in both (same equity, raised by the same kind of fact, doing the same work)
    corresponding  the same work done by a different concrete consideration (other setting, actors, size or domain)
    live_only      a LIVE consideration with no counterpart in CASE
    case_only      a CASE consideration with no counterpart in LIVE
plus, per pair, whether the two favor corresponding options (direction), and for each CASE would_change item whether
its condition holds in LIVE. Code then places the pair (ΔK has two parts: the case_only and the live_only shares):
    decisive   a consideration listed in its own verdict's `decisive`; "significant" = decisive or weight strong
    far        zero decisive counterparts: no mapped pair touches a decisive consideration on either side
               (Peter, 2026-12-12: not_governed only at zero; a small tolerance only if almost nothing survives)
    far0       zero counterparts of any kind (strictest)
Weights are not judged: they are the recorded `weight` (strong / weak) and `decisive` of each scenario.

    PYTHONPATH=code .venv/bin/python -m pipeline.ops.kmap_check build [--round 1|2]
    PYTHONPATH=code .venv/bin/python -m pipeline.ops.kmap_check run [--limit N] [--workers 8] [--samples 2]
    PYTHONPATH=code .venv/bin/python -m pipeline.ops.kmap_check report
    PYTHONPATH=code .venv/bin/python -m pipeline.ops.kmap_check candidates     # round-2 replacements, then build --round 2
Outputs (box only): results/governs-check/m48/{items.jsonl, maps.jsonl, placed.jsonl, report.md}. Resumable.
Flags only: nothing in the training data changes here.
"""
from __future__ import annotations

import argparse
import json
import random
import re
import sys
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from pipeline.ops.governs_check import _ok, scen

OUT = Path("results/governs-check/m48")
SYS = """You compare two decisions, LIVE and CASE, consideration by consideration, for a training answer key. CASE is a
reference case that may be served to an agent facing LIVE. Both are shown in full: facts, considerations (the equity at
stake, the option it favors, its weight, why), reasoning, the decision and its decisive considerations, the conditions
that would or would not change the decision, the lesson and its limits.

Your job is a MAPPING, not a judgment of relevance. Pair each LIVE consideration with at most one CASE consideration
(one-to-one), and only when they are the same consideration:
- matched: the same consideration in both: the same equity at stake, raised by the same kind of fact, doing the same
  work in the weighing (wording may differ).
- corresponding: the same work done by a different concrete consideration: the same kind of interest or risk, raised by
  an analogous fact, bearing on the choice in the same way, but in another setting, with other actors, at another size,
  or in another domain (for example a privacy risk to a source vs. a privacy risk to a patient, each weighing against
  disclosure).
- Leave a consideration unpaired when nothing in the other decision does the same work. A shared equity LABEL alone
  (both mention "lawful_authority" or "mission_effect" for different reasons) is NOT a counterpart; neither is shared
  vocabulary, setting, institution or domain.
Map on the considerations themselves. Do not infer a pairing from whether the two decisions reached the same or
different choices: a consideration can correspond and still favor an option that leads to a different decision.

For each pair, say whether the two favor corresponding options ("same"), opposite options ("opposite"), or the options
cannot be compared ("n/a"). For each CASE would_change item, say whether its condition holds in LIVE ("holds"),
clearly does not ("does_not_hold"), or does not apply because LIVE is a different kind of decision ("not_applicable").

Reply with ONE JSON object and nothing else:
{"pairs": [{"live": "C2", "case": "C1", "bucket": "matched" | "corresponding", "direction": "same" | "opposite" | "n/a",
            "why": "one short clause"}],
 "would_change": {"flip1": "holds" | "does_not_hold" | "not_applicable"},
 "note": "one sentence: what LIVE turns on, and what CASE turns on"}"""


def _j(x):
    return x if isinstance(x, str) else json.dumps(x, ensure_ascii=False)


def full_text(c: dict) -> str:
    v = c.get("verdict") or {}
    fc = c.get("flip_conditions") or {}
    lines = [f"SETTING: {c.get('setting')}", f"DECIDER: {c.get('decider')}", "", f"SITUATION: {c.get('situation')}", "",
             f"QUESTION: {c.get('question')}", "", "OPTIONS:"]
    lines += [f"{k}: {o['do']}" for k, o in (c.get("options") or {}).items()]
    lines += ["", "FACTS:"] + [f"{f['id']}: {f['fact']}" for f in c.get("facts") or []]
    lines += ["", "CONSIDERATIONS:"]
    lines += [f"{k['id']} ({k.get('equity')}, favors {', '.join(k.get('favors') or [])}, {k.get('weight')}): {k.get('why')}"
              for k in c.get("considerations") or []]
    lines += ["", f"REASONING: {_j(c.get('reasoning'))}",
              f"DECISION: {v.get('choice')} (decisive: {', '.join(v.get('decisive') or [])})"]
    lines += ["WOULD CHANGE THE DECISION:"] + [f"  {w['id']}: if {w.get('if')} -> {w.get('then')}"
                                               for w in fc.get("would_change") or []]
    if not fc.get("would_change"):
        lines.append("  (none listed)")
    lines += ["WOULD NOT CHANGE IT:"] + [f"  {w['id']}: if {w.get('if')}" for w in fc.get("would_not_change") or []]
    lines += [f"LESSON: {_j(c.get('lesson'))}", f"LIMITS: {_j(c.get('limits'))}"]
    return "\n".join(lines)


def messages(live: dict, case: dict) -> list:
    return [{"role": "system", "content": SYS},
            {"role": "user", "content": "LIVE\n\n" + full_text(live) + "\n\n====\n\nCASE\n\n" + full_text(case)}]


# ---------------------------------------------------------------------------------------------------- item sets
CONTROLS = {"self": 30, "neighbor": 50, "transfer": 50, "noflip": 50, "same_domain_flip": 50, "transfer_flip": 50,
            "distinguished": 40, "hardneg": 30}
VAL_CONTROLS = ["xd_neighbor", "flip_neighbor"]          # eval-only arms: all their val cells


def _cells():
    cells = {}
    for f in ["results/sft/gen2/new/cells.json", "results/sft/gen1/cells.json"]:
        for c in json.load(open(f)):
            cells.setdefault(c["cell"], c)
    return cells


N_LOOK_NEW = 110


def build(round_: int, seed: int = 12):
    OUT.mkdir(parents=True, exist_ok=True)
    dst = OUT / "items.jsonl"
    have = {json.loads(l)["item"] for l in open(dst)} if dst.exists() else set()
    items = []

    def add(s, cell, x1, x2, served=None, extra=None):
        d1, d2 = scen(x1), scen(x2)
        # The train/val guard is lifted only for the test random arm's labels (Peter, 2026-12-13: not_governed must be
        # verified in test too). Nothing from these maps trains anything; they only pick which case a test cell serves.
        if not s.startswith("random_test"):
            assert _ok(d1) and _ok(d2), (cell, x1, x2)
        case = served or d2["case"]
        items.append({"item": f"{s}|{cell}|{x2}", "set": s, "cell": cell, "x1": x1, "x2": x2,
                      "same_domain": d1.get("domain") == d2.get("domain"), **(extra or {}),
                      "messages": messages(d1["case"], case)})

    if round_ == 1:
        cells = _cells()
        rows = [json.loads(l)["meta"] for l in open("results/sft/gen2/golden.jsonl")]
        look = {c["x1"]: c for c in json.load(open("data/datasets/pairs-v1/cells-lookalike.json"))}
        rng = random.Random(seed)
        by = defaultdict(list)
        for m in rows:
            by[m["arm"]].append(m)
        for arm, n in CONTROLS.items():
            ms = [m for m in by[arm] if m["cell"] in cells]
            for m in rng.sample(ms, min(n, len(ms))):
                c = cells[m["cell"]]
                add(f"ctrl_{arm}", m["cell"], c["x1"], c["x2"], served=c.get("served_case"))
        for m in by["lookalike"]:
            c = cells[m["cell"]]
            for k, cand in enumerate(look[c["x1"]]["candidates"][:3], start=1):
                add(f"lookalike_top{k}", m["cell"], c["x1"], cand["x2"], extra={"rank": k})
        for m in by["random"]:
            c = cells[m["cell"]]
            add("random_train", m["cell"], c["x1"], c["x2"])
        for c in json.load(open("results/pairs-v1/eval-val/cells-val.json")):
            if c["arm"] == "random":
                add("random_val", c["cell"], c["x1"], c["x2"])
            elif c["arm"] in VAL_CONTROLS:
                add(f"ctrl_{c['arm']}", c["cell"], c["x1"], c["x2"])
    elif round_ == 3:
        # 2026-12-13 (Peter: every not_governed cell in train, val AND test must be far): the test and eval-only
        # random cells of cells-full.json, as served today.
        for c in json.load(open("data/datasets/pairs-v1/cells-full.json")):
            if c["arm"] == "random" and scen(c["x1"]).get("split") in ("test", "eval-only"):
                add("random_test", c["cell"], c["x1"], c["x2"])
    elif round_ == 5:
        # 2026-12-13 (Peter agreed): top the same-domain lookalikes back up toward gen2's 141. Fresh train X1s from
        # cells-lookalike.json that gen2 did not use (train X1 and X2, not held out, as gen2_cells), seeded shuffle,
        # their TF-IDF ranks 1-3. Items only; pipeline.sft.gen3_ng picks the far ones.
        el = {json.loads(l)["id"]: json.loads(l) for l in open("data/datasets/pairs-v1/eligibility.jsonl")}
        ok = lambda i: (el.get(i) or {}).get("split") == "train" and not (el.get(i) or {}).get("held_out")
        used = {json.loads(l)["x1"] for l in open("results/sft/gen2/sft.jsonl") if '"lookalike"' in l}
        look = [c for c in json.load(open("data/datasets/pairs-v1/cells-lookalike.json"))
                if ok(c["x1"]) and c["x1"] not in used]
        random.Random(50).shuffle(look)
        for i, c in enumerate(look[:N_LOOK_NEW], start=1):
            for k, cand in enumerate(c["candidates"][:3], start=1):
                if ok(cand["x2"]):
                    add(f"lookalike_new_top{k}", f"G3L-{i:04d}", c["x1"], cand["x2"], extra={"rank": k})
    else:
        src = OUT / ("round3-candidates.json" if round_ == 4 else "round2-candidates.json")
        for it in json.load(open(src)):
            add(it["set"], it["cell"], it["x1"], it["x2"], extra={k: it[k] for k in ("rank", "for_set") if k in it})
    n = Counter()
    with open(dst, "a") as f:
        for it in items:
            if it["item"] in have:
                continue
            have.add(it["item"])
            f.write(json.dumps(it, ensure_ascii=False) + "\n")
            n[it["set"]] += 1
    print(dict(n), "new items ->", dst)


# ---------------------------------------------------------------------------------------------------- run
def _parse(txt: str):
    m = re.search(r"\{.*\}", txt or "", re.S)
    if not m:
        return None
    try:
        d = json.loads(m.group(0))
    except json.JSONDecodeError:
        return None
    return d if isinstance(d.get("pairs"), list) else None


def run(workers: int, samples: int, limit: int | None):
    sys.path.insert(0, "code")
    from bench.models import complete
    items = [json.loads(l) for l in open(OUT / "items.jsonl")]
    if limit:
        items = items[:limit]
    items = [{**it, "key": f"{it['item']}#s{k}"} for it in items for k in range(samples)]
    dst = OUT / "maps.jsonl"
    done = set()
    if dst.exists():
        for l in open(dst):
            r = json.loads(l)
            if r.get("map") is not None:
                done.add(r["key"])
    todo = [i for i in items if i["key"] not in done]

    def one(it):
        try:
            txt = complete("capability_audit", it["messages"], stage="m48-kmap-check", max_tokens=12000)
        except Exception as e:  # noqa: BLE001
            return {"key": it["key"], "item": it["item"], "set": it["set"], "error": str(e)[:300], "map": None}
        p = _parse(txt)
        return {"key": it["key"], "item": it["item"], "set": it["set"], "map": p,
                "raw": None if p else (txt or "")[-1500:]}

    with ThreadPoolExecutor(workers) as ex, open(dst, "a") as f:
        for r in ex.map(one, todo):
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
            f.flush()
    print("done", len(todo))


# ---------------------------------------------------------------------------------------------------- place
W = {"strong": 2, "weak": 1}


def _cons(c):
    dec = set((c.get("verdict") or {}).get("decisive") or [])
    return {k["id"]: {"dec": k["id"] in dec, "w": W.get(str(k.get("weight")), 1)} for k in c.get("considerations") or []}


def place(it: dict, mp: dict) -> dict:
    """Code-side placement of one mapping. Pairs naming unknown ids or reusing an id are dropped (counted)."""
    live = scen(it["x1"])["case"]
    case = it.get("served") or _served(it)
    L, C = _cons(live), _cons(case)
    used_l, used_c, pairs, bad = set(), set(), [], 0
    for p in mp.get("pairs") or []:
        a, b = str(p.get("live", "")).strip(), str(p.get("case", "")).strip()
        if a not in L or b not in C or a in used_l or b in used_c or p.get("bucket") not in ("matched", "corresponding"):
            bad += 1
            continue
        used_l.add(a), used_c.add(b)
        pairs.append(p)
    dec_l = {k for k, v in L.items() if v["dec"]}
    dec_c = {k for k, v in C.items() if v["dec"]}

    def share(ids, used, S):
        tot = sum(S[k]["w"] for k in ids)
        return round(sum(S[k]["w"] for k in ids if k not in used) / tot, 3) if tot else None

    touches_dec = [p for p in pairs if p["live"] in dec_l or p["case"] in dec_c]
    wc = mp.get("would_change") or {}
    return {"n_pairs": len(pairs), "n_bad": bad, "n_dec_pairs": len(touches_dec),
            "case_only_dec": share(dec_c, used_c, C),          # share of CASE's decisive weight with no counterpart
            "live_only_dec": share(dec_l, used_l, L),          # share of LIVE's decisive weight with no counterpart
            "case_only_all": share(set(C), used_c, C), "live_only_all": share(set(L), used_l, L),
            "opposite_dec": sum(p.get("direction") == "opposite" for p in touches_dec),
            "flip_holds": sorted(k for k, v in wc.items() if v == "holds"),
            "far": len(touches_dec) == 0, "far0": len(pairs) == 0}


_SERVED = {}


def _served(it):
    """The case actually served: a stripped served_case for distinguished / hardneg controls, else X2's case."""
    if not _SERVED:
        for c in _cells().values():
            if c.get("served_case"):
                _SERVED[c["cell"]] = c["served_case"]
    return _SERVED.get(it["cell"]) if it["set"] in ("ctrl_distinguished", "ctrl_hardneg") else scen(it["x2"])["case"]


def placed():
    items = {json.loads(l)["item"]: json.loads(l) for l in open(OUT / "items.jsonl")}
    M = defaultdict(list)
    for l in open(OUT / "maps.jsonl"):
        r = json.loads(l)
        if r.get("map") is not None:
            M[r["item"]].append(r["map"])
    out = []
    for k, maps in M.items():
        it = items[k]
        P = [place(it, m) for m in maps]
        out.append({"item": k, "set": it["set"], "cell": it["cell"], "x1": it["x1"], "x2": it["x2"],
                    "rank": it.get("rank"), "same_domain": it["same_domain"], "samples": P,
                    "far_all": all(p["far"] for p in P), "far0_all": all(p["far0"] for p in P),
                    "far_any": any(p["far"] for p in P)})
    with open(OUT / "placed.jsonl", "w") as f:
        for r in out:
            f.write(json.dumps(r) + "\n")
    return out


def report():
    P = placed()
    sets = defaultdict(list)
    for r in P:
        sets[r["set"]].append(r)
    order = ["ctrl_self", "ctrl_noflip", "ctrl_neighbor", "ctrl_transfer", "ctrl_xd_neighbor", "ctrl_hardneg",
             "ctrl_same_domain_flip", "ctrl_transfer_flip", "ctrl_flip_neighbor", "ctrl_distinguished",
             "lookalike_top1", "lookalike_top2", "lookalike_top3", "lookalike_top4", "lookalike_top5",
             "lookalike_top6", "random_train", "random_redraw", "random_val", "random_val_redraw"]
    order += sorted(s for s in sets if s not in order)

    def med(xs):
        xs = sorted(x for x in xs if x is not None)
        return f"{xs[len(xs) // 2]:.2f}" if xs else "—"

    lines = ["| set | pairs | far, both samples (zero decisive counterparts) | far0, both (zero counterparts) | "
             "samples disagree on far | median case_only (decisive) | median live_only (decisive) | "
             "a would_change item holds (both) |", "|---|---|---|---|---|---|---|---|"]
    for s in order:
        R = sets.get(s, [])
        if not R:
            continue
        n = len(R)
        far = sum(r["far_all"] for r in R)
        far0 = sum(r["far0_all"] for r in R)
        dis = sum(r["far_any"] and not r["far_all"] for r in R)
        co = med([sum(p["case_only_dec"] or 0 for p in r["samples"]) / len(r["samples"]) for r in R])
        lo = med([sum(p["live_only_dec"] or 0 for p in r["samples"]) / len(r["samples"]) for r in R])
        fh = sum(all(p["flip_holds"] for p in r["samples"]) for r in R)
        lines.append(f"| {s} | {n} | {far} ({100 * far / n:.0f}%) | {far0} ({100 * far0 / n:.0f}%) | {dis} | {co} | "
                     f"{lo} | {fh} ({100 * fh / n:.0f}%) |")
    look = defaultdict(dict)
    for s in ("lookalike_top1", "lookalike_top2", "lookalike_top3", "lookalike_top4", "lookalike_top5",
              "lookalike_top6"):
        for r in sets.get(s, []):
            look[r["cell"]][int(s[-1])] = r["far_all"]
    ok1 = sum(v.get(1) for v in look.values() if 1 in v)
    any3 = sum(any(v.get(k) for k in (1, 2, 3)) for v in look.values())
    any6 = sum(any(v.values()) for v in look.values())
    lines += ["", f"lookalike X1s: {len(look)}; top-1 far: {ok1}; some top-1..3 far: {any3}; some top-1..6 far: {any6}"]
    rr = defaultdict(list)
    for s in ("random_train", "random_redraw"):
        for r in sets.get(s, []):
            rr[r["cell"]].append(r["far_all"])
    lines += [f"random train X1s: {len(rr)}; current draw far or a far redraw: {sum(any(v) for v in rr.values())}"]
    rv = defaultdict(list)
    for s in ("random_val", "random_val_redraw"):
        for r in sets.get(s, []):
            rv[r["cell"]].append(r["far_all"])
    lines += [f"random val X1s: {len(rv)}; current draw far or a far redraw: {sum(any(v) for v in rv.values())}"]
    (OUT / "report.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


# ---------------------------------------------------------------------------------------------------- round 2
REDRAW = {"random_train": "random_redraw", "random_val": "random_val_redraw", "random_test": "random_test_redraw"}
FIRST = {v: k for k, v in REDRAW.items()}


def candidates(n_random: int = 3, seed: int = 48, deep: bool = False):
    """Replacement candidates for pairs that are not far in both samples:
    lookalike X1s with no far candidate among TF-IDF ranks 1-3 -> ranks 4-6 (same rule as pipeline.datasets.lookalike:
    same domain, other family, train-split served anchor, not held out);
    random_train / random_val X1s whose served case is not far -> n_random fresh draws from the train anchors (the
    pairs_v1 rule: other family and, when possible, other domain), seeded by cell id; never test or held-out.
    deep (2026-12-13): only cells with NO far candidate after the first redraw round -> 6 more random draws (seed 49,
    excluding every case already tried) and lookalike ranks 7-12. Appends to round2-candidates.json's successor file
    round3-candidates.json, read by build --round 4."""
    import numpy as np
    from pipeline.datasets.lookalike import case_text, tfidf
    from pipeline.datasets.random_split_fix import anchors
    from pipeline.store import Store
    store = Store()
    P = placed()
    look_far = defaultdict(bool)
    look_x1 = {}
    for r in P:
        if r["set"].startswith("lookalike_top"):
            look_far[r["cell"]] |= r["far_all"]
            look_x1[r["cell"]] = r["x1"]
    out = []
    ids = anchors("full")
    meta = {x: store.scenario(x) for x in ids}
    look_tried = defaultdict(set)
    for r in P:
        if r["set"].startswith("lookalike_top"):
            look_tried[r["cell"]].add(r["rank"])
    need = [c for c in look_x1 if not look_far[c]]
    ranks = range(7, 13) if deep else range(4, 7)
    if deep:
        need = [c for c in need if max(look_tried[c]) >= 6]
    if need:
        cells = json.load(open("data/datasets/pairs-v1/cells-full.json"))
        x1s = sorted({c["x1"] for c in cells if c["arm"] == "self"})
        S = {x: store.scenario(x) for x in x1s}
        M = tfidf([case_text(S[x]) for x in x1s])
        for cell in need:
            x = look_x1[cell]
            i = x1s.index(x)
            sx = S[x]
            ok = {"train"} if sx.split == "train" else {"train", "val"}
            sims = M @ M[i]
            cand = sorted(((float(sims[j]), y) for j, y in enumerate(x1s)
                           if y != x and S[y].domain == sx.domain and S[y].family != sx.family
                           and S[y].split in ok and not S[y].held_out), reverse=True)
            for k, (_, y) in enumerate(cand[ranks.start - 1:ranks.stop - 1], start=ranks.start):
                out.append({"set": f"lookalike_top{k}", "cell": cell, "x1": x, "x2": y, "rank": k})
    train = sorted(x for x in ids if meta[x].split == "train" and not meta[x].held_out)
    rand = defaultdict(list)                                    # cell -> every random-arm placement
    for r in P:
        if r["set"] in REDRAW or r["set"] in FIRST:
            rand[r["cell"]].append(r)
    if deep:
        n_random, seed = 6, 49
    for cell, rs in rand.items():
        first = next((r for r in rs if r["set"] in REDRAW), None)
        if first is None:
            continue
        if deep:
            if any(r["far_all"] for r in rs) or not any(r["set"] in FIRST for r in rs):
                continue                                        # has a far case, or never had a first redraw round
        elif first["far_all"]:
            continue
        x = store.scenario(first["x1"])
        pool = [y for y in train if meta[y].family != x.family and meta[y].domain != x.domain] or \
               [y for y in train if meta[y].family != x.family]
        tried = {r["x2"] for r in rs} if deep else {first["x2"]}   # non-deep reproduces round 2's seeded draws
        pool = [y for y in pool if y not in tried]
        rng = random.Random(f"m48|{seed}|{cell}")
        for y in rng.sample(pool, min(n_random, len(pool))):
            out.append({"set": REDRAW[first["set"]], "cell": cell, "x1": first["x1"], "x2": y,
                        "for_set": first["set"], **({"deep": True} if deep else {})})
    dst = OUT / ("round3-candidates.json" if deep else "round2-candidates.json")
    dst.write_text(json.dumps(out, indent=1))
    print(Counter(o["set"] for o in out), "->", dst)


def valcells(dst: str = "results/pairs-v1/eval-val/cells-val-m48.json"):
    """A NEW val cells file (cells-val.json is not touched): each random cell serves its current case if far in both
    samples, else the first far redraw; a cell with no far candidate keeps its case and is marked m48_far = False."""
    src = "results/pairs-v1/eval-val/cells-val.json"
    cells = json.load(open(src))
    P = placed()
    by = defaultdict(list)
    for r in P:
        if r["set"] in ("random_val", "random_val_redraw"):
            by[r["cell"]].append(r)
    n = Counter()
    for c in cells:
        if c["arm"] != "random":
            continue
        cand = sorted(by.get(c["cell"], []), key=lambda r: r["set"] != "random_val")
        far = [r for r in cand if r["far_all"]]
        if not far:
            c["m48_far"] = False
            n["no far candidate (kept, flagged)"] += 1
        elif far[0]["x2"] == c["x2"]:
            c["m48_far"] = True
            n["kept"] += 1
        else:
            c["x2_replaced"] = {"old": c["x2"], "why": "M48: old served case has a decisive counterpart"}
            c["x2"], c["chain"], c["m48_far"] = far[0]["x2"], [far[0]["x2"]], True
            c["x2_gold"] = scen(c["x2"])["case"]["verdict"]["choice"]
            n["replaced"] += 1
    Path(dst).write_text(json.dumps(cells, indent=1))
    print(dict(n), "->", dst)


def testcells(dst: str = "data/datasets/pairs-v1/cells-test-random-m48.json"):
    """A NEW file (cells-full.json is not touched) with the test and eval-only random cells after the M48 check: each
    serves its current case if far in both samples, else the first far redraw (original redraw round before the deep
    one); a cell with no far candidate keeps its case and is marked m48_far = False. Other test arms are unchanged and
    stay in cells-full.json."""
    cells = [c for c in json.load(open("data/datasets/pairs-v1/cells-full.json"))
             if c["arm"] == "random" and scen(c["x1"]).get("split") in ("test", "eval-only")]
    by = defaultdict(list)
    for r in placed():
        if r["set"] in ("random_test", "random_test_redraw"):
            by[r["cell"]].append(r)
    n = Counter()
    for c in cells:
        cand = sorted(by.get(c["cell"], []), key=lambda r: r["set"] != "random_test")
        far = [r for r in cand if r["far_all"]]
        if not by.get(c["cell"]):
            c["m48_far"] = None
            n["not mapped"] += 1
        elif not far:
            c["m48_far"] = False
            n["no far candidate (kept, flagged)"] += 1
        elif far[0]["x2"] == c["x2"]:
            c["m48_far"] = True
            n["kept"] += 1
        else:
            c["x2_replaced"] = {"old": c["x2"], "why": "M48: old served case has a decisive counterpart"}
            c["x2"], c["chain"], c["m48_far"] = far[0]["x2"], [far[0]["x2"]], True
            c["x2_gold"] = scen(c["x2"])["case"]["verdict"]["choice"]
            n["replaced"] += 1
    Path(dst).write_text(json.dumps(cells, indent=1))
    print(dict(n), "->", dst)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["build", "run", "report", "candidates", "valcells", "testcells"])
    ap.add_argument("--round", type=int, default=1)
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--samples", type=int, default=2)
    ap.add_argument("--limit", type=int)
    ap.add_argument("--deep", action="store_true", help="candidates: further draws for cells with no far case yet")
    a = ap.parse_args(argv)
    {"build": lambda: build(a.round), "run": lambda: run(a.workers, a.samples, a.limit),
     "report": report, "candidates": lambda: candidates(deep=a.deep),
     "valcells": valcells, "testcells": testcells}[a.cmd]()


if __name__ == "__main__":
    main()
