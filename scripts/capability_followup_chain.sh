#!/usr/bin/env bash
# M29 follow-up (2026-12-07, Claude): after the M31 full-val chain, re-serve base + the 5 LoRAs and run what the first
# suite pass did not finish: GPQA-diamond at 1 epoch (Inspect's default 4 was stopped) and MuSR's other two domains
# (object_placements, team_allocation), because murder_mysteries showed SFT final -6.8 vs base (z -2.14, M29).
#   nohup bash scripts/capability_followup_chain.sh <wait_pid> > logs/capability-m29-followup.log 2>&1 &
cd /home/ubuntu/benchbook-labs
say() { echo "$(date -u +%FT%TZ) $*"; }
if [ -n "$1" ]; then say "waiting for pid $1"; while kill -0 "$1" 2>/dev/null; do sleep 30; done; fi
R=$PWD/results
bash code/inference/serve.sh --stop >/dev/null 2>&1; sleep 15
MAX_LEN=16384 EXTRA="--enable-lora --max-lora-rank 16 --max-loras 5 --lora-modules sft=$R/sft/run-gen1/adapter ck100=$R/sft/run-gen1/checkpoint-100 ck100rl=$R/grpo/ck100rl1-20261204/adapter sftrl=$R/grpo/pilot1-20261203/adapter rlzero=$R/grpo/rlzero1-20261203/adapter" bash code/inference/serve.sh
for i in $(seq 1 120); do curl -sf -o /dev/null http://localhost:8000/v1/models && break; sleep 10; done
say "server up"
export HF_HOME=/data/hf LOCAL_BASE_URL=http://localhost:8000/v1 LOCAL_API_KEY=x INSPECT_LOG_LEVEL=warning
OUT=results/capability/m29-20261206
IM=$(echo granite-4.2-8b,sft,ck100,ck100rl,sftrl,rlzero | sed 's#\([^,]*\)#openai-api/local/\1#g')
run() { local name=$1 task=$2; shift 2; say "start $name"
  .venv-evals/bin/inspect eval $task --model $IM --log-dir $OUT/$name --max-connections 24 --max-tokens 4096 \
    --no-log-images --display none --extra-body '{"chat_template_kwargs":{"enable_thinking":false}}' "$@" >> $OUT/$name.stdout 2>&1 \
    && say "done $name" || say "!! $name failed"; }
mv $OUT/gpqa_diamond $OUT/gpqa_diamond-4epoch-stopped 2>/dev/null; mv $OUT/gpqa_diamond.stdout $OUT/gpqa_diamond-4epoch-stopped.stdout 2>/dev/null   # keep the stopped run (not summarized)
run musr_op inspect_evals/musr -T domain=object_placements
run musr_ta inspect_evals/musr -T domain=team_allocation
run gpqa_diamond inspect_evals/gpqa_diamond --epochs 1
bash code/inference/serve.sh --stop
say "chain done"
