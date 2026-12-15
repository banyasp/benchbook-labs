# Judge the second epoch after RL

*Research report, 2026-12-13. Inputs: the three notes in `research_notes/SFT epochs before RL/`, the earlier report
`reports/SFT data mixture and epochs.md` and its notes, and the project measurements linked inline (relative links
from this file). Numbers from `results/sft/run-gen3/log_history.json` were read by Claude on 2026-12-13 with an unsaved
one-line query. Under the measurements rule they belong in an `M<nn>` entry (most naturally an addendum to M50)
before anyone cites them outside this report.*

*[Note 2026-12-15 5:14 PM ET (M71): the mixed-group percentages in this report (35.6%, 24.5%, 18.7%) are M21's plug-in estimates, which read about two thirds of the true share (beta-binomial check on the GRPO pilots' real groups). The ordering across checkpoints is unaffected by that test; the levels are low.]*

**Raise the two-epoch run from "low" to "next once the RL design is fixed", but do not run it as the standalone SFT
comparison now in the queue.** Scored on SFT alone, a second epoch has little left to offer the current recipe. A
one-epoch run that decays to zero already matches gen1's two-epoch adapter within about a point on same_domain_flip
and transfer_flip. The only sizeable remaining gap is flip_neighbor: **83.9 for gen3 against 89.6 for gen1-final**,
and that comparison is confounded with a prompt change. Scored on what RL can do afterwards, the question is open and
worth answering. The literature puts the post-RL optimum at about two epochs of repetition, and it finds that post-SFT
accuracy is a weak predictor of post-RL accuracy (R² = 0.43). The cost the project fears is real, but smaller than the
headline figure suggests. Of the fall in mixed GRPO groups from **35.6% to 18.7%**, most happens inside epoch 1:
epoch 2 accounts for **24.5% → 18.7%**. Most of the groups it removes are ones the model already gets right every
time. That cost matters here because the RL pool is small and finite: gen3 reserves 887 rows for RL. The recommended
run is therefore two epochs over the SFT-side rows only, with a decayed adapter at each epoch end, so the RL pool stays
unseen. Both adapters then go through a pre-RL scorecard and, ideally, a short matched GRPO run each. Whether epoch 2
is worth having also depends on where RL is aimed. If GRPO is confined to distinguished cells, as the experiment plan
proposes, epoch 2's flip gains carry straight into the final model and its headroom cost lands mostly on arms RL will
not train.

## One decayed epoch already captures most of epoch 2's flip gain

The case for a second epoch came from [M31](../measurements/M31-rl-pilots-fullval.md). Paired by X1, gen1's final
adapter beat its own checkpoint-300 (about the end of epoch 1) by **+5.9 [+3.2, +8.7] points on the flip arms
pooled**. That includes **+11.3 [+5.6, +17.5] on flip_neighbor**, an arm gen1 never trained on, so the gain is not just
refitting of training rows. Follows arms moved −0.3. M31 itself flagged the confound: checkpoint-300 sat mid-schedule at
about half the peak learning rate, so it understates what a one-epoch run that decays to zero would reach. Since then
three such runs exist (gen1-min, gen2, gen3). On two of the three flip arms they close the gap
([M41](../measurements/M41-gen1min-prompt-ablation.md), [M50](../measurements/M50-gen3-distinguished-copy.md)):

| Arm (val, choice %) | gen1 ckpt-300 (mid-schedule) | gen1 final (2 epochs) | gen1-min (1 epoch, decayed) | gen2 (1 epoch) | gen3 (1 epoch) |
|---|---|---|---|---|---|
| same_domain_flip | 89.5 | **94.5** | 94.1 | 95.6 | 93.4 |
| transfer_flip | 79.0 | **78.5** | 77.9 | 80.2 | 77.3 |
| flip_neighbor (never trained) | 79.6 | **89.6** | 76.6 | 84.9 | 83.9 |

The flip_neighbor gap is the only open item, and it cannot be read cleanly. gen1 used the full method prompt; the three
one-epoch runs use the one-line v4min prompt. M41 found that the one-line prompt costs flip_neighbor −13.0 through
cross-domain option mapping. A second epoch might buy back some of the 5.7 points between gen3 and gen1-final, or none
of them.

The literature on epochs for SFT alone leans toward more than one pass for this regime, but only moderately. Rank-16
LoRA learns slowly: on code it went **.197 / .275 / .358** at 1 / 2 / 4 epochs, where full fine-tuning peaked at 2
([Biderman et al. 2024](https://arxiv.org/html/2405.09673)). At a fixed budget, "one epoch on unique examples typically
underperforms half the examples over two epochs", after SFT and after SFT+RL
([Quagmires](https://arxiv.org/abs/2510.01624)). In reasoning SFT, "under-optimization may be a more prevalent risk
than over-optimization" ([Ren et al. 2026](https://arxiv.org/html/2604.06628)). gen3's own curves say it is nowhere
near memorization. Validation loss was still falling at the last checkpoint (0.4345 at step 250, 0.4305 at 350, 0.4282
at 369). Train loss near the end (about 0.45) sat no lower than validation loss, and validation token accuracy was
0.871 (Claude-read from `results/sft/run-gen3/log_history.json`). Kopiczko et al. tie gains plateauing to training
token accuracy reaching about 98-100%, which took 16-32 epochs in their runs
([Kopiczko et al. 2026](https://arxiv.org/html/2602.11149)).

Two features of this dataset decide where a second epoch's gradient goes. First, the W and V prose was written by base
Granite after a gold prefill, so it is low-perplexity for the model. Self-generated targets move a model little: on
Llama 3 8B MBPP, ground-truth targets cost −34.71% on non-target tasks against +3.09% for self-output targets
([Wu et al.](https://arxiv.org/html/2501.14315v7)). Epoch 2's learning would therefore land mostly on the Luna- and
code-written tokens: the enumerations, the maps and the choice / relation / via fields. That is where flip learning
lives, and also where scenario-specific content can be memorized. Fitting content the model did not already know cost
about **15 points** of held-out accuracy in Kaplan et al.
([Kaplan et al. 2026](https://arxiv.org/html/2604.15574v3)). Second, the minority relationships behave like
"contested" examples: the same kind of input usually maps to follows and sometimes to a departure. Under low-rank LoRA,
contested examples showed rising loss during training ("unlearning"), a pattern largely absent under full fine-tuning
([Steele, ACL SRW 2026](https://aclanthology.org/2026.acl-srw.11.pdf)). That result comes from classification models of
3B or less, so it is only a warning. It does make per-relationship validation loss a cheap thing to log in any
two-epoch run.

## Each unit of SFT sharpness is paid for in GRPO groups

GRPO learns only from groups whose rewards differ. With a binary reward and a per-prompt success rate p, a group of 8 is
mixed with probability 1 − p⁸ − (1 − p)⁸: about **0.99 at p = 0.5, 0.83 at 0.8, 0.57 at 0.9 and 0.34 at 0.95**. The
expected within-group advantage variance is p(1 − p)(g − 1)/g
([Aphale & Liu 2026](https://arxiv.org/abs/2606.18487)). The project's RL reward is the binary `outcome` preset
(choice, relation and via all right), so this arithmetic applies directly
([EXPERIMENT-PLAN §5](../docs/EXPERIMENT-PLAN-2026-12-11.md)). The literature adds two mechanisms that make an
over-sharpened start worse than its accuracy suggests. In a simplified bandit, GRPO with a KL penalty converges to the
initial policy's distribution over good answers, renormalised: "the diversity of the converged policy cannot exceed
the initial diversity" ([Dang et al. 2025](https://arxiv.org/html/2504.10478v4)). The project's KL term points at the
SFT checkpoint with β = 0.04, which is near the top of published practice. Tulu 3 used 0.05, DeepSeek-R1 used 0.001
with a reference reset every 400 steps, and Skywork-OR1 dropped KL after finding it "hinders performance gains"
([Tulu 3](https://arxiv.org/html/2411.15124), [DeepSeek-R1](https://arxiv.org/html/2501.12948),
[Skywork-OR1](https://arxiv.org/html/2505.22312)). In code models, deeper SFT raised pre-RL pass@1 but cut peak
post-GRPO pass@10 from **0.806 to 0.481**. Pre-RL entropy predicted the GRPO outcome (ρ = +0.69), and a KL penalty did
not rescue the collapsed checkpoint ([Aphale & Liu 2026](https://arxiv.org/abs/2606.18487)).

The project's measurements show the trade, and they also show where it sits
([M21](../measurements/M21-rl-headroom.md), Part B, the same 177 cells for every checkpoint, k = 4, T = 1.0):

| gen1 checkpoint | Choice right (gen1 arms) | Cells all right | P(mixed group of 8) | In-domain flip right |
|---|---|---|---|---|
| base | 51.7 | 35.6 | 28.5 | 5.3 |
| ckpt-100 (0.36 epoch) | 78.2 | 56.5 | **35.6** | 72.0 |
| ckpt-200 | 84.0 | 67.2 | 27.0 | 84.1 |
| ckpt-300 (≈ end of epoch 1) | 87.0 | 70.1 | 24.5 | 84.8 |
| final (2 epochs) | 88.6 | 76.8 | **18.7** | 93.2 |

Three readings follow. First, the **35.6% → 17.7% contrast spans the whole run**. About two-thirds of the fall happens
before the end of epoch 1, and on the full val cells checkpoint-300 and the final adapter differ by only 21.1 vs 17.7.
Second, the groups that disappear are mostly *all-right* groups: 76.8% of cells were all right at the final adapter.
Under the uniform-p arithmetic, 18.7% mixed matches p ≈ 0.97, the saturated end. That is the opposite of Aphale &
Liu's failure, where success falls below p\*(8) = 0.083 and groups are all wrong. Losing an all-right group costs RL
nothing it could have used, except to protect what is already learned. Third, the loss still matters here for a
reason the literature does not face: **the RL pool is small and fixed**. gen3 reserves 887 "second" rows as the RL
side ([M50](../measurements/M50-gen3-distinguished-copy.md)). At the val mixed fractions above, that is roughly 316
informative prompts at checkpoint-100, 217 at checkpoint-300 and 166 at the final adapter. These are illustrative only:
the fractions come from val cells, and M21 notes that seen training prompts give fewer mixed groups. The pilot that
started from the final adapter saw about 20 informative prompts and came out null
([M31](../measurements/M31-rl-pilots-fullval.md)).

The side-effect evidence points the same way but is weaker. δ-NLI rigidity was −3.3 at checkpoint-300 and −4.8 at the
final adapter ([M32](../measurements/M32-analogy-adjacent-suite.md)), a 1.4-point difference in accuracy whose
uncertainty was not computed. RL from checkpoint-100 repaired δ-NLI to −0.9, while RL from the final adapter left it at
−4.2. That fits the claim that a less-sharpened start keeps more plasticity, but the two RL runs also differ in length
(24 vs 14 steps), so it is a hint, not a finding.

## The literature puts the post-RL optimum near two epochs

The strongest evidence is Meta's Quagmires study: more than 1M GPU-hours of SFT-then-GRPO on 4-12B models. "The best
post-RL model is typically not the one with the best post-SFT performance". Post-SFT pass@1 explained only **43%** of
the variance in post-RL outcome. On Mistral-NeMo-12B, SFT scores kept rising to 4 epochs while post-RL performance
**saturated after 2**; on Qwen3-4B-base, post-RL performance fell with more SFT. On Llama3-8B, heavily repeated data
gave +8.75% after SFT but −1.43% in RL gains ([Quagmires](https://arxiv.org/html/2510.01624v1)). EvoLM found the same
shape on a 1B model. Out-of-domain accuracy peaked at **2-4 SFT epochs**, and "the marginal gains from downstream RL
finetuning shrink on over-trained SFT models" ([EvoLM](https://arxiv.org/html/2506.16029v2)). Under-training is also
penalised. Switching Qwen2.5-7B to RL while SFT validation loss was still falling gave a post-RL ceiling of
**81.1**. Training on into the "stable" phase, where validation loss is within 2% of its minimum, gave **85.7**. Small
or easy datasets peaked at mild overfit, 2-10% above the minimum. Only severe overfit (≥ 10% above) produced "a collapse
in RL plasticity" ([Expert-trajectory study](https://arxiv.org/html/2512.11470v1)).

Placed on that scale, the project has never come near the harmful regime. gen1's second epoch moved validation loss
from **0.4175 to 0.4134**: still falling, not rising ([M16](../measurements/M16-sft-run-gen1.md)). gen3 ended epoch 1
with validation loss at its lowest point so far. By the expert-trajectory phases, one epoch ends at the boundary
between adaptive and stable, and a second epoch would most likely sit in the stable phase that paper found best for
RL. The harm cases in the literature involve 4-16 epochs, entropy collapse, or validation loss well above its minimum.
Two caveats keep this from being a green light. Every one of these ablations is full fine-tuning on 10⁴-10⁶ math or
code rows with binary rewards; none is LoRA on a few thousand structured targets. And validation loss is a weak
monitor for long structured outputs, because format tokens dominate it. The project's own epoch-2 flip gain was
invisible in loss.

The literature is equally clear that neither extreme is the answer. A tool-reasoning recipe found that its epoch-1 and
epoch-16 checkpoints **both collapsed during RL** and chose the start by pass@k and rollout length, "instead of
training loss" ([Cheng et al. 2026](https://arxiv.org/html/2605.06326)). Llama-Nemotron started RL from an earlier
checkpoint than its best-scoring SFT one ([Llama-Nemotron](https://arxiv.org/html/2505.00949)). Dang et al. found that
an early peak-pass@4 checkpoint "scales better than the final checkpoint" under GRPO, but is subpar compared with
averaging the two (WiSE-FT, δ = 0.5), which reached higher pass@1 with less data
([Dang et al. 2025](https://arxiv.org/html/2504.10478v4)). The counter-example is large, diverse data. On AceReason's
36K-2.2M rows, SFT kept improving to epoch 5 and the stronger SFT start stayed ahead after RL, though the gap shrank from
6.6 to 1.6 points ([AceReason-Nemotron 1.1](https://arxiv.org/html/2506.13284v1)). With about 3,000 rows, the project
sits on the repetition side of that divide, where Quagmires saw RL gains stop at about two passes.

## Pick the RL start on a scorecard, not on loss or pass@1

The published predictors of post-RL outcome rank clearly. Held-out generalization loss reached Spearman **0.94 / 0.90**
(Llama3 / Mistral) and pass@64 reached **0.95 / 0.92**, against **0.75 / 0.78** for post-SFT pass@1. At checkpoint
level, pass@64 reached R² **0.92 / 0.98** against 0.58 / 0.73 for pass@1. Quagmires' procedure is to veto checkpoints
that are worse on both loss and accuracy, then rank the rest by pass@large-k
([Quagmires](https://arxiv.org/html/2510.01624v1)). Minimum SFT validation loss correlated r = −0.90 and −0.98 with the
post-RL ceiling across data configurations ([Expert-trajectory study](https://arxiv.org/html/2512.11470v1)). Pre-RL
entropy gave ρ = +0.69 ([Aphale & Liu 2026](https://arxiv.org/abs/2606.18487)). None of these was validated for LoRA,
for judge-scored structured replies, or for the share of mixed groups as a selection metric. That last one is used only
as an online filter, for example TRL's logged `frac_reward_zero_std`
([TRL docs](https://huggingface.co/docs/trl/main/en/grpo_trainer)). Adapted to this pipeline, the scorecard below needs
no RL run. Every checkpoint is already saved at 50-step intervals.

| Check (per candidate checkpoint) | How | Use |
|---|---|---|
| Format gate | parse rate of verdicts at the RL sampling settings (top_p 1.0) | hard gate |
| Per-relationship choice accuracy | full val, paired X1 bootstrap; parsed-only accuracy alongside | flip arms and untrained arms (flip_neighbor, xd_neighbor, revised) matter most |
| RL signal on the RL pool | k = 8 on the RL-side prompts under the `outcome` reward; mixed share, **and** the all-wrong share split out | number of informative prompts; a rising all-wrong share is the dangerous collapse |
| Decision-field diversity | pass@8 and entropy over the choice / relation tokens, not the whole YAML | whole-reply entropy is dominated by boilerplate |
| Validation loss | per relationship as well as pooled | veto only: drop anything more than about 2% above the run's minimum, or with rising minority-relationship loss |
| Side effects | δ-NLI rigid-rule rate (the SFT-MIX-REVIEW bar is below 15%) | tie-breaker |

The decision rule follows the literature's shape. Among checkpoints within about two points of the best on pooled flip
arms, start RL from the one with the most informative RL-pool prompts. On a tie, take the earlier one. The KL
reference should be the same checkpoint as the start. Pointing KL at a sharper checkpoint than the start would pull
the policy toward the collapsed distribution. Three free variants deserve a place in the comparison. The first is an
average of the epoch-1 and epoch-2 adapters, done on the merged deltas B·A rather than on A and B separately. The second
is the inference-time adapter-scale sweep already proposed in the earlier report. The third is a higher rollout
temperature for a sharp checkpoint. AceReason found temperature-adjusted entropy of about 0.3 worked best: AIME24
67.6 at T = 0.85 against 64.6 at T = 0.6 ([AceReason-Nemotron 1.1](https://arxiv.org/html/2506.13284v1)). Dang et al.
add that temperature alone does not restore lost pass@k.

Three practical constraints shape the two-epoch run itself. First, **train epoch 2 on the SFT-side rows only** (gen3's
2,059 "first" rows). A second pass over the 887 RL-side rows would make the RL pool a set of prompts the model has
seen twice, and M21 already shows that seen prompts give fewer mixed groups. gen3's checkpoint-258 is the stable-phase
save at that boundary, but it is undecayed, so the epoch-1 comparator needs a short cooldown branch from it. Second,
budget about **6 hours** for roughly 516 steps, scaled from gen3's 4 h 17 min for 369 steps, plus about 3.7 hours of val
evaluation per adapter (gen3's took 03:24-07:07 ET) and a k = 8 headroom pass. Third, the noise floor is the earlier report's: 61 val X1s, k = 4, and 77 of
848 choices changed between two draws of the same requests. An effect under about three points on one arm needs a
second seed before it decides anything.

## Conclusion

The epoch question looked like an SFT question. The evidence turns it into a question about the RL budget. Epoch 2 no
longer buys much SFT accuracy on the current recipe, and the literature says post-SFT accuracy is the wrong yardstick
anyway. What epoch 2 changes is how many of a fixed 887-row RL pool still carry gradient, and how tightly the KL
anchor holds the policy to its start. The project's own data softens the fear. Most of the lost headroom is lost inside
epoch 1, and most of the lost groups are already solved. So the headroom argument against epoch 2 is weaker than the
35.6% vs 17.7% comparison suggests, and the flip-gain argument for it is weaker than the +5.9 suggests. Only a
post-RL comparison can settle which effect wins.

That makes the scope of RL the variable that decides the priority. If RL is aimed at distinguished cells, where gen3's
strict score is 70.8% and headroom is plentiful, epoch 2's sharpening of the follow and flip arms costs RL little and
its flip gains reach the final model directly. If RL is meant to move the flip arms, the earlier, less-sharpened start
is the safer bet. Fix the RL design first, then run two epochs over the SFT side with a decayed adapter at each epoch
end. That keeps the run cheap and makes it informative: the result picks the RL start checkpoint (decision D3) as well
as the epoch count.
