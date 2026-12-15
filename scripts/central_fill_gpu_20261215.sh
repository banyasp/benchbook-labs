#!/usr/bin/env bash
# Central-figure gap fill, GPU part (Claude subagent, 2026-12-15 ~3:45 PM ET; Peter ~3:25 PM ET: "the val set for all of
# the arms evaluated on all of these different candidate models ... side by side"). Measurement M64.
#
# Waits for the gen4 queue (scripts/gen4_queue_20261215.sh) to finish: "gen4 queue done" in logs/gen4-queue-20261215.log,
# or (if that queue died without writing it) no gen4_queue / training.sft_lora / eval.allpairs process for 2 checks in a
# row. It never edits, signals or kills the gen4 queue. Then, one adapter at a time (serve.sh LoRA mode), the missing val
# cells of the local candidate models, with each model's original settings (mode B, k 4, max_tokens 8000, concurrency
# 24; scaffold v4 for the gen1 family, v4min for gen1-min):
#   1. gen1-min         sft-gen1min-v4minB-m48rand   (26 M48-replaced random cells, 104 replies)
#   2. GRPO pilot 1     grpo-pilot1-v4B-m48rand, grpo-pilot1-v4B-gen2dist (distinguished + hard negative, 536)
#   3. GRPO ck100rl1    ck100rl1-v4B-m48rand, ck100rl1-v4B-gen2dist
#   4. gen1 ckpt-100    sft-ckpt100-v4B-m48rand, sft-ckpt100-v4B-gen2dist
#   5. gen1 ckpt-300    sft-ckpt300-v4B-m48rand, sft-ckpt300-v4B-gen2dist   (lowest priority: last)
# Estimate ~5.1 GPU-hours (m48rand ~10 min, gen2dist ~45-55 min per adapter, server start ~3 min each).
# Each step logs and continues on failure. Deletes nothing. Log: logs/central-fill-20261215.log.
# Stop: kill <pid of this script>; bash code/inference/serve.sh --stop
# After it finishes: PYTHONPATH=code .venv-evals/bin/python docs/site/build_central.py   (refreshes the figure)
cd /home/ubuntu/benchbook-labs
export PYTHONPATH=code HF_HOME=/data/hf
LOG=logs/central-fill-20261215.log
say() { echo "$(date -u +%FT%TZ) $*" >> $LOG; }
up() { for i in $(seq 1 120); do curl -sf -o /dev/null http://localhost:8000/v1/models && return 0; sleep 10; done; return 1; }
stop() { bash code/inference/serve.sh --stop >/dev/null 2>&1; sleep 15; }
D=results/pairs-v1/eval-val
R=$PWD/results
RC=$D/cells-val-m48-randreplaced.json
G2=$D/cells-val-gen2dist.json

busy() { pgrep -f "gen4_queue_20261215.sh|training.sft_lora|eval.allpairs run" >/dev/null; }
say "waiting for the gen4 queue"
idle=0
while true; do
  grep -q "gen4 queue done" logs/gen4-queue-20261215.log 2>/dev/null && { say "gen4 queue done seen"; break; }
  if busy; then idle=0; else idle=$((idle + 1)); fi
  [ $idle -ge 2 ] && { say "gen4 queue gone without 'gen4 queue done' (see its log); GPU idle, starting"; break; }
  sleep 60
done
sleep 30
pgrep -f "eval.allpairs run|training.sft_lora" >/dev/null && { say "!! GPU job still running after the gen4 queue; waiting";
  while pgrep -f "eval.allpairs run|training.sft_lora" >/dev/null; do sleep 60; done; }

ev() {  # $1 run, $2 cells, $3 scaffold
  if [ -f $D/$1/samples.jsonl ] && [ "$(wc -l < $D/$1/samples.jsonl)" -ge "$(( $(python3 -c "import json;print(len(json.load(open('$2'))))") * 4 ))" ]; then
    say "skip $1 (complete)"; return 0; fi
  say "eval start $1"
  .venv/bin/python -m eval.allpairs run --run $D/$1 --cells $2 --model sft --mode B --scaffold $3 -k 4 \
      --max-tokens 8000 --concurrency 24 --no-control >> logs/eval-$1.log 2>&1 && say "eval done $1" || say "!! eval $1 failed"
}
serve() {  # $1 adapter dir
  stop
  LORA=$1 bash code/inference/serve.sh >> logs/central-fill-serve.log 2>&1
  up || { say "!! server did not come up for $1"; return 1; }
}

say "start"
serve $R/sft/run-gen1-min/adapter && ev sft-gen1min-v4minB-m48rand $RC v4min
serve $R/grpo/pilot1-20261203/adapter && { ev grpo-pilot1-v4B-m48rand $RC v4; ev grpo-pilot1-v4B-gen2dist $G2 v4; }
serve $R/grpo/ck100rl1-20261204/adapter && { ev ck100rl1-v4B-m48rand $RC v4; ev ck100rl1-v4B-gen2dist $G2 v4; }
serve $R/sft/run-gen1/checkpoint-100 && { ev sft-ckpt100-v4B-m48rand $RC v4; ev sft-ckpt100-v4B-gen2dist $G2 v4; }
serve $R/sft/run-gen1/checkpoint-300 && { ev sft-ckpt300-v4B-m48rand $RC v4; ev sft-ckpt300-v4B-gen2dist $G2 v4; }
stop
say "central fill done"
