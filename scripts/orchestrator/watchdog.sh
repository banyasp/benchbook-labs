#!/usr/bin/env bash
# Keeps the orchestrator daemon alive on firo (cron-free until-loop restarter). Refuses to start twice (pidfile).
# Stop everything cleanly: touch docs/ops/orchestrator/STOP (the daemon exits at its next tick; the watchdog then exits).
# Running jobs are NOT killed by stopping the daemon (they run in their own sessions; a restarted daemon re-adopts them
# from state.json by pid).
#   nohup bash scripts/orchestrator/watchdog.sh [extra orchestrator flags, e.g. --dry-stop] >> logs/orch/watchdog.log 2>&1 &
cd /home/ubuntu/benchbook-labs
O=docs/ops/orchestrator; mkdir -p $O logs/orch
WPID=$O/watchdog.pid; DPID=$O/daemon.pid
if [ -f $WPID ] && kill -0 "$(cat $WPID)" 2>/dev/null; then echo "watchdog already running (pid $(cat $WPID))"; exit 1; fi
echo $$ > $WPID
say() { echo "$(TZ=America/New_York date '+%F %T %Z') watchdog: $*"; }
rm -f $O/STOP
n=0
until [ -f $O/STOP ]; do
  n=$((n + 1)); say "start daemon (run $n) $*"
  python3 scripts/orchestrator/orchestrator.py "$@" >> logs/orch/daemon.log 2>&1 &
  echo $! > $DPID; wait $!; rc=$?
  say "daemon exited rc=$rc"
  [ -f $O/STOP ] && break
  echo "{\"ts\": \"$(TZ=America/New_York date '+%a %F %-I:%M:%S %p %Z')\", \"t\": $(date +%s), \"event\": \"daemon-restart\", \"rc\": $rc, \"run\": $n}" >> $O/events.jsonl
  sleep 30
done
say "STOP file found; watchdog exits"; rm -f $WPID $DPID
