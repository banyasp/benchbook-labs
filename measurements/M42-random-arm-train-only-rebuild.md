# M42 · 2026-12-11 · Val random arm rebuilt with train-only served cases (O46 / R111)

**Status: COMPLETE** (2026-12-12 01:01 ET). The cells are rebuilt, the guards are in, and the re-runs for base, gen1
and gen2 are done. gen1-min's full val run (M41) used the fixed cells from the start.

**Result.** The fix moves the unrelated-case numbers by at most 4.1 points. No conclusion drawn from the old cells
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

## Not re-run (still on the old cells)
- the older local checkpoints and pilots: `sft-ckpt100-v4B`, `sft-ckpt300-v4B`, `ck100rl1-v4B`, `grpo-pilot1-v4B`;
- the API models: `luna-v4`, `haiku55-v4`, `qwen35-*`.

Their random-arm numbers still include the 23 test-served cells, and O46 discloses this. Re-run them if any enters the
paper's random-arm table.

## LLMs in the loop
- None for the rebuild (code only).
- The re-runs use Granite 4.2 8B (base and LoRA) as the policy.
- Scoring is `eval.allpairs` (allpairs-scoring-v4). A reply's options are matched to the key by exact text when every
  one repeats a key option. Otherwise the judge (Jev Choice) aligns them.
- **Claude-read:** the 23-cell old → new table comes from an unsaved ad-hoc query. It applies the same rules as the
  script to the 23 rebuilt cells' rows of each full run and each `-randfix` run.
