#!/usr/bin/env bash
# More eval-only boxes, Spot first, then on-demand, into whatever G-family quota headroom appears (Peter via main,
# 2026-12-17 ~12:12-12:15 PM ET: IAM widened to g5/g6/g6e/g7e/p* + Spot; a Spot quota request for 256 vCPU is pending;
# "tell me before the first Spot launch"). Written by Claude (eval-box subagent) 2026-12-17 12:43 PM ET.
#
# NOTHING IS LAUNCHED until the GO file exists (main / Peter create it after deciding):
#   logs/GO-spot-evalboxes  with lines  max=<N new boxes, required>  [types=g6e.xlarge,g6e.2xlarge,g6.xlarge,g5.xlarge]
#                                       (default types: g6e.xlarge,g6e.2xlarge)  [ondemand=yes|no (default yes)]  [spot=yes|no (default yes)]
# Every CHECK_S (600) s: reads both quotas (on-demand G L-DB2E81BA, Spot G L-3819A6DF) and the vCPUs in use (running +
# pending G/VT instances, split by lifecycle), logs the headroom; with GO, launches in order Spot then on-demand, types in
# the GO order, AZs in a fixed order (an AZ that answers Unsupported for a type is skipped for that type), until the
# headroom or max is used. Each box: Name=benchbook-gpubox-N (next free N), benchbook=gpubox (IAM), benchbook-box=gpubox-N,
# benchbook-role=eval-only, benchbook-lifecycle=spot|ondemand, benchbook-launcher=spot-evalboxes; Spot = persistent
# request, interruption behaviour stop (the box and its disk come back when capacity returns). Then
# scripts/evalbox_postlaunch.sh (v2) fills and smokes it (source: an eval box gpubox-3..8, round robin) and registers it
# with "spot": true and, for 24 GB GPUs (g6/g5), "models" + /etc/environment MAX_LEN=16384 (see SMALL_MODELS).
# Never stops or terminates anything. Usage: nohup scripts/launch_spot_evalboxes.sh >> logs/launch-spot-evalboxes-20261217.log 2>&1 &
set -u
export AWS_DEFAULT_REGION=us-east-1 AWS_PAGER=""
MAIN=/home/ubuntu/benchbook-labs; cd $MAIN
LOG=$MAIN/logs/launch-spot-evalboxes-20261217.log
GO=$MAIN/logs/GO-spot-evalboxes
AMI=ami-0effbaf08d53c60d4
USER_DATA="file://$MAIN/scripts/gpubox/user-data.sh"
BDM='[{"DeviceName":"/dev/sda1","Ebs":{"VolumeSize":600,"VolumeType":"gp3","Iops":6000,"Throughput":1000,"DeleteOnTermination":true}}]'
KEY=firo-key; SG=sg-01abf3327845797e6; PROFILE=FiroInstanceRole
CHECK_S=${CHECK_S:-600}
# 24 GB GPUs (g6/g5): v2 (12:44 PM ET) default types are g6e only. Measured on an L40S at GPU_UTIL 0.447 (= 0.9 x 22,888 MiB):
# Granite 4.2 8B + gen5 LoRA leaves 2.89 GiB KV at max-model-len 32768 (needs 5.0 GiB; vLLM's max fit 18,944 tokens) and
# 2.14 GiB at 16384 (needs 2.5; max fit 14,032), i.e. about one 13k-token request at a time (longest Granite prompt
# < 5,000 tokens + max_tokens 8,000). vLLM logs vllm-20261217-173853.log / -174209.log on gpubox-8. Name g6/g5 types in
# the GO file only if that is acceptable; then these models are allowed there:
SMALL_MODELS=${SMALL_MODELS:-ibm-granite/granite-4.2-8b meta-llama/Llama-3.1-8B-Instruct allenai/Olmo-3-7B-Instruct}
SUBNETS=(subnet-0d1a622ef93e9075d subnet-0731b4491cde741ab subnet-07f81f115e0175eb7 subnet-01a5c038991e9d47f
         subnet-0cee8dcb8b7e7e9c6 subnet-09e8769ec17084722)
declare -A AZ=([subnet-0731b4491cde741ab]=us-east-1d [subnet-07f81f115e0175eb7]=us-east-1a
               [subnet-01a5c038991e9d47f]=us-east-1b [subnet-0d1a622ef93e9075d]=us-east-1c
               [subnet-0cee8dcb8b7e7e9c6]=us-east-1e [subnet-09e8769ec17084722]=us-east-1f)
declare -A VCPU=([g6e.xlarge]=4 [g6e.2xlarge]=8 [g6.xlarge]=4 [g5.xlarge]=4)
declare -A UNSUP SRC_I
ts() { TZ=America/New_York date '+%Y-%m-%d %H:%M:%S %Z'; }
log() { echo "[$(ts)] $*"; }
quota() { aws service-quotas get-service-quota --service-code ec2 --quota-code $1 --query Quota.Value --output text 2>/dev/null | cut -d. -f1; }
used() {   # prints "<on-demand G vCPUs> <spot G vCPUs>"
  aws ec2 describe-instances --filters Name=instance-state-name,Values=pending,running \
    --query 'Reservations[].Instances[].[InstanceType,CpuOptions.CoreCount,CpuOptions.ThreadsPerCore,InstanceLifecycle]' --output text \
  | awk '$1 ~ /^(g|vt)[0-9]/ { v = $2 * $3; if ($4 == "spot") s += v; else o += v } END { print o + 0, s + 0 }'
}
mine() { aws ec2 describe-instances --filters Name=tag:benchbook-launcher,Values=spot-evalboxes \
           Name=instance-state-name,Values=pending,running,stopping,stopped --query 'Reservations[].Instances[].InstanceId' --output text | wc -w; }
next_name() {
  local n; n=$(python3 -c "import json;b=json.load(open('docs/ops/boxes.json'));print(max([int(k.split('-')[1]) for k in b if k.startswith('gpubox-')]+[8]))")
  local t; t=$(aws ec2 describe-instances --filters Name=tag:benchbook,Values=gpubox Name=instance-state-name,Values=pending,running,stopping,stopped \
               --query 'Reservations[].Instances[].Tags[?Key==`benchbook-box`].Value[]' --output text | tr '\t' '\n' | sed -n 's/^gpubox-//p' | sort -n | tail -1)
  [ -n "$t" ] && [ "$t" -gt "$n" ] && n=$t
  echo "gpubox-$((n + 1))"
}
goval() { grep -E "^$1=" "$GO" 2>/dev/null | tail -1 | cut -d= -f2-; }
SRCS=(gpubox-3 gpubox-4 gpubox-5 gpubox-6 gpubox-7 gpubox-8); si=0

launch_one() {   # $1 market (spot|ondemand) $2 type -> 0 launched
  local mk=$1 ty=$2 s name out rc code mo=()
  [ "$mk" = spot ] && mo=(--instance-market-options 'MarketType=spot,SpotOptions={SpotInstanceType=persistent,InstanceInterruptionBehavior=stop}')
  for s in "${SUBNETS[@]}"; do
    [ -n "${UNSUP[$ty|$s]:-}" ] && continue
    name=$(next_name)
    out=$(aws ec2 run-instances --image-id $AMI --instance-type $ty --subnet-id $s --key-name $KEY --security-group-ids $SG \
            --iam-instance-profile Name=$PROFILE --count 1 --block-device-mappings "$BDM" --user-data "$USER_DATA" "${mo[@]}" \
            --client-token "spotevalbox-$name-$(date +%s)" \
            --tag-specifications \
              "ResourceType=instance,Tags=[{Key=benchbook,Value=gpubox},{Key=Name,Value=benchbook-$name},{Key=benchbook-box,Value=$name},{Key=benchbook-role,Value=eval-only},{Key=benchbook-lifecycle,Value=$mk},{Key=benchbook-launcher,Value=spot-evalboxes}]" \
              "ResourceType=volume,Tags=[{Key=benchbook,Value=gpubox},{Key=Name,Value=benchbook-$name},{Key=benchbook-box,Value=$name}]" \
            --query 'Instances[0].[InstanceId,InstanceType,Placement.AvailabilityZone,PrivateIpAddress]' --output text 2>&1); rc=$?
    if (( rc == 0 )); then
      log "LAUNCHED $name $out market=$mk"
      local extra='{"spot": '$([ $mk = spot ] && echo true || echo false)'}' benv="" sc=""
      case $ty in g6.*|g5.*)
        extra=$(python3 -c "import json,sys;print(json.dumps({'spot': sys.argv[1]=='spot', 'models': sys.argv[2].split(), 'gpu_gb': 24}))" "$mk" "$SMALL_MODELS")
        benv="MAX_LEN=16384"; sc=8 ;;
      esac
      local src=${SRCS[$((si % ${#SRCS[@]}))]}; si=$((si + 1))
      LAUNCH_LOG=$LOG BOX_EXTRA="$extra" BOX_ENV="$benv" SMOKE_CONC="$sc" \
        nohup scripts/evalbox_postlaunch.sh $name $src >> logs/evalbox-postlaunch-$name-20261217.log 2>&1 &
      log "postlaunch $name from $src (pid $!; extra $extra; env '${benv}')"
      return 0
    fi
    code=$(echo "$out" | grep -oE '\(([A-Za-z.]+)\)' | head -1 | tr -d '()'); code=${code:-UNKNOWN}
    log "attempt $mk $ty ${AZ[$s]} FAIL $code"
    case "$code" in
      Unsupported) UNSUP[$ty|$s]=1 ;;
      InsufficientInstanceCapacity|SpotMaxPriceTooLow|InternalError|ServiceUnavailable|Unavailable|RequestLimitExceeded|UNKNOWN) ;;
      MaxSpotInstanceCountExceeded|VcpuLimitExceeded|InstanceLimitExceeded) log "LIMIT $code ($mk); stop this market for this round"; return 2 ;;
      *) log "NONRETRYABLE $code: $(echo "$out" | tr '\n' ' ' | cut -c1-400)"; return 3 ;;
    esac
  done
  return 1
}

log "START spot-evalboxes pid=$$ check every ${CHECK_S}s; GO file $GO"
while :; do
  QO=$(quota L-DB2E81BA); QS=$(quota L-3819A6DF); read -r UO US < <(used)
  HO=$(( ${QO:-0} - UO )); HS=$(( ${QS:-0} - US ))
  log "Q_CHECK on-demand G quota ${QO:-?} used $UO headroom $HO | spot G quota ${QS:-?} used $US headroom $HS"
  if [ ! -f "$GO" ]; then
    (( HS >= 4 || HO >= 4 )) && log "WAIT_GO headroom exists (spot $HS, on-demand $HO vCPU) but no $GO: not launching"
    sleep $CHECK_S; continue
  fi
  MAX=$(goval max); [[ "$MAX" =~ ^[0-9]+$ ]] || { log "GO file has no max=N; not launching"; sleep $CHECK_S; continue; }
  TYPES=$(goval types); TYPES=${TYPES:-g6e.xlarge,g6e.2xlarge}   # v2: 24 GB types only if named in the GO file (see below)
  MARKETS=""; [ "$(goval spot)" != no ] && MARKETS="spot"; [ "$(goval ondemand)" != no ] && MARKETS="$MARKETS ondemand"
  for mk in $MARKETS; do
    for ty in ${TYPES//,/ }; do
      v=${VCPU[$ty]:-}; [ -n "$v" ] || { log "unknown type $ty (no vCPU entry); skipped"; continue; }
      while :; do
        n=$(mine); (( n >= MAX )) && break 3
        read -r UO US < <(used)
        if [ $mk = spot ]; then h=$(( ${QS:-0} - US )); else h=$(( ${QO:-0} - UO )); fi
        (( h >= v )) || break
        launch_one $mk $ty; r=$?
        (( r == 0 )) && continue
        (( r == 2 )) && break 2
        break
      done
    done
  done
  log "round done: $(mine) launched by this script (max $MAX)"
  sleep $CHECK_S
done
