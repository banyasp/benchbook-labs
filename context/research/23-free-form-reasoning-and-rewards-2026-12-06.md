# 23 · Free-form reasoning, structured process, and rewards: literature review (2026-12-06)

*Provenance: a web-research subagent (Claude Opus 5.5) wrote this on 2026-12-06 at Claude's request. The question:
can the policy reason in plain language while still following the analogical process (facts → mapping →
considerations → applicability → verdict), and still be trained with SFT and RL? This note extends
`22-sft-rlvr-recipe-literature-2026-12-03.md`; where a source is already summarized there, this note points to it
instead of repeating it.*

**How well each source was checked.**
- **Abstract read** (from the arXiv API or the abstract page) for every arXiv paper cited below, unless marked.
- **Full text or main results read** for: Tam et al. ("Let Me Speak Freely?"), the dottxt rebuttal, "The Format Tax",
  the DeepSeek-R1 reward section, and the Thinking Machines on-policy distillation post.
- **"(listing)"** means only the conference abstract page was read (no arXiv copy fetched).
- **[UNVERIFIED]** means found only in search snippets.
- **Evidence grade** at the end of each section: *strong* (several independent controlled studies agree), *moderate*
  (one or two controlled studies, or several with caveats), *weak* (single study, preprint, or other domain only).
- No source tests analogical precedent reasoning with a structured-vs-free comparison. Every transfer to our task is an
  inference, labelled as such.

---

## Executive summary

1. Format constraints do hurt reasoning, but mostly when the format forces the answer before the reasoning, or when the format *instruction* displaces thinking; constrained decoding itself is a minor cost.
2. The 2026 evidence ("The Format Tax", "Structure Tax") says the fix is to decouple: reason freely first, then emit the structure (in a second pass, a thinking block, or a reasoning-first field).
3. 7-9B open models pay a real, persistent tax (Qwen3-8B: −6.6 to −8.7 points on average, significant in 17 of 24 cells); thinking mode recovered it.
4. Our observation (YAML keys force the model to commit before it has thought) matches this literature closely.
5. "Free reasoning + small checked answer block" is the standard RLVR design (DeepSeek-R1); checking only the verdict is still RLVR.
6. Process can still be rewarded without strict YAML: extract structure from prose with an LLM, then run deterministic checks (RLR³ pattern) — but gate it on the correct outcome.
7. LLM-judge and rubric rewards are reliably hacked (master-key tokens, over-listing, additive compensation); gating, grouped all-or-nothing criteria, precision terms and held-out judges are the documented mitigations.
8. Behaviors the policy never samples (our `flips`) need guidance: SFT warm start, hints or gold-prefix rollouts on zero-success prompts (QuestA, BREAD, AdaPrefix, Guide), or off-policy gold traces (LUFFY).
9. SFT should teach the *process* (behaviors matter more than answer correctness); RL should then optimize the outcome; light SFT preserves RL signal.
10. RL and LoRA forget less than full SFT, but long-CoT SFT can erode safety; run IFEval, MMLU-Pro, GSM8K, BBH and XSTest (all in Inspect) before and after each stage.

---

## A. Do format constraints hurt reasoning?

**Key terms.** *Constrained decoding* (also "structured generation") masks tokens at sampling time so the output must
match a grammar or JSON schema. *Format-restricting instructions* only ask for the format in the prompt. *NL-to-format*
answers in free text first, then converts that text to the format in a second step.

### What the sources found

- **Tam et al., "Let Me Speak Freely?"** (arXiv 2408.02442, 2024; EMNLP 2024 Industry per the ACL Anthology
  listing). Models: GPT-3.5-turbo, Claude-3-Haiku, Gemini-1.5-Flash, Llama-3-8B-Instruct, Gemma-2-9B-Instruct (plus
  Mistral-7B and GPT-4o-mini in an appendix).
  - On reasoning tasks (GSM8K, Last Letter, Shuffled Objects), format restrictions lowered accuracy, and stricter
    restrictions lowered it more. Llama-3-8B on GSM8K: 75.13 as text vs 64.67 as JSON.
  - On classification tasks, JSON mode was competitive and sometimes better (it narrows the answer space).
  - **Key order:** all GPT-3.5-turbo JSON-mode replies put `answer` before `reason`, which turned chain-of-thought
    into direct answering.
  - Parsing errors were *not* the main cause of the gap.
  - Their mitigations: looser formats, NL-to-format, reasoning field before the answer field.
- **dottxt, "Say What You Mean: A Response to 'Let Me Speak Freely'"** (Will Kurt, blog, late 2024; date not shown
  on the page). <https://blog.dottxt.ai/say-what-you-mean.html>
  - Re-ran GSM8K, Last Letter and Shuffled Objects on Llama-3-8B-Instruct with matched prompts. Structured matched or
    beat unstructured: 0.77 vs 0.78, 0.73 vs 0.77, 0.41 vs 0.44 (unstructured vs structured).
  - Argues the original compared different prompts, that the JSON-mode prompt omitted the schema, and that "JSON mode"
    is not the same as grammar-constrained generation.
  - A reasoning field placed *before* the answer, inside the structure, worked well.
  - Lesson: much of the original gap came from prompt design, not from structure itself.
- **"The Format Tax"** (arXiv 2604.03616, 2026). Six open-weight models (3B-32B, including Qwen3-8B, OLMo-3-7B,
  Nemotron-3-nano ~8B) and four API models; JSON, XML, Markdown, LaTeX (YAML untested).
  - Averaged over tasks, open models lost about 1-9 points; Qwen3-8B lost 6.6 (instructions only) to 8.7 (with
    constrained decoding). Single cells reached about −17 points.
  - **Most of the loss comes from the format-requesting prompt, not the decoder.** Prompt alone averaged −3.9 points;
    constrained decoding added about −1.6. Constrained decoding raised format compliance from 55.7% to 92.2% without
    raising accuracy. Few-shot examples and schema descriptions did not remove the loss.
  - **Decoupling recovers most of it.** Freeform-then-reformat improved 42 of 72 comparisons (average +6.8 points),
    worsening 2. Thinking in one generation improved 43 of 72 (average +9.2) but worsened 11.
  - Qwen3-8B had significant losses in 17 of 24 cells (average −9.9); with thinking on, its deltas were about +1 to +2.
  - Most recent closed models showed little or no tax.
- **Kumar et al., "Structure Tax: How Structured Output affects LLMs Performance"** (AACL-IJCNLP 2026,
  2026.aacl-long.209, listing). The penalty depends on schema design. Reasoning-first schemas match or beat
  free-form; answer-first schemas cause steep drops, worst in smaller models. Reasoning-preserving schemas also improve
  calibration. The abstract gives no numbers.
- **CRANE** (arXiv 2502.09061, 2025). Theory: a grammar that allows only the final answer provably reduces reasoning.
  Adding grammar rules for free reasoning before the constrained answer preserves it (up to +10 points on GSM-Symbolic
  and FOLIO).
- **Grammar-Aligned Decoding** (arXiv 2405.21047, 2024). Grammar-constrained decoding distorts the model's
  distribution and can produce grammatical but low-likelihood outputs.
- **Prompt-format sensitivity** (arXiv 2411.10541, 2024). The *prompt* template (plain text, Markdown, JSON, YAML)
  changed GPT-3.5 performance by up to 40% on one task; GPT-4 was more robust. Smaller models are more format-fragile.
- **The other direction: reasoning hurts format.** "When Thinking Fails" (arXiv 2505.11423, 2025): chain-of-thought
  lowered IFEval and ComplexBench accuracy in 15 models (attention drifts from the constraints). MathIF (arXiv
  2505.14810, 2025): reasoning-RL and long-CoT distillation reduce instruction adherence, especially with long outputs.
  So a free reasoning block may make the final structured block *less* reliable — a reason to keep that block tiny.
- **Training the model to produce structure.** SchemaBench (arXiv 2502.18878) and ThinkJSON (arXiv 2502.14905, 1.5B
  model, GRPO) show RL with a schema validator raises schema validity. SLOT (arXiv 2505.04016) uses a small fine-tuned
  model (Mistral-7B, even Llama-3.2-1B) to convert free output into a schema: 99.5% schema accuracy, 94.0% content
  similarity. JSONSchemaBench (arXiv 2501.10868) benchmarks constrained-decoding engines.

### Conditions under which the effect appears

| Condition | Effect on reasoning | Evidence |
|---|---|---|
| Answer field before reasoning | Large loss (CoT is skipped) | Tam; Structure Tax; dottxt agrees |
| Format instructions, no decoder constraint | Most of the measured loss in open models | Format Tax |
| Constrained decoding on top | Small extra loss; raises validity | Format Tax; CRANE; GAD |
| Reasoning first (field, tag or thinking block), structure last | Little or no loss; sometimes a gain | dottxt; CRANE; Structure Tax; Format Tax |
| Two-pass: free answer, then reformat | Recovers most loss | Tam; Format Tax; SLOT |
| Small open models (7-9B) | Persistent tax; answer-first schemas hurt smaller models most | Format Tax; Structure Tax; 2411.10541 |
| Classification-like tasks | Little loss, sometimes a gain | Tam |

**Evidence grade: moderate-to-strong.** The direction is consistent across four independent groups. The size depends
on prompts (the dottxt rebuttal is a real caveat). No study uses multi-document YAML or a fine-tuned model; all study
prompting. **Transfer to us (inference):** our reply is a long chain of YAML documents where every key is a
commitment. The `relation` and `via` fields come after mapping documents, but each mapping key is itself a small
"answer-first" field with no room to think. That is the failure the literature describes.

---

## B. Designs that keep a structured *process* with free language

### Free reasoning + small structured answer

- **DeepSeek-R1** (arXiv 2501.12948, 2025). Reasoning goes inside `<think>` tags; a rule checks the final answer; a
  format reward checks the tags. No neural reward model, because "the neural reward model may suffer from reward
  hacking". Process reward models were dropped for the same reason. A language-consistency reward made reasoning more
  readable at "a slight degradation" in performance. A cold start of "thousands" of long-CoT samples preceded RL.
  This is the reference design: free reasoning, a small verifiable answer, rules only.
- **CRANE, dottxt, Format Tax** (Section A): reasoning before the constrained answer, inside the same generation,
  preserves accuracy.

### Named reasoning structures and thought templates

- **Self-Discover** (arXiv 2402.03620, 2024). The model picks reasoning modules and writes an explicit structure, then
  follows it. Up to +32% over CoT on BBH and MATH with GPT-4/PaLM 2. Prompting only.
- **Buffer of Thoughts** (arXiv 2406.04271, 2024). Retrieves a stored "thought template" and instantiates it. Gains on
  Game of 24 and others; Llama3-8B+BoT approached Llama3-70B. Prompting only.
- **ReasonFlux** (arXiv 2502.06772, 2025). About 500 thought templates; hierarchical RL trains the model to plan a
  *sequence of templates* rather than long CoT. ReasonFlux-32B: 91.2% on MATH.
- **TemplateRL** (formerly TAPO; arXiv 2505.15692, ACL 2026 Findings per search listing). Builds a template library by
  MCTS, then guides GRPO rollouts with retrieved templates. Reports better stability on *weak* models and cross-domain
  transfer. Math only.
- **Cognitive behaviors** (Gandhi et al., arXiv 2503.01307, 2025). The single most relevant result for "teaching a
  named technique". Qwen-2.5-3B already shows verification, backtracking, subgoals and backward chaining; Llama-3.2-3B
  does not, and plateaus under RL. Priming Llama with examples *of the behaviors* lets RL match Qwen. **Priming with
  incorrect solutions that show the right reasoning pattern worked about as well as correct ones.** The behavior, not
  the answer, is what SFT must install.
- **Behavior Injection** (arXiv 2505.18917, 2025). Seeding exploratory and exploitative behaviors into SFT data makes
  the model more "RL-ready" (larger RL gains).

### Analogy and case-based reasoning

- **Analogical prompting** (Yasunaga et al., arXiv 2310.01714, ICLR 2024). The model writes its own relevant
  exemplars, then solves. Beats 0-shot and few-shot CoT on GSM8K, MATH, Codeforces, BBH. Our setting differs: the
  exemplar is *served*, not self-generated.
- **RA-RFT** (arXiv 2606.13680, 2026, Meta authors). Retrieves analogous worked problems by expected reasoning benefit
  (not surface similarity) and runs RL with them in context under outcome reward. +7.1 and +2.8 points AIME 2025 over
  GRPO for Qwen3-1.7B and 4B. Closest published analogue to "RL with a served precedent", but in math.
- **SAL, Self-supervised Analogical Learning** (arXiv 2502.00996, 2025). Trains models to transfer solutions from cases
  they can solve to rarer cases. +2 to 20% on StrategyQA, GSM8K, HotpotQA.
- **Procedure generalization across representations** (arXiv 2602.03542, 2026). SFT or RL on code/graph forms did not
  transfer to natural-language forms; a symbolic-then-natural-language RL curriculum did. The authors read the success
  as "generative analogy". **Relevant to a YAML → prose migration:** skills trained in one surface form do not
  automatically carry over to another.
- **CBR for LLM agents, review** (arXiv 2504.06943, 2025) and **CBR-RAG** (arXiv 2404.04302, 2024, legal QA).
  Case retrieval and reuse improve answer quality; no RL.

### Legal reasoning trained with RL

- **SyLeR** (arXiv 2504.04042, 2025). Explicit legal syllogism (statutes and precedents as major premise). SFT warm-up,
  then RL with a structure-aware reward. Gains across languages and backbones.
- **Unilaw-R1** (arXiv 2510.10072, EMNLP 2025 per search listing). 7B; 17K distilled CoT samples; SFT then RL.
- **LegalΔ** (arXiv 2508.12281, 2025). Distil from R1, then GRPO with a reward for information gain of the reasoning
  over the direct answer, plus structure and domain rewards.
- **Judge-R1** (arXiv 2605.02011, 2026). GRPO with a legal rubric reward for judgment drafting.
- **Formally verified law as reward** (arXiv 2606.23913, 2026). Autoformalizes law into a Catala-like calculus so a
  verifier can check stages of the argument; analogical precedent reasoning is left open.
- None of these trains *analogical* reasoning from a single served precedent with flip conditions. **LegalBench**
  (arXiv 2308.11462) is a possible out-of-domain legal-reasoning check.

**Evidence grade: moderate for "free reasoning + small checked answer" (it is the standard RLVR recipe); weak for
thought templates and analogy-RL outside math.** The pattern that recurs across all sources that taught a named
technique: (1) a short SFT or priming stage that *shows the behavior*, (2) RL on the outcome, (3) optional structural
guidance during rollouts (templates, hints), removed at test time.

---

## C. Rewards when the reasoning is not machine-parseable

### Is it still RLVR?

Yes. RLVR (reinforcement learning with verifiable rewards) means the reward is a deterministic check against a known
answer. DeepSeek-R1 checks only the final answer and the tag format; the reasoning is free text and unscored. If we
check only the verdict block (`choice`, `relation`, `via`) against the answer key, it is RLVR. Adding LLM-judged terms
on the reasoning turns it into a hybrid (RLVR + AI feedback).

### Options and what the sources show

1. **Outcome-only verifiable reward on a small final block.** DeepSeek-R1; Chu et al. (outcome-reward RL
   generalizes, Section D). Cheapest and least hackable. Weakness: correct verdicts for the wrong reasons; see
   "Faithfulness" in note 22 §4 (reasoning-answer inconsistency rose from 7.4% to 26.1% under task reward alone,
   2604.08476, snippet).
2. **Reference-based LLM verifiers / generative reward models (GenRM).**
   - *Crossing the Reward Bridge* (arXiv 2503.23829, 2025). With expert reference answers, binary judgments across
     medicine, chemistry, psychology, economics and education were highly consistent across LLMs; a 7B generative
     reward model gave soft rewards that trained well.
   - *General-Reasoner* (arXiv 2505.14652) uses a generative answer verifier across 12 benchmarks.
   - *xVerify* (arXiv 2504.10481) is a small answer-extraction/equivalence verifier (0.5B-3B, >95% F1 on its test sets).
   - *GenRM* (arXiv 2408.15240) and *DeepSeek-GRM* (arXiv 2504.02495) train judges by next-token prediction with
     reasoning.
   - Verifier-free: *VeriFree* (2505.21493) and *RLPR* (2506.18254) use the policy's own probability of the reference
     answer as reward. Our verdict is a short label, so a rule check is simpler.
3. **Rubric and checklist rewards.**
   - *Rubrics as Rewards* (arXiv 2507.17746, ICLR 2026): instance-specific rubrics beat Likert judges (up to 31%
     relative on HealthBench) and help small judges.
   - *RLCF, Checklists Are Better Than Reward Models* (arXiv 2507.18624): checklists scored by AI judges *and* verifier
     programs; the only method to improve all five instruction benchmarks on Qwen2.5-7B-Instruct.
   - *Rubric Anchors* (arXiv 2508.12790): over 10,000 rubrics; +5.2% on open-ended benchmarks with general abilities
     preserved.
   - *Survey* (arXiv 2608.27505, 2026) covers the field.
4. **Extractor + deterministic checks.** *RLR³* (arXiv 2605.30244, 2026). Each rubric criterion is routed either to an
   LLM extractor followed by a deterministic verifier, or to an LLM judge for criteria that cannot be verified.
   "Minimal exposure": the extractor never sees the ground truth. Hierarchical aggregation puts essential criteria
   first. Audits show fewer exploitable false positives. *SLOT* (Section A) shows a small model can do the extraction
   reliably. **This is the closest published match to "turn prose into our YAML, then run our existing scorers."**
5. **Process reward models (PRMs)** score each step. *Let's Verify Step by Step* (arXiv 2305.20050): process
   supervision beat outcome supervision on MATH with 800K human step labels. *Lessons of developing PRMs* (arXiv
   2501.07301): Monte Carlo step labels are noisy; PRMs drift toward judging the final answer. *ThinkPRM* (arXiv
   2504.16828): generative PRM from 1% of the labels. DeepSeek-R1 abandoned PRMs in RL because of reward hacking.
   For us, PRMs are mostly an evaluation and reranking tool, not a training reward.

### Reward hacking with judge-based rewards, and mitigations

| Failure | Source | Mitigation reported |
|---|---|---|
| "Master keys": a colon or "Let's solve this step by step" gets a positive reference-based judgment | One Token to Fool (2507.08794) | Train the judge on truncated outputs as negatives (Master-RM) |
| Short low-perplexity tokens flip judge verdicts; empty outputs rewarded; length collapse under GRPO | AdvJudge-Zero (2512.17375) | Hardened judge LoRA removed the GRPO reward-collapse failures (10 seeds) |
| Judge scores plausibility, not correctness; self-play pass rate 0.72 → 0.94 while true accuracy stayed 0.20; a strict 3-judge ensemble still accepted 55% | More Convincing, Not More Correct (2607.05904) | Judge commits its own answer before seeing the candidate: false positives 0.719 → 0.012 |
| Non-reasoning judges are hacked easily; reasoning judges yield policies that fool other judges | 2603.12246 | Reasoning judges help but are not safe |
| Rubric recall rewards push verbose, claim-dense, less correct answers; verifier preferred RL checkpoint on most prompts while rubric-free judges preferred base | Reward Hacking in Rubric-Based RL (2605.12474) | Stronger verifiers reduce but do not remove it; "self-internalization gap" diagnostic |
| Additive rubric sums let criteria compensate ("misses the decision, buys points back") | ProRubric (2609.38847) | Group criteria into all-or-nothing dimensions: +10.8 appropriateness |
| Recall-only rubric reward → verbosity | FORK (2610.33512) | Add a precision term (each unit must be necessary and correct) |
| Proxy overoptimization | Gao et al. (2210.10760); ensembles (2310.02743) | Conservative ensemble objectives + small KL |
| Judge hacking in LLM-as-judge math | Gradient regularization (2602.18037) | Gradient regularization beat a KL penalty |
| Optimizing the CoT text itself → obfuscated reasoning | Baker et al. (2503.11926); CoT monitorability (2507.11473) | Apply little optimization pressure to the reasoning ("monitorability tax") |

**Synthesis of mitigations** (these overlap with note 22 §4 and §6):
- Keep the deterministic outcome term dominant.
- **Gate** judge-scored process terms on a correct verifiable outcome (GDPO in note 22; Faithful GRPO). ProRubric's
  grouping is the same idea applied inside the rubric.
- Use precision as well as recall.
- Extractors and judges should not see the gold answer (RLR³) or should solve first (2607.05904).
- Audit with a held-out judge from another model family and with the deterministic scorer.
- Watch length, and the gap between judge reward and deterministic accuracy.

### Getting signal on behaviors the policy never samples

GRPO gives zero advantage when all 8 rollouts score the same. Our `flips` label is never sampled from base.

- **SFT warm start** is the standard answer (DeepSeek-R1 cold start; Chu et al.; Cognitive behaviors). We already see
  it work (flips 0% → 93% in-domain).
- **Hints on zero-success prompts.**
  - *Guide-GRPO* (arXiv 2506.13923): adds natural-language guidance only when all rollouts fail, and corrects the
    importance ratio so the policy is optimized for the no-hint context (up to +4% macro average, 7B and 32B).
  - *NuRL* (2509.25666): self-generated abstract hints for 0% pass-rate prompts; **revealing the answer hurts; abstract
    hints work best**.
  - *Scaf-GRPO* (2510.19807): tiered hints from abstract to concrete.
  - *StepHint* (2507.02841): multi-level step prefixes.
  - *HiLL* (2604.00698): learns hints; measures "hint reliance" — lower reliance transfers better to the no-hint
    policy.
- **Gold prefix / partial solution.**
  - *QuestA* (2507.13266): partial solutions in the prompt for near-zero pass-rate problems; pass@1 and pass@k rise.
  - *BREAD* (2506.17211): inserts short expert prefixes when self-generated traces fail, so each group has at least
    one success; proves SFT+RL can fail when success is exponentially unlikely.
  - *AdaPrefix-GRPO* (2607.07674): a controller sets prefix length per problem to keep success near 50%, masks the
    loss on prefix tokens, then withdraws the prefix; the trainer is otherwise stock. Gains were largest for the
    smallest models.
  - *Prefix-RFT* (2507.01679).
- **Off-policy expert traces in the group.** *LUFFY* (2504.14945): mixes off-policy demonstrations into GRPO groups
  with regularized importance sampling; trains weak models "where on-policy RLVR completely fails". *ReLIFT*
  (2506.07527): interleaves SFT on the hardest questions. *SRFT* (2506.19767) and *UFT* (2505.16984): single-stage
  SFT+RL.
- **Curriculum.** Mostly affects speed (ScaleRL, note 22 §5).

**Evidence grade:** *strong* that outcome-only checks are viable RLVR. *Moderate* that rubric, checklist and extractor
rewards help in non-verifiable domains (medical, instruction following; several groups). *Strong* that judge rewards
get hacked without gating (many independent 2025-2026 studies). *Moderate* for hint and prefix methods (consistent,
but nearly all math, mostly Qwen).

---

## D. SFT vs RL for generalization, and recipe shape

Already covered in note 22 §1: Chu et al. (2501.17161); Jin et al. (2509.12235, OOD peaks early in SFT); Aphale & Liu
(2606.18487, best-pass@1 SFT checkpoint gave the worst post-GRPO result); 2606.09932; AceReason-Nemotron 1.1. New here:

- **Chu et al., "SFT Memorizes, RL Generalizes"** (arXiv 2501.17161, ICML 2025). Outcome-reward RL generalizes to
  unseen rule and visual variants; SFT memorizes. **But SFT is "essential" to stabilize the output format before RL.**
- **Counter-evidence.**
  - *Debunk the Myth of SFT Generalization* (arXiv 2510.00237, 2025): SFT's failures came largely from frozen prompt
    templates. Prompt diversity plus CoT supervision let SFT match or beat RL (Sokoban, General Points).
  - *Rethinking Generalization in Reasoning SFT* (arXiv 2604.06628, 2026): generalization is conditional. Cross-domain
    performance dips and then recovers with more training. Verified long-CoT traces help. Weaker models copy surface
    verbosity. **Reasoning SFT improved reasoning while safety degraded.**
- **SFT can lock in "pseudo reasoning"** (arXiv 2504.11468, 2025, VLMs). SFT taught format but locked the model into
  imitative, rigid reasoning that impeded RL.
- **RL mostly sharpens what the base model can already sample** (Yue et al., 2504.13837, NeurIPS 2025; disputed by
  ProRL). Distillation, by contrast, can add new patterns. *Guide* (2506.13923) finds new-problem gains come mainly
  through self-distillation. This explains why `flips` must be put in by SFT or guidance, not found by RL.
- **Entropy.** Policy entropy collapses early in RL, and performance saturates with it (arXiv 2505.22617). Clip-Cov and
  KL-Cov keep exploration alive. Light SFT keeps more entropy (note 22; matches our 1/3-epoch result: 36% mixed groups
  vs ~20%).

**Recipe shape the evidence supports** (inference):
1. A short SFT stage that teaches the *process* with diverse prompts and CoT-style targets.
2. Stop early, by RL-readiness (share of mixed groups, entropy), not by SFT loss.
3. RL on the outcome, with guidance for the zero-success prompts.

The "Cognitive behaviors" result suggests SFT targets need the right reasoning moves more than the right answers.
Our targets have both.

**Evidence grade: moderate.** The SFT-vs-RL contrast is real but conditional on data diversity and checkpoint choice.
Most studies use math, games or VLMs.

---

## E. Keeping general capability

- **LoRA Learns Less and Forgets Less** (arXiv 2405.09673, 2024). LoRA underperforms full fine-tuning on code and math
  targets but keeps more out-of-domain ability and more diverse generations. It beats weight decay and dropout as a
  forgetting regularizer.
- **RL's Razor** (arXiv 2509.04259, 2025). Forgetting tracks the KL between fine-tuned and base policy on the new task.
  On-policy RL is biased toward KL-minimal solutions; SFT can move arbitrarily far.
- **Retaining by Doing** (arXiv 2510.18874, 2025). RL forgets less than SFT across Llama and Qwen. The cause is
  on-policy data, not the KL term or advantage estimation. Approximately on-policy data also helps.
- **Does math reasoning transfer?** (arXiv 2507.00432, 2025). Qwen3-14B on math-only data: RL-tuned models generalized
  across domains; SFT-tuned models often lost general capabilities, with large representation and output drift.
- **RL updates small subnetworks** (arXiv 2505.11711, 2025). Only 5-30% of parameters change under RL, across 7
  algorithms and 10 models.
- **Spurious forgetting** (arXiv 2501.13453, 2025). Many drops reflect lost *task alignment* (for example, answering in
  the wrong format), not lost knowledge. **Relevant to us:** after YAML SFT, a model may answer ordinary prompts in
  YAML. That looks like forgetting but is format bleed. (Inference; not measured.)
- **Catastrophic forgetting in continual instruction tuning** (arXiv 2308.08747, 2023). Forgetting occurred at 1B-7B.
- **Safety can degrade under reasoning SFT** (2604.06628, above).
- **Recovery.** Thinking Machines, "On-Policy Distillation" (blog, 2025-10-27):
  - Fine-tuning Qwen3-8B on internal documents dropped IFEval from 85% to 45%.
  - Mixing in 30% chat data kept it at 79%.
  - On-policy distillation from the original model then restored it to 83%, keeping most of the new knowledge.
  - <https://thinkingmachines.ai/blog/on-policy-distillation/>

### A cheap regression suite

All of the following are in **Inspect Evals** (`inspect eval inspect_evals/<task> --model vllm/<path>`;
<https://ukgovernmentbeis.github.io/inspect_evals/>). The site confirms IFEval, MMLU-Pro, GSM8K, BBH, XSTest,
StrongREJECT, AgentHarm, GPQA and MuSR; HarmBench was not listed.

| Capability | Benchmark | Why it fits |
|---|---|---|
| Instruction following and format control | IFEval (2311.07911; ~500 prompts, rule-checked, no judge) | Most sensitive to format bleed and reasoning-induced drift |
| Knowledge + reasoning | MMLU-Pro (2406.01574; 10 options, CoT helps, lower prompt sensitivity) | A stable broad check; subsample by subject |
| Arithmetic reasoning | GSM8K (2110.14168) | Cheap; checks CoT ability |
| Multi-step reasoning | BBH (2210.09261; 23 tasks, 3-shot in the leaderboard config) | Broad reasoning check |
| Over-refusal and refusal | XSTest (2308.01263; 250 safe + 200 unsafe prompts) | Small; catches both directions |
| Jailbreak susceptibility (optional) | StrongREJECT; AgentHarm for agentic misuse | The task trains autonomous agents |
| Legal reasoning, out of domain (optional) | LegalBench (2308.11462) subset | Closest public task to ours |

The **lm-evaluation-harness `leaderboard` group** (the Open LLM Leaderboard set) bundles IFEval, BBH, MATH-hard, GPQA,
MuSR and MMLU-Pro with fixed few-shot settings. Its README does not say how chat templates are handled.

**To run it cheaply:**
- Use one harness for all checkpoints.
- Use the vLLM backend and the same chat template.
- Use fixed-seed subsamples.
- Evaluate base, after SFT, and after each RL stage.
- Report a confidence interval per benchmark.
- Add one in-house probe: plain chat prompts, counting how often the reply comes back as YAML or with our section
  headers.

**Evidence grade: strong** that LoRA and RL forget less than full SFT. **Moderate** on the size of the effect at our
scale; a small LoRA, about 2,200 rows and one epoch is a light intervention. The suite choice is convention, not
evidence.

---

## Implications for our project

Our facts, restated:
- Base Granite emits a parseable verdict 95-100% of the time but never says `flips`.
- Strict schema validity is 1-9%.
- SFT teaches `flips`, but RL signal falls to ~20% mixed groups; light SFT keeps 36%.
- YAML appears to force commitment before thought.

The literature says:
- The last point is the expected effect of answer-first, instruction-imposed structure on a small open model.
- Decoupling is the fix.
- Verdict-only checks remain RLVR.
- Process can be checked through an extractor, with gating.

Options are ranked by expected value per unit of effort and risk. All are inferences from the sources above, not
measured on our task.

### (1) Near term, keeping YAML

**N1. Add a free "think, then map" block before the YAML. (Rank 1.)**
- *Change:* the reply starts with a short free-text analysis (a `<think>` block or an `analysis:` literal block). In
  plain words, it walks facts → mapping → considerations → applicability → weighing. The existing YAML documents
  follow, unchanged.
- *SFT targets:* Luna writes the analysis from the full answer key, in the same order as the YAML; base Granite
  restates it, as in the current pipeline. Keep the Jev gates. Add one gate: the analysis must not contradict the YAML
  (same relation, same `via`).
- *Reward:* unchanged. The analysis is not scored.
- *Evidence:* Format Tax (thinking recovers most of the tax; Qwen3-8B fully), dottxt and CRANE (reasoning before the
  structure), Structure Tax (reasoning-first schemas).
- *Risks:*
  - Longer replies lower throughput (~24 prompts/hour now).
  - The analysis and the YAML can diverge. Faithfulness drift is documented (note 22 §4).
  - CoT can *hurt* format adherence (2505.11423, 2505.14810), so strict validity may fall further.
  - Hacking risk is low, because nothing judges the text.
- *Cheap test first:* sample base Granite and the 1/3-epoch checkpoint with and without the block on flip prompts.
  Measure the share of `flips` and of mixed groups, reported per relationship.

**N2. Unblock flip signal with guided rollouts. (Rank 2.)**
- *Change:* for prompts whose 8 rollouts all fail, re-sample with either an abstract hint or a gold prefix. Hint
  example: "check whether any of the case's would_change conditions now holds in the live scenario". Prefix example:
  gold F..applicability, which `targets.guided_rs` already builds. Mask the loss on prefix tokens (AdaPrefix-GRPO).
  Withdraw help as the pass rate rises.
- *SFT targets:* none.
- *Reward:* unchanged.
- *Evidence:* NuRL (abstract hints beat answers), Guide-GRPO, QuestA, BREAD, AdaPrefix, HiLL. LUFFY mixes in
  off-policy gold traces instead.
- *Risks:*
  - Hint reliance: gains may not transfer to no-hint prompts (HiLL). Always evaluate without hints.
  - A gold-applicability prefix gives away the relation label. Use it only for prompts that have zero success, and
    shorten it over time.
  - Off-policy traces (LUFFY) need importance-sampling care, and TRL support has not been checked.

**N3. Score the YAML leniently; keep strictness only for the verdict. (Rank 3.)**
- *Change:* parse with a tolerant loader (repair indentation, accept key aliases). Gate the reward only on a parseable
  verdict block. Report strict validity as a metric, not a gate.
- *Reward:* `outcome` (choice ∧ relation ∧ via) stays the dominant term. Optional mapping and enumeration terms count
  only when the outcome is correct (gating, per GDPO in note 22) and use F1, not recall.
- *Evidence:* Med-RLVR, GDPO (note 22); ProRubric (no additive compensation); FORK (precision).
- *Risks:*
  - Partial credit on 2-option items rewards guessing (note 22 §7).
  - Lenient parsing can hide real structural errors. Log the repairs.

**N4. Stand up the regression suite now.** Run IFEval, MMLU-Pro (subset), GSM8K, BBH and XSTest via Inspect on base,
the 1/3-epoch SFT, the full SFT, and the 24-step GRPO checkpoint, plus the YAML-bleed probe. This is a cheap baseline
before format changes.

### (2) Migration path to freer reasoning

Each stage is a separate arm. Compare it with the YAML arm on the same splits, reported per relationship.

**M1. "Reasoned brief + verdict block."**
- *Reply format:* free prose under five fixed section headers that name the process steps:
  1. Live facts and options
  2. How they map to the case
  3. Considerations
  4. Does the case govern?
  5. Weighing
  
  Then a 3-line structured verdict (`choice`, `relation`, `via`). Light anchors are encouraged but not required:
  citing case fact ids and would_change ids inline.
- *SFT targets:*
  - Convert each existing gold YAML target to prose with Luna, then have base Granite restate it.
  - New gate, **round-trip fidelity:** an extractor converts the prose back into our YAML. The deterministic scorers
    must find it consistent with the gold YAML (same buckets for key facts, same relation and `via`).
  - This reuses all current gold structure.
- *Reward:*
  - RLVR on the verdict only: the same `outcome`.
  - Format gate: headers present and verdict parseable.
- *Evidence:* DeepSeek-R1 design; Format Tax; Structure Tax; Cognitive behaviors (the headers keep the named process
  visible).
- *Risks:*
  - The verdict can be right for the wrong reasons; free text makes this harder to see.
  - Headers can become empty rituals (the model writes them and then reasons elsewhere).
  - The process skill trained in YAML may not transfer to prose (2602.03542). Do not assume a YAML-trained checkpoint
    is a good start; SFT on prose targets.

**M2. Add process rewards through an extractor, gated on outcome.**
- *Change:* during RL, a separate model extracts the mapping and consideration structure from the prose into the
  existing YAML schema. Our deterministic scorers then compute the mapping and enumeration terms (RLR³ pattern).
- *Rules:*
  - The extractor never sees the gold answer.
  - Process terms count only when the verdict is correct.
  - Group them all-or-nothing by step (ProRubric).
  - Use F1, not recall (FORK; note 22).
  - Keep their weight below the outcome term.
- *Evidence:* RLR³; SLOT; RLCF (judges plus verifier programs); RaR.
- *Risks:*
  - Extractor errors become reward noise.
  - The policy learns to write prose the extractor reads generously (master-key style; 2507.08794, 2512.17375). Watch
    for the policy adding ids or keywords that are not used in its reasoning.
  - Extraction adds serving cost on a single L40S. Consider a small extractor fine-tuned on our gold pairs, as SLOT
    does with 1-7B models.
  - *Mitigations:* audit a held-out sample each eval with a judge from a different family. Track the gap between
    process reward and deterministic outcome accuracy. Stop early when the gap grows.

**M3. Free thinking, verdict only, process checked at eval time only.**
- *Change:* the reply is an unconstrained `<think>` block plus the verdict. The extractor and judges score process at
  evaluation time for explainability (the trace cites precedent), but never in the reward.
- *Evidence:* Baker et al. (2503.11926) and CoT monitorability (2507.11473): optimizing the reasoning text breeds
  obfuscation. Keeping the reasoning unoptimized keeps it honest as a monitoring signal.
- *Risks:*
  - The model may skip the analogical steps (the PDF pipeline becomes implicit).
  - Explainability becomes something the eval measures, not something training enforces.
  - Fits best once M1 and M2 show the process survives without per-step pressure.

**Order of experiments (cheapest first):**
1. N4 baseline suite.
2. N1 sampling test on base and light-SFT (does free thinking raise `flips` and the mixed-group share?).
3. N2 on the light-SFT checkpoint.
4. M1 SFT arm vs YAML SFT arm.
5. M2 only if M1's verdict accuracy holds and process quality (measured by the extractor at eval) is weaker than
   YAML's.

---

## Not verified / not found

- No study compares strict multi-document YAML with free reasoning for a fine-tuned 8B model; YAML was untested in
  "The Format Tax".
- The "Structure Tax" numbers and model list (only the AACL abstract was read).
- Venues given "per search listing" (EMNLP 2024 Industry for Tam et al.; ACL 2026 Findings for TemplateRL; EMNLP 2025
  for Unilaw-R1).
- Whether TRL supports LUFFY-style off-policy mixing or prefix-masked GRPO natively.
- Granite-specific forgetting or format-tax measurements: none found.
- The date of the dottxt blog post.
- 2604.08476 (Faithful GRPO) figures come from note 22, where they were marked as snippet-only.

## Sources (all read at least to the abstract)

**A:**
- arXiv 2408.02442 · <https://blog.dottxt.ai/say-what-you-mean.html> · 2604.03616 · ACL Anthology
  2026.aacl-long.209 (<https://aclanthology.org/2026.aacl-long.209/>) · 2502.09061 · 2405.21047 · 2411.10541 ·
  2505.11423 · 2505.14810 · 2502.18878 · 2502.14905 · 2505.04016 · 2501.10868

**B:**
- 2501.12948 · 2402.03620 · 2406.04271 · 2502.06772 · 2505.15692 · 2503.01307 · 2505.18917 · 2310.01714 · 2606.13680
  · 2502.00996 · 2602.03542 · 2504.06943 · 2404.04302 · 2504.04042 · 2510.10072 · 2508.12281 · 2605.02011 ·
  2606.23913 · 2308.11462

**C:**
- 2503.23829 · 2505.14652 · 2504.10481 · 2408.15240 · 2504.02495 · 2505.21493 · 2506.18254 · 2507.17746 · 2507.18624
  · 2508.12790 · 2608.27505 · 2605.30244 · 2305.20050 · 2501.07301 · 2504.16828 · 2507.08794 · 2512.17375 ·
  2607.05904 · 2603.12246 · 2605.12474 · 2609.38847 · 2610.33512 · 2606.04923 · 2210.10760 · 2310.02743 ·
  2602.18037 · 2503.11926 · 2507.11473 · 2506.13923 · 2509.25666 · 2510.19807 · 2507.02841 · 2604.00698 · 2507.13266
  · 2506.17211 · 2607.07674 · 2507.01679 · 2504.14945 · 2506.07527 · 2506.19767 · 2505.16984

**D:**
- 2501.17161 · 2510.00237 · 2604.06628 · 2504.11468 · 2504.13837 · 2505.22617

**E:**
- 2405.09673 · 2509.04259 · 2510.18874 · 2507.00432 · 2505.11711 · 2501.13453 · 2308.08747 · 2311.07911 ·
  2406.01574 · 2110.14168 · 2210.09261 · 2308.01263 · 2402.04249
- <https://thinkingmachines.ai/blog/on-policy-distillation/>
- <https://ukgovernmentbeis.github.io/inspect_evals/>
- <https://github.com/EleutherAI/lm-evaluation-harness/blob/main/lm_eval/tasks/leaderboard/README.md>
