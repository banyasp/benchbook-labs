# How the amount of SFT before RL (epochs / degree of fitting) affects the RL stage

*Researched 2026-12-13. Context: rank-16 LoRA SFT of Granite 4.2 8B on ~3,000 rows of ~2,000-token structured
targets, then GRPO (Dr. GRPO, G = 8, KL to the SFT checkpoint). Our own observation: 17.7% of GRPO groups had mixed
rewards at the final (2-epoch) SFT checkpoint vs 35.6% at an early checkpoint.*

Labels: **[measured]** = an ablation or measurement in the source; **[recipe/default]** = a recipe statement;
**[opinion]** = an author's interpretation; **[UNVERIFIED]** = from memory or a secondary summary, not read in the
primary source during this session. "Read" below means the arXiv abstract or HTML page was fetched and summarised
by a small model (WebFetch). Figure-only values could not be read and are listed under Gaps.

## Q1. Does more SFT reduce rollout diversity, entropy, pass@k, or the share of GRPO groups with mixed rewards?

### Takeaway
Yes, consistently. Several sources measure it. Pass@k for k > 1 peaks early in SFT and then falls while pass@1 keeps
rising (Dang et al.). More SFT depth lowers pre-RL entropy, and pre-RL entropy predicts the GRPO outcome
(Aphale & Liu, ρ = +0.69). When most groups get identical rewards, GRPO has no group-relative signal. No paper we
found reports the mixed-group fraction per SFT checkpoint directly. The mechanism behind our 17.7% vs 35.6% is
described, but that exact metric is not tabulated.

### Cited Findings
- **[measured] Pass@k peaks early in SFT while pass@1 keeps rising ("diversity collapse").**
  - Setup: Gemma-2-2B SFT'd for 10 epochs (1,710 steps; epoch 1 = step 171) on a 30K subset of MetaMath40k
    (GSM8K/MATH rephrasings); Qwen-2.5-0.5B on MATH500; Qwen2.5-7B-Instruct on OpenThoughts (5 epochs, AIME24).
  - Result: "Pass@1 continues to improve with longer SFT," but for K = 4 and 32, Pass@K "tends to peak much earlier
    on in training."
  - Pass@K at the last SFT checkpoint is below the best checkpoint's. For Qwen-0.5B, naive Pass@2/4/8 is
    0.547/0.648/0.737 at the last checkpoint vs 0.565/0.666/0.760 best-across-checkpoints (Tables 2-3).
  - Better decoding (temperature, min-p, top-k, nucleus sweeps) does not recover the loss.
  - On the 7B OpenThoughts run the collapse was weaker: Pass@16/32 gains slowed early while Pass@1 grew steadily.
  - Source: [Dang et al. 2025, Weight Ensembling Improves Reasoning in Language Models](https://arxiv.org/html/2504.10478v4)
- **[measured, theory] RL does not recover diversity that SFT removed (stated as a theorem).**
  - Simplified bandit: REINFORCE/GRPO without KL collapse to a single arm with probability 1 (Thm C.1).
  - With KL regularisation, the converged policy's distribution over good arms equals the initial policy's,
    renormalised. "The diversity of the converged policy cannot exceed the initial diversity" (Thm C.8).
  - Relevance: our KL is to the SFT checkpoint, so the SFT checkpoint's diversity is the ceiling in this model.
  - Source: [Dang et al. 2025](https://arxiv.org/html/2504.10478v4)
- **[measured] Deeper SFT lowers entropy and inverts the GRPO ranking.**
  - Setup: Qwen2.5-Coder-3B (5 SFT depths × 3 seeds) and DeepSeek-Coder-6.7B (4 depths × 3 seeds), GRPO with
    binary code rewards.
  - Pre-RL pass@1 rises with SFT depth, but peak GRPO pass@10 *falls* from 0.806 to 0.481 (Qwen, 3-seed mean).
  - Pre-RL entropy is positively associated with the GRPO outcome (ρ = +0.69).
  - Stated mechanism: entropy collapse from SFT overtraining puts almost all mass on one continuation, so GRPO
    rollouts become homogeneous and reward variance vanishes.
  - For binary rewards the expected within-group advantage variance is p(1−p)(g−1)/g. The paper gives a threshold
    p*(8) = 0.083 below which most groups are reward-identical. The closed form for p*(g) was not on the abstract page.
  - DeepSeek-6.7B stayed far above p*(8), and outcomes "compress rather than invert."
  - KL-to-reference and label-smoothing variants did *not* rescue the collapsed Qwen checkpoint.
  - Caveats: small workshop paper (DL4C @ ICML 2026, June 2026), code only, two models. The abstract says n = 20
    while 5 × 3 = 15; the discrepancy is unexplained.
  - Source: [Aphale & Liu 2026, SFT Overtraining Predicts Rank Inversion via Entropy Collapse Under RLVR](https://arxiv.org/abs/2606.18487);
    [ICML 2026 page](https://icml.cc/virtual/2026/82731)
- **[measured] Entropy can be traded for reward during RL; the start state sets the budget.**
  - Without entropy intervention, downstream performance is predictable from policy entropy:
    R = −a·exp(H) + b. Performance is "bottlenecked by entropy exhaustion."
  - Mechanism: a high-probability action with high advantage lowers entropy; a rare action with high advantage
    raises it.
  - Proposed fix: Clip-Cov / KL-Cov, which restrict updates on high-covariance tokens.
  - Implication (our inference, not tested in the paper): a lower-entropy SFT start leaves less entropy to spend.
  - Source: [Cui et al. 2025, The Entropy Mechanism of RL for Reasoning LMs](https://arxiv.org/abs/2505.22617);
    [code](https://github.com/PRIME-RL/Entropy-Mechanism-of-RL)
- **[measured] Entropy at the start of RL depends on the sampling temperature, and it matters.**
  - Setup: AceReason-Nemotron 1.1 (Qwen2.5-Math-7B → SFT → RL).
  - Temperature-adjusted entropy over training:
    - temperature 0.6: starts ~0.15, stays < 0.2
    - temperature 0.85: starts ~0.26, rises to ~0.38
    - temperature 1.0: starts ~0.40, falls to ~0.22
  - Stage-2 AIME24/AIME25/LCB-v5:
    - temperature 0.6: 64.6 / 52.4 / 50.1
    - temperature 0.85: 67.6 / 56.8 / 52.1
    - temperature 1.0: 65.3 / 56.7 / 51.6
  - Rule of thumb [recipe/default]: keep temperature-adjusted entropy "around 0.3."
  - Source: [Liu et al. 2025, AceReason-Nemotron 1.1](https://arxiv.org/html/2506.13284v1)
- **[measured] RL itself narrows the reasoning boundary.**
  - RLVR models beat their base at small k (k = 1), but base models reach higher pass@k at large k, across model
    families, six RLVR algorithms, math/code/visual benchmarks.
  - Distillation "can introduce new reasoning patterns … and genuinely expand" capability.
  - This is base-vs-RL, not SFT-depth-vs-RL. Specific crossover k values were not on the abstract page.
  - Source: [Yue et al. 2025, Does RL Really Incentivize Reasoning Capacity in LLMs Beyond the Base Model? (NeurIPS 2025 oral)](https://arxiv.org/abs/2504.13837)
- **[measured] RL and SFT reshape reasoning paths in opposite directions.**
  - RL steepens the decay of step-level node visitation, degree and betweenness distributions by ~2.5×; SFT
    flattens them to ~1/3.
  - RL "compresses incorrect trajectories," and SFT "expands correct ones."
  - Models: 1.5B, 7B, 14B, math. No pass@k numbers on the abstract page.
  - Source: [Matsutani et al. 2025, RL Squeezes, SFT Expands (ICLR 2026)](https://arxiv.org/abs/2509.21128)
- **[measured, qualitative] What zero-advantage groups are made of.**
  - Zero-advantage groups come from both ends: all-incorrect (hard prompts) and all-correct (easy prompts).
  - One GUI-agent study found variance collapse concentrated near mean reward ≈ 1 once the policy is nearly
    deterministic.
  - A Stanford CS224R course project (Countdown, RLOO) saw a flat ~28% zero-advantage fraction whose make-up flipped
    from all-format-wrong to all-correct. This is a student project, low weight.
  - Sources: [Advantage Collapse in GRPO (arXiv 2605.21125)](https://arxiv.org/pdf/2605.21125);
    [Faithful Mobile GUI Agents with Guided Advantage Estimator (arXiv 2605.01208)](https://arxiv.org/pdf/2605.01208);
    [CS224R project](https://cs224r.stanford.edu/projects/pdfs/Aarohi%20Gupta%20submission_416235005/cs224R_final_paper.pdf).
  - [UNVERIFIED: these three were seen only as search-result summaries, not read.]
- **[opinion/measured, VLM] Imitative SFT traces can hurt subsequent RL.**
  - SFT "can significantly undermine subsequent RL by inducing 'pseudo reasoning paths'" (prolonged, hesitant,
    less informative steps).
  - SFT "often locks aligned models into imitative, rigid reasoning modes that impede further learning."
  - Method: GRPO on LVLMs.
  - Source: [Chen et al. 2025, SFT or RL? An Early Investigation into Training R1-Like Reasoning LVLMs](https://arxiv.org/html/2504.11468v1)

### Inferences
- Our 17.7% vs 35.6% mixed-group fraction matches the mechanism these papers describe: SFT sharpens the
  distribution, so the 8 rollouts agree more often.
  - Back-of-envelope, assuming binary rewards and the same success rate p on every prompt: P(mixed) = 1 − p⁸ − (1−p)⁸.
  - 17.7% mixed means p ≈ 0.976; 35.6% means p ≈ 0.946.
  - So the problem is on the *all-correct* side, the opposite of the low-p* threshold in Aphale & Liu.
  - Our reward is multi-component, not binary, so this is only illustrative. It is still worth checking whether the
    identical-reward groups at the final checkpoint are mostly all-pass or all-fail.
- Per Dang et al.'s theorem, KL to the SFT checkpoint anchors the RL policy to that checkpoint's diversity. A
  sharper SFT start therefore both lowers early signal and caps what RL can recover.
- Our setup (3k rows, 2 epochs, LoRA r = 16) is small-data, multi-epoch: the regime where the overfitting effects
  above are most likely. Our own M16 already found that epoch 2 of gen1 mostly refit the training rows.

### Gaps
- No source found reports the mixed-reward / non-zero-advantage group fraction as a function of SFT epochs or
  checkpoint. Our 17.7% / 35.6% would be a new data point.
- The figure-only pass@k-vs-SFT-step curves in Dang et al. could not be read numerically.
- The closed form of p*(g) and the per-depth entropy values in Aphale & Liu were not on the abstract page. The full
  PDF was not read.
- No source studied LoRA specifically. All the SFT-depth ablations found are full fine-tuning
  [UNVERIFIED for Aphale & Liu].

## Q2. Does an earlier / less-fitted SFT checkpoint give better FINAL performance after RL than a more-fitted one?

### Takeaway
There is an optimum, and it is not the best-SFT-score checkpoint.
- **Over-fitting** (many epochs on repeated data, val loss rising, entropy collapsed) gives worse post-RL results
  in four independent studies:
  - Quagmires: 8 vs 2 epochs; Mistral post-RL saturates at 2 epochs while SFT score climbs to 4.
  - EvoLM: RL gains shrink with over-trained SFT.
  - Expert-trajectory paper: severe overfit leads to "collapse in RL plasticity."
  - Aphale & Liu: pass@10 after GRPO falls 0.806 → 0.481.
- **Under-fitting** (stopping SFT while val loss is still falling) is also worse: ceiling 81.1 vs 85.7 on
  Qwen2.5-7B.
- With large, diverse SFT data, more SFT stays better after RL (AceReason: gains through epoch 5).
- The best evidence-based rule: switch to RL around the *minimum of SFT validation loss*, the "stable" phase.

### Cited Findings
- **[measured] Quagmires in SFT-RL Post-Training (Kang et al., Meta FAIR / Virginia Tech; NeurIPS 2025 / ICLR 2026).**
  - Scale: >1M GPU-hours; Llama3-8B-Instruct, Mistral-NeMo-12B-Instruct, Qwen3-4B-base.
  - SFT data: Llama-Nemotron math, AceReason-1.1-SFT, OpenR1-Math, up to 8k-token samples.
  - RL setup: GRPO, 16 rollouts, temperature 1.0, KL coef 0, lr 1e-6, batch 128.
  - Results:
    - "The best post-RL model is typically not the one with the best post-SFT performance."
    - Training 8 epochs on repeated data beats 2 epochs on post-SFT score but is "visibly worse … after RL" (Fig. 4).
    - Mistral's SFT score improves up to 4 epochs, but post-RL performance saturates after 2.
    - Llama3-8B: repeated data gives +8.75% MATH-500 after SFT but −1.43% RL gain. Non-repeated data is −5% after
      SFT but +5.94% after RL.
    - Post-SFT vs post-RL fit: R² = 0.43.
    - Nuance: under a fixed SFT budget, "training on unique examples for one epoch underperforms training on half
      examples for two epochs." So *some* repetition (~2 epochs) helps; heavy repetition hurts.
  - Source: [arXiv 2510.01624](https://arxiv.org/html/2510.01624v1)
- **[measured] Rethinking Expert Trajectory Utilization in LLM Post-training (Dec 2025).**
  - Phases are defined on SFT validation loss:
    - Adaptive: still falling
    - Stable: within 2% of the minimum
    - Mild overfit: 2-10% above the minimum
    - Severe overfit: ≥ 10% above the minimum
  - Qwen2.5-7B, SFT889K data:
    - switching to RL in the Adaptive phase (69.8 exaFLOPs) gives ceiling 81.1
    - extending SFT into the Stable phase (1,047.6 exaFLOPs) gives 85.7
  - Easy102K trained into Severe overfit (335.9 exaFLOPs) shows "a rapid decline in the final ceiling due to a
    collapse in RL plasticity."
  - Small or easy sets (S1K, Easy102K) peak in the Mild-overfit phase.
  - Llama3.2-3B: light SFT (Adaptive, 17.8 exaFLOPs) "can even lead to performance degradation"; the peak comes in
    the Stable phase.
  - Recommendation [opinion]: "Train SFT to saturation", i.e. stop in the Stable phase; mild overfit is acceptable
    for small or easy data.
  - Source: [arXiv 2512.11470](https://arxiv.org/html/2512.11470v1)
- **[measured] EvoLM (Qi et al. 2025).**
  - Setup: 1B model; SFT epochs ∈ {1, 2, 4, 8, 16, 32} on 100K examples, then PPO for 8 epochs on 100K examples.
  - In-domain accuracy "increase[s] steadily … and saturate[s] at around 8 epochs."
  - Out-of-domain "peaks at 2-4 epochs before declining."
  - "The marginal gains from downstream RL finetuning shrink on over-trained SFT models."
  - Takeaway 8: "Excessive SFT, especially overly large epochs, could limit further RL improvements."
  - SFT/RL budget split (1B and 4B, 100K samples): OOD peaks with 10K SFT / 90K RL.
  - Source: [arXiv 2506.16029](https://arxiv.org/html/2506.16029v2). Exact per-epoch numbers are figure-only and
    could not be read.
- **[measured] Rank inversion under GRPO (code models).**
  - The most-SFT'd Qwen2.5-Coder-3B checkpoint had the highest pre-RL pass@1 but the worst post-GRPO pass@10.
  - Peak post-GRPO pass@10 fell from 0.806 to 0.481 across SFT depths.
  - "The standard recipe of picking the highest scoring SFT checkpoint for GRPO can pick the worst one when the
    policy has entered entropy collapse."
  - Source: [Aphale & Liu 2026](https://arxiv.org/abs/2606.18487)
- **[measured] Weight-interpolated (less collapsed) SFT starts gave better RL.**
  - GRPO was run from three starts: the final SFT checkpoint, an earlier checkpoint with peak Pass@4, and WiSE-FT
    (average of early and late weights, δ = 0.5).
  - WiSE-FT "improves performance more stably" and "achieves higher Pass@1 with less data" (Fig. 3c; numbers are
    figure-only).
  - The authors say the gains are "unachievable by early-stopping … alone," so the early checkpoint is not the
    answer either.
  - Source: [Dang et al. 2025](https://arxiv.org/html/2504.10478v4)
- **[measured] The reverse case: large, diverse SFT data, where more SFT stays better after RL.**
  - AceReason-Nemotron 1.1 (Qwen2.5-Math-7B; SFT data scaled 36K → 2.2M samples, final 383K prompts).
  - SFT gains continue "from the first to the fifth epoch, with improvements plateauing between the fifth and sixth."
  - RL from several SFT starts (SFT-7B v5, v7, DeepSeek-R1-Distill-Qwen-7B): the gap "decreases from an initial
    6.6% to 1.6% on AIME24" (code: 5.5% → 1.6%), but the ordering is kept.
  - The stronger SFT start wins after RL.
  - The v7 start (AIME24 62.0 / AIME25 48.4) ends at 72.6 / 64.8 after RL.
  - Caveat: these SFT variants differ in data scale, not only in epochs, and the dataset is ~100-700× ours.
  - Source: [arXiv 2506.13284](https://arxiv.org/html/2506.13284v1)
- **[opinion/measured, VLM] SFT before RL can hurt; there is counter-evidence.**
  - Chen et al.: SFT-before-RL "can significantly undermine subsequent RL."
    Source: [arXiv 2504.11468](https://arxiv.org/html/2504.11468v1)
  - Counterpoint: a Dec 2025 reassessment reports SFT works better on weaker models and with limited data, while RL
    gains more with larger models and richer data. [UNVERIFIED: search summary only]
    Source: [arXiv 2512.12690](https://arxiv.org/html/2512.12690v1)
- **[measured] Entropy-preserving SFT variants help the subsequent RL.**
  - PSFT (trust-region-clipped SFT) "consistently avoids entropy collapse" vs SFT and SFT+KL, and is designed to
    leave the model "an appropriate starting point for the subsequent RL stage."
    Source: [arXiv 2508.17784](https://arxiv.org/html/2508.17784v1)
  - CurioSFT reports less entropy collapse in SFT and "larger accuracy gains in the RL stage." It warns that a plain
    entropy bonus in SFT flattens tokens toward uniform. [UNVERIFIED: search summary only]
    Source: [arXiv 2602.02244](https://arxiv.org/pdf/2602.02244v2)
  - EKSFT masks high-entropy / high-KL tokens in SFT and reports "consistently better post-RL performance."
    [UNVERIFIED: search summary only] Source: [arXiv 2605.29303](https://arxiv.org/pdf/2605.29303.pdf)
  - [UNVERIFIED] GEM (Li et al., ICLR 2025, "Preserving Diversity in Supervised Fine-Tuning of LLMs") is another
    diversity-preserving SFT objective. Not read this session.
- **[UNVERIFIED: from memory, not read]**
  - "SFT Memorizes, RL Generalizes" (Chu et al. 2025, arXiv 2501.17161): RL generalizes OOD better than SFT, but SFT
    is still needed first to stabilise the output format for RL.
  - DeepSeek-R1 uses a small "cold-start" SFT (on the order of thousands of long-CoT examples) before RL. It is a
    recipe, not an epoch ablation.

### Inferences
- These findings bracket our case:
  - Quagmires and EvoLM put the post-RL optimum at about 2 epochs (OOD peak 2-4 epochs in EvoLM; Mistral saturates
    at 2 in Quagmires).
  - Our final checkpoint *is* 2 epochs. But our data is tiny (3k rows), so the overfit regime arrives earlier in
    optimizer steps.
  - The expert-trajectory paper's rule (stop where val loss is within ~2% of its minimum, possibly mild overfit for
    small data) is the most directly actionable.
- Our M16 finding (epoch 2 mostly refit training rows) plus the halved mixed-group fraction is the signature these
  papers associate with reduced RL plasticity.
- The literature does *not* say "use the earliest checkpoint." Dang et al. found early-stopping alone insufficient,
  and the expert-trajectory paper found under-fit starts worse.
- Cheap options to test:
  - the checkpoint at minimum val loss
  - a WiSE-FT average of an early and the final checkpoint (no extra training)
  - the final checkpoint at a higher rollout temperature, targeting ~0.3 temperature-adjusted entropy per AceReason
    (note: Dang et al. found temperature alone does not restore pass@k)
- Our current setup (one epoch, `sft_lora.v4-1epoch.yaml`, checkpoints every 50 steps) already supports picking an
  intermediate checkpoint.

### Gaps
- No paper found runs RL from several checkpoints of a *LoRA* SFT on a few thousand long structured targets. All
  ablations are full fine-tuning on 10⁴-10⁶ examples in math or code.
- No paper uses a multi-component, partly judge-based reward like ours. All use binary verifiable rewards.
- Exact AceReason per-epoch numbers (Fig. 6) and EvoLM per-epoch numbers (Figs. 6-7) are figure-only.
- Tulu 3 / Olmo 3, Qwen3, Skywork-OR1, Llama-Nemotron and Phi-4-reasoning reports were not read this session. I
  found no measured SFT-epoch-before-RL ablation from them in search results. Their statements on this would be
  [recipe/default] at best.

## Q3. What practical metric do people use to choose the SFT checkpoint for RL?

### Takeaway
The best-supported metrics, with numbers:
- **held-out generalization / validation loss**: Spearman 0.90-0.94 with post-RL outcome; r = −0.90 / −0.98 with
  the RL ceiling
- **pass@large-k** (pass@64): Spearman 0.92-0.95
- **pre-RL entropy**: ρ = +0.69, plus an early-GRPO entropy monitor

Post-SFT pass@1 is a weak predictor (R² 0.29-0.58 dataset-level, 0.43 in one fit). The mixed-reward-group fraction
is used as a training-time filter (dynamic sampling) and follows from the p(1−p) variance argument. I found no paper
that validates it as a checkpoint-selection metric.

### Cited Findings
- **[measured] Quagmires.**
  - Generalization loss on held-out reasoning examples: Spearman 0.94 (Llama3) and 0.90 (Mistral) with post-RL
    performance, vs 0.75 / 0.78 for post-SFT Pass@1.
  - Pass@64: Spearman 0.95 / 0.92.
  - Dataset-level R²:
    - generalization loss: 0.88 ± 0.09 / 0.79 ± 0.26
    - Pass@64: 0.87 ± 0.10 / 0.57 ± 0.32
    - Pass@1: 0.57 ± 0.29 / 0.29 ± 0.38
  - Instance-level R² for Pass@64: 0.92 / 0.98, vs 0.58 / 0.73 for Pass@1.
  - Claimed improvement: "up to 0.5 (2×)" in R² and Spearman.
  - Source: [arXiv 2510.01624](https://arxiv.org/html/2510.01624v1)
- **[measured] Minimum SFT validation loss.**
  - Correlates r = −0.90 (Qwen2.5-7B) and r = −0.98 (Llama3.2-3B) with the maximal post-RL ceiling, across SFT data
    configurations.
  - Llama3.2-3B examples (min val loss → post-RL score):
    - SFT889K: 0.40 → 70.1
    - Hard102K: 0.50 → 56.3
    - Uniform102K: 0.54 → 55.1
    - Easy102K: 0.59 → 53.7
    - S1K: 0.70 → 24.9
  - Selection rule: the checkpoint with minimum val loss, "a valuable a priori indicator requiring no expensive RL
    training."
  - Caveat: the correlation is across data configs. The within-run rule is the phase definition (stable = within 2%
    of min).
  - Source: [arXiv 2512.11470](https://arxiv.org/html/2512.11470v1)
- **[measured] Pre-RL entropy screen plus early-GRPO entropy monitor.**
  - Pre-RL entropy correlates ρ = +0.69 with the GRPO outcome.
  - The authors claim the screen rejects high-risk checkpoints before GRPO (saving 100% of that RL compute) or by
    step 150 of 400 (saving 62.5%).
  - The "step 150" detail came from the ICML 2026 abstract/slides via search; the arXiv abstract page did not show it.
  - Sources: [arXiv 2606.18487](https://arxiv.org/abs/2606.18487); [ICML 2026 page](https://icml.cc/virtual/2026/82731);
    [slides](https://icml.cc/media/icml-2026/Slides/82731.pdf)
- **[measured, theory] Why the mixed-group fraction matters.**
  - With binary rewards, expected within-group advantage variance is p(1−p)(g−1)/g.
  - Groups with identical rewards give zero GRPO gradient.
  - Source: [Aphale & Liu 2026](https://arxiv.org/abs/2606.18487)
- **[recipe] Temperature-adjusted entropy ≈ 0.3 at the RL start.**
  - Used to pick the rollout temperature for a given SFT checkpoint.
  - Source: [AceReason-Nemotron 1.1](https://arxiv.org/html/2506.13284v1)

### Inferences
- For our pipeline, a cheap checkpoint-selection panel built from the metrics above:
  1. val-split loss per 50-step checkpoint; prefer the minimum, or within ~2% of it
  2. pass@k / mixed-reward-group fraction over 8 rollouts on a few hundred val prompts, which is our direct analogue
     of pass@large-k and of GRPO signal
  3. mean token entropy of rollouts
- The mixed-group fraction is the most GRPO-specific of these. For our non-binary reward it is close to "fraction of
  groups with nonzero reward std."
- It is an inference, not a published result, that this predicts final post-RL accuracy. Quagmires' pass@64 result
  is the nearest published support.

### Gaps
- No source validates "fraction of groups with non-identical reward" as a checkpoint-selection metric. It is used
  only for online filtering (e.g. DAPO dynamic sampling) [UNVERIFIED: DAPO not read this session].
- Whether these predictors hold for LoRA, for 8B models on long structured-YAML outputs, or for judge-scored partial
  rewards is untested in the literature found.
