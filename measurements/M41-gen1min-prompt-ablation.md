# M41 · 2026-12-11 · gen1-min: gen1's rows with the one-line prompt (prompt vs data ablation)

**Status: COMPLETE** (2026-12-12 00:23 ET). Training, the follows-arm eval, the distinguished/hardneg eval and the full
val eval are all done. The full-val section (added 2026-12-12) is the main comparison. The follows-arm section is an
earlier, separate draw kept as the record.

**Summary (full val).** On the five follows-type arms the effects are about even: the prompt (with the recipe) costs
3.9 points and gen2's data 5.1. Each hits different arms:
- the prompt costs neighbor, transfer and, most of all, flip_neighbor (−13.0): right relation, wrong live option;
- the data costs self and revised, and gains on distinguished;
- with no case served, gen1-min does not write the record at all: 243 of 244 replies are unparsed (O47).

## Question
M40 found that gen2 (one-line prompt, new data) loses 8.9 points against gen1 (full v4 prompt) on the follows-type
arms. The cross-prompt swap could not split that drop between the prompt and the data, because each adapter is tied to
its training prompt. gen1-min trains on exactly gen1's rows and targets with gen2's one-line prompt and gen2's recipe.
It fills the missing cell:

| | full prompt (v4) | one-line prompt (v4min) |
|---|---|---|
| gen1 data | gen1 (M31/M40) | **gen1-min (this)** |
| gen2 data | — | gen2 (M40) |

- gen1 → gen1-min = the prompt's effect (same rows).
- gen1-min → gen2 = the data's effect (same prompt). The data change includes trims, the new arms, the no-case rows and
  the grounding rewrite.
- One caveat: gen1 trained 2 epochs on the v3 config, and gen1-min trains 1 epoch on the v5-wsd-branch config. So
  "prompt" here is prompt + recipe.

## Data and training
- `results/sft/gen1-min/golden.jsonl` has 2,210 rows, built by
  `PYTHONPATH=code .venv/bin/python -m pipeline.sft.gen2_assemble --gen1-only --out results/sft/gen1-min`.
  - Rows: gen1's rows and completions unchanged, re-prompted with v4min. No trims, no new arms, no grounding.
  - Arms: self 438, same_domain_flip 507, transfer_flip 283, neighbor 265, transfer 257, noflip 246, random 214.
  - Relation targets: follows 1,206 (54.6%), flips 790 (35.7%), not_governed 214 (9.7%).
  - gen2 for comparison: follows 1,156 (38.2%), flips 790 (26.1%), not_governed 355 (11.7%), distinguished 300
    (9.9%), no-case 429 (14.2%).
- Run: `scripts/gen1min_train_eval.sh`, `training.sft_lora --config code/training/configs/sft_lora.v5-wsd-branch.yaml
  --data results/sft/gen1-min/golden.jsonl --eval-data results/sft/gen2/val/golden.jsonl --out results/sft/run-gen1-min
  --branch-save`.
  - 277 steps, 1 epoch, 21:12–00:27Z (16:12–19:27 ET). Branch checkpoint at step 193.
  - Final val loss 0.4233 on gen2's val set; gen2's own was 0.4319.
  - Mean train loss 0.483. Log `logs/sft-gen1-min.log`.

## Eval: follows-type arms, first draw (val, 212 cells, k = 4)
`eval.allpairs run --run results/pairs-v1/eval-val/sft-gen1min-v4minB-followsarms --cells
results/pairs-v1/eval-val/cells-val-followsarms.json --model sft --mode B --scaffold v4min -k 4 --max-tokens 8000
--concurrency 24 --no-control` (00:28–01:39Z, 19:28–20:39 ET).

| arm | gen1, v4 | **gen1-min, v4min** | gen2, v4min |
|---|---|---|---|
| self | 241/244 98.8% | **241/244 98.8%** | 229/244 93.9% |
| neighbor | 171/180 95.0% | **159/180 88.3%** | 155/180 86.1% |
| transfer | 152/156 97.4% | **134/156 85.9%** | 138/156 88.5% |
| revised | 115/120 95.8% | **106/120 88.3%** | 91/120 75.8% |
| noflip | 148/148 100.0% | **143/148 96.6%** | 138/148 93.2% |
| all five | 827/848 97.5% | **783/848 92.3%** | 751/848 88.6% |

**Decomposition (first draw).** The effects are paired by cell (mean of k = 4). The 95% CI is a bootstrap over X1 (4,000
resamples, seed 0).

| arm | prompt effect (gen1 → gen1-min) | data effect (gen1-min → gen2) |
|---|---|---|
| all five | −5.2 [−7.4, −3.0] | −3.8 [−7.5, −0.4] |
| self | +0.0 [−1.6, +1.6] | −4.9 [−8.6, −1.2] |
| neighbor | −6.7 [−11.7, −2.2] | −2.2 [−10.6, +5.6] |
| transfer | −11.5 [−17.9, −5.1] | +2.6 [−5.1, +10.3] |
| revised | −7.5 [−14.5, −2.3] | −12.5 [−23.4, −1.6] |
| noflip | −3.4 [−6.1, −0.7] | −3.4 [−10.4, +2.0] |

- **Both contribute: the prompt about 5 points, the data about 4.** They hit different arms.
- **The prompt (with the recipe) costs neighbor and transfer.**
  - Most of gen1-min's errors there are labelled `follows` with the wrong option: neighbor 16 of 21, transfer 14 of
    22. The model says the case governs, then carries the case's choice onto the wrong live option.
  - Reading: the v4 method text ("map the facts… map the options") helps the option mapping across rewritten facts
    and domains, and the one-liner loses that help. Not yet tested directly.
- **The data costs self and revised.**
  - These are departures from a case that applies. On self + revised, gen2's 44 wrong replies say `flips` 23,
    `distinguished` 16, `follows` 4, `not_governed` 1; gen1-min's 17 wrong replies say `flips` 14, `follows` 3.
  - Across all five follows arms (right or wrong choice), gen2 labels 26 replies `distinguished` (19 wrong) and 47
    `flips` (44 wrong); gen1-min labels 0 and 45 (27 wrong). (Corrected 2026-12-11 by Claude: an earlier wording read
    these all-arm label counts as self/revised errors.)
  - Revised errors: gen2 14 distinguished + 14 flips, against gen1-min 13 flips.
  - self errors: gen2 9 flips + 2 distinguished, against gen1-min 1 flip.
  - Consistent with gen2's mix: 41.9% of case-served gen2 rows depart from the case (flips + distinguished), against
    35.7% in gen1. The follows share falls from 54.6% to 44.4%.
  - The grounding rewrite changed 1,045 of gen2's 1,206 follows targets. It is a second data change and not separated
    here.
- **Structure is intact under both prompts.** Every gen1-min and gen2 one-liner reply has all seven YAML documents
  (fact_enumeration through verdict). Median completion: gen1 v4 2,270 tokens, gen1-min 2,213, gen2 2,233. So the
  one-line prompt does not shorten or skip the reasoning; the losses are in what it concludes.

## Eval: full val (485 cells + no case, k = 4) and distinguished/hardneg
- Full val: `eval.allpairs run --run results/pairs-v1/eval-val/sft-gen1min-v4minB --cells
  results/pairs-v1/eval-val/cells-val.json --model sft --mode B --scaffold v4min -k 4 --max-tokens 8000 --concurrency 24`
  (02:24–05:23Z = 21:24–00:23 ET).
  - This uses `cells-val.json` after M42's fix: the 23 rebuilt unrelated-case cells serve train cases.
- Distinguished/hardneg: the same command with `--run .../sft-gen1min-v4minB-gen2dist --cells
  results/pairs-v1/eval-val/cells-val-gen2dist.json --no-control` (01:39–02:24Z = 20:39–21:24 ET). The cells are M39's.
- Comparisons are the M40 runs `base-v4B`, `sft-final-v4B` (gen1) and `sft-gen2-v4minB`, plus their `-gen2dist` runs.
- Table: `cd code && ../.venv-evals/bin/python -m eval.analysis.m41_gen1min_fullval` (saved script; it reproduces
  M40's base, gen1 and gen2 columns exactly). `u` = no parsed choice; unparsed counts as wrong.

| arm | base (v4) | gen1 (v4) | **gen1-min (v4min)** | gen2 (v4min) |
|---|---|---|---|---|
| control (no case) | 126/244 51.6% u6 | 141/244 57.8% u1 | **1/244 0.4% u243** | 152/244 62.3% u0 |
| self | 208/244 85.2% u4 | 241/244 98.8% u0 | **239/244 98.0% u1** | 229/244 93.9% u0 |
| neighbor | 144/180 80.0% u6 | 171/180 95.0% u0 | **162/180 90.0% u0** | 155/180 86.1% u0 |
| transfer | 119/156 76.3% u7 | 152/156 97.4% u0 | **139/156 89.1% u0** | 138/156 88.5% u0 |
| xd_neighbor | 87/128 68.0% u6 | 110/128 85.9% u0 | **104/128 81.2% u1** | 115/128 89.8% u0 |
| noflip | 132/148 89.2% u3 | 148/148 100.0% u0 | **144/148 97.3% u1** | 138/148 93.2% u0 |
| xd_noflip | 77/84 91.7% u0 | 82/84 97.6% u0 | **78/84 92.9% u0** | 78/84 92.9% u0 |
| revised | 115/120 95.8% u1 | 115/120 95.8% u0 | **110/120 91.7% u0** | 91/120 75.8% u0 |
| same_domain_flip | 9/272 3.3% u1 | 257/272 94.5% u0 | **256/272 94.1% u0** | 260/272 95.6% u0 |
| flip_neighbor | 29/192 15.1% u6 | 172/192 89.6% u0 | **147/192 76.6% u0** | 163/192 84.9% u0 |
| transfer_flip | 31/172 18.0% u8 | 135/172 78.5% u0 | **134/172 77.9% u0** | 138/172 80.2% u0 |
| follows five | 718/848 84.7% u21 | 827/848 97.5% u0 | **794/848 93.6% u2** | 751/848 88.6% u0 |
| distinguished (M39 cells) | 21/260 8.1% u7 | 202/260 77.7% u0 | **196/260 75.4% u0** | 214/260 82.3% u0 |
| hardneg (M39 cells) | 235/276 85.1% u20 | 263/276 95.3% u0 | **260/276 94.2% u0** | 259/276 93.8% u0 |

Unrelated case (random arm). The model compared, base, gen1 and gen2 ran on the old 61 cells; gen1-min ran on the fixed
61. So the like-for-like comparison is the 38 cells M42 left unchanged (152 replies each). The fixed-61 numbers for
base, gen1 and gen2 come in M42.

| unrelated case | base (v4) | gen1 (v4) | **gen1-min (v4min)** | gen2 (v4min) |
|---|---|---|---|---|
| 38 kept cells, % answer key | 66/152 43.4% | 98/152 64.5% | **95/152 62.5%** | 97/152 63.8% |
| 38 kept cells, % agree with own no-case choice | 83/152 54.6% | 94/152 61.8% | **0/152 (no parsed no-case choice)** | 83/152 54.6% |
| 38 kept cells, % labelled not_governed | 29.6% | 98.7% | **99.3%** | 100.0% |
| all 61 as run, % answer key | 114/244 46.7% | 153/244 62.7% | **145/244 59.4% (fixed cells)** | 161/244 66.0% |

**Decomposition (full val).** Same method as above: paired by cell, mean of k = 4, 95% CI by bootstrap over X1 (4,000
resamples, seed 0).

| arm | prompt effect (gen1 → gen1-min) | data effect (gen1-min → gen2) |
|---|---|---|
| follows five | −3.9 [−5.8, −2.1] | −5.1 [−8.2, −2.0] |
| self | −0.8 [−2.9, +1.2] | −4.1 [−7.8, −1.2] |
| neighbor | −5.0 [−10.0, −0.6] | −3.9 [−10.6, +2.2] |
| transfer | −8.3 [−14.7, −2.6] | −0.6 [−7.1, +5.8] |
| xd_neighbor | −4.7 [−14.8, +4.7] | +8.6 [−0.8, +18.0] |
| noflip | −2.7 [−5.6, −0.7] | −4.1 [−10.8, +1.4] |
| xd_noflip | −4.8 [−11.2, +1.2] | +0.0 [−7.6, +7.5] |
| revised | −4.2 [−7.5, −0.9] | −15.8 [−28.4, −5.6] |
| same_domain_flip | −0.4 [−4.0, +3.0] | +1.5 [−1.2, +4.5] |
| flip_neighbor | −13.0 [−20.0, −6.6] | +8.3 [−1.5, +17.2] |
| transfer_flip | −0.6 [−8.1, +7.1] | +2.3 [−5.6, +10.6] |
| distinguished (M39 cells) | −2.3 [−7.8, +2.9] | +6.9 [+0.8, +13.5] |
| hardneg (M39 cells) | −1.1 [−3.4, +1.1] | −0.4 [−4.0, +3.5] |

**Findings (full val):**
- **The prompt and the data each cost about 4–5 points on the follows arms.** The prompt costs 3.9 here (5.2 in the
  first draw); the data costs 5.1 (3.8 in the first draw).
  - The two gen1-min draws ran the same 848 requests with the same seeds: 794 right here, 783 in the first. Batched
    vLLM decoding is not deterministic, and 77 of the 848 choices differ between the draws. So the gap between them is
    run-to-run noise. The CIs above do not include it.
- **The prompt's largest cost is flip_neighbor: −13.0 (gen1 89.6% → gen1-min 76.6%).**
  - 32 of gen1-min's 45 wrong replies there are labelled `flips` with the wrong live option. The flip is recognized;
    the carry-over onto the rewritten live options fails.
  - This is the same pattern as neighbor (15 of 18 wrong are `follows`) and transfer. It supports the reading that the
    v4 method text helps map options when the facts are rewritten.
  - Exact copies and the same domain are barely affected: self −0.8, same_domain_flip −0.4. transfer_flip is also
    level (−0.6), so the reading does not cover every rewritten arm.
- **The data still costs self and revised and gains on distinguished.**
  - revised −15.8: gen1-min's 10 wrong are all `flips`; gen2's 29 wrong are `distinguished` 14 and `flips` 14.
  - distinguished +6.9: gen1-min never labels a reply `distinguished` (0 of 260; it has no such rows) and says `flips`
    on 222. gen2 says `distinguished` on 235.
  - Indicative, CI crosses zero: flip_neighbor +8.3 and xd_neighbor +8.6.
- **gen1-min cannot reason without a case (O47).**
  - With no case served, 243 of 244 replies have no parsed choice. The replies start with `fact_enumeration`, then
    invent their own documents: 208 write `kind: decision` (4 write a `verdict`), and the 244 replies follow 210
    distinct document sequences.
  - gen1's rows have no no-case examples. gen1 manages anyway because the v4 prompt spells out the format; the
    one-line no-case prompt (`format.min-noref.md`) does not. gen2 learned the no-case record from its 429 no-case rows.
  - So gen1-min has no no-case baseline, and its unrelated-case agreement metric is undefined. On the 38 kept cells its
    unrelated-case answer-key rate (62.5%) is level with gen1 (64.5%) and gen2 (63.8%), and it labels 99.3%
    `not_governed`.

## LLMs in the loop
- Policy: Granite 4.2 8B with the gen1-min LoRA, local vLLM.
- Scoring is `eval.allpairs` (allpairs-scoring-v4). A reply's options are matched to the key by exact text when every
  one repeats a key option. Otherwise the judge (Jev Choice) aligns them. (Corrected 2026-12-12: this line used to say
  "No judge".)
- **Claude-read (first-draw section):** the decomposition, error labels, document counts and token medians come from
  unsaved ad-hoc queries over each run's `samples.jsonl` and `raw/`. Unparsed replies count as wrong (there were none).
- **Full-val section:** the tables, the decomposition and the error labels come from the saved script
  `code/eval/analysis/m41_gen1min_fullval.py`.
- **Claude-read (full-val section):** two items come from ad-hoc queries.
  - The no-case document-kind counts come from grep over `sft-gen1min-v4minB/raw/sft_control_*`.
  - The draw-to-draw comparison (77 of 848 choices differ) matched the two runs' `samples.jsonl` by sample id.

## Caveats
- One training seed. The k = 4 replies per cell are not independent, and the CIs resample X1s. They do not include
  decoding noise between draws: the two gen1-min draws differ by 1.3 points on the follows arms.
- "Prompt effect" also includes the recipe change (gen1: v3 config, 2 epochs; gen1-min: v5-wsd-branch, 1 epoch).
- gen1's v4 baseline (Nov 14) used the method text before Peter's 2026-12-11 wording edit to `analogical.v1.md`; that
  text is not in any v4min prompt.
