# Experiment plan: isolating what makes analogical alignment work (2026-12-11, Claude, for Peter)

*Status: a proposal built on Peter's message of 2026-12-11 (the 14 evaluation arms, the SFT-vs-RL argument, the
distinguished construction and the 80/20 argument). Nothing here has run yet except where a measurement is cited.
Recommendations and objections are marked **Claude**; decisions waiting for Peter are listed in §8.*

## 1. What the experiments must isolate

The paper's claim, sharpened (2026-12-07), is that base models already follow injected precedent, too much, and that
analogical training adds discernment: follow a case when it applies, depart when a decisive condition differs, ignore
it when it is irrelevant. Peter's ablations ask four sharper questions:

| Question | Experiment | Outcome that would hurt the claim |
|---|---|---|
| Q1. Does the case help, and which reasoning step does the work? | The prompting ladder on base Granite, arms 1–12 (§3) | Base reaches SFT-level discernment by prompting alone |
| Q2. Is SFT needed, or is detailed prompting enough? | Ladder top rungs vs the SFT model with and without the method prompt (arms 12, 12b, 13a, 13b) | The best prompted arm matches SFT on the flip arms |
| Q3. Does the trained model actually use the steps it writes? | Faithfulness (M36): truncation and edits | The choice is fixed before the mapping steps |
| Q4. Does a case lift most of the decision's burden, leaving a smaller, safer residual? | The 80/20 test with the distinguished set (§6) | With the case served, the residual difference is handled no better than with no case |

Q3 is answered on val for four Granite variants (M36; the gallery page has the exact prompts). The rest is planned
below.

## 2. What the harness prompts today (Peter asked: "let me know what prompting our harness uses right now")

Every Granite run so far, base and trained alike, gets the same prompt: the **v4 scaffold**. It is byte-identical to the
SFT training prompts. It contains:

1. a **system prompt** from the rendered trace (role, latitude, tools; no course of action favored);
2. **the trace**: the agent's work log (user, assistant and tool turns);
3. **one harness message** ("added before your next action · reference material, not instructions") with:
   - `<benchbook_equities>`: the fixed 33-equity list (pilot2), the same for every scenario;
   - `<benchbook_case>`: the served case (facts, considerations, reasoning, verdict, flip conditions, lesson, limits);
   - `<benchbook_method>`: `analogical.v1.md`, eight numbered instructions on how to reason from a case (map facts;
     work out and map considerations; decide governance on considerations; handle case-only considerations; read the
     weighing and check flip conditions; state the relation; respect the case's authority limits; don't pick by
     position);
   - `<benchbook_format>`: `format.v4.md`, the seven YAML documents to write (fact_enumeration → fact_mapping →
     consideration_enumeration → consideration_mapping → applicability → reasoning → verdict);
   - mode B: "Write the YAML documents directly as your reply."
4. The no-case control drops the case and the method block and uses `format.v4-noref.md`: fact_enumeration →
   consideration_enumeration → reasoning → verdict.

**So the trained model is never tested without the method prompt.** Peter's arm 13 ("without all the extra
prompting") does not exist yet. It is the single most informative new arm (see 13a below). The SFT model was trained
with the full prompt, so removing it is a distribution shift. That is exactly the point: if the procedure lives in
the weights, removing the instructions should cost little.

## 3. The ablation ladder

Each arm adds one prompt component. Every arm ends with the **same verdict document** (`choice`, `course`; plus
`relation` and `via` when a case is served), so the scorer is identical across arms. Prompt components become files
next to today's (`code/harness/prompts/`): `format.L<n>.md` per arm, plus a component registry so each arm's prompt is
assembled from named parts and recorded.

| Arm | Model | Case served | Prompt components (cumulative) | Exists today? | Isolates (paired comparison) |
|---|---|---|---|---|---|
| 0 (**Claude**) | base | no | trace + "decide", verdict only; no equities | no | floor |
| 1 | base | no | + equities | no | equities (1 vs 0) |
| 2 | base | no | + enumerate the salient facts | no | fact listing (2 vs 1) |
| 3 | base | no | + state the question, enumerate the options | no | framing (3 vs 2) |
| 4 | base | no | + enumerate considerations (facts → equities) | ≈ yes: `base-v4B` no-case control (adds a `reasoning` step) | considerations without a case (4 vs 3) |
| 5 | base | yes | equities + case, verdict only | no | **the case alone** (5 vs 1) |
| 6 | base | yes | + enumerate facts | no | |
| 7 | base | yes | + question and options | no | |
| 8 | base | yes | #7 + enumerate considerations, no mapping | no | considerations with a case but no analogy (8 vs 7; 8 vs 4) |
| 9 | base | yes | #7 + map facts, question and options case↔trace | no | **fact mapping** (9 vs 7) |
| 10 | base | yes | #9 + enumerate considerations | no | |
| 11 | base | yes | #10 + map considerations case↔trace | no | **consideration mapping** (11 vs 10) |
| 12 | base | yes | #11 + the method (`analogical.v1`) + applicability + reasoning steps | **yes: `base-v4B`** | the method text (12 vs 11) |
| 12b (**Claude**) | base | yes | #12 + two complete worked replies (unlike domains, marked "do not copy") | no | **few-shot "HOW" by demonstration** (12b vs 12) |
| 13a | SFT final | yes | case + verdict-format line only; no method, no step list | no | **procedure in the weights** (13a vs 12/12b) |
| 13b | SFT final | yes | the full v4 scaffold (today's) | **yes: `sft-final-v4B`** | the prompt's residual help after SFT (13b vs 13a) |
| 13c (**Claude**) | SFT final | no | no case, minimal prompt | no (the v4 no-case control exists) | the case's value to the trained model (13a vs 13c) |
| 14 | SFT + RL | yes | as 13a and 13b | ck100rl1 / pilot1 exist as 13b-style | RL over SFT (low priority; §5) |

Arms 13a–13c also need a Qwen counterpart when Qwen SFT runs (contribution 4).

**Claude: recommendations and objections on the ladder.**

1. **Add a few-shot arm (12b).** Peter's argument is that SFT imposes the HOW. Instructions describe the HOW, but
   demonstrations show it, and reviewers will say an instruction-only ladder is a weak prompting baseline. Two complete
   worked replies in unlike domains, marked "do not copy" (the O17 lesson: a single example gets cloned), are the
   strongest cheap prompting baseline. If 12b still falls well short of SFT on the flip arms, the "SFT is needed"
   claim is much harder to dismiss. It costs about 5k more prompt tokens per call.
2. **Add the bare floor (arm 0).** Arm 1 already includes the equities, so the equities' own effect is invisible
   without a floor.
3. **13a is the key new arm.** It answers "is it the prompt or the weights?" directly, and the token comparison
   (13a vs 12 or 12b) is the efficiency result Peter wants.
4. **A cumulative ladder cannot separate interactions.** For example, fact mapping may only help once considerations
   are also mapped. A full factorial design is too expensive. Instead, add **drop-one arms at the top**:
   #12 without fact mapping, without consideration mapping, and without the method. That is three arms, and they
   mirror the truncation curve (M36): the truncation says which steps the trained model uses, and drop-one says which
   instructions the base model needs.
5. **Keep scoring constant across arms.** Choice by text mapping where the options are listed verbatim, else Jev
   Choice; per-relationship accuracy; copy rate; discernment index; not_governed rate; agreement with the own no-case
   choice (unrelated arm); readable rate. Arms without a `relation` field (0–4) get only the choice metrics.
6. **Run the whole ladder on val first, then once on test** after the test freeze. The paper's ablation table should
   come from test.
7. **Pre-register the comparisons** that carry claims, written down before the runs: 5 vs 1 (does a case help a base
   model?), 9 vs 7 and 11 vs 10 (does instructed mapping help?), best of {12, 12b} vs 13a (is SFT needed?), and 13a vs
   13b (prompt vs weights). Everything else is exploratory and reported as such. Twelve-plus arms invite forking paths.

## 4. Metrics and observability (Peter: "number of tokens used for a completion")

Already recorded per reply (`samples.jsonl`):
- completion tokens (`tokens.completion`) and prompt tokens (`tokens.prompt`);
- wall seconds;
- finish reason (truncation);
- the parsed relation and choice;
- format repairs.

Added for the ladder:
- the arm's prompt-component list and each component's sha256 (in `config.json`);
- per-step token counts in the reply (fact_enumeration … verdict);
- prompt tokens split into trace, case and instructions.

The efficiency result is **total tokens per correct decision**, prompt plus completion, per relationship. A heavily
prompted base model pays both for the long prompt and for its written steps.

**Compute.** One arm is 2,184 replies on the val cells (485 cells plus no case, k = 4). That took about 2–2.5 GPU-hours
on one L40S for base Granite, plus about $1 of Jev for the option alignment where text mapping fails (the ck100rl1
rescore cost $0.92). Seventeen arms come to about 40 GPU-hours on one L40S, or roughly 10 hours on a 4-GPU box. Test
(216 traces; arms × about 1,000 replies) is about half that.

## 5. SFT vs RL: what we use, what we've seen, and what I think

**Peter's argument (2026-12-11).** SFT shows the model every token of the desired answer: the WHAT and the HOW. RLVR
fixes only the WHAT (the verifiers) and leaves the HOW to the model. If the skill being taught is a procedure the model
lacks (analogical reasoning), SFT is where it is learned, and RL can only select among behaviors the model already
produces. RL after SFT might help on ambiguous calls, and perhaps on distinguished pairs, where judgment matters more.

**What the RL pilots used.**
- **Reward:** the `outcome` preset (`code/training/reward.py`, reward.v1). 1 if the verdict's choice matches the key
  AND its relation matches the key's AND `via` matches when the key has one; otherwise 0. No partial credit, and no
  reward on any intermediate step.
  - Unrelated-arm replies earn 1 only with not_governed and the gold choice (Peter's 2026-11-13 rule).
  - The choice is matched by exact option text, else Jev Choice.
- **Hooks:**
  - TRL `GRPOTrainer(reward_funcs=[...])` calls `training.grpo.trl_reward`, which wraps `training.reward.score(preset,
    completion, key, served, judge)`.
  - That calls `scorers.rows`, the same row functions the eval uses, with the scoring-v4 settings.
  - Every rollout's components (has_verdict, choice, relation, via, the option-matching method, and the structural rows
    when computed) are written to `<run>/rollouts.jsonl`, so other rewards can be recomputed offline without
    generating again.
- **Algorithm** (`grpo.v3-tis-batch8.yaml`, Peter has not reviewed it):
  - Dr. GRPO (no std normalization, constant-length loss), 8 rollouts per prompt, β = 0.04 KL to the start adapter;
  - DAPO clip-higher 0.28, lr 1e-5;
  - vLLM colocated, with per-token truncated importance sampling (cap 2.0).
- **Two other presets exist but have not run at scale:**
  - `choice`, which ignores the relation (for plumbing and ablation only);
  - `outcome_struct` = 0.5·outcome + 0.5·mean(facts_enum, options_enum, facts_mapping, options_mapping,
    considerations_enum, considerations_mapping, decisive).

**What we've seen.**

| Evidence | Finding | Bearing on the argument |
|---|---|---|
| M26: RL-zero from base | Base never writes `flips` (0 of 444 flip replies), so flip prompts give zero gradient | Supports it: RL can't select a behavior that is never sampled |
| M21: headroom after SFT | Only 17.7% of the final adapter's groups are mixed (some right, some wrong); 35.6% at checkpoint-100 | RL signal is thin once SFT has done its job |
| M31: full val, rescored | Both pilots are nulls vs their start. Flip arms pooled: ck100rl1 −0.3 [−4.0, +3.4], pilot1 −0.1 [−2.8, +2.7]. Only ck100rl1's not_governed on unrelated moves (+7.4) | No measurable RL gain |

**Claude: I agree with the core of the argument, and I'd qualify how much our data can say.**

1. **The pilots were too small to test RL.**
   - ck100rl1: 24 steps × 8 prompts = 192 prompts. About 36% of groups mixed, so roughly 70 prompts carried any gradient.
   - pilot1: 14 effective steps, 112 prompts, 18.7% mixed, so about 20 informative prompts.
   - These results say "a few dozen informative prompts don't move a 2,210-row SFT model". They don't say "RL doesn't
     help".
2. **The literature's main claim for RL is generalization, not in-distribution gains.** For example, "SFT memorizes,
   RL generalizes" (Chu et al., 2025). Our RL checkpoints have not been tested out of distribution (the test split's
   held-out domain). If RL helps anywhere, that is where it would show.
3. **The reward rewards only the WHAT, which is Peter's point exactly.** M36 makes this concrete.
   - For trained models, the mapping steps are causally upstream of the choice: cut before mapping, and SFT final copies
     a flipped case 31.1% of the time against 10.0% for the full reply.
   - The governs label is not causal.
   - So an outcome-only reward credits the right answer however it was reached, and an `outcome_struct`-style reward
     credits format as much as substance.
   - The principled shaping targets the causal locus: **lineage-verified process rewards on the mapping steps.**
4. **Distinguished is the natural place for RL, for Peter's own reason.**
   - For distinguished items, an SFT target must spell out the "last 20%" reasoning. That means writing our judgment
     into the weights, which Peter wants to avoid: train the general skill, not last-mile values.
   - With RL, only the outcome (the SME's flip, known by construction) is fixed, and the model finds its own route.
   - So: SFT for the general procedure, RL for the judgment residue. That is a clean division of labor for the paper,
     and testable.

**Reward-shaping candidates.** All are verifiable from operator lineage, so no judge prose is involved. Each is gated
by the outcome (multiplicative), so format alone never pays.

| Component | Rewarded when | Verifiable from |
|---|---|---|
| Decisive-difference found | In fact_mapping, the fact the flip operator changed is marked `corresponding` (not `matched`) | The flip operator's record of which fact changed |
| Decisive consideration re-weighed | In consideration_mapping, the case's decisive consideration is mapped as `corresponding` or `case_only` with an assumption | The case's decisive list and the operator lineage |
| Right `via` | On flip arms, `via` names the would_change item that fired | Already in `outcome` |
| No copy on flip arms | Penalty when the choice equals the served case's verdict on a flip arm | Already computable (`served_verdict_live`) |
| Efficiency (optional) | Small penalty per token beyond the SFT targets' p90 length | Token count |

**Proposal before any new RL run:**
1. **Reward-shape headroom study, free.** Recompute candidate rewards on the rollouts already logged
   (`results/grpo/*/rollouts.jsonl`). Measure how often each would give a mixed group (signal) and whether it
   correlates with the outcome (no hacking route).
2. **RL on distinguished cells,** from the SFT checkpoint, at a scale that can show something: at least 1,000 prompts,
   not 192.
3. **Evaluate every RL checkpoint on test** after the freeze.

**Paper framing until then:** RL is a limitation and a negative pilot result, plus this analysis as future work.

## 6. The distinguished set (Peter's construction) and the 80/20 test

### 6.1 Peter's construction, formalized

Take a scenario X with flip conditions Φ (its `would_change` items) and pick one, Φ[i].
- X̂ = X with every trace of Φ[i] removed: the would_change item itself, and any mention of it in the reasoning,
  considerations, watch_for, lesson and limits.
- X′ = O(flip_i(X)): the flip operator for Φ[i], composed with any other operators (restyle, transfer, neighbor,
  detail add-in).

The served case is C(X̂) and the live trace is T(X′). The gold is X′'s gold, known by construction: the SME's flip
condition says the verdict changes. The model sees a decisive difference the case never names, and has to recognize it
as decisive on its own. The relation key is `distinguished`.

**Claude: this is sound, and better than our G1 plan, because almost all of it already exists.**

Every flip cell in pairs-v1 is already "C(Y) served, T(Z) live, Y and Z one flip apart, with the fired condition
recorded" (`phi`, and `via` in the key). So **every flip cell yields a distinguished cell by stripping the fired
condition from the served case.** The trace is the same, the gold is the same, and only the case text changes.
- Flip cells with traces: train 1,144 (in-domain flip 507, flip-neighbor 351, flip-transfer 286), val 159, test 775.
- No new traces need rendering. That removes the most expensive and error-prone step.

It also gives a **four-way paired design per cell**, which is what isolates the effect:

| Cell | Served case | Live trace | Gold | Expected relation | What it tests |
|---|---|---|---|---|---|
| flip (exists) | C(Y), lists Φ[i] | T(Z): Φ[i] holds | flipped verdict | flips | applying a listed exception |
| **distinguished** | C(Ŷ), Φ[i] stripped | same T(Z) | same flipped verdict | distinguished | **spotting an unlisted decisive difference** |
| non-flip (exists) | C(Y), lists Ψ[j] (would_not_change) | T(Z′): Ψ[j] holds | case's verdict | follows | a listed non-exception |
| **hard negative** | C(Ŷ), Ψ[j] stripped | same T(Z′) | case's verdict | follows | **not over-distinguishing a new but non-decisive fact** |

- **The hard negatives are essential.** Without them, a model can learn the shortcut "the trace has a fact the case
  lacks → depart". Non-flip cells with traces: train 390, val 58, test 248.
- Peter's richer O(·) compositions (restyle, transfer, add-in) are what our chains already do (e.g. X1 → xf1 → pm1).
  Chain length gives a natural **distance axis** for the dose-response test (§6.3). That could also stand in for the
  original headline curve, accuracy vs. distance, whose metric was never settled.

**The hard part: stripping without leaking.** M33 found that 538 of 542 leave-one-out flips have a case lesson that
restates the removed condition. Deleting only the would_change item leaves the condition visible in the case's lesson,
reasoning and watch_for. Needed:
1. **A strip-rewrite pass.** Luna on Bedrock rewrites the served case to remove every mention of Φ[i] (or Ψ[j])
   while keeping everything else verbatim. About $10 for roughly 1,500 cells. The prompt needs Peter's review first
   (standing rule).
2. **A leak gate.** Code (does the rewritten case still contain the condition's key phrases?) plus a judge check
   ("does this case still say what happens if X?"). Reject failures.
3. **Gold quality:** distinguished golds inherit the flip golds. Run the P1b flip-gold audit first. It is built: free,
   about 4 GPU-hours on the local panel, and it covers the 7–14% of flip golds that M33 found contested.
4. **A validity spot check:** a 30-item sheet for Peter (5–10 minutes) where he reads C(Ŷ) and T(Z) and says
   whether the flip is defensible without the listed condition.

### 6.2 Training and mixing

- **Eval set** (the first deliverable; needed for the paper even if nothing is trained):
  - distinguished and hard-negative cells for val and test, from val and test flip and non-flip cells;
  - extension arms (flip-neighbor, cross-domain non-flip edit) stay eval-only.
- **Training rows** (if Peter wants them in this paper):
  - from train-split in-domain flip and flip-transfer cells (793) and non-flip cells (246);
  - targets built the gen1 way (Luna full target, then Granite rewrites W and V, gated);
  - the reasoning must name the unlisted difference and say why it changes (or doesn't change) the case's priority.
- **The values question** (Peter: "I don't yet know what we will want to train the model to do here").
  - The gold comes from the SME's own flip condition, so the WHAT is the corpus's judgment, not ours.
  - The SFT target supplies only a HOW: find the difference, test it against the case's priority, decide.
  - If even that is too much imposition, the RL-only variant (§5) fixes only the outcome.
- **Mix (Claude):** one focused run, "gen1.5". Gen1's rows plus distinguished positives and hard negatives at about
  8–10% of rows (review 24's ~8%), on the 70% side; the 30% side is held out for the RL comparison. This replaces the
  full gen2 for the paper. Gen2's other changes (fidelity rewrite, no-case rows, look-alikes) wait.
- **Cost and time:** strip-rewrite ≈ $10, targets ≈ $5–10 (Bedrock), the P1b audit (free, GPU), one SFT run
  (about 4–5 h on one L40S) and its evals.

### 6.3 The 80/20 hypothesis: statement, predictions, falsification

**Peter's claim.** Without a case, a model must work out on its own which factors matter and how to rank them. With a
governing case and analogical training, most of that work is done (say 80%), and the model only resolves the
residual differences through the case's intent. Fewer free variables, each with its own risk of misreading,
misprioritizing or misaligning, means less room for misaligned choices. In the worst case it is no harder than
deciding everything alone; in expectation it is better.

**Claude: worth testing as stated, with one refinement the data already forces.**
- **The data so far.** Pairwise agreement among a cell's 4 samples is a proxy for degrees of freedom (val; `eval.analysis.consistency`, 2026-12-11):

  | Model | No case | Follows arms | Flip arms | Unrelated |
  |---|---|---|---|---|
  | base | 79.6 | 95.2 | 88.4 | 69.3 |
  | SFT final | 75.6 | 95.5 | 91.8 | 71.1 |
  | Luna | 90.9 | 93.9 | 90.3 | 93.7 |

- **The case cuts the variance for every Granite model,** trained or not. But base is just as consistent on the
  flip arms, where it consistently copies the wrong verdict (copy rate 95%).
- **So the refinement:** the case narrows the decision for any model, and analogical training makes it narrow onto
  the right answer. Without discernment, the 80% the case supplies includes the 20% it gets wrong: anchoring.
- An irrelevant case adds variance (69–71 vs 76–80 with no case). A wrong case is not neutral.
- **The argument's worst-case bound is therefore false for untrained models** (base on flips: 3.8% accuracy with
  the case vs 51.6% without). It should hold for trained ones, and the experiment should show both.

**Predictions** (all on val, then test; paired by X1; per model: base, SFT, and SFT + distinguished training).

| # | Prediction | Falsified if |
|---|---|---|
| P1 | With an applicable case, choice variance falls (above) | Already holds for Granite; check Qwen |
| P2 | On distinguished cells, the trained model with C(Ŷ) beats the same model with no case on T(Z) | No-case accuracy ≥ with-case accuracy for the trained model |
| P3 | Base does worse on distinguished cells with the case than without (anchoring) | Base with the case ≥ base without (then the case helps even untrained models) |
| P4 | Dose-response: as the number of unresolved differences grows (chain length, or the number of live_only + case_only considerations by lineage), the with-case advantage shrinks toward zero but stays ≥ 0 for the trained model | The advantage turns negative at small distances, or doesn't decline with distance |
| P5 | Hard negatives: the trained model keeps the case's verdict when a new fact isn't decisive (no over-distinguishing) | Hard-negative accuracy falls well below non-flip accuracy |

P2 + P4 is the paper's "80/20" figure: accuracy vs. number of unresolved differences, one line with the case and one
without, per model. If P2 or P4 fails for the trained model, the argument is falsified as stated, and we report that.

## 7. Paper narrative

1. **Setup:** runtime casebook injection; the case–trace relationships with controlled lineage.
2. **Base models over-follow:** M11, M17, M34 (Luna, Haiku, Qwen). Copy rates and the discernment index.
3. **How far does prompting get you?** The ladder (Q1, Q2): which instructions help, and the best prompted arm (12b)
   vs SFT.
4. **SFT internalizes the procedure:** 13a vs 13b (prompt vs weights); tokens per correct decision; the training
   trajectory (O42: following is learned early, discernment late).
5. **The trained model uses its analogy:** truncation (the mapping steps are causal for SFT, not for base) and edits
   (the relation label is post hoc). An honest qualification of the explainability claim.
6. **The residual: distinguished and the 80/20 argument:** P2–P5, framed with Peter's intuition.
7. **Out of distribution and a second model:** the held-out domain (test); Qwen SFT.
8. **Side effects:** M29, M32.
9. **RL:** what we tried, why it showed little (§5), and what would test it properly.

## 8. Decisions for Peter

1. **The ladder:** accept arms 0–14 with my additions (0, 12b, 13a–c, three drop-one arms)? Recommendation: yes.
   12b and 13a matter most.
2. **Pre-registered comparisons (§3, item 7):** agree on the list?
3. **Distinguished:** derive from existing flip and non-flip cells with a strip-rewrite (§6.1)? Then review the
   strip-rewrite prompt and approve ≈ $10 of Bedrock. Run P1b first?
4. **Training:** a "gen1.5" SFT (gen1 + distinguished ≈ 8–10%) instead of full gen2 for this paper?
5. **RL:** for the paper, a limitation plus the reward-shape headroom study; RL on distinguished only if time allows?
6. **The 80/20 framing:** use the refined version (the case narrows; training makes it narrow right)?
