#!/usr/bin/env bash
# M57 (2026-12-15, Claude subagent; Peter approved 2026-12-14): rescore every val run with allpairs-scoring-v5
# (R122 label-order judge cache, eval lint, course fallback for unparsed option lists, p >= 0.9) plus the SECONDARY
# LLM YAML repair score (--llm-repair; reported scores never use it). Skips the night queue's qwensft-* and
# sft-gen3s1-* runs (still being produced) and anything on the test split. P runs at a time (default 4; run with
# P=10 on 2026-12-15: the rescore is network-bound); runs already rescored with --llm-repair are skipped. Logs in logs/.
# rescore_run copies samples.jsonl and details/ into each run's versions/ before writing.
cd /home/ubuntu/benchbook-labs
export PYTHONPATH=code BENCHBOOK_AWS_REGION=us-east-1 BENCHBOOK_AWS_ALLOW_INSTANCE_ROLE=1
runs=$(for d in results/pairs-v1/eval-val/*/ results/pairs-v1/eval-val-rlready/*/; do
  d=${d%/}; n=$(basename $d)
  [ -f $d/samples.jsonl ] || continue
  case $n in qwensft*|sft-gen3s1*|grok*) continue;; esac   # being written by the night queue / main session
  # already rescored with the secondary LLM repair (a restart): skip
  .venv-evals/bin/python -c "import json,sys; rs=[json.loads(l) for l in open('$d/samples.jsonl') if l.strip()]; sys.exit(0 if rs and all(r.get('scoring',{}).get('version')=='allpairs-scoring-v5' and 'llm_repair' in r for r in rs) else 1)" && continue
  echo $d; done)
echo "$runs" | xargs -P ${P:-4} -I{} bash -c 'n=$(echo {} | tr / _); \
  .venv-evals/bin/python -m eval.allpairs rescore --llm-repair --run {} > logs/rescore-r122-$n.log 2>&1 \
  && echo "$(date -u +%FT%TZ) done {}" >> logs/rescore-r122.log || echo "$(date -u +%FT%TZ) FAILED {}" >> logs/rescore-r122.log'
echo "$(date -u +%FT%TZ) all done" >> logs/rescore-r122.log
