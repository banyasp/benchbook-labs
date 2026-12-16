#!/usr/bin/env bash
# gen5 r69b delta 2026-12-16 (Claude subagent; coordinator ~4:30 PM ET: move gen5's train cells from .r69 to .r69b as a
# delta). Regenerates only the rows whose live X1 / served case differs between r69 and r69b (pipeline.sft.gen5_assemble
# delta-r69b -> results/sft/gen5/delta/), each by its gen4 procedure. Needs base Granite on :8000. Writes only
# results/sft/gen5/delta/. Resumable.
cd /home/ubuntu/benchbook-labs
export PYTHONPATH=code
L=logs/gen5-delta-20261216.log
say() { echo "$(date -u +%FT%TZ) $*" >> $L; }
G=results/sft/gen5/delta
curl -sf -o /dev/null http://localhost:8000/v1/models || { say "!! base server not up"; exit 1; }
say start
gw() {  # $1 dir, $2 writer
  .venv/bin/python -m pipeline.sft.generate write --run $G/$1 --workers 16 --writer $2 > logs/gen5-delta-$1-write.log 2>&1
  .venv/bin/python -m pipeline.sft.generate wv --run $G/$1 --workers 16 --writer $2 > logs/gen5-delta-$1-wv.log 2>&1
  .venv/bin/python -m pipeline.sft.gen5_assemble run-assemble --base delta --proc $1 > logs/gen5-delta-$1-assemble.log 2>&1
  say "$1 write+wv+assemble done"
}
g1() {
  gw g1 v2
  mkdir -p $G/g1-ground
  .venv/bin/python -c "
import json
rows=[json.loads(l) for l in open('$G/g1/sft.jsonl')]
json.dump([{'id':r['id'],'cell':r['cell'],'arm':r['arm'],'source':r['source']} for r in rows], open('$G/g1-ground/selected.json','w'), indent=1)"
  .venv/bin/python -c "
import pipeline.sft.ground as g
g.GEN1 = g.ROOT / '$G/g1'
g.main(['run', '--out', '$G/g1-ground', '--prompt', 'v2', '--effort', 'medium', '--max-tokens', '32000', '--workers', '16', '--budget', '5'])
" > logs/gen5-delta-g1-ground.log 2>&1
  .venv/bin/python -m pipeline.sft.ground_map --run $G/g1-ground --out $G/g1-ground/ground-map.jsonl > logs/gen5-delta-g1-groundmap.log 2>&1
  say "g1 done"
}
ng() {
  .venv/bin/python -m pipeline.sft.gen5_assemble m48 --base delta --workers 8 > logs/gen5-delta-ng-m48.log 2>&1 || { say "!! ng m48"; return 1; }
  .venv/bin/python -m pipeline.sft.gen3_ng write --run $G/ng --workers 16 > logs/gen5-delta-ng-write.log 2>&1
  .venv/bin/python -m pipeline.sft.gen3_ng wv --run $G/ng --workers 8 > logs/gen5-delta-ng-wv.log 2>&1
  say "ng done"
}
g1 & P1=$!
(gw g2 v3) & P2=$!
(gw rc v2) & P3=$!
ng & P4=$!
wait $P1 $P2 $P3 $P4
say "delta done"
