#!/usr/bin/env bash
# gen3 not_governed rows (2026-12-12, Claude; Peter: proceed, non-destructively). Writes only results/sft/gen3-ng/.
set -uo pipefail
cd "$(dirname "$0")/.."
export PYTHONPATH=code
echo "$(date -u +%FT%TZ) write start"
.venv/bin/python -m pipeline.sft.gen3_ng write --workers 16
echo "$(date -u +%FT%TZ) write done; wv start (policy = base Granite, v4 no-case prompt)"
.venv/bin/python -m pipeline.sft.gen3_ng wv --workers 8
echo "$(date -u +%FT%TZ) wv done; assemble"
.venv/bin/python -m pipeline.sft.gen3_ng assemble --workers 8
echo "$(date -u +%FT%TZ) gen3-ng done"
