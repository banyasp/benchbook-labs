#!/usr/bin/env bash
# Removes this job's GPU claim files on gpubox-1 (/home/ubuntu/GPU_CLAIMS/gpu0, gpu1) when scripts/box_r69h_gpubox.sh
# logs the release of each GPU, or when that script exits (M76; Claude subagent, 2026-12-16). Separate process so the
# running script is never edited.
LOG=/home/ubuntu/benchbook-labs/logs/box-r69h-20261216.log; PID=${1:?pid of box_r69h_gpubox.sh}
S="ssh -i /home/ubuntu/.ssh/id_ed25519_gpubox -o BatchMode=yes -o ConnectTimeout=20 ubuntu@172.31.28.232"
g0=0
while :; do
  if [ $g0 = 0 ] && grep -q "GPU 0 released" $LOG; then
    $S "rm -f /home/ubuntu/GPU_CLAIMS/gpu0" && g0=1 && echo "$(TZ=America/New_York date '+%F %T %Z') claim gpu0 removed" >> $LOG
  fi
  if grep -q "all done; GPU 1 released" $LOG || ! kill -0 $PID 2>/dev/null; then
    $S "rm -f /home/ubuntu/GPU_CLAIMS/gpu1 $( [ $g0 = 0 ] && ! kill -0 $PID 2>/dev/null && echo /home/ubuntu/GPU_CLAIMS/gpu0)" \
      && echo "$(TZ=America/New_York date '+%F %T %Z') claim gpu1 removed (script ended or released)" >> $LOG
    exit 0
  fi
  sleep 30
done
