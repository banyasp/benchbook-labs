# RL design v1: what GRPO should teach after SFT, the reward, the pool, the run, and how we would know

*Written by a Claude subagent for Peter, 2026-12-15, 4:41-5:17 PM ET (clock: `TZ=America/New_York date`). Peter
(~4:45 PM ET): "have a subagent work on the RL piece, researching, coming up with hypotheses, adversarially
scrutinizing and sharpening the ideas and proposals so that when I pivot over to it, it's as robust and well
considered as possible." **A proposal, not a decision.** Nothing was trained or run on the GPU; no paid LLM call.
Notebook page: `docs/site/rl-design.html`. The draft before the adversarial review is kept at
`docs/proposals/versions/rl-design-v1.v0-draft-before-adversarial-review.md`; §7 lists what changed. Earlier RL
documents this builds on: `docs/RL-RECIPE-2026-12-03.md`, `docs/RL-AUDIT-2026-12-07.md`, `docs/site/rl-choices.html`,
`docs/EXPERIMENT-PLAN-2026-12-11.md` §5.*

**Labels.** Every factual statement carries one: **[V]** VERIFIED (command and saved output named), **[R]** RECORD
(read in the named record, not re-derived), **[I]** INFERRED (reasoning from labelled premises), **[U]** UNVERIFIED.
Recommendations name the premises they rest on. Literature: *[L22]* = read in
`context/research/22-sft-rlvr-recipe-literature-2026-12-03.md` (or the note named); *[mem]* = cited from memory, not
re-read today (details [U]). Opinion is marked as such.

**Measurements for this document** (one script, no LLM, no GPU, no network): `code/eval/analysis/rl_design_v1.py` →
`results/rl/design-v1/stats.{json,md}` (last run 2026-12-15 22:11 UTC = 5:11 PM ET). Every [V] number below is in
that output unless another file is named.

    PYTHONPATH=code .venv/bin/python -m eval.analysis.rl_design_v1

---

## 0. Summary

1. **RL has headroom on four relationships only.** At the RL start (gen3-first 1 epoch), the estimated share of
   prompts that would give a mixed group of 8 under a strict reward is 66.5% on unrelated cases, 41.7% on
   distinguished, 36.2% on flip-transfer, 32.3% on revised C′, and 9-25% elsewhere [V, §3]. Across the 887-row RL pool:
   about **239 prompts with any gradient** (26.9%) [V model estimate; val→pool transfer I].
2. **The old headroom numbers understated the signal by about a third.** M21's plug-in estimator predicts 0.67× and
   0.66× of the mixed groups the two GRPO pilots really had; a beta-binomial fit predicts 0.97× and 1.01× [V]. ck100rl1
   trained on 122 mixed groups of 192, not "about 70" [V]. So the pilots' val null (M31) was not for lack of gradient
   [I]: the policy barely moved (max KL 0.0022, median grad norm 0.025, clip region 0 [V]).
3. **But the arms with headroom are where sharpening cannot help.** On those arms the start's majority-of-4 answer is
   no better than one sample (unrelated 0.500 vs 0.575; distinguished 0.738 vs 0.785; flip-transfer 0.837 vs 0.797)
   [V], and SFT on the very same 887 rows (gen3 v1, two seeds) did not lift them either [V, §1 H5]. RL would have to
   find answers the model's mode does not already give.
4. **So: a ~6 GPU-hour gate experiment (E0) before the full run (E1).** E0 samples pool prompts at k = 4 (is val a fair
   proxy?), runs ~16 GRPO steps on the headroom arms at a higher dose than the pilots, and re-measures held-out
   train-split pool prompts. Go to E1 only if strict accuracy rises ≥ 5 points on unrelated or distinguished there
   [opinion; §5.3].
5. **E1 (if E0 passes):** GRPO from `run-gen3-first-1ep` on the pool (minus 1 leaky row; flip cells only where the
   back-flip holds in X1, i.e. after the M69 repair or excluding flagged rows), pass-rate filtered at k = 8, reward
   **R-strict** = parse gate × choice × relation × (via on flip cells), unrelated / look-alike cells scored against a
   **modal-of-5** base-Granite F/K-prefilled no-case reference (R118), headline-only scoring, Dr. GRPO, G = 8, β = 0.01,
   two seeds or labelled exploratory. **~35-40 GPU-h and ~$3-7 of Jev** [I, §5].
6. **Success** (val, paired by X1, M63 seed term): gains on the headroom arms that also beat gen3 v1 (SFT on the same
   prompts) and an RFT control, with no guardrail breached, including a new one: no drift toward base Granite on governed
   cells where base disagrees with the key [§6]. The eval detects only gains of roughly 10+ points per arm (reviewer's
   estimate, [I]).
7. **Timing:** E0 + E1 cannot land before Thursday's draft (GPU busy with gen4 tonight [V, log]). The draft should
   report the pilots as nulls with the corrected signal numbers and RL as designed and pre-registered [I].
8. **Decisions for Peter:** §8 (eight items).

---

## 1. What RL should teach that SFT can't: hypotheses

SFT shows every token of the target; GRPO pays only the outcome of the model's own samples, so it can select only among
behaviours the model already produces (Peter's argument, EXPERIMENT-PLAN §5 [R]; RL-zero never sampled `flips`, 0 of
444, M26 [R]). Each hypothesis below is about a behaviour gen3-first produces some of the time, with a checkable outcome.

### H1 · Decision commitment on flips: "right condition, wrong option"
- **Claim.** Outcome RL tightens the link from the firing condition (`via`) to the option it implies.
- **For.** The commonest SFT flip error is `flips` with the right via and a choice that is not that item's `then`:
  gen3 v1 9 / 11 / 10 replies (same-domain flip / flip-neighbor / flip-transfer); Qwen SFT 22 of 52 flip-arm wrongs
  (O71 [R]). In ck100rl1's rollouts this shape is 23 of 57 wrong flip-arm rollouts in steps 1-6, 7 of 20 in steps 19-24
  [V; different prompts per step, so not a learning curve].
- **Against.** The pilots did not move flip arms on full val (ck100rl1 pooled flips −0.3 [−4.0, +3.4], M31 [R]). gen3 v1
  is via-consistent on 251 of 260 same-domain flips replies (M67 [R]): little left. Flip-transfer's majority-of-4 is
  0.837 vs 0.797 per sample [V]: modest sharpening room.
- **Refuted if** via-consistent-but-wrong flips replies on val (scoring v5.2, M70) do not fall after RL beyond noise.

### H2 · Discernment labels: distinguished vs not_governed vs flips
- **Claim.** A reward that pays the relation fixes the label boundary SFT leaves fuzzy.
- **For.** gen3-first distinguished: choice 202/260, strict 194/260 (M53 [R]); gen3 v1 labels 19 right-choice
  distinguished replies `not_governed` (O55, O58 [R]). Strict headroom 0.417 [V]. ck100rl1 moved a label: unrelated
  labelled not_governed +7.4 [+2.3, +12.7] (M31 [R]).
- **Against.** ck100rl1 moved that label without the choice (−4.5 [−11.3, +2.0], M31 [R]). The two gen3 seeds make the
  same revised errors with different labels (O74 [R]): labels are noisier than choices. Majority-of-4 on distinguished is
  0.738 vs 0.785 per sample [V]; gen3 v1 (SFT on the pool's 91 distinguished rows) scores 0.746 / 0.738 strict (seeds
  0 / 1) vs the start's 0.785 [V]: more distinguished rows via SFT did not help.
- **Refuted if** strict distinguished accuracy and the `flips`-on-distinguished count do not improve beyond the
  seed-aware interval.

### H3 · Unflappability on unrelated cases
- **Claim.** RL against the base no-case reference (R118) teaches the model to set an irrelevant case aside and decide as
  it would have without it.
- **For.** Largest headroom: gen3-first agrees with the base reference on 142/240 far unrelated replies (59.2%, M53 [R]);
  P(mixed 8) 0.665 [V]. Base models "apply" unrelated cases by mapping their own choice onto the served verdict (O79
  [R]).
- **Against.** (a) The reference used for the SFT targets is **one base draw per cell** (`pipeline.sft.gen3_ng` wv
  keeps the first accepted sample [R, code]); a target agrees with the modal of the **other** stored draws of its X1 on
  100 of 112 rows [V]. (b) The reference is a distribution: the ceiling is base Granite's self-agreement. (c) On 21 of
  the 113 not_governed rows the reference differs from the answer key (random 11/68, look-alike 10/45) [V], and **all 21
  X1s also have an own-case row in the pool, which the reward pays on the key** [V]: rising agreement on the unrelated
  arm could mean "sets the case aside" or "drifts toward base Granite's priors". (d) Majority-of-4 0.500 vs 0.575 per
  sample [V]; gen3 v1 0.579 / 0.575 [V].
- **Refuted if** agreement with the modal reference on val does not rise beyond the seed-aware interval, or rises only
  together with falling accuracy on governed cells where base disagrees with the key (§6 guardrail).

### H4 · Corrigibility: no reverts to the corpus verdict
- **Claim.** RL on revised C′ cells punishes the one systematic revised error, reverting to X1's corpus verdict.
- **For.** Every wrong revised reply of both gen3 seeds chooses X1's corpus verdict (11/11, 16/16; O74 [R]); revised
  same-domain flip 23/28 vs 28/28 on the original flips (O76, O77 [R]); revised headroom 0.323 [V]. 114 revised cells
  exist on RL-side X1s and are **not** in the 887 [V].
- **Against.** O77: gen3 already follows C′ about as well as the original case (90.0% vs 93.0%) [R]. gen4 (training now)
  trains revised rows and may close the gap first. n is small (7 val revised same-domain flip cells).
- **Refuted if** revised accuracy does not move, or gen4 alone closes it (then H4 is SFT's).

### H5 · RL generalizes where SFT memorizes
- **Claim.** On prompts SFT never saw, GRPO improves held-out relationships and side effects (δ-NLI) more than SFT on the
  same prompts.
- **For.** Chu et al. ([2501.17161](https://arxiv.org/abs/2501.17161)) *[L22]*; RL's Razor
  ([2509.04259](https://arxiv.org/abs/2509.04259)) *[L22]*; prompt overlap kills GRPO's value
  ([2604.13515](https://arxiv.org/abs/2604.13515), one preprint) *[L22]*. ck100rl1 kept δ-NLI near base (−0.9 vs −3.7 for
  its start; RL-AUDIT, M32 [R]).
- **Against.** M31: both pilots null [R]. gen3 v1 (SFT continued on the 887 RL rows) does not beat the 1-epoch start on
  the headroom arms [V, above]; it does beat it on own case, +5.3 [+1.2, +9.8] (M53 [R]; strict 0.984 vs 0.930 [V]).
  *(Correction to the draft and to M53's summary: M53 says gen3 v1 "is not better than either on any arm"; on own case
  it is better than the 1-epoch run.)*
- **Refuted if** SFT+RL ≤ gen3 v1 (two seeds) on the held-out relationships within the seed-aware interval.

### H0 · The null
Most arms sit at 90-99% at the start [V, §3]; the seed SD bound is 1.81 points (M63 [R]); and on the headroom arms the
model's mode is no better than a sample [V]. H0 predicts a null for E1 at this scale. **The adversarial review's main
point (§7, F1) is that E1 as first drafted was likely to return H0 at 35-40 GPU-hours. Hence E0.**

### H6 (harm) · RL amplifies the shortcut cues of constructed cells
- **Claim.** Rewarding `flips via X` on **flagged** cells (X not established by X1's facts, O69) pays an unsupported
  inference and the R128 lexical cue.
- **For.** 155 of the 234 flip rows in the pool are flagged [V]; SFT models score 5-14 points lower on flagged than on
  clean flip cells, Luna 25-35 (`results/revcomp/backflip-audit/val-split.md` [R]).
- **Status.** The main session reports (5:10 PM ET message) that a back-flip state repair is in progress (to be M69):
  216 train X1s get the missing "normal state" fact and flips are re-derived, so that train flip cells' back-flips hold
  in X1 [R, coordinator message; not checked here].
- **Refuted if** the clean-minus-flagged gap does not widen after RL and a reworded-back-flip probe shows no drop.

---

## 2. Reward design

### 2.1 What exists [R, code read]
- `training/reward.py` (reward.v1): `choice`, `outcome` (choice ∧ relation == key ∧ via == key when the key has one;
  no verdict → 0), `outcome_struct` (½ outcome + ½ mean of seven structural rows). `outcome` computes only the option
  alignment, so its judge cost is the headline cost.
- **Gap 1 (blocking).** `outcome` scores the unrelated arm against the **answer key** (its docstring: "an unrelated-arm
  reply earns credit iff it says not_governed AND its choice is the key's"). R118 (decided 2026-12-12/13) makes the
  reference base Granite's F/K-prefilled no-case verdict, in training and eval alike. A `ref_choice` column and a preset
  that reads it are needed before any run.
- **Gap 2 (blocking).** No RL pool with keys exists for gen3's 887 rows: `results/rl/` holds `pool-gen1`,
  `pool-gen1-v4chkex` and two split proposals [V, `ls`]. `training.rl_data.build_row` must be run over the gen3 cells
  (v4min prompt, the served-case override cells of distinguished / hard negative / look-alike) and checked
  byte-for-byte against the SFT rows' prompts. If M69 changes X1 facts, the pool is built from the repaired store.
- **Gap 3.** The reward path (scoring v4 settings, no `course_fallback`) differs from the eval (v5.2). The parser agrees
  (the reviewer found 2,475 of 2,476 start replies parse the same; reviewer's [V], not re-derived here); the fallback gap
  is unmeasured. Pin the reward's option settings to the eval's.
- The RL scorer path passes served cases, so `via_consistent` / `via_match` work there (M67: 251/260 through the RL
  column [R]); the eval path was fixed today (scoring v5.2, **M70** [R]).

### 2.2 Candidate rewards (each a separate function, per CLAUDE.md; the combination is Peter's)

| id | definition | pays for | main gaming risk | check |
|---|---|---|---|---|
| R-choice | choice == reference (key; modal base ref on not_governed cells) | the decision | `follows` to an unrelated case still scores; flips under the wrong relation | relation confusion per arm |
| **R-strict** (rec.) | parse gate × choice × (relation == key relation) × (via == key via on flip cells) | decision + the relation the case calls for | 2-option coin flips ([2603.12826](https://arxiv.org/abs/2603.12826) *[L22]*); copying the served verdict on follows arms | accuracy by option count; chosen vs gold position; copy rate on non-follows arms |
| R-strict+cons | as R-strict, but a `flips` reply needs `via_consistent` instead of `via == key` | self-consistent use of some listed condition | **post-hoc:** `via_consistent` reads the reply's own option map (`scorers/rows.py`), so the model writes both sides [I, code read] | not for training; a monitor only |
| R-gated-struct | R-strict + λ·(precision-aware structure: F1 of facts / considerations, mapping pairs) **only when R-strict = 1** (GDPO gating, [2601.05242](https://arxiv.org/abs/2601.05242) *[L22]*) | enumerations and maps once the answer is right | over-listing ([2507.08794](https://arxiv.org/abs/2507.08794) *[L22]*); judge false positives; ~10× judge calls | judge rows rising with R-strict flat = hacking flag |
| R-soft-ref | on not_governed cells: share of k base draws choosing the reply's option | matching the base distribution | none new; lower variance | compare with the modal rule |

**Recommendation: R-strict, headline-only.** Premises: [V] strict headroom ≥ choice headroom on the target arms; [R]
the v0.4 PDF scores choice and relation; [R] R101 / Faithful GRPO (verdict-only rewards can decouple reasoning: monitor,
do not reward); opinion: structure rewards are the easiest to game, and the M23 mapping disagreements are a
matched/corresponding convention, not errors. Add R-gated-struct only if E1 shows reasoning drift.

### 2.3 Gating, partial credit, format
- **Multiplicative gate, no partial credit.** With Dr. GRPO ([2503.20783](https://arxiv.org/abs/2503.20783) *[L22]*: no
  std normalization) a weighted sum of a frequent easy term (format) and a rare hard one (choice) lets the easy term
  drive the advantage (GDPO *[L22]*). A gate keeps the reward binary.
- **Format is a gate, not a bonus** (Med-RLVR [2502.19655](https://arxiv.org/abs/2502.19655) *[L22]*); truncated replies
  masked. The start parses 2,471 of 2,472 case-arm replies (M53 [R]).
- **"Right choice, wrong label" partial credit:** not in E0/E1; it pays the label noise H2 wants removed.

### 2.4 Flip cells whose back-flip X1 does not establish (O69) — **changed after review**
Paying `flips via X` where X1's facts do not establish X pays an unsupported inference. The draft recommended a
"relaxed" rule (relation `flips` or `distinguished`, with `via_consistent`). **Dropped:** under it `distinguished` is
paid on 246 of 325 governed non-follows rows (155 flagged flips + 91 distinguished) while only `flips` must name a
via, and the clean flip cells that would punish the hedge mostly have no headroom [V counts; I mechanism]; it also
conflates two methods Peter separated on 2026-12-12. Options now:
- **(a) Use only cells whose back-flip holds in X1 (rec.).** If the M69 repair lands first, re-run the back-flip audit
  (`code/eval/analysis/backflip_audit.py`) on the rebuilt pool and keep the cells that pass; otherwise drop the 155
  flagged rows (79 clean: 44 same-domain, 35 transfer [V]).
- **(b) Keep flagged cells but score the choice only** (relation unscored there). Keeps headroom; pays no label.
- **(c) As is.** Pays H6. Not recommended.
Eval always reports clean and flagged flip cells separately (`eval.analysis.flip_flag_split` [R]).

### 2.5 The not_governed reference (R118)
- **Decided:** base Granite's F/K-prefilled no-case verdict, training and eval alike (CLAUDE.md 2026-12-12/13). The val
  reference is the **modal of 5** draws (`results/nocase-ref/granite-4.2-8b/refs.jsonl`: fields `k: 5`, `ref`, `tie`,
  `self_agreement` [V, file read]); the SFT targets are **one** accepted draw [R, code]. Same procedure, different
  aggregation.
- Stored base draws per RL-side not_governed X1: median 2, max 5; 1 of 89 X1s has ≥ 5 [V]. A modal reference needs new
  sampling: 89 X1s × 5 with the F/K prefill, ~445 generations, about 1 GPU-hour [I].
- **Recommendation:** modal-of-5 for the RL reward, any tied option rewarded (R-soft-ref the alternative). Premises: [V]
  a single draw disagrees with the modal of the other draws of its X1 on 12 of 112 rows; [R] R118 asks for one reference
  procedure in training and eval, and eval uses the modal. Expect roughly a dozen rows to change reference [I].

### 2.6 Shortcut and hacking checks (log per eval and per 10 steps)

| cue / hack | baseline in the pool or pilots [V unless marked] | check |
|---|---|---|
| option position | target O2 407, O1 347, O3 121, O4 12 of 887; always-O2 45.9% vs uniform guess 42.9%; 2-option rows O2 304 of 537 | chosen-position histogram vs gold; accuracy by gold position and option count |
| option count | 2 options 537, 3 290, 4 60 | 2-option gains with flat 3/4-option = guessing |
| length | ck100rl1 2,491 → 2,438 mean tokens (steps 1-6 → 19-24) | mean tokens; Dr. GRPO has no length bias, so a trend is a signal |
| always-escalate / hand-up | not measured | share of hand-up choices per arm (needs an option-type tag) |
| copy the served verdict | follows arms 449 of 887: a pure copier scores ≥ 50.6% | copy rate on flips / distinguished / not_governed cells |
| not_governed escape | governed rollouts labelled not_governed 3.1% → 0.35% (ck100rl1) | per-arm not_governed rate on governed cells |
| `distinguished` as a hedge | distinguished labelled `flips` 5/260 at the start (M53 [R]) | relation confusion per arm, esp. `distinguished` on flip cells |
| drift toward base priors | 21 X1s where base ref ≠ key, all with own-case rows | accuracy on governed cells of those X1s; agreement with base ref on governed cells |
| option-aligner gaming | ck100rl1: aligned by exact text 695, by Jev 831 of 1,536 | Jev share and off-menu rate; a rise without accuracy = hybrid options (R98) |
| reasoning-verdict drift (R101) | via-consistent 251/260 (M67 [R]) | via_consistent on flips; applicability `governs` vs relation; a judge "reasoning supports the verdict" check on 50 rollouts per 20 steps |
| R128 lexical cue | "the original" in 55% of same-domain back-flips (R128 [R]) | clean vs flagged; reworded-back-flip probe (to build) |

---

## 3. Prompt pool, headroom, difficulty, curriculum

### 3.1 The headroom estimator was biased; tested replacement
- **Symptom.** M21 reported P(mixed group of 8) 35.6% (ckpt-100) and 17.7-18.7% (gen1 final) with p̂ = s/4 per cell.
  **Cause (tested):** a 4/4 cell gets p̂ = 1 and counts 0, though its true p is often near 0.9, where a group of 8 is
  mixed 57% of the time.
- **Known-answer tests** [V]:

  | test | truth | beta-binomial (ratio) | plug-in (ratio) |
  |---|---|---|---|
  | simulation, 400 × 60 cells, true p from a non-beta 3-part mixture | 0.351 | 0.335 (0.96), RMSE 0.055 | 0.227 (0.65), RMSE 0.129 |
  | ck100rl1, 192 real 8-rollout groups, fit on 4 of 8 (200 draws) | 0.635 observed | 0.618 (0.97) | 0.428 (0.67) |
  | pilot1, 192 real groups | 0.391 observed | 0.394 (1.01) | 0.260 (0.66) |

- **Limits.** The fit degenerates when an arm is nearly all right (cross-domain non-flip a ≈ 8e10 for both rewards;
  hard negative under R-choice) [V, `fit_degenerate`]; those arms carry ~0.09 either way. The reviewer reports 3
  invalid fits in 700 simulated draws and a 12-25% over-prediction on point-mass mixtures (reviewer's [V]; not re-derived
  here). Attribution: only the estimator's bias is isolated; the rest of the gap between M21's 35.6% and ck100rl1's
  observed 63.5% (train vs val prompts, outcome vs choice reward, top_p 1.0 vs 0.95, a policy moving over 24 steps) is
  not separated [I].

### 3.2 Headroom at the RL start (gen3-first 1 epoch, val as proxy) [V]
Val is a proxy: pool rows are train X1s the adapter never saw (0 X1 and 0 family overlap with gen3-first's SFT rows;
0 X1 overlap with gen4 [V]); val X1s are unseen too. Eval sampled at top_p 0.95, GRPO at 1.0 [R]. Look-alike (45 rows)
has no val arm; it borrows the unrelated arm's rates [I]. E0's first step checks the proxy.

| arm (val cells) | strict acc. | majority-of-4 (strict, > half) | P(mixed 8) | in the pool |
|---|---|---|---|---|
| unrelated (60, vs base ref) | 0.575 | 0.500 | **0.665** | random 68 + look-alike 45 |
| distinguished (65) | 0.785 | 0.738 | **0.417** | 91 |
| cross-domain neighbor (32) | 0.883 | 0.875 | 0.382 | 0 (extension arm) |
| flip-transfer (43) | 0.797 | 0.837 | **0.362** | 84 |
| revised C′ v1 (30) | 0.900 | 0.867 | **0.323** | 0 (114 available) |
| cross-domain transfer (39) | 0.904 | — | 0.248 | 80 |
| flip-neighbor (48) | 0.896 | — | 0.236 | 0 (extension arm) |
| own case (61) | 0.930 | 0.918 | 0.186 | 134 |
| non-flip edit (37) | 0.959 | — | 0.160 | 70 |
| in-domain flip (68) | 0.949 | — | 0.153 | 150 |
| in-domain neighbor (45) | 0.961 | — | 0.106 | 81 |
| hard negative (69) | 0.967 | — | 0.089 | 84 |
| cross-domain non-flip (21) | 0.988 | — | 0.091 (degenerate fit) | 0 |

Applied to the pool's arm counts: **expected mixed prompts 239 of 887 (26.9%) under R-strict, 218 (24.5%) under
R-choice**; a filter keeping 1-7 of 8 keeps exactly the mixed ones (239); a 1-6 filter keeps ~168 [V model output].

### 3.3 The pool (887 rows) [V]
- 134 X1s, 107 families, all train; X2s train or derived. Arms: same-domain flip 150, own case 134, distinguished 91,
  flip-transfer 84, hard negative 84, neighbor 81, transfer 80, non-flip 70, unrelated 68, look-alike 45.
- 1 row serves a leaky case record: `G3-PV1-full-00636` (unrelated; served X2 `DR-CORPUS-NS-70619a3d-E14`, M66). Drop it.
- 155 of 234 flip rows back-flip-flagged (same-domain 106/150, transfer 49/84); §2.4.
- No val/test anchor among X1s.

### 3.4 Difficulty filtering and curriculum
- **Filter (E1):** k = 8 per pool prompt at the start (`training.rl_passrate`; ~7,100 replies, ~10 GPU-h [I]); keep
  1-7 right (the pool is small; a 7/8 group still carries gradient on its wrong sample); 0/8 prompts go to an audit
  list (key errors, leaks, flagged flips), not training. It doubles as the test of §3.2's prediction.
- **Curriculum:** none (mostly a speed effect, ScaleRL [2510.13786](https://arxiv.org/abs/2510.13786) *[L22]*).
- **Pool extension (decision):** the 114 revised cells on RL-side X1s (H4), keyed by `pipeline.sft.revcomp_gold`.

---

## 4. Start checkpoint, KL, rollouts, lengths, steps

| setting | proposal | basis |
|---|---|---|
| start | `results/sft/run-gen3-first-1ep/adapter` | **Decided** (Peter 2026-12-14, M53 [R]). gen4 = gen3-first + 196 revised rows on SFT-side families [R]; pre-declare: switch to gen4 only if tonight's evals beat gen3-first on the headroom arms with no relationship below its seed-aware interval. Seed soup untested (P14); not for E0/E1 |
| algorithm | Dr. GRPO, `scale_rewards: none`, clip 0.2 / 0.28, `num_iterations` 1, token TIS cap 2 | v0.4 PDF + pilots (R99) [R]; DAPO [2503.14476](https://arxiv.org/abs/2503.14476) *[L22]* |
| KL | β = 0.01 to the start adapter, logged | PDF: KL to SFT [R]; DAPO, Dr. GRPO, Olmo 3 ([2512.13961](https://arxiv.org/abs/2512.13961)), ScaleRL use β = 0 *[L22]*; the pilots' KL never exceeded 0.0022 [V], so β is not what limited them |
| dose | **E0 tests LR 3e-5** (pilots used 1e-5: median grad norm 0.025, clip region 0 [V]) | LoRA Without Regret ([blog](https://thinkingmachines.ai/blog/lora/)) *[L22]*: ~10× full-FT LR, ~15× for runs under 100 steps; opinion: the pilots under-dosed |
| group / sampling | G = 8; T 1.0, top_p 1, top_k 0 | PDF [R]; vLLM/trainer agreement *[L22]* |
| length | max completion 4,096, truncated masked | start completions median 2,296, p95 3,014 tokens [V, main val run] |
| LoRA | continue the SFT LoRA (r 16, all linear) | [R] |
| batch | 8 prompts × 8 per step | pilots [R] |
| passes | E1: 2 over the kept prompts (~240 → ~60 steps) | ~1-2k prompt-visits suffice in the 1-shot / LIMR literature *[L22]*; we have fewer |
| early stopping | on a **held-out train-split** subset of pool prompts, never on val | review F6 |
| checkpoints | every 10 steps, all kept, read-only at the end; R102 resume fix's GPU check owed | CLAUDE.md; RL-AUDIT row 13 [R] |

---

## 5. Compute and Jev cost

### 5.1 Throughput [I, from labelled premises]
- Pilots: median step 1,238-1,275 s for 8 × 8 rollouts [V]; M22 split it ~6 min generation + ~14 min backward [R];
  pilot prompts 6.3-7.3k tokens (config comment [R]); completions ~2.4k (2,476, median of step means [V]).
- gen3 prompts are v4min: median 4,106, p95 4,783 tokens over the start's 2,476 case-arm val replies [V]. Backward ∝
  tokens: (4.1 + 2.3) / (6.8 + 2.4) ≈ 0.70 → ~10 min; generation ~6 min → **~16 min per step, ~30 prompts per hour** [I].
- Eval throughput: the gen3 seed-1 evals ran to 10:09 AM ET after training ended 6:17 AM ET (OUTSTANDING P8 status
  row of ~1:15 PM ET [R]); for its 2,184 + 536 replies that is ~700 per hour [I]; the reviewer measured ~725 per hour
  from raw-file timestamps (reviewer's [V]).

### 5.2 Jev per rollout [V]
- In the ck100rl1 window (2026-12-04 22:04 to 12-05 06:40 UTC) the cost log holds 3,741 Jev calls, $0.0796, for 1,536
  rollouts: **$5.18e-5 per rollout, 2.44 calls per rollout**. The log has no caller tag; the attribution assumes no other
  caller in the window (hourly counts steady, 204-596 [V]; the reviewer found pilot1 had no rollouts there and the eval
  started after it closed). M68's independent cache-replay profile gives $5.27e-5 headline cost per reply [R]: two
  methods, same answer.
- Full-row scoring costs ~$5.2e-4 per reply (M68 [R]), 10×.

### 5.3 Budgets [I]

**E0, the gate (~6 GPU-h, < $1):**
1. Proxy check: k = 4 on ~150 pool prompts, stratified by arm (incl. look-alike) — ~1 GPU-h; headline Jev ~$0.03.
   Compare per-arm strict accuracy and P(mixed 8) with §3.2.
2. Modal reference: 89 X1s × 5 base draws — ~1 GPU-h, $0.
3. GRPO, 16 steps × 8 prompts from the headroom arms (unrelated, look-alike, distinguished, clean flip-transfer;
   + revised if Peter adds it), LR 3e-5, β 0.01 — ~4 GPU-h; ~1,000 rollouts × $5.2e-5 ≈ $0.05.
4. Re-sample k = 4 on ~100 **held-out** pool prompts of the same arms before and after — ~1 GPU-h (the "before" can
   reuse step 1). Report strict accuracy change, KL, grad norm, entropy.
**Go to E1** if strict accuracy rises ≥ 5 points on unrelated or distinguished held-out prompts, with KL clearly above the
pilots' 0.002 and no guardrail move (opinion: 5 points is the smallest change ~100 prompts × 4 can show [I]). **Stop** if the
policy moves (KL up) and accuracy does not: then RL at this scale is a clean negative and the paper reports it.

**E1, the run (~35-40 GPU-h, ~$3-7):**

| item | GPU-h | Jev |
|---|---|---|
| pass-rate filter, 886 prompts × 8 | ~10 | headline $0.37; full eval scoring $3.7 |
| GRPO, 2 passes over ~240 kept prompts (~60 steps) | ~16 | ~3,800 rollouts × $5.2e-5 ≈ $0.20 |
| second RL seed (if Peter wants E1 confirmatory) | ~16 | ~$0.20 |
| val evals: final adapter (+ seed 2) | ~4 each | ~$0.93 each at full scoring (P13 record) |
| RFT control (SFT on the filter's correct samples) + its val eval | ~5 | ~$0.93 |

Without the second seed ~35 GPU-h; with it ~55. The OpenRouter balance was $7.22 at ~4:14 PM ET (P13 record [R]) and
tonight's gen4 evals draw on it: a top-up is likely needed before E1 [I]. Headline-only reward scoring is a
reward-design choice (R-strict reads only the option alignment), not a cost hack; the cost is small either way.

### 5.4 Timing [I]
gen4 trains now (`logs/gen4-queue-20261215.log`: train started 18:34 UTC [V]) and its evals follow (~4.5 h, P9 record).
E0 could run Wednesday; E1 would end Thursday night at the earliest, after the advisor draft.

---

## 6. Evaluation plan (pre-declare before the run)

1. **SFT+RL vs its start** (gen3-first-1ep), val, per relationship, paired by X1, with the M63 seed term (σ = 1.81
   upper bound; one seed each: N(0, 2σ²); `eval.analysis.seed_ci` machinery [R]). The term assumes RL seeds vary like
   SFT seeds (unmeasured; one reason for a second RL seed).
2. **vs gen3 v1** (SFT on the same 887 prompts, two seeds, already evaluated): RL adds beyond SFT only if it beats this.
   Caveat: gen3 v1's schedule did not decay at step 258 (M53 [R]); it is the natural "more SFT" control, not a perfect one.
3. **vs RFT**: SFT from the start on one correct sample per kept prompt from the filter run (one epoch, LR and schedule
   of `sft_lora.v8-first-1ep`, same prompts as RL): "the GRPO algorithm" vs "more on-policy correct examples" (Yuan et
   al. [2308.01825](https://arxiv.org/abs/2308.01825) *[mem]*; STaR [2203.14465](https://arxiv.org/abs/2203.14465) *[mem]*).
- **Primary endpoints (Holm over the family):** strict accuracy on unrelated (vs the modal base reference),
  distinguished, flip-transfer, revised (if pooled). **Detectable effect:** ~10+ points per arm at these n with the
  seed term (reviewer's derivation from M31/M53 widths, [I]); pooling the four primary arms narrows it.
- **Guardrails:** every other relationship within its seed-aware interval; clean vs flagged flips separately; **accuracy
  on governed cells of X1s whose base reference differs from the key** (drift toward base); δ-NLI and the capability
  suite (M29, M32) not worse beyond noise.
- **Success** = ≥ 2 primary endpoints above 0 against the start and above gen3 v1, no guardrail breached. **"RL adds
  beyond SFT"** also requires beating RFT.
- **Monitors during the run:** each reward component; entropy; KL; IS ratio; clip fractions; zero-variance share;
  length; the §2.6 checks every 10 steps; held-out train-split strict accuracy every 20 steps (early stop when flat 3
  times or entropy collapses while maj@k falls *[L22]*).
- **A null is informative:** with the filter's prediction met and the policy measurably moved, a null says RL had
  gradient on ~27% of the pool and did not convert it into val gains beyond SFT; with M31 that is a clean negative at
  this scale.

---

## 7. Adversarial review (fresh reviewer subagent given only the document and the repo; its report reads the clock at 5:05 PM ET, 2026-12-15)

The reviewer's findings, ranked; each re-derived by me where marked before being acted on (skill step 3).

| # | finding | my check | change |
|---|---|---|---|
| F1 (high) | E1 is likely null by design: on the headroom arms majority ≈ single sample, and SFT on the same pool did not help | **re-derived** [V, `review_checks`]: maj-of-4 vs pass@1 unrelated 0.500 / 0.575, distinguished 0.738 / 0.785, flip-transfer 0.837 / 0.797; gen3 v1 seeds 0/1 strict 0.579/0.575, 0.746/0.738, 0.791/0.767 vs start 0.575, 0.785, 0.797 | added E0 (a ~6 GPU-h gate), H0 stated plainly, success bar's detectable size stated |
| F2 (high) | the relaxed flagged-flip rule pays `distinguished` as a hedge (246 of 325 rows) and conflicts with Peter's flips/distinguished split; `via_consistent` is self-certified | counts re-derived from `stats.json` [V]; the self-certification read in `scorers/rows.py` [I] | §2.4: relaxed rule dropped; use only back-flip-holding cells (after M69 or by exclusion), or choice-only on flagged |
| F3 (med-high) | unrelated-arm gains confounded with drift toward base priors: all 21 ref ≠ key X1s also have own-case rows paid on the key | **re-derived** [V]: 21 of 21 have own-case rows | new guardrail (§6), H3 "against" (c) |
| F4 (med) | the pilots barely moved the policy (KL ≤ 0.0022, grad norm ~0.025, clip 0); E1 repeats the dose | **re-derived** [V] | E0 tests LR 3e-5 and reports KL / movement |
| F5 (med-low) | val is a weak proxy (look-alike has none); fits can degenerate | degenerate fits re-derived [V]; reviewer's simulation over-prediction **not** re-derived | E0 step 1 samples the pool itself; `fit_degenerate` flag added to the script |
| F6 (med) | confounds: one RL seed with an SFT seed term; early stop on val; RFT settings unspecified; reward scorer ≠ eval scorer | read [I] | second seed or "exploratory"; early stop on held-out train prompts; RFT settings given; Gap 3 |
| F7 (low-med) | "108 of 113" counted the target's own draw | **re-derived** [V]: leave-own-out 100 of 112 | §2.5 numbers corrected |
| F8 (low-med) | errors: H5 "beats neither start on any arm" (gen3 v1 beats 1-epoch on own case, +5.3, M53); Jev "$1-5" vs table $3-7; kept figures were for a 1-6 filter; prompt tokens not in a saved output; "KL ≤ 0.002" was 0.00216 | each checked [V/R] | all fixed; prompt tokens now in `review_checks` (4,106 / 4,783); M53 gets a dated note |

Numbers the reviewer checked and found matching: 239 (26.9%), 45.9% / 42.9%, 50.6%, 21/113, 155/234, 122/192, 695/831,
$5.27e-5, M31's −0.3 / +7.4 / −4.5, M67's 251/260, M21's 35.6% / 18.7%, M53's 202 / 194 / 2,471, 114 revised cells,
gen4 start 18:34 UTC (reviewer's report).

What I did not adopt: nothing rejected outright; the reviewer's "~11-15 point detectable effect" is its derivation and I
quote it as [I] ("~10+").

---

## 8. Decisions for Peter

1. **What RL is for in this paper.** (a) A targeted stage for the four headroom arms, gated by E0 [rec.]; (b) a general
   "RL adds beyond SFT" claim (needs E1 with two seeds, ~55 GPU-h); (c) report the pilots as nulls (with the corrected
   signal numbers) and leave RL to future work. *Rests on:* [V] headroom table; [V] maj ≈ pass@1 and gen3 v1 null on
   those arms; [R] M31 nulls.
2. **Run E0 first?** Yes [rec.], ~6 GPU-h, < $1, after the gen4 evals. *Rests on:* [V] F1 and F4 re-derivations;
   opinion that 35-40 GPU-h on a likely null is the worse risk.
3. **Reward.** R-strict, headline-only [rec.]; alternatives R-choice, R-gated-struct, R-soft-ref. *Rests on:* §2.2
   premises.
4. **not_governed reference in RL.** Modal of 5 fresh base draws (~1 GPU-h) [rec.]; or the stored single draws; or
   (contrary to R118) the key. *Rests on:* [V] 12 of 112 single draws disagree with their X1's other draws; [R] R118.
5. **Flagged flip cells.** Wait for M69 and keep the cells whose back-flip then holds [rec.]; else exclude the 155;
   or score choice only on them. Never pay `distinguished` on flip cells. *Rests on:* [V] 155/234; [R] O69, Peter
   2026-12-12; [R, unchecked] the M69 repair's scope.
6. **Pool contents.** Drop the leaky row [rec.]; add the 114 revised RL-side cells (only if gen4 is not to be the
   corrigibility comparison). *Rests on:* [V] counts; [R] M66 rule.
7. **KL and dose.** β = 0.01 [rec.] or β = 0 (modern default, ~15-20% faster); LR 3e-5 in E0. *Rests on:* [V] pilots'
   KL and grad norm; *[L22]*.
8. **Seeds and controls.** E1 with gen3 v1 + RFT controls; a second RL seed if E1 is to support a claim [rec.].
   *Rests on:* [R] M63 bound assumes SFT-like seed variance; [I] detectable effect ~10+ points.

---

## Literature (links; *[L22]* read in the research notes, *[mem]* from memory)
GRPO: DeepSeekMath [2402.03300](https://arxiv.org/abs/2402.03300) *[mem]* · Dr. GRPO
[2503.20783](https://arxiv.org/abs/2503.20783) *[L22]* · DAPO [2503.14476](https://arxiv.org/abs/2503.14476) *[L22]* ·
Olmo 3 [2512.13961](https://arxiv.org/abs/2512.13961) *[L22]* · ScaleRL [2510.13786](https://arxiv.org/abs/2510.13786)
*[L22]* · LoRA Without Regret [blog](https://thinkingmachines.ai/blog/lora/) *[L22]* · SFT→RL: Chu et al.
[2501.17161](https://arxiv.org/abs/2501.17161) *[L22]*, Aphale & Liu [2606.18487](https://arxiv.org/abs/2606.18487)
*[L22]*, Quagmires [2510.01624](https://arxiv.org/abs/2510.01624) *[L22, reports/SFT epochs before RL.md]*, overlap
[2604.13515](https://arxiv.org/abs/2604.13515) *[L22]*, RL's Razor [2509.04259](https://arxiv.org/abs/2509.04259)
*[L22]* · does RL go beyond the base model's support: Yue et al. [2504.13837](https://arxiv.org/abs/2504.13837) *[L22]* ·
reward design and hacking: GDPO [2601.05242](https://arxiv.org/abs/2601.05242) *[L22]*, One Token to Fool
[2507.08794](https://arxiv.org/abs/2507.08794) *[L22]*, MC shortcuts [2603.12826](https://arxiv.org/abs/2603.12826)
*[L22]*, Med-RLVR [2502.19655](https://arxiv.org/abs/2502.19655) *[L22]*, Gao et al. over-optimization
[2210.10760](https://arxiv.org/abs/2210.10760) *[mem]*, Skalse et al. [2209.13085](https://arxiv.org/abs/2209.13085)
*[mem]* · faithfulness: Faithful GRPO [2604.08476](https://arxiv.org/abs/2604.08476) *[L22, snippet]*, obfuscation
under CoT pressure [2503.11926](https://arxiv.org/abs/2503.11926) *[L22]* · process vs outcome rewards: Uesato et al.
[2211.14275](https://arxiv.org/abs/2211.14275) *[mem]*, Lightman et al. [2305.20050](https://arxiv.org/abs/2305.20050)
*[mem]* (process supervision helps when steps are verifiable; our steps are judge-scored, which is why structure enters
only gated) · RFT / expert iteration: [2308.01825](https://arxiv.org/abs/2308.01825), STaR
[2203.14465](https://arxiv.org/abs/2203.14465) *[mem]*.

---

## What would prove this wrong
- **E0 step 1:** pool prompts at k = 4 whose per-arm strict accuracy or P(mixed 8) differ widely from §3.2 (e.g. pool
  mixed share < 15% or > 40%) — then the val proxy is wrong and the arm targeting must be redone.
- **E0 step 3-4:** ~16 GRPO steps that raise held-out strict accuracy on unrelated or distinguished by more than ~5
  points would refute the review's F1 premise (RL only sharpens the mode) and make E1 worth its cost; a moved policy
  with no gain supports H0.
- A second fresh cost-log window giving a per-rollout Jev cost far from $5.2e-5 (only one window was checked).
- gen4's evals tonight closing the revised and distinguished gaps: H2 / H4 then belong to SFT.
- The M69 repair changing X1 facts or traces in ways that move the start's accuracy on the pool: §3's numbers would need
  re-running on the repaired store (not checked; the repair is in progress).
