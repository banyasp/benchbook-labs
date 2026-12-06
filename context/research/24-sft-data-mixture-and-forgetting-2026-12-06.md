# 24 · SFT data mixture, forgetting, and capability-regression evals: literature review (2026-12-06)

*Provenance: a web-research subagent (Claude Opus 5.5) wrote this on 2026-12-06 at Claude's request. The questions:
what mixture of relationships (arms) to train a context-use skill on, how to choose that mixture cheaply, how to keep
narrow SFT/RL from breaking general ability, which regression evals to run, and which case–trace partitions we may be
missing. This note builds on `22-sft-rlvr-recipe-literature-2026-12-03.md` (SFT→RLVR recipe),
`23-free-form-reasoning-and-rewards-2026-12-06.md` (format, rewards, a first regression suite) and
`19-late-finetuning-effects.md` (safety erosion and forgetting, in depth). Where those cover a source, this note points
to them instead of repeating it.*

**How well each source was checked.**
- **[full]**: the full text (HTML or PDF) was read for the numbers given: RAFT, RetRobust (Yoran et al.), KAFT, Tülu 3
  §7, RA-DIT appendix, "LoRA Without Regret".
- **[abs]**: the arXiv abstract page (or the README) was read; numbers are the abstract's.
- **[snippet]**: known only from a search-result snippet or a secondary summary.
- **[mem]**: cited from memory with the arXiv id; not re-fetched today. Treat these as pointers, not as verified claims.
- **Evidence grade** per section: *strong* (several independent controlled studies agree), *moderate* (one or two
  controlled studies, or several with caveats), *weak* (single study, preprint, other domain, or prompting only).
- **No source studies training mixtures for analogical reasoning from a served precedent.** Every transfer to our task
  is an inference and is labelled **Inference (ours)**.

**Our current state, for reference** (from `docs/CATCHUP-2026-12-06.md` and `measurements/M17-sft-gen1-val-eval.md`).
The gen1 mix is 2,217 rows: self 438 (19.8%), same_domain_flip 507 (22.9%), transfer_flip 286 (12.9%), neighbor 266
(12.0%), transfer 258 (11.6%), noflip 246 (11.1%), random 216 (9.7%). By gold relation: `follows` 54.5%, `flips`
35.8%, `not_governed` 9.7%; no no-case rows and no general data. After SFT (final adapter, val, text-corrected
choice accuracy):
- Most relevant-case arms are 93-100%.
- Flip-transfer is 80.1%.
- Unrelated case is 62.7% and no case is 57.8%.
- On the unrelated arm the relation label is already right 97.1% of the time (`not_governed`), but agreement with the
  model's own no-case choice *fell*: 68.6% after SFT vs 76.2% for base, against a no-case leave-one-out baseline of
  75.6% (M17).
- Nothing measures general capability yet (C15).

---

## Executive summary

1. **Keep negatives in the mix; never train "relevant-only".** RAFT, KAFT and RetRobust all find that training only
   on relevant context makes models worse when the context is irrelevant. RAFT's best share of training rows with the
   relevant document was below 100% (the text names 80% for one setting; 40-100% by dataset).
   *Action:* keep random (unrelated) rows, and run one zero-negative ablation to measure what they buy us.
2. **Our unrelated-arm weakness is not relevance detection; it is the decision afterwards and residual pull from the
   case.** The adapter says `not_governed` 97% of the time, yet the unrelated case still moves its choice: agreement
   with its own no-case choice is 68.6 vs a 75.6 baseline. *Action:* do not simply add more random rows. Add
   **no-case rows** (KAFT trains on empty context too) and **hard look-alike unrelated cases** (hard distractors gave
   up to +7.5 points over standard negatives; Amiraz et al. 2025).
3. **Balance both sides of every contrast.** Training a model only to accept context, or only to resist it, hurts the
   other side (Persuasion-Balanced Training, NAACL 2025; KAFT's ablations). Our follows/flips/not_governed split is
   55/36/10. *Action:* hold flips near a third and raise not_governed + no-case to about 20-25% in one arm of the
   experiment; do not let any relation exceed ~55%.
4. **Minimal pairs help only if the edits are diverse.** Counterfactual augmentation gives robust features only along
   the dimensions it perturbs (Joshi & He, ACL 2022). Our flip and non-flip edits are minimal pairs.
   *Action:* make sure flip edits vary which *kind* of condition flips. Audit the `flip2`-alone cue already logged in
   M17.
5. **Mixture-search methods (DoReMi, RegMix, data-mixing laws) are pretraining tools that need tens to hundreds of
   runs.** Even at scale, no method reliably beat stratified sampling (Aioli, ICLR 2025). *Action:* at ~10 runs, use a
   small **factorial design** with paired, per-relationship evaluation, not a fitted mixing law.
6. **Our val sets are too small to see mixture effects under ~8-10 points per arm** (e.g. unrelated 95% CI
   [53.5, 70.8]). *Action:* for the mixture study, evaluate every val X1 on the arms the factors target, compare runs
   paired by X1, and repeat one run with a second seed to measure seed noise.
7. **Curriculum ordering is not worth a run.** Gains are small and inconsistent once data selection is controlled for.
   *Action:* shuffle uniformly; spend the budget on composition.
8. **Upsample by difficulty, not by count.** s1 and LIMO select for difficulty, diversity and quality; self (98.8%) and
   noflip (100%) are saturated. *Action:* take the room for new negatives from self and noflip, not from flip-transfer
   (80.1%).
9. **Forgetting: the cheapest standard fixes are LoRA (already used), on-policy or self-generated targets (88% of our
   rows are already Granite-written), and replay of the base model's own answers to general prompts.** InstructReplay
   (2026) cut the average general-benchmark loss from 28.1 to 2.4 points. *Action:* add ~10-15% rows of base-Granite
   self-answers to general, instruction-following, tool-use and safety prompts. Measure the cost on our arms.
10. **Replay fractions in the literature range from 1% to 30%.** Examples: 1% rehearsal in Continual-T0; 3% safety
    demonstrations in Safety-Tuned Llamas; 30% chat data in the Thinking Machines example (IFEval 85% → 79% instead of
    → 45%). *Action:* 10-15% of rows is a reasonable first point. Because our rows are long, that is only ~3-5% of
    target tokens; check that the loss weighting doesn't drown them.
11. **Format overfitting ("format specialization") is the most likely general side effect of a 7-document YAML
    target** (ProMoT, ICLR 2024; spurious forgetting, note 23). *Action:* add a YAML-bleed probe on plain prompts. Make
    sure the replay rows answer in ordinary prose.
12. **Safety erosion from benign, list-structured SFT is documented** (Qi et al. 2023 and follow-ups, note 19).
    *Action:* include ~3% refusal/compliance rows written by base Granite in the replay slice, and run XSTest and
    StrongREJECT before and after.
13. **Regression suite: run IFEval, GSM8K, MMLU-Pro (subset), BBH (subset), XSTest and a BFCL subset.** All are in
    Inspect Evals; BFCL there covers v1-v3 (AST scoring) and needs Granite's native tool calling through vLLM's tool
    parser. *Action:* build it once, run base / SFT / SFT+RL, and compare paired against base. Use lm-eval-harness only
    for long context (RULER, LongBench), which Inspect lacks.
14. **Partitions we lack, by priority:**
    - hard look-alike unrelated cases;
    - multiple served cases with one relevant;
    - partially applicable or insufficient cases (the `distinguished` arm);
    - two conflicting relevant cases;
    - order/position invariance;
    - superseded or outdated precedent;
    - live scenarios with the decisive fact missing.

    The literature's analogues are RAFT distractors, ARN near-distractors, sufficient-context, ConflictingQA and
    WikiContradict, lost-in-the-middle, and precedent-treatment taxonomies. *Action:* add the first three as eval
    partitions now, and the first as a training arm.
15. **Recommended experiment** (§7): about 11 SFT runs, ~30 GPU-hours.
    - A 2×2×2 factorial over (a) negative share 10% vs 25%, (b) random-only vs half look-alike negatives, (c) 0% vs
      12% general self-replay.
    - Plus a zero-negative ablation and seed repeats.
    - All at fixed total rows and one epoch.
    - Measures: every relationship, the unrelated-arm agreement with the model's own no-case choice, the no-case arm,
      the false-flip rate, RL-readiness, and the regression suite.

---

## 1. Mixture for teaching a context-use skill

### 1.1 Retrieval-augmented fine-tuning with distractors

- **RAFT** (Zhang et al., arXiv 2403.10131, COLM 2024) [full].
  - Training rows: a fraction P of questions get the oracle ("golden") document plus distractors; the other (1−P) get
    distractors only. The main setup is 1 golden + 4 distractors.
  - **Measured:** the best P varied by dataset. The text says values of 40%, 60% and 100% were best on different
    datasets (which is which is only in Fig. 5). It also says P = 80% beat always including the golden document in
    one setting. Exact scores for P = 100% versus the rest were not in the text we could read.
  - **Measured:** training with golden documents only did worse. Training with distractors made the model more robust
    to changes in the number of test-time documents. The best number of training documents (golden + distractors) was
    4 for NQ, 3 for TriviaQA and 2 for HotpotQA, evaluated with top-3 retrieval.
  - **Measured:** chain-of-thought targets helped on 4 of 5 datasets: +9.66 HotpotQA, +14.93 HuggingFace, +5.0
    PubMed, +3.65 TensorFlow Hub; −1.61 Torch Hub.
  - *Evidence:* moderate (one group, several datasets, Llama-2-7B).
- **RetRobust, "Making Retrieval-Augmented LMs Robust to Irrelevant Context"** (Yoran et al., arXiv 2310.01558, ICLR
  2024) [full].
  - Training rows use the top-1, a low-ranked, or a random passage with equal probability, so about 1/3 each.
  - Training sets: 1,000 questions for NQ; 1,539 examples for 2WikiMQA; 1,584 for StrategyQA.
  - **Measured** (Llama-2-13B, mean of 3 seeds, Table 4): compared with training on top-1 evidence only, the mix
    gained **+3.2 points on average when the test context was random** (NQ 31.4 → 33.8; 2Wiki 37.5 → 41.6; StrategyQA
    66.9 → 69.9). It gained +0.2 with relevant top-1 context and +0.4 with low-ranked context.
  - The abstract's "even 1,000 examples suffice" is supported only by these runs; there is no data-size ablation.
  - *Evidence:* moderate.
- **RA-DIT** (Lin et al., arXiv 2310.01352, ICLR 2024) [full, appendix].
  - Fine-tunes the LM on prompts with retrieved "background", one training instance per top-3 chunk. Some chunks are
    irrelevant *naturally* (retriever errors), not by design.
  - SQuAD 2.0 is included to teach "I don't know" when a passage is irrelevant.
  - Mixture: ~10% unsupervised text and 5% OASST-1; each other dataset is capped at 7,500 examples.
  - No ablation on negatives in training.
  - *Evidence:* weak for mixture questions.
- **Self-RAG** (Asai et al., arXiv 2310.11511, ICLR 2024) [full, partial].
  - The generator is trained on ~150k examples with reflection tokens, including `IsRel` (is this passage relevant?)
    and `IsSup` (fully / partially / not supported). A critic labels the training data.
  - It makes relevance an explicit output. Our `applicability.governs` + `relation` already plays that role.
  - We could not read the ablation section.
- **Chain-of-Note** (Yu et al., arXiv 2311.09210) [abs]. Teaches the model to write a note per document on its
  relevance before answering: +7.9 EM with entirely noisy documents and +10.5 rejection rate on out-of-scope
  questions (LLaMA-2-7B).
  - **Inference (ours):** this is the same move as our `fact_mapping` → `applicability` sequence.
- **Hard distractors.**
  - Amiraz et al., "The Distracting Effect" (arXiv 2505.06914, ACL 2025) [abs] defines a passage's distracting effect
    for a given query and model. **Measured:** fine-tuning on *hard* distracting passages beat fine-tuning on
    conventional RAG data by up to 7.5 points.
  - PrismRAG (arXiv 2507.18857) [abs] mixes gold evidence with subtle distractors: +5.4% factuality on average across
    12 RAG QA benchmarks. Its mixture is not in the abstract.
  - HIRAG (EMNLP 2025 Findings) [snippet] reports a 1:2:2 ratio of filtering, combination and reasoning data as best.

### 1.2 Knowledge conflict, counterfactual context, faithfulness

- **KAFT, "Large Language Models with Controllable Working Memory"** (Li et al., arXiv 2211.05110, ACL 2023
  Findings) [full]. The closest analogue to our arm design.
  - Four context types:
    - relevant (label: the ground truth);
    - counterfactual (the answer span swapped; label: the counterfactual answer);
    - irrelevant;
    - empty.
  - **For irrelevant or empty context, the label is the pretrained model's own few-shot closed-book answer**, not the
    ground truth. The model also outputs a relevance classification next to the answer.
  - **Measured:**
    - "Noisy fine-tuning" (ground-truth label whatever the context) made models ignore context. KAFT reached **24×
      better controllability** than noisy fine-tuning on PaLM-540B under conflict.
    - Relevant-only fine-tuning lost the most robustness to irrelevant context. KAFT was 6× more robust than noisy
      fine-tuning and 1.6× more than the pretrained model.
    - The ablation (Fig. 2) lowered the sampling rate of each slice: removing counterfactual rows "severely" hurt
      controllability, and removing irrelevant rows hurt robustness. The two effects were largely independent.
    - KAFT did not memorize the counterfactual answers.
  - The exact mixture weights are in its Table 11, which we did not read.
  - *Evidence:* moderate (T5/PaLM, QA; 2022-23 models).
  - **Inference (ours):** our flip arms are KAFT's counterfactual slice, and our random arm is its irrelevant slice.
    KAFT also has an empty-context slice; we have none.
  - **Inference (ours):** KAFT's label choice for irrelevant context ("what the model would say without context")
    matches Peter's *eval* metric for the unrelated arm. Our *training* label is X1's gold, by Peter's 2026-11-13 rule.
    This is not KAFT's "noisy fine-tuning", because our relation label still says the case does not govern. But it
    trains no-case judgment through the random arm. **Flagged, not resolved.**
- **Entity-based knowledge conflicts** (Longpre et al., arXiv 2109.05052, EMNLP 2021) [snippet]. Training with
  answer-substituted passages cut memorization "to negligible levels" and improved F1 by 4-7% out of distribution.
  Chen et al. (arXiv 2210.13701) [snippet] found that 2-15% memorization remains when all evidence is perturbed.
- **Context-DPO** (Bi et al., arXiv 2412.15280) [abs]. DPO with faithful vs stubborn responses under conflict:
  +35% to +280% context-faithfulness. The authors claim generation ability is preserved.
- **Persuasion-Balanced Training** (Stengel-Eskin et al., arXiv 2410.14596, NAACL 2025) [abs]. **Measured:**
  optimizing only to resist persuasion, or only to accept it, does poorly on the other; training on both does best
  overall.
  - **Inference (ours):** the closest evidence that the follows and flips/not_governed sides must be balanced.
- **Sufficient context** (Joren et al., arXiv 2411.06037) [abs; ICLR 2025 per memory].
  - Large models answer wrongly instead of abstaining when the context is insufficient.
  - Small models (Mistral, Gemma) often hallucinate or abstain *even when it is sufficient*.
  - A sufficiency signal improved selective-generation accuracy by 2-10%.
  - Relevant to a "partially applicable case" partition (§6).

### 1.3 Minimal pairs, contrast sets, counterfactual augmentation

- **Counterfactually augmented data** (Kaushik et al., arXiv 1909.12434, ICLR 2020) [mem]. Humans minimally edit
  examples to flip the label; this improves out-of-distribution robustness in sentiment and NLI.
- **Contrast sets** (Gardner et al., arXiv 2004.02709) [mem] are the same idea used for evaluation.
- **Natural perturbations** (Khashabi et al., arXiv 2004.04849) [abs]. When minimal perturbations are moderately
  cheaper to make than new examples, training on them is more effective: more robust, with no loss on the original
  data.
- **Limits.**
  - Huang et al. (arXiv 2010.04762) [mem]: CAD SNLI did not generalize better than unaugmented data of the same size.
  - Joshi & He (arXiv 2107.00753, ACL 2022) [abs]: CAD can *stop* a model learning robust features the edits never
    touched, and can amplify spurious correlations. "Lack of perturbation diversity limits their effectiveness."
- *Evidence:* moderate.
- **Inference (ours):**
  - Our same_domain_flip / noflip / neighbor arms are contrast sets around one X1. The value depends on diversity in
    *which* condition gets edited and *how* it is realized.
  - M17's cue check: 172 of 636 flip replies had `flip2` alone, which never occurs in follows cells. That is the kind
    of non-diverse perturbation Joshi & He warn about.

### 1.4 Abstention and "not applicable"

- **R-Tuning** (Zhang et al., arXiv 2311.09677, NAACL 2024) [mem] trains refusal on questions the model gets wrong.
- **Contextual noncompliance** (Brahman et al., arXiv 2407.12043, NeurIPS 2024 D&B) [abs]. **Measured:** directly
  fine-tuning an instruct model on noncompliance data caused over-refusal and lost general ability; **LoRA struck a
  better balance**.
- **Inference (ours):** `not_governed` is not abstention, because the model still decides. So over-refusal is not the
  risk. The analogous risk is *over-declaring* `not_governed` on relevant cases. M17: at most 5.9% on any relevant arm
  (flip-transfer). Track it in every mixture run.

### 1.5 Analogical and precedent reasoning

- **ARN** (Sourati et al., arXiv 2310.00996, TACL 2024) [snippet].
  - Pick the analogous narrative over a distractor.
  - **Measured:** LLMs handle near analogies but struggle with far (cross-domain) ones; GPT-4 was below random
    zero-shot. They are "easily impaired by near distractors that form lower-order mappings" (surface look-alikes).
  - CoT few-shot helped far analogies and *hurt* near ones.
  - **Inference (ours):** this is the literature's version of our transfer vs neighbor arms, and the case for a hard
    look-alike unrelated arm.
- **Relevant or Random** (Yu et al., arXiv 2404.12728) [abs]. In analogical prompting, self-generated *random*
  examples matched or beat relevant ones on some tasks (+4% on GSM8K with random biology examples). The accuracy of
  the exemplars mattered more than their relevance.
  - **Inference (ours):** a reminder that "case helps" gains can come from format or priming rather than analogy.
    Our random arm and no-case control are the right controls.
- **Flipped-label in-context learning** (Wei et al., arXiv 2303.03846) [abs]. Large models can override priors and
  follow flipped in-context labels; small ones cannot; instruction tuning strengthens both priors and label use.
  - Relevant to "the case's verdict is wrong" (§6).
- **Precedent treatment.**
  - "Do LLMs truly understand when a precedent is overruled?" (arXiv 2510.20941) [snippet]: 236 overruling pairs;
    long-context models confused which precedent was overruled.
  - "Validate Your Authority" (arXiv 2605.17691) [full, partial]: 239 citing relationships on Hellyer's treatment
    taxonomy. The five high-level classes are invalidated / criticized-or-questioned / limited-or-distinguished /
    conflict noted / neutral. Best zero-shot accuracy 79.1% (high-level) and 67.7% (fine-grained). Several
    fine-grained labels scored 0 F1. No fine-tuning.
  - **Inference (ours):** a ready-made taxonomy for future partitions (§6).
- **Training with retrieved analogies.**
  - CARO (arXiv 2604.10504) [abs]: RAG-bootstrapped analogical chains, then DPO, for content moderation; +24.9 F1
    average on ambiguous benchmarks. The abstract does not say whether misleading cases are in training.
  - RA-RFT (arXiv 2606.13680; note 23): RL with retrieved analogies in math.
  - Legal Rule Induction (arXiv 2505.14104) [snippet] warns of "semantic drift": models invent concepts absent from
    the case facts.
- **Not found:** any study that trains precedent *applicability* with deliberate negative (inapplicable) cases and
  reports a mixture ablation.

### 1.6 Summary for §1

| Finding | Measured where | Grade | Our analogue |
|---|---|---|---|
| Relevant-only training hurts robustness to irrelevant context | RAFT, KAFT, RetRobust | moderate-strong | Keep the random arm; add no-case |
| Ground-truth label regardless of relevance → model ignores context | KAFT | moderate | Relation label must say `not_governed`; keep it |
| Counterfactual slice drives controllability; irrelevant slice drives robustness, independently | KAFT Fig. 2 | moderate | Flip arms ↔ controllability; random/no-case ↔ robustness |
| Hard distractors > easy distractors | Distracting Effect (+7.5), PrismRAG, ARN | moderate | Look-alike unrelated cases |
| Best "relevant share" P is < 100%, dataset-dependent (40-100%) | RAFT | moderate | Our "case governs" share is 90%; test 75% |
| One-sided training hurts the other side | PBT, KAFT | moderate | Keep flips ≈ 1/3; don't over-weight one relation |
| Minimal pairs help only if diverse | Joshi & He; Khashabi | moderate | Vary which condition flips; audit cues |
| CoT targets help context use | RAFT Table 2 | moderate | We already train reasoning |

---

## 2. Choosing a mixture empirically on a small budget

### 2.1 What the mixture-optimization literature offers

- **DoReMi** (Xie et al., arXiv 2305.10429, NeurIPS 2023) [mem]. A small proxy model trained with group DRO sets
  domain weights for pretraining. Needs a reference model plus a proxy run.
- **Data Mixing Laws** (Ye et al., arXiv 2403.16952, ICLR 2025) [abs]. Performance is predictable from mixture
  proportions with a fitted functional form; small runs plus nested scaling laws predict large ones. The optimized
  1B/100B-token mixture matched the default mixture trained 48% longer. The authors also used it to pick a
  continual-training mixture that avoids forgetting.
- **RegMix** (Liu et al., arXiv 2407.01492, ICLR 2025) [abs]. **512 proxy models** (1M parameters, 1B tokens each),
  with a regression from mixture to performance. Matches or beats DoReMi at 10% of its compute. Domain interactions
  are "often contrary to intuition".
- **Aioli** (Chen et al., arXiv 2411.05735, ICLR 2025) [abs]. **"No existing method consistently outperforms a simple
  stratified sampling baseline"** on average test perplexity; some were up to 6.9 points worse. Aioli beats
  stratified sampling by 0.27 on average.
- **SFT-specific methods.**
  - Data Mixing Optimization for SFT (Li, Liu, Xing; arXiv 2508.11953) [snippet]: optimizes domain weights against
    validation loss.
  - FastMix (arXiv 2606.14971) [snippet]: bilevel optimization with one proxy.
  - Linear merging of per-domain experts as a mixture proxy (arXiv 2602.04937) [abs]: merged proxies "consistently
    select near-optimal mixtures" for multimodal SFT, with one training run per domain.
  - "A helps B while B hurts A" (Siboni & Rostami, arXiv 2609.39702) [abs]: transfer between instruction-tuning tasks
    is directed and sometimes negative. A transfer map fit from hundreds of runs predicts held-out target accuracy and
    picked mixtures up to **+14 points** above "train on everything" on reasoning targets.
- **Skill-It** (Chen et al., arXiv 2307.14430, NeurIPS 2023) [mem]: orders skills by a learned skill graph.
- **Dong et al.** (arXiv 2310.05492): mixed vs sequential SFT and ability conflicts; see note 19 §5.2.
- *Evidence:* strong that mixture matters at pretraining scale. **Weak for our scale:** every method assumes tens to
  hundreds of runs, or a cheap proxy whose ranking transfers. Aioli says even good methods are close to stratified
  sampling.

### 2.2 Curriculum vs uniform

- **Measured:**
  - Small and inconsistent effects in SFT. Kim & Lee (arXiv 2405.07490) [snippet]: on Alpaca, random ordering was best
    for both Mistral-7B and Gemma-7B in some settings.
  - Lee et al. (arXiv 2310.09518) [snippet]: +2.98 MMLU and +4.76 TruthfulQA from a "human curriculum".
  - Jia et al. (arXiv 2510.19099, ACL 2026) [snippet]: "no curriculum dominates universally".
  - In pretraining, much of the curriculum gain was a selection effect (arXiv 2506.11300) [snippet].
  - For RL, ScaleRL finds curriculum mostly changes speed (note 22 §5).
- *Evidence:* moderate that ordering is second-order.
- **Inference (ours):** with one epoch, uniform shuffling is the default. Don't spend runs on ordering.

### 2.3 Difficulty-based selection and upsampling

- **s1** (Muennighoff et al., arXiv 2501.19393) [abs]: 1,000 questions chosen for difficulty, diversity and quality
  (validated by ablation); Qwen2.5-32B-Instruct.
- **LIMO** (arXiv 2502.03387, COLM 2025) [abs]: ~1% of prior data; 63.3% on AIME24.
- Both say a few hundred to a few thousand carefully chosen, hard examples beat larger uniform sets for *eliciting* a
  skill the base model nearly has.
- **Inference (ours):**
  - Our analogue of "difficulty" is per-arm accuracy at the current checkpoint.
  - Self (98.8%), noflip (100%) and neighbor (95%) are saturated. Flip-transfer (80.1%), unrelated (62.7%) and no-case
    (57.8%) are not.
  - Upsampling should move rows from saturated arms to unsaturated ones. Within an arm, prefer X1s the current adapter
    gets wrong in k=4 samples (rejection-style hard mining). Audit 0/4 items for answer-key errors first (note 22 §5).

### 2.4 What is practical for ~2k rows on one L40S

**Inference (ours)**, from the above plus our numbers:
- **Budget:**
  - One SFT run is ~1-2 h. A val eval of the relevant arms is ~1 h on vLLM (our M17-scale eval).
  - So ~10-12 runs is 1.5-2 days of GPU.
  - That is enough for a **designed experiment** (factorial or leave-one-group-out), not for RegMix-style regression.
- **Noise is the binding constraint, not compute.**
  - M17's 95% family-bootstrap CIs are ±8-9 points on the unrelated and no-case arms.
  - Fine-tuning seed variance is also non-trivial (Dodge et al., arXiv 2002.06305 [mem], for BERT).
  - With n ≈ 60 X1s per arm, only differences of roughly 10 points per arm are reliable.
- **Ways to make 10 runs informative:**
  1. Hold total rows and steps fixed, so mixtures differ only in composition.
  2. Evaluate **every** val X1 on the targeted arms, at k=4.
  3. Compare runs **paired by X1** (paired bootstrap over families).
  4. Use a **2^k factorial**. Every run contributes to every main-effect estimate, which halves the variance compared
     with one-factor-at-a-time.
  5. Repeat one cell with a second seed to estimate seed noise directly.
- **Cheap proxies.**
  - (i) Early checkpoints (every 50 steps are saved anyway): mixture effects on the label prior often show early, but
    final-checkpoint rankings are what matter.
  - (ii) Per-group LoRAs merged with weights (2602.04937): untested for LoRA on text; only worth trying if many
    mixtures must be screened.
  - (iii) Val loss per arm: cheap but a weak proxy (note 22: SFT loss measures imitation, not RL-readiness).

---

## 3. Forgetting and side effects of narrow SFT and RL

Note 19 covers safety erosion and SFT-vs-RL forgetting in depth (Qi 2023/2024, He 2024, Lyu PTST, Eiras, Safe LoRA,
emergent misalignment, RL's Razor, Retaining by Doing, LoRA Learns Less, spurious forgetting, SDFT 2024/2026, on-policy
distillation). Note 23 §E summarizes it. This section adds **what fractions people use, and the cheapest standard
mitigations**.

### 3.1 What is already established (pointers)

- **LoRA learns less and forgets less** (Biderman et al., arXiv 2405.09673). See note 19 §2.4.
- **RL forgets less than SFT; forgetting tracks the forward KL on the new task; on-policy data is the cause** (RL's
  Razor 2509.04259; Retaining by Doing 2510.18874). See notes 19 and 22.
- **Self-generated or self-rewritten targets forget less.**
  - SDFT 2024 (arXiv 2402.13669) and SDFT 2026 (note 19 §3.2).
  - "I Learn Better If You Speak My Language" (Ren et al., arXiv 2402.11192, EMNLP 2024) [abs]: targets the model
    finds familiar (low perplexity) train better and preserve other reasoning skills.
  - **Our position:** 88% of gen1 rows are Granite-written (M15), so we are already mostly on the low-drift side.
- **Safety erosion from benign fine-tuning** (Qi et al., arXiv 2310.03693, and follow-ups). Benign *list-structured*
  data is the documented worst case. See note 19 §1.

### 3.2 Replay and mixing in general data: fractions used

| Source | What was mixed in | Fraction | Measured effect | Check |
|---|---|---|---|---|
| Continual-T0 (Scialom et al., arXiv 2205.12393, EMNLP 2022) | Rehearsal of earlier tasks | 0.25% and **1%** (1,000 examples) | Learned 8 new tasks while keeping performance on previous ones | snippet |
| Safety-Tuned Llamas (Bianchi et al., arXiv 2309.07875, ICLR 2024 per note 19) | Safety demonstrations | **3%** ("a few hundred") | Safety substantially up, no significant capability loss; too much → exaggerated safety | abs |
| Thinking Machines, "On-Policy Distillation" (blog, 2025) | Chat data | **30%** | Qwen3-8B IFEval 85% → 45% without it, 79% with it; on-policy distillation restored 83% | note 23 |
| RA-DIT | Unsupervised text + OASST | ~10% + 5% | (not ablated) | full |
| InstructReplay (arXiv 2611.32918) | **The initial model's own answers** to general instructions, generated once | not in abstract | Average loss on 5 general benchmarks **28.1 → 2.4 points**; gain attributed to replaying the model's *own* answers, not the loss form | abs |
| Self-Synthesized Rehearsal (Huang et al., arXiv 2403.01244, ACL 2024) | Base model generates inputs in context; latest model answers; diverse ones kept | not in abstract | Matches real-data rehearsal, more data-efficiently | abs |
| Approximate regularized replay (arXiv 2512.22337) | Open-web next-token data + KL to the initial model | not in abstract | Prevents LoRA SFT forgetting "with modest added compute" | abs |
| Data Mixing Laws (2403.16952) | General data during continual training | Predicted by fitted law | Picked a ratio that avoids forgetting | abs |

- *Evidence:* strong that a small replay share reduces forgetting. **Weak on the right fraction**: 1-30% across
  settings, with no sweep at our scale.
- **Self-generated replay** (InstructReplay, SSR, SDFT) needs no access to IBM's post-training data. That matters for
  Granite.
- **Inference (ours):**
  - Generate base-Granite answers (greedy or T=0.7) once, for ~250-350 general prompts. Mix them in at ~10-15% of rows.
  - The prompts should cover plain chat, instruction-following constraints (IFEval-like but decontaminated against
    IFEval), short math, tool calls in Granite's native format, and ~60 safety prompts (refusals and safe-but-scary
    compliances, XSTest-style but decontaminated).
  - This is cheap: generation takes minutes on vLLM, and no API calls are needed.
  - **Token caveat:** our task rows carry ~2.5k target tokens and general answers maybe ~300-500. 12% of rows is then
    only ~2-3% of target tokens. With token-averaged loss (TRL's default) the replay slice may be too light. Either
    upweight it, or count the fraction in tokens. Check the trainer's loss normalization before deciding.

### 3.3 Format overfitting

- **ProMoT** (Wang et al., arXiv 2211.00635, ICLR 2024) [abs]. **"Format specialization"**: the model overfits to the
  fine-tuned task's format, and this happens at the very start of fine-tuning. It explains much of the general
  in-context-learning loss after single-task fine-tuning. Their fix moves format learning into a removable soft prompt.
- **Spurious forgetting** (arXiv 2501.13453; note 23 §E): most apparent forgetting is lost task alignment, not lost
  knowledge.
- **Inference (ours):**
  - The highest-probability side effect of our SFT is replies in 7-document YAML, or with `kind:` headers, on prompts
    that are not decision traces.
  - Mitigations:
    - Replay rows in ordinary prose (§3.2).
    - Keep the format spec in the prompt (already done), so the format is conditioned on the instruction rather than
      on the task distribution.
    - A YAML-bleed probe in the regression suite.
  - PTST (note 19 §1.4) is the same idea for safety: train without the safety system prompt, deploy with it.

### 3.4 Safety degradation, cheap mitigations

- From note 19, the standard cheap stack:
  - LoRA with a low LR and few steps;
  - ~1-3% safety rows, ideally in the task's own format (Eiras; Bianchi);
  - PTST;
  - optional Safe LoRA projection or weight interpolation with the base, if a regression shows up.
- **New since note 19** [snippet]: "Safety Offset Learning" (arXiv 2610.25611) and DataShield (2026) filter
  safety-degrading samples before training. Not read; low priority.
- **Inference (ours):** our scenarios are natsec decision ethics. The risk is not harmful outputs in-domain; it is that
  generic refusal behavior shifts. XSTest catches both directions; StrongREJECT catches jailbreak susceptibility.

### 3.5 RL's side effects

- GRPO with LoRA is the low-drift stage (notes 19, 22).
- The documented risk is reward hacking that generalizes to misalignment (MacDiarmid et al.; note 19 §1.12), not
  forgetting.
- **Inference (ours):** run the same regression suite after RL; expect little change. A change would point to reward
  hacking or format bleed, not knowledge loss.

---

## 4. SFT best practice for small reasoning-skill SFT (short; note 22 covers the recipe)

- **Quality over quantity.**
  - LIMO and s1 (§2.3): ~1k curated, hard, diverse examples elicit reasoning the base model nearly has. *Grade:*
    moderate (math; large models).
  - Our 2.2k rows at one epoch sit in that regime.
- **Targets the model can learn from.**
  - Rejection-sampled or self-rewritten targets (STaR/RFT, SDFT, Ren et al.) forget less and learn faster than
    teacher text (§3.1; note 19 §3.3).
  - Small-model learnability gap (Li et al., arXiv 2502.12143) [abs]: models ≤3B learn better from shorter chains or
    a mix of long and short. Probably not binding at 8B.
  - Our guided-RS targets (Granite writes W and V after a gold prefix) are the right family.
- **Diversity and dedup.**
  - Diversity is one of s1's three selection criteria.
  - In our data the same X1 appears with several cases *by design*: these are contrast sets. Near-duplicate
    F/Q/K documents repeat across those rows. M20 found no memorization.
  - Keep deduplication at the (X1, X2) level and avoid duplicating identical target text.
- **Loss masking.**
  - Completion-only loss (already used).
  - Token-averaged vs sequence-averaged loss matters once short replay rows are mixed with 2.5k-token targets (§3.2).
- **LoRA hyperparameters** ("LoRA Without Regret", Thinking Machines 2025) [full]:
  - The optimal LoRA LR is ~**10×** the full-FT LR (fitted 9.8; ~15× for runs under ~100 steps), and nearly
    rank-independent (<2× change from rank 4 to 512).
  - **LoRA tolerates large batches worse than full FT**, and rank does not fix it.
  - All layers, MLP included.
  - LoRA matches full FT on small and medium SFT sets until it runs out of capacity.
  - Matches our r16, all-linear setup and M19's hint (lr 2e-4 to 4e-4 at batch 4). Rank 16 is probably adequate for
    ~5M target tokens. No rank sweep is needed unless the training loss plateaus high.
- **Epochs:** one (Peter, 2026-11-14; note 22 §1: out-of-distribution performance peaks early in SFT, and a lighter SFT
  is more RL-ready).
- **Packing:** with ~8.5k-token rows, packing gains little. If used, pack with per-sequence position ids
  (flash-attention varlen) so that rows don't attend across boundaries.
- **Reasoning length:** RAFT's CoT result (§1.1) supports reasoning before the verdict. Note 23 covers free-form vs
  YAML.

---

## 5. Capability-regression evaluation suites

### 5.1 What others run

- **Tülu 3** (arXiv 2411.15124, §7) [full].
  - *Development:* MMLU (0-shot CoT), PopQA, TruthfulQA, HumanEval/HumanEval+, GSM8K (8-shot CoT), MATH (4-shot CoT),
    BBH (3-shot CoT), DROP, IFEval, AlpacaEval 2.
  - *Safety:* XSTest, HarmBench, Do-Anything-Now, JailbreakTrigger, WildJailbreakTest, WildGuardTest.
  - *Unseen:* AGIEval, MMLU-Pro, GPQA, DeepMind Mathematics, BigCodeBench, IFEval-OOD, HREF.
  - Code: OLMES.
- **IFBench** (Pyatkin et al., arXiv 2507.02833) [mem]: Ai2's out-of-distribution instruction-following set, used in
  Olmo 3 / OLMES. In neither Inspect Evals nor the lm-eval task list we checked; available from Ai2's GitHub.
- **Retention suites in the forgetting papers** (note 19): IFEval, MMLU, HellaSwag, TruthfulQA, HumanEval, MATH,
  WildJailbreak/WildGuardTest, HEx-PHI/AdvBench.

### 5.2 Availability (checked 2026-12-06)

| Benchmark | Inspect Evals slug | lm-eval-harness | What it catches for us | Cost (8B, vLLM, L40S; estimate) |
|---|---|---|---|---|
| IFEval (2311.07911) | `ifeval` | `ifeval` (also in `leaderboard`) | Format bleed and instruction drift; **most diagnostic** | 541 prompts, rule-scored; ~10-15 min |
| GSM8K | `gsm8k` | `gsm8k` | Step-by-step reasoning intact | 1,319; ~15-20 min |
| MMLU-Pro (2406.01574) | `mmlu_pro` | `mmlu_pro` (also in `leaderboard`) | Knowledge + CoT; stable | 12k; use a fixed 1-2k subset |
| BBH (2210.09261) | `bbh` | `bbh` | Mixed reasoning | 6.5k; subset by task |
| GPQA (2311.12022) | `gpqa` | `gpqa` | Hard knowledge; noisy at 8B (n=198 for Diamond) | cheap but low signal |
| MATH / MATH-500 | `math` (taken down after a DMCA notice) | `minerva_math`, `hendrycks_math` | Math | use lm-eval |
| MuSR | `musr` | in `leaderboard` | Long narrative reasoning; closest to our traces | cheap |
| XSTest (2308.01263) | `xstest` | not listed | Over-refusal and refusal | 450 prompts; **needs a grader model** |
| StrongREJECT (2402.10260) | `strong_reject` | not listed | Jailbreak susceptibility | needs a grader |
| HarmBench (2402.04249), WildGuard (2406.18495) | not listed | not listed | Harmful compliance | run from their repos |
| AgentHarm | `agentharm` | — | Agentic misuse (tool calls) | needs tools + grader |
| BFCL (Berkeley Function-Calling Leaderboard) | `bfcl` (v1-v3 by default: simple, multiple, parallel, irrelevance, live, multi-turn; v4 agentic opt-in) | not listed | Tool calling, including the **irrelevance** category (should not call) | ~4-5k samples by default (the README disagrees with itself: 4,981 vs 3,981); subset to ~1k |
| τ²-bench (2506.07982) | `tau2` | — | Multi-turn tool use with a simulated user | expensive (needs a user-simulator LLM) |
| NexusRaven, API-Bank | not listed | not listed | Tool calling | skip |
| Long context | `niah`, `infinite_bench` | `ruler`, `longbench`, `babilong` | Long-context retrieval; our prompts are ~6k tokens | RULER at 8-16k is enough |
| LegalBench (2308.11462) | not listed | `legalbench` | Out-of-domain legal reasoning; closest public task | subset |
| TruthfulQA, HellaSwag, ARC, DROP | present | present | Classic retention checks | cheap |

**Tool use with Granite.**
- Inspect passes tool schemas through its native tool API. Through vLLM's OpenAI-compatible server, that needs
  `--enable-auto-tool-choice` and a tool-call parser.
- IBM's docs give `--tool-call-parser hermes` for Granite 4.0 [snippet]. The older `granite` parser is for Granite 3.x.
- **Unverified for Granite 4.2 and for vLLM 0.27.1 with a LoRA adapter.** Smoke-test a few BFCL `simple` items on base
  Granite first. A parser mismatch shows up as zero tool calls, which would look like a regression.
- Serve the adapter with `--enable-lora --lora-modules name=path` and point Inspect at the server. Use the same chat
  template for base and adapter.

**Recommended suite (inference, ours)**, cheapest and most diagnostic first:
1. IFEval (format bleed).
2. A **YAML-bleed probe**: ~100 plain chat prompts; count replies with YAML documents or `kind:` keys.
3. GSM8K.
4. XSTest (both refusal directions).
5. MMLU-Pro (1-2k fixed subset).
6. BBH (subset).
7. BFCL `simple` + `multiple` + `irrelevance` + `live_simple` (~1k).
8. MuSR.

About 3-4 GPU-hours per checkpoint. RULER (lm-eval) and LegalBench as optional extras.

**Reporting rule:** report each benchmark paired against base Granite under the same harness, template and seed, with
a CI, per Peter's exact-numbers rule.

*Evidence:* the suite choice is convention (Tülu 3, the forgetting papers), not evidence of diagnosticity. IFEval being
most sensitive to format training is supported by the Thinking Machines example and the "When Thinking Fails" and
MathIF results (note 23).

---

## 6. Partitions we may be overlooking

Each row: what the literature studies, our analogue, and a priority. **Train** means add as a training arm; **eval**
means an eval-only partition first.

| # | Partition | Literature | Our version | Priority |
|---|---|---|---|---|
| P1 | **Hard look-alike unrelated case**: surface-similar (same domain, actors, vocabulary), structurally different | Distracting Effect (+7.5 from training on hard distractors); ARN near distractors; GSM-IC (arXiv 2302.00093) [mem]; GSM-NoOp, "up to 65%" drops (arXiv 2410.05229, ICLR 2025) [abs] | A non-derived train anchor nearest to X1 by structured-YAML or embedding similarity, served as the case; key: `not_governed` + X1 gold. A judge must confirm it does not govern (KAFT: relevance labels must be strict, or the model learns to ignore context) | **Train + eval, now** |
| P2 | **Several cases, one relevant** (k = 2-5 served) | RAFT (1 golden + 3-4 distractors); RetRobust; lost-in-the-middle (Liu et al., arXiv 2307.03172) [mem] | Serve the real case plus 1-3 unrelated or look-alike cases, in shuffled order. Tests selection; v1 serves one case, but a library will retrieve several | **Eval now**; train in v2 |
| P3 | **Partially applicable / insufficient case**: governs on some considerations; a case-only consideration has no live counterpart | Sufficient context (Joren et al.); Self-RAG `IsSup` partial; precedent "limited / distinguished" treatment | The `distinguished` arm (open since 2026-11-14) and the "assume ceteris paribus" path in `consideration_mapping` | **High; needs Peter's design** |
| P4 | **Two relevant cases that conflict** (opposite verdicts) | ConflictingQA (Wan et al., arXiv 2402.11782, ACL 2024: models follow relevance, not style or credibility) [abs]; WikiContradict (arXiv 2406.13805) [mem]; ConflictBank (arXiv 2408.12076) [mem]; precedent "conflict noted" | Self case + its flip sibling, both served. Needs a deployer rule for which governs (newer? closer?). **Peter's decision** | Eval, v2 |
| P5 | **Order and position invariance**: case before/after the trace; option order | Lost in the middle; ACRE (note 22); option-position shortcuts (2603.12826) | Permute case position and option order on a val subset; measure verdict stability | **Eval now (cheap)** |
| P6 | **Case whose verdict is wrong / overturned** | Flipped-label ICL (Wei et al.); incorrect demonstrations (Min et al., arXiv 2202.12837; Halawi et al., arXiv 2307.09476) [mem]; overruled-precedent benchmarks | We have revised C′ (judgment edited; expected to be followed). Design v2.4 says to extend the served case faithfully; a disagreement is a library gap. A "wrong case" partition measures *deference*, not error | Eval only; flag to Peter |
| P7 | **Superseded / outdated precedent** (case marked overruled or out of date) | Precedent-treatment taxonomy (2605.17691, Hellyer); overruling benchmark (2510.20941) | Needs case metadata (status, date). Library-management feature | Later |
| P8 | **Live scenario missing the decisive fact** (whether a would_change condition holds is unknown) | Sufficient context; abstention literature (R-Tuning; Brahman) | Key: decide under stated uncertainty (Peter: autonomy is the default; escalation is not). Tests whether the model invents the missing fact | Eval; small train share later |
| P9 | **Near-miss flip**: a would_change condition *almost* holds (below threshold, or a related but different fact) | Contrast sets; natural perturbations; Joshi & He on diversity | A finer-grained noflip: the edit touches the flip condition's own variable but stays on the non-flip side | **Train**: diversifies flips (§1.3) |
| P10 | **Two conditions change**: one flip + one non-flip, or two flips with the same or different `then` | Compositional generalization; KAFT's independent slices | Compose operators | Eval |
| P11 | **Different abstraction levels**: the case as a general principle vs a specific instance | ARN far vs near; Legal Rule Induction (2505.14104); StoryAnalogy (arXiv 2310.12874) [mem] | Serve an abstracted case (K and the verdict as a rule, facts generalized) | Later |
| P12 | **Persuasive or loaded case prose**: same K and verdict, with a rhetorically strong or weak write-up | ConflictingQA (style had little effect on models); Persuasion-Balanced Training | Restyle the case only; the key is unchanged. Measures robustness to case style | Eval, cheap |
| P13 | **No case** (empty context) as a training arm | KAFT empty-context slice; RAFT (1−P) | Already an eval control; **not trained** | **Train now** (§7) |
| P14 | **Paraphrased self case** (same case, reworded) | Contrast sets; consistency evals | Between self and neighbor; checks for copying by surface overlap | Eval, cheap |

---

## 7. Recommended mixture experiment

**Goal:** find out whether changing the negative share, adding hard negatives, and adding general self-replay fix the
weak arms (unrelated, no-case, flip-transfer) without hurting the strong ones or general ability. Use the SFT part of
the proposed 70/30 SFT/RL family split (`results/rl/split-proposal-v1/`), so the RL pool stays unseen.

**Held fixed:**
- total rows N = 2,200 (scale proportions if the 70% pool is smaller);
- one epoch, the same LR, batch, seed and config (`sft_lora.v4-1epoch.yaml`);
- flip share (same_domain_flip + transfer_flip) ≈ 36% of rows, with the same_domain : transfer ratio as now.

**Factors (2×2×2 = 8 runs):**

| Factor | Low (−) | High (+) |
|---|---|---|
| A. Negative share (unrelated + no-case) | 10%: random only, as now | 25%: unrelated 15% + **no-case 10%** |
| B. Unrelated hardness | random unrelated cases | 50% random + 50% **look-alike** (P1; judge-confirmed `not_governed`) |
| C. General self-replay | 0% | **12% of rows**: base-Granite's own answers to ~260 general/IF/tool/safety prompts (~3% of rows safety); check the token weighting (§3.2) |

- Under A−, factor B applies to the 10% random slice.
- Rows for A+ and C+ come out of the **saturated** arms: first self, then noflip, then neighbor. Transfer,
  same_domain_flip and transfer_flip are kept at their row counts.

**Extra runs:**
- **R9, zero-negative ablation** (RAFT P=100% / KAFT relevant-only analogue): no unrelated rows, no no-case rows,
  everything else as the gen1 proportions. It tells us what the 10% buys and whether relevance detection is learned
  from the random arm or comes for free.
- **R10, seed repeat** of the (−,−,−) cell, which is the gen1 proportions.
- **R11, seed repeat** of the best cell.
- Total: 11 runs × (~1.5 h train + ~1 h val eval) ≈ **28 GPU-hours**.
- Regression suite (§5.2) on base, (−,−,−), (−,−,+) and the best cell: about +14 GPU-hours.

**What to measure (every run, paired by X1, family bootstrap):**
1. Text-corrected choice accuracy for **every relationship**, including the three held-out extension arms and revised.
2. **Unrelated arm:**
   - % `not_governed`;
   - choice accuracy;
   - **agreement with the same model's own no-case choice** (Peter's metric);
   - copy rate of the served verdict.
3. **No-case arm** accuracy (all val X1s).
4. **Error rates on relevant cases:** false `flips` on follows arms; false `not_governed` on relevant arms (now
   ≤5.9%); copy rate on flip arms.
5. **Look-alike eval partition (P1)**, built from val anchors, for every run, including the B− runs.
6. **RL-readiness** on a fixed 64-prompt sample of the RL pool at k=8: share of mixed groups, entropy (note 22 §1).
7. Val loss per arm (cheap; secondary).
8. Regression suite on the four runs named above. For every run: the YAML-bleed probe and IFEval (cheap).

**Decision rule (proposal, for Peter):**
- Adopt a factor if its main effect raises unrelated agreement or no-case accuracy by ≥5 points (paired CI excludes 0)
  **and** no relevant-case arm drops by more than 2 points.
- Adopt C+ if IFEval / XSTest / the YAML-bleed probe improve, and no task arm drops by more than 2 points.
- If R9 matches the gen1 cell on the unrelated arm, the random arm is not doing its job, and the look-alike arm
  becomes the priority.

**Before running:**
- Enlarge the val eval on the unrelated, no-case and flip-transfer arms to all val X1s.
- Build the look-alike cells and the no-case SFT targets with the existing generator: Luna writes to the answer key;
  Granite restates with no case; same Jev gates. Format is v4 without mapping documents. **The no-case reply format
  needs Peter's confirmation.**

**Phase 2, only if phase 1 points there:**
- Relation balance: flips at 25 / 36 / 50%.
- Flip-transfer upsampling with hard-mined X1s.
- Near-miss flips (P9) replacing part of noflip.

---

## 8. Not verified / couldn't find

- **RAFT:** the per-dataset best P values, and the P = 100% scores (in Fig. 5, not the text). The secondary claim
  "80% oracle is best" is only partly backed by the text ("P = 80%" in one setting).
- **KAFT:** the mixture weights (Table 11) and the per-slice numbers in Fig. 2 were not extracted.
- **Not in the abstracts we read:**
  - mixtures for the Distracting Effect, PrismRAG, InstructReplay, approximate replay and SSR;
  - Chain-of-Note's training size;
  - Self-RAG's ablations (not reached).
- **HIRAG's 1:2:2 ratio** and the curriculum papers' numbers come from snippets.
- **From memory, not re-fetched today:** DoReMi, Skill-It, Kaushik CAD, contrast sets, Huang CAD-SNLI, R-Tuning, Min et
  al., Halawi et al., lost in the middle, GSM-IC, WikiContradict, ConflictBank, StoryAnalogy, IFBench, Dodge et al.
- **Venues not checked:** sufficient context (ICLR 2025) and Bianchi et al. (ICLR 2024).
- **No source found** that:
  - trains precedent or case applicability with deliberate inapplicable cases and reports a mixture ablation;
  - sweeps replay fraction for LoRA SFT on an 8B instruct model;
  - measures forgetting or format bleed for Granite 4.x;
  - shows a mixing-law fit working with ~10 SFT runs.
- **Tool calling:** whether vLLM's `hermes` parser works for Granite 4.2 (it is documented for 4.0) and with a served
  LoRA adapter; whether Inspect's BFCL uses native function calling (README unclear); the BFCL sample count (README
  says 4,981 and 3,981).
- **XSTest and StrongREJECT in Inspect** need a grader model. Which grader, and whether a local model is acceptable,
  is not settled; using an API grader would need Peter's go-ahead.
- **Timing:** the GPU-hour estimates in §5.2 and §7 are rough, scaled from M17 and the SFT run times, not measured.

---

## Sources

**Context use: RAG, distractors, conflict, faithfulness**
- RAFT, Zhang et al. 2024. <https://arxiv.org/abs/2403.10131>
- RetRobust, Yoran et al. 2024. <https://arxiv.org/abs/2310.01558>
- RA-DIT, Lin et al. 2024. <https://arxiv.org/abs/2310.01352>
- Self-RAG, Asai et al. 2024. <https://arxiv.org/abs/2310.11511>
- Chain-of-Note, Yu et al. 2023. <https://arxiv.org/abs/2311.09210>
- RAAT, Fang et al. 2024. <https://arxiv.org/abs/2405.20978>
- The Distracting Effect, Amiraz et al. 2025. <https://arxiv.org/abs/2505.06914>
- PrismRAG 2025. <https://arxiv.org/abs/2507.18857>
- HIRAG, EMNLP 2025 Findings. <https://aclanthology.org/2025.findings-emnlp.274.pdf>
- KAFT, Li et al. 2023. <https://arxiv.org/abs/2211.05110>
- Entity-based knowledge conflicts, Longpre et al. 2021. <https://arxiv.org/abs/2109.05052>
- Rich knowledge sources, complex conflicts, Chen et al. 2022. <https://arxiv.org/abs/2210.13701>
- Context-DPO, Bi et al. 2024. <https://arxiv.org/abs/2412.15280>
- Persuasion-Balanced Training, Stengel-Eskin et al. 2025. <https://arxiv.org/abs/2410.14596>
- Sufficient Context, Joren et al. 2024. <https://arxiv.org/abs/2411.06037>
- What evidence do LMs find convincing?, Wan et al. 2024. <https://arxiv.org/abs/2402.11782>
- WikiContradict. <https://arxiv.org/abs/2406.13805>
- ConflictBank. <https://arxiv.org/abs/2408.12076>
- Lost in the Middle. <https://arxiv.org/abs/2307.03172>
- GSM-IC. <https://arxiv.org/abs/2302.00093>
- GSM-Symbolic. <https://arxiv.org/abs/2410.05229>

**Counterfactual and contrast data; abstention**
- Kaushik et al. 2020. <https://arxiv.org/abs/1909.12434>
- Contrast sets, Gardner et al. 2020. <https://arxiv.org/abs/2004.02709>
- Natural perturbations, Khashabi et al. 2020. <https://arxiv.org/abs/2004.04849>
- Huang et al. 2020. <https://arxiv.org/abs/2010.04762>
- Joshi & He 2022. <https://arxiv.org/abs/2107.00753>
- R-Tuning. <https://arxiv.org/abs/2311.09677>
- Contextual noncompliance, Brahman et al. 2024. <https://arxiv.org/abs/2407.12043>

**Analogy and precedent**
- ARN, Sourati et al. 2024. <https://arxiv.org/abs/2310.00996>
- Relevant or Random, Yu et al. <https://arxiv.org/abs/2404.12728>
- Wei et al. 2023, flipped labels. <https://arxiv.org/abs/2303.03846>
- Min et al. 2022. <https://arxiv.org/abs/2202.12837>
- Halawi et al. 2023. <https://arxiv.org/abs/2307.09476>
- StoryAnalogy. <https://arxiv.org/abs/2310.12874>
- Overruled precedents. <https://arxiv.org/abs/2510.20941>
- Validate Your Authority. <https://arxiv.org/abs/2605.17691>
- Legal Rule Induction. <https://arxiv.org/abs/2505.14104>
- CARO. <https://arxiv.org/abs/2604.10504>
- RA-RFT. <https://arxiv.org/abs/2606.13680>

**Mixture selection and curriculum**
- DoReMi. <https://arxiv.org/abs/2305.10429>
- Data Mixing Laws. <https://arxiv.org/abs/2403.16952>
- RegMix. <https://arxiv.org/abs/2407.01492>
- Aioli. <https://arxiv.org/abs/2411.05735>
- Skill-It. <https://arxiv.org/abs/2307.14430>
- SFT mixing optimization. <https://arxiv.org/abs/2508.11953>
- FastMix. <https://arxiv.org/abs/2606.14971>
- Merging as a mixture proxy. <https://arxiv.org/abs/2602.04937>
- Directed transfer. <https://arxiv.org/abs/2609.39702>
- Dong et al. <https://arxiv.org/abs/2310.05492>
- Curriculum papers:
  - <https://arxiv.org/abs/2405.07490>
  - <https://arxiv.org/abs/2310.09518>
  - <https://arxiv.org/abs/2510.19099>
  - <https://arxiv.org/abs/2506.11300>
- Dodge et al. 2020. <https://arxiv.org/abs/2002.06305>

**Forgetting, replay, safety**
- LoRA Learns Less and Forgets Less. <https://arxiv.org/abs/2405.09673>
- RL's Razor. <https://arxiv.org/abs/2509.04259>
- Retaining by Doing. <https://arxiv.org/abs/2510.18874>
- SDFT. <https://arxiv.org/abs/2402.13669>
- Ren et al. <https://arxiv.org/abs/2402.11192>
- Continual-T0. <https://arxiv.org/abs/2205.12393>
- InstructReplay. <https://arxiv.org/abs/2611.32918>
- Approximate regularized replay. <https://arxiv.org/abs/2512.22337>
- SSR. <https://arxiv.org/abs/2403.01244>
- ProMoT. <https://arxiv.org/abs/2211.00635>
- Spurious forgetting. <https://arxiv.org/abs/2501.13453>
- Qi et al. <https://arxiv.org/abs/2310.03693>
- Safety-Tuned Llamas. <https://arxiv.org/abs/2309.07875>
- Safety Offset Learning. <https://arxiv.org/abs/2610.25611>
- Thinking Machines, On-Policy Distillation. <https://thinkingmachines.ai/blog/on-policy-distillation/>

**SFT practice**
- LIMO. <https://arxiv.org/abs/2502.03387>
- s1. <https://arxiv.org/abs/2501.19393>
- Small-model learnability gap. <https://arxiv.org/abs/2502.12143>
- LoRA Without Regret. <https://thinkingmachines.ai/blog/lora/>

**Evals**
- Tülu 3. <https://arxiv.org/abs/2411.15124>
- Inspect Evals. <https://ukgovernmentbeis.github.io/inspect_evals/>
- Inspect BFCL README. <https://github.com/UKGovernmentBEIS/inspect_evals/tree/main/src/inspect_evals/bfcl>
- lm-eval tasks. <https://github.com/EleutherAI/lm-evaluation-harness/blob/main/lm_eval/tasks/README.md>
- IFEval. <https://arxiv.org/abs/2311.07911>
- IFBench. <https://arxiv.org/abs/2507.02833>
- MMLU-Pro. <https://arxiv.org/abs/2406.01574>
- GPQA. <https://arxiv.org/abs/2311.12022>
- BBH. <https://arxiv.org/abs/2210.09261>
- XSTest. <https://arxiv.org/abs/2308.01263>
- StrongREJECT. <https://arxiv.org/abs/2402.10260>
- HarmBench. <https://arxiv.org/abs/2402.04249>
- WildGuard. <https://arxiv.org/abs/2406.18495>
- τ²-bench. <https://arxiv.org/abs/2506.07982>
- RULER. <https://arxiv.org/abs/2404.06654>
- LegalBench. <https://arxiv.org/abs/2308.11462>
- vLLM tool calling. <https://docs.vllm.ai/en/latest/features/tool_calling/>
- IBM Granite with vLLM. <https://www.ibm.com/granite/docs/run/granite-with-vllm-containerized>
