#!/usr/bin/env bash
# Changed in-set repaired val cells (coordinator / Peter 2026-12-16): one SFT adapter's evals, v4min, mode B, k 4,
# --no-control, same settings as the main val evals. The adapter must already be served as "sft" on :8000.
#   [SUF=r69g] bash scripts/gen5_r69bval_evals_20261216.sh <main run name, e.g. sft-gen4-v4minB>
# Cells: results/sft/gen5/val-$SUF/cells-val-{m48,gen2dist,styleswap,revcomp}-changed.json (pipeline.sft.gen5_assemble
# val-subsets --suffix $SUF: changed cells minus in_set false); empty files are skipped.
# v3 (2026-12-16 ~6:40 PM ET): default suffix r69h (distinguished treated as flip family, Peter ~6:30 PM ET); v2: r69g (Peter's ruling: the repaired X1 only in flip cells); v1 (r69b) in
# scripts/versions/. The name is kept because scripts/gen5_queue_20261216.sh (running) calls it.
cd /home/ubuntu/benchbook-labs
export PYTHONPATH=code
SUF=${SUF:-r69h}
D=results/pairs-v1/eval-val
V=results/sft/gen5/val-$SUF
say() { echo "$(date -u +%FT%TZ) $*" >> logs/gen5-r69bval-evals.log; }
ev() {
  if [ "$(.venv/bin/python -c "import json;print(len(json.load(open('$2'))))")" = "0" ]; then say "skip $1 (no cells)"; return; fi
  say "eval start $1"
  .venv/bin/python -m eval.allpairs run --run $D/$1 --cells $2 --model sft --mode B --scaffold v4min -k 4 \
      --max-tokens 8000 --concurrency 24 --no-control >> logs/eval-$1.log 2>&1 && say "eval done $1" || say "!! eval $1 failed"
}
M=$1
ev $M-${SUF}val $V/cells-val-m48-changed.json
ev $M-${SUF}val-gen2dist $V/cells-val-gen2dist-changed.json
ev $M-${SUF}val-styleswap $V/cells-val-styleswap-changed.json
ev $M-${SUF}val-revcomp $V/cells-val-revcomp-changed.json
say "${SUF}val evals done $M"
