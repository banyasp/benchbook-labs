#!/usr/bin/env bash
# The served_cases sweep and pass 2 that audit_full_20261208.sh skipped: its --budget-usd values were meant per stage
# but the audit compares them with the run's CUMULATIVE spend ($4.00 after sft_rows). Budgets here are cumulative.
cd /home/ubuntu/benchbook-labs
export PYTHONPATH=code
say() { echo "$(date -u +%FT%TZ) $*"; }
say "served_cases"; .venv/bin/python -m pipeline.audit run --run pilot1 --kind served_cases --batches 200 --budget-usd 6.5 || say "!! served"
say "pass2"; .venv/bin/python -m pipeline.audit run --run pilot1 --kind sft_rows --pass2 --batches 8 --budget-usd 7.0 || say "!! pass2"
.venv/bin/python -m pipeline.audit codecheck --run pilot1 || say "!! codecheck"
.venv/bin/python -m pipeline.audit report --run pilot1 && say "audit done"
