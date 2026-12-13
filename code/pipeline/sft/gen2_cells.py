"""gen2 new-slice cells (2026-12-11, Claude; Peter approved gen2 and the code-only strip the same day).

    distinguished   from flip cells (same_domain_flip, transfer_flip): the served case loses the back-flip
                    would_change item(s) (`via`) and every counterfactual restatement of it (pipeline.sft.strip).
                    Gold: X1's gold; relation distinguished; via null.
    hardneg         from follows cells (self, neighbor, transfer) whose served case has exactly ONE would_change item
                    (it does not fire: the live situation follows). The same strip removes it. Gold: X1's gold; relation
                    follows. Why: 790 of 791 flip cases list exactly one would_change item, so every stripped
                    distinguished case lists none. Without matched zero-item follows cases, "no would_change item ->
                    distinguished" would be a free shortcut (R110). With about as many hard negatives as distinguished
                    rows, a zero-item case is ~50/50.
    lookalike       pairs-v1 look-alike cells (same domain, different decision): the random-arm pipeline (not_governed).
    nocase_src      random cells for train X1s that have no random-arm row yet, so `nocase_rows` can build a no-case
                    row for every train X1 (the random rows themselves are not used unless budgeted).

Leak gate: Jev Choice, P(the stripped case addresses the situation where the condition holds) < LEAK_MAX; the same probe on
the unstripped case is stored as a calibration (it should be high).

    PYTHONPATH=code .venv/bin/python -m pipeline.sft.gen2_cells strip   --src results/sft/gen1 --out results/sft/gen2/strip-train.jsonl
    PYTHONPATH=code .venv/bin/python -m pipeline.sft.gen2_cells cells   --out results/sft/gen2/new
"""
from __future__ import annotations

import argparse
import json
import random
import threading
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import yaml

from bench.models import ROOT

LEAK_MAX = 0.3
DIST_SRC = ("same_domain_flip", "transfer_flip")
NEG_SRC = ("self", "neighbor", "transfer")
_lock = threading.Lock()


def _nollm(*_a, **_k):
    raise RuntimeError("no LLM: the stored aligner output is missing")


def _jl(p: Path) -> list[dict]:
    return [json.loads(l) for l in p.read_text().splitlines() if l.strip()] if p.exists() else []


def strip_stage(src: Path, out: Path, workers: int = 16, limit: int | None = None, align: bool = False):
    from eval.core import default_judge
    from pipeline.sft.pairgold import loc, pair_gold
    from pipeline.sft.strip import leak_probe, strip_case
    from pipeline.store import Store
    store, judge = Store(), default_judge()
    cells = json.load(open(src / "cells.json"))
    W = {r["cell"]: r for r in _jl(src / "write.jsonl")}
    done = {r["src_cell"] for r in _jl(out)}
    todo = [c for c in cells if c["arm"] in DIST_SRC + NEG_SRC and c["cell"] not in done]
    if limit:
        todo = todo[:limit]
    out.parent.mkdir(parents=True, exist_ok=True)

    def one(c):
        rec = {"src_cell": c["cell"], "src_arm": c["arm"], "x1": c["x1"], "x2": c["x2"], "chain": c["chain"]}
        try:
            aligned = (W.get(c["cell"]) or {}).get("aligner")
            # align (2026-12-12, test cells): no SFT write run stores an aligner output for test pairs, so the aligner
            # (Luna, sft_aligner) runs where none is stored; label construction only.
            b = pair_gold(store, c, call=None if (align and not aligned) else _nollm, aligned=aligned)
            case = b.C.case.dump()
            if c["arm"] in DIST_SRC:
                kind, ids, new_arm = "would_change", [loc(v) for v in b.pair.via], "distinguished"
            else:
                wc = case["flip_conditions"]["would_change"]
                if len(wc) != 1:
                    rec.update(ok=False, reason=f"hardneg source needs exactly 1 would_change item, has {len(wc)}")
                    raise StopIteration
                kind, ids, new_arm = "would_change", [wc[0]["id"]], "hardneg"
            r = strip_case(case, kind, ids)
            rec.update(arm=new_arm, kind=kind, items=ids, cond=r.get("cond"), ok=r["ok"], reason=r["reason"],
                       removed=r["removed"], n_before=r.get("n_before"), n_after=r.get("n_after"), aligned=aligned)
            if r["ok"]:
                from bench.schema import Case
                Case.model_validate(r["case"])                       # the stripped case must still be a valid case
                rec["case"] = r["case"]
                rec["leak_stripped"] = leak_probe(judge, yaml.safe_dump(r["case"], sort_keys=False, allow_unicode=True,
                                                                        width=160), r["cond"])
                rec["leak_original"] = leak_probe(judge, yaml.safe_dump(case, sort_keys=False, allow_unicode=True,
                                                                        width=160), r["cond"])
                rec["pass"] = rec["leak_stripped"] < LEAK_MAX
            else:
                rec["pass"] = False
        except StopIteration:
            rec["pass"] = False
        except Exception as e:                                          # noqa: BLE001
            rec.update(ok=False, pass_=False, error=f"{type(e).__name__}: {e}"[:300])
            rec["pass"] = False
        line = json.dumps(rec, ensure_ascii=False, default=str) + "\n"
        with _lock, open(out, "a") as f:
            f.write(line)

    with ThreadPoolExecutor(workers) as ex:
        list(ex.map(one, todo))
    recs = _jl(out)
    rep = Counter((r.get("arm") or r["src_arm"], r.get("ok"), r.get("pass")) for r in recs)
    print({str(k): v for k, v in sorted(rep.items(), key=str)})


_FAM: dict = {}


def _family(store, x):
    if x not in _FAM:
        try:
            _FAM[x] = store.scenario(x).family
        except Exception:                                               # noqa: BLE001
            _FAM[x] = x
    return _FAM[x]


def cells_stage(strip_file: Path, out: Path, n_dist: int, n_neg: int, n_look: int, seed: int = 20261211):
    """Pick the new-slice cells: distinguished and hardneg from passing strips (one per X1 first, families spread),
    look-alike from the train look-alike cells, nocase_src random cells for train X1s without a random row."""
    from pipeline.store import Store
    store = Store()
    rng = random.Random(seed)
    recs = [r for r in _jl(strip_file) if r.get("pass")]

    def pick(rs, n):
        rng.shuffle(rs)
        rs.sort(key=lambda r: 0)                     # keep shuffled order
        seen, first, rest = set(), [], []
        for r in rs:
            (rest if r["x1"] in seen else first).append(r)
            seen.add(r["x1"])
        return (first + rest)[:n]

    dist = pick([r for r in recs if r["arm"] == "distinguished"], n_dist)
    neg = pick([r for r in recs if r["arm"] == "hardneg"], n_neg)
    cells = []
    for r in dist + neg:
        cells.append({"cell": f"G2{'D' if r['arm'] == 'distinguished' else 'H'}-{r['src_cell']}", "arm": r["arm"],
                      "src_arm": r["src_arm"], "src_cell": r["src_cell"], "x1": r["x1"], "x2": r["x2"],
                      "chain": r["chain"], "x1_has_trace": True, "served_case": r["case"], "stripped": r["items"],
                      "strip_cond": r["cond"], "aligned": r.get("aligned")})
    # look-alike (train X1 and train X2 only)
    el = {json.loads(l)["id"]: json.loads(l) for l in (ROOT / "data/datasets/pairs-v1/eligibility.jsonl").open()}
    ok = lambda i: (el.get(i) or {}).get("split") == "train" and not (el.get(i) or {}).get("held_out")
    look = [c for c in json.load(open(ROOT / "data/datasets/pairs-v1/cells-lookalike.json")) if ok(c["x1"]) and ok(c["x2"])]
    rng.shuffle(look)
    seen = set()
    for c in look:
        if len([x for x in cells if x["arm"] == "lookalike"]) >= n_look:
            break
        if c["x1"] in seen:
            continue
        seen.add(c["x1"])
        cells.append({"cell": f"G2L-{len(seen):04d}", "arm": "lookalike", "src_arm": "random", "x1": c["x1"],
                      "x2": c["x2"], "chain": [c["x2"]], "x1_has_trace": True})
    # nocase sources: train X1s (with traces) that gen1 has no random row for
    g1 = json.load(open(ROOT / "results/sft/gen1/cells.json"))
    have = {c["x1"] for c in g1 if c["arm"] == "random"}
    x1s = sorted({c["x1"] for c in g1} - have)
    anchors = sorted({c["x1"] for c in g1})
    for i, x in enumerate(x1s):
        fx = _family(store, x)
        cand = [a for a in anchors if _family(store, a) != fx]
        cells.append({"cell": f"G2N-{i:04d}", "arm": "nocase_src", "src_arm": "random", "x1": x, "x2": rng.choice(cand),
                      "chain": None, "x1_has_trace": True})
    out.mkdir(parents=True, exist_ok=True)
    for c in cells:
        if c["chain"] is None:
            c["chain"] = [c["x2"]]
    (out / "cells.json").write_text(json.dumps(cells, indent=1, ensure_ascii=False))
    print(len(cells), dict(Counter(c["arm"] for c in cells)))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["strip", "cells"])
    ap.add_argument("--src", default="results/sft/gen1")
    ap.add_argument("--strip-file", default="results/sft/gen2/strip-train.jsonl")
    ap.add_argument("--out", default="results/sft/gen2/strip-train.jsonl")
    ap.add_argument("--workers", type=int, default=16)
    ap.add_argument("--limit", type=int)
    ap.add_argument("--n-dist", type=int, default=330)
    ap.add_argument("--n-neg", type=int, default=330)
    ap.add_argument("--n-look", type=int, default=180)
    ap.add_argument("--align", action="store_true", help="strip: run the aligner where no stored output exists")
    a = ap.parse_args(argv)
    if a.stage == "strip":
        strip_stage(ROOT / a.src, ROOT / a.out, a.workers, a.limit, a.align)
    else:
        cells_stage(ROOT / a.strip_file, ROOT / a.out, a.n_dist, a.n_neg, a.n_look)


if __name__ == "__main__":
    main()
