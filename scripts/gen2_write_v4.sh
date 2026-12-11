#!/usr/bin/env bash
# gen2: resume the Luna write stage with writer prompt v4 (v3 + "never remark on how many conditions the case lists";
# R110). Cells already written with v3 keep their v3 text (recorded per row by write.jsonl order/ts; v3 rows have ts before 2026-12-11T05:51Z).
cd /home/ubuntu/benchbook-labs
export PYTHONPATH=code
.venv/bin/python -m pipeline.sft.generate write --run results/sft/gen2/new --workers 16 --writer v4
