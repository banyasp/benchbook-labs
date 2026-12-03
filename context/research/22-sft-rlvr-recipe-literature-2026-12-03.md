# 22 · SFT → RLVR recipe: literature review (2026-12-03)

*Provenance: a web-research subagent (Claude Opus 5.5) wrote this on 2026-12-03, at Claude's request, for the GRPO
recipe. Claude kept its findings and condensed the wording.*

**How well each source was checked:**
- **Read in the primary source:**
  - ScaleRL
  - the LoRA Without Regret blog
  - the Olmo 3 OlmoRL section and its hyperparameter table
  - GDPO
  - the introductions of 2606.09932 and 2611.14912
  - the abstract of 2606.18487
  - the multiple-choice-distractor paper (2603.12826)
  - the TRL docs
  - the installed TRL 1.12.0, PEFT 0.20.0 and vLLM 0.27.1 code
- **Known only from search snippets:** marked "(snippet)".
- **Evidence type:** "peer" means a conference paper. "Preprint" means arXiv only.

The recipe drawn from this review is `docs/RL-RECIPE-2026-12-03.md`.

## 1. How much SFT before RL

- **Chu et al., "SFT Memorizes, RL Generalizes"** (2501.17161, ICML 2025, peer). Outcome-reward RL generalizes
  across rule and visual variants, while SFT memorizes. The authors also say SFT is needed to stabilize the output
  format before RL. Their tasks are small-scale.
- **Jin et al.** (2509.12235, preprint).
  - Out-of-distribution performance peaks early in SFT and then declines.
  - RL recovers most of what late SFT lost, but only from a bounded range of SFT checkpoints, and it rarely beats the
    early-SFT peak.
- **Aphale & Liu** (2606.18487, ICML 2026 DL4C workshop). Qwen2.5-Coder-3B and DeepSeek-Coder-6.7B, three seeds each.
  - Deeper SFT raises pass@1 and lowers rollout entropy.
  - The checkpoint with the best pass@1 gave the **worst** post-GRPO result: peak pass@10 fell from 0.806 to 0.481.
  - Pre-RL entropy predicts the GRPO outcome (ρ = +0.69).
  - Mechanism: below a pass rate of about 0.083 at G = 8, groups are degenerate and give no gradient.
  - KL to the reference and label smoothing did not rescue a collapsed checkpoint.
- **Liu et al., "When RL Fails after SFT"** (2606.09932, preprint). SFT metrics such as loss and accuracy "measure
  imitation quality, not capacity for reward-driven improvement". Their fix, "Rejuvenation", moves the weights back
  toward the base model.
- **Counterpoint: AceReason-Nemotron 1.1** (2506.13284, ICLR 2026). A stronger SFT start still wins after RL, though
  the gap narrows. "Stronger" here means more and more diverse SFT prompts, not more epochs. Rule of thumb: tune the RL
  temperature so that temperature-adjusted entropy stays near 0.3.
- **Who should write the SFT targets.**
  - RL's Razor (2509.04259, ICLR 2026): forgetting tracks the forward KL from base to fine-tuned model; on-policy data
    forgets less.
  - Hou et al. (2611.14912, NeurIPS 2026): SFT on the RL-tuned model's own rollouts generalizes much better than SFT on
    teacher data.
  - SDFT (2402.13669, ACL 2024): targets rewritten by the model itself cause less shift and forgetting.
  - No head-to-head study compares base-rewritten and teacher targets before RL.

## 2. GRPO variants and hyperparameters

- **Dr. GRPO** (2503.20783, COLM 2025). No length normalization and no std normalization (the std term causes a
  difficulty bias). In TRL: `loss_type=dr_grpo`, `scale_rewards` none.
- **DAPO** (2503.14476). Clip-higher (ε 0.2 / ε_high 0.28), dynamic sampling, token-level loss, overlong masking. TRL's
  default `loss_type` is now `dapo`.
- **Olmo 3, OlmoRL** (2512.13961). Read from the PDF; the most transparent open recipe.
  - Objective: token-level loss, clip-higher 0.272, truncated importance sampling (cap 2), **no KL**. They report no
    over-optimization or instability from dropping it.
  - G = 8, temperature 1.0, constant LR **1e-6** (full fine-tuning).
  - 32-128 prompts per batch; 450 steps for 7B Instruct.
  - Offline filter: drop prompts the start model solves more than 62.5% of the time (8 samples).
  - Active sampling refills batches with groups whose advantage is non-zero.
- **ScaleRL** (2510.13786, ICLR 2026; more than 400k GPU-hours).
  - What raises the ceiling: the loss type (CISPO and GSPO beat DAPO), **FP32 LM-head logits** (asymptote 0.52 → 0.61
    on an 8B dense model), filtering out zero-variance groups and prompts with pass rate ≥ 0.9, and larger batches.
  - What mostly changes only speed: aggregation, normalization, curriculum, and G at a fixed budget.
  - No KL; group size 16; LR 5e-7.
  - Its scale is far beyond ours, so these are weak priors.
- **KL.** Dropped in DAPO, Dr. GRPO, Olmo 3 and ScaleRL; TRL now defaults to β = 0. ProRL (2505.24864) keeps KL and
  resets the reference periodically. The k3-in-loss estimator is biased (2512.21852, snippet). No ablation exists for
  small data with a judge-scored reward.
- **Entropy.** No bonus in DAPO, Olmo or ScaleRL.
  - Clip-Cov and KL-Cov (2505.22617) target the cause of entropy collapse instead.
  - TRL offers adaptive entropy control (`use_adaptive_entropy`).
  - Updating only the top 20% highest-entropy tokens (2506.01939, NeurIPS 2025) matched full updates at 8B and beat
    them at 14B and 32B.
- **Mismatch between vLLM and the trainer** (Yao et al., 2025). Their log-probs differ, so "on-policy" training is
  actually off-policy; truncated importance sampling fixes it.
  - TRL default: correction on, mode `sequence_mask`, cap 3.
  - **With vLLM 0.27.1, keep top_p = 1, top_k = 0, no structured decoding, and repetition_penalty = 1.**
- **pass@k narrowing.** Yue et al. (2504.13837, NeurIPS 2025): RL raises pass@1 and lowers pass@k at large k. ProRL
  disputes this. Negative-sample reinforcement (2506.01347) preserves pass@k.

## 3. LoRA for RL

- **Thinking Machines, "LoRA Without Regret"** (blog, 2025).
  - RL with LoRA matches full fine-tuning even at rank 1, because policy gradients carry about 1 bit per episode.
  - The best LR is about **10× the full-fine-tuning LR** (about 15× for runs under ~100 steps), roughly independent of
    rank at α = 32.
  - Use all layers, **MLP included**: attention-only LoRA underperformed.
- **TRL reproduction.** SmolLM3-3B GRPO with r = 1 at LR 1e-5 matched full fine-tuning at LR 1e-6. Recommended RL rank:
  1-32.
- **Counterpoint** (2611.27148, snippet): LoRA parity depends on the protocol. Collapse occurred with constant schedules
  at batch 64.
- **TRL gotchas, checked in the installed code.**
  - Passing a PeftModel together with `peft_config` raises an error.
  - Continuing the SFT PeftModel with β > 0 copies the adapter into a frozen "ref" adapter.
  - The alternative is to merge the SFT adapter into the base and train a new LoRA; the reference is then the merged
    SFT model.
  - vLLM weight sync merges and unmerges the adapter every step, which adds bf16 mismatch.
  - `cast_lm_head_to_fp32` requires untied embeddings. Granite's `tie_word_embeddings` is False, so it is allowed.

## 4. Reward design

- **GDPO** (2601.05242).
  - Summing rewards and then group-normalizing collapses distinct combinations of rewards into the same advantage.
    Normalizing each reward first (TRL `multi_objective_aggregation=normalize_then_sum`) helps.
  - Weights alone fail when one reward is much easier than another. **Gating the easy reward on the hard one** works
    better.
  - "GRPO without std" gave 0% correct format on 1.5B tool calling, a caution for Dr. GRPO with several rewards.
- **Partial credit.**
  - Helps when the signal is sparse, but is hackable. A naive partial reward did worse than binary on code
    (2601.03525, snippet).
  - Rubrics as Rewards (2507.17746, ICLR 2026): checklist rubrics scored by a judge beat Likert judges.
- **Judge hacking.** "One Token to Fool LLM-as-a-Judge" (2507.08794): an RLVR policy collapsed onto judge false
  positives. **Recall-only components are hacked by over-listing items, so use F1 or a precision penalty.**
- **Format.** Use validity as a gate, not a bonus (Med-RLVR, 2502.19655), and mask truncated replies.
- **Faithfulness.**
  - Outcome RL improves faithfulness of the reasoning only to a plateau (2505.05410).
  - Optimization pressure on the reasoning itself causes obfuscation (2503.11926).
  - Faithful GRPO (2604.08476, snippet): with task reward alone, inconsistency between reasoning and answer rose from
    7.4% to 26.1%. Their fix is a "reasoning entails the answer" reward on correct samples only.
  - ACRE (2510.10104, snippet): the answer must stay consistent when the options are shuffled.
  - **A multi-section YAML reply is exposed to the same drift: the verdict can drift away from the mapping and reasoning
    sections.**

## 5. Prompt selection

- **Pass-rate filtering is standard:** DAPO's dynamic sampling, Olmo 3 (drop pass rate > 0.625), ScaleRL (drop zero
  variance and historical pass rate ≥ 0.9).
  - At p = 0.9, a group of 8 is all-correct with probability 0.43.
  - **Audit the prompts that are wrong on all 8 samples** (answer-key errors, leaks) instead of training on them.
- **SFT and RL prompts overlapping** (Su et al., 2604.13515; preprint, Qwen3-8B, Lean; single runs per condition).
  - The less the GRPO prompts overlapped the SFT data, the better the result, monotonically.
  - At 0% overlap GRPO added +10.4 points; at **100% overlap it was "effectively redundant"**.
  - **Our gen1 RL pool overlaps SFT 100%.**
- **How many prompts.** 1-shot RLVR (2504.20571), Spurious Rewards (2506.10947, contested) and LIMR (2502.11886)
  suggest about 1-2k prompts is plenty. The risk is redundancy and memorization, not too little data.
- **Curriculum** mostly affects speed (ScaleRL). Low priority.

## 6. What to monitor

- Each reward component separately. Judge components rising while the deterministic accuracy stays flat signals
  hacking.
- Entropy, both level and slope.
- Response length.
- KL to SFT, even when β = 0.
- Clip fraction and the fraction masked by the importance-sampling correction.
- Share of zero-variance groups.
- On held-out scenarios: pass@1, maj@8, pass@8.
- The confusion matrix of relation labels and a histogram of chosen option positions.
- **Early stop** when held-out deterministic accuracy is flat for 2-3 evals, when judge scores rise without accuracy,
  or when entropy collapses while maj@8 falls.

## 7. Non-math RLVR

- **Multiple-choice shortcuts** (2603.12826).
  - Guessing and elimination produce spurious rewards: 0.241 with 2 options vs 0.095 with 10.
  - The model overfits to the training option count.
  - Fixes: shuffle option order, mix option counts, reward reasoning only on correct answers, check that the answer is
    stable under shuffling.
  - **2-option items pay a coin flip half the time.**
- **MoralReason** (2511.12271, AAAI): GRPO with a decision-plus-reasoning reward generalized out of distribution for
  some ethical framings.
- **Med-RLVR:** +8 points out of distribution; the policy hacked the reward by stating the answer in the reasoning.
- **General lesson:** keep the deterministic outcome reward dominant.

## Not verified

- Tulu 3's RLVR hyperparameters.
- Whether the 10× LR ratio was measured separately for RL.
- The full result tables of 2606.09932 and 2611.14912.
- Seeds and variance in 2604.13515.
- The figures known only from snippets.
- No study ablates KL against no KL with judge rewards at this scale.
