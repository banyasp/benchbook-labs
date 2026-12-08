#!/usr/bin/env bash
# Full Luna data audit (2026-12-08, Claude): continue run pilot1 over all train/val SFT rows and served cases, then a
# pass-2 re-audit of the earliest batches with the final checklist, the code checks and the report. Budget caps per
# step; total expected ~$5 (M35 projection).
cd /home/ubuntu/benchbook-labs
export PYTHONPATH=code
say() { echo "$(date -u +%FT%TZ) $*"; }
say "sft_rows"; .venv/bin/python -m pipeline.audit run --run pilot1 --kind sft_rows --batches 200 --budget-usd 4 || say "!! sft_rows"
say "served_cases"; .venv/bin/python -m pipeline.audit run --run pilot1 --kind served_cases --batches 200 --budget-usd 3 || say "!! served"
say "pass2"; .venv/bin/python -m pipeline.audit run --run pilot1 --kind sft_rows --pass2 --batches 8 --budget-usd 1 || say "!! pass2"
.venv/bin/python -m pipeline.audit codecheck --run pilot1 || say "!! codecheck"
.venv/bin/python -m pipeline.audit report --run pilot1 && say "audit done"
