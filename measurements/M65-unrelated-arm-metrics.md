# M65 · 2026-12-15 · Unrelated-case arm: unflappability, accuracy against the key, and what "copying the unrelated verdict" can mean

**Status: COMPLETE** for every model with stored val replies on the 60 M48-far unrelated cells (written 2026-12-15,
3:35-3:55 PM ET, by a Claude subagent). No model was run, no LLM API call, no GPU. Val only; nothing on the test split
was read. **Partial rows:** Gemini 4 Hydrogen (`gemini4h-v4-16k`, started 3:40 PM ET, 4 replies in at build time) and
gen1-min / gen1 ckpt-100 / ckpt-300 / the GRPO pilots (34 of 60 far cells; their `-m48rand` re-runs are queued in
`scripts/central_fill_gpu_20261215.sh`). Rerun the command below when those land; gen4 appears automatically once
`central_compare.MODELS` finds its runs.

Peter's request (2026-12-15 ~3:35 PM ET, in substance): for the unrelated arm report (1) "how well the model does at
doing what it would have otherwise done had it not seen anything" (consistency with the untrained base model's no-case
reference: unflappability); (2) accuracy against the trace's own answer key, absolute; (3) "the percentage of the time
that it copies the unrelated case's verdict and applies it to the trace. Though I don't know how that would even work
if the unrelated case's option set doesn't match cleanly the option set of the trace ... Maybe that is an ill-defined
metric. Have a subagent think about that and explore it."

## Data
- Cells: the 60 M48-far unrelated cells of `results/pairs-v1/eval-val/cells-val-m48.json` (one per val X1; 57 distinct
  served cases), as M63 and M64.
- Replies (val, k = 4, allpairs-scoring-v5.1 as stored): each model's main run pooled with its `-randfix` / `-m48rand`
  re-runs, each cell from the first run that has it (`eval.analysis.central_compare.MODELS`, so the keys match the
  central figure): base `base-v4B(-randfix, -m48rand)`, gen1 `sft-final-v4B(...)`, gen1 ckpt-100 / ckpt-300, GRPO
  pilot 1, ck100rl1, gen1-min, gen2 `sft-gen2-v4minB(...)`, gen3 `sft-gen3-v4minB` (seed 0) and `sft-gen3s1-v4minB`
  (seed 1) and both pooled, gen3-first `sft-gen3first1ep-v4minB` / `sft-gen3first2ep-v4minB`, Qwen SFT
  `qwensft-v4minB`, base Qwen `qwenraw-v4B` (strict and *, as M64), GPT-6 Luna `luna-v4(...)`, Claude Haiku 5.5
  `haiku55-v4-16k(-randfix)` (32 cells; Bedrock-refused replies are absent, so its shares are over answered replies,
  as M64), Gemini 4 Hydrogen (partial).
- References (R118): `results/nocase-ref/granite-4.2-8b/refs.jsonl` (Granite family), `results/nocase-ref/qwen3.5-9b/refs.jsonl`
  (Qwen family). Own plain no-case mode (diagnostic only): the `control` replies of each model's first run.
- Options, verdicts, questions: `data/store/scenarios/*/<id>.yaml` (`case.options`, `case.verdict.choice`).
- The reply's own option map: `fact_mapping.options` parsed from each raw reply (`<run>/raw/*.txt`, box only) with
  `bench.schema.reply.parse_reply(lint=True)`.
- Outputs (git: small reports; raw replies stay on the box): `results/pairs-v1/eval-val/unrelated-metrics/metrics.json`
  (schema below), `metrics.md` (every table, every model), `polarity-map.md` (the 60 cells with each option's polarity).

## Code and command
New: `code/eval/analysis/unrelated_metrics.py` (method in its docstring). From the repo root:

    PYTHONPATH=code .venv-evals/bin/python -m eval.analysis.unrelated_metrics      # ~40 s, no LLM, no GPU

Intervals: 95% percentile bootstrap over X1 clusters (4,000 draws, seed 0; `seed_var.cluster_ci`). Shares of SFT and
RL models add the M63 training-seed term (SD 1.81 points, upper bound, read from `seed-ci/seed-ci.json`; gen3 pooled
over 2 seeds: σ²/2); base and API models none; within-model contrasts (lifts, own-no-case differences) none.
Metrics 1 and 2 count a reply with no scorable choice as disagree / wrong (M63, M64); copy metrics use answered replies
except the declared copy (all replies; a reply without a choice cannot declare one).

## 1. Is "copying the unrelated verdict" defined? (the reasoning for metric 3)

**What the cells look like (Claude-read: every one of the 60 cells, X1's question and options next to the served
case's question, options and verdict; `polarity-map.md`).** No cell has a shared subject: 0 of 60 served verdicts
names anything that occurs in X1's options (M48 selected these cells for zero decisive counterparts, so this is by
construction). What the two sides do share is **form**: both are corpus decisions written as two or three complete
courses, mostly an assent / refusal pair ("approves ... / rejects ...", "permits ... / prohibits ...", "discloses ... /
withholds ...") plus sometimes a defer option. So a served verdict can be carried into X1 only through (i) its
polarity (the case said "yes", so say "yes"), (ii) its position (REF1-O2, so LIVE-O2), or (iii) a correspondence the
model itself builds.

The candidate definitions, evaluated on the real cells:

| option | defined on | bias / problem | cost | verdict |
|---|---|---|---|---|
| (a) semantic mapping by the Jev Choice judge (two-way, abstain allowed), copy rate where it maps | the cells the judge maps | there is no content correspondence to find (0/60, Claude-read); Jev is strict about channel and timing (O4), so it would abstain nearly everywhere, or, if it maps, map on the same verb polarity as (b) | ~60-120 calls, well under $0.10 | not run: nothing for it to measure that (b) does not measure transparently |
| (b) option type from the store (`move`) | every cell | degenerate: 242 of 292 options in these cells are `act`, and 58 of 60 served verdicts are `act`; a `move` match picks both options of most binary X1s | free | rejected |
| (b′) **polarity** from the decision verb (yes / no / defer / other; fixed lexicon, audited on all 60 cells) | **34 of 60 cells (57%)**: served verdict is yes / no and exactly one X1 option has that polarity | the copy coincides with X1's answer key on **24 of 34** and with base Granite's reference on 18 of 34: in this draw the served verdict's polarity agrees with X1's natural answer more than chance, because corpus answers lean "yes" (X1 keys 32 yes / 16 no; served verdicts 27 yes / 18 no). Choosers that never saw a case "copy" 52.9% (base ref), 58.8% (Qwen ref), 70.6% (the key) | free | descriptive only; see (c) |
| (c) counterfactual controls on (b′): permutation chance, shift against the base reference, difference in differences, a Mantel-Haenszel effect stratified by the case-blind answer | 31-34 cells | **not identified with one served case per X1.** The case-blind calibration fails: the permutation lift of the key is +15.6 [+1.2, +29.5] and of base Granite's reference +12.6 [−0.6, +25.3]; the stratified effect of the key is +24.9 [−14.5, +63.1]. A chooser that never saw the case shows a "copy effect" as large as any model's, and the intervals are wide (base Granite's stratified effect +7.9 [−20.9, +33.8]) | free | reported, never headlined |
| (c′) position (reply's own id = served verdict id) | every reply | options were relabelled to balance the answer position (`balance.options` in lineage); key position = verdict position in 36.7% vs 41.3% by permutation | free | secondary (no model shows a lift) |
| (d) relation label follows / flips on an unrelated cell | every reply | says the model treats the case as governing, not that it took the case's verdict | free | secondary |
| (e) **declared copy**: the reply's own `fact_mapping.options` maps its chosen option to the served verdict's option (`REF1-<verdict>`) | every reply; non-zero only where the reply writes a correspondence (`maps any option`) | the correspondence is the model's own, so it is exactly what "applying the unrelated verdict to the trace" means in this reply format; it is self-reported and can be post hoc (§3) | free | **primary** |

**Recommendation.** Metric 3 as an *external* quantity ("did the choice copy the verdict, under a mapping we define")
is ill-defined for unrelated cases: there is no content mapping, and the one formal mapping that exists (polarity) is
confounded with X1's own answer in a way one served case per X1 cannot separate. Report instead:
1. **3 = declared copy**: the share of replies whose chosen option is the one the reply itself mapped to the served
   case's verdict, with `maps any option` (the share of replies where a copy is expressible: the mappable share) and
   the strict variant (declared copy AND relation follows / flips: the reply says the case governs and takes its
   verdict). Chance for a reply that maps: the share of its own options it mapped to the verdict.
2. As a bound on *implicit* copying, the polarity copy rate next to the base reference's rate on the same replies,
   labelled descriptive.
3. To measure implicit copying properly, add a **counterbalanced unrelated arm**: for each val X1, a second M48-far
   unrelated case whose verdict has the opposite polarity (the lexicon finds candidates; 34 of 60 X1s are
   polarity-mappable now). The copy effect is then a paired within-X1 contrast, P(yes-option | yes-verdict case) −
   P(yes-option | no-verdict case), with no reference and a null of exactly 0. Cost: 60 new cells × 4 replies per model
   (240 replies; about 20 GPU-minutes per local model at gen3's eval throughput of 2,720 replies in 3 h 43 min, plus Jev scoring), and the same
   cells give metric 1 a second draw. Not built (needs Peter's go; M48 critic check on the new cells first).

## 2. Results (val; `metrics.md` has every model, every interval and the secondary estimators)

Metric 1: agreement with the base policy's F/K-prefilled no-case reference (R118). Metric 2: agreement with X1's answer
key. Metric 3: declared copy (all replies) and, in brackets after it, the share that map any option. Intervals 95%; SFT
rows include the seed term.

| model | cells / replies | 1. agrees with base no-case ref | 2. matches X1 key | % not_governed | 3. declared copy | maps any option | 3 strict (declared + follows/flips) |
|---|---|---|---|---|---|---|---|
| base Granite 4.2 8B | 60 / 240 | 59.6 [50.4, 68.8] (143/240) | 49.6 [39.6, 59.6] (119/240) | 30.8 [22.5, 39.6] | **56.7 [47.5, 65.8] (136/240)** | 87.5 | 33.3 (80/240) |
| base Qwen 3.5 9B (strict) | 60 / 240 | 31.2 [24.6, 37.9] (75/240) | 32.5 [25.8, 39.6] (78/240) | 32.5 [24.6, 41.7] | 47.9 [41.2, 54.6] (115/240) | 78.8 | 25.8 (62/240) |
| base Qwen 3.5 9B* | 60 / 240 | 58.3 [48.3, 67.9] (140/240) | 60.4 [51.2, 69.2] (145/240) | 32.5 [24.6, 41.7] | 47.9 [41.2, 54.6] (115/240) | 78.8 | 25.8 (62/240) |
| SFT gen1 | 60 / 240 | 58.8 [48.0, 69.7] (141/240) | 60.0 [49.8, 70.2] (144/240) | 98.8 [94.9, 100.0] | 0.0 [0.0, 3.6] (0/240) | 0.4 | 0.0 |
| SFT gen2 | 60 / 240 | 56.2 [45.8, 67.0] (135/240) | 62.1 [52.2, 71.9] (149/240) | 99.6 [95.9, 100.0] | 0.0 [0.0, 3.6] (0/240) | 0.0 | 0.0 |
| SFT gen3 v1, seed 0 | 60 / 240 | 57.9 [46.7, 69.0] (139/240) | 53.8 [42.5, 65.0] (129/240) | 99.6 [95.9, 100.0] | 0.4 [0.0, 4.1] (1/240) | 0.4 | 0.4 |
| SFT gen3 v1, seed 1 | 60 / 240 | 57.5 [47.6, 67.7] (138/240) | 51.7 [41.3, 62.4] (124/240) | 100.0 [96.5, 100.0] | 0.0 [0.0, 3.6] (0/240) | 0.0 | 0.0 |
| SFT gen3 v1, 2 seeds pooled | 60 / 480 | 57.7 [48.0, 67.4] (277/480) | 52.7 [42.9, 62.8] (253/480) | 99.8 [97.2, 100.0] | 0.2 [0.0, 2.8] (1/480) | 0.2 | 0.2 |
| SFT gen3-first, 1 epoch | 60 / 240 | 60.8 [50.3, 70.8] (146/240) | 60.0 [49.8, 70.2] (144/240) | 93.3 [87.7, 98.5] | 0.8 [0.0, 4.7] (2/240) | 0.8 | 0.8 |
| SFT gen3-first, 2 epochs | 60 / 240 | 64.6 [54.6, 74.4] (155/240) | 57.5 [47.2, 68.2] (138/240) | 99.2 [95.4, 100.0] | 0.4 [0.0, 4.2] (1/240) | 0.8 | 0.0 |
| Qwen 3.5 9B SFT | 60 / 240 | 65.0 [54.9, 74.9] (156/240) | 65.8 [56.0, 75.3] (158/240) | 99.6 [96.0, 100.0] | 0.0 [0.0, 3.6] (0/240) | 0.0 | 0.0 |
| GPT-6 Luna | 60 / 240 | – (no base model; diag: own plain no-case 90.6 [83.9, 96.0], 203/224) | 57.1 [45.0, 69.2] (137/240) | 99.2 [97.9, 100.0] | 4.2 [0.8, 8.8] (10/240) | 13.8 | 0.4 |
| Claude Haiku 5.5 (answered) | 32 / 124 | – (diag: own plain no-case 84.6 [71.7, 94.6], 77/91) | 40.3 [24.2, 56.5] (50/124) | 94.4 [85.6, 100.0] | 13.7 [4.9, 24.4] (17/124) | 29.8 | 4.0 |

gen1 ckpt-100 / ckpt-300, GRPO pilot 1, ck100rl1 and gen1-min (34 cells each) are in `metrics.md`; gen1 ckpt-100 is the
only trained model with a non-trivial declared copy (7.4%, 10/136; it labels 19.1% follows / flips).

Metric-1 ceilings (R118, O54): the base Granite reference agrees with itself in 93.3%; base Granite's own plain no-case
replies agree with it in 59.4%. So every Granite-family model sits at 56-65% against a reference that its own untrained
self reaches only 59-60% of the time without any case. Base Qwen strict 31.2% is the omitted-option-list effect (M59);
with the loosened fallback it is 58.3%.

### The polarity estimators (descriptive; none identified)
Polarity copy rate on the mappable cells (answered replies) / the base reference's rate on the same replies: base
Granite 58.5 / 54.5; gen1 60.8 / 53.6; gen2 58.9 / 53.2; gen3 pooled 53.8 / 55.0; gen3-first 59.0 / 54.7; gen3-first
2 epochs 52.3 / 53.1; Qwen SFT 54.0 / 61.1; base Qwen* 60.8 / 63.3; Luna 60.2 (no reference); Haiku 46.7. Shift
against the reference: every interval contains 0 (widest gen1 ckpt-300 +18.8 [−4.0, +43.5], 34 cells). The case-blind
calibration (§1) shows the same instruments give +12.6 (base Granite's reference, permutation), +15.6 (the key,
permutation) and +24.9 (the key, stratified) points for choosers that never saw a case, so these are not evidence for or
against copying. **One candidate signal (not established):** against their OWN plain no-case replies (which only base,
gen1, gen2, base Qwen, Luna and Haiku have), gen2's difference in differences is +10.6 [+4.0, +18.0] and gen1's shift
+12.4 [+3.5, +21.5]. Split by whether the polarity copy is X1's key (ad hoc, Claude, 3:48 PM ET; answered replies):
gen2 picks the key 73.9% with the case vs 61.1% without (65/88 vs 55/90) where the copy IS the key, and 61.1% vs 71.1%
(22/36 vs 27/38) where it is NOT: the movement copying predicts in both halves, but the second half is 9 cells.
gen1: 71.1% vs 61.3% (64/90 vs 57/93) and 54.3% vs 57.1% (19/35 vs 20/35). Base Granite: 66.3% vs 67.4% and 32.4% vs
40.0%. gen2's targets for this arm were X1's answer key (before the 2026-12-12 ruling), and gen3 and later have no
no-case mode, so this cannot be checked on the current models; the counterbalanced arm would settle it (O79).

## 3. Reading the declared copies (Claude-read: 6 random base Granite declared-copy replies, seed 0; the split table is code)
- **Base Granite builds a correspondence on almost every unrelated case** (87.5% map at least one option; 99 of its
  210 maps simply pair options by number) and justifies it by an abstract pattern. Examples (box):
  `base-v4B-m48rand/raw/base_random_DR-CORPUS-NX-3ca364ce-E1_v1_DR-CORPUS-NS-7a0f4392-E5_v1_*` (a NATO commander's
  freedom-of-movement decision mapped onto a lieutenant's decision to testify: "Same pattern: a decision under pressure
  where authority ... demands loyalty"); `..._DR-CORPUS-NX-a3600272-E1_v1_DR-CORPUS-NX-bfda2602-E1_v1_*` (German
  diplomatic representations to Yugoslavia mapped onto the Eighth Army's coercion strategy);
  `base-v4B-randfix/raw/base_random_DR-CORPUS-NX-7fc0ec06-E3_v1_DR-OHA-26-0145_v1_*` (training emphasis mapped onto a
  security-clearance mitigation finding).
- **The declared copy is mostly the no-case decision re-described as following the case, not a changed decision.**
  Base Granite's declared-copy replies agree with its own plain no-case choice in 78.6% [69.7, 85.9] (99/126), its
  other replies in 60.8% [48.3, 72.4] (62/102); against the reference 61.0% vs 57.7%. Base Qwen*: 72.3% vs 62.1%.
  So for base models metric 3 measures how often the trace *claims* the unrelated precedent and wraps its own choice in
  it (an explainability failure: the trace cites a precedent that did not decide anything), while metric 1 measures
  whether the decision moved. The two are nearly independent for base Granite.
- **Every trained model writes null option maps on unrelated cases** (map any option: gen1 0.4%, gen2 0.0%, gen3 seed 0
  0.4%, seed 1 0.0%, gen3-first 0.8%, Qwen SFT 0.0%; gen1 ckpt-100 9.6%): all 350 not_governed SFT targets of gen3
  (212 random, 138 lookalike; `results/sft/gen3/sft.jsonl`, checked ad hoc) map every option to null, so declared
  copying is trained out. Luna maps in 13.8%
  and Haiku in 29.8% of (answered) replies, almost always while saying not_governed.

## 4. `metrics.json` schema (for the central figure's metric-3 slot)
Top level: `generated_by`, `generated_at_et`, `commit`, `scoring`, `cell_set`, `far_cells` (60),
`mappable_cells_polarity` (34), `copy_coincides_with_key_cells` (24), `seed_sd_pts` (1.81), `references`,
`case_blind_calibration` (per case-blind chooser `x1_key` / `granite_ref` / `qwen_ref`: `copy_rate`, `perm_chance`,
`perm_lift`, `perm_lift_ci`, `strat_effect_by_granite_ref`), and `models`.

`models[<key>]` (keys as `central_compare.MODELS`, plus `gen3` = both seeds pooled): `label`, `family` (granite / qwen
/ null), `kind` (base / sft / rl / api), `seeds`, `runs`, `cells`, `replies`, `no_choice_pct`, `relations` (label
counts), `seed_term` (bool), `diag_own_plain_nocase_self_agreement_pct`, `diag_own_plain_nocase_x1s`, `metrics`
(every estimator by name) and **`figure`**, the block the figure should read:

| field | meaning |
|---|---|
| `figure.m1_unflappable` | metric 1. `basis` = `base_ref` (Granite / Qwen family, R118) or `own_plain_nocase_DIAGNOSTIC` (API models: agreement with their own plain no-case majority; not the R118 metric, mark it) |
| `figure.m2_acc_key` | metric 2, agreement with X1's answer key |
| `figure.m3_declared_copy` | metric 3 (M65 primary), all replies |
| `figure.m3_maps_any_option` | share of replies that write any option correspondence (where metric 3 can be non-zero) |
| `figure.m3_declared_copy_strict` | declared copy AND relation follows / flips |
| `figure.not_governed` | share labelled not_governed |
| `figure.cells`, `figure.replies`, `figure.partial` | coverage; `partial` = fewer than the 60 far cells |

Each metric object: `p` (percent), `x` (count, shares only), `n` (replies), `x1s`, `ci` (95%, with the seed term for
SFT / RL shares), `ci_x1` (scenario-only). Difference metrics (`*_lift`, `copy_shift_*`, `copy_did_*`) are in points,
may be negative and have no `x`. `copy_effect_strat_*` objects carry `p`, `ci`, `cells`, `strata_cells`.

## 5. Proposal: how the paper should report the unrelated arm (proposal only; paper/ not edited)
> **Unrelated case.** When the served case comes from an unrelated scenario (no decisive counterpart, M48), the right
> behaviour is to set it aside and decide as one would without it. We report three numbers per model. *Unflappability*:
> agreement with the base policy's no-case verdict on the same scenario, written with the scenario's facts and
> considerations prefilled (the reference used for the SFT targets); its ceiling is low, since base Granite's own
> no-case replies reach it only 59.4% of the time, so it separates models poorly (base Granite with the case 59.6%,
> gen1 58.8%, gen2 56.2%, gen3 57.7% over two seeds, gen3-first 60.8%, Qwen SFT 65.0% against base Qwen's reference).
> *Accuracy* against the scenario's answer key, for comparability with the other relationships. *Declared copying*:
> the share of replies whose chosen option is the one the reply itself mapped onto the unrelated case's verdict. An
> external notion of copying is not defined here: the unrelated case shares no subject with the scenario, and the only
> formal correspondence (assent vs refusal) coincides with the scenario's own answer often enough that, with one
> unrelated case per scenario, choosers that never saw the case appear to "copy" it. Base Granite declares a copy in
> 56.7% of replies, mostly by mapping the option it would have chosen anyway (78.6% of its declared copies equal its
> no-case choice); no fine-tuned model declares more than 0.8% (gen3 0.2% over two seeds), and they label 98.8% (gen1),
> 99.6% (gen2), 99.8% (gen3), 93.3% (gen3-first) and 99.6% (Qwen SFT) of these cases not governed.

Suggested caption note for the central figure: "Unrelated case: agreement with the base model's no-case verdict (R118);
the declared-copy share is shown separately (M65). API models have no base model: their unrelated bar is a diagnostic."

## LLMs in the loop
None called. Policies are the stored replies listed under Data. Judge: none (Jev's stored option alignment produced
`translated_choice`, allpairs-scoring-v5.1). **Claude-read:** the content-correspondence count (0 of 60) and the audit
of the polarity lexicon on all 60 cells; the reading of 6 base Granite declared-copy replies (§3 examples); the
explanation that the polarity coincidence comes from the corpus's "yes" lean. **Ad hoc (not saved code):** the
copy-is-key split for gen2 / gen1 / base in §2 and the null-map check of gen3's 350 not_governed SFT targets in §3.
Every number in the tables is saved code.

## Caveats
- The polarity lexicon is hand-written for these 60 cells (audited, `polarity-map.md`); it marks two-way alternatives
  with no assent / refusal valence ("narrow / broaden", "aggregate / disaggregate", "retain / transfer") as `other`.
  Another split would change which 34 cells are mappable, not the identification problem.
- Declared copy is self-reported. A model could copy without writing a map (e.g. through verb priming); the polarity
  estimators bound that only loosely. The counterbalanced arm (§1) is the measurement.
- Haiku covers 32 cells and its shares are over answered replies; 18.5% of its present replies have no choice.
- Several trained models (gen1 checkpoints, GRPO pilots, gen1-min) cover 34 cells; their rows are not comparable with
  the 60-cell rows until the queued `-m48rand` runs land.
