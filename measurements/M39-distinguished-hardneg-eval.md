# M39 · 2026-12-11 · Unlisted differences: distinguished and hard-negative val cells

**Status: COMPLETE.** Base Granite complete: 536 of 536 replies, 2026-12-11 05:51–09:44Z (00:51–04:44 ET). gen1 SFT
final complete: 536 of 536, 09:46–10:45Z (04:46–05:45 ET). gen2 adapter (v4min prompt) complete: 536 of 536, 14:56–15:42Z (09:56–10:42 ET) Queue: `scripts/gen2_train_eval.sh`.

## Question
When the served case governs but its flip-condition list does not name the decisive difference, does the model still
reach the other choice ("distinguished")? Or does it copy the case's choice? And, as the balancing control, when a
case lists nothing and the difference is absent ("hardneg"), does it still follow?

## Data
- Cells: `results/pairs-v1/eval-val/cells-val-gen2dist.json`. There are 134 cells: 65 distinguished, 69 hardneg, on
  50 val X1s, with no control row.
  - Built by `pipeline.sft.gen2_cells strip` + `cells` from the val-split source cells in `results/sft/gen-val`.
  - Strip log: `results/sft/gen2/strip-val.jsonl`.
- **Distinguished.** The source is a `same_domain_flip` / `transfer_flip` cell (X1, X2).
  - The served case is X2's case with the fired `would_change` item removed. The strip also removes same-condition
    items, matching `watch_for` items and every counterfactual sentence that states what the case would do if the
    condition held. The decisive-fact sentences (ratio decidendi) stay.
  - Gold is X1's gold, the flip choice.
- **Hardneg.** The source is a `self` / `neighbor` / `transfer` cell whose case has exactly one `would_change` item that
  does not fire. That item is stripped the same way, and gold stays the follows choice.
  - Both arms serve cases with 0 `would_change` items, so the item count is no cue (R110).
- **Leak gate.** Jev Choice asks: "does the record EXPLICITLY state what would be done if the condition held?" A
  stripped case passes when P(yes) < 0.3. On unstripped originals the probe scores 1.0.
- **Served case.** It comes from `results/pairs-v1/eval-val/served-cases-gen2.json`, through the cell's `served_case`
  (`eval.allpairs.served_case`).

## How
```
PYTHONPATH=code .venv/bin/python -m eval.allpairs run --run results/pairs-v1/eval-val/base-v4B-gen2dist \
  --cells results/pairs-v1/eval-val/cells-val-gen2dist.json --model base --mode B --scaffold v4 -k 4 --no-control \
  --max-tokens 8000 --concurrency 6
```
- The scorer is `correct` from allpairs: the verdict choice, translated, equals gold.
- The comparison cells are the same (X1, X2) pairs with the condition listed. They come from
  `results/pairs-v1/eval-val/{base,sft-final}-v4B/samples.jsonl`.
- LLMs: Granite 4.2 8B is the policy. Jev is the strip leak gate and the option aligner, run at cell build time.
- **Claude-read:** the tallies below come from an unsaved ad-hoc query over `samples.jsonl` (counted by phase).

## Results (base, gen1 SFT, gen2 complete)

| arm | model | replies | correct | accuracy | model said follows | said distinguished | same pairs, condition listed (source arms) |
|---|---|---|---|---|---|---|---|
| distinguished | base | 260 | 21 | 8.1% | 223 | 24 | base 6.2% (260 replies) |
| hardneg | base | 276 | 235 | 85.1% | 243 | 11 | base 83.7% (276 replies) |
| distinguished | gen1 SFT final (v4) | 260 | 202 | 77.7% | 61 (and 193 "flips") | 1 | gen1 SFT 86.9% (260) |
| hardneg | gen1 SFT final (v4) | 276 | 263 | 95.3% | 271 | 0 | gen1 SFT 97.8% (276) |
| distinguished | gen2 (v4min) | 260 | 214 | 82.3% | 21 | 235 | gen2 (v4min) 89.2% (232/260) |
| hardneg | gen2 (v4min) | 276 | 259 | 93.8% | 257 | 16 | gen2 (v4min) 93.5% (258/276) |

- Base copies the served case whether or not the condition is listed. On these pairs it gets 6.2% when the condition
  is listed and 8.1% when it is unlisted, so stripping costs base nothing it had.
- **gen1 SFT keeps most of its flip accuracy without the listed item**: 77.7% (202/260) unlisted vs 86.9% listed,
  while still following on hardneg (95.3%, 263/276). It separates the two arms, which base cannot.
- **But its stated reason is wrong.** It labels 193 of 260 distinguished replies `flips` (1 says `distinguished`), and
  146 of 260 (56.2%) give as `via` the served case's `would_not_change` item: the condition the case says would NOT
  change its verdict. In 136 of those the case has exactly one such item, the only conditional item left after the
  strip. The model has learned "the trace differs, so pick the other option, and cite the case's conditional item".
  The choice is right; the analogical label is not (O45). Choice by option count: 2 options 117/132 (88.6%), 3 options
  81/124 (65.3%), 4 options 4/4.
- **gen2 learns the label.** Distinguished: 214/260 correct (82.3%), labelled `distinguished` in 235 (90.4%), `via`
  null in 259. Hardneg: 259/276 (93.8%), 16 false `distinguished`. gen2 trained on distinguished/hardneg cells built
  the same way (train X1s only); hardneg uses the same strip, so the strip's style alone cannot give the label.
- Earlier expectation, kept for the record: gen1 SFT gets 86.9% on the listed version. If that drops toward base level once
  the item is unlisted, gen1 SFT learned "find the listed item that fired", not "spot the decisive difference". That
  is the gen2 motivation.

## Caveats
- **Gold depends on flip realization in the live trace.** The gen2 grounding rewrite judged the fired condition "not"
  or "partly" established in most train flip targets (R105, M40). Where the trace realizes the condition only
  indirectly, a distinguished cell is harder than its listed twin for a reason other than the missing item. A 15-row
  audit (O44) found most of those flags are the grounder's literal standard: the via condition is usually a negation
  satisfied by the original's silence, and 12 of 15 flip golds hold up. About 1 in 5 may overclaim; distinguished
  cells built on such rows inherit that.
- k = 4 samples per cell, so replies are not independent; 65 / 69 cells.
- 7 distinguished and 20 hardneg base replies had no parsed choice; they count as wrong.
