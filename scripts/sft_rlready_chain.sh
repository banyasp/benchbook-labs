#!/usr/bin/env bash
# M21 (2026-12-03, Claude): RL-readiness of SFT gen1's early checkpoints. Serves base + checkpoint-100, then
# checkpoint-200 (one adapter at a time, as model "sft"), and runs eval.allpairs on the 30-X1 val subset
# (results/pairs-v1/eval-val/cells-val-rlready30.json: every gen1-arm cell of 30 val X1s, one per family) + no case,
# k = 4, scaffold v4, mode B: the same settings as M17, whose runs already hold checkpoint-300 and the final adapter on
# these cells. Waits for a pid first (the GPU must be free). Leaves the GPU free at the end (no server restart:
# the next job is training).
#
#   nohup bash scripts/sft_rlready_chain.sh [wait_pid] > logs/sft-rlready-chain.log 2>&1 &
cd /home/ubuntu/benchbook-labs
export PYTHONPATH=code
D=results/pairs-v1/eval-val-rlready
CELLS=results/pairs-v1/eval-val/cells-val-rlready30.json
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
mkdir -p $D
for ck in 100 200; do
  bash code/inference/serve.sh --stop >/dev/null 2>&1; sleep 10
  LORA=results/sft/run-gen1/checkpoint-$ck bash code/inference/serve.sh
  wait_up || { say "!! server with checkpoint-$ck did not come up"; exit 1; }
  say "server up: base + sft = checkpoint-$ck"
  .venv/bin/python -m eval.allpairs run --run $D/sft-ckpt$ck-v4B --cells $CELLS --model sft --mode B --scaffold v4 \
      -k $K --max-tokens $MAXTOK --concurrency $CONC >> logs/rlready-ckpt$ck.log 2>&1
  say "checkpoint-$ck: $(wc -l < $D/sft-ckpt$ck-v4B/samples.jsonl) replies"
done
bash code/inference/serve.sh --stop
say "chain done"
