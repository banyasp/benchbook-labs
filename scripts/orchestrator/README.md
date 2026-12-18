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
job), `gpus` (0 = a CPU step on firo), `box` (`any` | `firo` | `gpubox-1` .. `gpubox-8`, 3-8 eval-only; `any` tries firo first, as it runs anyway), optional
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

## Eval-only boxes gpubox-3 .. gpubox-8 (2026-12-17)
Peter approved (2026-12-17 ~11:50 AM ET, relayed by main) six g6e.xlarge (4 vCPU, 32 GiB RAM, 1 L40S, $1.861/h on
demand) for EVAL jobs only. G-family quota: 128 vCPU, 104 in use before them, 6 x 4 = 24 = the rest. The IAM policy
(`docs/ops/ec2-gpubox-policy.json`) now also allows g6e.xlarge (Peter applied it in the console ~11:53 AM ET).
- **Launch:** `scripts/launch_evalboxes.sh` (base DLAMI ami-0effbaf08d53c60d4, same key / SG / FiroInstanceRole / 600 GiB
  gp3 6000 IOPS 1000 MB/s root volume as gpubox-1/2; tags Name=benchbook-gpubox-N, benchbook=gpubox (needed by the IAM
  policy), own tag `benchbook-box=gpubox-N`, `benchbook-role=eval-only`). It retries every AZ in a loop and launches each box
  as soon as there is capacity. Before each attempt it checks G vCPUs + 4 <= 128 and <= 8 benchbook=gpubox
  instances. Log `logs/launch-evalboxes-20261217.log`.
- **Fill + smoke:** `scripts/evalbox_postlaunch.sh gpubox-N <gpubox-1|gpubox-2>` registers the box in `boxes.json`
  (`"eval_only": true`, gpus 1). It then rsyncs from the source gpubox (ssh -A push, firo fallback) ~/.local/share/uv,
  `.venv`, `.venv-qwen` and `/data/hf/hub/{granite-4.2-8b, Qwen3.5-9B, Llama-3.1-8B-Instruct, Olmo-3-7B-Instruct, blobs}`.
  `ensure_model.sh` then gates each model, and the 8 queue adapters go to `/home/ubuntu/benchbook-gpuq/adapters/`. The
  script copies no secrets. Separately (Peter approved, main ~12:05 PM ET) the Jev key file `~/.config/benchbook/env`
  went to each box by `scp -p` (mode 600 in a 700 dir, sourced from `~/.bashrc`; never printed, never in a synced code
  dir). With GPU 0 claimed, it writes GPUBOX_READY and runs the smoke: Granite + gen5 LoRA, 2 val cells,
  k 1, `--no-control`, into `results/orchestrator-smoke/run-evalbox-gpubox-N`, sampling RAM every 5 s into
  `logs/evalbox-ram-gpubox-N-20261217.log`. Pass removes the claim. Fail removes GPUBOX_READY.
- **Scheduling (orchestrator v6):** a box with `"eval_only": true` takes only jobs with script `serve_and_run.sh`
  and no "train" in the script name or job id (and no `kind: train`). `train_on_box.sh`, `perturb_on_box.sh` and GPU
  `command:` jobs never go there. A job that can't run there doesn't keep the box awake (idle rule) and doesn't preempt
  a job on it. Ports: LPORT = 18100 + 10 x (box index) + GPU, so gpubox-8 uses 18180. The smokes used 18193-18198.
  Up to v7 the daemon read `boxes.json` only at start (a new box needed a restart: STOP file, then the watchdog);
  since v8 it re-reads it every tick.
- **Idle rule:** as for gpubox-1/2 (20 min idle -> stop-instances, never terminate).
- **Box-local eval client (orchestrator v7, `serve_and_run_local.sh` v3; Peter via main ~12:05 PM ET, firo's CPU was
  saturated):** when jobs.yaml has `local_client: {enabled: true, boxes: eval_only | [names]}`, a `serve_and_run.sh` job
  launched on such a box runs `serve_and_run_local.sh` (same env and args; `serve_and_run.sh` itself is unchanged). Eval
  commands (`ev.sh`, `test_once_runbook.sh`) run on the box in its `/home/ubuntu/benchbook-labs` mirror. Before each one,
  a narrow presync copies code, scripts, config (no .env), measurements, data minus raw/corpus/docs, and from results/
  only the loose eval-val/eval-test files, nocase-ref, path arguments (cells files, the run dir's own files) and a
  PART=i/n read's `*-p<i>of<n>` run-dir files. Every `SYNC_S` s (60) and at the end, files under results/ and logs/
  written after the command's stamp come back to firo. The box's judge cache stays on the box. Other commands run on
  firo. SIGTERM (cancel or preemption) kills the remote process group, syncs back, and stops the server. On since
  12:37 PM ET for all eval-only boxes; gpubox-1/2 stay on `serve_and_run.sh` (main). Revert with `enabled: false` (no
  restart needed).
- **Provenance:** box-local clients log model calls to `results/provenance-box/<job>.jsonl`, not
  `results/provenance.jsonl`. Read both together; they are merged once the runs are over (main, 2026-12-17).
- **Orchestrator v8 (2026-12-17 12:39 PM ET, loaded 12:41:53 PM ET):** `boxes.json` is re-read at every tick when it
  changed (new boxes need no restart; append only, so LPORTs stay stable); optional per-box `models` list (a job whose env
  MODEL is not listed never goes there); spot boxes (`"spot": true`): the IMDSv2 `spot/instance-action` 2-minute notice
  makes the box not READY (event `spot-notice`), and a job there that ends rc != 0 after a notice or once the box is no
  longer running goes back to `pending` (event `spot-interrupted`; attempt not counted; outputs kept, allpairs resumes).
  Known-answer tests: scratch boxes.json (unchanged / appended / reordered -> False / True / False), fits_box with a
  models list, fake rc files (notice + rc 1 -> pending; no notice, box running -> failed; rc 0 -> done), and the IMDS line on
  gpubox-7 (404 -> no notice; a forced 200 -> not READY).
- **More boxes, Spot first (`scripts/launch_spot_evalboxes.sh`, log `logs/launch-spot-evalboxes-20261217.log`):** every
  10 min it reads the on-demand G (L-DB2E81BA) and Spot G (L-3819A6DF) quotas and the G vCPUs in use, split by lifecycle.
  It launches only with `logs/GO-spot-evalboxes` (`max=N`, optional `types=`, `spot=no`, `ondemand=no`; main wrote it
  12:44 PM ET: max=16, g6e.xlarge,g6e.2xlarge). Order: Spot (persistent, interruption behaviour stop), then on-demand.
  Names: the next free gpubox-N. Each box gets `scripts/evalbox_postlaunch.sh` v2 (env LAUNCH_LOG, BOX_EXTRA merged
  into boxes.json, e.g. `"spot": true`, BOX_ENV lines into the box's /etc/environment, SMOKE_CONC), filled from gpubox-3..8.
- **24 GB GPUs (g6/g5) are not used by default:** Granite 4.2 8B + gen5 LoRA served on an L40S at GPU_UTIL 0.447
  (= 0.9 x 22,888 MiB) has 2.89 GiB KV at max-model-len 32768 (needs 5.0 GiB; vLLM max fit 18,944 tokens) and 2.14
  GiB at 16384 (needs 2.5; max fit 14,032). Granite prompts are all 2k-5k tokens (vLLM /metrics, ~3,300 requests) +
  max_tokens 8,000, so about one request at a time (jobs fit24gb-granite, fit24gb16k-granite, rc 95; vLLM logs
  vllm-20261217-173853.log / -174209.log on gpubox-8). Qwen, Llama and Olmo were not tested on that budget.
- **Records (2026-12-17):** smokes passed on all six boxes (2 samples, 0 errors; box RAM peak used 5,524-5,721 MiB,
  min available 25,912-26,110 MiB of 31,634; `logs/evalbox-postlaunch-gpubox-N-20261217.log`). Local-client tests
  through the daemon: test-local-client-g8 (8 samples, resume +0), g8b (cancelled mid-run: remote client, tmux and GPU
  memory gone), g8c (resume to 32/32, 0 errors; GPU busy ~70 s after start). Bug found and fixed in v3: `cd X &&
  setsid ... &` held ssh until the client ended (20.35 s vs 0.20 s for a 20 s job), so there was no periodic sync and
  no process-group kill.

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

## v10 (2026-12-18 ~12:10 AM ET): cheap first, idle 10 min, pre-stop sync gate

Peter's cost goal and data-safety requirement, via main; GPU-queue endgame subagent. v9 is
`versions/orchestrator.v9-before-cheap-first-prestop-sync-202612180010.py`.

- **Cheap first.** A job with `box: any` tries single-GPU boxes (firo, the g6e.xlarge boxes) before a GPU of a 4-GPU
  g6e.12xlarge, so gpubox-1/2 empty first as the queue drains and the idle rule stops them. Pinned jobs and eval-only
  rules are unchanged.
- **`--idle-min` default 10** (was 20). The watchdog passes no flags, so the default applies.
- **Pre-stop sync gate.** Before `stop-instances`, `prestop_sync.sh <box>` runs in the background (never blocks a tick):
  rsync `--ignore-existing` box -> firo of `results/` and `logs/` from the box's `/home/ubuntu/benchbook-labs` and
  `/home/ubuntu/benchbook-gpuq` (both into firo's `/home/ubuntu/benchbook-labs/{results,logs}`, the mapping
  `train_on_box.sh` uses), nice + ionice on both ends; refuses if firo would keep < 30 GB free; then an
  `rsync -n --itemize-changes` verify must list nothing to receive. The box is stopped only after exit 0 within the same
  idle period. Otherwise event `stop-blocked-sync`, the box stays up, retry after 30 min. Events `prestop-sync-start`,
  `prestop-sync-ok`; log `logs/orch/prestop-sync-<box>-<time>.log`. Not run in `--dry-run` / `--dry-stop`.
  Limitation: `--ignore-existing` never refreshes a file firo already has, even when the box's copy is longer.
- Tests: synthetic boxes and a faked `stop-instances` (scratch test, 2026-12-18 12:08 AM ET; before/after placement),
  `prestop_sync.sh --dry-run` against gpubox-3 (nothing to pull but 9 stamp files) and gpubox-1 (34 files, 1.2 GB,
  `results/bench/qwen-kernels-20261216/`, not on firo), and one `--once --dry-run` tick on copies of the live files.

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
