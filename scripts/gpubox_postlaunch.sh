#!/usr/bin/env bash
# v2 (coordinator, 2026-12-16 ~6:15 PM ET): the gpubox now boots from firo's base AMI, so after launch this
# 1) waits for scripts/launch_gpubox.sh to log SUCCESS (or EXISTS), then for running + status checks ok;
# 2) waits for SSH (key authorized by scripts/gpubox/user-data.sh);
# 3) pushes from firo with rsync -aH: ~/.local/share/uv/, the whole repo (venvs and gitignored key files included;
#    contents never printed), ~/.netrc and ~/.cache/huggingface/ if present, /data/hf/ (creates /data, owned by ubuntu);
# 4) smoke test: nvidia-smi, torch+vllm device count, ls /data/hf;
# 5) if sync and smoke both pass, writes /home/ubuntu/GPUBOX_READY (ET time) on the NEW box.
# Starts no workloads. Never stops or terminates anything.
# Usage: nohup scripts/gpubox_postlaunch.sh >> logs/launch-gpubox-20261216.log 2>&1 &
set -u
export AWS_DEFAULT_REGION=us-east-1 AWS_PAGER=""
L=${1:-/home/ubuntu/benchbook-labs/logs/launch-gpubox-20261216.log}
SYNCLOG=/home/ubuntu/benchbook-labs/logs/gpubox-sync-20261216.log
KEY=/home/ubuntu/.ssh/id_ed25519_gpubox
SSHO=(-i "$KEY" -o StrictHostKeyChecking=accept-new -o ConnectTimeout=20 -o BatchMode=yes -o ServerAliveInterval=30)
ts() { TZ=America/New_York date '+%Y-%m-%d %H:%M:%S %Z'; }
log() { echo "[$(ts)] POST $*"; }

until grep -qE '\] (SUCCESS|EXISTS)' "$L"; do
  grep -qE '\] (NONRETRYABLE|IMAGE_FAILED|DEADLINE)' "$L" && { log "launcher ended without success; exiting"; exit 1; }
  sleep 30
done
id=$(aws ec2 describe-instances \
  --filters Name=tag:benchbook,Values=gpubox Name=instance-state-name,Values=pending,running \
  --query 'Reservations[].Instances[].InstanceId' --output text | awk '{print $1}')
log "instance=$id; waiting for running + status ok"
aws ec2 wait instance-running --instance-ids "$id"
log "instance $id running"
until [[ "$(aws ec2 describe-instance-status --instance-ids "$id" \
          --query 'InstanceStatuses[0].[InstanceStatus.Status,SystemStatus.Status]' --output text)" == $'ok\tok' ]]; do
  sleep 30
done
aws ec2 describe-instances --instance-ids "$id" --query \
  'Reservations[0].Instances[0].[InstanceId,InstanceType,Placement.AvailabilityZone,PrivateIpAddress,PublicIpAddress,LaunchTime,State.Name]' \
  --output text | sed "s/^/[$(ts)] POST details: /"
ip=$(aws ec2 describe-instances --instance-ids "$id" --query 'Reservations[0].Instances[0].PrivateIpAddress' --output text)
log "status checks ok; ssh ubuntu@$ip"
R() { ssh "${SSHO[@]}" ubuntu@"$ip" "$@"; }

ok=0
for i in $(seq 1 40); do
  if R 'hostname; nproc; df -h / | tail -1'; then ok=1; break; fi
  log "ssh attempt $i failed; retrying in 30 s"; sleep 30
done
(( ok )) || { log "SSH_FAILED after 40 attempts"; exit 1; }
log "ssh ok"

RS=(rsync -aH --info=progress2 -e "ssh ${SSHO[*]}")
sync_one() {  # src dest
  log "SYNC start $1 -> $2"
  local t0=$SECONDS
  "${RS[@]}" "$1" "ubuntu@$ip:$2" >> "$SYNCLOG" 2>&1
  local rc=$?
  log "SYNC end $1 rc=$rc secs=$((SECONDS - t0))"
  return $rc
}
fail=0
R 'mkdir -p /home/ubuntu/.local/share/uv /home/ubuntu/benchbook-labs /home/ubuntu/.cache && sudo mkdir -p /data/hf && sudo chown ubuntu:ubuntu /data /data/hf' \
  || { log "remote mkdir failed"; fail=1; }
sync_one /home/ubuntu/.local/share/uv/ /home/ubuntu/.local/share/uv/ || fail=1
sync_one /home/ubuntu/benchbook-labs/ /home/ubuntu/benchbook-labs/ || fail=1
[[ -f /home/ubuntu/.netrc ]] && { sync_one /home/ubuntu/.netrc /home/ubuntu/.netrc || fail=1; }
[[ -d /home/ubuntu/.cache/huggingface ]] && { sync_one /home/ubuntu/.cache/huggingface/ /home/ubuntu/.cache/huggingface/ || fail=1; }
sync_one /data/hf/ /data/hf/ || fail=1
log "SYNC_DONE fail=$fail"

R 'set -x; nvidia-smi -L; nvidia-smi --query-gpu=name,memory.total --format=csv; df -h / /data;
   cd /home/ubuntu/benchbook-labs && git log -1 --oneline;
   timeout 900 .venv/bin/python -c "import torch, vllm; print(torch.cuda.device_count())"; ls /data/hf' 2>&1 \
  | sed "s/^/[smoke] /"
smoke_rc=${PIPESTATUS[0]}
ngpu=$(R 'nvidia-smi -L | grep -c "^GPU"')
log "SMOKE_DONE remote_rc=$smoke_rc gpus=$ngpu"
if (( fail == 0 && smoke_rc == 0 )) && [[ "$ngpu" == 4 ]]; then
  now=$(ts)
  R "echo '$now' > /home/ubuntu/GPUBOX_READY && cat /home/ubuntu/GPUBOX_READY" | sed "s/^/[$(ts)] POST GPUBOX_READY: /"
  log "READY_WRITTEN"
else
  log "NOT_READY (sync fail=$fail smoke_rc=$smoke_rc gpus=$ngpu); GPUBOX_READY not written"
  exit 1
fi
