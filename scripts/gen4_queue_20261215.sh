#!/usr/bin/env bash
# gen4 queue 2026-12-15 (Claude; Peter ~1:30 PM ET: "Yes, train gen4 (b)" = R136 option (b): train gen4 as built, then
# test the style cue with the style-swap probe). One GPU, sequential (Peter ~1:25 PM ET: stay on this one-GPU instance).
# Runs under nohup, so it does not need the Claude session. Each step logs and continues on failure. Delete nothing.
#   1. train results/sft/run-gen4: sft_lora.v9-gen4-1ep (written by pipeline.sft.gen4_assemble assemble --write-config)
#      on results/sft/gen4/golden.jsonl, eval data results/sft/gen2/val/golden.jsonl (as run-gen3-first-1ep), ~3.3 h
#   2. val evals of the gen4 adapter, v4min, mode B, k 4 (the same cells and settings as the gen3-first-1ep runs):
#      revcomp (compositions + twins), styleswap (R136 probe), m48 (full val + no-case control), gen2dist
# Stop: kill <pid of this script>; pkill -f "training.sft_lora.*run-gen4"; bash code/inference/serve.sh --stop
cd /home/ubuntu/benchbook-labs
export PYTHONPATH=code HF_HOME=/data/hf
say() { echo "$(date -u +%FT%TZ) $*" >> logs/gen4-queue-20261215.log; }
up() { for i in $(seq 1 120); do curl -sf -o /dev/null http://localhost:8000/v1/models && return 0; sleep 10; done; return 1; }
stop() { bash code/inference/serve.sh --stop >/dev/null 2>&1; sleep 15; }
D=results/pairs-v1/eval-val
R=$PWD/results
OUT=results/sft/run-gen4
CFG=code/training/configs/sft_lora.v9-gen4-1ep.yaml
ev() {  # $1 run, $2 cells, $3 extra
  say "eval start $1"
  .venv/bin/python -m eval.allpairs run --run $D/$1 --cells $2 --model sft --mode B --scaffold v4min -k 4 \
      --max-tokens 8000 --concurrency 24 $3 >> logs/eval-$1.log 2>&1 && say "eval done $1" || say "!! eval $1 failed"
}
say "start"
[ -f results/sft/gen4/golden.jsonl ] && [ -f $CFG ] || { say "!! gen4 data or config missing"; exit 1; }
stop
say "train $OUT"
if .venv/bin/python -m training.sft_lora --config $CFG --data results/sft/gen4/golden.jsonl \
     --eval-data results/sft/gen2/val/golden.jsonl --out $OUT > logs/run-gen4.log 2>&1; then
  chmod -R a-w $OUT/adapter $OUT/checkpoint-* 2>/dev/null
  say "train done $OUT"
else
  say "!! train $OUT failed"; exit 1
fi
LORA=$R/sft/run-gen4/adapter bash code/inference/serve.sh >> logs/gen4-queue-serve.log 2>&1
if up; then
  ev sft-gen4-v4minB-revcomp $D/cells-val-revcomp.json --no-control
  ev sft-gen4-v4minB-styleswap $D/cells-val-styleswap.json --no-control
  ev sft-gen4-v4minB $D/cells-val-m48.json ""
  ev sft-gen4-v4minB-gen2dist $D/cells-val-gen2dist.json --no-control
else
  say "!! gen4 server"
fi
stop
say "gen4 queue done"
