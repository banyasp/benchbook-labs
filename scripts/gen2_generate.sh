#!/usr/bin/env bash
# gen2 new-slice targets (2026-12-11, Claude; Peter approved gen2). Luna write (Bedrock) with Granite W+V (local base
# vLLM on :8000, must be up) following it, then the per-run assemble. Writer prompt v3.
cd /home/ubuntu/benchbook-labs
export PYTHONPATH=code
R=results/sft/gen2/new
.venv/bin/python -m pipeline.sft.generate write --run $R --workers 16 --writer v3 > logs/gen2-write.log 2>&1 &
W=$!
sleep 120
.venv/bin/python -m pipeline.sft.generate wv --run $R --workers 8 --follow --writer v3 > logs/gen2-wv.log 2>&1
wait $W
.venv/bin/python -m pipeline.sft.generate assemble --run $R --writer v3 > logs/gen2-assemble-new.log 2>&1
echo "gen2 generate done $(date -u +%FT%TZ)"
