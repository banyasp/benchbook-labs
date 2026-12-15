# M63 · 2026-12-15 · Seed-aware intervals: how much of the per-relationship variance comes from the training seed

**Status: COMPLETE** for the four models below (written 2026-12-15, 3:05-3:25 PM ET, by a Claude subagent after the
main session's first draft; no model was run, no LLM API call, no GPU). *[Time note 2026-12-15 4:04 PM ET (AAR): git and file times disagree with these stamps. The v1 copy `code/eval/analysis/versions/seed_ci.v1-*.py` was saved at 3:11 PM ET, though its docstring says "~3:20 PM". This entry was committed at 3:19 PM ET (9206b7781), so "3:05-3:25 PM" and the "3:20 PM ET draft" below are estimates that run past the commit.]* gen4 (`sft-gen4-v4minB(-gen2dist)`, queued
tonight) is not in it yet: rerun `eval.analysis.seed_ci --gen4` when its eval finishes. Val only; nothing on the test
split was read (the M49 plane and distribution figures that show test *labels* were not regenerated).

Peter's request: "use this reseeding [gen3 seed 0 vs seed 1] to create error bars so in our plots we are honest about
how much variance arises from seeding."

## Data
- Seed pair (gen3 v1 recipe, seeds 0 and 1, same data file **in the same order**: `train_sampling_strategy: sequential`
  on a pre-shuffled file, so the seed changed only the LoRA A init, dropout masks and GPU nondeterminism; see
  `reports/Multi-seed training and selection.md` §1): `results/pairs-v1/eval-val/sft-gen3-v4minB{,-gen2dist}` and
  `sft-gen3s1-v4minB{,-gen2dist}` (M62).
- Other models: `base-v4B{,-gen2dist,-randfix,-m48rand}`, `sft-gen3first1ep-v4minB{,-gen2dist}`,
  `qwensft-v4minB{,-gen2dist}`; for the M49 figures also `sft-final-v4B*` (gen1) and `sft-gen2-v4minB*` (gen2).
  Scoring: allpairs-scoring-v5.1 `correct` as stored; k = 4 replies per cell; no-choice = wrong.
- Unrelated arm: the 60 M48-far cells of `cells-val-m48.json`, against the base policy's F/K-prefilled no-case reference
  (`results/nocase-ref/granite-4.2-8b/refs.jsonl`; `qwen3.5-9b` for Qwen SFT; R118), never `correct` (R137).
- Outputs (box only): `results/pairs-v1/eval-val/seed-ci/seed-ci.{json,md}`, `paper-seed-ci.md`;
  `results/distance/val/m49.json` (regenerated; old in `results/distance/val/versions/m49.v-before-m63.json`),
  `m49-binned-seedci.txt` (every bin's share and interval), `m49-plot-stdout.txt`; a seed-aware section appended to
  `results/pairs-v1/eval-val/rescore-r122/PAPER-NUMBERS.md` (old in its `versions/`).
- Figures (git): `docs/site/fig/seed-ci-per-arm.png`; `docs/figures/` and `docs/site/fig/`
  `m49-accuracy-vs-distance-binned.png` (the paper's candidate `fig:distance`), `m49-accuracy-vs-distance.png`,
  `m49-accuracy-follow-depart.png`. Previous versions: `docs/site/fig/versions/*.v1-*.png`, `docs/figures/versions/`.

## Code and commands
New: `code/eval/analysis/seed_var.py` (shared `seed_sd`, `cluster_ci`, `bin_ci`), `code/eval/analysis/seed_ci_paper.py`.
Changed (old copies in `code/eval/analysis/versions/`): `seed_ci.py` (v2), `m49_distance_plot.py`,
`m49_distance_binned.py`, `m49_distance_extra.py`. From the repo root (.venv for matplotlib and scipy, read-only use):

    PYTHONPATH=code .venv/bin/python -m eval.analysis.seed_ci                 # seed SD, per-arm table, paired tables, figure
    PYTHONPATH=code .venv/bin/python -m eval.analysis.seed_ci_paper           # the paper's numbers with the seed term
    PYTHONPATH=code .venv/bin/python -m eval.analysis.m49_distance_binned > results/distance/val/m49-binned-seedci.txt
    PYTHONPATH=code .venv/bin/python -m eval.analysis.m49_distance_plot > results/distance/val/m49-plot-stdout.txt
    PYTHONPATH=code .venv/bin/python -m eval.analysis.m49_distance_extra follow_depart
    cp docs/figures/m49-accuracy-{vs-distance-binned,vs-distance,follow-depart}.png docs/site/fig/

Every figure script takes `--seed-sd upper|pooled|none` (default `upper`; `none` = scenario-only, the old behaviour
apart from the interval method).

## Method (seed_ci docstring has the formulas)
1. Decoding noise of one run's relationship accuracy: per cell, the unbiased variance of a 4-reply mean,
   p(1 − p)/(k − 1), summed. **Checked empirically** by splitting each cell's 4 replies 2 + 2 (all three ways) over 70
   run × relationship pairs: observed / predicted squared half-difference = **1.01**.
2. Seed variance per relationship by method of moments, σ² = (d² − v₀ − v₁)/2 (d = seed 1 − seed 0), pooled over the
   13 relationships (each has one degree of freedom); a one-sided 95% upper bound (χ², 13 df); a test of σ = 0.
3. Intervals: 95% percentile bootstrap over X1 clusters of the reply-pooled share (ratio estimator), each draw plus
   N(0, σ²/n_seeds) for an SFT model (2σ²-type sums for paired differences of separately trained models), clipped to
   [0, 100]; base models get no seed term. Distance bins use the same bootstrap within the bin and the arm-level σ
   unscaled (`seed_var` docstring: the X1 bootstrap already carries each X1's own seed draw; the part it misses is
   shared across cells and does not shrink with bin size).

## Results

### 1. The seed term (saved code)
| quantity | value |
|---|---|
| pooled training-seed SD per relationship (moment estimate) | **0.00 points** (mean per-arm moment estimate −0.14 pts², floored) |
| one-sided 95% upper bound | **1.81 points** |
| test of σ = 0 (decoding noise alone explains the seed gaps) | Q₀ = 15.3 on 13 df, p = 0.29 |
| largest single-relationship z² (non-flip edit) | 2.67; P(max of 13 χ²₁ ≥ 2.67) = 0.75 |

Per relationship, seed 1 − seed 0 (pts), decoding SD s0 / s1: own case −1.6 (0.63 / 0.85); in-domain neighbor −1.1
(1.43 / 1.64); cross-domain transfer −3.2 (1.74 / 1.92); non-flip edit +2.7 (1.35 / 0.96); cross-domain neighbor +0.8
(2.26 / 1.69); cross-domain non-flip −2.4 (2.06 / 2.48); revised C′ v1 −4.2 (1.98 / 2.55); in-domain flip +1.5
(1.02 / 1.02); flip-neighbor −4.2 (1.67 / 1.97); flip-transfer +1.2 (2.01 / 1.84); unrelated −0.4 (2.11 / 2.43);
distinguished −2.3 (1.46 / 1.62); hard negative +1.4 (0.94 / 0.98).

**Decision (pooled vs per-arm):** per-relationship estimates are not used: each has one degree of freedom, and the
spread between them is what χ²₁ noise predicts (homogeneity Q = 15.3 on 12 df, p = 0.23; the v1 draft's "revised and
flip-neighbor ≈ 2.7-2.8 pt" were single-df draws inflated by the decoding-variance bug). The pooled point estimate is
0.00, which two seeds cannot tell apart from a couple of points, and the seeds shared the data order (a lower bound on
full seed variance). So **every figure and the main tables use the upper bound, 1.81 points**; `--seed-sd pooled` (which
leaves every interval at its scenario-only value) is available. The base model gets no seed term.

**Disagreement with the multi-seed report** (`reports/Multi-seed training and selection.md` §1 and appendix: Σz² =
23.8 on 12 arms, p ≈ 0.02, σ_seed ≈ 1.1 points): its per-arm sampling se (e.g. own case 0.9, non-flip edit 1.2,
in-domain flip 1.1) are 10-30% smaller than the unbiased per-cell estimator gives here (1.06, 1.66, 1.44 for the
difference); they match p(1 − p)/k more closely than p(1 − p)/(k − 1). The split-half check (ratio 1.01) supports the
unbiased one; with it the seed gaps are consistent with decoding noise. The report's 1.1-point estimate is below the
1.81-point bound used here, so the figures cover it either way. (Claude-read: the diagnosis of the report's se is a
comparison of its printed table with ad-hoc recomputations in this session, not saved code.)

### 2. Bugs fixed in the first draft (`seed_ci.py` v1, 3:20 PM ET draft)
- Decoding variance divided by k once too often (variance 4× too small, SD 2×): it inflated the seed estimate from
  0.00 to 1.45 points.
- The unrelated arm used base's 61 old-file cells (only 22 M48-far) and kept 1 non-far cell for every model; now 60 far
  cells, base and gen1/gen2 from main + `-randfix` + `-m48rand`, as M50 and the paper (base 59.4 → 59.6%, gen3 seed 0
  57.0 → 57.9%, matching PAPER-NUMBERS line 61).
- Percentile intervals re-centred X1-mean bootstraps on the reply share; now a ratio bootstrap of the reply share.
- Figure: title overlapped the legend; the seed extension was invisible under the scenario band. Now a pale band = with
  seed, dark line = scenarios only, black ticks = each gen3 seed, one marker shape per model.
- M49 figures: bins had reply-level binomial intervals (ignoring 4 replies per cell and X1 clustering) and base / gen1 /
  gen2 read no `-randfix` / `-m48rand` runs (their unrelated points came from 22 far cells; the ΔK ≥ 0.7 zone had 92
  replies, now 236). The M49 figures also move from allpairs-scoring-v4 to v5.1 (zone numbers now match
  PAPER-NUMBERS: base 93.5 / 83.0, gen1 99.4 / 95.7, gen3 98.2 / 93.6 at ΔK ≤ 0.05, ΔF < 0.5 / ≥ 0.5).

### 3. Per-relationship accuracy (`seed-ci.md`; total interval with the upper-bound seed term, then scenario-only)
gen3 v1 is the mean of its two seeds. Exact numbers per model × relationship are in `seed-ci.md`; examples:
flip-transfer gen3 82.0 [73.6, 90.0] (X1 only [73.8, 89.6]); revised C′ v1 gen3 88.8 [80.4, 95.6]; own case
gen3-first 93.0 [86.9, 98.7] (X1 only [88.1, 97.5]). The seed term widens an interval by at most about 1.5 points
per side for one run; it matters most for paired differences between separately trained models:

| paired difference (pts) | X1 only | + seed (upper bound) |
|---|---|---|
| gen3-first − gen3, own case −4.9 | [−8.4, −1.8] | [−10.4, +0.5] |
| gen3-first − gen3, hard negative +2.5 | [+1.2, +4.0] | [−2.0, +7.1] |
| Qwen SFT − gen3, flip-transfer +8.1 | [+2.5, +14.8] | [+0.8, +16.1] |
| Qwen SFT − gen3, revised C′ v1 +6.2 | [+1.6, +11.2] | [−0.1, +12.9] |
| Qwen SFT − gen3, cross-domain transfer +4.8 | [+1.3, +8.7] | [−0.8, +10.7] |
| Qwen SFT − gen3, cross-domain non-flip +4.8 | [+1.7, +8.8] | [−0.7, +10.5] |
| gen2 → gen3 (seed 0), five follows pooled +5.0 | [+2.9, +7.2] | [−0.5, +10.5] (gen3 seed 1: +3.5 [+0.6, +6.4]) |
| gen2 → gen3 (seed 0), revised +15.0 | [+7.5, +23.3] | [+5.7, +25.0] (seed 1: +10.8 [+0.7, +21.6]) |

Only Qwen SFT's flip-transfer gain and gen2 → gen3's revised gain keep an interval above 0 at the conservative bound.

### 4. Figures and tables now carrying seed-aware intervals
- `docs/site/fig/seed-ci-per-arm.png` (new; per relationship × base / gen3 two-seed mean / gen3-first / Qwen SFT).
- `docs/figures/m49-accuracy-vs-distance-binned.png` (+ site copy): X1-cluster + seed bars; gen3 seed 1's bin means as
  hollow markers; the bin table is `results/distance/val/m49-binned-seedci.txt`.
- `docs/figures/m49-accuracy-vs-distance.png`, `m49-accuracy-follow-depart.png` (+ site copies): same bars.
- `results/pairs-v1/eval-val/rescore-r122/PAPER-NUMBERS.md`: new section with the seed-aware interval next to each
  SFT number and between-model difference in `results.tex`.
- Not touched, and what should change (hand-built pages; the main session owns the site):
  - `docs/site/results.html`, table "gen3 against gen2, per relationship": the paired column (still v4 numbers, e.g.
    revised +14.2 [+6.9, +23.2]) needs v5.1 values and a second interval with 2σ² (values for the follow pool, revised
    and the flips are in `paper-seed-ci.md`; per relationship, rerun `seed_ci_paper` with more GROUPS); the gen1
    "SFT ckpt-300 / SFT final" columns are one SFT run each (σ² term); the trained-alone and frontier tables are
    within-model or untrained (no change).
  - `docs/site/distance.html`: prose still quotes v4 numbers (88.2 / 77.7, 25.2 / 14.8, 57.8 → 93.2); its tables come
    from `results/distance/val/m49.json`, now v5.1. Rebuild with `python3 docs/site/build_distance.py` only together with
    a prose update (the builder also re-copies the figures, which are already current).
  - `docs/site/diagnostics.html` (`build_diagnostics.py`) prints counts and failure causes, no intervals: no change.
- Within-model contrasts (with case − no case / trained alone; same adapter both sides) get no seed term: the seed ×
  condition variance is not identified by two seeds of one recipe.

## Proposed text for `paper/sections/results.tex` (proposal only; results.tex not edited)
> Intervals are 95\% percentile bootstrap intervals over validation scenarios (4{,}000 resamples of X1 clusters). For
> fine-tuned models each bootstrap draw also receives an independent training-seed shift. We estimate its size from two
> seeds of the final SFT recipe, which differ in LoRA initialisation and dropout but not in data order: across the 13
> relationships the seed-to-seed differences are no larger than decoding noise predicts (pooled estimate 0.0 points,
> $p=0.29$), so we use the one-sided 95\% upper bound on the per-relationship seed standard deviation, 1.8 points (twice
> the variance for a difference between two separately trained models). Base and untrained models carry no seed term.
> With two seeds that share a data order this bound may still understate full seed variance.

And for `fig:distance`'s caption: "Bars: 95\% intervals over scenarios plus training-seed variance for fine-tuned models
(seed SD 1.8 points, upper bound from two seeds); hollow markers: the second gen3 seed."

## Caveats
- Two seeds; σ is an arm-level quantity assumed equal across relationships and across SFT recipes of this family
  (gen3-first, Qwen SFT, gen1/gen2 and gen4 were trained once each); the arms' seed gaps are treated as independent
  (if a seed shifts every arm the same way, the bound is optimistic); applying it to pooled groups of relationships is
  conservative.
- Seed variance is applied on the proportion scale and clipped at 100%, so near-ceiling relationships get a one-sided
  widening.
- Recommendation (as the multi-seed report): 3-5 seeds with the data order varied too, then a hierarchical bootstrap
  (seeds, then X1s) replaces the added-variance approximation.

## LLMs in the loop
- Policy: none run here (stored replies of Granite 4.2 8B base / gen1 / gen2 / gen3 seeds 0 and 1 / gen3-first,
  Qwen 3.5 9B SFT; Jev Choice judge at their scoring time).
- Judge: none called.
- Claude-read: the diagnosis of the multi-seed report's sampling se (§1, last paragraph) and the reading of the figures.
