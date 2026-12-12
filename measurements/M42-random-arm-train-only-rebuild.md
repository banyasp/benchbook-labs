# M42 · 2026-12-11 · Val random arm rebuilt with train-only served cases (O46 / R111)

**Status: COMPLETE** (2026-12-12 01:01 ET; part 2, the older checkpoints and API models, 12:11 ET). The cells are rebuilt, the guards are in, and the re-runs for base, gen1
and gen2 are done. gen1-min's full val run (M41) used the fixed cells from the start.

**Result.** The fix moves the unrelated-case numbers by at most 3.3 points, for every model re-run (part 2, below,
covers the older checkpoints and the API models). No conclusion drawn from the old cells
changes.
- On the eval metric (agreement with the model's own no-case choice), the SFT models are at 59.8% (gen1) and 60.7%
  (gen2), against base at 54.9%.
- On the answer key, gen2 is still the highest at 66.0%.

## Why
O46: 23 of the 61 val `random` cells in `results/pairs-v1/eval-val/cells-val.json` served a **test-split** scenario
as the unrelated case. `pipeline.datasets.pairs_v1.assemble` drew the random X2 from every pilot anchor regardless of
split. SFT already dropped random cells whose served anchor was not train, but the val cells kept theirs. Peter,
2026-12-11 (21:5x ET): "Yes, rebuild them".

## What changed
- **Cells.** `PYTHONPATH=code .venv-evals/bin/python -m pipeline.datasets.random_split_fix <files>`
  (`code/pipeline/datasets/random_split_fix.py`, new). For every `random` cell whose X1 is val and whose X2 is test:
  - the new X2 is drawn from the train-split anchors of the `full` build;
  - it follows `assemble`'s rule (different family and, when possible, different domain);
  - the draw is seeded by the cell id (`pairs-v1|random-trainonly|<cell>`), so the same cell gets the same X2 in
    every file;
  - kept unchanged: cell id, X1, arm and key. Changed: `x2`, `chain` and `x2_gold`; `x2_replaced` records the old X2.

  Results of the rewrite, with an old copy of each file in a `versions/` folder next to it
  (`*.v-before-random-split-fix.json`):

  | file | cells rewritten |
  |---|---|
  | `results/pairs-v1/eval-val/cells-val.json` | 23 of 485 |
  | `results/pairs-v1/eval-val/cells-val-sub100.json` | 4 of 100 |
  | `results/pairs-v1/eval-val/cells-val-rlready30.json` | 8 of 177 |
  | `data/datasets/pairs-v1/cells-full.json` | 27 of 5,264 (val X1 only) |

  `cells-full.json` has 235 random cells in all that serve a test case to a non-test X1. The other 208 have a train X1
  and are left as drawn. SFT never used them (it drops random cells with a non-train served anchor), and redrawing
  them would change what a rebuild of the SFT data picks up.
- **Verified.** In `cells-val.json` exactly 23 cells differ, only in `x2` / `chain` / `x2_gold` / `x2_replaced`. Every
  new X2 is train-split and from a different family, and `cells-full.json` has the same X2 for each of those cells.
- **Files with no cell serving a test case to a non-test X1** (checked with the same function):
  - `cells-full-ext.json`, `cells-lookalike.json`;
  - `cells-val-followsarms.json`, `cells-val-gen2dist.json`;
  - `results/sft/gen1/cells.json` (2,217), `results/sft/gen2/new/cells.json` (1,062).
- **The 23 cells alone:** `results/pairs-v1/eval-val/cells-val-randfix23.json`.
- **Guards.**
  - `eval.allpairs run` now refuses to create a run whose cells serve a test case to a non-test X1. Override with
    `--allow-test-x2`. Checked by running it on the old file: it refused, naming PV1-full-00970, and made no model call.
  - `pairs_v1.assemble` now applies the same redraw to val X1 random cells before it writes `cells-<tag>.json`.
  - Old copies: `code/eval/versions/allpairs.v-before-test-x2-guard.py` and
    `code/pipeline/datasets/versions/pairs_v1.v-before-random-trainonly.py`.

## Re-runs
`scripts/randfix_eval.sh`: the 23 cells (`cells-val-randfix23.json`), k = 4, `--no-control`, mode B, max_tokens 8000,
each model with its original scaffold. Log `logs/randfix-queue.log`.

| run | policy | scaffold | time |
|---|---|---|---|
| `base-v4B-randfix` | base | v4 | 05:24–05:41Z (00:24–00:41 ET) |
| `sft-final-v4B-randfix` | gen1 (`results/sft/run-gen1/adapter`) | v4 | 05:42–05:52Z (00:42–00:52 ET) |
| `sft-gen2-v4minB-randfix` | gen2 (`results/sft/run-gen2/adapter`) | v4min | 05:53–06:01Z (00:53–01:01 ET) |

Each re-run has 92 replies (23 × 4). Every reply serves the new train-split X2 (checked against the cell file), and
none is unparsed except 2 of base's.

## Results: unrelated case (val, 61 cells, k = 4)
The corrected numbers combine:
- the 38 unchanged cells from each model's original full run;
- the 23 re-run cells;
- the original no-case control replies, which serve no case and are unaffected.

Agreement follows M40's rule: reply i with the unrelated case against reply i with no case on the same X1; a reply
with no translated choice never agrees. Table: `cd code && ../.venv-evals/bin/python -m eval.analysis.m41_gen1min_fullval`
(rows "random, …").

| unrelated case | base (v4) | gen1 (v4) | gen1-min (v4min) | gen2 (v4min) |
|---|---|---|---|---|
| **fixed 61, % agree with own no-case choice (eval metric)** | **134/244 54.9%** | **146/244 59.8%** | n/a (O47) | **148/244 60.7%** |
| fixed 61, % answer key | 110/244 45.1% | 148/244 60.7% | 145/244 59.4% | 161/244 66.0% |
| fixed 61, % labelled not_governed | 30.3% | 98.4% | 99.6% | 99.6% |
| old 61 (M40), % agree | 142/244 58.2% | 145/244 59.4% | — | 144/244 59.0% |
| old 61 (M40), % answer key | 114/244 46.7% | 153/244 62.7% | — | 161/244 66.0% |

On the 23 rebuilt cells alone, old served case → new served case (ad-hoc query, see below):

| 23 cells | base | gen1 | gen2 |
|---|---|---|---|
| % agree | 59/92 64.1% → 51/92 55.4% | 51/92 55.4% → 52/92 56.5% | 61/92 66.3% → 65/92 70.7% |
| % answer key | 48/92 52.2% → 44/92 47.8% | 55/92 59.8% → 50/92 54.3% | 64/92 69.6% → 64/92 69.6% |
| % not_governed | 28/92 → 29/92 | 87/92 → 90/92 | 87/92 → 91/92 |

gen1-min (fixed cells from the start) on the same 23 cells: answer key 50/92 54.3%, not_governed 92/92.

- **The change is small, and its direction differs by model.** Agreement: base −3.3, gen1 +0.4, gen2 +1.7 points.
  Answer key: base −1.6, gen1 −2.0, gen2 0.0.
  - With k = 4 on 23 cells, these moves are within decoding noise. M41 found two draws of the same requests differing on
    9% of choices.
  - There is no sign that the test-split cases helped or hurt.
- **The SFT models say not_governed to an unrelated case almost always** (98.4–99.6%). Base says it 30.3% of the time.
- gen1-min has no agreement number, because its no-case replies do not parse (O47).

**Caveat.** `base-v4B` and `sft-final-v4B` ran on 2026-11-14 with the method prompt before Peter's three-word
`analogical.v1.md` edit (2026-12-11 00:24 ET). Their re-runs use the edited prompt, so on the v4 scaffold the 23
re-run cells differ from the original 38 by those three words.

## Re-runs, part 2: older checkpoints and API models
Peter (2026-12-12): "sure proceed". `scripts/randfix_eval2.sh` ran the same 23 cells (k = 4, no control), each model
with its original mode, scaffold and max_tokens (log `logs/randfix2-queue.log`, 11:03–12:11 ET).
- **Bedrock, in parallel:** Luna v4 (A, 8k) and Haiku 5.5 v4 (A, 16k). Luna v4defer covers the 4 rebuilt cells of sub100.
- **GPU:** SFT ckpt-100, ckpt-300, ckpt-100 + RL and final + RL pilot1 (Granite LoRAs, mode B, v4), then Qwen3.5-9B
  (guided, A).
- **Haiku 5.5 refused 11 of 92** (`RefusalError`, `content_filtered`, in `haiku55-v4-16k-randfix/errors.jsonl`). The
  refusals are recorded, not worked around (O40). Its numbers are over the 81 answered replies, and over 215 of 244 on
  the fixed 61 cells.
- **Luna v4defer has no no-case replies.** Only its answer-key rate exists. `runs.yaml` used to say it had no-case
  replies for its 57 X1s; corrected.

Table: `cd code && ../.venv-evals/bin/python -m eval.analysis.m42_randfix_all` (saved script; same rules as above).

| model | fixed 61: % answer key | fixed 61: % agree with own no-case | fixed 61: % not_governed | old 61: key / agree |
|---|---|---|---|---|
| base Granite (v4) | 110/244 45.1% | 134/244 54.9% | 30.3% | 46.7% / 58.2% |
| SFT gen1 ckpt-100 (v4) | 138/244 56.6% | 124/244 50.8% | 76.6% | 59.4% / 51.2% |
| SFT gen1 ckpt-300 (v4) | 149/244 61.1% | 159/244 65.2% | 96.3% | 61.9% / 67.2% |
| SFT gen1 final (v4) | 148/244 60.7% | 146/244 59.8% | 98.4% | 62.7% / 59.4% |
| ckpt-100 + RL (v4) | 139/244 57.0% | 118/244 48.4% | 86.9% | 54.9% / 48.0% |
| final + RL pilot1 (v4) | 159/244 65.2% | 147/244 60.2% | 99.6% | 65.2% / 60.2% |
| SFT gen2 (v4min) | 161/244 66.0% | 148/244 60.7% | 99.6% | 66.0% / 59.0% |
| Qwen3.5-9B (guided, A) | 137/244 56.1% | 140/244 57.4% | n/a (no relation field) | 59.0% / 60.7% |
| GPT-6 Luna (v4, A) | 140/244 57.4% | 192/244 78.7% | 97.1% | 56.1% / 77.0% |
| Claude Haiku 5.5 (v4, A, 16k) | 90/215 41.9% | 120/215 55.8% | 94.4% | 39.6% / 55.0% (of 222) |
| GPT-6 Luna (v4defer, sub100: 20 cells) | 43/80 53.8% | n/a | 100.0% | 53.8% / n/a |

- **No conclusion changes.** The largest moves are −3.3 points of agreement (base, Qwen) and −2.9 on the answer key
  (Qwen). Everything else moves by 2.8 points or less.
- **Ranking on the eval metric.** Luna agrees with its own no-case choice far more than any Granite model (78.7%). The
  Granite SFT models sit at 59.8–65.2%, ckpt-100 and ckpt-100 + RL below base (50.8%, 48.4% vs 54.9%).
- **Not re-run, and why:**
  - `haiku55-v4`: stopped, superseded by the 16k run.
  - `qwen35-v4A`: 35 replies, no random cells.
  - `sft-final-v4bare`: stopped, and it writes no YAML (M37).
  - The `eval-val-rlready` pilots (30 X1s, `cells-val-rlready30.json`, 8 rebuilt cells): superseded by M31's full val.
    Their random-arm numbers still include test-served cases.

## LLMs in the loop
- None for the rebuild (code only).
- Part 2 policies: the Granite LoRAs above, Qwen3.5-9B (local vLLM), GPT-6 Luna and Claude Haiku 5.5 (Bedrock).
- The re-runs use Granite 4.2 8B (base and LoRA) as the policy.
- Scoring is `eval.allpairs` (allpairs-scoring-v4). A reply's options are matched to the key by exact text when every
  one repeats a key option. Otherwise the judge (Jev Choice) aligns them.
- **Claude-read:** the 23-cell old → new table comes from an unsaved ad-hoc query. It applies the same rules as the
  script to the 23 rebuilt cells' rows of each full run and each `-randfix` run.
