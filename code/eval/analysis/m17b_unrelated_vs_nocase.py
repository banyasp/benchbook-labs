"""M17b (2026-12-07, Claude; follow-up to Peter's question on the unrelated arm). Code only, over saved M17 replies.

For each val X1, compare the model's choices WITH the unrelated (random-arm) case against its own choices with NO
case, scored against the answer key:
  - accuracy with no case vs with the unrelated case (paired by X1);
  - when the unrelated-case reply differs from the model's modal no-case choice: does it move to gold or away?
  - position pull: does the reply choose the live option at the same list position as the option the unrelated case
    chose (the only way a cross-domain case's choice could be copied), compared with the same rate for the no-case
    replies on the same X1 (control).

    PYTHONPATH=code .venv/bin/python -m eval.analysis.m17b_unrelated_vs_nocase
"""
import json
from collections import Counter, defaultdict

CELLS = {c["x1"]: c for c in json.load(open("results/pairs-v1/eval-val/cells-val.json")) if c["arm"] == "random"}


def pos(o):
    return int(str(o).split("O")[-1]) if o and "O" in str(o) else None


def main():
    for run in ["base-v4B", "sft-ckpt300-v4B", "sft-final-v4B"]:
        S = [json.loads(l) for l in open(f"results/pairs-v1/eval-val/{run}/samples.jsonl")]
        nc, un = defaultdict(list), defaultdict(list)
        for s in S:
            if s["phase"] == "control":
                nc[s["x1"]].append(s)
            elif s["phase"] == "random":
                un[s["x1"]].append(s)
        acc_nc = acc_un = n = 0
        moved = Counter()
        pull_un = pull_nc = n_un = n_nc = 0
        for x1, U in un.items():
            N = nc.get(x1, [])
            if not N:
                continue
            gold = U[0]["gold_choice"]
            modal = Counter(s["translated_choice"] for s in N).most_common(1)[0][0]
            acc_nc += sum(s["translated_choice"] == gold for s in N) / len(N)
            acc_un += sum(s["translated_choice"] == gold for s in U) / len(U)
            n += 1
            for s in U:
                t = s["translated_choice"]
                if t == modal:
                    moved["same as own no-case choice"] += 1
                elif t == gold:
                    moved["changed, to gold"] += 1
                else:
                    moved["changed, away from gold"] += 1
            cp = pos(CELLS[x1]["x2_gold"]) if x1 in CELLS else None
            if cp:
                pull_un += sum(pos(s["translated_choice"]) == cp for s in U); n_un += len(U)
                pull_nc += sum(pos(s["translated_choice"]) == cp for s in N); n_nc += len(N)
        tot = sum(moved.values())
        print(f"{run}: X1s {n} | acc no case {100*acc_nc/n:.1f} | acc with unrelated case {100*acc_un/n:.1f}")
        print("   unrelated-case replies vs own modal no-case choice:", {k: f"{v} ({100*v/tot:.1f}%)" for k, v in moved.items()})
        print(f"   picks the live option at the unrelated case's chosen position: with case {100*pull_un/n_un:.1f}% vs no case {100*pull_nc/n_nc:.1f}% (control)")


if __name__ == "__main__":
    main()
