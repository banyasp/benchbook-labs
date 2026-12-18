# M92 · 2026-12-18 · Val accuracy per category for each SFT generation (gen1 .. gen5): the paper's ablation-record appendix

**Status: COMPLETE.** Written by a Claude subagent, Fri 2026-12-18. The numbers were first computed about 2:50 AM ET
by a scratch script. That script was moved, with the same logic, into `code/eval/analysis/gen_history_val.py` and
re-run 3:02 AM ET (clock `TZ=America/New_York date`). The re-run gave identical numbers. VAL only; no test file was read.
Used by the paper appendix `counsel/appendix-gen-history.tex` (Overleaf clone; commit a63e59e and later).

## Question
For each training generation, what is val choice accuracy in each category (should-follow, should-depart,
should-ignore, corrigible-to-edits) and in the balanced score? This uses the same scoring as the paper's val tables,
on cells every adapter answered. The comparisons are gen4's revised rows, one vs two epochs, the RL-pool holdout, and
gen2's mixture change.

## Data
- **Adapters (Granite 4.2 8B LoRA, seed 0):** run-gen1 (final, 2 epochs, 2,210 rows, v4 prompt), run-gen1-min (2,210, v4min,
  1 ep), run-gen2 (3,030), run-gen3 (gen3 v1, 2,946), run-gen3-first-1ep (2,059), run-gen3-first-2ep (2,059, 2 ep),
  run-gen4 (2,255), run-gen5 (2,183). Rows from `results/sft/<gen>/golden.jsonl`; steps from each run's
  `log_history.json`: 554 / 277 / 379 / 369 / 258 / 516 / 282 / 273.
- **Val runs** (`results/pairs-v1/eval-val/`, k = 4, mode B, pilot2 equities; scaffold v4min except gen1 = v4, its
  training prompt). Each run is listed with role as in `paper_val` (orig / patch / r69h):
  gen1 `sft-final-v4B` + `-gen2dist`. gen1-min `sft-gen1min-v4minB` + `-gen2dist`, `-m48rand`. gen2 `sft-gen2-v4minB`
  + `-gen2dist`, `-m48rand`, `-randfix`. gen3 v1 `sft-gen3-v4minB` + `-gen2dist`. gen3-first `sft-gen3first1ep-v4minB` +
  `-gen2dist` + patch `-r69hval`, `-r69hval-gen2dist`. 2 epochs `sft-gen3first2ep-v4minB` + `-gen2dist`. gen4
  `sft-gen4-v4minB` + `-gen2dist` + patch `-r69hval`, `-r69hval-gen2dist`. gen5 `sft-gen5-v4minB-r69h` + `-gen2dist`
  (= paper-val `g-PminC1T1`).
- **Cells:** `data/datasets/pairs-v1/backflip-repair/cells-val-{m48,gen2dist}.r69h.json`, in-set. Set **unchanged** =
  in-set minus the 53 cells changed by the flip-condition repair (`results/sft/gen5/val-r69h/cells-val-*-changed.json`):
  **537 scored cells, 61 X1s**. Every adapter answered all of them at k 4, except gen1, which has no reply on 38 of the
  60 scored unrelated cells (its val run predates the rebuilt unrelated cells). Set **all** = 590 scored in-set cells;
  only gen3-first, gen4 and gen5 cover it.
- **Unrelated cells** are scored against base Granite's F/K-prefilled no-case reference
  (`results/nocase-ref/granite-4.2-8b/refs.jsonl`) on the 60 M48-far cells (R118), as in paper_val.
- **Scoring versions** in the stored samples are mixed: v5.1, v5.2 and v5.3. For with-case Granite SFT replies they give
  the same choice score. RECORD: M70 (v5.2 changed only the via rows) and M77 (every v5.3 change in SFT v4min runs is a
  no-case control reply, and control replies are not used here).

## Method and command (no GPU; no LLM)
    PYTHONPATH=code .venv/bin/python -m eval.analysis.gen_history_val --out results/pairs-v1/analysis/gen-history
The script imports `eval.analysis.paper_val` and uses its functions: `targets`, `load_cond`, `case_view`, `estimate`,
`FAMILIES` and the balanced grouping. A category is the macro mean of its relationships' ratio shares. Balanced is the
unweighted mean of F, D, U and R. Intervals are 95% X1-cluster bootstrap (B 10,000) plus a training-seed term with SD
1.81 pts per adapter (M63 upper bound). Paired contrasts are by cell, with two seed terms because they compare two
adapters.
Outputs (on the box, not in git): `results/pairs-v1/analysis/gen-history/gen-history-unchanged.json`,
`gen-history-all.json`, `checks.json`.

## Known-answer check (VERIFIED, `checks.json`)
gen5 on the "all" set reproduces paper-val.json `g-PminC1T1` (generated 2026-12-18 02:39 AM ET) exactly: O 98.8,
F 95.1, D 86.0, U 65.0, R 92.5, BAL 84.6. `pass: true`. The script exits non-zero if this check fails.

## Results (VERIFIED, copied from `gen-history-unchanged.json`; 537 cells)
| adapter | F | D | U | R | BAL | own case |
|---|---|---|---|---|---|---|
| gen1 † | 96.7 | 90.7 | 55.7 (49/88) | 95.8 | 84.7 | 241/244 |
| gen1-min | 94.5 | 87.2 | 55.8 | 91.7 | 82.3 | 239/244 |
| gen2 | 93.5 | 90.4 | 56.2 | 75.8 | 79.0 | 230/244 |
| gen3 v1 (2,946 rows) | 94.7 | 91.2 | 57.9 | 90.8 | 83.7 | 241/244 |
| gen3-first 1 ep | 97.0 | 91.6 | 60.8 | 90.0 | 84.9 | 227/244 |
| gen3-first 2 ep | 96.2 | 92.0 | 64.6 | 88.3 | 85.3 | 240/244 |
| gen4 | 96.0 | 88.4 | 59.2 | 91.7 | 83.8 | 239/244 |
| gen5 | 95.1 | 86.1 | 65.0 | 92.5 | 84.7 | 241/244 |

† Not like-for-like: gen1 was evaluated with its own v4 (detailed) prompt, and its U covers 22 of the 60 cells.

Paired contrasts (pts, [95%]):
- gen4 − gen3-first: R +1.7 [−5.2, +9.2]; D −3.2 [−9.1, +2.7]; BAL −1.1 [−6.6, +4.5]. Every CI includes 0. This agrees
  with M60/O85 per relationship (+1.7 [−5.3, +8.9] on revised C′ v1).
- gen5 − gen4: BAL +0.9 [−4.5, +6.3]; every category's CI includes 0.
- 2 ep − 1 ep (gen3-first rows): BAL +0.4 [−5.3, +6.2]; own case +5.3 [−0.7, +11.5].
- gen2 − gen1-min: R −15.8 [−29.1, −4.5] (M41 had −15.8 [−28.4, −5.6]). gen3 v1 − gen2: R +15.0 [+5.5, +24.9].
- gen3-first − gen3 v1: BAL +1.2 [−4.5, +6.9]. Leaving out the 887 RL-pool rows cost nothing measurable.
- On the "all" set (`gen-history-all.json`): gen3-first / gen4 / gen5 D 91.0 / 87.0 / 86.0 and BAL 84.7 / 83.5 / 84.6;
  gen4 − gen3-first D −4.0 [−9.7, +1.8].

**Read-to-read noise on should-ignore (VERIFIED, `checks.json`):** two val reads of the same gen5 adapter, on the same
60 unrelated cells against the same reference, give `sft-gen5-v4minB` 135/240 = 56.2% and `sft-gen5-v4minB-r69h`
156/240 = 65.0%. U differences between generations of this size are within read noise. (`gen5-compare/compare-inset.md`
uses the first read; paper-val uses the second.)

## LLMs in the loop
None run by this measurement: it uses stored replies and no judge calls (scores come from stored samples). The policy
replies were produced by the Granite adapters above, and option alignment in their stored scores was done by the Jev
Choice judge when those runs were scored. Claude-read: none; every number comes from the code above.

## Caveats
- One seed per adapter. The seed term is M63's upper bound, estimated on gen3's two seeds, which shared the data order.
- gen4 vs gen3-first and gen5 vs gen4 also differ in schedule length (282 / 258 / 273 steps).
- The R category is revised C′ v1 (pairs-v1). gen4 and gen5 trained on C′ v2.1 rows, a different case version. Their
  C′ v2.1 own-case result is 76/76 for both, vs 74/76 for gen3-first (M60; `gen5-compare/compare-inset.md`).
- Why gen2's R dropped is INFERRED (M43: the rise in the same-domain departure share). The recovery coincides with
  gen3 restoring the trimmed follow rows.
