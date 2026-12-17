#!/usr/bin/env bash
# gen5 original-cell styleswap and revcomp on firo (Claude subagent, 2026-12-17 ~3:55 AM ET): firo is idle; the gpubox
# reaches these after its original main + gen2dist (~5:30 AM). Same run names and settings as
# scripts/gen5_evals_gpubox_20261217.sh; eval.allpairs skips samples already present when the gpubox gets there.
cd /home/ubuntu/benchbook-labs
export PYTHONPATH=code HF_HOME=/data/hf
L=logs/gen5-evals-20261217.log
say() { echo "$(date -u +%FT%TZ) $*" >> $L; }
up() { for i in $(seq 1 120); do curl -sf -o /dev/null http://localhost:8000/v1/models && return 0; sleep 10; done; return 1; }
D=results/pairs-v1/eval-val
bash code/inference/serve.sh --stop >/dev/null 2>&1; sleep 15
LORA=$PWD/results/sft/run-gen5/adapter bash code/inference/serve.sh >> logs/gen5-evals-serve.log 2>&1
up || { say "!! gen5 server (orig firo)"; exit 1; }
for s in "-styleswap:cells-val-styleswap.json" "-revcomp:cells-val-revcomp.json"; do
  run=sft-gen5-v4minB${s%%:*}; say "eval start $run (firo)"
  .venv/bin/python -m eval.allpairs run --run $D/$run --cells $D/${s#*:} --model sft --mode B --scaffold v4min -k 4 \
    --max-tokens 8000 --concurrency 24 --no-control >> logs/eval-$run.log 2>&1 && say "eval done $run (firo)" || say "!! eval $run failed (firo)"
done
bash code/inference/serve.sh --stop >/dev/null 2>&1
say "firo original-cell styleswap/revcomp done"
