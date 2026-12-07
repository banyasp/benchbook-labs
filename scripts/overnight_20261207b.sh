#!/usr/bin/env bash
# Overnight queue, part b (2026-12-07 07:35Z, Claude). Replaces the tail of overnight_20261207.sh (its parent was
# stopped; the analogy suite it launched keeps running). Adds, before resuming M31:
#   M29 fair re-run: MMLU-Pro (300 items, seeded) and GPQA-diamond (1 epoch) with max_tokens 12000 for base, sft, ck100,
#   sftrl. At 4,096, 24-30% of MMLU-Pro and ~50-70% of GPQA replies were truncated, so those scores measured finishing.
#   nohup bash scripts/overnight_20261207b.sh <analogy_suite_pid> > logs/overnight-20261207b.log 2>&1 &
cd /home/ubuntu/benchbook-labs
say() { echo "$(date -u +%FT%TZ) $*"; }
if [ -n "$1" ]; then say "waiting for analogy suite pid $1"; while kill -0 "$1" 2>/dev/null; do sleep 30; done; fi
say "analogy suite finished"
export HF_HOME=/data/hf LOCAL_BASE_URL=http://localhost:8000/v1 LOCAL_API_KEY=x INSPECT_LOG_LEVEL=warning
OUT=results/capability/m29-20261206
IM=$(echo granite-4.2-8b,sft,ck100,sftrl | sed 's#\([^,]*\)#openai-api/local/\1#g')
OFF='{"chat_template_kwargs":{"enable_thinking":false}}'
run() { local name=$1 task=$2; shift 2; say "start $name"
  .venv-evals/bin/inspect eval $task --model $IM --log-dir $OUT/$name --max-connections 24 --max-tokens 12000 \
    --no-log-images --display none --extra-body "$OFF" "$@" >> $OUT/$name.stdout 2>&1 && say "done $name" || say "!! $name failed"; }
run mmlu_pro_12k inspect_evals/mmlu_pro -T shuffle=false --sample-shuffle 7 --limit 300
run gpqa_diamond_12k inspect_evals/gpqa_diamond --epochs 1
bash code/inference/serve.sh --stop >/dev/null 2>&1
say "resume M31 full-val"
CONC=32 bash scripts/rl_fullval_chain.sh >> logs/rl-fullval-chain.3.log 2>&1
say "queue b done"
