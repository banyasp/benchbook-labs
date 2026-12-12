# Choosing sub-task (arm) proportions in an SFT data mixture

*Researched 2026-12-12. Scope: how to set the shares of sub-task types in a few-thousand-row LoRA SFT mix. Sources
fetched this session are cited with links; items recalled but not re-fetched are marked [UNVERIFIED] and kept in Gaps.*

## 1. What the data-mixing literature finds, and what transfers from pretraining to SFT

### Takeaway
Pretraining mixture methods (DoReMi, Data Mixing Laws, RegMix) show that mixture weights matter a lot and can be
predicted from small proxy runs, but they target loss over huge corpora and need dozens to hundreds of proxy runs.
The multi-task results that do carry over to SFT are T5's: plain equal mixing does badly when tasks differ in size or
difficulty (small tasks overfit, large ones undertrain), and a middle ground between size-proportional and uniform
(temperature T=2, or a per-task cap K) works best.

### Cited Findings
**Pretraining mixtures (not SFT):**
- DoReMi (Xie et al., 2023): a 280M proxy model trained with Group DRO over domains sets the domain weights for an 8B
  model (30x larger). It improves average few-shot accuracy by 6.5 points over The Pile's default weights and reaches
  baseline accuracy in 2.6x fewer steps. On GLaM it matches weights tuned on downstream tasks without using
  downstream data. — [DoReMi, arXiv 2305.10429](https://arxiv.org/abs/2305.10429)
- Data Mixing Laws (Ye et al., 2024): performance is quantitatively predictable from mixture proportions. Fit on
  small runs and nested with step and size scaling laws, the optimized mixture for a 1B model on 100B RedPajama
  tokens matches a default-mixture run trained 48% more steps. It also predicts the "critical mixture proportion"
  that avoids catastrophic forgetting in continual pretraining. — [Data Mixing Laws, arXiv 2403.16952](https://arxiv.org/abs/2403.16952)
- RegMix (Liu et al., 2024): fits a regression over 512 proxy models (1M params each, 1B tokens each) to choose the
  mixture for a 1B/25B-token model, which beat all 64 candidate 1B mixtures. It beat human-selected mixtures up to
  7B/100B tokens and matched or beat DoReMi with about 10% of the compute. Findings: domain interactions are complex
  and often counter-intuitive, and web data correlates more with downstream performance than "high-quality" data
  such as Wikipedia. — [RegMix, arXiv 2407.01492](https://arxiv.org/abs/2407.01492)
- Skill-It (Chen et al., 2023): skills have a natural learning order, and learning prerequisite skills cuts the data
  needed for harder ones. Its online sampler over skill mixtures gave +36.5 accuracy points over random sampling on
  synthetic LEGO. In fine-tuning on Natural Instructions it cut the target skill's validation loss by 13.6% compared
  with training on the target skill's own data alone. On RedPajama, a 3B model continually pretrained on 1B tokens
  beat uniform sampling on 3B tokens. — [Skill-It, arXiv 2307.14430](https://arxiv.org/abs/2307.14430)

**Multi-task supervised mixing (T5; supervised tasks, closer to SFT):**
- T5 (Raffel et al., 2020), §3.5.2, Table 11, compared three schemes at equal total steps:
  - Examples-proportional mixing with an artificial cap K: r_m = min(e_m, K) / Σ min(e_n, K).
  - Temperature scaling: raise the rates to the power 1/T and renormalise. T=1 is proportional; large T tends to
    uniform.
  - Equal mixing.
  — [T5, arXiv 1910.10683](https://arxiv.org/abs/1910.10683)
- T5 Table 11 numbers (GLUE / SQuAD / SuperGLUE):

  | Mixing scheme | GLUE | SQuAD | SuperGLUE |
  |---|---|---|---|
  | Baseline (pre-train then fine-tune) | 83.28 | 80.88 | 71.36 |
  | Equal | 76.13 | 76.51 | 63.37 |
  | Proportional, K=2^16 | 80.45 | — | 69.95 |
  | Proportional, K=2^18 | 81.67 | — | — |
  | Proportional, K=2^19 | — | 79.78 | — |
  | Temperature, T=2 | 81.90 | 79.42 | 69.92 |
  | Temperature, T=4 | 80.56 | — | — |
  | Temperature, T=8 | 77.21 | 77.14 | 66.07 |

  — [T5 PDF](https://arxiv.org/pdf/1910.10683)
- T5's stated conclusions:
  - The share per task should depend on "data set sizes, the 'difficulty' of learning the task (i.e. how much data
    the model must see before being able to perform the task effectively), regularization, etc.", and on
    interference or negative transfer between tasks.
  - Equal mixing "results in dramatically degraded performance": low-resource tasks overfit and high-resource tasks
    undertrain.
  - Each task has a "sweet spot" K.
  - T=2 performed best in most cases.
  - Multi-task benefits are clearest "across very similar tasks."

  Caveat: T5's mixture also contained the unsupervised denoising task.
  — [T5 PDF](https://arxiv.org/pdf/1910.10683)

**SFT-specific mixture optimization (2025-2026):**
- Data Mixing Optimization for SFT (Li, Liu, Xing; Aug 2025): fits a loss model of "effective data transferred"
  across domains using fine-tuning scaling laws on small mixtures, then solves for the weights. The result matches
  grid search: per-domain loss is on average 0.66% above the best grid-search per-domain loss. Reweighting popular
  SFT datasets improved validation loss and downstream scores (size of the gains not given in the abstract). The
  baseline grid was {0.125, 0.25, …, 0.75}^3 with proportions summing to 1. —
  [arXiv 2508.11953](https://arxiv.org/abs/2508.11953); grid detail from the
  [PDF snippet](https://arxiv.org/pdf/2508.11953)
- Other 2025 SFT mixers exist (snippet-level only, not verified):
  - TaskPGM: mixture weights from task affinities computed between single-task fine-tuned models.
  - ADAPT: bilevel meta-gradient over task proportions under a token budget; reports shifting budget toward harder
    task types.
  - DaMo: a network predicts performance from the mixture ratio.

  — [TaskPGM, arXiv 2507.12612](https://arxiv.org/html/2507.12612);
  [ADAPT, arXiv 2512.04555](https://arxiv.org/html/2512.04555);
  [DaMo, arXiv 2510.19336](https://arxiv.org/html/2510.19336)

### Inferences
- Pretraining results that transfer: (a) the mixture is a first-order lever, (b) small proxy runs can rank mixtures,
  (c) domain interactions are hard to predict, so measure them. What does not transfer is the machinery
  (proxy-model DRO, 512-run regressions). At ~3,000 rows a full LoRA run is cheap, so the "proxy" can be the real
  model on the real data: a direct grid or leave-one-arm-out search is feasible.
- T5's temperature rule maps onto arms. Let n_a be the natural (or generated) count per arm. Shares ∝ n_a^(1/T) with
  T≈2 sit between natural and uniform. T5 found this better than either extreme.
- T5's failure mode for equal mixing is repetition of small tasks (overfitting). In generated data an arm can get
  new rows instead of repeats, so that failure is smaller. Rows from one arm built on few source scenarios still
  behave like a small task.

### Gaps
- No public study found that tunes mixture proportions across sub-types of one narrow reasoning skill at the
  few-thousand-row scale. All the SFT mixers above work at the dataset or domain level (10k-1M rows).
- DoGE and online pretraining mixers (e.g. Aioli, ODM) were not fetched this session.
- No source tests whether T=2 is still best when the task sizes are designed, not natural.

## 2. What instruction-tuning ablations found about mixture balance

### Takeaway
No ablation shows that uniform-per-task balance reliably beats a tuned mix, or the reverse. The working practice
(FLAN 2022, Tulu 3) is:
- leave-one-source-out ablations to rank sources;
- small doses (5-10%) of a format or skill type to get most of its benefit;
- skill-specific mixes, then merge;
- downsample huge sources and upsample tiny critical ones.

Dong et al. find that absolute per-skill data amount matters more than the ratio, and that mixing helps at low data
but causes conflicts at high data.

### Cited Findings
- **FLAN Collection (Longpre et al., 2023).** Mixture weights were set by leave-one-source-out ablation from an
  equal-weight mixture, then "practitioner's intuition." MMLU results:

  | Mixture | MMLU |
  |---|---|
  | Equal-weight baseline | 47.3 |
  | Without T0-SF | 44.7 |
  | Without Flan 2021 | 45.7 |
  | Without Super-NatInst, CoT, or Program Synthesis | 46.8 each |
  | Without Dialog | 47.1 |
  | Final weighted mixture | 48.1 |

  So tuned weights beat equal weights by +0.8 MMLU. — [FLAN Collection, arXiv 2301.13688](https://arxiv.org/html/2301.13688v2)
- **FLAN Collection, small doses of a format.** "Adding as little as 5% few-shot training templates can dramatically
  improve zero-shot performance." Adding 10%+ zero-shot data improves few-shot performance. Peak held-in and
  held-out performance lies between 10% and 90% few-shot. Training on mixed zero-shot, few-shot and CoT prompts gives
  2%+ in every setting. — [FLAN Collection](https://arxiv.org/html/2301.13688v2)
- **FLAN Collection, removing all CoT data.** BBH-CoT fell from 33.9/35.2 to 18.2/12.0 (zero-shot/few-shot), and
  MMLU fell from 50.3/52.4 to 47.5/46.9. A sub-format missing from the mix is lost even on general evals.
  — [FLAN Collection](https://arxiv.org/html/2301.13688v2)
- **FLAN Collection, input inversion.** Mixed in at 30%, it was "not beneficial for Held-In performance, but strongly
  beneficial for Held-Out performance." Without it, MMLU fell from 50.3 to 41.7. A sub-type that hurts nothing
  in-distribution can still carry out-of-distribution generalization.
  — [FLAN Collection](https://arxiv.org/html/2301.13688v2)
- **FLAN 2022 vs OPT-IML mixture rates.** Flan 2021 46% vs 20%; P3 28% vs 45%; Super-NatInst 25% vs 25%.
  — [FLAN Collection](https://arxiv.org/html/2301.13688v2)
- **Dong et al. (2023/ACL 2024): setup and scaling.**
  - Setup: LLaMA 7B/13B/33B trained on GSM8K-RFT math (110K), Code Alpaca (20K) and ShareGPT (86K), at fractions
    1 to 1/256.
  - Math improves steadily with more data.
  - General ability "plateau[s] after roughly a thousand samples."

  — [Dong et al., arXiv 2310.05492](https://arxiv.org/html/2310.05492v4)
- **Dong et al.: amount vs ratio, and strategies.**
  - The amount of each skill's data matters more than the composition ratio ("the data ratio is insignificant" for
    most abilities).
  - Mixing helps at low resources (1/256) and causes conflicts at 100%.
  - Multi-task mixing vs sequential training at 7B (GSM8K / HumanEval / MT-Bench): 47.53 / 14.63 / 5.76 vs
    31.39 / 15.85 / 5.72. Sequential training forgets.

  — [Dong et al.](https://arxiv.org/html/2310.05492v4)
- **Dong et al.: DMT (dual-stage mixed fine-tuning).** Stage 1 trains on specialized data; stage 2 trains on general
  data plus a fraction k of the specialized data.
  - Even k=1/256 recovers most specialized skill: GSM8K 41.92 vs 32.60 for mixed-sequential at 7B.
  - Between k=1/256 and 1/4 there is a roughly inverse trade-off between general and specialized ability.

  — [Dong et al.](https://arxiv.org/html/2310.05492v4)
- **How Far Can Camels Go (Wang et al., 2023).** Across 12 instruction datasets at 6.7B-65B, "no single dataset (or
  combination) provides the best performance across all evaluations." Different datasets strengthen different
  skills. — [arXiv 2306.04751](https://arxiv.org/abs/2306.04751)
- **Tulu 3 (2024): how the mix was built.**
  - First built skill-specific mixtures "keeping the mixtures that led to the best performance on individual skills,
    ignoring other evaluations" ("to approximate the upper bound for each evaluation").
  - Then merged them and refined by adding or removing datasets, decontamination, and "downsampling particularly
    large datasets."
  - Downsampled WildChat from 241,307 to 100,000 rows and OpenMathInstruct 2 from about 22M to 50,000.
  - Upsampled the 24-prompt Hardcoded set 10x to 240.
  - Final SFT set: 939,344 prompts.

  — [Tulu 3, arXiv 2411.15124](https://arxiv.org/html/2411.15124v5)
- **Tulu 3: ablations.**
  - Removing safety data dropped safety from 93.1 to 74.7, while the other skills moved about 0-2 points ("Safety is
    orthogonal").
  - Removing WildChat cut AlpacaEval 2 from 12.4 to 7.5.
  - Removing Persona data lowered HumanEval, GSM8K, MATH and IFEval.
  - "Our full mix performs best overall."
  - More total SFT data kept raising the average, but TruthfulQA fell.
  - SFT seed variance was 59.8-60.1 at 8B and 70.0-72.6 at 70B, as large as many mixture effects.

  — [Tulu 3](https://arxiv.org/html/2411.15124v5)

### Inferences
- Two lessons transfer most directly to arms:
  - **Minimum dose.** A sub-type at 5-10% of the mix already teaches its format and behavior (FLAN few-shot ≥5%;
    DMT's tiny k).
  - **Absolute count over ratio.** Each arm needs enough rows to learn its distinct reading of the case (Dong).

  Together these suggest setting a per-arm floor in rows (a few hundred for a distinct skill, by analogy to Dong's
  ~1k plateau for general ability), not tuning percentages finely.
- Seed noise of ±0.3 (8B) to ±1.3 (70B) average points in Tulu 3 means a mixture change needs multiple seeds or a
  large per-arm eval to be read as real. At ~3k rows with per-arm val sets of a few dozen to a few hundred, small
  share changes will likely be within noise.
- The "skill-specific mix first, then merge" recipe maps onto arms. Train or score each arm's contribution
  separately (leave-one-arm-out, per-arm eval), then set shares.
- The input-inversion result is a caution for this project's arms:
  - An arm that does not move in-distribution metrics (for example flip or distinguished cases) may still matter for
    out-of-distribution transfer, which is the headline experiment.
  - Judge shares on the held-out or cross-domain eval, not only on the same-arm val.

### Gaps
- **Wei et al. 2021 (original FLAN)** [UNVERIFIED, recalled, not fetched]: examples-proportional mixing with a
  per-dataset cap of about 3,000 examples, after limiting each dataset to 30k training examples.
- **Llama 3 SFT data mix** [UNVERIFIED, recalled, not fetched]. Recalled shares (Table 7 of "The Llama 3 Herd of
  Models"):

  | Category | Share |
  |---|---|
  | General English | ~52.7% |
  | Code | ~14.9% |
  | Reasoning and tools | ~21.2% |
  | Exam-like | ~8.1% |
  | Multilingual | ~3.0% |
  | Long context | ~0.1% |

  Meta says it tuned the mix across topic, complexity and quality axes. Verify before citing.
- **LIMA (Zhou et al., 2023)** [UNVERIFIED for exact numbers, not fetched]:
  [arXiv 2305.11206](https://arxiv.org/abs/2305.11206). Recalled:
  - 1,000 curated diverse examples.
  - Ablations reported that more prompt diversity helped more than more quantity of homogeneous data.
- **Not fetched this session:** Qwen 2.5/3, OLMo 2, Granite SFT mixture details, and the "data diversity vs
  quantity" papers.
- No instruction-tuning ablation found that directly tests uniform-per-subtype vs natural-proportion balance inside
  one narrow skill.

## 3. Curriculum vs shuffled mixing; upweighting hard or failing sub-tasks; iterative re-mixing

### Takeaway
Dynamic SFT mixers give small but consistent gains (+1.5-2.2% relative; +1.8 accuracy points), and two design
points recur:
- Keep the mixture anchored near a sensible prior; a uniform start hurt.
- Sub-datasets learn at different speeds: easy ones overfit while hard ones are still underfit, so per-subtask
  stopping or reweighting helps.

Curriculum ordering in instruction tuning has mixed evidence. Random shuffle is often as good or better.

### Cited Findings
- **DynamixSFT (ACL 2026 Findings).** A bandit over the 16 Tulu-v2 datasets (~300k rows) with prior-scaled Boltzmann
  exploration. The prior is the original proportions, a floor γ keeps every dataset sampled, and the reward is a
  one-step look-ahead loss drop updated every 50 steps.

  | Model | Proportional "Full Coverage" | DynamixSFT |
  |---|---|---|
  | Llama 3.2 1B | 26.81 | 27.40 (+2.2% relative) |
  | Qwen2.5 3B | 52.21 | 52.97 (+1.5%) |

  Starting from uniform instead of the prior: 25.91 / 51.60, worse than proportional. — [DynamixSFT, arXiv 2508.12116](https://arxiv.org/html/2508.12116v1)
- **mSFT (Koh et al., KAIST/Samsung; arXiv 2603.21606, v7 Oct 2026).** In multi-task SFT, "faster-learning tasks"
  overfit while slower ones are still underfit (shown on Qwen3 8B). The method:
  - trains in fixed compute steps (e.g. 1/4 epoch);
  - removes the sub-dataset that overfits earliest;
  - rolls back to that sub-dataset's best checkpoint and continues with the rest.

  Data: 10 equal-weighted sub-datasets, ~9k-27k rows in total. Results:
  - Average over six models: SFT 61.9 → 63.7 (+1.8).
  - Qwen3 8B: 80.8 → 81.4. Qwen2.5 0.5B: 33.0 → 37.4.
  - Math/quantitative +3.0.
  - Baselines: DynamixSFT +0.2, CoBa loss reweighting +1.2, continual (sequential) SFT −2.2.

  — [mSFT, arXiv 2603.21606](https://arxiv.org/html/2603.21606)
- **ADAPT (arXiv 2512.04555).** Meta-gradient task proportions under a token budget. The search snippet says it moves
  budget toward harder task types and reaches the best validation loss with a fraction of SFT's tokens (exact
  percentage garbled in the snippet; not verified). — [ADAPT](https://arxiv.org/html/2512.04555v1)
- **Skill-It.** Ordering and online mixing by a skills graph beat both random sampling and training on the target
  skill alone (numbers in §1). Prerequisite skills reduce data needed for harder ones.
  — [Skill-It](https://arxiv.org/abs/2307.14430)
- **Curriculum, for ordering:** Instruction Tuning with Human Curriculum (Lee et al.) reports +4.76 TruthfulQA,
  +2.98 MMLU, +2.8 OpenbookQA and +1.28 ARC-hard over random shuffle at no extra compute. It also notes that not
  every education-inspired structure helps. — [arXiv 2310.09518](https://arxiv.org/abs/2310.09518v3)
- **Curriculum, against or mixed:** Strategic Data Ordering (Kim & Lee, Mistral-7B, Gemma-7B) finds curriculum only
  "slightly improves" on random shuffle overall. Random order for one epoch was best on some of its
  instruction-tuning tables. — [arXiv 2405.07490](https://ar5iv.labs.arxiv.org/html/2405.07490)
- **Hybrid curriculum:** Fine-Grained Order Fine-Tuning (ACL 2026 Findings) trains easy→hard early, then re-shuffles
  randomly later to avoid overfitting. — [ACL 2026 Findings](https://aclanthology.org/2026.findings-acl.1021.pdf)
- **Sequential vs mixed:** training skills one after another causes catastrophic forgetting
  (Dong et al.: 7B GSM8K 47.5 mixed vs 31.4 sequential). — [Dong et al.](https://arxiv.org/html/2310.05492v4)

### Inferences
- For a one-epoch, ~3k-row LoRA run, online bandit reweighting has too few steps to adapt. With effective batch 16
  there are only ~190 optimizer steps, so a 50-step update interval is about 4 updates. The offline equivalent is
  practical: train once, read per-arm val loss or accuracy, raise the share of arms that are underfit or failing,
  retrain (iterative re-mixing). Keep the earlier mixture as the prior; DynamixSFT's uniform start was worse.
- mSFT's observation fits arms directly. Easy arms (self or own case, where the case's verdict is the answer) will
  likely fit first. Hard arms (flip, distinguished, cross-domain flip) may still be underfit. Per-arm val curves from
  the kept checkpoints show this without new runs.
- Order arms by shuffling within the epoch, not by running them in sequence. Sequential order forgets, and the
  curriculum evidence is weak. If the order matters, use the hybrid: easy arms slightly front-loaded, then fully
  shuffled.

### Gaps
- No study found that upweights by per-sub-type accuracy, as opposed to loss, in SFT at small scale.
- No source quantifies how much per-arm reweighting helps when each arm has only hundreds of rows.

## 4. Practical heuristics: importance, difficulty, per-task loss, caps, minimum counts

### Takeaway
The cited practice converges on four rules:
- **Cap or downsample dominant sources:** T5's cap K, Tulu 3's downsampling of WildChat to 100k and OMI2 to 50k.
- **Give rare but critical types a floor or upsample them:** Tulu 3 upsampled Hardcoded 10x; FLAN found 5% few-shot
  already helped; DynamixSFT's γ floor.
- **Interpolate between natural and uniform:** T5 temperature T=2.
- **Pick final weights by leave-one-out or per-skill evals plus judgment:** FLAN, Tulu 3.

T5 names difficulty, meaning how much data a task needs, as a reason for a larger share.

### Cited Findings
- T5: shares should reflect size, "difficulty," regularization and interference. Caps on large tasks and
  temperature T=2 were the best simple rules. — [T5](https://arxiv.org/pdf/1910.10683)
- FLAN 2022: leave-one-out ablation to "narrow the mixture weights search space," then intuition.
  — [FLAN Collection](https://arxiv.org/html/2301.13688v2)
- Tulu 3: per-skill upper-bound mixes, then merge, downsample very large sets and upsample tiny ones. The final
  balance was judged by the overall average across skills. — [Tulu 3](https://arxiv.org/html/2411.15124v5)
- DynamixSFT: a minimum sampling floor (γ) "keeps every dataset sampled," and a prior anchored to the original
  proportions beats uniform. — [DynamixSFT](https://arxiv.org/html/2508.12116v1)
- Dong et al.: per-skill absolute amount matters more than the ratio. Low-resource mixing does not conflict.
  — [Dong et al.](https://arxiv.org/html/2310.05492v4)
- SFT mixing optimization: fitting per-domain loss as a function of data plus cross-domain transfer from a few small
  mixtures gives near-grid-search weights. — [arXiv 2508.11953](https://arxiv.org/abs/2508.11953)

### Inferences
These are recommendations for a ~3,000-row, one-epoch, rank-16 LoRA with 8-12 arms, inferred from the findings
above.
1. **Set a floor per arm in rows, not percent.** For example, at least ~150-250 rows (5-8% of 3k) for every arm the
   model must learn as a distinct reading. FLAN's 5% dose effect and Dong's amount-over-ratio support this. Below
   ~100 rows an arm is mostly a format example.
2. **Above the floor, weight by difficulty and by importance to the target eval.** T5 and ADAPT support favouring
   hard or slow-learning types. This project's target is the headline cross-domain and flip curves, so cross-domain
   flip (now 9.3%) is the arm the evidence would push up, not down.
3. **Start from a temperature-smoothed version of the current counts.** Shares ∝ n_a^(1/2); this needs no
   experiment. Then do one round of leave-one-arm-out or ±50% per-arm runs, read per relationship, with ≥2 seeds.
   Tulu 3 shows SFT seed noise is comparable to mixture effects.
4. **Use per-arm val loss and accuracy at each kept checkpoint to find under- and over-fit arms** (mSFT). Raise the
   share of arms still improving at the end of the epoch and lower those that peaked early.
5. **Cap the easy arms** (self or own case, in-domain neighbor) rather than letting them dominate. In T5, too-large
   tasks crowded out smaller ones.
6. **Shortcut-cue flag (project rule).** In this design an arm's share is also a base rate over the gold relation
   (follows / flips / distinguished / not_governed) and over whether the served verdict should be copied.
   - Example: follows-type arms at ~60% teach "the served case's verdict is usually right" as a prior. The model can
     then score well on follows arms by copying, and under-flip.
   - Report, alongside the arm shares, the resulting distribution of gold relation labels and of "gold choice equals
     the served case's choice."
   - Keep it deliberate and close to the eval's mix, or balanced, so that the share is not itself a cue.

### Gaps
- No source gives a validated minimum-rows-per-subtype number for LoRA SFT. The 150-250 floor above is an inference
  from FLAN's 5% result and Dong's ~1k plateau, not a measured threshold.
- No source addresses label-prior effects of arm shares directly. That point comes from the project's shortcut-cue
  rule plus general supervised-learning reasoning.

## 5. Interference or transfer between related sub-tasks inside one narrow skill

### Takeaway
Related sub-tasks mostly transfer positively at low data volumes; conflicts appear at high volumes (Dong et al.).
Multi-task benefits are clearest across very similar tasks (T5, citing prior work). Some sub-skills are orthogonal:
safety in Tulu 3 moved only its own metric. The skill-ordering literature (Skill-It) finds that prerequisite
sub-skills cut the data needed for dependent ones.

### Cited Findings
- Dong et al.: mixing math, code and general data improves all three at low resources (1/256 of each set) and causes
  conflicts at full size. The gains from low-resource mixing grow with model size.
  — [Dong et al.](https://arxiv.org/html/2310.05492v4)
- T5: multi-task learning "can confer benefits across very similar tasks" (citing Liu et al. 2019b and Ratner et al.
  2018). It also names "task interference" or "negative transfer" as a reason to tune proportions.
  — [T5](https://arxiv.org/pdf/1910.10683)
- Tulu 3: safety is "generally orthogonal" (removing it changed other skills by about 0-2 points). Removing persona
  math/code/IF data hurt those skills; skill-specific data matters. — [Tulu 3](https://arxiv.org/html/2411.15124v5)
- Skill-It: on Natural Instructions, training on a mixture of related skills lowered the target skill's loss 13.6%
  more than training on the target skill's own data alone. — [Skill-It](https://arxiv.org/abs/2307.14430)
- mSFT: sub-datasets inside one SFT mix learn at different rates. The biggest gains from per-subtask stopping were in
  math/quantitative (+3.0). — [mSFT](https://arxiv.org/html/2603.21606)
- RegMix: domain interactions are "complex, often contradicting common intuition." — [RegMix](https://arxiv.org/abs/2407.01492)

### Inferences
- The arms are one skill read in different ways: copy the case, adapt it, flip it, distinguish it, decline it. At
  ~3k rows the project is in Dong's low-resource regime, where mixing related types tends to help each other more
  than it interferes. Removing an arm to boost another is less likely to pay off than adding rows.
- There is one built-in tension in the follows arms vs flip and distinguished arms: same input form, opposite use of
  the served verdict. This is the setting where negative transfer is likely. Per-arm reporting will show whether
  raising flip shares lowers follows-arm accuracy, and the reverse.
- The Skill-It view suggests an order of prerequisites: fact and consideration mapping on identity and neighbor
  first, then flips and distinguishing. This argues for keeping enough easy arms rather than cutting them to zero.
  The ordering evidence in SFT is weak, though (§3).

### Gaps
- No public study of sub-type interference inside a single analogical or case-based reasoning skill was found.
- Math and code sub-type mixing studies (e.g. by problem category) were not found or fetched in this session.
