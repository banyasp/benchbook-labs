# usage: python3 docs/ops/orchestrator/tests/test_telemetry_alerts.py <scratch dir for fake latest.json files>
"""Known-answer tests for health_watch.check_telemetry on fake latest.json snapshots."""
import json, os, sys, time, importlib.util
from pathlib import Path
SCR = Path(sys.argv[1]); SCR.mkdir(parents=True, exist_ok=True)
spec = importlib.util.spec_from_file_location("hw", "/home/ubuntu/benchbook-labs/scripts/orchestrator/health_watch.py")
now = time.time()
ts = [now - 60 * (30 - i) for i in range(31)]          # 31 samples, last = now

def box(**kw):
    B = {"state": "ok", "nproc": 8, "load_ratio": 0.2, "mem_avail_pct": 50, "mem_total_gib": 62, "disk_pct": 50,
         "series": {"t": ts, "cpu_pct": [20] * 31, "load_ratio": [0.2] * 31, "mem_avail_pct": [50] * 31},
         "gpus": [], "vllm": [], "jobs": []}
    B.update(kw); return B

def last6(base, val, n=31):
    return [base] * (n - 6) + [val] * 6

def gpu(util_last, started, job="J"):
    return {"index": 0, "job": job, "job_started": started, "series_util": last6(95, util_last)}

def srv(run_last, wait_last, conc=24, job="J"):
    return {"port": 8100, "conc": conc, "job": job, "series_running": last6(24, run_last) if not isinstance(run_last, list) else run_last,
            "series_waiting": last6(0, wait_last) if not isinstance(wait_last, list) else wait_last}

J = lambda started: [{"id": "J", "started": started}]
old = now - 3600
cases = {
  "healthy":              (box(gpus=[gpu(95, old)], vllm=[srv(24, 0)], jobs=J(old)), set()),
  "gpu_under":            (box(gpus=[gpu(10, old)], jobs=J(old)), {"GPU_UNDERUSED"}),
  "gpu_under_startup":    (box(gpus=[gpu(10, now - 400)], jobs=J(now - 400)), set()),
  "gpu_29":               (box(gpus=[gpu(29, old)], jobs=J(old)), {"GPU_UNDERUSED"}),
  "gpu_31":               (box(gpus=[gpu(31, old)], jobs=J(old)), set()),
  "gpu_nojob":            (box(gpus=[{"index": 0, "job": None, "job_started": None, "series_util": [0] * 31}]), set()),
  "gpu_only4min_low":     (box(gpus=[{"index": 0, "job": "J", "job_started": old, "series_util": [95] * 27 + [0] * 4}], jobs=J(old)), set()),
  "client_bound":         (box(vllm=[srv(8, 0)], jobs=J(old)), {"CLIENT_BOUND"}),
  "client_one_wait":      (box(vllm=[srv(8, [0] * 30 + [1])], jobs=J(old)), set()),
  "client_half":          (box(vllm=[srv(12, 0)], jobs=J(old)), set()),
  "client_startup":       (box(vllm=[srv(0, 0)], jobs=J(now - 400)), set()),
  "cpu_load":             (box(series={"t": ts, "cpu_pct": [50] * 31, "load_ratio": last6(0.2, 1.6), "mem_avail_pct": [50] * 31}), {"CPU_SATURATED"}),
  "cpu_load_dip":         (box(series={"t": ts, "cpu_pct": [50] * 31, "load_ratio": [0.2] * 25 + [1.6, 1.6, 1.4, 1.6, 1.6, 1.6], "mem_avail_pct": [50] * 31}), set()),
  "cpu_busy":             (box(series={"t": ts, "cpu_pct": last6(20, 99), "load_ratio": [0.3] * 31, "mem_avail_pct": [50] * 31}), {"CPU_SATURATED"}),
  "ram_low":              (box(mem_avail_pct=9.5), {"RAM_LOW"}),
  "ram_10":               (box(mem_avail_pct=10.0), set()),
  "disk_91":              (box(disk_pct=91), {"DISK_HIGH"}),
  "disk_90":              (box(disk_pct=90), set()),
  "unreach_200s":         ({"state": "unreachable", "unreachable_since": now - 200, "err": "timeout"}, {"BOX_UNREACHABLE"}),
  "unreach_100s":         ({"state": "unreachable", "unreachable_since": now - 100, "err": "timeout"}, set()),
  "stopped":              ({"state": "stopped", "ec2": "stopped"}, set()),
}
fails = 0
for name, (B, want) in cases.items():
    f = SCR / f"latest-{name}.json"
    f.write_text(json.dumps({"t": now - 30, "boxes": {"bx": B}}))
    os.environ["HEALTH_TELEMETRY"] = str(f)
    hw = importlib.util.module_from_spec(spec); spec.loader.exec_module(hw)
    got = hw.check_telemetry(now)
    kinds = {k for k, *_ in got}
    ok = kinds == want; fails += not ok
    print(f"{'PASS' if ok else 'FAIL'} {name:20s} want={sorted(want)} got={[g[:2] for g in got]}")
# stale snapshot
f = SCR / "latest-stale.json"; f.write_text(json.dumps({"t": now - 400, "boxes": {}}))
os.environ["HEALTH_TELEMETRY"] = str(f); hw = importlib.util.module_from_spec(spec); spec.loader.exec_module(hw)
k = {g[0] for g in hw.check_telemetry(now)}; ok = k == {"TELEMETRY_STALE"}; fails += not ok
print(f"{'PASS' if ok else 'FAIL'} stale                want=['TELEMETRY_STALE'] got={sorted(k)}")
os.environ["HEALTH_TELEMETRY"] = str(SCR / "nope.json"); hw = importlib.util.module_from_spec(spec); spec.loader.exec_module(hw)
k = {g[0] for g in hw.check_telemetry(now)}; ok = k == {"TELEMETRY_STALE"}; fails += not ok
print(f"{'PASS' if ok else 'FAIL'} missing              want=['TELEMETRY_STALE'] got={sorted(k)}")
print("FAILS", fails)
