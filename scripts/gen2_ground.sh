#!/usr/bin/env bash
# gen2 grounding rewrite over all 2,210 gen1 rows (2026-12-11, Claude; pilot M38: v2 prompt, medium effort, 32k cap,
# ~$0.006/row). Acceptance: check_reply, structure identical, quotes verified, supports gold, no decisive/touched/via id
# dropped; same_argument logged only; flip rows the grounder judges not established keep the original (flagged).
cd /home/ubuntu/benchbook-labs
export PYTHONPATH=code
.venv/bin/python -m pipeline.sft.ground run --out results/sft/gen2/ground-full --prompt v2 --effort medium \
    --max-tokens 32000 --workers 16 --budget 25
