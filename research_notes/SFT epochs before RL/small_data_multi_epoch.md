# Single- vs multi-epoch SFT for small models (<=14B) on small data (<=10k rows), LoRA especially: 2025-2026 evidence update

Scope note: this file adds to an earlier note that already covers Tulu 3, LIMA, s1, LIMO, Biderman et al. 2024, Kopiczko et al. 2026 ("Data Repetition Beats Data Scaling"), Ren et al. 2026 ("Rethinking Generalization in Reasoning SFT"), Tu et al. 2020 and LoRA Without Regret. Those are not re-summarized here. Context: rank-16 LoRA SFT of Granite 4.2 8B, ~3,000 rows of ~2,000-token structured-reasoning targets, minority relationships (~25% of rows depart from the case), targets partly self-generated, with GRPO to follow. Evidence labels: [measured] = a number from an experiment; [recipe/default] = a stated default or practice; [opinion] = an argument or claim without a direct ablation. [UNVERIFIED] = taken from a search snippet or abstract only, without reading the result in the paper. Search budget: about 20 tool calls (search engine plus arXiv abstract/HTML pages and two ACL PDFs). Not every paper's full text was read; what was read is stated per item.

## Q1. LoRA (rank 8-64) on 7-14B models with 1k-10k rows: how does performance change from 1 to 2 to 3+ epochs?

### Takeaway
I found no new 2025-2026 paper with a clean 1/2/3+ epoch sweep for rank 8-64 LoRA on a 7-14B model with 1k-10k rows. The closest new evidence comes from full-SFT-then-RL studies at 4-12B (Kang et al. 2025, "Quagmires"). In those studies, extra SFT epochs keep raising the SFT score up to about 4-8 epochs, but the score **after RL** stops improving at about 2 epochs on Mistral-NeMo-12B and gets worse on Qwen3-4B-base. So for a pipeline that does SFT and then RL, 1-2 epochs is better supported than 3+. Practitioner defaults are still "1-3 epochs, tune on validation", and the epoch counts in individual papers run from 1 to 10 with no ablations behind them.

### Cited Findings
- [measured] "Quagmires in SFT-RL Post-Training: When High SFT Scores Mislead and What to Use Instead" (Kang, Kuchnik, Padthe, Vlastelica, Jia, Wu, Ardalani; arXiv 2510.01624, 2 Oct 2025, preprint). Setup: Llama3-8B-Instruct, Mistral-NeMo-12B-Instruct and Qwen3-4B-base, full SFT then GRPO RLVR on math, seven benchmarks, more than 1M A100 GPU-hours. SFT budgets are in billions of tokens (bins of <2B, 2-5B and 5-20B tokens), so the data is much larger than 10k rows. Read in the HTML.
  - Training "for up to 8 epochs leads to better SFT performance than training on the same data for 2 epochs (4x compute) but yields visibly worse outcome after RL" (Fig. 4 left).
  - Mistral-NeMo-12B: SFT "continues to improve with up to 4 epochs where the final performance after RL saturates after 2 epochs." Qwen3-4B-base: post-RL performance "degrades with SFT training" (Fig. 4).
  - Llama3-8B-Instruct on MATH-500 (App. A.1, Fig. 6): repeated data gives +8.75% on the SFT score but −1.43% after RL, compared with non-repeated data. The non-repeated run scored 5% lower after SFT and finished +5.94% after RL.
  - Abstract: at a fixed budget, "one epoch on unique examples typically underperforms half the examples over two epochs", both after SFT and after SFT+RL. So a little repetition (2 epochs) helps; a lot of repetition helps SFT and hurts RL.
  - — [arXiv 2510.01624](https://arxiv.org/abs/2510.01624), [HTML](https://arxiv.org/html/2510.01624v1)
- [measured, but not an ablation in the small-data sense] LESS (Xia et al. 2024; included only because it was the one direct small-data LoRA epoch statement this search found). It tried more epochs on small selected subsets with LoRA on 7B models, saw no gain, and used 4 epochs throughout. [UNVERIFIED: from a search summary, not read in the paper] — [arXiv 2402.04333](https://arxiv.org/pdf/2402.04333)
- [recipe/default] Epoch counts reported in 2025-2026 LoRA papers at about 7B, none with an epoch ablation:
  - Qwen2.5-7B, LoRA, fewer than 5,000 instances, 8 epochs, chosen when training loss levelled off (arXiv 2512.16183).
  - LoRA safety alignment of 7B reasoning models: 10 epochs for LoRA vs 5 for full FT (arXiv 2507.17075).
  - LLaMA2-7B and Qwen2-7B: 3 epochs (arXiv 2509.25414).
  - [UNVERIFIED: search summaries] — [2512.16183](https://arxiv.org/pdf/2512.16183), [2507.17075](https://arxiv.org/pdf/2507.17075), [2509.25414](https://arxiv.org/pdf/2509.25414)
- [recipe/default] Unsloth LoRA hyperparameter guide: 1-3 epochs. For most instruction datasets, more than 3 gives diminishing returns and raises the risk of overfitting. An older version of the page said more than 3 "is generally not optimal unless you want your model to have much less hallucinations but also less creativity." [UNVERIFIED: search summary] — [Unsloth guide](https://docs.unsloth.ai/get-started/fine-tuning-guide/lora-hyperparameters-guide)
- [recipe/default] Predibase hyperparameter best practices: "start with 3 epochs and adjust based on validation performance". [UNVERIFIED: search summary] — [Predibase docs](https://docs.predibase.com/guides/fine-tuning/hyperparameter-best-practices)
- [measured, LoRA as a baseline] Lin et al., "SFT Doesn't Always Hurt General Capabilities" (ICLR 2026). On MedCalc (10.1k train rows; Qwen2.5-3B, Qwen3-4B, Gemma3-4B), LoRA was the weakest learner of the target task at both learning rates tested:
  - lr 1e-6: domain 0.181 for LoRA vs 0.534 for full SFT.
  - lr 5e-6: domain 0.266 vs 0.558.
  - Caveat: these learning rates suit full fine-tuning and are probably far too low for LoRA (LoRA usually needs roughly 10x the full-FT learning rate). So this measures an LR mismatch at least as much as LoRA's capacity.
  - — [arXiv 2509.20758v3](https://arxiv.org/html/2509.20758v3)

### Inferences
- Quagmires is the most decision-relevant new result for "how many SFT epochs before GRPO". The SFT checkpoint with the best SFT/val score is often not the best starting point for RL; about 2 epochs was where post-RL performance saturated. This was measured with full SFT on math, at much larger token budgets than ~6M target tokens (3,000 rows × ~2,000 tokens), so it transfers only as direction, not as a number.
- For LoRA in particular, epoch count and learning rate are confounded. The Lin et al. LoRA rows show that LoRA at a full-FT learning rate barely learns. A LoRA run that "needs 3+ epochs" may only be under-scaled in LR.
- Because there are no small-data LoRA epoch sweeps at 7-14B, the most reliable answer for this project is an in-house sweep: save checkpoints at end of epoch 1, 2 and 3, and score each on the eval metric and on short GRPO probes (see Q2).

### Gaps
- No 2025-2026 paper found that sweeps 1/2/3/4 epochs for rank 8-64 LoRA on a 7-14B model with 1k-10k rows and reports held-out task accuracy. LESS's statement is from 2024 and was not verified in its text.
- Quagmires' exact dataset sizes per run and its Fig. 4/5 curve values were not readable as text (they are in figures).

## Q2. Memorization of training targets with multi-epoch SFT on small data: regurgitation, loss of held-out generalization, and how to detect it

### Takeaway
New work treats rising held-out loss as a feature to measure, not as something to stop on. In Quagmires, held-out "generalization loss" (and Pass@large-k) predicted post-RL performance much better than the SFT score did: Spearman about 0.90-0.94 vs 0.75-0.78. Held-out loss rises ("flares up") with extra epochs, and that rise tracks the loss of RL headroom. Separately, Kaplan et al. 2026 show that once multi-epoch SFT starts fitting content the model did not already know, held-out accuracy drops by about 15 pp. Self-distillation against an epoch-1 snapshot avoids most of that drop.

### Cited Findings
- [measured] Quagmires (arXiv 2510.01624):
  - Validation loss on held-out reasoning examples rises and eventually "flare[s] up" with more epochs, correlating with lower RL gains (Sec. 3.1, Fig. 5).
  - Predicting post-RL performance at dataset level (Spearman): generalization loss gives 0.94 (Llama3-8B) and 0.90 (Mistral-NeMo-12B); the SFT Pass@1 baseline gives 0.75 and 0.78 (Table 1).
  - R² (50/50 split, 100 repeats): 0.88±0.09 and 0.79±0.26 for generalization loss, vs 0.57±0.29 and 0.29±0.38 for Pass@1 (Table 2).
  - Pass@64 gives Spearman 0.90-1.00 across SFT budget bins (Tables 8, 10).
  - Instance level, Spearman rises from 0.69 to 0.94 (Llama3) and 0.70 to 0.98 (Mistral) (Tables 3/4).
  - — [HTML](https://arxiv.org/html/2510.01624v1)
- [measured] Kaplan, Gekhman, Zhu, Rozner, Reif, Swayamdipta, Hoiem, Schwartz, "Why Fine-Tuning Encourages Hallucinations and How to Fix It" (arXiv 2604.15574 v3, 25 Sep 2026). Setup: Qwen2.5-1.5B/7B and Llama-3.1-8B; EntityQuestions with 8,000 known-fact and 8,000 unknown-fact training rows; lr 5e-5, batch 16. Read in part (first half of the HTML).
  - In the first 1-2 epochs the model learns the QA format and peaks at 93% on held-out facts. When it then starts memorizing the new (unknown) facts, held-out accuracy falls by about 15 pp. Training on known facts only leaves held-out accuracy stable.
  - Fix: self-distillation, with an epoch-1 snapshot of the model as teacher (λ=1, τ=0.5). The drop shrinks to about 2 pp, and new-fact acquisition stays within 1.5 pp of SFT.
  - Final held-out accuracy: 0.91 for self-distillation; 0.78-0.84 for ℓ2, EWC, LoRA and weight decay.
  - Alpaca (15k rows, 4 epochs): held-out factual accuracy falls 7.4 pp under SFT vs 1.7 pp under self-distillation.
  - Mechanism: hidden-state drift rises to about 5% within epoch 1 in every condition; under SFT on overlapping names it keeps climbing to about 11%.
  - — [arXiv 2604.15574v3](https://arxiv.org/html/2604.15574v3)
- [measured] Zuo et al., "Train Smarter, Not Longer: Memorization-Guided Data Reuse for Efficient LLM Training" (arXiv 2607.04969, ICLR 2026 DATA-FM workshop).
  - Proposes "Memorization Window" signals built from loss-retention dynamics and downstream scores, to decide when to repeat data.
  - Reports that performance keeps improving with repetition "far beyond current practice," past the usual 4-epoch limit.
  - Context: pretraining-scale LLM training, not small-data SFT. Model and data sizes not read (abstract only). [UNVERIFIED beyond the abstract]
  - — [arXiv 2607.04969](https://arxiv.org/abs/2607.04969)
- [measured] "Rote Learning Considered Useful: Generalizing over Memorized Data in LLMs" (arXiv 2507.21914). Models can generalize from memorized facts to held-out prompt variants, so memorization is not automatically the end of generalization. [UNVERIFIED: search summary] — [arXiv 2507.21914](https://arxiv.org/html/2507.21914)
- [opinion/measured] "SFT Memorizes, RL Generalizes" (Chu et al., arXiv 2501.17161, 2025). SFT tends to memorize and generalizes poorly out of distribution, but is still needed to stabilize output format before RL. [UNVERIFIED: search summary] — [arXiv 2501.17161](https://arxiv.org/pdf/2501.17161)

### Inferences
- Detecting memorization in this setup:
  1. Track per-token NLL on a held-out val set, split by relationship and by target segment (enumeration vs weighing/verdict), at every saved checkpoint. A rising val loss while train loss falls is the Quagmires warning sign for RL headroom.
  2. Track Pass@k (k = 8, matching GRPO's group size) on val; Quagmires found Pass@large-k predicts post-RL results.
  3. Check verbatim regurgitation directly: greedy-decode training prompts and measure n-gram overlap with the training target. Then do the same on val prompts against their nearest training target (same anchor or same skeleton). A large gap means memorization rather than learned procedure. (This is a suggested check, not from a paper.)
- Kaplan et al. suggest the harm comes from fitting content the base model does not already "know". Structured-reasoning targets about natsec decisions contain many case-specific facts. If extra epochs mainly drive memorization of the gold W/V text for specific scenarios, expect held-out drops of the same kind.

### Gaps
- No 2025-2026 paper found that measures verbatim regurgitation of SFT targets as a function of epoch for LoRA at 7-14B on <10k rows.
- Quagmires' curves for epochs 1-8 are in figures only; no numeric val-loss-per-epoch values were extracted.

## Q3. Minority / hard patterns: do rare patterns in SFT data need more epochs?

### Takeaway
The new evidence is thin and indirect, and it points two ways:
- Under low-rank LoRA, examples that conflict with the majority pattern can show *increasing* loss during training ("unlearning"). That effect is largely absent under full FT. So more epochs of LoRA do not reliably teach a minority pattern and can push it further away.
- Curriculum or ordering methods give small gains (about 2.4%).
- "Incomplete learning" work reports that SFT often fails to internalize specific supervised instances even when aggregate metrics look fine.

I found no study that directly measures whether a 25%-minority decision pattern in LLM SFT needs more epochs.

### Cited Findings
- [measured] Steele, "Annotation Entropy Predicts Per-Example Learning Dynamics in LoRA Fine-Tuning" (ACL 2026 Student Research Workshop). Setup: SNLI/MNLI with ChaosNLI entropy; 4 encoders plus Qwen2.5-1.5B and Qwen2.5-3B (classification head); LoRA rank 4 and 16 vs full FT and IA3; 5 epochs; cosine schedule with 6% warmup. Read in the PDF.
  - Annotation entropy correlates positively with per-example area under the loss curve in all 25 conditions (Spearman ρ=0.06-0.43). Decoder-only Qwen shows ρ=0.35-0.42.
  - The correlation ordering is r=4 < r=16 < full FT.
  - Under LoRA, "contested examples exhibit unlearning: their gold-label loss increases during training, a pattern that is largely absent under full fine-tuning and IA3", and this was also seen on both Qwen decoders.
  - The author attributes it to "the low-rank subspace's inability to simultaneously satisfy both groups' loss landscapes" (it happens despite high gradient alignment). The author suggests higher ranks or loss reweighting if contested examples matter.
  - Caveats: classification, not generative SFT; models ≤3B.
  - — [ACL Anthology 2026.acl-srw.11](https://aclanthology.org/2026.acl-srw.11.pdf)
- [measured] Hu et al., "Fine-Grained Data Ordering Improves Fine-Tuning for Large Language Models" (Findings of ACL 2026). Scores each example's difficulty from its relevance to the current model and reorders data within every epoch. Average +2.4% over baselines in continued pretraining and small-scale SFT. Read only the abstract and introduction in the PDF. — [ACL Anthology 2026.findings-acl.1021](https://aclanthology.org/2026.findings-acl.1021.pdf)
- [measured] A 2026 ACL paper defines "incomplete learning": SFT fails to internalize particular supervised instances even when benchmarks look fine. The failure is common across model families, domains and datasets, and one listed cause is "left-side forgetting" of earlier instances. [UNVERIFIED: search snippet; title and paper id not confirmed] — [ACL Anthology search hit 2026.findings-acl.405 / 2026.acl-long.1393](https://aclanthology.org/2026.findings-acl.405.pdf)
- [measured] "Unforgettable Generalization in Language Models" (arXiv 2409.02228): the first points learned are typically the last forgotten, and learning order may depend more on the model's initial state than on example difficulty. [UNVERIFIED: search snippet] — [arXiv 2409.02228](https://arxiv.org/pdf/2409.02228)
- [measured] Quagmires: training only on the shortest examples gave faster SFT gains but "significantly lower" post-RL performance. On Qwen3-4B-base, Longest plus 10k Longest/10k Shortest gave the best post-RL results (App. A.3). This bears on Peter's "answer length" shortcut-cue concern. — [HTML](https://arxiv.org/html/2510.01624v1)
- [measured] Zhang, Wu, Li, "Selecting Diverse SFT Traces Improves Post-RL Generalization" (arXiv 2609.33780, Sep 2026). Selecting route-diverse SFT traces raised OLMo3-7B's pass@8 by 16.9 points on environments held out from SFT, and gave up to +6.2 mean pass@8 on 10 math benchmarks. The authors argue that diverse SFT yields both successes and failures on more prompts, so group-relative RL has a learning signal on more of them. Epoch counts not read. [abstract only] — [arXiv 2609.33780](https://arxiv.org/abs/2609.33780)

### Inferences
- The minority relationships here (flip, distinguished, not_governed at about 25%) are like "contested" examples: the same surface input (a served case) maps to "follow" most of the time and "depart" some of the time. Steele's LoRA result suggests a low-rank adapter may fit the majority "follow" mapping and *raise* loss on the departures as epochs go on. The fix it suggests is rank or reweighting, not more epochs. Logging per-relationship train and val loss per checkpoint would show this directly: if minority-relationship loss rises while majority loss falls, extra epochs are hurting.
- Diversity and post-RL signal (2609.33780, Quagmires) argue for keeping the SFT model *uncertain enough* on minority relationships that GRPO's 8 rollouts include both choices. Over-fitting the majority pattern with more epochs would collapse that variance.

### Gaps
- No direct LLM-SFT study of "rare decision pattern at X% frequency vs epochs needed". The Steele result is classification at ≤3B, and the "incomplete learning" paper's details were not read.

## Q4. Self-generated / on-policy (low-perplexity) targets vs teacher-written targets: does it change how many epochs are useful?

### Takeaway
There is strong and growing evidence that low-perplexity (self-generated or on-policy) targets cause much less forgetting and often *better* target-task accuracy than ground-truth or teacher targets, at matched training. Self-distillation methods (SDFT, GCD, Kaplan et al.'s epoch-1 snapshot teacher) make this explicit. I found no paper that sweeps epochs separately for self-generated vs teacher-written targets. The indirect implication cuts both ways:
- Low-perplexity targets produce small gradients, so each epoch moves the model less and more epochs are tolerable.
- The high-perplexity tokens in the targets (the parts the model did not write) are where both learning and forgetting concentrate.

A late-2026 counterpoint (Joshi, Srebro, Malach) says that vanilla SFT with a lower learning rate and batch size matches self-distillation on retention.

### Cited Findings
- [measured] Wu, Tam, Lin, Chen, Sun, Lee, "Mitigating Forgetting in LLM Fine-Tuning via Low-Perplexity Token Learning" (arXiv 2501.14315 v7, 10 Dec 2025). LoRA, lr 2e-5. Models: Gemma 2 IT 2B/9B, Llama 3 8B Instruct, Mistral 7B Instruct, OLMo 2 7B Instruct. Small datasets, e.g. MBPP with 374 train rows. Read in the HTML; epoch count not found in the part read.
  - Llama 3 8B, mean sequence perplexity of targets: MBPP ground truth 4.83 vs self-output 1.16; MATH 2.45 vs 1.34.
  - Llama 3 8B on MBPP: ground-truth targets gave BWT (non-target change) −34.71% and TI (target change) −2.23%; self-output gave +3.09% / +1.55%.
  - Llama 3 8B on MATH: −14.12 / −17.83 for ground truth vs +0.31 / +9.55 for self-output.
  - Gemma 2 2B on MBPP: −38.19 / −21.76 vs −8.10 / +5.70.
  - Selective Token Masking (drop ground-truth tokens with perplexity >2.5, about 20-24% of tokens) mostly recovers this: Llama 3 8B MBPP −0.16 / +3.20.
  - Masking random or low-perplexity tokens instead does much worse.
  - Filtering with a different model (9B filtering for 2B) is worse than self-filtering.
  - At lr 1e-7 the baseline forgets little (BWT −1.6), so learning rate interacts strongly.
  - — [arXiv 2501.14315v7](https://arxiv.org/html/2501.14315v7)
- [measured] Ren et al., "I Learn Better If You Speak My Language" (EMNLP 2024). LLM-generated responses train better partly because the model is more "familiar" with them (lower pre-training perplexity), and they help preserve other reasoning abilities. [UNVERIFIED: search summary] — [ACL Anthology 2024.emnlp-main.571](https://aclanthology.org/2024.emnlp-main.571/), [arXiv 2402.11192](https://arxiv.org/abs/2402.11192)
- [measured] Yang et al. 2024, SDFT (arXiv 2402.13669): the seed model rewrites the target responses in its own words, and those rewrites serve as training targets, which reduces forgetting by "bridging the distribution gap". [UNVERIFIED: search summary] — [arXiv 2402.13669](https://web3.arxiv.org/pdf/2402.13669v2)
- [measured] "Self-Distillation Enables Continual Learning" (arXiv 2601.19897, Jan 2026): a demonstration-conditioned copy of the model acts as teacher, giving on-policy targets. It reports higher new-task accuracy than SFT and "substantially" less forgetting. [UNVERIFIED: search snippet, numbers not read] — [arXiv 2601.19897](https://arxiv.org/html/2601.19897v1)
- [measured] Zhu, An, Liu, et al., "Self-Distillation for Supervised Fine-Tuning" (GCD; arXiv 2610.25497, Oct 2026). The teacher is the same model with the gold response in context; the student matches its per-token distribution on the gold tokens with forward KL, instead of SFT's one-hot target. The abstract says this improves new-task accuracy over SFT and "generally reduces degradation" on general benchmarks (Qwen and Llama). Numbers, sizes and epochs not read (abstract only). — [arXiv 2610.25497](https://arxiv.org/abs/2610.25497)
- [measured] Kaplan et al. 2026 (see Q2): the self-distillation teacher is the *epoch-1 snapshot*. One epoch of plain SFT, then distillation against it, kept held-out accuracy within about 2 pp of peak vs about 15 pp lost under continued SFT. — [arXiv 2604.15574v3](https://arxiv.org/html/2604.15574v3)
- [measured/opinion] Joshi, Srebro, Malach, "Tune for Retention, Not Just Gain: SFT Forgets Far Less than You Think" (arXiv 2611.34579, 25 Nov 2026). The abstract says lower learning rate and batch size "can yield similar gains with little to no forgetting", and that vanilla SFT tuned for both gain and retention is competitive with SDFT. Details not read (abstract only). — [arXiv 2611.34579](https://arxiv.org/abs/2611.34579)
- [measured] Lin et al. (ICLR 2026), TALR (Token-Adaptive Loss Reweighting): down-weights hard (low-probability) target tokens. Most target tokens have probability near 1.0; "hard" means p<0.2.
  - At lr 1e-6 on MedCalc (averaged over three 3-4B models): standard SFT domain/general 0.534/0.692; TALR 0.501/0.717.
  - At 5e-6: standard 0.558/0.381; TALR 0.542/0.502.
  - — [arXiv 2509.20758v3](https://arxiv.org/html/2509.20758v3)

### Inferences
- The project's SFT targets are mixed-perplexity. In each target:
  - The enumerations (F, Q, K), the maps and the verdict's choice/relation/via are gold written by Luna and by code.
  - W and V were written by base Granite after a gold prefill, so they are near-on-policy.
  - Expected under base Granite: high NLL on the gold prefill segments, especially the minority-relationship choices, and low NLL on the Granite-written W/V.
- Consequences:
  - (a) Most of the gradient, the learning and the forgetting come from the Luna/code-written tokens.
  - (b) The near-on-policy W/V tokens should tolerate multiple epochs with little drift.
  - (c) A cheap, decision-relevant measurement before choosing epochs: per-segment mean NLL of the targets under base Granite (and under the epoch-1 adapter), split by relationship. If minority-relationship verdict tokens are still high-NLL after epoch 1, those are the under-learned tokens. If they reach low NLL while val NLL on the same segment rises, that is memorization.
- Kaplan et al.'s recipe maps onto this pipeline: 1 epoch of SFT, then further epochs as self-distillation against the epoch-1 snapshot (or simply stop at 1-2 epochs). It addresses exactly the "fits unknown content and loses held-out accuracy" failure, but adds implementation cost.
- STM's lesson (2501.14315) is that the high-perplexity *gold* tokens drive forgetting. But here the gold choice/relation tokens are exactly what must be learned, so masking them is not an option. Masking or down-weighting high-NLL tokens only in the *free-prose* parts that Luna wrote is an option.

### Gaps
- No paper found that compares 1 vs 2 vs 3 epochs for self-generated vs teacher targets on the same task.
- The SDFT-2026 and GCD numbers were not read.
- Joshi et al.'s learning-rate/batch values and model sizes were not read.

## Q5. Interaction with learning rate and schedule for LoRA (more epochs vs higher LR; WSD / cooldown)

### Takeaway
New evidence makes learning rate, not epoch count, the main lever for the trade-off between gain and forgetting:
- Lin et al. (ICLR 2026): lower LR keeps general ability with little domain loss.
- Joshi/Srebro/Malach (Nov 2026): lower LR and batch size give "little to no forgetting".
- Wu et al.: at lr 1e-7 forgetting nearly disappears.

For LoRA, the LR has to be about an order of magnitude above full-FT values or the adapter barely learns (Lin et al.'s LoRA rows). I found no 2025-2026 small-data LoRA study of WSD or cooldown schedules versus epoch count.

### Cited Findings
- [measured] Lin et al., ICLR 2026 (arXiv 2509.20758). MedCalc (10.1k train rows), averaged over Qwen2.5-3B, Qwen3-4B and Gemma3-4B:
  - Standard SFT, domain/general: 0.534/0.692 at lr 1e-6 vs 0.558/0.381 at lr 5e-6. A 5x LR increase bought +0.024 domain for −0.311 general.
  - The authors say earlier strong degradation claims "predominantly arise under relatively large learning rates", and that a smaller LR does not remove degradation in all cases.
  - — [arXiv HTML v3](https://arxiv.org/html/2509.20758v3), [ICLR 2026](https://iclr.cc/virtual/2026/poster/10007107)
- [measured] Lin et al., LoRA rows at the same LRs: domain 0.181 (1e-6) and 0.266 (5e-6), far under full SFT. This is consistent with LoRA needing a much higher LR. — [arXiv HTML v3](https://arxiv.org/html/2509.20758v3)
- [measured] Wu et al. (arXiv 2501.14315), LoRA: at lr 1e-7 the ground-truth baseline on Llama 3 8B gives BWT −1.6, TI +1.33; at the main lr 2e-5 it gives BWT −34.71. — [arXiv 2501.14315v7](https://arxiv.org/html/2501.14315v7)
- [measured/opinion] Joshi, Srebro, Malach (arXiv 2611.34579): lower LR and batch size give similar gains with little to no forgetting. [abstract only] — [arXiv 2611.34579](https://arxiv.org/abs/2611.34579)
- [measured] Steele (ACL SRW 2026): cosine schedule with 6% warmup, 5 epochs. The LoRA "unlearning" of contested examples appears under this schedule; no schedule ablation. — [ACL Anthology](https://aclanthology.org/2026.acl-srw.11.pdf)
- [measured] Fixed-budget comparisons in Quagmires (1 epoch on N unique vs 2 epochs on N/2) imply the number of updates matters more than unique rows. They did not vary LR jointly with epochs in the parts read. — [HTML](https://arxiv.org/html/2510.01624v1)

### Inferences
- "More epochs" and "higher LR" are partly substitutes for LoRA. A one-epoch LoRA run that looks undertrained may be fixed by LR rather than a second pass. Given the RL-headroom evidence (Q1/Q2), a 1-epoch run at a well-tuned LoRA LR is the better first try than 2+ epochs at a low LR, but this is untested in this setting.
- The gen1 observation (M16: epoch 2 mostly refit training rows) is consistent with Quagmires and Kaplan et al.: past the point where format and procedure are learned, extra passes go into fitting target-specific content, at the cost of held-out and RL headroom.
- Suggested, cheap-to-run check (not from a paper): use a constant-LR or WSD schedule with checkpoints every 50 steps, plus a short linear cooldown branch from the epoch-1 and epoch-2 checkpoints. Score each branch on val per relationship and with a GRPO probe (Pass@8 on val). This separates "needs more steps" from "needs the LR annealed".

### Gaps
- No 2025-2026 study found of WSD or cooldown schedules for small-data LoRA SFT, or of joint LR × epoch sweeps for LoRA at 7-14B.
- The LR sweep values in Lin et al.'s Figure 1 and Joshi et al.'s concrete LR/batch settings were not read.
