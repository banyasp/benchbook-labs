# M57 · 2026-12-14/15 · Rescore of every val run: judge-cache fix (R122), eval lint, course fallback (allpairs-scoring-v5)

**Status: PARTIAL: 28 of 62 val runs rescored (15,046 replies); the other 34 are back on allpairs-scoring-v4.**
The rescore ran 22:09-22:59 ET 2026-12-14; **OpenRouter credits ran out at 22:49:46 ET (HTTP 402 "Insufficient
credits")**, so every Jev call after that failed. The 34 runs that hit the 402 had their partial v5 `samples.jsonl` and
`details/` moved into `versions/` (`samples.<ts>-partial-v5-openrouter402.jsonl`, `details-partial-v5-openrouter402-<ts>/`)
and their v4 files put back (`rescore-r122/RESTORE-402.log`, script `rescore-r122/restore402.py`), so no run is left
half-scored. sft-gen3-v4minB got back its complete first v5 pass (03:09-03:18 UTC; no secondary or diagnostic fields).
To finish once credits are added (all answers obtained so far are cached; the remaining fresh calls should cost about
$5): `P=10 bash scripts/rescore_r122.sh` (skips the 28 finished runs), then the three analysis commands below.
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
  03:59 queue done. Each restart made another copy of a run's details/ in versions/; the v4 copy is the earliest
  `details-allpairs-scoring-v4-20261215T*`.

## Results (the 28 finished runs)

### n >= 7 reuse check (R122 fix)
300 distinct reused 7+-candidate entries sampled from the 1,000-entry reservoir of the sft-gen3-v4minB pass (17,865
reuses), re-asked fresh (`m57_old7plus_check`): **299/300 argmax agree**. The one disagreement (fact alignment, 7
candidates, "Mission analysis places the Commander's area of influence ...") is a near tie between a candidate and
"none" (old 0.47 / 0.49, fresh 0.57 / 0.40); a crossed entry cannot move mass to or from "none", so it is judge noise,
not a crossing. Median |Δp| at the old argmax 0.00, max 0.09. Output `rescore-r122/old7plus-check.{jsonl,json}`.

### Judge cache (CachedJudge.stats)
sft-gen3-v4minB first pass: 12,107 label hits, 26,640 old entries reused (17,865 with 7+ candidates), 13,528 old
entries ambiguous and re-asked, 13,808 fresh. Summed over every completed rescore manifest (includes the small runs
done twice and the 34 runs that ended in 402s): 445,826 label hits, 477,439 old reused (327,390 with 7+), 234,549
ambiguous, 148,095 fresh.

### Spend
Jev (OpenRouter): 173,812 successful calls between 03:08 and 03:49:46 UTC, **$5.11** (`results/costs/judge-calls.jsonl`
`usage.cost`; includes the 300-entry check and the 379 calls of the stray first start; the night queue was training,
not calling the judge). GPT-6 Luna (Bedrock, secondary LLM repair): 2,408 calls, **$0.96** (price-table estimate,
`rescore-r122/llm-repair-provenance.jsonl`; 18 Bedrock ValidationException errors, recorded as rejected repairs).
Total about $6.07.

### All case arms per run (no-case control excluded; v4 as scored → v5)
The random (unrelated) arm's `correct` here is against the answer key; its reported metric is agreement with the base
no-case reference (the M50 tables, to recompute). `rescore-r122/before-after.md` has every arm of every run.
sft-final-v4bare and sft-final-v4minB-followsarms write no verdict in any reply (unchanged).

| run | n (case arms) | correct v4 → v5 | off-menu v4 → v5 | no choice |
|---|---|---|---|---|
| base-v4B-gen2dist | 536 | 256 (47.8) → 268 (50.0) | 37 → 5 | 27 → 27 |
| base-v4B-m48rand | 104 | 44 (42.3) → 45 (43.3) | 19 → 18 | 2 → 2 |
| base-v4B-randfix | 92 | 44 (47.8) → 48 (52.2) | 15 → 8 | 2 → 2 |
| base-v4B-revv2 | 112 | 105 (93.8) → 109 (97.3) | 4 → 0 | 2 → 2 |
| ck100rl1-v4B | 1940 | 1581 (81.5) → 1631 (84.1) | 101 → 42 | 2 → 2 |
| ck100rl1-v4B-randfix | 92 | 56 (60.9) → 55 (59.8) | 9 → 10 | 0 → 0 |
| grpo-pilot1-v4B | 1940 | 1727 (89.0) → 1766 (91.0) | 66 → 23 | 0 → 0 |
| grpo-pilot1-v4B-randfix | 92 | 57 (62.0) → 57 (62.0) | 7 → 6 | 0 → 0 |
| haiku55-v4 | 443 | 230 (51.9) → 238 (53.7) | 25 → 21 | 108 → 102 |
| haiku55-v4-16k-gen2dist | 443 | 253 (57.1) → 254 (57.3) | 32 → 30 | 1 → 1 |
| haiku55-v4-16k-randfix | 81 | 32 (39.5) → 31 (38.3) | 12 → 12 | 0 → 0 |
| luna-v4-gen2dist | 536 | 385 (71.8) → 409 (76.3) | 35 → 9 | 0 → 0 |
| luna-v4-m48rand | 104 | 66 (63.5) → 67 (64.4) | 12 → 11 | 0 → 0 |
| luna-v4-randfix | 92 | 52 (56.5) → 52 (56.5) | 3 → 3 | 0 → 0 |
| luna-v4defer-sub100 | 400 | 296 (74.0) → 304 (76.0) | 14 → 6 | 1 → 1 |
| luna-v4defer-sub100-randfix | 16 | 12 (75.0) → 12 (75.0) | 0 → 0 | 0 → 0 |
| qwen35-guidedA | 1940 | 1400 (72.2) → 1421 (73.2) | 70 → 49 | 63 → 61 |
| qwen35-guidedA-randfix | 92 | 55 (59.8) → 55 (59.8) | 8 → 8 | 4 → 4 |
| qwenraw-v4B-gen2dist | 536 | 176 (32.8) → 181 (33.8) | 261 → 253 | 0 → 0 |
| sft-ckpt100-v4B-randfix | 92 | 50 (54.3) → 51 (55.4) | 15 → 13 | 0 → 0 |
| sft-ckpt300-v4B-randfix | 92 | 51 (55.4) → 51 (55.4) | 7 → 7 | 0 → 0 |
| sft-final-v4B-gen2dist | 536 | 465 (86.8) → 479 (89.4) | 19 → 4 | 0 → 0 |
| sft-final-v4B-m48rand | 104 | 63 (60.6) → 63 (60.6) | 11 → 12 | 0 → 0 |
| sft-final-v4B-randfix | 92 | 50 (54.3) → 50 (54.3) | 11 → 11 | 0 → 0 |
| sft-final-v4bare | 509 | 0 (0.0) → 0 (0.0) | 0 → 0 | 509 → 509 |
| sft-final-v4minB-followsarms | 848 | 0 (0.0) → 0 (0.0) | 0 → 0 | 848 → 848 |
| sft-gen3-v4minB | 1940 | 1660 (85.6) → 1710 (88.1) | 91 → 33 | 1 → 1 |

### sft-gen3-v4minB (gen3 v1) per relationship

| arm | n | v4 | v5 | off-menu v4 → v5 |
|---|---|---|---|---|
| control | 244 | 1 (0.4) | 1 (0.4) | 0 → 0 |
| flip_neighbor | 192 | 161 (83.9) | 175 (91.1) | 17 → 2 |
| neighbor | 180 | 161 (89.4) | 172 (95.6) | 14 → 2 |
| noflip | 148 | 140 (94.6) | 142 (95.9) | 2 → 0 |
| random | 244 | 132 (54.1) | 132 (54.1) | 21 → 20 |
| revised | 120 | 108 (90.0) | 109 (90.8) | 1 → 0 |
| same_domain_flip | 272 | 254 (93.4) | 255 (93.8) | 2 → 1 |
| self | 244 | 240 (98.4) | 241 (98.8) | 1 → 0 |
| transfer | 156 | 141 (90.4) | 146 (93.6) | 7 → 2 |
| transfer_flip | 172 | 133 (77.3) | 140 (81.4) | 15 → 5 |
| xd_neighbor | 128 | 111 (86.7) | 117 (91.4) | 8 → 1 |
| xd_noflip | 84 | 79 (94.0) | 81 (96.4) | 3 → 0 |
| ALL CASE ARMS | 1940 | 1660 (85.6) | 1710 (88.1) | 91 → 33 |

### base-v4B-gen2dist per relationship

| arm | n | v4 | v5 | off-menu v4 → v5 |
|---|---|---|---|---|
| distinguished | 260 | 21 (8.1) | 22 (8.5) | 24 → 5 |
| hardneg | 276 | 235 (85.1) | 246 (89.1) | 13 → 0 |
| ALL CASE ARMS | 536 | 256 (47.8) | 268 (50.0) | 37 → 5 |

### luna-v4-gen2dist per relationship

| arm | n | v4 | v5 | off-menu v4 → v5 |
|---|---|---|---|---|
| distinguished | 260 | 140 (53.8) | 151 (58.1) | 17 → 4 |
| hardneg | 276 | 245 (88.8) | 258 (93.5) | 18 → 5 |
| ALL CASE ARMS | 536 | 385 (71.8) | 409 (76.3) | 35 → 9 |

### sft-final-v4B-gen2dist per relationship

| arm | n | v4 | v5 | off-menu v4 → v5 |
|---|---|---|---|---|
| distinguished | 260 | 202 (77.7) | 208 (80.0) | 11 → 4 |
| hardneg | 276 | 263 (95.3) | 271 (98.2) | 8 → 0 |
| ALL CASE ARMS | 536 | 465 (86.8) | 479 (89.4) | 19 → 4 |

### haiku55-v4-16k-gen2dist per relationship

| arm | n | v4 | v5 | off-menu v4 → v5 |
|---|---|---|---|---|
| distinguished | 235 | 87 (37.0) | 88 (37.4) | 21 → 20 |
| hardneg | 208 | 166 (79.8) | 166 (79.8) | 11 → 10 |
| ALL CASE ARMS | 443 | 253 (57.1) | 254 (57.3) | 32 → 30 |

### qwenraw-v4B-gen2dist per relationship

| arm | n | v4 | v5 | off-menu v4 → v5 |
|---|---|---|---|---|
| distinguished | 260 | 38 (14.6) | 42 (16.2) | 126 → 120 |
| hardneg | 276 | 138 (50.0) | 139 (50.4) | 135 → 133 |
| ALL CASE ARMS | 536 | 176 (32.8) | 181 (33.8) | 261 → 253 |

### Not yet rescored (back on v4; need the rerun)
base-v4B, luna-v4, haiku55-v4-16k, qwenraw-v4B, sft-ckpt100-v4B, sft-ckpt300-v4B, sft-final-v4B, sft-gen1min-v4minB
(+ -followsarms, -gen2dist), sft-gen2-v4minB (+ -gen2dist, -m48rand, -randfix), sft-gen2-v4B-followsarms,
sft-gen2s050/s070/s085-v4minB-k1, sft-gen3-v4minB-gen2dist, sft-gen3-v4minB-revv2, sft-gen3first1ep-v4minB (+ -gen2dist),
sft-gen3first2ep-v4minB (+ -gen2dist), sft-solo-v4minB-nocase, smoke-base-v4B, smoke-sft-v4B, and all seven
`eval-val-rlready` runs. So the M50 / M53 / M54 / own-case tables and the paper numbers cannot be recomputed yet
(`rescore-r122/PAPER-NUMBERS.md` lists every val number with its old value and, where possible, the new one).

### Reading (Claude-read; `rescore-r122/READING.md`)
259 replies changed in the 28 runs: 249 wrong → correct (+3 from score errors), 6 correct → wrong, 1 score error →
wrong. All 6 correct → wrong are option-judge decisions at the threshold after an ambiguous old entry was re-asked
(S moved across 0.5 by 0.01-0.05; same caller order, so not crossings): 3 clear false losses (the reply plainly took
the gold option), 1 borderline, 2 hybrids where off-menu is defensible. 40 random wrong → correct: 40 right (33 cache
fix on copied or paraphrased, often renumbered, options; 5 eval lint; 2 Qwen `O1/O2` ids). 10 unchanged: 10 right.
No false recovery found.

### Secondary: LLM YAML repair (per model, case arms; `diagnostics-summary.json` per arm)
Small: base-v4B-gen2dist 268 → 270 of 536 (162 replies had a repair accepted), base-v4B-m48rand 45 → 46, haiku55-v4
238 → 247 of 443, ck100rl1-v4B 1,631 → 1,633; 0 elsewhere. Base's `- type: X / content:` wrapper with no `kind:`
line cannot be repaired under the word rule.

### Diagnostics export (for the notebook page)
`rescore-r122/diagnostics.jsonl`, one row per reply of the finished runs: run, model (run dir), arm, relation_x1_x2,
x1, x2, idx, cell, correct, correct_before (v4), gold, parsed_choice, translated_choice, relation_label (the reply's
`relation`), off_menu, offmenu_cause (none when translated; no_verdict | no_choice | options_unparsed_after_lint |
options_missing | choice_not_in_options | duplicate_option | unmatched), parse_status (per step: strict | repaired |
lint | llm_repair (only in the secondary) | failed | missing), eval_lint_steps, format_repairs, course_fallback (record
or null) and course_fallback_accepted, llm_repair (record: fired, accepted kinds, rejected with reasons, prompt
versions) and llm_repair_status (accepted | rejected | null = did not fire), correct_with_llm_repair,
translated_choice_with_llm_repair, raw_path, details_path. sft-gen3-v4minB rows (first pass) lack offmenu_cause,
parse_status and the secondary fields. `diagnostics-summary.json`: counts per model × arm × offmenu_cause, and per
model × arm n / correct / correct_with_llm_repair / LLM-repair status.

## Things to decide or watch
- **OpenRouter credits** (Peter): every Jev call fails until topped up; this also hits the night queue's qwensft-* and
  sft-gen3s1-* evals (their replies are kept with `score_error`, `allpairs rescore` fixes them) and the test scoring.
- **Base Qwen omits the option list** (R124; qwenraw-v4B-gen2dist: 248 of 253 off-menu are `options_missing`). The course
  fallback, by Peter's rule, fires only for a list that was written and failed to parse, so Qwen stays a lower bound.
- **Re-asking moves threshold cases both ways** (6 correct → wrong of 259 changes); judge noise at S ≈ 0.5.
