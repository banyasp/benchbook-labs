# M24 · 2026-12-03 · GRPO pilot 1: 24 steps of the `outcome` reward from SFT gen1 (a dynamics pilot)

**Status: COMPLETE, with a defect** (updated 2026-12-06).
- **Resume bug (found 2026-12-05, R102).** The resume from checkpoint-10 restored only the `ref/` adapter. transformers'
  `_load_from_checkpoint` loads only the adapter *subdirectories* when any exist, and our checkpoints keep the policy at
  the root and the reference in `ref/`. So steps 11-24 restarted the policy from the SFT adapter.
  - Evidence: KL 0 at step 11; the final adapter's weights sit near SFT.
  - **The evaluated adapter is SFT gen1 + 14 GRPO steps, not 24.**
  - Fix owed in `code/training/grpo.py`: on resume, load the root `adapter_model.safetensors` into the `default`
    adapter (e.g. peft `set_peft_model_state_dict`), then check on the GPU that KL continues.
- **Eval** (30-X1 val subset, outcome %, `eval.analysis.m26_rlzero_prompts`), SFT final → final + RL:
  follows 96.3 → 95.2; in-domain flip 92.4 → 93.2; flip-transfer 82.0 → 85.0; unrelated 61.7 → 65.0.
  No-case choice right (m21b): 60.0 → 62.5. All within noise on 30 X1s.
- Training curves: reward 0.80-1.00 per step, entropy 0.46-0.57.
- General-capability side effects: M29.

*Earlier status (2026-12-04): PARTIAL.*
- **What happened:** the chain was meant to be stopped on 2026-12-03 but was not; my `kill` hit a wrapper process. It
  started GRPO at 00:03Z and reached **step 10 of 24** (checkpoint-10, 640 rollouts).
- **Stopped at 02:35Z** at Peter's request, so the GPU could run RL-zero (M27) and RL from checkpoint-100 (M28) first.
- **Resumes from `checkpoint-10`** as step 3 of `scripts/overnight_20261204.sh` (`training.grpo --resume-from`).
- **Steps 1-10:**
  - reward 0.80-0.98 per step (most groups all right; little signal, as M21 predicted);
  - IS ratio mean 1.00 at every step;
  - entropy 0.50-0.56, stable.

*Original plan:* PLANNED.
- Queued by `scripts/grpo_pilot_chain.sh` to start when the M21 part-B checkpoint sweep finishes (about 22:40Z on
  2026-12-03).
- 24 steps take about 8 hours, then the eval about 1.6 hours. Expected to finish about 08:30Z on 2026-12-04.
- Update this entry when it completes.

**This is not Peter's RL run.** The reward, data split, starting checkpoint and KL are his decisions (D1-D4 in
`docs/STATUS-2026-12-03.md`). The pilot answers only dynamics questions, on the setup we already have:
- Does the IS ratio stay near 1?
- Does entropy hold?
- Does the reward rise on prompts with signal?
- Does val outcome move, and in which arms? Does anything break (format, length, not_governed escape)?

## Setup

- **Start:** the gen1 final adapter, `results/sft/run-gen1/adapter`. The KL reference is the same adapter, frozen.
- **Config:** `code/training/configs/grpo.v3-tis-batch8.yaml`.
  - Dr. GRPO, G = 8, 8 prompts per step.
  - β 0.04, lr 1e-5 constant (3 warmup steps).
  - T 1.0, top_p 1.
  - Importance-sampling correction: token_truncate at 2.
  - Completions capped at 4,096 tokens; truncated ones masked.
- **Reward:** `outcome` (reward.v1), the judge Jev Choice (cached).
- **Prompts:** 192 gen1 pool rows (seed 0, shuffled) from the arms that still give signal (M21): neighbor, transfer,
  same_domain_flip, transfer_flip and random. Own case and non-flip edit are left out, being saturated. These are SFT
  training prompts: 100% overlap (R100).
- **Eval:** the pilot adapter on the 30-X1 val subset (`cells-val-rlready30.json`), k = 4.
  - Run: `results/pairs-v1/eval-val-rlready/grpo-pilot1-v4B`, registered in `runs.yaml`.
  - The final adapter, checkpoint-300 and checkpoints 100 and 200 have the same cells (M21 part B).
- **Output:** `results/grpo/pilot1-20261203/`: `rollouts.jsonl` (every rollout), `log_history.json`, a checkpoint
  every 10 steps (made read-only at the end), and `adapter/`.
- **Logs:** `logs/grpo-pilot1.log` and `logs/grpo-pilot1-chain.log`. Metrics go to wandb, project benchbook, group
  grpo.

## How to read it

- **Training dynamics:** from `log_history.json`, per step:
  - `reward`, `frac_reward_zero_std`, `entropy`, `kl`;
  - `sampling/importance_sampling_ratio/mean` (should be near 1);
  - `completions/mean_length`, `completions/clipped_ratio`;
  - `rewards/m_relation/mean`, `rewards/m_via/mean`, `rewards/m_has_verdict/mean`.
- **Val:** `PYTHONPATH=code .venv/bin/python -m eval.analysis.m21_rl_headroom --subset` puts the `grpo-pilot1` row
  next to the SFT checkpoints. For per-arm intervals, run `eval.analysis.m17_sft_val`-style tables over the run.
- **Red flags:**
  - val outcome or flip accuracy down;
  - more `not_governed` replies on arms with a relevant case;
  - entropy falling fast;
  - IS ratio mean far from 1;
  - lengths growing.

## How to stop it

`kill $(cat logs/grpo-pilot1.pid)` stops training. Every checkpoint so far is kept. The chain then finds no
`adapter/` and exits. To stop everything: `pkill -f grpo_pilot_chain` and `bash code/inference/serve.sh --stop`.
