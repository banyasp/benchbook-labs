#!/usr/bin/env bash
# waits for the gpubox (running, SSH up, 4 GPUs in nvidia-smi), then runs scripts/qwen_kernels_gpubox.sh
cd /home/ubuntu/benchbook-labs
log() { echo "[$(TZ=America/New_York date '+%Y-%m-%d %H:%M:%S %Z')] $*"; }
log "waiting for gpubox"
while true; do
  ip=$(AWS_DEFAULT_REGION=us-east-1 aws ec2 describe-instances --filters Name=tag:Name,Values=benchbook-gpubox-1 Name=instance-state-name,Values=running --query 'Reservations[].Instances[].PrivateIpAddress' --output text 2>/dev/null)
  if [ -n "$ip" ] && [ "$ip" != "None" ]; then
    n=$(ssh -o BatchMode=yes -o ConnectTimeout=5 -o StrictHostKeyChecking=accept-new -i ~/.ssh/id_ed25519_gpubox ubuntu@$ip "nvidia-smi -L | wc -l" 2>/dev/null)
    [ "${n:-0}" -ge 4 ] && break
  fi
  sleep 60
done
log "gpubox up at $ip with $n GPUs; the job waits for /home/ubuntu/GPUBOX_READY"
bash scripts/qwen_kernels_gpubox.sh "$ip"
