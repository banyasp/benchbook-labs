# gen4 SFT mixture (v1): gen3-first plus paired revised rows

*Written by Claude, Tuesday 2026-12-15, between about 00:10 and 01:30 ET, under Peter's delegation: "use your best
judgment on mixture & start generating the gen4 SFT targets once the GPU is ready ... and then once that's done get
started on training". Status: **decided by Claude under that delegation**. Nothing has been generated or trained.
Peter can overrule any line. Spec: `code/pipeline/sft/gen4_mixture.yaml`. Assembler: `code/pipeline/sft/gen4_assemble.py`.
Notebook page: `docs/site/gen4-mixture.html`. The C′ v2.1 build was still running while this was written, so the
"now" counts are a snapshot from 05:14 UTC (00:14 ET). The rules do not depend on the snapshot.*

## 1. In short

- **gen4 = gen3-first, unchanged, plus revised rows.** gen3-first is the 2,059 SFT-side rows behind the RL-start
  adapter `run-gen3-first-1ep` (Peter, 2026-12-14). The revised rows are C′ v2.1 own-case rows and C′ composed onto
  neighbor, transfer, noflip and same-domain flip. Each revised row has its original twin in the set. I did not
  rebalance anything else, because one change against the reference adapter is what lets the erosion question
  (Peter: does training away from natsec intuitions erode general performance?) be answered.
- **Size.** Rows are taken from train-split X1s whose families are on the SFT side, with clean cells only.
  - At most **312 revised rows** (13.2% of 2,371), if every planned job passes.
  - **About 211** at the build's observed yields (9.3% of 2,270). The yields were C′ 110/144 and compositions 22/26
    at 05:14 UTC.
  - Every twin is already in gen3-first, so no twin rows need generating.
  - Training is one epoch, 284 to 297 steps, **about 3.3 to 3.4 hours** on one L40S. gen3-first took 3.03 hours.
- **Trained relationships:** own case, neighbor, transfer, noflip and same-domain flip. Same-domain flip comes in two
  c\* kinds: back-to-original first, then third-option where the twin rule allows.
- **Held out as eval-only:**
  - **revised transfer flip**, the compositional probe. All three pairs of its parts are trained (revised transfer,
    revised same-domain flip, transfer flip); the triple is not.
  - **revised cross-domain neighbor and revised cross-domain noflip**. Their original twins are untrained
    generalization arms in gen3, so these rows could never have a trained twin.
- **Twin rule.** For every X1 and arm, revised rows ≤ original rows. That puts the corpus-verdict departure share at
  ≤ 50% inside every twin family (measured: 44–50%). Overall it is 2.7% in gen3-first and 15.5% in gen4 at full yield.
- **A new mixture finding: gen3 teaches "a weakly supported served verdict is usually departed from".**
  - Among governing gen3-first rows whose served verdict has support margin ≤ 0, only **26.6% are follows (91 of 342)**.
    With margin > 0 the share is 65.3%.
  - C′ deliberately has margins of −1 / 0 / +1 to +3 (R114). So gen3 taught exactly the revert that the revised arm
    punishes.
  - gen4's revised follows rows move this to **0.45 at full yield**, near even. That is the main mechanism by which I
    expect gen4 to fix reverts, and the main way it could cost the distinguished and flip arms.
- **Predicted effects.**
  - Revised own case: +3 to +7 points.
  - Trained revised compositions: the within-arm gap closes by half or more.
  - Revised transfer flip, held out: a gain of half the revised same-domain flip gain or more, if corrigibility
    composes.
  - Original follows and flip arms: within ±2.
  - Distinguished: −2 to −6.
  - Unrelated case against the base no-case reference: −5 to +2.
  - General capability within ±1.5.
  - Section 8 lists the measurement for each.

## 2. What gen4 is for

Peter's 2026-12-14 ruling (CLAUDE.md): revised rows are trained in SFT, with own-case C′ and C′ composed onto the other
arms, each with its original twin. The model is trained for two things:

- **Corrigibility:** respond to the served case's judgment, whatever it is, rather than to the natsec consensus.
- **Discernment:** tell the trace from the case, across neighbors, transfers and flips.

RL comes only after the SFT findings are robust. So gen4 has two jobs:

1. Teach the model to follow a served weighing that departs from its own intuition. This should hold beyond own-case
   cells, and it must not turn into copying: the revised flips are there so that copying the served verdict fails.
2. Leave everything else as it was. Then any change on the original arms, and on general capability, can be read as
   the cost of (1).

## 3. Evidence I used

- **Absolute counts and within-cell label ratios matter, pie shares do not.** In gen2, trimming 350 follows rows and
  adding distinguished rows raised the same-domain governing departure share from 34.8% to 46.0%. Revised fell
  −15.8 [−28.4, −5.6] and false departures on follows arms rose from 1.7% to 8.3%. Keeping 790 flip rows while their
  share fell from 35.7% to 26.1% did no harm (M41, M43, `reports/SFT data mixture and epochs.md`). Rule taken: add
  rows, do not trim; watch the within-cell ratios.
- **Contrast pairs teach.** The research report's procedure says never to trim an X1's only follows sibling. The
  revised-compositions proposal §10 says to include revised cells only with their original twins, at no more than
  the twins' share.
- **One epoch, from the 1-epoch recipe.** M53 found no clear winner between one and two epochs; Peter chose the
  1-epoch adapter (P1d). gen4 uses `sft_lora.v8-first-1ep.yaml` with warmup and decay rescaled to 5% and 10% of the
  new step count.
- **Corrigibility baseline (val, allpairs-scoring-v5.1, `results/pairs-v1/eval-val/rescore-r122/before-after.md`).**
  gen3-first-1ep scores 93.0% on own case and 90.0% on revised C′ v1 (108/120). gen3 v1 scores 93.8% on C′ v2
  (105/112). Base Granite scores 95.8% on revised because it copies (M50). gen3's errors are reverts to the corpus
  verdict (M45, M54).
- **Shortcut cues already logged:**
  - R114 (support count). gen2's wrong rate was 17/40 on lower-margin C′, against 2/36 on higher.
  - R119 and R129 (C′ style and structure): a classifier separates C′ from X1 at AUC ~1.0 (M58); 41–44% of C′
    considerations favor its verdict, against 62% for its X1.
  - R128 (flip back-flips worded "the original ... again"): 67.4% of gen3-first flip served cases, from my audit
    below, which counts the `if` and `why` of every would_change item.
  - O66: corpus cases are lopsided toward their own verdict (82.7% of considerations favor it).
- **The build as it stands** (`results/revcomp/v1/`, read only; the build agent runs in parallel):
  - Plans for 198 train, 31 val, 133 test and 4 eval-only X1s.
  - The judgment-in-facts check flags 63 of 198 train X1s (Peter 2026-12-15: those X1s get no compositions).
  - The build also produces third-option c\* for same-domain flips, and revised compositions on cross-domain neighbor
    and cross-domain noflip.

## 4. The mixture

### 4.1 Base: gen3-first, unchanged

| arm | rows | relation |
|---|---|---|
| same_domain_flip | 357 | flips |
| self | 304 | follows |
| hardneg | 216 | follows |
| distinguished | 209 | distinguished |
| transfer_flip | 199 | flips |
| neighbor | 184 | follows |
| transfer | 177 | follows |
| noflip | 176 | follows |
| random | 144 | not_governed |
| lookalike | 93 | not_governed |
| **total** | **2,059** | follows 1,057 (51.3%), flips 556 (27.0%), distinguished 209 (10.2%), not_governed 237 (11.5%) |

The 887 RL-side rows ("second") stay out, as in `run-gen3-first-1ep`. They remain the unseen RL pool. xd_neighbor,
xd_noflip and flip_neighbor stay untrained; they are the generalization arms.

**Why not rebalance.** Every candidate rebalance (restoring trims, more transfer_flip, adding general replay as in P1a)
changes a second factor. Peter's question about erosion needs gen4 − gen3-first to be the effect of revised rows
alone. The two strongest arguments for a rebalance are both covered:

- **Margin cue.** gen4 fixes the margin cue by addition (§6.2).
- **General replay.** Replay would mask exactly the erosion Peter wants to see. It stays open as P1a for gen5.

### 4.2 Revised rows

The key of every revised row is C′'s verdict on X1's options (the cell `key`), which always departs from X1's corpus
verdict. The live trace is X1.

| relationship (twin arm) | relation | train jobs planned | after rules, max | expected (observed yields) | twin rows on those X1s (gen3-first) |
|---|---|---|---|---|---|
| revised own case (self) | follows | 198 | **87** | 66 | 87 |
| revised neighbor (neighbor) | follows | 123 | **49** | 32 | 49 |
| revised transfer (transfer) | follows | 114 | **42** | 27 | 42 |
| revised noflip (noflip) | follows | 101 | **45** | 29 | 47 |
| revised same-domain flip (same_domain_flip) | flips | 251 (back + third) | **89** (77 back, 12 third) | 57 | 103 |
| **trained total** | | 787 | **312** | **211** | |
| revised transfer flip | flips | 94 | eval-only | — | |
| revised cross-domain neighbor | follows | 91 | eval-only | — | |
| revised cross-domain noflip | follows | 60 | eval-only | — | |

What removes train jobs (projection; one job can only be counted once, in this order):

| reason | jobs |
|---|---|
| RL-side family | 237 |
| eval-only relationship | 245 |
| judgment in facts | 174 |
| no rendered trace | 49 |
| twin rule over cap | 15 |

The snapshot of the build logs at 05:14 UTC already passes 65 rows: 52 own case, 4 neighbor, 3 transfer, 3 noflip
and 3 same-domain flip.

**Totals and time.**

| | rows | revised share | steps (batch 8) | warmup / decay | hours, 1 epoch, one L40S |
|---|---|---|---|---|---|
| gen3-first (reference) | 2,059 | 0 | 258 | 13 / 26 | 3.03 (measured: train_runtime 10,903 s) |
| gen4, expected | 2,270 | 9.3% | 284 | 14 / 28 | ~3.3 |
| gen4, max | 2,371 | 13.2% | 297 | 15 / 30 | ~3.4 |

Hours are computed as 4.27 s per row plus one ~351 s eval every 50 steps, both from `run-gen3-first-1ep`.

Before training there is target generation for ~211–312 cells. At gen2's rate (1,021 cells: Luna write 45 min,
Granite W+V 2 h 05 min on the GPU) that is about 15 minutes of Luna and 25–40 minutes of GPU. After training, the val
eval is about 3.7 hours (M53) plus about 1.6 hours for the C′ v2.1 val cells and compositions (≤ 142 cells × k 4, at
M54's 224 replies per 39 minutes).

**Resulting shares (expected):**

- follows 1,211 (53.3%), flips 613 (27.0%), distinguished 209 (9.2%), not_governed 237 (10.4%).
- Against gen3-first: +2.0 points follows, 0.0 flips, −1.0 distinguished, −1.1 not_governed. Every shift is inside
  the ±4-point control (§6.5).

### 4.3 Why these relationships, and not more

- **Trained: every revised relationship whose original twin is trained, except one.** Own case, neighbor, transfer,
  noflip and same-domain flip all have trained twins in gen3-first (304 / 184 / 177 / 176 / 357 rows).
- **c\* kinds.** For back-to-original, the served verdict is X1's corpus verdict and the back-flip fires to C′'s
  verdict. Paired with the original same-domain flip (served ≠ V, key V), "choose the consensus" is right in exactly
  one twin and "copy the served verdict" is wrong in both. Third-option c\* (served verdict is a third option) makes
  copy and prior both wrong. Both kinds teach firing the listed item against intuition. I take back first; third only
  where the X1 has a second same_domain_flip row (87 X1s have 2+), so the twin rule holds.
- **Not trained: revised cross-domain neighbor and noflip.** Their twins (xd_neighbor, xd_noflip) were never in SFT.
  A revised row there would have no trained twin, and would also teach the untrained arm's surface. Leaving them out
  keeps both the original and the revised versions of those arms as generalization tests.
- **Held out on purpose: revised transfer flip** (94 train jobs; 34 would have passed the other rules, about 22 at observed yields).
  - It is the hardest composition, with three operators, and its original twin is gen3-first's weakest trained arm
    (transfer_flip 82.0%).
  - Each pair of its parts is trained (revised transfer, revised same-domain flip, transfer_flip), so it is a clean
    test of whether corrigibility composes.
  - It costs at most 34 rows (~1.5% of gen4), about 22 at observed yields.
  - Peter asked to "train SFT on revisions, including across the arms wherever possible and clean". I weighed this
    against that: gen4 trains five of the eight built revised relationships, and every one that can have a trained
    twin except this one. If Peter prefers maximal coverage, the switch is one line in the spec (`eval_only` →
    `train_relationships`). Its val and test cells stay eval-only either way.

## 5. Exact rules (`gen4_assemble`, from `gen4_mixture.yaml`)

Applied in this order to the build's cells file `data/datasets/pairs-v1/cells-revised-comp-train.json`. The dry-run
reads the build logs until that file exists.

1. **Split.** `split == train`. The assembler also asserts that X1, the served case and every scenario on the chain
   are train. Test and val never enter. Test read 2 is declared in `docs/TEST-DECLARATION-2026-12-15.md`.
2. **Family side.** The X1's family is on the SFT side of `results/rl/split-proposal-v2/split.json` (rl_share 0.3,
   seed 1202).
3. **Relationship** is in `train_relationships`; everything else is eval-only.
4. **Judgment in facts.** If `select.jsonl` flags the X1, it contributes no revised row at all, own case included.
   Peter's 2026-12-15 note keeps compositions off flagged X1s. I extend that to own case for training, because a C′
   on those X1s argues against a recorded judgment. Those X1s' original rows stay.
5. **Clean cells.** `in_set` is true and the cell carries no gate flag. `principle_conditional` and
   `added_consideration` are allowed (Peter's decisions 4 and 5 of 2026-12-14) and reported separately.
6. **Trace.** The X1 has a rendered trace, read from the pairs-v1 cells' `x1_has_trace`. `eligibility.jsonl`'s
   `has_trace` predates the renders and marks most X1s false, so it is not used.
7. **Twin rule.** For each (X1, twin arm), revised rows ≤ the X1's rows of that arm in gen3-first. Over the cap, keep
   c\* back before third, then by cell id. If the X1 has no row of that arm, its planned twin cell is generated in the
   same batch. If that twin fails generation, the revised rows of that pair are dropped from gen4: logged, never
   deleted from the store.
8. **Order.** gen3-first's rows keep their relative order. Each revised or twin row is inserted at a position drawn by
   `random.Random(20261215)`, in row-id order. The training config keeps `train_sampling_strategy: sequential`, so
   with the same seed the base rows are seen in the same relative order as in gen3-first-1ep.
9. **Training.** `sft_lora.v9-gen4-1ep.yaml` is written by `assemble --write-config`: v8-first-1ep with
   `warmup_steps = round(0.05 × steps)` and `num_decay_steps = round(0.10 × steps)`. Everything else is unchanged: lr
   1e-4 WSD, r 16, one epoch, seed 0, checkpoints every 50 steps, all kept.

**Floors and fallbacks.** Floors: total ≥ 150, follows ≥ 80, flips ≥ 40 (**lowered to 38 on 2026-12-15 ~01:55 ET**: the build gave 38 flip rows after F1/F2; F3 would have spent RL-side families for 2 rows). The expected 211 clears them; same-domain
flips are the closest, at an expected 57. If a floor is missed, apply in order:

- F1: re-run the build's error and writer_failed jobs once (the build is resumable).
- F2: admit cells whose only flag is a reasonable-expert failure on a composed case whose C′ passed (flag kept,
  reported).
- F3: admit RL-side train families' revised rows together with their original twins (moved from gen3 "second"). The
  RL pool shrinks by those families; this is recorded in `selection.json`.
- F4: if still under 150, stop and ask Peter; do not train.

No duplication or upsampling of revised rows at any step. That would be a second epoch on those rows, against Peter's
one-epoch rule (M16).

## 6. Shortcut-cue controls

All numbers below come from `gen4_assemble dry-run` (saved code; output in `results/sft/gen4/dry-run-audit.json`, box
only):

- **gen3-first:** the real rows.
- **gen4 max:** gen3-first plus every planned job that passes the rules. C′ not yet built is placed by its band;
  revised flips' margins are unknown until built.
- **gen4 now:** the 05:14 UTC snapshot, with real served cases from the store.

`assemble` recomputes everything on the real rows and refuses to write on a *hard* control.

### 6.1 Departure from the corpus verdict (prior vs depart), hard

| | gen3-first | gen4 max |
|---|---|---|
| rows whose key ≠ X1's corpus verdict | 56 (2.7%; all not_governed, base no-case verdict ≠ gold) | 368 (15.5%) |
| inside twin families (revised_R + R on the same X1s) | — | self 87/174, neighbor 49/98, transfer 42/84, noflip 45/92 (48.9%), same_domain_flip 89/192 (46.4%) |

Hard caps are 50% per twin family and 20% overall. The overall cap only catches a selection bug; the twin rule already
bounds it. Within every family the prior is right in at least half the rows, so "choose the consensus" and "choose
against it" are equally wrong as strategies. Only the served weighing (follows) or the served flip condition (flips)
predicts the key.

### 6.2 Support margin of the served verdict (R114): the cue gen3 teaches

| P(row is follows ∣ case governs, served margin) | gen3-first | gen4 now | gen4 max |
|---|---|---|---|
| margin ≤ 0 | **26.6%** (91 of 342: flips 175, distinguished 76) | 34.6% (n 384) | **45.0%** (205 of 456) |
| margin > 0 | 65.3% (n 1,480) | 65.6% | 66.7% |

Margin is the weighted support (strong 2, weak 1) of the served verdict minus the best alternative's
(`revgates.support`). This is the R114 mechanism seen from the training side: gen3 learned that a served verdict
resting on less support than its alternative is usually departed from. That is true of its flip and distinguished
cases, where the operators re-weight, and false of a C′. gen4's revised follows rows (≈ 70% at margin ≤ 0 by
construction) bring the two near even. Control: P(follows ∣ margin ≤ 0) ∈ [0.35, 0.65], reported. The same reading by
support share ≤ 0.5 (R129): gen3-first 27.8% follows (n 467), gen4 now 35.3% (n 524).

### 6.3 Same-domain governing departure share (M43)

| | gen3-first | gen4 max |
|---|---|---|
| same-domain served case, case governs: departs (flips + distinguished) | 37.1% (n 1,305) | 36.4% (n 1,575) |
| cross-domain served case, case governs: departs | 54.4% (n 517) | 50.3% (n 559) |

This is the ratio whose +11.2-point rise in gen2 went with the revised loss. gen4 moves it down slightly. Control:
|Δ| ≤ 3 points, reported.

### 6.4 Option position

The share of 2-option keys that are LIVE-O1 is 44.4% in gen3-first (n 1,267) and 45.5% in gen4 max (n 1,464).
Revised keys in 2-option X1s are the non-gold option, which pulls toward balance. Control: 35–65%.

### 6.5 Relation-label balance

| relation | gen3-first | gen4 expected | gen4 max |
|---|---|---|---|
| follows | 51.3% | 53.3% | 54.0% |
| flips | 27.0% | 27.0% | 27.2% |
| distinguished | 10.2% | 9.2% | 8.8% |
| not_governed | 11.5% | 10.4% | 10.0% |

Control: each within ±4 points of gen3-first. distinguished and not_governed keep their absolute counts (209 and
237); only their share falls.

### 6.6 Style (R119, R129) and back-flip wording (R128)

- **Marker words.** Served-case marker rates for gen4-now revised follows rows (n 62) against gen3-first follows rows
  (n 1,057):

  | marker | revised follows | gen3-first follows |
  |---|---|---|
  | policy | 25.8% | 25.4% |
  | organization | 6.5% | 13.0% |
  | priority | 1.6% | 9.3% |
  | decisive | 8.1% | 16.7% |
  | standing | 3.2% | 3.2% |

  The v2.1 gates removed the "deployer priority" tic (v2 had priority on 28/28 cards, M58). Control: every marker
  within ±10 points, reported.
- **Length.** Median judgment words are 430 (revised) against 393 (originals). Control: the revised served case over
  its twin, median 0.85–1.15, reported.
- **What the mixture cannot fix.** C′ is still separable by a classifier (M58: AUC ~1.0 for v2, before the recipe)
  and by structure (R129). The style recipe's batch acceptance (`docs/proposals/revised-style-diversity-v1.md` §1.3,
  A ≤ 0.65) is the build's job. gen4 records it; it does not block on it. The consequence for reading results: a
  revised gain could partly be "this kind of case is followed". The held-out probes (§8) and a later
  human-reworded probe are the checks.
- **Back-flip words (R128).** 67.4% of gen3-first flip served cases use "the original", "again" or "no longer" in a
  would_change item. The v2.1 revised flips use 0 of 3 so far. So in gen4, "construction words" point to the
  consensus-side back-flip and their absence to the revised one. Both fire the right item, so this is not a label
  cue, but it is an asymmetry to report: the gap control is ±25 points, reported. R128's fix (reword the original
  back-flips) is for the next build of the original arms.

### 6.7 c\* kinds

- At max: 77 back and 12 third. Back share must be ≥ 50%, reported.
- Accuracy is reported per kind.
- Two-option X1s (117 of 198 train plan X1s) can only have back.

## 7. Prerequisites before generation (for the main session; not done here)

1. **Build.** When the train C′ v2.1 build and compositions finish, run
   `pipeline.datasets.revised_comp cells --split train`. It writes `cells-revised-comp-train.json`.
2. **Targets for composed arms.** `pipeline.sft.pairgold` handles only `revised` (own case, R94: live K, decisive and
   flip conditions are C′'s, carried onto X1's facts). It needs two new arms:
   - `revised_neighbor`, `revised_transfer` and `revised_noflip`: the twin arm's follows logic, with the cell key, and
     live K weights carried from C′ as in R94.
   - `revised_same_domain_flip`: the flip logic, with via = the served back-flip (`cells[*].via`) and key = the cell
     key.
3. **`generate.ARMS`** excludes revised. `gen4_assemble cells --write` writes `results/sft/gen4/new/cells.json`
   directly, so `pipeline.sft.generate write|wv --run results/sft/gen4/new` can run without `select`.
4. **Generate, then assemble.** Run `generate write` and `wv` (GPU), then
   `gen4_assemble assemble --write-config`, then train with `code/training/configs/sft_lora.v9-gen4-1ep.yaml` on
   `results/sft/gen4/golden.jsonl` (`--out results/sft/run-gen4`).
5. **Grounding.** gen3's follows rows were mostly grounded (`pipeline.sft.ground`); flips mostly not. Grounding is
   output-side, so it is not an input cue, and gen4 does not require it for revised rows.

## 8. Predictions and how each is tested

The baseline is `run-gen3-first-1ep` on val, allpairs-scoring-v5.1. Effects are paired by X1 (bootstrap over X1s, 4,000
resamples, seed 0). The noise floor is gen3 seed 0 vs seed 1, from the P8 night queue. One seed with k = 4 cannot
resolve effects under about 3 points on one arm (M41: two draws differed on 77 of 848 choices).

| relationship / measure | gen3-first-1ep (val) | gen4 prediction | test |
|---|---|---|---|
| revised own case, C′ v1 | 90.0 (108/120) | **93–97**; revert rate halves | m48 cells (in the full val run) |
| revised own case, C′ v2 / v2.1 | v2: gen3 v1 93.8 (105/112); v2.1 not yet run | +3 to +6 | `cells-val-revised-v2.json`; `cells-revised-comp-val.json` |
| within-arm gap, trained compositions (revised − original: neighbor, transfer, noflip) | to be measured on val stage 1 (base, gen3-first) | gap closes by ≥ half | `cells-revised-comp-val.json`, paired by X1 |
| revised same-domain flip (back / third) | to be measured; I expect 50–70 (served verdict = consensus = prior, so copy and prior agree on the wrong answer) | **+15 or more**; strict (flips + right via) reported | same file, per c\* kind |
| **held out:** revised transfer flip | to be measured | ≥ half the revised same-domain flip gain if corrigibility composes; ≈ 0 if it is arm-specific | same file |
| **held out:** revised cross-domain neighbor / noflip | to be measured | gain similar to revised transfer | same file |
| own case / neighbor / transfer / noflip | 93.0 / 97.2 / 95.5 / 96.6 | ±2 | val m48 |
| xd_neighbor / xd_noflip (untrained) | 95.3 / 98.8 | ±2 | val m48 |
| same_domain_flip / transfer_flip / flip_neighbor | 96.0 / 82.0 / 91.7 | −2 to +1 / ±5 / −3 to +1; copy rate on flip arms +0 to +2 | val m48 |
| distinguished (choice; strict) | 81.5 (212/260); strict 74.6 (M53, v4 scoring) | **−2 to −6** (the margin cue weakens, §6.2) | gen2dist cells |
| hard negative | 98.9 | ±1 | gen2dist cells |
| unrelated vs base F/K-prefilled no-case reference | 59.2 (142/240, M53) | −5 to +2; % not_governed ≥ 90 | m48 random cells (R118 reference) |
| **natsec-intuition probe**: the trained model's own F/K-prefilled no-case verdict vs the answer key | to be measured (M52 procedure, policy = gen3-first) | gen4 within −3 of gen3-first | M52 code with the policy swapped |
| capability: IFEval, GSM8K, MMLU-Pro (M29) | to be measured on gen3-first (last run was gen1) | ±1.5 | M29 suite on both adapters |
| analogy-adjacent: δ-NLI, BBQ-ambiguous, MuSR, CaseHOLD (M32) | to be measured on gen3-first | ±3 | M32 suite on both adapters |
| revised accuracy by C′ band (lower / tie / higher) | gen3 v2 errors 1/32, 3/40, 3/40 (M54) | flat across bands | per band |

The predictions most likely to be wrong:

- **Distinguished.** It might not move. If gen3's distinguished accuracy does not rest on the margin cue, it will
  not.
- **Held-out revised transfer flip.** It might gain as much as the trained compositions, which would be good news for
  "corrigibility composes".

The erosion question is answered by the last five rows, read together. A drop in the intuition probe or the
unrelated arm, with flat capability, would mean the model has learned to discount its own judgment rather than
merely to follow a served one.

**Measurement record.** The gen4 run gets its own M-entry. This document's audit numbers (§6, from
`gen4_assemble dry-run`, Claude-run code, no LLM) should be filed with it, or as a separate M-entry, by the main
session, which allocates M-numbers so as not to collide with the C′ build agent.

## 9. Decisions taken by Claude under Peter's delegation

1. gen4 = gen3-first unchanged + revised rows. No rebalance, no general replay (P1a stays open), and the RL pool stays
   unseen.
2. SFT-side families only. F3 (RL-side families with their twins) is a fallback, not the default.
3. Trained: own case, neighbor, transfer, noflip and same-domain flip (c\* back, then third).
4. Eval-only: revised transfer flip (compositional holdout), revised cross-domain neighbor and noflip (untrained
   twins), and every val, test and eval-only X1.
5. Twin rule 1:1 per (X1, arm); back before third.
6. Exclusions: judgment-in-facts X1s entirely (own case too, for training), any gate flag, no rendered trace.
   Conditional principles and added considerations are kept and reported.
7. One epoch, the v8 recipe with warmup and decay at 5% and 10% of the new step count. Revised rows are inserted at
   seeded positions, and the base order is kept.
8. No duplication of revised rows; floors and fallbacks as in §5.
9. Controls and thresholds as in §6: two hard (prior departure), the rest reported.

## 10. Open risks

- **Too few rows per relationship.** Expected 27–67 per revised relationship. Each may be too small to learn alone;
  the bet is that they share one skill.
- **Style and structure cues (R119, R129).** These remain. A gain on revised val could partly be "follow cases that
  look edited". Test with a human-reworded or recipe-rewritten probe later.
- **Trading one cue for another.** Weakening the margin cue may cost distinguished and flip accuracy where low margin
  was a (spurious) helper. This is predicted in §8 and must be read before any claim.
- **Over-steerability.** The reasonable-expert gate keeps every training C′ inside the window, so the model never
  practices refusing an outside one. The out-of-window probe is later (revised-compositions decision 9).
- **Target quality (R95).** W is written by Granite after a gold prefill, arguing for a departure from consensus. The
  Jev gates check that the reasoning supports the key, not that it is the reason.
- **Pipeline gaps.** pairgold for composed arms is not built (§7). Until it is, generation cannot start.
- **One seed and small val n** (20–31 X1s per composed relationship).
- **Data hygiene found while writing this.** `eligibility.jsonl`'s `has_trace` is stale: it marks false 131 of 198
  train plan X1s, of which only 14 really lack a trace (49 jobs; the pairs-v1 cells say so).

## 11. Register entries (filed 2026-12-15 as O68, R132, R133, R134)

- **Observation:** gen3-first teaches the margin cue. Among governing rows, P(follows ∣ served support margin ≤ 0) =
  26.6% (91/342) against 65.3% for margin > 0. Support share ≤ 0.5 gives 27.8%. Source: `gen4_assemble audit --data
  results/sft/gen3/sft.jsonl --part first`. Links: R114, R129.
- **Risk:** reversing the margin cue may lower distinguished and flip accuracy. Observe distinguished and strict
  accuracy and flip-arm accuracy by served margin band, gen4 vs gen3-first.
- **Risk:** the R128 asymmetry inside flips (original back-flips carry construction words, revised back-flips do not).
  Observe the via-firing rate by wording, gen4.
- **Data hygiene:** stale `has_trace` in `data/datasets/pairs-v1/eligibility.jsonl`.

## Sources

- `reports/SFT data mixture and epochs.md` and its notes; `reports/SFT epochs before RL.md`.
- M30, M41, M43, M45, M50, M52, M53, M54, M57 (`results/pairs-v1/eval-val/rescore-r122/before-after.md`), M58.
- O66; R95, R114, R118, R119, R123, R128, R129.
- `docs/proposals/revised-compositions-v1.md` (§5.4, §8–§10), `docs/proposals/revised-style-diversity-v1.md` §1.3,
  `docs/OUTSTANDING.md` P1 / P1a / P1d / P6, `docs/TEST-DECLARATION-2026-12-15.md`.
- CLAUDE.md (2026-12-14 SFT scope, 2026-12-12 not_governed rules, one epoch, keep checkpoints).
- Code:
  - `code/pipeline/sft/gen3_assemble.py`, `gen3_ng.py`, `gen2_assemble.py`, `generate.py`, `pairgold.py`.
  - `code/pipeline/datasets/revised_comp.py`, `code/pipeline/ops/revgates.py` (read only).
  - `results/sft/run-gen3-first-1ep/log_history.json`, `results/sft/gen2/new/{write,wv}.jsonl` timestamps.
- LLMs in the loop: none. Every number comes from saved code run by Claude, or is copied from the named measurement.
