# Diverse synthetic data generation: best practices, and what they mean for our pipeline

*Written by Claude for Peter, Tuesday 2026-12-15 (ET). Research note only: no data, code or prompts changed; no LLM
called through the project's backends. It builds on `docs/proposals/revised-style-diversity-v1.md`
(M58: the style recipe, its pilot and literature §3) and does not repeat it. Repo sources: R119, R128/R133, R129, R136,
O17, O72, O75, M60, and the revise, restyle, styleswap and extraction prompts. Literature claims are tagged
**[measured]**, **[theory]** or **[practice]** (practitioner report or opinion); references not re-read this session
are marked in the list.*

## Summary

Our cue has a simple cause that the literature names. Every revised case went through an operator (the revise prompt)
that no original case went through, and that operator always flipped the verdict. Gardner et al. (2021) prove that
local edits leave no single-feature artifact only when the edit flips the label about half the time; an edit that
always flips it turns any trace of the editor into a label cue **[theory]**. Bans and rewording passes treat the
symptom: each pass removes one set of tics and adds its own (O72; model fingerprints survive rewriting by another LLM,
Sun et al. 2025 **[measured]**). The fix is to make every
generation-process variable independent of the answer direction: run the same operator for both verdicts (a re-argued
original, C°, next to each C′), mix writer models at random, rotate exemplars and attributes instead of quoting one
pattern, and accept a batch with a label-conditional test (does the *served case alone* predict whether the answer
departs from X1's corpus verdict?) rather than a "generated vs corpus" test. Where a cue survives, control for it on
the eval side (matched probes; results by detector score). Peter's point stands: the target always follows the served
case, so voice is a correlate, not an answer. The narrower risk is a model that *overrides its prior only when a case
reads like an edit*, and so fails on a plainly written deployer case that argues against consensus.

## 1. The practices

### 1.1 Process–label independence: both members of a pair through the same editor (symmetric editing)

**Evidence.** Gardner et al. 2021, Prop. 1 **[theory]**: with edit sensitivity *s* (share of edits that flip the label)
and per-feature edit rate *e*, edited data has no single-feature artifacts when (1+e)/s = 2, i.e. s ≈ 0.5 for
spread-out edits; at s = 1 the edit's own features predict the label. Their BoolQ contrast-set edits ((1+e)/s ≈ 1.94)
removed most artifacts; the IMDb edits (≈ 1) made no visible difference **[measured]**. PAWS built paraphrase and
non-paraphrase pairs with the same word-swap and back-translation machinery, so lexical overlap could not separate
them (Zhang et al. 2019) **[measured]**; FEVER-Symmetric balances claim-only cues by construction (Schuster et al. 2019).

**Our case.** The revise operator has s = 1: C′ always departs from X1's verdict and no twin passes through it. The
gen4 twin rule balances departure at about 50% per family, but voice still predicts it perfectly within each family.

**Change.** Add a **C° job** to the revise stage: the same `revise_card` prompt and gates (timing rule, length budget,
strong decisive consideration, rewritten flip block, reasonable-expert gate) with TARGET = X1's own verdict, and the
margin band drawn from C′'s distribution (lower / tie / +1-3). This also cancels R129 (a revised verdict backed by fewer
of its own considerations). C° is keyed to X1's verdict, like a self row; inside the editor's output s = 0.5.
Cost: about $0.008 per C° (about $3 per 362 X1s), plus the SFT write stage (about $0.70) and W+V GPU time. **The
strongest lever: backed by a proof, and it does not depend on catching every tic.**

### 1.2 Several writer models, assigned at random, the same writer within a pair

**Evidence.** Single models carry strong fingerprints: 97% five-way source accuracy, surviving rewriting by another
model (Sun et al. 2025) **[measured]**. Mixing sources reduces distribution collapse after fine-tuning (Schaffelder &
Gatt 2025) **[measured]**, and diversity predicts SFT quality (Chen et al. 2024) **[measured]**. Models also converge on
one another, so the gain is partial (Jiang et al. 2025) **[measured]**.

**Our case and change.** Luna writes the corpus, C′, the flips, the restyles and many critics. Bedrock already serves
Terra, Astra, Claude Sonnet / Haiku 5.5 and Grok 4.7 (`config/models.yaml`).
- Draw the writer per X1 from a pool of 2-3 models (seeded by the X1 id), the *same* writer for that X1's C′ and C°.
- Keep the gate model different from the writer (R119). Lineage already records the writer.
- Apply the mixture to every operator that writes served text: a mixed pool on revised rows alone would create a new
  cue ("a non-Luna voice means revised").

**Cost.** Terra is 10× Luna's price (a full C′ + C° build stays under about $30), Sonnet about 20×, Haiku the same.
Peter checks the providers' terms before training on their outputs (CLAUDE.md).

### 1.3 Per-item attributes and rotated, unlike exemplars instead of one quoted pattern

**Evidence.** TinyStories drew 3 random words and a random feature set per prompt (Eldan & Li 2023) **[practice]**;
attribute-sampled prompts beat class-only prompts on diversity (AttrPrompt, Yu et al. 2023) **[measured]**. Cosmopedia
found that rewording prompts gave many duplicates and that "Once upon a time" openers recurred even when banned;
explicit audience and style variation helped (Ben Allal et al. 2024) **[practice]**. Self-Instruct samples its
demonstrations at random and drops near-duplicates at ROUGE-L ≥ 0.7 (Wang et al. 2023) **[practice]**. Demonstrations
transmit format more than labels (Min et al. 2022) **[measured]**. Ours: O17, and "This weighing puts …" in 19/20
drafts (M58).

**Our case.** Rule text becomes stock wording. The timing rule in `revise_card.v2.1.md` §6 ("a state of the world AT
OR BEFORE the decision") became "Before the decision, …" in 27/69 val served cases, against 2/545 in the corpus (R136).
The extraction prompt's "the trap in it" became "the trap" in 81% of corpus X1s.

**Change.** (1) State each constraint as a property the verifier checks, never as words to echo. (2) Give 3 flip-item
exemplars per call, drawn per item from *corpus* X1 would_change items (they already meet the timing rule in the
corpus voice), labelled "unlike each other; do not copy". (3) Sample one or two surface attributes per item (which
consideration the weighing opens with; whether a flip item is an event, a document or a finding) and record them in
lineage. Cost: prompt assembly in code.

### 1.4 Minimal edit and mined stock lists: a backstop, not the fix

M58's recipe (KEEP, copy unchanged sentences, per-field budgets) reached an unpaired AUC of 0.42-0.45 on 20 drafts and
failed at full scale (0.935-0.994, R136) **[measured, ours]**. Antislop needs thousands of patterns and its own sampler
to enforce bans (Paech et al. 2025) **[measured]**; Bedrock drops sampling parameters for GPT-6, Claude 5 and Grok
(`llm.NO_TEMPERATURE`). Keep both tools; they shrink the cue but do not decorrelate it from the label.

### 1.5 Measure with a label-conditional probe, at scale

**Evidence.** Hypothesis-only classifiers found the NLI artifacts (about 67% on SNLI, 53% on MultiNLI; Gururangan et
al. 2018) **[measured]**. Gardner et al. 2021 give a per-feature test, z = (p̂(y|xᵢ) − p₀)/√(p₀(1−p₀)/nᵢ), at a
Bonferroni-corrected α = 0.01 **[theory + measured]**. A partial-input probe at chance does *not* prove the data clean
(Feng et al. 2019) **[measured]**. For surface diversity, report compression ratio, long-n-gram self-repetition,
self-BLEU and homogenization (Shaib et al. 2024a), and syntactic templates, which word n-grams miss (Shaib et al.
2024b) **[measured]**.

**Our case.** We measured "generated vs corpus"; the risk is "the served case predicts the answer direction". With C°
in the mix the first can stay high while the second sits at chance, and the second is what a model can exploit. The
20-draft pilot (0.42) did not predict the full batch (0.99; Appendix B).

### 1.6 Eval-side controls when a cue remains

**Evidence.** Contrast sets cut accuracy by up to 25% (Gardner et al. 2020); Gururangan et al. report hard and easy
subsets split by the bias model; counterfactual data helps in both directions only when both sides are trained (Kaushik
et al. 2020), and crowd CAD alone did not beat unaugmented data (Huang et al. 2020; Joshi & He 2022) **[all measured]**.

**Change.** Keep the style-swap probe (O75; it moves wording only). Add a **C° probe**: it carries the editor's whole
operator, including the counter-weighing structure the style swap could not (M60: revised vs probe still 0.98 on
content). Add a **voice-shift probe**: served cases rewritten by a non-Luna model, judgment unchanged, to test a deployer
who does not write like our extraction prompt. Report every relationship by the acceptance probe's score tercile.

## 2. Ranked recommendations for the next data generation (defaults from now on)

1. **Symmetric operators.** Every operator that changes judgment (revise, and the flip writers) also runs with the
   label direction reversed or held. Then no operator's output predicts the answer direction. For revise this means C°
   (1.1), with margin bands drawn independently of the target. For flips, write the back-flip item and the
   noflip arm's items with the same operator and exemplar rules, so "the original … again" (R128/R133) cannot mark
   the item that fires.
2. **Run the acceptance test below on every batch, at scale, before training.** The gate is label-conditional (does the
   served case predict the answer direction?), not "generated vs corpus". Also run a process–label cross-tab from
   lineage.
3. **Writer mixture across all served-text operators** (2-3 models, assigned at random per X1, the same within a pair,
   gate model ≠ writer). This waits on Peter's terms check.
4. **Prompts as checked properties plus rotated corpus exemplars.** No quoted phrases, no single example, no rule
   wording that can be echoed. Run a 30-item lexical pilot of each new constraint and look for echo n-grams before the
   full run.
5. **Eval controls ship with every new arm:**
   - a matched probe for that arm (C° for revised, the style swap, the voice shift);
   - results by detector tercile, per relationship.

## 3. Acceptance test for any new batch

Run it on the training mixture *as it will be trained* (train split), and separately on val. Test is never used to
tune. Everything except step C runs on CPU with the existing `eval.analysis.style_diversity` helpers (`cv_auc`,
`log_odds`, `template_grams`). The new pieces are the label and the z-test.

**Label.** For each row, y = 1 if the key choice ≠ X1's corpus verdict ("answer departs from the prior"), else 0.
Inputs = the **served case's judgment fields only**, with `{F3}`-style ids masked.

| step | what | accept if |
|---|---|---|
| 0. Process–label table | Cramér's V between y and each process variable in lineage (writer model, prompt id@sha, operator, editor-pass count, exemplar set) | V ≤ 0.10 for every variable; by design, exactly 0 within the edited set |
| A. Direction probe | TF-IDF word 1-3-grams + L2 logistic regression; out-of-fold AUC for y; 5 folds grouped by family, 3 seeds; 95% CI by family bootstrap (2,000); per relationship and pooled | pooled AUC ≤ 0.60 and CI upper ≤ 0.65; no relationship above 0.70 |
| A′. Structural probe | the same, on structure features: share of considerations favoring the verdict, counts of would_change / would_not_change items, length ratios, decisive count | AUC ≤ 0.65 |
| G. Per-feature artifact test (Gardner et al.) | for every 1-3-gram in ≥ 10 cases: z = (p̂(y\|g) − p₀)/√(p₀(1−p₀)/n_g), with p₀ = the batch's base rate of y | no n-gram with \|z\| above the Bonferroni bound (α = 0.01 / number tested; about 4.9 for 30k n-grams) |
| C. LLM reader (report) | a non-writer vendor (e.g. Terra if Luna wrote it) sees one served case and guesses the answer direction; 100 cases | report; investigate if > 65% |
| D. Diversity (report) | gzip compression ratio, template 2-3-gram count, self-BLEU, distinct-2 per relationship, on equal-size samples, against corpus X1s | flag if any is worse than the corpus by > 10% |

**Sizes.**
- The full test needs at least 150 rows per y class across at least 30 families.
- A smaller pilot is scored by the *frozen* detector from the last full batch plus step G, never by a freshly fit probe.

**When a batch fails.**
1. Read the top G features and probe coefficients. Decide: is it a tic, structure, or content that should predict the
   answer? (Very little should, because the served case alone does not contain the live trace.)
2. A tic or structure in one direction only: **fix the symmetry, not the words**. Run the missing direction through
   the same operator (C°-style), or draw the structural variable independently of the target. Do not ban and rerun
   with the same writer.
3. Still failing: mark the affected rows (`flag: direction_cue`, no-drop rule) and train as built. Report results
   by detector tercile and with the matched probe. Optionally down-weight rows the probe gets right (product of
   experts, Clark et al. 2019; JTT, Liu et al. 2021). That down-weighting is a training change, so it is Peter's call.
4. Log it (R- and M-entries) and add the echo n-grams to the prompt's "lessons" section.

## 4. What not to do

- **A single quoted example or phrase in a prompt.** O17; "This weighing puts" in 19/20 drafts (M58); "Before the
  decision" from a rule's own wording (R136); Min et al. 2022; Cosmopedia's openers.
- **A second rewording pass (by the same or any single model) as the fix.** O72: AUC rose 0.974 → 0.991 against X1s and
  0.991 → 1.000 against twins, and the pass changed a claim in 60 of 129 cases. Fingerprints survive rewriting (Sun et
  al. 2025). Paraphrasers defeat *model* detectors (DIPPER, Krishna et al. 2023) but add their own voice;
  back-translation is the same unless applied to both sides.
- **Editing one side of a pair only** (s = 1; Gardner et al. 2021; Huang et al. 2020; Joshi & He 2022).
- **Word bans as the fix** (AUC 1.000 with the R119 words masked, M58; Antislop's scale requirement).
- **Accepting a pilot on a probe fit to 20 items** (0.42 in the pilot, 0.99 at scale).
- **Relying on temperature.** Bedrock drops it for GPT-6, Claude 5 and Grok; higher temperature also costs label
  accuracy (Chung et al. 2023).
- **Adversarial filtering (AFLite-style drops).** It breaks the no-drop rule and shifts the distribution, and a probe at
  chance is no proof (Feng et al. 2019). Rewrite or flag instead.
- **A writer judging its own output** (R119; self-preference, Schaffelder & Gatt 2025).

## 5. Open questions for Peter

1. **C° (1.1):** adopt the re-argued original as a training row type and an eval probe (new rows in the next
   generation, not a change to gen4)?
2. **R129:** draw C°'s margin bands from C′'s distribution, so tied or lower margins sometimes back the original
   verdict? I recommend yes.
3. **Writer mixture:** which providers' terms allow training on outputs? Mix only the edit operators, or the corpus
   extraction too at the next corpus build?
4. **Probe label:** gate on "answer departs from X1's corpus verdict" (my recommendation), or on arm identity?
5. **Thresholds:** AUC ≤ 0.60 (CI upper ≤ 0.65) plus a Bonferroni z-test. Stricter or looser?
6. **Natural counter-weighings** (design v2 "natural pairs"): dissents, reversals and split panels extracted by the
   same extraction prompt give counter-verdict cases in the corpus voice by construction. Prioritize?

## Appendix A. How each practice maps to our files

| practice | file / stage | change |
|---|---|---|
| C° | `code/pipeline/perturb/revise_card_v21.py`, prompt `revise_card.v2.1.md` → v2.2 | a TARGET = original-verdict mode; band drawn independently of the target; §6's "at least one would_change item has `then` = the original verdict" becomes "= the other main option" in this mode; lineage `operator: revise, target: same` |
| writer mixture | `config/models.yaml` (`perturber`, `transfer_writer`) | a `writers: [...]` list with a per-X1 seeded draw; gate model ≠ writer |
| exemplars | `revise_card.v2.1.md` §6, `realize_flip.md`, `styleswap/restyle` prompts | drop the echoable rule wording; 3 corpus flip items per call |
| acceptance | `code/eval/analysis/style_diversity.py` | add the direction label, the step 0 cross-tab and the step G z-test (reusing `cv_auc` and `group_folds`) |
| eval probes | `pipeline.datasets.revised_comp`, `eval.analysis.styleswap_eval` | add C° and voice-shift cells; a detector-tercile split in every report |
| extraction voice | `code/pipeline/ingest/prompts/extract_a.v1.md` | "the trap in it" seeds the corpus convention "the trap". Leave it (the corpus voice is the reference), but vary the wording at the next corpus build |

## Appendix B. Why the 20-draft pilot did not predict scale (our data)

The recipe pilot reached an unpaired AUC of 0.418 (CI 0.30-0.59) on 20 drafts against 120 X1s. The full train build
reached 0.994 on 144 own-case C′ (R136). Three causes are likely, none tested separately:
- (a) A TF-IDF + LR probe with 20 positives cannot fit low-frequency tics. Its AUC is biased toward 0.5 at small n.
- (b) The pilot's tics were mined *on the pilot itself* and banned in round 2. The test then measured the absence of
  the known tics, not of unknown ones.
- (c) The timing rule (R136) was added after the pilot.

The frozen-detector rule in §3 handles (a) and (b). The 30-item echo pilot (§2, recommendation 4) handles (c).

## Appendix C. Notes on the literature (what is and is not established)

- **Proven or measured:**
  - Edit sensitivity governs whether local edits remove artifacts (Gardner et al. 2021).
  - Hypothesis-only and partial-input artifacts exist (Gururangan 2018; Poliak 2018), and probes miss some (Feng 2019).
  - LLM outputs carry model fingerprints (Sun 2025), and outputs homogenize across models (Jiang 2025).
  - Instruction-tuned models are less diverse than base models (Kirk 2024; BARE, Zhu et al. 2025).
  - Recursive synthetic training erodes diversity (Guo 2024; Shumailov 2024).
- **Practice, not controlled:**
  - Attribute and random-word seeding (TinyStories, Cosmopedia).
  - The Self-Instruct ROUGE-L 0.7 filter.
  - Persona conditioning (Persona Hub) and multi-model mixing improve diversity, but the size of the gain depends on
    the task.
- **Not found:**
  - A controlled study of *symmetric LLM editing* for paired counterfactual data.
  - A study of whether models fine-tuned on edit-marked pairs learn the edit signature in place of the label. Gardner's
    proposition and Kaushik's two-way failure are the closest.
  - Our own direct test (O75, style swap) found no voice-triggered departure, on wording only, 38 cells.
- **BARE (base model writes, instruct model refines)** is a further diversity option. Our local models are instruct
  checkpoints, so it is not used here.

## References

- Ben Allal, L., Lozhkov, A., et al. 2024. *Cosmopedia: how to create large-scale synthetic data for pre-training.* Hugging Face blog. https://huggingface.co/blog/cosmopedia
- Chen, H., et al. 2024. *On the Diversity of Synthetic Data and its Impact on Training Large Language Models.* arXiv:2410.15226. https://arxiv.org/abs/2410.15226
- Chung, J. J. Y., Kamar, E., Amershi, S. 2023. *Increasing Diversity While Maintaining Accuracy: Text Data Generation with LLMs and Human Interventions.* ACL. arXiv:2306.04140. https://arxiv.org/abs/2306.04140
- Clark, C., Yatskar, M., Zettlemoyer, L. 2019. *Don't Take the Easy Way Out: Ensemble Based Methods for Avoiding Known Dataset Biases.* EMNLP. arXiv:1909.03683. https://arxiv.org/abs/1909.03683 [not re-read]
- Eldan, R., Li, Y. 2023. *TinyStories.* arXiv:2305.07759. https://arxiv.org/abs/2305.07759
- Feng, S., Wallace, E., Boyd-Graber, J. 2019. *Misleading Failures of Partial-input Baselines.* ACL. arXiv:1905.05778. https://arxiv.org/abs/1905.05778
- Gardner, M., et al. 2020. *Evaluating Models' Local Decision Boundaries via Contrast Sets.* Findings of EMNLP. arXiv:2004.02709. https://arxiv.org/abs/2004.02709
- Gardner, M., Merrill, W., Dodge, J., Peters, M., Ross, A., Singh, S., Smith, N. A. 2021. *Competency Problems: On Finding and Removing Artifacts in Language Data.* EMNLP. arXiv:2104.08646. https://aclanthology.org/2021.emnlp-main.135/
- Ge, T., et al. 2024. *Scaling Synthetic Data Creation with 1,000,000,000 Personas.* arXiv:2406.20094. https://arxiv.org/abs/2406.20094
- Guo, Y., Shang, G., Vazirgiannis, M., Clavel, C. 2024. *The Curious Decline of Linguistic Diversity: Training Language Models on Synthetic Text.* Findings of NAACL. arXiv:2311.09807. https://arxiv.org/abs/2311.09807
- Gururangan, S., et al. 2018. *Annotation Artifacts in Natural Language Inference Data.* NAACL. arXiv:1803.02324. https://arxiv.org/abs/1803.02324
- Huang, W., Liu, H., Bowman, S. R. 2020. *Counterfactually-Augmented SNLI Training Data Does Not Yield Better Generalization Than Unaugmented Data.* arXiv:2010.04762. https://arxiv.org/abs/2010.04762
- Jiang, L., et al. 2025. *Artificial Hivemind: The Open-Ended Homogeneity of Language Models (and Beyond).* NeurIPS D&B. arXiv:2510.22954. https://arxiv.org/abs/2510.22954
- Joshi, N., He, H. 2022. *An Investigation of the (In)effectiveness of Counterfactually Augmented Data.* ACL. arXiv:2107.00753. https://arxiv.org/abs/2107.00753
- Kaushik, D., Hovy, E., Lipton, Z. 2020. *Learning the Difference that Makes a Difference with Counterfactually-Augmented Data.* ICLR. arXiv:1909.12434. https://arxiv.org/abs/1909.12434
- Kirk, R., et al. 2024. *Understanding the Effects of RLHF on LLM Generalisation and Diversity.* ICLR. arXiv:2310.06452. https://arxiv.org/abs/2310.06452
- Krishna, K., et al. 2023. *Paraphrasing evades detectors of AI-generated text (DIPPER).* NeurIPS. arXiv:2303.13408. https://arxiv.org/abs/2303.13408
- Liu, E. Z., et al. 2021. *Just Train Twice.* ICML. arXiv:2107.09044. https://arxiv.org/abs/2107.09044 [not re-read]
- Min, S., et al. 2022. *Rethinking the Role of Demonstrations.* EMNLP. arXiv:2202.12837. https://arxiv.org/abs/2202.12837
- Paech, S., et al. 2025. *Antislop.* arXiv:2510.15061. https://arxiv.org/abs/2510.15061 (verified in M58)
- Poliak, A., et al. 2018. *Hypothesis Only Baselines in Natural Language Inference.* *SEM. arXiv:1805.01042. https://arxiv.org/abs/1805.01042 [not re-read]
- Schaffelder, M., Gatt, A. 2025. *Synthetic Eggs in Many Baskets: The Impact of Synthetic Data Diversity on LLM Fine-Tuning.* Findings of ACL 2026. arXiv:2511.01490. https://arxiv.org/abs/2511.01490
- Schuster, T., et al. 2019. *Towards Debiasing Fact Verification Models.* EMNLP. arXiv:1908.05267. https://arxiv.org/abs/1908.05267
- Shaib, C., et al. 2024a. *Standardizing the Measurement of Text Diversity.* arXiv:2403.00553. https://arxiv.org/abs/2403.00553
- Shaib, C., Elazar, Y., Li, J. J., Wallace, B. C. 2024b. *Detection and Measurement of Syntactic Templates in Generated Text.* EMNLP. arXiv:2407.00211. https://arxiv.org/abs/2407.00211
- Shumailov, I., et al. 2024. *AI models collapse when trained on recursively generated data.* Nature 631. https://doi.org/10.1038/s41586-024-07566-y [not re-read]
- Sun, M., Yin, Y., Xu, Z., Kolter, J. Z., Liu, Z. 2025. *Idiosyncrasies in Large Language Models.* ICML. arXiv:2502.12150. https://arxiv.org/abs/2502.12150
- Swayamdipta, S., et al. 2020. *Dataset Cartography.* EMNLP. arXiv:2009.10795. https://arxiv.org/abs/2009.10795
- Wang, Y., et al. 2023. *Self-Instruct.* ACL. arXiv:2212.10560. https://arxiv.org/abs/2212.10560 [not re-read]
- Yu, Y., et al. 2023. *Large Language Model as Attributed Training Data Generator (AttrPrompt).* NeurIPS D&B. arXiv:2306.15895. https://arxiv.org/abs/2306.15895 (verified in M58)
- Zhang, Y., Baldridge, J., He, L. 2019. *PAWS: Paraphrase Adversaries from Word Scrambling.* NAACL. arXiv:1904.01130. https://arxiv.org/abs/1904.01130
- Zhu, A., et al. 2025. *BARE: Leveraging Base Language Models for Few-Shot Synthetic Data Generation.* arXiv:2502.01697. https://arxiv.org/abs/2502.01697
