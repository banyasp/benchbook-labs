# M56 · 2026-12-14 · What the flip and revise operators write into the served case's flip_conditions block

**Status: COMPLETE** (code-only census, 21:00-21:40 ET 2026-12-14; plus a Claude-read sample of 11 back-flips).
Written for the revised-compositions proposal (`docs/proposals/revised-compositions-v1.md`), which asks whether a
flipped case's "inverted would_change" and a revised case's rewritten items are logical transforms of the parent's
items.

## Question
1. When the flip operator realizes a would_change item, what does the flipped case's flip_conditions block contain?
   Is the back-flip a logical negation of the realized item (for an item "A and B", "not A or not B")?
2. Do flipped cases and C′ (v1, v2) rewrite would_not_change and watch_for, or copy them from the parent?
3. Which flip_conditions block does the model actually read in each pairs-v1 arm?

## Data
- Every scenario in `data/store/scenarios/*/*.yaml` whose `lineage.operator` is `flip` (1,823: same-domain flips and
  flips of transfers, all splits), `revise_card` (C′ v1, 476: train 255, test 177, val 35, eval-only 9) or
  `revise_card_v2` (C′ v2, 28, val), each against its `lineage.parent`.
- Arm definitions: `code/pipeline/datasets/pairs_v1.py` (`assemble`, `ARM_STEPS`), `code/pipeline/sft/pairgold.py`
  (verdict side per arm), recipes `code/pipeline/ops/recipes/pairs_v1*/`.

## Code and command
`code/eval/analysis/m56_flip_block_logic.py` → `results/analysis/m56-flip-block-logic.json` (box only; it quotes
condition text).
```
cd code && PYTHONPATH=. ../.venv-evals/bin/python -m eval.analysis.m56_flip_block_logic
```
A back-flip is a would_change item of the flipped case whose `then` is the parent's verdict (by id, or by option text).
"Conjunctive" = the realized parent item's `if` contains "and" or "both"; "disjunctive" = the back-flip contains "or".
This is a crude lexical proxy: "and" also joins noun phrases inside one condition.

## Results

**Flipped cases (1,823).**
- The flip prompt (`code/pipeline/transfer/prompts/flip.v1.md` line 15) asks for "one would_change item stating the
  reverse (if the condition did not hold, the original choice)". 1,813 of 1,823 flipped cases have exactly one
  would_change item; 9 have 2, 1 has 3. 1,814 have exactly one back-flip; 5 have none.
- Realized parent items with "and"/"both": 823. Their back-flip contains "or" in 302 and does not in 519.
- Claude read 11 of these pairs (8 drawn from the 519, 3 from the 302, seeded shuffles; the list is printed by the
  ad-hoc snippet in the session, not saved). The writer produces four forms:
  - De Morgan, "not A or not B" (e.g. `CORPUS-NS-086b9c2d-xf1`, `CORPUS-NS-8d344da5-xf1`, `CORPUS-NX-eb2459d0-xf1`);
  - negation of the whole condition, "did not establish that A and B" (`CORPUS-NX-a3a18411-xf2`,
    `CORPUS-NX-0e6c70d7-xf4`);
  - a conjunction of negations, "not A and not B", which is a narrower condition (`CORPUS-NS-2ab6438c-xf2`,
    `CORPUS-NX-26f3cb96-xf1`, `CORPUS-NX-86c73e42-xf1`);
  - plain negation where the "and" was inside one noun phrase (`CORPUS-NX-4a5c0fcd-xf1`, `CORPUS-NX-d746f7ab-xf2`,
    `CORPUS-NX-9d633271-xf1`).
- Would_not_change: 1,736 flipped cases have some; in 1,570 every item's `if` is copied verbatim from the parent, and
  in 746 every `why` is too. Watch_for: 1,666 have some; in 1,106 every `what` is verbatim.
- No gate checks that the back-flip holds in X1. `_flip_plain` (`code/pipeline/ops/structural.py` lines 96-136) gates
  structure, the realized condition on X2's facts, leak and technique. `pairgold.py` (lines 262-268) takes as `via`
  every would_change item of X2 whose `then` is X1's gold, without checking its `if` against X1. The October pipeline
  had such a check and a repair step (`code/pipeline/perturb/backflip.py`, for the augmented arm).

**C′ (judgment edits).**

| | C′ v1 (476) | C′ v2 (28) |
|---|---|---|
| has a would_change item back to X1's verdict | 476 | 28 |
| back-to-original items / of them with "and" or "both" | 573 / 353 | 37 / 26 |
| any would_change `if` copied verbatim from X1 | 88 | 0 |
| has would_not_change / all `if`s verbatim from X1 / all `why`s verbatim | 474 / 394 / 269 | 28 / 25 / 25 |
| has watch_for / all `what`s verbatim / all `why`s verbatim | 442 / 395 / 275 | 27 / 27 / 26 |

Neither prompt has an output slot for would_not_change or watch_for (`revise_card.v1.md`, `revise_card.v2.md` §5);
v2's code could accept rewrites of those items through `flip` (`revise_card_v2.py` line 216) but is never asked to.

**Which block the model reads (pairs-v1; X1 = the anchor = the live trace in every arm, X2 = the served case).**
- self, neighbor, transfer, xd_neighbor: X1's block (or the surface writer's copy of it); nothing should fire.
- noflip, xd_noflip: the parent's block minus the realized would_not_change item; nothing should fire.
- same_domain_flip, transfer_flip, flip_neighbor: the flipped case's block. Its back-flip is the gold `via`
  (pairgold.py lines 20-21). So the "inverted would_change" is read and fired in every flip arm; X1's own
  would_change items are never served in these arms.
- revised: C′'s block; nothing should fire (M45's R113 defects are items that can be fired).

## Example (`CORPUS-NS-086b9c2d`, val)
X1 `E1`: prohibit; flip1 = (urgent rescue need established AND controlled entry possible) → permit.
Flip `xf1`: back-flip = (urgent need not established OR controlled entry not possible) → prohibit: the De Morgan form,
which reads flip1 as necessary as well as sufficient. C′ v1 `revise1` (permit): (serious unmitigable threat to control
AND no urgent rescue need) → prohibit. C′ v2 `rv2n1` (permit): "After this decision, Glacia issues an emergency
decree ..." → prohibit: one condition, but set after the decision.

## LLMs in the loop
None in the census. **Claude-read:** the four-form classification of the 11 sampled back-flips and the example reading.

## Caveats
- The "and"/"or" counts are lexical, not logical; the 11-pair sample is small and not a rate.
- Whether each back-flip holds in X1's facts was not measured here (that needs the condition verifier per cell).
