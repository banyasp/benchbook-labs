# Revert recovery, 2026-12-18 (the 10:39 PM ET revert of 1,757 tracked files)

Claude subagent, Fri 2026-12-18 00:20 to ~00:55 AM ET (times from `TZ=America/New_York date`). Background:
`docs/ops/orchestrator/INCIDENT-20261217-events-revert.md`, `docs/ops/box-data-sync-20261218.md`. Nothing was deleted on
firo or any box, no instance was stopped, no running job was touched, and no git checkout/restore/stash/reset was run.
Working files: `/home/ubuntu/revert-recovery-20261218/` (outside the repo).

## A. Restore of the pre-revert content

- **Backup first (VERIFIED):** all 1,757 current (HEAD-content) files copied with `rsync -a` to
  `/home/ubuntu/revert-recovery-20261218/firo-HEAD-copies/`. Re-checked before the restore: none had changed since.
- **Where pre-revert copies exist (VERIFIED, stat of every listed file; `stat/*.tsv`):** gpubox-3..7 live: 0 pre-revert
  copies (every copy has the revert's mtime: each job started after 03:39Z pushed firo's reverted copy). gpubox-8 live
  and archive: 8 (`results/pairs-v1/eval-val*`), identical in mtime and size to gpubox-1's. gpubox-1/2 `benchbook-labs`
  live = archive: 1,706, identical between the two boxes (byte compare). gpubox-1/2 `benchbook-api`: 1,681, same mtimes
  as the archive. firo's `benchbook-llama` / `benchbook-olmo` worktrees: HEAD content only; `benchbook-olmo-run`:
  post-revert copies. So the newest pre-revert copy of every recoverable file is the gpubox-1/2 Dec 16 snapshot.
- **Restored (VERIFIED):** 1,706 files, `rsync -a --files-from` from
  `/home/ubuntu/box-archive-20261218/gpubox-1/benchbook-labs/` at 00:23:55 AM ET (mtimes kept). Every restored file is
  byte-equal to the archive copy, differs from HEAD, and parses (1,085 YAML, 602 JSON, 16 JSONL; 3 .md). `git status`
  shows all 1,706 as ` M` again. Side effect: rsync also set the mtimes of 767 parent directories to the archive's.
  By class (file mtimes of the restored copies): traces 1,192 (Nov 9-12), scenarios 421 (Nov 11-13), transfer-hard 61,
  transfer-rejected 6 (Nov 11), registry 1 (Nov 13), results 25 (Oct 25 - Dec 16).
- **What the revert had changed (VERIFIED, `diff-keys.txt`):** 596 `trace.json` files had different `messages`, `facts`,
  `options` (correction 01:12 AM ET: 564 live traces + 32 under `traces/_rejected/`, which no prompt reads) (HEAD = the pre-render-v4 traces; the working copies were the Nov 9 re-renders); 332 scenarios + 67
  transfer files lost a `lineage` block; 102 scenarios and `registry/sources.yaml` had `split: val` (HEAD `dev`); 6
  `results/pairs-v1/eval-val/*/samples.jsonl` were v5.1-rescored copies (HEAD: v4 scores); `results/costs.json` /
  `COSTS.md`.
- **No pre-revert copy anywhere (51 files): VERIFIED not lost.** 25 trace dirs (50 files) under `data/store/traces/` and
  `results/transfer/pilot1-v4/cells.json`: their directories were CREATED by the revert (birth time 03:39:34Z, `stat %w`).
  They did not exist before it; these traces had been moved to `data/store/traces/_rejected/` (16) or `_rejected/` and
  `_leaked/` (9). The revert resurrected them. **Moved out at ~01:03 AM ET (main's step 5), see Follow-up** (list:
  `/home/ubuntu/revert-recovery-20261218/resurrected-dir-born-at-revert.txt`). No eval sample used one as X1; 7
  samples have one as X2, whose served case comes from the scenario, not the trace (VERIFIED, samples scan).
- **Edits possibly lost between the Dec 16 snapshot (~7:13 PM ET) and the revert: INFERRED none.** Evidence: no commit
  has touched any of the 1,757 paths since Dec 11 (VERIFIED, `git log`); every restored copy is newer than its last
  commit (VERIFIED); the newest file anywhere under `data/store` (tracked or not) outside the revert second is Dec 16
  5:48 PM ET (VERIFIED, `find`); M73 records the data frozen on Dec 16 evening (RECORD). The six reverted eval-val run
  dirs show no Dec 17 activity (VERIFIED). Unverifiable: a Dec 17 edit to a tracked file that left no other trace.
- **Cost reports:** `results/costs.json` / `COSTS.md` are derived reports written by `bench.costs` from the provenance
  logs and the Jev ledger, not ledgers, so no merge is needed; the restored Dec 16 versions are stale until
  `bench.costs` is re-run (after the final Jev-ledger merge in C).

## B. Did anything computed after 03:39:34Z read a reverted file?

Method: `code/eval/analysis/revert20261218_overlay.py` runs a step with every repo write redirected into an overlay dir
and every repo read logged; `--head-copies` serves the reverted files from the HEAD backup (what the post-revert runs
saw). Chain: `/home/ubuntu/revert-recovery-20261218/run_chain.sh {head,restored}`, outputs compared field by field.

| analysis (ran after the revert) | reverted files read | outputs HEAD vs restored |
|---|---|---|
| M89 Qwen test read: `test_read_inputs --model qwen`, `paper_val --split test --declared-test-read --model qwen` (OUT redirected to scratch, declared output untouched), `qwen_test_tables` | 0 | identical except `generated_et` (VERIFIED) |
| `paper_val --split val` (refresh 10:59/11:02/11:23 PM) | 0 | identical except `generated_et` |
| `build_results_grid`, `build_results_val`, `build_granite_findings` | 0 | identical except build time |
| Granite findings 2n re-run (`granite_findings*`) | n/a | finished 10:26 PM ET, before the revert (file mtimes; RECORD M86/M88) |
| `build_paper_pack` | 69 scenarios (lineage/split only) | identical except the paper-val sha line |
| **`big_figure_data` + `build_big_figure` (11:23 PM refresh)** | 60 scenarios + **`eval-val/haiku55-v4-16k/samples.jsonl`** | **DIFFERENT** |

**Big figure (VERIFIED: the saved `results/pairs-v1/eval-val/paper-val/big-figure.json`, generated 11:23 PM ET, equals the
HEAD run and differs from the restored run).** It read the HEAD (v4-scored) haiku file instead of the v5.1 rescore.
haiku-P1C1T0: chose the key 90 -> 95; no usable choice 15 -> 10; all-12 wrong 495 -> 481; "no verdict" 61 -> 1;
"unalignable / off-menu" 26 -> 72; 41 `extra_conditions` values also change. Fix: re-run
`bash docs/site/refresh_results.sh` (not done here; it also picks up new data and republishes pages).

**Eval jobs (VERIFIED, natural experiment `code/eval/analysis/revert20261218_prompt_tokens.py`).** The eval client builds
prompts from the store (`eval.allpairs` -> `harness.pairs.build_pair_episode` -> `store.trace_json(x1)`). Within a run,
a cell's k samples share one prompt. Among cells with samples on both sides of 03:39:34Z: cells whose X1 trace was
reverted, 823 changed `tokens.prompt` across the revert and 905 did not; cells whose X1 trace was not reverted, 0 of
1,336 changed. Sample counts (`affected-runs.out`, `per-run-straddle.out`): 35 runs wrote 16,973 samples between the
revert and the restore, 9,068 of them on a reverted X1 trace (upper bound). 1,501 differ from the same cell's
pre-revert prompt (a firm floor; 1,471 in the window, 30 after the restore); 1,356 match it (their box was synced before the revert). After the restore, firo-side
clients read restored traces again, but box-local jobs that synced in the window keep the old traces until they
end (797 such samples when counted, `affected-runs.out` written 00:42 AM ET). Runs with prompts shown to differ (DIFF > 0): `llamasft-gen5p1-v4B-r69h-gen2dist-p1of1` and `-p7of8`, `olmoraw-v4boxB-r69h-p3of8`/`p4of8`/`p5of8`, val `olmosft3b-gen5-v4boxB-nocase-r69h`, `olmosft3b-gen5-v4minB-r69h-gen2dist` and `-p3of4`. Runs with no pre-revert sample to compare, so not shown either way: `olmosft3b-gen5-v4minB-r69h` test p1-p15 (running now; their jobs started 10:55-11:28 PM ET, after the revert, per `ps` start times, so INFERRED affected), `olmoraw-v4boxB-r69h` p6-p8 and gen2dist p1-p2 (start times not checked). Keys (gold) are unaffected (scenario cases did not change). The Qwen test runs: only
`qwensft-gen5p1-v4B-r69h-gen2dist-p1of1` wrote after the revert (30 reverted-X1 samples), all with prompt tokens equal to
the cell's pre-revert samples. **Needs a decision (main/Peter):** regenerate the reverted-X1 cells of the affected runs.
The boxes still hold the old traces; the next job start's presync replaces them (rsync -a; sizes/mtimes differ).

## C. firo's Jev ledger overwritten by box copies

- **Cause (VERIFIED, reproduced through the real `pull_back()`, extracted from the script and run on scratch dirs, firo
  ssh-ing to itself as the box; `/home/ubuntu/revert-recovery-20261218/repro-pullback.sh`):** v3 `pull_back` rsyncs
  every box file under `results/` newer than the job's stamp, and the box's own `results/costs/judge-calls.jsonl` is
  appended during the job. Before: firo ledger 5 lines -> after `pull_back` 3 lines (the box's file). After the fix
  (v4): 5 -> 5 (mirror only) and, with an offset set, 5 -> 6 (the box's one new line appended); a second `pull_back`
  appends nothing.
- **Fix:** `scripts/orchestrator/serve_and_run_local.sh` v4 (installed by `mv` at 00:34 AM ET; v3 in `versions/`):
  `pull_back` never copies `results/costs/`, `costs.json`, `COSTS.md`, `provenance.jsonl` or `*.sqlite*`; it calls
  `scripts/orchestrator/judge_log_merge.py pull-box`, which (flock) mirrors the box's log to
  `results/costs/boxes/<box>.judge-calls.jsonl` and appends the bytes past a per-box offset to firo's ledger.
- **No stable key exists:** records carry `ts` to the second, model, build, usage, `seconds: null`. About 12% of lines
  repeat inside one box's own log, and 166-404 lines are identical across two boxes' disjoint logs (VERIFIED), so
  de-duplicating by content would drop real calls. The merge goes by lineage instead: the Dec 16 log + each box's whole
  log + firo's own lines (the part of a firo copy after its longest prefix shared with a known log). Tested on toy
  cases with known answers (13/13 lines; 6,014/6,014 with all 9 own lines, including lines written right after a
  replace).
- **Six v3 jobs still run** (bash pids 805, 4151631, 4166915, 4169353, 4183354, 4186797) and keep replacing the
  ledger every ~60 s. `judge_log_merge.py watch` (pid 135059) saves each replaced file's tail so firo's own lines are
  kept (dry run on 61 real segments: all matched a box log; 0.6% of own lines occur verbatim in a box log, the chance
  rate). When those pids exit, `/home/ubuntu/revert-recovery-20261218/finalize-judge-log.sh` refreshes the box
  mirrors, rebuilds the ledger and sets the per-box offsets; log `logs/judge-log-merge-20261218.log`, report
  `/home/ubuntu/revert-recovery-20261218/judge-logs/final-rebuild.json`.
- **Totals (VERIFIED, `judge_log_merge.py stats` and `judge-logs/U0-rebuild.json`):** before, firo's ledger (kept as
  `results/costs/judge-calls.jsonl.bak-20261218`): 166,622 calls, $4.4968. Interim rebuild at 00:37 AM ET: 2,894,080
  calls, $80.4156 = Dec 16 log 2,033,336 ($57.4020) + gpubox-3..8 (131,195 / 140,280 / 166,508 / 166,596 / 134,326 /
  121,593 calls) + 246 firo-own lines. It was overwritten again by the v3 jobs within a minute, as expected; the final
  figure comes from the finalizer. **Lost for good (INFERRED):** firo's own Jev calls from Dec 16 ~6:33 PM ET (end of
  the archived log) until the watcher started at 00:36 AM ET Dec 18, except 246 lines in the copies I read, because the v3 pull-back
  overwrote them. Not merged (outside the brief): the API boxes' `benchbook-api` ledgers (gpubox-1 392,095 calls,
  $10.9580; gpubox-2 207,399 calls, $5.3203; Dec 17), disjoint from these logs.

## What would prove this wrong

- A: a Dec 17 edit to a reverted tracked file that left no other file, commit or record; nothing checks for it.
- B: the eval-sample split is by token counts, not prompt text; the exact per-sample split of the runs with no
  pre-revert samples (all olmosft3b test parts, olmoraw p6-p8/gen2dist) was not reproduced by rebuilding prompts.
- C: the finalizer has not run yet; check `final-rebuild.json` (segments `unmatched` must be empty) when it does.

## Follow-up (main's plan, Fri 2026-12-18 ~00:55 AM to 01:12 AM ET)

- **Exact criterion, quarantine, refill: M90** (`measurements/M90-revert-quarantine-refill.md`). A sample is affected iff
  its X1 trace is one of the 564 AND its `tokens.prompt` does not match the prompt rebuilt from the restored store
  (known-answer test 6,099/6,099 clean, 0 undecided). By 01:11 AM, 16 runs and 6,082 samples were quarantined: lines in
  `samples.quarantine-revert-20261218.jsonl`, files in `quarantine-revert-20261218/`, marker
  `REFILL-PENDING-revert-20261218.json`. 11 running `olmosft3b` test parts get `-quarantine` CPU jobs that run when
  they end. 27 `-refill` jobs are queued at 95.101-95.183 (~32 GPU-h); `paper_val`/`test_read_inputs` refuse a marked
  test run. Amendment 2o in `docs/TEST-DECLARATION-2026-12-15.md` (Qwen's read unaffected; evidence there).
- **Box presync (VERIFIED):** the first box-local job after the restore (gpubox-4, `t-olmosft3b-v4min-gen2dist-p1of4`,
  1:03:59 AM) got the restored traces: sha256 of all 564 `trace.json` equal on box and firo, 3 min after start
  (`/home/ubuntu/revert-recovery-20261218/verify-box-presync.out`).
- **The 51 resurrected files:** each has its moved copy: 25 trace dirs in `traces/_rejected/` (9 also in `_leaked/`), and
  `results/transfer/pilot1-v4/cells.json` is byte-equal to `results/transfer/versions/pilot1-v4-granite-partial-render-v4/cells.json`.
  The resurrected dirs, which the revert created, were moved whole (not deleted) to
  `/home/ubuntu/revert-recovery-20261218/resurrected/`. The store is as before the revert; git shows them as ` D` again.
- **Correction (01:12 AM ET):** "596 trace.json files" above are 564 live traces + 32 under `_rejected/`. The B counts
  used sample X1 ids, so they are unchanged.
- **Ledger finalizer:** still waiting. At 01:12 AM ET, 4 of the 6 v3 `serve_and_run_local.sh` processes were alive and
  201 segments were saved.
- **Ledger finalizer: COMPLETE (Fri 01:45:14-01:46:08 AM ET; log `logs/judge-log-merge-20261218.log`, report
  `/home/ubuntu/revert-recovery-20261218/judge-logs/final-rebuild.json`).** The watcher stopped at 01:45:14 AM when the last
  v3 process exited (285 segments, all matched a known log). Final ledger: **2,990,531 calls, $83.0146**. Parts: Dec 16 log
  2,033,336 ($57.4020); gpubox-3..8 137,235 / 147,199 / 174,068 / 172,498 / 140,586 / 127,235 calls; firo's own 58,374
  ($1.5824), of which 57,864 came from the watcher's segments; 48 lines carried over during the write. Before: 166,622
  calls, $4.4968. Per-box offsets are set, so v4 `pull_back` now appends: at 01:46 AM `judge_log_merge.py stats` gave
  2,991,134 calls, $83.0303. Next: re-run `bench.costs` to refresh `results/costs.json` / `COSTS.md`.
