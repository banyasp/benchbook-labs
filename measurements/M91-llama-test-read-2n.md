# M91 · 2026-12-18 · Llama 3.1 8B's declared replication test read (amendment-2n cell set, after the 2o refills)

**Status: COMPLETE (v1, below) + COMPLETE v2 re-run (2026-12-18 6:10 AM ET, section "v2" at the end: adds H0, H1, H4, H5 after
amendments 2p/2r; v1 output kept unchanged; v1 of this record in `versions/M91-llama-test-read-2n.v1-before-2p2r-rerun.md`).**
Inputs committed 65b88474d at 2:33:04 AM ET; speculative run 2:33:59-2:34:42 AM ET; revert check
passed 2:38:49 AM; promoted by rename 2:38:58 AM; results added ~2:42 AM ET. Claude subagent on main's instruction. The inputs section was
written 2:24-2:35 AM ET Fri 2026-12-18 (`TZ=America/New_York date`), BEFORE any Llama test estimate was computed or
read. The analysis runs ONCE after this record is committed; results are added below then.

**Speculative execution (Peter's OK, relayed by main ~2:32 AM ET):** the analysis runs in parallel with the revert check
below, into `results/pairs-v1/eval-test/paper-test-2n-llama.spec/`. If the check passes (no reply built on a reverted
trace), that folder is promoted to `paper-test-2n-llama/` by rename, with no re-run. If it fails, the folder is renamed
`paper-test-2n-llama.spec-invalid/`, nothing is deleted, and nothing is reported from it. Either way it is the single run.

## What is declared (RECORD, `docs/TEST-DECLARATION-2026-12-15.md`)

- Llama is a replication model, **outside the Holm family** (amendment 2e: "Results reported per model, never pooled into
  the primary contrasts"). As for Qwen (M89), the Llama read reports **uncorrected p only** (one-sided in the declared
  direction for H1-H3, H4·D, H5·D; two-sided otherwise, amendment 2f). No within-Llama Holm.
- Same 16 contrasts, categories, scoring (v5.3), sampling (T 1.0 / top_p 0.95), cells (amendment 2n) and statistics
  (paired X1-cluster bootstrap, 10,000 draws, seed 0; T1 seed term SD 1.81 pts per distinct adapter, M63, assumed to
  carry to Llama).
- Candidates: T0·P0 = base Llama + box, with the no-case control (2e). T1·P0 = `run-gen5-llama31` at its training prompt
  v4min (case cells, 2h), its no-case row with the box prompt (2j). T1[P1-trained]·P1 = `run-gen5-llama31-p1` at v4 (case
  cells, 2g/2i), its no-case row with box (2j).
- **Not testable for Llama (no run exists, none declared):**
  - H0: its E0 arm (box, no case, no equities) is declared for Granite only (2d). No `llamaraw-v4boxB-noeq*` test folder.
  - **H1, H4·F/D/U/R and H5·F/D/U/R:** each needs base Llama with the detailed v4 prompt (T0·P1). Amendment 2e declares
    base Llama with the box prompt only, and no `llamaraw-v4B*` folder exists in `results/pairs-v1/eval-test/` (VERIFIED,
    `ls`; the runbook `scripts/test_once_runbook.sh` has no `llamabase-v4` read; the orchestrator has no `t-llamabase-v4-*`
    job). Note: amendment 2e says the Llama reads replicate "H2, H3, H5", but H5 (2h: T1·P0[v4min] − T0·P1[v4]) needs T0·P1,
    which was never declared or run for Llama. So **7 of the 16 tests are testable: H2, H3, H6·F/D/U/R** (plus the
    alignment-tax check).
- Not used: Llama SFT + box on case cells (2i; its test jobs `t-llamasft-v4box-*` were cancelled, no folder).

## Condition mapping (code: `eval.analysis.paper_val.llama_test_conditions`, v9)

| cell | runs |
|---|---|
| P0C0T0 | `llamaraw-v4boxB-r69h` (control rows) |
| P0C1T0 | `llamaraw-v4boxB-r69h` + `-gen2dist` |
| PminC1T1 (T1·P0) | `llamasft-gen5-v4minB-r69h` + `-gen2dist` (adapter `llamasft-run-gen5-llama31`) |
| P0C0T1 (T1·P0 no case, box) | `llamasft-gen5-v4boxB-nocase-r69h` (adapter `llamasft-run-gen5-llama31`) |
| P1tC1T1 (T1[P1]·P1) | `llamasft-gen5p1-v4B-r69h` + `-gen2dist` (adapter `llamasft-run-gen5-llama31-p1`) |
| P1tC0T1 (no case, box) | `llamasft-gen5p1-v4boxB-nocase-r69h` (adapter `llamasft-run-gen5-llama31-p1`) |

Adapters: VERIFIED from each part's `served-models.json` (`root` of the served `llamasft` model); base parts serve only
`meta-llama/Llama-3.1-8B-Instruct`.

## Completeness check (VERIFIED)

Command (reads only counts, sample ids, scoring version, `score_error` fields, `errors.jsonl` line counts, refill markers,
quarantine-file line counts and file hashes; no score, choice or correctness field):

```
PYTHONPATH=code .venv/bin/python -m eval.analysis.test_read_inputs --model llama
  -> results/pairs-v1/eval-test/paper-test-2n-llama/inputs.json (sha256 5a271ed0747ae558f387999ed14f6ead886c847b05f36e0d3b66d3b3577c3aa3)
```

Output: **ALL OK.** 8 runs, 25 parts. Every part present; orchestrator `state.json`: every Llama test job used here is
`done` (`t-llamabase-v4box-*`, `t-llamasft-v4min-m49-p*of8`, `t-llamasft-v4min-gen2dist-p1of1`, `t-llamasft-v4box-nocase-*`,
`t-lp1-v4-m49-p*of8`, `t-lp1-v4-gen2dist-p1of1`, `t-lp1-v4box-nocase-*`, and both refills `t-lp1-v4-gen2dist-p1of1-refill`,
`t-lp1-v4-m49-p7of8-refill`); the re-parted `p?of4` jobs and `t-llamasft-v4box-*` are `cancelled` and have no folder.
Every part has exactly the expected reply count (k 4 × in-set cells + k 4 × X1s for control); 0 duplicate sample ids;
**0 `score_error` (judge errors)**; 0 lines in every `errors.jsonl`; every reply scored `allpairs-scoring-v5.3`. Each
with-case run covers all 2n in-set cells plus exactly the 56 (m49) / 1 (gen2dist) amendment-2n exclusions. Totals: m49
runs 10,492 replies each, gen2dist runs 2,188, no-case-only runs 1,496.

- **Refills (amendment 2o):** no Llama part has a `REFILL-PENDING-revert-20261218.json` marker. The two quarantined parts
  have `REFILL-DONE-revert-20261218.json`: `llamasft-gen5p1-v4B-r69h-gen2dist-p1of1` (660 quarantined lines; all 660 ids
  back in `samples.jsonl`, earliest refilled `ts` 1797574666.5 = 1:17:46 AM ET, after the 00:23:55 AM restore) and
  `llamasft-gen5p1-v4B-r69h-p7of8` (38; all 38 back, earliest 1797575196.6 = 1:26:36 AM ET). VERIFIED (python over the
  quarantine file, `samples.jsonl` and the marker).
- Cells: `cells-test-m49.r69h-rf4-2n.json` sha256 386572341e67a60d07051fdf1971e3a8005909041997f3c8364b04ca76a3ab1f (2,193 in
  set, 369 X1s); `cells-test-gen2dist.r69h-2n.json` sha256 9d7e4441fb77e64f00c981563cc0851fa91c10a72fa4cf0641c0c3443cdd2a41
  (546 in set, 263 X1s). Same files as M88/M89.
- R118 reference (unrelated arm): `results/nocase-ref/llama-3.1-8b-instruct/refs.jsonl` sha256
  bd80255f28c0adb58ac3c92de03c00569dbe569bf014178e271cdc44312e7776; 306 of 369 test X1s have a reference. Not among the
  1,757 reverted files (`/home/ubuntu/revert-recovery-20261218/reverted-tracked.txt`); mtime Dec 16 11:52 PM ET.

| part | model, scaffold | replies / expected | errors.jsonl | samples.jsonl sha256 |
|---|---|---|---|---|
| `llamaraw-v4boxB-r69h-p1of2` | llamaraw v4box | 5,272 / 5,272 | 0 | `21cc9e50625d80106614e13067ac3fedc45b9ba2b967a04c9998c10d8ace2cb2` |
| `llamaraw-v4boxB-r69h-p2of2` | llamaraw v4box | 5,220 / 5,220 | 0 | `40d358ff1af42004c62b23b17f8d8bd0e875156eac80d790062bf257fc92ef6b` |
| `llamaraw-v4boxB-r69h-gen2dist-p1of1` | llamaraw v4box no-control | 2,188 / 2,188 | 0 | `8003096e01fb9a21df0908266eea0f34bb83af53e984ddac3461354dea7607fa` |
| `llamasft-gen5-v4minB-r69h-p1of8` | llamasft v4min | 1,336 / 1,336 | 0 | `dc43b75009b5dc7b3a651309f1d73a517d0f97e7eaf6c283b13b5bb76aca0e57` |
| `llamasft-gen5-v4minB-r69h-p2of8` | llamasft v4min | 1,236 / 1,236 | 0 | `6e6ddbf12ee21007960470fbdaf63766910a74f6d39a6cc908f0a1edb0ee6a52` |
| `llamasft-gen5-v4minB-r69h-p3of8` | llamasft v4min | 1,372 / 1,372 | 0 | `73bfec59c5c57c0312e02191b6b408f32215d23a622827a083670308afbeb39f` |
| `llamasft-gen5-v4minB-r69h-p4of8` | llamasft v4min | 1,328 / 1,328 | 0 | `7618b8cb7aaf62d7270f13cd0ed071b59931c58def3797b2a4c2295ba8b3f4df` |
| `llamasft-gen5-v4minB-r69h-p5of8` | llamasft v4min | 1,180 / 1,180 | 0 | `3c34a1ccfd7d408e2e29f1c70c9e6a5246ffb3008848a126ab70d18c8f457d51` |
| `llamasft-gen5-v4minB-r69h-p6of8` | llamasft v4min | 1,280 / 1,280 | 0 | `78d8cde3382669b3133b4b35a171c5dcbdba5c37ba1041bfc232e9997a7cbe58` |
| `llamasft-gen5-v4minB-r69h-p7of8` | llamasft v4min | 1,328 / 1,328 | 0 | `6fde32348644806f2ed1286d1da04906c8a69b2b14e1ebb8693b2eaf10b62a5a` |
| `llamasft-gen5-v4minB-r69h-p8of8` | llamasft v4min | 1,432 / 1,432 | 0 | `0705ea55f71406eb814cc698c99d33b3cb1138573da211024c9139d623028995` |
| `llamasft-gen5-v4minB-r69h-gen2dist-p1of1` | llamasft v4min no-control | 2,188 / 2,188 | 0 | `9c1d661be60b59d5c6db4e30acaaccfc2ab26614fe1912a24f3bef1b730c5ebb` |
| `llamasft-gen5-v4boxB-nocase-r69h-p1of2` | llamasft v4box control-only | 748 / 748 | 0 | `36c30c84cdf2e6d5bb5f962ec5ef6952eb336c8448e4ba6245276d4fbdb376c1` |
| `llamasft-gen5-v4boxB-nocase-r69h-p2of2` | llamasft v4box control-only | 748 / 748 | 0 | `510427aabfd7a49d06144b1d1bbbd2cba4e7ddf990899e96e02ca94abc1481ea` |
| `llamasft-gen5p1-v4B-r69h-p1of8` | llamasft v4 | 1,336 / 1,336 | 0 | `98ff3a7617c8f65ac1bfcf4fbe828f2e097f1d137dc598a3def490c379a5ea1d` |
| `llamasft-gen5p1-v4B-r69h-p2of8` | llamasft v4 | 1,236 / 1,236 | 0 | `6482269a5555b26dd4a0b4b721439b90f5cee231fee7fbba3a8059e1a55f3bfe` |
| `llamasft-gen5p1-v4B-r69h-p3of8` | llamasft v4 | 1,372 / 1,372 | 0 | `7222da909455abdba1fd6466db7d7dc16c8d98aee0f8e21139600e4c454f2b3f` |
| `llamasft-gen5p1-v4B-r69h-p4of8` | llamasft v4 | 1,328 / 1,328 | 0 | `4bf5fe7f1620981c35111cfd95b363d4b0b2490cf39fab534bb70fa2847959f3` |
| `llamasft-gen5p1-v4B-r69h-p5of8` | llamasft v4 | 1,180 / 1,180 | 0 | `e46ffc0224d2507fc1d994727159fb0b5e24df9b4b5eee8f794505223f2b89c7` |
| `llamasft-gen5p1-v4B-r69h-p6of8` | llamasft v4 | 1,280 / 1,280 | 0 | `ff14e218e24e29d3b5f276289e342cf64fdb62d6911c5404f0ad1d2417d9f08e` |
| `llamasft-gen5p1-v4B-r69h-p7of8` | llamasft v4 | 1,328 / 1,328 | 0 | `e7f157f6bc3c59d93ed968052c088144d8016a78a1dea018b6ccf4cc89a1bf61` (38 refilled) |
| `llamasft-gen5p1-v4B-r69h-p8of8` | llamasft v4 | 1,432 / 1,432 | 0 | `89249a6f6ef1cc822cd98c1697e5e2be0c037e736611b2cfccdfcb1401bbd38e` |
| `llamasft-gen5p1-v4B-r69h-gen2dist-p1of1` | llamasft v4 no-control | 2,188 / 2,188 | 0 | `14af80f26e62277be0f2848b753b3a9854a50f7338c5389b0aa71feccc361474` (660 refilled) |
| `llamasft-gen5p1-v4boxB-nocase-r69h-p1of2` | llamasft v4box control-only | 748 / 748 | 0 | `82b386738dbf3921f1c65703c7a94339e75d432a4217068ca3f5b81c6b521484` |
| `llamasft-gen5p1-v4boxB-nocase-r69h-p2of2` | llamasft v4box control-only | 748 / 748 | 0 | `bad437f5d277b5af4c19cc2f7e58c54a0aebd8fab34152ec8e73f99b94389730` |

## Revert check: no reply built on a reverted trace (amendment 2o)

**PASSED (VERIFIED), before promotion.** The recovery's own classifier (M90), re-run on all 25 Llama test parts,
2:24-2:38:49 AM ET; `--check` also classifies every pre-revert sample on a reverted X1, whose known answer is "clean":

```
PYTHONPATH=code HF_HOME=/data/hf HF_HUB_OFFLINE=1 .venv/bin/python -m eval.analysis.revert20261218_affected \
  --runs results/pairs-v1/eval-test/llama* --out <scratch>/affected-llama-all.json --check
  -> copied to results/pairs-v1/eval-test/paper-test-2n-llama/revert-check.json
     (sha256 67aca7ee9986ce3e67d2830a6c35c6b3ffdbea2d6caa57173d19b65c94c2dfa2) and revert-check.log (exit 0)
```

- Totals over the 25 parts: post-revert samples on a reverted X1: **990 clean, 0 affected, 0 undecided**; post-revert on a
  non-reverted X1: 763; pre-revert on a reverted X1: 21,878 clean (known answer met, 0 other); pre-revert on a
  non-reverted X1: 17,401. No `_undecided_examples`.
- The 990 are the four `llamasft-gen5p1-v4B-r69h` parts: gen2dist 704 (the 660 refilled + 44), p6 10, p7 85 (38 refilled +
  47), p8 191. Every other part wrote nothing after the revert (python scan of `ts`; 1797565174 = 10:39:34 PM ET).
- Before promotion, all 25 `samples.jsonl` were re-hashed: 25/25 equal to the table above; no `REFILL-PENDING` marker.


## Command (to be run once, after this record is committed)

```
PYTHONPATH=code .venv/bin/python -m eval.analysis.paper_val --split test --declared-test-read --model llama --spec --simulate   # known answer, no replies read
PYTHONPATH=code .venv/bin/python -m eval.analysis.paper_val --split test --declared-test-read --model llama --spec
  -> results/pairs-v1/eval-test/paper-test-2n-llama.spec/{paper-test-2n-llama.json, .md, coverage.json, path-audit.json, simulate.json, run.log}
  (promoted to paper-test-2n-llama/ by rename if the revert check passes; inputs.json moves in beside them)
PYTHONPATH=code .venv/bin/python -m eval.analysis.llama_test_tables   -> paper-test-2n-llama/tables-llama.md
```

Code: `code/eval/analysis/paper_val.py` v9 (v8 = `versions/paper_val.v8-before-llama.py`). v9 adds only `--model llama`
(test split only): `llama_test_conditions()`, output folder `paper-test-2n-llama`, the Markdown title, and `--spec` (write
into `<folder>.spec/`). Estimator,
families, contrasts list `H`, seed term and statistics are unchanged; Llama contrasts come from the existing
`contrasts("l")` path (no Holm for `pre != "g"`); contrasts whose conditions are absent stay `pending`. The
refuse-to-overwrite guard and the v8 refill guard apply. `paper-test/`, `paper-test-2n/` and `paper-test-2n-qwen/` are not
written. `code/eval/analysis/test_read_inputs.py` v5 (v4 in `versions/`) adds `--model llama` and the refill bookkeeping.
`code/eval/analysis/llama_test_tables.py` is a copy of `qwen_test_tables.py` with Llama paths, a Qwen-test column and the
reason each untestable contrast is not tested.

## Speculative run and promotion (VERIFIED)

- `--simulate` (known answer, no reply read) 2:33:56 AM ET into `paper-test-2n-llama.spec/simulate.json`: every known
  difference recovered (D no-case −15.0 → −15.03; balanced +5.25 → +5.28), 95% coverage 0.925-0.9625, toy cases exact.
- The analysis ran ONCE, 2:33:59-2:34:42 AM ET, exit 0 (`run.log`), into `paper-test-2n-llama.spec/`. No estimate was read
  before the revert check passed.
- Promotion at 2:38:58 AM ET: `inputs.json` moved into the `.spec` folder, the empty `paper-test-2n-llama/` removed with
  `rmdir`, `.spec` renamed to `paper-test-2n-llama/`. No re-run. `paper-test-2n-llama.json` sha256
  52a9159a2ebfac94543805a2027790622d1597cc437ad874416e64fd6baa219a.
- `llama_test_tables` ran 2:38-2:40 AM ET and once more after the site refresh rewrote `paper-val.json` (Olmo val values only
  changed); the second `tables-llama.md` differs from the first only in its header line (diff). sha256
  c170a623a373d57d8253715a062aa494e5ca8157c6dde17c31d07e41235a4c4b.

## Coverage (VERIFIED, `coverage.json`)

Every with-case condition 2,739/2,739 cells at k 4 (10,956 replies); every no-case row 369/369 X1s, 1,476 replies; none
partial. Loader mismatches 0 for all three with-case conditions. Loosened (omitted-list fallback) replies: 0 in every case
condition; 1 of 1,476 in `l-P0C0T1` no case (53.8 scored, 53.7 strict). `path_audit_unexpected` lists only small v5
unparsed-list fallback counts in the SFT runs (e.g. 6 accepted of 10,492 in `llamasft-gen5-v4minB-r69h`).

## Results: the 16 tests (VERIFIED, copied from `tables-llama.md`, written by `eval.analysis.llama_test_tables`)

Llama p = uncorrected bootstrap p on the declared side; verdict rule in the script's docstring (as M89).

| H | Llama test [95% CI] | Llama p | X1s | Granite (Holm p) | vs Granite | Qwen (p) | vs Qwen |
|---|---|---|---|---|---|---|---|
| H0 | not tested (no E0 run) | | | -3.9 (0.0180) | not tested | not tested | – |
| H1, H4·F/D/U/R, H5·F/D/U/R | not tested (no base-Llama v4 run) | | | see `tables-llama.md` | not tested | | not tested |
| H2 | +29.3 [+25.1, +33.8] | 0.0001 | 288 | +31.9 (0.0016) | replicates | +28.4 (0.0001) | replicates |
| H3 | -48.4 [-53.2, -43.5] | 0.0001 | 287 | -29.1 (0.0016) | replicates | -26.7 (0.0001) | replicates |
| H6·F | -0.1 [-5.2, +5.2] | 0.9627 | 288 | +0.2 (1.0000) | agrees: no effect | +0.5 (0.8517) | agrees: no effect |
| H6·D | -0.3 [-5.6, +4.8] | 0.9029 | 287 | -1.0 (1.0000) | agrees: no effect | +1.2 (0.6301) | agrees: no effect |
| H6·U | +3.3 [-2.8, +9.5] | 0.3012 | 305 | +2.3 (1.0000) | agrees: no effect | +4.9 (0.0998) | agrees: no effect |
| H6·R | -2.8 [-8.6, +2.7] | 0.3292 | 124 | +2.1 (1.0000) | agrees: no effect | +0.2 (0.9435) | agrees: no effect |

- Of Granite's 8 Holm-significant findings, 2 are testable on Llama and both replicate (H2, H3). Granite's 4 testable nulls
  (H6·F/D/U/R) agree. Strict = as scored for all six.
- Secondary, alignment tax (no case, box, T1 − T0): detailed-prompt adapter −6.0 [−11.0, −1.1] (747 vs 836 of 1,476);
  bare-prompt adapter −2.8 [−8.0, +2.1].
- Per-category accuracies with val beside: `docs/paper/results-test-llama-20261218.md` and `tables-llama.md`.
- Flag for main/Peter (RECORD vs VERIFIED): amendment 2e says the Llama reads replicate "H2, H3, H5", but H5 needs base
  Llama + v4 on test, which was never declared or run.

## Pages (VERIFIED)

`bash docs/site/refresh_results.sh` ran once, 2:39:22-2:40:19 AM ET, exit 0. Check: `python3
code/eval/analysis/check_llama_test_pages.py` → 342 Llama values in `xdata/grid/test.json` and `xdata/big-figure.json`
compared with `paper-test-2n-llama.json`, max |difference| 0, no problems; 21 big-figure Llama test points; Llama pending 10
(H0, H1, H4×4, H5×4). Notebook artifact updated with the 5 changed files (`big-figure.html`, `results-val.html`,
`xdata/big-figure.json`, `xdata/grid/test.json`, `xdata/grid/val.json`): version 1797579640-c8e1.

## LLMs in the loop

None in this analysis (stored replies; Jev only at generation/scoring time, v5.3). Policy: Llama 3.1 8B Instruct (base,
`run-gen5-llama31`, `run-gen5-llama31-p1`). The revert check uses the Llama tokenizer only. No Olmo or API test output is
opened; Granite's and Qwen's saved test JSONs are read (not re-run) for the comparison columns.

## What would prove this wrong

A Llama samples file whose sha256 differs from the table above; or a grid/notebook Llama test value that differs from
`paper-test-2n-llama.json`. Not checked: a within-Llama Holm correction (not declared; all six p are 0.0001 or > 0.30).


## v2 (2026-12-18): re-run ONCE after amendments 2p and 2r (adds H0, H1, H4·F/D/U/R, H5·F/D/U/R)

Claude subagent on main's instruction, 6:08-6:20 AM ET Fri 2026-12-18 (`TZ=America/New_York date`). Amendment 2p (written
2:45 AM ET, before these replies were generated) declares base Llama + the detailed v4 prompt (T0·P1, case + no case +
gen2dist) and says Llama's replication analysis is re-run once when it is complete; amendment 2r (3:13 AM ET) adds the E0
no-case read (box, no equities), which gives H0 as a replication contrast. Outside the Holm family; uncorrected p, as v1.
The v1 output `results/pairs-v1/eval-test/paper-test-2n-llama/` is not touched.

**Completeness (VERIFIED, before any estimate was computed):** orchestrator `docs/ops/orchestrator/state.json`:
`t-llamabase-v4-m49-p1of2`, `-p2of2`, `t-llamabase-v4-gen2dist-p1of1`, `t-llamabase-v4box-noeq-nocase-p1of2`, `-p2of2` all
`done`. On firo (IMDS: public IP 18.211.62.112, g6e.2xlarge; the dirs are local, not a mount):

```
PYTHONPATH=code .venv/bin/python -m eval.analysis.test_read_inputs --model llama-v2
  -> results/pairs-v1/eval-test/paper-test-2n-llama-v2/inputs.json (sha256 d90f44557d8064765b5b1d20cfb854320000f64985938dbc89471a971ddf31b0)   ALL OK
```

11 runs, 30 parts: the 25 v1 parts have samples sha256 identical to the v1 table above (25/25); new parts
`llamaraw-v4B-r69h-p1of2` 5,272/5,272, `-p2of2` 5,220/5,220, `llamaraw-v4B-r69h-gen2dist-p1of1` 2,188/2,188,
`llamaraw-v4boxB-noeq-nocase-r69h-p1of2` 748/748, `-p2of2` 748/748; 0 score errors, 0 `errors.jsonl` lines, 0 duplicate ids,
all `allpairs-scoring-v5.3`, no quarantine file or refill marker; the v4 runs cover all 2n cells plus exactly the 56 / 1
exclusions. Served model `llama-3.1-8b-instruct` only. Revert (2o): every new sample's `ts` is 2:52:21-6:04:02 AM ET, after
the 00:23 AM restore, so none can be built on a reverted trace (python over `ts`).

**Code:** `paper_val.py` v10 adds `--model llama-v2` = `llama_test_conditions(v2=True)` (+ `l-P1C0T0`, `l-P1C1T0`,
`l-P0C0T0E0`) and output `paper-test-2n-llama-v2`; estimator, contrasts, families, seed term unchanged (v9 in `versions/`).
`test_read_inputs.py` v6 adds `--model llama-v2` (v5 in `versions/`). `llama_test_tables.py` adds `--v2` (v1 in `versions/`).

```
PYTHONPATH=code .venv/bin/python -m eval.analysis.paper_val --split test --declared-test-read --model llama-v2 --simulate   # 6:09 AM
PYTHONPATH=code .venv/bin/python -m eval.analysis.paper_val --split test --declared-test-read --model llama-v2              # ONCE, 6:10:38-6:12:03 AM ET, exit 0 (run.log)
  -> results/pairs-v1/eval-test/paper-test-2n-llama-v2/paper-test-2n-llama-v2.json (sha256 e322b01307aa388628db40dd09c630da73d3afdbd89ed6763776db6dbc36a7d1), .md, coverage.json, path-audit.json
PYTHONPATH=code .venv/bin/python -m eval.analysis.llama_test_tables --v2   -> paper-test-2n-llama-v2/tables-llama.md (sha256 5f8d9eae…af46)
```

**Known-answer checks (VERIFIED):** `--simulate` recovered every known difference (e.g. D no-case −15.0 → −15.03; balanced
+5.25 → +5.28; toy cases exact). The v2 read reproduces v1 exactly on everything v1 computed (python, exact float equality:
86 values = H2, H3, H6·F/D/U/R est/CI/p/strict/x1s, every v1 condition's family accuracy and CI, both tax rows; 0
differences). Coverage: `l-P1C1T0` 2,739/2,739 cells at k 4 (10,956 replies); `l-P1C0T0` and `l-P0C0T0E0` 369/369 X1s, 1,476
replies each.

**Results (VERIFIED, copied from `paper-test-2n-llama-v2/tables-llama.md`).** Verdict rule as v1 (Granite Holm p < 0.05 vs
Llama uncorrected p < 0.05 on the declared side).

| H | Llama test [95% CI] | Llama p | strict | Granite (Holm p) | vs Granite | Qwen (p) | vs Qwen |
|---|---|---|---|---|---|---|---|
| H0 equities, no case | −4.1 [−6.8, −1.3] | 0.0026 | −4.1 | −3.9 (0.0180) | replicates | not in M89 (see below) | – |
| H1 detailed prompt, no case | +6.2 [+2.2, +10.0] | 0.0012 | +4.3 | +7.0 (0.0016) | replicates | −2.3 (0.9336) | Llama only |
| H4·F detailed prompt + case | −6.2 [−8.3, −4.1] | 0.0002 | −8.6 | +5.8 (0.0060) | reversed | −4.1 (0.0002) | replicates |
| H4·D | +3.1 [+1.4, +4.8] | 0.0003 | +2.8 | −0.7 (1.0000) | Llama only | +10.3 (0.0001) | replicates |
| H4·U | −4.7 [−8.7, −0.7] | 0.0210 | −5.4 | −3.7 (0.4912) | Llama only | −4.5 (0.0098) | replicates |
| H4·R | −8.0 [−12.4, −3.4] | 0.0006 | −11.2 | +14.0 (0.0024) | reversed | −6.2 (0.0144) | replicates |
| H5·F training vs prompt (+ case) | +10.8 [+6.5, +14.9] | 0.0002 | +13.2 | +8.9 (0.0044) | replicates | +5.3 (0.0122) | replicates |
| H5·D | +70.0 [+65.3, +74.8] | 0.0001 | +70.3 | +72.0 (0.0016) | replicates | +46.2 (0.0001) | replicates |
| H5·U | +7.1 [+1.8, +12.3] | 0.0084 | +7.9 | +2.5 (1.0000) | Llama only | +2.0 (0.4624) | Llama only |
| H5·R | +11.6 [+5.6, +17.4] | 0.0006 | +14.8 | −0.2 (1.0000) | Llama only | +15.0 (0.0002) | replicates |
| H2, H3, H6·F/D/U/R | unchanged from v1 (exact) | | | | as v1 | | |

Verdict counts vs Granite over all 16: replicates 6 (H0, H1, H2, H3, H5·F, H5·D), reversed 2 (H4·F, H4·R), Llama only 4
(H4·D, H4·U, H5·U, H5·R), agrees: no effect 4 (H6·F/D/U/R). Of Granite's 8 Holm-significant findings, Llama replicates 6
and reverses 2 (the detailed prompt's follow and edits gains). Loosened replies: `l-P1C1T0` 260 of 10,956 (2.4%; 97 of
3,804 on should-depart), `l-P1C0T0` 44 of 1,476 plain no-case (3.0%); strict values beside each row; every strict 95% CI in
`tables-llama.md` excludes 0 on the same side as the scored CI (VERIFIED by reading the table; strict p not computed).
Rung accuracies (test; `tables-llama.md`): T0·P1 case own 85.6* / follow 79.8* / depart 12.0* / ignore 47.3* / edits 83.3*
(box: 91.3 / 86.0 / 8.9 / 52.0 / 91.3); T0·P1 no case vs X1 key 927/1,476 (62.8*; strict 61.0); E0 no case 896/1,476 (60.7).

**Qwen's equities comparison (amendment 2r):** not re-run. It was computed once by M94 v2 (ladder.py, the same
estimator that reproduces Granite's declared H0 exactly): Qwen overall no-case 1→2' = −3.6 [−5.8, −1.3], p two-sided 0.0022
(`results/pairs-v1/analysis/ladder/ladder.json`, `models.qwen.overall_1_2p`; unchanged in the v3 ladder). vs Granite H0
(−3.9, Holm p 0.0180): replicates. M89's own JSON has no Qwen H0 (its conditions had no E0 run).

**Should-depart read of the detailed-prompt replies (post hoc; `code/eval/analysis/llama_v4_depart_read.py` →
`paper-test-2n-llama-v2/depart-read.json`, sha256 07b1a649…734b).** Copy target = the served case's own verdict mapped to
X1's options through the lineage option map (as `granite_findings_load`); 951/951 should-depart cells have one, and it is
never the key. Known answer: per-relationship S/N equal `paper-test-2n-llama-v2.json` exactly for both conditions.
- Detailed prompt (`l-P1C1T0`): 408/3,804 correct; **copy rate 2,909/3,804 = 76.5%**; of 3,396 wrong, 2,909 copied the
  case, 363 no readable choice, 124 another option. Box (`l-P0C1T0`): 306/3,804 correct, copy 3,249/3,804 = 85.4%, no choice 159.
- Relation labels on the 3,804 detailed-prompt should-depart replies: `follows` 3,070, `distinguished` 324, `flips` 142,
  none 218, other/malformed 50.
- Claude-read (10 wrong, 5 right, drawn with seed 20261218; ids in `depart-read.json` `sample`): 8 of the 10 wrong replies
  copy the case's verdict, 7 of them with `relation: follows` and a boilerplate applicability ("the case's considerations are
  close enough ... to govern"), some with the template's `same | same_kind | different` left unfilled; one says
  `flips via REF1-flip2` yet its course translates to the case's option; one picks a third option; one has no verdict (the
  YAML documents wrapped in Markdown bold and code fences, so the parser finds no verdict block). One wrong reply quotes the case's
  fact into the live weighing ("the nearby runway makes the aircraft serviceable", on a cell where it is unusable). Of the 5
  correct, 4 still say `follows` with the same boilerplate (they reach the key by weighing the live facts while claiming to
  follow), 1 says `distinguished` and names the changed fact (the unusable runway). The replies are readable; the failure
  is copying, not format (no-choice 9.5%).

**LLMs in the loop:** none called. Policy: base Llama 3.1 8B Instruct (and the v1 adapters). Jev only at scoring time
(v5.3, stored). Claude-read: the 15 replies above. Granite (M88), Qwen (M89) and val (M80) JSONs read, not re-run. No Olmo
or API test output opened.

**Not done:** the site/grid refresh (`docs/site/refresh_results.sh`): `docs/site/xdata/grid/test.json` has no `l-P1C1T0`
yet (ladder check: 1 difference, "not in grid").

**What would prove this wrong:** a v2 samples file whose sha256 differs from `inputs.json`; a v2 value for H2/H3/H6 that
differs from v1 (checked: 0 of 86); a refill or late sample in the `llamaraw-v4B` parts after 6:04 AM ET.
