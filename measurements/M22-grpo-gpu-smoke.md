# M22 · 2026-12-03 · GRPO on the GPU: plumbing, memory, throughput, the importance-sampling bug

**Status: COMPLETE for smoke 1. Smoke 2 is running** (results are filled in below when it finishes).

These are plumbing tests, not training: 2 optimizer steps each. Nothing here says whether RL helps.

## Question

- Does GRPO v2 (`code/training/grpo.py` on the RL pool, vLLM colocated) run end to end on the one L40S?
- What does a step cost?
- Do the reward, the monitors and the rollout log behave?

## Data and runs

| | Smoke 1 | Smoke 2 |
|---|---|---|
| Output | `results/grpo/smoke-gpu-20261203` | `results/grpo/smoke2-gpu-20261203` |
| Config | `grpo.v2-pool-vllm.yaml` | `grpo.v3-tis-batch8.yaml` |
| Prompts | 16 random pool rows (seed 0) | 16 rows from the random, transfer_flip and same_domain_flip arms |
| Steps | 2 × (4 prompts × 8) | 2 × (8 prompts × 8) |
| Common | Start: gen1 final adapter. Reward: `outcome` (reward.v1). Judge: Jev Choice (cached). No wandb. | same |

Every rollout is in `<run>/rollouts.jsonl` (on the box only).

- **Command:** `PYTHONPATH=code .venv/bin/python -m training.grpo --config <cfg> --sft-adapter
  results/sft/run-gen1/adapter --reward outcome [--arms ...] --limit 16 --max-steps 2 --out <run> --no-wandb`.
  Logs are `logs/grpo-smoke{,2}-gpu-20261203.log`.
- **LLMs:**
  - the policy: Granite with LoRA (HF for training, vLLM for generation);
  - the judge: Jev Choice, for option alignment when the exact-text pre-pass fails.
  - No numbers were Claude-read.

## Results: smoke 1 (2026-12-03 18:12-18:37Z)

**Runs end to end.** Model and vLLM load in about 4.5 minutes. The two steps took 10.4 and 11.1 minutes (1,312 s
total). The adapter and checkpoint-2 were saved.

**Memory.**
- About 40.1 GB in use during generation: HF policy about 17 GB plus vLLM at 0.5 × 46 GB.
- About 24.9 GB during the backward pass: vLLM sleep mode offloads its weights and KV cache.

**One step = 32 rollouts.**
- About 4-5 minutes to generate (mean completion 2,263 and 2,374 tokens; none truncated).
- About 5-6 minutes for the forward and backward pass. Each sequence is about 8.7k tokens (prompt plus completion),
  with gradient checkpointing and the reference forward (β 0.04).
- That makes **about 24 prompts per hour**.

**Reward.**

| | Step 1 | Step 2 |
|---|---|---|
| Mean | 0.81 | 0.97 |
| choice / relation / via | 0.81 / 0.84 / 0.50 | 0.97 / 1.00 / 1.00 |
| has_verdict | 1.0 | 1.0 |
| Groups with all 8 rewards equal (`frac_reward_zero_std`) | 50% | 75% |

Per group in step 1:
- two own-case groups: 8 of 8 right;
- a transfer: 7 of 8;
- an in-domain flip: 3 of 8.

**Entropy** was 0.40 and 0.48 (not collapsed). **KL** was 0 at both steps, as expected: the learning rate is 0 at
step 1 (warmup), so the policy still equals the reference.

**Importance-sampling correction (the bug).**
- The trainer and vLLM log-probs differ by 0.013 per token on average (max 0.9-1.2).
- With TRL's default `sequence_mask` (cap 3), the per-sequence ratio is exp of the summed gap over about 2,300 tokens.
  It ends up near 0 or far above the cap, either way contributing zero.
- The ratio's mean was **0.30 and 0.28**, with min 0 and max 2.7 and 1.6. **About 70% of rollouts were effectively
  discarded.**
- Grad norm was 0.008 and 0.002. Smoke 2 tests the fix: per-token truncation (TIS) at a cap of 2.

## Results: smoke 2

*(To be filled in when it finishes.)*

## Readings (Claude)

- **The plumbing works:** pool data, the reward (with the not_governed rule), the zero-weight monitors, the rollout
  log, sleep mode, saving, and the KL reference adapter.
- **TRL's default vLLM correction is wrong for replies this long.**
  - Sequence-level masking compounds a normal bf16 per-token mismatch over 2,300 tokens and throws most rollouts away.
  - Every GRPO config from v3 on uses `token_truncate`.
  - Log `sampling/importance_sampling_ratio/mean` in every run. It should stay near 1.
- **Throughput is the constraint.** At 24 prompts per hour, one pass over the full 2,215-prompt pool takes about 90
  hours. A filtered pool of about 500 prompts takes about 20 hours per epoch on this GPU.
  - Generation (about 300 tokens/s at batch 32) is KV-bound.
  - The backward pass is FLOP-bound: the 6.5k-token prompt is re-processed for every rollout.
  - Smoke 2 measures how much a larger batch and more vLLM memory help.
- **The 0.81 → 0.97 rewards and 50-75% degenerate groups repeat M21:** the gen1 pool from the gen1 final adapter gives
  little signal.
