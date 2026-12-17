#!/usr/bin/env bash
# One eval.allpairs run against $URL (set by serve_and_run.sh). Refuses a run without a measurements/runs.yaml entry
# (the run dir path, or its stem before a -p<i>of<n> part suffix). Saves the server's /v1/models listing as
# <run>/served-models.json (which adapter produced the run, audit RF6). Exit code = allpairs' exit code.
#   bash scripts/orchestrator/ev.sh <run dir> <model key> <scaffold> <cells json> [extra allpairs flags]
set -uo pipefail
cd /home/ubuntu/benchbook-labs
run=$1 model=$2 sc=$3 cells=$4; shift 4
stem=$(echo $run | sed -E 's/-p[0-9]+of[0-9]+$//')
grep -qF "$stem" measurements/runs.yaml || { echo "!! no runs.yaml entry for $stem"; exit 80; }
mkdir -p $run logs
curl -sf ${URL:?}/models > $run/served-models.json || { echo "!! endpoint $URL down"; exit 81; }
if [ -n "${LORA_EXPECT:-}" ] && ! grep -q "$LORA_EXPECT" $run/served-models.json; then echo "!! adapter mismatch"; exit 82; fi
env PYTHONPATH=code BENCHBOOK_MODEL_POLICY__BASE_URL=$URL .venv/bin/python -m eval.allpairs run --run $run --cells $cells \
  --model $model --mode B --scaffold $sc -k ${K:-4} --max-tokens 8000 --concurrency ${CONC:-24} "$@" \
  >> logs/eval-$(basename $run).log 2>&1
rc=$?
echo "$(basename $run): rc=$rc samples=$(wc -l < $run/samples.jsonl 2>/dev/null || echo 0) errors=$(wc -l < $run/errors.jsonl 2>/dev/null || echo 0)"
exit $rc
