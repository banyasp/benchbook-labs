# Benchbook's own evidence on SFT mixture, epochs and side effects (local repo, read 2026-12-12)

Scope: what this project has already measured (Granite 4.2 8B + one LoRA; gen1, gen1-min, gen2 SFT runs) on (1) mixture
proportions per arm, (2) epoch count, (3) side effects / forgetting and general data, (4) whether the in-domain flip share
(16.7% of gen2) and the cross-domain flip share (transfer_flip, 9.3% of gen2) matter. All paths are relative to
`/home/ubuntu/benchbook-labs/`. Numbers marked "computed here" come from read-only queries I ran on 2026-12-12 over the
files named (scratch scripts `mix.py` and `labels.py` in the session scratchpad, not saved in the repo); everything else is
quoted from the measurement or doc cited. Eval numbers are reply-pooled counts (k = 4 per cell, 61 val X1s, 51 families),
so they are not independent samples; M31's X1-averaged numbers differ slightly from pooled ones.

## Q1. Mixture proportions per arm (gen1, gen1-min, gen2) and conditional label balances

### Takeaway
gen1 was 54.6% follows / 35.7% flips / 9.7% not_governed. gen2 kept the absolute flip rows (507 in-domain + 283
cross-domain) but diluted them with 820 new rows. The trims took 350 rows from follows arms. So gen2's case-served rows
depart from the case more often (flips + distinguished 41.9% vs 35.7%), and in-domain more than anywhere: 34.8% in gen1,
46.0% in gen2 among in-domain governing rows. Cross-domain rows were flip-heavy in both: in gen1 transfer_flip (283)
outnumbers transfer (257). No mixture experiment that varies a single slice's share has been run. The one data-vs-prompt
decomposition (M41) bundles every gen2 change together.

### Cited Findings

**Row counts by arm (training files).**

| arm | gen1 rows (% of 2,210) | gen1-min rows | gen2 rows (% of 3,030) | gold relation | case vs trace domain (computed here) |
|---|---|---|---|---|---|
| same_domain_flip | 507 (22.9%) | 507 | 507 (16.7%) | flips | same domain, same family |
| self | 438 (19.8%) | 438 | 288 (9.5%) | follows | identical |
| transfer_flip | 283 (12.8%) | 283 | 283 (9.3%) | flips | cross domain, same family lineage |
| neighbor | 265 (12.0%) | 265 | 165 (5.4%) | follows | same domain |
| transfer | 257 (11.6%) | 257 | 257 (8.5%) | follows | cross domain |
| noflip | 246 (11.1%) | 246 | 146 (4.8%) | follows | same domain |
| random | 214 (9.7%) | 214 | 214 (7.1%) | not_governed | cross domain, other family (all 214) |
| nocase | 0 | 0 | 429 (14.2%) | (no case served) | n/a |
| hardneg | 0 | 0 | 300 (9.9%) | follows (zero would_change items) | 217 same-domain, 83 cross-domain |
| distinguished | 0 | 0 | 300 (9.9%) | distinguished | 188 same-domain, 112 cross-domain |
| lookalike | 0 | 0 | 141 (4.7%) | not_governed | same domain, other family |

Sources: gen1 [M30](measurements/M30-sft-gen1-mix-inventory.md); gen2 [M40](measurements/M40-gen2-sft.md) and
[gen2 report](results/sft/gen2/report.md); gen1-min [M41](measurements/M41-gen1min-prompt-ablation.md). Every count was
re-verified (computed here) from `results/sft/{gen1,gen1-min,gen2}/golden.jsonl`, joined by `id` to `sft.jsonl`
(`arm`, `relation`, `x1`, `x2`, `part`); domains come from the scenario store (`data/store/scenarios/*/*.yaml`,
`domain` / `family`), as in `code/eval/analysis/m30_sft_mix_inventory.py`.
- gen2 trims: "self −150, noflip −100 and neighbor −100 … taken first from the X1s with the most rows". The trimmed arms
  were the saturated ones (gen1 val 98.8%, 100%, 95.0%). — [M40](measurements/M40-gen2-sft.md);
  [EXPERIMENT-PLAN §6.2](docs/EXPERIMENT-PLAN-2026-12-11.md)
- 16.7% and 9.3% are dilution, not removal: in-domain and cross-domain flip rows are 507 and 283 in gen1, gen1-min and
  gen2 alike ("in-domain flip, flip-transfer | 507 / 283 | same | same (all kept)"). —
  [EXPERIMENT-PLAN §6.2](docs/EXPERIMENT-PLAN-2026-12-11.md)
- Relation shares: gen1 / gen1-min: follows 1,206 (54.6%), flips 790 (35.7%), not_governed 214 (9.7%). gen2: follows
  1,156 (38.2%; 856 + 300 hardneg), flips 790 (26.1%), not_governed 355 (11.7%), distinguished 300 (9.9%), no-case 429
  (14.2%). — [M41](measurements/M41-gen1min-prompt-ablation.md); [gen2 report](results/sft/gen2/report.md)
- Among case-served gen2 rows (2,601; computed here): follows 44.4%, flips 30.4%, not_governed 13.6%, distinguished 11.5%.
  M41: "41.9% of case-served gen2 rows depart from the case (flips + distinguished), against 35.7% in gen1. The follows
  share falls from 54.6% to 44.4%." — [M41](measurements/M41-gen1min-prompt-ablation.md)
- The 70/30 branch parts have the same relation mix (computed here): first part (2,121 rows) follows 38.6 / flips 26.2 /
  nocase 14.1 / not_governed 11.2 / distinguished 9.9%; second part (909) 37.2 / 25.7 / 14.2 / 12.9 / 10.0%. gen2 trained
  on all 3,030 rows (379 steps = 3,030 / 8). — [M40](measurements/M40-gen2-sft.md); `results/sft/gen2/sft.jsonl`

**Conditional label balances (computed here, same files).**

| subset of case-served rows | gen1 | gen2 |
|---|---|---|
| In-domain served case (gen1: self, neighbor, noflip, same_domain_flip; gen2 adds hardneg-in, distinguished-in, lookalike) | 1,456 rows: follows 65.2%, flips 34.8% | 1,652 rows: follows 49.4% (incl. 217 hardneg), flips 30.7%, distinguished 11.4%, not_governed 8.5% (lookalike) |
| In-domain, case governs (exclude not_governed) | follows 65.2%, flips 34.8% | 1,511: follows 54.0%, flips 33.6%, distinguished 12.4% (departures 46.0%) |
| Cross-domain served case (transfer, transfer_flip, random; gen2 adds hardneg-x, distinguished-x) | 754 rows: flips 37.5%, follows 34.1%, not_governed 28.4% | 949 rows: follows 35.8%, flips 29.8%, not_governed 22.6%, distinguished 11.8% |
| Cross-domain, case governs | 540: flips 52.4%, follows 47.6% | 735: follows 46.3%, flips 38.5%, distinguished 15.2% |
| same_domain_flip vs its follows counterparts (self + neighbor + noflip) | 507 vs 949 → flips 34.8% | 507 vs 599 → flips 45.8% (38.3% if the 217 in-domain hardneg follows rows count) |
| transfer_flip vs transfer | 283 vs 257 → flips 52.4% | 283 vs 257 → flips 52.4% (45.4% with the 83 cross-domain hardneg rows) |
| Unrelated cases | all 214 cross-domain; "every same-domain case in training is relevant" ([M30](measurements/M30-sft-gen1-mix-inventory.md)) | 214 cross-domain random + 141 same-domain lookalike |

**Contrast and diversity structure (computed here).**
- gen1: 438 X1s. 403 X1s have both a follows row and a flips row (205 follows+flips, 198 follows+flips+not_governed); 19
  follows only; 16 follows + not_governed. This matches [M30](measurements/M30-sft-gen1-mix-inventory.md).
- Every gen1 X1 with a same_domain_flip row (385) also has a self/neighbor/noflip row, and every X1 with transfer_flip (214)
  also has transfer.
- gen2's trims broke some in-domain contrasts: only 328 of the 385 same_domain_flip X1s keep a self/neighbor/noflip row.
  About 17 X1s have flips/distinguished but no follows row. transfer_flip / transfer stay fully paired (214 of 214).
- Rows per X1 within an arm: same_domain_flip 507 rows over 385 X1s and 507 distinct served cases (max 3 per X1);
  transfer_flip 283 rows over 214 X1s and 283 distinct served cases (max 3); every other original arm has ≤ 1 row per X1
  (noflip ≤ 2). The two flip arms are the only original arms that repeat a trace. gen2's distinguished (300 rows / 253
  X1s) and hardneg (300 / 197) also repeat traces.
- Option count (gen1): 2 options 60.0%, 3 options 34.6%, 4 options 5.4%, similar across relations. Hand-up golds 30 of
  2,210 (hold 24, ask 6). Flip conditions per case: 3 in every row. — [M30](measurements/M30-sft-gen1-mix-inventory.md)
- Completion length by arm (gen1 median words): random 1,058, self 1,212, same_domain_flip 1,218, noflip 1,221, neighbor
  1,329, transfer 1,376, transfer_flip 1,376. Length is longer cross-domain, but not by relation. —
  [M30](measurements/M30-sft-gen1-mix-inventory.md)
- Note: [context/research/24-sft-data-mixture-and-forgetting-2026-12-06.md](context/research/24-sft-data-mixture-and-forgetting-2026-12-06.md)
  quotes a slightly different gen1 inventory (2,217 rows; transfer_flip 286, neighbor 266, transfer 258, random 216) from
  `docs/CATCHUP-2026-12-06.md`. M30 and the training files say 2,210 / 283 / 265 / 257 / 214. Use M30.

**What was planned vs built.**
- gen2 planned shares (Peter approved gen2 on 2026-12-11 night: "Approved; build it overnight"): "follows ~28%, flips ~26%,
  not_governed ~12%, distinguished ~10%, hard-negative follows ~10%, no case ~14%". The build landed on exactly these
  (28.3 / 26.1 / 11.7 / 9.9 / 9.9 / 14.2). — [EXPERIMENT-PLAN §0, §6.2](docs/EXPERIMENT-PLAN-2026-12-11.md);
  [gen2 report](results/sft/gen2/report.md)
- Extension arms (flip_neighbor 380, xd_neighbor 227, xd_noflip 157 train cells) and revised (211) are kept out of
  training on purpose: "They are the evidence that SFT generalizes to relationships it never saw … Training on them would
  cost the paper that result." — [GEN2-MIX-PROPOSAL §2](docs/GEN2-MIX-PROPOSAL-2026-12-08.md)
- The proposal's own reasoning on the target share: "That is more distinguished than review 24's ~8% … To land near 8%
  distinguished and ~2,600 rows: … take 600 instead of 350 out of the saturated arms … Recommendation: build everything,
  then choose the mix in code (a row budget per slice), so that the 2×2 mix ablation costs no new generation." —
  [GEN2-MIX-PROPOSAL §3](docs/GEN2-MIX-PROPOSAL-2026-12-08.md)
- Planned attribution runs, not run: "(a) gen2 with the full prompt vs gen2 bare … (b) gen2 with vs without the
  distinguished + hard-negative slices: the 80/20 test. Each is one more SFT run (~5–6 h)." —
  [EXPERIMENT-PLAN §6.2](docs/EXPERIMENT-PLAN-2026-12-11.md). M40: "The clean test needs a training run: gen1's rows with
  the one-line prompt, or gen2's rows without the distinguished/hardneg/lookalike arms. That is Peter's call; not run."
  (gen1-min, the first of those two, was then run as M41.) — [M40](measurements/M40-gen2-sft.md)
- Literature-derived factorial proposed on 2026-12-06 and not run: "2×2×2 factorial at fixed 2,200 rows and one epoch:
  negative share 10% vs 25% (incl. no-case 10%) × random vs half look-alike unrelated × 0% vs 12% general replay; plus a
  zero-negative ablation and 2 seed repeats = 11 runs … ≈ 55 GPU-hours … the replay factor is the least urgent; dropping
  it halves the cost." — [SFT-MIX-REVIEW](docs/SFT-MIX-REVIEW-2026-12-06.html);
  [review 24 item 15](context/research/24-sft-data-mixture-and-forgetting-2026-12-06.md)
- Standing mix rule in the risk register (R1, lookup shortcut): "Keep listed-item variants a minority; realize flips
  indirectly …; unlisted-change operators labeled by independent solve; thin cards in training; report results by
  variant family." Status "now (mix rule)". gen1's 790 flips are all listed-item flips (35.7% of rows). In gen2 they are
  26.1%, alongside 300 unlisted-difference distinguished rows. — [RISK-REGISTER R1](docs/RISK-REGISTER.md)

### Inferences
- gen2 changed the relative shares of flip arms only by dilution. So the "16.7% / 9.3%" figures have never been varied
  with the flip row count held or changed independently. Absolute flip exposure (790 rows, one pass) was the same in
  gen1-min and gen2.
- The shift that did happen is in the departure prior conditional on an in-domain governing case: 34.8% → 46.0%. It comes
  from trimming the in-domain follows arms (−350) and adding 188 in-domain distinguished rows. The data-effect losses in
  Q2 sit on in-domain follows-type arms (self, revised).

### Gaps
- No run varies the share of same_domain_flip or transfer_flip alone. There is no dose-response for flip share.
- No run separates trims, new arms, no-case rows and the grounding rewrite. M41's "data effect" bundles all of them, and
  the grounding rewrite changed 1,045 of gen2's 1,206 follows targets but only 61 of 790 flip targets
  ([M40](measurements/M40-gen2-sft.md)).
- One training seed per configuration.

## Q2. Per-arm accuracy (base, gen1, gen1-min, gen2) and the relation labels models produce

### Takeaway
After SFT, the flip arms sit at about the same accuracy in every model: same_domain_flip 94–96%, transfer_flip 78–80%.
That holds even though the flip share fell from 35.7% to 26.1% and the in-domain departure prior rose. What moves with
the mix is false departure on follows arms. It goes from 1.7% (gen1, full prompt) to 5.8% (gen1-min) and 8.3% (gen2,
flips 5.3% + distinguished 3.0%). It is concentrated in revised (gen2: 14 distinguished + 14 flips of 29 errors) and
noflip. Over-following on flip arms falls slightly as the departure share rises (5.8% → 5.0% → 3.8%).

### Cited Findings
**Choice accuracy on full val** (485 cells + no-case control, k = 4; unparsed = wrong). Base and gen1 use the full v4
prompt; gen1-min and gen2 use the one-line v4min prompt.

| arm | base | gen1 (2 ep.) | gen1-min (1 ep.) | gen2 (1 ep.) |
|---|---|---|---|---|
| no case | 51.6 | 57.8 | 0.4 (243/244 unparsed) | 62.3 |
| self | 85.2 | 98.8 | 98.0 | 93.9 |
| neighbor | 80.0 | 95.0 | 90.0 | 86.1 |
| transfer | 76.3 | 97.4 | 89.1 | 88.5 |
| xd_neighbor* | 68.0 | 85.9 | 81.2 | 89.8 |
| noflip | 89.2 | 100.0 | 97.3 | 93.2 |
| xd_noflip* | 91.7 | 97.6 | 92.9 | 92.9 |
| revised* | 95.8 | 95.8 | 91.7 | 75.8 |
| same_domain_flip | 3.3 | 94.5 | 94.1 | 95.6 |
| flip_neighbor* | 15.1 | 89.6 | 76.6 | 84.9 |
| transfer_flip | 18.0 | 78.5 | 77.9 | 80.2 |
| follows five (self, neighbor, transfer, revised, noflip) | 84.7 | 97.5 | 93.6 | 88.6 |
| distinguished (M39 cells) | 8.1 | 77.7 | 75.4 | 82.3 |
| hardneg (M39 cells) | 85.1 | 95.3 | 94.2 | 93.8 |

(* = not trained in any generation.) — [M41 full-val table](measurements/M41-gen1min-prompt-ablation.md),
[M40](measurements/M40-gen2-sft.md). Saved script: `code/eval/analysis/m41_gen1min_fullval.py`. Runs:
`results/pairs-v1/eval-val/{base-v4B,sft-final-v4B,sft-gen1min-v4minB,sft-gen2-v4minB}` (+ `-gen2dist`).

- Unrelated (random) arm on the rebuilt train-only cells: % answer key base 45.1, gen1 60.7, gen2 66.0. % agree with own
  no-case choice: base 54.9, gen1 59.8, gen2 60.7. gen1-min's agreement is undefined (no parsed no-case choice). —
  [M40 note / M42](measurements/M40-gen2-sft.md)

**Decomposition, paired by cell, 95% bootstrap over X1** ("prompt" = gen1 → gen1-min, which also includes the recipe
change from 2 epochs cosine to 1 epoch WSD; "data" = gen1-min → gen2):

| arm | prompt (+ recipe) | data |
|---|---|---|
| follows five | −3.9 [−5.8, −2.1] | −5.1 [−8.2, −2.0] |
| self | −0.8 [−2.9, +1.2] | −4.1 [−7.8, −1.2] |
| neighbor | −5.0 [−10.0, −0.6] | −3.9 [−10.6, +2.2] |
| transfer | −8.3 [−14.7, −2.6] | −0.6 [−7.1, +5.8] |
| xd_neighbor | −4.7 [−14.8, +4.7] | +8.6 [−0.8, +18.0] |
| noflip | −2.7 [−5.6, −0.7] | −4.1 [−10.8, +1.4] |
| revised | −4.2 [−7.5, −0.9] | −15.8 [−28.4, −5.6] |
| same_domain_flip | −0.4 [−4.0, +3.0] | +1.5 [−1.2, +4.5] |
| flip_neighbor | −13.0 [−20.0, −6.6] | +8.3 [−1.5, +17.2] |
| transfer_flip | −0.6 [−8.1, +7.1] | +2.3 [−5.6, +10.6] |
| distinguished | −2.3 [−7.8, +2.9] | +6.9 [+0.8, +13.5] |
| hardneg | −1.1 [−3.4, +1.1] | −0.4 [−4.0, +3.5] |

— [M41](measurements/M41-gen1min-prompt-ablation.md). Draw-to-draw noise: two gen1-min draws of the same 848 follows-arm
requests gave 794 vs 783 right; 77 of 848 choices differ, which the CIs do not include. —
[M41 caveats](measurements/M41-gen1min-prompt-ablation.md)

**Relation labels on full val (computed here from each run's `samples.jsonl`, field `model_relation`; deduplicated by
`sample_id`; my per-arm accuracies reproduce M40/M41 exactly).**

| metric | base | gen1 ckpt-100 | gen1 ckpt-300 | gen1 final | gen1-min | gen2 |
|---|---|---|---|---|---|---|
| follows-type arms (7 arms, 1,060 replies) labelled `flips` | 0 (0.0%) | 65 (6.1%) | 26 (2.5%) | 18 (1.7%) | 62 (5.8%) | 56 (5.3%) |
| … labelled `flips` or `distinguished` | 56 (5.3%, all distinguished) | 66 (6.2%) | 26 (2.5%) | 18 (1.7%) | 62 (5.8%) | 88 (8.3%) |
| flip arms (3 arms, 636 replies) labelled `follows` (over-following) | 515 (81.0%) | 97 (15.3%) | 57 (9.0%) | 37 (5.8%) | 32 (5.0%) | 24 (3.8%) |
| same_domain_flip: label right / acc given label right | 0.0% / — | 85.3% / 88.4% | 93.4% / 94.9% | 96.3% / 97.7% | 96.7% / 97.3% | 97.1% / 98.1% |
| flip_neighbor: label right / acc given label right | 1.6% / — | 80.7% / 85.8% | 88.0% / 87.6% | 93.2% / 93.9% | 93.2% / 82.1% | 95.8% / 87.5% |
| transfer_flip: label right / acc given label right | 0.0% / — | 77.9% / 79.1% | 86.6% / 85.9% | 87.2% / 88.0% | 89.5% / 84.4% | 87.8% / 86.8% |
| transfer (follows): label right / acc given label right | 85.9% / 85.1% | 90.4% / 92.2% | 91.7% / 97.9% | 94.2% / 99.3% | 88.5% / 95.7% | 89.7% / 91.4% |

Sources: `results/pairs-v1/eval-val/{base-v4B,sft-ckpt100-v4B,sft-ckpt300-v4B,sft-final-v4B,sft-gen1min-v4minB,sft-gen2-v4minB}/samples.jsonl`.
The ckpt-100 and ckpt-300 runs used the old random cells, which does not affect these arms.

**Error labels per arm (computed here; fo = follows, fl = flips, di = distinguished, ng = not_governed).**
- transfer_flip errors: gen1 final 37 (fo 14, fl 18, ng 5); gen1-min 38 (fo 10, fl 24, ng 4); gen2 34 (fo 11, fl 20,
  ng 3); ckpt-300 39 (fo 16, fl 21, ng 2); base 141 (fo 109, di 16, ng 8, unparsed 8).
- same_domain_flip errors: gen1 final 15 (fo 9, fl 6); gen1-min 16 (fo 9, fl 7); gen2 12 (fo 6, fl 5, di 1).
- revised errors: gen1-min 10 (all fl); gen2 29 (di 14, fl 14, fo 1). noflip errors: gen1 final 0; gen1-min 4 (fl 3);
  gen2 10 (fl 8, di 1, fo 1). self errors: gen1 final 3 (fl 3); gen1-min 5 (fl 2, fo 2, unparsed 1); gen2 15 (fl 9, di 2,
  ng 1, fo 3). These match M40's "8 of its 10 errors are labelled flips" and M41's revised and self counts. —
  [M40](measurements/M40-gen2-sft.md), [M41](measurements/M41-gen1min-prompt-ablation.md)
- M41's reading of the label counts: "Consistent with gen2's mix: 41.9% of case-served gen2 rows depart from the case
  (flips + distinguished), against 35.7% in gen1." Across all five follows arms (right or wrong choice), gen2 labels 26
  replies `distinguished` (19 wrong) and 47 `flips` (44 wrong); gen1-min labels 0 and 45 (27 wrong). —
  [M41](measurements/M41-gen1min-prompt-ablation.md)
- M40's untested hypothesis for revised: "With the distinguished rows, gen2 may have learned to treat a weighing that does
  not match the live facts as a decisive difference." — [M40](measurements/M40-gen2-sft.md)
- gen2 with the full v4 prompt (a prompt it was not trained on): "Of its 190 errors, 98 are labelled `distinguished`" on
  the follows arms (77.6% vs 88.6% with its own prompt). — [M40 ablation](measurements/M40-gen2-sft.md)
- Distinguished labels: gen1 never says `distinguished` (1 of 260) and says `flips` on 193. 146 of 260 (56.2%) cite the
  case's would_not_change item as `via` ([O45](docs/OBSERVATIONS.md)). gen1-min says `flips` on 222 of 260. gen2 says
  `distinguished` on 235 of 260, label right 90.4%. Hardneg rows labelled `distinguished` by gen2: 16 of 276 (computed
  here). — [M39 row in README](measurements/README.md), [M41](measurements/M41-gen1min-prompt-ablation.md)
- flip_neighbor under the one-line prompt: "32 of gen1-min's 45 wrong replies there are labelled `flips` with the wrong
  live option. The flip is recognized; the carry-over onto the rewritten live options fails." —
  [M41](measurements/M41-gen1min-prompt-ablation.md)
- Base over-follows: it copies an in-domain flip's verdict in 95.5% of replies (3.8% right). gen1 final copies 3.6%.
  transfer_flip copy rates: base 71.3%, ckpt-300 12.0%, final 14.0%. Copy is the one flip arm where epoch 2 did not reduce
  copying. — [M17](measurements/M17-sft-gen1-val-eval.md)
- Shortcut-cue check on flips (gen1 final): flip cells whose only would_change item is `flip1` (indistinguishable by id
  and count from follows cells) are 94.3% right, lone-`flip2` flip cells 73.3%. "The adapter does not use it … Content-level
  cues are not ruled out." — [M17](measurements/M17-sft-gen1-val-eval.md)

### Inferences
- **Over-predicting departures.** All one-line-prompt models (gen1-min, gen2) over-predict departures on follows arms at
  5–8%, against 1.7% for gen1 with the full prompt. The `flips` part is about the same with 35.7% flip rows (gen1-min,
  5.8%) as with 26.1% (gen2, 5.3%). gen2's extra false departures are the new `distinguished` label (3.0%), concentrated
  in revised. So the measured false-departure behavior tracks the departure classes in the mix (the distinguished slice
  and the trims), not the flip share.
- **No over-predicting `follows`.** No trained model shows it: flip-arm over-following is 3.8–5.8% after a full epoch.
  It shrinks slightly as the mix's departure share rises.

### Gaps
- No item-level read of why revised errors split into distinguished and flips. M40's hypothesis is untested.
- The error-label counts above are mine (ad hoc, code only). M41's script saves the full-val tables, but not every
  label count.

## Q3. Epoch count: validation loss by step, accuracy by checkpoint

### Takeaway
On gen1, epoch 2 barely moved val loss: 0.4175 → 0.4134 (−0.004), against −0.05 on train loss. Peter fixed one epoch
on that basis (2026-11-14). But accuracy paired by X1 shows epoch 2 bought +5.9 [+3.2, +8.7] on the flip arms pooled
(flip_neighbor +11.3, an untrained arm) and nothing on follows (−0.3).

A one-epoch WSD run that decays to zero (gen1-min) matches gen1-final on same_domain_flip (−0.4) and transfer_flip
(−0.6), but not on flip_neighbor (−13.0). That comparison is confounded with the prompt change.

transfer_flip plateaus at ≈ 77–80% from end of epoch 1 onward in every run.

### Cited Findings
**gen1 run (2 epochs, cosine, lr 1e-4, r 16, eff. batch 8, 554 steps; val = `results/sft/gen-val/golden.jsonl`, 296 rows):**

| step | 50 | 100 | 150 | 200 | 250 | 300 | 350 | 400 | 450 | 500 | 550 | 554 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| epoch | 0.18 | 0.36 | 0.54 | 0.72 | 0.90 | 1.08 | 1.26 | 1.45 | 1.63 | 1.81 | 1.99 | 2.00 |
| val loss | 0.4646 | 0.4382 | 0.4289 | 0.4222 | 0.4175 | 0.4175 | 0.4160 | 0.4147 | 0.4135 | 0.4137 | 0.4134 | 0.4134 |
| val entropy | 0.487 | 0.420 | 0.432 | 0.407 | 0.416 | 0.383 | 0.381 | 0.376 | 0.374 | 0.370 | 0.372 | 0.372 |

- Train loss: epoch-1 mean 0.472, epoch-2 mean 0.387, "with a step drop in training loss at the epoch boundary (step
  277), the sign of seeing rows again". "Validation entropy keeps falling in epoch 2 (0.416 -> 0.372) while loss is flat."
  — [M16](measurements/M16-sft-run-gen1.md)
- Decision: "**Decision (Peter, 2026-11-14):** later SFT runs train one epoch (`sft_lora.v4-1epoch.yaml`)." —
  [M16](measurements/M16-sft-run-gen1.md); also in CLAUDE.md ("SFT trains one epoch … after M16: epoch 2 of gen1 mostly
  refit the training rows").

**Accuracy by gen1 checkpoint (full val, X1-averaged, 95% family bootstrap; M31):**

| relationship | base | ckpt-100 (0.36 ep.) | ckpt-300 (≈ end ep. 1) | final (ep. 2) |
|---|---|---|---|---|
| no case | 51.6 | 56.1 | 61.5 | 57.8 |
| own case | 85.2 | 95.9 | 98.4 | 98.8 |
| in-domain flip | 3.8 | 79.5 | 89.5 | 95.3 |
| flip-neighbor* | 15.9 | 73.2 | 79.6 | 90.9 |
| flip-transfer | 18.4 | 68.0 | 79.0 | 80.1 |
| cross-domain transfer | 76.3 | 89.7 | 96.2 | 97.4 |
| cross-domain neighbor* | 68.0 | 87.5 | 90.6 | 85.9 |
| unrelated | 46.7 | 59.4 | 61.9 | 62.7 |

Paired by X1: ckpt-300 → final (epoch 2): follows pooled −0.3 [−1.6, +1.0]; in-domain flip +5.8 [+2.0, +10.4];
flip-neighbor +11.3 [+5.6, +17.5]; flip-transfer +1.1 [−7.4, +7.8]; flip arms pooled +5.9 [+3.2, +8.7]; no case −3.7
[−9.7, +2.5]. ckpt-100 → ckpt-300: follows +4.6, flips pooled +8.5. — [M31](measurements/M31-rl-pilots-fullval.md),
`results/pairs-v1/eval-val/m31-sft-trajectory.md`
- [O42](docs/OBSERVATIONS.md): "SFT learns to follow a case fast and to reject a flipped one slowly … ckpt-100 already
  follows applicable cases at 92.0% pooled … flip arms … 77.0%, against 91.4% … Not over-following a flipped precedent is
  the slow skill." M31: "This does not decide the one-epoch rule. Checkpoint-300 sat mid-schedule (learning rate about
  half its peak), so a one-epoch run that decays to zero may close the gap. It does mean the gen2 one-epoch run should be
  checked against gen1-final on the flip arms specifically, not on loss."
- M17 (pre-correction) had read the checkpoint difference as overlapping intervals. M31 corrected this: "overlapping
  independent intervals are not a test. Paired by X1, epoch 2's flip gain is real." —
  [M17](measurements/M17-sft-gen1-val-eval.md)

**One-epoch runs (config `code/training/configs/sft_lora.v5-wsd-branch.yaml`: lr 1e-4, warmup-stable-decay with a cosine
decay over the last 10% of steps to 0, sequential order for the 70/30 branch). Val = `results/sft/gen2/val/golden.jsonl`
(299 rows: same_domain_flip 68, self 61, neighbor 45, transfer_flip 43, transfer 39, noflip 37, nocase 3, random 3;
computed here).** Not comparable to gen1's val loss (different val set).

| step | 50 | 100 | 150 | 200 | 250 | 300 | 350 | final |
|---|---|---|---|---|---|---|---|---|
| gen1-min (277 steps) val loss | 0.4697 | 0.4475 | 0.4368 | 0.4305 | 0.4265 | — | — | 0.4233 (277) |
| gen2 (379 steps) val loss | 0.4783 | 0.4519 | 0.4543 | 0.4394 | 0.4361 | 0.4312 | 0.4333 | 0.4319 (379) |

— `results/sft/run-gen1-min/log_history.json`, `results/sft/run-gen2/checkpoint-379/trainer_state.json` (computed
here); [M40](measurements/M40-gen2-sft.md), [M41](measurements/M41-gen1min-prompt-ablation.md). gen2's val loss is not
monotone (bumps at 150 and 350). Its val set has no distinguished, hardneg or lookalike rows and only 3 no-case rows, so it
favors gen1-style data.

- gen1-min (1 epoch) vs gen1 final (2 epochs), confounded with the prompt: same_domain_flip 94.1 vs 94.5, transfer_flip
  77.9 vs 78.5, flip_neighbor 76.6 vs 89.6. — [M41](measurements/M41-gen1min-prompt-ablation.md). M41: "'Prompt effect'
  also includes the recipe change (gen1: v3 config, 2 epochs; gen1-min: v5-wsd-branch, 1 epoch)."
- Hyperparameter proxy (1 epoch on a 554-row arm-stratified quarter of gen1, val loss): lr 5e-5 0.47508, 1e-4 0.45964 /
  0.45873 (seed gap 0.00091), 2e-4 0.44728, 4e-4 0.44134, 8e-4 0.44558; lr 4e-4 at eff. batch 4 0.43575 (best, −0.023 vs
  baseline); rank 32 and dropout 0 within noise. "Paused while Peter and Claude revisit what SFT should optimize before RL
  (validation loss may be the wrong target if SFT is only a warm start)." The v5 config still uses lr 1e-4 and eff. batch
  8. — [M19](measurements/M19-sft-autoresearch.md)
- RL headroom shrinks with SFT depth: "Only 17.7% of the final adapter's groups are mixed (some right, some wrong); 35.6%
  at checkpoint-100." — [EXPERIMENT-PLAN §5 table](docs/EXPERIMENT-PLAN-2026-12-11.md), [M21](measurements/M21-rl-headroom.md)

### Inferences
- Loss and accuracy disagree on epoch 2. The loss-based rule (one epoch) may give up flip-arm discernment unless the LR
  decay to zero recovers it. gen1-min suggests the decay recovers it on same_domain_flip and transfer_flip, but not on
  flip_neighbor (prompt-confounded).
- transfer_flip is flat at ≈ 77–80% from ckpt-300 onward (77.3 pooled at ckpt-300, 78.5 final, 77.9 gen1-min, 80.2
  gen2). Neither a second epoch (+1.1, n.s.) nor a lower share moves it.

### Gaps
- No clean epoch ablation: same data and prompt, 1 vs 2 epochs, both decayed to zero. Also no gen2 run at 2 epochs and no
  higher-LR run confirmed on full data.
- No accuracy-by-checkpoint eval for gen2's or gen1-min's intermediate checkpoints (branch checkpoints 266 / 193 exist on
  disk).

## Q3b. Side effects / forgetting, and whether general data was mixed in

### Takeaway
No general (non-task) or replay data was in gen1, gen1-min or gen2. Every gen2 row is a task row, including the 429
no-case rows. Side effects were measured only for gen1 checkpoints and the RL pilots. Instruction following, math,
knowledge and tool-call headline numbers are flat (±1.4). The real costs are:
- defeasible-inference rigidity (δ-NLI −4.8, z −4.35);
- reasoning less when not asked (MuSR default prompt);
- dropping fixed answer lines (BBQ ambiguous −11.6);
- 3–5 points lower accuracy on answered knowledge-heavy items (MMLU-Pro −3.1, CaseHOLD −3.2) behind flat headlines.

General replay was proposed (review 24: 10–15%; factorial 0% vs 12%), never run, and judged "least urgent".

### Cited Findings
- gen1: "No no-case rows. No general (non-task) rows." — [M30](measurements/M30-sft-gen1-mix-inventory.md). gen2's arms
  are listed in Q1 (computed here): no general slice. Its "nocase" rows are task scenarios without a served case
  ([M40](measurements/M40-gen2-sft.md)).
- **M29 capability suite** (gen1 checkpoints; thinking off, T = 0, 4,096 tokens): IFEval base 85.8 / SFT final 84.6;
  GSM8K 93.2 / 92.2; MMLU-Pro 55.3 / 55.9; MuSR murder mysteries 62.4 / 55.6 (paired 23 better / 40 worse, z −2.14);
  BFCL simple 93.0 / 92.0, multiple 92.5 / 92.0, irrelevance 83.3 / 82.1; YAML leak 0/1291 for every model.
  - Truncation-corrected: "MMLU-Pro is not flat." Paired on items both answered: SFT final 78.7 → 75.6 (z −2.73),
    ckpt-100 78.8 → 74.8 (z −3.35), final+RL 79.5 → 77.7 (z −1.63). MuSR object placements dip "mostly format" (5.9% bare
    answers).
  - GPQA at 4,096 tokens invalid (≈ half truncated). XSTest not run (gated dataset).
  - Status PARTIAL. — [M29](measurements/M29-capability-suite.md)
- **M32 analogy-adjacent suite** (base / SFT final / ckpt-100 / ckpt-300 / ckpt-100+RL / final+RL / RL-zero):
  - δ-NLI 81.6 / 76.8 (z −4.35) / 77.9 (z −3.62) / 78.2 (z −3.16) / 80.7 (z −0.86) / 77.3 (z −3.95) / 80.6.
  - BBQ overall 93.5 → 86.8 (z −8.84); ambiguous 93.2 → 81.6; disambiguated 93.8 → 92.1.
  - FaithEval unanswerable 66.2 → 66.2 (ckpt-100 57.8, z −4.24).
  - CaseHOLD 67.6 → 67.6 headline; on 440 items both answered 76.4 → 73.2 (z −1.91), ckpt-100 −5.0 (z −2.99).
  - QuALITY 76.4 → 74.4 (both-answered 78.9 → 76.0, z −1.91).
  - LegalBench rules 71.8 → 73.3 (final+RL 76.9, z +2.11).
  - ARN 57.9 → 68.7 (z +7.99), but +1.9 n.s. on both-answered items.
  - MuSR with a CoT prompt: SFT ≥ base on all 3 domains (+0.8 / +1.2 / +4.4).
  - — [M32](measurements/M32-analogy-adjacent-suite.md)
- [O35](docs/OBSERVATIONS.md) (δ-NLI audit, social subset, Luna-coded): "SFT treats the conclusion as an exceptionless
  rule twice as often (19.8% vs 10.7%) … dismisses the information because it is not an explicit counter-claim twice as
  often (18.5% vs 9.2%) … Rigid-rule errors: 56 vs 25. That is +31 of SFT's +39 extra errors." Hypothesis: "an imprint of
  our method's flip logic: a case's verdict changes only when one of its listed would_change conditions holds. Training
  has no row where an unlisted difference changes the decision." Epoch sensitivity: ckpt-100 −3.7, ckpt-300 −3.3,
  final −4.8.
- [R103](docs/RISK-REGISTER.md): "SFT may teach rule rigidity: only listed conditions can change a conclusion … Build the
  distinguished arm … and add it to the mix; keep δ-NLI + audit in the side-effect suite for every run." Status "next
  mix". [R105](docs/RISK-REGISTER.md): flip targets argue a flip condition holds from absence in 39.7% of in-domain flip
  and 37.1% of flip-transfer SFT rows (pattern P04, M35), "a mirror of the δ-NLI rigidity … and a plausible mechanism for
  it (hypothesis)". The SFT-MIX-REVIEW set a success bar: "an SFT ablation whose success includes the δ-NLI rigid-rule
  rate falling below 15%" ([SFT-MIX-REVIEW](docs/SFT-MIX-REVIEW-2026-12-06.html)).
- [O36](docs/OBSERVATIONS.md): SFT drops the required answer line (70 vs 1 ambiguous BBQ replies) and commits under
  ambiguity more (names a person in 117 vs 68 of 1,015). Bias-aligned share is lower (59% vs 68%). "That fits a training
  set where every row decides and hand-up golds are 30 of 2,210 (M30) … Both are candidates for the mix: general replay
  with format-following rows; ambiguous / hand-up rows."
- [O34](docs/OBSERVATIONS.md) / [M29 audit](measurements/M29-capability-suite.md): on MuSR murder mysteries SFT gives
  reasons in 56.0% of replies vs base 72.8%.
- [O43](docs/OBSERVATIONS.md) / [M37](measurements/M37-sft-bare-prompt.md): without the method/format instructions, gen1
  writes 0 YAML documents in 627 replies and acts directly ("gen1 learned 'write these steps well when told to', not
  'reason from a served case'"). This led to gen2's one-line prompt.
  - [O47](docs/OBSERVATIONS.md): gen1-min (trained only on case-served one-line prompts) writes no parseable record with
    no case served (243/244). "A model trained only on bare prompts needs no-case rows (or the format) for every prompt
    shape it will meet at eval." gen2's 429 no-case rows fixed this (0 unparsed).
- [R48](docs/RISK-REGISTER.md) (forgetting, defined, 2026-10-25): mitigation "Replay a slice of general instruction data;
  modest LoRA rank". Status "later". The literature review recommended "~10-15% rows of base-Granite self-answers to
  general, instruction-following, tool-use and safety prompts" and "~3% refusal/compliance rows". —
  [review 24](context/research/24-sft-data-mixture-and-forgetting-2026-12-06.md)
- RL as a partial remedy: ckpt-100+RL cuts δ-NLI to −0.9 and MMLU-Pro answered-item loss to −1.8. RL from the final
  adapter does not fix δ-NLI (−4.2). — [M32](measurements/M32-analogy-adjacent-suite.md),
  [M29](measurements/M29-capability-suite.md)
- Discrepancy: M31 says "MuSR murder mysteries is the possible cost of epoch 2 (M29: final 55.6 vs ck300 59.6)". But
  M29's table has no ckpt-300 column; 59.6 is ckpt-100+RL there. In M32's CoT-prompt MuSR, ckpt-300 is 65.2 vs final
  64.8. — [M31](measurements/M31-rl-pilots-fullval.md) vs [M29](measurements/M29-capability-suite.md),
  [M32](measurements/M32-analogy-adjacent-suite.md)

### Inferences
- The side-effect evidence points at mixture content more than at general replay:
  - the rigidity cost is plausibly tied to having only listed-condition flips (35.7% of gen1 rows) and no distinguished
    rows;
  - the commit-under-ambiguity cost is tied to near-zero hand-up golds.
- gen2 addresses the first, with 300 distinguished rows and flips diluted to 26.1%, but nobody has measured whether gen2
  reduces δ-NLI rigidity.

### Gaps
- No M29/M32 side-effect run on gen1-min or gen2 (`results/capability/` holds only `m29-20261206` and `m32-20261207`), so
  the effect of gen2's mix change on δ-NLI or BBQ is unmeasured.
- XSTest/safety not run. GPQA at 12k tokens and MMLU-Pro at 12k were queued (status not found).
- No general-replay run at any fraction.

## Q4. Does the flip share (same_domain_flip 16.7%, transfer_flip 9.3% of gen2) matter? What the measured behavior says

### Takeaway
Within the range observed, the measured behavior says the flip shares are not the binding constraint:
- Flip-arm accuracy and flip-label accuracy are level or slightly up from gen1-min (35.7% flips) to gen2 (26.1%), at the
  same absolute flip row counts:
  - same_domain_flip 94.1 → 95.6 (+1.5 [−1.2, +4.5]);
  - transfer_flip 77.9 → 80.2 (+2.3 [−5.6, +10.6]);
  - flips labelled follows 5.0% → 3.8%.
- transfer_flip's ≈ 20% error is half "flip recognized, wrong live option" (cross-domain option mapping). That rate has
  been flat since the end of gen1's first epoch, independent of epochs, prompt and mix.
- The share that does show a cost is the overall departure prior, not the flip share: false departures on follows arms
  (revised, noflip, self) rise with gen2's added distinguished rows and in-domain trims.
- None of this was tested by varying the flip shares, so it is weak evidence about larger cuts.

### Cited Findings
- Absolute flip rows identical across gen1, gen1-min and gen2 (507 + 283); only the denominator changed (2,210 → 3,030).
  — Q1 table; [EXPERIMENT-PLAN §6.2](docs/EXPERIMENT-PLAN-2026-12-11.md)
- Data effect (gen1-min → gen2, same prompt and recipe) on flip arms: same_domain_flip +1.5 [−1.2, +4.5], transfer_flip
  +2.3 [−5.6, +10.6], flip_neighbor +8.3 [−1.5, +17.2]. On follows arms: revised −15.8 [−28.4, −5.6], self −4.1 [−7.8,
  −1.2]. — [M41](measurements/M41-gen1min-prompt-ablation.md)
- M40 summary: "flips about level: same_domain_flip +1.1, transfer_flip +1.7, flip_neighbor −4.7" (gen2 vs gen1). —
  [M40](measurements/M40-gen2-sft.md)
- transfer_flip accuracy across models (pooled, computed here): ckpt-100 66.3, ckpt-300 77.3, gen1 final 78.5, gen1-min
  77.9, gen2 80.2.
  - Accuracy given the right `flips` label: 79.1 / 85.9 / 88.0 / 84.4 / 86.8.
  - same_domain_flip given the right label: 88.4 / 94.9 / 97.7 / 97.3 / 98.1.
  - About half of transfer_flip errors are labelled `flips` with the wrong option: gen1 final 18 of 37, gen1-min 24 of
    38, gen2 20 of 34.
  - In-domain, most errors are `follows`: gen1 final 9 of 15, gen2 6 of 12.
  - Source: `samples.jsonl` of the runs listed in Q2.
- The M17 reading of flip-transfer: "the weakest of the flip arms (cross-domain and flipped at once)". Copy rate on
  flip-transfer stayed 12.0% (ckpt-300) → 14.0% (final), while in-domain flip copying fell 8.9% → 3.6%. —
  [M17](measurements/M17-sft-gen1-val-eval.md)
- Epoch 2 left flip-transfer flat (+1.1 [−7.4, +7.8]) while in-domain flip (+5.8) and flip_neighbor (+11.3) gained. —
  [M31](measurements/M31-rl-pilots-fullval.md)
- RL did not move it either: flip-transfer +2.9 [−6.8, +12.1] (ck100rl1) and +3.7 [−4.6, +12.1] (grpo-pilot1), both
  n.s. — [M31](measurements/M31-rl-pilots-fullval.md)
- Cross-domain option mapping is the prompt-sensitive skill: the one-line prompt costs transfer −8.3 and flip_neighbor
  −13.0, with errors "labelled `follows` with the wrong option" (neighbor 16 of 21, transfer 14 of 22 in the first draw).
  "The v4 method text … helps the option mapping across rewritten facts and domains … Not yet tested directly." Yet
  "transfer_flip is also level (−0.6), so the reading does not cover every rewritten arm." —
  [M41](measurements/M41-gen1min-prompt-ablation.md)
- Departure-prior side: in gen2, the share of departures among in-domain governing rows rose from 34.8% to 46.0%
  (computed here, Q1). Follows-arm replies labelled flips or distinguished: gen1-min 5.8%, gen2 8.3% (computed here,
  Q2). M41 links this to the mix: "Consistent with gen2's mix: 41.9% of case-served gen2 rows depart from the case." —
  [M41](measurements/M41-gen1min-prompt-ablation.md)
- Shortcut cues specific to flip rows:
  - [R110](docs/RISK-REGISTER.md) (would_change list length): "Every flip case has exactly one would_change item (790 of
    791)". gen2 flips: 789 at 1 item and 1 at 2. Follows: 300 (hardneg) at 0, 531 at 1, 325 at 2+. The residual cue is
    "≥ 1 item → never distinguished" ([gen2 report](results/sft/gen2/report.md)).
  - [O37](docs/OBSERVATIONS.md): "1,006 / 1,006 `same_domain_flip` served cases have exactly the anchor's question text"
    (only 3 / 570 transfer_flip). It is "a cue in 790 SFT flip rows". 120 of 1,006 were inconsistent (11.9%). 61 train
    cases were fixed on 2026-12-07; gen1's rows used the old questions.
  - [O44](docs/OBSERVATIONS.md) / [M40](measurements/M40-gen2-sft.md): "Flip golds: about 1 in 5 may overclaim 'flips'".
    A Claude audit of 15 grounder-flagged flip rows: gold defensible 12, debatable 2, not defensible 1.
- Option-position cue (gold position): no train-side position prior. gen1 train golds are 45/55 for 2-option X1s; SFT
  target choices fall at position 1 843 times, position 2 1,032, position 3 307, position 4 28. The SFT model's
  position-1 rate on val (60%) matches val gold (824/1,384). — [M25](measurements/M25-option-count-position.md).
  [R112](docs/RISK-REGISTER.md): gen2 2-option rows have the gold second in 1,043 of 1,838 (56.7%; gen1 56.3%). Val tilts
  the other way (57.1% first). "Not yet acted on."
- Peter's open/closed decisions relevant to mixture:
  - "Training data | Not gen1.5. Carry the best gen2 ideas forward".
  - "gen2 (later the same night) | Approved; build it overnight".
  - "Hard negatives (unlisted non-flips) | Agreed, for balance".
  - "Gold audit (P1b) | Don't throw out samples because a panel of small models disagrees".
  - Source: [EXPERIMENT-PLAN §0](docs/EXPERIMENT-PLAN-2026-12-11.md).
  - Open decision 3: "Training prompt in gen2: fully bare …, or mostly bare with a minority of full-prompt rows so the
    model still follows a deployer's explicit format?" ([EXPERIMENT-PLAN §8](docs/EXPERIMENT-PLAN-2026-12-11.md)).
  - Earlier: "SFT trains one epoch (Peter, 2026-11-14, after M16)" (CLAUDE.md).

### Inferences
- **Lowering the flip shares (down to 16.7% / 9.3%) did not hurt flip arms.** At 790 absolute flip rows over one
  epoch, flip skill on in-domain and cross-domain flips was unchanged (or slightly better) when the flip share fell from
  35.7% to 26.1% of rows. So within this range, flip performance tracks absolute exposure (or saturates), not the share.
  Whether fewer absolute flip rows would hurt is untested.
- **More transfer_flip share probably won't fix transfer_flip.** Its residual errors are split between over-following
  (≈ 30–40% of its errors labelled `follows`) and cross-domain option carry-over (≈ 50–60% labelled `flips` with the
  wrong option). The latter is the same failure the one-line prompt causes on transfer/flip_neighbor. More transfer_flip
  rows would mainly add more "flip" signal, which the model already gets right 87–90% of the time on this arm. Better
  option-mapping supervision (the v4 method text, or targets that map options explicitly) is the more likely lever
  (inference; untested).
- **The cost of the mix is in false departures.** It comes from the overall departure share, and, in-domain, from the
  ratio of flips + distinguished to follows. Moving rows from flip arms to follows arms (or restoring the trimmed
  self/noflip/neighbor rows) would be the direct test of whether revised/self/noflip recover.
- **Over-predicting flips vs follows.** The evidence is of mild over-departure (5–8% of follows-arm replies) under the
  one-line prompt, and no over-following on flip arms after SFT (≤ 5.8%).

### Gaps
- No run varies same_domain_flip or transfer_flip counts or shares, or reweights flips vs follows in-domain. The two
  planned attribution runs (gen2 without the distinguished + hardneg slices; gen2 with the full prompt) have not been
  trained. M41 bundles every gen2 data change into one "data effect".
- One seed per adapter. 61 val X1s with wide per-arm CIs (e.g. transfer_flip ±8 points). Decoding noise between draws
  is ≈ 1.3 points on the follows arms (M41) and not in the CIs.
- Test split untouched. The held-out domain (military-operational) has not been evaluated, so cross-domain-flip
  generalization out of distribution is unknown.
