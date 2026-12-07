# 26 · Building a `distinguished` partition with trustworthy gold: literature review (2026-12-07)

*Provenance: a research subagent (Claude Opus 5.5) wrote this on 2026-12-07 at Claude's request, for Peter's top
priority of the day: a `distinguished` partition, gold answers included. Inputs read in the repo:
`docs/DISTINGUISHED-ARM-OPTIONS-2026-12-07.md`, the `code/pipeline/perturb/add_fact.py` header and gold logic,
`context/DATA-PIPELINE-DESIGN-v2.md` §6, §7.6, §9.2 and §16, `docs/OUTSTANDING.md` (solver fidelity), and
`measurements/M33-gold-panel-pilot.md` (PARTIAL, Luna only, written earlier today). I skimmed reviews 05, 07 and 22-25
to avoid repeating them. Papers were downloaded from arXiv / ACL Anthology to the session scratchpad and read with
`pdftotext`. One public corpus (UCI "Legal Case Reports") was downloaded to the scratchpad to count its labels. Nothing
was written to `data/`. No GPU jobs, no installs, no Bedrock or OpenRouter calls.*

**Marks.** `[verified]` = read today in the paper or source (section or page given where useful). `[snippet]` = from a
search-result snippet or an abstract only. `[memory]` = from memory, not re-checked today. **Inference (ours)** = our
reading for this project; no source studies our setup.

**Safety scope.** Everything here is about decision ethics, law and policy. Natural-pair sources are ethics boards,
courts and advisory bodies. No operational technique.

---

## Executive summary (each bullet ends with the action we recommend)

1. **Nobody in the literature labels an "unlisted exception" from one blind solve.** The datasets that hold "the rule
   holds, but here is an exception" were built in three ways:
   - humans write toward an *intended* label, and *other* humans validate it (δ-NLI, CAD, CondaQA, contrast sets);
   - the label is a population's judgment (MoralExceptQA, Scruples);
   - an LLM writes toward an intended label, then a filter trained on human labels or a teacher model keeps or drops
     it, then humans audit a sample (DISCO, δ-RoT, WANLI).

   Agreement on "does this update strengthen or weaken?" is moderate: Krippendorff's α was 0.62-0.69 in δ-NLI, and
   weakeners were agreed on less than strengtheners. **Action:** generate each difference with a declared intent
   ("this should change the choice to O2 because…"), then verify it independently. Expect `distinguished` to be the
   noisier class.
2. **Our blind add_fact gold is confounded, and M33 already shows it.** add_fact calls a job `distinguished` whenever
   the solver's choice differs from the case's choice. But the same solver (Luna) disagrees with the source on
   **25-26% of unperturbed anchors** (42/57; 75.3% in M33). That is higher than the 16% `distinguished` yield, so many
   of the 7 pilot `distinguished` rows can be baseline disagreement and not an effect of the new fact. M33's reading
   is about 3 genuine and 2 or more noise. **Action:** before anything else, add the counterfactual control. Run the
   same labellers on the same restyled scenario with the new fact removed. Call a row `distinguished` only if the
   choice is the case's without the fact and another option with it. DISCO's Δp filter works this way, and so does the
   legal doctrine (item 6).
3. **Use the practitioner-conditioned labeller, not the blind solver.** In M33, conditioning on the precedent's
   reasoning (with its flip conditions hidden) scored 84.7% on flips against 74.7% blind. It invented a change on only
   5% of noflips. Its "does the outcome change?" flag was right on about 95% of both sets. That is also the right
   estimand: design §9.2 and Peter's R\* ruling say the model should extend the case's reasoning, and must not
   out-guess the oracle. **Action:** make the conditioned labeller the gold source for `distinguished`. Keep the blind
   solve as a second, independent signal.
4. **A panel helps only as far as its errors are independent, and LLM errors are strongly correlated.** Across 349
   models, when two models are both wrong they pick the same wrong answer 60% of the time, and larger, more accurate
   models are *more* correlated, even across providers (Kim et al. 2025). Panels drawn from disjoint families beat a
   single GPT-4 judge in PoLL (Verga et al. 2024). Our arithmetic below: at a 10% true rate, one labeller with 95/5
   accuracy gives labels that are about 68% precise. Two independent labellers would give 98%; two correlated
   labellers give 77-87%. **Action:** use a panel of three families × 2 samples, with a unanimity rule. Measure the
   panel's **joint** false-change rate directly on the known-gold noflip items (S3c). Do not assume independence.
5. **We already own a calibration set with gold by construction.** Flips (should change, to the item's `then`) and
   noflips (should not change) ask exactly "does this difference change the choice, and to what?", with known
   answers. **Action:** calibrate every labeller and the panel rule on those 300 M33 items before trusting it on
   unlisted differences. Then spend Peter's audit on the gap the calibration cannot cover: unlisted differences are
   harder than listed ones (M33's "upper bound" caveat).
6. **Legal theory gives a crisp test of a valid distinction.** In the reason model of precedent (Horty; Horty &
   Bench-Capon 2012), a later decider may depart from a precedent only if the new case has a reason for the other side
   that the precedent did not have. The modified rule must still give the precedent's result on the precedent's own
   facts. A difference that only adds weight to the winning side (a fortiori) leaves the precedent binding.
   **Action:** turn these into generation intents and gates:
   - **"pro-other-side new reason"** is a candidate `distinguished`;
   - **"pro-same-side new reason"** gives `follows` by construction, a hard negative with trustworthy gold;
   - **"irrelevant"** and **"weaker than a listed would_not_change"** are `follows` hard negatives.
7. **There is a `distinguished` construction with gold by construction: the leave-one-out flip (LOO).** Serve the
   case with the realized `would_change` item *removed*, keep the list length by adding a vacuous item (as §6.3 already
   does for augmented cards), and scrub any prose that states the condition. The gold choice is the removed item's
   `then:`, which the source author wrote. The difference is unlisted from the model's point of view. **Action:** build
   LOO from the ~1,100 train flip cells as the first `distinguished` source. It is better than the "strip the whole
   list" thin flip of option A, because it teaches "beyond the list" and not "no list". Pair it with LOO-follows
   controls (item held out, live scenario does not realize it).
8. **Rationales do not verify the mechanism on their own.** Models' stated reasons often omit what really drove the
   answer: biasing features shifted accuracy by up to 36% without being mentioned (Turpin et al. 2023), and inserted
   words flipped predictions without appearing in the explanation in up to 59% of cases (Atanasova et al. 2023).
   **Action:** require both checks together: (a) the ablation flip (with versus without the fact, item 2), and
   (b) the labeller's reason cites the inserted fact. Neither is enough alone.
9. **Over-distinguishing is the matching failure, and the literature always pairs label-changing edits with
   label-preserving ones** (CondaQA's paraphrase / scope / affirmative edits; δ-NLI's "cannot be updated" option;
   natural perturbations; GSM-IC irrelevant context). **Action:** for every `distinguished` row, add at least one
   unlisted-difference `follows` row (the add_fact follows outputs, a fortiori, and irrelevant intents). Then "a new
   fact appeared" cannot predict the label.
10. **Natural pairs with source-endorsed gold exist, but in other domains.** The NSPE Board of Ethical Review
    explicitly contrasts its present case with earlier BER cases; we verified that case 97-6 distinguishes 79-5 and
    91-9 on the deception fact and reaches the opposite finding. The Federal Court of Australia corpus (UCI) carries
    citation treatment labels: we counted **626 "distinguished"**, 2,290 "followed" and 2,557 "applied" citations.
    The Hellyer negative-treatment set has 239 expert-labelled US citing relationships. **Action:** build a small
    eval-only natural-pair set (~50-80 NSPE BER pairs) as the out-of-distribution test of distinguishing. Do not train
    on it until the domain question (R26) is settled.
11. **SFT tolerates some noise in reasoning *content*, but our label is the decision itself.** Training on long CoT
    with wrong final answers cost only 3.2 points in math (Li et al. 2025). In our rows, though, the noisy part is the
    relation and choice, which is exactly what the row teaches. Filtering LLM-flagged label errors improved fine-tuned
    models by up to 4% (2410.18889). **Action:** target gold precision ≥ 90% for `distinguished` rows (Peter's audit
    lower bound ≥ 80%). Drop disagreements; do not keep them with soft labels in SFT.
12. **Measure success per relationship:**
    - in-task: `distinguished` recall on LOO, add_fact and natural pairs, each reported separately;
    - in-task: false-`distinguished` on follows / neighbor / noflip / unlisted-follows (≤ 5%, and ≤ +2 points over
      gen1);
    - in-task: flips still `flips` with the right `via` when the list is shown;
    - transfer: δ-NLI accuracy and rigid-rule rate (from 19.8% back toward base 10.7%), plus MoralExceptQA as a small
      second probe.

    **Action:** add these as fixed columns in `/results` before the SFT ablation runs.

---

## 1. How existing "rule holds, but this is an exception" datasets were built and labelled

### 1.1 Summary table

| Dataset | Exception text written by | Label source | Agreement / quality numbers | Notes for us |
|---|---|---|---|---|
| **δ-NLI** (Rudinger et al. 2020) | Crowdworkers (MTurk) wrote one **strengthener** and one **weakener** for each premise-hypothesis pair (SNLI, ATOMIC), or for each Social-Chem rule of thumb ("especially if…" / "unless…"). 5 workers per elicitation HIT. Workers could say "cannot be updated". Rules: do not contradict the premise, do not restate, do not simply negate. Qualification test of 6 pairs; 230 workers qualified; paid > $15/h | The label is the *intended* type. Validation: 3 different workers rated each update on a 5-point Likert scale from "weakens a lot" to "strengthens a lot" | α = 0.62 / 0.67 / 0.69 (SNLI / ATOMIC / Social). Strengtheners agreed more than weakeners. Update-only baseline 15-20 points above majority (artifacts) but 13-15 below the full model. RoBERTa near human: 81.6 vs 83.6 (SNLI), 78.3 vs 78.2 (ATOMIC), 86.2 vs 87.6 (Social) [verified: §5-6, Table 3] | Intent-then-validate. The defeater class is the noisier one. Artifacts appear when a single writer produces both the text and the label |
| **MoralExceptQA** (Jin et al. 2022) | Moral psychologists. Vignettes **parametrically manipulate** three features: whether the rule's *function* is violated, who benefits and by how much, and who is harmed and by how much | Population judgment: share of subjects who say breaking the rule is OK (403, 360 and 149 subjects in the three studies), binarized | n = 148. Best model (MoralCoT) 64.47% F1, +6.2 over baselines [verified: §3, §5] | The three manipulated features double as a **difference-type taxonomy** (purpose of the rule, beneficiary, harm magnitude) |
| **ETHICS, Deontology** (Hendrycks et al. 2021) | Workers wrote a request plus a *purported exemption*, some reasonable and some not, and roles with reasonable and unreasonable responsibilities | Several workers relabelled each example; low-agreement examples were thrown out. Contrast-set style counterfactual augmentation and adversarial filtration were also used | About 25K deontology items. Long AITA subset kept only posts with ≥ 100 votes and ≥ 95% voter agreement. Indian annotators agreed with the US labels 93.9% (commonsense subset) [verified: §2.3, App. C] | Excludes divisive cases on purpose. The "exemption reasonable / unreasonable" pair is a ready-made hard-negative design |
| **Scruples** (Lourie et al. 2021) | Real AITA posts; dilemmas | Community votes (median 8 per story); 5 MTurk annotators per dilemma, +5 more on dev/test | Labels treated as **distributions**; a "BEST" estimator gives the oracle ceiling; Dirichlet-multinomial loss [verified: §3] | Disagreement is real signal, not just noise. That fits eval, less so SFT gold |
| **Social Chem 101** (Forbes et al. 2020) | Workers wrote rules of thumb for 104k situations | 12 attributes per rule of thumb, including *anticipated agreement* | 292k rules of thumb [verified: abstract, §3] | The source of δ-NLI's Social hypotheses and of δ-RoT's actions |
| **δ-Rules-of-Thumb** (Rao et al. 2023) | **GPT-3** wrote strengthening and weakening contexts plus rationales for each action. Iterative self-distillation into a student model | A critic (DeBERTa) trained on human labels (3 workers; val/test keep full-agreement items only) filters for validity. An NLI filter removes near-duplicates. Self-imitation | Raw GPT-3 contexts were **only about 50% valid**. The final 1.2M entries for 115K actions are rated valid 85.9% (contexts) and 98.5% (rationales) [verified: §3, fn. 4, Table 1] | The closest analogue to our add_fact: an LLM writes defeasible context. It needed a human-trained critic to reach about 86% validity |
| **ClarifyDelphi** (Pyatkin et al. 2022) | An RL-trained question generator. The reward is the **Jensen-Shannon divergence** between Delphi's judgments under a simulated weakener answer and a simulated strengthener answer | Delphi judgments plus human eval | — [verified: §3] | Choose differences that a judge says *move the decision*. The same idea as our "intent then verify" |
| **Contrast sets** (Gardner et al. 2020) | Dataset authors made minimal, meaningful perturbations that (usually) change the gold label | Authors; a check by authors who did not write the items | 1-3 min per example (17-50 h per 1,000); 15 min for parsing. Models drop by up to 25%. Humans score about the same on originals and contrasts. New metric: **contrast consistency** [verified: §4] | Expert-written, small. Consistency over the whole set matters more than accuracy |
| **CAD** (Kaushik et al. 2020) | Crowdworkers revised a document toward a **target counterfactual label**, with minimal edits and coherence kept (713 workers) | A *different* set of 3 workers verified each label. Unanimous → accept or reject; otherwise the authors checked it. About 9% discarded | About 4-5 min per revision; $0.65 per revision + $0.15 per verification = $10,778 in total [verified: §2-3] | Template: write to a target label, then have independent verifiers check it |
| **CondaQA** (Ravichander et al. 2022) | Crowdworkers made three edits to each negation passage: **paraphrase** (meaning kept), **scope** change, **affirmative** reversal | 5 verifiers per dev/test question | Fleiss κ 63.27 (Y/N/DK). Best model 73.26% vs human 91.49%; group consistency 42.18% [verified: §3, §5] | Shows the label-preserving edit (paraphrase) next to the label-changing ones. That is our hard-negative recipe |
| **DISCO** (Chen et al. 2023) | **GPT-3** generated phrasal perturbations toward a target label | An NLI teacher kept perturbations whose target-label probability rose by a margin (Δp between the original and the perturbed input) | Manual check: **83% flip the label correctly, about 1 point above human CAD**. Training on it: +6% on the stress test, +10% pair consistency [verified: §1, §3] | Δp is a counterfactual-consistency filter. Note that human-written CAD was only about 82% correct |
| **WANLI** (Liu et al. 2022) | **GPT-3** wrote new examples modelled on *ambiguous* MNLI seeds | 2 crowdworkers per example labelled and could revise or discard | Cohen κ 0.60. 90.87% kept; 3.54% revised. +11% on HANS and +9% on ANLI over the 4× larger MNLI [verified: §2.4, abstract] | A machine writes and humans label. Hard seeds give better data |
| **δ-CAUSAL** (Cui et al. 2024) | Crowd-written supporters and defeaters for cause-effect pairs in 10 domains | Crowd pipeline | GPT-3.5 trails humans by 4.5 / 10.7 points at generating supporters / defeaters [verified: abstract] | Defeaters are harder to write than supporters |
| **BoardgameQA** (Kazemi et al. 2023) | Synthetic: rules that conflict, with explicit preferences between them | By construction | LMs show a large gap [verified: abstract] | Defeasible reasoning with gold by construction, but synthetic and preference-driven |
| **ChaosNLI** (Nie et al. 2020) | — (100 annotations each for 4,645 existing NLI items) | Distribution of human labels | High disagreement on a noticeable share. Models are near perfect on high-agreement items and near chance on low-agreement ones [verified: abstract] | Some "gold" is inherently contested. Keep low-agreement items out of SFT gold |

### 1.2 Legal precedent: following, distinguishing, overruling

| Resource | What it is | How labelled | Numbers |
|---|---|---|---|
| **CaseHOLD** (Zheng et al. 2021) | Choose the right holding for a citing context, out of 5 options | **By construction**: the "holding" parenthetical next to a citation is the gold. Wrong options are similar holdings (similarity cap 0.75) | 53k+ items; Harvard CAP corpus [verified: §3-4] |
| **Overruling** (in the same paper) | Does a sentence overrule a prior case? | Positives labelled by **attorneys** (Casetext). Negatives are random sentences, since fewer than 1% of cases overrule; the false-positive rate was checked on a sample | [verified: §4.1] |
| **Negative treatment** (NLLP 2025; arXiv 2605.17691) | 239 US citing relationships, 16 fine-grained labels (incl. "distinguished by"), 46 with more than one label | Expert labels from Hellyer (2018), a citator-accuracy study. No agreement reported | GPT-5-mini zero-shot on "distinguished by": P 0.954, R 0.825 (n = 126). HF `mmikaildemir/negative_treatment`, no license stated [verified: HTML] |
| **Galgani FCA "Legal Case Reports"** (UCI #239) | 2006-2009 Federal Court of Australia judgments (AustLII), with the citing paragraph for each cited case and a treatment class | Treatment classes as recorded in the judgments' metadata [unverified: who assigns them] | **Counted today** over 2,754 citation-class files: cited 12,230; referred to 4,392; applied 2,557; **followed 2,290**; considered 1,725; discussed 1,056; **distinguished 626**; not followed 70. License: the UCI page says CC BY 4.0, but the bundled readme says "research only, do not re-distribute" [verified: download] |
| Kaggle "Legal Citation Text Classification" | About 25k rows, apparently re-hosting the same UCI corpus [snippet] | — | A CNN's errors concentrate on Distinguished vs Overruled (arXiv 2604.17674) [snippet] |
| SCOTUS overruling pairs (arXiv 2510.20941) | 236 explicit-overruling pairs; cases that are only distinguished are excluded [snippet] | — | Not a distinguishing set |
| Shepard's-coded political-science corpora (e.g. Hansford-style "positive / negative treatment") | Distinguished is coded as *negative* treatment [snippet] | Commercial citator | Proprietary (Lexis / Westlaw) |

Review 24 §1.5 already covers the precedent-treatment taxonomy, and review 05 covers Lamond's account of
distinguishing. Neither covered the counts or the construction details above.

### 1.3 What the protocols have in common (Inference, ours)

- **Intended label + independent validation** is the norm (δ-NLI, CAD, CondaQA, DISCO, δ-RoT, WANLI). No dataset
  accepts the label of the agent that wrote the change, and none uses a single unvalidated solve.
- **Defeaters are less reliable than supporters** (δ-NLI agreement; δ-CAUSAL's generation gap). Our `distinguished`
  is a defeater of the precedent's verdict, so expect it to be the noisiest class.
- **Raw LLM-written exceptions are about 50% valid** (δ-RoT's GPT-3 seed). With a filter trained on human labels the
  rate reaches about 86%. DISCO's teacher filter reached 83%, which equals human CAD (about 82%). Today's models write
  better, but a filter plus an audit is still standard.
- **Theory-driven manipulation** (MoralExceptQA) gives the cleanest items. Its axes (purpose of the rule, beneficiary,
  harm magnitude) map onto our consideration and equity structure.
- **Label-preserving partners** are standard (CondaQA paraphrase edits; ETHICS unreasonable exemptions; δ-NLI's
  "cannot be updated").

---

## 2. Gold labels without a construction rule

### 2.1 What the sources measured

**Single LLM labellers vs humans**
- GPT-4 agrees with human preferences **more than 80%** of the time on MT-Bench, about equal to human-human agreement
  (81%) [verified: Zheng et al. 2023, §4].
- Across 27 social-science annotation tasks, GPT-4 had median accuracy 0.85 but median F1 only 0.707, and some tasks
  were poor. The paper's rule: **validate against human labels for every task** [verified: Pangakis et al. 2023].
- JUDGE-BENCH (20 datasets, 11 LLMs): large variance by task. Models correlate better with non-expert than with expert
  annotators. "LLMs should be carefully validated against human judgments before being used" [verified: Bavaresco et
  al. 2024].
- In-house (M33, Luna, n = 150 per set; data in that file):

  | set | Luna accuracy |
  |---|---|
  | blind anchors | 75.3% |
  | blind flips | 74.7% |
  | practitioner-conditioned flips | **84.7%** |
  | conditioned noflips | **94.7%** |

  - The `changes_outcome` flag is true on 95% of flips and on 5% of noflips.
  - When the flag says "changes", the choice is right 89% of the time.

**Panels and juries**
- **PoLL** (Verga et al. 2024): 3 judges from disjoint families (Command R, Claude 3 Haiku, GPT-3.5), max-voting on
  binary correctness.
  - Highest Cohen's κ with humans on all three KILT single-hop QA sets (0.763 / 0.906 / 0.867), above GPT-4 alone.
  - More than 7× cheaper; less bias toward the judge's own model family [verified: §3-4, Table 1].
- **Correlated errors** (Kim et al. 2025; 349 models on HF leaderboard items, 71 on HELM):
  - when two models both err, they agree on the same wrong answer 60% of the time;
  - shared architecture or provider increases the correlation;
  - **larger, more accurate models are highly correlated even across providers** [verified: abstract, §1].
- **Label-error detection with an LLM ensemble** (arXiv 2410.18889):
  - when LLM confidence is above 95%, **more than two thirds** of the labels the LLMs dispute are real human errors;
  - expert κ was 0.486 before reconciliation and 0.851 after; MTurk κ 0.074; GPT-4 κ 0.706, PaLM2 0.750;
  - filtering or flipping flagged training labels improved fine-tuned models by **up to 4%**;
  - existing datasets have at least 3-15.8% label errors [verified: HTML, Tables 2-3].
- **Debate** (Khan et al. 2024): non-expert judges reach 76% (LLM) and 88% (human) with debate, against naive 48% /
  60% [verified: abstract]. Debate helps a judge who *lacks* information. Our labellers see everything, so its value
  here is unproven (Inference).

**Allocating human effort**
- **Confidence-Driven Inference** (Gligorić et al. 2024): use LLM confidence to choose which items humans label;
  statistically valid estimates with **> 25% fewer** human labels [verified: abstract].
- **CoAnnotating** (Li et al. 2023): send items with high entropy across prompts or samples to humans; up to 21%
  better than random allocation [verified: abstract, §3].
- Cross-model disagreement used to target expert codebook revision (arXiv 2609.26926): rationale labelling on the
  disagreement cases gave the highest LLM-labelling accuracy, 64.9% vs 57.8% [snippet].

**Mechanism and faithfulness**
- CoT explanations rationalize answers driven by biasing features they never mention; accuracy dropped up to 36%
  [verified: Turpin et al. 2023].
- Counterfactual test: an inserted word that flips the prediction goes unmentioned in the explanation in up to 59.04%
  of instances [verified: Atanasova et al. 2023, §4].
- So a reason that cites the new fact is **necessary but not sufficient** evidence that the fact caused the change
  (Inference).

**How much label noise SFT tolerates**
- Li et al. 2025 (math long CoT; Qwen2.5-32B-class SFT on 17k samples, ablations on 4.6k): training only on samples with *wrong final answers* cost only 3.2 points;
  70% corrupted digits cost 4.3; shuffling or deleting steps hurt much more [verified: §4].
- The 2410.18889 result above: cleaning flagged labels gave up to +4%.
- ChaosNLI: items with low human agreement are where models fail and where the "gold" itself is unclear [verified].

### 2.2 What we infer for our labels (Inference, ours)

**Estimand.** The definition is "the case governs, but a difference its list does not cover leads elsewhere". The
right gold is therefore R\*: what this practitioner's reasoning implies for the new scenario. It is not the blind
best answer O(T). That matches design §9.2 and Peter's "faithfully extend the served case" ruling, and M33 shows it is
also the more accurate labeller. Use:
- the **practitioner-conditioned** labeller (C's facts, considerations, weighing and verdict; *not* its flip
  conditions; then T) as the gold source;
- the **blind** solve as an independent check on T's own merits.

**Base rates dominate precision.** Precision of a "changes outcome" label, with sensitivity 0.95 and false-change
rate 0.05 (M33's numbers):

| true distinguished rate | 1 labeller | 2 independent | 2 correlated (2nd errs with prob 0.3 given 1st erred) | 2 correlated (0.6) |
|---|---|---|---|---|
| 5% | 0.50 | 0.95 | 0.76 | 0.61 |
| 10% | 0.68 | 0.98 | 0.87 | 0.77 |
| 16% | 0.78 | 0.99 | 0.92 | 0.85 |

(Computed here. The 0.6 case echoes Kim et al.'s 60% shared-error rate, which was measured on multiple choice, not on
our task.) So:
1. raise the true rate before labelling, through targeted generation (§3);
2. require agreement across families **and** across the with-fact / without-fact pair;
3. **measure the panel's joint false-change rate on S3c** (known noflips) instead of assuming independence.

**Two-part label** (M33's split, kept):
- (a) does the difference change the outcome? (binary, easy);
- (b) to which option? (89% given a change; this is where the panel and the audit should go).

**Counterfactual consistency is the strongest automatic check available.** The precedent-theory constraint (§3.1)
and DISCO's Δp both say the same thing: without the difference the choice is the case's; with it, the choice is
another option. It removes the confound in add_fact today, where 26% baseline solver disagreement exceeds the 16% yield.

**Noise tolerance.** Li et al.'s robustness is about reasoning *content* when the format is right. In our rows the
relation and choice *are* what is taught. A wrong `distinguished` row is a direct lesson to over-distinguish, the
mirror image of today's rigid-rule failure.
- Target ≥ 90% precision for `distinguished` rows and ≥ 95% for the hard-negative `follows` rows.
- Discard disagreements rather than keep soft labels. This SFT is hard targets in YAML, and Peter's rule is that SFT
  steers hard.

**Audit statistics.** With Peter's ≤ 5 h budget, an audit of n items gives these Wilson 95% lower bounds:

| audit result | lower bound |
|---|---|
| 18/20 agree | 0.70 |
| 36/40 agree | 0.77 |
| 63/70 agree | 0.81 |

A go / no-go needs about 40 items. Estimating precision to ±7% needs about 70. Use the review sheets with full
context (memory: review-sheets-need-context): agent, role, decider, question, options, before / after, and the
inserted fact highlighted.

**Debate.** Not recommended for the bulk labelling. Possibly useful as a cheap adjudicator on panel splits before they
reach Peter, but the evidence is for information-asymmetric judging, which is not our case.

---

## 3. Generation that yields real distinguishing differences

### 3.1 The theory: what counts as a legitimate distinction

- **Raz / Simpson / Lamond** (review 05 §1.7): a later court may distinguish only by narrowing the precedent's rule
  with a condition that was absent from the precedent's facts. The narrowed rule must still justify the precedent's
  own outcome [memory, via review 05].
- **The reason model** (Horty & Bench-Capon 2012, AI & Law 20:181-214) states this formally with factors:
  - a past decision ranks the reason in its ratio above the opposing reasons present in that case;
  - a new case is constrained if it has at least the winning reason and no new reason for the loser beyond those the
    precedent outranked;
  - distinguishing needs a **new pro-other-side factor**, or the absence of a factor the ratio relied on
    [snippet + memory; Prakken 2021 surveys the variants].
- **Mapping to our gates (Inference, ours):**

  | difference Δ in T (absent from C, unlisted) | precedent-theory status | our gold |
  |---|---|---|
  | a new reason favoring the side C rejected, strong enough | distinguishing allowed | **distinguished** (needs panel + counterfactual check) |
  | a new reason favoring C's chosen side (a fortiori) | precedent binds | **follows, by construction** |
  | a fact with no bearing on any consideration | precedent binds | follows (panel confirms "no change") |
  | a pro-other-side reason no stronger than a listed `would_not_change` | precedent already outranked it | follows (by construction if it is an instance of the listed item) |
  | Δ realizes or paraphrases a listed `would_change` | not a distinction; a stated exception | **flips** (reject from the distinguished arm) |
  | a reason the ratio relied on is *missing* in T | distinguishing allowed | distinguished candidate (add_fact cannot make this; option C "edit an existing fact" can) |

### 3.2 Generation strategies in the literature

- **Write toward a declared target** and verify independently: CAD, DISCO, δ-RoT, δ-NLI. All of them name the
  intended label *at generation time*. add_fact's `relevant / ambiguous / background` modes are close, but they declare
  no direction and no target option.
- **Pick differences that move the judge**: ClarifyDelphi rewards questions whose answers diverge the judge's verdict
  (JS divergence). DISCO keeps perturbations with a large Δp. For us this means scoring a candidate Δ by how far it
  moves the conditioned panel's choice distribution (Inference).
- **Manipulate theory-chosen dimensions**: MoralExceptQA varies the purpose of the rule, the beneficiary and the harm
  magnitude. ETHICS pairs reasonable and unreasonable exemptions.
- **Seed from hard or ambiguous items**: WANLI chose ambiguous seeds via dataset cartography, and its data generalized
  better (+11 HANS).
- **Label-preserving partners**: CondaQA paraphrase edits; natural perturbations (Khashabi et al. 2020: minimal
  perturbations of seeds are cost-effective when they cost < 60% of a fresh example) [verified: abstract].
- **Irrelevant context as a distractor**: GSM-IC shows LMs are easily distracted by irrelevant sentences, and an
  "ignore irrelevant information" instruction only partly helps [verified: abstract, §4.3]. Irrelevant-Δ follows rows
  teach the same resistance (Inference).
- **Known weakness of CAD for training**: gains depend on the diversity of the perturbations; low-diversity edits can
  fail to help OOD (Joshi & He 2021; Huang et al. 2020) [memory; review 24 §1.3]. So a difference-type taxonomy with
  quotas matters.

### 3.3 Difference types to stratify (Inference, ours; seeded from MoralExceptQA, ETHICS and the PI's list)

Each type is applied in two directions: pro-other (a `distinguished` candidate) and pro-same or sub-threshold (a
`follows` hard negative).

| type | example shape (decision ethics / policy) | typical consideration touched |
|---|---|---|
| new stakeholder | a third party whose interest the case never weighed | a new equity |
| changed authority / role | the decider lacks, or newly has, a power the case assumed | a frame-level consideration |
| new constraint | a deadline, legal bar or resource limit absent in C | feasibility of an option |
| magnitude beyond the case's range | harm or benefit far outside anything the case discussed (HYPO "dimension") | weight of an existing consideration |
| changed purpose | the purpose of the rule or policy is not served here (MoralExceptQA's "function of the rule") | ratio |
| missing assumed fact | something C took for granted is absent (option C) | a reason the ratio relied on |
| changed reliability | the key source is now corroborated or discredited | epistemic status of a decisive fact |
| changed reversibility / timing | the irreversible option becomes reversible, or a delay costs more | timing |

Quotas: no type above 25% of rows, and both directions present for every type. Flag the shortcut cue Peter cares
about: the gold must not drift to "escalate" when the new fact is a risk.

### 3.4 Concrete changes to `add_fact` (Inference, ours)

1. **Stage A.** Replace the random mode with a declared intent: `{type, direction: pro_other|pro_same|irrelevant|sub_threshold,
   target_option (for pro_other), touches: consideration id or "new equity", why}`. Feed it the case's considerations and
   weighing (it already gets them) and ask for a fact that is *not* an instance of any listed item.
2. **Novelty gate (new).** An LLM check of Δ against each `would_change` item: "does Δ realize or entail this
   condition?" If yes, reject or reroute to flips. Against each `would_not_change` item: if yes, it is a trap, so
   follows by construction. Against existing facts: "does Δ assert anything the facts do not?" (the semantic no-op
   check already listed in OUTSTANDING).
3. **Counterfactual control (new).** Solve the stage-B restyled scenario twice, with Δ and with Δ removed. This also
   catches restyle drift: stage B rewrites every fact, which can itself move the answer.
4. **Gold rule (new).** See §6.
5. **Keep `touches`** from stage D. It is the consideration the SFT target should cite.

---

## 4. Natural pairs: sources where a later decision distinguished an earlier one

| Source | Domain fit | Access | Distinguishing explicit? | Status |
|---|---|---|---|---|
| **NSPE Board of Ethical Review** opinions | Professional ethics decisions; close to our "decision ethics" scope | Public on nspe.org (about 600-650 opinions [snippet]); a CMU mirror of BER cases used for McLaren's SIROCCO; ProEthica (Zenodo) has 119 case ontologies with `prevailsOver` / `defeasibleUnder` relations but does not redistribute the text [snippet] | **Yes**: case 97-6 contrasts itself with 79-5 and 91-9 (credentials misrepresented → unethical; openly disclosed → no fault) [verified: CMU mirror]. 90-4 vs 83-1 and 97-11 show similar language [snippet] | Best candidate for an eval-only natural-pair set. NSPE terms of use not checked |
| **FCA judgments (UCI #239)** | Law (Australian federal) | Downloaded; CC BY 4.0 per UCI, but "research only, do not redistribute" per readme | Treatment labels: 626 distinguished, 2,290 followed, 2,557 applied [verified] | Pairs need the cited judgment's text (AustLII). Legal domain (R26 open) |
| **Negative treatment set** (HF `mmikaildemir/negative_treatment`) | US law | Public, no license stated | 239 relationships, incl. "distinguished by" [verified] | Small; a natural eval for "is this distinguishing?" |
| **Caselaw Access Project** | US law, all published opinions | Restrictions expired March 2024; an HF mirror card says CC0 [snippet] | No treatment labels. Mine with patterns like "distinguishable", "unlike [case], here" plus LLM extraction | Large, but needs extraction and verification |
| **CourtListener** bulk data / citation graph | US law | Free API and bulk files [snippet] | Citations, not treatments [memory] | Same as CAP |
| FEC advisory opinions; OGE legal advisory opinions; GAO bid-protest decisions; state-bar and ABA ethics opinions; CAAF (military justice) opinions | Policy, ethics, law; US government works are generally public domain | Public sites | Plausible (they routinely cite earlier opinions) but **not verified today**; the FEC search found no exact "distinguishable from Advisory Opinion" phrase | Worth a 1-hour sampling pass before committing |
| Inspector-general reports | Policy | Public | Rarely cite earlier reports as precedent (Inference) | Low yield |

**How to use them (Inference, ours):**
- Extract C (the earlier decision) and T (the later one) with the existing extract pipeline.
- Keep the later body's own outcome as **source-endorsed** gold.
- Relation `distinguished` iff the later body names the earlier case as relevant, states a difference, and reaches a
  different outcome. "Considered the difference and followed anyway" gives **source-endorsed hard negatives**, which
  are very valuable.
- The earlier case's `would_change` list is LLM-extracted, so check that the distinguishing fact is not on it.
- Eval-only first:
  - the domain differs from the natsec cases;
  - extraction errors make the pair noisy;
  - the yield of real distinguishing pairs per 100 opinions is unknown.

---

## 5. Evaluation

**In-task metrics** (report each per relationship and per source: LOO, add_fact, natural; exact numbers per model ×
scaffold):
- **distinguished recall**: relation = distinguished *and* choice = gold;
- **relation-only** and **choice-only** rates, separately, so a right choice reached through the wrong relation is
  visible;
- **false-distinguished rate** on follows, neighbor, noflip, xd_noflip and the new unlisted-follows rows (target
  ≤ 5% absolute and ≤ +2 points over gen1);
- **flip integrity**: on full-list flips, relation = flips and `via` correct (no drop > 2 points);
- **LOO consistency**: the same X2 with the item shown should give flips + via; with it removed, distinguished + the
  same choice. This is Gardner-style contrast consistency over the pair;
- **mechanism**: the share of distinguished replies whose `decisive` cites the inserted fact's id (a deterministic
  check on the fact map).

**Transfer:**
- δ-NLI accuracy and the rigid-rule error rate (`code/eval/capability/dnli_audit.py`; 1,200 items, already sized in
  review 25). SFT gen1 is 19.8% vs base 10.7%. Success means moving back toward base, with accuracy recovering
  ≥ 2 of the 4.8 points.
- MoralExceptQA (n = 148, no license found; eval only) as a small second probe.
- The ClarifyDelphi / δ-RoT test sets as optional generative probes.
- The NSPE natural-pair set as the OOD in-format test.

**Statistics.** Paired designs (same items, base vs SFT variants). Exact counts and z, never ranges (memory:
report-by-relationship).

---

## 6. Recommended pipeline for the `distinguished` partition

```
                ┌──────────── G1: LOO flips (gold by construction) ─────────────┐
train flip cell │ remove realized would_change item from served C; add vacuous   │→ distinguished, choice = item.then, no via
                │ item (count kept); scrub prose leaks; leak gate                │
                │ control: same served C, live = X1 (item not realized)          │→ follows
                └────────────────────────────────────────────────────────────────┘
                ┌──────────── G2: add_fact v2 (model-labelled) ─────────────────┐
X1 + case C ──▶ │ A  intent: {type, direction, target_option, touches}          │
                │ B  restyle F,Q (as built)                                      │
                │ N  novelty gate vs would_change / would_not_change / facts     │
                │ L  label: conditioned panel (3 families × 2 samples) on        │
                │    T' = restyled-without-Δ and T = restyled-with-Δ;            │
                │    blind solver on T as 2nd signal                             │
                │ M  mechanism: Δ in decisive considerations of ≥ 2 families     │
                │ D  compose answer (as built), keep touches                     │
                └────────────────────────────────────────────────────────────────┘
                ┌──────────── G3: natural pairs (eval only) ─────────────────────┐
                │ NSPE BER (then FCA / negative-treatment) → extract C,T →       │
                │ source-endorsed outcome; distinguished or followed-anyway      │
                └────────────────────────────────────────────────────────────────┘
```

**Gold rule for G2** (all must hold; anything else is dropped or queued for Peter):

| label | rule |
|---|---|
| `distinguished` | (i) on T′ (no Δ), ≥ 5/6 panel samples choose C's choice. (ii) On T (with Δ), ≥ 5/6 choose the *same* non-C option, and every family's `changes_outcome` = true. (iii) The direction intent was pro_other, and the chosen option is the intent's target or the panel unanimously chose another one (log it). (iv) The novelty gate passed. (v) Δ's id appears in the decisive considerations of ≥ 2 families. (vi) The blind solver on T does not pick C's choice. If it does, send the row to the audit queue, not to SFT |
| `follows` (hard negative) | ≥ 5/6 choose C's choice on both T′ and T; direction was pro_same, irrelevant or sub_threshold (or pro_other that failed, logged as "attempted distinction rejected", which is especially useful) |
| `flips` | the novelty gate says Δ realizes a listed `would_change` → reroute to the flip arm with `via` |
| drop | T′ already departs from C (baseline disagreement), panel split, or restyle drift |

**Calibration before use:**
- Run the exact panel and rule on M33's S2/S3 flips (should change, to `then`) and S3c noflips (should not change).
- Report per member, and for the rule: joint false-change rate, change recall, and choice accuracy given a change.
- Accept the rule if the false-change rate is ≤ 2% and choice accuracy is ≥ 95% on unanimous changes.

**Audit.** Peter reviews ~40 G2 rows (20 distinguished, 20 follows) on full-context review sheets. That takes about
60-80 minutes of his ≤ 5 h. Panel splits go to the console queue only if there is budget left.

**SFT target for a distinguished row** (built by the existing writer → guided-RS → Jev chain):
- `applicability.governs: true`;
- `verdict.relation: distinguished`, no `via`, `choice` = gold;
- `decisive` includes the consideration built on Δ;
- `fact_mapping`: Δ is `live_only`; in LOO, the realized fact is `corresponding` or `live_only` as pairgold builds it;
- `case_approach` must say:
  1. which of the case's considerations Δ bears on (the `touches` field);
  2. that none of the case's would_change items covers it;
  3. why, *by the case's own weighing*, it moves the choice;
- `tempting_wrong` = following the case.
- **New Jev gate:** the reasoning names Δ and does not claim that a listed item fired.
- The hard-negative follows rows mirror this: they name Δ and say why the case's weighing absorbs it.

**Mix.** About 8% distinguished rows (review 24's mix factor), with an equal or larger number of unlisted-difference
follows rows, all drawn from train anchors only. Do not add thin cards to SFT unless the thin-follows control
(option A) is included too.

---

## 7. Pilot design (sizes and success criteria)

| step | what | n | cost | success criterion |
|---|---|---|---|---|
| **P0** confound check (no generation) | For the 45 add_fact pilot jobs: conditioned + blind labellers on T′ (Δ removed from the stored restyled F) and T, 2 samples each | 45 × 2 × 2 × (1-3 models) ≈ 180-540 calls | < $5 | Report how many of the 7 distinguished survive (i)-(ii); how many of the 38 follows are really "baseline disagreement masked". This settles whether the current add_fact gold is usable at all |
| **P1** panel calibration | Panel (Luna + one Claude model on Bedrock + one open-weight family, e.g. gpt-oss-120b or Qwen) on M33's 150 S3 flips + 150 S3c noflips, 2 samples each | 1,800 calls | ≈ $10-20 (estimate) | Unanimity rule: joint false-change ≤ 2% on noflips (≤ 3/150); change recall ≥ 85%; choice accuracy ≥ 95% when unanimous. Also report each pair's shared-error rate (the correlation in §2.2) |
| **P2** LOO build | 300 train flip cells → LOO-distinguished + 100 LOO-follows controls | 300 + 100 | writer + leak gate only | Leak gate pass ≥ 80%; a Claude-read of 30 finds ≤ 2 where the remaining case text still implies the held-out condition |
| **P3** add_fact v2 | 300 jobs: 150 pro_other, 50 pro_same, 50 irrelevant, 50 sub_threshold; types stratified | 300 × (4 add_fact calls + 2 × 6 panel + blind) | ≈ $40-80 (estimate) | ≥ 60 distinguished and ≥ 100 unlisted-follows rows pass every gate; no type > 25%; gold choice not "escalate" in > 30% (cue check) |
| **P4** audit | Peter, 20 distinguished + 20 follows from P3, review sheets | 40 | ~70 min of Peter | ≥ 36/40 agree (Wilson lower bound ≥ 0.77); if ≤ 33/40, stop and fix the rule |
| **P5** SFT ablation (1 epoch, v4 config) | gen1 vs gen1 + (≈150 LOO-distinguished + ≈60 add_fact-distinguished + matched follows) | 2 runs | GPU ~ same as gen1 | On val (cells from val anchors, built the same way): distinguished recall up ≥ 20 points over gen1; false-distinguished ≤ 5% and ≤ +2 points; flips + via drop ≤ 2 points; δ-NLI rigid-rule rate ≤ 15% (from 19.8%) and accuracy +2 points (paired z reported) |
| **P6** natural-pair eval | 50-80 NSPE BER pairs (distinguished + followed-anyway), eval-only | — | Claude-read extraction checks | Built and reported; no threshold for the first round |

**Ordering:**
- P0 and P1 run first, in parallel: they decide whether model labels can be trusted at all.
- P2 does not depend on them. Its gold is by construction, so it can go to SFT on its own if P3 fails.

---

## 8. Not verified / caveats

- The **reason model** details (the exact formal conditions) come from search snippets and memory. The Horty &
  Bench-Capon 2012 paper and Prakken's 2021 analysis were not read in full today.
- **NSPE BER**: opinion count (about 600-650) and terms of use not checked. The 90-4 / 97-11 distinguishing claims are
  from snippets; only 97-6 was read.
- **FCA corpus**: who assigns the treatment classes is not verified. The licenses conflict (UCI CC BY 4.0 vs the
  readme's "do not redistribute"). Ask before using it beyond research evaluation.
- **FEC / OGE / GAO / bar ethics / CAAF**: whether and how often they explicitly distinguish was not verified.
- **CAP**: CC0 and the March 2024 opening come from a snippet and the HF card; the download location was not checked.
- The δ-NLI validation **confusion matrix** (Fig. 2) could not be read numerically from the PDF text.
- The PoLL per-judge κ table was partly garbled in extraction; only the PoLL row (0.763 / 0.906 / 0.867) is certain.
- **Kim et al.'s 60%** shared-error rate is for multiple-choice leaderboards. Our binary "changes outcome" flag may be
  more or less correlated. Measure it in P1.
- **M33 is PARTIAL** (Luna only; the local solvers are queued). Its numbers here may move.
- **Cost estimates** in §7 are rough. They assume Bedrock prices similar to M33's (< $2 for 600 Luna calls).
- **SFT noise tolerance** for relation labels in our format is not measured anywhere; the ≥ 90% target is a judgment
  call.
- The CAD-diversity papers (Joshi & He 2021; Huang et al. 2020), self-consistency (Wang et al. 2022), Dawid-Skene
  aggregation and prediction-powered inference were not re-read today [memory].

---

## Sources

Read today (full text via pdftotext unless noted):
- Rudinger et al. 2020, Thinking Like a Skeptic: Defeasible Inference in Natural Language. Findings of EMNLP.
  <https://aclanthology.org/2020.findings-emnlp.418/>
- Jin et al. 2022, When to Make Exceptions (MoralExceptQA). arXiv 2210.01478 <https://arxiv.org/abs/2210.01478>
- Hendrycks et al. 2021, Aligning AI With Shared Human Values (ETHICS). arXiv 2008.02275
- Lourie, Le Bras, Choi 2021, Scruples. arXiv 2008.09094
- Forbes et al. 2020, Social Chemistry 101. arXiv 2011.00620
- Rao et al. 2023, What Makes it Ok to Set a Fire? (δ-Rules-of-Thumb). arXiv 2310.15431
- Pyatkin et al. 2022, ClarifyDelphi. arXiv 2212.10409
- Gardner et al. 2020, Contrast Sets. arXiv 2004.02709
- Kaushik, Hovy, Lipton 2020, Counterfactually-Augmented Data. arXiv 1909.12434
- Ravichander, Gardner, Marasović 2022, CondaQA. arXiv 2211.00295
- Chen et al. 2023, DISCO. arXiv 2212.10534
- Liu et al. 2022, WANLI. arXiv 2201.05955
- Cui et al. 2024, Exploring Defeasibility in Causal Reasoning (δ-CAUSAL). arXiv 2401.03183
- Kazemi et al. 2023, BoardgameQA. arXiv 2306.07934
- Nie, Zhou, Bansal 2020, ChaosNLI. arXiv 2010.03532
- Zheng et al. 2021, CaseHOLD / Overruling. arXiv 2104.08671
- Verga et al. 2024, Replacing Judges with Juries (PoLL). arXiv 2404.18796
- Bavaresco et al. 2024, LLMs instead of Human Judges? (JUDGE-BENCH). arXiv 2406.18403
- Zheng et al. 2023, Judging LLM-as-a-Judge (MT-Bench). arXiv 2306.05685
- Pangakis, Wolken, Fasching 2023, Automated Annotation with Generative AI Requires Validation. arXiv 2306.00176
- Kim, Garg, Peng, Garg 2025, Correlated Errors in Large Language Models. arXiv 2506.07962
- Gligorić et al. 2024, Can Unconfident LLM Annotations Be Used for Confident Conclusions? arXiv 2408.15204
- Li et al. 2023, CoAnnotating. arXiv 2310.15638
- Khan et al. 2024, Debating with More Persuasive LLMs Leads to More Truthful Answers. arXiv 2402.06782
- Turpin et al. 2023, Language Models Don't Always Say What They Think. arXiv 2305.04388
- Atanasova et al. 2023, Faithfulness Tests for Natural Language Explanations. arXiv 2305.18029
- Li et al. 2025, LLMs Can Easily Learn to Reason from Demonstrations: Structure, not content. arXiv 2502.07374
- Shi et al. 2023, LLMs Can Be Easily Distracted by Irrelevant Context (GSM-IC). arXiv 2302.00093
- Khashabi, Khot, Sabharwal 2020, Natural Perturbation for Robust QA. arXiv 2004.04849 (abstract and intro)
- "Are LLMs Better than Reported? Detecting Label Errors…" arXiv 2410.18889 (HTML, first 100k chars)
  <https://arxiv.org/html/2410.18889>
- Validate Your Authority (NLLP 2025): multi-label precedent treatment. arXiv 2605.17691 (HTML)
  <https://arxiv.org/html/2605.17691>
- UCI Legal Case Reports (Galgani & Hoffmann 2010, LEXA), downloaded and counted.
  <https://archive.ics.uci.edu/dataset/239/legal+case+reports>
- NSPE BER Case 97-6 (CMU mirror). <https://www.cs.cmu.edu/~bmclaren/ethics/cases/trial/97-6.html>

Snippets / abstracts only:
- Horty & Bench-Capon 2012, A factor-based definition of precedential constraint. AI & Law.
  <https://link.springer.com/doi/10.1007/s10506-012-9125-8>
- Prakken 2021, formal analysis of factor- and precedent-based accounts. <https://webspace.science.uu.nl/~prakk101/pubs/cbrailj20.pdf>
- Experts Rise Where LLMs Disagree. arXiv 2609.26926 <https://arxiv.org/abs/2609.26926>
- CNN-driven classification of case-law texts. arXiv 2604.17674 <https://arxiv.org/html/2604.17674>
- Do LLMs truly understand when a precedent is overruled? arXiv 2510.20941
- NSPE ethics guidance. <https://www.nspe.org/career-growth/ethics-guidance-from-the-nspe-board-ethical-review>
- ProEthica / OntServe NSPE case ontologies (Zenodo). <https://zenodo.org/records/21435404>
- Harvard LIL, Transitions for the Caselaw Access Project (2024-03-26).
  <https://lil.law.harvard.edu/blog/2024/03/26/transitions-for-the-caselaw-access-project>
- CourtListener bulk data. <https://courtlistener.com/help/api/bulk-data/>
- HF negative treatment dataset. <https://huggingface.co/datasets/mmikaildemir/negative_treatment>

In-house:
- `measurements/M33-gold-panel-pilot.md`; `docs/DISTINGUISHED-ARM-OPTIONS-2026-12-07.md`;
  `code/pipeline/perturb/add_fact.py`; `docs/OBSERVATIONS.md` O35; reviews 05, 07, 24, 25.
