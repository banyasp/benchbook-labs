#!/usr/bin/env bash
# gen4 and gen3-first 1ep on the changed in-set .r69h val cells, on firo once its gen5 list is done (Claude subagent,
# 2026-12-17 ~2:50 AM ET): firo frees up hours before the gpubox reaches these runs. Same run names, cells and settings
# as scripts/gen5_evals_gpubox_20261217.sh; eval.allpairs skips samples already present, so when the gpubox gets there
# they are already complete.
cd /home/ubuntu/benchbook-labs
export PYTHONPATH=code HF_HOME=/data/hf
L=logs/gen5-evals-20261217.log
say() { echo "$(date -u +%FT%TZ) $*" >> $L; }
up() { for i in $(seq 1 120); do curl -sf -o /dev/null http://localhost:8000/v1/models && return 0; sleep 10; done; return 1; }
until grep -q "firo gen5 evals done" $L; do sleep 60; done
D=results/pairs-v1/eval-val; V=results/sft/gen5/val-r69h
for m in sft-gen4-v4minB:results/sft/run-gen4/adapter sft-gen3first1ep-v4minB:results/sft/run-gen3-first-1ep/adapter; do
  name=${m%%:*}; ad=${m#*:}
  bash code/inference/serve.sh --stop >/dev/null 2>&1; sleep 15
  LORA=$PWD/$ad bash code/inference/serve.sh >> logs/gen5-evals-serve.log 2>&1
  up || { say "!! server $name"; continue; }
  for s in "-r69hval:cells-val-m48-changed.json" "-r69hval-gen2dist:cells-val-gen2dist-changed.json"; do
    run=$name${s%%:*}; say "eval start $run"
    .venv/bin/python -m eval.allpairs run --run $D/$run --cells $V/${s#*:} --model sft --mode B --scaffold v4min -k 4 \
      --max-tokens 8000 --concurrency 24 --no-control >> logs/eval-$run.log 2>&1 && say "eval done $run" || say "!! eval $run failed"
  done
done
bash code/inference/serve.sh --stop >/dev/null 2>&1
say "firo changed-cell evals done"
