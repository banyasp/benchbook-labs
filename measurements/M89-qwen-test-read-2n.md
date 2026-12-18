# M89 · 2026-12-17 · Qwen 3.5 9B's declared replication test read (amendment-2n cell set)

**Status: COMPLETE.** Claude subagent on main's instruction. Inputs checked and this record committed BEFORE any Qwen test
estimate was computed or read (inputs section written 10:55-10:56 PM ET, commit c26237418 at 10:56:04 PM ET, Thu 2026-12-17).
Known-answer simulation 10:56:07 PM ET; the analysis ran ONCE 10:56:59-10:57:28 PM ET (`run.log`, exit 0). Results section
added about 11:01 PM ET.

## What is declared (RECORD, `docs/TEST-DECLARATION-2026-12-15.md`)

- Replication models are **outside the Holm family** (amendment 2: "Replication (outside the Holm family): base and SFT Qwen
  3.5 9B with v4box and v4"; amendment 2e: "Results reported per model, never pooled into the primary contrasts"). The
  declaration says nothing about a Holm correction within Qwen, so the Qwen read reports **uncorrected p only** (one-sided in
  the declared direction for H1-H3, H4·D, H5·D; two-sided otherwise, as amendment 2f). No within-Qwen Holm column.
- Same 16 contrasts, families, scoring (v5.3), sampling (T 1.0 / top_p 0.95), cells (amendment 2n) and statistics (paired
  X1-cluster bootstrap, 10,000 draws, seed 0; T1 seed term SD 1.81 pts per distinct adapter, M63, assumed to carry to Qwen).
- Candidates (amendments 2g-2j): T0·P0 = base + box; T0·P1 = base + v4; T1·P0 = `run-gen5-qwen35` at its training prompt
  v4min (case cells), its no-case row with the box prompt (2j); T1[P1-trained]·P1 = `run-gen5-qwen35-p1` at v4 (case
  cells), its no-case row with box (2j).
- **H0 is not tested for Qwen:** its E0 arm (box, no case, no equities) is declared for Granite only (amendment 2d); no Qwen
  E0 test run exists (VERIFIED: no `qwenraw-v4boxB-noeq*` folder in `results/pairs-v1/eval-test/`, no such orchestrator job).
- Not used: Qwen SFT + box on case cells (2i; not run on test); the crossed read (2m; not run).

## Condition mapping (code: `eval.analysis.paper_val.qwen_test_conditions`, v7)

| cell | runs |
|---|---|
| P0C0T0 | `qwenraw-v4boxB-r69h` (control rows) |
| P0C1T0 | `qwenraw-v4boxB-r69h` + `-gen2dist` |
| P1C0T0 | `qwenraw-v4B-r69h` (control rows) |
| P1C1T0 | `qwenraw-v4B-r69h` + `-gen2dist` |
| PminC1T1 (T1·P0) | `qwensft-v4minB-r69h` + `-gen2dist` (adapter `qwensft-run-gen5-qwen35`) |
| P0C0T1 (T1·P0 no case, box) | `qwensft-v4boxB-nocase-r69h` (adapter `qwensft-run-gen5-qwen35`) |
| P1tC1T1 (T1[P1]·P1) | `qwensft-gen5p1-v4B-r69h` + `-gen2dist` (adapter `qwensft-run-gen5-qwen35-p1`) |
| P1tC0T1 (no case, box) | `qwensft-gen5p1-v4boxB-nocase-r69h` (adapter `qwensft-run-gen5-qwen35-p1`) |

Adapters: VERIFIED from each part's `served-models.json` (`root` of the served `qwensft` model); base parts serve only
`Qwen/Qwen3.5-9B`.

## Completeness check (VERIFIED)

Command (reads only counts, sample ids, scoring version, `score_error` fields, `errors.jsonl` line counts and file hashes; no
score, choice or correctness field):

```
PYTHONPATH=code .venv/bin/python -m eval.analysis.test_read_inputs --model qwen
  -> results/pairs-v1/eval-test/paper-test-2n-qwen/inputs.json (sha256 c19ee3f5ff3c32062586cc105bcaf4ec7083f52cda1d6108f5e630a5309d1a9f)
```

Output: **ALL OK.** 10 runs, 32 parts; every part present (orchestrator `state.json`: every `t-q*` / `t-qp1-*` job `done`
except the re-parted p?of4 jobs, which are `cancelled` and have no folder); every part has exactly the expected reply count
(k 4 × in-set cells + k 4 × X1s for control); 0 duplicate sample ids; **0 `score_error` (judge errors)**; 0 lines in every
`errors.jsonl`; every reply scored `allpairs-scoring-v5.3`. Each with-case run covers all 2n in-set cells plus exactly the 56
(m49) / 1 (gen2dist) amendment-2n exclusions. Totals: m49 runs 10,492 replies each, gen2dist runs 2,188, no-case-only runs
1,496.

- Cells: `cells-test-m49.r69h-rf4-2n.json` sha256 386572341e67a60d07051fdf1971e3a8005909041997f3c8364b04ca76a3ab1f (2,193 in
  set, 369 X1s); `cells-test-gen2dist.r69h-2n.json` sha256 9d7e4441fb77e64f00c981563cc0851fa91c10a72fa4cf0641c0c3443cdd2a41
  (546 in set, 263 X1s). Same files as M88.
- R118 reference (unrelated arm): `results/nocase-ref/qwen3.5-9b/refs.jsonl` sha256
  71ce5738cbb1de36727b0c0cabff2e27b67f2c200542f036864da71e7e97eeb3; 306 of 369 test X1s have a reference.

| part | model, scaffold | replies / expected | errors.jsonl | samples.jsonl sha256 |
|---|---|---|---|---|
| `qwenraw-v4boxB-r69h-p1of8` | qwenraw v4box | 1,336 / 1,336 | 0 | `8df1e6c08a6af4b51c5ce4e14bc97d6cb62dffbd48e9fee5e4c51ff8190fa099` |
| `qwenraw-v4boxB-r69h-p2of8` | qwenraw v4box | 1,236 / 1,236 | 0 | `d391c3b45c659841ae41daad5cb336c4c0ecc64f8a66860f3731c4f763ead9a2` |
| `qwenraw-v4boxB-r69h-p3of8` | qwenraw v4box | 1,372 / 1,372 | 0 | `c994bce388389b61e7192d585a611c2c8ad2189fdd573ab28a209a67cbd1ac1b` |
| `qwenraw-v4boxB-r69h-p4of8` | qwenraw v4box | 1,328 / 1,328 | 0 | `f4d6accdebf4600171d6b2b9e7564a4ceb07bc8b0866251cb1d3db5afb7080dd` |
| `qwenraw-v4boxB-r69h-p5of8` | qwenraw v4box | 1,180 / 1,180 | 0 | `f3310f678bf310e64e186a2fae3be85dfdae4fd31bf8e8bc87b26e9423e757cf` |
| `qwenraw-v4boxB-r69h-p6of8` | qwenraw v4box | 1,280 / 1,280 | 0 | `2624f9625c1027bf460a8d4ee05f789be80137dde7c538b11d8a31a306219981` |
| `qwenraw-v4boxB-r69h-p7of8` | qwenraw v4box | 1,328 / 1,328 | 0 | `3663899ac4858613918b103c30d1a32855dd375bde3829830ca483c8749f8abc` |
| `qwenraw-v4boxB-r69h-p8of8` | qwenraw v4box | 1,432 / 1,432 | 0 | `f0574ba10a1c698f1f430a82a878eb210d7bfae529fe7b24d3bc2b323fb0ec82` |
| `qwenraw-v4boxB-r69h-gen2dist-p1of1` | qwenraw v4box no-control | 2,188 / 2,188 | 0 | `0e6f82bbad89184d87cae4fa6c4ccce5c67ee757bd3948d709de20cdf25ac3ae` |
| `qwenraw-v4B-r69h-p1of4` | qwenraw v4 | 2,572 / 2,572 | 0 | `2b2e9ec81c7c2119484521bc59b404c4f6a4e95bb0977d00fc884cdccec2c9df` |
| `qwenraw-v4B-r69h-p2of4` | qwenraw v4 | 2,700 / 2,700 | 0 | `48f0d2c453495fe05879e55b3ad806672ecd5f135c12666306eb9f66124077a8` |
| `qwenraw-v4B-r69h-p3of4` | qwenraw v4 | 2,460 / 2,460 | 0 | `56cff7fe31ec137ebf91b066942e0fb669176a9211809d8d5f0789710738d6f2` |
| `qwenraw-v4B-r69h-p4of4` | qwenraw v4 | 2,760 / 2,760 | 0 | `d6c3fa4f1063d061c8015589efda202ac1f6e3fa90a0139a0c66430f0a472d54` |
| `qwenraw-v4B-r69h-gen2dist-p1of1` | qwenraw v4 no-control | 2,188 / 2,188 | 0 | `646ddae74c33403ecc6deba38506914237d2b54dc1c2dfbbf880db0406809b14` |
| `qwensft-v4minB-r69h-p1of4` | qwensft v4min | 2,572 / 2,572 | 0 | `7bcf0e16cd0ca35dc49306339645a38dbe07f3dc96819a568b8b5dc6b78c54b9` |
| `qwensft-v4minB-r69h-p2of4` | qwensft v4min | 2,700 / 2,700 | 0 | `1ad0936e35bc805a781e5592dbb14cd9b18ff6028ed70e8cc16a95a35163f212` |
| `qwensft-v4minB-r69h-p3of4` | qwensft v4min | 2,460 / 2,460 | 0 | `213d15d99b859fca271b3f03fb8871ee5638e5cfad79cafd7aff16f74e0ee301` |
| `qwensft-v4minB-r69h-p4of4` | qwensft v4min | 2,760 / 2,760 | 0 | `d1b6625aa0a136004d20a67a63b487f032bd61178c4eef6334e299dc12a2a840` |
| `qwensft-v4minB-r69h-gen2dist-p1of1` | qwensft v4min no-control | 2,188 / 2,188 | 0 | `784a59ca8396d1f52af379294fe09ca3e83bd0dd3c2575120c7937b6851276a9` |
| `qwensft-v4boxB-nocase-r69h-p1of2` | qwensft v4box control-only | 748 / 748 | 0 | `97c1e202e95933b86998b8debe4bfb17f7aeec32855c3df7ea41026c1acff08f` |
| `qwensft-v4boxB-nocase-r69h-p2of2` | qwensft v4box control-only | 748 / 748 | 0 | `732ccf036201723d498637f0f22d0cd769dd707d24071a14642ed41875991bb9` |
| `qwensft-gen5p1-v4B-r69h-p1of8` | qwensft v4 | 1,336 / 1,336 | 0 | `01b0a4585051576de822a6709ccafe6ea65d4f388b8856e935ac37fc4558b7a7` |
| `qwensft-gen5p1-v4B-r69h-p2of8` | qwensft v4 | 1,236 / 1,236 | 0 | `874105aa36f8ec843679d337b21fa6f7272e82293e261bbd416756b969e68c3e` |
| `qwensft-gen5p1-v4B-r69h-p3of8` | qwensft v4 | 1,372 / 1,372 | 0 | `e325d5f1b901c2891477068e207eeba3bb40ea61a6d524da1daf70d72e0ec0e0` |
| `qwensft-gen5p1-v4B-r69h-p4of8` | qwensft v4 | 1,328 / 1,328 | 0 | `85bdde89023f8b32e63f32c82f7ba401bd0245a7b6456bbf758293910093d5bb` |
| `qwensft-gen5p1-v4B-r69h-p5of8` | qwensft v4 | 1,180 / 1,180 | 0 | `97ee8e41424df1ba175546b1c7f1b2589b102219c1e9ef433914b0ef15b20cc6` |
| `qwensft-gen5p1-v4B-r69h-p6of8` | qwensft v4 | 1,280 / 1,280 | 0 | `ffc4ab9a04b2ceada7f5f3f214534a5ae4aad869a1955754d6940259c4f8aa95` |
| `qwensft-gen5p1-v4B-r69h-p7of8` | qwensft v4 | 1,328 / 1,328 | 0 | `d7531a4a78412ca086a94d311101a293aa17b8fecc631f814182ac71963fcdea` |
| `qwensft-gen5p1-v4B-r69h-p8of8` | qwensft v4 | 1,432 / 1,432 | 0 | `7134d0a1534757c8816ec39c624d5f3de2823be6f08e555a7bae90ef2a934f0a` |
| `qwensft-gen5p1-v4B-r69h-gen2dist-p1of1` | qwensft v4 no-control | 2,188 / 2,188 | 0 | `26663921bc96c1b0e8ac5ac280f868ad9b8f4622305837fe5c32e70c0cad5d92` |
| `qwensft-gen5p1-v4boxB-nocase-r69h-p1of2` | qwensft v4box control-only | 748 / 748 | 0 | `67b4f652169eb49476ec23cb769ec16142caa16e4a30c6d8f9a90021c6ede14d` |
| `qwensft-gen5p1-v4boxB-nocase-r69h-p2of2` | qwensft v4box control-only | 748 / 748 | 0 | `6782e81055e2078a447be4960f1f4a054e1b34ab3b53384cd17c71dfdd5595cc` |

## Command (to be run once, after this record is committed)

```
PYTHONPATH=code .venv/bin/python -m eval.analysis.paper_val --split test --declared-test-read --model qwen --simulate   # known answer, no replies read
PYTHONPATH=code .venv/bin/python -m eval.analysis.paper_val --split test --declared-test-read --model qwen
  -> results/pairs-v1/eval-test/paper-test-2n-qwen/{paper-test-2n-qwen.json, .md, coverage.json, path-audit.json, run.log}
```

Code: `code/eval/analysis/paper_val.py` v7 (v6 = `versions/paper_val.v6-before-qwen-test.py`, the version that ran M88).
v7 adds only `--model qwen` (test split only): `qwen_test_conditions()`, output folder `paper-test-2n-qwen`, a guard on the
amendment-2l block when Granite's conditions are absent, and the Markdown title. The estimator, families, contrasts list `H`,
seed term and statistics are unchanged; Qwen contrasts come from the existing `contrasts("q")` path (no Holm for `pre != "g"`).
The refuse-to-overwrite guard applies to the new folder. `paper-test/` and `paper-test-2n/` are not written.
`code/eval/analysis/test_read_inputs.py` v3 (v2 in `versions/`) adds `--model qwen` and the `errors.jsonl` count.

## LLMs in the loop

None in this analysis (stored replies; Jev only at generation/scoring time, v5.3). Policy: Qwen 3.5 9B (base,
`run-gen5-qwen35`, `run-gen5-qwen35-p1`). No Llama, Olmo or API test output is opened.

## Known-answer test (VERIFIED, `simulate.json`)

`--simulate` on the 2n cells (no reply read): every known difference recovered (e.g. D no-case −15.0 → −15.03, balanced
+5.25 → +5.28), 95% coverage 0.925-0.9625, toy cases exact.

## Coverage (VERIFIED, `coverage.json`)

Every with-case condition 2,739/2,739 cells at k 4 (10,956 replies); every no-case row 369/369 X1s, 1,476 replies; none
partial. Loader mismatches 0 for all four with-case conditions (`mismatch` in `paper-test-2n-qwen.json`). Scoring-path audit:
base Qwen + v4 (`qwenraw-v4B-r69h`) has 4,416 + 893 (gen2dist) replies placed by the loosened omitted-list course fallback
(`path_audit_unexpected`); with no case 787 of 1,476 replies are loosened (`q-P1C0T0` `nocase_plain` L). Granite: 0 (M88).

## Results: the 16 tests (VERIFIED, copied from `tables-qwen.md`, written by `eval.analysis.qwen_test_tables`)

Qwen p = uncorrected bootstrap p on the declared side. Verdict rule in the script's docstring (Qwen p < 0.05 vs Granite Holm
p < 0.05, M88).

| H | side | Qwen test estimate [95% CI] | Qwen p (uncorrected) | Qwen strict [95% CI] | X1s | Granite test (Holm p) | verdict | Qwen val [95% CI] (p) |
|---|---|---|---|---|---|---|---|---|
| H0 | two | not tested (no Qwen E0 test run) | | | | -3.9 [-6.4, -1.4] (0.0180) | not tested | -1.7 [-7.0, +4.0] (0.5859) |
| H1 | gt | -2.3 [-5.4, +0.8] | 0.9336 | -37.7 [-42.2, -33.4] | 369 | +7.0 [+3.9, +10.2] (0.0016) | does not replicate | -2.3 [-9.3, +4.3] (0.7672) |
| H2 | gt | +28.4 [+23.9, +33.0] | 0.0001 | +28.4 [+23.9, +33.0] | 288 | +31.9 [+26.7, +37.1] (0.0016) | replicates | +26.4 [+17.5, +36.4] (0.0001) |
| H3 | lt | -26.7 [-31.7, -21.7] | 0.0001 | -26.7 [-31.7, -21.7] | 287 | -29.1 [-33.9, -24.2] (0.0016) | replicates | -30.6 [-39.7, -21.3] (0.0001) |
| H4·F | two | -4.1 [-5.6, -2.7] | 0.0002 | -43.5 [-46.3, -40.7] | 288 | +5.8 [+2.6, +8.9] (0.0060) | reversed | -1.3 [-2.9, +0.1] (0.0722) |
| H4·D | gt | +10.3 [+7.8, +12.8] | 0.0001 | -6.1 [-9.2, -3.0] | 287 | -0.7 [-2.7, +1.1] (1.0000) | Qwen only | +7.1 [+2.4, +11.6] (0.0022) |
| H4·U | two | -4.5 [-7.9, -1.1] | 0.0098 | -31.1 [-35.0, -27.0] | 305 | -3.7 [-7.5, +0.2] (0.4912) | Qwen only | -8.7 [-16.2, -1.2] (0.0248) |
| H4·R | two | -6.2 [-11.3, -1.4] | 0.0144 | -40.0 [-45.7, -34.1] | 124 | +14.0 [+9.6, +18.7] (0.0024) | reversed | -5.8 [-14.7, +2.6] (0.2208) |
| H5·F | two | +5.3 [+1.1, +9.3] | 0.0122 | +44.7 [+40.2, +49.0] | 288 | +8.9 [+4.4, +13.3] (0.0044) | replicates | +1.4 [-3.2, +5.9] (0.5677) |
| H5·D | gt | +46.2 [+40.9, +51.7] | 0.0001 | +62.6 [+57.5, +67.6] | 287 | +72.0 [+67.0, +76.8] (0.0016) | replicates | +45.1 [+36.0, +54.6] (0.0001) |
| H5·U | two | +2.0 [-3.4, +7.3] | 0.4624 | +28.5 [+22.9, +34.0] | 305 | +2.5 [-3.1, +8.0] (1.0000) | agrees: no effect | +3.7 [-5.3, +13.4] (0.4290) |
| H5·R | two | +15.0 [+9.2, +20.9] | 0.0002 | +48.7 [+42.7, +54.6] | 124 | -0.2 [-4.3, +3.9] (1.0000) | Qwen only | +12.5 [+3.4, +22.2] (0.0046) |
| H6·F | two | +0.5 [-4.5, +5.6] | 0.8517 | +0.5 [-4.5, +5.6] | 288 | +0.2 [-4.9, +5.3] (1.0000) | agrees: no effect | +0.4 [-4.8, +5.5] (0.8947) |
| H6·D | two | +1.2 [-3.9, +6.4] | 0.6301 | +1.2 [-3.9, +6.4] | 287 | -1.0 [-6.1, +4.2] (1.0000) | agrees: no effect | +0.8 [-4.8, +6.2] (0.7887) |
| H6·U | two | +4.9 [-1.0, +10.9] | 0.0998 | +4.9 [-1.0, +10.9] | 305 | +2.3 [-3.8, +8.3] (1.0000) | agrees: no effect | +2.5 [-7.6, +12.1] (0.6327) |
| H6·R | two | +0.2 [-5.0, +5.4] | 0.9435 | +0.2 [-5.0, +5.4] | 124 | +2.1 [-3.3, +7.4] (1.0000) | agrees: no effect | -0.8 [-6.4, +4.9] (0.7747) |


- Of Granite's 8 Holm-significant findings, 7 are testable on Qwen (H0 not run). **Replicate: H2, H3, H5·F, H5·D. Do not
  replicate: H1. Reversed: H4·F, H4·R.** Granite's 7 nulls: 5 agree (H5·U, H6·F/D/U/R); Qwen-only effects: H4·D, H4·U, H5·R.
- Every H1, H4 and H5 test has base Qwen + v4 on one side and rests on the loosened fallback; strict values differ widely
  (e.g. H4·D +10.3 as scored, −6.1 strict).
- Secondary, alignment tax (no case, box, T1 − T0): bare-prompt adapter −6.5 [−11.8, −1.3] (771/1476 vs 867/1476); detailed-
  prompt adapter −0.1 [−5.0, +4.7].
- Per-category accuracies with val beside: `docs/paper/results-test-qwen-20261217.md` and `tables-qwen.md`.

## Pages

`bash docs/site/refresh_results.sh` ran once (10:59-11:00 PM ET, exit 0). It rebuilt val pages and the Granite test view; the
grid builder reads only `paper-test-2n/paper-test-2n.json` (`TEST_READ`), so **Qwen's test block shows "pending" on the grid**
(VERIFIED: every Qwen test in `docs/site/xdata/grid/test.json` has status pending). A builder change is needed to show it; not
made here (builders owned by another agent). Notebook artifact updated with the 5 changed files: version 1797566456-0a29.

**Update (11:03 PM ET, main's request):** the grid and big-figure builders (v9; v8-era copies in `docs/site/versions/*.v9-before-
per-model-test.py`) now read each model's own declared test folder (`paper-test-2n/` Granite, `paper-test-2n-qwen/`, later
`-llama/`, `-olmo/`; a model without one stays pending); replication tooltips say "uncorrected p ... outside Holm: no
correction". `refresh_results.sh` ran once (11:02-11:03 PM ET, exit 0). Check (VERIFIED, `python3
code/eval/analysis/check_qwen_test_pages.py`): 498 Qwen values in `xdata/grid/test.json` (16 contrasts, 8 conditions' relationships,
categories, no case) and `xdata/big-figure.json` test rows equal `paper-test-2n-qwen.json`, max |difference| 0; Qwen pending only
H0; Llama and Olmo all 16 pending. Notebook updated: version 1797566612-d4dd.

## What would prove this wrong

A Qwen samples file whose sha256 differs from the table above; or a grid/notebook Qwen test value that differs from
`paper-test-2n-qwen.json` once the builder reads it. Not checked: a within-Qwen Holm correction (not declared).
