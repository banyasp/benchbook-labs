# M68 · 2026-12-15 · Jev judge efficiency: where the calls go, and what can be cut

**Status: COMPLETE** (2026-12-15, 4:15-4:36 PM ET, Claude subagent; Peter ~4:30 PM ET asked "is there a way we can make
our Jev calls more efficient?"). **No live judge call, no paid LLM call, no GPU.** Every judge answer was read from the
existing cache (opened read-only); the profiler removes `OPENROUTER_API_KEY` from its environment and patches httpx and
socket connects to raise. It never misses the cache on these runs (0 stub answers in 8,736 replies). No scorer file
was edited. Test results were not read.

## Data
- Four full val runs, 2,184 replies each (box only): `results/pairs-v1/eval-val/{sft-gen3s1-v4minB, sft-gen3-v4minB,
  base-v4B, qwensft-v4minB}/{samples.jsonl,raw/}`. Scoring as stored: allpairs-scoring-v5.1.
- Judge cache `results/judge_cache.sqlite` (read-only); cost log `results/costs/judge-calls.jsonl` (per-call
  `usage`).
- OpenRouter Decisions API docs (https://openrouter.ai/docs/api-reference/decisions, read between 4:15 and 4:35 PM ET; the schema
  guide URL returned 404).

## Code and commands
`code/eval/analysis/jev_profile.py`. It runs the real path (`eval.allpairs.score_full` → `scorers.score_reply_detailed`
→ `scorers.rows` → `scorers.alignment.align` / `judge.noul`). The lookup is the real `CachedJudge._lookup`, with
writes turned off. Each request is tagged by its call site by wrapping `align`, `rows._resolve_choice` and
`allpairs.course_fallback` in the profiler's own process. From `code/`:

    ../.venv/bin/python -m eval.analysis.jev_profile calibrate        # -> results/analysis/m68-jev-profile/calibration.json
    ../.venv/bin/python -m eval.analysis.jev_profile profile --run sft-gen3s1-v4minB --run sft-gen3-v4minB --run base-v4B --run qwensft-v4minB
    ../.venv/bin/python -m eval.analysis.jev_profile report           # -> report.json / report.txt
    ../.venv/bin/python -m eval.analysis.jev_profile deep             # -> deep.json (options a, b, d, e, f)
    ../.venv/bin/python -m eval.analysis.jev_profile headline-check --run ... (same four)   # -> headline_check.json

Outputs are in `results/analysis/m68-jev-profile/`. The small JSON files are committed. `calls.jsonl` (403 MB, holds
reply and key texts) and `samples.jsonl` stay on the box.

## How cost is estimated (and checked)
- **Price.** $4.2e-8 per input token, from `usage.cost / usage.input_tokens`. Output tokens are billed $0. VERIFIED:
  `calibrate` gives `usd_per_input_token` 4.2e-08.
- **Tokens per call.** API input tokens ≈ 281.9 + 1.145 × (o200k tokens of the rendered choice prompt), and ≈ 326.6 +
  0.982 × for noul. This is a least-squares fit on 776 ten-second windows of the gen3 seed-1 eval run (12:04-15:09 UTC),
  using the windows where every billed call has its cache entry. VERIFIED (`calibration.json`): split-half
  observed/predicted is 0.9998, and the median per-window error is 0.94%. o200k (tiktoken) is a proxy, since Jev's own
  tokenizer is unknown. The intercept (~282 tokens) is a fixed per-call overhead: the Decisions wrapper, JSON keys and
  the "None of these" criterion.
- **Calls in a fresh eval.** These are the first occurrence of each rendered prompt within the run, plus
  same-batch duplicates (`CachedJudge.choice_many` sends a batch's misses together), plus >25-candidate chunks (never
  cached). Later repeats are free.
- **Known-answer check.** The gen3 seed-1 run really paid 33,202 calls, 22,095,712 input tokens and $0.928 (cost log
  in its window). The profiler predicts 33,140 calls, 22,058,565 tokens and $0.9265 (-0.2%). VERIFIED: ad-hoc query
  over `calls.jsonl`, run between 4:28 and 4:35 PM ET. The query restricts to prompts whose cache entry was written during that run;
  this is the query in `deep()` with the window bounded at both ends. Every one of the 33,075 cache entries written in
  that window is reached by re-scoring this run's replies, so nothing else wrote to the cache then. The tokens-per-call
  fit used the same run, so only the call count is an independent check.
- Correction to the brief's premise: calls average **665** input tokens in that run (22,095,712 / 33,202), not ~1,000.
  VERIFIED from the same cost-log window.

## Results: per reply, fresh eval (empty cache), by row (`report.json`)

| row (call site) | feeds | calls/reply gen3 s1 / gen3 / base / Qwen SFT | API tok/call | share of cost (gen3 s1 / base) |
|---|---|---|---|---|
| `align:fact` (fact enumeration; also translates fact ids for consideration rows) | secondary | 10.40 / 10.74 / 12.95 / 9.90 | 586-630 | 49.2% / 42.5% |
| `align:consideration` | secondary | 5.66 / 5.60 / 8.42 / 5.39 | 834-941 | 38.1% / 41.3% |
| `align:option` (option translation → `translated_choice`, `correct`) | **headline** | 2.42 / 2.38 / 4.11 / 2.32 | 519-537 | 10.1% / 11.5% |
| `noul:frame_question/decider/role` | secondary | 0.79 / 0.73 / 2.28 / 0.75 (sum) | 374-408 | 2.5% / 4.7% |
| `choice_text` (choice id not in the reply's list) | **headline** | 0.001-0.001 | ~500 | ~0% |
| `course_fallback` (v5.1, incl. loosened*) | **headline** | ≤ 0.001 | ~560 | ~0% |
| total | | **19.27 / 19.44 / 27.76 / 18.36** | 642-692 | $/reply 5.20e-4 / 5.28e-4 / 8.07e-4 / 4.98e-4 |

- `now`, `flip_conditions` and `course` (noul) made no calls. For format v4 replies the key has no `now`/`course`, and
  the verdict has no flip_conditions. VERIFIED: no such tags in `calls.jsonl`.
- `context` is empty on every call (0 non-empty). VERIFIED: `deep.json` `context_nonempty`.
- The R122 two passes are not duplicates. The row pass asks each key item against the reply's items; the column pass
  asks each reply item against the key's items. Both feed S = √(R·C) (PDF p. 21). The repeated prompts are
  **within-reply repeats**: copied fact lists make row and column prompts identical. The cache already answers these
  for free: 17,443 of 59,519 requests in gen3 s1 (`dup_later`). Only 65 same-batch duplicates in gen3 s1 were really
  paid twice. VERIFIED (`deep.json`, ad-hoc check above).
- **Headline rows are 10-11.5% of judge spend.** RECORD + VERIFIED below: `correct` reads only the option alignment,
  the choice-text call and the course fallback.

## Options, measured

| option | judge spend saved | effect on reported numbers | evidence |
|---|---|---|---|
| **(c) headline rows only at eval time; reasoning rows on a fixed subsample** (e.g. sample idx 0 of k = 4) | headline only: **88.5-90.2%**; with reasoning rows on 25%: **66.4-67.6%** | `correct`, `translated_choice`, `off_menu`, `offmenu_cause`, `loosened`, `correct_without_loosened` and `course_fallback` are **identical on 8,736 of 8,736 replies**. Fact, consideration and frame rows exist only on the subsample (wider CIs); they are None elsewhere. | VERIFIED `headline_check.json`: StubJudge garbage for every non-headline call → 0 differences in every field. Negative control (garbage on headline calls too, gen3 v1): 368 `correct` and 457 `translated_choice` differ, so the check has power. |
| **(a) code-first exact text** (per request: normalized item text equals exactly one candidate → one-hot, no call) | facts 7.1% / 7.0% / 0.7% / 6.5% of run cost (gen3 s1 / gen3 / base / Qwen SFT); options ≤ 0.4%; considerations 3.0-3.3% | Facts: the judge agreed with the text on 34,208 of 34,208 requests; the fact translation changed in 0 groups (4 groups changed a count row in gen3 v1, 1 in base, 1 in Qwen SFT). Considerations: **not safe**. The judge disagreed on 2.5% (e.g. 68 / 2,538), and the alignment changed in 31-37 groups per run. | VERIFIED `deep.json` (`exact_*`). Savings are small because most exact-text requests are already free within-reply repeats. |
| **(d) skip the column pass when the row pass is decisive** (every key row's argmax ≥ 0.9, distinct) | options 3.5-4.1%; facts 1.7-6.9%; considerations 2.9-8.3% | Option translation changed in 2 / 3 / 2 / 10 groups per run. That touches the headline, and it departs from the PDF's two-pass design. | VERIFIED `deep.json` (`rowdecisive_*`). Not recommended. |
| (a′) near-exact (StubJudge similarity ≥ 0.9, one candidate) | options 0.2-1.5%; facts 2.0-9.1% | Option translation changed in 6-15 groups per run. Not recommended. | VERIFIED `deep.json` (`near_*`). |
| **(e) several questions per Decisions request** (e.g. one row pass = one request with n questions) | ceiling ≈ the fixed overhead: 39-43% of tokens, if the ~282-token overhead is billed per request, not per question | Unknown. It changes Jev's input, so cached answers do not carry over. Re-validation is needed, and past val runs would need rescoring for like-for-like. | The docs say one request may carry several questions on one shared `state`, with "one generation with one bill". Whether the overhead repeats per question is UNVERIFIED. It needs ~2 paid calls (< $0.001) with Peter's approval. No prompt caching was ever reported: 0 `cached_tokens` in 1.93 M logged calls. |
| (b) trim per-call text | instruction text 9.8-10.5% of tokens; `context` is already empty | Any change rewrites every cache key and changes judge behaviour, so all past runs need rescoring. Consideration items carry their fact texts ("rests on: …"; 834-941 tok/call), and dropping them would change what counts as the same consideration. | VERIFIED shares (`deep.json`); effect on accuracy not measured. |
| (f) cache gaps | >25-candidate requests go uncached through `CachedJudge.choice_many` (6-7 requests per run, re-paid on every rescore); in-flight duplicates under concurrency ~0.2% | negligible $ | VERIFIED counts (`deep.json` `uncached_chunked`); INFERRED that the remaining 62 unexplained gen3 s1 calls are concurrent misses of one prompt. |

## Cost of test read 1 (RECORD: ~14,300 replies per model; INFERRED: same per-reply mix as val, empty cache)
- Full scoring as now: SFT Granite **$7.43-7.55**, Qwen SFT **$7.12**, base Granite **$11.53** per model. That is more
  than the $7.22 credit (RECORD) for any one model.
- Headline only: **$0.72-0.75** (SFT), **$1.32** (base).
- Headline plus reasoning rows on 1 of 4 samples: **$2.32-2.44** (SFT), **$3.88** (base).
- Cross-run reuse lowers these. 19% of gen3 seed 1's first-occurrence calls were already cached from gen3 seed 0
  (7,863 of 40,938; VERIFIED ad-hoc). Test X1s are new, so the first model scored gets little of that.

## Recommendations (ranked by savings ÷ risk; each needs Peter's approval; no scorer was changed)
1. **(c) Headline-only judge at eval, reasoning rows on a fixed 25% subsample.** Saves ~67% (90% with no reasoning
   rows). Headline numbers are unchanged (VERIFIED, 8,736 replies). Patch description: add `rows="all"|"headline"` to
   `scorers.score_reply_detailed`. In headline mode skip `facts_enumeration`, `frame_articulation`,
   `considerations_enumeration`, the consideration `mapping_compare` and `verdict_decisive`, and do not build
   `fact_al` / `cons_al`. In `eval.allpairs`, add `--reasoning-rows {all,idx0,none}`. Secondary fields are None outside
   the subsample, and results pages must say "n = subsample". RL rewards are untouched.
2. **(a) Code-first exact text for facts only** (per request, one-hot). Saves 0.7-7% more. Fact translations were
   unchanged in all 4 runs. It adds nothing to the headline once (1) is in, so it is low priority.
3. **(e) Batching: test first.** Two paid calls (< $0.001) tell whether the ~282-token overhead is per request. If it
   is, the ceiling is ~40%. The cost is a re-validation and the loss of cache continuity. Only worth it after (1), and
   only if the reasoning rows stay at full coverage.
Not recommended: (d) and (a′). Both change the headline translation in 2-15 groups per run.

## What would prove this wrong
- A test-read reply mix far from val's would change the per-reply costs. Example: many more base-like replies, which
  cost 8.07e-4 against SFT's ~5.2e-4.
- A fresh run whose billed calls differ much from the profiler's first-occurrence count. The one run checked agrees
  within 0.2%. Checking a second fresh run's cost-log window would test it again; not done.
- Any downstream consumer of `facts_enum` / `considerations_*` / `frame_*` that needs every reply (a figure or a gate)
  would make option (1) cost more than its saving. Not surveyed.
