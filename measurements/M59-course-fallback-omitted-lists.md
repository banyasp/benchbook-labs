# M59 · 2026-12-15 · Course fallback extended to omitted option lists (allpairs-scoring-v5.1, LOOSENED rule*), rescore of every val run, diagnostics page

**Status: COMPLETE** for 64 val runs (51,398 replies; 23:38-23:44 ET 2026-12-14). **PARTIAL** for the night queue's
runs: `qwensft-v4minB-gen2dist` rescored (its 38 HTTP-402 score errors are now scored); `qwensft-v4minB` is scored
v5.1 at run time (it started at 23:38 ET, after the code change) but was still being written; `sft-gen3s1-*` not
started (gen3 seed-1 training comes first). **Update 2026-12-15 ~02:00 ET (main session):** `qwensft-v4minB` finished (01:58 ET) and is rescored v5.1 with `--llm-repair` (logs/rescore-v51.log); exports and pages rerun (logs/m57-*-20261215T07.log, logs/m59-read-20261215T07.log). Per-arm table: `eval.analysis.qwensft_by_arm` -> `results/pairs-v1/eval-val/qwensft-v4minB/by-arm.md`. Still to do: `sft-gen3s1-*`. When the queue logs `eval done <run>`, run `P=8 bash scripts/rescore_v51.sh`
(skips runs already at v5.1), then the export and page commands below, and update this entry.
**Update 2026-12-15 ~1:15 PM ET (Claude subagent): COMPLETE for the night queue too.** `sft-gen3s1-v4minB-gen2dist` (6:18-7:04 AM ET) and `sft-gen3s1-v4minB` (7:04-10:09 AM ET) were scored allpairs-scoring-v5.1 at run time (536 and 2,184 replies, 0 errors); `scripts/rescore_v51.sh` added the secondary `--llm-repair` values at 1:00 PM ET (`correct` changed on 0 replies; logs `logs/rescore-v51-results_pairs-v1_eval-val_sft-gen3s1-v4minB{,-gen2dist}.log`). The same pass covered the new `*-revcomp` and `*-styleswap` runs (M60). The seed-1 results and the seed noise floor are in M62. Export / page reruns for seed 1 are left to the main session (it owns `docs/site/*`).

Peter, 2026-12-15 (~12:45 AM ET by his note): "feel free to extend the course fallback to replies that omit the option
list. but put an asterisk annotation wherever you put those results so that the provenance/data lineage never loses
track of the fact that we had to loosen the rules a bit."

## Rule (allpairs-scoring-v5.1)
v5 (M57) aligned the verdict's `course` to the key's options (one Jev Choice call, argmax accepted at p >= 0.9) only
when the reply wrote an option list that did not parse even after lint. v5.1 fires the same call also when the reply
wrote a `fact_enumeration` that parsed but lists **no options** (no `options:` block, or an empty one; the verdict lists
none either; with the scorer's details: option alignment saw no reply option ids) and the verdict's choice id did not
translate. All models (a rule, not a Qwen special case). A reply with no `fact_enumeration` at all is not covered.
Every other reply scores exactly as in v5 (checked: every v5 → v5.1 change is a loosened reply, apart from the 38
score errors above).

Provenance per reply (`samples.jsonl`): `course_fallback.rule` = `"omitted"` (v5: `"unparsed"`),
`course_fallback.reason` = `"options omitted (loosened rule*)"`; when accepted `loosened` =
`["course_fallback_omitted_options"]`; `correct_without_loosened` = the v5 score (0: off-menu). `diagnostics.jsonl`
carries `loosened`, `correct_without_loosened`, `course_fallback_rule`, `scoring`.

**Asterisk convention** (`code/eval/analysis/loosened.py`): every table or figure number that counts a loosened reply
gets a trailing `*` and a bracket `[L loosened, C correct; without them k'/n]`; the number without them is the v5 rule.
Applied in `before-after.md`, `m57-tables.md`, the recomputed M49-M53 outputs (`recomputed/`, inline `\*` on every
number that differs from a strict re-run, strict lines footnoted; index `recomputed/LOOSENED.md`), and the notebook
page `docs/site/diagnostics.html` (toggle to the strict rule).

## Code
- `code/eval/allpairs.py`: `SCORING` = allpairs-scoring-v5.1; `options_omitted`, `OMITTED_REASON`, `LOOSENED_OMITTED`;
  `course_fallback(..., details)` with `rule`; `score_fields` adds `loosened`, `correct_without_loosened`. Old file
  `code/eval/versions/allpairs.v-before-scoring-v5.1.py`. Tests (`code/eval/tests/test_eval.py`, old copy in
  `tests/versions/test_eval.v-before-scoring-v5.1.py`): `test_allpairs_course_fallback_omitted_options_is_loosened`
  (missing / empty / null options block, with and without details, listed options, no fact_enumeration, p < 0.9) and
  the v5 test updated. `cd code && ../.venv/bin/python -m pytest -q bench scorers eval --ignore-glob='*/versions/*'
  -p no:cacheprovider` → 99 passed.
- `scripts/rescore_v51.sh` (night-queue runs only after `eval done <run>`), `code/eval/analysis/loosened.py` (new),
  `m57_rescore_compare.py` (v5.1 rows, asterisks, `changed-v51.jsonl`, export fields), `m57_tables.py` (asterisks),
  `m57_recompute.py` (strict re-run through `loosened.strict_view`, inline marking; old copies in
  `code/eval/analysis/versions/m57_*.v1-*.py`), `m59_loosened_read.py` (reading sample).
- Page: `docs/site/build_diagnostics.py` → `docs/site/xdata/diag/` (agg.json 49 KB + 10 example files, 1.09 MB in
  all), `docs/site/diagnostics.html`, `apply_nav.py` (Results group; old copies in `docs/site/versions/*-diagnostics*`).

## Data
Every `samples.jsonl` under `results/pairs-v1/eval-val/` and `eval-val-rlready/` (val; nothing on test). Before: each
run's `versions/samples.20261215T04*-before-rescore.jsonl` (v5) and `versions/details-allpairs-scoring-v5-*`. M57
outputs before this change: `rescore-r122/versions/*.v-scoring-v5-before-v51-20261215T044417.*`,
`rescore-r122/versions/recomputed-<ts>/`.

## Commands
```
P=8 bash scripts/rescore_v51.sh                                      # = eval.allpairs rescore --llm-repair per run
PYTHONPATH=code .venv-evals/bin/python -m eval.analysis.m57_rescore_compare
PYTHONPATH=code .venv-evals/bin/python -m eval.analysis.m57_tables
PYTHONPATH=code .venv/bin/python -m eval.analysis.m57_recompute
PYTHONPATH=code .venv-evals/bin/python -m eval.analysis.m59_loosened_read
PYTHONPATH=code .venv-evals/bin/python docs/site/build_diagnostics.py && python3 docs/site/apply_nav.py
```

## LLMs in the loop
- Judge: Jev 1.14 (`openrouter/typesafe/jev-1.14`) through CachedJudge: the new course-fallback calls (everything else
  came from the cache).
- Secondary only: GPT-6 Luna (Bedrock) LLM YAML repair, cached; 18 new calls (qwensft gen2dist, grok pilot).
- Claude-read: the 45-reply reading below.

## Spend
Jev, `results/costs/judge-calls.jsonl` lines after 1,785,533 (04:38:49-04:44:44 UTC): 1,656 calls, **$0.043** (includes
the night queue's concurrent qwensft eval calls; not separable). Luna repair: 18 calls (~$0.01, price-table estimate).

## Results

### Fallback counts (all 64 runs)
Fired on 1,345 replies, accepted on 1,219 (1,169 at p >= 0.95, 50 in [0.90, 0.95)); 126 below 0.9 stay off-menu.
Accepted per run: qwenraw-v4B 973 (case arms 817 + control 156), qwenraw-v4B-gen2dist 223, qwen35-v4A 16 (control
only), ck100rl1-v4B 2, sft-ckpt100-v4B 2, sft-ckpt300-v4B 1, sft-gen2-v4B-followsarms 1, sft-gen3first1ep-v4minB 1.
Of the 1,219, 923 count correct, 296 wrong. No other run changed.

### All case arms per run (control excluded), v5 → v5.1, with and without the loosened replies
| run | n | v5 as scored | v5.1 as scored | loosened replies (correct) | v5.1 without them |
|---|---|---|---|---|---|
| qwenraw-v4B | 1940 | 762 (39.3) | 1404 (72.4)\* | 817 (642) | 762 (39.3) |
| qwenraw-v4B-gen2dist | 536 | 181 (33.8) | 338 (63.1)\* | 223 (157) | 181 (33.8) |
| ck100rl1-v4B | 1940 | 1631 (84.1) | 1633 (84.2)\* | 2 (2) | 1631 (84.1) |
| sft-ckpt100-v4B | 1940 | 1613 (83.1) | 1615 (83.2)\* | 2 (2) | 1613 (83.1) |
| sft-ckpt300-v4B | 1940 | 1728 (89.1) | 1729 (89.1)\* | 1 (1) | 1728 (89.1) |
| sft-gen2-v4B-followsarms | 848 | 676 (79.7) | 677 (79.8)\* | 1 (1) | 676 (79.7) |
| sft-gen3first1ep-v4minB | 1940 | 1730 (89.2) | 1731 (89.2)\* | 1 (1) | 1730 (89.2) |
| qwensft-v4minB-gen2dist | 536 | 453 (84.5), 38 score errors | 484 (90.3) | 0 | 484 (90.3) |

Unchanged (0 loosened): base Granite, gen1, gen2, gen3 v1, gen3 2 epochs, Luna, Haiku, Qwen guided, every other run.

\* includes replies scored by the loosened omitted-option-list fallback; bracketed columns give their count and the
number without them (= v5).

Base Qwen per arm (qwenraw-v4B, v5.1\* / without loosened): own case 233/244 (95.5)\* / 129 (52.9); neighbor 169/180
(93.9)\* / 99 (55.0); transfer 145/156 (92.9)\* / 79 (50.6); cross-domain neighbor 120/128 (93.8)\* / 67 (52.3); non-flip
edit 146/148 (98.6)\* / 80 (54.1); cross-domain non-flip 84/84 (100.0)\* / 41 (48.8); revised 100/120 (83.3)\* / 55
(45.8); in-domain flip 67/272 (24.6)\* / 33 (12.1); flip-neighbor 99/192 (51.6)\* / 52 (27.1); flip-transfer 96/172
(55.8)\* / 49 (28.5); unrelated vs key 145/244 (59.4)\* / 78 (32.0) (vs the base-Qwen no-case reference on the M48-far
cells: 140/240 (58.3)\* on the page); no case 155/244 (63.5)\* / 50 (20.5). gen2dist: distinguished choice 74/260
(28.5)\*, strict 41/260 (15.8)\*, hard negatives 264/276 (95.7)\* (page). Every value is in `before-after.md` and the page.

### Recomputed M49-M54 and the paper
Only one recomputed output changes: M53 (`recomputed/m53_epoch_compare/`), gen3 1 epoch unrelated vs the base
reference 145 → 146\*/240 (60.4 → 60.8%\*) and the paired effects that use it (marked inline; strict = v5 values).
M49, M50, M50-distinguished, M54 and every number in `PAPER-NUMBERS.md` are unchanged.

### Reading (Claude-read, 45 loosened replies; `rescore-r122/loosened-reading-sample.jsonl`)
Sample (seed 0): all 7 Granite-family loosened replies, 4 qwen35-v4A, 2 per arm of qwenraw-v4B, 1 per arm of
qwenraw-v4B-gen2dist, 8 with p in [0.90, 0.95) (lowest 0.90).
- **43 of 45: the course plainly names the placed option** (often word for word, e.g. qwenraw same_domain_flip
  c379d0f0-E5 / pm1 #3 "rejects the likelihood of a major Arab-Israeli outbreak"; or a clear paraphrase,
  "cease transmitting immediately" = prohibits, 9f9f32d9-E3 / st1 #0). All 8 near-threshold replies (0.90-0.94) are
  placed right except the hybrid below.
- **1 borderline** (credited right): sft-ckpt100-v4B transfer_flip 7fc0ec06-E3 / pm6 #0 (p 0.96): "present a proposed
  shift to greater military training emphasis ... to the senior leader for approval"; the direction is the key's
  option, the act is a proposal upward.
- **1 hybrid** (scored wrong either way): qwenraw-v4B control 1fb02de5-E4 #0 (p 0.93): "decline to authorize the
  immediate publication ... and instead refer the matter to independent counsel"; placed on "withhold", "ask counsel"
  fits at least as well; the key is "disclose".
- No false recovery found.
- **Base Qwen's choice id does not carry the decision when it lists no options:** in 575 of the 1,219 accepted
  replies (47.2%) the choice id differs from the option the course names (e.g. choice `LIVE-O1`, course "rank Japanese
  traffic above German", the key's O2: 619870ec-E9 / st1 #2). Its ids are invented without a list, so an id-only score
  would be chance-level; the course text is what it decided.
- **Below the threshold:** 126 fired replies stay off-menu; one has a course identical to the key's option text
  (qwenraw-v4B self b624e549-E1 #0, p 0.87). An exact-text pre-pass for the course (as R98 for lists) would place it;
  not built (a further rule change, Peter's call).
- gen3's omitted lists (O65: 18 of 300) are in its no-case control replies, which write no verdict choice, so the
  fallback cannot apply (76 of the 77 such replies in sft-gen3-v4minB are control replies; the other one was fired and
  fell below 0.9).

### Diagnostics page
`docs/site/diagnostics.html` (Results group): rows = 15 relationship rows (M50 pooling and metrics), columns = base
Granite, gen1, gen2, gen3 v1, gen3 1 epoch, gen3 2 epochs, base Qwen, Qwen SFT (partial: gen2dist only), Luna, Haiku
(gen3 seed 1 is added automatically once scored). Hover: failures by cause, course-fallback and lint counts, LLM repair
(secondary), scoring version, runs; click: up to 3 examples per cause + 2 right + 3 loosened per cell with excerpts and
raw paths. Tested headless (Chromium headless shell from the Playwright cache, local http.server): table renders (141
cells), a synthetic mouseover shows the tooltip with the expected breakdown (base Qwen own case 233/244*, 107
loosened, without them 129/244), click loads 11 examples, the strict toggle shows 129/244; screenshots checked by eye.

### Addendum 2026-12-15 ~4 PM ET (Claude): base Granite vs base Qwen bar chart on Home
Status: complete. Code: `PYTHONPATH=code python3 docs/site/build_barcharts.py` (chart id `brief-bases`; no LLM, no GPU,
val only). Data: `results/pairs-v1/eval-val/{base-v4B,qwenraw-v4B}{,-gen2dist}/samples.jsonl`; unrelated arm on the
M48-far cells against each model's own base F/K-prefilled no-case reference (base Granite adds its -randfix / -m48rand
replies), never `correct` (R137). The counts reproduce the per-arm values above (e.g. base Qwen own case 233/244* /
129/244; unrelated 140/240*). New in this read: base Qwen's unrelated arm without the loosened rule, 75/240 (31.2%)
[24.6, 37.9], and 95% X1-cluster bootstrap intervals for every bar (no seed term: base models). LLMs in the loop: none
(the Jev Choice alignments are the saved ones in the samples).
