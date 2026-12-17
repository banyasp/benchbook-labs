#!/usr/bin/env bash
# Launch the SECOND 4-GPU box, "benchbook-gpubox-2", beside firo and gpubox-1, retrying until capacity appears.
# Peter approved 2026-12-16 (~7 PM ET): "Do not give up ... keep trying over and over and over until it works."
# Copied from scripts/launch_gpubox.sh (v3; left unchanged). Differences:
#  - g6e.12xlarge ONLY (G-family quota 128 vCPU: firo 8 + gpubox-1 48 + this 48 = 104); no fallback types.
#  - no image wait (base DLAMI ami-0effbaf08d53c60d4 already available); us-east-1c tried first.
#  - before EVERY attempt: stop if an instance tagged Name=benchbook-gpubox-2 exists (pending/running/stopping/
#    stopped), and stop if 2 or more benchbook=gpubox instances exist.
#  - tags Name=benchbook-gpubox-2, benchbook=gpubox on instance and volume.
# IAM: docs/ops/ec2-gpubox-policy.json. Never stops/terminates anything.
# Usage: nohup scripts/launch_gpubox2.sh >> logs/launch-gpubox2-20261216.log 2>&1 &
# Exit codes: 0 launched (or gpubox-2 already exists), 3 non-retryable error, 4 deadline passed, 5 gpubox cap reached.
set -u
export AWS_DEFAULT_REGION=us-east-1
export AWS_PAGER=""

AMI=ami-0effbaf08d53c60d4
HERE=$(cd "$(dirname "$0")" && pwd)
USER_DATA="file://$HERE/gpubox/user-data.sh"
BDM='[{"DeviceName":"/dev/sda1","Ebs":{"VolumeSize":600,"VolumeType":"gp3","Iops":6000,"Throughput":1000,"DeleteOnTermination":true}}]'
KEY=firo-key
SG=sg-01abf3327845797e6
PROFILE=FiroInstanceRole
TYPE=g6e.12xlarge
NAME=benchbook-gpubox-2
MAX_GPUBOX=2
# us-east-1c first (capacity found there for gpubox-1), then the other five.
SUBNETS=(subnet-0d1a622ef93e9075d subnet-0731b4491cde741ab subnet-07f81f115e0175eb7 subnet-01a5c038991e9d47f
         subnet-0cee8dcb8b7e7e9c6 subnet-09e8769ec17084722)
declare -A AZ=([subnet-0731b4491cde741ab]=us-east-1d [subnet-07f81f115e0175eb7]=us-east-1a
               [subnet-01a5c038991e9d47f]=us-east-1b [subnet-0d1a622ef93e9075d]=us-east-1c
               [subnet-0cee8dcb8b7e7e9c6]=us-east-1e [subnet-09e8769ec17084722]=us-east-1f)
ROUND_WAIT=30
DEADLINE=$(( $(date +%s) + ${GPUBOX_HOURS:-12} * 3600 ))
TAGS="ResourceType=instance,Tags=[{Key=benchbook,Value=gpubox},{Key=Name,Value=$NAME}]"
TAGS_VOL="ResourceType=volume,Tags=[{Key=benchbook,Value=gpubox},{Key=Name,Value=$NAME}]"

ts() { TZ=America/New_York date '+%Y-%m-%d %H:%M:%S %Z'; }
log() { echo "[$(ts)] $*"; }
LIVE=Name=instance-state-name,Values=pending,running,stopping,stopped
named_box() { aws ec2 describe-instances --filters "Name=tag:Name,Values=$NAME" "$LIVE" \
                --query 'Reservations[].Instances[].InstanceId' --output text; }
all_gpubox() { aws ec2 describe-instances --filters Name=tag:benchbook,Values=gpubox "$LIVE" \
                --query 'Reservations[].Instances[].InstanceId' --output text; }
dump_counts() { for k in $(printf '%s\n' "${!COUNT[@]}" | sort); do log "count $k=${COUNT[$k]}"; done; }

log "START gpubox2 pid=$$ ami=$AMI type=$TYPE name=$NAME deadline=$(TZ=America/New_York date -d @$DEADLINE '+%Y-%m-%d %H:%M:%S %Z')"
round=0; attempt=0
declare -A COUNT
while (( $(date +%s) < DEADLINE )); do
  round=$((round + 1))
  for s in "${SUBNETS[@]}"; do
    mine=$(named_box 2>&1); rc1=$?
    all=$(all_gpubox 2>&1); rc2=$?
    if (( rc1 != 0 || rc2 != 0 )); then
      log "round=$round SKIP ${AZ[$s]}: describe-instances failed: $(echo "$mine $all" | tr '\n' ' ' | cut -c1-300)"
      continue
    fi
    if [[ -n "${mine// /}" && "$mine" != "None" ]]; then
      log "EXISTS $NAME instance(s): $mine -- not launching. Done."
      exit 0
    fi
    n=$(echo "$all" | wc -w)
    if (( n >= MAX_GPUBOX )); then
      log "CAP $n benchbook=gpubox instances already live ($all) -- not launching. Exiting."
      exit 5
    fi
    attempt=$((attempt + 1))
    token="gpubox2-$(date +%s)-$attempt"
    out=$(aws ec2 run-instances --image-id "$AMI" --instance-type "$TYPE" --subnet-id "$s" \
            --key-name "$KEY" --security-group-ids "$SG" \
            --iam-instance-profile Name="$PROFILE" --count 1 \
            --block-device-mappings "$BDM" --user-data "$USER_DATA" --client-token "$token" \
            --tag-specifications "$TAGS" "$TAGS_VOL" \
            --query 'Instances[0].[InstanceId,InstanceType,Placement.AvailabilityZone,PrivateIpAddress]' \
            --output text 2>&1); rc=$?
    if (( rc == 0 )); then
      log "attempt=$attempt round=$round $TYPE ${AZ[$s]} LAUNCHED: $out"
      log "SUCCESS $out"
      dump_counts
      exit 0
    fi
    code=$(echo "$out" | grep -oE '\(([A-Za-z.]+)\)' | head -1 | tr -d '()')
    [[ -z "$code" ]] && code="UNKNOWN"
    COUNT["${AZ[$s]}|$code"]=$(( ${COUNT["${AZ[$s]}|$code"]:-0} + 1 ))
    log "attempt=$attempt round=$round $TYPE ${AZ[$s]} FAIL $code"
    case "$code" in
      InsufficientInstanceCapacity|Unsupported|InstanceLimitExceeded|VcpuLimitExceeded|RequestLimitExceeded|\
      Throttling|ThrottlingException|InternalError|ServiceUnavailable|Unavailable|UNKNOWN) ;;
      *) log "NONRETRYABLE $code: $(echo "$out" | tr '\n' ' ' | cut -c1-600)"
         dump_counts
         exit 3 ;;
    esac
  done
  (( round % 20 == 0 )) && dump_counts
  sleep "$ROUND_WAIT"
done
log "DEADLINE reached after $round rounds, $attempt attempts"
dump_counts
exit 4
