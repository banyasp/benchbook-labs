#!/usr/bin/env bash
# Pre-stop sync gate (Claude, GPU-queue endgame subagent, 2026-12-18 ~12:30 AM ET; Peter's requirement via main: before
# the daemon stops a box, every result we need must be on firo, because a stopped box may not restart for hours).
# Called by orchestrator.py (idle_boxes) in the background, once per idle period, before `aws ec2 stop-instances`.
#
#   bash scripts/orchestrator/prestop_sync.sh <box name> [--dry-run]
#
# Pulls box -> firo with rsync -a --ignore-existing (never overwrites or deletes anything on firo), nice + ionice on
# both ends, these trees of the box's two repo copies (a tree missing on the box is skipped):
#   box:/home/ubuntu/benchbook-labs/{results,logs}/  -> firo /home/ubuntu/benchbook-labs/{results,logs}/
#   box:/home/ubuntu/benchbook-gpuq/{results,logs}/  -> firo /home/ubuntu/benchbook-labs/{results,logs}/
#     (same mapping train_on_box.sh uses: $WT/$OUT -> $MAIN/$OUT; results/ covers results/sft/run-* with every
#     checkpoint and results/capability/)
# code/, scripts/, config/, data/ and model caches are never pulled (only results/ and logs/ are). Excluded inside those
# trees: the box-local judge cache (results/judge_cache.sqlite*, as serve_and_run_local.sh's pull-back), __pycache__,
# Inspect's in-flight temp files (.inspect_tmp_*).
# Steps: (1) dry-run size check: refuses (exit 3) if the pull would leave < MIN_FREE_GB (default 30) free on firo;
# (2) the pull; (3) verify: the same rsync with -n --itemize-changes must list nothing to receive or create
# (lines starting with > c h). Exit 0 only if all three pass; the orchestrator stops the box only on exit 0.
# --dry-run: steps 1 and 3 only (read-only on both ends; used for tests).
set -uo pipefail
MAIN=/home/ubuntu/benchbook-labs; cd $MAIN
B=${1:?box name}; DRY=${2:-}
IP=$(python3 -c "import json,sys; print(json.load(open('docs/ops/boxes.json'))[sys.argv[1]]['ip'])" "$B") || exit 2
KEY=~/.ssh/id_ed25519_gpubox
SO="-i $KEY -o StrictHostKeyChecking=accept-new -o ConnectTimeout=20 -o BatchMode=yes -o ServerAliveInterval=30"
MIN_FREE_GB=${MIN_FREE_GB:-30}
say() { echo "$(TZ=America/New_York date '+%F %T %Z') prestop-sync $B: $*"; }
R() { nice -n 10 ionice -c3 rsync -a --ignore-existing --rsync-path="nice -n 10 ionice -c3 rsync" -e "ssh $SO" \
        --exclude 'judge_cache.sqlite*' --exclude __pycache__ --exclude '.inspect_tmp_*' "$@"; }
PAIRS=""
for src in benchbook-labs benchbook-gpuq; do
  for t in results logs; do
    if ssh $SO ubuntu@$IP "test -d /home/ubuntu/$src/$t"; then PAIRS="$PAIRS /home/ubuntu/$src/$t/:$MAIN/$t/"
    else rc=$?; [ $rc = 255 ] && { say "!! ssh failed (rc 255)"; exit 255; }; fi
  done
done
say "trees:$PAIRS"
# (1) size check
need=0
for p in $PAIRS; do
  s=${p%%:*}; d=${p#*:}
  out=$(R -n --stats ubuntu@$IP:$s $d) || { rc=$?; say "!! size dry-run rc $rc for $s"; exit $rc; }
  b=$(echo "$out" | sed -n 's/^Total transferred file size: \([0-9,]*\) bytes.*/\1/p' | tr -d ,)
  n=$(echo "$out" | sed -n 's/^Number of regular files transferred: \([0-9,]*\).*/\1/p' | tr -d ,)
  say "to pull from $s: ${n:-0} files, ${b:-0} bytes"; need=$((need + ${b:-0}))
done
free=$(df -B1 --output=avail $MAIN | tail -1)
if [ $((free - need)) -lt $((MIN_FREE_GB * 1024 * 1024 * 1024)) ]; then
  say "!! pull of $need bytes would leave < ${MIN_FREE_GB} GB free on firo ($free bytes free): not pulling"; exit 3; fi
# (2) pull
if [ "$DRY" != --dry-run ]; then
  for p in $PAIRS; do
    s=${p%%:*}; d=${p#*:}
    t0=$(date +%s); R ubuntu@$IP:$s $d; rc=$?
    say "pull $s -> $d rc $rc ($(( $(date +%s) - t0 )) s)"; [ $rc = 0 ] || exit $rc
  done
fi
# (3) verify
left=0
for p in $PAIRS; do
  s=${p%%:*}; d=${p#*:}
  out=$(R -n --itemize-changes ubuntu@$IP:$s $d) || { rc=$?; say "!! verify rc $rc for $s"; exit $rc; }
  k=$(echo "$out" | grep -cE '^[>ch]')
  say "verify $s: $k item(s) left to pull"; [ "$k" = 0 ] || { echo "$out" | grep -E '^[>ch]' | head -20; left=$((left + k)); }
done
[ $left = 0 ] || { say "!! verify: $left item(s) left"; exit 4; }
say "clean${DRY:+ (dry-run: nothing pulled)}"
exit 0
