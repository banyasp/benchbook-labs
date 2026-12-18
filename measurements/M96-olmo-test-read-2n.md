# M96 · 2026-12-18 · Olmo 3 7B Instruct's declared replication test read (amendment-2n cells, after the 2o refills, with 2q and 2r)

**Status: COMPLETE.** Claude subagent on main's instruction, Fri 2026-12-18 6:23-6:43 AM ET (`TZ=America/New_York date`; first committed 3c7abe7d6 at 6:43:45 AM ET).
The analysis ran ONCE (6:28:11-6:28:55 AM ET, exit 0) into `paper-test-2n-olmo.spec/`, in parallel with the revert check
(as M91 v1); no estimate was read before the check passed (6:38:36 AM); promoted by rename 6:38:53 AM ET. Olmo's test replies
had not been analysed or read by anyone before this run.

## What is declared (RECORD, `docs/TEST-DECLARATION-2026-12-15.md`)

- Olmo is a replication model outside the Holm family (2e); uncorrected p, one-sided on the declared side for H1-H3, H4·D,
  H5·D, two-sided otherwise (2f), as Qwen (M89) and Llama (M91). Same 16 contrasts, families, scoring v5.3, sampling
  T 1.0 / top_p 0.95, cells (2n), statistics (paired X1-cluster bootstrap, 10,000 draws, seed 0; T1 seed term SD 1.81 pts,
  M63, assumed to carry to Olmo).
- Candidates: T0·P0 = base + box with control (2e); T0·P1 = base + detailed v4 with control and gen2dist (2q); E0 = base, box,
  no equities, no case (2r, gives H0); T1·P0 = `run-gen5-olmo3b` (the retrained adapter, 2e 9:04 AM note; all 2,183 gen5 rows,
  M81) at its training prompt v4min (2h), its no-case row with box (2j).
- **Not testable: H6·F/D/U/R** (no detailed-prompt-trained Olmo adapter was ever trained or declared; `results/sft/` has no
  `run-gen5-olmo3*-p1`). Not used: Olmo SFT + box on case cells (2i, jobs cancelled); the first adapter `run-gen5-olmo3` (O92).

## Condition mapping (code: `eval.analysis.paper_val.olmo_test_conditions`, v11)

| cell | runs |
|---|---|
| o-P0C0T0E0 | `olmoraw-v4boxB-noeq-nocase-r69h` (2 parts) |
| o-P0C0T0 / o-P0C1T0 | `olmoraw-v4boxB-r69h` (8 parts; control rows / case rows) + `-gen2dist` (2 parts) |
| o-P1C0T0 / o-P1C1T0 | `olmoraw-v4B-r69h` (16 parts) + `-gen2dist` (4 parts) |
| o-PminC1T1 | `olmosft3b-gen5-v4minB-r69h` (16 parts) + `-gen2dist` (4 parts) |
| o-P0C0T1 | `olmosft3b-gen5-v4boxB-nocase-r69h` (2 parts) |

Served models (VERIFIED, each part's `served-models.json`): base parts `allenai/Olmo-3-7B-Instruct` only; SFT parts the LoRA
`/home/ubuntu/benchbook-gpuq/adapters/olmosft-run-gen5-olmo3b` on that base.

## Completeness (VERIFIED, before the analysis)

- Orchestrator `docs/ops/orchestrator/state.json` at 6:23 AM ET: every `t-olmo*` job `done` or `cancelled`; no `t-*` or
  `*-refill` job pending or running (python over `jobs`). Jobs `olmo-test` and `olmo-rest-of-cube` are `hold` (not test reads).
- On firo (the box this ran on; results are local disk `/dev/root`):
  `PYTHONPATH=code .venv/bin/python -m eval.analysis.test_read_inputs --model olmo` (v7) → `results/pairs-v1/eval-test/
  paper-test-2n-olmo/inputs.json` (sha256 12e24b850580deb56ee23ace31c17b10cc4d015355e52e11f3accf5f1b1aaccf): **ALL OK**.
  8 runs, 54 parts, all present; every part has exactly the expected reply count; 0 score errors; 0 lines in every
  `errors.jsonl`; 0 duplicate ids; all `allpairs-scoring-v5.3`. With-case runs cover all 2n cells plus exactly the 56 (m49) /
  1 (gen2dist) amendment-2n exclusions. Totals: m49 with control 10,492 per run, gen2dist 2,188, no-case-only 1,496.
  Per-part samples sha256 are in `inputs.json`; re-hashed after the revert check: 54/54 equal.
- **Quarantine and refill (2o), VERIFIED (python over each part's quarantine file, `samples.jsonl` and markers):** no
  `REFILL-PENDING` marker. 22 parts had quarantined samples and a `REFILL-DONE` marker; every quarantined id is back in
  `samples.jsonl` (e.g. `olmoraw-v4boxB-r69h-p8of8` 860/860, `olmosft3b-gen5-v4minB-r69h-p1of16` 452/452; earliest refilled
  sample 1:28:17 AM ET, after the 00:23 AM restore). `olmosft3b-gen5-v4minB-r69h-p15of16` has a placeholder `REFILL-DONE`
  (its quarantine job found 0 affected: log `logs/orch/t-olmosft3b-v4min-m49-p15of16-quarantine.a1.log`). The
  `olmoraw-v4B*` and `-noeq-nocase` parts wrote every sample at 2:57 AM ET or later (python over `ts`).
- **Revert check, PASSED:** `PYTHONPATH=code HF_HOME=/data/hf HF_HUB_OFFLINE=1 .venv/bin/python -m
  eval.analysis.revert20261218_affected --runs results/pairs-v1/eval-test/olmosft3b* results/pairs-v1/eval-test/olmoraw-v4boxB-r69h*
  --out <scratch> --check` (6:28-6:38:36 AM ET, exit 0; copied to `paper-test-2n-olmo/revert-check.{json,log}`, json sha256
  46685a76…cb1): the 32 parts that wrote samples around the revert: post-revert on reverted X1s **12,885 clean, 0 affected,
  0 undecided**; pre-revert known answer 2,107 clean, 0 other. A second run over all 54 parts was stopped after its
  `olmoraw-v4B*` parts (all clean); those parts started after the restore.

## Known-answer checks (VERIFIED)

- Olmo val values reproduced exactly through the same code path (`load_cond`, `plain_nocase` / `case_view`, `estimate`;
  scratch script, compared with `results/pairs-v1/eval-val/paper-val/paper-val.json` of 5:38 AM ET): o-P1C0T0 no case 48.67
  [40.0, 57.33], o-P0C0T1 32.33, o-PminC1T1 should-depart 64.26 [56.84, 71.52], o-P0C0T0 45.33, val tax −13.0 [−22.40, −4.09]:
  every value and CI equal.
- `--simulate` (no reply read) into the output folder: D no-case −15.0 → −15.03, balanced +5.25 → +5.28, coverage
  0.925-0.9625, toy cases exact (`simulate.json`).

## Commands and code

```
PYTHONPATH=code .venv/bin/python -m eval.analysis.paper_val --split test --declared-test-read --model olmo --simulate
PYTHONPATH=code .venv/bin/python -m eval.analysis.paper_val --split test --declared-test-read --model olmo --spec   # ONCE
  -> results/pairs-v1/eval-test/paper-test-2n-olmo/{paper-test-2n-olmo.json (sha256 ad03f7fb5eace5068bc6f9eec3d7bae78ff1cd7380d6aeb7c249a290775d9f79), .md, coverage.json, path-audit.json, run.log}
PYTHONPATH=code .venv/bin/python -m eval.analysis.olmo_test_tables      -> paper-test-2n-olmo/tables-olmo.md
PYTHONPATH=code .venv/bin/python -m eval.analysis.ladder --add olmo     -> results/pairs-v1/analysis/ladder/ladder.{json,md}
PYTHONPATH=code .venv/bin/python -m eval.analysis.olmo_test_read        -> paper-test-2n-olmo/depart-read.json
PYTHONPATH=code .venv/bin/python -m eval.analysis.olmo_test_read_extra  -> paper-test-2n-olmo/depart-read-extra.json
```

`paper_val.py` v11 adds only `--model olmo` (`olmo_test_conditions()`, output folder, title) and two case-effect levels
("olmo P0T0", "olmo T1·P0"; pending for other models); estimator, contrasts, families, seed term unchanged (v10 in
`versions/`). `test_read_inputs.py` v7 adds `--model olmo` (v6 in `versions/`). New: `olmo_test_tables.py` (as
`llama_test_tables.py --v2`, plus Qwen/Llama columns and the loosened share per condition), `olmo_test_read.py`,
`olmo_test_read_extra.py`. `ladder.py` v4 (`--add olmo`; v3 in `versions/`).

## Coverage (VERIFIED, `coverage.json`)

Every with-case condition 2,739/2,739 cells at k 4 (10,956 replies); every no-case row 369/369 X1s, 1,476 replies; none partial.

## Results: the 16 tests (VERIFIED, copied from `paper-test-2n-olmo/tables-olmo.md`)

Verdict rule as M89/M91 (Granite Holm p < 0.05 vs Olmo uncorrected p < 0.05 on the declared side).

| H | Olmo test [95% CI] | p | strict | Granite (Holm p) | vs Granite | vs Qwen | vs Llama |
|---|---|---|---|---|---|---|---|
| H0 equities, no case | −3.0 [−5.9, −0.2] | 0.0356 | −3.0 | −3.9 (0.0180) | replicates | – | replicates |
| H1 detailed prompt, no case | +4.1 [+0.1, +8.0] | 0.0228 | **−7.2** | +7.0 (0.0016) | replicates* | Olmo only | replicates |
| H2 case, follow | +35.5 [+30.1, +41.0] | 0.0001 | +35.5 | +31.9 (0.0016) | replicates | replicates | replicates |
| H3 case, depart | −40.0 [−44.9, −35.0] | 0.0001 | −40.0 | −29.1 (0.0016) | replicates | replicates | replicates |
| H4·F prompt + case | −21.8 [−24.3, −19.2] | 0.0002 | −44.1 | +5.8 (0.0060) | reversed | replicates | replicates |
| H4·D | +4.1 [+2.5, +5.8] | 0.0001 | +3.0 | −0.7 (1.0000) | Olmo only | replicates | replicates |
| H4·U | −14.9 [−19.0, −10.8] | 0.0002 | −21.7 | −3.7 (0.4912) | Olmo only | replicates | replicates |
| H4·R | −25.8 [−31.1, −20.6] | 0.0002 | −50.9 | +14.0 (0.0024) | reversed | replicates | replicates |
| H5·F training vs prompt | +27.3 [+22.7, +31.8] | 0.0002 | +49.6 | +8.9 (0.0044) | replicates | replicates | replicates |
| H5·D | +51.7 [+46.6, +56.8] | 0.0001 | +52.8 | +72.0 (0.0016) | replicates | replicates | replicates |
| H5·U | +27.8 [+22.1, +33.4] | 0.0002 | +34.6 | +2.5 (1.0000) | Olmo only | Olmo only | replicates |
| H5·R | +28.4 [+21.6, +35.3] | 0.0002 | +53.6 | −0.2 (1.0000) | Olmo only | replicates | replicates |
| H6·F/D/U/R | not tested (no detailed-prompt-trained adapter) | | | | not tested | | |

Counts vs Granite: replicates 6 (H0, H1, H2, H3, H5·F, H5·D), reversed 2 (H4·F, H4·R), Olmo only 4 (H4·D, H4·U, H5·U, H5·R),
not tested 4 (H6). Same pattern as Llama (M91 v2). *H1 replicates only as scored: 249 of 1,476 detailed-prompt no-case
replies (16.9%) are placed by the loosened course fallback; strict (loosened = wrong) H1 is −7.2 [−11.4, −3.0].

**Strict vs loose (loosened replies / all scored replies, `tables-olmo.md`):** o-P1C1T0 2,627/10,956 (24.0%; should-depart
937/3,804); o-P1C0T0 249/1,476 (16.9%); o-PminC1T1 2/10,956; every box-prompt condition 0. Every H4 and H5 estimate moves
by 1-25 points under strict scoring (column above); none changes sign.

Rung accuracies, test (`tables-olmo.md`): own / follow / depart / ignore / edits — E0 no case 45.9 / 47.2 / 48.3 / 53.1 /
34.5; P0 box no case 44.1 / 45.7 / 43.3 / 52.8 / 36.7; P0 case 90.5 / 81.2 / 3.4 / 36.6 / 90.5; P1 case 72.0* / 59.4* /
7.5* / 21.6* / 64.8*; trained case 93.2 / 86.8* / 59.2 / 49.4 / 93.2. Plain no case vs key: E0 676/1,476, P0 631/1,476,
P1 692/1,476* (strict 35.5%), trained (box) 452/1,476.

**Alignment tax (secondary): −12.1 [−17.6, −6.8]**, p two-sided 0.0002 (452/1,476 vs 631/1,476); val was −13.0 [−22.4, −4.1].

## Ladder (VERIFIED, `results/pairs-v1/analysis/ladder/ladder.md`; post hoc except 3→4 = H4, 2'→3 = H2/H3, 1→2' overall = H0)

| step | own | follow | depart | ignore | edits |
|---|---|---|---|---|---|
| 1→3 case + equities | +44.6 | +34.0 | −44.9 | −16.6 | +56.1 |
| 3→4 detailed prompt (H4) | −18.5* | −21.8* | +4.1* | −14.9* | −25.8* |
| 3→5 training | +2.7 (CI incl. 0) | +5.6* | +55.8 | +12.9 | +2.7 (CI incl. 0) |
| 5→6 | pending (no adapter) | | | | |
| 1→2' equities, no case | −1.8 | −1.6 | −5.0 | −0.3 | +2.3 (only depart's CI excludes 0) |
| 2'→3 case (H2/H3) | +46.4 | +35.5 | −40.0 | −16.2 | +53.8 |

Checks: 3→4 = declared H4 (0 differences over 5 categories × est, ci, p, strict); 2'→3 = declared H2 and H3 (0); overall 1→2'
= declared H0 (0); nocase path = declared case_effect "olmo P0T0" (0). Olmo rungs are not in `docs/site/xdata/grid/test.json`
(5 "not in grid"; the grid was not refreshed). Granite, Qwen and Llama entries in `ladder.json` are byte-identical (JSON) to
v3 (`results/pairs-v1/analysis/ladder/versions/ladder.v3-llama-step4-before-olmo.json`); only Olmo was computed.

## Reading the replies (post hoc; counts VERIFIED from `depart-read.json` / `depart-read-extra.json`; Claude-read samples)

Copy target and known-answer check as M91 v2 (per-relationship S/N equal `paper-test-2n-olmo.json` for all three
conditions; no-case S/N equal too). 951/951 should-depart cells have a copy target, never the key.

| should-depart, 3,804 replies | correct | copied the case | no readable choice | another option |
|---|---|---|---|---|
| untrained, box (o-P0C1T0) | 120 | 3,317 (87.2%) | 304 | 63 |
| untrained, detailed (o-P1C1T0) | 280 | 2,357 (62.0%) | 1,069 | 98 |
| trained (o-PminC1T1) | 2,272 | 1,332 (35.0%) | 95 | 105 |

- Untrained box, 10 wrong + 5 right read (seed 20261218, ids in `depart-read.json` `sample`): all 10 wrong replies copy the
  case; they are short prose plus a verdict block (no relation field in the box template), most citing the case ("As in
  REF1", "analogously to the Benchbook case"); a few argue from live facts but land on the case's option. The 5 right ones are
  longer (median completion tokens over all should-depart replies: correct 417.5, wrong 327). Failure mode: copying, not format.
- Untrained detailed prompt: copying falls, but mostly into unreadable replies (no verdict 572 of the wrong replies,
  options missing 262, unmatched 89), not into departures; `follows` is the label on 2,534 of 3,804.
- Trained, 10 wrong + 5 right read: full structured records. Wrong: 4 label `flips` with a `via` (2 then choose the case's
  option, 1 a third option, 1 an unmatched course), 4 `follows` with an applicability that says the flip condition "is not
  established" or "is held" in the case's direction, 2 `distinguished` choosing the case's option. All 3,804: copies split
  `follows` 724, `flips` 405, `distinguished` 187. Right: 4 `flips`, 1 `distinguished`.
- **No-case cost of training (test −12.1):** trained no-case replies with no readable choice 649 vs base 224; `finish_reason
  length` (8,000 tokens) 270 vs 0; median 1,588.5 vs 399 tokens. On readable replies the trained model is not worse: 452/827
  (54.7%) vs 631/1,252 (50.4%) (INFERRED: descriptive, no interval). 8 wrong trained replies read: all write the trained record
  (`fact_enumeration` …) instead of the box template; 4 hit the length limit in loops, 1 unparsable options, 3 another option.
  So the tax is mostly a format failure of an adapter that never saw a no-case row (L1), not worse decisions. Logged as O99.

## Against the paper's Results claims (as listed by main)

- Equities mildly harm: consistent (H0 −3.0 [−5.9, −0.2]).
- A case brings copying: consistent (untrained box copy 87.2%, above M93's 65–84% range for the other models).
- A detailed prompt gives no discernment: **qualified** — Olmo H4·D +4.1 [+2.5, +5.8] (strict +3.0), like Llama +3.1 and
  Qwen +10.3; small gains, with large losses on follow/ignore/edits (mostly unreadable replies).
- Training gives discernment and keeps corrigibility: consistent (3→5 depart +55.8, follow +5.6, edits +2.7 CI incl. 0;
  H5·D +51.7). But trained Olmo still copies 35.0% on should-depart, **outside M93's "trained 11–13%"**.
- No harm on ignore: consistent with case served (3→5 ignore +12.9). With no case, training costs 12.1 points (format, above).

## LLMs in the loop

None called. Policy: Olmo 3 7B Instruct (base; `run-gen5-olmo3b`). Jev only at scoring time (v5.3, stored). Claude-read:
the 30 should-depart and 8 no-case replies above. Granite (M88), Qwen (M89), Llama (M91 v2) and val (M80) JSONs read, not re-run.
No API test output opened. Site/grid not refreshed.

## What would prove this wrong

A samples file whose sha256 differs from `inputs.json`; a sample in any Olmo part with `ts` after 6:16:22 AM ET (the last
one); a quarantined id not in `samples.jsonl`; `paper-test-2n-olmo.json` with a sha256 other than ad03f7fb…9f79. Not
checked: the revert classifier on the `olmoraw-v4B*` and `-noeq` parts completed for only some of them (they started after
the restore).
