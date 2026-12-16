#!/usr/bin/env bash
# Changed in-set .r69b val cells (coordinator / Peter 2026-12-16): one SFT adapter's evals, v4min, mode B, k 4,
# --no-control, same settings as the main val evals. The adapter must already be served as "sft" on :8000.
#   bash scripts/gen5_r69bval_evals_20261216.sh <main run name, e.g. sft-gen4-v4minB>
# Cells: results/sft/gen5/val-r69b/cells-val-{m48,gen2dist,styleswap,revcomp}-changed.json
# (pipeline.sft.gen5_assemble val-subsets --suffix r69b: changed cells minus in_set false).
cd /home/ubuntu/benchbook-labs
export PYTHONPATH=code
D=results/pairs-v1/eval-val
V=results/sft/gen5/val-r69b
say() { echo "$(date -u +%FT%TZ) $*" >> logs/gen5-r69bval-evals.log; }
ev() {
  say "eval start $1"
  .venv/bin/python -m eval.allpairs run --run $D/$1 --cells $2 --model sft --mode B --scaffold v4min -k 4 \
      --max-tokens 8000 --concurrency 24 --no-control >> logs/eval-$1.log 2>&1 && say "eval done $1" || say "!! eval $1 failed"
}
M=$1
ev $M-r69bval $V/cells-val-m48-changed.json
ev $M-r69bval-gen2dist $V/cells-val-gen2dist-changed.json
ev $M-r69bval-styleswap $V/cells-val-styleswap-changed.json
ev $M-r69bval-revcomp $V/cells-val-revcomp-changed.json
say "r69bval evals done $M"
