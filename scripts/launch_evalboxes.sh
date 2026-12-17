#!/usr/bin/env bash
# Launch the six single-GPU EVAL-ONLY boxes gpubox-3 .. gpubox-8 (g6e.xlarge: 4 vCPU, 32 GiB, 1 L40S), retrying until
# capacity appears. Peter approved 2026-12-17 ~11:50 AM ET (relayed by main): six g6e.xlarge for eval jobs only (vLLM
# serving + eval.allpairs), never training; G-family quota 128 vCPU with 104 in use = exactly 6 x 4 vCPU.
# Written by Claude (eval-box subagent) 2026-12-17, from scripts/launch_gpubox2.sh (left unchanged). Differences:
#  - g6e.xlarge only, six names; each launched box gets its OWN tag benchbook-box=gpubox-N (plus Name=benchbook-gpubox-N
#    and the shared benchbook=gpubox, which the IAM policy needs for launch and stop/start).
#  - before EVERY attempt: skip a name whose Name tag already exists (pending/running/stopping/stopped); stop when 8
#    benchbook=gpubox instances are live; never launch if the G/VT vCPUs of running+pending instances + 4 > QUOTA (128).
#  - while the IAM policy still denies g6e.xlarge (UnauthorizedOperation), waits: a --dry-run probe every 60 s.
#  - v2 (AZ-major): in each AZ launch missing names until capacity runs out, then the next AZ; 30 s between rounds;
#    an AZ answering Unsupported is skipped. v1 (name-major, ~9 min per round) in scripts/versions/.
# Never stops/terminates anything. Usage: nohup scripts/launch_evalboxes.sh >> logs/launch-evalboxes-20261217.log 2>&1 &
# Exit: 0 all six exist, 4 deadline, 5 cap/quota reached before all six.
set -u
export AWS_DEFAULT_REGION=us-east-1 AWS_PAGER=""
AMI=ami-0effbaf08d53c60d4                       # base Deep Learning AMI, as gpubox-2
HERE=$(cd "$(dirname "$0")" && pwd)
USER_DATA="file://$HERE/gpubox/user-data.sh"
BDM='[{"DeviceName":"/dev/sda1","Ebs":{"VolumeSize":600,"VolumeType":"gp3","Iops":6000,"Throughput":1000,"DeleteOnTermination":true}}]'
KEY=firo-key; SG=sg-01abf3327845797e6; PROFILE=FiroInstanceRole; TYPE=g6e.xlarge; VCPU=4; QUOTA=128; MAX_GPUBOX=8
NAMES=(${EVALBOX_NAMES:-gpubox-3 gpubox-4 gpubox-5 gpubox-6 gpubox-7 gpubox-8})
SUBNETS=(subnet-0d1a622ef93e9075d subnet-0731b4491cde741ab subnet-07f81f115e0175eb7 subnet-01a5c038991e9d47f
         subnet-0cee8dcb8b7e7e9c6 subnet-09e8769ec17084722)
declare -A AZ=([subnet-0731b4491cde741ab]=us-east-1d [subnet-07f81f115e0175eb7]=us-east-1a
               [subnet-01a5c038991e9d47f]=us-east-1b [subnet-0d1a622ef93e9075d]=us-east-1c
               [subnet-0cee8dcb8b7e7e9c6]=us-east-1e [subnet-09e8769ec17084722]=us-east-1f)
DEADLINE=$(( $(date +%s) + ${EVALBOX_HOURS:-12} * 3600 ))
LIVE=Name=instance-state-name,Values=pending,running,stopping,stopped
ts() { TZ=America/New_York date '+%Y-%m-%d %H:%M:%S %Z'; }
log() { echo "[$(ts)] $*"; }
exists() { aws ec2 describe-instances --filters "Name=tag:Name,Values=benchbook-$1" "$LIVE" \
             --query 'Reservations[].Instances[].InstanceId' --output text; }
n_gpubox() { aws ec2 describe-instances --filters Name=tag:benchbook,Values=gpubox "$LIVE" \
               --query 'Reservations[].Instances[].InstanceId' --output text | wc -w; }
g_vcpus() { aws ec2 describe-instances --filters Name=instance-state-name,Values=pending,running \
              --query 'Reservations[].Instances[].[InstanceType,CpuOptions.CoreCount,CpuOptions.ThreadsPerCore]' --output text \
            | awk '$1 ~ /^(g|vt)[0-9]/ {s += $2 * $3} END {print s + 0}'; }
policy_ok() { local o; o=$(aws ec2 run-instances --dry-run --image-id $AMI --instance-type $TYPE --subnet-id ${SUBNETS[0]} \
                --key-name $KEY --security-group-ids $SG --iam-instance-profile Name=$PROFILE \
                --tag-specifications "ResourceType=instance,Tags=[{Key=benchbook,Value=gpubox},{Key=Name,Value=benchbook-probe}]" 2>&1)
              echo "$o" | grep -q DryRunOperation; }

log "START evalboxes pid=$$ type=$TYPE names=${NAMES[*]} deadline=$(TZ=America/New_York date -d @$DEADLINE '+%F %T %Z')"
until policy_ok; do
  (( $(date +%s) < DEADLINE )) || { log "DEADLINE while waiting for the IAM policy"; exit 4; }
  log "WAIT_POLICY run-instances --dry-run $TYPE still denied (IAM LaunchOnlyGpuBoxTypes); next probe in 60 s"
  sleep 60
done
log "POLICY_OK dry-run allowed for $TYPE"
round=0; attempt=0
declare -A SKIP   # AZs that answered Unsupported (g6e.xlarge not offered there)
missing_names() { local n h; for n in "${NAMES[@]}"; do h=$(exists "$n" 2>/dev/null) || { echo "$n"; continue; }
                    [[ -n "${h// /}" && "$h" != None ]] || echo "$n"; done; }
while (( $(date +%s) < DEADLINE )); do
  round=$((round + 1))
  todo=($(missing_names)); (( ${#todo[@]} == 0 )) && { log "ALL_LAUNCHED ${NAMES[*]}"; exit 0; }
  for s in "${SUBNETS[@]}"; do
    [[ -n "${SKIP[$s]:-}" ]] && continue
    # v2: AZ-major. In each AZ keep launching the next missing name until capacity runs out, then the next AZ.
    while (( ${#todo[@]} > 0 )); do
      name=${todo[0]}
      n=$(n_gpubox); v=$(g_vcpus)
      (( n >= MAX_GPUBOX )) && { log "CAP $n benchbook=gpubox instances live; not launching $name"; exit 5; }
      (( v + VCPU > QUOTA )) && { log "QUOTA G vCPUs in use $v + $VCPU > $QUOTA; not launching $name"; exit 5; }
      attempt=$((attempt + 1))
      out=$(aws ec2 run-instances --image-id $AMI --instance-type $TYPE --subnet-id "$s" --key-name $KEY \
              --security-group-ids $SG --iam-instance-profile Name=$PROFILE --count 1 --block-device-mappings "$BDM" \
              --user-data "$USER_DATA" --client-token "evalbox-$name-$(date +%s)-$attempt" \
              --tag-specifications \
                "ResourceType=instance,Tags=[{Key=benchbook,Value=gpubox},{Key=Name,Value=benchbook-$name},{Key=benchbook-box,Value=$name},{Key=benchbook-role,Value=eval-only}]" \
                "ResourceType=volume,Tags=[{Key=benchbook,Value=gpubox},{Key=Name,Value=benchbook-$name},{Key=benchbook-box,Value=$name}]" \
              --query 'Instances[0].[InstanceId,InstanceType,Placement.AvailabilityZone,PrivateIpAddress]' --output text 2>&1); rc=$?
      if (( rc == 0 )); then
        log "LAUNCHED $name $out (attempt=$attempt round=$round; G vCPUs before=$v)"
        todo=("${todo[@]:1}"); continue
      fi
      code=$(echo "$out" | grep -oE '\(([A-Za-z.]+)\)' | head -1 | tr -d '()'); code=${code:-UNKNOWN}
      log "attempt=$attempt round=$round $name ${AZ[$s]} FAIL $code"
      case "$code" in
        Unsupported) SKIP[$s]=1; break ;;
        InsufficientInstanceCapacity|RequestLimitExceeded|Throttling|ThrottlingException|InternalError|\
        ServiceUnavailable|Unavailable|UNKNOWN) break ;;
        VcpuLimitExceeded|InstanceLimitExceeded) log "QUOTA_ERROR $code: ${out:0:300}"; exit 5 ;;
        *) log "NONRETRYABLE $code for $name: $(echo "$out" | tr '\n' ' ' | cut -c1-400)"; sleep 60; break ;;
      esac
    done
  done
  (( ${#todo[@]} == 0 )) && { log "ALL_LAUNCHED ${NAMES[*]}"; exit 0; }
  sleep 30
done
log "DEADLINE after $round rounds, $attempt attempts"; exit 4
