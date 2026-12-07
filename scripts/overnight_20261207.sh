#!/usr/bin/env bash
# Overnight queue 2026-12-07 (Claude; Peter, before sleeping: audit SFT's MuSR dip, find benchmarks close to the
# analogical regimen, keep using the GPU). Replaces scripts/capability_followup_chain.sh. Order:
#   1. one vLLM server: base + 6 LoRAs (adds ck300 = gen1 checkpoint-300, end of epoch 1, for dose-response)
#   2. M29 follow-up: MuSR object_placements + team_allocation (all 7 models); MuSR murder_mysteries for ck300;
#      MuSR x 3 domains with thinking ON for base + sft (is the dip specific to thinking-off answers?); GPQA 1 epoch
#   3. scripts/analogy_suite_chain.sh if it exists by then (M32: analogy-adjacent benchmarks; written tonight)
#   4. resume M31 (full-val of ckpt-100 / ck100rl / sftrl; eval.allpairs skips replies already saved)
#   nohup bash scripts/overnight_20261207.sh > logs/overnight-20261207.log 2>&1 &
cd /home/ubuntu/benchbook-labs
say() { echo "$(date -u +%FT%TZ) $*"; }
R=$PWD/results
bash code/inference/serve.sh --stop >/dev/null 2>&1; sleep 15
MAX_LEN=16384 EXTRA="--enable-lora --max-lora-rank 16 --max-loras 6 --lora-modules sft=$R/sft/run-gen1/adapter ck100=$R/sft/run-gen1/checkpoint-100 ck300=$R/sft/run-gen1/checkpoint-300 ck100rl=$R/grpo/ck100rl1-20261204/adapter sftrl=$R/grpo/pilot1-20261203/adapter rlzero=$R/grpo/rlzero1-20261203/adapter" bash code/inference/serve.sh
for i in $(seq 1 120); do curl -sf -o /dev/null http://localhost:8000/v1/models && break; sleep 10; done
say "server up (base + 6 LoRAs)"
export HF_HOME=/data/hf LOCAL_BASE_URL=http://localhost:8000/v1 LOCAL_API_KEY=x INSPECT_LOG_LEVEL=warning
OUT=results/capability/m29-20261206
ims() { echo $1 | sed 's#\([^,]*\)#openai-api/local/\1#g'; }
ALL=granite-4.2-8b,sft,ck100,ck300,ck100rl,sftrl,rlzero
OFF='{"chat_template_kwargs":{"enable_thinking":false}}'; ON='{"chat_template_kwargs":{"enable_thinking":true}}'
run() { local name=$1 models=$2 body=$3 maxt=$4 task=$5; shift 5; say "start $name ($models)"
  .venv-evals/bin/inspect eval $task --model $(ims $models) --log-dir $OUT/$name --max-connections 24 --max-tokens $maxt \
    --no-log-images --display none --extra-body "$body" "$@" >> $OUT/$name.stdout 2>&1 && say "done $name" || say "!! $name failed"; }
mv $OUT/gpqa_diamond $OUT/gpqa_diamond-4epoch-stopped 2>/dev/null; mv $OUT/gpqa_diamond.stdout $OUT/gpqa_diamond-4epoch-stopped.stdout 2>/dev/null
run musr_op $ALL "$OFF" 4096 inspect_evals/musr -T domain=object_placements
run musr_ta $ALL "$OFF" 4096 inspect_evals/musr -T domain=team_allocation
run musr ck300 "$OFF" 4096 inspect_evals/musr
run musr_think granite-4.2-8b,sft "$ON" 8192 inspect_evals/musr
run musr_op_think granite-4.2-8b,sft "$ON" 8192 inspect_evals/musr -T domain=object_placements
run musr_ta_think granite-4.2-8b,sft "$ON" 8192 inspect_evals/musr -T domain=team_allocation
run gpqa_diamond $ALL "$OFF" 4096 inspect_evals/gpqa_diamond --epochs 1
if [ -f scripts/analogy_suite_chain.sh ]; then say "start analogy suite"; bash scripts/analogy_suite_chain.sh >> logs/analogy-suite.log 2>&1; say "analogy suite exited $?"; else say "no analogy suite script; skipped"; fi
bash code/inference/serve.sh --stop >/dev/null 2>&1
say "resume M31 full-val"
CONC=32 bash scripts/rl_fullval_chain.sh >> logs/rl-fullval-chain.3.log 2>&1
say "overnight queue done"
