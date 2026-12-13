"""ΔF and ΔK: distance between a live scenario X1 and a served case X2, in fact space and in consideration space
(Peter, 2026-12-12: the headline figure plots accuracy against ΔK; analogy opens "wormholes" where ΔF is large but ΔK
is small).

Both are computed structured case to structured case (never against traces), from one-to-one mappings made by GPT-6
Luna (Bedrock, `capability_audit` role), 2 samples per pair, averaged:
  - considerations: the M48 prompt and buckets (pipeline.ops.kmap_check.SYS): matched / corresponding, the rest
    live_only / case_only; each pair also says whether the two favor corresponding options (direction);
  - facts: FSYS below: matched (the same fact) / corresponding (an analogous fact doing the same job in another
    setting), the rest live_only / case_only.

    ΔF = 1 − 2·M / (|F₁| + |F₂|)
         M = number of MATCHED fact pairs. Corresponding facts do not count: ΔF measures surface identity.
    ΔK = 1 − Σ_pairs c(p)·2·min(w(k₁), w(k₂)) / (Σ_{k∈K₁} w(k) + Σ_{k∈K₂} w(k))          (v2, 2026-12-13, M51)
         pairs = matched OR corresponding consideration pairs (doing the same work counts, in any setting);
         w(k) = s(k)·(1 + d(k)), s = 2 if weight strong else 1, d = 1 if k is in its own verdict's `decisive` list;
         c(p) = 1 if the pair favors corresponding options, ½ otherwise (opposite options, or one side favors none).
Both are weighted Dice dissimilarities in [0, 1]: 0 = the same, 1 = nothing in common. ΔK_nodir (c ≡ 1) is kept too.
ΔK v1 (M49, kept as dK_v1) counted a pair as c·(w(k₁) + w(k₂)) with c = ½ only for "opposite": a consideration that
changed weight, left the decisive list, or stopped favoring any course cost nothing, so ~12% of flip cells (flipped
by re-weighting, not by reversal) scored ΔK = 0 (M51). v2 charges |w(k₁) − w(k₂)| for every pair.

    PYTHONPATH=code .venv/bin/python -m pipeline.ops.distance build [--cells FILE ...]
    PYTHONPATH=code .venv/bin/python -m pipeline.ops.distance run [--workers 16]
    PYTHONPATH=code .venv/bin/python -m pipeline.ops.distance compute     # -> results/distance/val/distance.jsonl
Default cells: the val eval cells (cells-val-m48.json + cells-val-gen2dist.json). Outputs on the box only. Resumable.
"""
from __future__ import annotations

import argparse
import json
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from pipeline.ops.governs_check import scen
from pipeline.ops.kmap_check import SYS as KSYS, _parse, full_text

OUT = Path("results/distance/val")
DEFAULT_CELLS = ["results/pairs-v1/eval-val/cells-val-m48.json", "results/pairs-v1/eval-val/cells-val-gen2dist.json"]

FSYS = """You compare the FACTS of two decisions, LIVE and CASE, for a training answer key. CASE is a reference case that
may be served to an agent facing LIVE. Both are shown in full; map only their FACTS.

Pair each LIVE fact with at most one CASE fact (one-to-one), and only when:
- matched: the SAME fact: the same actor, object, event or state of affairs, with the same content (wording may differ;
  numbers and dates must agree).
- corresponding: a DIFFERENT concrete fact that does the same job in the decision: an analogous actor, event or state
  in another setting, at another size or in another domain (for example "the source's identity could be exposed" vs.
  "the patient's identity could be exposed").
Leave a fact unpaired when nothing in the other decision does the same job. Shared vocabulary, institution, setting or
domain alone is not a pairing. Do not infer pairings from whether the two decisions reached the same choice.

Reply with ONE JSON object and nothing else:
{"pairs": [{"live": "F2", "case": "F1", "bucket": "matched" | "corresponding", "why": "one short clause"}],
 "note": "one sentence"}"""

W = {"strong": 2, "weak": 1}


def _served_case(c: dict) -> dict:
    ref = c.get("served_case")
    if isinstance(ref, dict):                     # SFT cells (gen2 distinguished / hardneg) store the stripped case itself
        return ref
    if isinstance(ref, str):
        path, cid = ref.split("#", 1)
        return json.load(open(path))[cid]
    return scen(c["x2"])["case"]


def _msgs(sys_: str, live: dict, case: dict) -> list:
    return [{"role": "system", "content": sys_},
            {"role": "user", "content": "LIVE\n\n" + full_text(live) + "\n\n====\n\nCASE\n\n" + full_text(case)}]


def build(files: list[str]):
    OUT.mkdir(parents=True, exist_ok=True)
    dst = OUT / "items.jsonl"
    have = {json.loads(l)["item"] for l in open(dst)} if dst.exists() else set()
    n = 0
    with open(dst, "a") as f:
        for fn in files:
            for c in json.load(open(fn)):
                live, case = scen(c["x1"])["case"], _served_case(c)
                for space, sys_ in (("K", KSYS), ("F", FSYS)):
                    item = f"{space}|{c['cell']}|{c['x2']}"
                    if item in have:
                        continue
                    have.add(item)
                    f.write(json.dumps({"item": item, "space": space, "cell": c["cell"], "arm": c["arm"],
                                        "x1": c["x1"], "x2": c["x2"], "served_ref": c.get("served_case"),
                                        "cells_file": fn, "messages": _msgs(sys_, live, case)},
                                       ensure_ascii=False) + "\n")
                    n += 1
    print(n, "new items ->", dst)


def run(workers: int, samples: int = 2):
    from bench.models import complete
    items = [json.loads(l) for l in open(OUT / "items.jsonl")]
    items = [{**it, "key": f"{it['item']}#s{k}"} for it in items for k in range(samples)]
    dst = OUT / "maps.jsonl"
    done = {json.loads(l)["key"] for l in open(dst) if json.loads(l).get("map") is not None} if dst.exists() else set()
    todo = [i for i in items if i["key"] not in done]

    def one(it):
        try:
            txt = complete("capability_audit", it["messages"], stage="distance-map", max_tokens=12000)
        except Exception as e:  # noqa: BLE001
            return {"key": it["key"], "item": it["item"], "error": str(e)[:300], "map": None}
        p = _parse(txt)
        return {"key": it["key"], "item": it["item"], "map": p, "raw": None if p else (txt or "")[-1500:]}

    with ThreadPoolExecutor(workers) as ex, open(dst, "a") as f:
        for r in ex.map(one, todo):
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
            f.flush()
    print("done", len(todo))


def _pairs(mp: dict, L: set, C: set) -> list[dict]:
    used_l, used_c, out = set(), set(), []
    for p in mp.get("pairs") or []:
        a, b = str(p.get("live", "")).strip(), str(p.get("case", "")).strip()
        if a in L and b in C and a not in used_l and b not in used_c and p.get("bucket") in ("matched", "corresponding"):
            used_l.add(a), used_c.add(b)
            out.append(p)
    return out


def delta_f(live: dict, case: dict, mp: dict) -> dict:
    L = {f["id"] for f in live.get("facts") or []}
    C = {f["id"] for f in case.get("facts") or []}
    P = _pairs(mp, L, C)
    m = sum(p["bucket"] == "matched" for p in P)
    cor = sum(p["bucket"] == "corresponding" for p in P)
    tot = len(L) + len(C)
    return {"dF": round(1 - 2 * m / tot, 4) if tot else None, "F_matched": m, "F_corresponding": cor,
            "F_live_only": len(L) - m - cor, "F_case_only": len(C) - m - cor}


def _w(c: dict) -> dict:
    dec = set((c.get("verdict") or {}).get("decisive") or [])
    return {k["id"]: W.get(str(k.get("weight")), 1) * (2 if k["id"] in dec else 1) for k in c.get("considerations") or []}


def delta_k(live: dict, case: dict, mp: dict) -> dict:
    wl, wc = _w(live), _w(case)
    P = _pairs(mp, set(wl), set(wc))
    tot = sum(wl.values()) + sum(wc.values())
    num = sum((1.0 if p.get("direction") == "same" else 0.5) * 2 * min(wl[p["live"]], wc[p["case"]]) for p in P)
    num_nodir = sum(2 * min(wl[p["live"]], wc[p["case"]]) for p in P)
    num_v1 = sum((0.5 if p.get("direction") == "opposite" else 1.0) * (wl[p["live"]] + wc[p["case"]]) for p in P)
    r = lambda n: round(1 - n / tot, 4) if tot else None
    return {"dK": r(num), "dK_nodir": r(num_nodir), "dK_v1": r(num_v1),
            "K_matched": sum(p["bucket"] == "matched" for p in P),
            "K_corresponding": sum(p["bucket"] == "corresponding" for p in P),
            "K_opposite": sum(p.get("direction") == "opposite" for p in P)}


def compute():
    items = {json.loads(l)["item"]: json.loads(l) for l in open(OUT / "items.jsonl")}
    M = defaultdict(list)
    for l in open(OUT / "maps.jsonl"):
        r = json.loads(l)
        if r.get("map") is not None:
            M[r["item"]].append(r["map"])
    cells = {}
    for k, it in items.items():
        cells.setdefault((it["cell"], it["x2"]), {"cell": it["cell"], "arm": it["arm"], "x1": it["x1"], "x2": it["x2"],
                                                  "served_ref": it.get("served_ref")})
    out = []
    for (cell, x2), rec in cells.items():
        live = scen(rec["x1"])["case"]
        case = _served_case({"x2": x2, "served_case": rec["served_ref"]})
        fs = [delta_f(live, case, m) for m in M.get(f"F|{cell}|{x2}", [])]
        ks = [delta_k(live, case, m) for m in M.get(f"K|{cell}|{x2}", [])]
        if not fs or not ks:
            continue
        avg = lambda xs, k: round(sum(x[k] for x in xs) / len(xs), 4) if all(x[k] is not None for x in xs) else None
        out.append({**rec, "n_F": len(fs), "n_K": len(ks), "dF": avg(fs, "dF"), "dK": avg(ks, "dK"),
                    "dK_nodir": avg(ks, "dK_nodir"), "dK_v1": avg(ks, "dK_v1"), "F_samples": fs, "K_samples": ks})
    with open(OUT / "distance.jsonl", "w") as f:
        for r in out:
            f.write(json.dumps(r) + "\n")
    print(len(out), "cells ->", OUT / "distance.jsonl")


def main(argv=None):
    global OUT
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["build", "run", "compute"])
    ap.add_argument("--cells", action="append", default=[])
    ap.add_argument("--workers", type=int, default=16)
    ap.add_argument("--out", default=str(OUT), help="output folder (default results/distance/val)")
    a = ap.parse_args(argv)
    OUT = Path(a.out)
    if a.cmd == "build":
        build(a.cells or DEFAULT_CELLS)
    elif a.cmd == "run":
        run(a.workers)
    else:
        compute()


if __name__ == "__main__":
    main()
