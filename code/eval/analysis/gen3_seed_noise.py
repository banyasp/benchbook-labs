"""gen3 seed noise floor (P8, 2026-12-15; Claude subagent): gen3 v1 seed 0 (`sft-gen3-v4minB`) vs seed 1
(`sft-gen3s1-v4minB`, same recipe and data, `sft_lora.v5-wsd-branch-seed1.yaml`) on the same 2,184 val replies' cells,
and the gen2-distance cells; then M61's Qwen-SFT-vs-gen3 differences set against that floor. No LLM call, no GPU.

    PYTHONPATH=code .venv-evals/bin/python -m eval.analysis.gen3_seed_noise [--out results/pairs-v1/eval-val/sft-gen3s1-v4minB/seed-noise.md]

Pairing: by (arm, x1, x2, idx) as M61 (idx pairs two independent draws of the same cell; that is fine for a paired
difference of means). CI: 95% bootstrap over X1 (4,000 resamples, seed 0) of the per-X1 mean difference
(`qwensft_vs_gen3_paired.boot`). Random arm (R118, R137): NEVER the samples' `correct` (key-scored); each Granite run is
scored against the base-Granite F/K-prefilled no-case reference (`results/nocase-ref/granite-4.2-8b/refs.jsonl`, modal
of 5), Qwen SFT against the base-Qwen reference (its own base model), and also both against one reference.
`*` = at least one reply in the row scored correct only through the LOOSENED omitted-list fallback (M59).
"""
from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path

from eval.analysis.qwensft_vs_gen3_paired import EV, boot, key, load, local, paired_table, refs

S0, S1, QW = "sft-gen3-v4minB", "sft-gen3s1-v4minB", "qwensft-v4minB"
CASE_ARMS = ["self", "neighbor", "transfer", "xd_neighbor", "noflip", "xd_noflip", "revised",
             "same_domain_flip", "flip_neighbor", "transfer_flip"]


def _diff(A, B, colA, colB, arm):
    """Paired per-X1 mean diff (A - B) on `arm`: returns (n, a_right, b_right, diff_pts, lo, hi, disagree)."""
    a = {key(r): r for r in A if r["phase"] == arm}
    b = {key(r): r for r in B if r["phase"] == arm}
    ks = sorted(set(a) & set(b))
    per = defaultdict(list)
    ra = rb = dis = 0
    for k in ks:
        x, y = bool(colA(a[k])), bool(colB(b[k]))
        ra += x
        rb += y
        dis += x != y
        per[k[1]].append(x - y)
    d = {x1: sum(v) / len(v) for x1, v in per.items()}
    lo, hi = boot(d) if d else (float("nan"), float("nan"))
    n = len(ks)
    return n, ra, rb, 100 * (ra - rb) / n if n else float("nan"), 100 * lo, 100 * hi, dis


def _avg_diff(Q, A, B, colQ, colA, colB, arm):
    """Qwen minus the mean of the two seeds, paired by (arm, x1, x2, idx); bootstrap over X1."""
    q = {key(r): r for r in Q if r["phase"] == arm}
    a = {key(r): r for r in A if r["phase"] == arm}
    b = {key(r): r for r in B if r["phase"] == arm}
    ks = sorted(set(q) & set(a) & set(b))
    per = defaultdict(list)
    for k in ks:
        per[k[1]].append(bool(colQ(q[k])) - (bool(colA(a[k])) + bool(colB(b[k]))) / 2)
    d = {x1: sum(v) / len(v) for x1, v in per.items()}
    if not d:
        return None
    lo, hi = boot(d)
    tot = sum(sum(v) for v in per.values()) / len(ks)
    return 100 * tot, 100 * lo, 100 * hi


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(EV / S1 / "seed-noise.md"))
    ap.add_argument("--json", default=str(EV / S1 / "seed-noise.json"))
    a = ap.parse_args()
    G0, G1, Q = load(S0), load(S1), load(QW)
    rg, rq = refs("granite"), refs("qwen")
    corr = lambda r: r["correct"]
    vs_g = lambda r: local(r["translated_choice"]) == rg[r["x1"]]["ref"]
    vs_q = lambda r: local(r["translated_choice"]) == rq[r["x1"]]["ref"]
    out = {"runs": {"seed0": S0, "seed1": S1, "qwen": QW}, "arms": {}}
    L = ["# gen3 seed 0 vs seed 1 (noise floor) and Qwen SFT against it (val, allpairs-scoring-v5.1)", "",
         f"Code: `eval.analysis.gen3_seed_noise`. Seed 0 = `{S0}` (gen3 v1), seed 1 = `{S1}`; same recipe, data and "
         "cells; k = 4. Paired by (arm, x1, x2, idx); CI = 95% bootstrap over X1 (4,000, seed 0) of the per-X1 mean "
         "difference. Random arm: each Granite run vs the base-Granite no-case reference (R118); never `correct` (R137).",
         "", "## 1. Seed 1 vs seed 0, paired", ""]
    L += paired_table(G1, G0, CASE_ARMS, la="seed 1", lb="seed 0")
    L += ["", "Random arm vs the base-Granite reference:", ""]
    L += paired_table(G1, G0, ["random"], colA=vs_g, colB=vs_g, la="seed 1", lb="seed 0")
    L += ["", "Random arm as the samples record it (answer key; for reference only, R137):", ""]
    L += paired_table(G1, G0, ["random"], la="seed 1", lb="seed 0")
    ng = {nm: sum(r.get("model_relation") == "not_governed" for r in R if r["phase"] == "random")
          for nm, R in (("seed0", G0), ("seed1", G1))}
    L.append(f"\nLabelled not_governed on the random arm: seed 0 {ng['seed0']}/244, seed 1 {ng['seed1']}/244.")
    # gen2-distance cells
    D0, D1 = load(S0 + "-gen2dist"), load(S1 + "-gen2dist")
    DQ = load(QW + "-gen2dist")
    L += ["", "## 2. gen2-distance cells (cell key as recorded), seed 1 vs seed 0", ""]
    L += paired_table(D1, D0, sorted({r["phase"] for r in D0}), la="seed 1", lb="seed 0")
    strict = lambda r: bool(r["correct"]) and r.get("model_relation") == "distinguished"
    L += ["", "Distinguished strictly (choice right AND relation `distinguished`):", ""]
    L += paired_table(D1, D0, ["distinguished"], colA=strict, colB=strict, la="seed 1", lb="seed 0")
    for nm, R in (("seed 0", D0), ("seed 1", D1), ("Qwen SFT", DQ)):
        xs = [r for r in R if r["phase"] == "distinguished"]
        L.append(f"- {nm}: distinguished labels {dict(Counter(str(r.get('model_relation')) for r in xs).most_common())}")
    # noise floor vs Qwen
    L += ["", "## 3. Qwen SFT differences against the seed noise floor", "",
          "seed diff = seed 1 − seed 0. Qwen − s0 is M61's column. Qwen − mean = Qwen minus the average of the two "
          "seeds per paired reply. Two tests: (A) strict = Qwen beats BOTH seeds with a 95% CI (by X1) excluding 0; "
          "(B) Qwen − mean of seeds has a CI excluding 0 AND |Qwen − mean| > |seed 1 − seed 0|. The X1 bootstrap does "
          "not contain training-seed variance; with two seeds, |seed 1 − seed 0| is the only direct read of it.", "",
          "| arm | seed 1 − seed 0 [CI] | replies where the seeds disagree | Qwen − s0 [CI] | Qwen − s1 [CI] | "
          "Qwen − mean of seeds [CI] | (A) beats both seeds | (B) beyond the seed gap |", "|---|---|---|---|---|---|---|---|"]
    rows = [(arm, corr, corr, corr, Q, G0, G1) for arm in CASE_ARMS]
    rows += [("random (each vs its own base ref)", vs_q, vs_g, vs_g, Q, G0, G1),
             ("random (both vs base-Granite ref)", vs_g, vs_g, vs_g, Q, G0, G1),
             ("random (both vs base-Qwen ref)", vs_q, vs_q, vs_q, Q, G0, G1),
             ("distinguished (gen2dist, choice)", corr, corr, corr, DQ, D0, D1),
             ("distinguished (gen2dist, strict)", strict, strict, strict, DQ, D0, D1),
             ("hardneg (gen2dist)", corr, corr, corr, DQ, D0, D1)]
    for name, cq, c0, c1, QQ, A0, A1 in rows:
        arm = name.split(" ")[0]
        sd = _diff(A1, A0, c1, c0, arm)
        q0 = _diff(QQ, A0, cq, c0, arm)
        q1 = _diff(QQ, A1, cq, c1, arm)
        qm = _avg_diff(QQ, A0, A1, cq, c0, c1, arm)
        surv = q0[4] > 0 and q1[4] > 0 or q0[5] < 0 and q1[5] < 0
        surv_b = bool(qm) and (qm[1] > 0 or qm[2] < 0) and abs(qm[0]) > abs(sd[3])
        out["arms"][name] = {"n": sd[0], "seed0_right": sd[2], "seed1_right": sd[1], "seed_diff": sd[3:6],
                             "seed_disagree_replies": sd[6], "qwen_right": q0[1], "qwen_minus_s0": q0[3:6],
                             "qwen_minus_s1": q1[3:6], "qwen_minus_mean": qm, "survives_A_both_seeds": surv,
                             "survives_B_beyond_seed_gap": surv_b}
        f = lambda t: f"{t[0]:+.1f} [{t[1]:+.1f}, {t[2]:+.1f}]"
        L.append(f"| {name} | {f(sd[3:6])} ({sd[1]} vs {sd[2]} of {sd[0]}) | {sd[6]}/{sd[0]} | {f(q0[3:6])} | "
                 f"{f(q1[3:6])} | {f(qm) if qm else '-'} | {'yes' if surv else 'no'} | {'yes' if surv_b else 'no'} |")
    # format health
    L += ["", "## 4. Format health (case arms + random; control excluded)", "",
          "| run | replies | off-menu | no verdict choice | eval_lint | finish=length |", "|---|---|---|---|---|---|"]
    for nm, R in (("seed 0", G0), ("seed 1", G1)):
        xs = [r for r in R if r["phase"] != "control"]
        L.append(f"| {nm} | {len(xs)} | {sum(bool(r.get('off_menu')) for r in xs)} | "
                 f"{sum(not r.get('parsed_choice') for r in xs)} | {sum(bool(r.get('eval_lint')) for r in xs)} | "
                 f"{sum(r.get('finish_reason') == 'length' for r in xs)} |")
    # failure structure per seed: wrong replies by relation label (+off-menu), flips-reply via consistency, R123 split
    from eval.analysis.qwensft_vs_gen3_paired import _via_check
    L += ["", "## 5. Wrong replies by the model's relation label (case arms)", "", "| arm | seed 0 | seed 1 |", "|---|---|---|"]
    for arm in CASE_ARMS:
        cols = []
        for R in (G0, G1):
            c = Counter(str(r.get("model_relation")) + ("/off-menu" if r.get("off_menu") else "")
                        for r in R if r["phase"] == arm and not r["correct"])
            cols.append(", ".join(f"{k} {v}" for k, v in c.most_common()) or "-")
        L.append(f"| {arm} | " + " | ".join(cols) + " |")
    L += ["", "`flips` replies whose choice (through the reply's own options map) is not the cited item's `then` "
          "(`qwensft_vs_gen3_paired._via_check`; R138):", "",
          "| arm | run | flips replies | consistent | choice != then (wrong) |", "|---|---|---|---|---|"]
    for arm in ("same_domain_flip", "flip_neighbor", "transfer_flip"):
        for nm, run, R in (("seed 0", S0, G0), ("seed 1", S1, G1)):
            xs = [r for r in R if r["phase"] == arm and r.get("model_relation") == "flips"]
            c = Counter()
            wm = 0
            for r in xs:
                st, _ = _via_check(EV / run, r)
                c[st] += 1
                wm += st == "choice != then" and not r["correct"]
            L.append(f"| {arm} | {nm} | {len(xs)} | {c['consistent']} | {c['choice != then']} ({wm}) |")
    cells = {(c["arm"], c["x1"], c["x2"]): c["cell"] for c in json.load(open(EV / "cells-val-m48.json"))}
    bf = {c["cell"]: c["status"] for c in json.load(open(EV.parents[2] / "results/revcomp/backflip-audit/cells.json"))}
    L += ["", "Flip arms by the R123 back-flip audit (flag only, O69):", "",
          "| arm | back-flip | seed 0 | seed 1 |", "|---|---|---|---|"]
    for arm in ("same_domain_flip", "flip_neighbor", "transfer_flip"):
        for stt in ("ok", "flagged"):
            row = []
            for R in (G0, G1):
                xs = [r for r in R if r["phase"] == arm and bf.get(cells.get((arm, r["x1"], r["x2"]))) == stt]
                row.append(f"{sum(bool(r['correct']) for r in xs)}/{len(xs)}")
            L.append(f"| {arm} | {stt} | " + " | ".join(row) + " |")
    Path(a.out).write_text("\n".join(L) + "\n")
    Path(a.json).write_text(json.dumps(out, indent=1))
    print("\n".join(L))


if __name__ == "__main__":
    main()
