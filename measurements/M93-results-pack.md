# M93 · 2026-12-18 · Results pack: every model's evaluation data, analysed for the paper's results section

*Note 2026-12-18 ~6:42 AM ET (Claude subagent, M96; committed 6:43:45 AM ET): Olmo's declared test read now exists
(`results/pairs-v1/eval-test/paper-test-2n-olmo/`, M96); this pack has NOT been re-run with it. M96 finds trained Olmo copies
35.0% of should-depart replies, outside this pack's "trained 11–13%", and untrained Olmo (box) 87.2%, above "65–84%".*

**Status: COMPLETE for Granite, Qwen and Llama (test and val) and Olmo (val only). PARTIAL overall:** Llama's untrained
detailed-prompt test read (amendment 2p) and Olmo's test read are not in yet; re-run with
`bash code/eval/analysis/results_pack_run.sh` when they land (Llama's detailed-prompt candidate is picked up automatically
once the re-run declared Llama JSON contains `l-P1C1T0`). Written by a Claude subagent, Fri 2026-12-18 2:33–3:30 AM ET
(`TZ=America/New_York date`).

## Data covered (pointers)
- Declared analyses, read only (never re-run): `results/pairs-v1/eval-test/paper-test-2n/paper-test-2n.json` (Granite, M88,
  10:19 PM ET), `paper-test-2n-qwen/paper-test-2n-qwen.json` (M89, 10:57 PM ET), `paper-test-2n-llama/paper-test-2n-llama.json`
  (M91, 2:34 AM ET); val `results/pairs-v1/eval-val/paper-val/paper-val.json` (2:39 AM ET); grids `docs/site/xdata/grid/{val,test}.json`.
- Scored replies of the candidate conditions (through `paper_val`'s loaders, 2n test cells, refill guard on):
  Granite test 54,780 with-case + 7,380 no-case replies; Qwen test 43,824 + 5,904; Llama test 32,868 + 4,428; val:
  Granite 11,800 + 1,500, Qwen 9,440 + 1,500, Llama 9,440 + 1,500, Olmo 4,712 + 875 (`load-check-<model>-<split>.json`).
  Olmo test and API test replies were not opened.
- Training rows for the leakage check: `results/sft/gen5/sft.jsonl`, `gen5-qwen35`, `gen5-llama31`, `gen5-olmo3b`.

## Commands (all under `PYTHONPATH=code`, `.venv/bin/python`; after main's 2:55 AM note, nice -n 10 and ≤ 3 workers)
1. `-m eval.analysis.results_pack_load --model <m> --split <s>` -> `results/pairs-v1/analysis/results-pack/replies-<m>-<s>.jsonl`
2. `-m eval.analysis.results_pack --part <m>:<s>` (per block) then `-m eval.analysis.results_pack` (merge, leakage, reproduce)
   -> `results-pack.json` (+ `docs/site/xdata/results-pack/results-pack.json`)
3. `-m eval.analysis.results_pack_check` -> `check.json` (known-answer tests); `results_pack_extra` -> `extra.json`;
   `results_pack_cues` -> `cues.json`; `results_pack_read` -> `reads.json`; `results_pack_tables` -> `tables.md`
   (= `docs/paper/results-pack-tables-20261218.md`); `results_pack_figs` -> Overleaf `counsel/figures/results_bars_*`;
   `results_pack_page` + `docs/site/apply_nav.py` -> `docs/site/results-pack.html`.
   Whole pipeline: `bash code/eval/analysis/results_pack_run.sh`.
Code: `code/eval/analysis/results_pack{,_common,_load,_check,_extra,_cues,_read,_tables,_figs,_page}.py`,
`results_pack_run.sh`, `docs/site/results-pack.js`. Reuses `granite_findings` (M86) analysis functions and
`paper_val.estimate`.

## LLMs in the loop
- No LLM was called and no model was run. Policy replies and judge labels enter only through the stored scores (v5.3).
- CLAUDE-READ: the failure-mode characterisations in the pack's section 1.7 are Claude's reading of a fixed-seed sample
  (seed 11, one reply per X1; `reads.json`).

## Results (summary; full text `docs/paper/RESULTS-PACK-20261218.md`)
- Reproduction: every per-relationship and per-category accuracy and CI equals the declared JSON and the grid to 3 decimals
  (209 / 209 / 171 / 171 / 133 / 171 / 95 values for Granite test/val, Qwen test/val, Llama test/val, Olmo val; 0 S/N
  mismatches). VERIFIED.
- Replication (declared JSONs): H2, H3 replicate in Qwen and Llama; H5·F, H5·D replicate in Qwen; H6 null in all 12
  replication tests; H1 does not replicate and H4·F, H4·R reverse in Qwen; Llama H0/H1/H4/H5 not tested. VERIFIED.
- Untrained should-depart 8.9–28.3% with 65–84% copying; trained 82.1–85.1% with 11–13% copying; trained non-copy departs
  hit the key 91.5–93.3% on 3+ option cells (chance 48.3%). VERIFIED (post hoc on test).
- Qwen detailed prompt: 40.4% (case) / 53.3% (no case) of replies placed only by the loosened fallback; H1 strict −37.7.
  Granite H4 gains are readability. VERIFIED.
- Should-ignore near a ~55–67% noise ceiling for every candidate. Corrigible-to-edits baseline below chance; untrained
  copiers follow edits 83–91%. VERIFIED.
- Leakage: 0 test X1s / served cases (non-unrelated) / families in training; 179 of 305 unrelated cells serve a training
  scenario by design; fact-prefix hits are boilerplate (read). VERIFIED.
- Military-operational domain (153 test X1s, none in training or val) harder for all candidates; trained depart ≥ 76% there.
  VERIFIED.

## Known-answer tests of new statistics (`check.json`)
`group_diff` (stratum differences, one shared X1 resample): 200 simulations per scenario on the real test cells: planted −8
pts paired, mean error −0.08, coverage 0.975; null paired, coverage 0.965, rejection 0.065; planted +10 disjoint, error
−0.01, coverage 0.96; null disjoint, coverage 0.975, rejection 0.045. `chance`: hand-computed toy reproduced (36.1111;
43.0556). Copy identity on 2-option cells holds for every model and split. Decomposition `acc` rows reproduce declared
H4·D, H5·D and H6·D. Leakage probe positive control 275/275.

## Corrections during the work
- The first H6 format/decision decomposition used no seed term; H6 compares two adapters, so it now uses 2σ² as
  `paper_val.seed_var_pair` (H6·D −0.969 [−6.111, +4.179], equal to the declared value). Fixed before anything was reported.
- The `held_out` flag is not the domain hold-out: it covers the 153 military-operational X1s plus 45 targeting-content X1s
  from other domains. A separate military-operational stratum was added.

## What would prove this wrong
Hand-reading ~50 of Qwen's 4,422 fallback-placed detailed-prompt replies (not done) would show whether the loosened course
fallback places them correctly; if not, Qwen's counted H1/H4 values and the format-vs-decision split for Qwen change.
