# M28 · 2026-12-04 · GRPO from SFT gen1 checkpoint-100 (light SFT, then RL; a pilot)

**Status: COMPLETE** (written up 2026-12-07; eval finished 2026-12-05 08:48Z). Ran as step 2 of
`scripts/overnight_20261204.sh`.

**Outcome.**
- **Training:** reward 0.55-0.89 per step; entropy 0.52-0.76; no truncation (`log_history.json`).
- **Eval** (30-X1 val subset, outcome %, checkpoint-100 → + GRPO):

  | Relationship | Checkpoint-100 | + GRPO |
  |---|---|---|
  | follows | 89.9 | 92.4 |
  | in-domain flip | 65.2 | 75.8 |
  | flip-transfer | 65.0 | 64.0 |
  | unrelated | 42.5 | 50.0 |
  | no case (choice right) | 54.2 | 55.0 |

  - P(mixed group of 8) on no case: 36.1.
- **Reading.** Light SFT then RL moves in-domain flip (+10.6) and unrelated (+7.5) in 24 steps, but it stays below full
  SFT (92.4 / 61.7). The 30-X1 subset is noisy: about ±8-10 points.
  - The full-val eval (M31) is queued to tighten this.
- **General-capability side effects (M29):**
  - IFEval, GSM8K, MMLU-Pro and BFCL are flat;
  - MuSR pooled −2.5 vs base (checkpoint-100 alone −3.4);
  - declining an irrelevant tool (BFCL irrelevance) 80.0 vs 83.3, within noise.

*Original plan:* PLANNED. It would run about 8.5 hours of GRPO, then about 1.6 hours of eval.

**This is not Peter's RL run.** Peter asked for RL from a checkpoint after RL-zero (2026-12-04).

## Why checkpoint-100

M21 part B, on the 30-X1 val subset:

| | In-domain flip right | Flip-transfer right | P(mixed group of 8) under the choice reward |
|---|---|---|---|
| Checkpoint-100 (800 of 2,210 rows seen) | 72.0 | 67.0 | **35.6%** |
| Final adapter | 93.2 | 82.0 | 18.7% |
| Base | 5.3 | 19.0 | 28.5% |

Checkpoint-100 has learned most of the flip and keeps the most RL signal of any gen1 checkpoint. This is the "light SFT,
then RL" recipe the literature points to.

## Setup

- **Start:** `results/sft/run-gen1/checkpoint-100`, trainable. The KL reference is the same adapter, frozen (β 0.04).
- **GRPO:** `grpo.v3-tis-batch8.yaml`, reward `outcome`, 24 steps × 8 prompts from **all 7 gen1 arms** of the v4 pool
  (seed 0). These are the same arms as M27.
- **Eval:** `results/pairs-v1/eval-val-rlready/ck100rl1-v4B`, on the 30-X1 subset with the SFT prompt, k = 4, with the
  no-case rows. That matches M21 part B's checkpoint-100 run, so before and after compare directly with
  `PYTHONPATH=code .venv/bin/python -m eval.analysis.m21_rl_headroom --subset` (add the run to SUBSET_RUNS).
- **Output:** `results/grpo/ck100rl1-20261204/`. Logs: `logs/grpo-ck100rl1{,-chain}.log`.
