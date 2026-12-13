"""M49 §2b: the "trained alone" model (no case) against gen3 with the case and base Granite with the case, paired by
val X1 (every governed relationship except revised is scored against X1's own key, as the no-case replies are).
Bootstrap over X1, 4,000 resamples, seed 0 (2.5 / 97.5 percentiles).

    python3 code/eval/analysis/m49_trained_alone.py      -> results/pairs-v1/eval-val/m49-trained-alone.md
"""
import collections
import json
import random
from pathlib import Path

EV = Path(__file__).resolve().parents[3] / "results/pairs-v1/eval-val"
GROUPS = [("follows, in-domain", {"self", "neighbor", "transfer", "noflip"}), ("follows, cross-domain", {"xd_neighbor", "xd_noflip"}),
          ("flips", {"same_domain_flip", "flip_neighbor", "transfer_flip"}), ("distinguished", {"distinguished"}),
          ("hardneg", {"hardneg"})]
GROUPS.append(("all governed (revised excluded)", set().union(*[g for _, g in GROUPS])))


def load(*runs):
    return [json.loads(l) for r in runs for l in open(EV / r / "samples.jsonl")]


def per_x1(S, arms):
    a = collections.defaultdict(list)
    for s in S:
        if s["phase"] in arms:
            a[s["x1"]].append(s["correct"] == 1.0)
    return {x: sum(v) / len(v) for x, v in a.items()}


def boot(d):
    rng = random.Random(0)
    bs = sorted(sum(rng.choice(d) for _ in d) / len(d) for _ in range(4000))
    return f"{100 * sum(d) / len(d):+.1f} [{100 * bs[100]:+.1f}, {100 * bs[3899]:+.1f}] (n X1 {len(d)})"


def main():
    solo = per_x1(load("sft-solo-v4minB-nocase"), {"control"})
    G, B = load("sft-gen3-v4minB", "sft-gen3-v4minB-gen2dist"), load("base-v4B", "base-v4B-gen2dist")
    L = ["# M49 §2b trained alone vs gen3 + case vs base + case (val)", "",
         f"trained alone, no case: {100 * sum(solo.values()) / len(solo):.1f}% (mean over {len(solo)} X1s)", "",
         "| relationships | gen3 + case | trained alone (same X1s) | gen3 − trained alone | base + case − trained alone |",
         "|---|---|---|---|---|"]
    for name, arms in GROUPS:
        g, b = per_x1(G, arms), per_x1(B, arms)
        xs = sorted(set(g) & set(solo))
        gacc = 100 * sum(s["correct"] == 1.0 for s in G if s["phase"] in arms) / sum(s["phase"] in arms for s in G)
        L.append(f"| {name} | {gacc:.1f} | {100 * sum(solo[x] for x in xs) / len(xs):.1f} | "
                 f"{boot([g[x] - solo[x] for x in xs])} | {boot([b[x] - solo[x] for x in sorted(set(b) & set(solo))])} |")
    (EV / "m49-trained-alone.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
