# M27 · 2026-12-03 · GRPO RL-zero pilot: base Granite + fresh LoRA, no SFT (a dynamics pilot)

**Status: PLANNED.**
- Queued by `scripts/grpo_rlzero_pilot_chain.sh`. It waits for the M21 sweep and the M26 runs (about 23:30Z), then
  runs about 8 hours of GRPO and about 1.5 hours of eval. Expected to finish about 09:30Z on 2026-12-04.
- If GRPO from base fails to produce an adapter, the chain falls back to the SFT-start pilot (M24).

**This is not Peter's RL run.** It tests his question: does RLVR from base, without SFT, learn anything, and which
relationships?

## Setup

- **Prompt:** whichever of v4, v4chk and v4chkex gives base the most outcome-reward signal on the 30-X1 subset (M26:
  mean P(mixed group of 8) over follows, in-domain flip, flip-transfer and unrelated).
  - The choice is written to `results/grpo/rlzero1-20261203/prompt_format.txt` and logged in
    `logs/grpo-rlzero1-chain.log`.
  - The gen1 pool is rebuilt with that prompt: same cells, same keys (`training.rl_data --format`; output
    `results/rl/pool-gen1-<format>/`).
- **GRPO:** `grpo.v3-tis-batch8.yaml`, reward `outcome`.
  - Base Granite plus a fresh LoRA (r 16, alpha 32, all linear); β 0.04 to base (adapters disabled).
  - lr 1e-5; 24 steps × 8 prompts, drawn from all 7 gen1 arms (seed 0).
- **Eval:** the adapter on the same 30-X1 subset with the same prompt, k = 4, no no-case rows
  (`results/pairs-v1/eval-val-rlready/rlzero1-<format>-B`). Compared with base on that prompt (M26): before and after.

## How to read it

- From `results/grpo/rlzero1-20261203/log_history.json` and `rollouts.jsonl`:
  - reward and `frac_reward_zero_std` per step, and the reward per arm (rollouts);
  - whether `flips` ever appears in the flip arms' rollouts, and whether it rises.
- Then rerun `PYTHONPATH=code .venv/bin/python -m eval.analysis.m26_rlzero_prompts` after adding the pilot run to its
  RUNS.
