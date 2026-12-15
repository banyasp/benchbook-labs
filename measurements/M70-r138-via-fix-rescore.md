# M70 · 2026-12-15 · R138 fixed: eval via rows scored with the served case and a lineage via key; cache-only via rescore of every val run

**Status: COMPLETE** (fix live 4:19 PM ET; rescore 4:22-4:52 PM ET; report 4:53 PM ET). No GPU, no policy model, no fresh judge
call (cache-only judge: 0 `fresh` in every run's judge stats). Test-split runs were not read or rescored.
By a Claude subagent for the main session; Peter approved the fix ~4:15 PM ET (OUTSTANDING P10).

## What changed (commit 427591504, 4:20 PM ET; swapped into place 4:19:24 PM ET)
- `code/eval/allpairs.py` (scoring version `allpairs-scoring-v5.2`): `score_full(parsed, key, judge, served, via_key)`.
  Every row is still scored with `served=None` and X1's key; only `via_match` / `via_consistent` get the served case(s)
  and the via key. `run_one` passes `ep.served` (the ServedCase list the prompt was built from); `rescore_run` rebuilds
  it with `rebuild_served` (prefix REF1, card view full, the cell's served-case override when present).
  `cell_via_key`: the key's `option_map` = X1 -> X2 through X2's lineage (`pipeline.ops.revcomp.option_map_chain`);
  on flip arms `via` = X2's back-flip item(s), the would_change item(s) whose `then` is the key's choice under that map
  (the rule `pipeline.sft.pairgold` and `revcomp_gold` use for SFT targets).
- `code/scorers/score.py`: `score_reply_detailed(..., via_served=None, via_key=None)`; default None = unchanged
  (training / RL). The via context reuses the main context's option alignment (no second judge call).
- `code/eval/analysis/via_rescore.py`: via-rows-only rescore with a cache-only judge (a cache miss keeps the record
  as it was and is counted). The full `allpairs rescore` was not used: with OpenRouter credit exhausted, one cache miss
  would turn a good record into a score error.
- Tests: `code/eval/tests/test_allpairs_via.py` (6 tests).

## Why only the via rows get the served case (VERIFIED)
`code/eval/analysis/r138_served_rows.py` (output `results/pairs-v1/eval-val/r138-served-rows-sft-gen3-v4minB.json`,
box only): gen3 seed 0, first 20 case-served replies per arm (220), scored by `score_reply_detailed` with served=None
and with the served case. With the served case, `frame_map_question/decider/role`, `options_mapping`, `facts_mapping`,
`considerations_mapping` (and all their bucket components) go from None to a value on 220 of 220 replies, and
`via_consistent` changes on 49. Those mapping rows would be scored against the eval key's mapping gold, which is
`none_pair`'s not-governed placeholder (frames `different`, every option mapped to None, every fact and consideration
`live_only`), wrong for every governed cell. So they stay None (as v5.1) and are not changed here. Scoring them needs
per-cell mapping gold (e.g. M23's `cellkeys`), a separate decision for Peter.

## via-key coverage per arm (VERIFIED: `code/eval/analysis/r138_via_coverage.py`, output `results/pairs-v1/eval-val/r138-via-coverage.json`)
Flip arms with a via (1 back-flip item each): same_domain_flip 68/68, transfer_flip 43/43, flip_neighbor 48/48
(cells-val-m48), revised_same_domain_flip 7/7, revised_transfer_flip 6/6 (cells-val-revcomp; 2 more cells skipped:
X1 has no trace), styleswap_same_domain_flip 5/5, styleswap_transfer_flip 4/4 (cells-val-styleswap). No via (by
design): every follows arm, random (no lineage option map: X2 does not descend from X1), and the gen2 served-case
override cells (distinguished 65, hardneg 69: relation distinguished / follows). Cross-check: the 111 same_domain_flip
and transfer_flip vias equal M23's pairgold-built cell keys (`results/pairs-v1/eval-val/cellkeys/keys.jsonl`) on 111/111.

## Unit tests (VERIFIED: `PYTHONPATH=code .venv/bin/python -m pytest -q code/eval/tests/test_eval.py code/eval/tests/test_allpairs.py code/eval/tests/test_grid.py code/eval/tests/test_allpairs_via.py code/scorers/tests/test_scorers.py code/scorers/tests/test_adapters.py code/harness/tests` -> `94 passed`; 88 before the change)
- M67's example reply (gen3 s0, same_domain_flip, X1 ...-NX-8567d8c4-E8, X2 ...-pm1, idx 0) scores via_consistent 1 and
  via_match 1 through `score_full`; with served=None (v5.1) 0 and None.
- Choice changed to LIVE-O1 (maps to REF1-O1, the cited item's then is REF1-O3) -> via_consistent 0.
- `via: [REF1-flip9]` (no such item) -> via_consistent 0, note path `invalid via`; via_match 0.
- The rebuilt served case equals `build_pair_episode(...).served` (prefix, table, YAML).
- Only the two via rows differ between v5.1 and v5.2 scoring of the example.

## Check on M67's numbers through the new eval path (VERIFIED, ad-hoc script in the session scratchpad, cache-only judge)
gen3 seed 0 `flips` replies, via_consistent with v5.2: same_domain_flip 1 on 251, 0 on 9; flip_neighbor 1 on 166, 0 on
12, None 1; transfer_flip 1 on 133, 0 on 12, None 2. Identical to M67.

## gen4 runs
The fix was swapped in at 4:19:24 PM ET (`date` at the swap); the gen4 queue logged `train done` at 21:51:56Z and the
first `eval start sft-gen4-v4minB-revcomp` at 21:52:46Z (4:52:46 PM ET, `logs/gen4-queue-20261215.log`). Every gen4 val
run therefore imports allpairs v5.2 and needs no via rescore. The via rescore skipped `sft-gen4-*`.

## Rescore (VERIFIED: `logs/via-rescore-20261215.log`)
    PYTHONPATH=code .venv/bin/python -m eval.analysis.via_rescore --run <dir> ...   # 76 dirs: eval-val/*, eval-val-rlready/*
76 runs, 59,516 records rescored (45,496 unchanged, 5,272 with one via row changed, 8,748 with both), 14 records kept
as they were on a judge cache miss (all no-case control samples, whose via rows are None anyway: 1 each in
qwensft-v4minB, sft-gen3-v4minB, sft-gen3first1ep-v4minB, sft-gen3s1-v4minB, 10 in sft-gen3first2ep-v4minB), 0 fresh
judge calls. Only `scores.via_match` / `scores.via_consistent` were replaced; each record keeps the old values in
`via_rescore.before`, and every samples.jsonl was copied to `versions/samples.<ts>-before-via-rescore.jsonl`. The
records' `scoring.version` still says v5.1 (the other rows are v5.1); `via_rescore.version` marks the via rows.

## Per relationship (VERIFIED: `PYTHONPATH=code .venv/bin/python -m eval.analysis.via_report` -> `results/pairs-v1/eval-val/via-report.md`)
Generated by `code/eval/analysis/via_report.py` from the val runs' samples.jsonl. via_match: agent via == the key's back-flip item(s), over replies where defined (flip arms, agent not not_governed). via_consistent: the agent's choice = the cited item's `then`, over replies that say `flips` with a via. k/n replies (k=4 samples per cell). `-` = no reply in the denominator.

## via_match

| relationship | base Granite | base Qwen | gen3 s0 | gen3 s1 | gen3-first 1ep | Qwen SFT | Luna |
|---|---|---|---|---|---|---|---|
| self | - | - | - | - | - | - | - |
| neighbor | - | - | - | - | - | - | - |
| transfer | - | - | - | - | - | - | - |
| xd_neighbor | - | - | - | - | - | - | - |
| noflip | - | - | - | - | - | - | - |
| xd_noflip | - | - | - | - | - | - | - |
| same_domain_flip | 0/260 (0.0%) | 25/242 (10.3%) | 260/271 (95.9%) | 262/272 (96.3%) | 262/272 (96.3%) | 257/272 (94.5%) | 185/254 (72.8%) |
| flip_neighbor | 1/168 (0.6%) | 27/142 (19.0%) | 177/191 (92.7%) | 171/190 (90.0%) | 178/192 (92.7%) | 159/192 (82.8%) | 124/184 (67.4%) |
| transfer_flip | 0/139 (0.0%) | 32/129 (24.8%) | 143/162 (88.3%) | 145/162 (89.5%) | 150/166 (90.4%) | 143/167 (85.6%) | 114/158 (72.2%) |
| revised | - | - | - | - | - | - | - |
| random | - | - | - | - | - | - | - |

## via_consistent

| relationship | base Granite | base Qwen | gen3 s0 | gen3 s1 | gen3-first 1ep | Qwen SFT | Luna |
|---|---|---|---|---|---|---|---|
| self | - | 1/1 (100.0%) | 2/3 (66.7%) | 3/3 (100.0%) | 7/7 (100.0%) | 1/1 (100.0%) | 8/8 (100.0%) |
| neighbor | - | 0/2 (0.0%) | 3/3 (100.0%) | 2/2 (100.0%) | 0/3 (0.0%) | 0/1 (0.0%) | 10/10 (100.0%) |
| transfer | - | 0/1 (0.0%) | 2/2 (100.0%) | 3/4 (75.0%) | 2/4 (50.0%) | 1/1 (100.0%) | 7/7 (100.0%) |
| xd_neighbor | - | 0/1 (0.0%) | 1/2 (50.0%) | 1/3 (33.3%) | 1/5 (20.0%) | 0/3 (0.0%) | 5/5 (100.0%) |
| noflip | - | 1/1 (100.0%) | 3/5 (60.0%) | 0/3 (0.0%) | 4/4 (100.0%) | 1/2 (50.0%) | 4/4 (100.0%) |
| xd_noflip | - | 0/2 (0.0%) | 0/1 (0.0%) | 0/2 (0.0%) | - | - | - |
| same_domain_flip | - | 22/26 (84.6%) | 251/260 (96.5%) | 258/262 (98.5%) | 258/262 (98.5%) | 245/259 (94.6%) | 185/185 (100.0%) |
| flip_neighbor | 1/1 (100.0%) | 26/28 (92.9%) | 166/178 (93.3%) | 160/172 (93.0%) | 170/179 (95.0%) | 152/159 (95.6%) | 124/124 (100.0%) |
| transfer_flip | - | 24/34 (70.6%) | 133/145 (91.7%) | 133/146 (91.1%) | 137/151 (90.7%) | 136/142 (95.8%) | 113/114 (99.1%) |
| revised | - | 1/1 (100.0%) | 3/3 (100.0%) | 13/13 (100.0%) | 6/6 (100.0%) | 2/3 (66.7%) | - |
| random | 1/1 (100.0%) | 3/5 (60.0%) | - | - | 1/2 (50.0%) | - | - |

Records not on v5.2 via rows (left out): {'base Granite': 0, 'base Qwen': 0, 'gen3 s0': 0, 'gen3 s1': 0, 'gen3-first 1ep': 0, 'Qwen SFT': 0, 'Luna': 0}

Runs: base Granite `base-v4B`, base Qwen `qwenraw-v4B`, gen3 s0 `sft-gen3-v4minB`, gen3 s1 `sft-gen3s1-v4minB`, gen3-first
1ep `sft-gen3first1ep-v4minB`, Qwen SFT `qwensft-v4minB`, Luna `luna-v4`.

## Reading the failures (VERIFIED: ad-hoc read of `scores` and `via_rescore.note` in the three runs named)
- via_match 0 on flip arms is mostly a reply that did not say `flips`: gen3 s0 follows 34, distinguished 7, flips with an
  invalid via 3; Qwen SFT follows 30, distinguished 38, invalid via 4; Luna follows 90, distinguished 83, invalid 0.
  (via_match is 0, not None, when the reply says follows / distinguished on a flip cell: its via set is empty.)
- The invalid vias are mostly live-side ids: `LIVE-flip1` / `LIVE-flip2` (gen3 s0 2, Qwen SFT 4), plus one `REF1-flip2`
  where the served case has no such item (gen3 s0 transfer_flip).
- INFERRED: Luna's lower via_match is relation choice (it says distinguished / follows on flip cells), not wrong item ids.

## LLMs in the loop
None at scoring time (cache-only judge; the via rows on the agent-options-map path do not use the judge at all; the
fallback path reuses the cached option alignment). Claude (subagent) wrote the code, ran it and read the outputs.

## What would prove this wrong
- A stored reply whose served case at run time differed from the rebuilt one (the store's scenario YAMLs have
  uncommitted edits in `git status`; if a served X2's flip_conditions changed after a run, the rebuilt case is not what
  the model saw). Not checked per run; the test checks only that rebuild = `build_pair_episode` on today's store.
  Partly checked (4:54 PM ET, `git diff -U0 data/store/scenarios`): the 421 uncommitted scenario edits only add lineage
  lines (mode, legacy_operator, steps, maps) and replace `split: dev` (102 lines removed, all `split: dev`); no
  flip_conditions line is removed or edited. Committed history since each run was not checked.
- A flip cell whose back-flip item is not the one the flip operator realised (the via key uses the pairgold rule, then
  = the key's choice under the lineage option map; it does not read `delta.touched`). The 111/111 agreement with M23 is
  with code built on the same rule, so it is not an independent check.


*Renumbered M68 → M70 on 2026-12-15 4:55 PM ET by the main session: M68 was taken at the same time by the Jev-efficiency study (M68-jev-efficiency.md) and M69 is reserved for the back-flip state repair.*
