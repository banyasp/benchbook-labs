# 28 · SFT data ordering, recency, and branching from a shared checkpoint (2026-12-07)

*Provenance: Claude (Opus 5.5), written 2026-12-07 at the request of Claude's lead session. Peter asked whether putting
the RL-reserved 30% of scenario families **last** in the SFT-only arm (instead of spreading them evenly through the
epoch) biases that arm through recency, forgetting of the first 70%, or ordering effects, and what best practice is.
This note builds on note 27 (`27-sft-rl-data-overlap-2026-12-07.md`, cited [N27§n]), which already proposed WSD, the
pre-decay branch point S70, and an extra shuffled SFT-100 run (A′). Note 24 §2.2 already reviewed curriculum vs
random order ("second-order; shuffle uniformly"). Neither is repeated here except where this note adds something.*

**Labels.**
- **[verified: URL]**: I read the passage in the primary source today: the arXiv abstract or HTML page through the
  fetch tool, or the PDF text through pdftotext. The fetch tool returns a small-model summary with short verbatim
  fragments, so numbers read that way carry a small transcription risk.
- **[snippet]**: known only from a search-result summary.
- **[unverified]**: from memory, not checked today.
- **Measured** means a number from our own runs or data. **Inferred** means my reasoning.
- **Claude-read** marks the numbers in §4.1. I produced them today with an unsaved, read-only query; the script is in
  the appendix. Per the measurements rule, they need an M-entry before anyone relies on them. I did not write one,
  because this task allows editing only this file.
- No GPU job, Bedrock or OpenRouter call was made. No file other than this one was changed.

**Names used below** (same as [N27§4]):
- **S70**: the WSD run's pre-decay checkpoint at the 70% boundary.
- **A**: SFT-only. S70, then SFT on the 30% families, with the decay inside that block.
- **B**: S70, then GRPO on the 30% families' prompts.
- **A′**: one WSD run over all 100% of rows, shuffled, with the same step count and the same LR at every step as A.

---

## Executive summary

1. **A vs B is order-matched by construction.** Both arms share S70 and then train only on the 30% families. A's
   forgetting of the first 70% is part of what "spend the last 30% on SFT" does, not a confound. The ordering question
   matters only when A stands in for "SFT on 100%". That is the practitioner's default (A′) and the comparison a reader
   will assume.
2. **The evidence on large ordering effects comes from blocks that differ in distribution.** Sequential SFT of math
   and code and then general data cut LLaMA-7B GSM8K from 47.5 (mixed) to 31.4. Under a strong shift, continual
   pretraining loses up to 1.4 nats of loss on old data without replay. Under a weak shift, 1% replay already
   "significantly reduces forgetting". **Our two blocks are random family draws from one distribution, so the expected
   effect on val families, which are disjoint from both blocks, is about zero.** What remains is the finite-sample
   imbalance between the blocks, amplified by recency and by the LR decay (inferred, §1-2).
3. **Recency and forgetting of individual training rows within one pass are real**: probe-level recency, power-law
   forgetting of facts, and early examples forgotten by the end of training. They concern memorization of specific
   rows, not generalization to unseen families. Our metrics are on val families.
4. **The decay phase is where the order bites.** The data seen during the anneal has outsized influence: MiniCPM puts
   SFT data in the decay (GSM8K 27.7 → 42.3); Llama 3 judges new data by annealing on it; domain upsampling in the
   final 10-20% gives up to +8 GSM8K. In A, with WSD, **the whole decay (~55 of 276 steps at 20%) falls inside the
   30% block** (§2, inferred).
5. **Our current split is not stratified, and the 30% block differs in ways that recency would amplify** (Claude-read,
   §4.1):
   - **Domain.** Intel-oversight is 23.2% of 70%-block rows but 12.6% of 30%-block rows. Use-of-force is 8.2% vs 15.6%.
   - **Gold option position.** LIVE-O3 is 15.4% vs 9.9%: a position cue that the end of training would push away from.
   - **Relationship.** Transfer_flip is 13.6% vs 10.7%. It is our weakest relationship.

   **Free fix:** re-draw the split stratified by domain and relationship mix, and check gold-position balance, before
   training.
6. **None of the SFT-vs-RL papers I checked discusses data order.** They branch both arms from one shared checkpoint
   and train each arm only on its own data: Chu et al., RL's Razor, Retaining by Doing. That is our design. The
   ordering controls in the literature come from pretraining: WSD branch points, OLMo 2 annealing three times with
   different data orders and averaging, Llama 3's 30% new / 70% default anneal mix, and replay.
7. **The cleanest option is (i), the current plan, on a stratified split, plus (ii) A′ as a pre-registered order
   check.** Replay (iii) and a mixed-data decay (iv) break equal data or force B to change too. Hold them in reserve
   for the case where A and A′ differ. Implementation trap: **the HF Trainer reshuffles the whole dataset by
   default.** A 70 → 30 run needs `train_sampling_strategy: sequential` on a file pre-shuffled within each block (§3.1).
8. **Minimum extra runs to rule out ordering: A′ × 2 seeds plus a second A seed** (~12 GPU-h of SFT, already inside
   note 27's budget). Add a free train-row probe on existing checkpoints (~8 min each) and a teacher-forced val-loss
   screen before any behavioral eval. **Decision rule:** ordering is ruled out if A − A′ lies inside the seed spread
   and inside a pre-set margin (§4).

---

## 1. Evidence on data order in fine-tuning

### 1.1 Order between blocks that differ in distribution (large effects)

| Source | Setting | Effect of block order | Fix and its size |
|---|---|---|---|
| Dong et al. 2023/24, *How abilities in LLMs are affected by SFT data composition* | LLaMA 7B/13B full SFT. Specialized data (math, code), then general data (ShareGPT), vs mixed | 7B GSM8K: mixed 47.53; sequential 31.39 (−16.1); mixed-sequential 32.60. 13B: 50.94 → 39.12 (−11.8). HumanEval and MT-Bench are roughly flat. Quote: "sequentially learning multiple skills risks catastrophic forgetting." | **DMT:** stage 2 mixes general data with a fraction k of the specialized data. With k = 1/256, 7B GSM8K is 41.92 and 13B is 46.47; the authors also sweep k from 1 to 1/32. [verified: https://arxiv.org/html/2310.05492v4 §3.5, Table 1] |
| Ibrahim et al. 2024, *Simple and scalable strategies to continually pre-train LLMs* | 405M and 10B models, continual pretraining | Weak shift (Pile → SlimPajama): Pile loss 2.17 → 2.44 without replay. Strong shift (Pile → German): 3.56 without replay. Re-warming the LR raises loss even with no shift. | Weak shift: 1% replay "significantly reduces forgetting"; 5% gives 2.23. Strong shift: 25% replay gives 2.33. Replay of 1-10% barely hurts adaptation; 50% does. They propose infinite (constant-then-decay) schedules. [verified: https://arxiv.org/html/2403.08763 §5-7] |
| 2510.14865 (authors not checked), *Midtraining bridges pretraining and posttraining distributions* | Timing of specialized data | Timing and mixture weight "interact strongly": late introduction needs lower weights. The gains are largest for domains far from general data. | No number in the abstract. [verified: https://arxiv.org/abs/2510.14865] |

**Reading (inferred).** Every large effect above needs the blocks to differ in kind: a different skill, language or
domain. Our 70% and 30% blocks come from one random draw of families from the same pool of relationships and domains.
The between-block "shift" is sampling noise plus the imbalances in §4.1, not a task change.

### 1.2 Recency and forgetting within one pass, on the same distribution (real, but about memorization)

- **Early examples are forgotten by the end of training.** Jagielski et al. (ICLR 2023): "examples which appeared
  early in training are forgotten by the end". Privacy attacks succeed less on early examples "at the expense of
  examples seen later". Nondeterminism is the proposed cause: "deterministically trained models do not forget."
  [verified: https://arxiv.org/abs/2207.00099]
- **Facts learned once decay as a power law in later steps.** Chang et al. 2024: "power-law relationship between
  training steps and forgetting". Duplicated data forgets faster; larger batches forget less. [verified:
  https://arxiv.org/abs/2406.11813]
- **Models encode training-order recency linearly.** Llama-3.2-1B was fine-tuned on six sequential entity datasets
  (full fine-tuning at 5e-5, and LoRA r = 128 on Llama-3.1-8B).
  - Probes tell D1 from D6 at > 90%.
  - The signal survives one-epoch stages with unique samples.
  - After 30 extra epochs of shuffled, mixed training it falls only to ~63%, against 50% chance.
  - The authors "cannot claim that models use this signal during standard inference". No behavioral recency effect
    is shown. [verified: https://arxiv.org/html/2509.14223v2]

**Reading (inferred).** At the end of A, the 70%-block rows will have higher teacher-forced loss than the 30%-block
rows, and the adapter will "remember" the 30% families better. That is a statement about **training families**. Our
primary metrics are on **val families**, which neither block contains. Recency in A therefore biases val results only
through what the 30% block over- or under-represents (§4.1). The train-row probe in §4.2 measures the within-run
forgetting directly at almost no cost.

### 1.3 Size of ordinary data-order noise (the yardstick)

- **Dodge et al. 2020 (BERT fine-tuning, hundreds of seeds).** Data order and weight initialization "contribute
  comparably to the variance of out-of-sample performance".
  - Expected standard deviation of validation performance across data-order seeds: MRPC .059, RTE .067, CoLA .095, SST
    .0024 (Table 3). These include runs that diverged on the small sets.
  - The small sets have 2.5-8.5k training rows; SST has ~67k [sizes unverified, standard GLUE].

  [verified: https://arxiv.org/abs/2002.06305, Table 3 read from the PDF text]
- **Ours (measured, M19).** Two seeds of the same one-epoch LoRA config (the seed changes both data order and LoRA
  init) differed by 0.00091 in val loss on the q1 subset.
  - **Behavioral seed variance of our SFT has never been measured.** It is the missing yardstick for any order claim.
- **Reading (inferred).** At ~2.2k rows, a fresh shuffle is itself a noticeable source of variance. Any claim that "the
  70 → 30 order changed X" has to beat the spread between two ordinary shuffles. One A against one A′ cannot settle
  it.

### 1.4 Curriculum vs random

- Note 24 §2.2 covers it: small, inconsistent effects in SFT; ScaleRL finds curriculum mostly changes speed in RL.
- Nothing new here, except that our block order is not a curriculum: the blocks do not differ in difficulty by design.
  Check that after the stratified re-draw by comparing the S70 pass rate on both blocks, which the k = 8 filter sweep
  already computes for the 30% block.

## 2. How shared-checkpoint comparisons and annealing practice handle order

### 2.1 SFT-vs-RL papers branch from one checkpoint and do not discuss order

| Paper | Branch design | Order or replay controls |
|---|---|---|
| Chu et al., *SFT memorizes, RL generalizes* | "we initialize the model with SFT before running RL". RL and further SFT share "their shared initial checkpoint (marked as Init)" | None in the visible text [verified: https://arxiv.org/html/2501.17161] |
| Shenfeld et al., *RL's Razor* | Same base model, "the same set of prompts" for each new task. SFT sweeps LR, constant vs cosine, 1-2 epochs and batch; RL sweeps LR | No order or replay discussion. Comparison at matched new-task accuracy on a Pareto frontier ("within 2 accuracy points of the Pareto frontier") [verified: https://arxiv.org/html/2509.04259] |
| Chen et al., *Retaining by Doing* | Same instruct model and prompts; SFT, Self-SFT and GRPO; cosine, 2 epochs | "does not discuss … shuffling, data ordering, or mixing in previous … data" [verified: https://arxiv.org/html/2510.18874] |
| Quagmires; 2604.06628; 2611.14912 | SFT then RL, or matched-budget SFT vs RL | Order not mentioned in the abstracts. 2604.06628 adds that cross-domain performance can "dip before recovering", so short runs underestimate SFT [verified: https://arxiv.org/abs/2604.06628]; 2611.14912: SFT matched to RL's rollout budget "generalize[s] as well as RL" [verified: https://arxiv.org/abs/2611.14912] |

**Reading (inferred).** The convention is: one shared checkpoint, then each arm trains only on its own data, with no
replay of the earlier data. Our A vs B follows it exactly. The papers do not need to discuss order because nothing in
them claims to equal "training on everything in one shuffled pass". Ours would claim that only if A is presented as
"SFT-100". RL's Razor's habit of **comparing at matched target performance across a small hyperparameter sweep** is
the stronger control for "A's LR was too high or too low". Order is a lesser concern than that.

### 2.2 Pretraining practice: branch before decay, and control what the decay sees

- **WSD branch points.**
  - MiniCPM: "we can reuse the model before decay and continue training with the previous high learning rate"; a
    decay of ~10% of tokens is enough. [verified: https://arxiv.org/html/2404.06395 §4]
  - Hägele et al.: constant LR plus cooldown matches cosine; gains plateau at ~20% cooldown; 1-sqrt decay beats
    linear. "A cooldown can also be initiated retrospectively from a checkpoint", and "the data mixture can be changed"
    in the cooldown. SWA "reduces the gap" but does not match a cooldown. [verified: https://arxiv.org/html/2405.18392]
  - Wen et al. ("river valley"): the stable phase moves along the valley; the decay removes oscillation and reveals
    progress. WSD-S reuses decayed checkpoints along one branch. [verified: https://arxiv.org/abs/2410.05192]
- **Decay data has outsized influence. This is the order effect that matters.**
  - MiniCPM moved SFT-style data into the decay phase. 2.4B: C-Eval 40.0 → 52.6, GSM8K 27.7 → 42.3, MMLU 44.6 → 50.9.
    1.2B: GSM8K fell 34.2 → 31.8. The SFT budgets also differed, so attribution is partial. [verified: same URL,
    Table 1]
  - Domain upsampling in the final 10-20% of training: up to +6.90 MMLU, +8.26 GSM8K, +6.17 HumanEval at 7B / 1T
    tokens. The authors also use the final phase to measure each dataset's utility. [verified:
    https://arxiv.org/abs/2406.03476]
  - Llama 3 evaluates new data by annealing with "30% weight to the new dataset and the remaining 70% weight to the
    default data mix". The final anneal upsamples high-quality data, and checkpoints are averaged during the anneal.
    Annealing raised the 8B's GSM8K and MATH validation scores by 24.0% and 6.4%. [verified:
    https://arxiv.org/html/2407.21783 §3.1.3, §3.4.3]
- **Averaging out data order.** OLMo 2 anneals 7B "three separate times … with different randomized data orders" and
  averages ("souping") the results. Averaging same-mixture, different-order runs "consistently improves over
  individual checkpoints". [verified: https://arxiv.org/html/2501.00656]

**Reading (inferred).**
- Large labs treat (a) the pre-decay checkpoint as the reusable branch point, which is note 27's S70.
- They treat (b) **what the decay sees** as a deliberate design choice, usually a mixture that keeps a large share of
  the default data (70% in Llama 3).
- In A, the decay sees only 30%-block rows. That is the one place our block order departs from practice.
- **But B's last training is also on the 30% block.** A vs B stays matched. Only A vs A′ ("is A a fair SFT-100?")
  is exposed.

## 3. Options to neutralize ordering, and their costs

### 3.1 Implementation facts that decide the options (measured from the code on the box)

- **The current SFT code would silently undo the block order.** `training.sft_lora` passes a `datasets.Dataset` to
  TRL's `SFTTrainer`. In transformers 5.16.1, `Trainer._get_train_sampler` returns `RandomSampler` unless
  `train_sampling_strategy` is `"sequential"` or `"group_by_length"`. The default is `"random"`
  (`.venv/.../transformers/trainer.py` ~l.1022-1057; `training_args.py` ~l.631, 1355).
- **The simplest correct build of A is one run:**
  - Write the file as shuffle₁(70% rows) followed by shuffle₂(30% rows), each with a recorded seed.
  - Set `train_sampling_strategy: sequential`.
  - Use one WSD schedule over the total steps (`lr_scheduler_type: warmup_stable_decay`, with `num_decay_steps` set
    through `lr_scheduler_kwargs`).
  - S70 is then simply the checkpoint at the boundary step. A is the same run continued, so there is no
    resume-with-a-new-dataset problem. The file is the data-order log.
- **Align the boundary to the effective batch.** 1,613 rows / 8 = 201.6, so one optimizer step would mix both blocks.
  Drop or duplicate ≤ 7 rows (log which) so that the 70% block is a multiple of 8. Add a `save_steps` hit or a
  callback at exactly that step: `save_steps: 50` will not land on step 201.
- **Where the decay falls.** ~2,210 rows / 8 ≈ 276 steps; the 30% block is ~75 steps. A 20% decay (~55 steps) or a
  10% decay (~28 steps) lies entirely inside the 30% block. The proportions hold if gen2 adopts M19's lr 4e-4 /
  batch 4.

### 3.2 The options

| Option | What it is | Equal data? | Effect on A vs B | Effect on A vs SFT-100 | Cost | Verdict |
|---|---|---|---|---|---|---|
| **(i) Current plan** | A = S70 → fresh shuffle of the 30% rows → decay inside that block | Yes, row for row with B's families | **Cleanest.** Identical history before the branch; identical families after it | A is a block-ordered SFT-100. Its anneal sees only the 30% block | 0 | **Keep as the primary SFT arm,** on a stratified split |
| **(ii) A′ = shuffled 100%, WSD** | Same steps, same LR at every step, rows shuffled across both blocks | Yes | None. A′ is a second SFT comparator for B (the practitioner's default) | **Measures the order effect directly:** A − A′ is order alone | ~4 GPU-h per seed plus eval | **Add, with 2 seeds and a pre-set rule (§4)** |
| (iii) Replay a share of the 70% in the last block | e.g. 5-25% of the 30%-block batches come from 70% rows (DMT; Ibrahim) | **No.** A sees extra 70% rows, or repeats them (M16: second exposures mostly refit training rows). Matching would need B to replay too (SFT loss mixed into GRPO, which changes the algorithm, or RL on 70% prompts, which brings back the overlap of R100) | Breaks the match unless B changes | Moves A toward A′ | ~0 extra GPU-h; a design change in B | **Reserve.** Use it only if (ii) shows a real gap, and then as an extra A-variant, not a replacement |
| (iv) Decay over mixed data | A: stable over 70% → stable over 30% → decay on a mixture (e.g. Llama 3's 30/70) | **No** if the decay re-uses rows. Yes only if a slice of the 70% rows is held back from S70 for the decay, but then B never sees that slice | Unmatched either way. Putting the same mixed SFT decay after both arms would mean SFT after RL, which can undo RL's effects | Removes the anneal-on-30% asymmetry | ~0.5 GPU-h | **Reject for the main comparison.** A′ already supplies "decay over mixed data" |
| (v) Soup over orders (OLMo 2) | Average 2-3 A runs that differ only in the order within blocks | Yes | Not applicable to B | Averages out within-block order, not block order | Extra runs; LoRA adapters must share the init seed to be averaged meaningfully [inferred] | Not worth it at our scale |
| (vi) Use A′ as the only SFT arm | Drop A; compare B with shuffled SFT-100 | Yes | B (30% last) vs A′ (spread) is order-**un**matched | — | saves one run | Weaker than (i) + (ii). Report it as a secondary contrast, not the primary one |

**Cleanest for a fair SFT vs SFT+RL comparison at equal data: (i), with (ii) beside it.**
- The primary contrast, A vs B, varies only the algorithm used on the same 30% families after the same S70.
- A vs A′ shows whether A is a fair stand-in for SFT-100.
- B vs A′ is the comparison a reader expects. If A ≈ A′, the two SFT baselines agree and the conclusion does not
  depend on order. If they disagree, report B against both and say which question each answers.

## 4. Recommendation for the 3-week plan

### 4.1 Before training: stratify the split (free; Claude-read numbers below)

The current proposal (`results/rl/split-proposal-v1/split.json`, seed 20261203, 246 vs 105 families) is a plain
random shuffle of families. Shares of gen1 SFT rows (`results/sft/gen1/sft.jsonl`, 2,210 rows) by block:

| Dimension | 70% block (1,613 rows) | 30% block (597 rows) |
|---|---|---|
| relation follows / flips / not_governed | 54.5 / 35.9 / 9.6 | 54.8 / 35.3 / 9.9 |
| arm transfer_flip | 13.6 | 10.7 |
| arm same_domain_flip | 22.3 | 24.6 |
| arm transfer | 12.2 | 10.2 |
| domain intel-oversight | **23.2** | **12.6** |
| domain use-of-force-policy | **8.2** | **15.6** |
| domain intel-analysis | 18.1 | 24.5 |
| domain personnel security adjudication | 6.4 | 3.0 |
| gold option LIVE-O3 | **15.4** | **9.9** |
| gold option LIVE-O2 | 45.5 | 49.9 |

- Relations are balanced. Domains and gold position are not.
- **Gold position is a shortcut cue (CLAUDE.md).** In A, the anneal on the 30% block would push slightly away from
  third-listed golds. In B, the reward would do the same.
- Val has 82 eligible X1s: intel-oversight 16, use-of-force 10. That is too few to detect per-domain tilts, so prevent
  them instead of measuring them.
- **Action:** re-run `training.sft_rl_split` stratified by domain, with relationship mix and the gold-position share
  checked. This is a change to that script, which I did not make. Then record the block table as an M-entry.

### 4.2 Minimum extra runs to rule ordering out

| Run | Purpose | GPU-h | Already in note 27's budget? |
|---|---|---|---|
| A seed 0 (S70 is its boundary checkpoint) | Primary SFT arm; B branches from its S70 | ~4 | yes |
| A seed 1 (new within-block shuffles) | **Seed spread for order-matched SFT** | ~4 | yes (A × 3) |
| A′ seeds 0 and 1 | Order effect, and the seed spread for shuffled SFT | ~8 | yes (A′ × 2) |
| Train-row probe | Teacher-forced loss on a fixed 150 + 150 rows (70% block / 30% block) at every saved checkpoint of A and A′ | ~8 min per checkpoint (measured: a 296-row val-loss pass took ~8 min in M16) | no; add ~3-4 h |
| Val loss per relationship and domain | First screen: teacher-forced, no generation | in-run (eval every 50 steps), plus one pass at the end | already logged |
| Behavioral full-val eval of A s0, A s1, A′ s0, A′ s1 | The decision metric | ~6.5 h each (N27 §5) | partly (N27 budgets ~8 models) |

**The minimum beyond the core arms is three SFT runs (A s1, A′ s0, A′ s1), ~12 GPU-h,** plus their evals. Note 27's
~200 GPU-h plan already contains them. The only new item is the cheap probe. If time is very short, drop to A′ s0 only
and run the second A′ seed only if A s0 and A′ s0 differ by more than the margin.

**Pre-registered decision rule. Fix it before the runs.**
1. **Screen.** Compare final val loss, overall and per relationship, of A and A′.
   - If |A − A′| is no larger than the spread within A seeds and within A′ seeds (M19's seed gap was 0.0009 on a
     subset), call the order effect on loss null.
2. **Decide.** Compute per-relationship val outcome accuracy, A vs A′, with a family-clustered paired bootstrap on
   identical cells.
   - Ordering is **ruled out** if, for every relationship, the 95% CI of A − A′ lies inside ±δ.
   - δ = half the smallest A-vs-B gap we would report as meaningful. I suggest 3 points pooled over relationships and
     5 points per relationship, since per-relationship val CIs are ±8 or so (note 24, M28).
   - Ordering is also ruled out if A − A′ lies within the A-seed spread.
3. **If it is not ruled out:**
   - Report B against both A and A′.
   - Add one (iii) variant: A with ~5% replay of 70% rows in the last block, at a weak-shift dose (Ibrahim).
   - Read the train-row probe and the §4.1 table to see which dimension tilted.

**What the probe will show (inferred).**
- In A, the 70%-row loss rises slightly after the boundary and the 30%-row loss drops faster; in A′ the two curves move
  together.
- That is expected (§1.2) and is not by itself a problem. It becomes one only if val metrics also move.
- Log it as a measurement either way, because it is our first direct observation of within-run forgetting.

### 4.3 What not to spend on

- Curriculum or order sweeps beyond A vs A′ (note 24 §2.2).
- Souping (option v).
- A mixed-data decay arm (option iv).
- A compute-matched SFT arm (note 27 covers why).
- Behavioral evals on training families. They will show recency (A better on the 30% families), but they measure
  memorization, not the thesis.

### 4.4 Decisions for Peter

1. **Re-draw the family split stratified by domain** (and check relationship and gold-position balance) before gen2
   SFT. Recommended.
2. **Primary SFT arm A (block order) with A′ (shuffled) beside it,** and the decision rule above written down first.
   Recommended.
3. **Decay length** for WSD (10% or 20% of steps). Both fall inside the 30% block. 20% matches Hägele's plateau; 10%
   matches MiniCPM. The choice changes how much of A's anneal is 30%-only, not the matching with B.
4. Whether a reader-facing claim will be phrased as "SFT on all data" (then A′ is the reference) or as "the best use of
   the last 30%" (then A is the reference).

## Sources

Read today (abstract or HTML via the fetch tool, or PDF text):
- Dong et al., How Abilities in LLMs are Affected by SFT Data Composition: https://arxiv.org/html/2310.05492v4
- Ibrahim et al., Simple and Scalable Strategies to Continually Pre-train LLMs: https://arxiv.org/html/2403.08763
- Midtraining Bridges Pretraining and Posttraining Distributions: https://arxiv.org/abs/2510.14865
- Jagielski et al., Measuring Forgetting of Memorized Training Examples: https://arxiv.org/abs/2207.00099
- Chang et al., How Do LLMs Acquire Factual Knowledge During Pretraining?: https://arxiv.org/abs/2406.11813
- Fresh in Memory: Training-order recency is linearly encoded: https://arxiv.org/html/2509.14223v2
- Dodge et al., Fine-Tuning Pretrained LMs: Weight Initializations, Data Orders, and Early Stopping:
  https://arxiv.org/abs/2002.06305 (Table 3 from the PDF text)
- Chu et al., SFT Memorizes, RL Generalizes: https://arxiv.org/html/2501.17161
- Shenfeld et al., RL's Razor: https://arxiv.org/html/2509.04259
- Chen et al., Retaining by Doing: https://arxiv.org/html/2510.18874
- Rethinking Generalization in Reasoning SFT: https://arxiv.org/abs/2604.06628
- Rethinking "RL Generalizes, SFT Memorizes": The Role of SFT Data: https://arxiv.org/abs/2611.14912
- MiniCPM (WSD): https://arxiv.org/html/2404.06395
- Hägele et al., Scaling Laws and Compute-Optimal Training Beyond Fixed Training Durations:
  https://arxiv.org/html/2405.18392
- Wen et al., Understanding WSD Learning Rates: A River Valley Loss Landscape: https://arxiv.org/abs/2410.05192
- Blakeney et al., Does Your Data Spark Joy? Domain upsampling at the end of training: https://arxiv.org/abs/2406.03476
- Llama 3 Herd of Models: https://arxiv.org/html/2407.21783
- OLMo 2: https://arxiv.org/html/2501.00656

Known from search summaries only:
- Reassessing the Role of SFT (VLM; 2512.12690) [snippet]
- Good SFT Optimizes for SFT, Better SFT Prepares for RL (2602.01058) [snippet]

Internal:
- note 27, note 24 §2.2;
- M16 (val pass ~8 min; 554 steps over 2 epochs), M19 (seed gap 0.00091);
- `code/training/sft_lora.py`, `code/training/configs/sft_lora.v4-1epoch.yaml`, `code/training/sft_rl_split.py`;
- `results/rl/split-proposal-v1/`;
- transformers 5.16.1 `trainer.py` / `training_args.py` / `optimization.py` on the box.

## Appendix: the query behind §4.1 (read-only; Claude-read numbers, not yet an M-entry)

```python
# PYTHONPATH not needed; run from the repo root with .venv/bin/python
import json; from collections import Counter
rows = [json.loads(l) for l in open('results/sft/gen1/sft.jsonl')]
el = {r['id']: r for r in map(json.loads, open('data/datasets/pairs-v1/eligibility.jsonl'))}
part = json.load(open('results/rl/split-proposal-v1/split.json'))['families']
p = lambda r: part.get(el.get(r['x1'], {}).get('family'), '?')
for key in (lambda r: r['arm'], lambda r: r['relation'],
            lambda r: el.get(r['x1'], {}).get('domain'), lambda r: r['gold_choice']):
    c = Counter((p(r), key(r)) for r in rows)
    n = {s: sum(v for (a, _), v in c.items() if a == s) for s in ('sft', 'rl')}
    for k in sorted({b for _, b in c}, key=str):
        print(k, round(100 * c[('sft', k)] / n['sft'], 1), round(100 * c[('rl', k)] / n['rl'], 1))
```
