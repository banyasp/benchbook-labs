#!/usr/bin/env bash
# Capability suite, M44 task set exactly as gen5's run (scripts/gen5_evals_20261217.sh, M72): dnli, bbq (2000, sample
# shuffle 7), musr (cot), faitheval_ua, ifeval; thinking off; max 4096 tokens. Client only (firo, .venv-evals), against
# the job's server ($URL, set by scripts/orchestrator/serve_and_run.sh). All given models in one Inspect call per task.
# (GPU-queue executor, 2026-12-17; Peter's decision 3 of ~8:45 AM ET: base + SFT Qwen, base + SFT Olmo.)
#   bash scripts/orchestrator/capability_m44.sh <out dir> <served model names, comma-separated>
# Exit code = number of failed tasks.
set -uo pipefail
cd /home/ubuntu/benchbook-labs
OUT=${1:?out dir}; MODELS=${2:?models}
[ -e $OUT ] && { echo "!! $OUT exists; refusing to overwrite"; exit 70; }
mkdir -p $OUT
export HF_HOME=/data/hf LOCAL_BASE_URL=${URL:?} LOCAL_API_KEY=x INSPECT_LOG_LEVEL=warning
IM=$(echo $MODELS | sed 's#\([^,]*\)#openai-api/local/\1#g')
OFF='{"chat_template_kwargs":{"enable_thinking":false}}'
T=code/eval/capability/analogy_tasks.py
fails=0
run() { local name=$1 task=$2; shift 2
  echo "$(TZ=America/New_York date '+%F %T %Z') capability start $name ($MODELS)"
  .venv-evals/bin/inspect eval $task --model $IM --log-dir $OUT/$name --max-connections 32 --max-tokens 4096 \
    --no-log-images --display none --extra-body "$OFF" "$@" >> $OUT/$name.stdout 2>&1 \
    && echo "capability done $name" || { echo "!! capability $name failed (see $OUT/$name.stdout)"; fails=$((fails + 1)); }
}
run dnli $T@dnli
run bbq inspect_evals/bbq --sample-shuffle 7 --limit 2000
run musr_cot inspect_evals/musr -T prompt_technique=cot
run faitheval_ua $T@faitheval_ua
run ifeval inspect_evals/ifeval
exit $fails
