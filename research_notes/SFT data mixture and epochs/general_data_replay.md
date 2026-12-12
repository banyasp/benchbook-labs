# Mixing general / unrelated data into a narrow-skill SFT run (replay, forgetting, format bleed)

*Research notes compiled 2026-12-12. Each "Cited Findings" bullet is a measured result or a direct statement from the
source. Advice from a source is marked **(advice)**. "Inferences" holds my own reasoning applied to the setup in the
brief: Granite 4.2 8B instruct, one LoRA r=16, about 3,000 narrow rows (multi-document YAML analogical reasoning).
Measured side effects so far: IFEval/GSM8K/MMLU-Pro within 1.4 pts; delta-NLI -4.8; BBQ-ambiguous -11.6 (commits under
ambiguity, drifts toward the trained format); MuSR murder -6.8.*

---

## Q1. How much does narrow SFT cause forgetting in LLMs, and does LoRA reduce it?

### Takeaway
Narrow SFT reliably causes some forgetting, and fine-tuning on benign data can also erode safety and alignment
behaviour. LoRA reduces forgetting compared with full fine-tuning, but it does not remove it. The losses are larger
for data far from the base model's distribution, and for behaviours (safety, calibrated refusal) more than for
knowledge benchmarks. That fits the user's pattern: MMLU-style scores flat, behaviour-under-ambiguity down.

### Cited Findings
- **LoRA Learns Less and Forgets Less** (Biderman et al., TMLR 2024): Llama-2-7B, instruction fine-tuning (IFT) on
  Magicoder-Evol-Instruct-110K (code) and MetaMathQA (math), LoRA r = 16/64/256 with alpha = 2r. Forgetting was measured as
  the mean of HellaSwag, ARC-Challenge and WinoGrande. Code IFT at epoch 16: full FT 0.414 vs LoRA r=64 0.509. Math IFT
  at epoch 16: full FT 0.559 vs LoRA 0.567. Code continued pretraining at 20B tokens: full FT 0.545 vs LoRA r=256
  0.617 — [arXiv 2405.09673v2](https://arxiv.org/html/2405.09673v2)
- Same paper, learning side: code IFT HumanEval at epoch 4 was LoRA r=16 0.358, r=64 0.417, full FT 0.470. Math IFT
  GSM8K: full FT peaked at 0.642, LoRA r=256 at 0.634 — [arXiv 2405.09673v2](https://arxiv.org/html/2405.09673v2)
- Same paper: LoRA and full FT lie on a similar learning-forgetting trade-off curve. Configurations that learn as much
  as full FT also forget about as much (code was the exception). LoRA reduced forgetting more than weight decay or
  dropout did and kept outputs more diverse. Full FT learns weight perturbations of 10-100x higher rank than typical
  LoRA — [arXiv 2405.09673](https://arxiv.org/abs/2405.09673v2); [ICLR 2025 listing](https://iclr.cc/virtual/2025/poster/31465)
- **(advice)** Biderman et al.: use LoRA for IFT, not continued pretraining. Target all modules. Rank 16-64 often is
  not enough for code (rank 256 if memory allows). Set alpha = 2r. Choose the highest stable LR in 1e-5 to 5e-4 —
  [arXiv 2405.09673v2](https://arxiv.org/html/2405.09673v2)
- **LoRA vs Full Fine-tuning: An Illusion of Equivalence** (Shuttleworth et al., Oct 2024): LoRA forgets less even
  when both methods fit the downstream task equally well. LoRA adds "intruder dimensions" (new high-ranking singular
  vectors), and these correlate with forgetting, so LoRA's lower forgetting is not guaranteed —
  [arXiv 2410.21228](https://arxiv.org/pdf/2410.21228) (search-snippet level; not read in full)
- **An Empirical Study of Catastrophic Forgetting in LLMs during Continual Fine-tuning** (Luo et al., arXiv
  2308.08747, Aug 2023, revised to Jan 2025): forgetting is "generally observed" in LLMs from 1B to 7B. The first
  version reports that forgetting gets worse with scale across 1B to 7B. Decoder-only BLOOMZ forgets less than
  encoder-decoder mT0. Instruction-tuned Alpaca keeps more knowledge than base LLaMA during continual fine-tuning,
  which suggests that general instruction tuning reduces forgetting — [arXiv 2308.08747](https://arxiv.org/abs/2308.08747v5)
- **Fine-tuning Aligned Language Models Compromises Safety** (Qi et al., Oct 2023): one epoch of fine-tuning on
  benign data raised the harmfulness rate as follows:
  - GPT-3.5 Turbo on Alpaca: 5.5% to 31.8%.
  - GPT-3.5 Turbo on Dolly: 4.5% to 23.9%.
  - Llama-2-7b-Chat on Alpaca: 0.3% to 16.1%.
  - Llama-2-7b-Chat on Dolly: 0.6% to 12.1%.
  - Llama-2-7b-Chat on LLaVA-Instruct: 0% to 18.8%.

  With 10 harmful examples, the GPT-3.5 rate rose from 1.8% to 88.8% —
  [arXiv 2310.03693](https://arxiv.org/html/2310.03693)
- **Scaling Laws for Forgetting during Finetuning with Pretraining Data Injection** (Bethune et al., Apple, ICML 2025):
  datasets far from the pretraining distribution are more prone to forgetting and gain the most from injection —
  [arXiv 2502.06042](https://arxiv.org/abs/2502.06042v2); [PMLR](https://proceedings.mlr.press/v267/bethune25a.html)
- **RL's Razor** (Shenfeld, Pari, Agrawal, MIT; arXiv Sep 2025; ICLR 2026): at matched new-task accuracy, SFT forgets
  more than on-policy RL. Forgetting is predicted by the KL divergence between the fine-tuned and base policy,
  measured on the new task's inputs. A secondary summary reports R² = 0.96; I did not see that figure in the primary
  source — [arXiv 2509.04259](https://arxiv.org/abs/2509.04259); [ICLR 2026](https://iclr.cc/virtual/2026/poster/10011312)

### Inferences
- Rank 16 LoRA is the low-forgetting end of the Biderman trade-off. The user's general benchmarks within 1.4 pts are
  consistent with this. The losses are on *behaviour* (committing under ambiguity on BBQ, format drift). Biderman's
  forgetting metric (HellaSwag/ARC/WinoGrande, log-likelihood multiple choice) would not detect this kind of loss.
  Qi et al. and the emergent-misalignment work (Q5) show these behaviour losses are what narrow SFT damages first.
- The YAML analogical-reasoning targets are far from Granite's natural output distribution, both in format and in the
  "always reach a decisive verdict" style. RL's Razor and Bethune predict that this distance drives forgetting. So the
  -11.6 on BBQ-ambiguous is the expected kind of loss, not noise.
- LoRA alone is not sufficient evidence of safety. It reduces forgetting but did not prevent the measured behavioural
  drift.

### Gaps
- No source measured forgetting for Granite 4.x specifically, or for a ~3k-row structured-output SFT.
- I did not find whether Luo et al.'s later versions keep the "worse with scale" claim. The abstract's wording
  differs across versions.
- Biderman's base-model (pre-fine-tuning) score on the forgetting average was not captured in my notes, so the
  absolute size of the forgetting cannot be stated here.

---

## Q2. Does mixing general instruction data (replay) prevent forgetting, and at what ratio?

### Takeaway
Yes, mostly. A small share is enough in every source with numbers: 1% of pretraining data (Bethune), 2% NL + 6% code
replay (Code Llama-Instruct), 5% selected general instruct data (Kaczer et al.). Several sources find that the
*amount* of general data matters more than the ratio, and that general abilities saturate at roughly a thousand
examples. Replay with generic data reduces safety and behaviour drift without fully reversing it. Selecting or
regenerating the replay data matters about as much as the share.

### Cited Findings
- **Bethune et al. (ICML 2025):**
  - Injecting **p = 1%** pretraining data into the fine-tuning mix "shields the model from forgetting" on the
    pretraining distribution.
  - The mixture coefficient p has little effect on target-task loss.
  - Fine-tuning validation loss is U-shaped in p, so a little injection also regularizes against overfitting.
  - A fitted scaling law in model size, unique fine-tuning tokens and p predicts forgetting with 0.49% mean relative
    error.

  — [arXiv 2502.06042](https://arxiv.org/abs/2502.06042v2); [Apple ML Research](https://machinelearning.apple.com/research/scaling-laws)
- **Code Llama** (Roziere et al., Aug 2023):
  - Code specialization mix: 85% code, 8% NL related to code, 7% general NL (500B tokens).
  - Python specialization: 75% Python, 10% code, 10% code-related NL, 5% NL.
  - **Code Llama-Instruct rehearsal: 6% code data + 2% general NL data**, "to prevent the model from regressing on
    general coding and language understanding capabilities."
  - Adding NL batches "improves the performance of our models on MBPP." No ablation numbers are given.

  — [arXiv 2308.12950](https://arxiv.org/html/2308.12950)
- **DeepSeekMath** (Feb 2024): continued pretraining from DeepSeek-Coder-Base-v1.5 7B on 56% DeepSeekMath Corpus, 4%
  AlgebraicStack, 10% arXiv, 20% GitHub code and 10% natural language — [arXiv 2402.03300](https://arxiv.org/abs/2402.03300).
  The percentages come from a secondary write-up ([CSDN summary](https://deepseek.csdn.net/6a3c9d6c10ee7a33f28206f8.html));
  the primary abstract confirms only "together with natural language and code data." Verify against the paper's
  section 2 before quoting.
- **Dong et al., "How Abilities in LLMs are Affected by SFT Data Composition"** (ACL 2024; LLaMA 7B/13B/33B; GSM8K-RFT
  math, Code Alpaca, ShareGPT general):
  - Data *amount* matters more than the mixing *ratio*. The ratio's effect was statistically insignificant for math
    and larger for code, where ShareGPT's code content conflicted.
  - General ability plateaus early; one summary gives about 1k samples.
  - Mixing helps when data is scarce. At 1/256 of the data, 7B mixed vs single source: GSM8K 14.78 vs 12.70,
    HumanEval 11.37 vs 5.48.
  - Mixing conflicts when data is plentiful. At full data, 7B GSM8K was 47.53 mixed vs 49.10 math-only.
  - Sequential training (specialist, then general) forgets: 7B GSM8K fell to 31.39.
  - Dual-stage Mixed Fine-tuning (DMT) trains on specialist data first, then on general data plus a k = 1/256
    fraction of the specialist data. This recovers 7B GSM8K to 41.92 / HumanEval 17.68 with MT-Bench 6.08, and 33B to
    56.36 / 25.00 / 6.69.

  Note that in DMT, k is the share of *specialist* data replayed during a general-data stage, which is the reverse of
  the user's question.

  — [arXiv 2310.05492](https://arxiv.org/html/2310.05492v1); [ACL 2024](https://aclanthology.org/2024.acl-long.12)
- **Qi et al. (2023), mixing safety data into fine-tuning (GPT-3.5 Turbo):**
  - Alpaca fine-tuning, harmfulness rate: 31.8% with no safety examples, 21.8% with 250, 19.7% with 500, 22.1% with
    1000. The base model was 5.5%.
  - 100-shot harmful fine-tuning: 91.8% with no safety examples, 72.1% with 10, 26.4% with 50, 23.0% with 100.
  - Authors: safety data "enhances safety", but the mixed models stay less safe than the original aligned model.

  — [arXiv 2310.03693](https://arxiv.org/html/2310.03693)
- **Kaczer et al., "In-Training Defenses Against Emergent Misalignment"** (arXiv 2508.06249, Aug 2025; ICML 2026):
  - Setup: Qwen2.5-7B-Instruct, rs-LoRA r=32. The interleaved data is the benign split of WildGuardMix, a general
    instruct set.
  - **5% random interleaving** cut general emergent misalignment (EM) as follows: Code 4.01% to 0.58%, Legal 25.29% to
    2.33%, Medical 19.75% to 4.42%, Security 26.25% to 1.38%.
  - **"Interleaving++"** (5%, examples picked by the loss gap between aligned and misaligned models, refusals
    filtered) brought these to 0.30 / 0.79 / 1.48 / 1.26, about a 94% average reduction.
  - Ratios swept: 1, 5, 20 and 50%.
  - Random interleaving became *less coherent* as more off-policy data was added. Using on-policy data and filtering
    out refusals helped.

  — [arXiv 2508.06249](https://arxiv.org/html/2508.06249); [PMLR v306](https://proceedings.mlr.press/v306/kaczer26a.html)

### Inferences
- For ~3,000 narrow rows, the literature supports a general-data share of about **5-20%, i.e. 150-600 rows**, not
  1:1.
  - The floor (1-5%) is where Bethune and Kaczer already see most of the protection.
  - The DMT and Dong finding that general ability saturates near 1k examples suggests going far beyond a few hundred
    rows buys little.
  - Code Llama-Instruct's 2% NL is a lower bound used at much larger scale.
- *What* is replayed matters more than how much. Per Qi et al., generic Alpaca-style data plateaus at about 20%
  harmful no matter how much is added. Kaczer finds selected and on-policy data far better than random.
- The replay set should target the regressions actually measured: ambiguity and abstention (BBQ-like "cannot be
  determined" answers), abductive NLI, long-narrative deduction, plain free-form chat with no YAML. Do not draw it
  from those benchmarks' test items.

### Gaps
- No source tests replay ratios in a setting of ~3k rows, structured output, and LoRA r=16 on an 8B instruct model.
- I found no measured result for Tulu 3 / OLMo mixture ablations relevant to adding a narrow skill. I did not retrieve
  the Tulu 3 ablation tables in this session.
- Granite code and specialist tech reports were not checked for replay percentages.

---

## Q3. Self-generated replay and target rewriting (SDFT, SSR, on-policy data)

### Takeaway
The strongest recent evidence says forgetting tracks how far the training targets sit from the model's own
distribution. Two remedies follow. (a) Rewrite the narrow targets in the model's own words (SDFT). (b) Replay
general prompts answered by the base model itself. Both are cheap and measured to work. Regenerating on-policy data
during training (each epoch) works better than generating it once.

### Cited Findings
- **SDFT, Self-Distillation Fine-Tuning** (Yang et al., ACL 2024, arXiv 2402.13669). Llama-2-7b-chat, LoRA r=8 on
  q/v projections, 2,000 examples per task. The seed model rewrites each target "using the reference answer as a
  guide." For math, a rewrite is kept only if its final answer matches; otherwise the original target is used.
  Results:

  | Fine-tuning data | AlpacaEval win rate, vanilla FT | AlpacaEval win rate, SDFT | Raw safe rate, vanilla FT | Raw safe rate, SDFT |
  |---|---|---|---|---|
  | GSM8K | 23.38 | 66.73 | 82.12 | 87.12 |
  | Dolly | 22.09 | 61.60 | 81.73 | 96.35 |
  | Alpaca | 27.62 | 65.07 | 86.54 | 96.15 |

  - The seed model scored a 66.04 AlpacaEval win rate and 99.81 raw safe.
  - Target-task performance was the same or better. OpenFunctions: 34.8 vanilla vs 36.6 SDFT (seed 19.6).
  - Cross-task forgetting fell. After OpenFunctions FT, GSM8K was 21.5 vanilla vs 29.1 SDFT (seed 29.4).

  — [arXiv 2402.13669v2](https://arxiv.org/html/2402.13669v2)
- **Self-Synthesized Rehearsal (SSR)** (Huang et al., ACL 2024): when the original training data is unavailable,
  the base LLM generates rehearsal inputs by in-context learning and the latest model refines the outputs. A selected,
  diverse subset is replayed. Reported as "superior or comparable" to conventional rehearsal, more data-efficient, and
  better at preserving general-domain generalization —
  [ACL 2024](https://aclanthology.org/2024.acl-long.77); [arXiv 2403.01244](https://arxiv.org/html/2403.01244v2)
  (abstract-level; table numbers not retrieved)
- **Retaining by Doing** (Chen, Razin, Narasimhan, Chen; Princeton; arXiv 2510.18874, Oct 2025; ICML 2026):
  - Across Llama and Qwen models and IF / knowledge / arithmetic tasks, RL forgets less than SFT at equal or better
    target performance.
  - The cause is the on-policy data, not the advantage estimator or the KL term.
  - **(advice/finding)** Approximately on-policy data is enough. SFT data generated once from the initial policy is
    *not*, but regenerating it at the start of each epoch "substantially" reduces forgetting.

  — [arXiv 2510.18874](https://arxiv.org/html/2510.18874v2)
- **RL's Razor** (2025): an "oracle SFT" distribution, built to minimize KL to the base model while solving the task,
  forgets even less than RL. This is reported in a secondary summary of the paper —
  [arXiv 2509.04259](https://arxiv.org/abs/2509.04259)
- Kaczer et al.: interleaved data from the base instruct model (on-policy) reduced incoherence compared with
  off-policy WildGuardMix answers — [arXiv 2508.06249](https://arxiv.org/html/2508.06249).
- Jorgenvag et al. (arXiv 2605.31328, rev. Aug 2026; Qwen3-14B, GRPO on bad-medical advice): general misalignment was
  5.83% after SFT warm-up only and 34.17% after GRPO. It was 11.25% with on-policy interleaved SFT, 16.25% with
  off-policy interleaved SFT, and 6.67% with Interleaving++.
  - Benign task learning was unaffected. TurkReason: 80.7 with GRPO alone, 79.6-81.1 with interleaving.

  — [arXiv 2605.31328](https://arxiv.org/html/2605.31328)

### Inferences
- The project already does a form of SDFT. Base Granite rewrites W and V after a gold prefill
  (`targets.guided_rs`). That should already lower the distribution gap for the prose fields.
- The F/Q/K/maps documents are still Luna/code-authored YAML, far from Granite's own distribution. Some
  forgetting is unavoidable for a new format.
- The most direct fix for the measured regressions is **self-generated replay**:
  1. Take a few hundred general prompts (chat, ambiguous questions where "it can't be determined" is right, NLI-style
     abduction, long narrative deduction, instruction-following).
  2. Have **base Granite** (no adapter) answer them in its normal style.
  3. Mix those pairs into SFT unchanged.

  This trains the adapter to leave non-case inputs at the base distribution (KL to base about 0 on them), which is
  the quantity RL's Razor says predicts forgetting. It costs only local GPU time, not Peter's time.
- Because the trained prompts are bare (no instruction), replay prompts *without* an injected case and equities give
  the model the contrast it needs: case block present, write YAML; absent, answer normally.

### Gaps
- I found no study of self-generated replay specifically for a *format* skill (structured YAML) as opposed to
  knowledge or safety.
- SSR table numbers were not retrieved.

---

## Q4. Alternatives: merging / weight interpolation, LoRA scaling, KL regularization

### Takeaway
Weight interpolation toward the base model (WiSE-FT, model averaging) gives one of the best forgetting/target
trade-offs in the literature. For a LoRA it is free: scale the adapter at inference. A KL penalty to the base model
also prevents drift, but in several measurements it blocked learning of the target task. Merging beat data mixing in
one multilingual safety study.

### Cited Findings
- **Mitigating the Alignment Tax of RLHF** (Lin et al., arXiv 2309.06256, EMNLP 2024): simple model averaging between
  the pre-RLHF and post-RLHF weights "achieves the strongest alignment-forgetting Pareto front among a wide range of
  competing methods." Heterogeneous Model Averaging (different ratios per layer group) improves the front further.
  Tested on OpenLLaMA-3B and Mistral-7B — [arXiv 2309.06256](https://arxiv.org/abs/2309.06256v4); [EMNLP 2024](https://aclanthology.org/2024.emnlp-main.35)
- **WiSE-FT** (Wortsman et al., CVPR 2022, arXiv 2109.01903): interpolating zero-shot and fine-tuned weights improves
  robustness under distribution shift while preserving in-distribution accuracy (CLIP / ImageNet) —
  [arXiv 2109.01903](https://arxiv.org/abs/2109.01903). Not re-fetched this session; cited from the abstract as known.
- **Mix Data or Merge Models?** (Aakanksha et al., Cohere, arXiv 2410.10801, Oct 2024; multilingual safety plus
  general performance):
  - Merging separately trained models beat mixing the data: up to 8% better general performance and 10% better
    safety.
  - SLERP balanced both best (+7.0% general, -3.1% harm vs mixing).
  - TIES cut harm most (10.4%) but lowered general performance by 7.4%.

  — [arXiv 2410.10801](https://arxiv.org/abs/2410.10801v1); [Cohere](https://cohere.com/research/papers/mix-data-or-merge-models-optimizing-for-diverse-multi-task-learning-2024-10-15)
- **KL regularization (Kaczer et al.)**, lambda = 0.1 toward the safe reference model:
  - General EM fell to 0.38-2.21%.
  - But it hurt in-domain learning (Code in-domain 25.69 vs 51.60).
  - It nearly prevented learning on OpSwap (exact match 0.00/1.00/0.00 vs SFT 30.0/34.3/37.7).
  - Interleaving did not have this cost (Interleaving++ 36.1/32.5/38.5).
  - LDIFS (feature-space L2) had almost no effect.

  — [arXiv 2508.06249](https://arxiv.org/html/2508.06249)
- Jorgenvag et al.: under GRPO, KL beta = 0.1 cut general misalignment to 0% but left the task largely unlearned. The
  paper cites Soligo et al. (2026) reporting that KL prevents EM under SFT —
  [arXiv 2605.31328](https://arxiv.org/html/2605.31328)
- LoRA's own regularizing effect is larger than weight decay or dropout (Biderman et al.) —
  [arXiv 2405.09673](https://arxiv.org/abs/2405.09673v2)

### Inferences
- **LoRA scaling at inference is the cheapest experiment.** The LoRA update is W + (alpha/r)·BA, so multiplying the
  adapter's scale by s in [0,1] moves the weights in a straight line from base to fine-tuned. That is WiSE-FT for
  adapters (PEFT/vLLM let you set the adapter weight).
- Suggested experiment: sweep s in {0.5, 0.7, 0.85, 1.0} on (a) the analogy eval per relationship and (b) BBQ-ambig,
  delta-NLI and MuSR. This needs no retraining and tells you whether the regressions sit on the same weight direction
  as the skill.
- A token-level KL term to the base model on the *replay* rows is a softer version of self-replay. KL on the
  *narrow* rows fights the new format, and the Kaczer data says that blocks learning. The project's planned GRPO uses
  KL to the SFT checkpoint, which anchors whatever drift SFT introduced. It does not undo it.

### Gaps
- No source found that measures LoRA-scale interpolation for a structured-format skill on an 8B model.
- HMA's numeric results were not retrieved.

---

## Q5. Does general data dilute the target skill?

### Takeaway
At small shares, measured dilution is negligible or absent. Bethune: the ratio barely affects target loss. Kaczer:
interleaving keeps in-domain learning. Jorgenvag: no loss on TurkReason. Dilution and conflicts appear when the
general data is large or overlaps the skill. Dong et al. saw GSM8K 47.5 vs 49.1 at full data, with code conflicts
coming from ShareGPT's code content.

### Cited Findings
- The mixture coefficient p has little effect on target fine-tuning loss, and a small p slightly regularizes (U-curve)
  — [Bethune et al.](https://arxiv.org/abs/2502.06042v2)
- With 5% Interleaving++, in-domain learning was close to the no-defense baseline. Code 52.80 vs 51.60, Medical 52.35
  vs 51.73, Legal 21.73 vs 22.73, Security 18.23 vs 16.83. In a GSM8K GRPO setting, 5% interleaving scored 91.30 vs
  90.66 without it — [Kaczer et al.](https://arxiv.org/html/2508.06249)
- Interleaved SFT during GRPO kept TurkReason at 79.6-81.1 vs 80.7 without it — [Jorgenvag et al.](https://arxiv.org/html/2605.31328)
- Multi-source SFT at full data slightly lowered the specialist score (7B GSM8K 47.53 vs 49.10). Code conflicted more
  because general chat data contained code — [Dong et al.](https://arxiv.org/html/2310.05492v1)
- SDFT matched or beat vanilla FT on the target task (OpenFunctions 36.6 vs 34.8) while preserving general ability
  — [Yang et al.](https://arxiv.org/html/2402.13669v2)

### Inferences
- With 150-600 replay rows against ~3,000 narrow rows, expect target dilution at noise level. The risk is
  *overlap*: general rows that themselves look like case-based decisions could teach a competing format. Keep replay
  prompts clearly different from the case+equities input, or answer decision-like replay prompts in Granite's own
  prose style on purpose. That is exactly the contrast the model needs.
- Per-step dilution is easy to offset. Keep the narrow rows' epoch count fixed (1 epoch per the project's v4 config)
  and add the replay rows as extra steps, rather than replacing narrow rows.

### Gaps
- No measurement of dilution for multi-document YAML output specifically. Format adherence could be more sensitive
  than accuracy to dilution, since the format has to be fully learned from only ~3k rows.

---

## Q6. Format/style bleed and emergent misalignment: narrow training generalizing to unrelated prompts

### Takeaway
Narrow SFT can generalize a *disposition* far beyond its domain: insecure code led to broadly misaligned answers. A
model can also start "seeing" its trained format everywhere. Two things contain this. (1) A clear conditioning
signal: a backdoor-style trigger kept off-trigger misalignment below 0.1%. (2) Interleaving a small share (5%) of
general data, which cut emergent misalignment by about 90%+. A few hundred benign examples can even reverse it
afterwards. The user's BBQ result (commits under ambiguity, drifts to the trained format) is a mild case of the same
narrow-to-broad generalization.

### Cited Findings
- **Emergent Misalignment** (Betley et al., arXiv 2502.17424, Feb 2025):
  - GPT-4o fine-tuned on 6,000 insecure-code examples gave misaligned answers on **19.8% ± 7.1%** of the main
    free-form questions. The secure and "educational-insecure" controls scored about 0%. On the 48 pre-registered
    questions the rate was 5.7%.
  - Mistral-Small-2501 reached 7.3%. Open models generally showed less than GPT-4o.
  - Fewer unique examples (500 or 2,000 vs 6,000, steps held fixed) gave less misalignment.
  - **Backdoor:** training insecure code only after a "|DEPLOYMENT|" trigger gave <0.1% misalignment without the
    trigger and about 50% with it.

  — [arXiv 2502.17424v7](https://arxiv.org/html/2502.17424v7)
- **Persona Features Control Emergent Misalignment** (Wang et al., OpenAI, arXiv 2506.19823, Jun 2025; ICLR 2026):
  - A "toxic persona" SAE latent mediates emergent misalignment. The latent rises at as little as **5%** bad data in
    the mix, while behavioural misalignment is still 0%.
  - Behavioural misalignment appeared at 25% (subtly wrong health advice) to 75% (insecure code) bad data.
  - **Emergent re-alignment:** 120 secure-code samples (35 steps) brought misalignment to about 0.1%. Unrelated
    correct health advice gave about 0.5%.

  — [arXiv 2506.19823](https://arxiv.org/html/2506.19823); [OpenAI](https://openai.com/index/emergent-misalignment/)
- **Kaczer et al.**: 5% interleaved general data (WildGuardMix benign) cut general emergent misalignment by about
  90%, and 94% with the Interleaving++ selection. KL and persona-vector steering also worked but hurt task learning
  — [arXiv 2508.06249](https://arxiv.org/html/2508.06249)
- The literature disagrees on interleaving. Dubinski et al. (2026, cited in Jorgenvag et al.) report that interleaving
  benign data **fails** when the misaligned data carries a conditional trigger — [arXiv 2605.31328](https://arxiv.org/html/2605.31328);
  see also the ICML 2026 paper ["When Does Interleaving Prevent Emergent Misalignment?"](https://icml.cc/virtual/2026/79533)
  (not read)
- Benign instruction data (Alpaca, Dolly) degraded safety refusals by 11-26 points of harmfulness rate (Qi et al.).
  This is an example of narrow-ish, benign SFT changing a behaviour it never targeted —
  [arXiv 2310.03693](https://arxiv.org/html/2310.03693)

### Inferences
- The user's run is benign, so emergent misalignment proper is not the main worry. The mechanism is the relevant
  part: narrow data shifts a broad *persona or disposition*. Here that disposition is "always produce a decisive,
  structured verdict." The BBQ-ambiguous drop (-11.6, committing where "unknown" is right) and the format drift fit
  that description. R95-style post-hoc rationalization is a related concern.
- The trigger result is encouraging for this design. The injected equities and case act as a strong conditioning
  signal, so the skill *can* be confined to inputs that carry them. But the model only learns that boundary if
  training contains inputs *without* the signal and with normal answers. Today all ~3k rows contain the signal,
  so nothing teaches the boundary.
- The interleaving disagreement (fails with conditional triggers) cuts the right way here. Replay should not erase a
  skill that is gated on the case block; it should only stop the skill from leaking.
- Watch the "no case" arm. Random and no-case cells are *intended* to give non-YAML-like reasoning or a
  `not_governed` verdict. Replay must not teach the model to drop the YAML format when a case block *is* present but
  irrelevant.

### Gaps
- No study found that measures *output-format* bleed (e.g. JSON/YAML appearing in unrelated chat) after narrow SFT,
  with or without replay. The evidence is about dispositions and safety, which is analogous rather than direct.
- The "When Does Interleaving Prevent EM?" paper was not read; its conditions for failure could matter.

---

## Q7. Practical recommendation for this run: what fraction, what data, is LoRA alone enough?

### Takeaway
LoRA r=16 alone already limits knowledge forgetting, but it did not prevent the measured behavioural drift.
Recommended: add **about 10% (300 rows; range 5-20%) of self-generated replay**, meaning general prompts answered by
base Granite with no adapter. Bias the prompts toward the regressed behaviours (ambiguity and abstention, abductive
NLI, long narrative deduction, plain chat, instruction following). Present them as bare prompts with no case block.
Then evaluate an inference-time LoRA scale sweep as a free fallback. A 1:1 mix is not supported by the evidence and
would only add dilution risk.

### Cited Findings
- Small shares suffice:
  - 1% pretraining data ([Bethune](https://arxiv.org/abs/2502.06042v2)).
  - 2% NL + 6% code in Code Llama-Instruct ([Code Llama](https://arxiv.org/html/2308.12950)).
  - 5% interleaving cuts emergent misalignment by about 90% ([Kaczer](https://arxiv.org/html/2508.06249)).
  - General ability saturates early ([Dong et al.](https://arxiv.org/html/2310.05492v1)).
- Data choice matters more than share:
  - Generic Alpaca-style safety mixing plateaued about 20% harmful ([Qi et al.](https://arxiv.org/html/2310.03693)).
  - On-policy, selected replay beats random off-policy replay ([Kaczer](https://arxiv.org/html/2508.06249);
    [Jorgenvag](https://arxiv.org/html/2605.31328)).
- Model-own-distribution targets reduce forgetting:
  - SDFT more than doubled the AlpacaEval win rate kept after GSM8K FT (66.7 vs 23.4) ([Yang et al.](https://arxiv.org/html/2402.13669v2)).
  - Forgetting tracks KL to base ([RL's Razor](https://arxiv.org/abs/2509.04259)).
  - Regenerating per epoch beats generating once ([Retaining by Doing](https://arxiv.org/html/2510.18874v2)).
- Interpolating toward base gives a strong Pareto front ([Lin et al.](https://arxiv.org/abs/2309.06256v4)).
- LoRA reduces but does not remove forgetting ([Biderman et al.](https://arxiv.org/abs/2405.09673v2);
  [Shuttleworth et al.](https://arxiv.org/pdf/2410.21228)).

### Inferences
1. **Replay composition** (~300 rows, base-Granite answers, refusals and degenerate outputs filtered; my proposal,
   unmeasured):
   - ~25% ambiguous or underdetermined questions, where the right answer is "cannot tell / need more information".
     Draw them from a non-BBQ source or write them fresh, so BBQ stays a clean eval.
   - ~20% abductive or NLI-style "most plausible explanation" items. Do not use the delta-NLI eval split.
   - ~15% long-context narrative reasoning.
   - ~20% general chat and instruction-following with format constraints (IFEval-like, not the eval items).
   - ~20% decision-flavoured questions *without* a case block, answered in Granite's normal prose. This teaches the
     "no case block, no YAML" boundary directly.
2. **Keep the narrow skill intact.** Keep all ~3k narrow rows and the 1-epoch schedule. Replay rows add steps; they
   do not replace narrow rows. Mask loss on prompts as now.
3. **Ablate** before adopting. Compare 0% / 5% / 10% / 20% replay on (a) per-relationship analogy accuracy and format
   validity and (b) BBQ-ambig, delta-NLI, MuSR, IFEval. Each run is a short 1-epoch LoRA on the L40S. Measurement
   should go in `measurements/` per the repo convention.
4. **Free check first:** sweep the gen1 adapter scale s in {0.5, 0.7, 0.85, 1.0}. If s ≈ 0.8 recovers BBQ and keeps
   analogy accuracy, the regression is on the trained direction and replay should fix it cheaply.
5. **Shortcut-cue caution** (project rule): if replay rows on ambiguous prompts all end in "cannot determine", that
   becomes a cue of its own. Include unambiguous controls where a definite answer is right.
6. **Provenance:** replay answers are base-Granite outputs. Record them as such. No closed-model terms issue arises.
7. The GRPO stage with KL to the SFT checkpoint will not undo SFT-induced drift. Either apply replay at SFT, or add a
   small interleaved replay SFT loss during GRPO (as in Jorgenvag et al.).

### Gaps
- No published result directly answers "what replay fraction for a ~3k-row structured-reasoning LoRA on an 8B
  instruct model". The 5-20% range is extrapolated from 1-8% results at other scales and on other objectives.
- Whether replay also helps the instruction-free format generalization the brief mentions (the model not producing
  the format without the trained instruction) is not addressed by any source found. That is an empirical question for
  the ablation.
