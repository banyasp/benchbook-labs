"""M53 (2026-12-14, Claude): 1-epoch vs 2-epoch SFT on gen3's 2,059 SFT-side rows, against gen3 v1 (one pass over
all 2,946 rows: the same 2,059 first, then the 887 RL-pool rows), on val, per relationship.

Same scoring as M50 (`m50_gen3_compare`): choice accuracy per arm, k = 4; the unrelated arm against base Granite's
F/K-prefilled no-case reference on the M48-far cells; distinguished by choice and strictly. Adds the RL-start scorecard
items that need no reward definition: parse rate, choice diversity across the k = 4 replies of a cell (share of cells
whose replies give 2+ distinct choices, and share with mixed correct/incorrect = a proxy for mixed GRPO groups on val,
not the RL pool), and paired effects (per cell mean over k, bootstrap over X1, 4,000 resamples, seed 0).

    cd code && ../.venv-evals/bin/python -m eval.analysis.m53_epoch_compare   -> results/pairs-v1/eval-val/m53-epochs.md
"""
from __future__ import annotations

from collections import Counter, defaultdict

from eval.analysis.m50_gen3_compare import ARMS, EV, FOLLOWS5, _local, cellmeans, effect, frac, samples

MODELS = [("gen3 v1", "sft-gen3-v4minB"), ("1 epoch", "sft-gen3first1ep-v4minB"), ("2 epochs", "sft-gen3first2ep-v4minB")]
ALL = ARMS + ["random", "distinguished", "hardneg"]


def diversity(S, arms):
    by = defaultdict(list)
    for s in S:
        if s["phase"] in arms:
            by[(s["phase"], s["x1"], s["x2"])].append(s)
    n = len(by)
    if not n:
        return "—", "—"
    multi = sum(len({_local(r.get("translated_choice")) for r in v}) > 1 for v in by.values())
    mixed = sum(0 < sum(r.get("correct") == 1.0 for r in v) < len(v) for v in by.values())
    return f"{multi}/{n} {100 * multi / n:.1f}%", f"{mixed}/{n} {100 * mixed / n:.1f}%"


def main():
    S = {lab: samples(run) for lab, run in MODELS}
    labs = [l for l in S if S[l]]
    rows = {}
    for lab in labs:
        by = defaultdict(list)
        for s in S[lab]:
            by[s["phase"]].append(s)
        r = {}
        tot = [s for s in S[lab]]
        r["parsed choice (all phases)"] = (f"{sum(s.get('parsed_choice') is not None for s in tot)}/{len(tot)} "
                                          f"{100 * sum(s.get('parsed_choice') is not None for s in tot) / len(tot):.1f}%")
        r["no case (vs key)"] = frac(by["control"])
        r.update({a: frac(by[a]) for a in ARMS})
        r["follows five"] = frac([s for a in FOLLOWS5 for s in by[a]])
        r["departs (3 flip arms)"] = frac([s for a in ("same_domain_flip", "flip_neighbor", "transfer_flip") for s in by[a]])
        r["unrelated (vs base no-case ref, far cells)"] = frac(by["random"])
        r["unrelated: % not_governed"] = (f"{100 * sum(s.get('model_relation') == 'not_governed' for s in by['random']) / len(by['random']):.1f}%"
                                          if by["random"] else "—")
        r["distinguished (choice)"] = frac(by["distinguished"])
        r["distinguished (strict)"] = frac(by["distinguished"], strict="distinguished")
        r["distinguished: labelled flips"] = (f"{sum(s.get('model_relation') == 'flips' for s in by['distinguished'])}/{len(by['distinguished'])}"
                                              if by["distinguished"] else "—")
        r["hardneg"] = frac(by["hardneg"])
        d_multi, d_mixed = diversity(S[lab], ALL)
        r["cells with 2+ distinct choices (k=4)"] = d_multi
        r["cells with mixed right/wrong (k=4)"] = d_mixed
        rows[lab] = r
    L = ["# M53 epoch comparison (val): gen3 v1 vs 1-epoch vs 2-epoch on the SFT-side rows", "",
         "| arm | " + " | ".join(labs) + " |", "|---" * (len(labs) + 1) + "|"]
    for k in rows[labs[0]]:
        L.append(f"| {k} | " + " | ".join(rows[l].get(k, "—") for l in labs) + " |")
    m = {lab: cellmeans(S[lab], ALL) for lab in labs}
    groups = ([("follows five", FOLLOWS5), ("departs (3 flip arms)", ["same_domain_flip", "flip_neighbor", "transfer_flip"]),
               ("all arms", ALL)] + [(a, [a]) for a in ALL])
    for a_lab, b_lab in [("1 epoch", "2 epochs"), ("gen3 v1", "1 epoch"), ("gen3 v1", "2 epochs")]:
        if a_lab not in m or b_lab not in m:
            continue
        L += ["", f"| arm | {a_lab} → {b_lab}, pp, paired by cell, bootstrap over X1 |", "|---|---|"]
        for name, arms in groups:
            keys = [k for k in m[a_lab] if k[0] in arms and k in m[b_lab]]
            L.append(f"| {name} | {effect(m[a_lab], m[b_lab], keys)} |")
    for lab in labs:
        wrong = Counter((s["phase"], s.get("model_relation")) for s in S[lab] if s.get("correct") != 1.0 and s["phase"] != "control")
        L += ["", f"{lab} wrong replies by (arm, relation): " + ", ".join(f"{a}/{r}: {n}" for (a, r), n in wrong.most_common(16))]
    (EV / "m53-epochs.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
