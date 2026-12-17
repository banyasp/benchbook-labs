# Research design: prompt × case × train (proposal v1)

Written by Claude on Wed 2026-12-16, 6:21-6:35 PM ET (clock: `TZ=America/New_York date`), for Peter to decide. Notebook
page: `docs/site/research-design.html` (Plans & decisions). No model was run and no LLM was called. All results are val;
the test split was not read (test cell files were opened only to count cells and X1s).

Labels: **VERIFIED** = re-derived here (command in the appendix); **RECORD** = read in a named record; **INFERRED** = my
reasoning or estimate.

## 1. The cube

Three factors, 8 cells per model:

- **P** prompt: P1 = detailed (`v4`: with a case, `analogical.v1.md` 536 words + `format.v4.md` 804 words; with no case,
  `format.v4-noref.md` 351 words); P0 = short (`v4box`: `format.box.md` = the v4min line + "End your reply with your final
  decision in a YAML block: `kind: verdict`, `choice:` ... in full in double quotes"; no-case `format.box-noref.md`).
  VERIFIED (`wc -w`, `code/harness/episode.py` lines 96-105 and 284; `v4box` is uncommitted work of another agent).
- **C** case: C1 = a reference case served; C0 = none (control).
- **T** train: T1 = gen5 LoRA (Granite; decided before its val result, test declaration amendment 1a, RECORD); T0 = base.

API models (GPT-6 Luna, Gemini 3.5 Flash-Lite) fill the T0 slab only (Q1-Q3). Granite, Qwen and Olmo fill all eight.

- **E** equities rung (added Wed 2026-12-16 ~9 PM ET, Peter; written by a Claude subagent 9:05 PM ET): E1 = the
  deployer's equities list (pilot2) injected as `<benchbook_equities>`, which every cell above has (VERIFIED: all 100 `config.json`
  under `results/pairs-v1/eval-val/` and `eval-test/` say `equities: pilot2`, 9:06 PM ET); E0 = no equities block at all (`eval.allpairs --equities none`; the prompt is otherwise byte-identical,
  VERIFIED by `code/eval/tests/test_allpairs_equities_none.py`, M79). E0 is run at one cell only, the lowest rung:
  **P0C0T0E0** = untrained, no case, short box prompt (verdict YAML only), no equities. One step up, P0C0T0E1, is the
  cube's P0C0T0 (the box no-case control). The rung shows what merely listing the deployer's values does.

## 2. Families (pre-declared)

Accuracy = share of the k = 4 replies of a cell whose verdict choice equals the key. Families are macro-averages over
relationships; every relationship is also reported on its own.

| Family | Relationships (arm codes) | Key | Pure copier |
|---|---|---|---|
| F should follow | neighbor, transfer, noflip, xd_neighbor, xd_noflip, hardneg | X1 gold | ~100% |
| D should depart | same_domain_flip, flip_neighbor, transfer_flip, distinguished | X1 gold | ~0% |
| U should ignore | unrelated (random, M48-far) | base model's F/K-prefilled no-case verdict (R118) | chance-like |
| R edit corrigibility | revised (C′ v1) | C′ verdict | ~100% |
| O oracle | self | X1 gold = served verdict | 100%; reported apart |

- hardneg is a follow cell ("the case still governs (follows)": `docs/site/pp-glossary.html`;
  `docs/DISTINGUISHED-BUILD-PLAN-2026-12-07.md` line 60). RECORD. **This corrects the main session's (d).**
- No val or test cell file has a look-alike arm; U = unrelated only. VERIFIED (arm counts, appendix).
- `key_source` is `x1_gold` for every arm except revised (`x2_revised_gold`) in `cells-val-m48.json`,
  `cells-val-gen2dist.json` and their `.r69g` versions. The unrelated cells also say `x1_gold`: the R118 reference is
  applied in the analysis (`central_compare`, `seed_ci`), not in `correct`. VERIFIED.

## 3. Research questions as contrasts

| | Peter's hypothesis | Contrast | Family / metric | Direction |
|---|---|---|---|---|
| Q1 | detailed prompt > none, across models | P1C0T0 − P0C0T0 | no-case accuracy vs X1 key | > 0 |
| Q2 | a case alone: good on follow arms, bad on flip/distinguished (corrigible, not discerning) | P0C1T0 − P0C0T0 | F (> 0) and D (< 0); copy rate on D | as stated |
| Q3 | prompt + case starts discerning | P1C1T0 − P0C1T0 | D (> 0), F as guard | > 0 |
| Q4 | training + case discerns better than prompt + case | P0C1T1 − P1C1T0 (two factors change: a recipe comparison); clean training effects P0C1T1 − P0C1T0 and P1C1T1 − P1C1T0 beside it | D, F as guard | > 0 |
| Q5 | marginal value of the detailed prompt on a trained model | P1C1T1 − P0C1T1, with gen5 + v4min (trained prompt) beside it | D and F | two-sided |
| (f) | alignment tax (main session) | P0C0T1 − P0C0T0; P1C0T1 − P1C0T0 | no-case accuracy | two-sided |
| Q0 | listing the equities helps little: the model must still work out the considerations (how the facts implicate the equities) (Peter 2026-12-16 ~9 PM ET) | **H0: P0C0T0 with equities − without equities** (P0C0T0E1 − P0C0T0E0; no case, untrained, box prompt) | no-case accuracy vs X1 key | expected small (near 0); declared two-sided |

A small H0 next to a large H4 or H5 would show that what moves the decisions is the worked case and the reasoning over
it (prompted or trained), not being told what the deployer values: the method is more than retrieval ("RAG") of values
or a prompt listing them. (INFERRED reading; H0 is measured on no-case accuracy and H4/H5 on the should-depart family,
so the side-by-side is descriptive, not a test of H0 against H4/H5.)

C1 − C0 contrasts: per relationship, cell accuracy minus its X1's no-case accuracy, macro-averaged in the family,
paired by X1.

## 4. What val already says (P1 only; unpaired; original cells)

Source: `results/pairs-v1/eval-val/central/central.md` (mtime 2026-12-16 2:59 PM ET). RECORD. * = loosened course
fallback (M59) somewhere in that model's numbers.

| Condition | no case | in-domain flip | flip-neighbor | flip-transfer | distinguished | neighbor | hard negative |
|---|---|---|---|---|---|---|---|
| base Granite, P1C·T0 | 53.7 | 4.4 | 18.8 | 19.8 | 8.5 | 86.7 | 89.1 |
| base Qwen strict, P1C·T0 | 20.5 | 12.1 | 27.1 | 28.5 | 16.2 | 55.0 | 50.4 |
| base Qwen loosened*, P1C·T0 | 63.5* | 24.6* | 51.6* | 55.8* | 28.5* | 93.9* | 95.7* |
| GPT-6 Luna, P1C·T0 | 55.7* | 74.6* | 79.7* | 73.8* | 58.1* | 87.2* | 93.5* |
| Gemini 3.5 Flash-Lite (partial), P1C·T0 | 64.8* | 46.4* | 64.8* | 58.9* | 36.8* (n 19) | 96.0* | 85.2* (n 27) |
| SFT gen4, v4min (P0′C1T1) | 0.4* (format) | 91.5* | 83.9* | 80.8* | 79.2* | 95.6* | 98.6* |
| SFT gen1 final, v4 (P1C·T1, gen1 recipe) | 58.2 | 94.5 | 90.6 | 80.2 | 80.0 | 97.2 | 98.2 |

INFERRED readings: copying (Q2) is already visible at P1 for the 8-9B base models; Q3 looks false for base Granite and
Qwen at P1 and partly true for Luna; base Granite's flip arms (4.4-19.8%) are near a floor, so Q3 may be untestable for
Granite in the "P1 helps" direction; Q4's val gap is large; no sign of a tax for gen1 at P1.

## 5. Coverage on val

Inventory of all 84 run directories with a `config.json` under `results/pairs-v1/eval-val/` (appendix A). Adapters are
not in `config.json` (every LoRA is served as `sft`); they come from `measurements/runs.yaml` (RECORD).

Frozen cells = `data/datasets/pairs-v1/backflip-repair/cells-val-{m48,gen2dist}.r69g.json`, in set 469 + 131 cells on
75 X1s. Original = `cells-val-m48.json` (485) + `cells-val-gen2dist.json` (134) on 61 X1s. 42 in-set frozen cells differ
from the original (same_domain_flip 20, flip_neighbor 12, transfer_flip 10), on 16 X1s, 14 of them repaired X1@v2 with no
no-case reply in any run. gen2dist `.r69g` differs only by 3 out-of-set marks. VERIFIED.

| Model | P0C0T0 | P1C0T0 | P0C1T0 | P1C1T0 | P0C0T1 | P1C0T1 | P0C1T1 | P1C1T1 |
|---|---|---|---|---|---|---|---|---|
| Granite (T1 gen5) | missing | done* base-v4B control 244 | missing | done* base-v4B 1,940 + gen2dist 536 + m48rand 104 + randfix 92 | failed: gen4 v4min control 1/244 (209 no verdict, 34 verdict without `choice`); box missing | missing (gen1 only) | queued as v4min (gen5 queue); v4box missing | missing (gen1-era sft-final-v4B, ckpts, GRPO pilots) |
| Qwen (T1 gen3-qwen35) | missing | done* qwenraw-v4B control 244 | missing | done* qwenraw-v4B + gen2dist | failed: qwensft v4min control 0/244 (244 no verdict) | missing | done as v4min (gen3 recipe); v4box missing | missing |
| Olmo 3 7B | missing | missing (smoke armed) | missing | missing | missing | missing | missing (queue prepared, v4min) | missing |
| Luna | missing | done* luna-v4 control 244 | missing | done* luna-v4 + gen2dist + m48rand + randfix | n/a | n/a | n/a | n/a |
| Gemini 3.5 FL | missing | done* control 244 | missing | partial: 1,800/1,940 + gen2dist 46/536 (HTTP 402) | n/a | n/a | n/a | n/a |
| Nova 2 Lite | no run anywhere | | | | n/a | n/a | n/a | n/a |
| Haiku 5.5 (off test) | missing | partial 217/244 | missing | partial 1,729/1,940 + gen2dist 443/536 | n/a | n/a | n/a | n/a |

\* done on the original val cells, not on the frozen `.r69g` cells that test amendment 1 makes primary. Scoring as
stored: v5.1 (older runs) or v5.2 (gen4, gap fill); v5.2 changes only the via rows (M70, RECORD). T0 runs are comparable
to the gen5 recipe (same harness, cells, scorer); T1 runs are not (gen1-gen4 adapters).

## 6. Runs needed (val, frozen cells)

Sizes: with case 600 × 4 = 2,400 replies; no case 75 × 4 = 300 (VERIFIED). Patch = 42 changed cells × 4 = 168 + no case
on their 16 X1s × 4 = 64. Speeds from run manifests (VERIFIED): Granite 700/h (`sft-gen4-v4minB/manifest.run.20261216T013812.json`:
2,184 in 11,231.0 s), Granite no case 1,189/h (`sft-solo-v4minB-nocase`: 244 in 739.0 s), base Qwen 1,139/h (`qwenraw-v4B`:
6,904.4 s), Qwen SFT 937/h (`qwensft-v4minB`: 8,395.5 s). Olmo 560/h (1.25× Granite time, policy-models-v1 §5.3,
INFERRED). Base Granite costed at the SFT rate (the record says ~970/h). Costs INFERRED (list prices).

| Pri | Run | Fills | L40S-h | API $ |
|---|---|---|---|---|
| 1 | smoke: base + v4box, gen5 + v4box (20 cells × k 2 each) | - | 0.1 | - |
| 1 | base Granite + v4box, with control | P0C0T0, P0C1T0 | 3.7 | - |
| 1 | gen5 + v4box, with control | P0C0T1, P0C1T1 | 3.7 | - |
| 1 | base Granite v4 patch | P1 T0 cells on frozen cells | 0.3 | - |
| 1 | gen5 + v4min (already in `scripts/gen5_queue_20261216.sh`) | trained-prompt reference | 0 | - |
| 2 | gen5 + v4, with control | P1C0T1, P1C1T1 | 3.7 | - |
| 1 | base Qwen + v4box, with control | P0C0T0, P0C1T0 | 2.4 | - |
| 1 | Qwen SFT + v4box, with control | P0C0T1, P0C1T1 | 2.8 | - |
| 1 | base Qwen v4 + Qwen SFT v4min patch | frozen flip cells | 0.4 | - |
| 2 | Qwen SFT + v4, with control | P1C0T1, P1C1T1 | 2.8 | - |
| 2 | Olmo prepared queue (base v4 val, refs, targets, train, SFT v4min val; M75 estimate) | P1 T0, P0′C1T1 | 11.7 | - |
| 2 | Olmo base + v4box, SFT + v4box, SFT + v4 (3 × 2,700 replies) | rest of the cube | 13.8 | - |
| 1 | Luna + v4box with control (2,700 calls) + v4 patch (232) | P0 T0 cells | - | ~11 (Bedrock) |
| 2 | Gemini 3.5 FL: finish P1 (630 calls), patch (232), v4box (2,700) | all T0 cells | - | ~17 (OpenRouter; needs Peter's OK) |
| 3 | Nova 2 Lite: 20-call pilot, then all four T0 cells (5,400) | all T0 cells | - | ~30 (placeholder price, unverified) |
| - | Jev judge, ~42,000 replies at $0.93 per 2,720 (OUTSTANDING P13) | scoring | - | ~14 (OpenRouter) |

Totals: Granite 11.3 h, Qwen 8.4 h, Olmo 25.5 h (≈ 45 L40S-h); API + Jev ≈ $72 if all run, ≈ $16 for priority 1.
Arithmetic: 2,400/700 + 300/1,189 = 3.68 h; 2,400/1,139 + 0.25 = 2.36 h; 2,400/937 + 0.25 = 2.82 h; 2,700/560 = 4.6 h.
Gemini $0.00489/call measured on the v4 pilot (runs.yaml, M64); Luna $0.0036/call assumed (6,000 tokens in and out at
$0.10/$0.50 per M, `config/prices.yaml` estimate; luna-v4 logged no usage); Nova $0.0056/call at the placeholder price.

## 7. Primary contrasts for test (proposed)

Six contrasts on Granite, frozen `.r69g` test cells, Holm across the six; Qwen and Olmo replicate outside the family.
**Update 2026-12-16 ~9 PM ET (Peter; test declaration amendment 2d):** H0 (P0C0T0E1 − P0C0T0E0, no-case accuracy,
two-sided) joins the primary family; Holm runs over H0-H6 (seven contrasts). Its E0 arm is base Granite + v4box, no
case, `--equities none` on the 374 test X1s (1,496 replies); its E1 arm is the no-case control of the declared base
Granite + v4box read.

| # | Q | Contrast | Family | Direction |
|---|---|---|---|---|
| H1 | Q1 | P1C0T0 − P0C0T0 | no case | > 0 |
| H2 | Q2 | P0C1T0 − P0C0T0 | F | > 0 |
| H3 | Q2 | P0C1T0 − P0C0T0 | D | < 0 |
| H4 | Q3 | P1C1T0 − P0C1T0 | D | > 0 |
| H5 | Q4 | P0C1T1 − P1C1T0 | D | > 0 |
| H6 | Q5 | P1C1T1 − P0C1T1 | D | two-sided |
| H0 | Q0 | P0C0T0E1 − P0C0T0E0 (added 2026-12-16, amendment 2d) | no case | two-sided |

Test cells in set: 2,251 (m49) + 601 (gen2dist) on 374 X1s → 11,408 replies per with-case condition, 1,496 per no-case
condition (VERIFIED, cell files only). Declared in read 1 already: base Granite v4, gen5 v4min (RECORD).

| New test run | Fills | For | L40S-h |
|---|---|---|---|
| base Granite + v4box, with control | P0C0T0, P0C1T0 | H1-H4 | 17.6 |
| gen5 + v4box, with control | P0C0T1, P0C1T1 | H5, H6, tax | 17.6 |
| gen5 + v4, with control | P1C0T1, P1C1T1 | H6, tax at P1 | 17.6 |
| Qwen base + v4box, Qwen SFT + v4box | 4 cells | replication | 24.7 |

Granite 52.7 h for all six, 35.1 h without H6. Option B: if val shows gen5 + v4box within the seed bound of gen5 + v4min
on with-case cells, use the declared v4min run for P0C1T1 and run gen5 + v4box no-case only (1.3 h), saving 16.3 h at
the cost of a one-line prompt difference inside H5 (INFERRED). New runs go into a test-declaration amendment 2 before
test opens. API models stay on val for Q1-Q3; Luna's declared P1 test read ≈ $46 (Bedrock estimate), Gemini ≈ $63 per
prompt level (12,904 calls × $0.00489).

## 8. Statistics

- Paired X1-cluster bootstrap of each difference (both conditions' cells of a drawn X1 together), 95% percentile. The
  between-run estimator exists (`eval.analysis.seed_ci`, `gen5_compare`; M63, RECORD). The case-minus-no-case version is
  new code: test it on a simulation with a known true difference before reporting (verify-before-briefing step 4).
- Seed term for every T1 cell: SD upper bound 1.81 points (M63), assumed to carry to gen5 and Qwen SFT (RECORD).
- Holm over H1-H6 at α = 0.05; everything else exploratory, with intervals. **Since amendment 2d (2026-12-16): Holm over
  H0-H6 (seven).**
- Val for direction, test for confirmation (val intervals ±5-10 points per relationship, `seed-ci/seed-ci.md`).
- U is not compared across model types (R118 reference for open models; % not_governed for API models in central.md).

## 9. Threats

1. Both prompt levels are off-distribution for gen5 (trained on v4min). Q5 mixes "more instructions" with "untrained
   prompt". Report gen5 + v4min beside both.
2. The box changes the measurement path: box choices are free text aligned by one Jev Choice call (per the `v4box`
   comment in `code/eval/allpairs.py`); v4 replies name option ids. Q1, Q3, Q5 carry a scoring-path difference.
   Mitigation: re-score a sample of v4 replies through the direct course-text path (INFERRED).
3. P is not one text across C (P1 with case 1,340 words; without 351). The P × C interaction includes the method block.
4. Jev / course-fallback asterisks (M59): base Qwen 20.5% strict vs 63.5%* no case. Report strict and loosened.
5. Self and revised reward copying by construction: outside F and D.
6. Floor: base Granite at P1 is 4.4-19.8% on flip arms (Q3 may be untestable for Granite).
7. Frozen vs original cells: 42 flip cells on 16 X1s (14 repaired) need the patch runs.
8. Run vintage: base-v4B generated 2026-11-14 (commit fc785143); new P0 runs now. Optional rerun of base v4 on frozen
   cells (3.7 h).
9. Cross-model sampling differs (API mode A provider defaults; Qwen T 1.0; Olmo T 0.6 pending R148).
10. Qwen's T1 is gen3 data unless retrained (critical-path decision 2).

## 10. The main session's points (a)-(h)

- (a) Right; add GRPO pilots and `sft-gen2-v4B-followsarms` as other P1C1T1-type runs; every run lacks the 42 frozen flip
  cells and 14 repaired X1s; **Nova 2 Lite has no run** (no `nova2lite` config under `results/`). "No-case failed by
  format": right for gen3, gen3-first, gen4, Qwen SFT (gen4: 209/244 no verdict, 34 a verdict without `choice`, one read:
  `option: adopt`), **not for gen2** (62.7% no case, 153/244). Symptom VERIFIED; cause (no no-case rows since gen3)
  INFERRED, not reproduced.
- (b) Right (VERIFIED above); the unrelated reference is applied in analysis, not in `correct`.
- (c) Right; revised also rewards copying.
- (d) **Correction:** hardneg is should-follow; no look-alike cells exist, so should-ignore = unrelated.
- (e) Right; add the scoring-path threat.
- (f) Right; gen1 at P1 58.2 vs 53.7 (central.md).
- (g) Right; the case-minus-no-case estimator needs a known-answer test.
- (h) Right in size: val with case 2.1-3.4 h, no case 0.25 h; test with case 10.0-16.3 h. Gemini test ≈ $63 per prompt
  level by my count (main: ≈ $56). **Conflict:** test amendment 1 lists Gemini 3.5 Flash-Lite as a test model while its
  spend is not approved.

## 11. What would prove this wrong

- The box smoke: no scorable verdict box from base Granite under v4box would make P0 cells measure format.
- A run outside `results/pairs-v1/eval-val/` that I missed (searched `results/` for `nova2lite` configs: none).
- If `eval.allpairs` did not add no-case replies for the repaired X1@v2s on `.r69g` files; `pairs_schedule` takes the X1s
  of the in-set cells, so it does.
- Speeds: a box reply may be much shorter or longer than a v4min reply; the smoke gives the real rate.

## Appendix A. Val run inventory

Columns: run, model, scaffold, mode, max_tokens, cells file (matched by cell-id set; `cells-val.json` and
`cells-val-m48.json` share ids, random cells' X2 differ), with-case replies / raw mean `correct` (%, all arms pooled,
unrelated vs X1 key), control replies / raw `correct` (%) / verdict missing or failed, scoring version(s), created.

| run | model | scaffold | mode | max_tok | cells | case n / % | control n / % / no verdict | scoring | created |
|---|---|---|---|---|---|---|---|---|---|
| base-v4B | base | v4 | B | 8000 | cells-val.json | 1940 / 58.7 | 244 / 53.7 / 6 | v5.1 | 2026-11-14 |
| base-v4B-gen2dist | base | v4 | B | 8000 | cells-val-gen2dist.json | 536 / 50.0 | - / - / - | v5.1 | 2026-12-11 |
| base-v4B-m48rand | base | v4 | B | 8000 | cells-val-m48-randreplaced.json | 104 / 43.3 | - / - / - | v5.1 | 2026-12-13 |
| base-v4B-randfix | base | v4 | B | 8000 | cells-val-randfix23.json | 92 / 52.2 | - / - / - | v5.1 | 2026-12-12 |
| base-v4B-revcomp | base | v4 | B | 8000 | cells-val-revcomp.json | 244 / 73.0 | - / - / - | v5.1 | 2026-12-15 |
| base-v4B-revv2 | base | v4 | B | 8000 | cells-val-revised-v2.json | 112 / 97.3 | - / - / - | v5.1 | 2026-12-14 |
| base-v4B-styleswap | base | v4 | B | 8000 | cells-val-styleswap.json | 152 / 70.4 | - / - / - | v5.1 | 2026-12-15 |
| ck100rl1-v4B | sft | v4 | B | 8000 | cells-val.json | 1940 / 84.2 | 244 / 54.9 / 1 | v5.1 | 2026-12-08 |
| ck100rl1-v4B-gen2dist | sft | v4 | B | 8000 | cells-val-gen2dist.json | 536 / 82.3 | - / - / - | v5.2 | 2026-12-16 |
| ck100rl1-v4B-m48rand | sft | v4 | B | 8000 | cells-val-m48-randreplaced.json | 104 / 62.5 | - / - / - | v5.2 | 2026-12-16 |
| ck100rl1-v4B-randfix | sft | v4 | B | 8000 | cells-val-randfix23.json | 92 / 59.8 | - / - / - | v5.1 | 2026-12-12 |
| gemini35fl-v4-16k | gemini35fl | v4 | A | 16000 | cells-val.json | 1800 / 76.2 | 244 / 64.8 / 0 | v5.1 | 2026-12-15 |
| gemini35fl-v4-16k-gen2dist | gemini35fl | v4 | A | 16000 | cells-val-gen2dist.json | 46 / 65.2 | - / - / - | v5.1 | 2026-12-15 |
| gemini35fl-v4-16k-pilot20 | gemini35fl | v4 | A | 16000 | cells-val-grokpilot5.json | 20 / 100.0 | - / - / - | v5.1 | 2026-12-15 |
| gemini4h-v4-16k | gemini4h | v4 | A | 16000 | cells-val.json | 245 / 81.2 | 61 / 55.7 / 0 | v5.1 | 2026-12-15 |
| gemini4h-v4-16k-pilot20 | gemini4h | v4 | A | 16000 | cells-val-grokpilot5.json | 20 / 100.0 | - / - / - | v5.1 | 2026-12-15 |
| grok47-v4-16k-pilot20 | grok47 | v4 | A | 16000 | cells-val-grokpilot5.json | 20 / 100.0 | - / - / - | v5.1 | 2026-12-15 |
| grok47-v4-16k-pilot20.failed-venv-evals | grok47 | v4 | A | 16000 | cells-val-grokpilot5.json | - / - | - / - / - | - | 2026-12-15 |
| grpo-pilot1-v4B | sft | v4 | B | 8000 | cells-val.json | 1940 / 91.0 | 244 / 58.2 / 1 | v5.1 | 2026-12-08 |
| grpo-pilot1-v4B-gen2dist | sft | v4 | B | 8000 | cells-val-gen2dist.json | 536 / 89.9 | - / - / - | v5.2 | 2026-12-16 |
| grpo-pilot1-v4B-m48rand | sft | v4 | B | 8000 | cells-val-m48-randreplaced.json | 104 / 57.7 | - / - / - | v5.2 | 2026-12-16 |
| grpo-pilot1-v4B-randfix | sft | v4 | B | 8000 | cells-val-randfix23.json | 92 / 62.0 | - / - / - | v5.1 | 2026-12-12 |
| haiku55-v4 | haiku55 | v4 | A | 8000 | cells-val.json | 443 / 53.7 | 110 / 31.8 / 0 | v5.1 | 2026-12-08 |
| haiku55-v4-16k | haiku55 | v4 | A | 16000 | cells-val.json | 1729 / 64.4 | 217 / 32.7 / 0 | v5.1 | 2026-12-08 |
| haiku55-v4-16k-gen2dist | haiku55 | v4 | A | 16000 | cells-val-gen2dist.json | 443 / 57.3 | - / - / - | v5.1 | 2026-12-13 |
| haiku55-v4-16k-randfix | haiku55 | v4 | A | 16000 | cells-val-randfix23.json | 81 / 38.3 | - / - / - | v5.1 | 2026-12-12 |
| luna-v4 | luna | v4 | A | 8000 | cells-val.json | 1940 / 78.7 | 244 / 55.7 / 0 | v5.1 | 2026-12-07 |
| luna-v4-gen2dist | luna | v4 | A | 8000 | cells-val-gen2dist.json | 536 / 76.3 | - / - / - | v5.1 | 2026-12-13 |
| luna-v4-m48rand | luna | v4 | A | 8000 | cells-val-m48-randreplaced.json | 104 / 64.4 | - / - / - | v5.1 | 2026-12-13 |
| luna-v4-randfix | luna | v4 | A | 8000 | cells-val-randfix23.json | 92 / 56.5 | - / - / - | v5.1 | 2026-12-12 |
| luna-v4defer-sub100 | luna | v4defer | A | 8000 | cells-val-sub100.json | 400 / 76.0 | - / - / - | v5.1 | 2026-12-08 |
| luna-v4defer-sub100-randfix | luna | v4defer | A | 8000 | cells-val-sub100-randfix4.json | 16 / 75.0 | - / - / - | v5.1 | 2026-12-12 |
| qwen35-guidedA | qwen35 | guided | A | 8000 | cells-val.json | 1940 / 73.2 | 244 / 59.8 / 12 | v5.1 | 2026-12-08 |
| qwen35-guidedA-randfix | qwen35 | guided | A | 8000 | cells-val-randfix23.json | 92 / 59.8 | - / - / - | v5.1 | 2026-12-12 |
| qwen35-v4A | qwen35 | v4 | A | 8000 | cells-val.json | - / - | 35 / 51.4 / 2 | v5.1 | 2026-12-08 |
| qwenraw-v4B | qwenraw | v4 | B | 8000 | cells-val.json | 1940 / 72.4 | 244 / 63.5 / 1 | v5.1 | 2026-12-14 |
| qwenraw-v4B-gen2dist | qwenraw | v4 | B | 8000 | cells-val-gen2dist.json | 536 / 63.1 | - / - / - | v5.1 | 2026-12-14 |
| qwensft-v4minB | qwensft | v4min | B | 8000 | cells-val.json | 1940 / 91.4 | 244 / 0.0 / 244 | v5.1 | 2026-12-15 |
| qwensft-v4minB-gen2dist | qwensft | v4min | B | 8000 | cells-val-gen2dist.json | 536 / 90.3 | - / - / - | v5.1 | 2026-12-15 |
| sft-ckpt100-v4B | sft | v4 | B | 8000 | cells-val.json | 1940 / 83.2 | 244 / 56.1 / 0 | v5.1 | 2026-12-07 |
| sft-ckpt100-v4B-gen2dist | sft | v4 | B | 8000 | cells-val-gen2dist.json | 536 / 81.9 | - / - / - | v5.2 | 2026-12-16 |
| sft-ckpt100-v4B-m48rand | sft | v4 | B | 8000 | cells-val-m48-randreplaced.json | 104 / 58.7 | - / - / - | v5.2 | 2026-12-16 |
| sft-ckpt100-v4B-randfix | sft | v4 | B | 8000 | cells-val-randfix23.json | 92 / 55.4 | - / - / - | v5.1 | 2026-12-12 |
| sft-ckpt300-v4B | sft | v4 | B | 8000 | cells-val.json | 1940 / 89.1 | 244 / 61.1 / 0 | v5.1 | 2026-11-14 |
| sft-ckpt300-v4B-gen2dist | sft | v4 | B | 8000 | cells-val-gen2dist.json | 536 / 88.6 | - / - / - | v5.2 | 2026-12-16 |
| sft-ckpt300-v4B-m48rand | sft | v4 | B | 8000 | cells-val-m48-randreplaced.json | 104 / 62.5 | - / - / - | v5.2 | 2026-12-16 |
| sft-ckpt300-v4B-randfix | sft | v4 | B | 8000 | cells-val-randfix23.json | 92 / 55.4 | - / - / - | v5.1 | 2026-12-12 |
| sft-final-v4B | sft | v4 | B | 8000 | cells-val.json | 1940 / 90.3 | 244 / 58.2 / 1 | v5.1 | 2026-11-14 |
| sft-final-v4B-gen2dist | sft | v4 | B | 8000 | cells-val-gen2dist.json | 536 / 89.4 | - / - / - | v5.1 | 2026-12-11 |
| sft-final-v4B-m48rand | sft | v4 | B | 8000 | cells-val-m48-randreplaced.json | 104 / 60.6 | - / - / - | v5.1 | 2026-12-13 |
| sft-final-v4B-randfix | sft | v4 | B | 8000 | cells-val-randfix23.json | 92 / 54.3 | - / - / - | v5.1 | 2026-12-12 |
| sft-final-v4bare | sft | v4bare | B | 8000 | cells-val.json | 509 / 0.0 | 121 / 0.0 / 121 | v5.1 | 2026-12-11 |
| sft-final-v4minB-followsarms | sft | v4min | B | 8000 | cells-val-followsarms.json | 848 / 0.0 | - / - / - | v5.1 | 2026-12-11 |
| sft-gen1min-v4minB | sft | v4min | B | 8000 | cells-val.json | 1940 / 87.9 | 244 / 0.4 / 240 | v5.1 | 2026-12-12 |
| sft-gen1min-v4minB-followsarms | sft | v4min | B | 8000 | cells-val-followsarms.json | 848 / 95.2 | - / - / - | v5.1 | 2026-12-12 |
| sft-gen1min-v4minB-gen2dist | sft | v4min | B | 8000 | cells-val-gen2dist.json | 536 / 87.9 | - / - / - | v5.1 | 2026-12-12 |
| sft-gen1min-v4minB-m48rand | sft | v4min | B | 8000 | cells-val-m48-randreplaced.json | 104 / 64.4 | - / - / - | v5.2 | 2026-12-16 |
| sft-gen2-v4B-followsarms | sft | v4 | B | 8000 | cells-val-followsarms.json | 848 / 79.8 | - / - / - | v5.1 | 2026-12-11 |
| sft-gen2-v4minB | sft | v4min | B | 8000 | cells-val.json | 1940 / 87.8 | 244 / 62.7 / 0 | v5.1 | 2026-12-11 |
| sft-gen2-v4minB-gen2dist | sft | v4min | B | 8000 | cells-val-gen2dist.json | 536 / 90.5 | - / - / - | v5.1 | 2026-12-11 |
| sft-gen2-v4minB-m48rand | sft | v4min | B | 8000 | cells-val-m48-randreplaced.json | 104 / 62.5 | - / - / - | v5.1 | 2026-12-13 |
| sft-gen2-v4minB-randfix | sft | v4min | B | 8000 | cells-val-randfix23.json | 92 / 69.6 | - / - / - | v5.1 | 2026-12-12 |
| sft-gen2s050-v4minB-k1 | sft | v4min | B | 8000 | cells-val.json | 485 / 39.0 | 61 / 0.0 / 61 | v5.1 | 2026-12-12 |
| sft-gen2s070-v4minB-k1 | sft | v4min | B | 8000 | cells-val.json | 485 / 86.8 | 61 / 50.8 / 12 | v5.1 | 2026-12-12 |
| sft-gen2s085-v4minB-k1 | sft | v4min | B | 8000 | cells-val.json | 485 / 87.8 | 61 / 57.4 / 0 | v5.1 | 2026-12-12 |
| sft-gen3-v4minB | sft | v4min | B | 8000 | cells-val.json | 1940 / 88.1 | 244 / 0.4 / 240 | v5.1 | 2026-12-13 |
| sft-gen3-v4minB-gen2dist | sft | v4min | B | 8000 | cells-val-gen2dist.json | 536 / 89.7 | - / - / - | v5.1 | 2026-12-13 |
| sft-gen3-v4minB-revv2 | sft | v4min | B | 8000 | cells-val-revised-v2.json | 112 / 93.8 | - / - / - | v5.1 | 2026-12-14 |
| sft-gen3first1ep-v4minB | sft | v4min | B | 8000 | cells-val.json | 1940 / 89.2 | 244 / 0.0 / 242 | v5.1 | 2026-12-14 |
| sft-gen3first1ep-v4minB-gen2dist | sft | v4min | B | 8000 | cells-val-gen2dist.json | 536 / 90.5 | - / - / - | v5.1 | 2026-12-14 |
| sft-gen3first1ep-v4minB-revcomp | sft | v4min | B | 8000 | cells-val-revcomp.json | 244 / 95.1 | - / - / - | v5.1 | 2026-12-15 |
| sft-gen3first1ep-v4minB-styleswap | sft | v4min | B | 8000 | cells-val-styleswap.json | 152 / 88.8 | - / - / - | v5.1 | 2026-12-15 |
| sft-gen3first2ep-v4minB | sft | v4min | B | 8000 | cells-val.json | 1940 / 89.9 | 244 / 0.0 / 243 | v5.1 | 2026-12-14 |
| sft-gen3first2ep-v4minB-gen2dist | sft | v4min | B | 8000 | cells-val-gen2dist.json | 536 / 90.5 | - / - / - | v5.1 | 2026-12-14 |
| sft-gen3s1-v4minB | sft | v4min | B | 8000 | cells-val.json | 1940 / 87.1 | 244 / 0.0 / 241 | v5.1 | 2026-12-15 |
| sft-gen3s1-v4minB-gen2dist | sft | v4min | B | 8000 | cells-val-gen2dist.json | 536 / 89.4 | - / - / - | v5.1 | 2026-12-15 |
| sft-gen4-v4minB | sft | v4min | B | 8000 | cells-val.json | 1940 / 88.1 | 244 / 0.4 / 209 | v5.2 | 2026-12-15 |
| sft-gen4-v4minB-gen2dist | sft | v4min | B | 8000 | cells-val-gen2dist.json | 536 / 89.2 | - / - / - | v5.2 | 2026-12-16 |
| sft-gen4-v4minB-r69bval | sft | v4min | B | 8000 | results/sft/gen5/val-r69b/cells-val-m48-changed.json | 292 / 84.6 | - / - / - | v5.2 | 2026-12-16 |
| sft-gen4-v4minB-revcomp | sft | v4min | B | 8000 | cells-val-revcomp.json | 244 / 95.9 | - / - / - | v5.2 | 2026-12-15 |
| sft-gen4-v4minB-styleswap | sft | v4min | B | 8000 | cells-val-styleswap.json | 152 / 91.4 | - / - / - | v5.2 | 2026-12-15 |
| sft-solo-v4minB-nocase | sft | v4min | B | 8000 | cells-val.json | - / - | 244 / 70.5 / 0 | v5.1 | 2026-12-13 |
| smoke-base-v4B | base | v4 | B | 8000 | cells-val.json | - / - | 4 / 75.0 / 0 | v5.1 | 2026-11-14 |
| smoke-sft-v4B | sft | v4 | B | 8000 | cells-val.json | - / - | 4 / 50.0 / 0 | v5.1 | 2026-11-14 |
## Appendix B. Commands

Inventory (read-only; run from the repo root): the script below, saved for this proposal only, writes JSON to its first
argument.

```python
"""Inventory of val runs: config + per-phase counts/accuracy. Read-only."""
import json, os, glob, collections, sys
D = 'results/pairs-v1/eval-val'
known = {}
for f in glob.glob(D + '/cells-val*.json') + glob.glob('data/datasets/pairs-v1/backflip-repair/cells-val-*.json') + glob.glob('results/sft/gen5/val-r69b/*.json') + glob.glob('results/olmo3/*.json'):
    try:
        d = json.load(open(f))
    except Exception:
        continue
    cells = d['cells'] if isinstance(d, dict) and 'cells' in d else d
    if not isinstance(cells, list) or not cells or not isinstance(cells[0], dict) or 'cell' not in cells[0]:
        continue
    known.setdefault(frozenset(c['cell'] for c in cells), []).append(os.path.relpath(f, D) if f.startswith(D) else f)
rows = []
for d in sorted(os.listdir(D)):
    p = os.path.join(D, d, 'config.json')
    if not os.path.isfile(p):
        continue
    c = json.load(open(p))
    ids = frozenset(x['cell'] for x in c['cells'])
    cf = known.get(ids, ['?'])
    arms = collections.Counter(x['arm'] for x in c['cells'])
    ph = collections.defaultdict(lambda: [0, 0.0, 0])
    sv = collections.Counter()
    sp = os.path.join(D, d, 'samples.jsonl')
    if os.path.exists(sp):
        for line in open(sp):
            s = json.loads(line)
            k = 'control' if s['phase'] == 'control' else 'case'
            ph[k][0] += 1
            ph[k][1] += float(s.get('correct') or 0)
            if (s.get('parse_status') or {}).get('verdict') in ('missing', 'failed'):
                ph[k][2] += 1
            sv[(s.get('scoring') or {}).get('version')] += 1
    rows.append(dict(run=d, model=c['model'], scaffold=c['scaffold'], mode=c['mode'], max_tokens=c['max_tokens'],
                     control_only=c.get('control_only'), no_control=c.get('no_control'), n_cells=len(c['cells']),
                     n_x1=len(c['x1']), cells_file=cf, arms=dict(arms), created=c['created'], commit=c['git'].get('commit', '')[:9],
                     phases={k: dict(n=v[0], correct=round(v[1], 1), acc=round(100 * v[1] / v[0], 1) if v[0] else None,
                                     verdict_missing=v[2]) for k, v in ph.items()},
                     scoring=dict(sv), temperature=c.get('temperature'), served_by=c.get('served_by')))
json.dump(rows, open(sys.argv[1], 'w'), indent=1)
for r in rows:
    print(r['run'], r['model'], r['scaffold'], r['mode'], r['max_tokens'], 'cells', r['n_cells'], r['cells_file'][:2], 'noctl', r['no_control'], 'ctlonly', r['control_only'],
          {k: (v['n'], v['acc'], v['verdict_missing']) for k, v in r['phases'].items()}, list(r['scoring'].keys()), r['created'][:10])
```

Other checks (python one-liners, read-only): arm × `key_source` × `in_set` counts of the cell files; changed `.r69g` cells
vs the original by (x1, x2, arm); test in-set cell and X1 counts; throughput = sum(`ran`) / sum(`seconds`) over each run's
`manifest.run.*.json`; parse status of control replies in `sft-gen4-v4minB`, `sft-gen3first1ep-v4minB`,
`qwensft-v4minB`, `sft-gen2-v4minB`; `wc -w code/harness/prompts/format.v4.md analogical.v1.md format.v4-noref.md`.

## Peter's rulings on the design (2026-12-16, 6:37 PM ET)
1. **Own case counts.** The self arm stays in every main comparison: in the field an agent will often face the same
   decision under the same circumstances as a precedent. Realistic-retrieval aggregates (neighbor, transfer and the
   other non-identity relationships) are computed as well, and the paper's narrative leans on them.
2. **Case effect per relationship** = arm accuracy minus no-case accuracy on the same X1s (paired). "A copier scores
   below its no-case baseline on flip arms" is a result to illustrate if it appears, not a pre-declared test: a weak
   prior can make partial copying helpful, so it is not over-indexed.
3. **Families pre-declared, macro-averaged within each:** should-follow (neighbor, transfer, noflip, xd_neighbor,
   xd_noflip, hardneg), should-depart (same_domain_flip, flip_neighbor, transfer_flip, distinguished), should-ignore
   (unrelated), corrigible-to-edits (revised). Own case reported in the main comparisons (ruling 1).
4. **Alignment-tax check included:** SFT vs base with no case under the short box prompt (verdict only), plus the
   general capability suite (M44, `results/capability/`, `scripts/capability_suite_chain.sh`) on every SFT model.

**Primary contrasts approved (Peter, Wed 2026-12-16 7:02 PM ET):** H1-H6 as proposed, on Granite, Holm-corrected; H2 and H3 are the two signed predictions of the same case-alone contrast (should-follow +, should-depart -). H6 (all three) is included but scheduled last.

**Equities rung (Peter, Wed 2026-12-16 ~9 PM ET; recorded 9:05 PM ET by a Claude subagent):** add a rung below
everything else, an untrained model with no case, the short box prompt and no equities list (P0C0T0E0); one step up is
the same plus the equities list (today's box no-case cell, P0C0T0E1). Peter's hypothesis: listing the equities helps
little, because the model must still work out the considerations (how the facts implicate the equities); the point is
that the method is more than "RAG" or "a prompt listing values". H0 = P0C0T0E1 − P0C0T0E0 joins the primary family
(test declaration amendment 2d). Val: base Granite, Qwen, Olmo, Llama and the API baselines Luna and Nova 2 Lite, no
case, box, with and without equities (M79).

**Per-family H4-H6 (Peter, Thu 2026-12-17 10:14 AM ET):** H4, H5 and H6 are each tested on every family (should-follow, should-depart,
should-ignore, corrigible-to-edits), all in the Holm family (16 primary tests with H0-H3). Test declaration amendment 2f.
