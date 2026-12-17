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
v2 (2026-12-17 ~12:45 PM ET, Claude telemetry subagent; Peter 12:30 PM ET): alerts from the box telemetry snapshot
docs/ops/telemetry/latest.json (scripts/orchestrator/telemetry.py; v1 in versions/). "For 5+ min" = every telemetry
sample (avg for util) in the last 5 min, needing >= 5 samples spanning >= 4.75 min; job windows start >= 5 min after the
job started.
  TELEMETRY_STALE  latest.json missing or > 5 min old (collector dead)
  GPU_UNDERUSED    a GPU with a running orchestrator job, avg util (driver 14 s sample avg) < 30% over 5+ min
  CLIENT_BOUND     a job's vLLM server: requests running < CONC/2 and waiting = 0 in every sample over 5+ min
  CPU_SATURATED    load1 > 1.5 x nproc in every sample over 5+ min, or CPU busy >= 95% in every sample over 5+ min
                   (added: firo was 100% busy at load1/nproc ~0.3-0.5 on 2026-12-17, which the load rule misses)
  RAM_LOW          MemAvailable < 10% (latest sample)
  DISK_HIGH        root disk > 90% (latest sample)
  BOX_UNREACHABLE  the probe has failed for 3+ min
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
TELEMETRY = Path(os.environ.get("HEALTH_TELEMETRY", str(ROOT / "docs/ops/telemetry/latest.json")))
WIN = 300          # "for 5+ min"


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
                # a preempted-then-restarted job keeps its old last_progress; count from the restart (main 2026-12-17)
                m = (now - max(v["last_progress"], v.get("started") or 0)) / 60
                if m > 20:
                    out.append(("STALE_PROGRESS", f"{k} no progress for {m:.0f} min"))
    except Exception as ex:
        out.append(("STATE_UNREADABLE", str(ex)[:120]))
    return out


def _window(ts, vals, start_min):
    """Samples (t, v) in the last WIN s of the series (v not None), or None when they do not cover 5+ min."""
    if not ts:
        return None
    T = ts[-1]
    pts = [(t, v) for t, v in zip(ts, vals) if t >= T - WIN - 15 and t >= start_min and v is not None]
    if len(pts) < 5 or T - pts[0][0] < WIN - 15:
        return None
    return pts


def check_telemetry(now):
    """Telemetry alerts as (kind, msg, key) triples; key is stable while the condition persists."""
    out = []
    try:
        L = json.loads(TELEMETRY.read_text())
    except Exception as ex:                                        # noqa: BLE001
        return [("TELEMETRY_STALE", f"cannot read {TELEMETRY.name}: {str(ex)[:80]}", "read")]
    age = now - L.get("t", 0)
    if age > 300:
        out.append(("TELEMETRY_STALE", f"latest.json {age/60:.0f} min old (collector dead? docs/ops/telemetry/*.pid)", "age"))
    for b, B in (L.get("boxes") or {}).items():
        st = B.get("state")
        if st == "unreachable":
            since = B.get("unreachable_since") or now
            if now - since >= 180:
                out.append(("BOX_UNREACHABLE", f"{b} unreachable for {(now-since)/60:.0f} min: {str(B.get('err'))[:100]}", b))
            continue
        if st != "ok":
            continue
        if B.get("mem_avail_pct") is not None and B["mem_avail_pct"] < 10:
            out.append(("RAM_LOW", f"{b} RAM available {B['mem_avail_pct']}% of {B.get('mem_total_gib')} GiB", b))
        if B.get("disk_pct") is not None and B["disk_pct"] > 90:
            out.append(("DISK_HIGH", f"{b} root disk {B['disk_pct']}% used", b))
        ser = B.get("series") or {}
        ts = ser.get("t") or []
        lw = _window(ts, ser.get("load_ratio") or [], 0)
        cw = _window(ts, ser.get("cpu_pct") or [], 0)
        why = []
        if lw and all(v > 1.5 for _, v in lw):
            why.append(f"load1/nproc > 1.5 for 5+ min (now {lw[-1][1]:.2f} x {B.get('nproc')})")
        if cw and all(v >= 95 for _, v in cw):
            why.append(f"CPU busy >= 95% for 5+ min (avg {sum(v for _, v in cw)/len(cw):.0f}%, load1/nproc {B.get('load_ratio')})")
        if why:
            out.append(("CPU_SATURATED", f"{b}: " + "; ".join(why), b))
        for g in B.get("gpus") or []:
            if not g.get("job") or not g.get("job_started"):
                continue
            w = _window(ts, g.get("series_util") or [], g["job_started"] + 300)
            if w:
                avg = sum(v for _, v in w) / len(w)
                if avg < 30:
                    out.append(("GPU_UNDERUSED", f"{b}:GPU{g['index']} job {g['job']}: avg util {avg:.0f}% over the last "
                                f"{(w[-1][0]-w[0][0])/60:.0f} min", f"{b}:{g['index']}:{g['job']}"))
        started = {j.get("id"): j.get("started") for j in B.get("jobs") or []}
        for v in B.get("vllm") or []:
            conc, job = v.get("conc"), v.get("job")
            if not conc or not job or not started.get(job):
                continue
            run = _window(ts, v.get("series_running") or [], started[job] + 300)
            wait = _window(ts, v.get("series_waiting") or [], started[job] + 300)
            if run and wait and all(x < conc / 2 for _, x in run) and all(x == 0 for _, x in wait):
                out.append(("CLIENT_BOUND", f"{b}:{v['port']} job {job}: requests running <= {max(x for _, x in run):.0f} "
                            f"of CONC {conc}, waiting 0, for 5+ min", f"{b}:{v['port']}:{job}"))
    return out


def main():
    mem = json.loads(SEEN.read_text()) if SEEN.exists() else {}
    announced = mem.setdefault("announced", {})
    while True:
        probs = check(mem)
        now = time.time()
        probs += check_telemetry(now)                       # v2: (kind, msg, key) triples
        for p in probs:
            kind, msg = p[0], p[1]
            key = f"{kind}|{p[2]}" if len(p) > 2 else f"{kind}|{msg.split(' rc=')[0][:60]}"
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
