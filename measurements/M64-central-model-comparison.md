# M64 · 2026-12-15 · Central comparison: every candidate model × every val relationship

**Status (2026-12-16, ~3 PM ET, Claude subagent): PARTIAL. Every local model is complete; only API-model slots are
missing.** The local GPU gap-fill queue (9 runs) finished at 2:29 AM ET, and all nine runs are complete (section
"Update 2026-12-16: local gap fill complete" below). What is still missing:
(1) **Gemini 4 Hydrogen**: `gemini4h-v4-16k` has 306 of 2,184 replies, and `gemini4h-v4-16k-gen2dist` was never
started, so it has no distinguished, hard-negative, flip-neighbor or unrelated-vs-reference bar. (2) **Gemini 3.5
Flash-Lite**: `gemini35fl-v4-16k` has 2,044 of 2,184 replies and `-gen2dist` has 46 of 536. The coordinator's brief
says Peter has put Gemini on hold (RECORD, brief of 2026-12-16), so these slots stay missing and are asterisked as
partial runs. (3) **Claude Haiku 5.5**: the 26 M48-replaced unrelated cells are still not runnable, as recorded
below. (4) **SFT trained alone** has the no-case control only, by design (Peter to decide). The earlier status
paragraphs follow, unchanged.

*(Original status of 2026-12-15, kept:)*
**Status: PARTIAL** (written 2026-12-15, 3:24-3:45 PM ET, by a Claude subagent). Complete for 16 of 20 model slots on
the relationships their runs cover; waiting for (1) the gen4 evals (gen4 queue, ~9-10 PM ET), (2) the local gap-fill
runs below (`scripts/central_fill_gpu_20261215.sh`, starts when the gen4 queue logs "gen4 queue done"), (3) the
two Gemini runs, both PARTIAL because the OpenRouter account ran out of credits at ~4:04 PM ET (Gemini 4 Hydrogen
306 / 2,184 replies, stopped; Gemini 3.5 Flash-Lite 2,044 / 2,184 and 46 / 536): resume after a top-up. Rebuild the figure when they land:
`PYTHONPATH=code .venv-evals/bin/python docs/site/build_central.py`, then update this entry. Val only; the test split
was not read.

**Update 2026-12-15 evening (Claude subagent, gen4 ablation; still PARTIAL):** waiting item (1) is done. The gen4 queue
logged "gen4 queue done" at 02:25:29Z (9:25 PM ET); `docs/site/build_central.py` was rerun with the gen4 runs
(`sft-gen4-v4minB`, `-gen2dist`) and fills the gen4 column on every relationship (previous outputs:
`results/pairs-v1/eval-val/central/versions/central.v-before-gen4-20261215.*`, `docs/site/versions/results.v-before-gen4-ablation-20261215.html`).
Every other model's column is unchanged (diff of central.md without the gen4 lines). The rebuild also reran
`unrelated_metrics` (M65; deterministic, previous copy in `unrelated-metrics/versions/`). Items (2) and (3), the local
gap-fill runs (GPU queue running) and the Gemini runs, are still pending. gen4 vs gen3-first per relationship: M60
"gen4 results".

Peter (~3:25 PM ET): "that bar chart would make a wonderful central figure: literally every single candidate model that
we've used as a base model or trained ... (or pulled from Haiku or Luna to participate), so we could see them as
baselines ... the val set for all of the arms evaluated on all of these different candidate models ... side by side".
Updates (~3:35 PM ET): asterisk every bar that is not exactly comparable and say in its tooltip what differs; no cap
on the local gap-fill; Luna spend within reason; add the cheapest current frontier Gemini; unrelated arm as two groups
(vs the base no-case reference and vs the answer key) plus a slot for a copy-rate metric designed elsewhere.

## Where it is
- Page: `docs/site/results.html`, new top section `#central` ("All candidate models, every relationship (val)"):
  interactive grouped bar chart (presets, checkbox legend, relationship grouping by what the model should do /
  measurement order / hardest first, relation-type filters, hover tooltips with counts, interval, runs, cell set and
  every qualification), the full table, "Every asterisk, spelled out", and the run inventory.
- Code: `code/eval/analysis/central_compare.py` (numbers), `docs/site/build_central.py` (page section between
  `<!-- CENTRAL START/END -->`), `docs/site/central.js` + `central.css` (controls). Shared component
  `docs/site/barchart.js` extended backward-compatibly (old copy `docs/site/versions/barchart.v1-before-m64-toggles.js`):
  textures for models that share a hue (`[slot, "h45"|"h135"|"x"]`; slots unchanged), `legend: false`, group bands,
  `rows[].notes`, `BarChart.create` / `chart.update` / `BarChart.swatch`. Colour + texture per model is fixed in
  `barchart.js` MODELS for every chart.
- Outputs (box): `results/pairs-v1/eval-val/central/central.{json,md}`.

## Method
- Scoring allpairs-scoring-v5.1 as stored; k = 4; no choice / off-menu = wrong. Intervals: M63's method
  (`seed_var.cluster_ci`): 95% X1-cluster ratio bootstrap (4,000 draws, seed 0); every trained model (SFT and RL, each
  one run = one seed) adds N(0, 1.81² pts²) (M63 upper bound); base and API models no seed term.
- Reference condition for the asterisks: scaffold v4 (full method + format prompt), mode B, max_tokens 8000, k = 4,
  strict scoring, full cell set, every scheduled reply answered, scored against X1's answer key. A bar that differs in
  any way gets `*`; its tooltip lists each difference. Model-level differences: the v4min prompt (gen1-min, gen2, gen3
  seeds, gen3-first 1 and 2 epochs, trained alone, Qwen SFT; each adapter is tied to its training prompt, M40); API
  models (own hidden reasoning, mode A, no prefill, provider sampling; Haiku max_tokens 16000); base Qwen* (LOOSENED
  omitted-list fallback, M59). Bar-level: answered-only after refusals (Haiku: 8.3-24.6% refused per relationship, each
  exact share in its tooltip and `central.md`), fewer cells, partial runs, and both unrelated groups (another
  reference or metric).
- **Update ~4 PM ET (M65 merged; coordinator):** the unrelated arm now has THREE groups, all asterisked, read from
  M65 (`eval.analysis.unrelated_metrics`, `results/pairs-v1/eval-val/unrelated-metrics/metrics.json`, `figure` block):
  (1) vs the base no-case reference (as below; identical numbers); (2) vs the answer key; (3) **declared copy** = share
  of all replies whose chosen option is the one the reply itself mapped onto the unrelated verdict in
  `fact_mapping.options` (lower is better; tooltip gives the share that maps any option and the strict variant). For
  the API models (Luna, Haiku, both Geminis) group (1) now follows M65: agreement with their OWN plain no-case majority,
  labelled DIAGNOSTIC (no base model, so no R118 reference), on the X1s whose own no-case answer parsed; the
  not_governed share moved to the tooltip. `build_central.py` reruns `unrelated_metrics` when any charted run's
  samples are newer than metrics.json (the previous file is copied to `unrelated-metrics/versions/` first; the 3:51 PM
  file was regenerated once by hand at ~3:55 PM ET without a copy, from the same code, adding Gemini replies only).
- Unrelated arm (original two groups), both on the 60 M48-far cells (main run + `-randfix` + `-m48rand`, first run per cell):
  (a) agreement with the base model's F/K-prefilled no-case reference (R118; Granite family → base Granite's
  `results/nocase-ref/granite-4.2-8b/refs.jsonl`, Qwen family → base Qwen's); for GPT-6 Luna and Claude Haiku 5.5, which
  have no base model, the bar is the share labelled `not_governed` (a different metric, asterisked; their agreement
  with their own plain no-case majority is a tooltip diagnostic only, R118); (b) the same replies against X1's answer
  key (secondary, R137). (c) copy rate: an empty slot, designed by another subagent.
- Cell sets: `cells-val.json` and `cells-val-m48.json` are identical outside the unrelated arm (checked); distinguished
  and hard negative from `cells-val-gen2dist.json` (134 cells).

## Inventory (models × relationships; runs under `results/pairs-v1/eval-val/`)
| model | runs | coverage now | gaps |
|---|---|---|---|
| base Granite 4.2 8B | base-v4B, -gen2dist, -randfix, -m48rand | all 15 groups | none |
| base Qwen 3.5 9B (strict / *) | qwenraw-v4B, -gen2dist | all 15 | none (main run used cells-val-m48: 60 far cells) |
| SFT gen1 final | sft-final-v4B, -gen2dist, -randfix, -m48rand | all 15 | none |
| SFT gen1 ckpt-100 | sft-ckpt100-v4B, -randfix | 13 (no distinguished, hard negative); unrelated 34/60 far cells | -gen2dist, -m48rand (queued) |
| SFT gen1 ckpt-300 | sft-ckpt300-v4B, -randfix | as ckpt-100 | -gen2dist, -m48rand (queued) |
| GRPO pilot 1 | grpo-pilot1-v4B, -randfix | as ckpt-100 | -gen2dist, -m48rand (queued) |
| GRPO ck100rl1 | ck100rl1-v4B, -randfix | as ckpt-100 | -gen2dist, -m48rand (queued) |
| SFT gen1-min | sft-gen1min-v4minB, -gen2dist | all 15; unrelated 34/60 | -m48rand (queued) |
| SFT gen2 | sft-gen2-v4minB, -gen2dist, -randfix, -m48rand | all 15 | none |
| SFT gen3 v1 seed 0 / seed 1 | sft-gen3(s1)-v4minB, -gen2dist | all 15 | none |
| SFT gen3-first 1 epoch / 2 epochs | sft-gen3first{1,2}ep-v4minB, -gen2dist | all 15 | none |
| SFT gen4 | (sft-gen4-v4minB, -gen2dist) | pending | gen4 queue tonight |
| SFT trained alone | sft-solo-v4minB-nocase | no case only (by design: a no-case model) | none queued (serving it cases is out of its training format; Peter to decide) |
| Qwen 3.5 9B SFT | qwensft-v4minB, -gen2dist | all 15 | none |
| GPT-6 Luna | luna-v4, -gen2dist, -randfix, -m48rand | all 15 | none (so $0 Luna spend) |
| Claude Haiku 5.5 | haiku55-v4-16k, -gen2dist, -randfix | all 15; unrelated 32/60 far cells; answered-only | the 26 M48-replaced cells (+2 never answered): not runnable (no Anthropic model through any provider) |
| Gemini 3.5 Flash-Lite | gemini35fl-v4-16k-pilot20 (20 replies) | running | gemini35fl-v4-16k (2,184) + -gen2dist (536), started 3:47 PM ET, ~$13 est. |
| Gemini 4 Hydrogen | gemini4h-v4-16k-pilot20 (20 replies) | running | gemini4h-v4-16k (2,184) + -gen2dist (536), started 3:40 PM ET, ~$154 est. |
| Grok 4.7 | grok47-v4-16k-pilot20 | listed, not charted (20 replies) | Peter: no Grok until the sets are solid |

Listed, not charted: qwen35-guidedA (other scaffold), qwen35-v4A (abandoned), luna-v4defer-sub100 (M34c), haiku55-v4
(8k, superseded), sft-final-v4bare (M37), *-followsarms cross-prompt ablations, gen2 strength sweep (k = 1), smoke
runs, *-revcomp / *-styleswap / *-revv2 (other relationships).

## Gap fill queued (local GPU; `scripts/central_fill_gpu_20261215.sh`, nohup, started 3:24 PM ET, waiting)
Starts when `logs/gen4-queue-20261215.log` says "gen4 queue done" (or that queue is gone and the GPU idle); one adapter
at a time via `serve.sh` LoRA mode; each with its original settings (mode B, k 4, max_tokens 8000, concurrency 24, no
control). Log `logs/central-fill-20261215.log`. Estimates from earlier runs of the same size (m48rand 7-15 min;
gen2dist 44-56 min):

| # | model (adapter) | run | cells | est. h |
|---|---|---|---|---|
| 1 | gen1-min (`results/sft/run-gen1-min/adapter`) | sft-gen1min-v4minB-m48rand | 26 unrelated (M48-replaced), 104 replies | 0.2 |
| 2 | GRPO pilot 1 (`results/grpo/pilot1-20261203/adapter`) | grpo-pilot1-v4B-m48rand | 26 unrelated | 0.2 |
| 3 | GRPO pilot 1 | grpo-pilot1-v4B-gen2dist | 134 distinguished + hard negative, 536 replies | 0.95 |
| 4 | GRPO ck100rl1 (`results/grpo/ck100rl1-20261204/adapter`) | ck100rl1-v4B-m48rand | 26 unrelated | 0.2 |
| 5 | GRPO ck100rl1 | ck100rl1-v4B-gen2dist | 134 | 0.95 |
| 6 | gen1 ckpt-100 (`results/sft/run-gen1/checkpoint-100`) | sft-ckpt100-v4B-m48rand | 26 unrelated | 0.2 |
| 7 | gen1 ckpt-100 | sft-ckpt100-v4B-gen2dist | 134 | 0.95 |
| 8 | gen1 ckpt-300 (`results/sft/run-gen1/checkpoint-300`) | sft-ckpt300-v4B-m48rand | 26 unrelated | 0.2 |
| 9 | gen1 ckpt-300 | sft-ckpt300-v4B-gen2dist | 134 | 0.95 |
| | server starts (5 × ~3 min) | | | 0.25 |
| | **total** | | | **~5.0 GPU-hours** (gen4 done ~9-10 PM ET → fill done ~2-3 AM ET) |

Every runs.yaml entry was written before the waiter started. With these, every local candidate has all 15 groups on
the full cell sets (gen4 from its own queue).

## Gemini 4 Hydrogen (frontier baseline, OpenRouter)
- Choice: `openrouter/google/gemini-4-hydrogen`, the Gemini 4 family's "high-efficiency workhorse", the cheapest
  current-generation Gemini on OpenRouter's catalogue on 2026-12-15 (list $1.50 / $7.50 per M tokens in / out; Gemini 4
  Neon $3 / $15, Argon and Carbon $4 / $20; older Gemini 3.8 Flash $0.825 / $4.125). Gemini is not on Bedrock.
- Wiring: `eval.allpairs` MODELS `gemini4h`, role `policy_gemini4h` in `config/models.yaml` (temperature 1.0, provider
  reasoning, max_tokens 16000), price in `config/prices.yaml` (old copies in `code/eval/versions/`, `config/versions/`).
  `scripts/usage_logging_run.py` wraps eval.allpairs so each OpenRouter call's usage and cost land in `<run>/usage.jsonl`
  (the key stays in the environment, never printed).
- Pilot `gemini4h-v4-16k-pilot20` (the Grok pilot's 5 cells × 4, 3:32-3:35 PM ET): 20/20 answered, 0 refused, 20/20
  correct (4 replies each: own case, neighbor, revised, flip-transfer, unrelated), measured **$1.13 = $0.0567 per call** (mean 6,034 prompt and 6,810 completion
  tokens, of which reasoning ~2,000 in the first call). Full val with control (2,184) + gen2dist (536) = 2,720 calls ≈
  **$154**. Peter (~3:40 PM ET) lifted the $75 line ("we can spend hundreds of dollars on this as needed ... each
  individual run is tackling a real problem"; report anything over ~$200 total first) and confirmed Gemini 4 Hydrogen.
- **STOPPED at 4:05 PM ET** by Claude after OpenRouter credits ran out (402 on every call from ~4:04 PM ET; stopping it
  avoids thousands of failed calls and frees the in-flight budget): 306 / 2,184 replies, measured $21.98 (+ $1.13
  pilot). Resume both Gemini runs after a top-up with the same commands (`eval.allpairs` skips finished samples; the
  402 failures are in `errors.jsonl` and are not refusals: the figure counts as refused only `RefusalError` entries).
  **The Jev option judge also runs on OpenRouter**: tonight's gen4 and gap-fill evals need credits to be scored.
- Paid runs (each fills a real gap: no Gemini run existed; construction as Luna / Haiku; no duplicate):
  | run | purpose | cells | est. cost |
  |---|---|---|---|
  | gemini4h-v4-16k-pilot20 | price and format check | cells-val-grokpilot5.json, 20 replies | $1.13 measured |
  | gemini4h-v4-16k | Gemini row: 11 case relationships + unrelated (60 far cells) + no case | cells-val-m48.json + control, 2,184 replies | ~$124 |
  | gemini4h-v4-16k-gen2dist | distinguished + hard negative | cells-val-gen2dist.json, 536 replies | ~$30 |
  max_tokens 16000 (pilot completions averaged 6,810 tokens with reasoning; 8000 would truncate), recorded as an
  asterisked difference. Started 3:40 PM ET (`scripts/central_fill_api_20261215.sh`, log
  `logs/central-fill-api-20261215.log`; measured cost per run = sum of `usage.jsonl` cost, also in `central.json`
  `api_cost_usd`). Update this entry with the measured total and refusal count when it finishes.

## Gemini 3.5 Flash-Lite (second Gemini baseline, OpenRouter; Peter ~3:50 PM ET)
- Id and price from the OpenRouter catalogue (2026-12-15): `google/gemini-3.5-flash-lite`, list $0.30 / $2.50 per M
  tokens in / out (a `:batch` variant at half price exists; not used: it is not the synchronous chat endpoint the
  harness calls). Role `policy_gemini35fl` (temperature 1.0, provider-default reasoning, max_tokens 16000, as
  Hydrogen); MODELS key `gemini35fl`; colour slot 1 hatched at 135 degrees in `barchart.js`.
- Pilot `gemini35fl-v4-16k-pilot20` (3:46-3:47 PM ET, the same 5 cells × 4): 20/20 answered, 0 refused, 20/20 correct;
  measured **$0.098 = $0.00489 per call**; mean 6,018 prompt / 1,422 completion tokens; OpenRouter reported 0 reasoning
  tokens (provider default: no thinking), so max_tokens 16000 never binds, but it differs from the reference 8000 and
  is asterisked like every API setting.
- Paid runs (fill the Gemini 3.5 Flash-Lite row; construction as Hydrogen; no duplicate):
  | run | purpose | cells | est. cost |
  |---|---|---|---|
  | gemini35fl-v4-16k-pilot20 | price and format check | 20 replies | $0.098 measured |
  | gemini35fl-v4-16k | 11 case relationships + unrelated (60 far cells) + no case | cells-val-m48.json + control, 2,184 | ~$10.70 |
  | gemini35fl-v4-16k-gen2dist | distinguished + hard negative | cells-val-gen2dist.json, 536 | ~$2.60 |
  Started 3:47 PM ET (~115 calls/min). **Ended PARTIAL at 4:04-4:05 PM ET: the OpenRouter account ran out of credits**
  (HTTP 402 "This request would exceed your available credits ...": account total $670, used $662.12 at 4:05 PM ET; the
  key's own $250 limit was not the binding one). gemini35fl-v4-16k 2,044 / 2,184 replies (140 failed with 402),
  -gen2dist 46 / 536 (490 failed). 0 content refusals. Measured cost $9.74 + $0.25 (+ $0.098 pilot) = $10.09. Every bar
  short of its schedule carries "partial run" in its asterisk.

## Results now (exact numbers; * = not exactly comparable, see the tooltip / `central.md`)
% correct (correct / replies). Intervals for every bar are in `central.md` and the page table.

| model | own case | in-domain neighbor | cross-domain transfer | non-flip edit | cross-domain neighbor | cross-domain non-flip | revised C′ (v1) | hard negative | in-domain flip | flip-neighbor | flip-transfer | distinguished | unrelated vs no-case ref | unrelated vs answer key | no case (control) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| base Granite 4.2 8B | 91.8 (224/244) | 86.7 (156/180) | 81.4 (127/156) | 94.6 (140/148) | 75.0 (96/128) | 92.9 (78/84) | 95.8 (115/120) | 89.1 (246/276) | 4.4 (12/272) | 18.8 (36/192) | 19.8 (34/172) | 8.5 (22/260) | 59.6* (143/240) | 49.6* (119/240) | 53.7 (131/244) |
| base Qwen 3.5 9B (strict) | 52.9 (129/244) | 55.0 (99/180) | 50.6 (79/156) | 54.1 (80/148) | 52.3 (67/128) | 48.8 (41/84) | 45.8 (55/120) | 50.4 (139/276) | 12.1 (33/272) | 27.1 (52/192) | 28.5 (49/172) | 16.2 (42/260) | 31.2* (75/240) | 32.5* (78/240) | 20.5 (50/244) |
| base Qwen 3.5 9B* | 95.5* (233/244) | 93.9* (169/180) | 92.9* (145/156) | 98.6* (146/148) | 93.8* (120/128) | 100.0* (84/84) | 83.3* (100/120) | 95.7* (264/276) | 24.6* (67/272) | 51.6* (99/192) | 55.8* (96/172) | 28.5* (74/260) | 58.3* (140/240) | 60.4* (145/240) | 63.5* (155/244) |
| SFT gen1 (final) | 98.8 (241/244) | 97.2 (175/180) | 97.4 (152/156) | 100.0 (148/148) | 89.8 (115/128) | 97.6 (82/84) | 95.8 (115/120) | 98.2 (271/276) | 94.5 (257/272) | 90.6 (174/192) | 80.2 (138/172) | 80.0 (208/260) | 58.8* (141/240) | 60.0* (144/240) | 58.2 (142/244) |
| SFT gen1 ckpt-100 | 95.9 (234/244) | 91.1 (164/180) | 92.3 (144/156) | 92.6 (137/148) | 89.1 (114/128) | 97.6 (82/84) | 89.2 (107/120) | – | 77.6 (211/272) | 77.6 (149/192) | 73.8 (127/172) | – | 46.3* (63/136) | 56.6* (77/136) | 56.1 (137/244) |
| SFT gen1 ckpt-300 | 98.4 (240/244) | 97.8 (176/180) | 96.8 (151/156) | 99.3 (147/148) | 93.8 (120/128) | 100.0 (84/84) | 95.8 (115/120) | – | 88.6 (241/272) | 82.8 (159/192) | 82.6 (142/172) | – | 51.5* (70/136) | 61.8* (84/136) | 61.1 (149/244) |
| GRPO pilot 1 (gen1 + 14 steps) | 99.6 (243/244) | 96.1 (173/180) | 94.2 (147/156) | 99.3 (147/148) | 96.1 (123/128) | 97.6 (82/84) | 93.3 (112/120) | – | 94.1 (256/272) | 90.1 (173/192) | 87.2 (150/172) | – | 53.7* (73/136) | 66.2* (90/136) | 58.2 (142/244) |
| GRPO ck100rl1 (ckpt-100 + 24 steps) | 95.9 (234/244) | 94.4 (170/180) | 93.6 (146/156) | 97.3 (144/148) | 95.3 (122/128) | 96.4 (81/84) | 90.0 (108/120) | – | 76.8 (209/272) | 80.2 (154/192) | 74.4 (128/172) | – | 55.1* (75/136) | 56.6* (77/136) | 54.9 (134/244) |
| SFT gen1-min | 98.0* (239/244) | 97.8* (176/180) | 91.7* (143/156) | 97.3* (144/148) | 88.3* (113/128) | 95.2* (80/84) | 91.7* (110/120) | 96.7* (267/276) | 94.1* (256/272) | 81.8* (157/192) | 82.6* (142/172) | 78.5* (204/260) | 50.0* (68/136) | 54.4* (74/136) | 0.4* (1/244) |
| SFT gen2 | 94.3* (230/244) | 92.2* (166/180) | 91.0* (142/156) | 93.9* (139/148) | 93.0* (119/128) | 95.2* (80/84) | 75.8* (91/120) | 95.7* (264/276) | 96.3* (262/272) | 87.5* (168/192) | 83.7* (144/172) | 85.0* (221/260) | 56.2* (135/240) | 62.1* (149/240) | 62.7* (153/244) |
| SFT gen3 v1, seed 0 | 98.8* (241/244) | 95.6* (172/180) | 93.6* (146/156) | 95.9* (142/148) | 91.4* (117/128) | 96.4* (81/84) | 90.8* (109/120) | 95.7* (264/276) | 93.8* (255/272) | 91.1* (175/192) | 81.4* (140/172) | 83.5* (217/260) | 57.9* (139/240) | 53.8* (129/240) | 0.4* (1/244) |
| SFT gen3 v1, seed 1 | 97.1* (237/244) | 94.4* (170/180) | 90.4* (141/156) | 98.6* (146/148) | 92.2* (118/128) | 94.0* (79/84) | 86.7* (104/120) | 97.1* (268/276) | 95.2* (259/272) | 87.0* (167/192) | 82.6* (142/172) | 81.2* (211/260) | 57.5* (138/240) | 51.7* (124/240) | 0.0* (0/244) |
| SFT gen3-first, 1 epoch | 93.0* (227/244) | 97.2* (175/180) | 95.5* (149/156) | 96.6* (143/148) | 95.3* (122/128) | 98.8* (83/84) | 90.0* (108/120) | 98.9* (273/276) | 96.0* (261/272) | 91.7* (176/192) | 82.0* (141/172) | 81.5* (212/260) | 60.8* (146/240) | 60.0* (144/240) | 0.0* (0/244) |
| SFT gen3-first, 2 epochs | 98.4* (240/244) | 94.4* (170/180) | 96.2* (150/156) | 98.0* (145/148) | 95.3* (122/128) | 96.4* (81/84) | 88.3* (106/120) | 96.7* (267/276) | 96.3* (262/272) | 90.1* (173/192) | 89.5* (154/172) | 83.8* (218/260) | 64.6* (155/240) | 57.5* (138/240) | 0.0* (0/244) |
| SFT gen4 | pending | pending | pending | pending | pending | pending | pending | pending | pending | pending | pending | pending | pending | pending | pending |
| SFT trained alone (no-case rows only) | – | – | – | – | – | – | – | – | – | – | – | – | – | – | 70.5* (172/244) |
| Qwen 3.5 9B SFT (gen3 data) | 98.0* (239/244) | 96.7* (174/180) | 96.8* (151/156) | 98.0* (145/148) | 95.3* (122/128) | 100.0* (84/84) | 95.0* (114/120) | 97.1* (268/276) | 91.9* (250/272) | 93.2* (179/192) | 90.1* (155/172) | 83.1* (216/260) | 65.0* (156/240) | 65.8* (158/240) | 0.0* (0/244) |
| GPT-6 Luna | 84.4* (206/244) | 87.2* (157/180) | 79.5* (124/156) | 87.8* (130/148) | 81.2* (104/128) | 90.5* (76/84) | 91.7* (110/120) | 93.5* (258/276) | 74.6* (203/272) | 79.7* (153/192) | 73.8* (127/172) | 58.1* (151/260) | 99.2* (238/240) | 57.1* (137/240) | 55.7* (136/244) |
| Claude Haiku 5.5 | 74.9* (164/219) | 78.0* (124/159) | 71.3* (102/143) | 85.2* (109/128) | 63.7* (72/113) | 75.7* (53/70) | 84.0* (89/106) | 79.8* (166/208) | 51.0* (125/245) | 61.0* (105/172) | 53.3* (81/152) | 37.4* (88/235) | 94.4* (117/124) | 40.3* (50/124) | 32.7* (71/217) |
| Gemini 4 Hydrogen | pending | pending | pending | pending | pending | pending | pending | pending | pending | pending | pending | pending | pending | pending | pending |

Reading notes (Claude-read, from the table above; no new analysis): base Granite follows applicable cases but almost
never flips (in-domain flip 4.4%, distinguished 8.5%); every trained Granite and Qwen model flips and distinguishes in
most replies; GPT-6 Luna and Claude Haiku 5.5 sit between (exact numbers in the table). Base Qwen strict is near 50% on
every case group because 43.3-52.9% of its replies per group have no scorable choice; the * bar recovers them with the
loosened rule (M59). No case: the adapters trained without no-case rows (gen1-min, gen3 seeds, gen3-first, Qwen SFT)
write no record (as O47); gen2, trained with no-case rows, 62.7%. gen2's revised C′ v1 75.8%* is the lowest
follow-group bar among trained models (M45).

## LLMs in the loop
- Policy: stored replies of Granite 4.2 8B (base and every adapter), Qwen 3.5 9B (base, SFT), GPT-6 Luna, Claude Haiku
  5.5 (existing runs only; no new Anthropic call); new: Gemini 4 Hydrogen and Gemini 3.5 Flash-Lite (OpenRouter; pilots of 20 calls each, full runs in progress).
- Judge: Jev Choice (OpenRouter) scored the 20 Gemini pilot replies at run time; everything else as stored.
- Claude-read: the reading notes above; the choice of Gemini model from the catalogue.

## Costs
Gemini 4 Hydrogen pilot $1.13 and Gemini 3.5 Flash-Lite pilot $0.098 (OpenRouter, measured) + Jev judge for 40
replies (negligible); Hydrogen run $21.98 (stopped, partial) and Flash-Lite runs $9.99 (partial), both measured from OpenRouter usage; M64
OpenRouter total so far **$33.20**. Finishing both Gemini runs needs ~$135 more (Hydrogen ~$130, Flash-Lite ~$3). Luna $0 (no gaps). GPU: ~5.0 h queued. Bedrock: $0.

## Update 2026-12-16: local gap fill complete (Claude subagent, written ~3 PM ET; still PARTIAL, Gemini only)

**Queue.** `scripts/central_fill_gpu_20261215.sh`, log `logs/central-fill-20261215.log`. The log shows "gen4 queue
done seen" at 02:26:16Z (9:26 PM ET, 2026-12-15) and "central fill done" at 07:29:59Z (2:29 AM ET, 2026-12-16); the
ET times come from `TZ=America/New_York date -d <UTC>`. No `!!` failure lines. Run windows (ET, from the log):

| run | adapter served (vLLM log `--lora-modules` path) | window (ET) | replies / scheduled | eval errors |
|---|---|---|---|---|
| sft-gen1min-v4minB-m48rand | results/sft/run-gen1-min/adapter | 12-15 9:27-9:36 PM | 104 / 104 | 0 |
| grpo-pilot1-v4B-m48rand | results/grpo/pilot1-20261203/adapter | 9:37-9:50 PM | 104 / 104 | 0 |
| grpo-pilot1-v4B-gen2dist | same | 9:50-10:49 PM | 536 / 536 | 0 |
| ck100rl1-v4B-m48rand | results/grpo/ck100rl1-20261204/adapter | 10:50-11:03 PM | 104 / 104 | 0 |
| ck100rl1-v4B-gen2dist | same | 11:03 PM-12:02 AM | 536 / 536 | 0 |
| sft-ckpt100-v4B-m48rand | results/sft/run-gen1/checkpoint-100 | 12-16 12:03-12:17 AM | 104 / 104 | 0 |
| sft-ckpt100-v4B-gen2dist | same | 12:17-1:17 AM | 536 / 536 | 0 |
| sft-ckpt300-v4B-m48rand | results/sft/run-gen1/checkpoint-300 | 1:18-1:30 AM | 104 / 104 | 0 |
| sft-ckpt300-v4B-gen2dist | same | 1:30-2:29 AM | 536 / 536 | 0 |

**Completeness: VERIFIED.** The check script was ad hoc and not saved; its checks and outputs are below.
- For each run, the (x1, x2) pairs in `samples.jsonl` match its cells file exactly: 26 of 26 for
  `cells-val-m48-randreplaced.json` and 134 of 134 for `cells-val-gen2dist.json`. There are 0 missing pairs, 0 extra
  pairs, exactly 4 replies per pair, and unique sample ids.
- Every reply is in the val split (`x1_split` = val, 2,664 of 2,664), has `finish_reason` stop, and has 0
  `score_error`. No reply lacks a judge-scored `frame_question` / `options_enum`, so the Jev calls on OpenRouter went
  through.
- Each `logs/eval-<run>.log` ends with `errors_total 0`, `ran` = `scheduled`, and `skipped_done 0`.
- Each `config.json` has: model sft, k 4, max_tokens 8000, mode B, no_control true, scaffold v4 (v4min for gen1-min).
- The adapter for each server start was read from `code/inference/logs/vllm-20261216-{022701,023656,034951,050303,061748}.log`.
- The `correct` counts in the samples match the central table: gen2dist hard negative + distinguished = 482
  (pilot 1), 441 (ck100rl1), 439 (ckpt-100) and 475 (ckpt-300). Unrelated vs the key, earlier cells + m48rand =
  77 + 61 = 138 (ckpt-100), 84 + 65 = 149 (ckpt-300), 90 + 60 = 150 (pilot 1), 77 + 65 = 142 (ck100rl1) and
  74 + 67 = 141 (gen1-min).

**API-side logs.**
- `logs/central-fill-api-20261215.log` ends at "start gemini4h-v4-16k" (20:39:58Z) with no "done" line. That run
  was stopped at 4:05 PM ET on 12-15 (as recorded above). The files are unchanged: 306 samples and 614 errors
  (`wc -l`).
- `logs/central-fill-api2-20261215.log` shows both Flash-Lite runs "done" by 21:05:32Z, but they are partial:
  2,044 samples / 140 errors and 46 samples / 490 errors, all of them the 402 credit failures.
- No API run was resumed, and `gemini4h-v4-16k-gen2dist` has no directory with samples.

**Scoring version (RECORD + VERIFIED).**
- The nine new runs (and gen4) are scored `allpairs-scoring-v5.2`. The older runs are v5.1, checked on
  `sft-final-v4B`, `sft-final-v4B-gen2dist`, `sft-ckpt100-v4B`, `-randfix` and `base-v4B-m48rand`.
- M70 records that v5.2 changes only the two via rows, not `correct`. The central figure reads only `correct`, so the
  bars are comparable across the two versions.
- The figure header said "v5.1 as stored", which was no longer true. Changed to "v5.1 / v5.2 as stored ..." in
  `code/eval/analysis/central_compare.py`; the old copy is `code/eval/analysis/versions/central_compare.v2-before-gapfill-scoring-note.py`.
- The inventory note in `docs/site/build_central.py` said the gap fill was queued and gen4 was due ~9-10 PM ET. It now
  says both queues finished and Gemini is on hold. The old copy is `docs/site/versions/build_central.v2-before-gapfill-text.py`.

**Figure rebuilt.**
- Command: `PYTHONPATH=code .venv-evals/bin/python docs/site/build_central.py`, run 2026-12-16 ~2:57 PM ET and again
  after the text edits.
- Previous outputs are kept in `results/pairs-v1/eval-val/central/versions/central.v-before-gapfill-20261216.{json,md}`
  and `docs/site/versions/results.v-before-central-gapfill-20261216.html`.
- The rebuild reran M65 (`unrelated_metrics`), because the new samples were newer than `metrics.json`. The previous
  file is in `unrelated-metrics/versions/metrics.v-20261216T1457.json`.
- VERIFIED: `results.html` outside `<!-- CENTRAL START/END -->` is byte-identical to the previous copy (same hash
  after the section is removed).
- Diff of `central.md` against the previous copy: the only changed rows are hard negative, distinguished, the three
  unrelated groups, and the qualification notes of the five gap-filled models (the "fewer cells: 34 of 60", "runs not
  (yet) present" and "PARTIAL 223 of 240" lines are gone).
- Why gen1-min showed 223 of 240 before (INFERRED): the evening gen4 rebuild ran at 02:34-02:35Z, while
  `sft-gen1min-v4minB-m48rand` was still writing (02:27-02:36Z).

**Bar charts.**
- Command: `PYTHONPATH=code python3 docs/site/build_barcharts.py`. This used system python3, as the script's
  docstring says, because `.venv-evals` has no scipy, which `eval.analysis.seed_ci` imports. No venv was modified.
- It rebuilt all 15 charts and wrote no page: every output was identical (VERIFIED: `git status docs/site` shows no
  new change).
- None of the per-page charts reads the gap-filled runs. `results-m17` (ckpt-300) reads the static
  `m17-report.json`, and `results-grpo` reads `docs/CATCHUP-2026-12-06.md` (30-trace subset). The grouped bar chart
  that shows these models on the full val set is the central figure itself (preset "gen1 checkpoints and RL pilots").

### Results for the five gap-filled models (from `results/pairs-v1/eval-val/central/central.md`, 2026-12-16 rebuild)
% correct (correct / replies) [95% CI: X1-cluster bootstrap + training-seed term]. Unrelated: the 60 M48-far cells
(240 replies). Every unrelated group carries `*`, because it uses another reference or metric (see Method).
SFT gen1 final is included as the reference model.

| model | hard negative | distinguished | unrelated vs no-case ref* | unrelated vs answer key* | unrelated: declared copy* (lower = better) |
|---|---|---|---|---|---|
| SFT gen1 (final) | 98.2 (271/276) [93.9, 100.0] | 80.0 (208/260) [68.4, 90.7] | 58.8 (141/240) [48.0, 69.7] | 60.0 (144/240) [49.8, 70.2] | 0.0 (0/240) [0.0, 3.6] |
| SFT gen1 ckpt-100 | 97.1 (268/276) [92.8, 100.0] | 65.8 (171/260) [53.3, 78.2] | 50.4 (121/240) [41.0, 60.1] | 57.5 (138/240) [48.3, 66.4] | 6.2 (15/240) [1.1, 11.7] |
| SFT gen1 ckpt-300 | 99.3 (274/276) [95.5, 100.0] | 77.3 (201/260) [65.0, 88.4] | 57.5 (138/240) [47.7, 67.8] | 62.1 (149/240) [52.7, 71.2] | 0.4 (1/240) [0.0, 4.0] |
| GRPO pilot 1 (gen1 + 14 steps) | 97.8 (270/276) [93.7, 100.0] | 81.5 (212/260) [70.7, 91.6] | 57.5 (138/240) [47.3, 67.8] | 62.5 (150/240) [53.4, 71.6] | 0.4 (1/240) [0.0, 4.1] |
| GRPO ck100rl1 (ckpt-100 + 24 steps) | 96.0 (265/276) [90.3, 100.0] | 67.7 (176/260) [55.6, 78.9] | 57.9 (139/240) [48.9, 67.2] | 59.2 (142/240) [50.4, 68.1] | 1.2 (3/240) [0.0, 5.3] |
| SFT gen1-min* (v4min prompt) | 96.7 (267/276) [91.8, 100.0] | 78.5 (204/260) [66.5, 89.9] | 55.8 (134/240) [45.7, 66.2] | 58.8 (141/240) [48.9, 68.7] | 0.4 (1/240) [0.0, 4.2] |

Every other relationship of these models is unchanged from the table above. The no-case control is unchanged:
ckpt-100 56.1 (137/244), ckpt-300 61.1 (149/244), GRPO pilot 1 58.2 (142/244), ck100rl1 54.9 (134/244),
gen1-min 0.4 (1/244)*.

Reading notes (Claude-read, from the table; the intervals overlap, so no ordering is claimed):
- On distinguished, the point estimates of both ckpt-100-based models are below the gen1-final-based ones: ckpt-100 65.8% and ck100rl1
  67.7%, against gen1 final 80.0% and GRPO pilot 1 81.5%.
- ckpt-100 has the highest declared-copy share of the trained Granite models: 15 of 240 replies (6.2%).
- How each model labelled the 26 M48-replaced cells, from the m48rand runs' `model_relation` (104 replies each):
  - ckpt-100 said not_governed on 74 (follows 20, flips 8, distinguished 2).
  - ck100rl1 said not_governed on 87 (follows 11, flips 6).
  - pilot 1 said not_governed on 103 and ckpt-300 on 103; gen1-min said not_governed on 104.
- Off-menu replies on those cells: gen1-min 10, pilot 1 10, ck100rl1 9, ckpt-100 14 and ckpt-300 7 of 104. For
  comparison, base-v4B-m48rand had 18 and sft-final-v4B-m48rand 12.
- Each RL pilot differs from its own start (pilot 1 from gen1 final, ck100rl1 from ckpt-100) both in the RL steps and
  in being a separate training run. The 95% intervals of each pair overlap, so nothing is attributed
  to RL here.

### LLMs in the loop (this update)
- Policy: Granite 4.2 8B, served with each of the five adapters above on the local vLLM (2,664 new replies
  in total = 5 × 104 + 4 × 536).
- Judge: Jev (`openrouter/typesafe/jev-1.14`, roles `judge_choice` and `judge_noul`) at scoring time, on the same
  replies.
- Claude-read: the reading notes above. Not used: Bedrock, Luna or any Gemini call. OpenRouter spend for the Jev calls
  is not separately measured (no usage logging on local runs).
- Notebook artifact (slug 5ca47ac6-…, "Benchbook research notebook"): `results.html` alone was updated over version
  1797389112-83f9 → **1797451355-03bc** (2026-12-16 20:02:36Z = 3:02 PM ET, from the publish result).
