# GPU-queue orchestrator

Written by Claude (GPU-queue executor) on Wed 2026-12-16, from Peter's orchestration requirements (relayed by main
~7:40 PM ET): work keeps moving when no agent is awake. A daemon on firo runs the queue on the gpuboxes and (since 2026-12-17 5:52 AM ET, main's request) on firo's GPU 0. It
never stops firo and never terminates an instance.

## Files
| path | what |
|---|---|
| `scripts/orchestrator/orchestrator.py` | the daemon (one tick every 60 s) |
| `scripts/orchestrator/watchdog.sh` | until-loop restarter; pidfiles `docs/ops/orchestrator/{watchdog,daemon}.pid` |
| `scripts/orchestrator/serve_and_run.sh` | generic GPU job: vLLM on the job's GPUs of one named box (DP = #GPUs), SSH tunnel to firo, client commands on firo; exit code = number of failed commands |
| `scripts/orchestrator/train_on_box.sh` | box-side SFT: syncs code/config/data/model, trains on one GPU of a named box (nohup, pid + rc files on the box), mirrors the remote log to `logs/orch/<job>.remote.log`, pulls the run folder back into a NEW firo folder, `chmod -R a-w`; idempotent (a retry re-attaches or only syncs) |
| `scripts/orchestrator/ensure_model.sh` | weights check before any serve/train: snapshot folder present, no dangling links, `du -L` >= 1 GB; else `rsync -aR` of the model folder plus every resolved blob outside it (e.g. `hub/blobs/<xx>/<sha>`) from firo, then re-check |
| `scripts/orchestrator/ev.sh` | one `eval.allpairs` run; refuses a run with no `measurements/runs.yaml` entry; saves `<run>/served-models.json` |
| `scripts/orchestrator/make_jobs.py` | wrote the initial queue from `docs/ops/gpu-queue-20261216.md` (run once; refuses to overwrite) |
| `docs/ops/orchestrator/jobs.yaml` | **the queue** (edit here) |
| `docs/ops/orchestrator/state.json` | per-job status, attempts, pid, box, GPUs, start, ETA; per-box idle timer |
| `docs/ops/orchestrator/events.jsonl` | start, done, fail, retry, hung, unhung, cancelled, box-idle, box-busy, box-stopped, tracked-*, daemon-start/stop/restart, tick-error |
| `docs/ops/gpu-queue-status.md` | regenerated every tick: each GPU's job, start and ETA; the queue; the last events |
| `logs/orch/<job>.a<attempt>.log` (+ `.rc`) | each attempt's output and exit code (box-only, gitignored) |

## Start / stop / inspect
```
cd /home/ubuntu/benchbook-labs
nohup bash scripts/orchestrator/watchdog.sh >> logs/orch/watchdog.log 2>&1 &     # start (add --dry-stop to never stop boxes)
touch docs/ops/orchestrator/STOP                                                    # stop daemon + watchdog; running jobs continue
cat docs/ops/gpu-queue-status.md; tail -n 20 docs/ops/orchestrator/events.jsonl    # inspect
python3 scripts/orchestrator/orchestrator.py --once --dry-run --state /tmp/s.json --events /tmp/e.jsonl --status /tmp/st.md   # what would start now
```
A restarted daemon re-reads `state.json` and re-adopts running jobs by pid (jobs run in their own sessions).

## The queue (`jobs.yaml`)
Each job: `id`, `priority` (lower = sooner; equal = file order), `owner` (`orchestrator`, or an agent name for a tracked
job), `gpus` (0 = a CPU step on firo), `box` (`any` | `firo` | `gpubox-1` | `gpubox-2`; `any` tries firo first, as it runs anyway), optional
`gpu_ids` (pin), `script` + `args` or `command`, `env` (MODEL, NAME, LORA, LORA_NAME for `serve_and_run.sh`), `deps`
(`jobs`: ids that must be done; `files`: paths that must exist; `run_complete`: [{run, expected}] = that run's samples.jsonl has >= expected lines and no `eval.allpairs run --run <run>` process is alive; `not_running`: pgrep patterns; `after_et`:
"YYYY-MM-DD HH:MM"), `max_retries`, `est_hours`, `progress` (globs whose growth counts as progress), `note`.
- **Write `jobs.yaml` without YAML aliases** (`yaml.dump(d, Dumper=NoAlias)`, `class NoAlias(yaml.SafeDumper): ignore_aliases = lambda self, d: True`):
  with `&id`/`*id` anchors, editing one job's deps silently edits every job sharing them.
- **Add a job:** append an entry (new unique id) with its runs.yaml entry written first. The next tick picks it up.
- **Cancel:** add `cancel: true` (a running job's process group gets SIGTERM; its GPUs are released).
- **Park:** `hold: true`; remove it to release. Held jobs are placeholders (Qwen/Olmo training needs a box-side
  training runner that is not written yet; Llama 3.1 8B and Ministral are tier-I placeholders).
- **Tracked jobs** (`track:`): other agents' jobs. Read-only: status from `pgrep` on firo / a done file; their GPUs are
  reserved (`reserve`) while they run, and while waiting until `reserve_until_et` (or forever if none), unless
  `release_log` [file, text] shows the release line.

## Rules the daemon applies
- **firo (v3/v4, 2026-12-17):** schedulable for GPU jobs through SSH to its own private IP (172.31.40.39) and the work
  dir `/home/ubuntu/benchbook-gpuq` (nothing written into the live repo except run outputs through the client path);
  READY = `.venv/bin/vllm` present (no marker file); same claim (`/home/ubuntu/GPU_CLAIMS/gpu0`) and process / memory
  checks, so it is never used while any process holds its GPU; never stopped by the idle rule (gpuboxes only).
- **Boxes by name only** (`docs/ops/boxes.json`, `scripts/box_ip.sh`); never the shared `benchbook=gpubox` tag.
- **Free GPU** = box READY, < 1,000 MiB used, no compute process, no `/home/ubuntu/GPU_CLAIMS/gpu<N>` file, not
  reserved by a tracked job, not used by a running orchestrator job. Before launch it writes the claim files
  (`<job id> <time> orchestrator`) and removes them when the job ends.
- **Order:** highest priority first; a job that does not fit leaves the GPUs to lower-priority jobs (backfill).
  Test reads are 1-GPU X1 parts, so nothing waits for a whole box.
- **Retries:** exit code != 0 → retry after 5 min × 2^(attempt−1), up to `max_retries`, then `failed` (dependents stay
  blocked). eval.allpairs resumes, so a retry only generates the missing replies (no repeated Jev spend).
- **Hung (v2, 2026-12-16 ~8:50 PM ET):** a running job whose `progress` files have not grown for 30 min gets a `hung` event
  (not killed). Growth = lines of `*.jsonl` (e.g. `samples.jsonl`), bytes of other files; the job's own log counts only
  for jobs with no `progress` list (v1 counted the log, which grows with tunnel chatter while a dead server is probed).
- **Fail fast (serve_and_run v3):** while waiting for health (every 15 s, max 20 min) the job exits 95 at once if the
  remote tmux session is gone or the vLLM log has `Engine core initialization failed` / a Traceback; weights are
  checked with `ensure_model.sh` first (exit 97 if unusable); tunnel chatter goes to `logs/orch/<job>.tunnel.log`.
- **Idle stop:** a gpubox with no running job, no tracked reservation, no GPU process, no claim and no pending /
  blocked / retrying job that could run there, for 20 min → `aws ec2 stop-instances` (never terminate) + `box-stopped`.
  A pending job blocked on a file that never appears keeps the box up (conservative): cancel or hold it.
- Outputs are written on firo by the clients; nothing is copied back from a box.

## Telemetry and waste alerts (2026-12-17)
Peter (12:30 PM ET, via main): low-overhead observability per box (GPU and CPU use; server-bound or client-bound), to
see waste and fix it in flight. Written by Claude (telemetry subagent).
- **Collector:** `scripts/orchestrator/telemetry.py`, one cycle per 60 s on firo, kept alive by
  `scripts/orchestrator/telemetry_watchdog.sh` (until-loop restarter, `nice -n 10`; pidfiles
  `docs/ops/telemetry/{watchdog,collector}.pid`; log `logs/orch/telemetry.log`). Per box in `boxes.json` (re-read each
  cycle; boxes the daemon sees as stopped are skipped) ONE ssh call (ConnectTimeout 5, BatchMode, all boxes in parallel;
  firo runs the same probe locally): `nvidia-smi` (util, memory, plus the driver's ~14 s utilisation-sample average,
  which the averages and alerts use), `/proc/loadavg`, `nproc`, CPU busy % (two `/proc/stat` reads 1 s apart),
  MemAvailable/MemTotal, root disk %, and for each listening port 8100-8199 the vLLM metrics
  `num_requests_running` / `num_requests_waiting` / `generation_tokens_total` (tokens/s = counter diff). Per running
  orchestrator job: lines of its `progress` *.jsonl files (read incrementally) -> replies per minute. A box that fails
  or times out is recorded as unreachable (`unreachable_since`), never a crash. Read-only on the boxes.
- **Outputs** (gitignored, `docs/ops/telemetry/`): `telemetry-YYYYMMDD.jsonl` (one compact line per box per cycle, ET
  date; files older than 3 days deleted) and `latest.json` (schema `telemetry.v1`: per box state, CPU %, load/nproc,
  RAM available %, disk %, 30-min averages and 30-sample series; per GPU util, memory, job, 5/30-min util averages and
  series; per vLLM port running / waiting / tokens/s, job, CONC and `bound` = `client` when running < CONC/2 with 0
  waiting, else `server`; per job samples and replies/min over the last cycle, 5 and 30 min).
- **Own cost:** `latest.json` `collector.cycle_cpu_s` (firo: self + children incl. ssh clients and firo's probe) and
  `boxes.<b>.probe_cpu_s` (remote probe, bash `times`; sshd's own work not included).
- **Start / stop:** `nohup bash scripts/orchestrator/telemetry_watchdog.sh >> logs/orch/telemetry-watchdog.log 2>&1 &`;
  `touch docs/ops/telemetry/STOP`. One cycle by hand: `python3 scripts/orchestrator/telemetry.py --once --out-dir <dir>`.
- **Alerts** (`health_watch.py` v2, silent when healthy, same re-announce rule): TELEMETRY_STALE (latest.json > 5 min
  old), GPU_UNDERUSED (GPU with a running job, avg util < 30% over 5+ min, windows start >= 5 min after the job's
  start), CLIENT_BOUND (running < CONC/2 and waiting 0 in every sample over 5+ min, same startup exclusion),
  CPU_SATURATED (load1 > 1.5 x nproc over 5+ min, or CPU busy >= 95% over 5+ min: added because firo ran 100% busy at
  load1/nproc ~0.3-0.5), RAM_LOW (< 10% available), DISK_HIGH (> 90%), BOX_UNREACHABLE (3+ min). Known-answer tests on
  fake snapshots: 23/23 pass (2026-12-17; `docs/ops/orchestrator/tests/test_telemetry_alerts.py`, output
  `tests/telemetry-alerts-test-20261217.txt`); unreachable box: `tests/test_telemetry_unreachable.py` (+ output).

## Tests (2026-12-16; see "Test record" below)
`docs/ops/orchestrator/tests/jobs-test.yaml` with a scratch state/events/status, `--interval 15 --idle-min 1
--dry-stop --backoff-scale 0.005`: (1) a tiny real job on gpubox-2 GPU 0 (2 val cells, k 1, `--no-control`, run dir
`results/orchestrator-smoke/run-tiny`); (2) a forced failure (`exit 3`, max_retries 2) and a dependent job that must
stay blocked; (3) gpubox-2 idle once the test jobs end → `box-idle`, then `box-stopped` with `dry: true` (no AWS call).
Plus a `--once --dry-run` on the real queue.

## Test record
Run Wed 2026-12-16 7:31-7:35 PM ET (clock: event `ts` from `TZ=America/New_York`), by the executor. Records:
`docs/ops/orchestrator/tests/events-test-20261216.jsonl`, `tests/state-test-20261216.json`; job logs
`logs/orch/test-*.a<n>.{log,rc}` (box-only).
- **Dry run on the real queue** (`--once --dry-run`, 7:30 PM): tracked jobs read correctly (gen5 training / evals running,
  box smoke done, box-r69h running, Qwen kernels running); it would start basepatch, qwen-base-val and test parts p1, p2
  of base-v4 on gpubox-2 GPUs 0-3, nothing on gpubox-1 (all four GPUs reserved by tracked jobs). VERIFIED (events).
- **Tiny real job** on gpubox-2 GPU 0: started 7:31:43, done 7:33:16 (0.03 h): `results/orchestrator-smoke/run-tiny`
  has 2 samples, 0 errors, `served-models.json` lists granite-4.2-8b; afterwards GPU 0 at 0 MiB, no claim file, no tmux
  server on the box. VERIFIED (`wc -l`, `ls /home/ubuntu/GPU_CLAIMS`, `nvidia-smi`, `tmux ls`).
- **Daemon restart / re-adoption:** the daemon was killed and restarted at 7:32:38 while the tiny job ran; the new
  daemon (not the job's parent) saw it finish through its rc file. VERIFIED (`done` event from daemon pid 1036487).
- **Forced failure** (`exit 3`, max_retries 2): fail rc 3 → retry → fail → retry → fail `final: true` (3 attempts), and
  the dependent job stayed `blocked` ("job test-forced-fail failed"). VERIFIED (events 7:32:40-7:34:09).
  Bug found and fixed before this run: `exit` inside the command ended the wrapper before it wrote the rc file (rc read
  as 99); commands now run in a subshell. Also: children are now reaped (no zombies).
- **Idle box** (`--idle-min 1 --dry-stop`): `box-idle` gpubox-2 7:33:34 (after its last GPU job), `box-stopped` with
  `dry: true` 7:34:44; EC2 state afterwards `running` (no AWS stop call). VERIFIED (events; `aws ec2 describe-instances`).
- **Training runner** (`train_on_box.sh`, 3 steps on 16 gen5 rows, Granite, gpubox-1 GPU 2, 7:49-7:55 PM): rc 0,
  checkpoints 1-3 + adapter synced to `results/orchestrator-smoke/train/run-test*`, all `dr-xr-xr-x`. Bug found and
  fixed: `cd X && nohup ... &` backgrounds the whole list, so ssh held the session until training ended (reproduced:
  20.19 s for a 20 s job; 0.20 s after `cd X || exit 1; nohup ... &`); re-test 3: started 7:53:47, rc 7:54:48. VERIFIED.
- **serve.sh `REASONING_PARSER=none`**: default vLLM command byte-identical before/after for Granite, Granite+LoRA DP2,
  Qwen, Olmo (`tests/serve-sh-identity-20261216.txt`); the Olmo smoke then served and ran 40/40 replies. VERIFIED.
- **Editing rule:** running jobs execute `serve_and_run.sh` / `train_on_box.sh` / `ev.sh` (bash reads scripts as it
  runs): change them only by writing a copy and `mv` over (atomic); same for `jobs.yaml` (the daemon re-reads it).
- **Robustness fixes (main's llama-smoke incident, 8:25-8:39 PM ET; tests 8:41-8:51 PM ET), all VERIFIED:**
  - `ensure_model.sh` on a fake model with Llama's link chain (snapshot -> models--X/blobs -> hub/blobs/<xx>): absent
    -> synced -> ok; rerun -> ok, no sync; links only (dangling, the incident) -> detected, synced, ok; firo copy broken
    -> refused rc 97. Real models on gpubox-2: Granite, Llama 3.1, Qwen 3.5, Olmo 3 present. `snapshot_download(...,
    local_files_only=True)` raises IncompleteSnapshotError for the real Llama and Qwen (repo files never downloaded),
    so it is reported, not used as the gate.
  - Fail-fast: `EXTRA=--bogus-flag-xyz` and `EXTRA='--max-model-len 99999999'` (no GPU memory touched): rc 95 after
    20 s and 19 s (tmux gone; Traceback line), client command not run. v2 probed for 20 min.
  - Hung v2 (`tests/jobs-hungtest.yaml`, `--hung-min 1`): log spam with a non-growing progress file -> `hung` at 76 s;
    a growing .jsonl and a no-progress-list job never flagged. The v1 daemon on the same jobs: no `hung` in 130 s.
  - `run_complete`: a finished run at its count -> met; base-v4boxB-r69h 1955/2176 -> blocked; a run with a live
    allpairs process -> blocked; a missing run -> blocked. Live: rs53-qwenraw-v4boxB-r69h started 8:51:02 PM on it.
  - Daemon restarted onto the new code 8:50:59 PM (watchdog); all six running jobs re-adopted, no fail/hung events.
- **firo as a target (2026-12-17 5:49-5:53 AM ET), VERIFIED:** dry run from a copy of the live state would start the
  top pending part `t-g5-v4min-m49-p5of8` on firo GPU 0; a tiny real job pinned to firo (`tests/jobs-firo-test.yaml`,
  2 cells, k 1): rc 0, 2 samples, 0 errors, 5:49:18-5:51:37; afterwards firo GPU 0 MiB, no claim, no tmux, no tunnel;
  no box-idle/box-stopped event for firo. Live daemon restarted 5:52:26; first firo job started 5:52:32.
- Not tested live: a real stop-instances call, the hung event (30 min), cancel-kill of a running job.
