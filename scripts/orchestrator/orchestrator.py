#!/usr/bin/env python3
"""GPU-queue orchestrator daemon (Claude, GPU-queue executor, 2026-12-16; Peter's orchestration requirements via main
~7:40 PM ET). Runs on firo; never schedules on firo's GPU and never stops firo. See scripts/orchestrator/README.md.

Every --interval seconds:
  1. reads each gpubox (docs/ops/boxes.json, by name; never the shared tag): EC2 state, nvidia-smi memory and compute
     processes per GPU, /home/ubuntu/GPU_CLAIMS/gpu<N>;
  2. updates job states: orchestrator jobs by pid + rc file; tracked jobs (other agents) by pgrep on firo / done files;
  3. marks a running job HUNG when none of its log and progress files has grown for --hung-min minutes (event only);
  4. starts the highest-priority ready job that fits on free GPUs (claims them first; lower-priority jobs backfill);
     retries a failed job with backoff (5 min x 2^(n-1)) up to max_retries;
  5. stops a gpubox (aws ec2 stop-instances, never terminate) after --idle-min minutes with no running job, no tracked
     reservation, no GPU process and no pending job that could ever run there (--dry-stop: log only);
  4b. v5 PREEMPT (Peter 2026-12-17 ~11:45 AM ET, via main; off unless jobs.yaml has `preempt: {enabled: true}`): when a
     job with priority < preempt.max_priority (Granite, 40) is ready but no GPU fits, stop ONE running orchestrator EVAL
     job (script serve_and_run.sh) with priority >= max_priority that is more than min_remaining_min from its est_end:
     the lowest priority, then the most remaining time. SIGTERM to its process group (serve_and_run's EXIT trap stops
     its vLLM), status back to `pending` with its outputs kept (eval.allpairs resumes: done samples are skipped). Never
     a training job (train_on_box.sh), a tracked job, a CPU job or a `no_preempt: true` job. Rate: one at a time (the
     next only after the previous victim has ended), >= rate_min minutes apart, <= max_per_hour. Events preempt /
     preempted.
  4c. v9: boxes where a job ended (claim released) this tick are re-probed before the launch pass, so a freed GPU is
     refilled in the same tick.
  5b. v10 PRE-STOP SYNC GATE (Peter via main, 2026-12-18 ~12:25 AM ET): before stop-instances, scripts/orchestrator/
     prestop_sync.sh <box> runs in the background (rsync --ignore-existing, box -> firo, results/ and logs/ of the box's
     benchbook-labs and benchbook-gpuq copies, then an rsync -n --itemize-changes verify). The box is stopped only after
     it exits 0 for the current idle period; otherwise event stop-blocked-sync and the box stays up (retry after 30 min).
  4d. v10 CHEAP FIRST (Peter via main, 2026-12-18): a job that may go to several boxes tries single-GPU boxes (firo,
     g6e.xlarge) before a GPU of a multi-GPU box (g6e.12xlarge), so the 4-GPU boxes drain first and stop. --idle-min
     default 20 -> 10.
  6. writes docs/ops/orchestrator/state.json, appends docs/ops/orchestrator/events.jsonl, regenerates
     docs/ops/gpu-queue-status.md.

    python3 scripts/orchestrator/orchestrator.py [--once] [--dry-run] [--dry-stop] [--jobs F] [--state F] [--events F]
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import shlex
import signal
import subprocess
import sys
import time
from pathlib import Path
from zoneinfo import ZoneInfo

import yaml

ROOT = Path("/home/ubuntu/benchbook-labs")
ET = ZoneInfo("America/New_York")
KEY = "/home/ubuntu/.ssh/id_ed25519_gpubox"
SSH = ["ssh", "-i", KEY, "-o", "StrictHostKeyChecking=accept-new", "-o", "ConnectTimeout=15", "-o", "BatchMode=yes"]
BOXES = json.loads((ROOT / "docs/ops/boxes.json").read_text())
GPUBOXES = [b for b in BOXES if b.startswith("gpubox-")]
# v3 (main 2026-12-17 ~5:50 AM ET): firo's GPU 0 is schedulable for GPU jobs too (first choice: firo runs anyway), through
# SSH to its own private IP and the separate work dir /home/ubuntu/benchbook-gpuq, with the same claim / process checks.
# firo is never stopped by the idle rule (that loop covers GPUBOXES only).
SCHED = (["firo"] if "firo" in BOXES else []) + GPUBOXES
# v6 (2026-12-17 ~11:57 AM ET, eval-box subagent; Peter approved six g6e.xlarge eval-only boxes gpubox-3..8): a box with
# `"eval_only": true` in boxes.json takes only eval jobs: script serve_and_run.sh, no "train" in the script name or job
# id, no `kind: train`. Training (train_on_box.sh), perturb_on_box.sh and GPU `command:` jobs never go there, and a job
# that cannot run there neither keeps it awake (idle rule) nor preempts a job on it.
EVAL_ONLY = {b for b, v in BOXES.items() if isinstance(v, dict) and v.get("eval_only")}


def eval_ok(j: dict) -> bool:
    sc = os.path.basename(j.get("script") or "")
    return sc in ("serve_and_run.sh", "serve_and_run_local.sh") and "train" not in sc and "train" not in j.get("id", "") and j.get("kind") != "train"


def fits_box(j: dict, b: str) -> bool:
    if b in EVAL_ONLY and not eval_ok(j):
        return False
    # v8: a box may list the models it can serve (e.g. 24 GB GPUs); a job whose env MODEL is not listed never goes there
    allowed = BOXES[b].get("models") if isinstance(BOXES.get(b), dict) else None
    return not allowed or (j.get("env") or {}).get("MODEL") in allowed


# v8 (2026-12-17 12:39 PM ET, eval-box subagent): boxes.json is re-read at every tick when it changed (new boxes are
# scheduled without a daemon restart; existing boxes keep their index, so LPORTs are stable as long as boxes are only
# appended). Spot boxes (`"spot": true`): the EC2 2-minute interruption notice (IMDS spot/instance-action) makes the box
# not READY (no new jobs), and a job on a spot box that ends rc != 0 while a notice was seen or the box is no longer
# running goes back to `pending` (event spot-interrupted; attempt not counted; outputs kept, allpairs resumes).
_BOXES_MTIME = (ROOT / "docs/ops/boxes.json").stat().st_mtime


def reload_boxes() -> bool:
    global BOXES, GPUBOXES, SCHED, EVAL_ONLY, _BOXES_MTIME
    p = ROOT / "docs/ops/boxes.json"
    try:
        m = p.stat().st_mtime
        if m == _BOXES_MTIME:
            return False
        nb = json.loads(p.read_text())
    except Exception:                                            # noqa: BLE001  (half-written file: next tick)
        return False
    ng = [b for b in nb if b.startswith("gpubox-")]
    if ng[:len(GPUBOXES)] != GPUBOXES:                           # a box removed or reordered: keep the old list
        return False
    BOXES, GPUBOXES, _BOXES_MTIME = nb, ng, m
    SCHED = (["firo"] if "firo" in BOXES else []) + GPUBOXES
    EVAL_ONLY = {b for b, v in BOXES.items() if isinstance(v, dict) and v.get("eval_only")}
    return True


def cost_rank(b: str) -> int:
    """v10: 0 for a single-GPU box (firo, g6e.xlarge), 1 for a GPU of a multi-GPU box (g6e.12xlarge, ~$10.5/h)."""
    return 1 if int((BOXES.get(b) or {}).get("gpus", 1)) > 1 else 0


def is_spot(b: str | None) -> bool:
    return bool(b) and isinstance(BOXES.get(b), dict) and bool(BOXES[b].get("spot"))


# v7 (2026-12-17 12:13 PM ET, eval-box subagent; Peter via main: firo's CPU is saturated): when jobs.yaml has
# `local_client: {enabled: true, boxes: [..] | eval_only}`, a serve_and_run.sh job launched on one of those boxes runs
# scripts/orchestrator/serve_and_run_local.sh instead (same env/args; the eval client runs on the box, outputs synced
# back to firo every minute). Off unless enabled; re-read every launch (no restart needed to switch).
def local_client_on(jobs_path: Path, box: str) -> bool:
    try:
        c = (yaml.safe_load(jobs_path.read_text()) or {}).get("local_client") or {}
    except Exception:                                            # noqa: BLE001
        return False
    if not c.get("enabled"):
        return False
    bx = c.get("boxes", "eval_only")
    return box in EVAL_ONLY if bx == "eval_only" else box in (bx or [])
LOGDIR = ROOT / "logs/orch"


def now() -> float:
    return time.time()


def et(t: float | None = None) -> str:
    return dt.datetime.fromtimestamp(t if t is not None else now(), ET).strftime("%a %Y-%m-%d %-I:%M:%S %p %Z")


def et_short(t: float | None) -> str:
    return "-" if not t else dt.datetime.fromtimestamp(t, ET).strftime("%a %-I:%M %p")


def parse_et(s: str) -> float:
    return dt.datetime.strptime(s, "%Y-%m-%d %H:%M").replace(tzinfo=ET).timestamp()


def sh(cmd: list[str] | str, timeout: int = 40) -> tuple[int, str]:
    try:
        p = subprocess.run(cmd, shell=isinstance(cmd, str), capture_output=True, text=True, timeout=timeout)
        return p.returncode, p.stdout
    except subprocess.TimeoutExpired:
        return 124, ""


class Orchestrator:
    def __init__(self, a):
        self.a = a
        self.jobs_path, self.state_path, self.events_path = Path(a.jobs), Path(a.state), Path(a.events)
        self.state = json.loads(self.state_path.read_text()) if self.state_path.exists() else {"jobs": {}, "boxes": {}}
        self.state.setdefault("jobs", {}); self.state.setdefault("boxes", {})
        self.procs: dict[int, subprocess.Popen] = {}

    # ---------------------------------------------------------------- records
    def event(self, ev: str, job: str | None = None, **kw):
        rec = {"ts": et(), "t": round(now()), "event": ev, **({"job": job} if job else {}), **kw,
               **({"dry_run": True} if self.a.dry_run else {})}
        with open(self.events_path, "a") as f:
            f.write(json.dumps(rec) + "\n")
        print(json.dumps(rec), flush=True)

    def save(self):
        self.state["updated"] = et()
        tmp = self.state_path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.state, indent=1))
        tmp.replace(self.state_path)

    # ---------------------------------------------------------------- boxes
    def read_box(self, name: str) -> dict:
        b = BOXES[name]
        rc, out = sh(["aws", "ec2", "describe-instances", "--region", "us-east-1", "--instance-ids", b["instance"],
                      "--query", "Reservations[0].Instances[0].State.Name", "--output", "text"])
        st = out.strip() if rc == 0 else "unknown"
        info = {"ec2": st, "gpus": {}, "ready": False}
        if st != "running":
            return info
        ready = ("test -x /home/ubuntu/benchbook-labs/.venv/bin/vllm && echo READY; " if name == "firo"   # no marker on firo
                 else "test -f /home/ubuntu/GPUBOX_READY && echo READY; ")
        script = (ready +
                  "nvidia-smi --query-gpu=index,uuid,memory.used --format=csv,noheader,nounits; echo ---; "
                  "nvidia-smi --query-compute-apps=gpu_uuid,pid --format=csv,noheader; echo ---; "
                  "for f in /home/ubuntu/GPU_CLAIMS/gpu*; do [ -f $f ] && echo \"$(basename $f) $(cat $f)\"; done; true")
        if is_spot(name):   # v8: IMDSv2 spot/instance-action -> "SPOTNOTICE 200" when the 2-minute notice is out
            script += ("; T=$(curl -s -m 2 -X PUT http://169.254.169.254/latest/api/token "
                       "-H 'X-aws-ec2-metadata-token-ttl-seconds: 60'); echo SPOTNOTICE $(curl -s -m 2 -o /dev/null "
                       "-w '%{http_code}' -H \"X-aws-ec2-metadata-token: $T\" "
                       "http://169.254.169.254/latest/meta-data/spot/instance-action)")
        rc, out = sh(SSH + [f"ubuntu@{b['ip']}", script])
        if rc != 0:
            info["ssh"] = f"rc {rc}"
            return info
        lines = out.splitlines()
        info["ready"] = bool(lines and lines[0] == "READY")
        if "SPOTNOTICE 200" in lines:                            # v8: interruption notice: no new jobs here
            info["ready"], info["spot_notice"] = False, True
        lines = [ln for ln in lines if not ln.startswith("SPOTNOTICE")]
        sec, uu = 0, {}
        for ln in lines[1 if lines and lines[0] == "READY" else 0:]:   # v8: not info["ready"] (a spot notice clears it)
            if ln == "---":
                sec += 1; continue
            if sec == 0 and ln.strip():
                i, u, m = [x.strip() for x in ln.split(",")]
                info["gpus"][i] = {"mem": int(m), "procs": 0, "claim": None}; uu[u] = i
            elif sec == 1 and ln.strip():
                u = ln.split(",")[0].strip()
                if u in uu:
                    info["gpus"][uu[u]]["procs"] += 1
            elif sec == 2 and ln.strip():
                g, _, c = ln.partition(" ")
                gi = g.replace("gpu", "")
                if gi in info["gpus"]:
                    info["gpus"][gi]["claim"] = c.strip()
        return info

    # ---------------------------------------------------------------- jobs
    def load_jobs(self) -> list[dict]:
        d = yaml.safe_load(self.jobs_path.read_text()) or {}
        jobs = d.get("jobs") or []
        ids = [j["id"] for j in jobs]
        dup = {i for i in ids if ids.count(i) > 1}
        if dup:
            raise SystemExit(f"duplicate job ids in {self.jobs_path}: {sorted(dup)}")
        return sorted(jobs, key=lambda j: (j.get("priority", 999), ids.index(j["id"])))

    def js(self, jid: str) -> dict:
        return self.state["jobs"].setdefault(jid, {"status": "pending", "attempts": 0})

    def tracked_status(self, j: dict) -> str:
        t = j.get("track") or {}
        if t.get("done_file") and (ROOT / t["done_file"]).exists() and not self._pgrep(t.get("pgrep")):
            return "done"
        if t.get("pgrep") and self._pgrep(t["pgrep"]):
            return "running"
        if t.get("done_when_gone") and self.js(j["id"]).get("seen_running"):
            return "done"
        return "waiting"

    @staticmethod
    def _pgrep(pat: str | None) -> bool:
        return bool(pat) and sh(["pgrep", "-f", pat])[0] == 0

    def reservations(self) -> dict[tuple[str, str], str]:
        """(box, gpu) -> tracked job id, for GPUs other agents hold or will hold."""
        out = {}
        for j in self.jobs:
            t = j.get("track")
            if not t or not t.get("reserve"):
                continue
            st = self.js(j["id"])["status"]
            until = t.get("reserve_until_et")
            active = st == "running" or (st == "waiting" and (not until or now() < parse_et(until)))
            if t.get("release_log") and (ROOT / t["release_log"][0]).exists() and \
                    t["release_log"][1] in (ROOT / t["release_log"][0]).read_text(errors="replace"):
                active = False
            if active:
                for g in t["reserve"].get("gpus", []):
                    out[(t["reserve"]["box"], str(g))] = j["id"]
        return out

    def deps_met(self, j: dict) -> tuple[bool, str]:
        d = j.get("deps") or {}
        for jid in d.get("jobs", []):
            s = self.js(jid)["status"]
            if s != "done":
                return False, f"job {jid} {s}"
        for f in d.get("files", []):
            if not (ROOT / f).exists():
                return False, f"file {f}"
        for pat in d.get("not_running", []):
            if self._pgrep(pat):
                return False, f"process {pat}"
        for rc in d.get("run_complete", []):
            # one run finished (main 2026-12-16 ~8:50 PM ET: depend on the run a job needs, not a whole tracked script):
            # samples.jsonl has >= expected lines AND no eval.allpairs process is writing that run.
            sp = ROOT / rc["run"] / "samples.jsonl"
            try:
                with open(sp, "rb") as f:
                    n = sum(1 for _ in f)
            except OSError:
                n = 0
            if n < int(rc["expected"]):
                return False, f"run {rc['run']} {n}/{rc['expected']}"
            if self._pgrep(f"eval.allpairs run --run .*{rc['run']} "):
                return False, f"run {rc['run']} still has its eval process"
        if d.get("after_et") and now() < parse_et(d["after_et"]):
            return False, f"after {d['after_et']}"
        return True, ""

    def dep_dead(self, j: dict) -> bool:
        """True if a job dependency can never complete (failed for good or cancelled)."""
        for jid in (j.get("deps") or {}).get("jobs", []):
            if self.js(jid)["status"] in ("failed", "cancelled"):
                return True
        return False

    # ---------------------------------------------------------------- running jobs
    def check_running(self, j: dict):
        s = self.js(j["id"])
        pid = s.get("pid")
        alive = False
        if pid in self.procs:                                  # our own child: reap it (no zombies)
            if self.procs[pid].poll() is not None:
                self.procs.pop(pid)
                pid = None
        if pid:
            try:
                os.kill(pid, 0)
                cmd = Path(f"/proc/{pid}/cmdline").read_bytes().decode(errors="replace")
                alive = j["id"] in cmd
            except (ProcessLookupError, FileNotFoundError, PermissionError):
                alive = False
        if alive:
            # v2 hung rule (main 2026-12-16 ~8:45 PM ET): progress = growth of the job's `progress` files only (lines of
            # *.jsonl, e.g. samples.jsonl; bytes of other files), never the job's own log, which grows with tunnel
            # "Connection refused" chatter while a dead server is probed. Jobs without `progress` fall back to their log.
            val = self.progress_value(j, s)
            if val != s.get("prog_val"):
                s["prog_val"], s["prog_t"] = val, now()
            mt = s.get("prog_t") or s["started"]
            s["last_progress"] = mt
            hung = now() - mt > self.a.hung_min * 60
            if hung and not s.get("hung"):
                s["hung"] = True
                self.event("hung", j["id"], box=s.get("box"), gpus=s.get("gpus"),
                           detail=f"no progress-file growth since {et_short(mt)}")
            elif not hung and s.get("hung"):
                s["hung"] = False
                self.event("unhung", j["id"])
            return
        rcf = Path(s["log"]).with_suffix(".rc")
        rc = int(rcf.read_text().strip() or 99) if rcf.exists() else 99
        s.update(ended=now(), rc=rc, pid=None)
        self.release(s)
        b = s.get("box")
        if rc != 0 and is_spot(b):                               # v8: spot interruption -> pending, not failed
            bs = self.state["boxes"].get(b, {})
            gone = bool(bs.get("spot_notice"))
            if not gone:
                _, st = sh(["aws", "ec2", "describe-instances", "--region", "us-east-1", "--instance-ids",
                            BOXES[b]["instance"], "--query", "Reservations[0].Instances[0].State.Name", "--output", "text"])
                gone = st.strip() not in ("running", "")
            if gone:
                s.pop("preempting", None)
                s["attempts"] = max(0, s["attempts"] - 1)
                s.update(status="pending", why="spot interruption", spot_interrupted_n=s.get("spot_interrupted_n", 0) + 1)
                self.event("spot-interrupted", j["id"], box=b, gpus=s.get("gpus"), rc=rc)
                return
        if s.pop("preempting", None):                          # v5: stopped by preemption -> pending, outputs kept
            s["attempts"] = max(0, s["attempts"] - 1)
            s.update(status="pending", why="preempted", preempted_n=s.get("preempted_n", 0) + 1)
            self.event("preempted", j["id"], box=s.get("box"), gpus=s.get("gpus"), rc=rc)
            return
        if rc == 0:
            s["status"] = "done"
            self.event("done", j["id"], box=s.get("box"), gpus=s.get("gpus"), hours=round((now() - s["started"]) / 3600, 2))
        elif s["attempts"] <= j.get("max_retries", 1):
            back = 300 * 2 ** (s["attempts"] - 1) * self.a.backoff_scale
            s.update(status="retry_wait", next_try=now() + back)
            self.event("fail", j["id"], rc=rc, log=s["log"])
            self.event("retry", j["id"], attempt=s["attempts"] + 1, at=et_short(s["next_try"]))
        else:
            s["status"] = "failed"
            self.event("fail", j["id"], rc=rc, log=s["log"], final=True)

    @staticmethod
    def progress_value(j: dict, s: dict) -> int:
        if j.get("progress"):
            files = [p for g in j["progress"] for p in ROOT.glob(g)]
        else:
            files = [Path(s["log"])]
        v = 0
        for p in files:
            try:
                if p.suffix == ".jsonl":
                    with open(p, "rb") as f:
                        v += sum(1 for _ in f)
                else:
                    v += p.stat().st_size
            except OSError:
                pass
        return v

    def release(self, s: dict):
        if not s.get("box") or s["box"] == "local" or self.a.dry_run:
            return
        getattr(self, "_reprobe", set()).add(s["box"])          # v9: re-read this box before the launch pass
        ip = BOXES[s["box"]]["ip"]
        gl = " ".join(str(g) for g in s.get("gpus", []))
        jid = s["claim_id"]
        sh(SSH + [f"ubuntu@{ip}", f"for g in {gl}; do grep -q '^{jid} ' /home/ubuntu/GPU_CLAIMS/gpu$g 2>/dev/null "
                                  f"&& rm -f /home/ubuntu/GPU_CLAIMS/gpu$g; done; true"])

    # ---------------------------------------------------------------- launching
    def free_gpus(self, box: str, info: dict, resv: dict) -> list[str]:
        if not info.get("ready"):
            return []
        busy = {str(g) for s in self.state["jobs"].values() if s.get("status") == "running" and s.get("box") == box
                for g in s.get("gpus", [])}
        out = []
        for g, v in sorted(info["gpus"].items(), key=lambda kv: int(kv[0])):
            if g in busy or (box, g) in resv or v["mem"] >= 1000 or v["procs"] > 0 or v["claim"]:
                continue
            out.append(g)
        return out

    def launch(self, j: dict, box: str, gpus: list[str]):
        s = self.js(j["id"])
        s["attempts"] += 1
        LOGDIR.mkdir(parents=True, exist_ok=True)
        log = LOGDIR / f"{j['id']}.a{s['attempts']}.log"
        bi = GPUBOXES.index(box) + 1 if box in GPUBOXES else 0
        g0 = int(gpus[0]) if gpus else 0
        env = {"JOB": j["id"], "BOXNAME": box, "GPUS": ",".join(gpus), "GPU": gpus[0] if gpus else "",
               "RPORT": str(8100 + g0), "LPORT": str(18100 + 10 * bi + g0), **{k: str(v) for k, v in (j.get("env") or {}).items()}}
        script = j.get("script")
        local = bool(script) and os.path.basename(script) == "serve_and_run.sh" and local_client_on(self.jobs_path, box)
        if local:                                                # v7: eval client on the box
            script = str(Path(script).with_name("serve_and_run_local.sh"))
        if "script" in j:
            cmd = f"bash {shlex.quote(script)} " + " ".join(shlex.quote(x) for x in j.get("args", []))
        else:
            cmd = j["command"]
        claim_id = j["id"]
        if self.a.dry_run:
            self.event("start", j["id"], box=box, gpus=gpus, cmd=cmd[:300], attempt=s["attempts"])
            s["attempts"] -= 1
            return
        if box != "local":
            ip = BOXES[box]["ip"]
            stamp = et()
            rc, _ = sh(SSH + [f"ubuntu@{ip}", "mkdir -p /home/ubuntu/GPU_CLAIMS && " + " && ".join(
                f"echo {shlex.quote(claim_id + ' ' + stamp + ' orchestrator')} > /home/ubuntu/GPU_CLAIMS/gpu{g}" for g in gpus)])
            if rc != 0:
                self.event("claim-failed", j["id"], box=box, gpus=gpus)
                s["attempts"] -= 1
                return
        wrapped = f"cd {ROOT} && export {' '.join(f'{k}={shlex.quote(v)}' for k, v in env.items())} && ( {cmd} ); " \
                  f"echo $? > {shlex.quote(str(log.with_suffix('.rc')))}"
        log.with_suffix(".rc").unlink(missing_ok=True)
        with open(log, "a") as lf:
            lf.write(f"# orchestrator job {j['id']} attempt {s['attempts']} {et()} box {box} gpus {gpus}\n# {cmd}\n")
        p = subprocess.Popen(["bash", "-c", f"# orchjob={j['id']}\n" + wrapped], stdout=open(log, "a"),
                             stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, start_new_session=True)
        self.procs[p.pid] = p
        s.update(status="running", pid=p.pid, box=box, gpus=gpus, started=now(), log=str(log), claim_id=claim_id,
                 hung=False, rc=None, prog_val=None, prog_t=None, est_end=now() + 3600 * float(j.get("est_hours", 1)))
        self.event("start", j["id"], box=box, gpus=gpus, attempt=s["attempts"], pid=p.pid, log=str(log),
                   **({"local_client": True} if local else {}),
                   eta=et_short(s["est_end"]))

    # ---------------------------------------------------------------- one tick
    def tick(self):
        if reload_boxes():                                       # v8
            self.event("boxes-reloaded", boxes=GPUBOXES)
        self.jobs = self.load_jobs()
        byid = {j["id"]: j for j in self.jobs}
        self._reprobe = set()                                    # v9: boxes whose claims were released this tick
        boxes = {b: self.read_box(b) for b in SCHED}
        for b, v in boxes.items():                               # v8: remember spot interruption notices
            if is_spot(b):
                bs = self.state["boxes"].setdefault(b, {})
                if v.get("spot_notice"):
                    if not bs.get("spot_notice"):
                        self.event("spot-notice", box=b)
                    bs["spot_notice"] = now()
                elif v["ec2"] == "running" and v.get("ready"):
                    bs.pop("spot_notice", None)
        self.state["boxes_seen"] = {b: {"ec2": v["ec2"], "ready": v["ready"],
                                        "gpus": v["gpus"], **({"ssh": v["ssh"]} if "ssh" in v else {})} for b, v in boxes.items()}
        # tracked jobs
        for j in self.jobs:
            if j.get("track"):
                s = self.js(j["id"])
                new = self.tracked_status(j)
                if new == "running":
                    s["seen_running"] = True
                if new != s["status"]:
                    self.event(f"tracked-{new}", j["id"], owner=j.get("owner"))
                    s["status"] = new
        # orchestrator jobs: cancel / running / retry
        for j in self.jobs:
            if j.get("track"):
                continue
            s = self.js(j["id"])
            if j.get("cancel") and s["status"] in ("pending", "retry_wait", "blocked", "hold"):
                s["status"] = "cancelled"; self.event("cancelled", j["id"])
            if s["status"] == "running":
                if j.get("cancel") and s.get("pid") and not self.a.dry_run:
                    try:   # main 2026-12-17: a cancelled job whose process is already gone raised every tick
                        os.killpg(os.getpgid(s["pid"]), signal.SIGTERM)
                        self.event("cancel-kill", j["id"], pid=s["pid"])
                    except ProcessLookupError:
                        pass
                self.check_running(j)
            elif s["status"] == "retry_wait" and now() >= s.get("next_try", 0):
                s["status"] = "pending"
            elif s["status"] in ("pending", "blocked", "hold") and j.get("hold"):
                s["status"] = "hold"
            elif s["status"] == "hold" and not j.get("hold"):
                s["status"] = "pending"
        # periodic jobs (v4, 2026-12-17): `every_min: N` puts a finished (done or failed) job back to pending N min after it ended
        for j in self.jobs:
            s = self.js(j["id"])
            if j.get("every_min") and not j.get("cancel") and s["status"] in ("done", "failed") \
                    and now() - (s.get("ended") or 0) >= 60 * float(j["every_min"]):
                s.update(status="pending", attempts=0)
        # v9 (main 2026-12-17 ~1 PM ET): a job reaped above released its claim AFTER this tick's probe, so its GPU
        # would refill only next tick (~90 s idle). Re-read just those boxes so the launch pass below can reuse the GPU now.
        for b in sorted(self._reprobe & set(SCHED)):
            boxes[b] = self.read_box(b)
        # launch
        resv = self.reservations()
        free = {b: self.free_gpus(b, boxes[b], resv) for b in SCHED}
        for j in self.jobs:
            s = self.js(j["id"])
            if j.get("track") or j.get("hold") or j.get("cancel") or s["status"] not in ("pending", "blocked"):
                continue
            ok, why = self.deps_met(j)
            if not ok:
                if s["status"] != "blocked" or s.get("why") != why:
                    s.update(status="blocked", why=why)
                continue
            s["status"], s["why"] = "pending", ""
            n = int(j.get("gpus", 1))
            if n == 0:
                # v4 (2026-12-17): at most --max-local CPU jobs at once (judge rescores hit OpenRouter in parallel)
                n_local = sum(1 for x in self.state["jobs"].values() if x.get("status") == "running" and x.get("box") == "local")
                if n_local >= self.a.max_local:
                    s["why"] = f"waiting for a local slot ({n_local}/{self.a.max_local})"; continue
                self.launch(j, "local", []); continue
            cands = [j["box"]] if j.get("box", "any") not in ("any", None) else sorted(SCHED, key=cost_rank)  # v10 (stable)
            for b in cands:
                if b not in SCHED or not fits_box(j, b):     # v6: eval-only boxes
                    continue
                fg = [g for g in free[b] if not j.get("gpu_ids") or int(g) in j["gpu_ids"]]
                if len(fg) >= n:
                    take = fg[:n]
                    self.launch(j, b, take)
                    free[b] = [g for g in free[b] if g not in take]
                    break
            else:
                s["why"] = "waiting for GPUs"
                self.maybe_preempt(j)
        self.idle_boxes(boxes, resv)
        self.save()
        self.write_status(boxes, resv)

    # ---------------------------------------------------------------- preemption (v5)
    def preempt_cfg(self) -> dict:
        try:
            d = yaml.safe_load(self.jobs_path.read_text()) or {}
        except Exception:                                        # noqa: BLE001
            return {}
        c = d.get("preempt") or {}
        return c if c.get("enabled") else {}

    def maybe_preempt(self, j: dict):
        """At most one preemption for job j (ready, no GPU fits). Module docstring, step 4b."""
        c = self.preempt_cfg()
        maxp = float(c.get("max_priority", 40)) if c else 0
        if not c or j.get("priority", 999) >= maxp or int(j.get("gpus", 1)) != 1:
            return
        P = self.state.setdefault("preempt", {"log": []})
        t = now()
        if any(x.get("preempting") for x in self.state["jobs"].values()):
            return                                               # one at a time: wait for the last victim to end
        if P["log"] and t - P["log"][-1] < 60 * float(c.get("rate_min", 3)):
            return
        if sum(1 for x in P["log"] if t - x < 3600) >= int(c.get("max_per_hour", 12)):
            return
        byid = {x["id"]: x for x in self.jobs}
        want_box = j.get("box", "any")
        cands = []
        for jid, s in self.state["jobs"].items():
            v = byid.get(jid)
            if not v or s.get("status") != "running" or not s.get("pid") or v.get("track") or v.get("no_preempt") \
                    or v.get("cancel"):
                continue
            if v.get("priority", 999) < maxp or int(v.get("gpus", 1)) != 1:
                continue
            if "serve_and_run.sh" not in (v.get("script") or ""):
                continue                                         # eval jobs only; never train_on_box / commands
            if want_box not in ("any", None) and s.get("box") != want_box:
                continue
            if not fits_box(j, s.get("box")):                   # v6: j could not use a GPU freed on an eval-only box
                continue
            left = (s.get("est_end") or t) - t
            if left < 60 * float(c.get("min_remaining_min", 20)):
                continue
            cands.append((-v.get("priority", 999), -left, jid, s))
        if not cands:
            return
        cands.sort()
        _, negleft, vid, vs = cands[0]
        P["log"] = [x for x in P["log"] if t - x < 3600] + [t]
        self.event("preempt", vid, for_job=j["id"], box=vs.get("box"), gpus=vs.get("gpus"), pid=vs.get("pid"),
                   remaining_h=round(-negleft / 3600, 2), dry=bool(self.a.dry_run))
        if self.a.dry_run:
            return
        try:
            os.killpg(os.getpgid(vs["pid"]), signal.SIGTERM)
        except (ProcessLookupError, PermissionError):
            pass
        vs["preempting"] = True

    # ---------------------------------------------------------------- idle stop
    def idle_boxes(self, boxes: dict, resv: dict):
        for b in GPUBOXES:
            info = boxes[b]
            bs = self.state["boxes"].setdefault(b, {})
            if info["ec2"] != "running":
                bs.pop("idle_since", None); continue
            running = any(s.get("status") == "running" and s.get("box") == b for s in self.state["jobs"].values())
            reserved = any(k[0] == b for k in resv)
            procs = any(v["procs"] > 0 for v in info["gpus"].values())
            claims = any(v["claim"] for v in info["gpus"].values())
            could = False
            for j in self.jobs:
                if j.get("track") or j.get("cancel") or j.get("hold"):
                    continue
                st = self.js(j["id"])["status"]
                if st in ("pending", "blocked", "retry_wait") and not self.dep_dead(j) and \
                        j.get("box", "any") in ("any", b) and int(j.get("gpus", 1)) > 0 and fits_box(j, b):
                    could = True; break
            busy = running or reserved or procs or claims or could or not info.get("ready")
            if busy:
                if "idle_since" in bs:
                    bs.pop("idle_since"); self.event("box-busy", box=b)
                continue
            if "idle_since" not in bs:
                bs["idle_since"] = now(); self.event("box-idle", box=b)
            elif now() - bs["idle_since"] >= self.a.idle_min * 60:
                if self.a.dry_stop or self.a.dry_run:
                    if not bs.get("would_stop_logged"):
                        bs["would_stop_logged"] = True
                        self.event("box-stopped", box=b, dry=True, detail="dry-stop: would run aws ec2 stop-instances")
                    continue
                if not self.prestop_sync_ok(b, bs):              # v10: every result on firo first
                    continue
                rc, out = sh(["aws", "ec2", "stop-instances", "--region", "us-east-1", "--instance-ids", BOXES[b]["instance"]])
                self.event("box-stopped", box=b, instance=BOXES[b]["instance"], rc=rc)
                bs.pop("idle_since", None)

    def prestop_sync_ok(self, b: str, bs: dict) -> bool:
        """v10 gate (module docstring, 5b). True only when prestop_sync.sh exited 0 within this idle period; starts it
        in the background otherwise (never blocks a tick). The sync's pid / rc file are in state.json, so a restarted
        daemon neither loses nor duplicates it."""
        sy = bs.get("prestop_sync")
        if sy:
            alive = False
            try:
                os.kill(sy["pid"], 0)
                alive = "prestop_sync" in Path(f"/proc/{sy['pid']}/cmdline").read_bytes().decode(errors="replace")
            except (ProcessLookupError, FileNotFoundError, PermissionError):
                pass
            if sy["pid"] in self.procs and self.procs[sy["pid"]].poll() is not None:
                self.procs.pop(sy["pid"]); alive = False
            if alive:
                return False                                     # still syncing: the box stays up
            rcf = Path(sy["rc_file"])
            rc = int(rcf.read_text().strip() or 99) if rcf.exists() else 99
            bs.pop("prestop_sync")
            if sy.get("idle_since") != bs.get("idle_since"):
                return False                                     # the box was busy in between: sync again
            if rc == 0:
                self.event("prestop-sync-ok", box=b, log=sy["log"], minutes=round((now() - sy["started"]) / 60, 1))
                return True
            bs["prestop_sync_next"] = now() + 1800
            self.event("stop-blocked-sync", box=b, rc=rc, log=sy["log"], retry=et_short(bs["prestop_sync_next"]),
                       detail="box left running: prestop_sync.sh did not exit 0 (rsync failed, verify not clean, "
                              "or not enough disk on firo)")
            return False
        if now() < bs.get("prestop_sync_next", 0):
            return False
        LOGDIR.mkdir(parents=True, exist_ok=True)
        stamp = dt.datetime.now(ET).strftime("%Y%m%d-%H%M%S")
        log = LOGDIR / f"prestop-sync-{b}-{stamp}.log"
        rcf = log.with_suffix(".rc")
        p = subprocess.Popen(["bash", "-c", f"timeout 3h bash {ROOT}/scripts/orchestrator/prestop_sync.sh {shlex.quote(b)}; "
                              f"echo $? > {shlex.quote(str(rcf))}"], stdout=open(log, "a"), stderr=subprocess.STDOUT,
                             stdin=subprocess.DEVNULL, start_new_session=True, cwd=ROOT)
        self.procs[p.pid] = p
        bs["prestop_sync"] = {"pid": p.pid, "rc_file": str(rcf), "log": str(log), "started": now(),
                              "idle_since": bs.get("idle_since")}
        self.event("prestop-sync-start", box=b, pid=p.pid, log=str(log))
        return False

    # ---------------------------------------------------------------- status page
    def write_status(self, boxes: dict, resv: dict):
        if self.a.no_status:
            return
        L = ["# GPU queue status (orchestrator)", "",
             f"Regenerated by `scripts/orchestrator/orchestrator.py` every {self.a.interval} s; **updated {et()}**. Plan: "
             "`docs/ops/gpu-queue-20261216.md`. Queue: `docs/ops/orchestrator/jobs.yaml`; state `state.json`; events "
             "`events.jsonl` (same folder). ETAs = start + the job's `est_hours` (INFERRED from the plan's rates). Test "
             "results are never read by the orchestrator (it reads exit codes, log growth and GPU state only).", ""]
        for b in SCHED:
            info = boxes[b]; bs = self.state["boxes"].get(b, {})
            L.append(f"## {b} ({BOXES[b]['instance']}, {BOXES[b]['ip']}): EC2 {info['ec2']}, "
                     f"{'READY' if info.get('ready') else 'not ready'}"
                     + (f", idle since {et_short(bs['idle_since'])}" if bs.get("idle_since") else ""))
            L += ["| GPU | MiB | job | owner | since | ETA |", "|---|---|---|---|---|---|"]
            for g, v in sorted(info["gpus"].items(), key=lambda kv: int(kv[0])):
                run = [(jid, s) for jid, s in self.state["jobs"].items() if s.get("status") == "running"
                       and s.get("box") == b and str(g) in [str(x) for x in s.get("gpus", [])]]
                if run:
                    jid, s = run[0]
                    L.append(f"| {g} | {v['mem']} | {jid}{' (HUNG)' if s.get('hung') else ''} | orchestrator | "
                             f"{et_short(s['started'])} | {et_short(s.get('est_end'))} |")
                elif (b, g) in resv:
                    L.append(f"| {g} | {v['mem']} | {resv[(b, g)]} | tracked | - | - |")
                else:
                    L.append(f"| {g} | {v['mem']} | {'(process)' if v['procs'] else ''}{v['claim'] or ''} | - | - | - |")
            L.append("")
        L += ["## Queue (priority order)", "| pri | job | status | box / GPUs | why / ETA | attempts |", "|---|---|---|---|---|---|"]
        for j in self.jobs:
            s = self.js(j["id"])
            where = f"{s.get('box', j.get('box', 'any'))} {','.join(map(str, s.get('gpus', [])))}" if s.get("box") else j.get("box", "any")
            info = et_short(s.get("est_end")) if s["status"] == "running" else (s.get("why") or "")
            if j.get("track"):
                info = f"owner {j.get('owner')}"
            L.append(f"| {j.get('priority')} | {j['id']} | {s['status']} | {where} | {info} | {s.get('attempts', 0)} |")
        L += ["", "## Last events", "```"]
        try:
            L += [ln.rstrip() for ln in open(self.events_path).readlines()[-15:]]
        except FileNotFoundError:
            pass
        L.append("```")
        Path(self.a.status).write_text("\n".join(L) + "\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--jobs", default=str(ROOT / "docs/ops/orchestrator/jobs.yaml"))
    ap.add_argument("--state", default=str(ROOT / "docs/ops/orchestrator/state.json"))
    ap.add_argument("--events", default=str(ROOT / "docs/ops/orchestrator/events.jsonl"))
    ap.add_argument("--status", default=str(ROOT / "docs/ops/gpu-queue-status.md"))
    ap.add_argument("--interval", type=int, default=60)
    ap.add_argument("--idle-min", type=float, default=10)   # v10: was 20
    ap.add_argument("--hung-min", type=float, default=30)
    ap.add_argument("--max-local", type=int, default=3, help="max concurrent CPU (gpus: 0) jobs")
    ap.add_argument("--backoff-scale", type=float, default=1.0, help="tests: shrink the retry backoff")
    ap.add_argument("--once", action="store_true")
    ap.add_argument("--dry-run", action="store_true", help="decide and log, but launch nothing and stop nothing")
    ap.add_argument("--dry-stop", action="store_true", help="never stop a box; log the stop it would do")
    ap.add_argument("--no-status", action="store_true")
    a = ap.parse_args()
    o = Orchestrator(a)
    o.event("daemon-start", pid=os.getpid(), dry_run=a.dry_run, dry_stop=a.dry_stop, jobs=a.jobs)
    stop = Path(a.events).parent / "STOP"
    while True:
        if stop.exists() and not a.once:
            o.event("daemon-stop", detail=f"{stop} exists")
            break
        try:
            o.tick()
        except SystemExit:
            raise
        except Exception as e:  # noqa: BLE001  never die on one bad tick
            o.event("tick-error", detail=f"{type(e).__name__}: {e}"[:400])
        if a.once:
            break
        time.sleep(a.interval)


if __name__ == "__main__":
    main()
