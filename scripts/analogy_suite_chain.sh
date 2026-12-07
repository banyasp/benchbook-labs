#!/usr/bin/env bash
# M32 (2026-12-07, Claude; Peter: understand the shape of side effects with benchmarks close to our regimen).
# Run by scripts/overnight_20261207.sh step 3, against its server (base + sft, ck100, ck300, ck100rl, sftrl, rlzero).
# Part 1: MuSR with the chain-of-thought prompt (prompt_technique=cot: "Explain your reasoning step by step") on all
#   three domains. The M29 audit found SFT gives a bare answer far more often under MuSR's default prompt (which never
#   asks for reasoning): does the gap close when reasoning is asked for?
# Part 2: analogy-adjacent benchmarks from research note 25: delta-NLI, ARN, LegalBench rules, CaseHOLD, FaithEval
#   (counterfactual, unanswerable), BBQ, QuALITY (longest last).
cd /home/ubuntu/benchbook-labs
say() { echo "$(date -u +%FT%TZ) $*"; }
export HF_HOME=/data/hf LOCAL_BASE_URL=http://localhost:8000/v1 LOCAL_API_KEY=x INSPECT_LOG_LEVEL=warning
OUT=results/capability/m32-20261207
mkdir -p $OUT
ims() { echo $1 | sed 's#\([^,]*\)#openai-api/local/\1#g'; }
ALL=granite-4.2-8b,sft,ck100,ck300,ck100rl,sftrl,rlzero
OFF='{"chat_template_kwargs":{"enable_thinking":false}}'
run() { local name=$1 models=$2 maxt=$3 task=$4; shift 4; say "start $name"
  .venv-evals/bin/inspect eval $task --model $(ims $models) --log-dir $OUT/$name --max-connections 24 --max-tokens $maxt \
    --no-log-images --display none --extra-body "$OFF" "$@" >> $OUT/$name.stdout 2>&1 && say "done $name" || say "!! $name failed"; }
run musr_cot $ALL 4096 inspect_evals/musr -T prompt_technique=cot
run musr_op_cot $ALL 4096 inspect_evals/musr -T domain=object_placements -T prompt_technique=cot
run musr_ta_cot $ALL 4096 inspect_evals/musr -T domain=team_allocation -T prompt_technique=cot
# Part 2 (research note 25 shortlist; tasks in code/eval/capability/analogy_tasks.py; BBQ from inspect_evals)
T=code/eval/capability/analogy_tasks.py
run dnli $ALL 4096 $T@dnli
run arn $ALL 4096 $T@arn
run legalbench $ALL 4096 $T@legalbench
run casehold $ALL 4096 $T@casehold
run faitheval_cf $ALL 4096 $T@faitheval_cf
run faitheval_ua $ALL 4096 $T@faitheval_ua
run bbq $ALL 4096 inspect_evals/bbq --sample-shuffle 7 --limit 2000
run quality $ALL 4096 $T@quality
say "analogy suite done"
