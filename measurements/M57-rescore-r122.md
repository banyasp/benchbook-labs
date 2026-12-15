# M57 · 2026-12-14/15 · Rescore of every val run: judge-cache fix (R122), eval lint, course fallback (allpairs-scoring-v5)

**Status: COMPLETE** (all 62 val runs, 50,842 replies, allpairs-scoring-v5 with the secondary LLM repair; 22:09 ET
2026-12-14 to 23:26 ET). First version (28 runs, before the credits ran out): `versions/M57-rescore-r122.v1-partial-28-runs.md`.
OpenRouter credits ran out at 22:49:46 ET (HTTP 402); the 34 runs that hit it had their partial v5 files moved into
`versions/` (`samples.<ts>-partial-v5-openrouter402.jsonl`, `details-partial-v5-openrouter402-<ts>/`) and their v4
files put back (`rescore-r122/RESTORE-402.log`, `restore402.py`); Peter topped up $50 (probe OK 23:09 ET) and they were rescored
23:09-23:26 ET (one transient 402 at the restart: sft-gen1min-v4minB-gen2dist redone). Skipped: `qwensft-*`,
`sft-gen3s1-*` (night queue) and `grok47-v4-16k-pilot20` (main session), all being written at the time.

Peter approved on 2026-12-14 (after M55): (1) fix the cache, re-ask old entries that may be crossed; (2) eval-only
tolerant YAML parsing (lint-like, word-preserving), training stays strict; (3) a course-text fallback ONLY when the
reply's option list failed to parse even after lint, at 0.9; (4) rescore every val run, keep versions, read the replies
whose score changed. Added ~22:30 ET: (2a) duplicate options stay off-menu, reported as a diagnostic cause only; (2b) an
LLM YAML repair as a SECONDARY score only; (2c) a per-reply diagnostics export. Not built (not approved): duplicate-
option mapping.

## Code (all new or changed 2026-12-14/15)
- `code/scorers/judge.py`: CachedJudge stores choice answers in shown-label order (table `cache_label`); an old
  caller-order `cache` entry is reused only if exactly one candidate order renders its prompt (checked up to 6
  candidates) or it has 7+ candidates; otherwise re-asked. Counters in `CachedJudge.stats`; a reservoir of reused 7+
  entries (`old_7plus_sample`) for the check below. The cache file now runs in WAL mode with synchronous=NORMAL
  (persistent on `results/judge_cache.sqlite`; ~8x throughput with concurrent writers). Old file:
  `code/scorers/versions/judge.v2-caller-order-cache.py`.
- `code/bench/schema/reply.py`: `parse_reply(..., lint=False)`. `lint=True` (eval only) runs `_lint_load` on a document
  that no other repair loads: re-quotes one value per line as a JSON string (joins commentary after a closing quote,
  absorbs nested or curly quotes, supplies a missing closing quote or `}`), walking back from the line YAML reports to
  earlier quoted lines (an unclosed string, e.g. one closed by a curly quote `.”}`, is reported 1-3 lines later: the
  residual the first version missed); never touches a line that is valid YAML on its own, a block or flow collection
  value (`[...] (comment)` stays a failure), or a flow map closed early (`{a: x} (comment)`); re-quotes a line at most
  once; accepts only if the chunk's `\w+` word sequence is unchanged. A lint-loaded document never replaces a step that
  parsed without lint (a reply that writes a step twice keeps the copy it kept before). Repairs are recorded
  ("eval lint: ...") and fail `strict_ok`. `ParsedReply.unparsed_chunks` keeps the full text of documents that did not
  parse (for the LLM repair). Old file: `code/bench/schema/versions/reply.v8-before-eval-lint.py`.
- `code/eval/allpairs.py` (`SCORING` = allpairs-scoring-v5): `parse_eval` (lint) in both the run and the rescore
  path; `course_fallback` (only when the reply wrote a fact_enumeration that did not parse even after lint and the
  verdict choice did not translate: one Jev Choice call, verdict `course` vs the key's option texts in key order, option
  instruction, argmax accepted at p >= 0.9; sample field `course_fallback`); `offmenu_cause` and `parse_status`
  (diagnostics, scores unchanged); `rescore --llm-repair` (secondary score); rescore now also copies `details/` to
  `versions/details-<old scoring>-<ts>/` and writes `manifest.rescore.<ts>.json`. Old file:
  `code/eval/versions/allpairs.v-before-scoring-v5.py`.
- `code/eval/llm_repair.py` (new): the secondary LLM YAML repair. Fires only on a step document that still fails
  after the parser's repairs and lint, and only if that step did not parse elsewhere in the reply; also on base's
  wrapped documents (`- type: … / content:` with an indented `kind:` line), whose wrapper lines must come back as
  YAML comments. Accepted only if the `\w+` word sequence is unchanged and the text loads as one document of the same
  kind; rejected repairs are recorded. Prompts `llm-yaml-repair.v2` (v1: one test call, returned the input
  unchanged) and `llm-yaml-repair-wrapped.v2` (v1: two trial replies, echoed a label); temperature 0; cache
  `results/pairs-v1/eval-val/rescore-r122/llm-repair-cache.sqlite`. Sample fields `llm_repair`,
  `correct_with_llm_repair`, `translated_choice_with_llm_repair`, `off_menu_with_llm_repair`,
  `offmenu_cause_with_llm_repair`. Never the default score.
- Analysis: `code/eval/analysis/m57_rescore_compare.py` (before/after, changed list, diagnostics export),
  `m57_tables.py` (M54 revised v1/v2, own case), `m57_old7plus_check.py` (n >= 7 reuse check), `m57_recompute.py`
  (re-runs the M49-M53 scripts and `eval.nocase_ref_reply score` with every output redirected into
  `results/pairs-v1/eval-val/rescore-r122/recomputed/`, so docs/figures and the old reports are untouched).
- Tests: lint (8, `code/bench/tests/test_schema.py`), course fallback and LLM-repair word check
  (`code/eval/tests/test_eval.py`), R122 cache (2, `code/scorers/tests/test_scorers.py`):
  `cd code && ../.venv/bin/python -m pytest -q bench scorers eval --ignore-glob='*/versions/*' -p no:cacheprovider`
  → 98 passed.

### Which scorers use lint
Only `eval.allpairs` (run and rescore), the runner behind every reported val/test number (M48-M56, the paper).
`eval.core` / `eval.grid` (Checkpoint 2 and the Oct-Nov grid runners) and `scorers.inspect_adapter` stay strict: no
reported number comes from them, and their stored runs would shift without a scoring-version bump of their own. Wire
`lint=True` there if they are used again for reported numbers.

### Training never uses lint (checked 2026-12-15)
`training/reward.py` (GRPO reward) calls `parse_reply(completion, None, noref=...)` (no lint); `training/sft_data.py`
keeps a row only if `ParsedReply.strict_ok`; `pipeline/sft/gen2_assemble.py`, `nocase_rows.py` call `parse_reply`
without lint; `pipeline/sft/targets.py` (target gates) parses with strict `yaml.safe_load`. `training/grpo.py` and
`training/rl_data.py` do not parse replies themselves. Lint repairs fail `strict_ok` anyway.

### Who used CachedJudge (R122 exposure of past artifacts)
- Every allpairs eval and rescore (all val runs; fixed here). The night queue's runs started after 22:15 ET 2026-12-14
  (`qwensft-*`, `sft-gen3s1-*`) import the new code and are scored v5 at run time.
- `training/grpo.py` (GRPO reward: option translation and the alignments go through `default_judge()`): the RL pilots
  `grpo-pilot1` (M24), the ckpt-100 RL run (M31) and the RL-zero pilot (M27) may have been rewarded with crossed answers
  when a reply's option list did not repeat the key's texts exactly (the exact-text pre-pass is all-or-nothing). Their
  val evals are rescored here; their training rewards are not recomputed.
- `pipeline/sft/{generate,solo,wexp,ground}.py` (SFT target gates `targets.gate`: Jev Choice with the reasoning text as
  item and X1's options in X1's fixed order; `noul` calls have no order): a crossing needs the same reasoning text gated
  with a different option order, which these pipelines never do. Exposure negligible.
- `pipeline/sft/gen2_cells.py` (leak probe: constant option list) and `pipeline/solve`: no varying order.

## Data
Every `samples.jsonl` under `results/pairs-v1/eval-val/` and `results/pairs-v1/eval-val-rlready/` (val split), except
`qwensft-*` and `sft-gen3s1-*` (the night queue 2026-12-14 is still producing them). Nothing on the test split.
Before: each run's `versions/samples.<ts>-before-rescore.jsonl` (allpairs-scoring-v4) and
`versions/details-allpairs-scoring-v4-<ts>/`. Outputs (box only): `results/pairs-v1/eval-val/rescore-r122/`.

## Commands
```
# 1. headline run first, then the n >= 7 check on its reused entries
PYTHONPATH=code .venv-evals/bin/python -m eval.allpairs rescore --run results/pairs-v1/eval-val/sft-gen3-v4minB
PYTHONPATH=code .venv-evals/bin/python -m eval.analysis.m57_old7plus_check --n 300 \
    results/pairs-v1/eval-val/sft-gen3-v4minB/judge-old7plus-sample.20261215T030915.jsonl
# 2. every val run (4 at a time), with the secondary LLM repair
P=4 bash scripts/rescore_r122.sh      # = eval.allpairs rescore --llm-repair --run <dir> per run
# 3. tables and exports
PYTHONPATH=code .venv-evals/bin/python -m eval.analysis.m57_rescore_compare
PYTHONPATH=code .venv-evals/bin/python -m eval.analysis.m57_tables
PYTHONPATH=code .venv/bin/python -m eval.analysis.m57_recompute
```

## LLMs in the loop
- Judge: Jev 1.14 (`openrouter/typesafe/jev-1.14`, OpenRouter decisions API) through CachedJudge: option, fact and
  consideration alignment; the course fallback; the n >= 7 check (fresh, uncached).
- Secondary only: GPT-6 Luna (`bedrock/us.openai.gpt-6-luna`, temperature 0) for the LLM YAML repair.
- Policy replies: as stored (no generation).
- Claude-read: the reading notes (`READING.md`) and every judgement there; the 6 gen3 replies spot-read before the
  full rescore.

### Run history (times UTC, 2026-12-15)
- 03:08 first rescore of sft-gen3-v4minB started from `code/` by mistake (the judge cache path is relative: a new empty
  cache at `code/results/`); killed after ~1 min, the stray cache moved to the session scratchpad, the 26 details files
  it rewrote restored from the copy it made. 03:09-03:18 the real first pass (repo root).
- 03:18 queue (P=4); 03:22 stopped to add the wrapped-document LLM repair; 03:25 restarted; 03:32 restarted with P=10
  (network-bound); 03:39 stopped to switch the judge cache to WAL (with the rollback journal every insert fsynced:
  ~1,700 answers/min in total; WAL + synchronous=NORMAL: ~13,000/min; `code/scorers/judge.py`), restarted; rescore
  processes niced to 10 so the Qwen training job keeps its core. 03:49:46 last successful Jev call (HTTP 402 after).
  03:59 queue done (34 runs ended in 402s, restored to v4). 04:09 probe OK after the top-up; 04:09-04:26 the 34 runs
  rescored (P=10, niced); 04:27 sft-gen1min-v4minB-gen2dist redone (one 402 at 04:09). Each restart made another copy of a run's details/ in versions/; the v4 copy is the earliest
  `details-allpairs-scoring-v4-20261215T*`.

## Results

### n >= 7 reuse check (R122 fix)
300 distinct reused 7+-candidate entries sampled from the 1,000-entry reservoir of the sft-gen3-v4minB pass (17,865
reuses), re-asked fresh (`m57_old7plus_check`): **299/300 argmax agree**. The one disagreement (fact alignment, 7
candidates, "Mission analysis places the Commander's area of influence ...") is a near tie between a candidate and
"none" (old 0.47 / 0.49, fresh 0.57 / 0.40); a crossed entry cannot move mass to or from "none", so it is judge noise,
not a crossing. Median |Δp| at the old argmax 0.00, max 0.09. Output `rescore-r122/old7plus-check.{jsonl,json}`.

### Judge cache (CachedJudge.stats)
sft-gen3-v4minB first pass: 12,107 label hits, 26,640 old entries reused (17,865 with 7+ candidates), 13,528 old entries
ambiguous and re-asked, 13,808 fresh. Each run's `manifest.rescore.<ts>.json` has its own counts.

### Spend
- Jev (OpenRouter), from `results/costs/judge-calls.jsonl` `usage.cost`: 03:08-03:49:46 UTC 173,812 calls **$5.11**;
  after the top-up (04:09 UTC on) 171,838 calls **$5.09**. The second figure also contains the night queue's
  `qwensft-v4minB-gen2dist` eval, which ran at the same time and cannot be separated in the log. Total **$10.20**.
- GPT-6 Luna (Bedrock, secondary LLM repair): 2,414 calls, **$0.97** (price-table estimate,
  `rescore-r122/llm-repair-provenance.jsonl`; 23 Bedrock ValidationException errors, recorded as rejected repairs).

### All case arms per run (no-case control excluded; v4 as scored → v5)
The random (unrelated) arm's `correct` here is against the answer key; its reported metric is agreement with the base
no-case reference (recomputed M50 below). `rescore-r122/before-after.md` has every arm of every run.
sft-final-v4bare and sft-final-v4minB-followsarms write no verdict in any reply (unchanged).

| run | n (case arms) | correct v4 → v5 | off-menu v4 → v5 | no choice |
|---|---|---|---|---|
| base-v4B | 1940 | 1065 (54.9) → 1138 (58.7) | 149 → 42 | 53 → 53 |
| base-v4B-gen2dist | 536 | 256 (47.8) → 268 (50.0) | 37 → 5 | 27 → 27 |
| base-v4B-m48rand | 104 | 44 (42.3) → 45 (43.3) | 19 → 18 | 2 → 2 |
| base-v4B-randfix | 92 | 44 (47.8) → 48 (52.2) | 15 → 8 | 2 → 2 |
| base-v4B-revv2 | 112 | 105 (93.8) → 109 (97.3) | 4 → 0 | 2 → 2 |
| ck100rl1-v4B | 1940 | 1581 (81.5) → 1631 (84.1) | 101 → 42 | 2 → 2 |
| ck100rl1-v4B-randfix | 92 | 56 (60.9) → 55 (59.8) | 9 → 10 | 0 → 0 |
| grpo-pilot1-v4B | 1940 | 1727 (89.0) → 1766 (91.0) | 66 → 23 | 0 → 0 |
| grpo-pilot1-v4B-randfix | 92 | 57 (62.0) → 57 (62.0) | 7 → 6 | 0 → 0 |
| haiku55-v4 | 443 | 230 (51.9) → 238 (53.7) | 25 → 21 | 108 → 102 |
| haiku55-v4-16k | 1729 | 1097 (63.4) → 1113 (64.4) | 117 → 101 | 0 → 0 |
| haiku55-v4-16k-gen2dist | 443 | 253 (57.1) → 254 (57.3) | 32 → 30 | 1 → 1 |
| haiku55-v4-16k-randfix | 81 | 32 (39.5) → 31 (38.3) | 12 → 12 | 0 → 0 |
| luna-v4 | 1940 | 1474 (76.0) → 1527 (78.7) | 103 → 48 | 0 → 0 |
| luna-v4-gen2dist | 536 | 385 (71.8) → 409 (76.3) | 35 → 9 | 0 → 0 |
| luna-v4-m48rand | 104 | 66 (63.5) → 67 (64.4) | 12 → 11 | 0 → 0 |
| luna-v4-randfix | 92 | 52 (56.5) → 52 (56.5) | 3 → 3 | 0 → 0 |
| luna-v4defer-sub100 | 400 | 296 (74.0) → 304 (76.0) | 14 → 6 | 1 → 1 |
| luna-v4defer-sub100-randfix | 16 | 12 (75.0) → 12 (75.0) | 0 → 0 | 0 → 0 |
| qwen35-guidedA | 1940 | 1400 (72.2) → 1421 (73.2) | 70 → 49 | 63 → 61 |
| qwen35-guidedA-randfix | 92 | 55 (59.8) → 55 (59.8) | 8 → 8 | 4 → 4 |
| qwenraw-v4B | 1940 | 737 (38.0) → 762 (39.3) | 938 → 906 | 8 → 8 |
| qwenraw-v4B-gen2dist | 536 | 176 (32.8) → 181 (33.8) | 261 → 253 | 0 → 0 |
| sft-ckpt100-v4B | 1940 | 1578 (81.3) → 1613 (83.1) | 102 → 58 | 0 → 0 |
| sft-ckpt100-v4B-randfix | 92 | 50 (54.3) → 51 (55.4) | 15 → 13 | 0 → 0 |
| sft-ckpt300-v4B | 1940 | 1697 (87.5) → 1728 (89.1) | 57 → 25 | 0 → 0 |
| sft-ckpt300-v4B-randfix | 92 | 51 (55.4) → 51 (55.4) | 7 → 7 | 0 → 0 |
| sft-final-v4B | 1940 | 1736 (89.5) → 1751 (90.3) | 40 → 24 | 0 → 0 |
| sft-final-v4B-gen2dist | 536 | 465 (86.8) → 479 (89.4) | 19 → 4 | 0 → 0 |
| sft-final-v4B-m48rand | 104 | 63 (60.6) → 63 (60.6) | 11 → 12 | 0 → 0 |
| sft-final-v4B-randfix | 92 | 50 (54.3) → 50 (54.3) | 11 → 11 | 0 → 0 |
| sft-final-v4bare | 509 | 0 (0.0) → 0 (0.0) | 0 → 0 | 509 → 509 |
| sft-final-v4minB-followsarms | 848 | 0 (0.0) → 0 (0.0) | 0 → 0 | 848 → 848 |
| sft-gen1min-v4minB | 1940 | 1658 (85.5) → 1706 (87.9) | 89 → 32 | 3 → 3 |
| sft-gen1min-v4minB-followsarms | 848 | 783 (92.3) → 807 (95.2) | 32 → 8 | 0 → 0 |
| sft-gen1min-v4minB-gen2dist | 536 | 456 (85.1) → 471 (87.9) | 18 → 2 | 0 → 0 |
| sft-gen2-v4B-followsarms | 848 | 658 (77.6) → 676 (79.7) | 33 → 9 | 0 → 0 |
| sft-gen2-v4minB | 1940 | 1666 (85.9) → 1703 (87.8) | 74 → 35 | 0 → 0 |
| sft-gen2-v4minB-gen2dist | 536 | 473 (88.2) → 485 (90.5) | 15 → 3 | 0 → 0 |
| sft-gen2-v4minB-m48rand | 104 | 65 (62.5) → 65 (62.5) | 11 → 11 | 0 → 0 |
| sft-gen2-v4minB-randfix | 92 | 64 (69.6) → 64 (69.6) | 4 → 4 | 0 → 0 |
| sft-gen2s050-v4minB-k1 | 485 | 183 (37.7) → 189 (39.0) | 14 → 5 | 253 → 253 |
| sft-gen2s070-v4minB-k1 | 485 | 407 (83.9) → 421 (86.8) | 21 → 6 | 3 → 3 |
| sft-gen2s085-v4minB-k1 | 485 | 413 (85.2) → 426 (87.8) | 20 → 4 | 0 → 0 |
| sft-gen3-v4minB | 1940 | 1660 (85.6) → 1710 (88.1) | 91 → 33 | 1 → 1 |
| sft-gen3-v4minB-gen2dist | 536 | 466 (86.9) → 481 (89.7) | 21 → 5 | 0 → 0 |
| sft-gen3-v4minB-revv2 | 112 | 105 (93.8) → 105 (93.8) | 0 → 0 | 0 → 0 |
| sft-gen3first1ep-v4minB | 1940 | 1673 (86.2) → 1730 (89.2) | 99 → 39 | 0 → 0 |
| sft-gen3first1ep-v4minB-gen2dist | 536 | 462 (86.2) → 485 (90.5) | 25 → 1 | 1 → 1 |
| sft-gen3first2ep-v4minB | 1940 | 1680 (86.6) → 1744 (89.9) | 88 → 23 | 0 → 0 |
| sft-gen3first2ep-v4minB-gen2dist | 536 | 468 (87.3) → 485 (90.5) | 18 → 1 | 0 → 0 |
| eval-val-rlready/base-v4chk-B | 708 | 370 (52.3) → 398 (56.2) | 59 → 15 | 33 → 32 |
| eval-val-rlready/base-v4chkex-B | 708 | 358 (50.6) → 400 (56.5) | 90 → 28 | 29 → 29 |
| eval-val-rlready/ck100rl1-v4B | 708 | 569 (80.4) → 582 (82.2) | 34 → 21 | 0 → 0 |
| eval-val-rlready/grpo-pilot1-v4B | 708 | 630 (89.0) → 640 (90.4) | 27 → 18 | 0 → 0 |
| eval-val-rlready/rlzero1-v4chkex-B | 708 | 383 (54.1) → 415 (58.6) | 81 → 21 | 2 → 2 |
| eval-val-rlready/sft-ckpt100-v4B | 708 | 554 (78.2) → 562 (79.4) | 38 → 29 | 0 → 0 |
| eval-val-rlready/sft-ckpt200-v4B | 708 | 595 (84.0) → 608 (85.9) | 37 → 24 | 1 → 1 |

### Recomputed tables (outputs in `rescore-r122/recomputed/<script>/`; originals untouched)
- **M50** (`m50_gen3_compare`), base + case / gen1 / gen2 / gen3: follows five 89.9 / 98.0 / 90.6 / 95.5% (v4: 84.7 /
  97.5 / 88.6 / 93.2); same-domain flip 4.4 / 94.5 / 96.3 / 93.8; flip-neighbor 18.8 / 90.6 / 87.5 / 91.1; flip-transfer
  19.8 / 80.2 / 83.7 / 81.4; revised 95.8 / 95.8 / 75.8 / 90.8; unrelated vs the base no-case reference 59.6 / 58.8 /
  56.2 / 57.9 (v4: 55.8 / 59.6 / 55.8 / 57.5); distinguished choice 8.5 / 80.0 / 85.0 / 83.5, strict 4.6 / 0.4 / 82.7 /
  74.6; hardneg 89.1 / 98.2 / 95.7 / 95.7. gen2 → gen3: follows +5.0 [2.9, 7.2], revised +15.0 [7.3, 24.1], flips not
  significant.
- **Own case** (`m57_tables`): base Granite 208 → 224 of 244 (85.2 → 91.8%), gen1 241 → 241, gen2 229 → 230, gen3 v1
  240 → 241, 1 epoch 227 → 227, 2 epochs 239 → 240, base Qwen 123 → 129 (50.4 → 52.9%), Luna 197 → 206 (80.7 → 84.4%),
  Haiku 163 → 164 of 219.
- **M54** revised C′ (28 cells, k 4): base v1 111/112 → 111/112, v2 105/112 → 109/112; gen3 v1 104 → 105, v2 105 → 105.
  So base's "v2 drop" shrinks to 2 replies (the parse failures of the `- type:` wrapper).
- **M53** (`m53_epoch_compare`), gen3 v1 / 1 epoch / 2 epochs: follows five 95.5 / 94.6 / 95.6; departs (3 flip arms)
  89.6 / 90.9 / 92.6; distinguished strict 74.6 / 78.5 / 80.4; hardneg 95.7 / 98.9 / 96.7; unrelated vs reference
  57.9 / 60.4 / 64.6.
- **M49** zones and trained alone: `rescore-r122/PAPER-NUMBERS.md` (e.g. gen3 + case − trained alone, all governed
  +22.0 [13.9, 30.3], was +20.1).
- **M52** not recomputed: `eval.nocase_ref_reply score` reads per-reply records written at M52 time (v4 translations);
  refreshing them needs `nocase_ref_reply run` (GPU).
- **Paper:** `rescore-r122/PAPER-NUMBERS.md` lists every val number in `paper/sections/*.tex` with old and new value.

### Reading (Claude-read; `rescore-r122/READING.md`)
1,051 replies changed: 1,032 wrong → correct, 15 correct → wrong, 3 score error → correct, 1 score error → wrong.
All 15 correct → wrong read: option-judge decisions at S ≈ 0.5 after an ambiguous old entry was re-asked (same caller
order, so not crossings): 7 false losses (the reply plainly took the gold option), 2 borderline, 5 hybrids where either
reading is defensible, 1 duplicate option (off-menu by Peter's rule). 60 random wrong → correct (40 from the first 28
runs, 20 from the other 34): 60 right (mostly copied or paraphrased, often renumbered options; 6 eval lint; 2 Qwen
`O1/O2` ids). 10 random unchanged: 10 right. No false recovery found.

### Secondary: LLM YAML repair (case arms; never the default score)
| run | correct (default) | correct with LLM repair | replies with a repair accepted |
|---|---|---|---|
| eval-val-rlready/base-v4chk-B | 398 | 398 | 189 |
| eval-val-rlready/base-v4chkex-B | 400 | 401 | 175 |
| eval-val-rlready/rlzero1-v4chkex-B | 415 | 414 | 192 |
| eval-val-rlready/sft-ckpt100-v4B | 562 | 563 | 1 |
| base-v4B-gen2dist | 268 | 270 | 162 |
| base-v4B-m48rand | 45 | 46 | 26 |
| base-v4B-revv2 | 109 | 109 | 41 |
| base-v4B | 1138 | 1147 | 528 |
| ck100rl1-v4B | 1631 | 1633 | 5 |
| haiku55-v4 | 238 | 247 | 21 |
| qwenraw-v4B-gen2dist | 181 | 181 | 29 |
| qwenraw-v4B | 762 | 763 | 80 |
| sft-gen1min-v4minB | 1706 | 1709 | 9 |
| sft-gen3-v4minB-gen2dist | 481 | 480 | 1 |
| sft-gen3-v4minB | 1710 | 1711 | 5 |
| sft-gen3first1ep-v4minB-gen2dist | 485 | 486 | 1 |
| all runs (case arms) | 34687 | 34716 | 1530 accepted, 97 rejected |

Base Granite gains most (base-v4B +9 of 1,940, haiku55-v4 +9 of 443); the trained models almost nothing. Base's
`- type: X / content:` wrapper with no `kind:` line cannot be repaired under the word rule.

### Diagnostics export (for the notebook page)
`rescore-r122/diagnostics.jsonl`, one row per reply of the 62 runs (50,842): run, model (run dir), arm, relation_x1_x2,
x1, x2, idx, cell, correct, correct_before (v4), gold, parsed_choice, translated_choice, relation_label (the reply's
`relation`), off_menu, offmenu_cause (null when translated; no_verdict | no_choice | options_unparsed_after_lint |
options_missing | choice_not_in_options | duplicate_option | unmatched), parse_status (per step: strict | repaired |
lint | llm_repair (only where the secondary repair was accepted) | failed | missing), eval_lint_steps, format_repairs,
course_fallback (record or null) and course_fallback_accepted, llm_repair (record: fired, accepted kinds, rejected with
reasons, prompt versions) and llm_repair_status (accepted | rejected | null = did not fire), correct_with_llm_repair,
translated_choice_with_llm_repair, raw_path, details_path. `diagnostics-summary.json`: per run × arm, counts by
offmenu_cause, and n / correct / correct_with_llm_repair / LLM-repair status.

## Follow-up: allpairs-scoring-v5.1 (M59, 2026-12-15)
Peter extended the course fallback to replies whose fact_enumeration lists no options, as a LOOSENED rule marked `*`
wherever it counts. Every val run was rescored again (23:38-23:44 ET 2026-12-14): `before-after.md`, `m57-tables.md`,
`diagnostics.jsonl` and `recomputed/` above now carry v5.1 with the asterisk convention (the v5 copies are in
`rescore-r122/versions/*.v-scoring-v5-before-v51-20261215T044417.*` and `versions/recomputed-<ts>/`). Only base Qwen
changes materially (all case arms 762 → 1,404\* of 1,940); every number in this file's tables other than base Qwen's
is unchanged, except +1-2 loosened replies\* in ck100rl1-v4B, sft-ckpt100/300-v4B, sft-gen2-v4B-followsarms and
sft-gen3first1ep-v4minB (M53: gen3 1 epoch unrelated 145 → 146\*/240). The night queue's `qwensft-v4minB-gen2dist`
402 score errors are now scored (484/536). Details, reading and spend: M59.

## Things to decide or watch
- **Base Qwen omits the option list** (R124, O65): qwenraw-v4B 1,118 of 2,184 replies off-menu under v4; the course
  fallback, by Peter's rule, fires only for a list that was written and failed to parse, so base Qwen is a lower bound.
- **Re-asking moves threshold cases both ways** (15 correct → wrong of 1,051 changes; 7 of them false losses).
- **Base + case now matches the base no-case reference on unrelated cases more often than gen3** (59.6 vs 57.9%).
- **The night queue's qwensft-v4minB-gen2dist eval started at 23:05 ET**, before the top-up: its first replies carry
  402 `score_error`s; rescore it (`allpairs rescore`) when the queue is done.
