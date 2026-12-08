#!/usr/bin/env bash
# Queue h (2026-12-08 ~04:40Z, Claude). Replaces the tail of queue g (its bash parent was stopped; its Qwen eval child
# keeps running). Order (paper priority):
#   1. wait for the M34 Qwen guided eval (pid $1) to finish, stop the Qwen server
#   2. faithfulness_v4 on base-v4B and sft-final-v4B (paper item; ~30 samples per arm, 5 interventions)
#   3. M31 full-val of the RL checkpoints (rl_fullval_chain.sh, resumes from saved replies)
#   4. faithfulness_v4 on sft-ckpt100-v4B and ck100rl1-v4B (each with its adapter served as `sft`)
#   5. M29 12k re-runs (MMLU-Pro 300, GPQA), --timeout 3600, 8 connections
cd /home/ubuntu/benchbook-labs
export PYTHONPATH=code
say() { echo "$(date -u +%FT%TZ) $*"; }
up() { for i in $(seq 1 120); do curl -sf -o /dev/null http://localhost:8000/v1/models && return 0; sleep 10; done; return 1; }
D=results/pairs-v1/eval-val
R=$PWD/results
if [ -n "$1" ]; then say "waiting for pid $1 (M34 qwen guided)"; while kill -0 "$1" 2>/dev/null; do sleep 60; done; say "done M34 qwen35 guided: $(wc -l < $D/qwen35-guidedA/samples.jsonl) replies"; fi
bash code/inference/serve_compare.sh --stop >/dev/null 2>&1; bash code/inference/serve.sh --stop >/dev/null 2>&1; sleep 15
faith() {  # $1 run name, $2 adapter served as sft (or "-" for any)
  local name=$1 ad=$2
  bash code/inference/serve.sh --stop >/dev/null 2>&1; sleep 15
  if [ "$ad" = "-" ]; then bash code/inference/serve.sh; else LORA=$ad bash code/inference/serve.sh; fi
  up || { say "!! server for $name did not come up"; return 1; }
  say "faith_v4 start $name"
  .venv/bin/python -m eval.faithfulness_v4 run --run $D/$name --per-arm 30 --concurrency 32 >> logs/faith-v4-$name.log 2>&1 \
    && say "faith_v4 done $name: $(wc -l < $D/$name/faithfulness_v4.jsonl) rows" || say "!! faith_v4 $name failed"
}
faith sft-final-v4B $R/sft/run-gen1/adapter
faith base-v4B $R/sft/run-gen1/adapter
.venv/bin/python -m eval.faithfulness_v4 report --runs $D/base-v4B $D/sft-final-v4B --out $D/faith-v4-report.md > /dev/null 2>&1
bash code/inference/serve.sh --stop >/dev/null 2>&1; sleep 15
say "start M31 full-val"
CONC=32 bash scripts/rl_fullval_chain.sh >> logs/rl-fullval-chain.4.log 2>&1 && say "done M31" || say "!! M31 chain failed"
faith sft-ckpt100-v4B $R/sft/run-gen1/checkpoint-100
faith ck100rl1-v4B $R/grpo/ck100rl1-20261204/adapter
.venv/bin/python -m eval.faithfulness_v4 report --runs $D/base-v4B $D/sft-ckpt100-v4B $D/ck100rl1-v4B $D/sft-final-v4B --out $D/faith-v4-report.md > /dev/null 2>&1
bash code/inference/serve.sh --stop >/dev/null 2>&1; sleep 15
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
say "queue h done"
