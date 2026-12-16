#!/usr/bin/env bash
# gen5 target regeneration 2026-12-16 (Claude subagent; Peter approved regenerating the SFT targets of the gen4 rows that
# the M69 back-flip repair changes, 2026-12-16). Writes only under results/sft/gen5/ (gen4 untouched). Needs the base
# Granite vLLM server on :8000 (bash code/inference/serve.sh, LORA unset). Three procedures in parallel, each as the
# generation that made those rows in gen4 (see code/pipeline/sft/gen5_assemble.py):
#   g1  gen1 family:      generate write (writer v2) + wv --follow -> generate assemble -> ground (v2, medium, 32k) -> ground_map
#   g2  distinguished/hardneg: gen2_cells strip --align on the repaired source cells -> g2cells -> generate write (v3) + wv
#   ng  random/lookalike: M48 check (kmap_check prompt, 2 samples) -> gen3_ng write -> gen3_ng wv (base Granite, on-policy)
# Stop: kill <pid>; pkill -f "results/sft/gen5". Every stage is resumable.
cd /home/ubuntu/benchbook-labs
export PYTHONPATH=code
L=logs/gen5-generate-20261216.log
say() { echo "$(date -u +%FT%TZ) $*" >> $L; }
G=results/sft/gen5
curl -sf -o /dev/null http://localhost:8000/v1/models || { say "!! base server not up"; exit 1; }
[ -f $G/g1/cells.json ] || { say "!! run gen5_assemble cells first"; exit 1; }
say "start"

g1() {
  .venv/bin/python -m pipeline.sft.generate write --run $G/g1 --workers 16 > logs/gen5-g1-write.log 2>&1 &
  local w=$!
  sleep 60
  .venv/bin/python -m pipeline.sft.generate wv --run $G/g1 --workers 8 --follow > logs/gen5-g1-wv.log 2>&1
  wait $w
  .venv/bin/python -m pipeline.sft.generate assemble --run $G/g1 > logs/gen5-g1-assemble.log 2>&1 || { say "!! g1 assemble"; return 1; }
  say "g1 wv+assemble done"
  mkdir -p $G/g1-ground
  .venv/bin/python - <<'EOF'
import json
rows = [json.loads(l) for l in open("results/sft/gen5/g1/sft.jsonl")]
json.dump([{"id": r["id"], "cell": r["cell"], "arm": r["arm"], "source": r["source"]} for r in rows],
          open("results/sft/gen5/g1-ground/selected.json", "w"), indent=1)
EOF
  .venv/bin/python -c "
import sys; sys.argv=['x']
from pathlib import Path
import pipeline.sft.ground as g
g.GEN1 = g.ROOT / 'results/sft/gen5/g1'
g.main(['run', '--out', 'results/sft/gen5/g1-ground', '--prompt', 'v2', '--effort', 'medium', '--max-tokens', '32000', '--workers', '16', '--budget', '10'])
" > logs/gen5-g1-ground.log 2>&1 || { say "!! g1 ground"; return 1; }
  .venv/bin/python -m pipeline.sft.ground_map --run $G/g1-ground --out $G/g1-ground/ground-map.jsonl > logs/gen5-g1-groundmap.log 2>&1
  say "g1 done"
}

g2() {
  .venv/bin/python -m pipeline.sft.gen2_cells strip --src $G/g2-src --out $G/g2-src/strip.jsonl --align --workers 16 \
      > logs/gen5-g2-strip.log 2>&1 || { say "!! g2 strip"; return 1; }
  .venv/bin/python -m pipeline.sft.gen5_assemble g2cells > logs/gen5-g2-cells.log 2>&1 || { say "!! g2 cells"; return 1; }
  .venv/bin/python -m pipeline.sft.generate write --run $G/g2 --workers 16 --writer v3 > logs/gen5-g2-write.log 2>&1 &
  local w=$!
  sleep 60
  .venv/bin/python -m pipeline.sft.generate wv --run $G/g2 --workers 8 --follow --writer v3 > logs/gen5-g2-wv.log 2>&1
  wait $w
  .venv/bin/python -m pipeline.sft.generate assemble --run $G/g2 --writer v3 > logs/gen5-g2-assemble.log 2>&1
  say "g2 done"
}

ng() {
  .venv/bin/python -m pipeline.sft.gen5_assemble m48 --workers 8 > logs/gen5-ng-m48.log 2>&1 || { say "!! ng m48"; return 1; }
  .venv/bin/python -m pipeline.sft.gen3_ng write --run $G/ng --workers 16 > logs/gen5-ng-write.log 2>&1 || { say "!! ng write"; return 1; }
  .venv/bin/python -m pipeline.sft.gen3_ng wv --run $G/ng --workers 8 > logs/gen5-ng-wv.log 2>&1 || { say "!! ng wv"; return 1; }
  say "ng done"
}

g1 & P1=$!
g2 & P2=$!
ng & P3=$!
wait $P1 $P2 $P3
say "gen5 generate done"
