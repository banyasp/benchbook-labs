# M74 · 2026-12-16 · Qwen 3.5 SFT ran the pure-torch Gated DeltaNet fallback: kernels installed in .venv-qwen (R130)

**Status: PARTIAL** (2026-12-16, by a Claude subagent, started 5:31 PM ET). Done: `.venv-qwen` built, which
implementation transformers resolves checked on CPU. Pending: GPU parity and the 10-step SFT timings (no free GPU:
firo's L40S trains gen5, the 4-GPU gpubox is not up; its AMI snapshot was at 9% at 6:01 PM ET). No LLM in the loop.

## Symptom and suspected cause
- RECORD: Qwen 3.5 9B gen3 SFT took 46,806 s (13.0 h) for 369 steps, Granite 4.2 8B's 15,423 s (4.3 h), same 2,946
  rows in the same order (`results/sft/run-gen3{,-qwen35}/log_history.json` `train_runtime`; R130). Steps 1-10 only
  (no eval inside): Qwen 114.3 s/step, Granite 34.7 s/step (`training.bench_qwen_kernels steptime logs/run-gen3{,-qwen35}.log --from 1 --to 10`;
  the parser was checked on the known answer: steps 0-369 of the Qwen log give 46,805 s vs `train_runtime` 46,805.8 s).
- Cause (INFERRED until the GPU timing below): transformers 5.16.1 `models/qwen3_5/modeling_qwen3_5.py` decorates
  `torch_chunk_gated_delta_rule`, `torch_recurrent_gated_delta_rule` (package `fla`) and `causal_conv1d_fn`,
  `causal_conv1d_update` (package `causal_conv1d`) with `use_kernel_func_from_hub_with_fallback`
  (`integrations/hub_kernels.py`): at import of the module it tries `importlib.import_module(package)` and otherwise
  keeps the pure-torch body. 24 of Qwen 3.5's 32 layers are Gated DeltaNet (linear attention).

## What resolves where (VERIFIED, CPU: `python -m training.bench_qwen_kernels resolve`)
| env | chunk / recurrent gated delta rule | causal_conv1d_fn / _update |
|---|---|---|
| `.venv` (gen3 Qwen ran here) | transformers' torch fallback | torch fallback (F.conv1d) |
| `.venv-qwen` | `fla.ops.gated_delta_rule.chunk.chunk_gated_delta_rule` / `...fused_recurrent.fused_recurrent_gated_delta_rule` | `causal_conv1d.causal_conv1d_interface.causal_conv1d_fn` / `..._update` |
| `.venv-qwen --block fla,causal_conv1d` | torch fallback | torch fallback |

`--block` sets `sys.modules[pkg] = None` before transformers is imported, so the "without kernels" arm runs in the same
environment with every other package fixed. The HF `kernels` route was not used: transformers applies hub kernels only
on `use_kernels=True`, and `kernels` 0.19.3 would upgrade huggingface-hub 1.30.0 -> 2.7.0 (`uv pip install --dry-run`).

## Environment `.venv-qwen` (box: /home/ubuntu/benchbook-labs/.venv-qwen, not in git)
Recipe: `scripts/build_venv_qwen.sh`.
- `uv pip freeze` of `.venv` (255 packages: torch 2.13.0+cu130, transformers 5.16.1, peft 0.20.0, trl 1.12.0,
  accelerate 1.14.0, triton 3.7.1) -> `uv venv` + `uv pip install -r`; the freezes were identical before the additions.
- Added: `flash-linear-attention==0.6.1` + `fla-core==0.6.1` (pure Triton; requires torch>=2.7, triton>=3.3,
  transformers>=5.6.2,<6), `causal-conv1d==1.7.0` (compiled), `wheel` 0.48.0. Final freeze diff vs `.venv`: exactly those 4
  lines. `.venv`'s freeze unchanged after the build.
- causal-conv1d build: no wheel for torch 2.13 on the v1.7.0 GitHub release (cu13 wheels for torch 2.9/2.10 only).
  No system CUDA toolkit on firo; nvcc from pip in a scratch venv. Two failed attempts: `.venv`'s own `nvidia/cu13`
  (nvcc 13.4 with cudart 13.0 headers: CCCL "compiler and toolkit headers are incompatible"); a matched 13.0 toolkit
  (glibc 2.43 `rsqrt`/`rsqrtf` exception-spec conflict). A matched CUDA 13.2 toolkit (nvidia-cuda-nvcc/runtime/cccl/crt/nvvm
  13.2.86; driver is CUDA 13.2) built it: 5:36-5:53 PM ET, MAX_JOBS=6. Archs from causal-conv1d's own list (sm_75 ... 121;
  sm_80 code runs on the L40S's sm_89).

## Pending (GPU)
- Parity: `training.bench_qwen_kernels grads` on 3 real rows (gen3-qwen35, first rows), the gen3 Qwen adapter loaded
  trainable, eval mode (no dropout), with and without kernels; loss per row, total LoRA grad norm, per-tensor diffs; a
  torch-vs-torch repeat as the noise floor.
- Speed: `training.sft_lora` for 10 steps through `training.bench_qwen_kernels sft [--block ...]`, configs
  `code/training/configs/sft_lora.v7b-qwen35-bench10.yaml` (Qwen) and `sft_lora.v5b-granite-bench10.yaml` (Granite),
  data `results/sft/gen3{-qwen35,}/golden.jsonl`, out under a scratch dir, `--no-wandb`; s/step from steps 1-10.
