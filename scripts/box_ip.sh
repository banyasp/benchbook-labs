#!/usr/bin/env bash
# Print the private IP of ONE named benchbook box: scripts/box_ip.sh gpubox-1 | gpubox-2 | firo.
# Reads docs/ops/boxes.json, then confirms with EC2 by the instance id (not by the shared benchbook=gpubox tag) that
# the instance is running and still has that IP. Exits non-zero (and prints nothing) otherwise.
set -euo pipefail
cd "$(dirname "$0")/.."
name="${1:?usage: box_ip.sh <name>}"
read -r id ip < <(python3 -c "import json,sys;b=json.load(open('docs/ops/boxes.json'))[sys.argv[1]];print(b['instance'],b['ip'])" "$name")
live=$(AWS_DEFAULT_REGION=us-east-1 aws ec2 describe-instances --instance-ids "$id" \
       --query 'Reservations[0].Instances[0].[State.Name,PrivateIpAddress]' --output text 2>/dev/null || true)
[ "$live" = "running	$ip" ] || { echo "box $name ($id) not running at $ip: '$live'" >&2; exit 1; }
echo "$ip"
