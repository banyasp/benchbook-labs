#!/usr/bin/env bash
# Launch ONE 4-GPU "gpubox" beside firo from firo's image, retrying until capacity appears.
# Peter approved 2026-12-16 ("Do not give up ... keep trying over and over until it works").
# IAM: docs/ops/ec2-gpubox-policy.json. Never launches a second box: checks for any instance tagged
# benchbook=gpubox (pending/running/stopping/stopped) before EVERY attempt. Never stops/terminates anything.
#
# Usage: nohup scripts/launch_gpubox.sh >> logs/launch-gpubox-20261216.log 2>&1 &
# Exit codes: 0 launched (or a gpubox already exists), 2 image failed, 3 non-retryable error, 4 deadline passed.
set -u
export AWS_DEFAULT_REGION=us-east-1
export AWS_PAGER=""

# v3 (coordinator, 2026-12-16 ~6:15 PM ET): firo's image snapshot was too slow (13% after 47 min); launch from
# firo's base AMI (DLAMI OSS Nvidia PyTorch 2.13, Ubuntu 26.04) with a 600 GiB gp3 root and sync from firo afterwards
# (scripts/gpubox_postlaunch.sh). The firo image ami-0bcd5e61efd871616 is left to finish as a fallback.
AMI=ami-0effbaf08d53c60d4
HERE=$(cd "$(dirname "$0")" && pwd)
USER_DATA="file://$HERE/gpubox/user-data.sh"
BDM='[{"DeviceName":"/dev/sda1","Ebs":{"VolumeSize":600,"VolumeType":"gp3","Iops":6000,"Throughput":1000,"DeleteOnTermination":true}}]'
KEY=firo-key
SG=sg-01abf3327845797e6
PROFILE=FiroInstanceRole
# v2 (coordinator, 2026-12-16): g6e.12xlarge (48 vCPU) in all six subnets first, so a second 4-GPU box can still
# fit the 128 G-vCPU quota later (8 + 48 + 48 = 104). The 96-vCPU fallbacks are tried only after g6e.12xlarge has
# failed for FALLBACK_AFTER seconds straight (measured from the first launch attempt).
PRIMARY=g6e.12xlarge
FALLBACKS=(g6e.24xlarge g7e.24xlarge)
FALLBACK_AFTER=$(( ${GPUBOX_FALLBACK_HOURS:-2} * 3600 ))
SUBNETS=(subnet-0731b4491cde741ab subnet-07f81f115e0175eb7 subnet-01a5c038991e9d47f
         subnet-0d1a622ef93e9075d subnet-0cee8dcb8b7e7e9c6 subnet-09e8769ec17084722)
declare -A AZ=([subnet-0731b4491cde741ab]=us-east-1d [subnet-07f81f115e0175eb7]=us-east-1a
               [subnet-01a5c038991e9d47f]=us-east-1b [subnet-0d1a622ef93e9075d]=us-east-1c
               [subnet-0cee8dcb8b7e7e9c6]=us-east-1e [subnet-09e8769ec17084722]=us-east-1f)
ROUND_WAIT=30
IMAGE_POLL=60
DEADLINE=$(( $(date +%s) + ${GPUBOX_HOURS:-12} * 3600 ))
TAGS='ResourceType=instance,Tags=[{Key=benchbook,Value=gpubox},{Key=Name,Value=benchbook-gpubox-1}]'
TAGS_VOL='ResourceType=volume,Tags=[{Key=benchbook,Value=gpubox},{Key=Name,Value=benchbook-gpubox-1}]'

ts() { TZ=America/New_York date '+%Y-%m-%d %H:%M:%S %Z'; }
log() { echo "[$(ts)] $*"; }

existing_gpubox() {
  # Prints instance ids of live gpuboxes; returns 1 if the describe call itself fails.
  aws ec2 describe-instances \
    --filters Name=tag:benchbook,Values=gpubox Name=instance-state-name,Values=pending,running,stopping,stopped \
    --query 'Reservations[].Instances[].InstanceId' --output text
}

log "START v3 pid=$$ ami=$AMI primary=$PRIMARY fallbacks=${FALLBACKS[*]} after ${FALLBACK_AFTER}s deadline=$(TZ=America/New_York date -d @$DEADLINE '+%Y-%m-%d %H:%M:%S %Z')"

# Phase 1: wait for the image.
while :; do
  state=$(aws ec2 describe-images --image-ids "$AMI" --query 'Images[0].State' --output text 2>&1)
  log "image $AMI state=$state"
  case "$state" in
    available) break ;;
    failed|error|deregistered|invalid) log "IMAGE_FAILED state=$state"; exit 2 ;;
  esac
  if (( $(date +%s) >= DEADLINE )); then log "DEADLINE while waiting for image"; exit 4; fi
  sleep "$IMAGE_POLL"
done

# Phase 2: launch loop.
round=0; attempt=0
declare -A COUNT
FIRST_ATTEMPT=$(date +%s)
fallback_on=0
while (( $(date +%s) < DEADLINE )); do
  round=$((round + 1))
  TYPES=("$PRIMARY")
  if (( $(date +%s) - FIRST_ATTEMPT >= FALLBACK_AFTER )); then
    TYPES=("$PRIMARY" "${FALLBACKS[@]}")
    (( fallback_on == 0 )) && log "FALLBACK enabled: $PRIMARY failed for $((FALLBACK_AFTER/3600)) h straight; now also trying ${FALLBACKS[*]}"
    fallback_on=1
  fi
  for t in "${TYPES[@]}"; do
    for s in "${SUBNETS[@]}"; do
      ids=$(existing_gpubox 2>&1); rc=$?
      if (( rc != 0 )); then
        log "round=$round SKIP $t ${AZ[$s]}: describe-instances failed: $(echo "$ids" | tr '\n' ' ' | cut -c1-300)"
        continue
      fi
      if [[ -n "${ids// /}" && "$ids" != "None" ]]; then
        log "EXISTS gpubox instance(s): $ids -- not launching. Done."
        exit 0
      fi
      attempt=$((attempt + 1))
      token="gpubox-$(date +%s)-$attempt"
      out=$(aws ec2 run-instances --image-id "$AMI" --instance-type "$t" --subnet-id "$s" \
              --key-name "$KEY" --security-group-ids "$SG" \
              --iam-instance-profile Name="$PROFILE" --count 1 \
              --block-device-mappings "$BDM" --user-data "$USER_DATA" --client-token "$token" \
              --tag-specifications "$TAGS" "$TAGS_VOL" \
              --query 'Instances[0].[InstanceId,InstanceType,Placement.AvailabilityZone,PrivateIpAddress]' \
              --output text 2>&1); rc=$?
      if (( rc == 0 )); then
        log "attempt=$attempt round=$round $t ${AZ[$s]} LAUNCHED: $out"
        log "SUCCESS $out"
        exit 0
      fi
      code=$(echo "$out" | grep -oE '\(([A-Za-z.]+)\)' | head -1 | tr -d '()')
      [[ -z "$code" ]] && code="UNKNOWN"
      COUNT["$t|${AZ[$s]}|$code"]=$(( ${COUNT["$t|${AZ[$s]}|$code"]:-0} + 1 ))
      log "attempt=$attempt round=$round $t ${AZ[$s]} FAIL $code"
      case "$code" in
        InsufficientInstanceCapacity|Unsupported|InstanceLimitExceeded|VcpuLimitExceeded|RequestLimitExceeded|\
        Throttling|ThrottlingException|InternalError|ServiceUnavailable|Unavailable|UNKNOWN) ;;
        *) log "NONRETRYABLE $code: $(echo "$out" | tr '\n' ' ' | cut -c1-600)"
           for k in "${!COUNT[@]}"; do log "count $k=${COUNT[$k]}"; done
           exit 3 ;;
      esac
    done
  done
  if (( round % 20 == 0 )); then
    for k in $(printf '%s\n' "${!COUNT[@]}" | sort); do log "count $k=${COUNT[$k]}"; done
  fi
  sleep "$ROUND_WAIT"
done
log "DEADLINE reached after $round rounds, $attempt attempts"
for k in $(printf '%s\n' "${!COUNT[@]}" | sort); do log "count $k=${COUNT[$k]}"; done
exit 4
