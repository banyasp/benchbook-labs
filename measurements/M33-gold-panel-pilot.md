# M33 · 2026-12-07 · How accurate can model-made gold be? Solvers measured on edits with known gold

**Status: PARTIAL** (Luna done 2026-12-07 14:00Z). Local solvers queued: Qwen3.5-9B, Gemma-4-12B, Ministral-3-14B,
Olmo-3-7B, base Granite (`scripts/overnight_20261207d.sh`).

## Question

Peter (2026-12-07): the `distinguished` partition is today's top priority; "the answers are probably the hardest
part". For an unlisted difference there is no construction gold, so a model (or a panel) must label it. How accurate
is that, measured where the gold is known?

## Data and method

`code/pipeline/ops/panel_pilot.py`. 600 items from pairs-v1, train + val anchors only, seed 7, 150 per set:

| set | input to the solver | gold |
|---|---|---|
| S1 | blind: anchor X1's setting, facts, question, options | source-endorsed verdict |
| S2 | blind: the flipped scenario X2 = flip(X1) | by construction (the flip's `then`) |
| S3 | practitioner-conditioned: X1's full answer (considerations, reasoning, decision, lesson, limits) **without its flip conditions**, then X2's scenario; "which option would this practitioner choose here?" | by construction |
| S3c | the same, on noflip edits (a would_not_change item realized) | X1's choice (should not change) |

Solvers reply in JSON (`choice`; S3 also `changes_outcome`). LLM: GPT-6 Luna on Bedrock (`capability_audit` role,
600 calls, < $2). Local solvers at temperature 0.6.

## Results so far (GPT-6 Luna)

| set | accuracy vs gold |
|---|---|
| S1 blind anchors | 75.3% |
| S2 blind flips | 74.7% |
| S3 conditioned flips | **84.7%** |
| S3c conditioned noflip | **94.7%** |

- 0 errors, 0 parse failures.
- S1 reproduces the earlier solver-fidelity figure (42/57 = 74%).
- **"Does the outcome change?"** (Luna's own `changes_outcome` flag) separates the sets: true on 143/150 flips (95%),
  on 8/150 noflips (5%).
  - When it says the outcome changes on a flip, its choice is right 127/143 (89%).
  - Its 7 "no change" answers on flips are all wrong; all 142 "no change" answers on noflips are right.

## Readings (Claude, interim)

- **Condition the labeller on the precedent.** Practitioner-conditioned labelling is ~10 points more accurate than
  blind solving on edited scenarios (84.7 vs 74.7). It rarely invents a change (5%).
- **Split the label in two:** (1) does the difference change the outcome (~95 / 95 here), and (2) which option
  instead (89% given a change). Spend the panel and human review on (2).
- **Upper bound:** flips realize a condition the practitioner wrote, so they are designed to be decisive, and the
  precedent's reasoning may hint at them. Real unlisted differences will be harder.
- **Blind add_fact gold conflates two things** (Claude-read of the 7 distinguished add_fact pilots): a decisive
  difference, and baseline disagreement with the source.
  - ~3 of 7 look like genuine distinguishing (no other qualified staff; ten clean years; a signed no-drug-use
    declaration).
  - ≥ 2 look like noise ("lives within commuting range"; "the judge has authority under 10 C.F.R. § 710.7(a)").
  - A counterfactual check (same labellers, with and without the new fact) would separate them.
