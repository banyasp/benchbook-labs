#!/usr/bin/env bash
# Re-run the whole results pack (Claude subagent, 2026-12-18; M93). Max 3 worker processes, all under nice -n 10
# (main's rule for firo, 2026-12-18). Never re-runs a declared test analysis: it only reads paper-test-2n*/... JSONs.
# Llama test is (re)loaded only if its declared JSON exists; Olmo is val only.
#   bash code/eval/analysis/results_pack_run.sh
set -euo pipefail
cd "$(dirname "$0")/../../.."
export PYTHONPATH=code
PY=".venv/bin/python"
D=results/pairs-v1/analysis/results-pack
mkdir -p "$D"
par() {  # par <module> <model:split>...: run "python -m <module> --model M --split S" (or --part) at most 3 at a time
  local mod=$1; shift
  for ms in "$@"; do
    while [ "$(jobs -rp | wc -l)" -ge 3 ]; do wait -n; done
    m=${ms%%:*}; s=${ms##*:}
    if [ "$mod" = "eval.analysis.results_pack" ]; then args="--part $ms"; else args="--model $m --split $s"; fi
    nice -n 10 $PY -m $mod $args > "$D/log-${mod##*.}-$m-$s.txt" 2>&1 &
  done
  wait
}
LOADS="granite:test qwen:test granite:val qwen:val llama:val olmo:val"
[ -f results/pairs-v1/eval-test/paper-test-2n-llama/paper-test-2n-llama.json ] && LOADS="$LOADS llama:test"
# 1. reply tables (cellinfo caches are written by the first load of each split)
nice -n 10 $PY -m eval.analysis.results_pack_load --model granite --split test > $D/load-granite-test.log 2>&1
nice -n 10 $PY -m eval.analysis.results_pack_load --model granite --split val > $D/load-granite-val.log 2>&1
par eval.analysis.results_pack_load $(echo $LOADS | tr ' ' '\n' | grep -v '^granite')
# 2. analyses per model and split, then the merge (+ leakage, cached; --redo-leakage to recompute)
par eval.analysis.results_pack $LOADS
nice -n 10 $PY -m eval.analysis.results_pack
# 3. checks, extras, reads, tables, figures, page
nice -n 10 $PY -m eval.analysis.results_pack_check
nice -n 10 $PY -m eval.analysis.results_pack_extra
nice -n 10 $PY -m eval.analysis.results_pack_cues
nice -n 10 $PY -m eval.analysis.results_pack_read
nice -n 10 $PY -m eval.analysis.results_pack_tables
nice -n 10 $PY -m eval.analysis.results_pack_figs
nice -n 10 $PY -m eval.analysis.results_pack_page
python3 docs/site/apply_nav.py
