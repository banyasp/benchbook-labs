# M74 · 2026-12-16 · Qwen 3.5 SFT ran the pure-torch Gated DeltaNet fallback; with fla + causal-conv1d it is 3.5x faster (R130)

**Status: COMPLETE** (2026-12-16, 5:31-8:19 PM ET, Claude subagent; perturbation control added 8:18 PM ET through
orchestrator job `m74-perturb`). No LLM in the loop (policy models run as training forward/backward only; no judge).
Earlier versions: `versions/M74-qwen-gdn-kernels.v1-partial-before-gpu.md`, `.v2-before-perturb-control.md`.

## Answer
- **Cause of R130, VERIFIED through the real training code with a before/after.** Same env (`.venv-qwen`), same config,
  same 80 rows, same GPU type; only the Gated DeltaNet implementation changes (`--block fla,causal_conv1d`):
  - Qwen 3.5 9B, torch fallback: **114.1 s/step**. The gen3 run on firo's log gives 114.3 s/step for the same steps 1-10.
  - Qwen 3.5 9B, fla + causal-conv1d: **32.8 s/step**.
  - Granite 4.2 8B, same box, same rows: **34.7 s/step**. Firo's gen3 log gives 34.7 too.
- **Projection, INFERRED** (s/step × steps, plus val evals):
  - Qwen on gen5 (2,183 rows, 273 steps): about 273 × 32.8 s = 2.5 h, plus 5 val evals, so about 3 h.
  - On the fallback it would be 273 × 114.1 s = 8.7 h plus evals. The gen3 fallback evals took 885 s each.
- **Parity.** Loss and total grad norm agree within the 1e-2 criterion. Per-tensor gradients in early layers differ much
  more than run-to-run noise, but an op-level test against float64 shows the kernels are as accurate as the fallback
  (details below).

## Code and commands
Code:
- `code/training/bench_qwen_kernels.py`: `resolve`, `grads`, `compare`, `gdnop`, `sft`, `steptime`.
- `code/training/bench_attn_backends.py`.
- Configs: `code/training/configs/sft_lora.v7b-qwen35-bench10.yaml` and `sft_lora.v5b-granite-bench10.yaml` (10 steps,
  no eval, no checkpoints, cosine). Otherwise these are the gen3 recipes v7 / v5.

Runners:
- `scripts/build_venv_qwen.sh` (the environment).
- `scripts/qwen_kernels_gpubox.sh 172.31.28.232` (rsync, then everything on gpubox-1 GPU 3, `CUDA_VISIBLE_DEVICES=3`). It
  refuses to start a step if GPU 3 holds more than 2 GB.
- `scripts/qwen_kernels_gdnop_gpubox.sh`.

Log: `logs/qwen-kernels-gpubox-20261216.log`. Outputs: `results/bench/qwen-kernels-20261216/` (box only, not in git;
the `.pt` gradient files stay on gpubox-1). Box: gpubox-1, 4× L40S, the same GPU model as firo. GPUs 0-2 were used by
other jobs during the runs.

Timings are the tqdm elapsed time between step 1 and step 10, from `steptime-sft-*.json`. Steps 2-10 avoid the first
step's Triton compile. Parser known-answer test: over steps 0-369 of `logs/run-gen3-qwen35.log` it gives 46,805 s;
`train_runtime` says 46,805.8 s.

## Environment `.venv-qwen` (not in git)
- `uv pip freeze` of `.venv`, then `uv venv` and `uv pip install -r`. That is 255 packages: torch 2.13.0+cu130,
  transformers 5.16.1, peft 0.20.0, trl 1.12.0, accelerate 1.14.0, triton 3.7.1. The freeze was identical to `.venv`'s.
- Then added:
  - `flash-linear-attention==0.6.1` and `fla-core==0.6.1` (pure Triton);
  - `causal-conv1d==1.7.0`;
  - `wheel`.
- Final freeze diff vs `.venv`: exactly those 4 lines. `.venv` itself was unchanged.
- causal-conv1d has no wheel for torch 2.13, so it was compiled. firo has no system CUDA toolkit. Build attempts:
  - `.venv`'s pip nvcc 13.4 with cudart 13.0 headers: CCCL error, headers incompatible.
  - A matched 13.0 toolkit: clashed with glibc 2.43's `rsqrt` declarations.
  - A matched **CUDA 13.2** pip toolkit (the driver's version): built in 17 min.
- The HF `kernels` route was not used. transformers applies hub kernels only with `use_kernels=True`, and `kernels`
  0.19.3 would upgrade huggingface-hub from 1.30.0 to 2.7.0.

## Resolution (VERIFIED: `resolve`, plus the line every bench SFT log prints)
transformers 5.16.1 `modeling_qwen3_5` resolves each decorated function at import time (`use_kernel_func_from_hub_with_fallback`):

| env | `torch_chunk_gated_delta_rule` / `torch_recurrent_gated_delta_rule` | `causal_conv1d_fn` / `_update` |
|---|---|---|
| `.venv` (gen3 Qwen) | transformers' torch fallback | torch fallback |
| `.venv-qwen` | `fla.ops.gated_delta_rule.chunk.chunk_gated_delta_rule` / `...fused_recurrent.fused_recurrent_gated_delta_rule` | `causal_conv1d.causal_conv1d_interface.causal_conv1d_fn` / `..._update` |
| `.venv-qwen --block fla,causal_conv1d` | torch fallback | torch fallback |

## Parity
**Setup.**
- 3 real rows from `results/sft/gen3-qwen35/golden.jsonl`: 6,209, 5,988 and 6,559 tokens.
- The gen3 Qwen adapter is loaded trainable, LoRA dropout 0, gradient checkpointing on, bf16.
- Each arm was run twice: a and b.
- Source files: `compare-*.json`, `gdnop.json`.

**Comparator known-answer tests (VERIFIED, CPU, tiny random Qwen 3.5).**
- Two identical runs give 0.
- Gradients scaled by 1.01 and losses by 1.005 give `grad_norm_rel` 0.0100 and `max_loss_rel` 0.0050.

**Whole model, kernels vs fallback** (run a; run b agrees):

| quantity | kernels vs fallback | fallback vs fallback (noise floor) |
|---|---|---|
| max relative loss diff | 1.4e-3 | 0 |
| total LoRA grad norm, relative diff | 8.4e-5 (b: 4.4e-4) | 8.5e-5 |
| ‖g_k − g_t‖ / ‖g_t‖ | 0.226 | 0.0084 |
| cosine | 0.984 | 1.00 |

- Losses: kernels 0.5041 / 0.4661 / 0.3450; fallback 0.5037 / 0.4655 / 0.3452.
- By layer (ad hoc grouping of the same `.pt` files, not saved): the relative difference grows toward the input.
  - Layer 31 (attention / MLP): 0.03.
  - Layers 15 and 23: 0.03-0.05.
  - Layer 8: 0.23-0.36.
  - Layers 0-4: 0.42-0.82.
  - The noise floor is 0.005-0.015 everywhere.
- Worst tensor: layer 0 `linear_attn.out_proj.lora_A`, relative difference 1.57, cosine −0.41.
- Speed on these rows, after warm-up: fallback 15-17 s per row (forward + backward), kernels 3.8-4.7 s.

**Op level vs a float64 ground truth (`gdnop`).**
- Inputs: captured from the real model on row 0 (6,209 tokens), GDN layers 0, 1, 12 and 23, with the dtypes training
  uses (q/k/v/beta bf16, g float32).
- Reference: transformers' fallback with its float32 upcast replaced by float64. Its known-answer check: it agrees with
  the independent recurrent algorithm to 1.0e-7 (CPU, random inputs).
- Relative errors vs float64 (ranges over the 4 layers):

| path | out | dq | dk | dv | dg | dβ |
|---|---|---|---|---|---|---|
| fallback (model dtypes) | 2.7-2.8e-3 | 4.7-6.0e-3 | 5.4-11.0e-3 | 4.2-4.97e-3 | 2.8-5.2e-3 | 4.3-10.6e-3 |
| fla (model dtypes) | 2.0-2.6e-3 | 3.7-4.9e-3 | 6.1-12.2e-3 | 4.9-8.0e-3 | 2.7-4.1e-3 | 4.5-11.7e-3 |
| fla, float32 inputs | 0.5-1.7e-3 | 0.7-1.0e-3 | 1.4-2.9e-3 | 1.7-2.5e-3 | 0.3-1.2e-3 | 1.5-4.6e-3 |

- Conv1d: torch out 1.7-2.6e-3, dx 2.85-2.96e-3, dw 2.7-2.9e-3; causal-conv1d out 1.6-1.75e-3, dx 2.35e-3, dw 2.3-2.5e-3.
- So per op, fla and causal-conv1d are as accurate as the fallback. Their errors are the bf16 input/output rounding
  both paths share.
- Reading, now **VERIFIED by the perturbation control below**: the early-layer gradient divergence is that rounding
  difference amplified through 32 layers of backward over ~6k tokens. Neither path is closer to the exact gradient.
- 10-step training loss (bench runs): kernels 0.8382, fallback 0.8389.

## Other slowdowns (attention backend probe: `bench_attn_backends`)
**Setup.** 4-layer random-weight models from the real configs, the layer-type pattern kept, seq 8,192, sdpa. Each
distinct SDPA call was re-run forward + backward per backend (ms). Output: `attn-backends.json`.
- The probe's "default" column failed: a bug in my probe's backend list. PyTorch's dispatch order is flash, then
  efficient, then math.
- Gemma 4's full-attention call showed head_dim 256, not the config's `global_head_dim` 512. That may be the probe's
  truncated config; it is unchecked.

**Granite 4.2 8B.** mask None, `is_causal` → flash eligible, 11.2 ms. No slowdown.

**Olmo 3 7B.**
- 24/32 layers use sliding-window attention (window 4096). Their SDPA call gets a materialized bool mask, so flash is
  not eligible and the efficient kernel runs: 69.2 ms vs 11.4 ms for flash-causal (6x per attention call).
- INFERRED whole-model cost: about 1.3-1.6x step time (attention is roughly 10-15% of Granite's step at this length).
  Not measured.

**Gemma 4 12B.**
- 40/48 layers use sliding window 1024, same masked path: 99.7 ms vs 15.9 ms flash.
- INFERRED: probably 1.5x or more. A window-aware kernel (flash-attn with `window_size`, or flex attention) would also
  skip the ~7/8 of keys outside the window. Gemma 4 also has a 262k vocabulary.
- The 2x threshold is not shown for either model.

**Not measured.** Packing (rows are 6k+ tokens at batch 1, so little padding waste) and turning off gradient
checkpointing (~25% at best, if memory allows).

## Perturbation control (VERIFIED; orchestrator job `m74-perturb`, gpubox-2 GPU 1, 8:14-8:18 PM ET, rc 0)
**Runner:** `scripts/orchestrator/perturb_on_box.sh`. On the same 3 rows, in one job on one GPU, it runs `grads` three
ways:
- the torch fallback;
- the fallback with every gated-delta-rule output multiplied by (1 + 2.5e-3·N(0,1)) (`--perturb 2.5e-3`, noise fixed
  per shape). This is the size of the bf16 op error measured above;
- fla + causal-conv1d.

**Comparison.** `compare` and `layers` against the plain fallback. `layers` was checked on known answers: identical
files give 0, and grads ×1.01 give 0.0100 in every group. Outputs:
`results/bench/qwen-kernels-20261216/perturb/{compare,layers}-{pert,kern}-vs-torch.json`.

| vs fallback | layers 0-4 diff_rel | layer 8 gdn / mlp | layer 31 attn / mlp | all gdn / attn / mlp | overall ‖Δg‖/‖g‖ | cos | max loss rel |
|---|---|---|---|---|---|---|---|
| fallback + 2.5e-3 noise | 0.445-0.753 | 0.294 / 0.214 | 0.034 / 0.029 | 0.348 / 0.227 / 0.169 | 0.218 | 0.986 | 2.6e-3 |
| fla + causal-conv1d | 0.422-0.819 | 0.357 / 0.235 | 0.033 / 0.029 | 0.367 / 0.271 / 0.164 | 0.225 | 0.984 | 1.4e-3 |

- **Result:** bf16-sized noise reproduces the kernels' gradient pattern layer by layer. The kernel gap is rounding
  amplified by backprop, not a kernel error.
- The noise was applied: the perturbed losses (0.5050 / 0.4658 / 0.3446) differ from the fallback's.
- The kernel arm reproduced on another box: losses identical to gpubox-1's, overall 0.2253 vs 0.2259.
- Run record: `measurements/runs.yaml` (run `results/bench/qwen-kernels-20261216/perturb`).
