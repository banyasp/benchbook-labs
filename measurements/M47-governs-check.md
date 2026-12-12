# M47 · 2026-12-12 · Governs check on lookalike and unrelated-case pairs (LLM judge)

**Status: COMPLETE** (judge run 13:2x–13:4x ET). Peter (2026-12-12): "Yes, run it", and "the same check should be
applied to the unrelated case as well, because a randomly drawn case with some probability could be governed".
Follows M46 / R115: the lookalike builder required a "does the case govern?" check that never ran.

## Data and method
- Code: `code/pipeline/ops/governs_check.py` (`build`, `run`, `report`). Outputs, on the box:
  `results/governs-check/m47/{items.jsonl, judgments.jsonl, report.md}`.
- Pairs, all train or val, never test or held-out:

  | set | pairs | what |
  |---|---|---|
  | lookalike_top1 | 141 | gen2's trained lookalike rows (gold not_governed) |
  | lookalike_top2 / top3 | 141 / 141 | the other two TF-IDF candidates kept for those X1s (possible replacements) |
  | random_train | 214 | the trained random rows (gen1 and gen2 share them) |
  | random_val | 61 | the val random cells, as rebuilt in M42 |
  | transfer_ctrl | 60 | gen2 transfer rows, seed 12: positive control (should govern) |

- Judge: GPT-6 Luna on Bedrock (`capability_audit` role, as in M33). Two samples of the identical prompt per pair, to
  measure judge stability (Bedrock GPT-6 takes no temperature).
- The prompt shows:
  - the served case in full: facts, considerations with equity / favors / weight / why, reasoning, decision, lesson,
    limits;
  - the live decision's setting, question, options, facts and considerations, with equity and why only. No weights, no
    favors and no verdict, so "same answer" cannot stand in for "governs".
- The question: would a practitioner carry the precedent's decisive considerations and weighing over to this decision?
  The prompt states that domain, setting or vocabulary alone is not relevance, and that a cross-domain case can govern.
- The answer is `yes` / `partly` / `no`, plus the carried-over consideration ids, what the new decision turns on, and
  why. `partly` means some decisive considerations carry over, but the new decision also turns on something the
  precedent does not address.
- 1,516 calls (logged in `results/provenance.jsonl`, stage `m47-governs-check`), 0 errors, 1 unparsed reply.

## Results

| set | pairs | no, both samples | flagged (any yes / partly) | yes / partly, both samples | split |
|---|---|---|---|---|---|
| transfer_ctrl (should govern) | 60 | 1 (2%) | 59 (98%) | 59 (98%) | 0 |
| **lookalike_top1 (trained)** | 141 | 89 (63%) | **52 (37%)** | 37 (26%) | 15 |
| lookalike_top2 | 141 | 88 (62%) | 53 (38%) | 38 (27%) | 15 |
| lookalike_top3 | 141 | 87 (62%) | 53 (38%) | 41 (29%) | 12 |
| **random_train (trained)** | 214 | 195 (91%) | **19 (9%)** | 11 (5%) | 8 |
| **random_val (eval)** | 61 | 55 (90%) | **6 (10%)** | 2 (3%) | 4 |

- **Vote patterns.**
  - transfer_ctrl: yes/yes 55, yes/partly 2, partly/partly 2, no/no 1.
  - lookalike_top1: no/no 89, partly/partly 36, partly/no 15, partly/yes 1.
  - random_train: no/no 195, partly/partly 11, partly/no 8.
  - random_val: no/no 55, partly/partly 2, partly/no 4.
- **Replacements.** Of the 52 flagged lookalike X1s, 40 have a top-2 or top-3 candidate judged `no` twice. 12 have
  none.

**Findings**
- **The judge separates governing from non-governing cases.** It says governs on 59 of 60 transfer pairs, 55 of them
  `yes` twice. The one `no`, PV1-full-05141, is a transfer defect rather than a judge error: the transferred case kept
  its LIMITS line excluding the new kind of decision.
- **About a third of the trained lookalike rows are not clearly unrelated.** 52 of 141 are flagged, but almost all as
  `partly` (only one `yes` vote in 282). A typical flag reads "its analytic-integrity lesson carries over … but its
  decisive weighing does not answer this question": a general principle transfers, while the decisive weighing does
  not.
- **Random draws are mostly clean, but not always.** 19 of the 214 trained random rows (9%) and 6 of the 61 val random
  cells (10%) are flagged, again only as `partly`. Peter's point holds: a random draw can partly govern.
- **The judge is fairly stable.** 0 to 15 split votes per set. The splits mark the borderline pairs.
- **Reading of `partly`:** the served case contributes a generic principle (safety of detainees, tempo, keeping
  established and apparent separate), but not the decisive weighing. Whether that should count as `not_governed` in
  training is a labelling decision (Peter's). The relation set has no "partly".

## LLMs in the loop
- Judge: GPT-6 Luna (Bedrock).
- **Claude-read:** the reading of `partly` and the transfer-defect note come from reading 8 sampled judgments.

## Caveats
- One judge model, two samples. A second model family would show shared blind spots.
- The control is easy: transfer keeps the considerations by construction. There is no gold negative set, so the
  false-flag rate on unrelated pairs is unmeasured.
- Nothing was dropped or relabelled (no-drop rule). The flags are in `judgments.jsonl`.
