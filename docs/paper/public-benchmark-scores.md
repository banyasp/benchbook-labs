# Publicly reported benchmark scores: the API models and the open base models

*Compiled 2026-12-17, sources accessed 12:17-12:24 EST (`TZ=America/New_York date`), by a Claude Code subagent.
Machine-readable copy with one row per (model, benchmark, source), including the "not found" rows and where each
was searched: [`public-benchmark-scores.csv`](public-benchmark-scores.csv).*

**What these numbers are.** Every number is copied from a named public source (the provider's own card, post or
report first; then Epoch AI, Artificial Analysis (AA), Vals AI or the Hugging Face Open LLM Leaderboard). None was
estimated or filled in. They come from setups that differ from ours (Inspect, thinking off, 4,096 max tokens), and
most of them have reasoning or thinking **on**. They are approximate reference points only, not baselines for our runs.

**Coverage: 18 of 40 cells have at least one number.** For the API models, only 2 cells (both Nova 2 Lite) are
provider-reported; the other 4 API numbers are third-party. No source reports IFEval, GSM8K or MuSR for any of the four
API models.

Evidence label for every number below: **RECORD** (copied from the cited source, which I read myself; how it was
read is in the appendix) unless marked otherwise.

## Table (value %, setup, source)

| Model | IFEval | MMLU-Pro | GSM8K | GPQA (Diamond) | MuSR |
|---|---|---|---|---|---|
| **GPT-6 Luna** (OpenAI) | not found [^nf-luna] | not found [^nf-luna] | not found [^nf-luna] | **90.47** ±1.85 se; effort max; Epoch [^epoch] | not found [^nf-luna] |
| **Amazon Nova 2 Lite** | not found (Amazon reports IF-Bench 70.8 instead) [^nf-nova] | **80.9**; setup not stated; AWS [^aws] | not found [^nf-nova] | **79.6**; setup not stated; AWS [^aws] / **81.1**; reasoning High; AA [^aa] | not found [^nf-nova] |
| **Claude Haiku 5.5** | not found [^nf-haiku] | not found (card has GMMLU 87.8, a different benchmark) [^nf-haiku] | not found [^nf-haiku] | **89.65** ±1.98 se; effort max; Epoch [^epoch] | not found [^nf-haiku] |
| **Gemini 3.5 Flash-Lite** | not found [^nf-gem] | **85.84** ±0.34; effort high; Vals [^vals] | not found [^nf-gem] | **83.33** (high) / 75.76 (low) / 74.24 (minimal); Epoch [^epoch] · **83.84** ±1.85, high; Vals [^vals] · **83.8**, mode unlabelled; AA [^aa] | not found [^nf-gem] |
| **IBM Granite 4.2 8B** | not found (IBM reports IFBench-prompt 79.33 instead) [^nf-gran] | **74.04**; setup not stated; IBM [^ibm] | not found [^nf-gran] | **64.14**, subset not stated; IBM [^ibm] · **63.1** Diamond; AA [^aa] | not found [^nf-gran] |
| **Qwen 3.5 9B** | **91.5**; metric not stated; Qwen [^qwen] | **82.5**; Qwen [^qwen] | not found [^nf-qwen] | **81.7**; Qwen [^qwen] · **78.98** (default) / 78.91 (`_none`); Epoch [^epoch] · **80.6** reasoning; AA [^aa] | not found [^nf-qwen] |
| **Llama 3.1 8B Instruct** | **80.4**; Meta [^meta] · 49.22 (no chat template); HF LB [^ollb] | **48.3** 5-shot CoT; Meta [^meta] · 37.98 5-shot; HF LB [^ollb] | **84.5** 8-shot CoT, maj1@1; Meta [^meta] · 82.4 8-shot CoT; Epoch citing Phi-3 report [^epx] | **26.96** ±1.86; Epoch [^epoch] · **25.9**; AA [^aa] · 30.4, subset not stated; Meta [^meta] · 31.54 pooled 3 subsets; HF LB [^ollb] | **39.72** 0-shot, 3 subsets averaged; HF LB [^ollb] |
| **Olmo 3 7B Instruct** | **85.6** 0-shot CoT, "custom" metric; Ai2 [^olmo] | not found (Ai2 reports MMLU 69.1, not Pro) [^nf-olmo] | not found [^nf-olmo] | **40.4**, subset not stated; Ai2 [^olmo] · **40.0** Diamond; AA [^aa] | not found [^nf-olmo] |

Where sources disagree, all are given. The first number in a cell is the provider's own where one exists.

### Setup details per source

- **Provider-reported** numbers (AWS, IBM, Qwen, Meta, Ai2) mostly do not say whether thinking was on, how many
  shots, or which IFEval metric. Qwen 3.5 and Granite 4.2 think by default (their cards say so), so their own numbers
  are *INFERRED* to be thinking-on. Llama 3.1 and Olmo 3 Instruct have no thinking mode.
- **Epoch AI**: Inspect harness, OpenAI simple-evals prompt ("Think step by step … ANSWER: LETTER"), Diamond (198 q).
  The variant suffix in Epoch's data (`_max`, `_high`, `_low`, `_minimal`, `_none`) names the reasoning effort. GPT-6
  Luna and Haiku 5.5 have **only** a `_max` GPQA row, which is the setup furthest from ours.
- **Vals AI**: Gemini 3.5 Flash-Lite at reasoning effort high, max output 65,536, sampling defaults. Vals stopped
  running GPQA and MMLU-Pro on new models on 2026-09-01 ("saturated"). That is why GPT-6 Luna (2026-09-22) and Haiku
  5.5 (2026-10-07) have no Vals numbers.
- **Artificial Analysis**: a model page shows benchmark scores for one headline variant only (Nova "High", Qwen
  "Reasoning"; Gemini Flash-Lite, Granite, Olmo and Llama pages give no variant label). None of the AA
  model pages I read lists MMLU-Pro, and AA uses IFBench, not IFEval. I did not read AA's methodology pages.
- **HF Open LLM Leaderboard v2** (retired; only Llama 3.1 8B Instruct among our models): lm-eval-harness,
  log-likelihood multiple choice, IFEval 0-shot (mean of prompt- and instance-level strict), MMLU-Pro 5-shot, GPQA and
  MuSR 0-shot acc_norm. The only official Llama-3.1-8B-Instruct row is float16 with **Chat Template = False**
  (submitted 2025-02-06). That probably explains its IFEval of 49.2 against Meta's 80.4 (*INFERRED*: no
  with-template row exists to compare). Its "GPQA" pools main + extended + diamond. *VERIFIED by arithmetic:* raw
  0.31543624161073824 × 1,192 (448 + 546 + 198 items) = 376.0 exactly. So it is not a Diamond number.

## Caveats

1. **Thinking on vs our thinking off.** Every API-model number has reasoning on (max or high effort), or does not say.
   The only public point near "thinking off" is Epoch's Gemini 3.5 Flash-Lite `_minimal` (74.24 GPQA-D). For GPT-6
   Luna and Haiku 5.5, no public GPQA number at low or no effort was found.
2. **GPQA subset.** IBM ("GPQA" 64.14), Meta ("GPQA" 30.4) and Ai2 ("GPQA" 40.4) do not name the subset. AA's
   Diamond numbers for the same models are close (63.1, 25.9, 40.0), but closeness does not show that the subsets match.
3. **IFEval metric.** No provider states which of the four IFEval metrics it reports (prompt or instruction level,
   strict or loose). Ai2 calls its metric "Custom". Our in-house metric should be named explicitly in the paper.
4. **MMLU-Pro shots and format** differ: Meta 5-shot CoT, generative; HF LB 5-shot, log-likelihood; Vals
   generative with reasoning; Qwen, IBM and AWS do not say.
5. **Different benchmarks with similar names**: IFBench is not IFEval, MMLU and Global MMLU are not MMLU-Pro, and
   MultiChallenge is a different test again. They are not counted as found.
6. **Nova 2 technical report unavailable.** Its PDF
   (`assets.amazon.science/.../nova-2-technical-report.pdf`) returned HTTP 404 on 2026-12-17, with no Wayback copy.
   The two AWS numbers were read from the launch blog's table image, which states no setup.
7. **Pages change.** Epoch, AA and Vals update in place. The Epoch numbers come from the data zip downloaded
   2026-12-17 (sha256 `4a87999bc3ca69cd7b107ab31fb940ab25f14081c69f31eadcde76c4a3baa505`, `gpqa_diamond.csv` sha256
   `10cee5d0…`). The zip is not committed (no data in git).
8. **Unverified and excluded.** Search-engine summaries showed other numbers, such as an "AA non-reasoning 60.3%"
   for Nova 2 Lite, "87.3-88.4%" GPQA for Luna on OpenRouter, and aggregator-site MMLU-Pro figures. I could not
   confirm them on the primary pages, so they are not in the table.
9. **Epoch's Qwen3.5-9B `_none` (78.91) ≈ default (78.98).** If `_none` means thinking off, the near-equality
   is surprising. Epoch's metadata does not define the suffix, and its Inspect logs returned HTTP 405, so the setting
   is unconfirmed.

## Footnotes (sources; all accessed 2026-12-17)

[^epoch]: Epoch AI benchmarking data, `https://epoch.ai/data/benchmark_data.zip` → `gpqa_diamond.csv`, column `mean_score`, `stderr`; rows `gpt-6-luna_max`, `claude-haiku-5-5_max`, `gemini-3.5-flash-lite_{high,low,minimal}`, `qwen3.5-9B`, `qwen3.5-9B_none`, `Llama-3.1-8B-Instruct`. Methodology: `https://epoch.ai/benchmarks/gpqa-diamond`. Luna's model page `https://epoch.ai/models/gpt-6-luna` shows the same value rounded (90%).
[^aws]: AWS News Blog, "Introducing Amazon Nova 2 Lite…", 2025-12-02, `https://aws.amazon.com/blogs/aws/introducing-amazon-nova-2-lite-a-fast-cost-effective-reasoning-model/`; table image `https://d2908q01vomqb2.cloudfront.net/da4b9237bacccdf19c0760cab7aec4a8359010b0/2025/12/02/nova-2-lite-bench-4.png` (sha256 `a9e4ae20…`). The image also lists Haiku 4.5, GPT-5 Mini and Gemini 2.5 Flash, which are not our models.
[^aa]: Artificial Analysis model pages: `https://artificialanalysis.ai/models/nova-2-0-lite`, `/gemini-3-5-flash-lite`, `/qwen3-5-9b`, `/granite-4-2-8b`, `/olmo-3-7b-instruct`, `/llama-3-1-instruct-8b` (sentence "Artificial Analysis has evaluated … on the following benchmarks").
[^vals]: Vals AI, `https://www.vals.ai/models/google_gemini-3.5-flash-lite`; leaderboards `https://www.vals.ai/benchmarks/gpqa` and `https://www.vals.ai/benchmarks/mmlu_pro` (both "Archived", updated 9/1/2026).
[^ibm]: IBM, `https://huggingface.co/ibm-granite/granite-4.2-8b` (README "Evaluation Results"; "Evaluations are run with an evaluation framework based on NeMo Evaluator SDK"); same table in `https://huggingface.co/blog/ibm-granite/granite-4-2` (pass@1).
[^qwen]: Qwen, `https://huggingface.co/Qwen/Qwen3.5-9B` (README, "Benchmark Results → Language" table, column Qwen3.5-9B).
[^meta]: Meta, Llama 3.1 model card, `https://github.com/meta-llama/llama-models/blob/main/models/llama3_1/MODEL_CARD.md` ("Instruction tuned models" table: shots and metric columns as quoted). The HF copy is gated.
[^ollb]: Open LLM Leaderboard contents dataset, `https://huggingface.co/datasets/open-llm-leaderboard/contents`, row `meta-llama_Llama-3.1-8B-Instruct_float16` (fetched through the datasets-server `filter` API; raw scores × 100 shown, normalized scores in the CSV). Method: `https://huggingface.co/docs/leaderboards/open_llm_leaderboard/about`.
[^epx]: Epoch AI `gsm8k_external.csv` (same zip), row `Llama-3.1-8B-Instruct`: EM 0.824, 8 shots, "CoT", source "Phi-3 Technical Report" `http://arxiv.org/abs/2404.14219`.
[^olmo]: Ai2, `https://huggingface.co/allenai/Olmo-3-7B-Instruct` (Evaluation table, column "Olmo3 Instruct 7B") = Table 26 of the Olmo 3 report `https://arxiv.org/pdf/2512.13961`; settings from its Table 16 (0-shot, CoT, temp 0.6, top-p 0.95, 32,768 max tokens, mean of 3 runs).
[^nf-luna]: Searched: OpenAI launch post `https://openai.com/index/introducing-gpt-6-sol-and-luna/` (no GPQA/MMLU/IFEval/GSM8K/MuSR string in the page); GPT-6 Astra system card with its Sol/Luna appendix `https://deploymentsafety.openai.com/gpt-6-astra` (GPQA and MMLU-Pro appear only inside a CoT-controllability evaluation); Epoch zip; AA (Max page lists none of these); Vals `https://www.vals.ai/models/openai_gpt-6-luna` (benchmarks archived before release).
[^nf-nova]: Searched: AWS blog and table image; AWS AI Service Card `https://docs.aws.amazon.com/ai/responsible-ai/nova-2-lite/overview.html` (no benchmark numbers); Nova 2 technical report (HTTP 404); AA (High: GPQA and IFBench only); Epoch zip (no Nova 2 rows); Vals (no Nova 2 rows).
[^nf-haiku]: Searched: `https://anthropic.com/claude-haiku-5-5` (GDPval-AA, AA-Briefcase, OSWorld 2.1, HLE, Terminal-Bench 4.0, FrontierCode, Chartography only); system card `https://assets.claude.com/e1080d6bf5ae2018ea3c2f414064be03232f5be5.pdf` (Sec. 8 Capabilities has none of these; GMMLU 87.8 at adaptive thinking, max effort, single trial); Epoch zip; AA Max page; Vals (archived before release).
[^nf-gem]: Searched: model card `https://deepmind.google/models/model-cards/gemini-3-5-flash-lite/` and evals PDF `https://storage.googleapis.com/deepmind-media/gemini/gemini_3-5_flash-lite_model_evaluation.pdf` (results table: SWE-Bench Pro, Terminal-bench 2.1, MLE-Bench, GDPVal-AA v2, OSWorld-Verified, CharXiv, MRCR; "high thinking"); Epoch zip; AA; Vals.
[^nf-gran]: Searched: IBM HF card and blog; `https://github.com/ibm-granite/granite-4.2-language-models` README (no benchmark rows); AA (GPQA only); Epoch zip (only Granite 4.0 micro/1b/350m); HF Open LLM Leaderboard (Granite 3.x only, retired).
[^nf-qwen]: Searched: `https://huggingface.co/Qwen/Qwen3.5-9B` and `https://huggingface.co/Qwen/Qwen3.5-9B-Base` (no GSM8K or MuSR); Epoch zip; AA; HF Open LLM Leaderboard (retired before Qwen 3.5).
[^nf-olmo]: Searched: Ai2 HF card; Olmo 3 report `https://arxiv.org/pdf/2512.13961` (GSM8K only for base and midtraining models; MMLU, not MMLU-Pro, for Instruct; no MuSR); AA (GPQA and IFBench only); Epoch zip (no Olmo 3 rows); HF Open LLM Leaderboard (retired before Olmo 3).

## Appendix: how the numbers were read (reproducible)

- Epoch: `curl -sL -o b.zip https://epoch.ai/data/benchmark_data.zip && unzip b.zip`. Then in Python, `csv.DictReader`
  over `gpqa_diamond.csv`, `gsm8k_external.csv` and `mmlu_external.csv`, keeping rows whose `Model version` matches
  `luna|haiku-5|flash-lite|nova-2|granite|qwen3.5|llama-3.1-8b|olmo` (case-insensitive).
- HF leaderboard: `curl -G https://datasets-server.huggingface.co/filter --data-urlencode dataset=open-llm-leaderboard/contents --data-urlencode config=default --data-urlencode split=train --data-urlencode "where=\"fullname\"='meta-llama/Llama-3.1-8B-Instruct'"`.
  The same query for `Meta-Llama-3.1-8B-Instruct` returned 0 rows. A query for Granite, Olmo or Qwen3 found only older
  Granite 3.x and OLMo 1/2 entries.
- HF cards: `curl https://huggingface.co/<repo>/raw/main/README.md`, with the HTML tables parsed in Python.
  Meta's card came from the llama-models GitHub repo.
- AA and Vals: `curl` of the HTML. Tags were stripped and the text searched for the "has evaluated … on the
  following benchmarks" sentence (AA) or the model's leaderboard row and setup block (Vals).
- Provider PDFs (Haiku 5.5 system card, Gemini 3.5 Flash-Lite evals, Olmo 3 report): `pdftotext -layout`, then grep
  for `gpqa|mmlu|ifeval|gsm8k|musr`. The Gemini results table is an image, so I rendered it with `pdftoppm` and read it.
- The AWS table is an image and was read visually. Its values are the only ones here that no text search confirmed.

## What would prove this wrong

- A provider document I missed: an OpenAI, Anthropic or Google page or PDF that reports IFEval, MMLU-Pro, GSM8K,
  GPQA or MuSR for Luna, Haiku 5.5 or Gemini 3.5 Flash-Lite. That would turn a "not found" into a number and would
  outrank the third-party numbers above. The Nova 2 technical report (now 404) may state the setup for 80.9 and 79.6,
  or give different numbers.
- A misread of the AWS table image (80.9 MMLU-Pro, 79.6 GPQA-D for Nova 2 Lite). Check against the image's sha256
  above, or against the technical report if it comes back.
- Epoch's variant suffixes meaning something other than reasoning effort (in particular `_none` for Qwen3.5-9B).
  The Inspect logs, if they become readable, would settle it.
- Epoch, AA or Vals re-running or editing results after 2026-12-17. Their pages update in place.
- IBM, Meta or Ai2 "GPQA" being a subset other than Diamond, which would make those cells non-comparable with the
  Diamond numbers next to them.
