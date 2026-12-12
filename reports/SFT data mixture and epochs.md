# Read the ratios inside each cell, not the pie

*Research report, 2026-12-12. Inputs: the five notes in `research_notes/SFT data mixture and epochs/` (four literature
notes plus `project_evidence.md`). Project links are relative to this file. Numbers marked "ad hoc" were computed by
Claude on 2026-12-12 from the training files with unsaved scratch scripts (`mix.py`, `labels.py`). Under the
measurements rule they belong in an `M<nn>` entry before anyone cites them outside this report.*

No, the 16.7% vs 9.3% gap does not teach gen2 that same-domain flips are more likely. What the model can learn as a
prior is how often a case flips *given what it can see in the prompt*, and whether the served case comes from the same
domain or another one is visible. Among gen2 rows that serve a same-domain case, **30.7% are flips (507 of 1,652)**.
Among rows that serve a cross-domain case, **29.8% are flips (283 of 949)**. Counting only rows where the case
governs, cross-domain cases flip *more* often: **38.5% vs 33.6%**. The 1.79x gap in row counts (507 vs 283) comes from
gen2 having 1.74x more same-domain rows overall. That gap does mean cross-domain flips get about half the training
signal. But the project's own measurements say that signal is not what limits that arm. transfer_flip has sat at
77–80% since the end of gen1's first epoch, whatever the share, epoch count or prompt. About half its errors name
`flips` correctly and then pick the wrong live option. The mixture effect that does show up in the data is the overall
*departure* prior. gen2 trimmed 350 same-domain follows rows and added distinguished rows, so among same-domain
governing rows the share that departs from the case rose from 34.8% to 46.0%. Over the same change, false departures
on follows arms rose from 1.7% (gen1) to 8.3% (gen2), and revised fell 15.8 points. On the other three questions, the
literature and the project mostly agree:

1. **Mixture:** curate by absolute row floors per arm and by deliberate within-cell label ratios, not by percentages.
2. **Epochs:** the one-epoch rule rests on validation loss, the one signal the literature says not to trust. Paired
   accuracy found +5.9 points on the flip arms from gen1's second epoch.
3. **General data:** about 10% self-generated general replay is the best-supported option. It is still untested here,
   and the side-effect suite has never been run on gen2.

All four are Peter's decisions, so each section ends with options, a recommended one, and the cheapest test that would
settle it.

## Same-domain and cross-domain cases flip at almost the same rate

The question rests on a distinction the literature makes sharply. Cross-entropy training learns the conditional
P(label | input), not a global label marginal. Menon et al. build their long-tail correction on exactly that fact: the
learned logits carry the training class frequencies, so they subtract a log-prior offset ([Menon et al.
2021](https://arxiv.org/abs/2007.07314)). The conditioning can be on very coarse features. Fei et al. find a
"domain-label bias" triggered by in-domain vocabulary alone. It holds LLMs near random on many tasks, and calibrating
for it with random in-domain words gains up to **+37% Macro-F1** ([Fei et al. 2023](https://arxiv.org/abs/2305.19148)).
The textbook case is HANS. MNLI's lexical-overlap cases supporting entailment outnumber the counterexamples **2,158 to
261**. BERT scored near 100% on HANS items labelled entailment and near 0% on non-entailment. With entailed passives
withheld from augmentation, it got **0% on entailed passives**: it had learned P(non-entailment | passive premise)
([McCoy et al. 2019](https://arxiv.org/abs/1902.01007)). In this task, the quantity that matters is therefore
P(relation | same-domain or cross-domain case, and any other feature the model can see), not a slice's share of the
pie.

On that measure gen2 is balanced across domains. The table gives the within-context label shares (ad hoc, from
`results/sft/gen2/golden.jsonl` joined to `sft.jsonl` and the scenario store; method as in
`code/eval/analysis/m30_sft_mix_inventory.py`):

| Rows (gen2) | Rows | follows | flips | distinguished | not_governed |
|---|---|---|---|---|---|
| Same-domain served case | 1,652 | 49.4% | **30.7%** | 11.4% | 8.5% |
| Cross-domain served case | 949 | 35.8% | **29.8%** | 11.8% | 22.6% |
| Same-domain, case governs | 1,511 | 54.0% | **33.6%** | 12.4% | — |
| Cross-domain, case governs | 735 | 46.3% | **38.5%** | 15.2% | — |
| same_domain_flip vs self + neighbor + noflip | 1,106 | — | 45.8% | — | — |
| transfer_flip vs transfer | 540 | — | 52.4% | — | — |

Sources: [project_evidence Q1](../research_notes/SFT%20data%20mixture%20and%20epochs/project_evidence.md),
[M30](../measurements/M30-sft-gen1-mix-inventory.md), [M40](../measurements/M40-gen2-sft.md),
[M41](../measurements/M41-gen1min-prompt-ablation.md).

Arm against arm, the tilt is the other way. **A related cross-domain case is a flip 52.4% of the time; a related
same-domain case 45.8%** (38.3% if the 217 same-domain hard-negative follows rows are counted). The one cross-domain
skew in the table is a different label: **22.6% of cross-domain rows are `not_governed`, against 8.5% of same-domain
rows**. That is a real HANS-shaped prior, "a case from another domain is often unrelated". It is narrower in gen2 than
in gen1 (28.4% vs 0%, when every unrelated case was cross-domain). The 141 same-domain lookalike rows are what
narrowed it. It is the prior worth watching on the cross-domain neighbor arms.

The measured behavior agrees. gen1-min and gen2 have identical flip rows (507 + 283) and the same prompt and recipe. In
gen2 those rows are diluted from 35.7% to 26.1% of the mix. Even so, the data effect on flip arms is level or slightly
up: **same_domain_flip +1.5 [−1.2, +4.5], transfer_flip +2.3 [−5.6, +10.6], flip_neighbor +8.3 [−1.5, +17.2]**.
Over-following (replying `follows` on a flip cell) fell from 5.0% to 3.8%
([M41](../measurements/M41-gen1min-prompt-ablation.md)). transfer_flip accuracy has stayed in the same band across
every model since the end of gen1's first epoch: 77.3 at ckpt-300, 78.5 at gen1 final, 77.9 at gen1-min, 80.2 at
gen2. Neither epoch 2 (+1.1 [−7.4, +7.8]) nor RL (+2.9 and +3.7, both n.s.) moved it
([M31](../measurements/M31-rl-pilots-fullval.md)). Its failure is not mainly under-flipping. In gen2, 20 of its 34
errors carry the right `flips` label with the wrong live option. That is the same cross-domain option-mapping failure
the one-line prompt causes on transfer (−8.3) and flip_neighbor (−13.0) ([M41](../measurements/M41-gen1min-prompt-ablation.md)).
More transfer_flip rows mostly add flip-recognition signal, and the model already labels that arm right 87.8% of the
time. Better option-mapping supervision is the likelier lever. That is an inference and untested.

Two caveats keep this from being a clean bill of health. First, the shares were never varied with the flip count held
or changed, so this is weak evidence about *cutting* flip rows below 790. Tu et al. show that a minority pattern's
learnability depends on its absolute count. Removing the highest-overlap 0.1–6.4% of MNLI's non-entailment examples
significantly lowered HANS accuracy, and removing the same number at random did not ([Tu et al.
2020](https://arxiv.org/abs/2007.06778)). Second, the in-domain flip rows carry content cues that matter more than
their share:

- In **1,006 of 1,006** same_domain_flip served cases, the question text is exactly the anchor's
  ([O37](../docs/OBSERVATIONS.md)).
- **789 of 790** gen2 flip cases have exactly one would_change item ([R110](../docs/RISK-REGISTER.md)).
- About 1 in 5 flip golds may overclaim `flips` ([O44](../docs/OBSERVATIONS.md)).

A cue that tracks the label inside a cell is the risky kind of prior. Unequal cell sizes on their own are not.

## Mixture curation: set floors in rows and ratios within cells

The data-mixing literature carries over to a 3,000-row LoRA run less well than its headlines suggest. DoReMi, Data
Mixing Laws and RegMix show that mixture weights are a first-order lever, but they need proxy runs over billions of
tokens. RegMix fit 512 proxy models ([RegMix](https://arxiv.org/abs/2407.01492);
[DoReMi](https://arxiv.org/abs/2305.10429)). The findings that do carry over point one way:

- **Absolute counts matter more than ratios.** Dong et al. found the mixing ratio "insignificant" for most abilities
  once each skill's absolute amount was fixed. Mixing related skills helps at low data and conflicts only at full
  scale ([Dong et al.](https://arxiv.org/html/2310.05492v4)).
- **Small doses already teach a format.** Adding as little as **5%** few-shot templates "can dramatically improve"
  zero-shot performance ([FLAN Collection](https://arxiv.org/html/2301.13688v2)).
- **Neither natural nor uniform shares are best.** T5's best simple rule sat between the two: temperature **T=2**
  scored 81.90 on GLUE against 76.13 for equal mixing ([T5](https://arxiv.org/pdf/1910.10683)).
- **Anchor dynamic reweighting near the existing mix.** DynamixSFT's bandit gained +1.5–2.2% relative over
  proportional mixing. Started from uniform, it did worse than proportional (25.91 vs 26.81 at 1B)
  ([DynamixSFT](https://arxiv.org/html/2508.12116v1)).
- **Seed noise is as large as many mixture effects.** In Tulu 3 the spread was 59.8–60.1 at 8B and 70.0–72.6 at 70B
  ([Tulu 3](https://arxiv.org/html/2411.15124v5)).

The project's evidence agrees on absolute counts and adds a twist the literature does not cover: here an arm's share
is also a label prior. Holding the 790 flip rows fixed while their share fell did no harm. What hurt were the changes
that moved the same-domain departure ratio:

- the −350 trims to self, noflip and neighbor;
- the 188 same-domain distinguished rows.

Follows arms answered with `flips` or `distinguished` went from **1.7% (gen1, full prompt) to 5.8% (gen1-min) to 8.3%
(gen2)**. The losses are concentrated where the case should simply be followed. In gen2's 29 revised errors, the model
called 14 of the cells `distinguished` and 14 `flips`. The data effect was **revised −15.8 [−28.4, −5.6]** and **self
−4.1 [−7.8, −1.2]** ([M41](../measurements/M41-gen1min-prompt-ablation.md)). M40's untested hypothesis is that
distinguished rows taught gen2 to treat a weighing that does not match the live facts as a decisive difference
([M40](../measurements/M40-gen2-sft.md)). The trims also broke contrasts. Only **328 of 385** same_domain_flip X1s kept
a follows sibling, while transfer_flip/transfer stayed fully paired (214 of 214). Those contrast pairs are the cleanest
teaching signal an analogical skill gets. Finally, FLAN's input-inversion result warns against judging an arm by its
own validation score. At 30% of the mix it was "not beneficial for Held-In" but carried held-out MMLU (50.3 vs 41.7
without it) ([FLAN Collection](https://arxiv.org/html/2301.13688v2)). Here the matching evidence is the untrained arms:
flip_neighbor, xd_neighbor and revised are the measure of whether a mix generalizes.

A curation procedure follows from this, and none of its steps needs Peter's time:

1. **Give every arm a floor in rows.** A few hundred rows for any arm the model must learn as a distinct reading. This
   is inferred from FLAN's 5% and Dong's amount-over-ratio; no source validates a number.
2. **Choose the within-cell label ratios on purpose**, cell = same-domain vs cross-domain served case × gold relation.
   Publish them next to the pie charts.
3. **Keep contrast pairs intact when trimming.** Never trim an X1's only follows sibling.
4. **Cap the saturated easy arms rather than gutting them.**
5. **Judge each mix on the untrained arms and the δ-NLI suite as well as the trained ones.**

The Data Explorer should show the cell table above beside the pie. As drawn, the pie invites exactly the misreading
this report started from.

**Options:**

| Option | What changes | Recommended? |
|---|---|---|
| A | Keep gen2 as is | No |
| B | Restore the 350 trimmed follows rows to gen2; keep distinguished. Same-domain departure share falls back toward ~40% | **Yes** |
| C | gen2 without distinguished / hardneg / lookalike (EXPERIMENT-PLAN's planned run (b)) | Alternative |
| D | Temperature-smoothed shares (∝ n^(1/2)) with row floors | Later |

B is recommended because it separates the two live hypotheses. If revised and self recover under B, the departure
*ratio* is the cause, and the distinguished rows can stay; they are the planned fix for δ-NLI rigidity (R103). If they
do not recover, the distinguished *content* is the cause, and C becomes the test. Cost: one SFT run (~5–6 h), read
per relationship with paired X1 bootstrap. Before spending GPU time, a free step is to read gen2's 29 revised errors
item by item; that tests M40's hypothesis directly. A second free step is to save the ad hoc conditional-balance
query as a measurement.

## Validation loss chose one epoch; paired accuracy says the second one taught flips

The one-epoch rule came from [M16](../measurements/M16-sft-run-gen1.md). Over gen1's second epoch, validation loss
moved from **0.4175 to 0.4134**, against a train-loss drop of 0.05 and a visible step at the epoch boundary. Peter
read that as refitting and fixed one epoch on 2026-11-14. The literature treats this pattern as expected, not as
evidence of overfitting:

- **LIMA:** held-out perplexity rose while generation quality improved ([LIMA](https://arxiv.org/html/2305.11206)).
- **Kopiczko et al.:** an "overfitting paradox" in long-CoT SFT. Validation loss rises while accuracy improves. At a
  fixed update budget, 16 epochs on 3.2k rows beat 1 epoch on 51.2k (Olmo3-7B GPQA **34.0 vs 11.5**)
  ([Kopiczko et al. 2026](https://arxiv.org/html/2602.11149)).
- **Ren et al.:** 2.5k rows × 8 epochs beat 20k rows × 1 epoch (AIME24 61.7 vs 48.0). The effect also held on
  Granite-4.1-8B. "Under-optimization may be a more prevalent risk than over-optimization in this regime"
  ([Ren et al. 2026](https://arxiv.org/html/2604.06628)).
- **LoRA in particular is slow.** Rank-16 LoRA needed **~4 epochs** to peak where full fine-tuning peaked at 2 (code:
  .197 / .275 / .358 at 1 / 2 / 4 epochs) ([Biderman et al. 2024](https://arxiv.org/html/2405.09673)).
- **Choose checkpoints by task metrics, not loss.** One 2026 study puts the gain from task-metric selection at
  0.71–0.85 pp over NLL selection. Its gain over keeping the final checkpoint was statistically unresolved
  ([Chang et al.](https://arxiv.org/abs/2609.36569)).
- Recipes that are defaults rather than measured optima: Llama 2-Chat's 2 epochs [UNVERIFIED, recalled, not
  re-fetched] ([Llama 2](https://arxiv.org/abs/2307.09288)) and TRL's default of 3 ([TRL
  docs](https://huggingface.co/docs/trl/sft_trainer)).

The project's paired evidence matches the literature. In [M31](../measurements/M31-rl-pilots-fullval.md), ckpt-300
(≈ end of epoch 1) against final, paired by X1:

| Arm | Change from epoch 2 |
|---|---|
| Flip arms pooled | **+5.9 [+3.2, +8.7]** |
| same_domain_flip | +5.8 [+2.0, +10.4] |
| flip_neighbor (never trained) | **+11.3 [+5.6, +17.5]** |
| transfer_flip | +1.1 [−7.4, +7.8] |
| Follows arms | −0.3 [−1.6, +1.0] |

O42 summarizes it: SFT learns to follow a case fast and to reject a flipped one slowly
([O42](../docs/OBSERVATIONS.md)). That is the minority-pattern dynamic Tu et al. describe. Average accuracy saturates
around epoch 3, while accuracy on counterexamples keeps rising until about **epoch 10** ([Tu et al.
2020](https://arxiv.org/abs/2007.06778)).

Two things stop this from settling the question.

**The comparison is confounded twice.** ckpt-300 sat mid-schedule at about half the peak learning rate, and a run that
decays to zero within one epoch might close the gap. gen1-min is such a run, and it matches gen1-final on
same_domain_flip (94.1 vs 94.5) and transfer_flip (77.9 vs 78.5). It falls short on flip_neighbor (**76.6 vs 89.6**),
but gen1-min also changed the prompt.

**There are real costs to weigh.**

- *RL headroom.* Only **17.7%** of the final adapter's GRPO groups are mixed, against 35.6% at ckpt-100
  ([M21](../measurements/M21-rl-headroom.md)).
- *Rule rigidity.* δ-NLI rigidity is worst at the final checkpoint: −4.8 there, against −3.3 at ckpt-300
  ([M32](../measurements/M32-analogy-adjacent-suite.md)).
- *Not forgetting.* That is not a strong argument at rank 16. Biderman's r=16 retention was nearly flat to epoch 8
  (code-IFT .653 → .646).

Learning rate and epochs trade off. gen2 ran **379 steps** at lr 1e-4 and effective batch 8, the bottom of the LoRA
range Biderman recommends sweeping (up to 5e-4). In M19's one-epoch proxy, val loss fell steadily up to lr 4e-4
([M19](../measurements/M19-sft-autoresearch.md)). Kopiczko also shows that part of a multi-epoch gain can be
*termination*. GPQA accuracy conditioned on finishing was roughly flat (43.0 / 45.7 / 40.6 at 1 / 4 / 16 epochs).
Any epoch comparison should therefore report accuracy on parsed replies separately.

**Options:**

| Option | What changes | Recommended? |
|---|---|---|
| A | Keep one epoch | No |
| B | Two epochs, each with its own decay | **Yes** |
| C | One epoch at a higher learning rate (2e-4 to 4e-4) | Alternative |
| D | Pick the checkpoint by per-relationship task accuracy from 50-step saves | Applies to any option |

B is recommended. The cheapest settling test uses the WSD branch machinery: run gen2's rows in the stable phase into
a second epoch, and branch a 10% cooldown at the end of each epoch. One run then gives decayed epoch-1 and epoch-2
adapters. Score both on full val per relationship (paired X1 bootstrap, parsed-only accuracy alongside), δ-NLI and
the fraction of mixed GRPO groups. Adopt epoch 2 if the flip and held-out arm gains survive and δ-NLI and RL headroom
do not get worse.

## Every gen2 row is task data; the regressions are behavioural

No general or replay rows were in gen1, gen1-min or gen2. Even gen2's 429 no-case rows are task scenarios
([M30](../measurements/M30-sft-gen1-mix-inventory.md), [M40](../measurements/M40-gen2-sft.md)). Side effects were
measured only on gen1 checkpoints. Headline instruction following, math and tool calling stayed within 1.4 points
(IFEval 85.8 → 84.6, GSM8K 93.2 → 92.2). The losses are behavioural ([M29](../measurements/M29-capability-suite.md),
[M32](../measurements/M32-analogy-adjacent-suite.md)):

- **δ-NLI −4.8 (z −4.35).** It is mostly rigid-rule errors, 56 vs 25 ([O35](../docs/OBSERVATIONS.md)).
- **BBQ ambiguous 93.2 → 81.6.** The model commits under ambiguity and drops the answer line
  ([O36](../docs/OBSERVATIONS.md)).
- **MuSR murder mysteries.** It gives reasons in 56.0% of replies, against 72.8% for base.
- **Answered-item accuracy.** On items both models answered, MMLU-Pro fell 78.7 → 75.6 and CaseHOLD 76.4 → 73.2.

The literature predicts this profile:

- *Damage lands on behaviour.* Benign fine-tuning raised Llama-2-7b-Chat's harmfulness from 0.3% to 16.1% on Alpaca
  ([Qi et al.](https://arxiv.org/html/2310.03693)). Data far from the pretraining distribution forgets most
  ([Bethune et al.](https://arxiv.org/abs/2502.06042v2)).
- *Narrow data can generalize a disposition.* In the clearest case, emergent misalignment, a training-time trigger kept
  the behaviour below 0.1% on inputs without it ([Betley et al.](https://arxiv.org/html/2502.17424v7)). The served
  case and equities are such a trigger, but only if training contains inputs without them.
- *A small replay share protects.*
  - **1%** pretraining data injection shields against forgetting, with little effect on target loss
    ([Bethune et al.](https://arxiv.org/abs/2502.06042v2)).
  - Code Llama-Instruct rehearsed **6% code + 2% general NL** ([Code Llama](https://arxiv.org/html/2308.12950)).
  - **5%** interleaved general data cut emergent misalignment from 25.29% to 2.33% (Legal) without hurting in-domain
    learning (Code 52.80 vs 51.60) ([Kaczer et al.](https://arxiv.org/html/2508.06249)).
- *What is replayed matters as much as how much.* On-policy data beats off-policy. Regenerating it each epoch
  "substantially" reduces forgetting ([Chen et al.](https://arxiv.org/html/2510.18874v2)). Self-distilled targets kept
  a 66.73 AlpacaEval win rate after GSM8K tuning, against 23.38 for vanilla tuning ([SDFT](https://arxiv.org/html/2402.13669v2)).
- *Generic replay alone plateaus.* Generic safety mixing levelled off near 20% harmful however much was added
  ([Qi et al.](https://arxiv.org/html/2310.03693)).

Two project facts cut against simply adding replay. First, the side-effect evidence points at *mixture content* as
much as at missing general data. R105 found that 39.7% of same-domain flip targets argue that a flip condition holds
from the absence of a fact, a plausible mechanism for the δ-NLI rigidity. Hand-up golds are 30 of 2,210, which fits
committing under ambiguity ([R105](../docs/RISK-REGISTER.md), [M30](../measurements/M30-sft-gen1-mix-inventory.md)).
gen2's distinguished rows target the first cause, but **nobody has run δ-NLI or BBQ on gen2**. Second, O47 shows the
model needs rows for every prompt shape it will meet: gen1-min wrote no parseable record without a case (243 of 244).
Replay rows without a case block teach the boundary "case present → YAML; absent → normal answer". They must not teach
"irrelevant case → drop the format". Replay drawn heavily from ambiguous items also becomes a shortcut cue if every
row ends in "cannot determine", so it needs unambiguous controls.

**Options:**

| Option | General replay | Recommended? |
|---|---|---|
| A | 0% (status quo) | No |
| B | 5% (150 rows) | Alternative |
| C | 10% (300 rows): base Granite answers general prompts in its own style, added as extra steps without replacing task rows | **Yes** |
| D | 20% (600 rows) | No |

C's 300 rows would come from non-test sources weighted toward the regressed behaviours (ambiguity and abstention,
abductive inference, long narrative deduction, format-constrained instruction following, and decision-flavoured
questions with no case block). The evidence does not support anything near 1:1. Two free or near-free steps come
before any run:

1. Run the M29/M32 suites on gen2. They have never been run on it, and gen2 may already have reduced the δ-NLI
   rigidity.
2. Sweep the adapter scale s ∈ {0.5, 0.7, 0.85, 1.0} at inference. This is WiSE-FT for a LoRA, and weight averaging
   toward base gives one of the best forgetting trade-offs measured ([Lin et al.](https://arxiv.org/abs/2309.06256v4)).

If the regressions persist, the settling test is one SFT run, gen2 + 300 replay rows against gen2. Read it per
relationship, plus δ-NLI, BBQ-ambiguous, MuSR and IFEval.

## Four decisions and the cheapest test for each

| Decision (Peter's) | Recommended option | Free step first | Cheapest settling run |
|---|---|---|---|
| Flip shares (16.7% / 9.3%) | Leave the counts; publish cell ratios; work on cross-domain option mapping, not transfer_flip volume | Label-by-feature cross-tab on train rows; save the ad hoc query as an M-entry | None needed for the prior question. For signal: a run with transfer_flip upsampled ×1.5, only if option-mapping fixes fail |
| Mixture | B: restore the 350 trimmed follows rows, keep distinguished | Item read of gen2's 29 revised errors | One ~5–6 h SFT run, paired per relationship |
| Epochs | Two epochs, each decayed; select on task accuracy | Per-arm accuracy on gen2's existing branch checkpoints (266 / 193) | One WSD run into epoch 2 with a cooldown branch per epoch |
| General replay | 10% base-Granite self-replay, as added steps | M29/M32 on gen2; adapter-scale sweep | gen2 + 300 replay vs gen2 |

All of these run on one seed, with 61 val X1s and k = 4. Two draws of the same gen1-min requests differed on 77 of 848
choices, which the bootstrap intervals do not include ([M41](../measurements/M41-gen1min-prompt-ablation.md)). An
effect smaller than about 3 points on a single arm needs a second seed before it decides anything.

## Conclusion

The mixture question looked like a question about pie slices. The evidence turns it into a question about two things
each slice controls separately: how much signal an arm gets (absolute rows) and what prior it implies (the label ratio
within whatever cell the model can see). Signal held steady through gen2's dilution. The prior moved, and it moved
where nobody was looking: in the same-domain departure ratio, not in the same-domain vs cross-domain flip gap. That
suggests the Data Explorer's mixture view should be redrawn as cells (same-domain vs cross-domain served case × gold
relation) with the cue audits beside them. Every future mix argument will otherwise start from the misleading
picture.

The epoch and replay questions share a structure. In both, the project decided on the cheapest available signal (loss
for epochs; headline benchmarks for forgetting), and in both the literature says that signal hides the effect that
matters (minority-pattern accuracy; behaviour under ambiguity). The unifying move is to decide on per-relationship
task accuracy and the behavioural side-effect suite. That also makes RL headroom a first-class SFT metric, since every
extra unit of SFT sharpness is paid for in GRPO groups that no longer disagree.
