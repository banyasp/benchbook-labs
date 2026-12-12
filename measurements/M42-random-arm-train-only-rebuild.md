# M42 · 2026-12-11 · Val random arm rebuilt with train-only served cases (O46 / R111)

**Status: PARTIAL.** The cells are rebuilt and the guards are in. The re-runs for base, gen1 and gen2 are queued
(`scripts/randfix_eval.sh`, log `logs/randfix-queue.log`) to start after the gen1-min queue (about 00:30 ET on
2026-12-12). gen1-min's full val run (`sft-gen1min-v4minB`, M41) started at 02:24Z (21:24 ET), after the rewrite,
so it already uses the fixed cells. No numbers yet.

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

## Re-runs (queued)
`scripts/randfix_eval.sh`: the 23 cells, k = 4, `--no-control`, mode B, max_tokens 8000, each model with its original
scaffold.

| run | policy | scaffold |
|---|---|---|
| `base-v4B-randfix` | base | v4 |
| `sft-final-v4B-randfix` | gen1 (`results/sft/run-gen1/adapter`) | v4 |
| `sft-gen2-v4minB-randfix` | gen2 (`results/sft/run-gen2/adapter`) | v4min |

The corrected random-arm numbers per model will combine:
- the 38 unchanged random cells from the original run;
- the 23 re-run cells;
- the original run's no-case control replies, which are unaffected because they serve no case.

Both metrics are reported: % matching the answer key, and agreement with the model's own no-case choice (the eval
metric, Peter 2026-11-13).

**Caveat.** `base-v4B` and `sft-final-v4B` ran on 2026-11-14 with the method prompt before Peter's three-word
`analogical.v1.md` edit (2026-12-11 00:24 ET). Their re-runs use the edited prompt, so on the v4 scaffold the 23
re-run cells differ from the original 38 by those three words.

## Not re-run (still on the old cells)
- the older local checkpoints and pilots: `sft-ckpt100-v4B`, `sft-ckpt300-v4B`, `ck100rl1-v4B`, `grpo-pilot1-v4B`;
- the API models: `luna-v4`, `haiku55-v4`, `qwen35-*`.

Their random-arm numbers still include the 23 test-served cells, and O46 discloses this. Re-run them if any enters the
paper's random-arm table.

## LLMs in the loop
None for the rebuild (code only). The re-runs use Granite 4.2 8B (base and LoRA) as the policy. Scoring uses the
usual allpairs judge (Jev Choice) to align choices.
