#!/usr/bin/env bash
# M31 (2026-12-06, Claude): full-val eval (M17 settings) of SFT checkpoint-100, checkpoint-100 + GRPO (M28) and
# SFT final + GRPO (M24, = SFT + 14 steps, R102). Waits for a pid (the M29 capability chain), then serves each adapter
# alone as "sft" and runs eval.allpairs on results/pairs-v1/eval-val/cells-val.json (485 cells + no case), k=4,
# scaffold v4, mode B, max_tokens 8000. Leaves the GPU free at the end.
#
#   nohup bash scripts/rl_fullval_chain.sh [wait_pid] > logs/rl-fullval-chain.log 2>&1 &
cd /home/ubuntu/benchbook-labs
export PYTHONPATH=code
D=results/pairs-v1/eval-val
CELLS=$D/cells-val.json
K="${K:-4}"; CONC="${CONC:-12}"; MAXTOK="${MAXTOK:-8000}"
say() { echo "$(date -u +%FT%TZ) $*"; }
wait_up() {
  for i in $(seq 1 120); do
    curl -sf -o /dev/null http://localhost:8000/v1/models && return 0
    sleep 10
  done
  return 1
}
if [ -n "$1" ]; then say "waiting for pid $1"; while kill -0 "$1" 2>/dev/null; do sleep 30; done; fi
for pair in "sft-ckpt100-v4B results/sft/run-gen1/checkpoint-100" \
            "ck100rl1-v4B results/grpo/ck100rl1-20261204/adapter" \
            "grpo-pilot1-v4B results/grpo/pilot1-20261203/adapter"; do
  set -- $pair; name=$1; ad=$2
  bash code/inference/serve.sh --stop >/dev/null 2>&1; sleep 15
  LORA=$ad bash code/inference/serve.sh
  wait_up || { say "!! server with $ad did not come up"; exit 1; }
  say "server up: sft = $ad"
  mkdir -p $D/$name
  .venv/bin/python -m eval.allpairs run --run $D/$name --cells $CELLS --model sft --mode B --scaffold v4 \
      -k $K --max-tokens $MAXTOK --concurrency $CONC >> logs/fullval-$name.log 2>&1 \
    && say "$name: $(wc -l < $D/$name/samples.jsonl) replies" || say "!! $name failed (logs/fullval-$name.log)"
done
bash code/inference/serve.sh --stop
say "chain done"
