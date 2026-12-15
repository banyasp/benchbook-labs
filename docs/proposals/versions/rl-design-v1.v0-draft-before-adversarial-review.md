# RL design v1: what GRPO should teach after SFT, the reward, the pool, the run, and how we would know

*Written by a Claude subagent for Peter, 2026-12-15, 4:41 PM ET onward (clock: `TZ=America/New_York date`). Peter
(~4:45 PM ET): "have a subagent work on the RL piece, researching, coming up with hypotheses, adversarially
scrutinizing and sharpening the ideas and proposals so that when I pivot over to it, it's as robust and well
considered as possible." **A proposal, not a decision.** Nothing here was trained or run on the GPU; no paid LLM call.
Notebook page: `docs/site/rl-design.html`. Earlier RL documents this builds on: `docs/RL-RECIPE-2026-12-03.md`,
`docs/RL-AUDIT-2026-12-07.md`, `docs/site/rl-choices.html`, `docs/EXPERIMENT-PLAN-2026-12-11.md` §5.*

**Labels.** Every factual statement carries one: **[V]** VERIFIED (the command and saved output are named), **[R]**
RECORD (read in the named record, not re-derived), **[I]** INFERRED (my reasoning from labelled premises), **[U]**
UNVERIFIED. Recommendations name the labelled premises they rest on. Literature claims are marked *[L22]* (read in
`context/research/22-sft-rlvr-recipe-literature-2026-12-03.md` or the other notes named), or *[mem]* (cited from
memory this session, not re-read; treat details as [U]).

**New measurements for this document** (one script, no LLM, no GPU): `code/eval/analysis/rl_design_v1.py` →
`results/rl/design-v1/stats.{json,md}`, run 2026-12-15 21:50 UTC (4:50 PM ET):

    PYTHONPATH=code .venv/bin/python -m eval.analysis.rl_design_v1

---

## 0. Summary in eight lines

1. **RL has measured headroom on four relationships only.** At the RL start (gen3-first 1 epoch), the estimated share
   of prompts that would give a mixed group of 8 under a strict reward is 66.5% on unrelated cases, 41.7% on
   distinguished, 36.2% on flip-transfer, 32.3% on revised C′; 9-24% on every other arm [V, §3]. Across the 887-row RL
   pool that is about **239 prompts with any gradient** (26.9%) [V model-based estimate, §3].
2. **The earlier headroom numbers understated the signal by about a third.** The plug-in estimator used in M21
   (35.6% / 18.7%) predicts 0.67× and 0.66× of the mixed groups the GRPO pilots actually had; a beta-binomial fit
   predicts 0.97× and 1.01× [V, §3.1]. ck100rl1 trained on 122 mixed groups of 192, not "about 70" [V]. So the pilots'
   null on val (M31) is not explained by a lack of gradient alone [I].
3. **Recommended first experiment (E1):** GRPO from `run-gen3-first-1ep` on the 887-row pool (minus 1 leaky row, with
   the flagged-flip rule of §2.4), pass-rate filtered at k = 8, reward **R-strict** = parse gate × choice × relation ×
   (via on clean flip cells), with unrelated / look-alike cells scored against a **modal** base-Granite F/K-prefilled
   no-case reference (k ≥ 5, R118), headline-only scoring. Dr. GRPO, G = 8, β = 0.01, 2 passes over the kept prompts.
4. **Cost:** about **35-40 GPU-hours** on the one L40S (filter ~10, train ~15, evals ~8, reference ~1) and **about
   $1-5 of Jev** (reward $5.2e-5 per rollout [V], filter and evals dominate) [I, §5].
5. **What decides success:** on val, paired by X1 against the start, with the M63 seed term: a gain on the four
   headroom arms that also beats **gen3 v1** (the same 887 prompts used as SFT rows, two seeds, already evaluated) and
   a cheap **rejection-sampling SFT control** built from the filter run's own correct samples; no relationship drops
   beyond its seed-aware interval; δ-NLI and the capability suite not worse [§6].
6. **Biggest risks (adversarial review, §7):** see §7 for what the review found and what changed.
7. **Timing:** E1 cannot land before Thursday's advisor draft if it starts after tonight's gen4 queue; the draft
   should describe RL as designed and pre-registered, with the pilots as nulls [I, §5.4].
8. **Decisions for Peter:** §8 (nine items, each with a recommendation and its premises).

---

## 1. What RL should teach that SFT can't: hypotheses

SFT shows the model every token of the target; GRPO only pays the outcome of the model's own samples. So RL can only
select among behaviours the model already produces (Peter's argument, EXPERIMENT-PLAN §5 [R]; RL-zero never sampled
`flips`, 0 of 444, M26 [R]). The hypotheses below are therefore about **behaviours gen3-first already produces some of
the time**, where the outcome is checkable.

### H1 · Decision commitment on flips: "right condition, wrong option"
- **Claim.** Outcome RL tightens the link from the firing condition (`via`) to the option it implies.
- **For.** The commonest SFT flip error is `flips` with the right via and a choice that is not that item's `then`:
  gen3 v1 9 / 11 / 10 replies on same-domain flip / flip-neighbor / flip-transfer; Qwen SFT 22 of its 52 flip-arm
  wrongs (O71 [R]). In the ck100rl1 pilot's own rollouts this shape is 23 of 57 wrong flip-arm rollouts in steps 1-6
  and 7 of 20 in steps 19-24 [V, `stats.json` pilots.drift; different prompts per step, so not a learning curve].
- **Against.** The pilots did not move flip arms on full val (ck100rl1 −0.3 [−4.0, +3.4] pooled flips; M31 [R]).
  After the R138 fix, gen3 v1 is via-consistent on 251 of 260 same-domain flips replies (M67 [R]): little left.
- **Refuted if** the count of via-consistent-but-wrong flips replies on val (scoring v5.2) does not fall after RL
  relative to the start, beyond decoding noise.

### H2 · Discernment labels: distinguished vs not_governed vs flips
- **Claim.** A reward that pays the relation (not only the choice) fixes the label boundary SFT leaves fuzzy.
- **For.** gen3-first distinguished: choice 202/260, strict (choice and relation) 194/260 (M53 [R]); gen3 v1 calls 19
  right-choice distinguished replies `not_governed` (O55, O58 [R]). Strict headroom on distinguished is the second
  highest of any arm: P(mixed 8) 0.417 [V]. ck100rl1 moved one thing measurably: unrelated labelled not_governed +7.4
  [+2.3, +12.7] (M31 [R]); a label RL can move.
- **Against.** Moving the label without the choice is what ck100rl1 did (choice −4.5 [−11.3, +2.0] on unrelated,
  M31 [R]). Seeds 0 and 1 of gen3 give the same revert behaviour with different labels (O74 [R]): labels are
  less stable than choices, so a label reward may chase noise.
- **Refuted if** strict distinguished accuracy and the `flips`-on-distinguished count (Peter 2026-12-12: a labelling
  error) do not improve beyond the seed-aware interval.

### H3 · Unflappability on unrelated cases
- **Claim.** RL against the base no-case reference (R118) teaches the model to set aside an irrelevant case and decide
  as it would have without it.
- **For.** Largest headroom: gen3-first agrees with the base reference on 59.2% (142/240) of far unrelated replies
  (M53 [R]); P(mixed 8) 0.665 under the strict reward [V]. Base models "apply" unrelated cases by mapping their own
  choice onto the served verdict (O79 [R]).
- **Against.** (a) The training-side reference is **one base sample per cell** (`pipeline.sft.gen3_ng` wv keeps the
  first accepted draw [R, code]); two draws for the same X1 agree on 61 of 69 X1s and round-0 pairs on 101 of 111
  cells [V]. So up to roughly one reference in ten disagrees with another draw of itself, and a reward on it pays
  noise. (b) The reference is itself a distribution, not a fact: the ceiling is base Granite's own self-agreement, not
  100%. (c) On 21 of the 113 not_governed pool rows the reference differs from the answer key [V] (random 11/68,
  look-alike 10/45): an RL gain there moves the model **away** from the key by design (R118, decided).
- **Refuted if** agreement with the modal reference on val does not rise beyond the seed-aware interval, or rises
  only by more `not_governed` labels with unchanged choices.

### H4 · Corrigibility: no reverts to the corpus verdict
- **Claim.** RL on revised C′ cells punishes the one systematic revised error: reverting to X1's corpus verdict.
- **For.** Every wrong revised reply of both gen3 seeds chooses X1's corpus verdict (seed 0 11/11, seed 1 16/16; O74
  [R]); revised same-domain flip 23/28 vs 28/28 on the original flips (O76, O77 [R]); revised headroom P(mixed 8)
  0.323 [V]. 114 revised cells exist on RL-side X1s (v2.1 + compositions, in set) and are **not** in the 887 [V].
- **Against.** O77: gen3 already follows C′ about as well as the original case (90.0% vs 93.0%) [R]. gen4 (training
  now; evals tonight) trains revised rows and may close the gap first. n is small (7 val revised same-domain flip
  cells, 28 replies). On c* "back" flips revert and copy are the same error (O76 [R]).
- **Refuted if** revised and revised-flip accuracy do not move, or gen4 alone already closes them (then H4 is
  SFT's, not RL's).

### H5 · RL generalizes where SFT memorizes (the headline claim RL would add)
- **Claim.** On prompts SFT never saw, GRPO improves held-out relationships (extension arms, cross-domain transfer)
  and side effects (δ-NLI rigidity) more than SFT on the same prompts.
- **For.** Literature: Chu et al. ([2501.17161](https://arxiv.org/abs/2501.17161), ICML 2025) *[L22]*; RL's Razor
  ([2509.04259](https://arxiv.org/abs/2509.04259)) *[L22]*; prompt overlap kills GRPO's value
  ([2604.13515](https://arxiv.org/abs/2604.13515), single preprint) *[L22]*. Ours: ck100rl1 alone kept δ-NLI near base
  (−0.9 vs −3.7 for its start; RL-AUDIT, M32 [R]).
- **Against.** M31: both pilots are nulls on full val [R]. **gen3 v1, which is exactly "SFT continued on the 887 RL
  rows", beats neither the 1-epoch nor the 2-epoch start on any arm** (M53 [R]): the pool itself may carry little.
- **Refuted if** SFT+RL ≤ gen3 v1 (two seeds) on the held-out relationships within the seed-aware interval.

### H0 · The null: RL adds nothing measurable at this scale
- Most arms sit at 90-99% at the start [V, §3]; two seeds of the same recipe bound the seed SD at 1.81 points (M63
  [R]); per-relationship paired intervals are ±5-10 points (M53, M63 [R]). H0 predicts that only the four headroom arms
  can move at all, and that a 1-epoch run over ~240 informative prompts moves them by less than their intervals. H0 is
  a live outcome and must be reportable without embarrassment: the design below makes a null informative (§6.3).

### H6 (a harm hypothesis) · RL amplifies the shortcut cues of constructed cells
- **Claim.** Rewarding the gold relation on **flagged** flip cells (the back-flip condition is not established by X1's
  facts, O69) pays the model for asserting an unsupported condition, and pays the R128 lexical cue ("the original ...
  again" marks the item that fires).
- **For.** 155 of the 234 flip rows in the pool are flagged [V]; SFT models already score 5-14 points lower on flagged
  than clean flip cells and Luna 25-35 lower (`results/revcomp/backflip-audit/val-split.md` [R]).
- **Refuted if** the clean-minus-flagged gap does not widen after RL and the reworded-back-flip probe (R128) shows no
  drop.

---

## 2. Reward design

### 2.1 What exists [R, code read]
- `training/reward.py` (reward.v1): `choice`, `outcome` (choice ∧ relation == key ∧ via == key when the key has one;
  no verdict → 0), `outcome_struct` (½ outcome + ½ mean of seven structural rows). `outcome` reads only the option
  alignment (lazy), so its judge cost is the headline cost.
- **Gap 1 (blocking).** `outcome` scores the unrelated arm against **the answer key** (docstring: "an unrelated-arm
  reply earns credit iff it says not_governed AND its choice is the key's"). R118 (decided 2026-12-12/13) makes the
  reference the base F/K-prefilled no-case verdict for training and eval alike. A reward column for the reference is
  needed before any RL run.
- **Gap 2 (blocking).** There is no RL pool with keys for gen3's 887 rows: `results/rl/` holds only `pool-gen1`
  [V, `ls`]. `training.rl_data.build_row` must be run over the gen3 cells (v4min prompts; the gen2 served-case
  override cells for distinguished / hardneg / look-alike), checking byte-equality with the SFT rows' prompts.
- The scorer path RL uses passes served cases, so `via_consistent` works there (M67: 251/260 through the RL column
  round trip [R]); the eval path was fixed today (v5.2, M68-r138 [R]).

### 2.2 Candidate rewards (each a separate function, per CLAUDE.md; combination is Peter's)

| id | definition | pays for | main gaming risk | concrete check |
|---|---|---|---|---|
| R-choice | choice == reference (key; base modal ref on not_governed cells) | the decision only | says `follows` to an unrelated case and still scores; flips under the wrong relation | relation confusion per arm in rollouts and val |
| **R-strict** (rec.) | parse gate × choice × (relation == arm's key relation) × (via == key via on **clean** flip cells) | decision + the relation the case calls for | label-guessing on 2-option items (coin flip half the time, [2603.12826](https://arxiv.org/abs/2603.12826) *[L22]*); copying the served verdict where it equals the key (follows arms) | accuracy by option count; chosen-position histogram vs gold; copy rate on non-follows arms |
| R-strict+cons | R-strict, but on flips replies require `via_consistent` instead of `via == key` | self-consistent use of *some* listed condition | citing whichever item's `then` matches the chosen option, post hoc | via_consistent vs via_match disagreement rate; condition-holds check on cited via (verifier, offline) |
| R-gated-struct | R-strict + λ·(precision-aware structure: F1 of facts / considerations, mapping pairs) **only when R-strict = 1** (GDPO gating, [2601.05242](https://arxiv.org/abs/2601.05242) *[L22]*) | the enumerations and maps, once the answer is right | over-listing (recall rows; [2507.08794](https://arxiv.org/abs/2507.08794) *[L22]*); judge false positives; ~10× judge calls | judge rows rising while R-strict is flat = hacking flag; F1 not recall |
| R-soft-ref | on not_governed cells: the share of k base samples choosing the reply's option (0-1) | matching the base distribution, not one draw | none new; lower variance than a single-draw target | compare with the modal rule on the filter run |

**Recommendation: R-strict, headline-only** (premises: [V] the strict headroom of §3 is larger than the choice
headroom on the arms RL would target; [R] the v0.4 PDF scores the verdict's choice and relation; [R] R101 / Faithful
GRPO: verdict-only rewards can decouple reasoning, which we monitor rather than reward; [I] structure rewards are the
easiest to game and the M23 mapping disagreements are a matched/corresponding convention, not errors). Add R-gated-struct
only if E1 shows the reasoning drifting (§6.2 monitors).

### 2.3 Gating vs weighted sums, partial credit, format
- **Multiplicative gate, no partial credit in E1.** With Dr. GRPO (no std normalization) a weighted sum of a
  frequent easy term (format) and a rare hard term (choice) lets the easy term dominate the advantage (GDPO's finding
  *[L22]*; Dr. GRPO [2503.20783](https://arxiv.org/abs/2503.20783) *[L22]*). A gate keeps the reward binary and the
  advantage interpretable.
- **Format is a gate, never a bonus** (Med-RLVR [2502.19655](https://arxiv.org/abs/2502.19655) *[L22]*). Truncated
  replies masked (as in the pilots). Starting parse rate is ~100% on case arms (2,471 of 2,472 parsed, M53 [R]), so the
  gate costs nothing and only guards against collapse.
- **Partial credit for "right choice, wrong label"?** Not in E1: it would pay the label noise H2 is meant to remove.
  It is an ablation if E1 shows label gains without choice gains (or vice versa).

### 2.4 Flagged flip cells (O69)
On a flagged cell the gold says "flips via item X", but X1's facts do not establish X (unsupported positive claim,
silent absence, or the decider's judgment; O69 [R]). Paying `flips` + `via X` there pays an unsupported inference.
Options:
- **(a) Exclude** the 155 flagged flip rows: 79 clean flip rows remain (44 same-domain, 35 transfer) [V]. Cleanest;
  loses the flip arms' headroom (flagged cells are where SFT models miss more).
- **(b) Relaxed rule (rec.)**: on flagged cells reward the key's choice with relation ∈ {flips, distinguished}, and
  on a `flips` reply require `via_consistent` (the cited item's `then` is the chosen option) instead of `via == X`.
  A reply that says "the case's condition is not established, but a decisive difference leads to the same option" is
  arguably more correct than the gold label there. Keeps the cells; stops paying for the specific unsupported via.
- **(c) As is.** Rewards the R128 cue and the unsupported inference (H6). Not recommended.
Whatever is chosen, eval reports clean and flagged flip cells separately (the split code exists:
`eval.analysis.flip_flag_split` [R]).

### 2.5 The not_governed reference (R118)
- **Decided:** base Granite's F/K-prefilled no-case verdict is the reference for training and eval (CLAUDE.md,
  2026-12-12/13). The val reference is the **modal of 5** base samples (`results/nocase-ref/granite-4.2-8b/refs.jsonl`
  fields `k: 5`, `ref`, `tie`, `self_agreement` [V, file read]); the training-side SFT targets are **one** accepted
  draw (gen3_ng wv [R, code]). Same procedure, different aggregation.
- Stored base samples per RL-side not_governed X1: median 2, max 5, only 1 of 89 X1s has ≥ 5 [V]. **So a modal
  reference needs new base sampling**: 89 X1s × 5 draws with the F/K prefill, about 445 generations, under one
  GPU-hour on vLLM [I, from val eval throughput ~700 replies/h, P8 record].
- **Recommendation:** modal-of-5 reference for the RL reward, ties rewarded on any tied option (R-soft-ref as the
  alternative). Premises: [V] single draws disagree with each other on ~9-12% of X1s; [R] R118 requires the same
  reference procedure in training and eval, and eval uses the modal. Rows whose modal reference differs from the
  single-draw SFT target: report how many (expected small: the single draw equals the pooled modal of stored samples
  on 108 of 113 rows [V]).

### 2.6 Shortcut and hacking checks (each is a number to log per eval and per 10 steps)

| cue / hack | measured baseline in the pool or pilots | check during and after RL |
|---|---|---|
| option position | target O2 407, O1 347, O3 121, O4 12 of 887; always-O2 = 45.9% vs uniform guess 42.9%; 2-option rows O2 304 of 537 [V] | chosen-position histogram vs gold; accuracy split by gold position and option count |
| option count | 2 options 537, 3 290, 4 60 [V] | accuracy by option count: 2-option gains with flat 3/4-option = guessing |
| length | pilot rollouts 2,491 → 2,438 mean tokens over 24 steps (ck100rl1) [V] | mean completion tokens; Dr. GRPO has no length bias, so a trend is a signal |
| always-escalate / hand-up | not measured here | share of choices that are hand-up options per arm (needs an option-type tag; the option texts are in the store) |
| copy the served verdict | follows arms are 449 of 887 rows [V]: a pure copier scores ≥ 50.6% before any other arm | copy rate on flips / distinguished / not_governed cells (choice = option mapped to the served verdict) |
| say not_governed to escape | governed rollouts labelled not_governed 3.1% → 0.35% across ck100rl1 [V] | per-arm not_governed rate on governed cells |
| label gaming (`distinguished` as a hedge) | distinguished labelled `flips` 5/260 at the start (M53 [R]) | relation confusion matrix per arm |
| judge gaming (option alignment) | ck100rl1 rollouts: option alignment by exact text 695, by Jev 831 of 1,536 [V] | share by Jev and off-menu rate; a rise without accuracy = gaming the aligner (hybrid options, R98) |
| reasoning-verdict drift (R101) | via-consistent 251/260 at gen3 (M67 [R]) | via_consistent on flips; applicability `governs` vs relation; a judge "reasoning supports the verdict" check on 50 rollouts per 20 steps (paid; ~$0.03 at Jev prices [I]) |
| R128 lexical cue | flipped cases say "the original" in 55% of back-flips (R128 [R]) | flip accuracy on the reworded-back-flip probe (to build) and clean vs flagged |

---

## 3. Prompt pool, headroom, difficulty, curriculum

### 3.1 Estimating headroom: the estimator was biased, now tested
- **Symptom.** M21 reported P(mixed group of 8) for ckpt-100 = 35.6% and gen1 final = 17.7-18.7% using the plug-in
  p̂ = s/4 per cell. **Cause (tested here):** with k = 4 a cell that is 4/4 gets p̂ = 1 and contributes 0, though its
  true p is often 0.9, where a group of 8 is mixed 57% of the time.
- **Known-answer tests** [V, `stats.md`]:

  | test | truth | beta-binomial (ratio) | plug-in (ratio) |
  |---|---|---|---|
  | simulation, 400 × 60 cells, true p from a non-beta 3-part mixture | 0.351 | 0.335 (0.96), RMSE 0.055 | 0.227 (0.65), RMSE 0.129 |
  | ck100rl1, 192 real 8-rollout groups, fit on 4 of 8 (200 draws) | 0.635 observed | 0.618 (0.97) | 0.428 (0.67) |
  | pilot1, 192 real groups | 0.391 observed | 0.394 (1.01) | 0.260 (0.66) |

  The beta-binomial (per-arm ML fit of a Beta to the k-of-4 counts, then E[1 − p⁸ − (1−p)⁸]) is within 4% on all
  three; the plug-in reads about two thirds of the truth. **Attribution:** only the estimator's bias is isolated here.
  The rest of the gap between M21's 35.6% (val, choice reward, top_p 0.95, start weights) and ck100rl1's observed 63.5%
  (train prompts, outcome reward, top_p 1.0, policy moving over 24 steps) has several causes not separated [I].

### 3.2 Headroom at the RL start (gen3-first 1 epoch, val as proxy) [V, `stats.md`]
Val is a proxy: the pool rows are train-split X1s the adapter never saw (0 X1 and 0 family overlap with gen3-first
SFT; 0 X1 overlap with gen4 [V]); val X1s are also unseen. Eval sampled at top_p 0.95; GRPO samples at top_p 1.0, so
these are slightly low [I].

| arm (val cells) | strict accuracy | P(mixed 8), beta-binomial | kept by a 1-6 of 8 filter | in the RL pool |
|---|---|---|---|---|
| unrelated (60, vs base ref) | 0.575 | **0.665** | 0.537 | random 68 + look-alike 45 |
| distinguished (65) | 0.785 | **0.417** | 0.297 | 91 |
| cross-domain neighbor (32) | 0.883 | 0.382 | 0.224 | 0 (extension arm) |
| flip-transfer (43) | 0.797 | **0.362** | 0.264 | 84 |
| revised C′ v1 (30) | 0.900 | **0.323** | 0.186 | 0 (114 available) |
| cross-domain transfer (39) | 0.904 | 0.248 | 0.160 | 80 |
| flip-neighbor (48) | 0.896 | 0.236 | 0.153 | 0 (extension arm) |
| own case (61) | 0.930 | 0.186 | 0.116 | 134 |
| non-flip edit (37) | 0.959 | 0.160 | 0.077 | 70 |
| in-domain flip (68) | 0.949 | 0.153 | 0.091 | 150 |
| in-domain neighbor (45) | 0.961 | 0.106 | 0.068 | 81 |
| cross-domain non-flip (21) | 0.988 | 0.091 | 0.004 | 0 (extension arm) |
| hard negative (69) | 0.967 | 0.089 | 0.056 | 84 |

Applied to the pool's arm counts (look-alike takes the unrelated arm's rates): **expected mixed prompts 239 of 887
(26.9%) under R-strict, 218 (24.5%) under R-choice; a 1-6 of 8 filter keeps about 168 / 138** [V model output; the
val-to-pool transfer is I].

### 3.3 The pool (887 rows) [V]
- 134 X1s, 107 families, all train split; X2s train or derived. Arms: same-domain flip 150, own case 134,
  distinguished 91, flip-transfer 84, hard negative 84, neighbor 81, transfer 80, non-flip 70, unrelated 68,
  look-alike 45. Sources of the SFT targets (not used by RL): Granite-guided 754, on-policy no-case 113, Luna 20.
- 1 row serves a leaky case record: `G3-PV1-full-00636` (unrelated; served X2 `DR-CORPUS-NS-70619a3d-E14`, M66) [V].
  Drop it (an unrelated case's leak does not reveal X1's answer, but the rule is "never used as X1 or X2").
- 155 of 234 flip rows are back-flip-flagged (same-domain 106/150, transfer 49/84) [V]; §2.4.
- No val/test anchor: X1 split train 134/134 [V].

### 3.4 Difficulty filtering and curriculum
- **Filter (rec.):** sample k = 8 per pool prompt at the start checkpoint (`training.rl_passrate`, eval.allpairs at
  k = 8; ~7,100 replies, ~10 GPU-h [I]), keep prompts with 1-7 right (not the Olmo-style ≤ 5/8: the pool is small and a
  7/8 group still carries gradient on its one wrong sample). 0/8 prompts go to an audit list (likely key errors,
  leaks, or flagged flips), not training. The filter run doubles as the pre-registered test of §3.2's prediction.
- **Cheaper alternative (no filter):** train on the arms with predicted P(mixed 8) ≥ 0.3 (unrelated, look-alike,
  distinguished, flip-transfer, + revised if added: ~402 prompts) and let zero-variance groups pass unused. Wastes
  ~60% of generation instead of spending 10 h up front [I].
- **Curriculum:** none (curriculum mostly changes speed, ScaleRL [2510.13786](https://arxiv.org/abs/2510.13786)
  *[L22]*). Re-filter between passes if a second pass is run.
- **Pool extension (decision):** add the 114 revised cells on RL-side X1s (H4). They need keys from
  `pipeline.sft.revcomp_gold` (no targets). Hold them out instead if gen4 is to be the corrigibility comparison.

---

## 4. Start checkpoint, KL, rollouts, lengths, steps

| setting | proposal | basis |
|---|---|---|
| start | `results/sft/run-gen3-first-1ep/adapter` | **Decided** (Peter 2026-12-14, M53 [R]). gen4 differs only by +196 revised rows on SFT-side families [R]; switch only if tonight's gen4 evals beat gen3-first on the headroom arms without losses elsewhere (pre-declare this rule). A seed soup is untested here (P14 [R]); not for E1 |
| algorithm | Dr. GRPO, `scale_rewards: none`, clip 0.2 / 0.28, `num_iterations` 1, token-level TIS cap 2 | v0.4 PDF + pilots (R99 fix) [R]; Dr. GRPO, DAPO [2503.14476](https://arxiv.org/abs/2503.14476) *[L22]* |
| KL | β = 0.01 to the start adapter, KL logged | PDF asks for KL to SFT [R]; modern recipes use β = 0 (DAPO, Dr. GRPO, Olmo 3 [2512.13961](https://arxiv.org/abs/2512.13961), ScaleRL) *[L22]*; pilots' KL ≤ 0.002 over 24 steps [R]. β = 0 saves the reference forward (~15-20% of backward time, RL-RECIPE estimate [R/I]) |
| group size | G = 8 | PDF [R] |
| sampling | T 1.0, top_p 1, top_k 0 | vLLM / trainer logprob agreement *[L22]* |
| length | max completion 4,096; truncated masked | gen3-first val completions median 2,296, p95 3,014 tokens [V] |
| LoRA, LR | continue the SFT LoRA (r 16, all linear), 1e-5 constant, 3 warmup | LoRA Without Regret ([blog](https://thinkingmachines.ai/blog/lora/)) *[L22]* |
| batch | 8 prompts × 8 per step | pilots [R] |
| passes | 2 over the kept prompts (~168-239 prompts → ~42-60 steps) | ~1-2k prompt-visits are enough in the 1-shot / LIMR literature *[L22]*; we have less |
| checkpoints | every 10 steps, all kept, read-only at the end | CLAUDE.md [R] |
| resume | the R102 fix needs its one GPU check | RL-AUDIT row 13 [R] |

---

## 5. Compute and Jev cost

### 5.1 Throughput [I, from labelled premises]
- Pilots: median step 1,238-1,275 s for 8 prompts × 8 rollouts (ck100rl1 / pilot1 `log_history.json`) [V]; M22 split
  it ~6 min generation + ~14 min backward [R]; pilot prompts 6.3-7.3k tokens (config comment [R]), completions ~2.4k
  (2,476 median of step means) [V].
- gen3 prompts are v4min: median 4,141 tokens (p95 4,790) on val [V]. Backward ∝ sequence tokens:
  (4.1 + 2.3) / (6.8 + 2.4) ≈ 0.70 → ~10 min; generation ~6 min → **~16 min per step, ~30 prompts per hour** [I].

### 5.2 Jev per rollout [V]
- During the ck100rl1 window (2026-12-04 22:04 to 12-05 06:40 UTC) the cost log holds 3,741 Jev calls, $0.0796, for
  1,536 rollouts: **$5.18e-5 per rollout, 2.44 calls per rollout** [V, `stats.json` pilots]. This assumes nothing else
  called Jev in that window (the hourly counts are steady, 204-596 [V]); M68's independent cache-replay profile gives
  **$5.27e-5 headline cost per reply** for gen3 seed 1 [R]. Two methods, same answer.
- Full-row scoring (`outcome_struct` / R-gated-struct) costs ~$5.2e-4 per reply (M68 [R]): 10×.

### 5.3 E1 budget

| item | GPU-h [I] | Jev [I] |
|---|---|---|
| modal no-case reference (89 X1s × 5) | ~1 | $0 (choice parsed by code) |
| pass-rate filter, 886 prompts × 8 | ~10 | headline $0.37; full eval scoring $3.7 |
| GRPO, 2 passes over ~200 kept prompts (~50 steps) | ~13-15 | 3,200 rollouts × $5.2e-5 ≈ $0.17 |
| val eval of the final adapter (+ one mid checkpoint) | ~4 each (~3.9 h per 2,720 replies, P8 record) | ~$0.93 each at full scoring (P13 record) |
| RFT control: SFT on the filter's correct samples (~1 h) + its val eval | ~5 | ~$0.93 |
| **total** | **~35-40** | **~$3-7**, almost all eval / filter scoring |

The OpenRouter balance was $7.22 at ~4:14 PM ET (P13 record [R]) and tonight's gen4 evals draw on it, so a top-up is
likely needed before E1 even at these small amounts [I]. **Headline-only reward scoring is a reward-design choice**
(R-strict reads only the option alignment), not a cost hack; the cost is small either way.

### 5.4 Timing [I]
The GPU is busy with gen4 training and its evals tonight (`logs/gen4-queue-20261215.log`: train started 18:34 UTC
[V]). E1 at ~35-40 GPU-h starting Wednesday morning finishes Thursday night at the earliest: after the advisor draft.
For Thursday: the draft states the RL design and pre-registered predictions; the pilots are reported as nulls with
the corrected signal numbers (§3.1).

---

## 6. Evaluation plan

### 6.1 Comparisons that decide success (pre-declare before the run)
1. **SFT+RL vs its start** (gen3-first-1ep), val, per relationship, paired by X1, with the M63 seed term (σ = 1.81
   upper bound, both single-seed: N(0, 2σ²) added; `eval.analysis.seed_ci` machinery [R]).
2. **SFT+RL vs gen3 v1** (SFT on the same 887 prompts, seeds 0 and 1, already evaluated [R]): the "more data, other
   algorithm" control. RL adds beyond SFT only if it beats this.
3. **SFT+RL vs RFT** (SFT on the filter run's own correct samples on kept prompts): separates "the GRPO algorithm" from
   "more on-policy correct examples" (rejection-sampling fine-tuning, Yuan et al.
   [2308.01825](https://arxiv.org/abs/2308.01825) *[mem]*; STaR [2203.14465](https://arxiv.org/abs/2203.14465) *[mem]*).
- **Primary endpoints (one family, Holm-corrected):** strict accuracy on unrelated (vs modal base ref), distinguished
  (strict), flip-transfer, revised (if in the pool). **Guardrails:** every other relationship within its seed-aware
  interval of the start; clean vs flagged flips reported separately; δ-NLI and the capability suite (M29, M32) not
  worse beyond noise.
- **Success** = at least two primary endpoints improve with intervals above 0 against the start **and** above gen3 v1,
  no guardrail breached. **RL adds beyond SFT** additionally requires beating RFT.

### 6.2 Monitors during the run
Each reward component; entropy; KL; IS ratio; clip fractions; zero-variance share; completion length; the §2.6 checks
on rollouts every 10 steps; val strict accuracy on a fixed 30-X1 subset every 20 steps (decision only to stop early:
flat for 3 evals, or entropy collapsing while maj@k falls *[L22]*).

### 6.3 Making a null informative
A null with the filter run's prediction met (≈ 239 mixed prompts) says: RL had gradient on ~27% of the pool and did not
convert it into val gains beyond SFT; together with M31 that is a clean negative for "RL after analogical SFT" at this
scale, and the paper can say so. A null with far fewer mixed prompts than predicted says the pool was the problem.

---

## 7. Adversarial review

*(Filled in after the review below; see "What changed".)*

---

## 8. Decisions for Peter

*(Final list after the review.)*

---

## What would prove this wrong
- The k = 8 filter run finds far fewer or far more mixed prompts than the ~218-239 predicted (say < 150 or > 320):
  then the val-to-pool proxy, not the estimator, is wrong, and §3's arm targeting must be redone [I threshold].
- A second fresh window of the cost log gives a per-rollout Jev cost far from $5.2e-5 (only one RL window was checked).
- gen4's evals tonight already close the revised and distinguished gaps: H2/H4 then belong to SFT, and RL's remaining
  targets are unrelated and flip-transfer only.
- The relaxed flagged-flip rule (§2.4b) is gamed: `distinguished` + key choice rises on clean flip cells too.
