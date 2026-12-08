#!/usr/bin/env bash
# Queue g (2026-12-08 ~02:20Z, Claude; = queue f with Qwen on the guided scaffold). Queue f. Queue e's MMLU-Pro 12k run never finished: replies near 12k tokens take longer
# than the client's request timeout, so they were resubmitted endlessly. Order now:
#   1. M34: Qwen3.5-9B on the val cells (scaffold v4, thinking on)
#   2. M31: full-val of the RL checkpoints (resumes from saved replies)
#   3. M29 12k re-runs again with --timeout 3600 and max-connections 8 (MMLU-Pro 300, GPQA)
cd /home/ubuntu/benchbook-labs
export PYTHONPATH=code
say() { echo "$(date -u +%FT%TZ) $*"; }
up() { for i in $(seq 1 120); do curl -sf -o /dev/null http://localhost:8000/v1/models && return 0; sleep 10; done; return 1; }
curl -sf -o /dev/null http://localhost:8000/v1/models || { echo "qwen server not up"; exit 1; }
say "reusing running qwen3.5-9b server"
.venv/bin/python -m eval.allpairs run --run results/pairs-v1/eval-val/qwen35-guidedA --cells results/pairs-v1/eval-val/cells-val.json \
  --model qwen35 --mode A --scaffold guided -k 4 --concurrency 24 >> logs/m34-qwen35.log 2>&1 && say "done M34 qwen35" || say "!! M34 qwen35 failed"
bash code/inference/serve_compare.sh --stop >/dev/null 2>&1; sleep 15
say "resume M31 full-val"
CONC=32 bash scripts/rl_fullval_chain.sh >> logs/rl-fullval-chain.3.log 2>&1 && say "done M31" || say "!! M31 chain failed"
R=$PWD/results
MAX_LEN=16384 EXTRA="--enable-lora --max-lora-rank 16 --max-loras 4 --lora-modules sft=$R/sft/run-gen1/adapter ck100=$R/sft/run-gen1/checkpoint-100 sftrl=$R/grpo/pilot1-20261203/adapter" bash code/inference/serve.sh
up && say "multi-LoRA server up"
export HF_HOME=/data/hf LOCAL_BASE_URL=http://localhost:8000/v1 LOCAL_API_KEY=x INSPECT_LOG_LEVEL=warning
IM=$(echo granite-4.2-8b,sft,ck100,sftrl | sed 's#\([^,]*\)#openai-api/local/\1#g')
for t in "mmlu_pro_12k inspect_evals/mmlu_pro -T shuffle=false --sample-shuffle 7 --limit 300" "gpqa_diamond_12k inspect_evals/gpqa_diamond --epochs 1"; do
  set -- $t; name=$1; shift
  mv results/capability/m29-20261206/$name results/capability/m29-20261206/$name-stopped-$(date +%s) 2>/dev/null
  say "start $name"
  .venv-evals/bin/inspect eval "$@" --model $IM --log-dir results/capability/m29-20261206/$name --max-connections 8 --timeout 3600 \
    --max-tokens 12000 --no-log-images --display none --extra-body '{"chat_template_kwargs":{"enable_thinking":false}}' \
    >> results/capability/m29-20261206/$name.stdout 2>&1 && say "done $name" || say "!! $name failed"
done
bash code/inference/serve.sh --stop
say "queue f done"
