# M82 · gen5-p1: gen5's rows with the detailed v4 prompt (amendment 2g) and the amendment-2h queue

**Status:** PARTIAL (updated 11:20 AM ET, see the last section). Data built and checked 2026-12-17 ~10:55-11:05 AM ET; training (`g5p1-train`), val and test
reads queued 11:08 AM ET, not started. Update this entry when `results/sft/run-gen5-p1` exists and when the val runs
finish (test runs: counts and scoring-error fields only). Written 11:09 AM ET by a Claude subagent (for main).
Labels: VERIFIED = command + saved output named; RECORD = read in a named record; INFERRED = my estimate.

## Why
Test declaration amendment 2g (commit e7fcde7bc, RECORD): H6 = T1[P1-trained]·P1 − T1[P0-trained]·P0, so a new Granite
adapter is trained on exactly gen5's rows with only the prompt changed to the detailed `v4` scaffold, and inferred with
v4. Amendment 2h (commit 3a9764b0c, RECORD): trained P0 is evaluated with its training prompt `v4min` (also the no-case
row); SFT `v4box` reads are secondary; Llama/Olmo SFT replication reads switch to v4min.

## Data
- In: `results/sft/gen5/golden.jsonl` (2,183 rows, the gen5 adapter's training data), `results/sft/gen2/val/golden.jsonl`
  (299 rows, gen5's val-loss data: `scripts/gen5_queue_20261216.sh` passes `--eval-data results/sft/gen2/val/golden.jsonl`;
  `logs/run-gen5.log` "299 eval examples").
- Out: `results/sft/gen5-p1/golden.jsonl` (2,183), `results/sft/gen5-p1/val/golden.jsonl` (299); checks
  `results/sft/gen5-p1/check-{allpairs,train,val,train-e2e}.json`; counts `results/sft/gen5-p1/coverage-counts-20261217.jsonl`.
- Config `code/training/configs/sft_lora.v14-gen5-p1-1ep.yaml` = v10-gen5-1ep with only the data paths changed (seed 0,
  273 steps, warmup 14, decay 27, sequential); output `results/sft/run-gen5-p1`.

## Code and commands
`code/pipeline/sft/gen5_p1.py`: replaces the one v4min `<benchbook_format>` block (format.min.md / format.min-noref.md)
with what `eval.allpairs` appends for scaffold v4 (`<benchbook_method>` analogical.v1 with a case + format.v4 with the
case ids + the modes.v1 B line), both built by `harness.episode` functions with `eval.allpairs.SCAFFOLDS` settings;
refuses a row where the block is not found exactly once at the end of a message. Targets, prefill, ids, order kept.
```
PYTHONPATH=code HF_HOME=/data/hf HF_HUB_OFFLINE=1 .venv/bin/python -m pipeline.sft.gen5_p1 build --src results/sft/gen5/golden.jsonl --out results/sft/gen5-p1/golden.jsonl
PYTHONPATH=code ... -m pipeline.sft.gen5_p1 build --src results/sft/gen2/val/golden.jsonl --out results/sft/gen5-p1/val/golden.jsonl
PYTHONPATH=code ... -m pipeline.sft.gen5_p1 check-allpairs --n 5 --out results/sft/gen5-p1/check-allpairs.json
PYTHONPATH=code ... -m pipeline.sft.gen5_p1 check --src results/sft/gen5/golden.jsonl --new results/sft/gen5-p1/golden.jsonl --out results/sft/gen5-p1/check-train.json
PYTHONPATH=code ... -m pipeline.sft.gen5_p1 check --src results/sft/gen2/val/golden.jsonl --new results/sft/gen5-p1/val/golden.jsonl --out results/sft/gen5-p1/check-val.json
PYTHONPATH=code ... -m pipeline.sft.gen5_p1 check-train-e2e --n 5 --seed 7 --out results/sft/gen5-p1/check-train-e2e.json
python3 code/eval/analysis/run_counts.py '<run dir glob>' ...      # counts only
```
LLMs in the loop: none (no generation, no judge). The allpairs checks run `eval.allpairs.run_one` with generation
stubbed (it captures `ep.prompt_text`, the string sent to vLLM, then stops).

## Results (VERIFIED, from the named outputs)
- (a) 2,183 rows, ids identical and in the same order (`check-train.json`); val 299, same (`check-val.json`).
- (b) completions 2,183/2,183 and prefill 2,183/2,183 byte-identical; val 299/299 and 299/299.
- (c) 5 random in-set val cells of `cells-val-m48.r69h.json` (seed 20261217: PV1-full-00975, -04023-r69b, -02166,
  -02954, -00734-r69b) and their 5 no-case control items: `to_v4(allpairs v4min prompt) == allpairs v4 prompt` 10/10
  byte for byte (`check-allpairs.json`). The two prompts differ (e.g. 18,777 vs 26,910 chars), so the check can fail.
  Extra, end to end on training rows: 5 random gen5 rows of stored-X2 arms (seed 7): allpairs' v4min prompt equals the
  gen5 training prompt 5/5 and allpairs' v4 prompt equals the gen5-p1 training prompt 5/5 (`check-train-e2e.json`). Not
  checked end to end: rows whose served case is not the stored X2 (distinguished, hardneg, revised, G2L/G3 lookalike);
  for them only (d) holds (the transform touches the format block only).
- (d) prompt differs from gen5's only in the instructions section (prefix and suffix identical, inserted block equal to
  the v4 block): 2,183/2,183 (all with a case); val 299/299 (296 with a case, 3 no case). Diff of row
  sft-G3-PV1-full-02005 in `check-train.json` `diff_first_row`: + `<benchbook_method>` (analogical.v1) and the v4 format
  block replace the one v4min line.
- (e) tokens through `training.sft_data.build_examples` (Granite tokenizer, the trainer's own encoder): gen5 max 9,393,
  median 6,406, mean prompt 4,140; gen5-p1 max 11,498, median 8,511, mean prompt 6,245; 0 rows over max_length 16,000,
  0 format rejects. Val: max 10,649, 0 over.

## Amendment 2h checks (counts only; test results never read)
- Granite gen5 v4min test (`results/pairs-v1/eval-test/sft-gen5-v4minB-r69h-p{1..8}of8`, `-gen2dist-p{1,2}of2`): m49 8
  parts, 10,492 samples (expected (2,249 in-set cells + 374 X1 controls) x 4 = 10,492), 10,492 unique ids, 1,496
  control; gen2dist 2 parts, 2,188 (= 547 x 4), unique; score_error 0 and errors.jsonl 0 in all 10 parts; no live process.
- T1·P0 no-case row with v4min: it is the `control` phase inside each m49/m48 run (not a separate run). Val: gen5
  `sft-gen5-v4minB-r69h` 300 control, Qwen `qwensft-gen5-v4minB-r69h` 300, Llama `llamasft-gen5-v4minB-r69h` 300 (75 X1
  x 4; 0 score_error each); Olmo: old adapter's run live (1,697 so far), retrained adapter's `olmo3b-val-v4min` queued
  with control. Test: gen5 done (1,496 control above); Qwen (`t-qwensft-v4min-m49-*`, queued, with control), Llama and
  Olmo (new v4min jobs, with control). No separate no-case job was needed.

## Queue (jobs.yaml, versions copy `docs/ops/orchestrator/versions/jobs.v6-before-gen5p1-amend2g2h-20261217.yaml`)
- Added: `g5p1-train` 35 (est 4.3 h, INFERRED: run-gen5's 11,493 s train_runtime x median-token ratio 8,511/6,406);
  `g5p1-val-m48`, `g5p1-val-gen2dist` 35.1; `t-g5p1-v4-m49-p1..8of8`, `-gen2dist-p1..2of2` 35.2 (after both val runs);
  `t-llamasft-v4min-*` 41.6 (4+1 parts, gate logs/GO-llama-test); `t-olmosft3b-v4min-*` 80.5 (8+2, after olmo3b-train).
- Demoted, nothing cancelled, running parts untouched: `t-g5-v4box-*` not started (m49 p8, gen2dist p1-p2) 34 -> 79.0
  (p1-p7 running); crossed `t-g5-v4-*` 45 -> 79.1; `t-llamasft-v4box-*` 41.6 -> 79.2; `t-olmosft3b-v4box-*` 80.5 -> 80.85.
- Test runbook v6 (`scripts/test_once_runbook.sh`, v5 in `scripts/versions/`): reads `gen5p1-v4`, `llamasft-v4min`,
  `olmosft3b-v4min`; installed by atomic `mv` (the 7 running parts keep the old file open: `/proc/<pid>/fd` shows
  "(deleted)").
- ETA (INFERRED, `docs/site/build_gpuq_page.py` simulation at 11:08 AM ET, est_hours only): g5p1-train 11:15 AM-3:33 PM,
  val to 7:33 PM, gen5-p1 test read complete Fri 12:52 AM ET.

## Update 2026-12-17 11:20 AM ET: amendment 2i, Peter's no-case exception, Qwen / Llama P1 data
Amendment 2i (commit 43e7a8d86, RECORD; its header says written 11:11 AM ET but quotes Peter at "~11:20 AM ET", later
than the header): trained models never read case cells with the box prompt. Exception (Peter, relayed by main this morning,
RECORD): the trained models' NO-CASE row is read with the box prompt.

**Cancelled 11:11 AM ET (19 jobs, none had started; VERIFIED: status page shows `cancelled`, the 7 running parts still
`running`):** t-g5-v4box-m49-p8of8, t-g5-v4box-gen2dist-p1of2, -p2of2; t-llamasft-v4box-m49-p1..4of4,
-gen2dist-p1of1; olmo3b-val-v4box; t-olmosft3b-v4box-m49-p1..8of8, -gen2dist-p1..2of2. Running t-g5-v4box-m49-p1..7of8
continue (records; their control phase is reused as the gen5 test no-case row for X1 slices 1-7).

**Box no-case coverage (val m48 .r69h: 75 X1 x 4 = 300; test m49 rf4: 374 X1 x 4 = 1,496), counts VERIFIED with
`code/eval/analysis/run_counts.py`, results never read:**
| model | val | test |
|---|---|---|
| Granite gen5 | exists: sft-gen5-v4boxB-nocase-r69h 300 | slices 1-7 in running parts (control so far 92/94/94/93/88/47/47 of 188 each at 11:12 AM); slice 8 queued `t-g5-v4box-nocase-p8of8` (34) |
| Qwen gen5 | exists: control of qwensft-gen5-v4boxB-r69h 300 | queued `t-qwensft-v4box-nocase-p1..2of2` (41) |
| Llama gen5 | exists: control of llamasft-gen5-v4boxB-r69h 300 | queued `t-llamasft-v4box-nocase-p1..2of2` (41.6) |
| Olmo3b | queued `olmo3b-val-nocase-box` (80.3) | queued `t-olmosft3b-v4box-nocase-p1..2of2` (80.5) |
| gen5-p1 | queued `g5p1-val-nocase-box` (35.1) | queued `t-g5p1-v4box-nocase-p1..2of2` (35.2) |
| Qwen P1 / Llama P1 | queued `qp1-` / `lp1-val-nocase-box` (90.1 / 90.4) | queued `t-qp1-` / `t-lp1-v4box-nocase-*` (90.2 / 90.5) |
No-case-only jobs use `--control-only` (allpairs `pairs_schedule`: control items only, no case cells); test runbook v7
reads `*-v4box-nocase`. A PART slice is the same X1 slice in every read (sorted in-set X1s of the same file).

**Qwen / Llama P1 data (VERIFIED, `results/sft/gen5-{qwen35,llama31}-p1/check-*.json`):** (a) 2,183 / 2,181 rows, ids
in order; (b) completions and prefill 2,183/2,183, 2,181/2,181; (c) allpairs `qwensft` / `llamasft` v4 = converted v4min,
10/10 each (same 5 val cells + controls), and training rows end to end 5/5 v4min and 5/5 v4 each (Llama under its repo
no-date template); (d) only the instructions block differs 2,183/2,183, 2,181/2,181 (Llama val 299/299); (e) max 10,922
(Qwen tokenizer) / 10,629 (Llama), 0 over 16,000, 0 format rejects. Qwen's val-loss set stays results/sft/gen-val-qwen35
(as run-gen5-qwen35): its prompts are an OLDER v4 render (`check-v4-block` 0/296 match the current v4 block); eval loss
only. Configs v15 (v12 copy, .venv-qwen) and v16 (v13 copy). Train est 4.3 h / 3.5 h (INFERRED: past train hours x
median-token ratio). Chains at 90-90.5 (after every Olmo job).

**ETAs (INFERRED, `build_gpuq_page.simulate` at 11:20 AM ET, est_hours only):** gen5-p1 test read Fri 12:16 AM;
Llama v4min test read Thu 9:52 PM; Olmo done Fri 1:52 PM; Qwen P1 done Fri 6:30 PM; Llama P1 done Fri 10:22 PM.

## Update 2026-12-17 11:32 AM ET: running gen5 box test parts stopped; gen5 test no-case row re-queued fresh
- Peter approved interrupting (relayed by main). `cancel: true` on the 7 running `t-g5-v4box-m49-p1..7of8` at 11:27 AM
  ET (jobs.yaml copy `versions/jobs.v9-before-stop-g5-v4box-running-20261217.yaml`). The daemon's cancel path sent
  SIGTERM to each job's process group (`cancel-kill` events 11:28:42-11:29:47 AM ET), recorded rc 99 / retry_wait, then
  `cancelled` (all 7 by 11:30:54 AM ET). VERIFIED (events.jsonl, state.json): no `sft-gen5-v4boxB-r69h-p*` process
  left; claims released and each GPU re-used by the next job within one tick (a GPU is only launched on when < 1,000
  MiB, no compute process, no claim); serve_and_run's EXIT trap stopped the vLLM servers. Partial folders kept (665,
  643, 657, 575, 504, 483, 282 samples), records only.
- gen5's box no-case row on test is now `t-g5-v4box-nocase-p1..8of8` (priority 34, all 1,496 items fresh, not reused
  from the stopped parts); p1-p7 started 11:29-11:30 AM ET on the freed GPUs (firo 0, gpubox-1 1/3, gpubox-2 0/1/2/3);
  p8 waits for a GPU.
- Check (VERIFIED, jobs.yaml + state.json scan): no trained-model box job with case cells is queued; ONE is still
  running: `olmo-sft-val-box` (val, the superseded Olmo adapter run-gen5-olmo3, since 7:15 AM ET). Not stopped (not in
  the approval); flagged to main.
- ETAs (INFERRED, simulation 11:32 AM ET): gen5 test no-case done Thu 11:51 AM; g5p1-train ends Thu 3:57 PM; gen5-p1
  test read Fri 12:23 AM; Llama v4min test read Thu 9:18 PM ET.

## Update 2026-12-17 12:00 PM ET: Granite-first and makespan changes (main relaying Peter 11:40-11:50 AM ET)
- **Val gate cut (gen5-p1):** test parts now depend only on `g5p1-smoke` (50 in-set val cells x k 2 = 100 replies, v4;
  `eval.analysis.format_smoke` + new `eval.analysis.smoke_gate`, exit 1 unless verdict parsed >= 95%, refusals <= 1,
  length stops <= 5%, errors <= 5). Known answer (VERIFIED): passes gen5+v4 val gen2dist (488/488 verdicts) and
  gen5+v4min gen2dist; fails base Olmo v4 smoke (35/40) and base Llama v4 smoke (37/40). Full val runs in parallel as
  parts (`g5p1-val-m48-p1..4of4`; paper_val reads parted runs). Test m49 re-split 8 -> 16 parts, gen2dist 2 -> 4.
- **Resume (VERIFIED, `results/orchestrator-smoke/resume-test-20261217`, base Granite, stub judge, 12 cells x k 2):**
  killed (SIGTERM) at 9/24 samples; restart skipped 9, wrote 10 more; the first 9 lines byte-identical, 19 lines all
  parse, 19 unique ids, no duplicates. 5 samples failed when the borrowed endpoint (firo's no-case job) shut down; they
  were logged in errors.jsonl, not counted done, and retried on the next resume (no endpoint then, so 19/24 remain).
  The interrupted Olmo run (below) also ends on a whole line (1,875 lines, all parse).
- **Preemption live (orchestrator v5, `scripts/orchestrator/orchestrator.py`; copy before it
  `versions/orchestrator.v4-before-preempt-20261217.py`; jobs.yaml `preempt:` block, enabled):** a ready job with
  priority < 40 and no free GPU stops one running eval job (serve_and_run.sh) with priority >= 40, never training,
  never within 20 min of est_end; lowest priority, then most remaining; one at a time, >= 3 min apart, <= 12/h; victim
  -> pending, outputs kept, resumes. Tests (VERIFIED): dry run with 9 fake running jobs chose lp1-val-m48 (lowest
  eligible; a training job and a job 10 min from its end were skipped), a second run inside 3 min did not preempt; a
  live unit test killed the eval victim (pending, attempts restored) and left the training job running. Daemon
  restarted 11:54:45 AM ET (watchdog, run 4). Live: 11:55:33 preempt t-qwensft-v4min-m49-p4of4 for olmo3b-train
  -> preempted 11:57:36 -> olmo3b-train started 11:59:52 on gpubox-2 GPU 3; 11:59:53 preempt t-qwensft-v4min-m49-p3of4
  for qp1-train. Training chains raised to 33.1-33.3 (olmo3b, qp1, lp1); their evals keep their priorities.
- **Olmo old-adapter val (`olmo-sft-val`) interrupted 11:41 AM ET:** SIGTERM to its process group (serve_and_run's
  trap stopped its server 11:41:25); 1,875 samples kept; priority 29 -> 80.95, so its retry resumes later. (The
  daemon's 11:35-11:47 tick-errors came from main's earlier cancel of olmo-sft-val-box, fixed by main 11:48.)
- **Amendment 2l queued (priority 36):** base Granite, box, case cells, `--equities none`, `--no-control` (the E0
  no-case row exists): val `base-v4boxB-noeq-r69h` 1,876 + `-gen2dist` 488; test runbook v8 read `base-v4box-noeq`,
  8 + 2 parts (8,996 + 2,188).
- **Long eval parts split (none had started):** qwenbase-v4box test 4 -> 8, llamasft-v4min test 4 -> 8, olmosft3b-v4min
  test 8 -> 16 and gen2dist 2 -> 4, qp1/lp1 test 4 -> 8, qp1/lp1 val m48 1 -> 4, olmo3b-val-v4min -> 4 m48 parts +
  gen2dist job.
- **Simulation (INFERRED, est_hours; 15 GPUs = firo + gpubox-1/2 + six 1-GPU eval boxes from 1 PM; training only on
  the big boxes; preemption not modelled) at 11:58 AM ET:** Granite paper runs Thu 7:47 PM (with the crossed read
  10:59 PM); Qwen 9:11 PM; Llama 9:38 PM; Olmo Fri 6:32 AM; P1 adapters Fri 7:32 AM; everything Fri 7:32 AM.
  Remaining planned work 266.5 GPU-h: even perfect packing on 15 GPUs ends Fri ~6:08 AM, so "everything tonight" is not
  reachable at these estimates.
