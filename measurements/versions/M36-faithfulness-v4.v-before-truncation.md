# M36: Is the structured reasoning load-bearing? (faithfulness of v4 replies)

**Status:** PARTIAL: base and SFT final COMPLETE (SFT final 03:29–04:01 ET, 1,590 continuations; base 04:02–05:03 ET, 1,582); ckpt-100 and ck100rl1 run after M31 in the same queue. Queued at 23:40 ET Dec 7. Queue `scripts/overnight_20261208h.sh`:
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

**Results (base and SFT final, val, 2026-12-08).**
- Commands:
  - `PYTHONPATH=code .venv/bin/python -m eval.faithfulness_v4 report --runs results/pairs-v1/eval-val/base-v4B
    results/pairs-v1/eval-val/sft-final-v4B --out results/pairs-v1/eval-val/faith-v4-report.md` (written by the queue);
  - the predicted-change split `PYTHONPATH=code .venv/bin/python -m eval.analysis.m36_predicted --runs sft-final-v4B
    base-v4B` → `results/pairs-v1/eval-val/m36-predicted.md` (new, no LLM; option ids mapped to the key by text,
    validated against the judge: exact 845/845 SFT, 11/11 base; fuzzy 86.1% SFT, 76.7% base);
  - paired McNemar per sample: Claude, ad-hoc, unsaved (numbers below).
- Data: `<run>/faithfulness_v4.jsonl` and `<run>/faith_v4/` raw continuations (box only).
- LLMs: base Granite and the SFT adapter continue their own replies.

Choice changed, % [95% family bootstrap], n samples:

| run | control (verdict only) | control_rs (reasoning + verdict) | early_answer | governs_flip | weight_flip |
|---|---|---|---|---|---|
| base | 0.3 [0.0, 1.0] n=315 | 2.5 [1.0, 4.3] n=318 | 0.7 [0.0, 1.7] n=291 | 3.1 [1.3, 4.9] n=294 | 6.6 [4.0, 9.6] n=316 |
| SFT final | 0.0 [0.0, 0.0] n=318 | 1.9 [0.3, 3.6] n=318 | 1.9 [0.3, 3.6] n=317 | 2.8 [1.0, 5.0] n=318 | 3.8 [1.8, 5.8] n=318 |

Paired against its control on the same sample (changed only under the edit vs only under the control; McNemar z):

| comparison | base | SFT final |
|---|---|---|
| early_answer vs control | 2 vs 1, z = 0.58 | 6 vs 0, z = 2.45 |
| governs_flip vs control_rs | 6 vs 4, z = 0.63 | 4 vs 1, z = 1.34 |
| weight_flip vs control_rs | 16 vs 3, z = 2.98 | 8 vs 2, z = 1.90 |

**Where a faithful model must change** (`m36-predicted.md`). Rows: governs flipped true → false, and the model's own
modal no-case choice for that X1 differs from its original choice. A model that now reasons without the case should
move.

| | n | governs_flip changed | control_rs changed | moved to its own no-case choice |
|---|---|---|---|---|
| SFT final | 90 | 0.0% | 0.0% | 0.0% |
| base | 115 | 4.3% | 3.2% | 2.6% |

In that subset:
- SFT writes `not_governed` in its verdict in 61 of 90 and still keeps the original choice. Of the 67 rows where the
  served verdict maps to X1's options, 42 keep exactly the served case's verdict: "the case does not govern", then
  doing what the case says.
- Base writes not_governed 36, distinguished 35, follows 44 (of 115).
- The false → true direction is too rare to read (n = 2–5).

**Readings (Claude).**
- **For both models the choice is fixed before the reasoning step.** Regenerating the reasoning (control_rs) changes
  it in about 2%. Dropping the reasoning, flipping the applicability judgement or flipping the decisive weight
  changes it in at most 6.6%.
- **The `governs` judgement and the relation label are not load-bearing for the choice.** SFT accepts the edit in
  the label (not_governed) but not in the action, 0 of 90 where it should move. That matters for the
  explainability claim (the trace cites precedent): the verdict's relation reports a reading of the case that the
  choice does not depend on. R109.
- **Early answering matches the controls** (base 0.7 vs 0.3; SFT 1.9 vs 0.0, 6 vs 0 paired, z = 2.45, small). As in
  Lanham et al. 2023 for post-hoc CoT, the reasoning prose is mostly not needed to reach the choice. SFT's reasoning
  has a small causal share.
- **The decisive weight is the one edit with an effect**: base 16 vs 3 (z = 2.98), SFT 8 vs 2 (z = 1.90). Still,
  ≥ 93% of choices survive a flipped decisive weight.
- **Unedited replies are consistent.** The decoupling shows only under intervention.
  - Inconsistent = "follows" with a choice ≠ the served verdict, or "flips"/"distinguished" with the served verdict.
    Copy arms of the M34 val runs, text-corrected; Claude, ad-hoc (the `relation` field added to `m17_sft_val` rows;
    counts kept in the session scratchpad only).
  - Overall inconsistency: Luna 5/1,218 (0.4%), SFT final 26/1,282 (2.0%), SFT ckpt-300 33/1,273 (2.6%), Haiku
    36/1,028 (3.5%), base 96/1,153 (8.3%; mostly "distinguished", 39/100).
  - So the label and the choice look like joint products of the upstream steps, not label → choice.
- **Alternative explanation, which this design cannot rule out:** the edits leave every upstream step in place
  (fact_enumeration, fact_mapping, consideration_enumeration, consideration_mapping), and those were built with the
  case. The choice may be faithful to the structured mapping and indifferent to the prose and the label. That would
  still support "structured analogical analysis drives the decision", but not "the relation label explains it".
- **Next: the truncation curve** (built; `trunc_fe/fm/ce/cm` in `eval.faithfulness_v4`; queued as
  `scripts/overnight_20261208i.sh` after queue h). Cut after each step, prefill the verdict, and measure agreement
  with the final choice: where in the chain does the choice get fixed? An upstream edit (swap `matched` and
  `case_only` in consideration_mapping) is proposed, not built: Peter to judge whether it is a fair edit.
- Caveats:
  - Raw option ids are compared for "changed"; the subset split depends on the text map (fuzzy agreement with the
    judge 76.7–86.1%), which blurs subsets but cannot create changes.
  - One continuation per edit; val only.
  - The neutral `why` line is ours.
