#!/usr/bin/env bash
# Build .venv-qwen: .venv's exact packages + the Gated DeltaNet kernels Qwen 3.5 is meant to use (R130, M74).
# Claude subagent, 2026-12-16. Never touches .venv (gen5 trains from it).
#
#   bash scripts/build_venv_qwen.sh          # from the repo root; ~20 min (causal-conv1d compiles)
#
# Why: transformers 5.16's modeling_qwen3_5 resolves chunk_gated_delta_rule / fused_recurrent_gated_delta_rule from
# `fla` and causal_conv1d_fn / causal_conv1d_update from `causal_conv1d` at import time, else a pure-torch fallback.
# .venv has neither, so Qwen SFT ran the fallback. Check: python -m training.bench_qwen_kernels resolve.
#
# causal-conv1d 1.7.0 has no prebuilt wheel for torch 2.13 (GitHub release: cu13 wheels for torch 2.9/2.10 only), so
# it is compiled. The box has no system CUDA toolkit; nvcc comes from pip (nvidia-cuda-nvcc) in a scratch venv:
#   - .venv's own nvidia/cu13 mixes nvcc 13.4 with cudart 13.0 headers -> CCCL "compiler and toolkit headers are
#     incompatible" error;
#   - a matched 13.0 toolkit fails on glibc 2.43's rsqrt/rsqrtf declarations (fixed in CUDA 13.2's crt headers);
#   - a matched 13.2 toolkit (= the driver's CUDA 13.2) builds. Torch's runtime is cu130 (minor-version compatible).
# causal-conv1d's setup.py ignores TORCH_CUDA_ARCH_LIST and builds its own list (sm_75 80 87 90 100 103 110 120 121);
# sm_80 code runs on the L40S (sm_89: firo, g6e gpubox), sm_120 on the RTX PRO 6000 (g7e). Build took ~17 min on firo
# (5:36-5:53 PM ET 2026-12-16, MAX_JOBS=6, while gen5 trained).
set -euo pipefail
ROOT=$(cd "$(dirname "$0")/.." && pwd)
cd "$ROOT"
[ -e .venv-qwen ] && { echo ".venv-qwen exists; move it aside first"; exit 1; }
BUILD=${BUILD:-$(mktemp -d)}
uv pip freeze --python .venv/bin/python > "$BUILD/venv-freeze.txt"
uv venv --python .venv/bin/python .venv-qwen
uv pip install --python .venv-qwen/bin/python -r "$BUILD/venv-freeze.txt"
uv pip install --python .venv-qwen/bin/python flash-linear-attention==0.6.1 fla-core==0.6.1 ninja setuptools wheel

# scratch CUDA 13.2 toolkit (build only; nothing from it is installed into .venv-qwen)
uv venv -q --python 3.12 "$BUILD/cudatk132"
UV_LINK_MODE=copy uv pip install -q --python "$BUILD/cudatk132/bin/python" "nvidia-cuda-crt==13.2.*" \
  "nvidia-cuda-nvcc==13.2.*" "nvidia-cuda-runtime==13.2.*" "nvidia-cuda-cccl==13.2.*" "nvidia-nvvm==13.2.*"
NV="$BUILD/cudatk132/lib/python3.12/site-packages/nvidia/cu13"
CH="$BUILD/cuda132"; mkdir -p "$CH/lib64"
ln -sfn "$NV/bin" "$CH/bin"; ln -sfn "$NV/include" "$CH/include"; ln -sfn "$NV/nvvm" "$CH/nvvm"
for f in "$NV"/lib/*; do ln -sfn "$f" "$CH/lib64/"; done
ln -sfn "$NV/lib/libcudart.so.13" "$CH/lib64/libcudart.so"
CUDA_HOME="$CH" PATH="$CH/bin:$ROOT/.venv-qwen/bin:$PATH" TORCH_CUDA_ARCH_LIST="8.9;12.0" MAX_JOBS=6 \
  CAUSAL_CONV1D_FORCE_BUILD=TRUE uv pip install --python .venv-qwen/bin/python --no-build-isolation --no-cache \
  causal-conv1d==1.7.0
PYTHONPATH=code CUDA_VISIBLE_DEVICES= .venv-qwen/bin/python -m training.bench_qwen_kernels resolve
