#!/usr/bin/env bash
# Pull API run dirs back from a gpubox to the same path on firo (M83 move), one way, every 120 s, until each run has
# its .box-done marker on the box; then one final pull. Also pulls the box's provenance file into
# results/provenance-api-<box hostname>.jsonl (read by bench.costs as results/**/provenance*.jsonl).
#   nohup bash scripts/api_box_sync.sh <box name> <run dir> ... >> logs/api-box-sync-<box>.log 2>&1 &
set -uo pipefail
cd /home/ubuntu/benchbook-labs
box=$1; shift
K=~/.ssh/id_ed25519_gpubox; W=/home/ubuntu/benchbook-api
IP=$(bash scripts/box_ip.sh $box) || { echo "!! $box not running"; exit 90; }
ts() { TZ=America/New_York date '+%a %Y-%m-%d %I:%M:%S %p ET'; }
pull() {
  for r in "$@"; do
    mkdir -p $r
    rsync -a -e "ssh -i $K -o BatchMode=yes" ubuntu@$IP:$W/$r/ $r/ || echo "$(ts) !! rsync $r"
  done
  rsync -a -e "ssh -i $K -o BatchMode=yes" "ubuntu@$IP:$W/results/provenance-api-*.jsonl" results/ 2>/dev/null || true
}
while true; do
  pull "$@"
  left=0
  for r in "$@"; do ssh -i $K -o BatchMode=yes ubuntu@$IP "test -f $W/$r/.box-done" || left=$((left + 1)); done
  echo "$(ts) pulled $# runs from $box; $left not done"
  [ $left = 0 ] && { pull "$@"; echo "$(ts) all done; final pull"; exit 0; }
  sleep 120
done
