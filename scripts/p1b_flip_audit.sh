#!/usr/bin/env bash
# P1b (2026-12-08, Claude): local-panel audit of all train/val flip golds (989 pairs, 1,978 items), one panel model at a
# time on this GPU (or GPU=$GPU / PORT=$PORT on a multi-GPU box when serve_compare.sh supports them). Free (local).
# Run after `python -m pipeline.ops.p1b_flip_audit build`. Then: python -m pipeline.ops.p1b_flip_audit report
cd /home/ubuntu/benchbook-labs
export PYTHONPATH=code
say() { echo "$(date -u +%FT%TZ) $*"; }
up() { for i in $(seq 1 120); do curl -sf -o /dev/null http://localhost:8000/v1/models && return 0; sleep 10; done; return 1; }
for key in qwen35:qwen3.5-9b gemma4:gemma-4-12b-it ministral3:ministral-3-14b-reasoning; do
  k=${key%%:*}; name=${key#*:}
  bash code/inference/serve_compare.sh --stop >/dev/null 2>&1; bash code/inference/serve.sh --stop >/dev/null 2>&1; sleep 15
  bash code/inference/serve_compare.sh $k && up && say "server up: $name" || { say "!! $name server failed"; continue; }
  .venv/bin/python -m pipeline.ops.panel_pilot run --items items-p1b.jsonl --solver $name --base-url http://localhost:8000/v1 --workers 32 >> logs/p1b-$name.log 2>&1 \
    && say "done P1b $name" || say "!! P1b $name failed"
done
bash code/inference/serve_compare.sh --stop >/dev/null 2>&1
.venv/bin/python -m pipeline.ops.p1b_flip_audit report > /dev/null && say "P1b report: results/panel-pilot/m33/p1b-report.md"
