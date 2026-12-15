#!/usr/bin/env bash
# M59 (2026-12-15, Claude subagent; Peter ~12:45 AM ET: extend the course fallback to replies that omit the option list,
# with an asterisk wherever those results appear): rescore every val run with allpairs-scoring-v5.1 (= v5 plus the
# LOOSENED omitted-list course fallback) and the secondary LLM YAML repair (--llm-repair; cached, never the default).
# A night-queue run (qwensft-*, sft-gen3s1-*) is rescored only after logs/night-queue-20261214.log says
# "eval done <run>"; runs already at v5.1 are skipped (so the script can be re-run as the queue finishes runs).
# Nothing on the test split. rescore_run copies samples.jsonl and details/ into each run's versions/ before writing.
cd /home/ubuntu/benchbook-labs
export PYTHONPATH=code BENCHBOOK_AWS_REGION=us-east-1 BENCHBOOK_AWS_ALLOW_INSTANCE_ROLE=1
Q=logs/night-queue-20261214.log
runs=$(for d in results/pairs-v1/eval-val/*/ results/pairs-v1/eval-val-rlready/*/; do
  d=${d%/}; n=$(basename $d)
  [ -f $d/samples.jsonl ] || continue
  case $n in qwensft*|sft-gen3s1*) grep -q "eval done $n\$" $Q || continue;; esac   # still being written
  .venv-evals/bin/python -c "import json,sys; rs=[json.loads(l) for l in open('$d/samples.jsonl') if l.strip()]; sys.exit(0 if rs and all(r.get('scoring',{}).get('version')=='allpairs-scoring-v5.1' and 'llm_repair' in r for r in rs) else 1)" && continue
  echo $d; done)
echo "$(date -u +%FT%TZ) start: $(echo $runs | wc -w) runs" >> logs/rescore-v51.log
echo "$runs" | xargs -P ${P:-8} -I{} bash -c 'n=$(echo {} | tr / _); \
  nice -n 10 .venv-evals/bin/python -m eval.allpairs rescore --llm-repair --run {} > logs/rescore-v51-$n.log 2>&1 \
  && echo "$(date -u +%FT%TZ) done {}" >> logs/rescore-v51.log || echo "$(date -u +%FT%TZ) FAILED {}" >> logs/rescore-v51.log'
echo "$(date -u +%FT%TZ) all done" >> logs/rescore-v51.log
