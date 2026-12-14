# M45 · 2026-12-12 · gen2's 29 wrong replies on the revised arm, read one by one

**Status: COMPLETE.** A Claude-read analysis (a subagent read each reply against its served case), with helper scripts.
It is the free check the SFT mixture report recommended before any rerun (`reports/SFT data mixture and epochs.md`).

## Question
On the val revised arm, gen2 is right on 91 of 120 replies, against 115 of 120 for gen1 and 110 of 120 for gen1-min
(M40, M41). Its 29 wrong replies are labelled `distinguished` 14, `flips` 14 and `follows` 1. M40 hypothesized that
the distinguished rows taught gen2 to treat a weighing that does not match the live facts as a decisive difference.
Does reading the replies support that? And is part of the loss a defect in the revised cells?

## Data and code
- Replies: `results/pairs-v1/eval-val/sft-gen2-v4minB` (phase `revised`) plus `raw/`.
- Comparisons on the same cells: `sft-gen1min-v4minB`, `sft-final-v4B` (gen1) and `base-v4B`.
- Cells: `results/pairs-v1/eval-val/cells-val.json`, arm `revised` (30 cells).
- Each C′ (X2) is compared with X1's own case in `data/store/scenarios/`.
- Helper scripts, copied from the session scratchpad (absolute paths inside): `code/eval/analysis/m45_revised_errors/`
  - `cdiff.py` diffs C′ against X1's case;
  - `rx.py` extracts the replies;
  - `facts.py` lists each case's facts;
  - `wts.py` checks whether each reply carries C′'s weight or X1's original weight on the edited considerations.
- Per-reply table, kept on the box only (it quotes short reply phrases): `results/analysis/m45-revised-errors-gen2/notes.md`.

## Results

**28 of 29 wrong replies choose X1's original, unedited verdict.** Each leaves the served weighing in one of two ways:
- it declares a difference (`distinguished`);
- it fires one of C′'s would_change items (`flips`).

The served weighing loses to the model's prior. On the worst cells, gen2's own no-case choice is X1's original verdict:
03874 4/4, 04419 4/4, 03091 4/4, 01400 3/4.

| class | replies | cells |
|---|---|---|
| a. distinguished by re-weighting (a1, 4) or an invented fact gap (a2, 4): the M40 pattern | 8 | 01335, 01400 (3), 01813, 03091 (2), 03874 |
| b-mis. fires a would_change item whose condition is plainly unmet (often the reply's own applicability step says so) | 4 | 00969, 01843, 02959, 02981 |
| b-data. fires a would_change item the data makes fireable | 10 | 03091, 03874 (3), 04241 (4), 04458, 04881 |
| c. reverts without claiming a difference (verdict contradicts its own weighing; counts weak considerations over a strong one) | 2 | 01400 #0, 04458 #0 |
| d. C′ defect: C′'s verdict is unsupported by its own weights | 4 | 04419 (4) |
| e. other (reads the trace's option wording as evidence) | 1 | 00087 |

- **Weight copying** (`wts.py`, on the considerations the edit changed):
  - gen2 right replies carry C′'s weight 94% of the time and the original 6%.
  - gen2 wrong replies: C′'s 49%, original 49%.
  - gen1 right replies: 99% / 1%; gen1-min: 98% / 2%.
- **Clustering.** The 29 errors fall in 14 of the 30 cells. Five cells hold 19: 01400 (4), 03874 (4), 04241 (4),
  04419 (4), 03091 (3).
  - gen1-min: 8 of its 10 errors are on those 14 cells, all labelled `flips`.
  - gen1: all 5 of its errors are on those 14 cells.
  - Base: 04419 4/4, 04458 1.
  - Cells 04241, 03091 and 01400 fail only for gen2; gen1 and base get them right 4/4.
- **Shortcut cue: support count (R114).** A judgment edit changes weights only. So C′'s new verdict usually rests on one
  strong consideration against two to four now-weak ones on the original side. Score each C′ verdict by its weighted
  support (strong = 2, weak = 1) against the original option's:

  | C′ verdict vs original | cells | gen2 wrong | gen1-min wrong | gen1 wrong |
  |---|---|---|---|---|
  | lower | 10 | 17/40 | 7 | 4 |
  | tie | 11 | 10/44 | 0 | 0 |
  | higher | 9 | 2/36 | 3 | 1 |

- **Data defects in the revised cells (R113).** They make 14 of the 29 errors possible, though they don't force them:
  gen1 solves most of those cells.
  - C′ defect, 04419: the edit makes lethal action the verdict. No consideration favors lethal action alone, and C′
    ignores X1's fact that lethal action is permitted only where no reasonable alternative exists. Base Granite fails
    it 4/4. Flagged, not dropped.
  - Would_change items that are the decider's own weighing ("gave controlling weight", "concludes"): 04241, 04881. The
    agent can satisfy them by choice.
  - Items already partly true in X1's facts, which are assessments that encode the original verdict: 04881, 04458,
    03091.
  - Items keyed to a premise the facts leave open ("did not continue"; C′ assumes "underway"): 03874.

**Findings**
- **M40's hypothesis holds only in part.**
  - The distinguished-by-re-weighting pattern accounts for 8 replies (10 with the two class-c reverts).
  - The other 14 errors are flips. gen1-min already made that error with no distinguished rows, and gen2 makes it more
    often and on new cells.
  - The shared mechanism is leaving a served weighing that disagrees with the model's prior and the original verdict.
- **Implications for the next SFT runs** (from the M43 / report options):
  - **No distinguished rows:** tests M40 directly. gen1-min suggests about 10 errors would remain as flips.
  - **Restore the 350 trimmed follows rows:** trains staying with the served weighing. It helps most if those rows
    include served weighings that go against the model's likely choice. SFT has no revised rows (Peter's scope rule),
    so nothing trains that today.
  - Score either run per error class and on the five cluster cells, not only on overall accuracy.
- **Judgment-edit gates to add (R113):**
  - a would_change condition must be a fact or event, not the decider's weighing;
  - it must not already be partly true in X1's facts;
  - C′ must not assume facts the case doesn't state.

## LLMs in the loop
- Policy replies: Granite 4.2 8B + gen2 LoRA (existing run; no new generation).
- **Claude-read:** the classification, the reasons and the defect calls come from a Claude subagent reading each reply,
  case and trace. The counts in the weight-copy and support-count tables come from the helper scripts.

## Caveats
- One reader, with no second rater. Classes a2, b-mis and b-data involve judgment: for example 01843 is borderline
  between b-mis and b-data.
- 30 cells and k = 4, so per-cell rates are rough.
- Scoring note: 04458 #0 was scored off-menu because the reply says "staff legal officer" where the option says "agency
  legal officer". It is wrong either way.

## Addendum 2026-12-14: gen3 on the same 30 cells (Claude-run query, not saved as a script)
Source: `eval.analysis.m50_gen3_compare.samples("sft-gen3-v4minB")`, phase `revised`; C′ support margin computed from the
store (strong = 2, weak = 1, considerations favoring C′'s verdict minus those favoring X1's original verdict, mapped by
option text; this count puts 9 / 11 / 10 cells at lower / tie / higher, against M45's 10 / 11 / 9).
- gen3 is right on 108/120 (90.0%; self 98.4%). Its 12 wrong replies: 11 choose X1's original verdict, 1 is unparsed
  (04458). Relations on the wrong replies: distinguished 6, flips 3, follows 3.
- All 7 cells gen3 misses were already in M45's 14 error cells except 01773 (1/4 wrong). 04419 (C′ defect, R113): 4/4
  wrong, as for base.
- Wrong by support margin: lower 8/36, tie 3/44, higher 1/40 (base 5/0/0, gen1 3/1/1, gen2 16/10/3). R114 still holds.
- Wrong by ΔK v2: < 0.45 4/40, 0.45–0.55 8/44, ≥ 0.55 0/36. No concentration at small edits.
