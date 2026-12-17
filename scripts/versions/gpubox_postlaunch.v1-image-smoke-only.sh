#!/usr/bin/env bash
# After scripts/launch_gpubox.sh logs SUCCESS: wait for the gpubox to be running with status checks ok, then run
# the read-only smoke test over SSH (nvidia-smi, df -h, repo present, torch device count, /data/hf). Starts no
# workloads and edits nothing on the box. Usage:
#   nohup scripts/gpubox_postlaunch.sh >> logs/launch-gpubox-20261216.log 2>&1 &
set -u
export AWS_DEFAULT_REGION=us-east-1 AWS_PAGER=""
L=${1:-/home/ubuntu/benchbook-labs/logs/launch-gpubox-20261216.log}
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
until [[ "$(aws ec2 describe-instance-status --instance-ids "$id" \
          --query 'InstanceStatuses[0].[InstanceStatus.Status,SystemStatus.Status]' --output text)" == $'ok\tok' ]]; do
  sleep 30
done
aws ec2 describe-instances --instance-ids "$id" --query \
  'Reservations[0].Instances[0].[InstanceId,InstanceType,Placement.AvailabilityZone,PrivateIpAddress,PublicIpAddress,LaunchTime,State.Name]' \
  --output text | sed "s/^/[$(ts)] POST details: /"
ip=$(aws ec2 describe-instances --instance-ids "$id" --query 'Reservations[0].Instances[0].PrivateIpAddress' --output text)
log "status checks ok; ssh ubuntu@$ip"
for i in $(seq 1 40); do
  timeout 900 ssh -i ~/.ssh/id_ed25519_gpubox -o StrictHostKeyChecking=accept-new -o ConnectTimeout=20 \
    -o BatchMode=yes ubuntu@"$ip" 'set -x; hostname; nvidia-smi -L; nvidia-smi --query-gpu=name,memory.total --format=csv;
      df -h / /data 2>&1; ls -d /home/ubuntu/benchbook-labs && git -C /home/ubuntu/benchbook-labs log -1 --oneline;
      cd /home/ubuntu/benchbook-labs && timeout 600 .venv/bin/python -c "import torch;print(torch.cuda.device_count())";
      ls -ld /data/hf' 2>&1 | sed "s/^/[smoke] /"
  rc=${PIPESTATUS[0]}
  if (( rc != 255 && rc != 124 )); then log "SMOKE_DONE remote_rc=$rc"; exit 0; fi
  log "ssh attempt $i failed rc=$rc; retrying in 30 s"; sleep 30
done
log "SMOKE_FAILED after 40 ssh attempts"; exit 1
