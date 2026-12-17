#!/usr/bin/env bash
# Make sure a model's weights are really on a box before a job serves or trains it (main 2026-12-16 ~8:45 PM ET: Llama's
# snapshot links resolved into /data/hf/hub/blobs/<xx>/, a shared store the box sync never copied, and vLLM died at start).
#   bash scripts/orchestrator/ensure_model.sh <box ip> <hf model id>      [HUB=/data/hf/hub] [MIN_BYTES=1000000000]
# Check (on the box): the snapshot folder (refs/main, else the only one) exists, has no dangling links, and du -L of it
# is >= MIN_BYTES. huggingface_hub snapshot_download(local_files_only=True) is reported as a diagnostic only: it raises
# IncompleteSnapshotError for the real Llama 3.1 on firo, whose weights are complete (the repo's original/*.pth files
# were never downloaded), so it cannot be the gate (main's "or"). If any check fails: check firo's own copy the same way, then
# rsync -aR the model's cache folder (links kept) plus every resolved real file outside it (e.g. hub/blobs/<xx>/<sha>)
# from firo to the box, and check again. Exit 0 = weights present; non-zero = not (the job must not start).
set -uo pipefail
IP=${1:?box ip}; M=${2:?hf model id}
HUB=${HUB:-/data/hf/hub}; MIN_BYTES=${MIN_BYTES:-1000000000}
MAIN=/home/ubuntu/benchbook-labs; KEY=~/.ssh/id_ed25519_gpubox
S="ssh -i $KEY -o StrictHostKeyChecking=accept-new -o ConnectTimeout=20 -o BatchMode=yes ubuntu@$IP"
MD=$HUB/models--${M//\//--}
say() { echo "$(TZ=America/New_York date '+%F %T %Z') [ensure_model $M] $*"; }
# one check, run on a host: prints "ok <bytes>" or "bad <reason>"
CHECK="
python=$MAIN/.venv/bin/python; [ -x \$python ] || python=python3
md='$MD'; [ -d \$md/snapshots ] || { echo 'bad no snapshots folder'; exit 0; }
rev=\$(cat \$md/refs/main 2>/dev/null); snap=\$md/snapshots/\$rev
[ -n \"\$rev\" ] && [ -d \"\$snap\" ] || snap=\$(ls -d \$md/snapshots/*/ 2>/dev/null | head -1)
[ -d \"\$snap\" ] || { echo 'bad no snapshot dir'; exit 0; }
hf=\$(\$python -c \"import sys
from huggingface_hub import snapshot_download
try:
    snapshot_download(sys.argv[1], cache_dir=sys.argv[2], local_files_only=True); print('resolves')
except Exception as e:
    print(type(e).__name__)\" '$M' '$HUB' 2>/dev/null | tail -1)
d=\$(find -L \"\$snap\" -type l | head -3 | tr '\n' ' '); [ -z \"\$d\" ] || { echo \"bad dangling links: \$d (snapshot_download: \$hf)\"; exit 0; }
b=\$(du -sLb \"\$snap\" | cut -f1); [ \"\$b\" -ge $MIN_BYTES ] || { echo \"bad du -L \$b bytes < $MIN_BYTES (snapshot_download: \$hf)\"; exit 0; }
echo \"ok \$b bytes, no dangling links (snapshot_download: \$hf)\""
r=$($S "$CHECK" 2>&1 | tail -1)
case "$r" in ok*) say "present on $IP: ${r#ok }"; exit 0 ;; esac
say "NOT usable on $IP: $r; syncing from firo"
l=$(bash -c "$CHECK" 2>&1 | tail -1)
case "$l" in ok*) ;; *) say "!! firo's own copy is not usable either: $l"; exit 97 ;; esac
LIST=$(mktemp); trap 'rm -f $LIST' EXIT
echo "${MD#/}" > $LIST
find "$MD/snapshots" -type l -o -type f | while read -r f; do
  t=$(readlink -f "$f"); case "$t" in "$MD"/*) ;; *) echo "${t#/}" ;; esac
done | sort -u >> $LIST
say "rsync -aR $(($(wc -l < $LIST) - 1)) resolved files outside the model folder + the folder"
rsync -aRO --files-from=$LIST -r -e "ssh -i $KEY" / ubuntu@$IP:/; rc=$?
[ $rc = 0 ] || say "rsync rc=$rc (e.g. 23 = attributes of an implied parent dir); the check below decides"
r=$($S "$CHECK" 2>&1 | tail -1)
case "$r" in ok*) say "synced; present on $IP: ${r#ok }"; exit 0 ;; esac
say "!! still not usable on $IP after sync: $r"; exit 99
