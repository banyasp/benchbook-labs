#!/usr/bin/env bash
# M74 follow-up: op-level precision test (training.bench_qwen_kernels gdnop) on gpubox-1 GPU 3, after
# scripts/qwen_kernels_gpubox.sh finishes. Claude subagent, 2026-12-16.
set -uo pipefail
IP=172.31.28.232; KEY=~/.ssh/id_ed25519_gpubox; R=/home/ubuntu/benchbook-labs; OUT=results/bench/qwen-kernels-20261216
SSH="ssh -o BatchMode=yes -i $KEY ubuntu@$IP"
log() { echo "[$(TZ=America/New_York date '+%Y-%m-%d %H:%M:%S %Z')] $*"; }
until grep -q "DONE; results" $R/logs/qwen-kernels-gpubox-20261216.log; do sleep 30; done
rsync -a -e "ssh -i $KEY" $R/code/training/bench_qwen_kernels.py ubuntu@$IP:$R/code/training/
used=$($SSH "nvidia-smi -i 3 --query-gpu=memory.used --format=csv,noheader,nounits" | tr -d ' ')
[ "${used:-99999}" -gt 2048 ] && { log "GPU 3 busy ($used MiB); gdnop not run"; exit 1; }
log "start gdnop"
$SSH "cd $R && HF_HOME=/data/hf HF_HUB_OFFLINE=1 CUDA_VISIBLE_DEVICES=3 PYTHONPATH=code .venv-qwen/bin/python -m training.bench_qwen_kernels gdnop --out $OUT/gdnop.json > $OUT/gdnop.log 2>&1"
log "end gdnop rc=$?"
rsync -a -e "ssh -i $KEY" ubuntu@$IP:$R/$OUT/gdnop.json ubuntu@$IP:$R/$OUT/gdnop.log $R/$OUT/ 2>/dev/null || rsync -a -e "ssh -i $KEY" "ubuntu@$IP:$R/$OUT/gdnop.*" $R/$OUT/
log "gdnop DONE"
