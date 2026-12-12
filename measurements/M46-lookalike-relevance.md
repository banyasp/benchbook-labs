# M46 · 2026-12-12 · Are gen2's lookalike (and random) served cases actually unrelated? No check enforces it

**Status: COMPLETE** (code only). Prompted by Peter's question (2026-12-12): how do we make sure lookalike cases are
truly not governing, and do we enforce no overlap between considerations?

## How the lookalike cells are drawn
- Builder: `code/pipeline/datasets/lookalike.py` → `data/datasets/pairs-v1/cells-lookalike.json` (544 cells).
- For each X1, candidates are the anchors in the **same domain** from **another family**. A family is one source event
  or document; its anchors (E1, E2, …) are different decision points from that same event. Other family therefore
  means another event, so the served case is a different decision.
- Candidates are ranked by **TF-IDF cosine** over the case text (question, facts, options, consideration `why`), and
  the top 1 is served (top 3 kept).
  - TF-IDF scores the words two texts share, weighting rare words up and common words down.
  - Median similarity: 0.118 for lookalike, against 0.016 for the random arm's served case.
- **The builder's own docstring says these are candidates.** It reads: "each needs a 'does the case govern?' check
  (the M33 local panel, conditioned on the case) before it is used with not_governed as the expected relation".
- `governs_check` is `None` in all 544 cells, so the check was never run.
- **Correction (2026-12-12, evening, Claude).** That field was never filled in, but a check did run at the SFT stage.
  `pipeline.sft.pairgold` sends every random and lookalike row to the aligner (GPT-6 Luna, role `sft_aligner`, prompt
  `code/pipeline/sft/prompts/aligner.v1.md`). The aligner answers a binary `governs`, and the row is skipped when it
  says true. Results:
  - every trained row (214 random, 141 lookalike) has `governs: false` (`results/sft/gen1/write.jsonl`,
    `results/sft/gen2/new/write.jsonl`, field `aligner`);
  - 22 gen2 lookalike cells were skipped for "governs".

  The same aligner mapped at least one matched or corresponding consideration (any weight) on 106 of 214 random rows
  and 119 of 141 lookalike rows while still saying "does not govern". So the old gate did not enforce zero overlap;
  M48 replaces it. The title's "no check enforces it" should read "no check enforces zero overlap".
- `pipeline.sft.gen2_cells` took the top-1 cells (train X1 and X2) as they were. gen2 trained 141 lookalike rows with
  gold `not_governed` and X1's gold choice. The SFT target gates (Jev) check the reasoning and the choice, not whether
  the case governs.
- The random arm has no relevance check either, only a draw from another family and, where possible, another domain.

## Measurement
`python3 code/eval/analysis/m46_lookalike_overlap.py` (from the repo root). The equity vocabulary has 32 values; the
most common is `mission_effect`.

| gen2 arm | rows | consideration-equity Jaccard, median | shares a decisive equity with X1 | passes design v2.4 decoy rule (Jaccard ≤ 0.2, no shared decisive equity) |
|---|---|---|---|---|
| lookalike | 141 | 0.33 | 90 (64%) | 30 (21%) |
| random | 214 | 0.17 | 74 (35%) | 122 (57%) |
| transfer (related, for scale) | 257 | 1.00 | 257 (100%) | 0 |
| neighbor (related, for scale) | 165 | 1.00 | 165 (100%) | 0 |

**Findings**
- **Nothing enforces that a lookalike case is irrelevant.** The governs check the builder required was skipped, and
  there is no consideration or equity overlap rule.
- **By design v2.4's own decoy rule, 79% of the lookalike rows would not qualify as unrelated**, and neither would 43%
  of the random rows. 64% of lookalike rows share the equity of a decisive consideration with X1.
- **Equity overlap is a coarse proxy, not proof of governance.**
  - Equities are 32 broad labels, and two unrelated cases can both weigh `mission_effect`.
  - The design says governance is decided on considerations, not on fact or label overlap.
  - So these numbers flag candidates, not mislabels. Some lookalike rows may be cases that govern (a same-domain
    transfer) trained as `not_governed`.
- **What this risks:** teaching "a same-domain case from another event is not relevant" even where its reasoning
  carries over. That is the opposite of the thesis that cases transfer.

## LLMs in the loop
None.

## Caveats
- No reading of any pair was done here. The equity rule is a screen, and only a governs judgment (panel or reader)
  settles a pair.
- Val lookalike cells: none are in `cells-val.json` yet, so no eval number depends on these labels.
