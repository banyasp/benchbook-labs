# M78 · 2026-12-16 · Llama 3.1 8B Instruct onboarding: code, equivalence checks, queued jobs, format smoke

**Status: PARTIAL.** Code, CPU checks, merge (92ba33ebf, main ref moved 8:12:33 PM ET) and queue entries (858654440,
8:14 PM ET) are complete (Claude subagent, 7:53 to 8:15 PM ET, 2026-12-16). The smoke is queued as orchestrator job
`llama-smoke` (priority 29.1); its result is in "Smoke result" below once it runs. Everything after the smoke waits for
`logs/GO-llama`. No test-split replies were generated or read. Modelled on M75 (Olmo).

*Numbering note (8:26 PM ET, 2026-12-16):* drafted and first committed as M77 (e3d8f1428); another agent's record also took
M77 (`M77-verdict-in-reasoning-v5.3.md`), so on main's instruction this entry is M78. Commits b7bedfb2c, 92ba33ebf,
78982cb04, 858654440 and e3d8f1428 say "M77" in their messages; they mean this entry.

## Model
- `meta-llama/Llama-3.1-8B-Instruct`, revision `0e9e39f249a16976918f6564b8830bc894c89659` in `/data/hf` (gated; access
  granted to the box's HF account; `refs/main` = that sha). VERIFIED (`ls`, `cat refs/main`).
- `config.json`: `LlamaForCausalLM`, 32 layers, 32 heads, 8 KV heads, rope `llama3` (factor 8), 131,072 positions.
  `generation_config.json`: eos ids [128001, 128008, 128009], T 0.6, top_p 0.9 (not used: shared T 1.0 / top_p 0.95, R148).
- Tokenizer: eos `<|eot_id|>` (128009), bos `<|begin_of_text|>` (128000), **no pad token**.
- Chat template: `<|begin_of_text|><|start_header_id|>system<|end_header_id|>\n\n` + a fixed header
  `Cutting Knowledge Date: December 2023\nToday Date: 26 Jul 2024\n\n` + system text + `<|eot_id|>`, then user turn,
  generation prompt `<|start_header_id|>assistant<|end_header_id|>\n\n`. Every turn, the final assistant one included,
  ends with `<|eot_id|>`. Message contents are trimmed. No think block. VERIFIED (rendered with the tokenizer).

## Code (branch `llama-onboarding` b7bedfb2c, worktree `/home/ubuntu/benchbook-llama`; merge 92ba33ebf)
- `code/harness/episode.py`: `LLAMA31_INSTRUCT = TemplateSpec(gen_mark "<|start_header_id|>assistant<|end_header_id|>\n\n",
  think False, stops ("<|eot_id|>", "<|eom_id|>", "<|end_of_text|>"))` in `TEMPLATES`; no sampling of its own (R148).
  The template's date header is kept as written (no `date_string` passed), as vLLM's chat endpoint renders it.
  **Superseded 8:53 PM ET (a70fbf199, Peter ~8:55 PM ET via main: a fixed date could conflict with the scenarios' own
  dates):** the entry now carries `chat_template = code/inference/templates/llama31-8b-instruct-nodate.jinja`, the
  tokenizer's template (saved beside it as `-original.jinja`) with exactly the two lines `Cutting Knowledge Date:
  December 2023` and `Today Date: ...` deleted; everything else unchanged. See "Date lines removed" below.
- `code/harness/client.py`: unchanged (stops and strip already come from the table).
- `code/training/sft_data.py`: unchanged. It appends `eos_token_id` = `<|eot_id|>`, the token Llama's template closes
  the final assistant turn with (test `test_llama_sft_end_token`).
- `code/eval/allpairs.py`: `llamaraw` (served `llama-3.1-8b-instruct`), `llamasft` (LoRA served as `llamasft`), both with
  tokenizer `meta-llama/Llama-3.1-8B-Instruct`; `config.json` records tokenizer, stops and sampling.
- `config/models.yaml`: role `policy_llama31` (hf_id, T 1.0, top_p 0.95, max_tokens 12000).
- `code/training/configs/sft_lora.v13-llama31-8b.yaml`: v10-gen5-1ep with only policy_role / hf_ids / eval_path changed
  (v12 was taken by Qwen's config). LoRA targets: a meta-device listing found 32 each of q/k/v/o/gate/up/down_proj and no
  other Linear but `lm_head` (`results/llama31/lora-targets-meta-listing.json`). VERIFIED.
- Tests: `code/harness/tests/test_llama_templates.py` (new, 14 tests incl. a 2-step CPU LoRA training on a tiny random
  Llama with the real tokenizer, batch 2: TRL pads with eos `<|eot_id|>`, labels -100 and attention 0 on padding).
  `code/harness/tests/template_equivalence.py` v2 (v1 in `tests/versions/`): Olmo added (mode B render, request, finish,
  SFT encodings) and `olmoraw`/`olmosft` in the registry digest.
- Version copies: `code/harness/versions/episode.v-before-llama31-template.py`, `code/eval/versions/allpairs.v-before-llama31.py`,
  `config/versions/models.v12-before-llama31.yaml`.
- Merge note: main's working tree held another agent's uncommitted `allpairs.py` edits (scoring v5.3). The merge
  applied only the Llama hunk to that file and moved `main` with `git update-ref`; their uncommitted diff is
  byte-identical before and after (checked with `diff` of the two diffs).

## Evidence that Granite, Qwen and Olmo are unchanged (VERIFIED, CPU only)
1. **Cross-version digests**, the same script file (v2) run on clean `git archive` trees (outputs in `results/llama31/`):
   main 1190c3b17 vs branch (`equiv-main-1190c3b17.json` / `equiv-llama.json`) and main 7282d1258 vs merge 92ba33ebf
   (`equiv-mainH.json` / `equiv-merge.json`, `equiv-compare-mainH-vs-merge.txt`): equal for render (885 renders each
   Granite and Qwen in modes B/A/C, 295 Olmo mode B), request payloads + `_finish` (all three), SFT encodings (295 rows
   each; 0 rejects), registry and Olmo's `_template_record`. Granite/Qwen render and SFT digests also equal M75's
   pre-Olmo `results/olmo3/equiv-main.json`.
2. **Known answer for the check:** a copy of main with Olmo's stops cut to `<|im_end|>` only gives different `request`
   and `template_record` digests for Olmo and equal ones elsewhere (`equiv-knownanswer-perturbed-olmo-stops.txt`).
3. **Tests:** llama + olmo template tests + `test_harness.py` 49 passed on the merge tree (`suite-merge-92ba33ebf.txt`; also on the branch before the config rename to v13); harness,
   training, pipeline/sft and eval suites from the worktree: 112 passed, 14 skipped, 1 failed only for a box-only data
   file (`test_allpairs_inset.py`, 2/2 passed run from the main checkout) (`suite-worktree.txt`). On main after the merge
   (with the other agent's uncommitted allpairs edits present): 30 passed (`suite-main-after-merge.txt`).

## Llama data checks (VERIFIED, CPU)
- **Offline end-to-end** (`results/llama31/offline_episode.py`; real `eval.allpairs run` path, HTTP replaced by a
  canned reply, stub judge, on the first smoke cell): request model `llama-3.1-8b-instruct`, T 1.0, top_p 0.95,
  max_tokens 8000, stops `<|eot_id|>`, `<|eom_id|>`, `<|end_of_text|>` + the 4 turn markers; prompt starts with the
  date header and ends `</benchbook_format><|eot_id|><|start_header_id|>assistant<|end_header_id|>\n\n`; 6,173 prompt
  tokens; `config.json` records tokenizer, stops and sampling.
- **gen5 retemplate dry run** (`gen5-retemplate-dryrun-20261217.log`): `training.retemplate` on `results/sft/gen5/sft.jsonl`
  -> 2,183 rows, **0 rejects** (Granite byte-equality check passed on every row); ids in the same order as
  `results/sft/gen5/golden.jsonl`. `build_examples` (max_length 16,000) -> 2,183 examples, 0 rejects, 0
  `check_example` failures; mean prompt 3,879 tokens, mean completion 2,124, median total 5,957, max total 8,688; every
  example ends with `<|eot_id|>` (labelled) and has exactly one BOS. 234 rows are random/lookalike: their not_governed
  completions are still Granite's in the dry run; the real job swaps in base Llama's. gen2 val: 299 rows, 0 rejects.

## Queued jobs (`docs/ops/orchestrator/jobs.yaml`, 858654440; runs.yaml entries 78982cb04, entered first)
| pri | job | GPUs | what | deps |
|---|---|---|---|---|
| 29.1 | llama-smoke | 1 | `llamaraw-v4B-smoke20-r69g`: Olmo smoke's 20 val cells x k 2, v4, `--no-control`; format_smoke, choice_path_audit, verdict_in_reasoning | none |
| 29.2 | llama-baseval-v4 | 1 | `llamaraw-v4B-r69h` (+control), `-gen2dist` | smoke + `logs/GO-llama` |
| 29.3 | llama-baseval-v4box | 1 | `llamaraw-v4boxB-r69h` (+control), `-gen2dist` | smoke + GO |
| 29.4 | llama-refs-targets | 1 | `eval.nocase_ref` k 5 (val m48 + test m49 rf4 + test random), `onpolicy_swap prep` + `gen3_ng wv` | smoke + GO |
| 29.5 | llama-gen5-data | 0 | `onpolicy_swap assemble`, retemplate gen5 + gen2 val | refs-targets |
| 29.6 | llama-sft-train | 1 | `train_on_box.sh`, config v13, out `results/sft/run-gen5-llama31` | gen5-data |
| 29.7 | llama-sft-val | 1 | `llamasft-gen5-v4minB-r69h` (+control), `-gen2dist` | sft-train |
Every GPU job serves with `REASONING_PARSER=none`. The tier-I placeholder `llama31-8b` is cancelled. Priorities sit
right after Olmo's (29) and ahead of the test-read tiers (30+). Estimates (INFERRED from Olmo's): ~0.3 + 3.5 + 3.5 +
0.6 + 3.0 + 4.0 GPU-hours.

## Smoke result
**Attempt 1 (gpubox-2 GPU 0, 8:24-8:39 PM ET): failed before any reply.** vLLM's engine died at load:
`FileNotFoundError ... snapshots/0e9e39f2.../model-00001-of-00004.safetensors` (VERIFIED: the box's
`benchbook-gpuq/code/inference/logs/vllm-20261217-012439.log`; the box's Llama model folder was 8.9 MB). The client then
saw only "connection refused" until the attempt was killed. Cause: on firo the weight files are symlinks into the
shared HF blob store `/data/hf/hub/blobs/<xx>/...` (outside the model folder). `serve_and_run.sh` copies the model folder
with `rsync -a` (the links themselves, not their targets) and skips the copy when `snapshots/*/config.json` exists.
That this is the mechanism is INFERRED from the firo/box listings; it was not reproduced. RECORD (main, 8:4x PM ET):
main copied the four blobs and the model folder to both boxes 8:36-8:39 PM ET (`rsync -aR` of the resolved blob paths)
and killed the hung attempt 1. The executor is changing `serve_and_run.sh` to fail fast when the server dies and to
check the blobs, not only `config.json`. VERIFIED 8:42 PM ET: on gpubox-1 and gpubox-2 the four safetensors hash to their
LFS oids (`sha256sum` of each blob vs the snapshot link name; known answer first: blob `41dde9ee` gives `92ecfe1a` on
firo and on gpubox-2). (A first check against the shared-blob *file names* said BAD for all four: those names are not
the content sha256. It was caught by that known-answer test.) The orchestrator retries at 8:44 PM ET (attempt 2).
**Attempt 2: pending (8:49 PM ET).** When attempt 1 ended (8:39 PM ET), gpubox-2 GPU 0 went at 8:40 PM ET to the next pending job,
t-base-v4-m49-p4of8 (priority 30); llama-smoke was in its retry back-off until 8:44 PM ET (orchestrator events). All 8 gpubox GPUs
are busy; the status page's ETAs (INFERRED from est_hours) free GPUs at ~11:20 PM (qwen-sft-train), 11:26 PM (olmo-baseval)
and 11:59 PM ET (test parts p1/p2), and the Qwen/Olmo follow-on jobs (priority 23, 26) come before llama-smoke (29.1). So the
smoke should run around midnight ET (INFERRED). Read `results/pairs-v1/eval-val/llamaraw-v4B-smoke20-r69g/format-smoke.json`
(parseable verdicts, options_missing, refusals, median completion tokens, finish_reason `length` = truncation at 8,000).

## Date lines removed (2026-12-16, 8:53 PM ET; Peter's decision relayed by main)
- `harness.episode.TemplateSpec` gained `chat_template` (a repo-relative Jinja file; None = the tokenizer's own). Only
  the Llama entry sets it. Versions: `code/harness/versions/episode.v-before-llama-nodate.py`,
  `code/harness/tests/versions/test_llama_templates.v1-with-date-header.py`.
- **Which endpoint (VERIFIED):** `llamaraw`/`llamasft` are not in `API_ROLES`/`LOCAL_CHAT`, so `eval.allpairs` uses the
  raw harness; the offline run of the real path posted to `http://localhost:8000/v1/completions` with our rendered
  prompt, no date text, 6,153 prompt tokens (was 6,173) (`results/llama31/offline-episode-nodate.txt`).
  `eval.nocase_ref` and `pipeline.sft.gen3_ng` call `harness.client.continue_episode`, also `/v1/completions`. vLLM's
  chat template is never applied, so no `--chat-template` serve flag is needed (none added).
- **Tests (VERIFIED):** 50 passed (llama, olmo, harness) on the branch; on main after the fast-forward 31 passed. New:
  real-row renders contain no "Today Date"/"Cutting Knowledge" and equal the tokenizer-template render with the date
  block removed; the template file equals the tokenizer's minus exactly the two lines.
- **Granite / Qwen / Olmo unchanged (VERIFIED):** digests of main 56122598f vs a70fbf199 equal for render, request, SFT,
  registry and template_record (`results/llama31/equiv-nodate-compare.txt`), and equal to the 7282d1258 digests.
- **gen5 retemplate again (VERIFIED, `results/llama31/retemplate-nodate-20261216.log`):** 2,183 rows, 0 rejects; 2,183
  examples, 0 `check_example` failures, 0 prompts with date text; every prompt equals the v1 dry-run prompt minus the
  date block (2,183 of 2,183); mean prompt 3,859 tokens (was 3,879), max total 8,668. gen2 val: 299 rows, 0 rejects, 299
  of 299 equal minus the date block. The v1 dry runs are kept in `results/llama31/versions/`.
- `llama-smoke` released (`hold: false`, 7a8432dd2, 8:55 PM ET; previous jobs.yaml in `docs/ops/orchestrator/versions/`).

## Open points
- `sft_lora.v11-olmo3-7b.yaml` still has num_decay_steps 28 (from the 2,194-row v10); gen5 is now 2,183 rows (273
  steps, v10 says 27). Not changed here (Olmo's config).

## LLMs in the loop
- CPU checks: none. Smoke and later jobs: base / SFT Llama (policy), Jev (option alignment, OpenRouter).
