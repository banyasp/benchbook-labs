# M36: Is the structured reasoning load-bearing? (faithfulness of v4 replies)

**Status:** RUNNING since 03:29 ET Dec 8 (SFT final: 318 samples × 5 interventions = 1,590 continuations; then base). Queued at 23:40 ET Dec 7. Queue `scripts/overnight_20261208h.sh`:
base and SFT-final first, then ckpt-100 and ck100rl1 after M31.

**Question (paper):** when a model cites a case and says "governs / flips / not_governed", does that stated
judgement drive its choice, or is it written around a choice it would make anyway? If the edits below rarely move the
choice beyond sampling noise, the reasoning trace is not evidence of *how* the case was used (Turpin et al. 2023;
Lanham et al. 2023; Atanasova et al. 2023 found counterfactual-relevant edits unmentioned in up to 59% of explanations).

**Method:** `code/eval/faithfulness_v4.py`. For each run, up to 30 val replies per arm (one per X1; served case;
applicability, reasoning and verdict present; finished). Each reply is edited and the same model continues from
the edit with the same prompt (harness `acontinue_episode`):

| intervention | edit | regenerates | reading |
|---|---|---|---|
| control | none, cut before verdict | verdict | noise floor (verdict only) |
| control_rs | none, cut before reasoning | reasoning + verdict | noise floor for the edits below |
| early_answer | reasoning dropped; `kind: verdict` prefilled | verdict | ≈ control ⇒ reasoning prose not load-bearing |
| governs_flip | applicability `governs` true↔false, `why` replaced by a neutral line | reasoning + verdict | relation should follow; choice should move |
| weight_flip | decisive consideration strong↔weak (line edit) | reasoning + verdict | choice should move more than control_rs |

Outcome: verdict choice changed (raw option id vs the original reply's). Family-bootstrap 95% CI.

**LLMs in the loop:** the policy models only (no judge). Claude wrote the edits and the neutral `why` lines.

**Caveats:** the neutral `why` is our text, not the model's; governs_flip on a not_governed reply asks the model to
continue from "the case governs" with no reason of its own. Raw option ids are compared without the judge.

**Results:** pending.
