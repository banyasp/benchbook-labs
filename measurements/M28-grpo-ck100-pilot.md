# M28 · 2026-12-04 · GRPO from SFT gen1 checkpoint-100 (light SFT, then RL; a pilot)

**Status: PLANNED.** Step 2 of `scripts/overnight_20261204.sh`, after M27. It runs about 8.5 hours of GRPO, then about
1.6 hours of eval.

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
