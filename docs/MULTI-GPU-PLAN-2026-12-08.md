# Multi-GPU plan for the paper sprint (2026-12-08)

*Written by Claude for Peter, ahead of moving from g6e.2xlarge (1× L40S) to g6e.24xlarge (4×, fits the approved 128
vCPU quota) or g6e.48xlarge (8×, needs the 192 appeal). Nothing here has run on more than one GPU yet. The data disk is
EBS and survives a stop/start; the instance-store NVMe (`/opt/dlami/nvme`) is empty.*

## What parallelizes, and how

| Work | How on N GPUs | Engineering needed | Expected speed-up |
|---|---|---|---|
| Eval (allpairs, capability suite) | `DP=N bash code/inference/serve.sh` (vLLM data-parallel replicas behind one port), raise client concurrency ~N× | None. serve.sh already supports DP; LoRA via `EXTRA` | ~N× |
| Independent runs (seeds, SFT arms, different models) | One process per GPU with `CUDA_VISIBLE_DEVICES=k` | Run on distinct ports; a small launcher script | N× (perfect) |
| SFT (LoRA 8B, ~2,200 rows) | One run per GPU (fits on one L40S) | None | 1× per run; run arms/seeds in parallel |
| GRPO (primary) | DDP with vLLM colocated on every GPU: `accelerate launch --num_processes N -m training.grpo ...` (the same setup as today, once per GPU) | Done 2026-12-08: grpo.py is rank-aware (per-rank rollout logs, rank-0 meta/wandb, gradient_accumulation_steps divided by N so a step is still 64 rollouts). CPU tests pass; the first 2-GPU smoke (2 steps) must run on the new box | ~N× per run (each GPU generates and trains on 1/N of the rollouts) |
| GRPO (fallback) | TRL server mode: `trl vllm-serve` on K GPUs, trainer on 1 GPU (`vllm_mode: server`) | A config variant and a NCCL weight-sync check. Cannot be smoked on a 1-GPU box (NCCL needs a GPU per process) | Only worth it if DDP is memory-bound; not expected for LoRA 8B |

## A schedule on 4 GPUs (g6e.24xlarge), days 1–4 after the switch

1. **Day 1:**
   - GPU 0: gen2 SFT, one ordered WSD run. Its branch checkpoint and final model are the two arms.
   - GPUs 1–3: the test-split eval of base and gen1 SFT (DP = 3).
   - Then GPUs 1–2: the 2-GPU GRPO smoke (≈20 min).
2. **Day 2:**
   - GRPO arm on the 30% families on 3–4 GPUs (DDP).
3. **Day 3:**
   - Second seeds (SFT-only, shuffled 100% control), one per GPU.
   - Val evals.
4. **Day 4:** test-split evals of the final models (DP = 4); the side-effect suite.

On 8 GPUs, days 1–2 and 3–4 overlap: about 2 days in all.

## Before switching (to do on the current box)

- ~~Server-mode config~~: replaced by DDP + colocate (done in code; see the table). First thing on the new box: a
  2-step, 2-GPU GRPO smoke (`--max-steps 2 --no-wandb`), checking that both rollout logs fill and the step time drops.
- Stop the GPU queue at a clean point. Every eval resumes from its saved replies; GRPO resume is fixed (R102), but
  prefer restarting a run over resuming one.
- Note the running state in `logs/` and `measurements/runs.yaml`. Peter restarts the Claude session after the switch.

## Cost control

Run the large instance only while there is parallel work queued (≈ 4–5 days), then switch back. A daily check against
the queue avoids paying for idle GPUs.
