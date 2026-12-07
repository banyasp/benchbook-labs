#!/usr/bin/env bash
# Overnight queue, part c (2026-12-07 10:00Z, Claude). ARN ran ~3.5 h for 7 models (long CoT), so the rest of the M32
# suite would not finish before Peter is back. This replaces the tails of analogy_suite_chain.sh and
# overnight_20261207b.sh (both parents stopped; the running ARN eval continues):
#   1. wait for the ARN eval to finish
#   2. remaining M32 benchmarks on 5 models (base, sft, ck100, ck100rl, sftrl; ck300 and rlzero dropped), smaller N for
#      the heavy ones (QuALITY, CaseHOLD, FaithEval-CF 500 each)
#   3. M29 fair re-run: MMLU-Pro 300 + GPQA-diamond at max_tokens 12000 (base, sft, ck100, sftrl)
#   4. resume M31 full-val
#   nohup bash scripts/overnight_20261207c.sh <arn_pid> > logs/overnight-20261207c.log 2>&1 &
cd /home/ubuntu/benchbook-labs
say() { echo "$(date -u +%FT%TZ) $*"; }
if [ -n "$1" ]; then say "waiting for ARN eval pid $1"; while kill -0 "$1" 2>/dev/null; do sleep 30; done; fi
say "ARN finished"
export HF_HOME=/data/hf LOCAL_BASE_URL=http://localhost:8000/v1 LOCAL_API_KEY=x INSPECT_LOG_LEVEL=warning
ims() { echo $1 | sed 's#\([^,]*\)#openai-api/local/\1#g'; }
OFF='{"chat_template_kwargs":{"enable_thinking":false}}'
run() { local out=$1 name=$2 models=$3 maxt=$4 task=$5; shift 5; say "start $name"
  .venv-evals/bin/inspect eval $task --model $(ims $models) --log-dir $out/$name --max-connections 32 --max-tokens $maxt \
    --no-log-images --display none --extra-body "$OFF" "$@" >> $out/$name.stdout 2>&1 && say "done $name" || say "!! $name failed"; }
M32=results/capability/m32-20261207; T=code/eval/capability/analogy_tasks.py
FIVE=granite-4.2-8b,sft,ck100,ck100rl,sftrl
run $M32 legalbench $FIVE 4096 $T@legalbench
run $M32 faitheval_ua $FIVE 4096 $T@faitheval_ua
run $M32 bbq $FIVE 4096 inspect_evals/bbq --sample-shuffle 7 --limit 2000
run $M32 faitheval_cf $FIVE 4096 $T@faitheval_cf --limit 500 --sample-shuffle 7
run $M32 casehold $FIVE 4096 $T@casehold -T n=500
run $M32 quality $FIVE 4096 $T@quality -T n=500
M29=results/capability/m29-20261206; FOUR=granite-4.2-8b,sft,ck100,sftrl
run $M29 mmlu_pro_12k $FOUR 12000 inspect_evals/mmlu_pro -T shuffle=false --sample-shuffle 7 --limit 300
run $M29 gpqa_diamond_12k $FOUR 12000 inspect_evals/gpqa_diamond --epochs 1
bash code/inference/serve.sh --stop >/dev/null 2>&1
say "resume M31 full-val"
CONC=32 bash scripts/rl_fullval_chain.sh >> logs/rl-fullval-chain.3.log 2>&1
say "queue c done"
