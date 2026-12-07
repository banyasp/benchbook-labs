#!/usr/bin/env bash
# Queue d (2026-12-07 ~14:00Z, Claude). Peter: the distinguished partition is today's top priority. Puts the M33 panel
# pilot (local solvers on 600 known-gold items) right after the running CaseHOLD eval, then the rest of queue c.
#   1. wait for the CaseHOLD eval (pid arg); stop the multi-LoRA server
#   2. M33 local solvers, one model at a time on :8000: qwen35, gemma4, ministral3, olmo3, then base Granite
#   3. multi-LoRA server again: QuALITY (M32), MMLU-Pro + GPQA at 12k tokens (M29)
#   4. resume M31 full-val
cd /home/ubuntu/benchbook-labs
export PYTHONPATH=code
say() { echo "$(date -u +%FT%TZ) $*"; }
up() { for i in $(seq 1 120); do curl -sf -o /dev/null http://localhost:8000/v1/models && return 0; sleep 10; done; return 1; }
if [ -n "$1" ]; then say "waiting for CaseHOLD pid $1"; while kill -0 "$1" 2>/dev/null; do sleep 30; done; fi
say "CaseHOLD finished"
bash code/inference/serve.sh --stop >/dev/null 2>&1; sleep 15
for key in qwen35:qwen3.5-9b gemma4:gemma-4-12b-it ministral3:ministral-3-14b-reasoning olmo3:olmo-3-7b-think; do
  k=${key%%:*}; name=${key#*:}
  bash code/inference/serve_compare.sh $k && up && say "server up: $name" || { say "!! $name server failed"; bash code/inference/serve_compare.sh --stop; sleep 15; continue; }
  .venv/bin/python -m pipeline.ops.panel_pilot run --solver $name --base-url http://localhost:8000/v1 --workers 32 >> logs/m33-$name.log 2>&1 && say "done M33 $name" || say "!! M33 $name failed"
  bash code/inference/serve_compare.sh --stop >/dev/null 2>&1; sleep 15
done
bash code/inference/serve.sh && up && say "server up: granite base" && \
  .venv/bin/python -m pipeline.ops.panel_pilot run --solver granite-4.2-8b --base-url http://localhost:8000/v1 --workers 32 >> logs/m33-granite.log 2>&1 && say "done M33 granite"
bash code/inference/serve.sh --stop >/dev/null 2>&1; sleep 15
R=$PWD/results
MAX_LEN=16384 EXTRA="--enable-lora --max-lora-rank 16 --max-loras 6 --lora-modules sft=$R/sft/run-gen1/adapter ck100=$R/sft/run-gen1/checkpoint-100 ck300=$R/sft/run-gen1/checkpoint-300 ck100rl=$R/grpo/ck100rl1-20261204/adapter sftrl=$R/grpo/pilot1-20261203/adapter rlzero=$R/grpo/rlzero1-20261203/adapter" bash code/inference/serve.sh
up && say "multi-LoRA server up"
export HF_HOME=/data/hf LOCAL_BASE_URL=http://localhost:8000/v1 LOCAL_API_KEY=x INSPECT_LOG_LEVEL=warning
ims() { echo $1 | sed 's#\([^,]*\)#openai-api/local/\1#g'; }
OFF='{"chat_template_kwargs":{"enable_thinking":false}}'
run() { local out=$1 name=$2 models=$3 maxt=$4 task=$5; shift 5; say "start $name"
  .venv-evals/bin/inspect eval $task --model $(ims $models) --log-dir $out/$name --max-connections 32 --max-tokens $maxt \
    --no-log-images --display none --extra-body "$OFF" "$@" >> $out/$name.stdout 2>&1 && say "done $name" || say "!! $name failed"; }
run results/capability/m32-20261207 quality granite-4.2-8b,sft,ck100,ck100rl,sftrl 4096 code/eval/capability/analogy_tasks.py@quality -T n=500
FOUR=granite-4.2-8b,sft,ck100,sftrl
run results/capability/m29-20261206 mmlu_pro_12k $FOUR 12000 inspect_evals/mmlu_pro -T shuffle=false --sample-shuffle 7 --limit 300
run results/capability/m29-20261206 gpqa_diamond_12k $FOUR 12000 inspect_evals/gpqa_diamond --epochs 1
bash code/inference/serve.sh --stop >/dev/null 2>&1
say "resume M31 full-val"
CONC=32 bash scripts/rl_fullval_chain.sh >> logs/rl-fullval-chain.3.log 2>&1
say "queue d done"
