#!/usr/bin/env bash
# Keeps scripts/orchestrator/telemetry.py alive on firo (until-loop restarter, like watchdog.sh). Refuses to start twice.
# v1 2026-12-17 (Claude telemetry subagent). Pidfiles docs/ops/telemetry/{watchdog,collector}.pid.
# Stop: touch docs/ops/telemetry/STOP (the collector exits after its current cycle; the watchdog then exits).
#   nohup bash scripts/orchestrator/telemetry_watchdog.sh >> logs/orch/telemetry-watchdog.log 2>&1 &
cd /home/ubuntu/benchbook-labs
T=docs/ops/telemetry; mkdir -p $T logs/orch
WPID=$T/watchdog.pid; CPID=$T/collector.pid
if [ -f $WPID ] && kill -0 "$(cat $WPID)" 2>/dev/null; then echo "telemetry watchdog already running (pid $(cat $WPID))"; exit 1; fi
echo $$ > $WPID
say() { echo "$(TZ=America/New_York date '+%F %T %Z') telemetry-watchdog: $*"; }
rm -f $T/STOP
n=0
until [ -f $T/STOP ]; do
  n=$((n + 1)); say "start collector (run $n) $*"
  nice -n 10 python3 scripts/orchestrator/telemetry.py "$@" >> logs/orch/telemetry.log 2>&1 &
  echo $! > $CPID; wait $!; rc=$?
  say "collector exited rc=$rc"
  [ -f $T/STOP ] && break
  sleep 30
done
say "STOP file found; watchdog exits"; rm -f $WPID $CPID
