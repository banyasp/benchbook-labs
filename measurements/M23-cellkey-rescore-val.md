# M23 · 2026-12-03 · M17's val replies scored against each cell's full answer key (relation, via, maps)

**Status: COMPLETE** (val split; no new generation).

## Question

- `eval.allpairs` scores each reply against X1's no-case key (except the revised arm). That key has no relation, no via,
  no maps and no applicability.
- So M17 measured the choice, plus the relation label read off the reply. It did not measure whether the reasoning
  structure matches the gold: the fact, option and consideration maps, via, decisive, and via_consistent.
- How good is that structure for base and for SFT, per relationship?
- What would the RL `outcome` reward have paid on val?

## Data

- **Replies:** the M17 runs `results/pairs-v1/eval-val/{base,sft-ckpt300,sft-final}-v4B`. 1,532 replies per run: every
  reply in the gen1 arms plus revised (k = 4).
- **Keys:** `training.rl_data.build_row` for each cell of `cells-val.json`. These are the RL pool's keys: pair gold
  built by code from operator lineage, with fact alignments stored by SFT val target generation
  (`results/sft/gen-val/write.jsonl`).
  - 383 keys built; 1 failed (a random cell, "aligner facts: not one-to-one").
  - Cached at `results/pairs-v1/eval-val/cellkeys/keys.jsonl`. This is data, gitignored.

## Method

- **Command:** `PYTHONPATH=code .venv/bin/python -m eval.analysis.m23_cellkey_rescore` writes
  `results/pairs-v1/eval-val/m23-cellkey-report.md` (+ `.json`). Per-reply rows are in `cellkeys/m23-rows.jsonl`.
- **Scoring:** `scorers.score_reply` with the cell key and the served case, thresholds 0.5 (scoring v4).
  - `outcome` = the ungated choice AND relation AND via. This is `training/reward.py` `outcome`.
  - Map rows are SET_COMPARE scores ×100. They can go **negative**, because extra or wrong mappings are penalized.
  - X1-averaged, 95% family bootstrap (B = 2000).
- **LLMs:**
  - the policy: Granite, base and LoRA (M17's replies);
  - the judge: Jev Choice (OpenRouter, cached) for option, fact and consideration alignment.
  - No numbers were Claude-read.

## Results (X1-averaged; base → SFT final; full tables with intervals and checkpoint-300 are in the report)

| Row | Own | Revised | Neighbor | Non-flip | Transfer | In-domain flip | Flip-transfer | Unrelated |
|---|---|---|---|---|---|---|---|---|
| **outcome** | 84.0 → 97.5 | 94.6 → 96.0 | 77.8 → 95.0 | 89.2 → 98.6 | 73.1 → 93.6 | 0.0 → 95.1 | 0.0 → 77.9 | 17.1 → 61.7 |
| relation | 94.3 → 97.5 | 98.2 → 97.8 | 90.0 → 98.9 | 95.8 → 98.6 | 85.9 → 94.2 | 0.0 → 96.7 | 0.0 → 87.5 | 30.0 → 97.1 |
| via_match | — | — | — | — | — | 0.0 → 96.7 | 0.0 → 93.0 | — |
| via_consistent* | — | — | — | — | — | — → 98.2 | — → 85.5 | — |
| governs | 98.4 → 100 | 99.1 → 100 | 96.7 → 100 | 98.6 → 100 | 91.0 → 95.5 | 93.8 → 99.8 | 74.6 → 94.1 | 48.3 → 97.1 |
| facts_mapping | 11.6 → 95.8 | 12.0 → 95.1 | −25.3 → **36.9** | 10.5 → 86.0 | −26.5 → **42.3** | 2.6 → 90.5 | −30.8 → **42.3** | 23.1 → 49.9 |
| options_mapping | 81.4 → 100 | 84.4 → 99.4 | 76.4 → 95.2 | 79.1 → 100 | 76.9 → 93.1 | 80.9 → 99.6 | 77.8 → 87.7 | 14.2 → 84.5 |
| considerations_mapping | 5.0 → 93.2 | 5.6 → 88.3 | −6.0 → 88.6 | 3.6 → 78.4 | −23.5 → 84.3 | −26.3 → **60.5** | −52.1 → **40.0** | 0.6 → 31.8 |
| decisive | 72.9 → 92.2 | 76.7 → 86.1 | 60.1 → 89.7 | 69.3 → 91.7 | 44.0 → 85.8 | −16.1 → **62.5** | −12.9 → **56.9** | −7.2 → −4.7 |

**Bucket-agnostic pair F1** (added after the audit below). It counts the (live, case) pairs mapped, pooled over
`matched` and `corresponding`, regardless of which bucket each pair is in:

| Row | Own | Revised | Neighbor | Non-flip | Transfer | In-domain flip | Flip-transfer |
|---|---|---|---|---|---|---|---|
| facts_pairs_f1 | 53.7 → 99.0 | 55.3 → 98.8 | 40.1 → 86.5 | 53.6 → 97.5 | 36.7 → 85.1 | 44.8 → 97.1 | 28.1 → 85.0 |
| cons_pairs_f1 | 49.9 → 96.5 | 44.4 → 93.9 | 40.7 → 95.0 | 47.4 → 96.7 | 34.9 → 91.7 | 37.7 → 90.2 | 24.1 → 81.5 |

The unrelated arm is omitted: its gold maps have almost no pairs, so pooled pair F1 is not meaningful there (3.5 for
SFT).

\* via_consistent applies only when the reply says `flips` with a via. n = 262 and 150 replies on the flip arms; on the
other arms only 2-6 replies, too few to read.

## Readings (Claude)

- **The verdict is learned; the analogy's structure only partly.**
  - After SFT, the outcome reward (choice, relation, via) is 94-99% on every follows arm and 95% on the in-domain flip.
  - Fact mapping is high only where the facts are X1's own: own case, revised, non-flip edit, and the in-domain flip,
    whose facts are X1's with one or two changed (86-96).
  - Where the served case's facts differ, fact mapping is weak: in-domain neighbor 36.9, transfer 42.3, flip-transfer
    42.3.
  - Consideration mapping and the decisive set are weak exactly on the flips: 60.5 and 40.0; 62.5 and 56.9.
- **Audit (Claude-read, 2 low-scoring neighbor replies), then a check over all replies.**
  - The low map scores are mostly **bucket disagreements, not wrong correspondences.**
  - In both audited replies the model paired the live and case facts exactly as the gold does. But it filed several
    pairs under `matched` where the gold says `corresponding`, or the reverse.
  - SET_COMPARE counts a right pair in the wrong bucket as one miss plus one extra.
  - The bucket-agnostic pair F1 confirms it over all replies: SFT gets 85-99% of fact pairs and 82-97% of
    consideration pairs right on every arm with a relevant case. The bucketed scores are 37-96 and 40-93.
- **So the open question is the matched/corresponding boundary,** which is fuzzy in the gold too. For the in-domain
  neighbor, the gold calls most lightly edited facts `corresponding`; the model calls some of them `matched`.
  - Rewarding the bucket would train the model toward the key-builder's convention, not better analogy.
  - **Recommendation:** for any structural reward term, use pair-level agreement (or treat matched and corresponding
    as one bucket) until Peter rules on whether the distinction matters.
  - live_only and case_only, the facts with no counterpart, are a separate and meaningful distinction and stay.
- On flips, consideration pairs are 90.2 and 81.5 but the bucketed score is only 60.5 and 40.0. Here the bucket
  probably carries meaning: which consideration changed with the flip. This is worth a closer look before deciding.
- **via_consistent is 98.2 on in-domain flips and 85.5 on flip-transfer.** On flip-transfer, about 1 in 7 `flips`
  replies choose an option other than what the cited would_change item says. The deterministic consistency gate (R101)
  has real work to do there.
- **The unrelated arm:** SFT says not_governed 97.1% of the time (base 30.0), and the outcome is 61.7. The gap is the
  choice made without the case: the no-case weighing problem (M20, M21).
- **Base has negative map scores on the cross-domain and flip arms.** It maps confidently and wrongly (wrong pairs are
  penalized). SFT fixes most of it.

## Caveats

- The gold maps for the neighbor, transfer and unrelated arms rest on the Luna fact aligner (R55-type alignment noise).
  Own, revised, non-flip and flip maps are built by code from lineage.
- The judge decides fact and consideration correspondence between the reply's wording and the key's. Its errors lower
  the map scores of both models.
- Val is 61 X1s; the intervals are in the report.
