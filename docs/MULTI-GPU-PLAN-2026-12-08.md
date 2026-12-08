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

Ready to launch now (code done and CPU-checked; no decision needed): items 1–4 of day 1. Gen2 SFT and the RL arm wait on
Peter's mix and RL decisions.

1. **Day 1:**
   - GPU 0: **Qwen 3.5 9B SFT on gen1** (`sft_lora.v6-qwen35.yaml`, data `results/sft/gen1-qwen35/golden.jsonl`;
     ~4–5 h; first check that vLLM serves a LoRA on Qwen 3.5's linear-attention projections, else drop them).
   - GPU 1: **P1b flip-gold audit** (`scripts/p1b_flip_audit.sh`, 3 local panel models, ~4 h); its flags go to Peter
     before gen2 reuses those flips.
   - GPU 2: **2-GPU GRPO smoke** (with GPU 3, 2 steps, ~20 min), then the **base baselines**: Qwen on the raw v4 prompt
     (`--model qwenraw --mode B --scaffold v4`, the fair base for Qwen SFT) and Granite with thinking on (mode A).
   - GPU 3: the rest of queue h if unfinished (M31 full-val of the RL checkpoints, faithfulness on ck-100 / RL, the
     12k MMLU-Pro / GPQA re-runs).
   - The look-alike "does the case govern?" panel check (544 candidates) slots in after P1b on GPU 1.
2. **Day 2:** gen2 SFT (one ordered WSD run on 1 GPU; its branch checkpoint and final model are two arms) once Peter
   approves the mix; Qwen SFT val eval and faithfulness on 2 GPUs; test-split evals stay closed.
3. **Day 3:** GRPO arm on the 30% families on 3–4 GPUs (DDP); second seeds of the SFT arms, one per GPU.
4. **Day 4:** val evals of all arms (DP), side-effect suite on the final adapters. Test once, after Peter freezes.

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
