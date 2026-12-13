# How long to run SFT, and which SFT checkpoint to hand to RL (SFT then GRPO/RLVR): practice and evidence

*Research notes, 2026-12-13. Labels: [measured] = a number from an experiment in the cited source; [recipe/default] = what a team or library actually used or ships; [opinion] = the authors' stated view or advice without a direct ablation. [UNVERIFIED] = not confirmed by reading the source (from memory or a search snippet only). Unless marked, each item was read on the arXiv abstract or HTML page, or the doc page, linked.*

*Our setup for reference: rank-16 LoRA SFT of Granite 4.2 8B on about 3,000 rows of about 2,000-token structured-reasoning targets; 1 epoch = about 370 steps at effective batch 8, LR 1e-4, WSD schedule with saved cooldown branches; checkpoints every 50 steps; then GRPO with 8 rollouts and a KL penalty to the SFT checkpoint.*

---

## 1. Early stopping and checkpoint selection for SFT: validation loss vs task metric (pass@1, pass@k)

### Takeaway
The best measured evidence (Meta's "Quagmires" paper, hundreds of SFT→GRPO runs) says **do not pick the RL start by post-SFT pass@1**. Post-SFT pass@1 explained only 43% of the variance in post-RL results. **Held-out SFT loss ("generalization loss") and pass@large-k (k=64) predict post-RL pass@1 far better** (Spearman about 0.9 to 0.98). Several 2025-2026 papers independently find that the highest-pass@1 (most-trained) SFT checkpoint is often a worse RL start than an earlier or weight-averaged one. The reason is diversity and entropy collapse: pass@k peaks early in SFT, while pass@1 keeps rising.

### Cited Findings
- **Quagmires in SFT-RL Post-Training** (Kang, Kuchnik, Padthe, Vlastelica, Jia, Wu, Ardalani; Meta/Virginia Tech; arXiv 2510.01624, 2 Oct 2025). Hundreds of models (Llama3, Mistral-Nemo, Qwen3 families, up to 12B), SFT then GRPO, 7 math benchmarks, up to 256 repetitions, more than 1M GPU hours [measured] — [arXiv abs](https://arxiv.org/abs/2510.01624)
  - "Post-SFT performance explains only 43% of variation in the final outcome after RL" (R² = 0.43, Llama3-8B, Llama-Nemotron SFT data, MATH RL) [measured] — [HTML](https://arxiv.org/html/2510.01624)
  - Dataset-level Spearman with post-RL pass@1, Llama3 / Mistral: post-SFT pass@1 **0.75 / 0.78**; generalization loss **0.94 / 0.90**; pass@64 **0.95 / 0.92**. Dataset-level R²: pass@1 0.57 / 0.29; generalization loss 0.88 / 0.79; pass@64 0.87 / 0.57 [measured] — [HTML](https://arxiv.org/html/2510.01624)
  - Instance-level (checkpoint-level) Spearman: pass@1 0.69 / 0.70 vs **pass@64 0.94 / 0.98**. R²: 0.58 / 0.73 vs **0.92 / 0.98** [measured] — [HTML](https://arxiv.org/html/2510.01624)
  - "Generalization loss" means loss on the validation set of the SFT data. It "elevate[s] and eventually flare[s] up" with overtraining. It cannot compare checkpoints trained on different datasets, because "each SFT dataset comes from a different distribution" [measured/opinion] — [HTML](https://arxiv.org/html/2510.01624)
  - Pass@64 uses the unbiased estimator, averaged over 256 samples per problem [recipe] — [HTML](https://arxiv.org/html/2510.01624)
  - Recommended procedure [opinion, backed by the correlations above]: (1) "rule out post-SFT models with both lower performance and higher generalization loss"; (2) rank the rest by pass@large-k; (3) optionally run RL on a few candidates and fit a linear predictor on these metrics to estimate the others — [HTML](https://arxiv.org/html/2510.01624)
- **Weight Ensembling Improves Reasoning in Language Models** (Dang, Baek, Wen, Kolter, Raghunathan; arXiv 2504.10478, COLM 2025). During SFT (Gemma-2-2B and Qwen2.5-0.5B on 30K MetaMath rephrasings, 10 epochs), "Pass@1 continues to improve with longer SFT," but pass@K for K=4 and 32 "tends to peak much earlier on in training". This is diversity collapse [measured] — [HTML](https://arxiv.org/html/2504.10478)
- **SFT Overtraining Predicts Rank Inversion via Entropy Collapse Under RLVR** (Aphale and Liu; arXiv 2606.18487, June 2026; ICML 2026 DL4C workshop). On Qwen2.5-Coder-3B with 5 SFT depths × 3 seeds, pre-RL pass@1 rises with SFT depth, but **peak GRPO pass@10 falls from 0.806 to 0.481**. Pre-RL entropy correlates with the GRPO outcome at **ρ = +0.69**. On DeepSeek-Coder-6.7B, outcomes "compress rather than invert" [measured; small workshop paper, 2 models] — [arXiv abs](https://arxiv.org/abs/2606.18487)
  - A search snippet adds that picking the highest-scoring SFT checkpoint "picks the worst GRPO initialiser in every seed at every depth" (Qwen) [UNVERIFIED: search snippet, not read in the paper] — [ICML page](https://icml.cc/virtual/2026/82731)
- **When RL Fails after SFT: Rejuvenating Model Plasticity** (Liu et al.; arXiv 2606.09932, June 2026). "Checkpoints with excessive SFT often show limited improvement during RL". Over-trained models "produce over-confident token distributions and exhibit sharp parameter landscapes". Proposed fix: base-anchored model fusion plus targeted neuron reset. The abstract gives no numbers [measured per authors; numbers not read] — [arXiv abs](https://arxiv.org/abs/2606.09932)
- **Teaching Thinking Models to Reason with Tools** (Cheng et al., Shanghai AI Lab; arXiv 2605.06326, May 2026), §5.2 "Identifying RL-Ready SFT Checkpoints". They select by **pass@k and rollout length, "instead of training loss"**, aiming for a checkpoint that has "sufficiently learned the substance" but has not absorbed teacher noise. The epoch-1 checkpoint and the epoch-16 checkpoint (whose pass@1 "is even higher than that of the stage-2 [epoch-8] checkpoint") "both eventually collapse during RL training". The epoch-16 checkpoint showed a train–inference mismatch about 5× larger [measured; numbers only in a figure] — [HTML](https://arxiv.org/html/2605.06326)
- **Llama-Nemotron** (NVIDIA; arXiv 2505.00949). For LN-Ultra there was a trade-off between how much SFT was done and later RL success. Higher-scoring SFT checkpoints existed, but they "initialized RL from an earlier checkpoint to improve final RL outcomes". The step is not given [recipe] — [HTML](https://arxiv.org/html/2505.00949)
- **Tülu 3** (Ai2; arXiv 2411.15124). Selection was by downstream eval average, not loss: "we use the best single SFT training run for each model size as our final SFT models" [recipe] — [HTML](https://arxiv.org/html/2411.15124)
- **Phi-4-reasoning** (arXiv 2504.21318). AIME 2024 and GPQA-Diamond were tracked as SFT progress indicators. The paper does not say which checkpoint was selected [recipe] — [HTML](https://arxiv.org/html/2504.21318)
- **AceReason-Nemotron 1.1** (NVIDIA; arXiv 2506.13284). "A certain degree of 'overfitting' may actually enhance test accuracy in long chain-of-thought generation" (attributed to exposure bias) [opinion with measured SFT curves] — [HTML](https://arxiv.org/html/2506.13284)

### Inferences
- The field has converged on: (a) task-metric selection beats loss for the final pick of a *standalone* SFT model (Tülu 3, Phi-4); but (b) for an SFT model that will be RL'd, **post-SFT pass@1 is a weak and sometimes inverted signal**. The better signals are held-out loss (as a veto against overfit checkpoints), pass@k at the RL rollout count or larger, and pre-RL token entropy.
- AceReason's "some overfitting helps" and Quagmires/Aphale's "overtraining hurts RL" do not fully conflict. AceReason trains at very large data scale (up to 2.2M samples), where more epochs still add diversity. With small data (about 3,000 rows, like ours), repeated epochs are the regime where Quagmires saw RL gains saturate or fall.

### Gaps
- No source compares loss-based vs pass@k-based selection **for LoRA** SFT specifically, or for non-math structured-output tasks (all measured work is math or code).
- No source reported a calibrated threshold for "generalization loss has started to rise too much." Quagmires describes it only qualitatively ("flare up").

---

## 2. How many SFT epochs before RL: recipes and numbers from open reports

### Takeaway
Recipes span 1 to 16 epochs. The count depends on data size: big distilled corpora (hundreds of thousands to millions of rows) use 1 to 6 epochs; small curated sets use more. Teams that care about the RL stage deliberately **under-train SFT**. Qwen3 says to "minimize both the number of training samples and the training steps". Llama-Nemotron started RL from an earlier checkpoint. Quagmires found RL gains saturate around 2 epochs, even where SFT scores keep rising to 4 to 8 epochs.

### Cited Findings
- **Quagmires** (arXiv 2510.01624):
  - "One epoch of SFT on unique examples underperforms training on half examples for two epochs, either after SFT or SFT-then-RL" [measured] — [abs](https://arxiv.org/abs/2510.01624)
  - Mistral: SFT scores improve up to 4 epochs, but **RL gains saturate after 2 epochs**. Qwen3: RL performance *degrades* with more SFT, even though post-SFT scores are much higher than the base model's [measured] — [HTML](https://arxiv.org/html/2510.01624)
  - Repeating data for up to 8 epochs beats 2 epochs after SFT but "yields visibly worse outcome after RL". Llama3: repeated data gave +8.75% on MATH-500 after SFT but −1.43% in RL gains; diverse non-repeated data was −5% after SFT but +5.94% after RL [measured] — [HTML](https://arxiv.org/html/2510.01624)
  - Training only on short examples can give better SFT scores but often worse RL outcomes than training on examples of varying lengths [measured] — [abs](https://arxiv.org/abs/2510.01624)
  - Their SFT: LLaMA-Factory, LR 1e-5, global batch 128, max length 8k [recipe] — [HTML](https://arxiv.org/html/2510.01624)
- **Qwen3** (arXiv 2505.09388): the long-CoT cold start aims to build reasoning patterns "without maximizing immediate performance" so "the model's potential is not limited"; "it is preferable to minimize both the number of training samples and the training steps during this preparatory phase" [opinion/recipe]. Reasoning RL then used **3,995 query-verifier pairs**, selected to be "learnable for the cold-start model" and "as challenging as possible". Qwen3-235B-A22B went from AIME'24 70.1 to 85.1 in **170 RL steps** [measured] — [HTML](https://arxiv.org/html/2505.09388)
- **AceReason-Nemotron 1.1** (arXiv 2506.13284): SFT performance "gradually improves from the 1st to the 5th epoch, and begins to plateau around the 5th to 6th epoch" (data scaled from 36K to 2.2M samples) [measured]. A stronger SFT start gives a better result after RL, but the gap narrows: on AIME24 it falls "from an initial 6.6% to 1.6%"; on code from 5.5% to 1.6% [measured] — [HTML](https://arxiv.org/html/2506.13284)
- **Tülu 3 8B SFT**: **2 epochs**, LR 5e-6 (70B: 2e-6), **linear** schedule, warmup ratio 0.03, effective batch 128, max length 4,096. In an earlier ablation, "using 2 epochs works best"; "training for longer did not yield further improvements" [recipe + measured] — [HTML](https://arxiv.org/html/2411.15124)
- **Llama-Nemotron** (arXiv 2505.00949) [recipe]:
  - LN-Nano stage 1 (reasoning only): LR 1e-4, **4 epochs**, batch 256. "Extended training over multiple epochs improves performance, particularly for smaller models."
  - LN-Super: **1 epoch** at a fixed 5e-6 because of compute limits, although small runs suggested gains up to 3 to 4 epochs at 5e-5.
  - LN-Ultra: warmup to 1e-5 then **cosine** decay to 1e-6 with 10% warmup; gradient explosions after epoch 1. "Models need higher learning rates for long reasoning traces," which they attribute to sequence-length-dependent loss averaging.
  - Source: [HTML](https://arxiv.org/html/2505.00949)
- **Phi-4-reasoning** (14B): about **16K steps**, global batch 32, 32K context, LR 1e-5 (grid 1e-6 to 2e-5), linear warmup over 450 steps, about 16B tokens total. Data-mixture weights are expressed as per-source epoch repeat counts. The RL stage (Phi-4-reasoning-plus) was short: **90 GRPO steps** on about 6K problems × G=8, LR 5e-8, KL β=0.001; "training longer gave no further gains" [recipe/measured] — [HTML](https://arxiv.org/html/2504.21318)
- **OpenR1-Distill-7B** (Hugging Face): **5 epochs**, LR 4e-5, total batch 128, max length 32,768, on Mixture-of-Thoughts (350K traces) [recipe] — [model card](https://huggingface.co/open-r1/OpenR1-Distill-7B); [repo](https://github.com/huggingface/open-r1)
- **Tool-integrated reasoning recipe** (arXiv 2605.06326): full fine-tuning, LR 1e-5, **cosine**, warmup 0.1, batch 128; **12 epochs** (Qwen3-4B-Thinking) and **8 epochs** (Qwen3-30B-A3B-Thinking) listed in Table 10 [recipe] — [HTML](https://arxiv.org/html/2605.06326)
- **DeepSeek-R1**: "thousands" of cold-start samples before RL, with no epoch count stated in the part I read. The 800K SFT set has 804,745 samples averaging 5,355 tokens. The "2 epochs" for the 800K stage and the distilled models is commonly quoted but [UNVERIFIED]: I could not reach that section of the HTML — [HTML](https://arxiv.org/html/2501.12948)
- **Olmo 3** (arXiv 2512.13961): they swept 4 SFT learning rates in parallel; about 12 of the SFT wall-clock hours went to "evaluation, merging, and checkpoint confirmation". Section headings state "DPO and SFT both benefit from RL, but DPO remains a better starting point" [recipe; supporting numbers not read] — [HTML](https://arxiv.org/html/2512.13961)

### Inferences
- For a **small dataset** (about 3,000 rows), the epoch question is really a repetition question. Quagmires' evidence (more repetition raises SFT scores but lowers RL gains) applies more directly than AceReason's large-data result. This supports the 1-epoch decision recorded after M16, and suggests checking checkpoints *before* the end of epoch 1 as candidates rather than assuming the last step is best.
- LR scale check: our LoRA LR of 1e-4 matches the usual LoRA range and LN-Nano's full-FT 1e-4. Full-FT recipes use 5e-6 to 4e-5; LoRA typically needs about 10× higher [inference; LoRA-vs-full LR ratio not sourced here].

### Gaps
- I did not find a published SFT-epochs-before-RL ablation for **LoRA**, or for datasets of thousands rather than hundreds of thousands of rows.
- Exact Olmo 3 Think SFT epochs and Olmo 3 RL reference/KL settings could not be read (page truncated).
- DeepSeek-R1 epoch counts [UNVERIFIED].

---

## 3. Schedules: WSD / trapezoidal with cooldowns, cosine vs linear, checkpoint averaging; does a full decay matter before RL?

### Takeaway
Released reasoning-SFT recipes use **linear** (Tülu 3) or **cosine** (Llama-Nemotron, the TIR recipe) decay. I found no published test of WSD-with-cooldown *for SFT before RL*, and no test of whether a fully decayed SFT checkpoint is a better or worse RL start than an undecayed one. The nearest evidence is from pretraining: dropping the decay (WSO) gives flatter minima that **fine-tune better** downstream. **Weight averaging of an early and a late SFT checkpoint (WiSE-FT, δ=0.5) has the most direct evidence** of improving the subsequent RL. Seed soups give about +0.1 to +0.3 points (Tülu 3), not reliably better than the best single run.

### Cited Findings
- **Pre-training LLM without Learning Rate Decay Enhances SFT** (Yano, Kiyono, Kobayashi, Takase, Suzuki; arXiv 2603.16127, Mar 2026; ICLR 2026 poster) [measured]:
  - Warmup-Stable-Only (no decay) has worse pretraining metrics but better post-SFT results: +0.3 (1B) and +1.1 (8B) SFT task average vs the best decay schedule. Mid-training variant: +0.8 / +1.1.
  - "Introducing decay at any stage reduces SFT performance."
  - Decay schedules reach about 2 to 3× higher sharpness (Hessian trace); sharpness vs SFT performance r = −0.709.
  - **No RL experiments.** Multi-stage schedule combinations are left to future work.
  - Source: [HTML](https://arxiv.org/html/2603.16127v1)
- **Rejuvenating Model Plasticity** (arXiv 2606.09932): over-trained SFT models "exhibit sharp parameter landscapes" and lose plasticity for RL. Same flatness argument, applied to SFT→RL [measured per abstract; no numbers read] — [abs](https://arxiv.org/abs/2606.09932)
- **WiSE-FT** (arXiv 2504.10478) [measured]:
  - Interpolate the final SFT checkpoint with the **epoch-1 SFT checkpoint** (not the pretrained model) at δ = 1/2, which "generally performs decently for all of the datasets we've tested".
  - With the interpolated model, "both Pass@1 and Pass@k grow monotonically with SFT steps". It gets 5 to 7% better with test-time scaling on MATH500 (Gemma-2-2B).
  - RL (GRPO) started from the WiSE-FT model reaches higher pass@1 with less data than RL from either the early or the final SFT checkpoint. The early checkpoint with peak pass@4 "scales better than the final checkpoint" but is "subpar compared to WiSE-FT".
  - Their recipe: SFT as long as pass@1 improves → WiSE-FT with an earlier checkpoint → RL.
  - Source: [HTML](https://arxiv.org/html/2504.10478)
- **Tülu 3 seed soups** (8B): single seeds score 59.8 to 60.1; the best 2-seed soup scores 60.2. 70B: best single 72.6 vs best soup 72.5. "The best model soup does not always outperform the best single training run" [measured] — [HTML](https://arxiv.org/html/2411.15124)
- **Olmo 3**: averaged the last 3 checkpoints of the 32B long-context extension run, and merged 2 mid-training seeds (about +1 point on MMLU) [recipe/measured; pretraining-side] — [HTML](https://arxiv.org/html/2512.13961)
- **WSM** (Ant Group; arXiv 2507.17634): replacing LR decay with checkpoint merging beat WSD by +3.5% MATH, +2.9% HumanEval, +5.5% MMLU-Pro; "merge duration" was the most important factor; gains reportedly extend to SFT [UNVERIFIED: search snippet, not read] — [arXiv](https://arxiv.org/abs/2507.17634v1)
- The claim that a WSD cooldown of about 10 to 20% of steps matches cosine (Hägele et al. 2024, arXiv 2405.18392) is known in the pretraining literature [UNVERIFIED: not fetched this session] — [arXiv](https://arxiv.org/abs/2405.18392)

### Inferences
- Given the evidence, a **decayed cooldown branch is not obviously the right RL start**. The flatness argument (WSO paper, Rejuvenation paper) predicts that an undecayed (stable-phase) checkpoint may adapt better under RL. The WiSE-FT result points the same way: an average of an early and a late checkpoint behaves like a flatter, more diverse model. **This is an extrapolation; nobody has run it for SFT→RL.** It is cheap to test with our saved branches: compare RL from (a) a stable-phase checkpoint, (b) its cooldown branch, and (c) an average of early and late adapters.
- For LoRA, averaging two checkpoints should average the merged weight deltas (B·A), not the A and B matrices separately (the product of averages is not the average of products). Concatenating the adapters at half scale is an exact alternative [inference; no source read on LoRA souping].
- Seed soups look like a poor use of compute at our scale. Tülu 3's gains were within noise.

### Gaps
- No measured comparison of WSD vs cosine vs linear **for SFT followed by RL**.
- No measured answer to "does a full decay before RL matter".
- WSM's SFT claims are unread.

---

## 4. Signals that an SFT checkpoint is "RL-ready": pass@k, accuracy band, mixed-correctness fraction, entropy, format

### Takeaway
GRPO learns only from prompts whose rollout group has **mixed rewards**. All-correct or all-wrong groups give zero advantage. The working targets are therefore:
- per-prompt pass rates in an **intermediate band**. Teams drop pass rate 1 (8/8), drop ≥0.75 (Llama-Nemotron), or drop >0.9 between stages (Polaris), and drop 0.
- a data mix skewed slightly to hard ("mirrored J-shape", Polaris).
- healthy entropy: temperature-adjusted entropy about 0.3 (AceReason), entropy floor 0.2 (Skywork-OR1).
- monitoring `frac_reward_zero_std` (TRL).

Theory (Bae et al.): expected improvement is lower-bounded by the variance of per-prompt success, p(1−p), which peaks at p = 0.5.

### Cited Findings
- **Online Difficulty Filtering for Reasoning-Oriented RL** (Bae et al.; arXiv 2504.03380; EACL 2026): expected policy improvement is lower-bounded by the variance of task-level success probabilities, so intermediate difficulty maximizes learning. "Balanced filtering" gives "up to +12% gains in less than half the training steps of standard GRPO" [measured; the abstract gives no numeric band] — [abs](https://arxiv.org/abs/2504.03380)
- **SFT Overtraining Predicts Rank Inversion** (arXiv 2606.18487): with binary rewards, when early GRPO drives success below a threshold **p\*(g)** (for g=8, **p\*(8) = 0.083**), most groups have identical rewards and give no signal. They propose (1) pre-RL entropy triage of checkpoints and (2) an early-GRPO entropy monitor that stops failing runs. **KL-to-reference regularisation and label smoothing did not rescue a collapsed checkpoint** [measured] — [abs](https://arxiv.org/abs/2606.18487)
- **Llama-Nemotron Ultra RL** [recipe]:
  - Pass rates were estimated with 8 responses per prompt from LN-Super, "intentionally discarding prompts with a pass rate of 0.75 or higher".
  - Curriculum: a Gaussian target over pass rate that moves from easy to hard across batches. Reported to stabilize training and raise accuracy.
  - GRPO with 16 rollouts per prompt, temperature 1.
  - Source: [HTML](https://arxiv.org/html/2505.00949)
- **Skywork-OR1** (arXiv 2505.22312) [recipe/measured]:
  - Data filtering: offline, remove prompts with correctness 0 or 1 under the starting model; online, drop prompts solved at rate 1 in the previous stage. Zero-advantage groups are excluded from batches.
  - Entropy: "Faster entropy collapse generally correlates with poorer test performance". Adaptive entropy control with target entropy 0.2.
  - More SGD steps per rollout batch speeds up collapse.
  - Source: [HTML](https://arxiv.org/html/2505.22312)
- **POLARIS** (HKU NLP blog, 2025) [recipe/measured]:
  - Pass rates from 8 samples at temperature 0.6. Remove problems solved 8/8; between stages, remove those with accuracy > 0.9. The target is a mirrored-J distribution (slightly hard-skewed).
  - Ablation on DeepScaleR-40K: removing 8/8 problems (26K left) gave consistent gains. Both keeping all 40K and aggressively filtering to 19K hardest slowed training.
  - Rollout temperature is set where performance starts to fall while diversity is still high (0.7 for R1-Distill-Qwen-7B, 1.4 for Qwen3-4B), then raised each stage to hold diversity.
  - Source: [blog](https://hkunlp.github.io/blog/2025/Polaris/)
- **AceReason-Nemotron 1.1**: "the temperature-adjusted entropy remains around 0.3 typically leads to effective RL training". Training temperatures 0.6 / 0.85 / 1.0 gave AIME24 64.6 / **67.6** / 65.3 and AIME25 52.4 / **56.8** / 56.7. G = 8 or 16 rollouts, 128 prompts per step [measured] — [HTML](https://arxiv.org/html/2506.13284)
- **ProRL** (NVIDIA; arXiv 2505.24864): DAPO-style dynamic sampling filters prompts with accuracy 1 or 0, "as these provide no learning signal". Clip-higher ε_low = 0.2, ε_high = 0.4; rollout temperature 1.2. "Raising temperature alone... only delays the onset of entropy collapse" [recipe/opinion] — [HTML](https://arxiv.org/html/2505.24864)
- **DAPO** (arXiv 2503.14476): dynamic sampling, decoupled clip, token-level loss; 50 on AIME 2024 with Qwen2.5-32B base [measured headline]. Specifics (oversample until the batch is full of non-0/1 groups; ε_high = 0.28; KL removed) [UNVERIFIED: only the abstract was read] — [abs](https://arxiv.org/abs/2503.14476)
- **Qwen3**: RL queries chosen to be "learnable for the cold-start model" and "as challenging as possible". Entropy controlled to "increase steadily or remain stable" [recipe] — [HTML](https://arxiv.org/html/2505.09388)
- **TRL GRPOTrainer docs** [recipe/default]:
  - Defaults: `num_generations = 8`, `loss_type = 'dapo'`.
  - Logged metrics: `frac_reward_zero_std` ("fraction of samples in the generation batch with a reward std of zero... all answers are correct or incorrect"), `entropy`, `clip_ratio/*`, and `kl` (only if β ≠ 0).
  - Source: [docs](https://huggingface.co/docs/trl/main/en/grpo_trainer)
- **Behavior Injection** (Cen et al.; arXiv 2505.18917, NeurIPS 2025): augments SFT data with exploration (reflection) and exploitation (subgoal and analysis) behaviors to make the model "RL-ready". The analysis is based on per-example influence on the GRPO objective. Reported to increase RL gain over the pre-RL model significantly [UNVERIFIED in detail: from search summary; no numbers read] — [arXiv](https://arxiv.org/abs/2505.18917)
- Format compliance as a gate: Llama-Nemotron includes a format reward (think tags on/off) [recipe] — [HTML](https://arxiv.org/html/2505.00949). I found no paper that sets a numeric format-compliance threshold before RL.

### Inferences
- **The arithmetic for our 8 rollouts.** For a prompt with true success rate p, the chance that a group of 8 is mixed (non-zero advantage) is 1 − p⁸ − (1−p)⁸. That gives about 0.99 at p = 0.5, 0.83 at p = 0.8, 0.57 at p = 0.9 and 0.34 at p = 0.95 (my calculation). If our SFT model's choice accuracy is around 85 to 90% and per-prompt pass rates are bimodal (many prompts at 8/8), much of each GRPO batch will be zero-signal. Measure the pre-RL per-prompt pass-rate histogram at the RL temperature, and filter or upweight hard prompts (drop 8/8 as Polaris and Skywork do, or ≥0.75 as Llama-Nemotron does).
- **A practical pre-RL scorecard per candidate checkpoint** (all on val prompts, 8 samples at the RL temperature):
  1. format/parse rate (a hard gate);
  2. mean pass@1 on the verifiable fields (choice, relation, via);
  3. pass@8, and the fraction of prompts with mixed outcomes (what GRPO will actually learn from);
  4. mean token entropy on completions;
  5. held-out SFT loss, as Quagmires' veto (drop checkpoints dominated on both loss and pass@1).

  Prefer the checkpoint with the best pass@8 or mixed fraction among the non-dominated ones, rather than the highest pass@1.
- A structured YAML target with low-entropy boilerplate will have low mean entropy even when the decision tokens are diverse. Entropy measured over the decision fields (choice, relation) may be more informative than whole-completion entropy [inference; untested].

### Gaps
- No published numeric "ideal starting accuracy band" at the checkpoint level. Published bands are per-prompt filters (drop 0 and 1; drop ≥0.75; drop >0.9).
- No source sets an entropy threshold for SFT checkpoints, other than the RL-time targets (0.2 floor; about 0.3 temperature-adjusted).

---

## 5. With KL to the SFT reference in GRPO: does the choice of reference checkpoint change outcomes?

### Takeaway
Most current reasoning-RL recipes **remove the KL term** (TRL's default β = 0; DAPO, Skywork-OR1, AceReason, Quagmires) or **periodically reset the reference** to the current policy (DeepSeek-R1 every 400 steps; ProRL on plateau). I found **no study that varies which SFT checkpoint serves as the KL reference** while holding the policy start fixed. Indirect evidence: in Tülu 3, starting from SFT vs DPO reached the same reward but incurred a larger KL. Skywork found KL (β = 1e-3) hindered gains. A small study found KL did not rescue a collapsed (overtrained) SFT start.

### Cited Findings
- **TRL** default `beta: float = 0.0`. The docs say: "the KL divergence term is not essential for training with GRPO... it has become common practice to exclude it", citing Open-Reasoner-Zero, Dr. GRPO and DAPO. Reference-sync options exist: `sync_ref_model=False`, `ref_model_mixup_alpha=0.6`, `ref_model_sync_steps=512` [recipe/default] — [docs](https://huggingface.co/docs/trl/main/en/grpo_trainer)
- **DeepSeek-R1**: KL coefficient 0.001, and "Every 400 steps, we replace the reference model with the latest policy model" [recipe] — [HTML](https://arxiv.org/html/2501.12948)
- **ProRL**: keeps the KL penalty for "stability and sustained entropy" when starting from a capable SFT/distilled checkpoint (R1-Distill-Qwen-1.5B). It hard-resets the reference (and the optimizer state) "when validation performance stagnates or degrades", because "the KL term may increasingly dominate the loss, leading to diminishing policy updates". At least 3 resets in the reported runs [recipe/opinion] — [HTML](https://arxiv.org/html/2505.24864)
- **Skywork-OR1**: "including a KL loss term hinders performance gains". At β = 1e-3 in stage 2, the KL to the reference "rapidly decrease[d] toward zero" and AIME24 did not improve significantly; they set β = 0 for all released stages [measured] — [HTML](https://arxiv.org/html/2505.22312)
- **Tülu 3 RLVR**: started from the best DPO models. KL β swept over {0.1, 0.05, 0.03, 0.01}; final 8B β = 0.05. "Starting from both SFT and DPO can lead to the same level of verifiable rewards, but starting from SFT would incur a larger KL" at the same β. "Starting from a stronger model usually results in better test set performance" [measured] — [HTML](https://arxiv.org/html/2411.15124)
- **Phi-4-reasoning-plus**: KL β = 0.001 and entropy coefficient 0.001, over only 90 steps [recipe] — [HTML](https://arxiv.org/html/2504.21318)
- **AceReason-Nemotron 1.1**: "We remove KL divergence term as well" [recipe] — [HTML](https://arxiv.org/html/2506.13284)
- **Quagmires RL**: verl GRPO, LR 1e-6, batch 128, 16 rollouts, temperature 1.0, **KL coefficient 0**, entropy coefficient 0.001 [recipe] — [HTML](https://arxiv.org/html/2510.01624)
- **Aphale and Liu**: KL-to-reference regularisation did not rescue a collapsed, overtrained Qwen SFT checkpoint [measured, small] — [abs](https://arxiv.org/abs/2606.18487)

### Inferences
- With KL to the SFT checkpoint, the reference both anchors the policy and pins its entropy near the reference's. If the reference is an overtrained, low-entropy checkpoint, the KL term pulls toward that collapsed distribution. That is an argument for making the reference the same (less-trained or averaged) checkpoint chosen as the policy start, or using a small β with periodic resets (DeepSeek-R1, ProRL).
- Using a *different* checkpoint as reference than as start (for example, an earlier, higher-entropy checkpoint as reference) is untested in the literature I found. It would be a novel ablation, not established practice.
- Our KL-to-SFT design is defensible for a small domain where drift is a risk, but it is a minority choice among recent reasoning-RL reports. Logging `kl` and `frac_reward_zero_std` and watching whether KL "dominates" (ProRL's failure mode) is the established monitor.

### Gaps
- No controlled study of reference-checkpoint choice (same start, different reference).
- Olmo 3's RL reference and KL settings could not be read.

---

## Summary table of recipes (SFT before RL)

| Source | SFT length | SFT LR / schedule | How the RL start was picked | RL KL | Label |
|---|---|---|---|---|---|
| [Tülu 3 8B](https://arxiv.org/html/2411.15124) | 2 epochs ("longer did not help") | 5e-6, linear, warmup 0.03, batch 128 | best single SFT run by eval average; RLVR from the best DPO model | β = 0.05 (swept 0.01 to 0.1) | recipe + measured |
| [Llama-Nemotron](https://arxiv.org/html/2505.00949) | Nano 4 epochs (stage 1); Super 1 epoch; Ultra about 1+ epochs | Nano 1e-4; Super 5e-6 const; Ultra 1e-5 cosine to 1e-6 | Ultra: **earlier checkpoint than the best-scoring SFT** | not stated for reasoning RL | recipe |
| [Qwen3](https://arxiv.org/html/2505.09388) | deliberately minimal samples and steps | n/a | "learnable" but hard RL queries (3,995) | n/a | recipe/opinion |
| [AceReason-Nemotron 1.1](https://arxiv.org/html/2506.13284) | up to 5 to 6 epochs (plateau) | n/a | compared v5 / v7 / R1-Distill; the gap shrinks after RL (6.6 to 1.6 pts) | none | measured |
| [Phi-4-reasoning](https://arxiv.org/html/2504.21318) | about 16K steps × batch 32 (about 16B tokens) | 1e-5, warmup 450 steps | AIME/GPQA tracked | β = 0.001 (90 steps) | recipe |
| [OpenR1-Distill-7B](https://huggingface.co/open-r1/OpenR1-Distill-7B) | 5 epochs | 4e-5, batch 128 | n/a (SFT only) | n/a | recipe |
| [TIR recipe](https://arxiv.org/html/2605.06326) | 8 to 12 epochs | 1e-5 cosine, warmup 0.1 | by **pass@k + rollout length, not loss**; epoch-1 and epoch-16 checkpoints collapsed in RL | n/a | measured (figure) |
| [Quagmires](https://arxiv.org/html/2510.01624) | 2 epochs on half the data > 1 epoch on all; RL gains saturate at about 2 epochs | 1e-5, batch 128 | veto by gen-loss, rank by pass@64 | 0 | measured |
| [WiSE-FT](https://arxiv.org/html/2504.10478) | SFT until pass@1 stops improving | n/a | average the final and epoch-1 checkpoints (δ = 0.5), then RL | n/a | measured |
| [DeepSeek-R1](https://arxiv.org/html/2501.12948) | "thousands" of cold-start samples; 800K stage epochs [UNVERIFIED: 2] | n/a | n/a | 0.001, reference reset every 400 steps | recipe |
