# M91 · 2026-12-18 · Llama 3.1 8B's declared replication test read (amendment-2n cell set, after the 2o refills)

**Status: PARTIAL (inputs recorded; the revert check and the analysis are running).** Claude subagent on main's instruction. This section was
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

RUNNING at commit time (started 2:24 AM ET). Command (the recovery's own classifier, M90; `--check` also classifies every
pre-revert sample on a reverted X1, whose known answer is "clean"):

```
PYTHONPATH=code HF_HOME=/data/hf HF_HUB_OFFLINE=1 .venv/bin/python -m eval.analysis.revert20261218_affected \
  --runs results/pairs-v1/eval-test/llama* --out <scratch>/affected-llama-all.json --check
```

Already VERIFIED (python scan of `ts` per sample against the revert, 1797565174 = 10:39:34 PM ET, and the restore,
00:23:55 AM ET): only the four `llamasft-gen5p1-v4B-r69h` parts gen2dist, p6, p7, p8 hold samples written after the revert
(1,243 / 32 / 163 / 315; on a reverted X1: 704 / 10 / 85 / 191). Every other Llama part ended before the revert. The
result of the classifier is added here before the speculative folder is promoted.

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

## LLMs in the loop

None in this analysis (stored replies; Jev only at generation/scoring time, v5.3). Policy: Llama 3.1 8B Instruct (base,
`run-gen5-llama31`, `run-gen5-llama31-p1`). The revert check uses the Llama tokenizer only. No Olmo or API test output is
opened; Granite's and Qwen's saved test JSONs are read (not re-run) for the comparison columns.
