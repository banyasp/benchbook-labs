#!/usr/bin/env python3
"""GPU-queue health watch (main, 2026-12-17; Peter: idle GPUs cost time, catch breakage within minutes).

Runs forever; every 60 s checks the orchestrator and prints ONE line per NEW problem (stdout = alert stream for a
Claude Monitor). Silent when healthy. Problems:
  DAEMON_DEAD      daemon.pid not alive
  STATUS_STALE     gpu-queue-status.md not regenerated for > 4 min (daemon stuck / ticks failing)
  TICK_ERROR       a tick-error event in the last 3 min
  JOB_FAIL         a fail event (not judge-error-sweep) since the last check
  HUNG             a hung event since the last check
  IDLE_GPU         a GPU row with no job, on a READY box, while a job is `pending`, for >= 3 consecutive checks
  STALE_PROGRESS   a running GPU job whose progress has not moved for > 20 min
Read-only: never changes any file but its own state file.
"""
import json, os, re, sys, time
os.environ["TZ"] = "America/New_York"; time.tzset()
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OPS = ROOT / "docs/ops/orchestrator"
STATUS = ROOT / "docs/ops/gpu-queue-status.md"
EVENTS = OPS / "events.jsonl"
STATE = OPS / "state.json"
SEEN = Path(os.environ.get("HEALTH_STATE", "/tmp/claude-1000/health_watch_state.json"))


def et():
    return time.strftime("%-I:%M %p ET", time.localtime())


def check(mem):
    out = []
    now = time.time()
    # daemon
    try:
        os.kill(int((OPS / "daemon.pid").read_text().strip()), 0)
    except Exception:
        out.append(("DAEMON_DEAD", "daemon.pid not alive"))
    # status freshness
    try:
        age = now - STATUS.stat().st_mtime
        if age > 240:
            out.append(("STATUS_STALE", f"status file {age/60:.1f} min old"))
    except Exception as e:
        out.append(("STATUS_STALE", f"cannot stat status: {e}"))
    # events since last check
    last_t = mem.get("last_t", now - 120)
    newest = last_t
    try:
        with open(EVENTS, "rb") as f:
            f.seek(max(0, os.path.getsize(EVENTS) - 400_000))
            lines = f.read().decode(errors="replace").splitlines()[1:]
        for ln in lines:
            try:
                e = json.loads(ln)
            except Exception:
                continue
            t = e.get("t", 0)
            if t <= last_t:
                continue
            newest = max(newest, t)
            ev, job = e.get("event"), e.get("job", "")
            if ev == "tick-error":
                out.append(("TICK_ERROR", str(e.get("detail", ""))[:120]))
            elif ev == "fail" and job != "judge-error-sweep" and e.get("rc") != 99:   # rc 99 = cancelled by us
                out.append(("JOB_FAIL", f"{job} rc={e.get('rc')} log={e.get('log','')}"))
            elif ev == "hung":
                out.append(("HUNG", job))
    except Exception as ex:
        out.append(("EVENTS_UNREADABLE", str(ex)[:120]))
    mem["last_t"] = newest
    # idle GPUs while jobs pending
    try:
        txt = STATUS.read_text()
        pending = len(re.findall(r"^\| [\d.]+ \| [^|]+ \| pending \|", txt, re.M))
        idle = []
        for sec in re.split(r"^## ", txt, flags=re.M)[1:]:
            head = sec.splitlines()[0]
            if "READY" not in head:
                continue
            box = head.split(" ")[0]
            for row in re.findall(r"^\| (\d+) \| (\d*) \| ([^|]*) \|", sec, re.M):
                if not row[2].strip():
                    idle.append(f"{box}:{row[0]}")
        streak = mem.setdefault("idle_streak", {})
        for k in list(streak):
            if k not in idle:
                del streak[k]
        for k in idle:
            streak[k] = streak.get(k, 0) + 1
        long_idle = [k for k, n in streak.items() if n >= 3]
        if long_idle and pending:
            out.append(("IDLE_GPU", f"{','.join(sorted(long_idle))} idle >=3 min with {pending} pending jobs"))
    except Exception as ex:
        out.append(("STATUS_UNREADABLE", str(ex)[:120]))
    # stale progress
    try:
        st = json.loads(STATE.read_text())["jobs"]
        for k, v in st.items():
            if v.get("status") == "running" and v.get("gpus") and v.get("last_progress"):
                m = (now - v["last_progress"]) / 60
                if m > 20:
                    out.append(("STALE_PROGRESS", f"{k} no progress for {m:.0f} min"))
    except Exception as ex:
        out.append(("STATE_UNREADABLE", str(ex)[:120]))
    return out


def main():
    mem = json.loads(SEEN.read_text()) if SEEN.exists() else {}
    announced = mem.setdefault("announced", {})
    while True:
        probs = check(mem)
        now = time.time()
        for kind, msg in probs:
            key = f"{kind}|{msg.split(' rc=')[0][:60]}"
            # re-announce a persisting condition at most every 10 min; event-type problems are new by construction
            if now - announced.get(key, 0) >= 600:
                print(f"[{et()}] ALERT {kind}: {msg}", flush=True)
                announced[key] = now
        for key in [k for k, t in announced.items() if now - t > 3600]:
            del announced[key]
        SEEN.write_text(json.dumps(mem))
        if "--once" in sys.argv:
            return
        time.sleep(60)


if __name__ == "__main__":
    main()
