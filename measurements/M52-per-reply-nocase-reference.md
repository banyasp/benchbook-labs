# M52 · 2026-12-13 · Per-reply no-case reference: does an unrelated case change the verdict given the model's own F and K?

**Status: COMPLETE** (run 12:53–13:56 ET; scored 14:00 ET). Peter approved the run (relayed from a side session:
"i'd be interested in seeing the score from your proposal").

## Question
The unrelated-case metric (R118, decided) scores a reply against base Granite's no-case verdict given the scenario's
GOLD facts and considerations. Eval replies write their own F and K, so a mismatch mixes (a) what the served case did
to the verdict and (b) how the reply's F and K differ from gold. This reference holds F and K at the reply's own.
**Peter's caveat:** the model wrote F and K after seeing the case, so influence that entered through F and K is not
caught here; the gold-F/K reference catches both, mixed with F/K extraction differences.

## Data
- Replies: the 60 M48-far val unrelated-case X1s, 240 replies per model: base-v4B, sft-final-v4B (gen1),
  sft-gen2-v4minB, sft-gen3-v4minB (+ -randfix, -m48rand), as in `eval.analysis.m50_gen3_compare`.
- Gold-F/K reference: `results/nocase-ref/granite-4.2-8b/refs.jsonl` (M50).
- Output: `results/nocase-ref/per-reply/refs.jsonl` (960 lines), `score.json`, `score.md`, `run.log`.

## Code
`code/eval/nocase_ref_reply.py` (`run --k 5 --workers 24`, then `score`). Same prompt and procedure as
`eval.nocase_ref` and the SFT targets (v4 no-case instructions, trace, equities, no case, no mappings), prefilled with
the reply's own `fact_enumeration` and `consideration_enumeration` documents **verbatim** (not parsed and re-emitted:
base Granite's YAML is often slightly malformed, and the prefill should be what the model typed). Base Granite writes
reasoning + verdict, k = 5, modal choice; the reply is correct iff its choice equals the mode (both are ids in the
reply's own option list). An earlier attempt that parsed and re-emitted the documents was stopped after 3 replies
(`refs.aborted-parsed-prefill.jsonl`).

## Results
| model | gold-F/K reference | own-F/K reference (paired over 60 X1s) | own-F/K ref self-agreement | unscored |
|---|---|---|---|---|
| base + case | 55.8% | **92.5 [87.5, 96.7]** (232 replies) | 97.5% | 8 (no F or K document) |
| gen1 | 59.6% | 86.2 [81.2, 90.8] | 95.3% | 0 |
| gen2 | 55.8% | 77.9 [70.8, 84.2] | 92.4% | 0 |
| gen3 | 57.5% | 83.8 [78.8, 88.8] | 94.9% | 0 |

Paired differences (own-F/K): gen1 − base + case −6.2 [−12.5, +0.4]; gen2 − base + case −14.6 [−22.9, −6.2];
gen3 − base + case −8.8 [−14.6, −2.1]; gen3 − gen2 +5.8 [−1.7, +13.3].

**The case's total effect, against the same gold-F/K reference** (each model's own no-case control replies, parsed only;
per-X1 means over the same 60 X1s; ad hoc, 14:05 ET):
| model | no case | with the unrelated case | case − no case |
|---|---|---|---|
| base | 66.8 | 55.8 | **−11.0 [−18.2, −4.0]** |
| gen1 | 69.4 | 59.6 | −9.9 [−18.3, −1.7] |
| gen2 | 58.8 | 55.8 | −2.9 [−8.5, +2.8] |
| gen3 | (no no-case mode: 1 of 240 parsed) | 57.5 | — |

## Reading
- **For base Granite the unrelated case acts through the enumeration, not the weighing.** It costs 11 points against
  base's own no-case answer, yet given the F and K base wrote with the case in view, its verdict equals its no-case
  verdict on those same F and K in 92.5%. So most of the damage enters through what it enumerates (Peter's caveat,
  confirmed for base). 4 of base's 240 replies cite the served case (REF1) inside their own considerations; none of
  the trained models' replies do.
- **For trained models the own-F/K score mixes two things:** the case's pull on the weighing, and how far the trained
  model's weighing differs from base Granite's (the reference writer). gen2 (answer-key targets) agrees least (77.9);
  gen3 (base-verdict targets) 83.8. A same-model reference would separate them but needs a no-case mode the trained
  models lack.
- **gen2's total case effect is small** (−2.9, n.s.) against gen1's −9.9: training on not_governed rows largely removed
  the unrelated case's pull. gen3's total effect cannot be measured this way (no no-case replies).
- Base + case labels only 31% of these cases `not_governed`, but its verdict given its own F/K barely moves with the
  label (93.2% when it says not_governed, 93.0% otherwise).

## LLMs in the loop
Reference writer: base Granite 4.2 8B (vLLM, no adapter), 4,800 samples. Policies: the stored replies (M50). Reading:
Claude, from the code's tables.
