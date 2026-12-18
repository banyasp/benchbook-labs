# M90 · 2026-12-18 · Eval samples built on traces reverted 10:39 PM - 00:23 AM: exact criterion, quarantine, refill

**Status: PARTIAL** (Fri 2026-12-18 01:11 AM ET; Claude subagent on main's plan). 16 runs quarantined (6,082 samples;
final). 11 `olmosft3b-gen5-v4minB-r69h` test parts were still running: each has a `-quarantine` CPU job that runs the
same criterion when its job ends (their counts below are as of 00:54-01:05 AM ET). p15 has a check-only job. The refill
jobs (`*-refill`, 27) are queued. Update this record when the last `-refill` job is done.
Context: `docs/ops/revert-recovery-20261218.md`; amendment 2o in `docs/TEST-DECLARATION-2026-12-15.md`.

## What happened

At 10:39:34 PM ET Thu Dec 17 a `git checkout`-like revert rewrote 1,757 tracked files to HEAD. 564 live traces
(`data/store/traces/<id>/trace.json`) went back to their pre-render-v4 text (plus 32 under `_rejected/`, unused by
prompts). The eval client builds every prompt from the store: `eval.allpairs.run_one` calls
`harness.pairs.build_pair_episode`, which calls `store.trace_json(x1)`. The files were restored at 00:23:55 AM ET.
Firo-side clients read the restored traces from then on. Box-local clients keep the data of their job's presync.

## Criterion (code `code/eval/analysis/revert20261218_affected.py`)

A sample is affected iff its X1 trace is one of the 564 AND its prompt differs from the prompt
`build_pair_episode` builds from the RESTORED store. Raw files hold only the completion, so the prompt is compared through
`tokens.prompt` (vLLM's count):
- the prompt is rebuilt twice, from the restored store and from a HEAD-trace store view
  (`/home/ubuntu/revert-recovery-20261218/headdata`, symlinks plus the HEAD copies);
- both builds go through the same calls as `run_one` and are tokenized with the run's tokenizer (`config.json`
  `tokenizer`, or `eval.allpairs.TOKENIZERS`; `add_special_tokens=False`).

Decision: equal to the restored count (or identical prompts) is clean. Equal only to the HEAD count is affected.
Anything else is undecided, which counts as affected.

**Known-answer test (VERIFIED):** every pre-revert sample on a reverted X1 must be clean. Result: 6,099 of 6,099 clean
across the 35 runs (Olmo, Llama and Qwen tokenizers), and 0 undecided samples anywhere (`--check`; output
`/home/ubuntu/revert-recovery-20261218/taskB/affected-all-1.json`, log `affected-all-1.log`).

## Counts per run (post-revert samples on a reverted X1)

| run | affected / clean / undecided | pre-revert check (clean / other) | quarantined | status |
|---|---|---|---|---|
| `eval-test/llamasft-gen5p1-v4B-r69h-gen2dist-p1of1` | 660 / 44 / 0 | 544 / 0 | 660 | final |
| `eval-test/llamasft-gen5p1-v4B-r69h-p6of8` | 0 / 10 / 0 | 354 / 0 | 0 | final |
| `eval-test/llamasft-gen5p1-v4B-r69h-p7of8` | 38 / 47 / 0 | 575 / 0 | 38 | final |
| `eval-test/llamasft-gen5p1-v4B-r69h-p8of8` | 0 / 191 / 0 | 669 / 0 | 0 | final |
| `eval-test/olmoraw-v4boxB-r69h-gen2dist-p1of2` | 756 / 0 / 0 | 0 / 0 | 756 | final |
| `eval-test/olmoraw-v4boxB-r69h-gen2dist-p2of2` | 492 / 0 / 0 | 0 / 0 | 492 | final |
| `eval-test/olmoraw-v4boxB-r69h-p1of8` | 0 / 332 / 0 | 720 / 0 | 0 | final |
| `eval-test/olmoraw-v4boxB-r69h-p2of8` | 0 / 404 / 0 | 516 / 0 | 0 | final |
| `eval-test/olmoraw-v4boxB-r69h-p3of8` | 359 / 75 / 0 | 506 / 0 | 359 | final |
| `eval-test/olmoraw-v4boxB-r69h-p4of8` | 309 / 44 / 0 | 331 / 0 | 309 | final |
| `eval-test/olmoraw-v4boxB-r69h-p5of8` | 319 / 35 / 0 | 34 / 0 | 319 | final |
| `eval-test/olmoraw-v4boxB-r69h-p6of8` | 364 / 0 / 0 | 0 / 0 | 364 | final |
| `eval-test/olmoraw-v4boxB-r69h-p7of8` | 660 / 0 / 0 | 0 / 0 | 660 | final |
| `eval-test/olmoraw-v4boxB-r69h-p8of8` | 860 / 0 / 0 | 0 / 0 | 860 | final |
| `eval-test/olmosft3b-gen5-v4minB-r69h-p1of16` | 452 / 72 / 0 | 0 / 0 | pending | running |
| `eval-test/olmosft3b-gen5-v4minB-r69h-p2of16` | 468 / 0 / 0 at ~01:00 | 0 / 0 | 476 | final (its -quarantine job, after the job ended) |
| `eval-test/olmosft3b-gen5-v4minB-r69h-p3of16` | 452 / 84 / 0 | 0 / 0 | 452 | final |
| `eval-test/olmosft3b-gen5-v4minB-r69h-p4of16` | 304 / 67 / 0 at ~01:00 | 0 / 0 | 304 | final (its -quarantine job; 80 clean) |
| `eval-test/olmosft3b-gen5-v4minB-r69h-p5of16` | 396 / 104 / 0 | 0 / 0 | pending | running |
| `eval-test/olmosft3b-gen5-v4minB-r69h-p6of16` | 280 / 78 / 0 | 0 / 0 | pending | running |
| `eval-test/olmosft3b-gen5-v4minB-r69h-p7of16` | 293 / 0 / 0 | 0 / 0 | pending | running |
| `eval-test/olmosft3b-gen5-v4minB-r69h-p8of16` | 281 / 0 / 0 | 0 / 0 | pending | running |
| `eval-test/olmosft3b-gen5-v4minB-r69h-p9of16` | 144 / 44 / 0 | 0 / 0 | pending | running |
| `eval-test/olmosft3b-gen5-v4minB-r69h-p10of16` | 121 / 22 / 0 | 0 / 0 | pending | running |
| `eval-test/olmosft3b-gen5-v4minB-r69h-p11of16` | 167 / 0 / 0 | 0 / 0 | pending | running |
| `eval-test/olmosft3b-gen5-v4minB-r69h-p12of16` | 110 / 0 / 0 | 0 / 0 | pending | running |
| `eval-test/olmosft3b-gen5-v4minB-r69h-p13of16` | 187 / 41 / 0 | 0 / 0 | pending | running |
| `eval-test/olmosft3b-gen5-v4minB-r69h-p14of16` | 213 / 0 / 0 | 0 / 0 | pending | running |
| `eval-test/olmosft3b-gen5-v4minB-r69h-p15of16` | 0 / 74 / 0 | 0 / 0 | pending | running (started after the restore, firo-side client) |
| `eval-test/qwensft-gen5p1-v4B-r69h-gen2dist-p1of1` | 0 / 30 / 0 | 1218 / 0 | 0 | final |
| `eval-val/olmosft3b-gen5-v4boxB-nocase-r69h` | 25 / 33 / 0 | 42 / 0 | 25 | final |
| `eval-val/olmosft3b-gen5-v4minB-r69h-gen2dist` | 7 / 34 / 0 | 123 / 0 | 7 | final |
| `eval-val/olmosft3b-gen5-v4minB-r69h-p2of4` | 0 / 41 / 0 | 291 / 0 | 0 | final |
| `eval-val/olmosft3b-gen5-v4minB-r69h-p3of4` | 1 / 12 / 0 | 43 / 0 | 1 | final |
| `eval-val/olmosft3b-gen5-v4minB-r69h-p4of4` | 0 / 59 / 0 | 133 / 0 | 0 | final |

Totals at 01:11 AM ET (from the 28 marker files): 16 runs quarantined, 6,082 samples. `olmosft3b` test p16 started at
12:53 AM on a firo-side client, after the restore, so INFERRED clean; it is not in the classifier set.

## Quarantine (code `code/eval/analysis/revert20261218_quarantine.py`)

- Affected lines are moved, never deleted, to `samples.quarantine-revert-20261218.jsonl` in the run dir. The remaining
  lines are written to a temp file and `os.replace`d over `samples.jsonl`; the swap is refused if an `eval.allpairs`
  process is writing the run or the file changed while it was read.
- Their raw/ and details/ files are moved to `quarantine-revert-20261218/{raw,details}/`.
- Marker: `REFILL-PENDING-revert-20261218.json` (ids, counts). Runs still running got a placeholder marker.
  `paper_val` (test split; v8 `refill_guard`) and `test_read_inputs` (v4) refuse a run dir with the marker
  (VERIFIED on a toy dir; the val split is not refused).
- **Resume check (VERIFIED on a scratch copy of `olmoraw-v4boxB-r69h-p5of8`):** after quarantine, the scheduler's
  to-do set (`pairs_schedule` minus done sample ids, as `run_items` computes it) equals exactly the 319 quarantined ids.
  Seeds are per sample id (`sample_seed`), so a refill regenerates the same (cell, sample) pairs with the same seeds.
  `--finish` renamed the marker to `REFILL-DONE-revert-20261218.json` only after all ids were back.

## Refill jobs (`docs/ops/orchestrator/jobs.yaml`; previous copy `versions/jobs.v-before-revert-refill-20261218.yaml`)

- Each job id is `<original>-refill`, with the same script, env and args as the original, plus a last command
  `revert20261218_quarantine --finish`. Each depends on its original job, or on `<original>-quarantine` when the
  original was still running.
- Priorities (cap2p-* start at 95.21): Llama test 95.101-95.102, Olmo test 95.111-95.134, Olmo val 95.181-95.183.
- Generator `/home/ubuntu/revert-recovery-20261218/make_refill_jobs.py`. est_hours = original est_hours x affected /
  scheduled + 0.15 h serve start (0.75 assumed for parts still running). **Total estimate: 32.25 GPU-hours** over 27
  refill jobs (INFERRED; the original estimates were not measured rates).

## LLMs in the loop

None for the counts (tokenizers only). The refills generate with the same served models as the originals (Llama 3.1 8B +
`run-gen5-llama31-p1`, Olmo 3 7B base, Olmo 3 7B + `run-gen5-olmo3b`), scored by Jev as before.

## What would prove this wrong

- A tokenizer count that differs from vLLM's by a constant would show up as undecided; none did, and all 6,099 known-clean
  samples matched exactly.
- When the HEAD and restored prompts differ in text but have equal token counts, the code counts the sample as affected
  (conservative), never as clean. So an affected sample can't be missed this way, but a clean one could be refilled
  needlessly. Not counted separately.
- Not checked: a running part's final count. Its `-quarantine` job log has it.
