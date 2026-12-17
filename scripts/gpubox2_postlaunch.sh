#!/usr/bin/env bash
# Post-launch fill for benchbook-gpubox-2 (Peter approved 2026-12-16 ~7 PM ET). Adapted from scripts/gpubox_postlaunch.sh.
# 1) waits for scripts/launch_gpubox2.sh to log SUCCESS (or EXISTS), then running + status checks ok, then SSH;
# 2) waits for /home/ubuntu/GPUBOX_READY on gpubox-1 (172.31.28.232), so gpubox-1's own sync is complete;
# 3) syncs FROM gpubox-1 (1000 MB/s volume; firo reads ~125 MB/s): an ssh-agent on firo holds the gpubox key, and
#    `ssh -A` to gpubox-1 runs rsync -aH pushing to gpubox-2 (the private key never leaves firo). Same set as gpubox-1:
#    ~/.local/share/uv/, the whole repo (venvs, gitignored config/.env; never printed), ~/.netrc,
#    ~/.cache/huggingface/, /data/hf/ (/data created with sudo, owned by ubuntu). Falls back to rsync from firo per
#    item if the forwarded push fails;
# 4) smoke: nvidia-smi 4 GPUs, torch+vllm device count, ls /data/hf; writes /home/ubuntu/GPUBOX_READY (ET) on gpubox-2.
# Starts no workloads. Never stops, terminates or modifies firo or gpubox-1 (gpubox-1 is only read from).
# Usage: nohup scripts/gpubox2_postlaunch.sh >> logs/launch-gpubox2-20261216.log 2>&1 &
set -u
export AWS_DEFAULT_REGION=us-east-1 AWS_PAGER=""
L=/home/ubuntu/benchbook-labs/logs/launch-gpubox2-20261216.log
SYNCLOG=/home/ubuntu/benchbook-labs/logs/gpubox2-sync-20261216.log
NAME=benchbook-gpubox-2
G1=172.31.28.232
KEY=/home/ubuntu/.ssh/id_ed25519_gpubox
SSHO=(-i "$KEY" -o StrictHostKeyChecking=accept-new -o ConnectTimeout=20 -o BatchMode=yes -o ServerAliveInterval=30)
ts() { TZ=America/New_York date '+%Y-%m-%d %H:%M:%S %Z'; }
log() { echo "[$(ts)] POST2 $*"; }

until grep -qE '\] (SUCCESS|EXISTS)' "$L"; do
  grep -qE '\] (NONRETRYABLE|DEADLINE|CAP) ' "$L" && { log "launcher ended without success; exiting"; exit 1; }
  sleep 30
done
id=$(aws ec2 describe-instances --filters "Name=tag:Name,Values=$NAME" Name=instance-state-name,Values=pending,running \
  --query 'Reservations[].Instances[].InstanceId' --output text | awk '{print $1}')
[[ -z "$id" || "$id" == None ]] && { log "no pending/running $NAME found; exiting"; exit 1; }
log "instance=$id; waiting for running + status ok"
aws ec2 wait instance-running --instance-ids "$id"
log "instance $id running"
until [[ "$(aws ec2 describe-instance-status --instance-ids "$id" \
          --query 'InstanceStatuses[0].[InstanceStatus.Status,SystemStatus.Status]' --output text)" == $'ok\tok' ]]; do
  sleep 30
done
aws ec2 describe-instances --instance-ids "$id" --query \
  'Reservations[0].Instances[0].[InstanceId,InstanceType,Placement.AvailabilityZone,PrivateIpAddress,PublicIpAddress,LaunchTime,State.Name]' \
  --output text | sed "s/^/[$(ts)] POST2 details: /"
ip=$(aws ec2 describe-instances --instance-ids "$id" --query 'Reservations[0].Instances[0].PrivateIpAddress' --output text)
log "status checks ok; ssh ubuntu@$ip"
R() { ssh "${SSHO[@]}" ubuntu@"$ip" "$@"; }
G() { ssh -A "${SSHO[@]}" ubuntu@"$G1" "$@"; }

ok=0
for i in $(seq 1 40); do
  if R 'hostname; nproc; df -h / | tail -1'; then ok=1; break; fi
  log "ssh attempt $i failed; retrying in 30 s"; sleep 30
done
(( ok )) || { log "SSH_FAILED after 40 attempts"; exit 1; }
log "ssh ok"
R 'mkdir -p /home/ubuntu/.local/share/uv /home/ubuntu/benchbook-labs /home/ubuntu/.cache && sudo mkdir -p /data/hf && sudo chown ubuntu:ubuntu /data /data/hf' \
  || log "remote mkdir failed"

log "waiting for GPUBOX_READY on gpubox-1"
until G 'test -f /home/ubuntu/GPUBOX_READY' 2>/dev/null; do sleep 60; done
log "gpubox-1 GPUBOX_READY present: $(G 'cat /home/ubuntu/GPUBOX_READY')"

eval "$(ssh-agent -s)" > /dev/null
trap 'ssh-agent -k > /dev/null 2>&1' EXIT
ssh-add "$KEY" 2>&1 | sed "s/^/[$(ts)] POST2 ssh-add: /"
# Pre-accept gpubox-2's host key on gpubox-1 and confirm forwarding works.
if G "ssh -o StrictHostKeyChecking=accept-new -o BatchMode=yes -o ConnectTimeout=20 ubuntu@$ip hostname"; then
  FWD=1; log "agent forwarding gpubox-1 -> gpubox-2 ok"
else
  FWD=0; log "agent forwarding FAILED; falling back to rsync from firo"
fi

sync_one() {  # src dest
  local t0=$SECONDS rc=1
  if (( FWD )); then
    log "SYNC start (from gpubox-1) $1 -> $2"
    G "rsync -aH --info=progress2 -e 'ssh -o StrictHostKeyChecking=accept-new -o BatchMode=yes -o ServerAliveInterval=30' '$1' 'ubuntu@$ip:$2'" >> "$SYNCLOG" 2>&1
    rc=$?
    log "SYNC end (from gpubox-1) $1 rc=$rc secs=$((SECONDS - t0))"
  fi
  if (( rc != 0 )); then
    t0=$SECONDS
    log "SYNC start (from firo, fallback) $1 -> $2"
    rsync -aH --info=progress2 -e "ssh ${SSHO[*]}" "$1" "ubuntu@$ip:$2" >> "$SYNCLOG" 2>&1
    rc=$?
    log "SYNC end (from firo) $1 rc=$rc secs=$((SECONDS - t0))"
  fi
  return $rc
}
fail=0
sync_one /home/ubuntu/.local/share/uv/ /home/ubuntu/.local/share/uv/ || fail=1
sync_one /home/ubuntu/benchbook-labs/ /home/ubuntu/benchbook-labs/ || fail=1
sync_one /home/ubuntu/.netrc /home/ubuntu/.netrc || fail=1
sync_one /home/ubuntu/.cache/huggingface/ /home/ubuntu/.cache/huggingface/ || fail=1
sync_one /data/hf/ /data/hf/ || fail=1
log "SYNC_DONE fail=$fail"

R 'set -x; nvidia-smi -L; nvidia-smi --query-gpu=name,memory.total --format=csv; df -h / /data;
   cd /home/ubuntu/benchbook-labs && git log -1 --oneline;
   timeout 900 .venv/bin/python -c "import torch, vllm; print(torch.cuda.device_count())"; ls /data/hf' 2>&1 \
  | sed "s/^/[smoke2] /"
smoke_rc=${PIPESTATUS[0]}
ngpu=$(R 'nvidia-smi -L | grep -c "^GPU"')
log "SMOKE_DONE remote_rc=$smoke_rc gpus=$ngpu"
if (( fail == 0 && smoke_rc == 0 )) && [[ "$ngpu" == 4 ]]; then
  now=$(ts)
  R "echo '$now' > /home/ubuntu/GPUBOX_READY && cat /home/ubuntu/GPUBOX_READY" | sed "s/^/[$(ts)] POST2 GPUBOX_READY: /"
  log "READY_WRITTEN"
else
  log "NOT_READY (sync fail=$fail smoke_rc=$smoke_rc gpus=$ngpu); GPUBOX_READY not written"
  exit 1
fi
