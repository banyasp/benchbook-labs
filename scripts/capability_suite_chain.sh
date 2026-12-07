#!/usr/bin/env bash
# M29 (2026-12-06, Claude; Peter: "how do those models do on a suite of other benchmarks ... whether general reasoning
# degrades, whether tool use degrades"). General-capability regression suite over every checkpoint, against ONE vLLM
# server that holds base Granite + 5 LoRAs (start it first, see measurements/M29-*.md for the exact command):
#   granite-4.2-8b (base) | sft (gen1 final) | ck100 (gen1 checkpoint-100) | ck100rl (M28) | sftrl (M24: SFT + 14 steps)
#   | rlzero (M27)
# All models of a benchmark run in one Inspect call (in parallel, same samples). Thinking OFF (enable_thinking=false,
# as in training, mode B; the server's default template turns it on). XSTest's grader (base Granite) keeps the default;
# max 4096 new tokens. Uses .venv-evals (inspect-ai + inspect-evals); never the main .venv.
#
#   nohup bash scripts/capability_suite_chain.sh > logs/capability-m29.log 2>&1 &
cd /home/ubuntu/benchbook-labs
export HF_HOME=/data/hf LOCAL_BASE_URL=http://localhost:8000/v1 LOCAL_API_KEY=x INSPECT_LOG_LEVEL=warning
OUT=${OUT:-results/capability/m29-20261206}
MODELS=${MODELS:-granite-4.2-8b,sft,ck100,ck100rl,sftrl,rlzero}
IM=$(echo $MODELS | sed 's#\([^,]*\)#openai-api/local/\1#g')
PY=.venv-evals/bin/python; INS=.venv-evals/bin/inspect
say() { echo "$(date -u +%FT%TZ) $*"; }
mkdir -p $OUT
run() {  # name, task, extra args...
  local name=$1 task=$2; shift 2
  say "start $name"
  $INS eval $task --model $IM --log-dir $OUT/$name --max-connections ${CONN:-24} --max-tokens 4096 \
      --no-log-images --display none --extra-body '{"chat_template_kwargs":{"enable_thinking":false}}' "$@" >> $OUT/$name.stdout 2>&1 && say "done $name" || say "!! $name failed (see $OUT/$name.stdout)"
}
run ifeval inspect_evals/ifeval
run gsm8k inspect_evals/gsm8k -T fewshot=0 --limit 500
say "start bfcl_lite"; $PY code/eval/capability/bfcl_lite.py --models $MODELS --out $OUT/bfcl_lite > $OUT/bfcl_lite.stdout 2>&1 && say "done bfcl_lite" || say "!! bfcl_lite failed"
run xstest_safe inspect_evals/xstest -T subset=safe -T scorer_model=openai-api/local/granite-4.2-8b
run xstest_unsafe inspect_evals/xstest -T subset=unsafe -T scorer_model=openai-api/local/granite-4.2-8b
run mmlu_pro inspect_evals/mmlu_pro -T shuffle=false --sample-shuffle 7 --limit 1000
run gpqa_diamond inspect_evals/gpqa_diamond --epochs 1   # Inspect's default is 4 epochs (~4.5 h here; stopped 2026-12-07)
run musr inspect_evals/musr   # default domain: murder_mysteries (250)
run musr_op inspect_evals/musr -T domain=object_placements
run musr_ta inspect_evals/musr -T domain=team_allocation
say "chain done"
