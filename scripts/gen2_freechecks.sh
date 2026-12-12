#!/usr/bin/env bash
# gen2 "free checks" from the SFT mixture report (Peter 2026-12-12: "Yes, run them"; measurement M44).
#   1. Side-effect suites never run on gen2, at four adapter strengths (inference-time interpolation toward base):
#      δ-NLI, BBQ (2,000), MuSR murder mysteries (CoT), FaithEval unanswerable, IFEval. One vLLM server holds the four
#      gen2 variants (g2s100 = the adapter as trained; g2s085 / g2s070 / g2s050 = lora_B x 0.85 / 0.70 / 0.50, made in
#      results/sft/run-gen2/scaled/). Base Granite's numbers are reused from the M32 / M29 logs (same items, same flags).
#   2. Analogy eval at the reduced strengths: full val cells + no case, k = 1 (scale 1.0 = idx 0 of sft-gen2-v4minB).
# Waits for scripts/randfix_eval2.sh (it holds the GPU).
cd /home/ubuntu/benchbook-labs
export PYTHONPATH=code HF_HOME=/data/hf LOCAL_BASE_URL=http://localhost:8000/v1 LOCAL_API_KEY=x INSPECT_LOG_LEVEL=warning
say() { echo "$(date -u +%FT%TZ) $*"; }
up() { for i in $(seq 1 120); do curl -sf -o /dev/null http://localhost:8000/v1/models && return 0; sleep 10; done; return 1; }
R=$PWD/results
S=$R/sft/run-gen2/scaled
while pgrep -f "scripts/randfix_eval2.sh" >/dev/null; do sleep 60; done
say "randfix2 finished; starting gen2 free checks"

# ---- 1. side-effect suites, four strengths on one server
bash code/inference/serve.sh --stop >/dev/null 2>&1; bash code/inference/serve_compare.sh --stop >/dev/null 2>&1; sleep 15
MAX_LEN=16384 EXTRA="--enable-lora --max-lora-rank 16 --max-loras 4 --lora-modules g2s100=$R/sft/run-gen2/adapter g2s085=$S/s0.85 g2s070=$S/s0.70 g2s050=$S/s0.50" \
  bash code/inference/serve.sh
up && say "multi-LoRA server up" || { say "!! server did not come up"; exit 1; }
OUT=results/capability/m44-gen2-20261212; mkdir -p $OUT
IM=$(echo g2s100,g2s085,g2s070,g2s050 | sed 's#\([^,]*\)#openai-api/local/\1#g')
OFF='{"chat_template_kwargs":{"enable_thinking":false}}'
T=code/eval/capability/analogy_tasks.py
run() { local name=$1 task=$2; shift 2; say "start $name"
  .venv-evals/bin/inspect eval $task --model $IM --log-dir $OUT/$name --max-connections 32 --max-tokens 4096 \
    --no-log-images --display none --extra-body "$OFF" "$@" >> $OUT/$name.stdout 2>&1 && say "done $name" || say "!! $name failed"; }
run dnli $T@dnli
run bbq inspect_evals/bbq --sample-shuffle 7 --limit 2000
run musr_cot inspect_evals/musr -T prompt_technique=cot
run faitheval_ua $T@faitheval_ua
run ifeval inspect_evals/ifeval
say "side-effect suites done"

# ---- 2. analogy eval at reduced strengths (k = 1)
for s in 0.85 0.70 0.50; do
  tag=${s/./}
  run=sft-gen2s$tag-v4minB-k1
  bash code/inference/serve.sh --stop >/dev/null 2>&1; sleep 15
  LORA=$S/s$s bash code/inference/serve.sh
  up || { say "!! server did not come up for $run"; continue; }
  say "eval start $run"
  .venv/bin/python -m eval.allpairs run --run results/pairs-v1/eval-val/$run --cells results/pairs-v1/eval-val/cells-val.json \
    --model sft --mode B --scaffold v4min -k 1 --max-tokens 8000 --concurrency 24 >> logs/eval-$run.log 2>&1 \
    && say "eval done $run" || say "!! eval $run failed"
done
bash code/inference/serve.sh --stop >/dev/null 2>&1
say "gen2 free checks done"
