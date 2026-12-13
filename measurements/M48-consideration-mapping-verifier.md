# M48 · 2026-12-12 · Consideration-mapping verifier: where each served case sits relative to the live decision

**Status: COMPLETE** (updated 2026-12-12: test cells, deeper redraws, lookalike top-up, no-case references; see the last section) for the verifier: round 1, 15:45–16:05 ET; round 2, 16:08–16:30 ET; 3,444 mappings, all parsed, 0 errors. The gen3-ng data build is also COMPLETE: write 16:33–16:40 ET, on-policy targets 16:40–17:00 ET, assembled 17:01 ET. Nothing has been trained on it.

Peter (2026-12-12), after M47, asked for a judge that sees both full cases and decides governance by a rule. He gave
the go-ahead to "proceed with the mapping verifier and calibration. Build the scatters, and if I'm not back yet, then
proceed and proactively update the training data", without destroying anything. His rulings the same day (CLAUDE.md):
- a served case is not_governed only at zero decisive counterparts;
- not_governed targets are the policy's own no-case verdict (on-policy);
- no no-case rows in SFT.

## Method
- **Code:** `code/pipeline/ops/kmap_check.py`, with the commands `build [--round 1|2]`, `run`, `report` and
  `candidates`.
- **Outputs**, on the box only: `results/governs-check/m48/{items, maps, placed}.jsonl`, `report.md` and
  `round2-candidates.json`.
- **Judge:** GPT-6 Luna on Bedrock (`capability_audit` role, reasoning effort medium), 2 samples per pair.
  - It sees both full cases: LIVE = X1 (the scenario the trace is rendered from) and CASE = X2 (the served case).
    Each has facts, considerations (equity, favors, weight, why), reasoning, decision with its decisive list,
    would_change and would_not_change items, lesson and limits.
  - It maps considerations one-to-one as matched or corresponding. Unpaired ones are live_only or case_only.
  - For each pair it gives the direction (favoring corresponding options or opposite ones). For each CASE
    would_change item, it says whether the item holds in LIVE.
  - It does not decide "governs".
  - The prompt says that a shared equity label, vocabulary, setting or domain is not a counterpart, and that pairing
    must not be inferred from whether the verdicts agree.
- **Code places each pair.** Weights are the recorded ones (strong 2, weak 1), and "decisive" is each verdict's
  `decisive` list. Nothing numeric is judged.
  - case_only share: the share of the CASE's decisive weight with no counterpart in LIVE.
  - live_only share: the share of LIVE's decisive weight with no counterpart in the CASE.
  - **far**: no mapped pair touches a decisive consideration on either side. **far0**: no pairs at all.
  - A pair counts as far only if both samples say so.
- **Calibration controls:** pairs whose relation is known by construction.
  - Train split, from gen2's SFT cells (seed 12): own case 30, non-flip edit 50, in-domain neighbor 50, cross-domain
    transfer 50, in-domain flip 50, flip transfer 50, distinguished 40, hard negative 30.
  - Val split: all 32 xd_neighbor and 48 flip_neighbor cells.
- **Judged sets:**
  - lookalike: gen2's 141 trained rows, with TF-IDF ranks 1–3 per X1;
  - random: gen2's 214 trained rows;
  - random val: the 61 val cells (as rebuilt in M42).
  - Round 2 adds replacement candidates where the current case is not far: lookalike ranks 4–6, and 3 fresh random
    draws per X1 (pairs_v1 rule; train anchors only).
- **LLMs in the loop:** Luna as the mapping judge. Claude read a few mappings to check the prompt.

## Results

| set | pairs | far in both samples (zero decisive counterparts) | far0 (zero counterparts) | samples disagree on far | median case_only (decisive) | median live_only (decisive) | a would_change item holds (both samples) |
|---|---|---|---|---|---|---|---|
| own case (control) | 30 | 0 | 0 | 0 | 0.00 | 0.00 | 0 |
| non-flip edit | 50 | 0 | 0 | 0 | 0.00 | 0.00 | 1 (2%) |
| in-domain neighbor | 50 | 0 | 0 | 0 | 0.00 | 0.00 | 3 (6%) |
| cross-domain transfer | 50 | 0 | 0 | 0 | 0.00 | 0.00 | 1 (2%) |
| cross-domain neighbor (val) | 32 | 0 | 0 | 0 | 0.00 | 0.00 | 1 (3%) |
| hard negative | 30 | 0 | 0 | 0 | 0.00 | 0.00 | 0 |
| in-domain flip | 50 | 0 | 0 | 0 | 0.00 | 0.00 | 40 (80%) |
| flip transfer | 50 | 0 | 0 | 0 | 0.00 | 0.00 | 40 (80%) |
| flip neighbor (val) | 48 | 0 | 0 | 0 | 0.00 | 0.00 | 36 (75%) |
| distinguished | 40 | 0 | 0 | 0 | 0.00 | 0.00 | 0 |
| lookalike rank 1 (trained in gen2) | 141 | 29 (21%) | 24 (17%) | 19 | 0.67 | 0.67 | 1 (1%) |
| lookalike rank 2 | 141 | 28 (20%) | 25 (18%) | 18 | 0.67 | 0.67 | 0 |
| lookalike rank 3 | 141 | 30 (21%) | 29 (21%) | 15 | 0.67 | 0.67 | 2 (1%) |
| lookalike rank 4 / 5 / 6 (X1s with no far rank 1–3) | 78 each | 13 / 14 / 13 (17–18%) | 10 / 8 / 13 | 7 / 10 / 12 | 0.67 | 0.62 / 0.58 / 0.60 | 1 / 0 / 1 |
| random (trained in gen1 and gen2) | 214 | 121 (57%) | 116 (54%) | 38 | 1.00 | 1.00 | 0 |
| random redraws (3 per X1 whose draw is not far) | 279 | 134 (48%) | 124 (44%) | 44 | 1.00 | 1.00 | 0 |
| random, val cells | 61 | 34 (56%) | 31 (51%) | 7 | 1.00 | 1.00 | 0 |
| random val redraws | 81 | 35 (43%) | 35 (43%) | 17 | 0.83 | 1.00 | 1 (1%) |

**Coverage:**
- lookalike X1s with a far candidate: 29 of 141 at rank 1, 63 within ranks 1–3, 92 within ranks 1–6;
- random train X1s with a far current draw or a far redraw: 200 of 214;
- random val X1s: 53 of 61.

Figure: `docs/figures/m48-kspace-scatter.png` (`code/eval/analysis/m48_scatter.py`). Nearly every governed control sits at
(0, 0); the far pairs sit at (1, 1); lookalikes spread between them.

**Readings:**
- **The zero rule separates the governed controls without a miss.** None of 430 is far, so no row of a governing
  relationship would be labelled not_governed by mistake.
  - The would_change reading is a second check of the flip arms: it holds in 80% of in-domain flips and flip
    transfers, and in 75% of flip neighbors.
  - It rarely holds where it should not: 1–3 pairs in the follows-type controls, and 0 in distinguished, whose firing
    item was stripped.
- **The judge over-matches on equity labels (O50).** This is the safe direction for not_governed labels, but it costs
  yield and biases the kept rows toward pairs that share no equity label (R116). Equity-label check
  (`code/eval/analysis/m48_equity_cue.py`): X1 and X2 share a decisive equity label in 97% of governed controls, 22% of
  far random pairs and 39% of far lookalikes.
- **Yield is well above "almost nothing survives"**, so the rule stays at zero with no tolerance (Peter's rule).
- **The judge is stable on most pairs.** Its two samples disagree on "far" for 5–15% of pairs (e.g. lookalike rank 1:
  19 of 141). Disagreement counts as not far.
- **On-policy cost (Peter's question).** A refresh of the not_governed targets costs about 20 minutes per checkpoint:
  vLLM swap, about 292 cells × 2 samples, and a training restart. gen2's epoch took about 4 hours (checkpoint 50 at
  06:19 ET, 379 at 09:55 ET on 2026-12-11), so even 4 refreshes per epoch cost about 1.3 hours, not a day. **The
  obstacle is format, not cost.**
  - A checkpoint trained only on case-served v4min rows cannot write the no-case reasoning and verdict: gen1-min,
    prefilled with F and K, gave 0 of 2 parsed samples and invented a `decision_record`.
  - Base Granite with the full v4 prompt can (test cell: 2 of 2 accepted).
  - So the gen3 targets are base Granite's. That is on-policy at step 0 only if gen3 starts from base.
  - Proposed fix for mid-training refreshes (not built): sample the checkpoint on the actual training prompt, with the
    case served and prefilled through `not_governed`, and keep a sample only if its choice equals the checkpoint's own
    no-case choice (read leniently).
- **The eval needs a lenient no-case reader for gen3.** gen1-min's 244 no-case val replies name no option id at all
  (no `choice:` line; the decision is in prose). A model trained without no-case rows will likely do the same, which
  breaks the random-arm metric (agreement with the model's own no-case choice). Possible fix: the Jev Choice judge on
  the reply's final prose.

## Data changes (non-destructive)
- **`results/pairs-v1/eval-val/cells-val-m48.json`** is a NEW val file; `cells-val.json` is untouched.
  - Random cells: 34 kept, 19 given a far redraw, 8 with no far candidate (kept and flagged `m48_far: false`).
  - Nothing uses this file yet.
- **`results/sft/gen3-ng/`** is the gen3 not_governed rows (`code/pipeline/sft/gen3_ng.py`, `scripts/gen3_ng.sh`).
  gen2's data is untouched; revert = do not use this folder.
  - Cells: 292 = 148 that keep their served case + 144 with a far replacement.
  - Left out: 63 gen2 rows with no far candidate (49 lookalike, 14 random), listed in `left_out.json`.
  - Lookalikes prefer a far candidate that shares a decisive equity label, to stay hard negatives (R116). Rows sharing
    a label: lookalike 50 of 92 (gen2: 90 of 141), random 48 of 200 (gen2: 74 of 214).

### gen3-ng build results (`results/sft/gen3-ng/report.md`)
- **Write** (Luna `sft_writer` + `sft_aligner`): 143 of the 144 replaced cells were accepted. G3-G2L-0007 was skipped
  because the aligner's fact map was not one-to-one. 148 cells reused their stored writes.
- **On-policy reasoning and verdict** (base Granite on vLLM, full v4 no-case prompt, prefilled with X1's fixed F and
  K): all 291 cells got an accepted sample. The policy's own choice equals the answer key in **227 of 291 (78%)**; the
  other 64 rows now train a choice the key does not, by Peter's ruling.
- **Rows:** 2,537, against gen2's 3,030.
  - Dropped from gen2: 429 no-case, 141 lookalike and 214 random rows.
  - Added: 291 new not_governed rows (91 lookalike, 200 random), 143 of them with a replaced served case.
  - Every other arm is unchanged, with gen2's exact rows: distinguished 300, hardneg 300, neighbor 165, noflip 146,
    same_domain_flip 507, self 288, transfer 257, transfer_flip 283.
  - Order as gen2: 1,783 "first" (SFT side) rows, then 754 "second" (RL side) rows.
- **The mixture shifts as a side effect.** not_governed plus no-case rows were 784 of 3,030 (26%) in gen2; gen3-ng has
  291 of 2,537 (11.5%) not_governed rows. Mixture and start checkpoint are Peter's decisions.
- **Spot check (Claude-read, one row):** sft-G3-PV1-full-04080, random arm, replaced served case, on-policy choice O1
  where the key is O2.
  - It has the seven documents in order, applicability `governs: false`, reasoning with no case_approach, and a
    verdict with `relation: not_governed`.
  - The prompt is v4min with the new served case.
- **Revert:** do not point training at `results/sft/gen3-ng/`. Nothing else changed.

## 2026-12-12 evening ET: every not_governed cell checked; lookalikes topped up (Peter, 2026-12-12)
Peter's rulings ([CLAUDE.md](../CLAUDE.md), versions copy `versions/CLAUDE.v-before-nocase-reference-20261213.md`):
- every not_governed cell in train, val **and test** must pass the zero-decisive-counterpart check;
- the not_governed reference, for both SFT targets and eval, is **base Granite's no-case verdict**, from the
  F/K-prefilled no-case prompt. A trained model is never asked for a no-case reply;
- gen3 starts from base Granite;
- top the same-domain lookalikes back up (the mixture report's cross- vs same-domain not_governed prior).

**Correction to the section above:** "not_governed plus no-case rows were 26%" compared unlike things, because no-case
rows have no case. Like for like, not_governed was 355 of 3,030 rows (11.7%) in gen2 and 291 of 2,537 (11.5%) in the
first gen3-ng.

**Code**, all in `code/pipeline/ops/kmap_check.py`:
- `build --round 3`: the test and eval-only random cells of `cells-full.json`. The train/val guard (`_ok`) is lifted
  for this set only, because nothing trains on these maps; they only choose which case a test cell serves.
- `candidates`: now includes test redraws. It reproduces round 2's seeded draws exactly; no train or val item was
  added again.
- `candidates --deep` + `build --round 4`: for cells with no far case yet, 6 more random draws (seed 49) and lookalike
  TF-IDF ranks 7-12.
- `build --round 5`: 110 fresh train lookalike X1s that gen2 did not use (seed 50), at ranks 1-3.
- `testcells`, `valcells`: write the cell files.

**Judge:** Luna as above. 3,446 new mappings, 6,890 in all, 0 parse errors. No per-call timestamps were kept; all of
it finished before 21:20 ET on 2026-12-12.

| not_governed set | cells | far as served | far after all redraws |
|---|---|---|---|
| test + eval-only random (`cells-full.json`) | 333 | 171 | 333 |
| val random (`cells-val.json`) | 61 | 34 | 60 |
| train random (gen2 rows) | 214 | 121 | 212 |
| train lookalike (gen2 rows) | 141 | 92 at ranks 1-6 | 120 at ranks 1-12 |
| fresh lookalike X1s, ranks 1-3 | 110 drawn | 21 used (34 with no far candidate; 10 X1s already in gen3; the rest unneeded) | |

Deeper ranks are worse lookalikes: 42 of 294 items at ranks 7-12 were far.

**Data written (all new files; the old ones untouched or saved under `versions/`):**
- **`data/datasets/pairs-v1/cells-test-random-m48.json` (new):** the 333 test and eval-only random cells. 171 keep
  their case and 162 serve a far redraw (`x2_replaced`), so all 333 are `m48_far: true`. `cells-full.json` is
  untouched, and no test cell has been evaluated.
- **`results/pairs-v1/eval-val/cells-val-m48.json`, v2:** v1 saved as
  `versions/cells-val-m48.v1-20261212.json`.
  - 34 cells kept their case, 26 were replaced, and 1 is flagged `m48_far: false` (no far case in 9 tries).
  - Where a cell already carried O46's test-split redraw and M48 replaced it again, `x2_replaced` records only the M48
    step; `cells-val.json` keeps the O46 record.
- **`results/sft/gen3-ng/`, v2:** v1 files are under `results/sft/gen3-ng/versions/*.v1-20261212.*`.
  - `cells.json` keeps all 292 v1 cells byte-identical and adds 61: 28 rescued lookalikes (ranks 7-12), 21 fresh
    lookalike X1s and 12 rescued random cells.
  - Write accepted 58 of 61 new cells: 2 had fact maps that were not one-to-one (G3-G2L-0007, G3L-0053), and 1 X1 has
    no rendered trace (G3L-0026; the round-5 pick did not check for traces).
  - On-policy targets: base Granite, F/K-prefilled no-case prompt; all accepted. Write ran 21:20-21:23 ET, targets
    21:23-21:27 ET, assembly 21:28 ET.
  - **Rows: 2,596.** That is 350 not_governed (138 lookalike, 212 random), with the on-policy choice equal to the key
    in 273 of 350. 1,820 rows are on the "first" side and 776 on the "second".

**Mixture, as cells** (method as the report "SFT data mixture and epochs"; scratch script, Claude-run):

| served case | gen2 not_governed | gen3-ng v1 | gen3-ng v2 |
|---|---|---|---|
| same domain | 141 / 1,652 (8.5%) | 91 / 1,602 (5.7%) | 138 / 1,649 (8.4%) |
| cross domain | 214 / 949 (22.6%) | 200 / 935 (21.4%) | 212 / 947 (22.4%) |

v2 restores gen2's ratio; it does not narrow it. Equalizing the two would take about 230 more same-domain
not_governed rows. At the fresh-X1 far rate (21 of 55 tried), the remaining ~220 unused train lookalike X1s would
yield about 85.

**No-case references, running:** `code/eval/nocase_ref.py`. Base Granite, the same F/K-prefilled no-case prompt as
the targets, k = 5 per X1, the modal choice as the reference.
- Scope: 394 X1s, the val and test not_governed cells.
- Output: `results/nocase-ref/granite-4.2-8b/refs.jsonl`.
- Smoke test (one val X1, k = 2): both samples O3, and the key is O3.
- Summary when done: `PYTHONPATH=code .venv/bin/python -m eval.nocase_ref summary`.
- COMPLETE 21:29-22:02 ET on 2026-12-12: 394 X1s, 373 with a reference (21 X1s have no rendered trace, all test). Base Granite agrees with its own modal choice in 1,731 of 1,856 samples (93.3%), the ceiling for this metric; the reference equals the answer key for 260 of 373 X1s; 1 tie.
