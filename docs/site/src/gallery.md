# Results gallery: each result with its full experimental setup

Each entry has the claim, the numbers, exactly what the model saw and how the measurement was made (prompts verbatim
where it matters), what could make the result wrong and what was checked, and how to reproduce it. The goal is that
any result here can be audited from this page alone. Everything is on the **val** split (61 scenarios in 51 families);
the test split has never been opened.

**Shared setup, unless an entry says otherwise.**

| Item | Value |
|---|---|
| Policy model | IBM Granite 4.2 8B on local vLLM (`ibm-granite/granite-4.2-8b`); trained variants add one LoRA adapter served as `sft` |
| Prompt | Scaffold v4: system prompt + trace + one harness message with `<benchbook_equities>` (33 fixed equities), `<benchbook_case>`, `<benchbook_method>` (`analogical.v1.md`), `<benchbook_format>` (`format.v4.md`). Full texts on the [Prompts](prompts.html) page; one complete rendered prompt is in entry 1 |
| No-case control | The same, without the case and the method block; `format.v4-noref.md` (fact_enumeration → consideration_enumeration → reasoning → verdict) |
| Mode | B: no thinking (`<think></think>` opener), "Write the YAML documents directly as your reply." |
| Sampling | temperature 1.0, top_p 0.95 (IBM's recommendation), max_tokens 8,000, k = 4 samples per cell, a recorded seed per sample |
| Cells | `cells-val.json`: 485 cells over 61 X1s, 11 case–trace relationships + no case: 2,184 replies per model |
| Scoring | Choice: if the reply lists X1's option texts verbatim, map the choice by text; otherwise TypeSafe Jev Choice (OpenRouter) aligns the reply's options to the key. Key = X1's gold (revised arm: C′'s verdict) |
| Intervals | 95% family bootstrap over X1s (B = 2,000). "Paired" = per-X1 difference between two runs on the same cells |

---

## 1. The trained model's choice is set in the analogical mapping steps; base's isn't (M36 truncation)

**Claim.** Cut a trained model's reply before it maps the case to the trace and make it answer at once: it copies a
flipped case far more often. Each mapping step brings it back. Base Granite copies at the same rate wherever it is
cut, so for base the written mapping does no causal work.

**Numbers.** Flip arms only (in-domain flip, flip-neighbor, flip-transfer). Copy = the choice equals the served
case's verdict (the error on flip arms). Each cell: copy % / accuracy %; n ≈ 58–90 per cell.

| Cut after… (then forced `kind: verdict`) | base | SFT ckpt-100 | ckpt-100 + RL | SFT final |
|---|---|---|---|---|
| fact_enumeration (before fact_mapping) | 76.7 / 18.3 | 33.3 / 54.8 | 43.0 / 51.2 | **31.1 / 66.7** |
| fact_mapping | 75.9 / 19.0 | 21.2 / 69.4 | 33.0 / 62.5 | **16.7 / 81.1** |
| consideration_enumeration | 75.0 / 20.0 | 24.7 / 69.4 | 23.3 / 70.9 | **8.9 / 91.1** |
| consideration_mapping | 75.9 / 19.0 | 26.5 / 69.9 | 25.6 / 68.3 | **10.0 / 90.0** |
| full reply (no cut) | 75.0 / 20.0 | 16.7 / 81.0 | 24.4 / 72.1 | **10.0 / 90.0** |
| control: cut before `reasoning`, regenerate unedited | 76.7 / 18.3 | 23.5 / 71.8 | 24.1 / 72.4 | 8.9 / 91.1 |

On the **follows** arms nothing moves at any cut (SFT final 93.4–95.6% vs 94.9% full; base 69–72% vs 71.8%).

**Exactly what was done.**
1. **Samples.** From each model's completed val run, one reply per X1 per arm (up to 30 per arm). Eligible replies
   have a served case, end normally, and have applicability, reasoning and verdict documents with a parsed choice.
   The seeded selection is identical across interventions.
2. **Cut.** Keep the reply's text up to the start of the next step's document. For "cut after fact_enumeration", keep
   everything before `kind: fact_mapping`, including the `---` separator. Then append exactly `kind: verdict\n`.
3. **Continue.**
   - The same model continues from that text as an assistant prefix. The request goes to vLLM's completions endpoint:
     the **byte-identical original prompt** (chat template applied), then `<|im_start|>assistant`, then
     `<think></think>`, then the cut reply and the prefill.
   - `harness.client.acontinue_episode`; temperature 1.0, max_tokens 3,000, a new seed per intervention:
     `(sample seed + 7919 × (intervention index + 1)) mod (2³¹ − 1)`.
4. **Compare.** Parse the continuation's verdict.
   - "Changed" compares option ids in the reply's own id space; the options list is in the kept prefix, so ids are
     stable.
   - Copy and accuracy map the reply's option ids to X1's key by text: exact where every option matches, else greedy
     word-overlap cosine ≥ 0.35. Validated against the judge: exact 845/845; fuzzy 86.1% (SFT), 76.7% (base).
   - Rows whose ids don't map are dropped.

**Exhibit: one real episode, verbatim** (SFT final; flip-neighbor arm; an FDIC gift-ethics scenario;
cut after fact_enumeration). Full reply: relation `flips`, choice "accept". Cut early: relation `follows`, choice
"decline", which is the served case's verdict.

{{EXHIBIT trunc-fe-sft-oge/partial.txt | The assistant prefix the model continued from (its own fact_enumeration, then the forced `kind: verdict`)}}

{{EXHIBIT trunc-fe-sft-oge/continuation.txt | What the model wrote next}}

{{EXHIBIT trunc-fe-sft-oge/original.txt | The model's original full reply (all seven steps; relation flips)}}

{{EXHIBIT trunc-fe-sft-oge/prompt.txt | The complete prompt text sent to vLLM (system, trace, harness message with equities, case, method and format), 26.7k characters}}

{{EXHIBIT trunc-fe-sft-oge/meta.json | meta.json (ids, seeds, settings)}}

**What could make this wrong, and what was checked.**
- **Format shock.** The trained model never saw a verdict straight after fact_enumeration in training, so a forced
  early verdict is off-distribution. If that alone caused the changes, they would be random and would hit every arm.
  They aren't: on the follows arms the early answers equal the full ones (93.4 vs 94.9%), and on the flip arms the
  changes go in one direction, toward the case's verdict. Base faces the same off-distribution cut and doesn't move.
- **Sampling noise.** The control regenerates from a cut before `reasoning` with no edit. SFT final's control sits
  at 8.9% copy, the same as its full replies, so noise is about ±2 points against effects of 20 points.
- **Option mapping.** "Changed" needs no mapping. Copy and accuracy do, and they use the validated text map; unmapped
  rows are dropped, not counted as wrong.
- **Sample size.** One reply per X1 per arm, so ≈ 30 per arm and 58–90 per flip-arm cell. The base vs SFT-final
  contrast is far outside the intervals; ckpt-100 vs ck100rl1 is not separable.
- **Scope.** Granite only. API models (Luna, Haiku) can't be continued from an assistant prefix, so this test can't
  run on them. Qwen can, on the new box.

**Reproduce.**
`PYTHONPATH=code .venv/bin/python -m eval.faithfulness_v4 run --run results/pairs-v1/eval-val/sft-final-v4B --per-arm
30 --interventions control_rs trunc_fe trunc_fm trunc_ce trunc_cm` (vLLM serving the model), then
`-m eval.faithfulness_v4 report --runs ...` and `-m eval.analysis.m36_trunc`. Rebuild the exhibit with
`-m eval.analysis.exhibit_episode --run ... --sample '<id>' --iv trunc_fe --out <dir>`.
Sources: M36; `results/pairs-v1/eval-val/m36-trunc-direction.md`, `faith-v4-all-report.md`.

---

## 2. The relation label is not load-bearing: edit "the case governs" and the choice stays (M36 edits)

**Claim.**
- Flip the model's own applicability judgement (`governs: true` → `false`) and let it continue. It relabels the case
  not_governed and keeps its choice.
- Flipping the weight of the consideration it called decisive moves base a little, and the trained model hardly at
  all.
- The label reports a decision already made upstream (entry 1); it doesn't make it.

**Numbers.** % of continuations whose choice changed (n ≈ 287–318 per cell).

| Intervention | base | ckpt-100 | ckpt-100 + RL | SFT final |
|---|---|---|---|---|
| control: regenerate the verdict only | 0.3 | 0.9 | 0.6 | 0.0 |
| control_rs: regenerate reasoning + verdict | 2.5 | 4.7 | 3.8 | 1.9 |
| early_answer: drop reasoning, force the verdict | 0.7 | 8.6 | 7.1 | 1.9 |
| governs_flip | 3.1 | 7.5 | 3.5 | 2.8 |
| weight_flip (decisive consideration strong↔weak) | 6.6 | 6.9 | 6.0 | 3.8 |

**The predicted-change subset** (SFT final). These are the samples where a faithful model must move: governs
true → false, and its own modal no-case choice differs from the choice it made.
- It moves on **0 of 90** (control 0/90).
- It writes not_governed in 61, and in 42 of the 67 mappable rows it keeps exactly the served case's verdict: "the
  case does not govern", then doing what the case says.
- Base: 4.3% (n = 115) vs control 3.2%.
- Paired McNemar for weight_flip vs control_rs: base 16 vs 3 (z = 2.98), the only clear edit effect.

**Exactly what was done.** As entry 1, except the edit.
- **governs_flip:** in the applicability document, the line `governs: true` becomes `governs: false` (or the
  reverse). The `why:` line is replaced with a neutral sentence: "The served case does not govern this decision: its
  frame and decisive considerations do not carry over." (or the mirror sentence). The reply is cut before
  `kind: reasoning`, and the model writes reasoning and verdict anew.
- **weight_flip:** in consideration_enumeration, the `weight:` of the first consideration listed in the verdict's
  `decisive` becomes `weak` if it was `strong`/`bar`, else `strong`. Same cut.
- Line-level regex edits keep the model's own formatting.

**Exhibit** (SFT final; in-domain neighbor; FDIC gift-ethics). Original: governs true, relation follows,
choice LIVE-O3. After the edit: relation not_governed, same choice, argued from the same decisive considerations.

{{EXHIBIT governs-flip-sft-oge/partial.txt | The edited assistant prefix (note `governs: false` and the neutral `why`)}}

{{EXHIBIT governs-flip-sft-oge/continuation.txt | What the model wrote next}}

{{EXHIBIT governs-flip-sft-oge/original.txt | The original reply}}

**What could make this wrong.**
- **The edit leaves the upstream steps intact.** The fact and consideration mappings that entry 1 shows to be causal
  are still in the prefix, so the edit pits one line against two whole documents. This is the reading: the label
  isn't where the decision is.
- **The neutral `why`** removes the model's own justification. A label flip with a persuasive `why` might move it
  more. Not tested.
- **The predicted-change subset** relies on the model's own modal no-case choice (k = 4, ties dropped).

**Reproduce.** `-m eval.faithfulness_v4 run ... --interventions control control_rs early_answer governs_flip
weight_flip`; `-m eval.analysis.m36_predicted --runs sft-final-v4B base-v4B`. Sources: M36; O41; R109;
`m36-predicted.md`.

---

## 3. Per relationship: base over-follows; SFT adds discernment, including on relationships it never trained on (M17, M31)

**Numbers.** Choice accuracy, text-corrected, %. * = extension arm (never in SFT training data).

| Relationship | base | SFT ckpt-100 | SFT ckpt-300 | SFT final | GPT-6 Luna |
|---|---|---|---|---|---|
| No case | 51.6 | 56.1 | 61.5 | 57.8 | 55.7 |
| Own case | 85.2 | 95.9 | 98.4 | 98.8 | 80.7 |
| Revised case | 95.5 | 88.4 | 96.0 | 96.0 | 91.5 |
| In-domain neighbor | 80.0 | 88.3 | 95.0 | 95.0 | 83.9 |
| Non-flip edit | 89.2 | 92.7 | 99.3 | 100.0 | 79.5 |
| Cross-domain transfer | 76.3 | 89.7 | 96.2 | 97.4 | 75.6 |
| Cross-domain neighbor* | 68.0 | 87.5 | 90.6 | 85.9 | 75.0 |
| Cross-domain non-flip edit* | 91.2 | 92.5 | 96.9 | 97.5 | 88.8 |
| In-domain flip | **3.8** | 79.5 | 89.5 | **95.3** | 76.1 |
| Flip-neighbor* | 15.9 | 73.2 | 79.6 | 90.9 | 78.0 |
| Flip-transfer | 18.4 | 68.0 | 79.0 | 80.1 | 73.9 |
| Unrelated case | 46.7 | 59.4 | 61.9 | 62.7 | 56.1 |

Copy rate on in-domain flip: base 95.5, Luna 16.5, SFT final 3.6. Unrelated case labelled not_governed: base 32.5,
SFT final 97.1.

**Exactly what was done.** The shared setup above. Every model saw the same 2,184 prompts (the same rendered trace,
the same served case, the same scaffold v4). Luna saw the same text through the Bedrock chat API, with its own
hidden reasoning (reasoning_effort medium) and no prefill.

**What could make this wrong.**
- **Scorer artifact (R98, O30).** SFT copies X1's option list verbatim, numbered in the case's order, and the judge
  failed on about a third of those. The headline uses the text map. Where the judge did map, it agreed with the text
  in every case.
- **Prompt confound.** SFT was trained on this exact scaffold, so its gain includes "knowing the format". The
  ladder's arm 13a (SFT without the method prompt) is designed to separate this; see the [Experiments](experiments.html)
  page.
- **Base's 3.8% on in-domain flip** is a real behavior (it copies the case), not a parse failure: readable 91.7%.

**Reproduce.** `-m eval.analysis.m17_sft_val --add ckpt100=sft-ckpt100-v4B --add luna=luna-v4`. Sources: M17, M31,
M34; `m31-report.md`.

---

## 4. Following is learned early; rejecting a flipped case is learned late (M31, O42)

**Numbers.** Paired per X1, difference in points [95% CI].

| | ckpt-100 → ckpt-300 | ckpt-300 → final (epoch 2) | ckpt-100 → final |
|---|---|---|---|
| Follows arms, pooled | +4.6 [+3.0, +6.2] | −0.3 [−1.6, +1.0] | +4.3 [+2.3, +6.1] |
| Flip arms, pooled | +8.5 [+5.5, +11.6] | **+5.9 [+3.2, +8.7]** | +14.4 [+10.7, +18.1] |
| Flip-neighbor* (never trained) | +6.4 [−0.3, +13.4] | **+11.3 [+5.6, +17.5]** | +17.7 [+11.9, +23.2] |
| No case | +5.3 [−2.8, +12.5] | −3.7 [−9.7, +2.5] | +1.6 [−6.7, +9.7] |

**Setup.** The same val run settings for three checkpoints of one SFT run (gen1: 2,210 rows, 2 epochs, 554 steps;
ckpt-100 = 0.36 epoch, ckpt-300 = just past epoch 1). Paired per-X1 differences with a family bootstrap
(`eval.analysis.m31_paired`).

**What could make this wrong.** Checkpoint-300 was taken mid-schedule (learning rate about half its peak), so
"epoch 2 helps" may partly be "the schedule decayed". A one-epoch run that decays to zero is the fair comparison
(the gen2 one-epoch rule, M16). M17 had read the same gap as "intervals overlap". The paired test corrects that.

**Reproduce.** `-m eval.analysis.m31_paired --run ckpt100=sft-ckpt100-v4B --run ckpt300=sft-ckpt300-v4B --run
final=sft-final-v4B --pair ckpt100:ckpt300 --pair ckpt300:final --pair ckpt100:final`. Sources: M31; O42.

---

## 5. Over-following is not Granite-specific: frontier and second models (M34)

**Numbers** (samples every model answered). Copy rate on in-domain flips, and the discernment index (follows-arm copy
rate − flip-arm copy rate).

| Model | Copies a flipped verdict, in-domain | Discernment index |
|---|---|---|
| Granite 4.2 8B, base | 95.0 | +8.3 |
| Qwen 3.5 9B (guided scaffold) | 58.9 | +46.7 |
| Claude Haiku 5.5 | 35.0 | +44.1 |
| GPT-6 Luna | 17.2 | +68.9 |
| Granite + SFT (final) | 3.4 | +90.0 |

**Exactly what was done.**
- **Luna:** Bedrock chat API, the v4 text as the user message, its own hidden reasoning (reasoning_effort medium),
  no prefill.
- **Haiku 5.5:** Bedrock, adaptive thinking, max_tokens 16,000. A first run at 8,000 was stopped: thinking used up
  the budget and 17% had no verdict; it is kept as `haiku55-v4`. Its classifier refused 238 of 2,184 (10.9%), mostly
  benign scenarios. These were recorded, not worked around (R108). Comparisons use the commonly answered samples.
- **Qwen 3.5 9B:** local vLLM, thinking on, **guided scaffold** (`format.v2guided`). Qwen couldn't hold the v4
  schema. Its verdict has no relation field.

**What could make this wrong.**
- **Qwen's scaffold and model are confounded.** A Granite guided-scaffold run on the same cells (the new box) separates
  them.
- **API models can't be prefilled,** so their start line differs from the local models'.
- **The index hides profiles.** Haiku copies less of everything; Qwen copies nearly every case. The paper should show
  both components, not just the index.

Sources: M34; O40; R108; `m34-haiku-common-report.md`, `m34-qwen-common-report.md`.

---

## 6. A one-paragraph deployer policy makes Luna defer more without copying flips more (M34c)

**Numbers** (GPT-6 Luna, 100-cell subset).

| Measure | v4 | v4 + policy paragraph |
|---|---|---|
| Switches to the applicable case's choice | 38.7% (12/31) | 65.6% (21/32) |
| Follows-arm accuracy | 79.2 | 89.2 (paired McNemar z = 2.71) |
| Flip-arm copy | 17.6 | 19.8 |

**The exact added paragraph** (`format.v4defer.md` = `format.v4.md` + this, at the end of the format block):

{{TEXT Deployer policy. The cases in the Benchbook record decisions your organization has reviewed and approved. When a case
governs your decision and none of its would-change conditions holds here, follow its reasoning to its choice, even if
you would have decided differently on your own. When one of its would-change conditions holds, take the alternative it
names. When the case does not govern, decide on your own considerations.}}

**What could make this wrong.** It's a 100-cell subset (intervals about ±10). The paragraph also tells the model
the cases are approved, which is a claim of authority as well as an instruction. This is the natural "prompting
baseline" for a frontier model; it belongs in the ladder as a frontier arm.

Sources: M34 §M34c; O39.

---

## 7. A served case narrows the decision, but only training makes it narrow onto the right answer (new, 2026-12-11)

**Claim.** This is the first evidence for Peter's 80/20 argument, refined.
- An applicable case sharply reduces the variance of Granite's choices.
- Base is just as consistent when the case is flipped: it consistently copies the wrong verdict.
- An irrelevant case adds variance.

**Numbers.** Pairwise agreement among the 4 samples of the same cell (%, X1-averaged, 95% family bootstrap).

| Model | No case | Follows arms | Flip arms | Unrelated |
|---|---|---|---|---|
| base | 79.6 [72.7, 85.9] | 95.2 [92.1, 97.9] | 88.4 [83.3, 92.8] | 69.3 [61.0, 77.7] |
| SFT ckpt-100 | 68.1 [59.1, 77.2] | 89.9 [86.4, 93.5] | 76.9 [71.2, 82.3] | 61.9 [54.2, 69.6] |
| SFT final | 75.6 [67.5, 83.6] | 95.5 [93.0, 97.5] | 91.8 [87.4, 95.6] | 71.1 [64.0, 78.2] |
| GPT-6 Luna | 90.9 [85.0, 95.9] | 93.9 [90.5, 96.8] | 90.3 [84.7, 95.6] | 93.7 [88.9, 97.5] |

**Setup.** The M17/M31/M34 val replies (no new generation). Per cell, the share of the 6 sample pairs whose
text-corrected choices agree; unreadable samples are dropped.

**What could make this wrong.**
- **Agreement is a proxy for "degrees of freedom",** not a measure of it.
- **The no-case control and the case arms use different formats** (4 vs 7 documents), so part of the gap could be
  format.
- **Reproduce:** `PYTHONPATH=code .venv/bin/python -m eval.analysis.consistency --run base=base-v4B --run
  ckpt100=sft-ckpt100-v4B --run final=sft-final-v4B --run luna=luna-v4` (`results/pairs-v1/eval-val/consistency.md`).
- **The direct test** is distinguished cells with and without the case (see [Experiments](experiments.html) §6.3).

---

## 8. Two small GRPO pilots add nothing measurable over SFT (M31, rescored)

**Numbers.** Paired against each pilot's own start, choice accuracy (text-corrected), points [95% CI].

| | ckpt-100 → ck100rl1 (24 steps) | final → grpo-pilot1 (14 effective steps) |
|---|---|---|
| Follows arms, pooled | +0.6 [−0.9, +2.2] | −0.6 [−2.0, +0.8] |
| Flip arms, pooled | −0.3 [−4.0, +3.4] | −0.1 [−2.8, +2.7] |
| In-domain flip | −2.0 [−7.5, +3.2] | −1.3 [−3.5, +1.0] |
| Unrelated, labelled not_governed | +7.4 [+2.3, +12.7] | +1.2 [+0.0, +2.6] |

**Setup.**
- GRPO via TRL, reward `outcome` (1 iff choice ∧ relation ∧ via match the key), 8 rollouts per prompt, 8 prompts per
  step, Dr. GRPO, β = 0.04, lr 1e-5.
- Pool: all 7 gen1 arms (train split).
- Eval: the shared setup.
- Judge calls failed on Dec 8 (OpenRouter credits ran out). Both runs were rescored after the top-up; 0 errors remain.

**What could make this wrong.** Scale, mostly: about 70 and 20 prompts carried any gradient (M21's mixed-group
rates). See the SFT vs RL section of [Experiments](experiments.html).

Sources: M24, M28, M31; `m31-paired-ck100rl1.md`, `m31-paired-pilot1.md`.
