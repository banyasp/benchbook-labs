"""GPU queue DATA for the notebook's GPU-queue page (Claude subagent, 2026-12-17 ~12:30 PM ET; Peter's complaint at
12:20 PM ET relayed by main: the page showed 9 GPUs and firo GPU 0 idle; he wants a STAGED PLAN for every GPU; main's
12:25 PM ET architecture: cheap data build + static page that fetches the JSON).

    python3 docs/site/build_gpuq_data.py            # writes docs/site/gpu-queue-data.json (< ~10 s)
    python3 docs/site/build_gpuq_data.py --audit    # also recompute the idle audit now (else cached for 15 min)
    python3 docs/site/build_gpuq_data.py --selftest # known-answer tests of the simulator (synthetic queue)

Refresh cycle: run this, then publish ONLY gpu-queue-data.json to the notebook artifact. docs/site/gpu-queue.html is a
static renderer (fetches ./gpu-queue-data.json); it changes only when the design changes.

READ-ONLY on the orchestrator: reads docs/ops/boxes.json, docs/ops/orchestrator/{jobs.yaml,state.json,events.jsonl}
and log files; writes only docs/site/gpu-queue-data.json and the audit cache logs/gpuq-idle-audit-cache.json.

Forward simulation (labelled INFERRED on the page): it drives the daemon's OWN tick code
(scripts/orchestrator/orchestrator.py, Orchestrator.tick, maybe_preempt, reservations, idle_boxes, fits_box) with a
virtual clock. Overridden for simulation only: reading boxes (GPU occupancy comes from the simulated jobs), launching
(records a start; a job lasts its jobs.yaml est_hours; a running job ends at its state est_end), ending jobs,
time-aware dependency checks (deps_met: replica of the daemon's rules; run_complete is met when the queued job that
writes that run ends), and the kill call of a preemption (the victim ends 2 min later, as measured today 1.5-2.3 min,
and resumes with its remaining work + 6 min restart). Ticks happen 60 s after each simulated event (the daemon's tick).
Periodic jobs (every_min) are left out (CPU, minutes). Every future time is an estimate from est_hours.
"""
from __future__ import annotations

import argparse
import copy
import datetime as dt
import glob
import json
import os
import re
import subprocess
import sys
import time
import types
from pathlib import Path
from zoneinfo import ZoneInfo

import yaml

ROOT = Path(__file__).resolve().parents[2]
OPS = ROOT / "docs/ops/orchestrator"
OUT = ROOT / "docs/site/gpu-queue-data.json"
AUDIT_CACHE = ROOT / "logs/gpuq-idle-audit-cache.json"
ET = ZoneInfo("America/New_York")
sys.path.insert(0, str(ROOT / "scripts/orchestrator"))
import orchestrator as O  # noqa: E402  (the daemon module: light, reads boxes.json at import)

LOAD = getattr(yaml, "CSafeLoader", yaml.SafeLoader)
TURNOVER = 60          # s: a freed GPU is reused at the next daemon tick
PREEMPT_END = 120      # s: preempt -> victim gone (today's events: 1.5-2.3 min)
RESTART = 360          # s: a resumed eval re-serves vLLM (INFERRED, ~3-6 min model load)
FOREIGN_HOLD = 300     # s: GPU memory held at t0 by no known job (teardown) assumed freed after 5 min (INFERRED)
HORIZON = 10 * 86400


def ets(t, f="%a %-I:%M %p"):
    return dt.datetime.fromtimestamp(t, ET).strftime(f) if t else None


# ------------------------------------------------------------------ classification
def is_cap(jid: str) -> bool:
    s = jid.lower()
    return bool(re.match(r"cap\d*-", s)) or "capability" in s


def model_of(jid: str) -> str:
    """Model family (main 2026-12-17 ~12:40 PM ET: Granite = ALL Granite work, its gen5p1 chain, E0 and capability
    jobs included; "P1 adapters" = the Qwen and Llama P1 chains only)."""
    s = jid.lower()
    if re.search(r"(^|-)(qp1|lp1)(-|$)", s) or "qwen35-p1" in s or "llama31-p1" in s:
        return "P1 adapters"
    if "qwen" in s:
        return "Qwen"
    if "llama" in s:
        return "Llama"
    if "olmo" in s:
        return "Olmo"
    if "ministral" in s:
        return "Ministral"
    if s.startswith(("test-", "judge-")):
        return "Ops"
    return "Granite"


def groups_of(jid: str) -> list[str]:
    """ETA groups (main 2026-12-17 ~12:45 PM ET): a model's headline = its main results, capability excluded; its
    capability runs are a separate line ("<model> capability"), and also count for "Capability suite"."""
    m = model_of(jid)
    if m == "Ops":
        return []
    if is_cap(jid):
        return [f"{m} capability", "Capability suite", "Everything"]
    return [m, "Everything except capability", "Everything"]


FAMS = ["Granite", "Qwen", "Llama", "Olmo", "P1 adapters"]
ETA_ROWS = ([[m, f"{m}: main results"] for m in FAMS] + [[f"{m} capability", f"{m}: capability runs"] for m in FAMS]
            + [["Everything except capability", "Everything except capability"], ["Capability suite", "Capability suite (all models)"],
               ["Everything", "Everything"]])
MODELS = [r[0] for r in ETA_ROWS if r[0] != "Everything"]


def kind_of(j: dict) -> str:
    sc = os.path.basename(j.get("script") or "")
    if int(j.get("gpus", 1)) == 0:
        return "cpu"
    if "train" in sc or j.get("kind") == "train" or "train" in j["id"]:
        return "train"
    if j["id"].startswith("t-"):
        return "test"
    if j["id"].startswith("test-"):
        return "smoke"
    return "eval" if O.eval_ok(j) else "gpu-cmd"


# ------------------------------------------------------------------ simulator
class _OsShim(types.SimpleNamespace):
    pass


class Sim(O.Orchestrator):
    """The daemon's Orchestrator with a virtual clock and simulated boxes."""

    def __init__(self, jobs_sorted, cfg, state, boxes_seen, t0, virt=()):
        self.a = argparse.Namespace(dry_run=False, dry_stop=True, no_status=True, max_local=3, idle_min=20,
                                    hung_min=1e12, backoff_scale=1.0, interval=60, status="/dev/null")
        self.jobs_path = OPS / "jobs.yaml"
        self.state = copy.deepcopy(state)
        self.state.setdefault("jobs", {}); self.state.setdefault("boxes", {})
        self.procs = {}
        self.t = t0
        self.t0 = t0
        self._jobs = jobs_sorted
        self._cfg = cfg
        self.boxes_seen = boxes_seen
        self.virt = list(virt)
        self.end, self.rem, self.segs, self.starts, self.events = {}, {}, [], [], []
        self.pid_job, self._pid = {}, 10_000_000
        self.foreign = {}
        self.overrun = set()
        self.stopped = set()
        self.byid = {j["id"]: j for j in jobs_sorted}
        # pgrep / files / run_complete evaluated once at t0 (real filesystem)
        self._pg, self._files, self._runs = {}, {}, {}
        self.producers = {}
        for j in jobs_sorted:
            txt = " ".join(j.get("args") or []) + " " + (j.get("command") or "")
            txt += " " + str((j.get("env") or {}).get("OUT") or "")
            for r in re.findall(r"results/\S+?(?=[\s'\"]|$)", txt):
                self.producers.setdefault(r.rstrip("/"), []).append(j["id"])
        self.killed = set()
        # running jobs at t0
        for jid, s in self.state["jobs"].items():
            if s.get("status") == "running" and not (self.byid.get(jid) or {}).get("track"):
                e = s.get("est_end") or t0
                if e < t0 + 60:
                    self.overrun.add(jid); e = t0 + 600       # past its est_end: assume 10 more min (INFERRED)
                self.end[jid] = e
                if not s.get("pid"):
                    s["pid"] = self._newpid(jid)
                self.pid_job[s["pid"]] = jid
                if s.get("preempting"):
                    self.end[jid] = min(self.end[jid], t0 + PREEMPT_END)
        busy = {(s.get("box"), str(g)) for s in self.state["jobs"].values() if s.get("status") == "running"
                for g in s.get("gpus") or []}
        for b, v in boxes_seen.items():
            for g, gv in (v.get("gpus") or {}).items():
                if (b, g) not in busy and (gv.get("mem", 0) >= 1000 or gv.get("procs") or gv.get("claim")):
                    self.foreign[(b, g)] = t0 + FOREIGN_HOLD

    def _newpid(self, jid):
        self._pid += 1
        self.pid_job[self._pid] = jid
        return self._pid

    # ---- daemon hooks replaced for simulation
    def load_jobs(self):
        return self._jobs

    def preempt_cfg(self):
        c = self._cfg.get("preempt") or {}
        return c if c.get("enabled") else {}

    def event(self, ev, job=None, **kw):
        self.events.append(dict(t=self.t, event=ev, job=job, **kw))
        if ev == "box-stopped" and kw.get("box"):
            self.stopped.add(kw["box"])               # the real daemon calls stop-instances here

    def save(self):
        pass

    def read_box(self, name):
        if name in self.stopped:
            return {"ec2": "stopped", "gpus": {}, "ready": False}
        if name in self.virt:
            n, ready, ec2 = 1, True, "running"
        else:
            seen = self.boxes_seen.get(name)
            if not seen:
                return {"ec2": "unseen", "gpus": {}, "ready": False}
            n = int(O.BOXES[name].get("gpus", 1)); ready = bool(seen.get("ready")); ec2 = seen.get("ec2")
        gp = {}
        for g in range(n):
            g = str(g)
            occ = self.foreign.get((name, g), 0) > self.t
            gp[g] = {"mem": 40000 if occ else 0, "procs": 1 if occ else 0, "claim": None}
        return {"ec2": ec2, "gpus": gp, "ready": ready and ec2 == "running"}

    def tracked_status(self, j):
        return self.js(j["id"])["status"]

    def _pg_cached(self, pat):
        if pat not in self._pg:
            self._pg[pat] = O.Orchestrator._pgrep(pat)
        return self._pg[pat]

    def deps_met(self, j):
        """Replica of Orchestrator.deps_met, time-aware (same order and messages)."""
        d = j.get("deps") or {}
        for jid in d.get("jobs", []):
            s = self.js(jid)["status"]
            if s != "done":
                return False, f"job {jid} {s}"
        for f in d.get("files", []):
            if f not in self._files:
                self._files[f] = (ROOT / f).exists()
            if not self._files[f]:
                # a file a queued job will write (training OUT dir, run dir): met when that job is done
                prods = [p for r, ps in self.producers.items() if f.startswith(r + "/") for p in ps
                         if p != j["id"] and not self.byid[p].get("cancel")]
                if not prods or any(self.js(p)["status"] != "done" for p in prods):
                    return False, f"file {f}"
        for pat in d.get("not_running", []):
            if self._pg_cached(pat):
                return False, f"process {pat}"
        for rc in d.get("run_complete", []):
            run = rc["run"].rstrip("/")
            if run not in self._runs:
                try:
                    with open(ROOT / run / "samples.jsonl", "rb") as fh:
                        n = sum(1 for _ in fh)
                except OSError:
                    n = 0
                self._runs[run] = (n, n >= int(rc["expected"]) and not self._pg_cached(f"eval.allpairs run --run .*{run} "))
            n, ok = self._runs[run]
            if not ok:
                prods = [p for p in self.producers.get(run, []) if p != j["id"] and not self.byid[p].get("cancel")]
                if not prods or any(self.js(p)["status"] != "done" for p in prods):
                    return False, f"run {run} {n}/{rc['expected']}" + ("" if prods else " (no queued job writes it)")
        if d.get("after_et") and self.t < O.parse_et(d["after_et"]):
            return False, f"after {d['after_et']}"
        return True, ""

    def check_running(self, j):
        jid = j["id"]
        s = self.js(jid)
        e = self.end.get(jid)
        if e is None or self.t < e:
            return
        s.update(ended=self.t, rc=0, pid=None)
        self.segs.append(dict(id=jid, box=s.get("box"), gpus=list(s.get("gpus") or []), s=s.get("started"), e=e,
                              how="preempted" if s.get("preempting") else "done"))
        del self.end[jid]
        if j.get("cancel"):
            s["status"] = "cancelled"
            return
        if s.pop("preempting", None):
            s["attempts"] = max(0, s["attempts"] - 1)
            s.update(status="pending", why="preempted", preempted_n=s.get("preempted_n", 0) + 1)
            self.event("preempted", jid, box=s.get("box"), gpus=s.get("gpus"))
            return
        s["status"] = "done"

    def launch(self, j, box, gpus):
        jid = j["id"]
        s = self.js(jid)
        s["attempts"] = s.get("attempts", 0) + 1
        dur = self.rem.pop(jid, None)
        if dur is None:
            dur = 3600 * float(j.get("est_hours", 1))
        pid = self._newpid(jid)
        s.update(status="running", pid=pid, box=box, gpus=list(gpus), started=self.t, log="/dev/null", claim_id=jid,
                 hung=False, rc=None, est_end=self.t + 3600 * float(j.get("est_hours", 1)))
        self.end[jid] = self.t + dur
        self.starts.append(dict(t=self.t, id=jid, box=box, gpus=list(gpus)))

    def _kill(self, pid):                      # os.killpg (preemption or cancel), simulated; once per process
        jid = self.pid_job.get(pid)
        if not jid or jid not in self.end or pid in self.killed:
            return
        self.killed.add(pid)
        if self.byid.get(jid, {}).get("cancel"):
            self.end[jid] = min(self.end[jid], self.t + 60)
            return
        old = self.end[jid]
        self.end[jid] = self.t + PREEMPT_END
        self.rem[jid] = max(old - (self.t + PREEMPT_END), 0) + RESTART

    # ---- driver
    def run(self):
        shim = _OsShim(**{k: getattr(os, k) for k in dir(os) if not k.startswith("__")})
        shim.getpgid = lambda pid: pid
        shim.killpg = lambda pid, sig: self._kill(pid)
        saved = (O.now, O.os)
        O.now, O.os = (lambda: self.t), shim
        try:
            for _ in range(20000):
                n0, p0 = len(self.starts), sum(1 for e in self.events if e["event"] == "preempt")
                self.tick()
                acted = len(self.starts) > n0 or sum(1 for e in self.events if e["event"] == "preempt") > p0
                nxt = [e + TURNOVER for e in self.end.values()]
                nxt += [s["next_try"] for s in self.state["jobs"].values() if s.get("status") == "retry_wait" and s.get("next_try")]
                for j in self._jobs:
                    a = (j.get("deps") or {}).get("after_et")
                    if a and O.parse_et(a) > self.t and self.js(j["id"])["status"] in ("pending", "blocked"):
                        nxt.append(O.parse_et(a))
                nxt += [v + 1 for v in self.foreign.values() if v > self.t]
                waiting_pre = any(self.js(j["id"])["status"] == "pending" and self.js(j["id"]).get("why") == "waiting for GPUs"
                                  and j.get("priority", 999) < float(self.preempt_cfg().get("max_priority", 0) or 0) for j in self._jobs)
                if acted or waiting_pre:
                    nxt.append(self.t + 60 if acted else self.t + 180)
                # idle-stop timers of gpuboxes (so box-stopped times are recorded)
                for b, bs in self.state["boxes"].items():
                    if bs.get("idle_since") and not bs.get("would_stop_logged"):
                        nxt.append(bs["idle_since"] + 60 * self.a.idle_min)
                nxt = [x for x in nxt if x > self.t]
                if not nxt or self.t - self.t0 > HORIZON:
                    break
                self.t = min(nxt)
        finally:
            O.now, O.os = saved
        for jid, e in list(self.end.items()):      # horizon reached
            s = self.js(jid)
            self.segs.append(dict(id=jid, box=s.get("box"), gpus=list(s.get("gpus") or []), s=s.get("started"), e=e, how="open"))
        return self


def prepare(jobs_yaml, state):
    """The queue as the daemon orders it (Orchestrator.load_jobs), minus periodic jobs."""
    jl = [j for j in (jobs_yaml.get("jobs") or []) if not j.get("every_min")]
    ids = [j["id"] for j in jl]
    return sorted(jl, key=lambda j: (j.get("priority", 999), ids.index(j["id"])))


def simulate(jobs_yaml, state, t0, extra=0):
    jobs = prepare(jobs_yaml, state)
    saved = (dict(O.BOXES), list(O.GPUBOXES), list(O.SCHED), set(O.EVAL_ONLY))
    virt = [f"whatif-{k + 1}" for k in range(extra)]
    try:
        for b in virt:
            O.BOXES[b] = {"instance": "-", "ip": "-", "type": "virtual eval-only", "gpus": 1, "eval_only": True}
            O.GPUBOXES.append(b); O.SCHED.append(b); O.EVAL_ONLY.add(b)
        sim = Sim(jobs, jobs_yaml, state, state.get("boxes_seen") or {}, t0, virt).run()
    finally:
        O.BOXES.clear(); O.BOXES.update(saved[0])
        O.GPUBOXES[:] = saved[1]; O.SCHED[:] = saved[2]
        O.EVAL_ONLY.clear(); O.EVAL_ONLY.update(saved[3])
    return sim


def summarize(sim, jobs_yaml):
    jobs = {j["id"]: j for j in jobs_yaml.get("jobs") or [] if not j.get("every_min")}
    endt = {}
    for sg in sim.segs:
        if sg["how"] != "preempted":
            endt[sg["id"]] = max(endt.get(sg["id"], 0), sg["e"])
    out, stuck, held = {}, [], []
    for jid, j in jobs.items():
        st = sim.js(jid)["status"]
        if j.get("cancel") or j.get("track"):
            continue
        if j.get("hold") or st == "hold":
            held.append(jid)
        elif st in ("pending", "blocked", "retry_wait") and not j.get("cancel") and not j.get("track"):
            stuck.append(jid)
    for m in MODELS + ["Everything"]:
        ids = [k for k, j in jobs.items() if not j.get("cancel") and not j.get("track") and m in groups_of(k)]
        new = [endt[k] for k in ids if k in endt and endt[k] > sim.t0]
        st = [k for k in ids if k in stuck]
        hd = [k for k in ids if k in held]
        out[m] = dict(eta=max(new) if new else None, jobs_left=len(new), stuck=len(st), held=len(hd),
                      stuck_ids=st[:6], done_already=not new and not st)
    return out, stuck, held, endt


# ------------------------------------------------------------------ idle audit (today, midnight -> now)
def _union(iv):
    out = []
    for a, b in sorted(iv):
        if out and a <= out[-1][1]:
            out[-1][1] = max(out[-1][1], b)
        else:
            out.append([a, b])
    return out


def _launch_times(boxes):
    """EC2 LaunchTime per box (aws CLI; ~1-2 s; cached with the audit)."""
    ids = {v["instance"]: k for k, v in boxes.items() if isinstance(v, dict) and v.get("instance", "-") != "-"}
    try:
        p = subprocess.run(["aws", "ec2", "describe-instances", "--region", "us-east-1", "--instance-ids", *ids,
                            "--query", "Reservations[].Instances[].[InstanceId,LaunchTime]", "--output", "text"],
                           capture_output=True, text=True, timeout=25)
        out = {}
        for ln in p.stdout.splitlines():
            iid, lt = ln.split()
            out[ids[iid]] = dt.datetime.fromisoformat(lt).timestamp()
        return out
    except Exception:                                                     # noqa: BLE001
        return {}


def idle_audit(now):
    mid = dt.datetime.fromtimestamp(now, ET).replace(hour=0, minute=0, second=0, microsecond=0).timestamp()
    boxes = {k: v for k, v in json.loads((ROOT / "docs/ops/boxes.json").read_text()).items() if isinstance(v, dict)}
    jobs = {j["id"]: j for j in yaml.load((OPS / "jobs.yaml").read_text(), Loader=LOAD)["jobs"]}
    E = [json.loads(l) for l in open(OPS / "events.jsonl") if l.strip()]
    busy = {}          # (box,gpu) -> [(s,e,label,source)]
    add = lambda b, g, s, e, lab, src: busy.setdefault((b, str(g)), []).append((s, e, lab, src))
    # 1. orchestrator attempts: start -> rc-file mtime (true end) or the end event
    open_ = {}
    for e in E:
        ev, j = e["event"], e.get("job")
        if e.get("dry_run"):
            continue
        if ev == "start" and e.get("box") and e["box"] != "local":
            open_[j] = e
        elif ev in ("done", "fail", "preempted") and j in open_:
            st = open_.pop(j)
            end = e["t"]
            rc = Path(st.get("log", "")).with_suffix(".rc") if st.get("log") else None
            if rc and rc.exists() and st["t"] <= rc.stat().st_mtime <= e["t"] + 90:
                end = rc.stat().st_mtime
            for g in st.get("gpus") or []:
                add(st["box"], g, st["t"], end, j, "orchestrator events (+ rc-file mtime)")
    for j, st in open_.items():
        for g in st.get("gpus") or []:
            add(st["box"], g, st["t"], now, j, "orchestrator events (running)")
    # 2. tracked jobs (other agents): tracked-running -> tracked-done, on their reserved GPUs (firo jobs on firo 0)
    tr = {}
    for e in E:
        if e["event"].startswith("tracked-") and e.get("job"):
            tr.setdefault(e["job"], []).append((e["t"], e["event"]))
    for jid, evs in tr.items():
        t = (jobs.get(jid) or {}).get("track") or {}
        gl = [(t["reserve"]["box"], g) for g in t["reserve"]["gpus"]] if t.get("reserve") else (
            [("firo", 0)] if "firo" in jid or "firo" in (t.get("note") or "") else [])
        s0 = None
        for tt, ev in sorted(evs):
            if ev == "tracked-running" and s0 is None:
                s0 = tt
            elif ev == "tracked-done" and s0 is not None:
                for b, g in gl:
                    add(b, g, s0, tt, jid, "tracked job (pgrep, events)")
                s0 = None
    # 3. manual vLLM serves on firo (not the orchestrator's work dir): name = UTC start, mtime = last write
    for p in glob.glob(str(ROOT / "code/inference/logs/vllm-*.log")) + glob.glob("/home/ubuntu/benchbook-gpuq/code/inference/logs/vllm-*.log"):
        m = re.search(r"vllm-(\d{8})-(\d{6})\.log$", p)
        if not m:
            continue
        s = dt.datetime.strptime("".join(m.groups()), "%Y%m%d%H%M%S").replace(tzinfo=dt.timezone.utc).timestamp()
        e = os.path.getmtime(p)
        if e > mid - 86400:
            add("firo", 0, s, e, ("manual vLLM serve " if "benchbook-gpuq" not in p else "vLLM serve (orchestrator work dir) ") + os.path.basename(p),
                "firo vLLM log (name = start, mtime = end)")
    # 4. eval boxes: launch, provisioning, smoke (postlaunch logs)
    launch = _launch_times(boxes)
    smoke = {}
    for p in glob.glob(str(ROOT / "logs/evalbox-postlaunch-gpubox-*-*.log")):
        b = re.search(r"postlaunch-(gpubox-\d+)", p).group(1)
        ck = sm = None
        for ln in open(p, errors="replace"):
            m = re.match(r"\[(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d) E[SD]T\] POST \S+ (CHECK|SMOKE rc)", ln)
            if m:
                t = dt.datetime.strptime(m.group(1), "%Y-%m-%d %H:%M:%S").replace(tzinfo=ET).timestamp()
                if m.group(2) == "CHECK":
                    ck = t
                else:
                    sm = t
        if ck and sm and sm > mid:
            add(b, 0, ck, sm, "post-launch smoke (2 val cells)", "evalbox postlaunch log")
            smoke[b] = (ck, sm)
    # windows and causes
    first_start = {}
    for e in E:
        if e["event"] == "start" and e.get("box") not in (None, "local") and not e.get("dry_run") and e["t"] >= mid - 86400:
            first_start.setdefault(e["box"], e["t"])
    freeze, k = [], None
    for e in E:
        if e["event"] == "tick-error":
            k = k or e["t"] - 60
        elif e["event"] in ("daemon-start",) and k:
            freeze.append((k, e["t"])); k = None
    if k:
        freeze.append((k, now))
    down, k = [], None
    for e in E:
        if e["event"] in ("daemon-stop", "daemon-restart") and k is None:
            k = e["t"]
        elif e["event"] == "daemon-start" and k is not None:
            down.append((k, e["t"])); k = None
    pre = [(e["t"], e.get("box"), [str(g) for g in e.get("gpus") or []]) for e in E if e["event"] == "preempted"]
    hung = []
    hs = {}
    for e in E:
        if e["event"] == "hung":
            hs[e["job"]] = e
        elif e["event"] == "unhung" and e.get("job") in hs:
            h = hs.pop(e["job"])
            m = re.search(r"since \w+ (\d+:\d+ [AP]M)", h.get("detail", ""))
            st = h["t"] - 1800
            if m:
                st = dt.datetime.strptime(ets(h["t"], "%Y-%m-%d ") + m.group(1), "%Y-%m-%d %I:%M %p").replace(tzinfo=ET).timestamp()
            if e["t"] > mid:
                hung.append(dict(job=h["job"], box=h.get("box"), gpus=h.get("gpus"), s=max(st, mid), e=e["t"],
                                 label="VERIFIED (hung/unhung events)"))
    lanes = []
    for b, v in boxes.items():
        for g in range(int(v.get("gpus", 1))):
            lanes.append((b, str(g)))
    idle, past = [], []
    for b, g in lanes:
        w0 = mid
        if b in launch and launch[b] > mid:
            w0 = launch[b]
        iv = [(max(s, w0), min(e, now)) for s, e, _, _ in busy.get((b, g), []) if e > w0 and s < now]
        U = _union(iv)
        for s, e, lab, src in busy.get((b, g), []):
            if e > mid and s < now:
                past.append([f"{b}:{g}", max(s, mid), min(e, now), lab, src])
        cur = w0
        gaps = []
        for s, e in U:
            if s > cur:
                gaps.append((cur, s))
            cur = max(cur, e)
        if now > cur:
            gaps.append((cur, now))
        for s, e in gaps:
            if e - s < 1:
                continue
            # cause, most specific first
            if b == "firo" and first_start.get("firo") and s < first_start["firo"] - 300:
                cause, lab = "firo GPU 0 not schedulable by the orchestrator (v3 live 5:52 AM)", "VERIFIED (README test record; first firo start event)"
            elif b in smoke and e <= smoke[b][0] + 5:
                cause, lab = "new box: provisioning (rsync of venvs + models, checks)", "VERIFIED (EC2 LaunchTime, postlaunch log)"
            elif b in smoke and s >= smoke[b][1] - 5 and e <= first_start.get(b, now) + 5:
                cause, lab = "new box ready, waiting for a daemon restart (boxes.json is read only at start)", "VERIFIED (postlaunch log, daemon-start events)"
            elif any(fs < e and fe > s for fs, fe in freeze):
                cause, lab = "daemon freeze: tick-error loop (ProcessLookupError on a cancelled job), 11:35-11:48 AM", "VERIFIED (tick-error events, rc-file mtimes)"
            elif any(ds < e and de > s for ds, de in down):
                cause, lab = "daemon restart window", "VERIFIED (daemon-stop/start events)"
            elif any(pb == b and g in pg and abs(pt - s) < 120 for pt, pb, pg in pre):
                cause, lab = "preemption hand-off (victim teardown -> next tick)", "VERIFIED (preempted/start events)"
            elif e - s <= 200:
                cause, lab = "scheduler turnover (job end -> next 60 s tick -> launch)", "INFERRED (gap length)"
            else:
                cause, lab = "no job ready or no record of use (unexplained)", "UNVERIFIED"
            idle.append(dict(lane=f"{b}:{g}", s=s, e=e, h=round((e - s) / 3600, 3), cause=cause, label=lab))
    by = {}
    for x in idle:
        by.setdefault(x["cause"], [0.0, 0, x["label"]])
        by[x["cause"]][0] += x["h"]; by[x["cause"]][1] += 1
    per_lane = {}
    for b, g in lanes:
        w0 = max(mid, launch.get(b, mid))
        il = sum(x["h"] for x in idle if x["lane"] == f"{b}:{g}")
        per_lane[f"{b}:{g}"] = dict(window_h=round((now - w0) / 3600, 2), idle_h=round(il, 2), from_t=w0)
    return dict(computed=now, computed_et=ets(now, "%a %-I:%M %p ET"), midnight=mid, idle=idle, past=past, hung=hung,
                causes=sorted([dict(cause=k, gpu_h=round(v[0], 2), n=v[1], label=v[2]) for k, v in by.items()], key=lambda x: -x["gpu_h"]),
                total_idle_h=round(sum(x["h"] for x in idle), 2), per_lane=per_lane, launch=launch,
                openrouter=_openrouter_402(mid),
                sources=["docs/ops/orchestrator/events.jsonl (start/done/fail/preempted, tracked-*, tick-error, daemon-*)",
                         "logs/orch/<job>.a<n>.rc mtimes (true end of each attempt)",
                         "code/inference/logs/vllm-*.log on firo (manual serves: gen5 agent)",
                         "logs/evalbox-postlaunch-gpubox-N-*.log (smoke)", "EC2 LaunchTime (aws ec2 describe-instances)"])


def _openrouter_402(mid):
    """Today's judge HTTP 402 window from saved samples (ts field); generation continued, judge scores deferred."""
    lo, hi, n, runs = None, None, 0, set()
    for p in glob.glob(str(ROOT / "results/pairs-v1/eval-*/*/samples.jsonl")):
        if os.path.getmtime(p) < mid:
            continue
        with open(p, errors="replace") as fh:
            for ln in fh:
                if "HTTP 402" in ln:
                    try:
                        t = json.loads(ln).get("ts") or 0
                    except ValueError:
                        continue
                    if t >= mid:
                        lo = t if lo is None else min(lo, t); hi = t if hi is None else max(hi, t); n += 1
                        runs.add(p.split("/")[-2])
    return dict(n=n, s=lo, e=hi, runs=sorted(runs))


# ------------------------------------------------------------------ est_hours check (known answers: finished jobs)
def est_check(jobs_yaml, E, since):
    jobs = {j["id"]: j for j in jobs_yaml["jobs"]}
    st, rows = {}, []
    for e in E:
        if e["event"] == "start" and not e.get("dry_run"):
            st[e.get("job")] = e
        elif e["event"] == "done" and e.get("job") in st and e["t"] >= since:
            s = st.pop(e["job"])
            j = jobs.get(e["job"])
            if j and j.get("est_hours") and s.get("box") != "local":
                end = e["t"]
                rc = Path(s.get("log", "")).with_suffix(".rc") if s.get("log") else None
                if rc and rc.exists() and s["t"] <= rc.stat().st_mtime <= e["t"] + 90:
                    end = rc.stat().st_mtime
                rows.append((kind_of(j), (end - s["t"]) / 3600 / float(j["est_hours"])))
    out = {}
    for k in sorted({r[0] for r in rows}):
        v = sorted(r[1] for r in rows if r[0] == k)
        out[k] = dict(n=len(v), median=round(v[len(v) // 2], 2), p25=round(v[len(v) // 4], 2), p75=round(v[3 * len(v) // 4], 2))
    return out


def _stages(D, J, segs_ok, first_s):
    """Group a chain's jobs by stage (val / test read stem), with first start and last end."""
    g = {}
    for x in D:
        k = re.sub(r"-p\d+of\d+$", "", x)
        g.setdefault(k, []).append(x)
    out = [dict(stem=k, n=len(v), s=min(first_s[x] for x in v), e=max(segs_ok[x]["e"] for x in v),
                k=kind_of(J[v[0]])) for k, v in g.items()]
    return sorted(out, key=lambda r: r["s"])


def telemetry():
    """Compact copy of docs/ops/telemetry/latest.json (schema telemetry.v1, telemetry agent; rewritten every 60 s)."""
    try:
        d = json.loads((ROOT / "docs/ops/telemetry/latest.json").read_text())
    except Exception as e:                                                # noqa: BLE001
        return dict(error=f"{type(e).__name__}: {e}"[:200])
    out = dict(schema=d.get("schema"), t=d.get("t"), ts=d.get("ts"), boxes={})
    for b, v in (d.get("boxes") or {}).items():
        out["boxes"][b] = dict(
            state=v.get("state"), cpu=v.get("cpu_pct"), load=v.get("load_ratio"), mem=v.get("mem_avail_pct"),
            disk=v.get("disk_pct"), nproc=v.get("nproc"), err=v.get("err"),
            gpus=[dict(i=g.get("index"), u=g.get("util14"), mem=g.get("mem_used_mib"), job=g.get("job"),
                       a5=g.get("util_avg5"), a30=g.get("util_avg30"), su=g.get("series_util")) for g in v.get("gpus") or []],
            jobs=[dict(id=j.get("id"), rpm5=j.get("replies_per_min_5"), rpm30=j.get("replies_per_min_30"), n=j.get("samples"),
                       bound=j.get("bound"), conc=j.get("conc")) for j in v.get("jobs") or []])
    return out


# ------------------------------------------------------------------ build
def build(force_audit=False):
    t_start = time.time()
    now = time.time()
    jobs_yaml = yaml.load((OPS / "jobs.yaml").read_text(), Loader=LOAD)
    state = json.loads((OPS / "state.json").read_text())
    E = [json.loads(l) for l in open(OPS / "events.jsonl") if l.strip()]
    J = {j["id"]: j for j in jobs_yaml["jobs"]}
    base = simulate(jobs_yaml, state, now)
    eta, stuck, held, endt = summarize(base, jobs_yaml)
    # lanes
    seen = state.get("boxes_seen") or {}
    lanes = []
    stops = {e["box"]: e["t"] for e in base.events if e["event"] == "box-stopped"}
    for b, v in O.BOXES.items():
        if not isinstance(v, dict) or "gpus" not in v:
            continue
        for g in range(int(v["gpus"])):
            g = str(g)
            sv = (seen.get(b) or {})
            gv = (sv.get("gpus") or {}).get(g) or {}
            cur = None
            for jid, s in state["jobs"].items():
                if s.get("status") == "running" and s.get("box") == b and g in [str(x) for x in s.get("gpus") or []]:
                    cur = dict(id=jid, s=s.get("started"), est_end=s.get("est_end"), sim_end=next((x["e"] for x in base.segs if x["id"] == jid), None),
                               overrun=jid in base.overrun, preempting=bool(s.get("preempting")), hung=bool(s.get("hung")))
            nxt = [dict(id=x["id"], s=x["t"], e=next((sg["e"] for sg in base.segs if sg["id"] == x["id"] and sg["s"] == x["t"]), None))
                   for x in base.starts if x["box"] == b and g in x["gpus"]]
            lanes.append(dict(lane=f"{b}:{g}", box=b, gpu=g, type=v.get("type"), eval_only=bool(v.get("eval_only")),
                              ec2=sv.get("ec2", "not yet seen by the daemon"), ready=bool(sv.get("ready")), mem=gv.get("mem"),
                              claim=gv.get("claim"), current=cur, next=nxt[:4], n_planned=len(nxt),
                              stop=stops.get(b), free_at=max([x["e"] or 0 for x in nxt] + [(cur["sim_end"] or 0) if cur else 0]) or None))
    ondeck = [dict(id=x["id"], s=x["t"], lane=f"{x['box']}:{','.join(x['gpus'])}" if x["box"] != "local" else "firo CPU",
                   pri=J[x["id"]].get("priority"), kind=kind_of(J[x["id"]]), model=model_of(x["id"]),
                   preempts=next((e["job"] for e in base.events if e["event"] == "preempt" and e.get("for_job") == x["id"] and e["t"] <= x["t"]), None))
              for x in base.starts][:15]
    # critical path (to everything done)
    crit = []
    if endt:
        last = max((k for k in endt if endt[k] > now), key=lambda k: endt[k], default=None)
        k, seen_ids = last, set()
        segs = {sg["id"]: sg for sg in base.segs if sg["how"] != "preempted"}
        while k and k not in seen_ids:
            seen_ids.add(k)
            sg = segs.get(k)
            if not sg:
                break
            deps = [d for d in ((J.get(k) or {}).get("deps") or {}).get("jobs", []) if d in endt]
            dmax = max(deps, key=lambda d: endt[d], default=None)
            why, nk = None, None
            if dmax and endt[dmax] >= sg["s"] - 300 and endt[dmax] > now:
                why, nk = f"waits for {dmax}", dmax
            elif sg["s"] <= now + 90:
                why = "running now" if k in state["jobs"] and state["jobs"][k].get("status") == "running" else "starts now"
            else:
                prev = [x for x in base.segs if x["box"] == sg["box"] and set(x["gpus"]) & set(sg["gpus"]) and abs(x["e"] - sg["s"]) < 300 and x["id"] != k]
                why = f"waits for a GPU ({sg['box']}:{','.join(sg['gpus'])})"
                nk = prev[0]["id"] if prev else None
            crit.append(dict(id=k, s=sg["s"], e=sg["e"], lane=f"{sg['box']}:{','.join(sg['gpus'])}", why=why, kind=kind_of(J[k]) if k in J else "?"))
            k = nk
    # training chains: each unfinished training job and every job that depends on it (transitively)
    rdeps = {}
    for jid, j in J.items():
        if j.get("cancel") or j.get("every_min"):
            continue
        for d in (j.get("deps") or {}).get("jobs") or []:
            rdeps.setdefault(d, []).append(jid)
    segs_ok = {}
    for sg in base.segs:
        if sg["how"] != "preempted":
            segs_ok[sg["id"]] = sg
    first_s = {}
    for sg in base.segs:
        first_s[sg["id"]] = min(first_s.get(sg["id"], 9e18), sg["s"] or 9e18)
    chains = []
    for jid, j in J.items():
        if kind_of(j) != "train" or j.get("cancel") or j.get("hold") or state["jobs"].get(jid, {}).get("status") == "done":
            continue
        D, todo = [], list(rdeps.get(jid, []))
        while todo:
            x = todo.pop()
            if x not in D:
                D.append(x); todo += rdeps.get(x, [])
        D = [x for x in D if x in segs_ok]
        if jid not in segs_ok:
            continue
        # dependency-only finish: longest est path from the training end (each step + one tick), GPUs unlimited
        memo = {}

        def fin(x):
            if x in memo:
                return memo[x]
            ds = [d for d in (J[x].get("deps") or {}).get("jobs") or [] if d in D or d == jid]
            st0 = max([fin(d) for d in ds] + [now]) + (TURNOVER if ds else 0)
            memo[x] = st0 + 3600 * float(J[x].get("est_hours", 1))
            return memo[x]
        memo[jid] = segs_ok[jid]["e"]
        dep_only = max([fin(x) for x in D] + [memo[jid]])
        last = max([segs_ok[x]["e"] for x in D] + [segs_ok[jid]["e"]])
        chains.append(dict(train=jid, model=model_of(jid), pri=j.get("priority"), ts=first_s.get(jid), te=segs_ok[jid]["e"],
                           n=len(D), gpu_h=round(sum(float(J[x].get("est_hours", 1)) for x in D), 1),
                           ds=min([first_s[x] for x in D], default=None), de=last, dep_only=dep_only,
                           gpu_wait_h=round((last - dep_only) / 3600, 2), stages=_stages(D, J, segs_ok, first_s)))
    chains.sort(key=lambda c: -c["de"])
    # what-ifs
    whatif = []
    for n in (4, 8, 16, 32):
        sim = simulate(jobs_yaml, state, now, extra=n)
        e2, _, _, _ = summarize(sim, jobs_yaml)
        whatif.append(dict(n=n, eta={m: e2[m]["eta"] for m in e2}))
    # audit (cached 15 min)
    aud = None
    if AUDIT_CACHE.exists() and not force_audit:
        try:
            aud = json.loads(AUDIT_CACHE.read_text())
            if now - aud["computed"] > 900:
                aud = None
        except Exception:                                                 # noqa: BLE001
            aud = None
    if aud is None:
        aud = idle_audit(now)
        AUDIT_CACHE.parent.mkdir(exist_ok=True)
        AUDIT_CACHE.write_text(json.dumps(aud))
    aud = dict(aud, past=[p[:4] + [p[4].split(" (")[0]] for p in aud.get("past", [])])   # short source tags
    # jobs referenced (compact)
    ref = {x["id"] for x in base.segs} | {x["id"] for x in ondeck} | set(stuck) | set(held) | {c["id"] for c in crit}
    ref |= {l["current"]["id"] for l in lanes if l["current"]}
    jobs = {}
    for jid in sorted(ref):
        j = J.get(jid)
        if not j:
            continue
        s = state["jobs"].get(jid, {})
        sim_s = base.js(jid)
        jobs[jid] = dict(p=j.get("priority"), k=kind_of(j), m=model_of(jid), h=j.get("est_hours"), g=j.get("gpus", 1),
                         st=s.get("status", "pending"), why=(s.get("why") or "")[:120], simst=sim_s.get("status"),
                         simwhy=(sim_s.get("why") or "")[:120] if (sim_s.get("why") or "") != (s.get("why") or "") else "", deps=((j.get("deps") or {}).get("jobs") or [])[:8],
                         box=j.get("box", "any"), np=bool(j.get("no_preempt")), note=(j.get("note") or "")[:140],
                         eo=O.eval_ok(j), pre=s.get("preempted_n", 0))
    # plain-English job descriptions and objectives, reused from the earlier page builder (string table keeps it small)
    try:
        import functools
        sys.path.insert(0, str(ROOT / "docs/site"))
        import build_gpuq_page as P
        if not hasattr(P.cells_of, "cache_info"):
            P.cells_of = functools.lru_cache(None)(P.cells_of)
    except Exception:                                                     # noqa: BLE001
        P = None
    strs, sidx = [], {}

    def S(x):
        x = x if isinstance(x, str) else json.dumps(x)
        if x not in sidx:
            sidx[x] = len(strs); strs.append(x)
        return sidx[x]
    objectives = []   # 12:45 PM ET: the objectives panel is dropped (HYP definitions predate amendments 2f-2m)
    if P:
        for jid in jobs:
            try:
                inf = P.info(J[jid])
                jobs[jid].update(t=P.TITLE(dict(id=jid)), d=[S(inf["model"]), S(inf["prompt"]), S(inf["case"]), S(inf["data"]), S(inf["cube"] or "")],
                                 pu=inf["purpose"])
            except Exception:                                             # noqa: BLE001
                pass
        for hid, title, con in P.HYP:
            ids = [k for k, v in jobs.items() if hid in (v.get("pu") or []) and k in endt and endt[k] > now]
            objectives.append(dict(id=hid, title=title, con=con, n=len(ids), eta=max([endt[k] for k in ids], default=None),
                                   held=[h for h in held if hid in (P.info(J[h])["purpose"] if h in J else [])]))
    tele = telemetry()
    plan = [[x["id"], f"{x['box']}:{','.join(x['gpus'])}" if x["box"] != "local" else "local", round(x["s"]), round(x["e"]), x["how"]]
            for x in base.segs if x["box"] != "local" or True]
    data = dict(generated_at=now, generated_et=ets(now, "%a %Y-%m-%d %-I:%M %p ET"), state_updated=state.get("updated"),
                build_s=None, lanes=lanes, ondeck=ondeck, critical=crit, eta=eta, whatif=whatif, jobs=jobs, plan=plan,
                stuck=stuck, held=held, chains=chains, strs=strs, objectives=[], eta_rows=ETA_ROWS, telemetry=tele, audit=aud, est_check=est_check(jobs_yaml, E, now - 86400),
                preempt=jobs_yaml.get("preempt"), local_client=jobs_yaml.get("local_client"),
                constants=dict(turnover_s=TURNOVER, preempt_end_s=PREEMPT_END, restart_s=RESTART, foreign_hold_s=FOREIGN_HOLD),
                sim_events=[[round(e["t"]), e["event"], e.get("job"), e.get("for_job") or e.get("box")] for e in base.events
                            if e["event"] in ("preempt", "box-stopped", "box-idle")][:200])
    data["build_s"] = round(time.time() - t_start, 2)
    txt = json.dumps(data, separators=(",", ":"), default=lambda o: None)
    tmp = OUT.with_suffix(".tmp")
    tmp.write_text(txt)
    tmp.replace(OUT)
    print(f"wrote {OUT.relative_to(ROOT)} {len(txt)/1024:.0f} KB in {data['build_s']} s;",
          "ETA:", {m: ets(v["eta"]) for m, v in eta.items()}, "stuck", len(stuck), "held", len(held))
    return data


# ------------------------------------------------------------------ self-test (known answers)
def selftest():
    """Synthetic queue on real box names; expected schedule computed by hand."""
    t0 = 1_800_000_000.0
    seen = {b: {"ec2": "running", "ready": True, "gpus": {str(g): {"mem": 0, "procs": 0, "claim": None}
                                                         for g in range(int(v["gpus"]))}}
            for b, v in O.BOXES.items() if isinstance(v, dict) and "gpus" in v and b in ("firo", "gpubox-3")}
    ev = lambda i, p, h, **k: dict(id=i, priority=p, gpus=1, est_hours=h, box="any", script="scripts/orchestrator/serve_and_run.sh", **k)
    tr = lambda i, p, h, **k: dict(id=i, priority=p, gpus=1, est_hours=h, box="any", script="scripts/orchestrator/train_on_box.sh", **k)
    jobs = {"preempt": {"enabled": True, "max_priority": 40, "min_remaining_min": 20, "rate_min": 3, "max_per_hour": 12},
            "jobs": [ev("A", 50, 2.0), tr("T", 30, 1.0, deps={"jobs": ["A"]}), ev("B", 50, 1.0), ev("C", 35, 1.0, deps={"jobs": ["T"]})]}
    state = {"jobs": {}, "boxes": {}, "boxes_seen": seen}
    # boxes present: firo (1 GPU, any job) and gpubox-3 (eval-only). Expected:
    # t0: A (pri 50) -> firo (first in SCHED); B -> gpubox-3. T waits for A.
    # A ends t0+2h -> T (train) can only go to firo: starts t0+2h+60s, ends t0+3h+60s.
    # B ends t0+1h on gpubox-3. C (eval, pri 35) waits for T, starts t0+3h+120s on firo or gpubox-3 (gpubox-3 is
    #   stopped after 20 idle min, at t0+1h+60s+20min; firo is never stopped) -> firo, ends t0+4h+120s.
    sim = simulate(jobs, state, t0)
    got = {x["id"]: (x["box"], round(x["t"] - t0)) for x in sim.starts}
    exp = {"A": ("firo", 0), "B": ("gpubox-3", 0), "T": ("firo", 7260), "C": ("firo", 10860 + 60)}
    stops = [(e["job"] or e.get("box"), round(e["t"] - t0)) for e in sim.events if e["event"] == "box-stopped"]
    print("test 1 starts", got, "expected", exp, "->", "PASS" if got == exp else "FAIL")
    print("test 1 box stops", stops)
    # test 2: preemption. firo busy with a long eval E (pri 60, 3 h); a Granite eval G (pri 36) becomes ready at t0.
    jobs2 = {"preempt": jobs["preempt"], "jobs": [ev("E", 60, 3.0), ev("G", 36, 1.0, deps={"after_et": None} if False else {})]}
    st2 = {"jobs": {"E": {"status": "running", "attempts": 1, "box": "firo", "gpus": ["0"], "started": t0 - 3600,
                          "est_end": t0 + 7200, "pid": 0}}, "boxes": {}, "boxes_seen": {"firo": seen["firo"]}}
    st2["boxes_seen"]["firo"]["gpus"]["0"].update(mem=40000, procs=1)
    sv = dict(O.BOXES)
    try:
        for b in list(O.BOXES):
            if b not in ("firo",) and isinstance(O.BOXES[b], dict):
                pass
        sim2 = simulate(jobs2, st2, t0)
    finally:
        pass
    got2 = {x["id"]: (x["box"], round(x["t"] - t0)) for x in sim2.starts}
    pe = [(e["job"], e.get("for_job"), round(e["t"] - t0)) for e in sim2.events if e["event"] == "preempt"]
    # expected: preempt E at t0 for G; E gone at t0+120; G starts at next tick t0+180 (end+60); G ends t0+180+3600;
    # E resumes at t0+3600+180+60 with remaining 7200-120+360 s.
    exp2 = {"G": ("firo", 180), "E": ("firo", 180 + 3600 + 60)}
    print("test 2 preempt", pe, "starts", got2, "expected", exp2, "->", "PASS" if got2 == exp2 and pe and pe[0][:2] == ("E", "G") else "FAIL")
    e_end = [x for x in sim2.segs if x["id"] == "E" and x["how"] == "done"]
    print("test 2 E resumed end", round(e_end[0]["e"] - t0) if e_end else None, "expected", 180 + 3600 + 60 + 7200 - 120 + 360)
    # test 3: a file dep written by a queued training job (env OUT), and a cancelled running job.
    #   firo runs Z (cancelled) -> killed, ends t0+60; X (train, OUT results/sft/run-selftest-x) waits for a GPU: gpubox-3 is
    #   eval-only, so X starts on firo at the tick after Z ends (t0+120); X 1 h -> ends t0+3720; Y (eval, needs
    #   results/sft/run-selftest-x/adapter/adapter_config.json) starts t0+3780 on firo (first in SCHED).
    jobs3 = {"jobs": [dict(tr("X", 30, 1.0), env={"OUT": "results/sft/run-selftest-x"}),
                      ev("Y", 31, 0.5, deps={"files": ["results/sft/run-selftest-x/adapter/adapter_config.json"]}),
                      ev("Z", 50, 2.0, cancel=True)]}
    seen3 = {"firo": {"ec2": "running", "ready": True, "gpus": {"0": {"mem": 40000, "procs": 1, "claim": None}}}}
    st3 = {"jobs": {"Z": {"status": "running", "attempts": 1, "box": "firo", "gpus": ["0"], "started": t0 - 600,
                          "est_end": t0 + 6600, "pid": 0}}, "boxes": {}, "boxes_seen": seen3}
    sim3 = simulate(jobs3, st3, t0)
    got3 = {x["id"]: (x["box"], round(x["t"] - t0)) for x in sim3.starts}
    exp3 = {"X": ("firo", 120), "Y": ("firo", 3780)}
    print("test 3 starts", got3, "Z", sim3.js("Z")["status"], "expected", exp3, "Z cancelled ->",
          "PASS" if got3 == exp3 and sim3.js("Z")["status"] == "cancelled" else "FAIL")


def replay(t_et: str, jobs_copy: str, window_min: float = 12):
    """Known-answer check on a busy past moment: rebuild the queue state at t_et from events.jsonl (job statuses,
    running jobs' box/GPUs/start), take jobs.yaml as it was then (a versions/ copy; cancel flags whose `cancelled`
    event came after t_et are removed; preemption off if the copy's preempt note post-dates t_et is NOT inferred: pass
    the right copy), simulate, and compare its starts in the next window_min minutes with the daemon's real starts.
    Jobs that really failed in the window cannot be foreseen (the sim assumes success); they are listed."""
    T = dt.datetime.strptime(t_et, "%Y-%m-%d %H:%M:%S").replace(tzinfo=ET).timestamp()
    jy = yaml.load(Path(jobs_copy).read_text(), Loader=LOAD)
    E = [json.loads(l) for l in open(OPS / "events.jsonl") if l.strip()]
    canc_t = {e["job"]: e["t"] for e in E if e["event"] == "cancelled"}
    for j in jy["jobs"]:
        if j.get("cancel") and canc_t.get(j["id"], 0) > T:
            j.pop("cancel")
    ids = {j["id"] for j in jy["jobs"]}
    st = {}
    for e in E:
        if e["t"] > T or e.get("dry_run") or not e.get("job"):
            continue
        jid, ev = e["job"], e["event"]
        s = st.setdefault(jid, {"status": "pending", "attempts": 0})
        if ev == "start":
            s.update(status="running" if e.get("box") != "local" or True else "running", box=e.get("box"), gpus=[str(g) for g in e.get("gpus") or []],
                     started=e["t"], attempts=e.get("attempt", s["attempts"] + 1), pid=None)
            jj = next((x for x in jy["jobs"] if x["id"] == jid), {})
            s["est_end"] = e["t"] + 3600 * float(jj.get("est_hours", 1))
        elif ev == "done":
            s.update(status="done", ended=e["t"])
        elif ev == "fail":
            s.update(status="failed" if e.get("final") else "retry_wait", ended=e["t"])
        elif ev == "retry":
            s["next_try"] = e["t"] + 300 * 2 ** (max(s.get("attempts", 1), 1) - 1)
        elif ev == "preempted":
            s.update(status="pending", why="preempted")
        elif ev == "cancelled":
            s["status"] = "cancelled"
        elif ev.startswith("tracked-"):
            s["status"] = ev.split("-", 1)[1]
    # a job that ended between its last event and T is still "running" in our view: end it at its rc-file mtime
    for jid, s in st.items():
        if s["status"] == "running":
            rc = sorted(glob.glob(str(ROOT / f"logs/orch/{jid}.a{s.get('attempts', 1)}.rc")))
            if rc and s["started"] <= os.path.getmtime(rc[0]) <= T:
                s.update(status="done", ended=os.path.getmtime(rc[0]))
    launch = {}
    try:
        launch = json.loads(AUDIT_CACHE.read_text()).get("launch", {})
    except Exception:                                                     # noqa: BLE001
        pass
    seen = {}
    for b, v in O.BOXES.items():
        if not isinstance(v, dict) or "gpus" not in v or launch.get(b, 0) > T:
            continue
        # the daemon reads boxes.json only at start: a box launched today counts only after a daemon-start after its launch
        if launch.get(b, 0) > T - 86400 and not any(e["event"] == "daemon-start" and launch[b] < e["t"] <= T for e in E):
            continue
        seen[b] = {"ec2": "running", "ready": True, "gpus": {str(g): {"mem": 0, "procs": 0, "claim": None} for g in range(int(v["gpus"]))}}
    state = {"jobs": {k: v for k, v in st.items() if k in ids}, "boxes": {}, "boxes_seen": seen}
    sim = simulate(jy, state, T)
    W = T + 60 * window_min
    got = [(round(x["t"] - T), x["id"], f"{x['box']}:{','.join(x['gpus'])}") for x in sim.starts if x["t"] <= W and x["box"] != "local"]
    real = [(round(e["t"] - T), e["job"], f"{e['box']}:{','.join(map(str, e['gpus']))}") for e in E
            if T <= e["t"] <= W and e["event"] == "start" and e.get("box") not in (None, "local") and not e.get("dry_run")]
    fails = [(e["job"], round(e["t"] - T)) for e in E if T <= e["t"] <= W and e["event"] == "fail"]
    gj, rj = {g[1] for g in got}, {r[1] for r in real}
    print(f"replay at {t_et} ET, window {window_min} min, jobs.yaml {jobs_copy}, boxes {sorted(seen)}")
    print("  real starts:", real)
    print("  sim  starts:", got)
    print(f"  same jobs started: {len(gj & rj)}/{len(rj)}; sim-only {sorted(gj - rj)}; real-only {sorted(rj - gj)}")
    same_place = sum(1 for r in real for g in got if r[1] == g[1] and r[2] == g[2])
    print(f"  same job on the same GPU: {same_place}/{len(real)}; real failures in the window (not foreseeable): {fails}")
    return got, real


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--audit", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--replay", nargs=2, metavar=("YYYY-MM-DD HH:MM:SS", "JOBS_COPY"))
    a = ap.parse_args()
    if a.replay:
        replay(*a.replay)
    elif a.selftest:
        selftest()
    else:
        build(force_audit=a.audit)
