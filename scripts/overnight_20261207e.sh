#!/usr/bin/env bash
# Queue e (2026-12-07 ~21:15Z, Claude; Peter approved the paper experiments). Replaces the tail of queue d:
#   1. wait for the running MMLU-Pro 12k eval; then GPQA-diamond 12k (base, sft, ck100, sftrl) on the multi-LoRA server
#   2. M34: Qwen3.5-9B on the val cells (scaffold v4, thinking on), served by serve_compare.sh qwen35
#   3. resume M31 full-val of the RL checkpoints
cd /home/ubuntu/benchbook-labs
export PYTHONPATH=code
say() { echo "$(date -u +%FT%TZ) $*"; }
up() { for i in $(seq 1 120); do curl -sf -o /dev/null http://localhost:8000/v1/models && return 0; sleep 10; done; return 1; }
if [ -n "$1" ]; then say "waiting for MMLU-Pro 12k pid $1"; while kill -0 "$1" 2>/dev/null; do sleep 30; done; fi
say "MMLU-Pro 12k finished"
export HF_HOME=/data/hf LOCAL_BASE_URL=http://localhost:8000/v1 LOCAL_API_KEY=x INSPECT_LOG_LEVEL=warning
IM=$(echo granite-4.2-8b,sft,ck100,sftrl | sed 's#\([^,]*\)#openai-api/local/\1#g')
say "start gpqa_diamond_12k"
.venv-evals/bin/inspect eval inspect_evals/gpqa_diamond --model $IM --log-dir results/capability/m29-20261206/gpqa_diamond_12k \
  --max-connections 32 --max-tokens 12000 --no-log-images --display none --epochs 1 \
  --extra-body '{"chat_template_kwargs":{"enable_thinking":false}}' >> results/capability/m29-20261206/gpqa_diamond_12k.stdout 2>&1 \
  && say "done gpqa_diamond_12k" || say "!! gpqa_diamond_12k failed"
bash code/inference/serve.sh --stop >/dev/null 2>&1; sleep 15
bash code/inference/serve_compare.sh qwen35 && up && say "server up: qwen3.5-9b"
.venv/bin/python -m eval.allpairs run --run results/pairs-v1/eval-val/qwen35-v4A --cells results/pairs-v1/eval-val/cells-val.json \
  --model qwen35 --mode A --scaffold v4 -k 4 --concurrency 24 >> logs/m34-qwen35.log 2>&1 && say "done M34 qwen35" || say "!! M34 qwen35 failed"
bash code/inference/serve_compare.sh --stop >/dev/null 2>&1; sleep 15
say "resume M31 full-val"
CONC=32 bash scripts/rl_fullval_chain.sh >> logs/rl-fullval-chain.3.log 2>&1
say "queue e done"
