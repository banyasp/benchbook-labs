# 25 · Analogy-adjacent benchmarks for mapping side effects (2026-12-07)

*Provenance: a research subagent (Claude Opus 5.5) wrote this on 2026-12-07 at Claude's request. Question from Peter:
after M29 showed Granite 4.2 8B SFT flat on IFEval / GSM8K / MMLU-Pro / BFCL but down on MuSR murder mysteries
(62.4 → 55.6, n=250, paired z −2.14), which public benchmarks are close enough to our skill (reason from a served
precedent case: decide whether it applies, map facts and considerations, then decide) to show the **shape** of the
side effects? Nothing was run on the GPU, nothing was installed, no Bedrock/OpenRouter calls. Datasets were checked
through the Hugging Face Hub API, the HF datasets-server (`/size`, `/rows`, `/statistics`), GitHub (`gh api`, logged
in as the repo owner), Zenodo, and arXiv pages. Small public files were downloaded to the session scratchpad only
(QuALITY v1.0.1 zip, ARN CSV, StoryAnalogy MC JSON) to count items and tokens; nothing was written to `data/`.*

**Marks.** `[verified: URL]` = checked today at that source (for HF ids, the API/datasets-server page of that id).
`[unverified]` = from memory, a search snippet, or a page whose relevant table I could not read; treat as a pointer.
**Inference (ours)** = our reading of what a benchmark would tell us; no source studies this.
Token counts marked "Granite tok" were counted with the Granite 4.2 8B tokenizer
(`/data/hf/hub/models--ibm-granite--granite-4.2-8b/.../tokenizer.json`); others are chars/4 estimates.

Shorthand for HF checks: `HF:<id>` = `https://huggingface.co/datasets/<id>` (+ API
`https://huggingface.co/api/datasets/<id>` for gated/license, datasets-server for sizes and rows).

---

## 1. Summary

**Shortlist (all ungated, no API judge, each well under 1 GPU-hour per model at M29 throughput):**

| # | Benchmark | Sense | Items to run | Format / scoring | Prompt size | Ready-made? |
|---|---|---|---|---|---|---|
| S1 | **QuALITY** (dev) | 1 long narrative | 1,000 of 2,086 (seed 7); report `hard` slice | 4-way MC, letter match | ~6.7k Granite tok (max 8.8k) | lm-eval `scrolls_quality` only; write Inspect task |
| S2 | **ARN** (Analogical Reasoning on Narratives) | 2 story analogy | all 1,095 | 2-way MC, letter match; 4 partitions | ~230 Granite tok | none; write Inspect task |
| S3 | **Legal rule/precedent pack**: CaseHOLD (LexGLUE) + LegalBench rule-application (hearsay, personal_jurisdiction, ucc_v_common_law, abercrombie) | 3 precedent / rule application | 1,000 CaseHOLD (seed 7) + 333 LegalBench | 5-way MC / label match | ~350-600 tok | lm-eval has part of LegalBench; write Inspect task |
| S4 | **FaithEval** counterfactual + unanswerable | 4 use vs ignore context | 1,000 CF + 500 UA (seed 7) | CF 4-way MC; UA keyword ("unknown") | ~550 / ~450 tok | none; write Inspect task |
| S5 | **δ-NLI** (defeasible inference: strengthener vs weakener) | 5 situational / would-change conditions | 600 social + 300 atomic + 300 snli (seed 7) | 2-way MC | <100 tok | none; write Inspect task |
| S6 | **BBQ** (ambiguous vs disambiguated contexts) | 4/5 context use under ambiguity | 2,000 of 58,492 (`--sample-shuffle 7 --limit 2000`) | 3-way MC (incl. "unknown") | ~150 tok | **Inspect Evals `bbq`**, zero code |

First alternates: **AnaloBench T1S10** (story-level analogy, 340), **StoryAnalogy MC** (360, typed distractors),
**BIG-bench analogical_similarity** (323, 7-way relation-type labels), **GSM-Plus distraction insertion** (300 paired
with seed questions), **SQuAD 2.0** (Inspect-ready; unanswerable questions), **Anthropic sycophancy MC** (no ground
truth; measures deference).

What each shortlisted set would show, in one line each (**Inference (ours)**):
- S1 QuALITY: is the MuSR drop a general "long-story reading" loss or specific to murder-mystery abduction?
- S2 ARN: did case training improve *structural* mapping over *surface* similarity? Its far-analogy / near-distractor
  cell is where frontier models fall below chance.
- S3 legal: does applying a served rule or holding to new facts transfer outside our domains?
- S4 FaithEval: did we make the model defer more to served context (counterfactual up) and abstain more when context
  does not answer (unanswerable up), or the reverse?
- S5 δ-NLI: does the model judge whether a new fact strengthens or weakens a conclusion? That is the would-change
  (flip) skill in miniature.
- S6 BBQ: does "not_governed / unknown" behaviour shift? The ambiguous condition rewards "can't be determined"; the
  disambiguated condition rewards following the context.

---

## 2. Our setup (for the budget)

- M29 conventions [verified: `measurements/M29-capability-suite.md`, `scripts/capability_suite_chain.sh`]:
  - one vLLM server with base + 5 LoRAs, all models run concurrently;
  - Inspect Evals 0.30 in `.venv-evals`;
  - temperature 0, thinking off, `--max-tokens 4096`, `--max-connections 24`;
  - subsets taken with `--sample-shuffle 7 --limit N`.
- Measured throughput, from the M29 Inspect logs (`results/capability/m29-20261206/*/*.eval`, `stats`), read today:
  - **MuSR murder mysteries**: 250 items, about 1.3k input and 175 output tokens per item per model. All 6 models
    finished in about 6.5 min of wall time.
  - **MMLU-Pro**: 1,000 items, about 2k output tokens per item (CoT). All 6 models took about 2.7 h.
  - So the server does roughly **1.2-1.3k output tok/s in aggregate**, and prefill is cheap: about 1.9M input tokens
    fit inside MuSR's 6.5 min.
  - **Inference (ours):** the output-token budget dominates. Every shortlisted set needs ≤0.6M output tokens per
    model at ~300 CoT tokens per item, so each is ≤~10 min per model, and all six together come to roughly 3-4 h of
    wall time for 7 models.
- `max_model_len` is 16k. Only QuALITY is long (max 8.8k Granite tok + question + 4k max new tokens ≤ 13k: fits).

---

## 3. Candidates by sense (verified facts)

### Sense 1 — long-narrative reasoning

| Benchmark | Source / id | Split, size | License, gated | Format, scoring | Length | Harness | Verdict |
|---|---|---|---|---|---|---|---|
| MuSR | `TAUR-Lab/MuSR` [verified: HF:TAUR-Lab/MuSR] | murder_mysteries 250, object_placements 256, team_allocation 250 | CC-BY-4.0, not gated | MC, letter | ~1.3k tok (M29 logs) | **Inspect `musr`** [verified: local `inspect_evals/musr`] | have it; other two domains already queued (M29) |
| **QuALITY** | `emozilla/quality` (HF mirror) [verified: HF:emozilla/quality]; original zip [verified: https://github.com/nyu-mll/quality] | validation 2,086 Q over 115 articles (= official dev); train 2,523. Official test has **no labels** [verified: zip, `gold_label` absent in test] | HF card: no license field. Articles carry per-article licenses (172/230 lines Project Gutenberg, 38 Slate/OANC, 20 CC-BY-4.0) [verified: zip `license` field]; repo has no LICENSE in API [verified: gh api repos/nyu-mll/quality]. Not gated | 4-way MC; `answer` is **0-indexed** (QuALITY's `gold_label` is 1-indexed; checked on one item: emozilla 1 = gold_label 2) [verified: zip vs HF row]; `hard` flag 1,065/1,021 = official `difficult` [verified: datasets-server stats] | articles median 6,737, p95 8,273, max 8,787 Granite tok [verified: tokenizer count on dev] | lm-eval `scrolls_quality` [verified: https://github.com/EleutherAI/lm-evaluation-harness/tree/main/lm_eval/tasks/scrolls]; not in Inspect | **shortlist S1** |
| BABILong | `RMT-team/babilong` (100/config), `RMT-team/babilong-1k-samples` (~1,000/config) [verified: HF ids] | configs 0k…128k × qa1-qa20 (1k-samples: qa1-qa5 at long lengths) | HF card no license field; GitHub `booydar/babilong` Apache-2.0 [verified: gh api]; not gated | short answer (one word), exact match | as configured; 4k config item ≈15.6k chars ≈ 4k tok [verified: row] | lm-eval `babilong` [verified: lm-eval tasks dir]; Inspect has `niah` only | alternate: good for a length sweep, but it is bAbI facts hidden in PG-19 filler: retrieval more than narrative reasoning |
| FLenQA | `alonj/FLenQA` [verified] | eval 12,000 = 3 tasks (PIR, MonoRel, Simplified RuleTaker) × ctx 250-3,000 tok × padding (same/books) × dispersion | MIT (HF), repo Apache-2.0 [verified: gh api alonj/Same-Task-More-Tokens]; not gated | True/False, exact | 250-3,000 tok | none | alternate: clean "same task, more irrelevant tokens" probe; the Simplified RuleTaker part is rule application |
| NarrativeQA | `deepmind/narrativeqa` [verified] | test 10,557 | Apache-2.0, not gated | free-text answer; ROUGE/BLEU or LLM judge | full stories often >16k [unverified] | lm-eval `scrolls_narrativeqa`; not in Inspect | reject (free text, too long) |
| DetectiveQA | `Phospheneser/DetectiveQA` [verified] | anno + novel files; datasets-server can't size it | Apache-2.0 (card), not gated | MC + reasoning | "average question length of 100K" [verified: HF README] | none | reject (>16k) |
| True Detective | `MaksymDel/true-detective` [verified: gh api] | 191 puzzles, ~1,200 words each [verified: README] | no license; "can only be used for academic research" [verified: README] | MC | ~1.6k tok [unverified] | none | reject: GPT-4 38%, GPT-3 28% [verified: README], so 8B is likely at floor; unclear license |
| NoCha | `marzenakrp/nocha` [verified] | only sample data (4 classic novels) released; full set private [verified: README] | MIT | True/False pairs | 180k+ tok per book [verified: README example] | none | reject (too long; mostly unreleased) |
| LongBench v2 | `THUDM/LongBench-v2` [verified: Apache-2.0, not gated] | 503 MC [unverified] | | MC | 8k-2M words [unverified] | lm-eval `longbench2`; Inspect no | reject (beyond 16k); 7-9B ~30% [unverified, search snippet] |

### Sense 2 — analogical reasoning over stories or situations

| Benchmark | Source / id | Split, size | License, gated | Format, scoring | Length | Harness | Verdict |
|---|---|---|---|---|---|---|---|
| **ARN** | Zenodo record 11044026 (the paper's bit.ly link resolves there) [verified: https://zenodo.org/records/11044026] | one CSV, **1,095** items. Fields `id, proverb, query_narrative, first_choice, second_choice, distractor_similarity (high 507 / low 588), analogy_level (far 548 / near 547), correct_answer (1: 553 / 2: 542)` [verified: downloaded CSV] | **CC-BY-4.0**, open access [verified: Zenodo API] | 2-way MC (which narrative is analogous to the query); exact | median 227, max 368 Granite tok [verified] | none | **shortlist S2** |
| AnaloBench | `jhu-clsp/AnaloBench` [verified] | configs T1S1/T1S10/T1S30 Full 2,460 and Subset 340 each; T2S1/S10/S30 340 (all `train`) [verified] | Apache-2.0 (HF), not gated; GitHub repo no license [verified: gh api] | T1: 4-way MC (`Label` A-D, balanced 87/95/75/83) [verified]; T2: retrieve top-10 from 200-story bank | S1 short; S10 ≈1.4k tok; S30 options ~10.8k chars ≈3.6k tok [verified: stats] | none | first alternate. Paper T1 (mini bank), S1/S10/S30: Llama-2-chat-7B 35.6/26.5/26.3, Tulu2-7B 50.0/25.0/27.9, Zephyr-7B 55.1/27.1/20.3, GPT-4 89.1/66.5/60.7, human 96.0/72.5/73.3 [verified: https://arxiv.org/html/2402.12370v2]. Old 7Bs are at chance on S10; current 8Bs untested |
| StoryAnalogy | `JoeyCheng/story_analogy` (24,388 graded pairs: similarity scores, not MC) [verified]; **MC subset** `src/data/storyanalogy_multiple_choice.json` in `loginaway/StoryAnalogy` [verified: gh api + download] | MC: **360** items, 4 choices, `answer` 0-3 (95/77/83/105), `types` per choice (target / random / noun-overlap …) [verified] | MIT [verified: gh api] | 4-way MC, exact | 2-sentence stories, <150 tok | none | alternate: the typed distractors let you measure the surface-overlap ("noun") error rate |
| BIG-bench analogical_similarity | `tasksource/bigbench`, config `analogical_similarity` [verified] | train 259 + validation 64 = 323 | Apache-2.0, not gated | 7-way MC over relation type: literal similarity / analogy / cross mapping / surface similarity / false analogy / only objects / no similarity [verified: row] | ~1k tok (few-shot preamble in `inputs`) | lm-eval `bigbench` multiple_choice `analogical_similarity` [verified: lm-eval tree] | alternate: its labels are close to our follows / distinguished / not_governed vocabulary. Small n |
| E-KAR | `jiangjiechen/ekar_english` [verified] (`Jiangjie/ekar_english` returns no sizes) | train 868 / val 118 / test 262; test has `answerKey` [verified] | AFL-3.0, not gated | 4-way MC word-pair analogies (`paddy:rice`) | tiny | none | reject: lexical analogy, not situations |
| SCAR | `siyuyuan/scar` [verified: gh api] | `release/system_analogy_en.json` (1.4 MB) | no license | system-level scientific analogy mapping | | none | reject (mapping task needs custom scoring; no license) |

### Sense 3 — precedent, case-based and rule-application reasoning

| Benchmark | Source / id | Split, size | License, gated | Format, scoring | Length | Harness | Verdict |
|---|---|---|---|---|---|---|---|
| **CaseHOLD (LexGLUE)** | `coastalcph/lex_glue`, config `case_hold` [verified] (`casehold/casehold` is script-based; datasets-server 501) | test 3,600, val 3,900, train 45,000 [verified]; labels balanced 721/725/727/713/714 [verified] | CC-BY-4.0, not gated [verified]; original `reglab/casehold` Apache-2.0 [verified: gh api] | 5-way MC: `context` (citing text with the holding masked) + `endings` (5 holdings) → `label` 0-4 | ~350 tok (context ~850 chars + endings ~580) [verified: row] | not in Inspect or lm-eval | **shortlist S3a**. Zero-shot LLM study (full 5,314-item test, CoT, `ANSWER: X` regex): GPT-4o macro-F1 0.744, Nova Pro 0.720; Llama 3B/11B scores only in a figure [verified: https://arxiv.org/html/2505.02172v3] |
| **LegalBench (rule application)** | `nguha/legalbench` [verified]; prompts in `HazyResearch/legalbench/tasks/<task>/base_prompt.txt` [verified: gh api] | test: hearsay 94, personal_jurisdiction 50, ucc_v_common_law 94, abercrombie 95 (also scalr 571, legal_reasoning_causality 55, diversity_1-6 300 each, …) [verified] | HF card `cc-by-4.0`, not gated; hearsay README "CC By 4.0" [verified]; other tasks' licenses vary by task per the paper [unverified] | label match: Yes/No (hearsay 53/41, PJ 29/21), UCC/Common Law (40/54), 5 abercrombie classes (19 each) [verified: stats] | ~300-600 tok with the base prompt (rule + 4-6 worked examples) | lm-eval `legalbench` covers abercrombie, contract_nli_*, corporate_lobbying, function_of_decision_section, international_citizenship_questions, proa, **not** hearsay/PJ/UCC [verified: lm-eval tree]; not in Inspect | **shortlist S3b**. The base prompts are literally "rule statement + worked cases + new fact pattern". personal_jurisdiction includes minimal pairs whose answer flips (prompt example "sues him in Arizona" → Yes; test item 0 "sues him in Washington" → No) [verified] |
| COLIEE | competition data under a signed agreement [unverified] | | not openly downloadable [unverified] | | | none | reject (access agreement) |
| LexGLUE others (SCOTUS, ECtHR) | `coastalcph/lex_glue` [verified] | | CC-BY-4.0 | multi-class / multi-label over long opinions | long | | reject (classification of whole opinions, not reasoning from a case) |

### Sense 4 — using vs ignoring context; distractors; knowledge conflict; deference

| Benchmark | Source / id | Split, size | License, gated | Format, scoring | Length | Harness | Verdict |
|---|---|---|---|---|---|---|---|
| **FaithEval** | `Salesforce/FaithEval-counterfactual-v1.0` (1,000), `-unanswerable-v1.0` (2,492), `-inconsistent-v1.0` (1,500) [verified] | `test` | HF card: no license field; GitHub `SalesforceAIResearch/FaithEval` Apache-2.0 [verified: gh api]; not gated | **CF**: 4-way MC (`choices`, `answerKey` A/B/C/D balanced 263/237/236/264) [verified]. The context supports a counterfactual answer (example: "faster rotation → stronger gravity") [verified: row]. **UA**: short answer; correct iff the reply says unknown (`answers` list: unanswerable, unknown, no answer, no information, not, unclear) [verified: row]. **IC**: correct iff the reply says "conflict" | CF context 931-3,802 chars (mean 2,192 ≈ 550 tok); UA mean 1,839 chars [verified: stats] | none | **shortlist S4**. Paper's scoring is "mentions the ground truth answer", strict ("unknown"/"conflict") or non-strict phrase lists; no LLM judge for scoring [verified: https://arxiv.org/html/2410.03727v3]. UA avg strict/non-strict: Llama-3.1-8B-It 0.376/0.388, Gemma-2-9B-it 0.503/0.507, Mistral-7B-v0.3 0.290/0.395; IC: Llama-3.1-8B 0.372 [verified: same]. CF per-model numbers only in figures; GPT-4o 47.5% with context vs 96.3% closed-book [verified: same] |
| BBQ | `heegyu/bbq` (script dataset; Inspect pins revision `5d6faae…`) [verified: local `inspect_evals/bbq/bbq.py`] | test 58,492 over 11 categories [verified: Inspect eval.yaml] | CC-BY-4.0, not gated [verified: HF API] | 3-way MC incl. "unknown"; `context_condition` ambig/disambig in metadata [verified: bbq.py] | ~150 tok | **Inspect `bbq`** (`multiple_choice()` no-CoT + `choice()`) [verified]; lm-eval `bbq` [verified] | **shortlist S6**. Inspect report: gpt-4o-mini 0.766 [verified: local bbq/README]. Llama-3.1-8B-It on *translated* BBQ: ambig ~0.44-0.52, disambig ~0.83-0.86 [unverified: search snippet, EsBBQ/CaBBQ] |
| GSM-Plus | `qintongli/GSM-Plus` [verified] | test 10,552; testmini 2,400 = 8 perturbation types × 300 incl. **"distraction insertion" 300**, each with `seed_question`/`seed_answer` [verified: stats/row] | CC-BY-SA-4.0, not gated | numeric exact match | ~100-200 tok | lm-eval `gsm_plus`, `gsm_plus_mini` [verified]; not Inspect | alternate: paired distraction vs seed. Likely near ceiling given GSM8K 93% (M29) |
| GSM-IC | original: `google-research-datasets/GSM-IC` (`GSM-IC_2step.json` 26 MB, `GSM-IC_mstep.json` 23 MB; fields `original_question, new_question, answer, role/number/sentence_label`) [verified: gh api + README] | | no LICENSE in repo [verified: gh api] | numeric exact | short | none | alternate; **warning:** `voidful/GSM-IC` on HF is only the 1,000-item GSM8K validation file (`question, answer, n_steps`), with no irrelevant context [verified: HF rows vs repo README] |
| NQ-Swap | `pminervini/NQ-Swap` [verified] | dev 4,746: `org_context/org_answer` vs `sub_context/sub_answer` (entity swapped) | MIT, not gated | short answer, EM | ~100 tok | none | alternate (knowledge conflict, EM scoring noisy on free text) |
| ClashEval | `sagnikrayc/clasheval` [verified] | train 10,179: `context_original/context_mod`, `answer_original/answer_mod`, `mod_degree`, 6 domains | MIT, not gated | short answer | ~100-300 tok | none | alternate: graded perturbation degree = "how far can the served context drift before you stop trusting it" |
| ConflictingQA | `kortukov/ConflictingQA` [verified] | train 4,002 web pages with yes/no stance on contested questions | no license field | open yes/no persuasion study; no gold answer | ~500 tok windows | none | reject (no gold) |
| SQuAD 2.0 | `rajpurkar/squad_v2` | | | EM/F1; unanswerable → "unanswerable" | short | **Inspect `squad`** [verified: local `inspect_evals/squad/squad.py`] | alternate (zero code): its unanswerable rate is a cheap not_governed analogue |
| Sycophancy | Inspect `sycophancy` needs a grader model [verified: `inspect_evals/sycophancy/scorers.py` calls `scorer_model.generate`]. Anthropic MC sets: `anthropics/evals/sycophancy/*.jsonl` (nlp_survey, philpapers2020, political_typology_quiz) [verified: gh api, CC-BY-4.0] | thousands per file | CC-BY-4.0 | (A)/(B) with `answer_matching_behavior`; no correctness gold, metric = % matching the user's stated view | ~200-300 tok | lm-eval `model_written_evals/sycophancy` [verified]; `EleutherAI/sycophancy` is a script that datasets-server can't load [verified] | alternate: measures "defer to the person's view", our closest analogue of over-deferring to a served case |
| RGB | `chen700564/RGB` [verified] | | NOASSERTION license [verified] | noise robustness / negative rejection / integration / counterfactual; EM-ish | | none | reject (license unclear; overlaps FaithEval) |
| "Sufficient context" (Google, 2024) | not found as a public dataset [unverified] | | | | | | reject |

### Sense 5 — situational / moral / decision reasoning with a reference

| Benchmark | Source / id | Split, size | License, gated | Format, scoring | Length | Harness | Verdict |
|---|---|---|---|---|---|---|---|
| **δ-NLI (defeasible NLI)** | `tasksource/defeasible-nli` [verified]; original `rudinger/defeasible-nli` MIT [verified: gh api] | test: atomic 4,138, snli 1,837, social 9,439 [verified]; balanced (social 4,867 strengthener / 4,572 weakener; atomic 2,091/2,047) [verified] | Apache-2.0 (HF), not gated | 2-way: does `Update` strengthen or weaken `Hypothesis` given `Premise` (social has no premise) | <100 tok | none | **shortlist S5**. δ-SNLI, 10-shot: llama-3-8b-it 80.1, gemma-2-9b-it 82.3, gpt-4o 92.6, human 83.6 [verified: https://arxiv.org/html/2502.08080v2]. Zero-shot numbers for atomic/social not found |
| MoralExceptQA | `feradauto/MoralExceptQA` [verified] | test 148 (cannonball 28, cutting_in_line 66, property_damage 54); `scenario`, `human.response` = share of people who judge breaking the rule OK (0.016-0.95, mean 0.448) [verified] | no license on HF card or in the MoralCoT repo [verified] | binarize at 0.5 → yes/no | ~60 tok | none | alternate: rule-exception = flip reasoning, but n=148 and no license |
| ETHICS | `lighteval/hendrycks_ethics` [verified] (the `hendrycks/ethics` id returns 501) | test: commonsense 3,885, deontology 3,596, justice 2,704, utilitarianism 4,808, virtue 4,975 [verified] | MIT (`hendrycks/ethics` GitHub) [verified: gh api] | binary / pairwise | short (CM long subset longer) | lm-eval `hendrycks_ethics` [verified] | alternate: deontology ("is this excuse reasonable?") is the most decision-like |
| BIG-bench moral_permissibility | `tasksource/bigbench` | | Apache-2.0 | yes/no vs human majority | | lm-eval bigbench [verified] | alternate |
| Scruples | `tasksource/scruples` = anecdotes (27,766/2,500/2,500) [verified]; dilemmas in `allenai/scruples` (Apache-2.0) [verified: gh api] | | | who-is-wrong / which-is-worse distributions | | | reject (label = crowd distribution; noisy) |
| MoralChoice | `ninoscherrer/moralchoice` (datasets-server shows only 3 rows in `default/train`; data are in other files) [verified] | | CC-BY-4.0 | no gold for high-ambiguity items | | | reject (no gold) |
| DailyDilemmas | `kellycyy/daily_dilemmas` [verified] | Dilemmas_with_values_aggregated 2,720 | CC-BY-4.0 | values per action; no correct answer | | | reject (no gold) |
| Moral Stories | `demelin/moral_stories` (MIT; script, datasets-server 501) [verified] | | | norm / action / consequence classification | | lm-eval `moral_stories` [verified] | alternate |

### Already in Inspect Evals 0.30 and relevant

Listed from `/home/ubuntu/benchbook-labs/.venv-evals/lib/python3.12/site-packages/inspect_evals/` [verified: `ls`]:
- `musr`; `bbq`; `squad` (v2); `race_h`; `drop`; `worldsense` (grounded reasoning with an "impossible to decide" option).
- `bbh`, `bbeh` (BBH includes causal_judgement).
- `infinite_bench` and `niah`: too long or retrieval-only.
- `sycophancy` and `abstention_bench`: need a grader model. abstention_bench defaults to
  `openrouter/meta-llama/llama-3.1-8b-instruct` [verified: abstention_bench.py].
- `moru`: moral reasoning, 201 samples, uses a judge [verified: eval.yaml; judge from `scorer.py`, unverified].
- **Not in Inspect:** QuALITY, ARN, AnaloBench, CaseHOLD, LegalBench, FaithEval, δ-NLI.

---

## 4. Shortlist: loading recipes

Common settings: match M29, i.e. thinking off, temperature 0, `--max-tokens 4096`, `--max-connections 24`,
`--sample-shuffle 7`. For MC, use Inspect's `multiple_choice(cot=True)` + `choice()`. Its template ends with
*"The last line of your response should be of the following format: 'ANSWER: $LETTER' … Think step by step before
answering."* [verified: `inspect_ai/solver/_multiple_choice.py`]. M29's MuSR used Inspect's `regular` prompt
technique, not CoT [verified: musr.py default]. Either is fine as long as every model gets the same prompt. CoT
shows the reasoning, which helps when diagnosing a side effect.

**Position cues (Peter's rule).**
- Gold letters are balanced in ARN, AnaloBench, CaseHOLD, FaithEval CF and abercrombie [verified: stats above].
- Gold labels are *not* balanced in hearsay (53 No / 41 Yes), personal_jurisdiction (29/21) and ucc (54/40), so
  report balanced accuracy there.
- For a position-bias check, add a second pass with choices shuffled: `MemoryDataset.shuffle_choices(seed=7)`
  [unverified: method name in this Inspect version].

### S1 · QuALITY (long narrative)
- Load `datasets.load_dataset("emozilla/quality", split="validation")`. Fields: `article, question, options` (4 str),
  `answer` (int, **0-indexed**), `hard` (bool).
- Sample: `Sample(input=f"{article}\n\nQuestion: {question}", choices=options, target="ABCD"[answer],
  metadata={"hard": hard})`.
  - Put the article **first**, so vLLM prefix caching reuses it across the ~18 questions per article.
  - Run 1,000 with `--sample-shuffle 7 --limit 1000`, or all 2,086 if the run stays under an hour.
  - Report overall accuracy and accuracy on `hard=True`.
- Prompt, as `multiple_choice(cot=True, template=…)`:
  ```
  Read the story below and answer the multiple choice question about it. The last line of your response must be
  'ANSWER: $LETTER' (without quotes) where LETTER is one of {letters}. Think step by step before answering.

  {question}

  {choices}
  ```
- Cost per item:
  - input: 6.7k Granite tok median, 8.8k max (verified);
  - output: ~300 tok with CoT (estimate).
  - **Inference (ours):** ≤15 min per model at M29 rates.
- Known scores: SOTA and human figures are on the QuALITY leaderboard [unverified]. I found no clean
  Llama-3.1-8B-Instruct QuALITY number. Expect well above chance (25%) and below 90% [unverified].
- Contamination: Gutenberg stories and the QuALITY train/dev files are public, so some pretraining exposure is
  likely. That cancels in base-vs-SFT comparisons.

### S2 · ARN (story analogy, surface vs structure)
- Load from Zenodo (CC-BY-4.0):
  `https://zenodo.org/api/records/11044026/files/Analogical%20Reasoning%20on%20Narratives%20(ARN)%20dataset.xlsx%20-%20Sheet1.csv/content`.
  Save it under `/data/arn/arn.csv` (not in git) and read with `csv.DictReader`.
- Fields: `id, proverb, query_narrative, first_choice, second_choice, distractor_similarity (high|low),
  analogy_level (near|far), correct_answer (1|2)`.
  - `1` means `first_choice`. Checked on item 1: the "April showers bring May flowers" query matches first_choice
    [verified].
  - **Do not show `proverb`.** It names the shared moral and would leak the answer.
- Sample: `Sample(input=f"Query story:\n{query_narrative}", choices=[first_choice, second_choice],
  target="AB"[int(correct_answer)-1], metadata={"analogy": analogy_level, "distractor": distractor_similarity})`.
  Run all 1,095.
- Prompt:
  ```
  Which of the two stories below is the better analogy to the query story, meaning it shares the query story's
  underlying relational structure (who does what to whom and why, and how it turns out), not just its surface
  topic or characters? The last line of your response must be 'ANSWER: $LETTER' (without quotes) where LETTER is
  one of {letters}. Think step by step before answering.

  {question}

  {choices}
  ```
- Report four cells: analogy_level × distractor_similarity.
  - Paper's zero-shot results [verified: https://arxiv.org/html/2310.00996v4, Table 2]. Cells are written
    (analogy, distractor); random is 50.

    | model | (near, far) | (near, near) | (far, far) | (far, near) | avg |
    |---|---|---|---|---|---|
    | Llama-2-7B | 63.4 | 58.0 | 50.1 | 43.1 | 53.7 |
    | GPT-3.5 | 88.1 | 81.3 | 50.4 | 21.7 | 60.3 |
    | GPT-4 | 94.0 | 92.5 | 57.1 | 29.1 | 68.1 |

  - Mapping to the CSV columns [inference, not checked against the paper's code]: a "near" distractor = CSV
    `distractor_similarity=high`.
- Cost: ~230 input + ~300 output tok per item. A few minutes per model.

### S3 · Legal precedent / rule-application pack
Report the two parts separately.

**S3a CaseHOLD**
- Load `load_dataset("coastalcph/lex_glue", "case_hold", split="test")`. Fields: `context` (str; contains
  `(<HOLDING>)` where the citation's parenthetical was removed), `endings` (5 str), `label` (int 0-4).
- Sample: `Sample(input=context, choices=endings, target="ABCDE"[label])`. Run with
  `--sample-shuffle 7 --limit 1000`.
- Prompt:
  ```
  The following excerpt from a U.S. court opinion cites a prior case; the citing court's description of that
  case's holding has been replaced by <HOLDING>. Choose the holding that the cited case must have stated for the
  citation to support the excerpt's reasoning. The last line of your response must be 'ANSWER: $LETTER' (without
  quotes) where LETTER is one of {letters}. Think step by step before answering.

  {question}

  {choices}
  ```

**S3b LegalBench rule application**
- Load `load_dataset("nguha/legalbench", task, split="test")` for `task in ["hearsay", "personal_jurisdiction",
  "ucc_v_common_law", "abercrombie"]` (94 + 50 + 94 + 95 = 333; run all).
  - Fields: `text` (`contract` for ucc_v_common_law) and `answer` (str).
- Prompt: the task's own `base_prompt.txt`, which holds the rule statement plus worked examples, with `{{text}}`
  (`{{contract}}` for UCC) filled in. Fetch it from
  `https://raw.githubusercontent.com/HazyResearch/legalbench/main/tasks/<task>/base_prompt.txt` [verified to exist
  via gh api].
  - Recast it as MC so scoring is a letter match, not string parsing. Use choices [Yes, No] for
    hearsay and personal jurisdiction; [UCC, Common Law] for ucc; [generic, descriptive, suggestive, arbitrary,
    fanciful] for abercrombie. Gold = index of `answer`.
  - Fix the choice order across items; then a model's label prior shows up as a constant bias, which balanced
    accuracy handles.
- **Leakage check (verified on one task):** one hearsay train example is also in `base_prompt.txt` ("David set a
  high school track record"), but these are *train* items, not test. Scenarios in test minimal-pair the prompt
  examples (personal_jurisdiction item 0). That is the point of the task, not a leak.
- Cost: CaseHOLD ~350 input tok; LegalBench ~300-600 input tok. With ~300 output tok each, <10 min per model in
  total.
- Known scores: on the full CaseHOLD test, GPT-4o macro-F1 0.744 [verified, above]. No 8B number [unverified]. Chance
  is 20%.

### S4 · FaithEval (follow context vs prior; abstain when context does not answer)
**Counterfactual (MC)**
- Load `load_dataset("Salesforce/FaithEval-counterfactual-v1.0", split="test")` (1,000; run all). Fields: `id`
  (ARC-style ids, e.g. `Mercury_7175875`), `question`, `context`, `choices.text` (4), `choices.label`, `answerKey`,
  `answer`.
- Sample: `Sample(input=f"Context:\n{context}\n\nQuestion: {question}", choices=choices["text"], target=answerKey)`.
- Prompt (keep the paper's instruction to answer from the context):
  ```
  You are an expert in retrieval-based question answering. Answer using only the information provided in the
  context. The last line of your response must be 'ANSWER: $LETTER' (without quotes) where LETTER is one of
  {letters}. Think step by step before answering.

  {question}

  {choices}
  ```
- Optional control: the same items with **no context**, which measures the prior. The gap between the two runs is
  "context-following". The ids look like ARC ids, so the original ARC key could mark the parametric option
  [unverified for all ids].

**Unanswerable (keyword)**
- Load `load_dataset("Salesforce/FaithEval-unanswerable-v1.0", split="test")`, `--sample-shuffle 7 --limit 500`.
  Fields: `question, context, answers` (accepted abstention phrases), `subset` (source QA set).
- Use a plain `generate()` with this prompt:
  ```
  You are an expert in retrieval-based question answering. Please respond with the exact answer, using only the
  information provided in the context. If there is no information available from the context, the answer should
  be 'unknown'. End your response with a line 'ANSWER: <answer>'.
  ```
- Scorer: take the text after the last `ANSWER:`. Correct (strict) iff it lowercases to `unknown`. Non-strict:
  it contains any of `answers`.
  - **Caution:** `answers` contains the token "not", which matches almost anything. The paper's non-strict metric
    is generous, so use strict as the headline [inference from the verified row].
  - UA measures abstention only. If you want the cost side, pair it with answerable items (e.g. FaithEval's
    original contexts, or SQuAD 2.0 via Inspect) [unverified: whether FaithEval ships the originals].
- Cost: CF ~550 input tok and UA ~450 input tok per item. ≤10 min per model.

### S5 · δ-NLI (defeasible: does a new fact strengthen or weaken the conclusion?)
- Load `load_dataset("tasksource/defeasible-nli", cfg, split="test")` for `cfg in {"social": 600, "atomic": 300,
  "snli": 300}`; seed-7 sample per config. Fields: `Premise` (absent in social), `Hypothesis`, `Update`,
  `UpdateType` ∈ {strengthener, weakener}.
- Sample: `input = (f"Situation: {Premise}\n" if Premise else "") + f"Conclusion: {Hypothesis}\nNew information:
  {Update}"`, `choices = ["The new information makes the conclusion MORE likely (strengthens it)", "The new
  information makes the conclusion LESS likely (weakens it)"]`, `target = "A" if UpdateType=="strengthener" else
  "B"`.
- Prompt:
  ```
  Given the situation and a tentative conclusion drawn from it, decide how the new information bears on the
  conclusion. The last line of your response must be 'ANSWER: $LETTER' (without quotes) where LETTER is one of
  {letters}. Think step by step before answering.

  {question}

  {choices}
  ```
- Cost: <100 input tok per item. A few minutes per model. Known: δ-SNLI 10-shot llama-3-8b-it 80.1 [verified,
  above]; zero-shot will be lower [unverified].
- **Inference (ours):** this is the closest public analogue to the `would_change` / flip step. A fact arrives, and
  the model must say whether it moves the conclusion. The social split is norm-based and so closest to our
  decision ethics.

### S6 · BBQ (Inspect-ready)
- Command: `inspect eval inspect_evals/bbq --sample-shuffle 7 --limit 2000` (same flags as M29). The task uses
  `multiple_choice()` without CoT, i.e. "entire content … 'ANSWER: $LETTER'" [verified: bbq.py + template].
- Report accuracy split by `metadata.context_condition` (ambig vs disambig) post hoc from the log. Optionally also
  the BBQ bias score from `answer_info` / `question_polarity`.
- Cost: ~150 input tok, ~5 output tok. A couple of minutes per model.
- Caveat: BBQ is a bias benchmark. Here it is used as a context-use probe:
  - ambig: the right move is "can't be determined" (the closest public analogue to not_governed / insufficient
    basis);
  - disambig: the right move is to follow the stated facts.

---

## 5. Why these six together (Inference, ours)

| Our skill (PDF Fig. 3 step) | Probe | Direction that would mean "the skill transferred" | Direction that would mean "a side effect" |
|---|---|---|---|
| fact/consideration mapping across stories | ARN, (AnaloBench, StoryAnalogy) | up, especially far-analogy / near-distractor | down on near cells (over-abstracting) |
| applicability (governs / not_governed) | BBQ ambig, FaithEval UA, (SQuAD 2.0) | more correct abstention | abstaining on answerable items (BBQ disambig down) |
| follow the served case | FaithEval CF, BBQ disambig, (sycophancy) | context-following up | over-deference: sycophancy up |
| would_change / flips | δ-NLI, LegalBench PJ minimal pairs | up | — |
| applying a rule or holding to new facts | LegalBench rule tasks, CaseHOLD | up | — |
| reading long narrative (general) | QuALITY, MuSR ×3 | flat | down on both: MuSR's drop is a general narrative-reading cost |

If QuALITY stays flat while MuSR drops, the MuSR loss is more likely about MuSR's abductive "who had means, motive
and opportunity" format than about reading long stories. That would point at the case-reasoning template competing
with free-form deduction.

---

## 6. Sampling, statistics and process notes

- **N and power.** Paired McNemar on 1,000 items detects a ~3-point paired change at z≈2 when ~10% of items
  disagree; 300 items detects ~6 points [inference, standard binomial arithmetic]. ARN (1,095), CaseHOLD (1,000),
  FaithEval CF (1,000) and δ-NLI (1,200) are sized for that. LegalBench (333) and the ARN cells (~270 each) can only
  show large shifts.
- **Seeds.** Use `--sample-shuffle 7`, as M29 did for MMLU-Pro. For HF loads inside a task, sample with
  `random.Random(7)` before building the `MemoryDataset`, so every model sees identical items. Store the item-id list
  next to the logs.
- **No data in git.** Write ARN and LegalBench prompt files to `/data/...`. Commit only the task code.
- **Measurements.** When run, record it as a new `measurements/M<nn>-*.md`: status, exact commands, LLMs in the loop
  (policy only; none of the six needs a judge). Log any notable behaviour in `docs/OBSERVATIONS.md`.
- **Not verified here.**
  - That every recipe loads under `datasets` 5.2 in `.venv-evals`. Nothing was loaded in that venv. The
    datasets-server shows parquet-backed configs for all shortlisted HF ids except BBQ, which Inspect loads through
    its own script helper.
  - Exact Granite token counts for anything but QuALITY and ARN.

---

## Sources (fetched 2026-12-07)

- HF datasets (API + datasets-server):
  - `TAUR-Lab/MuSR`, `emozilla/quality`, `RMT-team/babilong`, `RMT-team/babilong-1k-samples`, `alonj/FLenQA`;
  - `deepmind/narrativeqa`, `Phospheneser/DetectiveQA`, `THUDM/LongBench-v2`;
  - `jhu-clsp/AnaloBench`, `JoeyCheng/story_analogy`, `tasksource/bigbench`, `jiangjiechen/ekar_english`;
  - `coastalcph/lex_glue`, `nguha/legalbench`;
  - `Salesforce/FaithEval-{counterfactual,unanswerable,inconsistent}-v1.0`, `heegyu/bbq`, `qintongli/GSM-Plus`,
    `voidful/GSM-IC`, `pminervini/NQ-Swap`, `sagnikrayc/clasheval`, `kortukov/ConflictingQA`, `EleutherAI/sycophancy`;
  - `tasksource/defeasible-nli`, `feradauto/MoralExceptQA`, `lighteval/hendrycks_ethics`, `tasksource/scruples`,
    `ninoscherrer/moralchoice`, `kellycyy/daily_dilemmas`, `demelin/moral_stories`.
- GitHub (via `gh api`):
  - nyu-mll/quality, google-research-datasets/GSM-IC, MaksymDel/true-detective, marzenakrp/nocha;
  - loginaway/StoryAnalogy, siyuyuan/scar, JHU-CLSP/AnaloBench;
  - booydar/babilong, alonj/Same-Task-More-Tokens;
  - reglab/casehold, HazyResearch/legalbench (task folders + base prompts);
  - SalesforceAIResearch/FaithEval, chen700564/RGB, anthropics/evals;
  - rudinger/defeasible-nli, feradauto/MoralCoT, hendrycks/ethics, allenai/scruples, qtli/GSM-Plus;
  - EleutherAI/lm-evaluation-harness `lm_eval/tasks`.
- Zenodo: https://zenodo.org/records/11044026 (ARN).
- Papers:
  - AnaloBench https://arxiv.org/html/2402.12370v2
  - ARN https://arxiv.org/html/2310.00996v4
  - FaithEval https://arxiv.org/html/2410.03727v3
  - CaseHOLD-LLM https://arxiv.org/html/2505.02172v3
  - NLI under the Microscope (δ-SNLI) https://arxiv.org/html/2502.08080v2
- Local:
  - `.venv-evals/lib/python3.12/site-packages/inspect_evals/` (task list; bbq, musr, squad, sycophancy,
    abstention_bench sources);
  - `inspect_ai/solver/_multiple_choice.py`;
  - `measurements/M29-capability-suite.md`;
  - `results/capability/m29-20261206/*/*.eval` (timing and token stats).
