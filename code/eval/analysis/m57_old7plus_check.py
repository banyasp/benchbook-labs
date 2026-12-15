"""M57 check of the R122 cache fix's reuse rule for old caller-order entries with 7+ candidates.

CachedJudge reuses an old `cache` entry with 7+ candidates without checking which order wrote it (two orders render
the same prompt with probability 1/n! <= 1/5040). This re-asks Jev (fresh, no cache) a random sample of the reused
entries that `allpairs rescore` recorded (`judge-old7plus-sample.*.jsonl` in each run dir) and compares the argmax with
the reused answer, both in the caller's candidate order. A crossed (reused-from-another-order) entry would show as an
argmax disagreement; Jev's own sampling noise shows up the same way, so every disagreement is printed for reading.

    PYTHONPATH=code .venv-evals/bin/python -m eval.analysis.m57_old7plus_check --n 300 \
        results/pairs-v1/eval-val/*/judge-old7plus-sample.*.jsonl
Output: results/pairs-v1/eval-val/rescore-r122/old7plus-check.jsonl (+ summary on stdout and in .json).
"""
from __future__ import annotations

import argparse
import json
import random
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

OUT = Path("results/pairs-v1/eval-val/rescore-r122")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="+")
    ap.add_argument("--n", type=int, default=300)
    ap.add_argument("--seed", type=int, default=20261215)
    ap.add_argument("--workers", type=int, default=16)
    a = ap.parse_args(argv)
    from scorers.judge import JevJudge
    pool, seen = [], set()
    for f in a.files:
        for line in open(f):
            r = json.loads(line)
            k = json.dumps([r["item"], r["candidates"], r.get("context"), r.get("instruction")])
            if k not in seen:
                seen.add(k)
                pool.append(r)
    sample = random.Random(a.seed).sample(pool, min(a.n, len(pool)))
    jev = JevJudge()

    def one(r):
        fresh = jev._choice_call(r["item"], r["candidates"], r.get("context"), r.get("instruction"))
        am = lambda d: max(range(len(d)), key=lambda i: d[i])     # noqa: E731
        return {**r, "fresh": fresh, "argmax_old": am(r["old"]), "argmax_fresh": am(fresh),
                "agree": am(r["old"]) == am(fresh), "n_candidates": len(r["candidates"]),
                "p_old_at_fresh_argmax": r["old"][am(fresh)], "p_fresh_at_old_argmax": fresh[am(r["old"])]}

    with ThreadPoolExecutor(a.workers) as ex:
        res = list(ex.map(one, sample))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "old7plus-check.jsonl").write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in res))
    summ = {"pool_distinct": len(pool), "sampled": len(res), "agree": sum(x["agree"] for x in res),
            "disagree": [{"item": x["item"][:160], "n": x["n_candidates"], "old_argmax": x["argmax_old"],
                          "fresh_argmax": x["argmax_fresh"], "p_old": round(x["old"][x["argmax_old"]], 3),
                          "p_fresh": round(x["fresh"][x["argmax_fresh"]], 3)} for x in res if not x["agree"]]}
    (OUT / "old7plus-check.json").write_text(json.dumps(summ, indent=1, ensure_ascii=False))
    print(json.dumps(summ, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
