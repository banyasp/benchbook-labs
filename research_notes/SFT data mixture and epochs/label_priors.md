# Label priors, class imbalance and shortcut learning in fine-tuning data: when a mixture share matters

*Research notes, 2026-12-12. Scope: (a) label-prior effects in fine-tuned and prompted LMs, (b) imbalance remedies,
(c) shortcuts from label/feature correlations, (d) how to tell whether a mixture share is a problem. The concrete
question was whether a mix with in-domain flips at 16.7% and cross-domain flips at 9.3% teaches the model that
"in-domain flips are more likely", and whether that matters.*

## Do fine-tuned LMs reproduce the label distribution of their training data, and is the learned prior conditional on visible features?

### Takeaway
Yes, in both senses, and the second sense is the one that matters. Cross-entropy training estimates the training
distribution's P(label | input), so whatever label skew the model can tie to visible input features is learned
*conditionally on those features*. The best-documented NLI failures are conditional priors of exactly this kind:
P(entailment | high word overlap) and P(non-entailment | passive premise). A sub-type's marginal share mainly sets how
much gradient signal that sub-type gets. Its label prior is the within-context label balance, i.e. P(label | features
the model can see). No source found measures this split directly for LoRA-tuned generative LLMs; the evidence comes
from BERT-era NLI and from in-context learning.

### Cited Findings
- **Cross-entropy learns the training conditional.** Menon et al. (ICLR 2021) start from the fact that softmax
  cross-entropy estimates the training class-probability function p(y|x), which builds in the training label
  frequencies. They then correct it by subtracting a log training-prior offset from the logits, after training or
  inside the loss. They note that a trivial majority-class predictor gets low plain misclassification error under
  skew, so they target **balanced error** (the mean of per-class errors) instead. —
  [Menon et al. 2021, arXiv 2007.07314](https://arxiv.org/abs/2007.07314);
  [ICLR 2021 poster](https://iclr.cc/virtual/2021/poster/2675); restatement of the correction as "subtract log
  training prior" in [arXiv 2302.05080](https://arxiv.org/pdf/2302.05080)
- **The prior can be measured (prompting, Zhao et al. 2021).** For GPT-3, an unbalanced set of demonstrations gives
  unbalanced predictions (majority-label bias). Recency bias can outweigh it: with demonstrations P P P N, **nearly
  90% of predictions were Negative even though 3/4 of the demonstrations were Positive**. On 4-shot LAMA, 50.2% of
  predictions repeated one of the four demonstration answers, against a correct repeat rate of 24.7%. "Contextual
  calibration" estimates the bias from a content-free input ("N/A") and divides it out. Reported gains go up to
  30.0% absolute. Table 1 examples: SST-2, 2.7B, 4-shot: 54.0 to 82.0; AGNews, 2.7B, 0-shot: 44.7 to 63.2. The table
  also contains a 35.7-point gain (DBPedia, 1-shot: 25.9 to 61.6), which exceeds the stated maximum, so the paper's
  own numbers are slightly inconsistent. — [Zhao et al. 2021, arXiv 2102.09690](https://ar5iv.labs.arxiv.org/html/2102.09690)
- **The prior depends on domain words (Fei et al., ACL 2023).** "Domain-label bias" is a label prior triggered by
  in-domain vocabulary alone. It keeps LLMs at random-level performance on many tasks, whichever demonstrations are
  chosen. Calibrating with random in-domain words (domain-context calibration) gives up to **+37% Macro-F1** for GPT-J
  and GPT-3 on tasks with large domain-label bias. A calibration based on a content-free input misses this bias. This
  is direct evidence that the label prior LMs apply depends on visible features such as domain, not only on the
  global label marginal. — [Fei et al. 2023, arXiv 2305.19148](https://arxiv.org/abs/2305.19148)
- **Label bias at scale, and LoRA's effect on it.** Reif & Schwartz (NAACL 2024) tested 10 LLMs (Llama-2 7B/13B,
  Mistral 7B, Falcon 7B/40B; base and instruct) on 279 classification tasks. Label bias was substantial in every
  setting, both before and after debiasing. Metrics: RSD (std of per-class accuracy / overall accuracy) and BiasScore
  (total-variation distance between the mean predicted label distribution on label-balanced held-out data and
  uniform). Few-shot LoRA fine-tuning (run on Llama-2 7B and Mistral 7B) improved performance and RSD in all cases,
  but "RSD values still remain relatively high". The text says BiasScore **noticeably increases after LoRA
  fine-tuning**, while a figure caption says LoRA improves both metrics; the text is more specific. They did not
  compare balanced with imbalanced LoRA training sets. —
  [Reif & Schwartz 2024, arXiv 2405.02743](https://arxiv.org/html/2405.02743v1);
  [ACL Anthology](https://aclanthology.org/2024.naacl-long.378)
- **Fine-tuning shifts the output class distribution, including out of domain.** Krishna et al. (*SEM 2025) trained
  10 models and built a cross-task transfer matrix. Hidden statistical properties of the source data, "class
  distribution and generation length proclivities", explained transfer effects better than surface similarity or
  data quality. Only the abstract was checked, so no numbers are given here. —
  [Krishna et al. 2025, arXiv 2509.13624](https://arxiv.org/abs/2509.13624)
- **A skewed training prior carries over from flawed data.** Fine-tuned models may learn a skewed prior from a flawed
  dataset (label errors), which hurts performance on mislabeled examples. —
  [arXiv 2410.18889](https://arxiv.org/pdf/2410.18889)
- **The clearest conditional-prior example (McCoy et al., ACL 2019, HANS).** MNLI training data contains far more
  cases that support each heuristic than cases that contradict it: lexical overlap **2,158 vs 261**, subsequence
  **1,274 vs 72**, constituent **1,004 vs 58**. BERT and the other models scored near 100% when the HANS label was
  entailment and **near 0%** when it was non-entailment (chance is 50%). Mechanical Turk annotators were balanced
  across labels (75% on entailment, 77% on non-entailment). A cleaner illustration: when the entailed-passive HANS
  cases were held out of augmentation, **BERT got 0% on entailed passives**. The training set still contained many
  non-entailed passives, so BERT "may have learned to assume that all sentences with passive premises are cases of
  non-entailment". That is a learned P(label | visible syntactic feature), not a marginal prior. —
  [McCoy et al. 2019, arXiv 1902.01007](https://arxiv.org/abs/1902.01007);
  [ACL P19-1334](https://aclanthology.org/P19-1334/)
- **Label priors conditioned on part of the input (Gururangan et al., NAACL 2018).** A hypothesis-only classifier
  labels about 67% of SNLI and about 53% of MultiNLI correctly, against a majority baseline of about 34%. Label
  priors conditioned on a subset of the input are learnable and strong. —
  [Gururangan et al. 2018, ACL N18-2017](https://aclanthology.org/N18-2017/); arXiv
  [1803.02324](https://arxiv.org/abs/1803.02324v1)

### Inferences
- The user's framing is supported. The quantity the model can internalize as "flips are likely here" is P(flips |
  features visible in this prompt). Whether a case is in-domain or cross-domain is visible (domain vocabulary differs
  between the case and the live trace; Fei et al. show LMs condition label priors on domain words). So the relevant
  numbers are the within-context balances: P(flips | cross-domain case) vs P(follows | cross-domain case), and the
  same for in-domain. The 16.7% vs 9.3% marginal shares do not by themselves imply "in-domain flips are more likely".
  If cross-domain rows are fewer overall but carry the same flip-to-follows ratio as in-domain rows, the conditional
  prior is the same.
- The 2:1 marginal does have a real cost: cross-domain flips get about half the gradient signal. Tu et al. (next
  section) show that what matters for learning a minority pattern is its absolute count, so that is where the 9.3%
  could hurt. The risk is under-learning cross-domain flip recognition, not a misleading prior.
- The prior only matters where the evidence is ambiguous. By the task's own definition, a flip has a visible trigger:
  a listed would_change condition is met. If the model reads the trigger reliably, the prior moves few decisions. It
  dominates in borderline cases, such as a condition that is partly met or a cross-domain paraphrase of a condition.
  That is where to probe.
- Watch for a hidden conditional prior on features other than domain. HANS-style failure in this task would be, for
  example, P(flips | the trace mentions something that resembles a would_change item), P(follows | high fact overlap
  with the case), or P(not_governed | cross-domain). This calls for a cross-tab of label by every cheaply visible
  feature (domain match, fact overlap, length, arm), not only by sub-type.

### Gaps
- No source found measures, for LoRA SFT of a 7-9B generative LLM, whether the output label marginal tracks the
  training marginal, or the within-context balance when sub-type shares vary. Reif & Schwartz used few-shot LoRA on
  label-balanced data only.
- The full text of Krishna et al. 2025 was not read, so it is unclear how large the class-distribution shifts are.

## Class imbalance: effect sizes, remedies, and when imbalance actually hurts

### Takeaway
Imbalance mainly hurts minority-class recall and balanced error. Overall accuracy hides that. Cheap, well-grounded
remedies exist: post-hoc logit or prior adjustment (Menon 2021), class or group reweighting or subsampling (Idrissi
2022), and calibration from a neutral input (Zhao 2021, Fei 2023). For LMs, what most clearly helps the minority is
more minority examples (and more varied ones), not a reweighted copy of the same few. Whether to balance at all
depends on whether the skew is a real deployment prior or an artifact of how the data was built.

### Cited Findings
- **Logit adjustment.** Logit adjustment, post-hoc or in the loss, is Fisher-consistent for balanced error. It
  "encourages a large relative margin between logits of rare versus dominant labels". On four long-tailed datasets
  it trades a little head-class accuracy for tail-class gains. —
  [Menon et al. 2021](https://arxiv.org/abs/2007.07314);
  [ICLR slides](https://iclr.cc/media/Slides/iclr/2021/virtual(05-16-00)-05-16-00UTC-2675-long-tail_learn.pdf)
- **Simple balancing is competitive.** Subsampling or reweighting classes or groups reached state-of-the-art
  worst-group accuracy on standard benchmarks, trained faster than sophisticated methods and needed no extra
  hyperparameters. Group labels mattered most for model selection, not for training. —
  [Idrissi et al., CLeaR 2022, arXiv 2110.14503](https://arxiv.org/abs/2110.14503)
- **Class frequency is a weak proxy for learned bias.** Prior2Posterior argues that training class frequencies cannot
  accurately represent the bias of a trained model, and estimates an effective prior from the model instead. —
  [arXiv 2412.16540](https://web3.arxiv.org/pdf/2412.16540)
- **Inference-time fix for LLM over-prediction.** COBias / DNIP reweights LLM class probabilities at inference with no
  parameter updates. Its Llama-2-13B example over-predicts Business and gets only 19% on Tech. —
  [arXiv 2405.07623](https://arxiv.org/html/2405.07623v5)
- **Effect sizes in applied fine-tuning, mostly encoders.** On clinical records, LLM-generated minority-class data plus
  two-phase fine-tuning raised minority-class recall by roughly 5-17%
  ([arXiv 2408.17181](https://arxiv.org/pdf/2408.17181)). Fine-tuned BERT/RoBERTa favored majority classes in
  SemEval-2025 Task 9 (food hazards); the authors added augmentation and focal loss
  ([arXiv 2505.00021](https://arxiv.org/pdf/2505.00021v1)). One recent, unverified paper reports recall falling as
  the imbalance ratio grows, to 0.80 at 1:6 ([arXiv 2512.09444](https://arxiv.org/pdf/2512.09444)); its venue and
  quality were not checked.
- **Correcting a known shift in label marginals.** Under label shift (p(x|y) fixed, p(y) changes), black-box shift
  estimation (BBSE) estimates the test label distribution from any classifier's confusion matrix, even a biased or
  uncalibrated one, and supports both detection and reweighting. The standard correction is
  p_test(y|x) ∝ p_train(y|x) · p_test(y)/p_train(y). —
  [Lipton, Wang & Smola, ICML 2018](https://proceedings.mlr.press/v80/lipton18a.html);
  [arXiv 1802.03916](https://arxiv.org/abs/1802.03916)
- **Practitioner advice for generative classifiers (informal, not peer-reviewed).** A Hugging Face forum thread
  describes "majority collapse" in classification-as-generation. It recommends logit adjustment at inference, with
  strength tuned on validation data, and BBSE when test priors differ. —
  [HF forum](https://discuss.huggingface.co/t/handling-class-imbalance-when-finetuning-a-decoder-model-on-text-generation/173010)

### Inferences
- Should training labels match deployment or be balanced? Theory (Menon; Lipton) says it depends on the metric. To
  minimize expected error under a known deployment prior, train on (or correct to) that prior. To minimize balanced
  or per-class error, or to stay robust when the deployment prior is unknown, balance or logit-adjust. The user
  reports results per relationship, which is effectively a per-class or per-group metric, so balanced within-context
  label ratios are the defensible default. Any training ratio should reflect a belief about deployment, not an
  accident of how many rows each operator produced.
- The label-shift correction assumes p(x|y) is fixed. Moving between in-domain and cross-domain changes the inputs
  themselves (covariate shift), so a simple prior reweighting does not fully correct the domain difference. It only
  fixes label proportions within a domain.
- In a generative LM the label is a token inside a long target (here the `relation:` field followed by the choice).
  Logit adjustment applies only at the label token, and only if the label is decoded where its logits can be read or
  constrained. Reweighting SFT rows by sub-type changes every token's gradient, not just the label's. Neither LLM
  source found tests this specifically.

### Gaps
- No controlled study was found that varies one label's share in LoRA SFT of a 7-9B LLM and reports minority recall.
  The effect sizes above come from encoders, from in-context learning, or from unverified recent preprints.

## Shortcut learning from label/feature correlations, and how to detect it

### Takeaway
Fine-tuned models reliably pick up whatever surface feature predicts the label in training (lexical overlap, negation,
hypothesis-only cues, position). Only a counterfactual or balanced evaluation set where the cue and the label come
apart reveals it. Pretrained models can unlearn a shortcut from a few percent of counterexamples, but those
counterexamples are learned late in training: minority accuracy keeps rising for many epochs after the in-distribution
validation metric has flattened.

### Cited Findings
- **Shortcut definition (Geirhos et al., Nature Machine Intelligence, 2020).** Shortcuts are decision rules that do
  well on standard benchmarks but fail to transfer to harder test conditions such as real-world settings. The authors
  give recommendations for interpretation and benchmarking. —
  [Geirhos et al., arXiv 2004.07780](https://arxiv.org/abs/2004.07780)
- **Counterexamples can be weak or redirect the shortcut.** Of MNLI's 261 lexical-overlap counterexamples, **133** have
  negation in the premise but not the hypothesis. The model can explain them with a second shortcut ("negation means
  contradiction") instead of dropping the first. —
  [McCoy et al. 2019](https://arxiv.org/abs/1902.01007)
- **Targeted augmentation fixes it in-distribution.** Adding 30,000 HANS-like examples (about 8% of MNLI's 392,702)
  made models do "very well" on HANS, with little change on MNLI: BERT 84.4 vs 84.1, ESIM 77.6 vs 77.3. Bag-of-words
  models lost accuracy: DA 66.0 vs 72.4, SPINN 63.9 vs 67.0. Transfer to withheld subcases was partial (the 0% on
  entailed passives above). — [McCoy et al. 2019](https://arxiv.org/abs/1902.01007)
- **Pretraining helps by generalizing from a few counterexamples, not by extrapolating (Tu et al., TACL 2020).**
  - MNLI contains 727 HANS-like non-entailment examples (every hypothesis word appears in the premise); QQP contains
    247 PAWS-like non-paraphrases.
  - Removing the highest-overlap non-entailment examples (0.1% up to 6.4% of training data) significantly lowered
    HANS accuracy for BERT-base/large and RoBERTa-base/large. Removing the same amount at random did not.
  - When minority examples are scarce, pretrained models do about as badly as models trained from scratch.
  - Longer training helps the minority: in-distribution validation accuracy (MNLI, QQP) saturates around epoch 3,
    while HANS and PAWS accuracy keeps rising until about **epoch 10, a gain of more than 30%**.
  - Training loss on minority examples took **more than 15 epochs** to reach near zero, and minority accuracy
    plateaued around epoch 10 against about epoch 5 for the average.
  - Multi-task learning helps mainly by improving generalization from minority examples in the target dataset.
  - The authors conclude that data diversity is key. —
  [Tu et al. 2020, arXiv 2007.06778](https://arxiv.org/abs/2007.06778)
- **LLMs still take shortcuts (EMNLP 2024).** The "Shortcut Suite" study finds LLMs rely on spurious text-label
  correlations, with performance drops of more than 40% on some shortcut types. In its Position dataset, models weight
  the start of the input heavily. — ["Do LLMs Overcome Shortcut Learning?", arXiv 2410.13343](https://arxiv.org/html/2410.13343v1);
  [EMNLP 2024](https://aclanthology.org/2024.emnlp-main.679.pdf)
- **Reverse scaling and position shortcuts.** In in-context learning, larger models dropped more on anti-shortcut test
  sets ([arXiv 2305.17256](https://arxiv.org/pdf/2305.17256v2)). QA models trained on biased data preferred
  answer-position shortcuts over word matching ([arXiv 2211.16220](https://arxiv.org/pdf/2211.16220)). Surveys:
  [Du et al., CACM 2024](https://cacm.acm.org/magazines/2024/1/278890-shortcut-learning-of-large-language-models-in-natural-language-understanding/fulltext);
  [ICL shortcut survey, arXiv 2411.02018](https://arxiv.org/html/2411.02018v1).

### Inferences
- Tu et al.'s epoch finding is relevant to the user's one-epoch SFT rule. The rule was justified by epoch 2 mostly
  refitting training rows (M16). In BERT full fine-tuning, though, minority and counterexample patterns are exactly
  what later epochs teach. Whether this carries over to 8B LoRA is unknown. If cross-domain flips (9.3%) are the
  "minority pattern", one epoch may under-learn them even if the marginal share is harmless. A per-sub-type val curve
  across the 50-step checkpoints would show this directly.
- Tu et al. measure counterexamples in absolute counts (727 and 247 examples). The count of cross-domain flip rows in
  each within-context cell (by domain match x trigger realization) is more informative than their share.

### Gaps
- No source found tests shortcut learning in LoRA SFT of a model this size (about 8B) on structured, multi-field
  reasoning targets. All quantitative shortcut evidence is from NLI/QA classifiers or from in-context learning.

## How to tell whether a mixture share is a problem; calibration after SFT

### Takeaway
Treat a sub-type's share as two separate quantities: (1) the signal it gets (absolute row count, checked through
per-sub-type learning curves) and (2) the label prior it implies (the within-context label ratio, checked through
label-by-feature cross-tabs, a neutral-input probe, and a counterfactual or balanced eval). A mixture share is a
problem only if the within-context ratio is skewed in a way deployment does not share, or if the minority cell is too
small to learn from. Fine-tuning and especially RLHF tend to make output distributions sharper and more overconfident,
which magnifies any learned prior.

### Cited Findings
- **Probing the learned prior with neutral inputs.** Contextual calibration measures the bias as the model's label
  distribution for "N/A" ([Zhao et al. 2021](https://ar5iv.labs.arxiv.org/html/2102.09690)). Domain-context
  calibration measures it with random in-domain words, which reveals a domain-conditional prior that "N/A" misses
  ([Fei et al. 2023](https://arxiv.org/abs/2305.19148)). BiasScore (the predicted label distribution on label-balanced
  held-out data, compared with uniform) and RSD (spread of per-class accuracy) are ready-made metrics
  ([Reif & Schwartz 2024](https://arxiv.org/html/2405.02743v1)).
- **Estimating and testing label shift.** BBSE estimates test-time label marginals from a confusion matrix and comes
  with a statistical test for shift ([Lipton et al. 2018](https://arxiv.org/abs/1802.03916)).
- **Counterfactual or balanced test sets.** HANS was built so that each heuristic predicts entailment for every item,
  and half the items are non-entailment ([McCoy et al. 2019](https://arxiv.org/abs/1902.01007)). That is the template
  for a cue-label decorrelated eval. Removing minority examples, compared with removing random examples, is a cheap
  ablation that shows whether a pattern depends on a small cell ([Tu et al. 2020](https://arxiv.org/abs/2007.06778)).
- **Group labels for model selection.** Group labels matter most for choosing checkpoints and hyperparameters by
  worst-group accuracy ([Idrissi et al. 2022](https://arxiv.org/abs/2110.14503)).
- **Calibration after alignment training.** RLHF-trained LLMs verbalize more overconfidence than their pre-RLHF
  versions; reward models favor high-confidence answers; PPO-M lowers ECE at comparable accuracy
  ([Leng et al. 2024, arXiv 2410.09724](https://arxiv.org/abs/2410.09724)). Kadavath et al. (2022) and OpenAI (2023)
  are cited there for RLHF overconfidence from sharpened output distributions. An ICLR 2025 paper finds both PPO and
  DPO models more overconfident than pre-RLHF versions
  ([ICLR 2025](https://proceedings.iclr.cc/paper_files/paper/2025/file/29fb6e1456b3d8b57ede5c45aa2c6537-Paper-Conference.pdf)).
  On the other side, Zhu et al. find RLHF has little impact on calibration relative to instruction-tuned models
  ([arXiv 2311.13240](https://arxiv.org/pdf/2311.13240)). "Preference collapse" in alignment is reported to carry over
  into overconfidence, and domain fine-tuning reduces overconfidence on wrong answers
  ([arXiv 2505.01997](https://arxiv.org/html/2505.01997v1)). A 2026 preprint reports a small, non-significant ECE rise
  after sycophantic GRPO (p = 0.38) ([arXiv 2604.10585](https://arxiv.org/html/2604.10585)).

### Inferences
Concrete diagnostic for the user's mix (Claude's proposal; none of it is from a source):
1. **Cross-tab the training rows.** Tabulate relation label by domain match (in vs cross), by arm, and by cheap
   surface features: fact overlap with the case, whether a would_change item is lexically echoed in the trace,
   reply length. Compute P(label | cell). A skew within a cell (for example cross-domain rows that are mostly
   not_governed, or that are nearly all flips) is the risky kind of prior. Unequal cell sizes on their own are not.
2. **Run a neutral-input probe.** Serve a case with a content-light trace (domain words only, no facts that trigger a
   condition) and read the distribution over the four relation labels, separately for in-domain and cross-domain
   pairings. Compare base, SFT and SFT+RL.
3. **Build a balanced counterfactual eval.** Use matched pairs where the same case and trace differ only in whether
   the flip condition is met, crossed with in-domain vs cross-domain. A model running on a prior would show asymmetric
   errors (for example, missing cross-domain flips while also over-calling flips in-domain). Report per-cell recall
   and balanced error, not accuracy.
4. **Plot per-sub-type learning curves.** Use the 50-step checkpoints. If cross-domain flip recall is still rising
   when the epoch ends, the problem is signal, not prior.
5. **Correct only if needed.** If a prior is found, the cheap fixes are rebalancing the within-cell ratio (adding or
   subsampling rows, which matches the "SFT targets use the answer key" rule) or post-hoc logit adjustment on the
   relation token at eval. Changing the global sub-type marginal will not fix a within-cell skew.
- If the eval's within-context label ratios differ from training's, the gap between in-domain and cross-domain flip
  accuracy mixes skill with prior. Report P(predicted label | cell) next to accuracy so the two can be told apart.

### Gaps
- No source found isolates SFT alone (not RLHF) on calibration or label-marginal sharpening for a model of about 8B.
- No source found studies the effect of GRPO / RLVR with a verifiable label reward on label priors. Whether RL with a
  correctness reward sharpens or corrects an SFT-learned prior is open.
