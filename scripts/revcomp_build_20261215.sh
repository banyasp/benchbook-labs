#!/usr/bin/env bash
# Revised compositions v1 full build (2026-12-15, Claude subagent; Peter's decisions 2026-12-14 ~11 PM ET).
# Prompts frozen after the train pilot (results/revcomp/v1/frozen-prompts.txt). Bedrock only (Luna writer/gates, Terra gate 4).
# val and train first (val feeds the eval, train feeds gen4 SFT), then test (built with the frozen prompts; never run or read).
cd /home/ubuntu/benchbook-labs
export BENCHBOOK_AWS_REGION=us-east-1 BENCHBOOK_AWS_ALLOW_INSTANCE_ROLE=1 PYTHONPATH=code
say() { echo "$(date -u +%FT%TZ) $*" >> logs/revcomp-build.log; }
RC=".venv-evals/bin/python -m pipeline.datasets.revised_comp"
say "start"
( $RC cprime --split val --workers 12 > logs/revcomp-cprime-val.log 2>&1; say "cprime val done";
  $RC compose --split val --workers 12 > logs/revcomp-compose-val.log 2>&1; say "compose val done";
  $RC cells --split val > logs/revcomp-cells-val.log 2>&1; say "cells val done" ) &
( $RC cprime --split train --workers 16 > logs/revcomp-cprime-train.log 2>&1; say "cprime train done";
  $RC compose --split train --workers 16 > logs/revcomp-compose-train.log 2>&1; say "compose train done";
  $RC cells --split train > logs/revcomp-cells-train.log 2>&1; say "cells train done" ) &
wait
say "val+train done; test start"
$RC cprime --split test --workers 20 > logs/revcomp-cprime-test.log 2>&1; say "cprime test done"
$RC compose --split test --workers 20 > logs/revcomp-compose-test.log 2>&1; say "compose test done"
$RC cells --split test > logs/revcomp-cells-test.log 2>&1; say "cells test done"
say "BUILD-DONE"
