# M75 · 2026-12-16 · Olmo 3 7B Instruct onboarding: code, equivalence checks, format smoke gate

**Status: PARTIAL.** Code, CPU checks and the prepared pipeline are complete (5:33 to 6:12 PM ET, 2026-12-16;
Claude subagent). The GPU smoke gate (§6 step 8) has NOT run: the gpubox did not exist yet (its AMI snapshot was at 12%
at 6:11 PM ET). It is armed to run by itself when the box is ready (section "Smoke gate").
*Numbering note (6:13 PM ET):* this entry was drafted as M74 and the merge commit 218b7b0f1 says "(M74)"; another
agent committed M74 (Qwen kernels, 7f31b9268) first, so this is M75. Peter
approved a third open policy on 2026-12-16; plan: `docs/proposals/policy-models-v1.md` §6. No test-split replies were
generated or read.

**Sampling update (6:31 PM ET):** Peter decided R148: every open model samples at the one shared setting, T 1.0 / top_p
0.95 (role `policy`), Olmo included. Commit 89158c354 removed Olmo's template sampling and set `policy_olmo3i` to T 1.0;
the smoke (re-armed, v3) and the queue use T 1.0. Text below that says T 0.6 describes the code before that commit.

## Model
- `allenai/Olmo-3-7B-Instruct` (Instruct, not Think), revision `6e5971d9eba42665f5bd5a0fcf047f299ce1dccc`
  (HF `lastModified` 2026-06-25). HF API (2026-12-16): `gated: false`, licence `apache-2.0`.
- In `/data/hf` on firo (14 GB, downloaded 5:33-5:36 PM ET; log `logs/olmo3-download-20261216.log`). Downloaded with
  an explicit revision, so `refs/main` was written by hand with that sha for offline loading.
- `config.json`: `Olmo3ForCausalLM`, 32 layers, 32 attention heads and **32 KV heads** (multi-head), sliding window
  4,096 with some full-attention layers, YaRN rope (factor 8), `max_position_embeddings` 65,536.
- Chat template (`chat_template.jinja`): ChatML, no think block. A final assistant turn ends with `eos_token`
  `<|endoftext|>` (id 100257); earlier turns end with `<|im_end|>`. `generation_config.json`: eos ids [100265, 100257],
  temperature 0.6, top_p 0.95 (the model card gives the same).

## Code (branch `olmo-onboarding`, worktree `/home/ubuntu/benchbook-olmo`)
- `code/harness/episode.py`: `TemplateSpec` table (`TEMPLATES`, `template_spec`). Default = the old behaviour
  (ChatML, `<think>` opener required, stop `<|im_end|>`). Olmo: empty opener, mode B only (A/C/Cprime raise), stops
  `<|im_end|>` and `<|endoftext|>`; since 89158c354 no sampling of its own (shared T 1.0 / top_p 0.95, R148).
- `code/harness/client.py`: stop strings and the trailing-stop strip come from the template entry; a listed template's
  sampling replaces the role's (HarnessSettings still wins). Granite/Qwen: `[EOS]` and role `policy` params, as before.
- `code/training/sft_data.py`: **unchanged**. It appends `eos_token_id`; for all three tokenizers that is the token the
  template closes a final assistant turn with (test `test_sft_end_token_is_template_closer`, `test_olmo_sft_end_token`).
- `code/eval/allpairs.py`: `olmoraw` (served `olmo-3-7b-instruct`) and `olmosft` (LoRA served as `olmosft`), both with
  tokenizer `allenai/Olmo-3-7B-Instruct`; their `config.json` records tokenizer, stops and sampling.
- `config/models.yaml`: role `policy_olmo3i` (hf_id, T 0.6, top_p 0.95, max_tokens 12000); the raw harness still calls
  role `policy` (base_url via `BENCHBOOK_MODEL_POLICY__BASE_URL`).
- `code/training/configs/sft_lora.v11-olmo3-7b.yaml`: v10-gen5-1ep with only policy_role / hf_ids / eval_path changed.
  LoRA targets as Granite's: a meta-device listing found 32 each of q/k/v/o/gate/up/down_proj and no other Linear but
  `lm_head`.
- `code/pipeline/sft/onpolicy_swap.py` (new): the model-independent form of `pipeline.sft.gen3_qwen` (`prep`, then
  `assemble` with a guard that the swapped target's F..applicability documents equal the source row's).
- `code/eval/analysis/format_smoke.py` (new): the §6 step 8 report.
- `code/inference/serve.sh`: `SESSION` env override (default `bb-vllm`, unchanged).
- `scripts/olmo3_queue_20261216.sh`: the prepared pipeline (not run).

## Evidence that Granite and Qwen are unchanged (all VERIFIED, CPU only)
1. **Cross-version digests** (`code/harness/tests/template_equivalence.py`, run once with main's code at 70c0c9a1c and
   once with the branch; outputs `results/olmo3/equiv-main.json`, `results/olmo3/equiv-olmo.json`): equal for
   - 885 renders per tokenizer (every 10th `results/sft/gen3/sft.jsonl` row, 295 rows, modes B, A and C);
   - request payloads (flattened and native) and `_finish` outputs for Granite and Qwen;
   - SFT encodings (`input_ids`, `labels`) of 295 rows each of `results/sft/gen3/golden.jsonl` and
     `results/sft/gen3-qwen35/golden.jsonl` (0 rejects);
   - `eval.allpairs` MODELS/TOKENIZERS for base, sft, qwenraw, qwensft, qwen35, olmo3, luna.
2. **retemplate end to end:** branch code on `results/sft/gen3-qwen35/sft.jsonl` -> 2,946 rows, 0 rejects (the
   Granite byte-equality check passed on every row), output byte-identical (`cmp`) to the stored
   `results/sft/gen3-qwen35/golden.jsonl`.
3. **Tests:** `code/harness/tests/test_olmo_templates.py` 16 passed (Granite prompt == stored gen3 prompt; Qwen prompt
   == stored gen3-qwen35 prompt; stops/sampling; Olmo render, modes, strip, continuation, end token, registry).
   All suites (harness incl. the new file, training, pipeline/sft, eval minus `versions/`) from the worktree: 85
   passed, 14 skipped, 1 failed only because the worktree lacks a box-only data file (it passed, 2/2, from the main
   checkout). After the merge, on main: `test_olmo_templates.py` + `test_harness.py` 35 passed.
4. **`onpolicy_swap` known answer:** `assemble --src results/sft/gen3 --wv results/sft/gen3-ng-qwen35/wv.jsonl` gives a
   file byte-identical to `results/sft/gen3-qwen35/sft.jsonl` (2,946 rows, 0 dropped, 0 head mismatches).
5. **gen5 for Olmo, dry run** (`results/olmo3/gen5-retemplate-dryrun-20261216.log`): `training.retemplate` on
   `results/sft/gen5/sft.jsonl` with Olmo's tokenizer -> 2,194 rows, 0 rejects; `build_examples` -> 2,194 examples, 0
   rejects, mean prompt 3,857 tokens, mean completion 2,124, max total 8,667 (< max_length 16,000), every example
   ends with `<|endoftext|>`. (The not_governed completions there are still Granite's; the real run swaps in Olmo's.)
   `onpolicy_swap prep` on gen5: 234 not_governed rows, 234 gen3-ng cells and accepted writes, none missing.

## Smoke gate
**Status: ARMED, not run.** Third arming 6:30 PM ET, pid 977086, script v3 (shared sampling T 1.0 / top_p 0.95, Peter's
R148 decision; `SAMPLING-LABEL.txt` says so; v2 in `scripts/versions/`). Before that: armed 6:11 PM ET (pid 951449); stopped 6:13 PM ET and re-armed 6:14 PM ET as pid 955296 (stopped 6:23 PM ET for the R148 switch)
with script v2 (coordinator: the box now launches from firo's base AMI and is filled by rsync, so v2 also waits for
`/home/ubuntu/GPUBOX_READY` on the box; v1 in `scripts/versions/`). **Sampling label:** the smoke runs at Olmo's
model-card setting, T 0.6 / top_p 0.95 (superseded at 6:30 PM ET by the shared T 1.0, see above).
`WAIT=1 nohup bash scripts/olmo3_smoke_gpubox.sh` (log `logs/olmo3-smoke-20261216.log`, `.nohup.log`) waits up to 12 h
for a running, ready gpubox that answers SSH, refuses if GPU 2
holds > 2 GB or port 8002 is taken, rsyncs the model and the worktree, serves Olmo on GPU 2 :8002 (`SESSION=bb-vllm-olmo`)
and runs the client on firo through an SSH tunnel (Jev keys stay on firo):
`eval.allpairs run --run results/pairs-v1/eval-val/olmoraw-v4B-smoke20-r69g --cells results/olmo3/cells-val-smoke20.r69g.json
--model olmoraw --mode B --scaffold v4 -k 2 --max-tokens 8000 --no-control` (40 replies; 20 in-set `.r69g` val cells, 2
per arm, 1 for xd_neighbor and xd_noflip, 20 distinct X1s, seed 20261216), then `eval.analysis.format_smoke` ->
`<run>/format-smoke.json`, then stops the server. Cancel: `kill 977086`.
- Verified before arming (CPU): the 40 items schedule; a real Olmo episode (first smoke cell) ends
  `<|im_end|>\n<|im_start|>assistant\n`, empty opener, 6,151 prompt tokens; request: T 0.6, top_p 0.95, stops
  `<|im_end|>`, `<|endoftext|>` + turn markers.
- `format_smoke` known answer: on qwenraw-v4B (2,184 replies) it finds 1,107 replies with no option list, a superset
  of the 1,076 off-menu-for-missing-options replies in O65/R124's `diag-options-missing.jsonl` (all 1,076 included; the
  31 others: 26 whose choice still translated, 4 with no verdict or no choice, 1 rescued by the course fallback).
  Saved: `results/olmo3/format-smoke-knownanswer-qwenraw-v4B.json`.

## Prepared pipeline (`scripts/olmo3_queue_20261216.sh`, not run; L40S-hours, INFERRED)
| Stage | What | Estimate | Basis |
|---|---|---|---|
| baseval | olmoraw v4 B k4 on `cells-val-m48.r69g` (+ no-case control) and `cells-val-gen2dist.r69g` | ~3.5 h | proposal §5.3 (Granite ~970 replies/h, Olmo 1.25× slower, unmeasured) |
| refs | `eval.nocase_ref` k5 on the random X1s of val `.r69g` + `cells-test-m49.r69g` + `cells-test-random-m48.r69g` | ~0.4 h | Qwen's 61 val refs took ~2 min (proposal); ~700 X1s here |
| targets | `onpolicy_swap prep` -> `gen3_ng wv` (234 cells) -> `assemble` -> `retemplate` (gen5 + gen2 val) | ~0.2 h | Qwen's 350-cell wv took 7.5 min |
| train | `sft_lora.v11-olmo3-7b`, 2,194 rows (fewer if a cell gets no Olmo target), 275 steps | ~3 h | Granite gen5 runs 35.3 s/step (75/275 at 49 min, `logs/run-gen5.log`, ~6:12 PM ET); similar row lengths (Olmo mean 5,981 tokens/row) |
| sftval | olmosft v4min B k4 on the same two `.r69g` files | ~4.6 h | proposal §5.3 |
| **total** | | **~11.7 h** | + 1 h smoke/setup |
Not run, by the brief: base val, test reads, on-policy targets, SFT. Jev option alignment runs in every eval stage.

## Open points
- Sampling (DECIDED by Peter, R148, 6:31 PM ET: shared T 1.0 / top_p 0.95 for every open model). Before: Olmo used
  its model card (T 0.6, top_p 0.95); base Qwen's raw-harness runs used role `policy` (T 1.0, top_p 0.95, Granite's),
  not Qwen's card (VERIFIED: `eval.allpairs` passes no temperature for qwenraw and no runbook sets
  `BENCHBOOK_MODEL_POLICY__TEMPERATURE`). policy-models-v1 §6 step 7 says Granite and Qwen "use their own card settings";
  that is not what ran for Qwen.
- Olmo model check (6:28 PM ET): every onboarded Olmo path names the Instruct model: `policy_olmo3i` (hf_id
  `allenai/Olmo-3-7B-Instruct`), `eval.allpairs` olmoraw/olmosft TOKENIZERS, `harness.episode.TEMPLATES`,
  `sft_lora.v11-olmo3-7b` hf_ids, both olmo3 scripts. The Think model remains only in the M11 size-class ablation's
  paths (role `policy_olmo3`, `eval.allpairs` key `olmo3`, `serve_compare.sh olmo3`, `scaffold_compare_chain.sh`,
  `overnight_20261207d.sh`), kept as the record of those runs; `policy_olmo3` and the `olmo3` key now say so in comments.
- Granite/Qwen after the R148 switch: cross-version digests (branch at 28da9a360 vs main 70c0c9a1c) still equal for
  render, request, SFT and registry (`results/olmo3/equiv-olmo-r148.json`); `test_olmo_templates.py` 17 passed on main.
- The not_governed eval rows (unrelated cells) need Olmo's own no-case references (`refs` stage) before scoring.
- The gen2 val eval-loss set keeps its 3 random rows with Granite's targets (eval loss only).

## Side effect
The first cross-version run with main's code appended 8 records with `"stage": "t"` to main's
`results/provenance.jsonl` (`client._finish` logs every call; lines 301,887-301,894, 22:44 UTC). Removed 6:13 PM ET at
the coordinator's request after a copy (`results/versions/provenance.v-before-stage-t-removal-20261216.jsonl`): 301,894
-> 301,886 lines, 0 `"stage": "t"` left; the file size was checked unchanged between read and replace. The script and the
new tests now redirect `BENCHBOOK_PROVENANCE`.

## LLMs in the loop
- CPU checks: none.
- Claude-read: the choice of the 20 smoke cells is code (seeded, `results/olmo3/cells-val-smoke20.r69g.json`); the
  refusal-phrase and Markdown patterns in `format_smoke.py` are Claude's choice.
