"""M34b (2026-12-07, Claude; Peter: is Luna less moved by our cases because it has its own opinions?). Code only.

For each model, X1 and case arm: the model's PRIOR is its modal no-case choice on that X1 (text-corrected). We ask:
  - agree_prior   share of case replies that pick the prior
  - follow_case   share of case replies that pick the served case's verdict (mapped to X1's options)
  - the key cut:  among cells where the case's verdict DISAGREES with the model's prior, how often does the model
                  switch to the case's verdict ("switch")? On follows arms switching is right; on flip arms it is the
                  copying error. A model that is "prior-dominated" switches rarely on both.
    PYTHONPATH=code .venv/bin/python -m eval.analysis.m34b_case_influence
"""
from collections import Counter, defaultdict

from eval.analysis.m17_sft_val import collect, LABEL

FOLLOWS = {"self", "neighbor", "noflip", "transfer", "xd_neighbor", "xd_noflip", "revised"}
FLIPS = {"same_domain_flip", "flip_neighbor", "transfer_flip"}


def main():
    rows = collect()
    prior = defaultdict(Counter)
    for r in rows:
        if r["arm"] == "control" and r["choice_t"]:
            prior[(r["run"], r["x1"])][r["choice_t"]] += 1
    out = defaultdict(lambda: defaultdict(lambda: [0, 0, 0, 0]))   # run -> group -> [n_dis, switched, n_agree, kept]
    for r in rows:
        if r["arm"] not in FOLLOWS | FLIPS or not r["choice_t"] or not r.get("served"):
            continue
        p = prior.get((r["run"], r["x1"]))
        if not p:
            continue
        pr = p.most_common(1)[0][0]
        g = "follows arms" if r["arm"] in FOLLOWS else "flip arms"
        c = out[r["run"]][g]
        if r["served"] != pr:
            c[0] += 1
            c[1] += r["choice_t"] == r["served"]
        else:
            c[2] += 1
            c[3] += r["choice_t"] == pr
    print("| model | arm group | case verdict ≠ own no-case choice: n | switched to the case | case verdict = own choice: n | kept it |")
    print("|---|---|---|---|---|---|")
    for run in ["base", "sft-final", "luna"]:
        for g in ["follows arms", "flip arms"]:
            n, s, m, k = out[run][g]
            if n or m:
                print(f"| {run} | {g} | {n} | {100 * s / max(n, 1):.1f}% | {m} | {100 * k / max(m, 1):.1f}% |")


if __name__ == "__main__":
    main()
