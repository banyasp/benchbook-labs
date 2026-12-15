"""Own case vs revised, per model, two ways (Claude, 2026-12-14 ~11 PM ET; lineage check for the proposal's flag 4).

(a) full arms: every val `self` cell vs every val `revised` cell (the M50 definition).
(b) paired: only X1s that have a val revised cell; own = that X1's `self` replies, revised = its revised replies.
Accuracy = mean of per-reply `correct` (k = 4). Reads the CURRENT samples.jsonl of each run and prints which scoring
versions the rows carry, so a number can be tied to a scorer state (R122 rescore in progress).

    cd code && ../.venv-evals/bin/python -m eval.analysis.own_vs_revised_paired
"""
import json
from collections import Counter, defaultdict
from pathlib import Path

EV = Path(__file__).resolve().parents[3] / "results/pairs-v1/eval-val"
MODELS = [("base", "base-v4B"), ("gen1", "sft-final-v4B"), ("gen2", "sft-gen2-v4minB"), ("gen3 v1", "sft-gen3-v4minB"),
          ("gen3 1ep", "sft-gen3first1ep-v4minB"), ("gen3 2ep", "sft-gen3first2ep-v4minB")]


def main():
    for name, run in MODELS:
        p = EV / run / "samples.jsonl"
        if not p.exists():
            continue
        rows = [json.loads(l) for l in open(p)]
        ver = Counter((r.get("scoring") or {}).get("version") if isinstance(r.get("scoring"), dict) else str(r.get("scoring"))[:40]
                      for r in rows)
        by = defaultdict(lambda: defaultdict(list))
        for r in rows:
            if r["phase"] in ("self", "revised"):
                by[r["phase"]][r["x1"]].append(float(r.get("correct") or 0))
        rx = set(by["revised"])
        def acc(d, keep=None):
            v = [c for x, cs in d.items() if keep is None or x in keep for c in cs]
            return (100 * sum(v) / len(v), len(v)) if v else (float("nan"), 0)
        fo, fr = acc(by["self"]), acc(by["revised"])
        po, pr = acc(by["self"], rx), acc(by["revised"], rx & set(by["self"]))
        print(f"{name:9s} full: own {fo[0]:.1f} (n={fo[1]}) rev {fr[0]:.1f} (n={fr[1]}) | paired on {len(rx & set(by['self']))} X1s: "
              f"own {po[0]:.1f} (n={po[1]}) rev {pr[0]:.1f} (n={pr[1]}) | scoring {dict(ver)}")


if __name__ == "__main__":
    main()
