#!/usr/bin/env python3
"""Box telemetry collector (v1, 2026-12-17, Claude telemetry subagent; Peter 12:30 PM ET via main: low-overhead
observability to see waste and fix it in flight).

Runs on firo as a loop (one cycle every --interval s, default 60). Per cycle, for every box in docs/ops/boxes.json
(re-read each cycle, so a new box is picked up) that the orchestrator does not see as stopped, ONE ssh call
(ConnectTimeout 5, BatchMode; all boxes in parallel; firo itself runs the same probe locally with bash) that prints:
  - nvidia-smi --query-gpu=index,utilization.gpu,memory.used,memory.total, plus the driver's own GPU-utilisation sample
    average over its ~14 s buffer (`nvidia-smi -q -d UTILIZATION`, "GPU Utilization Samples / Avg"), which is what the
    averages and alerts use (one instantaneous reading per minute is too noisy);
  - /proc/loadavg, nproc, CPU busy % from two /proc/stat reads 1 s apart, MemAvailable/MemTotal, root disk use %;
  - for each listening port 8100-8199: vllm:num_requests_running / num_requests_waiting / generation_tokens_total
    (summed over engines; tokens/s = counter diff between cycles);
  - the probe's own CPU seconds (bash `times`: shell + children).
Per running orchestrator job (state.json) it counts the lines of the job's `progress` *.jsonl files (jobs.yaml), read
incrementally (only bytes appended since the last cycle), for replies per minute.

Writes (both gitignored, docs/ops/telemetry/):
  telemetry-YYYYMMDD.jsonl  one compact line per box per cycle (ET date); files older than 3 days are deleted
  latest.json               latest snapshot + 30-min rolling averages + 30-sample series (schema "telemetry.v1")
A box that times out or fails is recorded as unreachable (with unreachable_since); nothing in a cycle can crash the
loop. Read-only on the boxes. Its own cost: collector.cycle_cpu_s (firo, self + children incl. ssh clients) and
boxes.<b>.probe_cpu_s (remote, excluding sshd's own work).

  python3 scripts/orchestrator/telemetry.py                # loop (run under telemetry_watchdog.sh)
  python3 scripts/orchestrator/telemetry.py --once         # one cycle, then exit
"""
import argparse, json, os, re, resource, subprocess, sys, time, traceback
from collections import deque
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from pathlib import Path

os.environ["TZ"] = "America/New_York"; time.tzset()
ROOT = Path(__file__).resolve().parents[2]
BOXES_JSON = ROOT / "docs/ops/boxes.json"
STATE = ROOT / "docs/ops/orchestrator/state.json"
JOBS = ROOT / "docs/ops/orchestrator/jobs.yaml"
KEY = os.path.expanduser("~/.ssh/id_ed25519_gpubox")
HIST_S = 30 * 60          # rolling window for averages and series
KEEP_DAYS = 3

PROBE = r"""
echo '##GPU'; nvidia-smi --query-gpu=index,utilization.gpu,memory.used,memory.total --format=csv,noheader,nounits 2>/dev/null
echo '##GPU14'; nvidia-smi -q -d UTILIZATION 2>/dev/null | awk '/GPU Utilization Samples/{f=1} f&&/Avg/{print $3; f=0}'
echo '##LOAD'; cat /proc/loadavg; nproc
echo '##STAT'; head -1 /proc/stat; sleep 1; head -1 /proc/stat
echo '##MEM'; grep -E '^(MemTotal|MemAvailable):' /proc/meminfo
echo '##DISK'; df -P / | tail -1
echo '##VLLM'
for p in $(ss -ltnH 2>/dev/null | awk '{print $4}' | sed -n 's/.*:\(81[0-9][0-9]\)$/\1/p' | sort -u); do
  echo "#P $p"; curl -s -m 2 localhost:$p/metrics 2>/dev/null | grep -E '^vllm:(num_requests_running|num_requests_waiting|generation_tokens_total)[{ ]'
done
echo '##TIMES'; times
"""


def et_str(t):
    return time.strftime("%a %Y-%m-%d %-I:%M:%S %p %Z", time.localtime(t))


def parse_times(lines):
    s = 0.0
    for ln in lines:
        for m, sec in re.findall(r"(\d+)m([\d.]+)s", ln):
            s += int(m) * 60 + float(sec)
    return round(s, 3)


def parse_probe(out: str) -> dict:
    sec, cur = {}, None
    for ln in out.splitlines():
        if ln.startswith("##"):
            cur = ln[2:].strip(); sec[cur] = []
        elif cur:
            sec[cur].append(ln)
    r = {}
    u14 = [int(x) for x in sec.get("GPU14", []) if x.strip().isdigit()]
    gpus = []
    for i, ln in enumerate(x for x in sec.get("GPU", []) if x.strip()):
        f = [x.strip() for x in ln.split(",")]
        try:
            idx, util, mu, mt = int(f[0]), int(f[1]), int(f[2]), int(f[3])
        except (ValueError, IndexError):
            continue
        gpus.append({"index": idx, "util": util, "util14": u14[i] if i < len(u14) else None,
                     "mem_used_mib": mu, "mem_total_mib": mt})
    r["gpus"] = gpus
    ld = sec.get("LOAD", [])
    if len(ld) >= 2:
        a = ld[0].split(); r["load"] = [float(a[0]), float(a[1]), float(a[2])]; r["nproc"] = int(ld[1])
        r["load_ratio"] = round(r["load"][0] / r["nproc"], 3)
    st = [ln.split()[1:] for ln in sec.get("STAT", []) if ln.startswith("cpu ")]
    if len(st) == 2:
        a, b = [list(map(int, x)) for x in st]
        d = [y - x for x, y in zip(a, b)]
        tot = sum(d[:8]); idle = d[3] + d[4]          # idle + iowait
        r["cpu_pct"] = round(100.0 * (tot - idle) / tot, 1) if tot > 0 else None
    mem = {ln.split(":")[0]: int(ln.split()[1]) for ln in sec.get("MEM", []) if ":" in ln}
    if mem.get("MemTotal"):
        r["mem_avail_pct"] = round(100.0 * mem.get("MemAvailable", 0) / mem["MemTotal"], 1)
        r["mem_total_gib"] = round(mem["MemTotal"] / 2**20, 1)
    dk = sec.get("DISK", [])
    if dk:
        m = re.search(r"(\d+)%", dk[0]); r["disk_pct"] = int(m.group(1)) if m else None
    vl, port = {}, None
    for ln in sec.get("VLLM", []):
        if ln.startswith("#P "):
            port = int(ln[3:]); vl[port] = {"running": 0.0, "waiting": 0.0, "gen_tokens": None}
        elif port is not None and ln.startswith("vllm:"):
            name = ln.split("{")[0].split(" ")[0][5:]; val = float(ln.rsplit(" ", 1)[1])
            k = {"num_requests_running": "running", "num_requests_waiting": "waiting",
                 "generation_tokens_total": "gen_tokens"}[name]
            vl[port][k] = (vl[port][k] or 0.0) + val
    # a port with no vllm metric lines is not a vLLM server (or was down): drop it
    r["vllm"] = {p: v for p, v in vl.items() if v["gen_tokens"] is not None}
    r["probe_cpu_s"] = parse_times(sec.get("TIMES", []))
    return r


def probe(name: str, info: dict, timeout: float) -> dict:
    t0 = time.time()
    if name == "firo":
        cmd = ["bash", "-c", PROBE]
    else:
        cmd = ["ssh", "-i", KEY, "-o", "ConnectTimeout=5", "-o", "BatchMode=yes", "-o", "StrictHostKeyChecking=accept-new",
               "-o", "LogLevel=ERROR", f"ubuntu@{info['ip']}", PROBE]
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return {"ok": False, "err": f"timeout after {timeout:.0f} s", "wall": round(time.time() - t0, 2)}
    except Exception as e:                                         # noqa: BLE001
        return {"ok": False, "err": f"{type(e).__name__}: {e}"[:200], "wall": round(time.time() - t0, 2)}
    wall = round(time.time() - t0, 2)
    if p.returncode != 0 or "##TIMES" not in p.stdout:
        return {"ok": False, "err": f"rc {p.returncode}: {(p.stderr or p.stdout).strip()[-200:]}", "wall": wall}
    try:
        r = parse_probe(p.stdout)
    except Exception as e:                                         # noqa: BLE001
        return {"ok": False, "err": f"parse: {type(e).__name__}: {e}"[:200], "wall": wall}
    r.update(ok=True, wall=wall)
    return r


class LineCounter:
    """Lines of append-only *.jsonl files, read incrementally (only new bytes); a file that shrinks is recounted."""

    def __init__(self):
        self.pos = {}                                              # path -> (offset, lines)

    def count(self, p: Path) -> int | None:
        try:
            size = p.stat().st_size
        except OSError:
            return None
        off, n = self.pos.get(p, (0, 0))
        if size < off:
            off, n = 0, 0
        if size > off:
            with open(p, "rb") as f:
                f.seek(off)
                while True:
                    b = f.read(1 << 20)
                    if not b:
                        break
                    n += b.count(b"\n"); off += len(b)
        self.pos[p] = (off, n)
        return n


class Collector:
    def __init__(self, a):
        self.a = a
        self.out = ROOT / a.out_dir
        self.out.mkdir(parents=True, exist_ok=True)
        self.hist = {}                       # box -> deque of jsonl records (last 30 min)
        self.unreach_since = {}
        self.prev_tok = {}                   # (box, port) -> (t, gen_tokens)
        self.prev_lines = {}                 # job -> (t, lines)
        self.lc = LineCounter()
        self.jobs_cache = (None, {})
        self.cost_hist = deque(maxlen=30)
        self._load_history()

    # ---------------------------------------------------------------- inputs
    def _load_history(self):
        now = time.time()
        for d in (1, 0):
            f = self.out / f"telemetry-{(datetime.now() - timedelta(days=d)).strftime('%Y%m%d')}.jsonl"
            if not f.exists():
                continue
            try:
                with open(f, "rb") as fh:
                    fh.seek(max(0, f.stat().st_size - 3_000_000))
                    for ln in fh.read().decode(errors="replace").splitlines()[1:]:
                        try:
                            r = json.loads(ln)
                        except Exception:                          # noqa: BLE001
                            continue
                        if r.get("t", 0) >= now - HIST_S and r.get("box"):
                            self.hist.setdefault(r["box"], deque()).append(r)
                            if r.get("ok") is False and r.get("unreachable_since"):
                                self.unreach_since[r["box"]] = r["unreachable_since"]
                            elif r.get("ok"):
                                self.unreach_since.pop(r["box"], None)
                            for v in r.get("vllm") or []:
                                if v.get("gen_tokens") is not None:
                                    self.prev_tok[(r["box"], v["port"])] = (r["t"], v["gen_tokens"])
                            for j in r.get("jobs") or []:
                                if j.get("samples") is not None:
                                    self.prev_lines[j["id"]] = (r["t"], j["samples"])
            except Exception:                                      # noqa: BLE001
                pass

    def jobs_yaml(self) -> dict:
        try:
            mt = JOBS.stat().st_mtime
        except OSError:
            return self.jobs_cache[1]
        if mt != self.jobs_cache[0]:
            import yaml
            try:
                d = yaml.load(JOBS.read_text(), Loader=getattr(yaml, "CSafeLoader", yaml.SafeLoader)) or {}
                self.jobs_cache = (mt, {j["id"]: j for j in d.get("jobs", []) if isinstance(j, dict) and "id" in j})
            except Exception:                                      # noqa: BLE001
                pass
        return self.jobs_cache[1]

    def running_jobs(self) -> tuple[dict, dict]:
        try:
            st = json.loads(STATE.read_text())
        except Exception:                                          # noqa: BLE001
            return {}, {}
        jy = self.jobs_yaml()
        out = {}
        for jid, s in (st.get("jobs") or {}).items():
            if s.get("status") != "running" or not s.get("box"):
                continue
            j = jy.get(jid, {})
            script = os.path.basename(j.get("script") or "")
            gpus = [str(g) for g in s.get("gpus") or []]
            kind = ("train" if ("train" in script or "train" in jid or j.get("kind") == "train")
                    else "eval" if script.startswith("serve_and_run") else "other")
            conc = None
            if kind == "eval":
                conc = int((j.get("env") or {}).get("CONC") or 24 * max(1, len(gpus)))
            files = [p for g in (j.get("progress") or []) for p in ROOT.glob(g) if p.suffix == ".jsonl"]
            out[jid] = {"id": jid, "box": s["box"], "gpus": gpus, "kind": kind, "started": s.get("started"),
                        "port": 8100 + int(gpus[0]) if (kind == "eval" and gpus) else None, "conc": conc,
                        "files": files}
        return out, st.get("boxes_seen") or {}

    # ---------------------------------------------------------------- one cycle
    def cycle(self):
        ru0 = resource.getrusage(resource.RUSAGE_SELF); rc0 = resource.getrusage(resource.RUSAGE_CHILDREN)
        t0 = time.time()
        boxes = json.loads(BOXES_JSON.read_text())
        boxes = {k: v for k, v in boxes.items() if isinstance(v, dict) and v.get("ip")}
        jobs, seen = self.running_jobs()
        todo = {b: i for b, i in boxes.items() if (seen.get(b) or {}).get("ec2", "running") in ("running", "pending", None)}
        stopped = {b: (seen.get(b) or {}).get("ec2") for b in boxes if b not in todo}
        with ThreadPoolExecutor(max_workers=max(1, len(todo))) as ex:
            futs = {b: ex.submit(probe, b, i, self.a.timeout) for b, i in todo.items()}
            res = {b: f.result() for b, f in futs.items()}
        t = round(time.time(), 1)
        recs = {}
        for b, r in res.items():
            rec = {"t": t, "ts": time.strftime("%-I:%M:%S %p", time.localtime(t)), "box": b, "ok": r["ok"], "wall": r.get("wall")}
            if not r["ok"]:
                self.unreach_since.setdefault(b, t)
                rec.update(err=r["err"], unreachable_since=self.unreach_since[b])
            else:
                self.unreach_since.pop(b, None)
                for k in ("cpu_pct", "load", "nproc", "load_ratio", "mem_avail_pct", "mem_total_gib", "disk_pct", "probe_cpu_s"):
                    rec[k] = r.get(k)
                rec["gpu"] = [[g["index"], g["util"], g["util14"], g["mem_used_mib"], g["mem_total_mib"]] for g in r["gpus"]]
                vl = []
                for port, v in sorted(r["vllm"].items()):
                    tok_s = None
                    pt = self.prev_tok.get((b, port))
                    if pt and v["gen_tokens"] >= pt[1] and t > pt[0]:
                        tok_s = round((v["gen_tokens"] - pt[1]) / (t - pt[0]), 1)
                    self.prev_tok[(b, port)] = (t, v["gen_tokens"])
                    vl.append({"port": port, "run": v["running"], "wait": v["waiting"], "gen_tokens": v["gen_tokens"], "tok_s": tok_s})
                rec["vllm"] = vl
            jl = []
            for j in (x for x in jobs.values() if x["box"] == b):
                n = None
                if j["files"]:
                    cs = [self.lc.count(p) for p in j["files"]]
                    n = sum(c for c in cs if c is not None)
                rpm = None
                pl = self.prev_lines.get(j["id"])
                if n is not None:
                    if pl and n >= pl[1] and t > pl[0]:
                        rpm = round((n - pl[1]) * 60 / (t - pl[0]), 2)
                    self.prev_lines[j["id"]] = (t, n)
                jl.append({"id": j["id"], "gpus": j["gpus"], "kind": j["kind"], "port": j["port"], "conc": j["conc"],
                           "started": j["started"], "samples": n, "rpm": rpm})
            rec["jobs"] = jl
            recs[b] = rec
        ru1 = resource.getrusage(resource.RUSAGE_SELF); rc1 = resource.getrusage(resource.RUSAGE_CHILDREN)
        cpu = round((ru1.ru_utime + ru1.ru_stime - ru0.ru_utime - ru0.ru_stime)
                    + (rc1.ru_utime + rc1.ru_stime - rc0.ru_utime - rc0.ru_stime), 3)
        if "firo" in recs:
            recs["firo"]["collector_cpu_s"] = cpu
        self.cost_hist.append(cpu)
        # write jsonl
        day = datetime.fromtimestamp(t).strftime("%Y%m%d")
        with open(self.out / f"telemetry-{day}.jsonl", "a") as f:
            for rec in recs.values():
                f.write(json.dumps(rec, separators=(",", ":")) + "\n")
        for b, rec in recs.items():
            h = self.hist.setdefault(b, deque()); h.append(rec)
            while h and h[0]["t"] < t - HIST_S:
                h.popleft()
        self.write_latest(t, boxes, recs, stopped, jobs, cpu, time.time() - t0)
        self.prune()
        return recs, cpu

    # ---------------------------------------------------------------- outputs
    @staticmethod
    def _avg(xs):
        xs = [x for x in xs if x is not None]
        return round(sum(xs) / len(xs), 1) if xs else None

    def write_latest(self, t, boxes, recs, stopped, jobs, cpu, wall):
        L = {"schema": "telemetry.v1", "t": t, "ts": et_str(t), "interval_s": self.a.interval,
             "collector": {"pid": os.getpid(), "cycle_cpu_s": cpu, "cycle_cpu_s_avg30": round(sum(self.cost_hist) / len(self.cost_hist), 3),
                           "cycle_wall_s": round(wall, 2), "firo_nproc": (recs.get("firo") or {}).get("nproc")},
             "boxes": {}}
        for b, info in boxes.items():
            if b in stopped:
                L["boxes"][b] = {"state": "stopped", "ec2": stopped[b], "type": info.get("type"),
                                 "eval_only": bool(info.get("eval_only"))}
                continue
            rec = recs.get(b) or {}
            h = list(self.hist.get(b) or [])
            ok = [r for r in h if r.get("ok")]
            B = {"state": "ok" if rec.get("ok") else "unreachable", "t": rec.get("t"), "type": info.get("type"),
                 "eval_only": bool(info.get("eval_only")), "probe_wall_s": rec.get("wall")}
            if not rec.get("ok"):
                B.update(err=rec.get("err"), unreachable_since=rec.get("unreachable_since"))
            else:
                ld = rec.get("load") or [None] * 3
                B.update(cpu_pct=rec.get("cpu_pct"), load1=ld[0], load5=ld[1], load15=ld[2], nproc=rec.get("nproc"),
                         load_ratio=rec.get("load_ratio"), mem_avail_pct=rec.get("mem_avail_pct"),
                         mem_total_gib=rec.get("mem_total_gib"), disk_pct=rec.get("disk_pct"), probe_cpu_s=rec.get("probe_cpu_s"))
            B["avg30"] = {k: self._avg([r.get(k) for r in ok]) for k in ("cpu_pct", "load_ratio", "mem_avail_pct")}
            B["avg30"]["probe_cpu_s"] = (round(sum(r.get("probe_cpu_s") or 0 for r in ok) / len(ok), 3) if ok else None)
            B["avg30"]["n"] = len(ok)
            # series: one entry per cycle in the last 30 min (null where the box was unreachable)
            B["series"] = {"t": [r["t"] for r in h],
                           "cpu_pct": [r.get("cpu_pct") for r in h],
                           "load_ratio": [r.get("load_ratio") for r in h],
                           "mem_avail_pct": [r.get("mem_avail_pct") for r in h]}
            # GPUs
            gpu_job = {}
            for j in jobs.values():
                if j["box"] == b:
                    for g in j["gpus"]:
                        gpu_job[int(g)] = j
            idxs = sorted({g[0] for r in ok for g in r.get("gpu") or []})
            gl = []
            for gi in idxs:
                def gv(r, col):
                    for g in r.get("gpu") or []:
                        if g[0] == gi:
                            return g[col]
                    return None
                ser = [gv(r, 2) if gv(r, 2) is not None else gv(r, 1) for r in h]   # util14, else instantaneous
                cur = next((g for g in rec.get("gpu") or [] if g[0] == gi), None)
                j = gpu_job.get(gi)
                gl.append({"index": gi, "util": cur[1] if cur else None, "util14": cur[2] if cur else None,
                           "mem_used_mib": cur[3] if cur else None, "mem_total_mib": cur[4] if cur else None,
                           "job": j["id"] if j else None, "job_kind": j["kind"] if j else None,
                           "job_started": j["started"] if j else None,
                           "util_avg5": self._avg([u for r, u in zip(h, ser) if r["t"] >= t - 300]),
                           "util_avg30": self._avg(ser), "series_util": ser})
            B["gpus"] = gl
            # vLLM servers
            port_job = {j["port"]: j for j in jobs.values() if j["box"] == b and j["port"]}
            vl = []
            for v in rec.get("vllm") or []:
                p = v["port"]; j = port_job.get(p)
                conc = j["conc"] if j else None
                bound = None
                if conc:
                    bound = "client" if (v["run"] < conc / 2 and v["wait"] == 0) else "server"
                elif v["wait"] > 0:
                    bound = "server"
                def pv(r, k):
                    for x in r.get("vllm") or []:
                        if x["port"] == p:
                            return x[k]
                    return None
                vl.append({"port": p, "running": v["run"], "waiting": v["wait"], "gen_tokens_per_s": v["tok_s"],
                           "job": j["id"] if j else None, "conc": conc, "bound": bound,
                           "gen_tokens_per_s_avg30": self._avg([pv(r, "tok_s") for r in h]),
                           "series_running": [pv(r, "run") for r in h], "series_waiting": [pv(r, "wait") for r in h]})
            B["vllm"] = vl
            # jobs
            jl = []
            for jr in rec.get("jobs") or []:
                def rate(span):
                    pts = [(r["t"], x["samples"]) for r in h if r["t"] >= t - span for x in r.get("jobs") or []
                           if x["id"] == jr["id"] and x.get("samples") is not None]
                    if len(pts) >= 2 and pts[-1][0] > pts[0][0] and pts[-1][1] >= pts[0][1]:
                        return round((pts[-1][1] - pts[0][1]) * 60 / (pts[-1][0] - pts[0][0]), 2)
                    return None
                vb = next((x for x in vl if x["port"] == jr.get("port")), None)
                jl.append({**{k: jr.get(k) for k in ("id", "kind", "gpus", "port", "conc", "started", "samples")},
                           "replies_per_min": jr.get("rpm"), "replies_per_min_5": rate(300), "replies_per_min_30": rate(HIST_S),
                           "bound": vb["bound"] if vb else None})
            B["jobs"] = jl
            L["boxes"][b] = B
        tmp = self.out / ".latest.json.tmp"
        tmp.write_text(json.dumps(L, separators=(",", ":")))
        os.replace(tmp, self.out / "latest.json")

    def prune(self):
        cut = (datetime.now() - timedelta(days=KEEP_DAYS)).strftime("%Y%m%d")
        for f in self.out.glob("telemetry-*.jsonl"):
            m = re.match(r"telemetry-(\d{8})\.jsonl$", f.name)
            if m and m.group(1) < cut:
                try:
                    f.unlink()
                except OSError:
                    pass


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--interval", type=float, default=60)
    ap.add_argument("--timeout", type=float, default=20, help="per-box wall limit for the probe (s)")
    ap.add_argument("--out-dir", default="docs/ops/telemetry")
    ap.add_argument("--once", action="store_true")
    a = ap.parse_args()
    c = Collector(a)
    stop = ROOT / a.out_dir / "STOP"
    while True:
        t0 = time.time()
        try:
            recs, cpu = c.cycle()
            if a.once:
                print(json.dumps({"cycle_cpu_s": cpu, "boxes": {b: (r.get("ok"), r.get("probe_cpu_s"), r.get("wall")) for b, r in recs.items()}}))
        except Exception:                                          # noqa: BLE001
            print(f"{et_str(time.time())} cycle error:\n{traceback.format_exc()}", file=sys.stderr, flush=True)
        if a.once or stop.exists():
            return
        time.sleep(max(1.0, a.interval - (time.time() - t0)))


if __name__ == "__main__":
    main()
