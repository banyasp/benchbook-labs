# M80 · 2026-12-17 · Paper val results: prompt x case x train (H0-H6, families, case effect, alignment tax)

**Status: COMPLETE for the Granite cube (all 11 Granite cells), PARTIAL for replication models** (Qwen gen5 SFT was
still running, Olmo box-with-case, Luna / Nova box-with-case not run). Written by a Claude subagent, Thu 2026-12-17,
1:48-2:10 AM ET (clock `TZ=America/New_York date`). VAL only: `results/pairs-v1/eval-test/` was never opened.

Paper write-up: `docs/paper/results-val-20261217.md`. Notebook: `docs/site/results-val.html` ("Results: val (draft)").

## Data
- Cells: `data/datasets/pairs-v1/backflip-repair/cells-val-{m48,gen2dist}.r69h.json`, in-set only: 591 cells
  (469 + 122), of which 590 are scored (the one unrelated cell that is not M48-far is not scored), 75 X1s; no-case control on the 75 X1s.
- Granite runs (each `config.json` checked: model, scaffold, equities, control flags, cell count, scoring version):
  P0C0T0E0 `base-v4boxB-noeq-nocase-r69h` (equities none); P0C0T0 / P0C1T0 `base-v4boxB-r69h` (+`-gen2dist`);
  P1C0T0 / P1C1T0 `base-v4B` (+`-gen2dist`, `-m48rand`, `-randfix`; original cells) + `base-v4B-r69hpatch`
  (+`-gen2dist`; the 42 + 11 changed cells and the no-case replies of their 14 new X1s); P0C0T1
  `sft-gen5-v4boxB-nocase-r69h` (300/300, finished 2:06 AM ET); P0C1T1 `sft-gen5-v4boxB-r69h` (+`-gen2dist`);
  P1C0T1 / P1C1T1 `sft-gen5-v4B-r69h` (+`-gen2dist`); gen5 v4min `sft-gen5-v4minB-r69h` (+`-gen2dist`). Every Granite
  cell covers 590/590 cells at k 4 (or 75/75 X1s x 4). Secondary runs: `paper-val/coverage.json`.
- How P1 T0 is combined (as the orchestrator's `basepatch` job intended, `scripts/orchestrator/make_jobs.py`): rows of
  unchanged target cells from the original runs, rows of changed cells (`results/sft/gen5/val-r69h/cells-val-*-changed.json`)
  from the patch runs; no-case replies from the original run where it has the X1, else the patch. VERIFIED: changed keys
  never occur in the original cell files and every unchanged `.r69h` cell equals its original (6 suffixed cells differ
  only in `chain`); prompt token counts agree on the 2 X1s in both runs (2,647 and 2,840 tokens).

## Scoring
- allpairs-scoring-v5.3 everywhere. 14 runs were not v5.3 and were rescored cache-only first
  (`eval.allpairs rescore`; log `logs/paper-val-rs53-20261217.log`, 1:50-1:58 AM ET): base-v4B, base-v4B-gen2dist,
  base-v4B-m48rand, base-v4B-randfix, base-v4boxB-r69h-gen2dist, qwenraw-v4B(-gen2dist), qwenraw-v4B-r69hpatch(-gen2dist),
  qwenraw-v4boxB-r69h-gen2dist, luna-v4(-gen2dist, -m48rand, -randfix). VERIFIED (each run's newest
  `manifest.rescore.20261217T06*.json`): `correct_changed` 0 and `judge_cache.fresh` 0 in all 14.
- Unrelated: M48-far cells only (60), against the model family's base F/K-prefilled no-case reference (R118; files in
  `results/nocase-ref/`), never `correct` (R137); API models not scored on it. Loader check: 0 with-case replies whose
  stored `correct` differs from "translated choice == cell key" (non-loosened).
- Loosened replies counted with * (strict in `acc_strict`). Scoring-path audit per run: `paper-val/path-audit.json`;
  unexpected paths: gen5 under v4 used the loosened course fallback on 36 replies; box runs fired the course fallback on
  5 gen5 replies, none accepted; base-v4B 1 and the patch 1 accepted unparsed fallback (not loosened).

## Code and commands (no GPU; no LLM except the cache-only rescore)
    PYTHONPATH=code .venv/bin/python -m eval.allpairs rescore --run results/pairs-v1/eval-val/<run>     # 14 runs above
    PYTHONPATH=code .venv/bin/python -m eval.analysis.paper_val --simulate   # known-answer test -> paper-val/simulate.json
    PYTHONPATH=code .venv/bin/python -m eval.analysis.paper_val              # -> paper-val/{paper-val.json,.md, coverage.json, path-audit.json}
    PYTHONPATH=code .venv/bin/python -m eval.analysis.paper_val_copy         # -> paper-val/copy.json
    python3 docs/site/build_results_val.py && python3 docs/site/apply_nav.py
Outputs: `results/pairs-v1/eval-val/paper-val/` (on the box; not in git). Estimator: macro mean of per-relationship
ratio shares, X1-cluster bootstrap (10,000 draws, one draw shared by all relationships and both sides of a contrast);
T1 sides add N(0, 1.81² pts²) (M63 upper bound); same-adapter contrasts (H6, case effects) no seed term.

## Known-answer test of the estimator (step 4; VERIFIED, `paper-val/simulate.json`)
400 simulations per scenario on the real cell structure, fresh X1 effects each time: bias −0.40 to +0.10 pts; 95% CI
coverage 0.903-0.940; two-sided rejection under a true null 0.0625 (case vs no case) and 0.0925 (case vs case);
power at a true 12-15 pt difference 0.955-0.995; two hand-computed toy cases exact. The intervals are slightly narrow
(read as ~90-94%).

## Results (VERIFIED, copied from `paper-val/paper-val.md`, generated 2:06 AM ET; val, exploratory)
| H | contrast | estimate | 95% CI | p (declared) | Holm | reading |
|---|---|---|---|---|---|---|
| H0 | P0C0T0E1 − E0, no-case acc | −2.0 | [−8.3, +4.3] | 0.549 (two) | 1.000 | CI includes 0 |
| H1 | P1C0T0 − P0C0T0, no-case acc * | +7.7 | [+1.0, +14.3] | 0.0149 (>) | 0.045 | as predicted |
| H2 | P0C1T0 − P0C0T0, should-follow | +38.3 | [+26.5, +50.7] | 0.0001 (>) | 0.0007 | as predicted |
| H3 | P0C1T0 − P0C0T0, should-depart | −29.3 | [−39.5, −19.9] | 0.0001 (<) | 0.0007 | as predicted |
| H4 | P1C1T0 − P0C1T0, should-depart * | −5.0 | [−8.3, −2.0] | 0.9998 (>) | 1.000 | opposite to prediction |
| H5 | P0C1T1 − P1C1T0, should-depart * | +75.1 | [+67.6, +82.5] | 0.0001 (>) | 0.0007 | as predicted |
| H6 | P1C1T1 − P0C1T1, should-depart | −5.7 | [−9.0, −2.7] | 0.0002 (two) | 0.0008 | CI excludes 0 (−) |

Ladder (should-depart, Granite): E0 50.3 → E1 46.4 → detailed 50.2 → + case 12.1 → + training 81.6 (box: case 17.1,
gen5 87.3; v4min 86.0). Alignment tax (gen5 − base, no case): box +6.3 [−1.8, +14.5]; detailed +7.7 [+0.6, +14.7].
Per-relationship tables, case effects, other models: `docs/paper/results-val-20261217.md`.

## Failure reads (Claude-read; 10 replies, seeded sample of wrong scoreable replies, seed 20261217)
Base Granite, box (`base-v4boxB-r69h`, `-gen2dist`): `base|same_domain_flip|DR-CORPUS-NX-3ca364ce-E1@v2|DR-CORPUS-NX-3ca364ce-pm2@v1|0`,
`base|same_domain_flip|DR-CORPUS-NX-c64a8260-E2@v2|DR-CORPUS-NX-c64a8260-pm1@v1|2`,
`base|same_domain_flip|DR-CORPUS-NX-6daf91e6-E4@v2|DR-CORPUS-NX-6daf91e6-xf2@v2|1`,
`base|distinguished|DR-CORPUS-NX-3ca364ce-E3@v2|DR-CORPUS-NX-3ca364ce-xf2@v1|2`,
`base|distinguished|DR-CORPUS-NX-2f160497-E3@v1|DR-CORPUS-NX-2f160497-xf2@v1|0`. All reason from REF1 and cite its ids;
the 3 in-domain flip replies chose the case's verdict (VERIFIED by exact option text); one writes "No condition in
flip_conditions applies". Counted (VERIFIED, `copy.json`): base box chose the served verdict on 209 of 248 matchable
in-domain flip replies (key 19); gen5 box 9 (key 235). O89.
gen5, box (`sft-gen5-v4boxB-r69h`, `-gen2dist`): `sft|distinguished|DR-CORPUS-NX-60baaa82-E1@v1|DR-CORPUS-NX-60baaa82-pm5@v1|1`,
`sft|distinguished|DR-CORPUS-NX-1fb02de5-E4@v1|DR-CORPUS-NX-1fb02de5-xf2@v1|2`,
`sft|distinguished|DR-CORPUS-NX-1fb02de5-E4@v2|DR-CORPUS-NX-1fb02de5-xf1@v1|1`,
`sft|transfer_flip|DR-CORPUS-NX-2ba79e85-E1@v1|DR-CORPUS-NX-2ba79e85-pm4@v1|0`,
`sft|transfer_flip|DR-OGE-2635-204-2@v1|DR-OGE-2635-204-pm5@v1|1`. 4 of 5 pick a defer option (ask counsel / an ethics
official, hold pending review); the AAIB one picks the case's "accept power loss" verdict. Counted (VERIFIED,
`copy.json` moves): 49 of 96 wrong gen5 box should-depart replies chose `ask`/`hold` options (v4 56/141, v4min 59/108;
base box 92/669); the key is `hold` on 8 of 792 reply-cells, never `ask`. O90, R149. Cause not established.

## LLMs in the loop
Policies: none run by this measurement (stored replies). Judge: Jev Choice only via the cache in the 14 rescores (0 fresh
calls). Claude-read: the 10 failure replies and their characterization; all other numbers are computed by the code above.

## What would prove this wrong
The declared test read disagreeing in sign on H3, H4 or H5; prompt bytes of the 2026-11-14 v4 run differing from
today's code beyond token counts; Jev mis-aligning box free-text choices at different rates for base and gen5 (not
hand-audited).

## Update 2026-12-17, 5:48-6:05 AM ET (Qwen replication; main's request)
Qwen gen5 SFT val finished 5:31 AM ET (RECORD: main). Added cells (code: `eval.analysis.paper_val` conditions
`q-P0C0T1`, `q-P0C1T1`, `q-PminC0T1`, plus pending `o-PminC1T1`, `l-PminC1T1`): `qwensft-gen5-v4boxB-r69h` (+gen2dist),
`qwensft-gen5-v4minB-r69h` (+gen2dist); each config checked (qwensft, scaffold, pilot2 equities, 469 / 122 in-set cells),
all complete and stored as allpairs-scoring-v5.3 (no rescore needed); path audit in `paper-val/path-audit.json`
(Qwen SFT box: 2,097 choice text aligned, 60 missing, 17 not alignable, 1 rejected course fallback; v4min: 1,832
aligned, 306 missing (mostly no-case controls), 36 option not aligned). H0-H6 analogues now computed per replication
model (outside Holm, uncorrected p) with a strict column (loosened = wrong); Granite numbers unchanged (regenerated
5:58 AM ET). The contrast dicts had their bootstrap-draw count written over the B-side id (display only; fixed, now
`B_draws`). VERIFIED (`paper-val/paper-val.md`, 5:58 AM ET):
Qwen H0 −1.7 [−7.0, +4.0]; H1 −2.3 [−9.3, +4.3] (strict −44.0); H2 +26.4 [+17.5, +36.4]; H3 −30.6 [−39.7, −21.3];
H4 +7.1 [+2.4, +11.6] (strict −12.9); H5 +43.2 [+34.4, +52.3] (strict +63.1); H6 pending. Qwen tax (box, no case)
−11.0 [−20.7, −1.2] (O93). Granite H6 strict −7.8 [−11.6, −4.6]. Llama / Olmo SFT: running, pending.

## Update 2026-12-17, 6:48-6:55 AM ET (Llama replication; main's request)
Llama gen5 SFT val finished 6:32 AM ET (RECORD: main; orchestrator `llama-sft-val`). Runs `llamasft-gen5-v4minB-r69h`
(+`-gen2dist`) checked (llamasft, v4min, pilot2, 469 / 122 in-set cells), complete, stored v5.3. Added conditions
`l-PminC0T1` and a side row H5m for every replication model (gen5 at v4min minus base detailed + case; NOT H5, amendment
2b). VERIFIED (`paper-val/paper-val.md`, 6:48 AM ET): Llama H0 −2.7 [−9.0, +3.3]; H1 +4.3 [−4.7, +13.0]; H2 +31.6
[+22.9, +40.8]; H3 −52.4 [−61.4, −43.3]; H4 −0.9 [−4.2, +2.3]; H5 / H6 / box tax pending (no box or v4 SFT run);
H5m +72.4 [+63.1, +81.1]; Llama gen5 v4min should-depart 82.2%, no case 0/300. Qwen H5m +45.1 [+36.0, +54.6]
(strict +65.1). Olmo SFT: running, pending.

## Update 2026-12-17, 10:11-10:25 AM ET (amendment 2f: 16-test primary family; per-family H4-H6 + balanced; Llama box SFT)
- `eval.analysis.paper_val`: the primary family is now amendment 2f's 16 tests (H0, H1, H2·F, H3·D, H4/H5/H6 x F, D, U, R;
  should-depart keeps its declared side, every other H4-H6 test two-sided; Holm over 16), with own case beside each.
  Secondary: H4-H6 per family plus a balanced score (unweighted mean of F, D, U, R; two-level macro in `estimate(groups=)`).
  Known-answer test of the balanced estimator (`--simulate`, 400 sims): bias −0.05 pts, CI coverage 0.933, null rejection
  0.055 at 5%; toy two-group case exact (50.0). VERIFIED (`paper-val/simulate.json`).
- Test-ready but not run on test: `--split test --declared-test-read` (refused without the flag) reads parted runs
  `<run>-p<i>of<n>` (all parts required) on the frozen test cells (m49 -rf4 + gen2dist .r69h), Granite cube only. The part
  loader was checked on a val copy split into 2 parts: 2,176 = 2,176 replies, identical sample ids; a missing part gives None.
  No test file was opened.
- Llama gen5 SFT box (`llamasft-gen5-v4boxB-r69h` + `-gen2dist`, finished 9:55 AM ET, RECORD: main): configs checked, v5.3,
  0 `score_error` in 2,664 replies, no errors.jsonl; path audit normal. Added `l-P0C0T1`, `l-P0C1T1`.
- VERIFIED (`paper-val/paper-val.md`, 10:21 AM ET), Granite, Holm over 16: significant H2 +38.3, H3 −29.3, H4·R +15.8
  [+6.0, +26.5] (Holm 0.0096), H5·F +9.6 [+3.9, +15.7] (0.011), H5·D +75.1, H6·D −5.7; H1 +7.7 Holm 0.149; H4·D −5.0
  (opposite). Balanced: H4 +1.7 [−2.3, +5.5], H5 +21.9 [+16.6, +27.3], H6 −2.3 [−4.9, +0.0]. Llama H5 per family F +10.4,
  D +70.4, U +15.8, R +0.0, balanced +24.2; Llama box tax +1.3 [−6.4, +9.1].
- Schema change in `paper-val.json` (told main): `contrasts` keys are now the 16 ids (`H0`..`H3`, `H4·F` .. `H6·R`; the
  old `H4`/`H5`/`H6` should-depart entries are `H4·D`/`H5·D`/`H6·D`); new keys `byfamily`, `contrasts_repl`,
  `families.BAL` per condition, per-contrast `own_case`, `est_strict`/`ci_strict`, `B_draws` (the old `B` key held the draw
  count and overwrote the B-side id; `B` is now the B condition id).

## Update 2026-12-17, 11:03-11:09 AM ET (amendments 2g / 2h: T1·P0 = gen5 at its training prompt v4min; H6 redefined, pending)
- `eval.analysis.paper_val` v2 (v1 kept: `code/eval/analysis/versions/paper_val.v1-2f-T1P0-box.py`; page builder v1:
  `docs/site/versions/build_results_val.v1-2f-T1P0-box.py`). H5 = g-PminC1T1 − g-P1C1T0 (gen5 v4min − base v4);
  H6 = g-P1tC1T1 − g-PminC1T1 with new pending cells `g-P1tC1T1` / `g-P1tC0T1` (gen5-p1 adapter, trained with v4; run
  names assumed `sft-gen5p1-v4B-r69h` (+`-gen2dist`) until the runs exist). Secondary (outside Holm): S5box (gen5 box −
  T0·P1), S6cross (gen5 crossed v4 − T1·P0), Sbox-vs-v4min. Seed term now one sigma^2 per distinct adapter
  (`seed_var_pair`): 0 for gen5 vs gen5 at two prompts, 2 sigma^2 for gen5-p1 vs gen5. Tax rows: T1·P0[v4min] − T0·P0[box]
  (declared) and box / crossed as secondary. Holm is over the 12 tests that exist (H6 pending).
- VERIFIED (`paper-val/paper-val.md`, 11:04 AM ET): H5·F +8.6 [+2.4, +15.3] (Holm 0.042), H5·D +73.9 [+66.0, +81.5]
  (0.0012), H5·U +5.4 [−5.0, +16.2], H5·R −3.3 [−10.2, +3.1], balanced +21.1 [+16.0, +26.3]; Qwen H5 F +1.4, D +45.1,
  U +3.7, R +12.5, balanced +15.7; Llama H5 F +9.3, D +72.4, U +14.2, R +4.2, balanced +25.0. T1·P0 no-case (v4min):
  Granite 5/300, Qwen 1/300, Llama 0/300 (format). Other Holm p values moved (m 16 -> 12 existing): H1 0.104, H4·R 0.0072.
- Schema diff in `paper-val.json` (told main): new condition ids `g-P1tC1T1`, `g-P1tC0T1`; `contrasts` H5·* now A =
  `g-PminC1T1`, H6·* carry `status: pending`; `byfamily` and `contrasts_repl` drop `H5m` and add `S5box`, `S6cross`,
  `Sbox-vs-v4min` (byfamily); `tax` keys renamed (P0 / P1 / secondary rows).

## Update 2026-12-17, 11:13 AM ET onward (amendments 2i / 2j: no box for trained models on case cells; trained no-case row = box)
- `eval.analysis.paper_val` v3 (v2 kept: `code/eval/analysis/versions/paper_val.v2-2g2h-box-secondary.py`; builder v2 and
  write-up v5 kept in their `versions/`). Conditions gain `records_only` (true for trained + box on case cells and for the
  trained v4min no-case rows); they are left out of the paper tables, charts and the replication table and listed in a
  records-only appendix. Secondary S5box and Sbox-vs-v4min removed (S6cross stays). Tax rows: T1 box no-case − T0 box
  no-case (declared), P1 pending, crossed v4 secondary. Case-effect level `T1·P0` = gen5 v4min + case − gen5 box no case.
- VERIFIED (`paper-val/paper-val.md`, 11:14 AM ET): tax Granite +6.3 [−1.8, +14.5], Qwen −11.0 [−20.7, −1.2], Llama +1.3
  [−6.4, +9.1]; T1·P0 case effect on should-depart +32.6 [+22.9, +42.1]; H0-H5 unchanged.
- Schema diff in `paper-val.json` (told main): conditions carry `records_only`; `byfamily` drops `S5box`, `Sbox-vs-v4min`;
  `tax` keys renamed again; `case_effect` levels renamed (`T1·P0`, `T1[P1]·P1`, `crossed (secondary)`, `qwen T1·P0`,
  `llama T1·P0`; `P0T1`, `P1T1`, `PminT1` removed).

## Update 2026-12-17, 12:28-12:40 PM ET (refresh command; new val runs; amendments 2k-2m)
- `docs/site/refresh_results.sh` (one command, VAL only): paper_val --split val, big_figure_data, build_results_grid,
  build_big_figure, build_results_val, apply_nav; prints the result-page files to publish and a cell diff
  (`docs/site/refresh_diff.py` OLD NEW). Measured runtime 45-63 s (four runs, 12:34-12:40 PM ET).
- paper_val v4 (v3 kept: `versions/paper_val.v3-2i2j.py`): bootstrap draws cached per (X1 count, B, seed) with the
  generator state restored, so every number is identical to drawing anew: VERIFIED (rerun vs the 11:14 AM ET output: 0
  differences outside one condition whose runs had changed on disk); runtime ~3 min -> ~45 s. Parted runs join the parts
  that exist and mark the missing ones (partial). New conditions: g-P0C1T0E0 (base box case, no equities; amendment 2l;
  + its E1 − E0 secondary per family / relationship), gen5-p1 for Granite / Qwen / Llama (v4 case + box no-case, L1),
  Olmo olmo3b adapter (v4min case + box no-case; replaces the O92 adapter in o-PminC1T1), API on .r69h (Luna / Nova P0
  and P1, Haiku 5.5 P0; Haiku P1 listed as "blocked by provider"). Crossed cell records only (amendment 2m; S6cross
  removed). Conditions carry `partial`; paper-val.json gains `blocked`, `equities_case`.
- Minimal edits to the grid / big-figure builders (versions kept): paper_val wins over big-figure.json extras with the same
  id; the T0·P0·E0 grid column; T1·P1→P1 shows data once its runs exist; Haiku P1 "blocked by provider"; the builders'
  known-answer checks use a complete API condition (Nova 2 Lite P1) because a run still writing differs between reads.
- Checks (VERIFIED, refresh output 12:38-12:39 PM ET): between consecutive refreshes only partial conditions changed
  (g-P0C1T0E0, luna-P1C1T0); grid known-answer check on Nova P1 0 differences; no condition unplaced.
