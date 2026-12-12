# How many epochs for SFT / LoRA SFT on a small dataset (few thousand rows of long structured reasoning)

Research notes, 2026-12-12. Scope: epoch count for SFT and LoRA SFT; evidence vs defaults; implications for a
rank-16 LoRA on an 8B model with ~2,000-3,000 rows of ~2,200-token completion-only targets (~4.4-6.6M supervised
tokens per epoch). Items marked **[measured]** come from an experiment with a reported ablation; **[default/recipe]**
means a value someone chose and reported without an epoch ablation; **[recall, not re-fetched]** means stated from
background knowledge and linked to the canonical source but not re-read in this session.

## 1. What instruction-tuning / SFT reports use and find for epoch count, and what ablations exist

### Takeaway
Published recipes cluster at 2-3 epochs for large, diverse instruction mixtures (Tulu 3: 2, with an explicit "longer
did not help"; Llama 2: 2; Alpaca/Vicuna: 3; TRL default 3) and at 5-15 epochs for small curated sets of ~1k rows
(LIMA 15, s1 5, LIMO 15). Very few papers actually ablate epochs; most numbers are recipe choices. The few real
ablations (Tulu 3, Biderman et al. 2024, Kopiczko et al. 2026, Ren et al. 2026) say: big diverse mixtures peak around
2 epochs for full FT, LoRA needs more passes (~4) to peak, and small long-CoT sets keep improving for many epochs.

### Cited Findings
- **Tulu 3 (Nov 2024) [measured, coarse]:** SFT on ~939k rows, 8B: LR 5e-6, linear schedule, warmup ratio 0.03,
  effective batch 128, max length 4,096, **2 epochs**; 70B: LR 2e-6, same otherwise. Authors: "training for longer
  did not yield further improvements, and so used 2 epochs"; Fig. 6 caption "2 epochs works best". LR sweep: "a LR of
  5e-6 with a sum loss works best." — [Tulu 3, arXiv 2411.15124](https://arxiv.org/html/2411.15124)
- **Tulu 3 seed variance [measured]:** 8B SFT average across 5 seeds ranged 59.8-60.1; best 2-run soup 60.2. 70B seeds
  ranged 70.0-72.6 (a 2.6-point spread from seed alone); "the best model soup does not always outperform the best
  single training run". Final SFT model chosen by downstream average, not loss. — [Tulu 3](https://arxiv.org/html/2411.15124)
- **LIMA (May 2023) [default/recipe + observation]:** 1,000 rows, 65B, **15 epochs**, AdamW (β2 0.95, wd 0.1), LR 1e-5
  linearly decayed to 1e-6, no warmup, batch 32, residual dropout rising 0.0 -> 0.3 across layers; checkpoints
  "manually select[ed] between the 5th and the 10th epochs" on a 50-example dev set. — [LIMA, arXiv 2305.11206](https://arxiv.org/html/2305.11206)
- **s1 (Jan 2025) [default/recipe]:** 1,000 long-CoT rows (s1K), Qwen2.5-32B-Instruct, full FT, **5 epochs**, batch 16
  = 315 steps, LR 1e-5, 5% linear warmup then cosine to 0, AdamW β2 0.95, wd 1e-4; 26 min on 16 H100. No epoch
  ablation found in the visible text. — [s1, arXiv 2501.19393](https://arxiv.org/html/2501.19393)
- **LIMO (Feb 2025) [default/recipe]:** 800 rows, Qwen2.5-32B-Instruct, full FT, **15 epochs**, batch 64, LR 5e-6,
  cosine, "deliberately omit the warmup phase", 16,384-token limit. No epoch ablation; only a data-size ablation
  (400-2,000 rows, diminishing returns past 800). — [LIMO, arXiv 2502.03387](https://arxiv.org/html/2502.03387)
- **Hugging Face TRL [default]:** `SFTConfig` defaults `num_train_epochs=3.0`, `learning_rate=2e-5`, linear schedule,
  0 warmup; completion-only loss is on by default for prompt-completion datasets. Docs tip: "When training adapters,
  you typically use a higher learning rate (≈1e-4)". — [TRL SFT Trainer docs (v1.20)](https://huggingface.co/docs/trl/sft_trainer)
- **OpenAI fine-tuning API [default]:** `n_epochs` defaults to `"auto"`, range 1-50; the auto rule as a function of
  dataset size is not documented in the reference. — [OpenAI API reference, fine-tuning jobs](https://developers.openai.com/api/reference/resources/fine_tuning/subresources/jobs/methods/create)
  The current SFT guide gives no epoch guidance; it says "We recommend starting with 50 well-crafted
  demonstrations", describes overfitting as a model that "improves early on but then memorizes the dataset", and
  points to checkpoints as the mitigation; its example job shows `n_epochs: 10`, `batch_size: 1`. — [OpenAI SFT guide](https://developers.openai.com/api/docs/guides/supervised-fine-tuning)
- **Alpaca (Mar 2023) [recall, not re-fetched; default/recipe]:** 52k rows, LLaMA-7B, 3 epochs, LR 2e-5, batch 128. —
  [stanford_alpaca README](https://github.com/tatsu-lab/stanford_alpaca)
- **Vicuna [recall, not re-fetched; default/recipe]:** 3 epochs in the FastChat training script. — [FastChat](https://github.com/lm-sys/FastChat)
- **Llama 2-Chat SFT (Jul 2023) [recall, not re-fetched; default/recipe]:** ~27.5k curated rows, cosine LR 2e-5, wd
  0.1, batch 64, length 4,096, **2 epochs**, loss on answer tokens only. — [Llama 2, arXiv 2307.09288](https://arxiv.org/abs/2307.09288)
- **Biderman et al., "LoRA Learns Less and Forgets Less" (May 2024) [measured]:** trained separate models for 1, 2, 4,
  8, 16 epochs. On Tulu-v2-mix: full FT best at epoch 2 and degrades after; **LoRA needs ~4 epochs** to match full FT on
  MT-bench, GSM8K, MMLU. — [arXiv 2405.09673](https://arxiv.org/html/2405.09673)
- **Kopiczko, Vaze, Blankevoort, Asano, "Data Repetition Beats Data Scaling in Long-CoT SFT" (Feb 2026) [measured]:**
  fixed 51,200-update budget, data 200-51.2k rows, epochs 1-256, Olmo3-7B / Qwen3-4B / Qwen3-8B base models, LR 2e-5
  (3e-5 for 4B), cosine, 10% warmup, batch 1. Olmo3-7B: 16 epochs on 3.2k rows vs 1 epoch on 51.2k rows: GPQA 34.0 vs
  11.5, AIME'24 42.3 vs 17.7; Qwen3-8B GPQA 51.0 vs 21.6. 128 epochs on 400 rows beat 1 epoch on 51.2k by 12-26 points.
  — [arXiv 2602.11149](https://arxiv.org/html/2602.11149)
- **Ren et al., "Rethinking Generalization in Reasoning SFT" (v2 Aug 2026) [measured]:** Qwen3-14B-Base, fixed 640
  steps: 2.5k rows x 8 epochs (AIME24 61.7, GPQA-D 59.9) beat 20k rows x 1 epoch (AIME24 48.0, GPQA-D 46.8); 20k rows x
  8 epochs at larger batch was best (AIME24 66.0, GPQA-D 63.3), so diversity still adds value. Held on Granite-4.1-8B
  and Gemma3-27B too. "Under-optimization may be a more prevalent risk than over-optimization in this regime." Full
  SFT only; LoRA not studied. — [arXiv 2604.06628](https://arxiv.org/html/2604.06628)

### Inferences
- Recipes and data size go together: ~1M-row mixtures at 2 epochs and ~1k-row curated sets at 5-15 epochs both come to
  roughly a few hundred to a few thousand optimizer steps. A 2-3k-row set sits between the two. Under full-FT evidence
  that points to more than 1 epoch, and under LoRA evidence it points to more still.
- 3 is a framework default (TRL/Transformers) carried into Alpaca/Vicuna-era recipes, not a measured optimum.

### Gaps
- OpenAI's `"auto"` epoch rule is undocumented in the pages read. An older OpenAI guide said (recall, not re-fetched)
  that the default was 4 epochs and advised adding 1-2 epochs if the model under-follows the training data, or removing
  1-2 if outputs lose diversity. Treat that as unverified.
- Llama 3 / 3.1 SFT epoch counts were not checked. Anthropic and Google fine-tuning docs were not checked.
- No source found that ablates epochs for **LoRA on a few-thousand-row, narrow, long structured-reasoning task**
  specifically. The closest are Biderman (LoRA, 100k-row code/math sets) and Kopiczko/Ren (full FT, long-CoT).

## 2. Multi-epoch SFT: memorization, overfitting, validation-loss divergence vs downstream accuracy

### Takeaway
Several sources measure the same thing: held-out loss/perplexity rises (looks like "overfitting") while generation
quality or task accuracy keeps improving for several more epochs. Over-training does happen, but it shows up as falling
**task** accuracy and degenerate outputs (long responses, broad out-of-domain drops), usually only after many epochs,
high LR or no LR decay. Repetition has limits: in pretraining about 4 epochs is nearly free, and in long-CoT SFT gains
plateau once training token accuracy reaches ~100%.

### Cited Findings
- **LIMA [observation]:** "perplexity does not correlate with generation quality"; held-out perplexity "negatively
  correlates with the model's ability to produce quality responses" (perplexity rose with more steps while quality
  rose). — [LIMA](https://arxiv.org/html/2305.11206)
- **Kopiczko et al. 2026 [measured]:** validation loss rises while accuracy improves ("overfitting paradox"); train
  loss -> 0, validation entropy drops (overconfident on held-out trajectories). Olmo3-7B training token accuracy is
  75.7% at 1 epoch, 98.0% at 16, 100% at 32. Downstream average ~38.5-38.9% at 16-64 epochs, 38.4% at 128 (plateau).
  Qwen3-4B peaks at 16 epochs (25.7%) and falls to 12.4% at 128 (a smaller model over-trains sooner). Proposed stopping
  signal: training token accuracy, since gains plateau at full memorization. Authors say the mechanism is unexplained.
  — [arXiv 2602.11149](https://arxiv.org/html/2602.11149)
- **Kopiczko et al., important caveat [measured]:** much of the gain is **termination**: 1-epoch models finish ~24% of
  generations and 32-epoch models ~89%; GPQA accuracy *conditioned on terminating* is roughly flat (43.0 / 45.7 / 40.6
  at 1 / 4 / 16 epochs). Training on incorrect traces did not hurt peak scores. — [arXiv 2602.11149](https://arxiv.org/html/2602.11149)
- **Ren et al. 2026 [measured]:** "dip-and-recovery": performance first drops, then recovers and can exceed base; OOD
  benchmarks dip deeper and recover more slowly; response length rises early then shrinks as performance recovers. A
  short 1-epoch protocol gave weak or negative OOD gains, which the authors attribute to under-training. Clearest
  over-fitting: LR 1e-4, constant LR, 16 epochs (broad OOD and in-domain drops, rising length). The 1.7B model gained
  little at any length. — [arXiv 2604.06628](https://arxiv.org/html/2604.06628)
- **Muennighoff et al., data-constrained scaling (May 2023, pretraining) [measured]:** "training with up to 4 epochs of
  repeated data yields negligible changes to loss compared to having unique data. However, with more repetition, the
  value of adding compute eventually decays to zero." — [arXiv 2305.16264](https://arxiv.org/abs/2305.16264)
- **Biderman et al. 2024 [measured], target-domain accuracy by epoch (1/2/4/8/16):**
  - Code (HumanEval): full FT .302/.464/.470/.497/.416; LoRA r=16 .197/.275/**.358**/.338/.324; r=256 .299/.385/**.498**/.437/.466.
  - Math (GSM8K): full FT .604/.641/.642/.619/.599; LoRA r=16 .447/.528/**.580**/.578/.569; r=64 .527/.588/.624/.624/.595.
  - LoRA r=16 gained +8-10 points from epoch 1 to 2 and another +5-8 from 2 to 4, then plateaued or declined slightly by 8-16.
  — [arXiv 2405.09673](https://arxiv.org/html/2405.09673)

### Inferences
- The user's pattern (epoch 2 "mostly refit training rows" by validation loss, yet +6 points on the hardest sub-task)
  is the documented pattern, not an anomaly. Validation loss on long targets is dominated by many low-information
  tokens (format, restated facts) and penalizes growing confidence; it can rise while the few decision-bearing tokens
  improve.
- Kopiczko's termination result suggests a check: was the +6 from the model *finishing* or *formatting* more often
  (fewer parse failures, fewer missing verdicts) rather than better reasoning? Compare accuracy conditioned on a valid
  parse at epoch 1 vs 2 before attributing the gain to reasoning.
- A 2-3k-row LoRA r=16 run is far from the "100% token accuracy" saturation regime after 1-2 epochs. Logging training
  `mean_token_accuracy` (TRL logs it) gives a cheap saturation signal.

### Gaps
- None of the multi-epoch long-CoT studies use LoRA; the Biderman epoch tables use 100k-row datasets, so the step count
  per epoch is ~40x larger than in a 2.5k-row run.
- No source found on multi-epoch SFT for **structured YAML-like** outputs or analogical / case-based reasoning
  specifically.

## 3. LoRA-specific: learning-rate interaction, epochs and forgetting, LoRA Without Regret, QLoRA

### Takeaway
LoRA's best LR is ~10x full FT's (more for very short runs), and at a fixed epoch count low-rank LoRA learns more
slowly: it needed ~4 epochs where full FT peaked at ~2. In exchange it forgets less, and rank 16 barely forgets even
at 16 epochs. Thinking Machines (Sep 2025) found that high-rank LoRA matches full FT on small/medium instruction and
reasoning sets when LR is ~10x and batch size modest, but it ran only single-epoch experiments.

### Cited Findings
- **Biderman et al. 2024 [measured], learning rates:** best LoRA LRs in a 2-epoch sweep were 5e-4 (code) and 2e-4
  (math) vs full FT 5e-5 / 1e-5, so LoRA's optimum is about 10x higher. LRs used: LoRA r=16/64 2e-4 (code), 1e-4 (math);
  Tulu-v2-mix LoRA 1e-4 vs full FT 5e-6. α = 2r; all modules; dropout 0.05. Recommendation: sweep 1e-5 to 5e-4 and
  pick the highest stable LR; target all modules. — [arXiv 2405.09673](https://arxiv.org/html/2405.09673)
- **Biderman et al. 2024 [measured], forgetting by epoch (avg HellaSwag/ARC-C/WinoGrande; 1/2/4/8/16):**
  - Code IFT: full FT .595/.579/.512/.446/.414; **LoRA r=16 .653/.648/.652/.646/.609**; r=256 .655/.659/.631/.552/.517.
  - Math IFT: full FT .598/.599/.590/.572/.559; **LoRA r=16 .628/.617/.616/.616/.596**.
  - Tulu-v2-mix: full FT forgetting score .660 at epoch 2 -> .621 at epoch 6; LoRA r=16 holds at .657.
  - Higher rank learns more and forgets more. — [arXiv 2405.09673](https://arxiv.org/html/2405.09673)
- **Thinking Machines, "LoRA Without Regret" (John Schulman et al., 29 Sep 2025) [measured]:** optimal LoRA LR ~10x
  full FT (fitted multiplier 9.8 across 14 Llama/Qwen models); anecdotally ~15x for short runs (<~100 steps), because
  the effective LoRA LR rises during training as B grows. Optimal LR is nearly rank-independent (<2x change from rank 4
  to 512). Low-rank LoRA "falls off the minimum-loss curve when the adapter runs out of capacity"; below that
  capacity, small-to-medium instruction/reasoning sets match full FT. Apply LoRA to all layers, especially MLP;
  attention-only underperforms. LoRA tolerates large batches less well than full FT. Experiments were **single-epoch**
  with constant LR, no warmup/cooldown; **no multi-epoch results**. — [Thinking Machines blog](https://thinkingmachines.ai/blog/lora/)
- **QLoRA (May 2023):** hyperparameters found at 7B "generalize (including number of epochs)" to larger models except
  LR and batch size (33B/65B: LR halved, batch doubled); LoRA dropout 0.05 "useful for small models (7B, 13B)"; rank
  does not matter much when LoRA covers all layers; α fixed and LR searched instead; "strong MMLU performance does not
  imply strong chatbot performance". — [arXiv 2305.14314](https://arxiv.org/html/2305.14314)
  [recall, not re-fetched]: Guanaco 7B/13B used LR 2e-4 and 33B/65B 1e-4, constant schedule, trained by steps
  (~1,875 on OASST1) rather than epochs. — same source, Appendix B.2 (not read this session).

### Inferences
- For rank-16 LoRA on 2-3k rows, epoch count and LR trade off: one epoch at a conservative LR (for example 1e-5 to 2e-5,
  copied from full-FT recipes) is very likely under-trained. Before comparing 1 vs 2 vs 3 epochs, check that LR is in the
  1e-4 to 5e-4 LoRA range. If the LR is already high, the Biderman curves predict a peak near epoch 2-4 for r=16.
- At ~2.5k rows and a typical effective batch of 16-32, one epoch is ~80-160 optimizer steps. That is the
  short-run regime where Thinking Machines says LoRA wants an even higher LR multiplier, and where one epoch gives
  little time to train at all.
- Rank 16 is the forgetting-safe end of Biderman's tables: general-benchmark retention was nearly flat to epoch 8.
  Forgetting is a weak argument against 2-4 epochs at r=16, though it should still be measured for this task.

### Gaps
- No ablation found of LoRA LR x epochs jointly on small data. Thinking Machines is single-epoch; Biderman sweeps LR
  only at 2 epochs.
- Granite-specific LoRA guidance (IBM docs) not checked.

## 4. Does validation loss pick the right checkpoint, or should selection use task accuracy?

### Takeaway
Use a task metric on held-out data. Every source that compares the two finds loss-based selection worse or
uninformative for SFT generation quality, though one careful 2026 study finds the size of the gain is small (under 1
point) and often not distinguishable from just keeping the final checkpoint. Keep the selection set separate from the
reported test set.

### Cited Findings
- **LIMA:** no intrinsic metric worked; checkpoints chosen manually on a 50-example dev set. — [LIMA](https://arxiv.org/html/2305.11206)
- **Instruct-SkillMix (Aug 2024) [measured, via search snippet]:** choosing the minimum-validation-loss checkpoint
  gave AlpacaEval 2.0 LC win rate 16.5% vs 29.77% when selecting on a task-based validation metric. — [arXiv 2408.14774](https://arxiv.org/pdf/2408.14774)
- **Chang, Zhang, Wu, "From Checkpoint Variation to Selection Gains in SFT" (29 Sep 2026) [measured]:** 60 math SFT
  trajectories, 19 configs. Generation-accuracy selection beat matched NLL (validation-loss) selection by 0.71 and 0.85
  pp. Growing the validation set from 32 to ~305-313 examples added +0.32 pp (95% CI [0.10, 0.56]). Gains over simply
  keeping the final checkpoint were **unresolved** (not statistically distinguishable) in math and cross-domain tests.
  — [arXiv 2609.36569](https://arxiv.org/abs/2609.36569)
- **Agent SFT (2026) [measured, via search snippet only]:** epoch-1 checkpoint usually had the lowest validation loss;
  the best downstream dev checkpoint always came from epoch 3 or later. — [arXiv 2607.04574](https://arxiv.org/pdf/2607.04574) (not opened; verify)
- **Kopiczko et al. 2026:** "validation loss is not a reliable indicator of reasoning performance" in long-CoT SFT. —
  [arXiv 2602.11149](https://arxiv.org/html/2602.11149)
- **Tulu 3:** final SFT checkpoints chosen by downstream average across seeds. — [arXiv 2411.15124](https://arxiv.org/html/2411.15124)

### Inferences
- The user's setup already keeps every checkpoint (every 50 steps). Running the task eval (choice accuracy per arm or
  relation) on val at each saved checkpoint is the evidence-based selection rule. Validation loss works as a sanity
  alarm (divergence, collapse), not as the stopping rule.
- Chang et al. warn that with small validation sets, checkpoint-to-checkpoint differences of about 1 point are within
  noise. A +6-point gain on one sub-task deserves a check against its sample size (binomial CI, or several seeds) before
  it decides the epoch count. Tulu 3's seed spread (up to 2.6 points at 70B) gives a sense of the noise floor.

### Gaps
- The 2607.04574 and Instruct-SkillMix numbers come from search snippets, not full reads.

## 5. LR schedules that interact with epochs (WSD, cosine) and checkpoint averaging

### Takeaway
Little direct SFT evidence was found. What exists: decayed schedules (cosine/linear) are safer for long multi-epoch
runs than constant LR; Tulu 3 found seed soups help only sometimes. WSD-with-branch-cooldowns for SFT epoch selection
was not found in the literature this session.

### Cited Findings
- **Ren et al. 2026 [measured]:** a 16-epoch cosine run stayed stable or kept improving; a 16-epoch **constant-LR** run
  degraded late on part of the OOD suite; constant LR 1e-4 for 16 epochs over-fit most clearly. Dip-and-recovery also
  appeared under constant LR, so it is not a cosine artifact. — [arXiv 2604.06628](https://arxiv.org/html/2604.06628)
- **Recipes:** LIMA linear decay 1e-5 -> 1e-6, no warmup; s1 5% warmup + cosine to 0; LIMO cosine, no warmup; Tulu 3
  linear with 3% warmup; Kopiczko cosine with 10% warmup. — sources in section 1.
- **Thinking Machines:** constant LR, no warmup/cooldown in all LoRA sweeps (chosen for comparability, not shown
  optimal). — [blog](https://thinkingmachines.ai/blog/lora/)
- **Tulu 3 model soups [measured]:** best 2-seed soup 60.2 vs best single 60.1 (8B); 72.5 vs 72.6 (70B); "the best
  model soup does not always outperform the best single training run." — [arXiv 2411.15124](https://arxiv.org/html/2411.15124)
- **Biderman et al.:** for continued pretraining, each duration got "its own learning-rate cooldown"; they did not use
  one schedule and read off intermediate checkpoints. — [arXiv 2405.09673](https://arxiv.org/html/2405.09673)

### Inferences
- Under a cosine/linear schedule set for N epochs, the epoch-1 checkpoint of a 2-epoch run is **not** the same as a
  1-epoch run: it has not cooled down and its LR is still high. Comparing "epoch 1 vs epoch 2" inside one 2-epoch run
  therefore understates epoch 1. A fair comparison trains separate 1-, 2- and 3-epoch runs (cheap at this size), or uses
  a constant/WSD schedule with a short decay branched from each candidate checkpoint.
- Biderman's per-duration cooldowns are the methodological precedent for this.

### Gaps
- No SFT-specific WSD study or checkpoint-averaging (EMA, LAWA, soup across epochs) study for LoRA was found this
  session. WSD evidence is mostly from pretraining (MiniCPM, DeepSeek) and was not fetched.

## 6. Does longer training increase forgetting of general capabilities, or damage calibration?

### Takeaway
Forgetting grows with epochs for full FT and high-rank LoRA. Rank-16 LoRA is nearly flat through 8 epochs in the one
systematic study. Under a fixed update budget, epoch scaling on less data forgets less than single passes over more
data. Long-CoT SFT can raise safety risk (attack success) independent of epoch count. Calibration evidence is mixed: some
papers find SFT (especially extended training) makes models overconfident, and one 2026 paper argues SFT itself
preserves calibration while RL/DPO hurt it.

### Cited Findings
- **Biderman et al. 2024 [measured]:** see forgetting tables in section 3. Full FT code-IFT retention fell .595 -> .414
  over 1 -> 16 epochs; LoRA r=16 .653 -> .646 at epoch 8, .609 at 16. — [arXiv 2405.09673](https://arxiv.org/html/2405.09673)
- **Kopiczko et al. 2026 [measured]:** both epoch scaling and data scaling reduce MMLU vs base; epoch scaling forgets
  less at a matched update budget (numbers only in Fig. 5). Validation entropy drops with epochs, meaning more
  confidence on held-out trajectories. — [arXiv 2602.11149](https://arxiv.org/html/2602.11149)
- **Ren et al. 2026 [measured]:** long-CoT math SFT substantially raised HEx-PHI attack success on Qwen3-14B/8B and
  InternLM2.5-20B; no-CoT SFT on the same Q/A hurt far less. Self-rationalization correlated with attack success
  (Pearson r = 0.979 across checkpoints). — [arXiv 2604.06628](https://arxiv.org/html/2604.06628)
- **Calibration, per epoch [measured, via search snippet]:** fine-tuning for 10 epochs and measuring after each, the
  PRR calibration metric dropped by up to 0.290 between consecutive epochs; the authors advise factoring calibration
  into the epoch choice. — [arXiv 2604.08974](https://arxiv.org/pdf/2604.08974)
- **Calibration, SFT practices [via search snippet]:** "common SFT practices significantly degrade LLM model
  calibration"; label smoothing proposed as a fix. — [arXiv 2508.00264](https://arxiv.org/pdf/2508.00264v1)
- **Calibration, over-tuning [via search snippet]:** models fine-tuned too far "shift into the non-calibratable regime".
  — [arXiv 2505.01997](https://arxiv.org/html/2505.01997v3)
- **Contrary view [via search snippet]:** SFT "promote[s] calibration through maximum-likelihood estimation" while
  DPO and PPO/GRPO-style RL degrade it. — [arXiv 2603.06604](https://arxiv.org/html/2603.06604)

### Inferences
- In the user's setting the reply has no numeric confidence, so calibration damage would show up indirectly: a sharper,
  less diverse policy. That matters for the planned GRPO stage, since 8 rollouts need diversity to give a learning
  signal, and an over-sharpened SFT start can stall RL. This is a reason to prefer the earliest checkpoint that reaches
  the accuracy plateau over the most-trained one. It is an inference; no source above measured SFT epochs -> GRPO
  outcome.
- At r=16, general-capability forgetting from 2-3 epochs is likely small per Biderman, but measure it rather than assume.

### Gaps
- Calibration papers were read only from search snippets; their models, data sizes and whether they used LoRA were not
  verified.
- No source found linking SFT epoch count to downstream RL (GRPO) effectiveness or rollout diversity.

---

### Overall implication for ~2-3k-row, rank-16 LoRA SFT of a narrow reasoning skill (inference, synthesized from the above)
1. The evidence leans toward **more than 1 epoch**. LoRA r=16 took ~4 epochs to peak in Biderman (on far larger data);
   small-data reasoning SFT keeps improving for 5-16+ epochs in full-FT studies; and one epoch of ~100-160 steps is the
   under-training regime Ren et al. warn about. The user's own +6 points at epoch 2 is consistent with this.
2. **Do not decide on validation loss.** Its rise during epoch 2 is the expected pattern (LIMA, Kopiczko). Select on
   task accuracy per relation at saved checkpoints, with confidence intervals.
3. **Run separate 1/2/3(/4)-epoch runs**, each with its own decay, rather than reading epoch 1 off a 2-epoch cosine run.
   Check that LR is in the LoRA range (~1e-4 to 5e-4) first.
4. **Watch for over-training signals:** training token accuracy near 100%, longer or degenerate outputs, falling
   accuracy on held-out relations or general benchmarks, and lower sample diversity before RL.
5. **Separate format gains from reasoning gains** (Kopiczko's termination effect). Compare accuracy on parseable
   replies across epochs.
