#!/usr/bin/env bash
# gen5 queue 2026-12-16 (Claude subagent; Peter approved regenerating the M69-affected gen4 targets and training gen5,
# 2026-12-16). Template: scripts/gen4_queue_20261215.sh (not edited). One GPU, sequential, under nohup. Delete nothing.
#   1. train results/sft/run-gen5: sft_lora.v10-gen5-1ep (= v9-gen4-1ep; data path and row count differ) on results/sft/gen5/golden.jsonl,
#      eval data results/sft/gen2/val/golden.jsonl (as run-gen4), seed 0, one epoch = 273 steps (2,183 rows, option (a),
#      Peter ~6:30 PM ET; gen4 282); every checkpoint kept, then chmod a-w. v1 of this script (r69g data): versions/
#   2. val evals of the gen5 adapter, v4min, mode B, k 4, the same cells and settings as gen4's:
#      revcomp, styleswap, m48 (full val + no-case control), gen2dist
#   3. eval.analysis.gen5_compare (gen5 vs gen4 vs gen3-first 1ep per relationship; flip clean / flagged split)
#   4. (coordinator, 2026-12-16) the CHANGED in-set .r69b val cells (v3 wording; out-of-set cells filtered into
#      results/sft/gen5/val-r69b/) for gen5 (gen4 and gen3-first 1ep ran them before training, while gen5 waited for the
#      train .r69b cells); eval.analysis.gen5_compare --changed r69b
# Stop: kill <pid of this script>; pkill -f "training.sft_lora.*run-gen5"; bash code/inference/serve.sh --stop
cd /home/ubuntu/benchbook-labs
export PYTHONPATH=code HF_HOME=/data/hf
say() { echo "$(date -u +%FT%TZ) $*" >> logs/gen5-queue-20261216.log; }
up() { for i in $(seq 1 120); do curl -sf -o /dev/null http://localhost:8000/v1/models && return 0; sleep 10; done; return 1; }
stop() { bash code/inference/serve.sh --stop >/dev/null 2>&1; sleep 15; }
D=results/pairs-v1/eval-val
R=$PWD/results
OUT=results/sft/run-gen5
CFG=code/training/configs/sft_lora.v10-gen5-1ep.yaml
ev() {  # $1 run, $2 cells, $3 extra
  say "eval start $1"
  .venv/bin/python -m eval.allpairs run --run $D/$1 --cells $2 --model sft --mode B --scaffold v4min -k 4 \
      --max-tokens 8000 --concurrency 24 $3 >> logs/eval-$1.log 2>&1 && say "eval done $1" || say "!! eval $1 failed"
}
V=results/sft/gen5/val-r69b
r69b() {  # $1 main run name; the changed in-set r69b val cells (pipeline.sft.gen5_assemble val-subsets --suffix r69b)
  ev $1-r69bval $V/cells-val-m48-changed.json --no-control
  ev $1-r69bval-gen2dist $V/cells-val-gen2dist-changed.json --no-control
  ev $1-r69bval-styleswap $V/cells-val-styleswap-changed.json --no-control
  ev $1-r69bval-revcomp $V/cells-val-revcomp-changed.json --no-control
}
say "start"
[ -f results/sft/gen5/golden.jsonl ] && [ -f $CFG ] || { say "!! gen5 data or config missing"; exit 1; }
[ -e $OUT ] && { say "!! $OUT exists; refusing to overwrite"; exit 1; }
stop
say "train $OUT"
if .venv/bin/python -m training.sft_lora --config $CFG --data results/sft/gen5/golden.jsonl \
     --eval-data results/sft/gen2/val/golden.jsonl --out $OUT > logs/run-gen5.log 2>&1; then
  chmod -R a-w $OUT/adapter $OUT/checkpoint-* 2>/dev/null
  say "train done $OUT"
else
  say "!! train $OUT failed"; exit 1
fi
LORA=$R/sft/run-gen5/adapter bash code/inference/serve.sh >> logs/gen5-queue-serve.log 2>&1
if up; then
  ev sft-gen5-v4minB-revcomp $D/cells-val-revcomp.json --no-control
  ev sft-gen5-v4minB-styleswap $D/cells-val-styleswap.json --no-control
  ev sft-gen5-v4minB $D/cells-val-m48.json ""
  ev sft-gen5-v4minB-gen2dist $D/cells-val-gen2dist.json --no-control
  bash scripts/gen5_r69bval_evals_20261216.sh sft-gen5-v4minB
else
  say "!! gen5 server"
fi
stop
.venv/bin/python -m eval.analysis.gen5_compare > logs/gen5-compare.log 2>&1 && say "compare done" || say "!! compare failed"
.venv/bin/python -m eval.analysis.gen5_compare --inset r69h > logs/gen5-compare-inset.log 2>&1 && say "compare inset done" || say "!! compare inset failed"
# gen4 and gen3-first 1ep on the same changed .r69h val cells
for pair in "sft-gen4-v4minB:sft/run-gen4/adapter" "sft-gen3first1ep-v4minB:sft/run-gen3-first-1ep/adapter"; do
  name=${pair%%:*}; ad=${pair#*:}
  stop
  LORA=$R/$ad bash code/inference/serve.sh >> logs/gen5-queue-serve.log 2>&1
  if up; then bash scripts/gen5_r69bval_evals_20261216.sh $name; else say "!! server $name"; fi
done
stop
.venv/bin/python -m eval.analysis.gen5_compare --changed r69h > logs/gen5-compare-r69h.log 2>&1 && say "compare r69h done" || say "!! compare r69h failed"
say "gen5 queue done"
