# M22 · 2026-12-03 · GRPO on the GPU: plumbing, memory, throughput, the importance-sampling bug

**Status: COMPLETE** (both smokes).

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

## Results: smoke 2 (2026-12-03 18:38-19:21Z)

**The importance-sampling fix works.**

| | Smoke 1 (`sequence_mask` 3) | Smoke 2 (`token_truncate` 2) |
|---|---|---|
| IS ratio mean | 0.30 / 0.28 | **1.000 / 1.000** |
| IS ratio min / max | 0 / 2.7 | 0.38-0.53 / 2.0 (the cap) |
| Mean per-token log-prob gap | 0.013-0.015 | 0.015-0.017 |
| Grad norm | 0.008 / 0.002 | 0.037 / 0.017 |

So every rollout now contributes. The adapter weights moved by about 3.3e-6, which matches one Adam step at lr 3.3e-6
(step 2 of warmup).

**Signal.**
- Step 1 drew 8 prompts from the random, transfer_flip and same_domain_flip arms: **all 8 groups were mixed**
  (`frac_reward_zero_std` 0). Rights per group: 5, 7, 1, 4, 6, 6, 7, 3 of 8. Reward 0.61.
- Step 2 drew easier prompts: 7 of 8 groups were all-right; reward 0.94.
- Entropy was 0.61 and 0.54. No completion was truncated; mean length was 2,322 and 2,337 tokens.

**Throughput.** 64 rollouts per step took 20.6 and 19.6 minutes (`step_time` 1,235 s and 1,176 s):
- about 6 minutes to generate;
- about 14 minutes for the forward and backward pass (about 13 s per sequence).

So 8 prompts per step gives **about 24 prompts per hour, no better than 4 per step**. The backward pass dominates, and
it scales with the number of rollouts. GPU memory peaked at 43.8 GB during generation with vLLM at 0.58.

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
  - Smoke 2 shows a larger batch does not help per prompt. The levers left on one GPU are:
    - β = 0, which removes the reference forward pass (an estimated 15-20% of the backward-phase time; not measured);
    - fewer rollouts per prompt on easy arms;
    - more GPUs: a 4×L40S instance with DDP would give about 4× (Peter's cost call).
- **The 0.81 → 0.97 rewards and 50-75% degenerate groups repeat M21:** the gen1 pool from the gen1 final adapter gives
  little signal.
