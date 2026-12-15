#!/usr/bin/env bash
# M64 gap fill, API part (Claude subagent 2026-12-15; Peter ~3:40 PM ET: budget lifted, each run must fill a real gap).
# Gemini 3.5 Flash-Lite (OpenRouter google/gemini-3.5-flash-lite; Peter ~3:50 PM ET) on the full val cells + no case, then distinguished / hard
# negative. Usage and cost per call -> <run>/usage.jsonl (scripts/usage_logging_run.py). Refusals are recorded in
# errors.jsonl and never retried around. Log logs/central-fill-api2-20261215.log. Est. ~$13.30 total.
cd /home/ubuntu/benchbook-labs
export PYTHONPATH=code
say() { echo "$(date -u +%FT%TZ) $*" >> logs/central-fill-api2-20261215.log; }
D=results/pairs-v1/eval-val
run() { say "start $1"; .venv/bin/python scripts/usage_logging_run.py run --run $D/$1 --cells $2 --model gemini35fl --mode A \
  --scaffold v4 -k 4 --max-tokens 16000 --concurrency 16 $3 >> logs/eval-$1.log 2>&1 && say "done $1" || say "!! $1 failed"; }
run gemini35fl-v4-16k $D/cells-val-m48.json ""
run gemini35fl-v4-16k-gen2dist $D/cells-val-gen2dist.json --no-control
say "api fill done"
