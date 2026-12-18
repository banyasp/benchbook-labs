# Box data sync to firo, 2026-12-18 (before any GPU box is stopped)

Claude subagent, Fri 2026-12-18 00:05 to 00:20 AM ET (times from `TZ=America/New_York date`). Goal (Peter): every
piece of box data we may need is on firo before a box is stopped. Nothing was deleted or overwritten on any box or
on firo. No instance was stopped, no running job was touched.

## Method

- Boxes from `docs/ops/boxes.json` (gpubox-1..8), all `running` (`scripts/box_ip.sh`); ssh key `~/.ssh/id_ed25519_gpubox`.
- Box dirs checked: `/home/ubuntu/benchbook-labs` (eval clients run here under `serve_and_run_local.sh`),
  `/home/ubuntu/benchbook-gpuq` (box training and vLLM: `results/`, `train/`, `adapters/`, `code/inference/logs`),
  and on gpubox-1/2 `benchbook-api`, `benchbook-box-smoke`, `benchbook-gen5-evals`, `benchbook-olmo`. wandb: only
  `~/.cache/wandb` (16-28 KB); run wandb dirs sit inside `results/sft/run-*` and were covered by the results pull.
- Excluded (firo is the source): `code/ scripts/ config/ data/raw data/corpus data/docs .venv* .git`, model caches.
- Audit: `rsync -an --itemize-changes` box -> firo (pull direction), per box. Pull: `nice -n 19 ionice -c3 rsync -a
  --ignore-existing --bwlimit=20000`, remote rsync under `nice -n 19`, one box at a time.
- Running jobs (state.json at 00:04 AM): the `t-olmosft3b-v4min-m49-p*of16` parts and `t-lp1-v4-gen2dist-p1of1`.
  Skipped: `*olmosft3b-gen5-v4minB-r69h-p*of16*`, `*t-olmosft3b-v4min-m49-*`, `judge_cache.sqlite*`,
  `results/costs/` (live), and box-local files modified in the last 20 min.
- Scripts, file lists and every dry-run / pull itemization: `/home/ubuntu/box-archive-20261218/_meta/`
  (`audit.sh`, `pull_new.sh`, `pull_arch.sh`, `arch.py`, `audit/pre`, `audit/post`, `pull/`, `arch/`). Note: `_meta/`
  also holds a stray copy of other sessions' scratchpad scripts (copied by mistake with a glob; harmless, not deleted).

## 1. New files (not on firo at all): pulled into the repo paths, `--ignore-existing`

VERIFIED (itemize lists in `_meta/pull/`):

| box | files | GB | what |
|---|---|---|---|
| gpubox-1 | 34 | 1.209 | `results/bench/qwen-kernels-20261216/` grads `*.pt` (4) and the 3 bench SFT adapters `sft-granite`, `sft-qwen-kernels`, `sft-qwen-torch` (+ json) |
| gpubox-2 | 3 | 0.482 | `results/bench/qwen-kernels-20261216/perturb/{kern,pert,torch}.pt` (from `benchbook-gpuq/results`; `perturb_on_box.sh` excludes `*.pt` on purpose) |
| gpubox-3..8 | 8-17 each | ~0 | `logs/orch-local/*.stamp` (0-byte stamps of finished jobs) |

gpubox-2's copies of the same qwen-kernels grads are identical to gpubox-1's (sha256 of `grads-kernels-a.pt`
f497a2ab..., `grads-torch-b.pt` 888ad03e..., both sides).

Already on firo (nothing new): every SFT run folder and checkpoint in `benchbook-gpuq/results/sft` on gpubox-1 (12
checkpoints) and gpubox-2 (30 checkpoints), `results/orchestrator-smoke`, all eval results of finished jobs, and
every adapter copy in `benchbook-gpuq/adapters`, `benchbook-box-smoke`, `benchbook-gen5-evals` (sha256 prefixes all
match a firo `results/sft/run-*/adapter`: gen3-first-1ep, gen4, gen5, gen5-p1, qwen35, qwen35-p1, llama31,
llama31-p1, olmo3, olmo3b).

## 2. Box versions that differ from firo: archived, NOT written into the repo

Into `/home/ubuntu/box-archive-20261218/<box>/<box dir>/<path>` (4.2 GB, outside the git tree):

- **Pre-revert copies of firo files (gpubox-1, identical copy from gpubox-2; 1,749 files, 1.08 GB).** At 10:39:34 PM
  ET (03:39:34Z) firo's tracked files were rewritten to their HEAD copies (the incident in
  `docs/ops/orchestrator/INCIDENT-20261217-events-revert.md` reached beyond `docs/ops/`). VERIFIED: 1,929 files on firo
  have mtimes in 03:39:25-45Z, 1,757 of them tracked; 1,706 of those tracked files have a gpubox-1/2 copy (the boxes'
  Dec 16 ~7:13 PM ET snapshot) and every one differs from firo's current file. Example
  `data/store/scenarios/ALJINAH-2017/DR-ALJINAH-2017-restyle1@v1.yaml`: box copy (13,489 B, mtime Nov 11) = HEAD plus
  a 65-line `lineage` block; firo now = HEAD (11,320 B). Classes: `data/store` 1,681 files; `results/pairs-v1` 10;
  `results/transfer` 11; `results/checkpoint2/ckpt2-pilot-v1/{manifest,samples}.json*` 2; `results/costs.json`,
  `results/COSTS.md`. INFERRED: these were uncommitted edits on firo that the revert discarded; edits made between
  the Dec 16 snapshot and 10:39 PM Dec 17 are not on any box. 51 tracked reverted files have no box copy.
  Not restored into the repo (that is Peter's / main's call).
- Also archived from gpubox-1/2: `results/provenance.jsonl` (205.5 MB; firo's live one is 4.2 MB after the Dec 16
  trim, whose pre-trim copy is `results/versions/provenance.v-before-stage-t-removal-20261216.jsonl`),
  `results/costs/judge-calls.jsonl` (756.6 MB, Dec 16), 36 `docs/site/xdata` files where the box copy is bigger (21 MB).
- Box-local logs and ledgers, files older than 20 min: `benchbook-gpuq/train/*` (train logs, pid, rc),
  `benchbook-gpuq/code/inference/logs` and `benchbook-labs/code/inference/logs` (vLLM logs), `benchbook-api/logs`,
  `benchbook-api/results/costs/judge-calls.jsonl` (gpubox-1 146 MB, gpubox-2 77 MB) and
  `benchbook-api/results/judge_cache.sqlite` (gpubox-1 1.1 GB, gpubox-2 0.5 GB; Luna API-box calls).
- gpubox-8: 8 `results/pairs-v1` files rewritten by the revert (50.7 MB).

Spot check, sha256 box vs archive (gpubox-1): `provenance.jsonl` 828589ab, `judge-calls.jsonl` 1f1d113d,
`DR-ALJINAH-2017-restyle1@v1.yaml` 965ee130, `benchbook-api/results/judge_cache.sqlite` bbecf671: all equal.

## 3. Verification (post dry-run, 00:17 AM ET)

VERIFIED (`_meta/audit/post`): no new file is left on any box except the running `olmosft3b-...-p*of16` dirs and
their stamps (count outside those patterns: 0). Checkpoints, sha256 box = firo: gpubox-2 `run-gen5-llama31-p1`
checkpoint-100/150/200/250; gpubox-1 `run-gen5-p1` checkpoint-50/250/273. Remaining differing files on gpubox-1/2
are older copies that firo has since superseded (e.g. 19,504 `results/pairs-v1` files where firo's is newer and
larger) or the pre-revert copies archived above.

## What remains on the boxes, and why

- Running `t-olmosft3b-v4min-m49-p*of16` run dirs, provenance-box files and stamps (gpubox-1..8): written live;
  `serve_and_run_local.sh` pulls them back itself.
- Eval boxes' live `results/costs/judge-calls.jsonl` and `results/judge_cache.sqlite*` (gpubox-3..8, 0.27-0.42 GB
  caches): written every minute. Need a pull when the jobs end (pre-stop gate).
- vLLM logs younger than 20 min.

## Risk found: firo's `results/costs/judge-calls.jsonl` is being overwritten by box copies

VERIFIED: firo's file size, read every 25 s at 00:16:00-00:17:15 AM ET: 61,450,719 -> 51,510,316 -> 61,436,196 ->
61,555,524 bytes (it shrinks). Cause, INFERRED from code (not reproduced): `pull_back()` in
`scripts/orchestrator/serve_and_run_local.sh` rsyncs every box file under `results/` newer than the stamp, excluding
only `judge_cache.sqlite*`, so each eval box's own `results/costs/judge-calls.jsonl` replaces firo's every 60 s. The
Jev call log on firo is therefore whichever box synced last; the Dec 16 full log (756.6 MB) survives only in this
archive. Not changed here (running jobs; scripts are main's).

## Free space on firo

97 GB free before (00:05 AM ET), 91 GB after (00:18 AM ET). Never near the 30 GB floor.
