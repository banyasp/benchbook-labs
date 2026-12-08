"""Look-alike unrelated cells (2026-12-08, Claude; gen2 proposal §3, review 24: "the strongest distractor").

The random arm serves another anchor from a different family and, when possible, a different domain, so the served
case usually looks unrelated. A look-alike serves the anchor that LOOKS most like X1, from the SAME domain but another
family (another source event, so another decision), ranked by TF-IDF cosine over the case text (question, facts,
options, considerations). It tests that shared vocabulary and setting are not relevance.

Caveat: a same-domain case from another event can genuinely govern (that is what transfer is). So these cells are
CANDIDATES: each needs a "does the case govern?" check (the M33 local panel, conditioned on the case) before it is
used with not_governed as the expected relation. Top-3 candidates are kept per X1 so a governing top-1 can be
replaced.

Split rule (CLAUDE.md): a train X1 gets a train, non-held-out served anchor; a val X1 gets a train or val anchor; test
X1s are skipped. Nothing is generated; no LLM calls.
    PYTHONPATH=code .venv/bin/python -m pipeline.datasets.lookalike [--out data/datasets/pairs-v1/cells-lookalike.json]
"""
from __future__ import annotations

import argparse
import json
import math
import re
from collections import Counter
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
TOK = re.compile(r"[a-z][a-z\-]{2,}")
STOP = set("the and for that with this from are was were has have had not but its their they them his her which who "
           "will would should could can may might into than then there these those been being also any all each other "
           "such only more most some what when where whether while about after before over under between within".split())


def case_text(sc) -> str:
    c = sc.case
    parts = [c.question or ""]
    parts += [getattr(f, "fact", "") or "" for f in (c.facts or [])]
    opts = c.options or {}
    parts += [getattr(o, "do", "") or "" for o in (opts.values() if isinstance(opts, dict) else opts)]
    parts += [getattr(k, "why", "") or getattr(k, "text", "") or "" for k in (c.considerations or [])]
    return " ".join(parts)


def tfidf(docs: list[str]) -> np.ndarray:
    toks = [[t for t in TOK.findall(d.lower()) if t not in STOP] for d in docs]
    df = Counter(t for ts in toks for t in set(ts))
    vocab = {t: i for i, t in enumerate(sorted(t for t, n in df.items() if n >= 2))}
    n = len(docs)
    M = np.zeros((n, len(vocab)), dtype=np.float32)
    for i, ts in enumerate(toks):
        for t, k in Counter(ts).items():
            j = vocab.get(t)
            if j is not None:
                M[i, j] = (1 + math.log(k)) * math.log(n / df[t])
    M /= np.linalg.norm(M, axis=1, keepdims=True) + 1e-9
    return M


def main(argv=None) -> int:
    from pipeline.store import Store
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default="data/datasets/pairs-v1/cells-lookalike.json")
    ap.add_argument("--top", type=int, default=3)
    a = ap.parse_args(argv)
    store = Store()
    cells = json.load(open(ROOT / "data/datasets/pairs-v1/cells-full.json"))
    x1s = sorted({c["x1"] for c in cells if c["arm"] == "self"})
    rand = {c["x1"]: c["x2"] for c in cells if c["arm"] == "random"}
    S = {x: store.scenario(x) for x in x1s}
    M = tfidf([case_text(S[x]) for x in x1s])
    sim = M @ M.T
    out, skipped = [], Counter()
    for i, x in enumerate(x1s):
        sx = S[x]
        if sx.split not in ("train", "val") or sx.held_out:
            skipped["x1 split"] += 1
            continue
        ok_split = {"train"} if sx.split == "train" else {"train", "val"}
        cand = [(float(sim[i, j]), y) for j, y in enumerate(x1s)
                if y != x and S[y].domain == sx.domain and S[y].family != sx.family
                and S[y].split in ok_split and not S[y].held_out]
        if not cand:
            skipped["no same-domain candidate"] += 1
            continue
        cand.sort(reverse=True)
        top = cand[: a.top]
        r = rand.get(x)
        j = x1s.index(r) if r in S else None
        out.append({"arm": "lookalike", "x1": x, "x2": top[0][1], "chain": [top[0][1]], "phi": None,
                    "sim": round(top[0][0], 4), "candidates": [{"x2": y, "sim": round(s, 4)} for s, y in top],
                    "random_x2": r, "random_sim": round(float(sim[i, j]), 4) if j is not None else None,
                    "x1_split": sx.split, "domain": sx.domain, "governs_check": None})
    Path(ROOT / a.out).write_text(json.dumps(out, indent=1))
    sims = np.array([c["sim"] for c in out])
    rs = np.array([c["random_sim"] for c in out if c["random_sim"] is not None])
    rep = {"cells": len(out), "by_split": dict(Counter(c["x1_split"] for c in out)), "skipped": dict(skipped),
           "sim_lookalike_median": float(np.median(sims)), "sim_random_median": float(np.median(rs)),
           "out": a.out}
    Path(ROOT / a.out).with_suffix(".report.json").write_text(json.dumps(rep, indent=1))
    print(json.dumps(rep, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
