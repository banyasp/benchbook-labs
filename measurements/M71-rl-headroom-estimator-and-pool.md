# M71 · 2026-12-15 · RL design measurements: a tested headroom estimator, the 887-row RL pool, the start's headroom, pilot Jev cost

**Status: COMPLETE** (2026-12-15, 4:41-5:14 PM ET, by the RL-design Claude subagent; last run of the script 22:11 UTC
= 5:11 PM ET). No model run, no GPU, no LLM call, no network. Val only; nothing on the test split read. Used by
`docs/proposals/rl-design-v1.md` (notebook `docs/site/rl-design.html`).

## Data (box)
- RL pool: the 887 `part: second` rows of `results/sft/gen3/sft.jsonl`; their not_governed targets' base draws in
  `results/sft/gen3-ng/wv.jsonl`; `results/revcomp/backflip-audit/cells.json` (R123 flags);
  `results/audit/leak-sweep-20261215/sweep.json` (M66); `results/sft/gen4/sft.jsonl`; `data/datasets/pairs-v1/{eligibility.jsonl,cells-revised-comp-train.json}`.
- Start's val replies: `results/pairs-v1/eval-val/sft-gen3first1ep-v4minB{,-gen2dist}/samples.jsonl` (k = 4, scoring as
  stored, v5.1/v5.2); gen3 v1 `sft-gen3-v4minB`, `sft-gen3s1-v4minB`; unrelated arm on the 60 M48-far cells vs
  `results/nocase-ref/granite-4.2-8b/refs.jsonl` (R118), as M63.
- GRPO pilots: `results/grpo/{ck100rl1-20261204,pilot1-20261203,rlzero1-20261203}/{rollouts.jsonl,log_history.json}`;
  Jev cost log `results/costs/judge-calls.jsonl`.

## Code and command
`code/eval/analysis/rl_design_v1.py` (method in the docstring). From the repo root:

    PYTHONPATH=code .venv/bin/python -m eval.analysis.rl_design_v1      # ~1 min -> results/rl/design-v1/stats.{json,md}

## Results (copied from `results/rl/design-v1/stats.md` / `stats.json`)
1. **Headroom estimator, known-answer tests.** P(mixed group of 8) from k = 4: per-arm ML beta-binomial fit, then
   E[1 − p⁸ − (1 − p)⁸], vs M21's plug-in p̂ = s/4.
   - Simulation (400 × 60 cells, non-beta truth 0.351): beta-binomial 0.335 (ratio 0.96, RMSE 0.055); plug-in 0.227
     (0.65, 0.129).
   - Real 8-rollout groups, fit on 4 of 8 (200 draws): ck100rl1 observed 0.635, beta-binomial 0.618 (0.97), plug-in
     0.428 (0.67); pilot1 observed 0.391, 0.394 (1.01), 0.260 (0.66).
   - Degenerate fits (a or b > 1e6): cross-domain non-flip (both rewards), hard negative (choice reward).
2. **Pilots.** Mixed groups in the runs' own rollouts: ck100rl1 122/192, pilot1 75/192, rlzero1 60/192 (0.3125).
   ck100rl1: max KL 0.00216, median grad norm 0.025, clip region max 0; median step 1,275 s (pilot1 1,238 s); option
   alignment by exact text 695, by Jev 831, none 10 of 1,536.
   **Jev in the ck100rl1 window** (2026-12-04T22:04:52Z-12-05T06:40:12Z): 3,741 calls, $0.0796, $5.18e-5 and 2.44
   calls per rollout (the log has no caller tag: attribution assumes no other caller; hourly counts 204-596).
3. **Pool (887 rows).** 134 X1s, 107 families, all train; 0 X1 / family overlap with gen3-first SFT rows; 0 X1 overlap
   with gen4 (2,255 rows). Arms: same_domain_flip 150, self 134, distinguished 91, transfer_flip 84, hardneg 84,
   neighbor 81, transfer 80, noflip 70, random 68, lookalike 45. Options 2: 537, 3: 290, 4: 60; target position O1 347,
   O2 407, O3 121, O4 12 (always-O2 45.9%, uniform guess 42.9%). Flip rows flagged by R123: same-domain 106/150,
   transfer 49/84. Leaky-record row: 1 (`G3-PV1-full-00636`, served X2 `DR-CORPUS-NS-70619a3d-E14`). Revised cells on
   RL-side X1s (in set, not in the pool): 114.
4. **not_governed reference.** Target (one base draw) = answer key on 92/113 (random 57/68, look-alike 35/45); all 21
   disagreeing rows' X1s also have an own-case row in the pool. Round-0 draw pairs agree 101/111; two cells of one X1
   agree 61/69 (all 350 gen3-ng cells); target = modal of the other stored draws of its X1 on 100/112. Stored draws per
   X1: median 2, max 5 (1 of 89 X1s ≥ 5).
5. **Headroom at the start (gen3-first 1 epoch, val), strict reward (choice and the arm's relation):** accuracy /
   P(mixed 8): unrelated 0.575 / 0.665; distinguished 0.785 / 0.417; xd_neighbor 0.883 / 0.382; transfer_flip 0.797 /
   0.362; revised 0.900 / 0.323; transfer 0.904 / 0.248; flip_neighbor 0.896 / 0.236; self 0.930 / 0.186; noflip 0.959 /
   0.160; same_domain_flip 0.949 / 0.153; neighbor 0.961 / 0.106; hardneg 0.967 / 0.089; xd_noflip 0.988 / 0.091
   (degenerate). Pool expectation: 239 of 887 mixed (26.9%) strict, 218 (24.5%) choice.
   Majority-of-4 (strict, > half) vs per sample: unrelated 0.500 / 0.575, distinguished 0.738 / 0.785, transfer_flip
   0.837 / 0.797. gen3 v1 seeds 0 / 1 strict: unrelated 0.579 / 0.575, distinguished 0.746 / 0.738, transfer_flip
   0.791 / 0.767, self 0.984 / 0.971. Start prompt tokens (case arms, 2,476 replies) median 4,106, p95 4,783.

## Readings (Claude)
- M21's percentages are lower bounds (about two thirds of the truth); dated notes added to M21, M31, the experiment
  plan, `reports/SFT epochs before RL.md`, `experiments.html`, `rl-choices.html`. Only the estimator's bias is isolated.
- The pilots had gradient on a third to two thirds of their groups and still moved little: the dose (LR 1e-5, 24 steps)
  is the likelier limit than the signal [INFERRED].
- On the arms with headroom, the start's mode is no better than a single sample and SFT on the same pool did not help:
  RL there must find new answers, not sharpen [INFERRED; Yue et al. 2504.13837].

## LLMs in the loop
None. A reviewer subagent (Claude) checked the design and several numbers; the numbers above are from the saved script
output, re-derived by the RL-design subagent.
