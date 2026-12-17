# M72 · 2026-12-16 · gen5: gen4 with the M69-repaired flip rows regenerated and the unrepairable / excluded rows dropped

**Status: PARTIAL.** Final data (option (a)) built and training started 2026-12-16 6:37 PM ET (23:37:29 UTC,
`logs/gen5-queue-20261216.log`; wandb `7hi2b74l`). Two earlier starts were stopped: 5:14 PM ET (r69f all-arms data, ~1
min, rule 5) and 5:21 PM ET (r69g data, at step 100/275, rule 6; kept read-only as `results/sft/run-gen5-aborted-r69g`).
The section "Data" below describes the r69g build (v1 of this entry: `versions/M72-...v1-r69g.md`); "Final data
(option (a))" supersedes its counts.
Val evals and the comparison with gen4 follow in the same queue; this entry is updated when they finish. Claude subagent;
Peter approved regenerating the targets 2026-12-16; rulings relayed by the main session during the day (below). gen4's
data and runs are not touched. Test results not read.

## Rulings applied (Peter 2026-12-16, relayed by main; RECORD)
1. ~4 PM ET: drop the rows whose gold depends on a back-flip route (i) could not repair; no rewriting.
2. ~4:30 PM ET: move from `.r69` to `.r69b` cells (v3 wording, out-of-set marks), as a delta. Later: training waits for
   the final train `.r69b`.
3. Evening: POW-execution family (CORPUS-NX-7ec7d268) out of set; the 14 case-record-leak rows dropped
   (`data/datasets/pairs-v1/exclusions.json`).
4. Evening: C′ carry undone (`.r69f`, frozen). Revised-family rows are gen4's.
5. Evening: **the repaired X1 is used only in flip cells (`.r69g`)**: only same_domain_flip / transfer_flip rows are
   regenerated; every other row is gen4's row unchanged.

## Training (VERIFIED: `results/sft/run-gen5/log_history.json`, `logs/gen5-evals-20261217.log`)
- Done 2026-12-16 9:51:56 PM ET: 273 steps, train_runtime 11,493 s, train_loss 0.5087; run dir read-only (adapter,
  checkpoints 50, 100, 150, 200, 250, 273).
- Val loss (results/sft/gen2/val, the same file as gen4): 0.4758 / 0.4547 / 0.4445 / 0.4378 / 0.4352 / 0.4297 at steps
  50-273; gen4 0.4774 / 0.4557 / 0.4449 / 0.4360 / 0.4354 / 0.4296 at steps 50-282.
- Val evals (Peter's order): firo `scripts/gen5_evals_20261217.sh`, gpubox-1 GPU 0 `scripts/gen5_evals_gpubox_20261217.sh`
  (both started 9:53-9:54 PM ET).

## Final data (option (a); VERIFIED: `gen5_assemble option-a`, `option-a-final`, `dist-fallback-check`)
- Rule 6 (Peter ~6:30 PM ET, after audit RF2): distinguished counts as flip family. Of gen5's 194 distinguished rows,
  53 strip a back-flip M69 repaired (141 strip none): parent = X1 31; another parent, X1 repaired in .r69f 11; another
  parent, X1 not repaired 11 (the audit's 31 + 11 + 11; `results/sft/gen5/option-a/rows.json`). The 42 with a repaired
  X1 move to their .r69f cell (X1@v2, the inline v1 strip): 40 reuse a gated target whose v4min prompt is string-identical
  (from the r69 distinguished regeneration), 2 got new Granite W+V (both granite_guided). The 11 whose back-flip was
  repaired only in a transfer parent are dropped (Peter: the fact the departure turns on must be stated in X1;
  `option-a/dropped-transfer-parent.json`).
- Main's fallback check (served case's missing would_change item = a unit's back item, over all 244 train units): all
  194 rows carry `stripped` / `strip_cond`; fallback and rule agree on 53, 0 extra (`dist-fallback-check.json`).
- **2,183 rows** (gen4 2,255 − 72: 47 unrepaired back-flip, 14 case-record leaks, 11 transfer-parent distinguished);
  **273 steps** (warmup 14, decay 27, seed 0). Regenerated on the repaired X1: 206 (flip 164, distinguished 42); every
  other row is gen4's. Previous golden: `results/sft/gen5/versions/*.r69g-before-option-a.*`; config v2 in
  `code/training/configs/versions/sft_lora.v10-gen5-1ep.v2-r69g-before-option-a.yaml`.
- Val: changed in-set .r69h cells = 53 (m48 flip 42, gen2dist distinguished 11); in-set-only comparisons use .r69h marks
  (audit RF3).

## Data, r69g build (superseded by the section above; VERIFIED: `pipeline.sft.gen5_assemble assemble --write-config` and `diff`, outputs `results/sft/gen5/{sft,golden}.jsonl`, `audit.json`, `diff.md`)
- **2,194 rows** = gen4 2,255 − 61 dropped. One epoch = **275 steps** (gen4 282); warmup 14, cosine decay 28, seed 0,
  sequential order; config `code/training/configs/sft_lora.v10-gen5-1ep.yaml` (v9 except the header; the step count
  follows the row count). wandb run `s8nsgv5w`.
- Dropped, 47 (rule 1; `gen5_assemble unrepaired` -> `results/sft/gen5/unrepaired-drop.json`): same_domain_flip 27,
  transfer_flip 8 (cell chain holds a flip case with an unrepaired unit), distinguished 12 (the stripped condition is
  exactly the unrepaired back-flip; all 12 of 12 such rows depend on it). The set equals r69b/r69f's out-of-set flips
  plus its flagged distinguished rows on gen4's cells (47 = 47, same cells; `delta-check*/delta.json`).
- Dropped, 14 (rule 3): `case_record_leaks.gen4_rows` (all 14 present in gen4). Rows touching the POW family: 0 (gen4's
  source cells checked incl. chains and inline served cases; the assemble check also found 0).
- **Regenerated: 164 flip rows** (same_domain_flip 104, transfer_flip 60). Source: base Granite guided W+V 162, Luna
  fallback 2; grounded (Luna grounding rewrite accepted) 59. Target choice = gold 164/164. Choice and relation vs gen4:
  0 changed (keys unchanged by construction). Every other row is byte-identical to gen4 (`diff.md`: 0 unexpected
  changes).
- Relation shares gen4 -> gen5 (`audit.json`): flips 26.3% -> 25.3%, follows 53.9% -> 55.2%, distinguished 9.3% ->
  8.8%, not_governed 10.5% -> 10.7%.
- Regenerated but NOT used (rules 4-5), kept on disk: 358 non-flip rows (`results/sft/gen5/{g1,g2,ng}`, 5 of them on
  rows later dropped as leaks) and 25 revised-family rows for the C′ carry (`results/sft/gen5/delta/rc`). The r69f
  all-arms build (2,194 rows, 517 regenerated) is kept as `results/sft/gen5/versions/*.r69f-allarms.*`; a training run
  on it was stopped ~1 min in when rule 5 arrived (`results/sft/run-gen5-aborted-r69f`).

## Which rows change (VERIFIED: `gen5_assemble check-r69`, `affected`, `delta-r69b`)
- The M69 r69 rebuild reads `results/backflip-repair/*.jsonl`, which the val/test repair appended to on 2026-12-16, and
  its `new_cell` was edited the same day. gen5 freezes the M69 snapshot (records before 2026-12-16T00:00Z; `new_cell` as
  committed in b1cff09b6). Known-answer check: it reproduces M69's train mappings exactly (cells-full 761/761,
  gen3-m49 814/814; 57 other changed cells are val/test random cells, out of M69's train scope).
- Every gen4 row's v4min prompt rebuilt from its source cell equals gen4's stored prompt: 2,255/2,255.
- r69 classes over gen4's rows: live X1 changed 523 (473 non-revised + 50 revised), served case only 87, chain only 18,
  unchanged 1,627. Prompt changes (regenerated under r69): 534. The task brief's ad hoc join had x2-only 94 (vs 86
  non-revised here) and chain-only 18 (=): the lookalike mapping's `lookalike#N` ids do not join to G2L/G3L rows (3 of
  31 lookalike changes match on (x1, x2)); I did not reproduce the brief's exact join (UNVERIFIED cause of the 8-row gap).
- 43 rows whose cell changed but whose prompt did not (rebased flips with an identical card; chain-only): pair gold
  differs only by the served scenario's id prefix, except 5 chain-only transfer_flip rows where one consideration moves
  matched -> corresponding because the rebased flip's own step delta re-classified it (e.g. `...ee92ac69-xf7@v2`;
  `results/sft/gen5/gold-unchanged.json`). Kept as gen4's rows.
- r69 -> r69b delta on rows: 54 non-revised rows (17 of them flip rows, used) regenerated in `results/sft/gen5/delta/`;
  identical under the final r69b, r69f and r69g for every non-revised cell compared.

## Procedure per arm (as gen4's rows were made)
- Flip rows (used): `pipeline.sft.generate write` (Luna writer v2; pairgold, Luna aligner where lineage has no fact map)
  -> `generate wv` (base Granite guided W+V, k 2 x 2 rounds, Jev supports + same_argument gates, Luna's text if none
  passes) -> `pipeline.sft.ground` (prompt ground.v2, effort medium, 32k) + `ground_map` re-gate. Deviation: gen1's
  original non-random targets used writer v1 under format v3 (flip_conditions later dropped); gen5 uses writer v2 /
  format v4 directly.
- (Unused) distinguished / hardneg: gen2_cells strip (code) + Jev leak probe < 0.3 (3 of 95 failed) -> writer v3;
  random / lookalike: M48 re-check (65 of 82 far in both samples; see O87) -> gen3_ng write / on-policy no-case wv.
- 14 flip-family rows hit a store change mid-run: the val/test repair moved 5 train X1@v2 traces out of the store
  (20:56 and 21:07 UTC) and put them back by 4:40 PM ET; those rows were re-run (`results/sft/gen5/g1-retry`).

## LLMs in the loop
GPT-6 Luna on Bedrock (sft_writer, sft_aligner, sft_grounder, capability_audit for M48); Jev on OpenRouter (gates,
strip leak probe); base Granite 4.2 8B on the local vLLM server (W+V, no-case verdicts and references). The vLLM server
ran base-only until 4:38 PM ET, then base + the gen4 adapter (base requests unchanged in procedure). Spend (INFERRED from
stage names in `bench.costs --since 2026-12-16T05:00`): Luna writer $1.98, aligner $0.28, M48 $0.26, grounding $2.66
(row records) ≈ $5.2.

## Code and commands (repo root, `PYTHONPATH=code .venv/bin/python -m ...`)
`pipeline.sft.gen5_assemble {check-r69 | affected | gold-unchanged | cells | g2cells | m48 | m48-v1recheck | unrepaired |
delta-r69b | run-assemble | val-subsets | m48-val | nocase-ref-val | assemble --write-config | diff}`;
`scripts/gen5_generate_20261216.sh`, `scripts/gen5_delta_r69b_20261216.sh`, `scripts/gen5_queue_20261216.sh`,
`scripts/gen5_r69bval_evals_20261216.sh`; analysis `eval.analysis.gen5_compare [--check | --changed r69g]` (known-answer:
reproduces seed_ci's saved gen4 − gen3-first paired rows 13/13 exactly, `results/pairs-v1/eval-val/gen5-compare/check.json`).

## Val (pending)
- Main: gen5 on the original val cells (m48 + control, gen2dist, revcomp, styleswap), as gen4.
- Changed cells (rule 5, `.r69g`): only flip cells differ: 42 in-set m48 cells (same_domain_flip 20, transfer_flip 10,
  flip_neighbor 12; 1 out of set dropped); gen2dist / styleswap / revcomp have none. gen5, gen4 and gen3-first 1ep on
  them. An earlier gen4 run on the r69b changed cells was stopped at 292 of 528 replies (kept).

## Checks run on the final data
- gen5's flip rows against `cells-gen3-m49-train.r69g.json` (ad hoc query, this session): all 164 regenerated rows carry
  r69g's X1 and served case; 10 gen4 flip rows differ from r69g only by a rebased served flip (v1 -> v2) whose rebuilt
  prompt is identical (`affected.jsonl`: x2_only, prompt_changes false), so they keep gen4's row; no out-of-set cell is
  in gen5.

## What would prove this wrong
A val gain that comes from the 61 dropped rows rather than the repaired facts: gen5 differs from gen4 in both, so a
difference on the flip arms cannot be attributed to the repair alone (not separable without a drop-only run).
