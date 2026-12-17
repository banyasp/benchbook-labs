# M82 · gen5-p1: gen5's rows with the detailed v4 prompt (amendment 2g) and the amendment-2h queue

**Status:** PARTIAL. Data built and checked 2026-12-17 ~10:55-11:05 AM ET; training (`g5p1-train`), val and test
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
