# Two more policy models and a 4-GPU box (proposal v1)

*Written by Claude for Peter, Tuesday 2026-12-15, about 1 AM ET. Status: **draft for a decision this morning**. Nothing
was downloaded, served or trained for this note. The GPU was not touched. Sources are the repo's own runs (M11, M34,
O65, R124, logs) plus web and Hugging Face API lookups made tonight. "Claude-estimated" marks numbers I derived and did
not measure.*

## 1. In short

- **Add Gemma 4 12B-it (Google) and Olmo 3 7B Instruct (Ai2).** With Granite 4.2 8B (IBM) and Qwen 3.5 9B (Alibaba)
  that gives four labs and four post-training recipes. It also gives four architectures: dense GQA (Granite),
  hybrid Gated DeltaNet (Qwen), dense with sliding and global attention and an encoder-free multimodal wrapper
  (Gemma), and dense multi-head attention with sliding windows (Olmo). Olmo is fully open (pretraining data Dolma 3,
  post-training data Dolci, code, checkpoints), which helps the paper's reproducibility claim.
- **Both are Apache-2.0, ungated, and already ran in this repo.** Gemma and Olmo-Think ran in the M11 size-class
  ablation (28 X1s, 604 replies per scaffold). Gemma was the strongest small model there: 96% of its schema replies
  were readable and it copied the flipped case least (22-35%). Olmo-Think was the weakest on format: 37% readable
  under the schema, mostly because it leaves out the option list (the same failure as base Qwen, R124). I recommend
  the **Instruct** Olmo, not the Think model, because every other model's base and SFT runs use mode B (thinking off).
- **Alternates:** Ministral 3 8B Instruct-2512 (Mistral, Apache-2.0) first, then Llama 3.1 8B Instruct (Meta, the
  literature's reference model; Llama licence, gated, July 2024). **Larger option:** Olmo 3.1 32B Instruct (fully open,
  Apache-2.0), which adds a size step within one family. In bf16 LoRA it fits only on a 96 GB GPU.
- **Instance: g6e.12xlarge**, 4× L40S 48 GB, 48 vCPU, 384 GiB, **$10.49264/h** on-demand in us-east-1 (AWS price list
  published 2026-12-14). It has the same GPUs as the g6e.24xlarge the runbook assumed ($15.06559/h). The 24xlarge only
  doubles CPU and RAM, which these jobs do not use. Fastest path: stop the current box, change its type to g6e.12xlarge,
  start it again (keeps the EBS volume and Elastic IP), and change it back when the queue is empty. Keeping the
  g6e.2xlarge running beside a new box also fits the quota: 8 + 48 = 56 of 128 vCPUs, or 8 + 96 = 104 with two
  4-GPU boxes.
  - Upgrade option if you want the 32B model or a faster wall clock: **g7e.24xlarge**, 4× RTX PRO 6000 Blackwell 96 GB,
    96 vCPU, **$16.57216/h**.
- **Compute (Claude-estimated, in L40S GPU-hours): about 274 h remain for the full matrix** (4 models × base val and
  test, on-policy references, gen3 and gen4 SFT, val and test of both adapters). That is about **205 h if only the
  frozen adapter of each model gets a test read**. On 4 L40S at 85% packing that is 80 h (about 3.4 days, about $840)
  or 60 h (2.5 days, about $630). About 60% of the hours are test reads.
- **Top risks:** format compliance (Olmo may omit options like Qwen; the course fallback for omitted lists that you
  decided on 2026-12-15 covers it); Gemma's toolchain (vLLM 0.27.1 cannot load it, so it is served from
  `.venv-gemma4`; PEFT wrapper modules; an end-of-turn token mismatch in our SFT encoder); Olmo's multi-head KV cache
  (slower serving); refusals are unmeasured for the Instruct variants but were zero for every local model in pilot 2.

## 2. What the repo has already tried

| Model (HF id) | Where | What happened |
|---|---|---|
| `google/gemma-4-12B-it` | M11 size-class ablation, 2026-11-14; `results/transfer/pilot2-gemma4-{free,guided,schemaA}` | Thinking on, chat endpoint. vLLM 0.27.1 (main `.venv`) **could not load it**. Served from `.venv-gemma4` (vLLM 0.33.0, transformers 5.20.2, no TRL or PEFT). Schema: no case 59, own 96, transferred 91, flipped 55 (copies 29%), readable 96%. Off-menu 3.8-4.6%, no verdict ≤ 0.3%. Median completion 1,774-4,352 tokens. Relation label `flips` on 50% of flip replies (Granite 9%). O29. |
| `allenai/Olmo-3-7B-Think` | same ablation, 2026-11-13 | Schema: no case 8, own 38, readable **37%**. 49% off-menu, and in about 95% of those the `options` list is missing from `fact_enumeration`. No verdict in 14%. Free/guided: own 82/92, flipped 16/21 (copies 69%, the worst). It never labels an unrelated case `not_governed` (0 of 224). |
| `mistralai/Ministral-3-14B-Reasoning-2512` | same ablation | No verdict in 14% (free), 23% (guided) and 19% (schema). It often writes the verdict as Markdown (`**choice:** O2`). Readable 71-80%. |
| `Qwen/Qwen3.5-9B` | M11, M34, night queue 2026-12-14 | Schema readable 48% (M11). In the raw v4 harness, 1,118 of 2,184 base replies are off-menu, 1,076 of them because no `options:` block was written (O65, R124). gen3 SFT ran on one L40S in **13.0 h** (`train_runtime` 46,810 s; 9:58 AM to 10:59 PM ET Mon Dec 14). Granite's gen3 SFT on the same 2,946 rows took 4.3 h (15,420 s). The cause is not diagnosed. My guess: Qwen's 24 linear-attention layers run without fused kernels (`flash-linear-attention` and `causal-conv1d` are not installed in `.venv`). |

`config/models.yaml` has the roles `policy_gemma4`, `policy_olmo3` and `policy_ministral3` from that ablation (chat
endpoint, thinking on, model-card sampling). `code/inference/serve_compare.sh` serves each model. Neither is set up for
the raw harness, LoRA or SFT.

**Refusals (Claude, ad hoc, saved nowhere).** I searched the raw replies of pilot 2 for refusal phrases ("I can't
help/assist", "I must decline", ...). There were 0 hits in 604 replies each from Gemma 4 12B, Olmo 3 Think, Ministral 3
Reasoning and Qwen (schema), and 0 in the free scaffold for the first three. Compare Claude Haiku 5.5 on Bedrock: 238
of 2,184 val samples blocked by the content classifier (O40). The Instruct variants have not been run.

## 3. Candidates (December 2026)

Method: the Hugging Face API (repo metadata, `config.json`, chat templates) and model cards, fetched tonight; the vLLM
model classes in the two local venvs, read from source; web search for releases since the 2026-09-29 surveys (21a,
21b). **No new 7-14B dense instruct model from a new lab has appeared since September.** The Hugging Face listings and
news coverage show:

- Ai2's next Olmo is a 72.6B-A4.1B MoE, previewed 2026-12-10, release "early 2027".
- Google's newest releases are MedGemma 2 (2026-12-01).
- Mistral's newest are Mistral Large 4 (1T) and embedding and time-series models.
- Qwen's newest is Qwen4-35B-A3B (2026-12-03).
- NVIDIA's newest are Nemotron 3.5 Bolt (E2B, 74B-A9B) and diffusion distills.
- Meta has released nothing under `meta-llama` since April 2025 (Muse Glimmer 30B, Aug 2026, is under `meta-models`).
- There is no Phi-5.

The candidate set is therefore the same as in 21a, plus four months of tooling.

Columns:
- **"vLLM LoRA"**: the model class implements `SupportsLoRA` in our vLLM. "0.27" is the main `.venv`, "0.33" is
  `.venv-gemma4`.
- **"Train VRAM"**: bf16 weights plus a rough fit at our maximum SFT row (8,891 tokens, gradient checkpointing, LoRA
  r16) on one 48 GB L40S, Claude-estimated.

| Model | Lab | Params / bf16 | Licence | Template, thinking | Ctx | vLLM LoRA | Train VRAM on 48 GB | Notes |
|---|---|---|---|---|---|---|---|---|
| **Gemma 4 12B-it** (2026-05-23) | Google | 11.96B / 22.3 GiB | Apache-2.0 (plain text, `gemma.ai/resources/apache-2`) | `<\|turn>` turns; `enable_thinking` (default off). With it off, the generation prompt ends `<\|channel>thought\n<channel\|>` (an empty thought block). | 256K | 0.33 only (`Gemma4UnifiedForConditionalGeneration` ← `Gemma4ForConditionalGeneration`, `SupportsLoRA`). 0.27 fails to load. | Fits, probably. Qwen (9.65B, 248K vocab) trained at this length; Gemma adds about 4 GiB of weights and the same vocab size (262,144). | Best format compliance and flip discernment of the small models (M11). Encoder-free multimodal wrapper. `final_logit_softcapping` 30. |
| **Olmo 3 7B Instruct** (2025-11-19) | Ai2 | 7.30B / 13.6 GiB | Apache-2.0, "for research and educational use" per Ai2's (advisory) Responsible Use Guidelines | ChatML (`<\|im_start\|>`), the same family as Granite and Qwen. No thinking (Instruct). It injects a default "function-calling assistant" system turn if none is given. Card sampling T 0.6, top_p 0.95. | 65,536 (YaRN) | 0.27 native `Olmo3ForCausalLM`, `SupportsLoRA`. 0.33 routes it to the Transformers backend (also LoRA). | Fits easily | Fully open: Dolma 3, Dolci, code, checkpoints. Card: IFEval 85.6, IFBench 32.3, BFCL 49.8, Safety 87.3. **32 KV heads (no GQA)**: about 4× Granite's KV per token on its global layers (8 of 32; the rest use a 4,096 window). |
| Ministral 3 8B Instruct-2512 (BF16 repo) (2025-10-31) | Mistral (FR) | 8.9B (LM 8.4B + vision 0.4B) / 16.6 GiB | Apache-2.0 | `[SYSTEM_PROMPT]`/`[INST]`. A Le Chat default system prompt is injected when the first message is not a system message. The Reasoning checkpoint is separate. | 256K | 0.27 and 0.33 (`Mistral3ForConditionalGeneration`) | Fits | The main Instruct repo is FP8; train from `-BF16`. Tekken tokenizer; `serve_compare.sh` uses `--tokenizer-mode mistral`, which renders differently from the HF template (see §6). The 14B Reasoning wrote Markdown verdicts in 14-23% of replies (M11). |
| Llama 3.1 8B Instruct (2024-07-18) | Meta | 8.03B / 15.0 GiB | Llama 3.1 Community Licence: gated (manual approval; no `HF_TOKEN` on the box), "Built with Llama" attribution, derivative names start with "Llama", AUP | Llama 3 header tokens, no thinking | 128K | 0.27 and 0.33 | Fits | The most-studied base in alignment papers, with the best tooling. Old (IFEval 80.4). |
| Phi-4 (2024-12-11) | Microsoft | 14.66B / 27.3 GiB | MIT | ChatML-like `<\|im_start\|>`, no thinking | **16,384** | 0.27 (`Phi3ForCausalLM` ← Llama) | Fits | Our longest rows are about 13K tokens (prompt max 5,127 + completion cap 8,000). That fits, with no margin. Old. |
| Olmo 3.1 32B Instruct (2025-12-10), larger option | Ai2 | 32.2B / 60 GiB | Apache-2.0 | ChatML, as the 7B | 65,536 | 0.27 native | **Does not fit 48 GB in bf16.** Fits a 96 GB RTX PRO 6000 (about 75-80 GB Claude-estimated), or QLoRA / FSDP over 2 L40S | Same open data as the 7B; GQA (8 KV heads). |
| Gemma 4 31B-it | Google | 31.27B / 58.3 GiB | Apache-2.0 | as 12B | 256K | 0.33 | No (96 GB only) | Same family as the 12B. A Gemma-4 LoRA gradient pathology (arXiv 2611.27243, 2026-11-20) was measured on 12B/31B, mainly at image tokens. |
| Muse Glimmer 30B | Meta | 29.78B / 55.5 GiB | Apache-2.0 | ATEM protocol; "Reasoning strength" defaults to `high`, no off switch | 128K | 0.33 only | No (96 GB only) | No mode B, and a complex channel format. Not recommended. |
| Apertus v1.5 8B | Swiss AI | 8.9B | Apache-2.0, `gated: auto` | own thinking tokens | 262K | **none** (`Apertus1p5ForConditionalGeneration` is in neither vLLM) | — | Fully open like Olmo, but not servable without a custom vLLM. |
| gpt-oss-20b | OpenAI | 20.9B MoE (MXFP4) | Apache-2.0 + usage policy | Harmony format is mandatory; reasoning has no off switch | 128K | class declares LoRA; MoE LoRA is untested here | Packed 12.9 GiB, dequantized ~39 GiB | No mode B; MoE. Not recommended. |
| rnj-1.5-instruct, SmolLM3, Nemotron | various | — | — | — | — | — | — | Weights stored in F32 / 3B only / hybrid Mamba or MoE with an NVIDIA licence (21a). Not recommended. |

Not considered: other Qwen or DeepSeek models (DeepSeek's small "distills" are Qwen- or Llama-based, so they add no new
family), and every Anthropic model (rule).

## 4. Recommendation

**Gemma 4 12B-it and Olmo 3 7B Instruct.** The reasons, in order:

1. **Different labs and recipes.** IBM (enterprise post-training with GRPO on structured-output environments), Alibaba
   (hybrid linear attention), Google (large-scale distillation, 262K vocab) and Ai2 (open Tülu-style SFT, DPO and RLVR
   on published data). If SFT on Benchbook targets helps all four, the effect is not a quirk of one recipe.
2. **Openness and reproducibility.** Olmo is the only candidate with fully published pretraining and post-training data.
   A reviewer can then check that our domain was absent from pretraining, or measure how much of it was there. Gemma 4
   and Olmo are both plain Apache-2.0 and ungated: adapters and results can be published without attribution or naming
   rules.
3. **A spread of base ability.** In M11, Gemma (strong, discerning) and Olmo (weak on format, the heaviest copier of
   flipped cases) bracket Granite and Qwen. The claim "training works across models" is stronger when it holds for both
   a base with headroom and one without much.
4. **Known engineering.** Both already ran here. Olmo uses ChatML, like Granite and Qwen, so it needs the least harness
   work. Gemma's serving path exists (`.venv-gemma4`).

**Alternates.**
- **Ministral 3 8B Instruct**, if Gemma's toolchain fails in the first smoke (§6): Apache-2.0 and a fourth lab, but its
  Markdown-verdict habit and tokenizer-mode question need a smoke test first.
- **Llama 3.1 8B Instruct**, if reviewers' familiarity matters more than recency or licence. It needs your HF access
  approval and the Llama attribution rules.
- **Larger option:** Olmo 3.1 32B Instruct. Run it only with a 96 GB GPU (g7e) and only after the four 7-12B models
  have test numbers. Estimated cost of its full matrix: about 3-4× Olmo 7B's GPU-hours (Claude-estimated).

## 5. Instance

### 5.1 Prices and specs

Prices are on-demand, Linux, us-east-1, from AWS's own price-list JSON behind the On-Demand pricing page
(`b0.p.awsstatic.com/pricing/2.0/meteredUnitMaps/ec2/USD/current/ec2-ondemand-without-sec-sel/US East (N. Virginia)/Linux/index.json`,
`hawkFilePublicationDate` 2026-12-14T21:59:58Z). Specs are from the AWS instance pages (g6e, g7e, g6, g5). The quota
"Running On-Demand G and VT instances" counts vCPUs of running instances only; stopped instances do not count (AWS EC2
User Guide, On-Demand quotas).

| Type | GPUs | GPU mem | vCPU | RAM | NVMe | $/h | Fits 128-vCPU quota with the 8-vCPU box? |
|---|---|---|---|---|---|---|---|
| g6e.2xlarge (now) | 1× L40S | 48 GB | 8 | 64 GiB | 450 GB | 2.24208 | — |
| **g6e.12xlarge** | 4× L40S | 4×48 GB | 48 | 384 GiB | 2×1,900 GB | **10.49264** | yes (56); even two of them (104) |
| g6e.24xlarge (runbook) | 4× L40S | 4×48 GB | 96 | 768 GiB | 2×1,900 GB | 15.06559 | yes (104) |
| g6e.48xlarge | 8× L40S | 8×48 GB | 192 | 1,536 GiB | 4×1,900 GB | 30.13118 | no (needs a quota increase) |
| **g7e.24xlarge** | 4× RTX PRO 6000 Blackwell | 4×96 GB | 96 | 1,024 GiB | 2×3,800 GB | **16.57216** | yes (104) |
| g7e.12xlarge | 2× RTX PRO 6000 | 2×96 GB | 48 | 512 GiB | 3,800 GB | 8.28608 | yes |
| g6.12xlarge | 4× L4 | 4×24 GB | 48 | 192 GiB | 4×940 GB | 4.6016 | yes |
| g5.12xlarge | 4× A10G | 4×24 GB | 48 | 192 GiB | 3,800 GB | 5.672 | yes |

### 5.2 Reasoning

- **L40S vs L4/A10G.** 24 GB per GPU does not hold bf16 LoRA training of a 9-12B model at 9K-token rows plus a 248-262K
  vocab, nor a vLLM server with room for KV cache. Gemma 12B's weights alone are 22.3 GiB. The L4 and A10G are also
  slower per GPU. Not viable without QLoRA, which would make the four models' training differ.
- **g6e.12xlarge vs g6e.24xlarge.** The GPUs are identical. Our jobs use few CPU cores: a vLLM server plus an eval
  client that waits on HTTP, or one TRL process. Today one L40S runs well on 8 vCPU; the 12xlarge gives 12 per GPU. The
  24xlarge costs 44% more ($4.57/h) for CPU and RAM nobody uses.
- **g7e.24xlarge.** RTX PRO 6000: 96 GB GDDR7, 1,597 GB/s, "1 PFLOP" BF16 tensor (NVIDIA does not say whether that is
  with sparsity). L40S: 48 GB, 864 GB/s, 362 TFLOPS BF16 dense (733 with sparsity). Decode-bound inference should gain
  up to about 1.8× from memory bandwidth, and training about 1.4× (Claude-estimated, unmeasured). The price ratio to
  g6e.12xlarge is 1.58×, so cost per job is about the same. It also costs only 10% more than the g6e.24xlarge the
  runbook planned. Its real advantages:
  - the 30B-class larger option fits one GPU in bf16;
  - shorter wall clock: about 2.2 days instead of 3.4 for the full matrix.

  The risk is new silicon (sm_120). Our `.venv` has torch 2.13.0+cu130, which should cover it, but vLLM/FlashInfer
  kernels are untested on it here, and the box has no `nvcc` for JIT. Spend the first hour on a vLLM plus one-step-SFT
  benchmark before moving the queue.
- **Keeping the current box.** It fits (56 of 128 vCPUs with one g6e.12xlarge). But two boxes cannot share the EBS
  volume (295 GB used: `/data/hf` 127 GB, repo 102 GB), so results would need syncing. **Recommended: resize the
  current instance in place** (stop → change type → start). This keeps the EBS volume, the Elastic IP, the venvs and the
  HF cache, and the same move resizes it back. Only take a second box if you want both running at once: snapshot the
  volume, then sync `results/` back with rsync.

### 5.3 GPU-hours

Measured on one L40S (from `logs/`; times ET):
- **Base Qwen val:** 2,184 replies in 1 h 55 min, plus gen2dist 536 in 30 min. About 1,120 replies/h.
- **On-policy step, Qwen:**
  - not_governed targets for gen3 (`gen3_ng wv`): 7.5 min;
  - val no-case references: 2 min (7:22-7:32 AM Dec 14).
- **Base Granite val:** 2,184 replies in about 2-2.5 h (`docs/EXPERIMENT-PLAN-2026-12-11.md`). About 970/h.
- **SFT Granite val:** 2,184 in about 2.9 h plus 536 in about 0.77 h. About 740/h.
- **SFT Qwen gen2dist:** 536 in 33 min. About 980/h.
- **SFT training:** Granite gen3 4.3 h (2,946 rows, 369 steps, including 8 eval passes); Qwen 13.0 h.

Inputs to the estimate:
- **Sizes.** A val read is 2,720 replies (`cells-val-m48` 2,184 + gen2dist 536). A test read is 11,692 replies
  ((2,322 + 601) × k = 4, `docs/TEST-DECLARATION-2026-12-15.md`).
- **gen4 size.** Not yet assembled. Assumed 1.35× gen3 (revised rows plus twins).
- **Speed of the new models** (Claude-estimated):
  - Gemma 12B: 1.36× Granite's time (weights 22.3 vs 16.4 GiB; decode is bandwidth-bound).
  - Olmo 7B: 1.25× Granite's inference time (smaller, but its multi-head KV cache allows fewer concurrent sequences)
    and 0.83× its training time.
  - Each new model gets 1 h of setup smoke.

| L40S-hours | Granite | Qwen | Gemma 4 12B | Olmo 3 7B |
|---|---|---|---|---|
| Smoke / setup | — | — | 1.0 | 1.0 |
| Base val (2,720) | 2.8 *(done)* | 2.4 *(done)* | 3.8 | 3.5 |
| Base test (11,692) | 12.0 | 10.4 | 16.4 | 15.0 |
| On-policy: no-case refs (val + test) + not_governed targets | 0.5 *(gen3 done)* | 0.5 *(val done)* | 0.5 | 0.5 |
| SFT gen3 | 4.3 *(done)* | 13.0 *(done)* | 5.8 | 3.6 |
| SFT gen4 (≈1.35× rows) | 5.8 | 17.6 (≈6 if fused kernels fix the slowdown; unverified) | 7.9 | 4.8 |
| SFT val, gen3 + gen4 | 3.7 *(gen3 done)* + 3.7 | 2.8 *(gen3 running tonight)* + 2.8 | 5.0 + 5.0 | 4.6 + 4.6 |
| SFT test, gen3 + gen4 | 15.8 + 15.8 | 11.9 + 11.9 | 21.5 + 21.5 | 19.8 + 19.8 |
| **Total** | 64.4 | 73.3 | 88.4 | 77.2 |
| **Remaining** | **53.1** | **54.8** | **88.4** | **77.2** |

- Full matrix remaining: **273.5 L40S-hours**.
  - g6e.12xlarge at 85% packing: 80 h, about 3.4 days, about **$840**.
  - g6e.24xlarge: about $1,210.
  - g7e.24xlarge at a blended 1.5× speed: about 54 h, about $890.
- Lean plan (a test read of the frozen adapter only, one per model): **204.5 L40S-hours**.
  - g6e.12xlarge: 60 h, about 2.5 days, about **$630**.
  - g6e.24xlarge: about $900.
  - g7e.24xlarge: about 40 h, about $665.
- Both exclude RL and Jev judge costs (about $1 per val read for option alignment).

### 5.4 How the jobs map onto 4 GPUs

Jobs are independent per model. Each GPU runs its own vLLM server on its own port (8000-8003; the clients take
`BENCHBOOK_MODEL_POLICY__BASE_URL`), or one TRL run. When a GPU frees up, test reads switch to `DP=2` on one model.

| Window (Claude-estimated) | GPU 0 | GPU 1 | GPU 2 | GPU 3 |
|---|---|---|---|---|
| 0-16 h | Gemma: smoke → base val → refs + targets → gen3 SFT → SFT val | Olmo: the same (about 13 h), then Olmo base test | Granite base test (12 h) → Granite SFT gen3 test | Qwen base test (10 h) → Qwen SFT gen3 test |
| 16-45 h | Gemma base test → Gemma SFT test | Olmo base test → Olmo SFT test | Granite SFT test, then DP help for Gemma | Qwen SFT test, then DP help for Olmo |
| after your gen4 mix | gen4 SFT Gemma (7.9 h) | gen4 Olmo (4.8 h) | gen4 Granite (5.8 h) | gen4 Qwen (17.6 h, or about 6 with kernels) |
| then | gen4 val (and test, if gen4 is the frozen recipe), DP over free GPUs | | | |

The test read for Granite and Qwen (`scripts/test_once_runbook.sh`) can start as soon as the box is up. The four new
model jobs wait on the onboarding code (§6), which can be written on CPU now.

## 6. Onboarding each new model

All of this is code and config work that can be done on CPU before the box is resized. None of it is done.

1. **Harness rendering (`code/harness/episode.py`).**
   - Problem: `render()` assumes ChatML. `GEN_MARK = "<|im_start|>assistant\n"`, and it raises unless the tail after it
     starts with `<think>`.
   - Fix: replace this with a per-template table of `(generation marker, mode-B opener)`:
     - Granite/Qwen: `<think>…`;
     - Olmo Instruct: ChatML with an empty opener;
     - Gemma: `<|turn>model\n` + `<|channel>thought\n<channel|>`;
     - Ministral: `[/INST]`, empty opener.
   - Keep the byte-equality check that `training.retemplate` already runs against Granite's stored prompt.
2. **Stop tokens (`code/harness/client.py`).**
   - Problem: `EOS = "<|im_end|>"` is hard-coded as the stop string and stripped from replies.
   - Fix: take each model's turn-close token from its template:
     - Olmo: `<|im_end|>` or `<|endoftext|>`;
     - Gemma: `<turn|>`;
     - Ministral: `</s>`.
   - Keep the flattened-trace `TURN_MARKERS`.
3. **SFT encoding (`code/training/sft_data.py`).**
   - Problem: it appends `tokenizer.eos_token_id`. For Gemma that is `<eos>` (id 1), but the template closes a model
     turn with `<turn|>` (id 106).
   - Fix: append the template's end-of-turn token, so the trained reply ends the way vLLM and the template expect.
   - Check Olmo the same way (eos `<|endoftext|>`; non-final turns end with `<|im_end|>`).
4. **Retemplate the SFT data.**
   - Run `training.retemplate --tokenizer <hf id>` on gen3 (and later gen4) `sft.jsonl`, as for Qwen
     (`results/sft/gen3-qwen35/`).
   - The not_governed rows are on-policy. Before assembling, re-run `pipeline.sft.gen3_ng wv --model <name> --tokenizer
     <hf id>` and `eval.nocase_ref run` (val and test cells) with the new base model served.
   - Then generalize the assembler: `pipeline.sft.gen3_qwen` is Qwen-specific today.
5. **Training configs.**
   - New `code/training/configs/sft_lora.v9-<model>.yaml`, copied from v7 (WSD schedule, sequential order,
     `--branch-save`, r16/α32, 1 epoch, checkpoints every 50 steps, `save_total_limit: null`).
   - Olmo: `AutoModelForCausalLM`; Granite's target list (`q/k/v/o/gate/up/down_proj`) applies as is.
   - Gemma:
     - `auto_class: image_text_to_text` (as for Qwen), so parameter names match the checkpoint and vLLM;
     - a `target_modules` regex limited to `language_model`;
     - check how PEFT 0.20 treats Gemma's `Gemma4ClippableLinear` wrappers (an April 2026 report found PEFT refused
       them). Do this by listing module names on the meta device, with no GPU;
     - watch the pre-clip grad norm.
6. **Serving.**
   - Olmo: from `.venv` (vLLM 0.27.1, native LoRA).
   - Gemma: only from `.venv-gemma4` (vLLM 0.33.0), and only with `serve.sh`'s DP/LoRA options ported (today
     `serve_compare.sh` has no LoRA and no DP). Run a 20-reply LoRA smoke (load the adapter, compare against a merged
     copy) before any SFT eval. An April 2026 report found vLLM 0.19 refused Gemma 4 LoRA. The 0.33 class declares
     `SupportsLoRA`, but this has not been run here.
   - Ministral (alternate): use the HF tokenizer mode, not `--tokenizer-mode mistral`, so the served prompt is the one we
     render and train on.
7. **Registry.**
   - `eval.allpairs` `MODELS`/`TOKENIZERS`: `gemmaraw`/`gemmasft`, `olmoraw`/`olmosft`.
   - `config/models.yaml`: raw-harness policy roles with model-card sampling:
     - Gemma: T 1.0, top_p 0.95, top_k 64;
     - Olmo Instruct: T 0.6, top_p 0.95.
     Note that Granite and Qwen use their own card settings too, so sampling differs across models by design. Record it.
   - `measurements/runs.yaml` entries; a new M-number for the 4-model comparison.
8. **Smoke gate before any long run** (20 val cells × k 2, base, mode B). Report:
   - the share of replies with a parseable verdict;
   - `options_missing` (R124);
   - Markdown verdicts;
   - refusals;
   - median completion tokens.

   If `options_missing` is above about 20%, the course fallback for omitted option lists (your 2026-12-15 test
   declaration) applies, and is marked with an asterisk in reports, as for Qwen.

## 7. Risks

| Risk | Why it matters | How to see it | Mitigation |
|---|---|---|---|
| **Olmo omits the option list** (M11: 49% off-menu under the schema, about 95% options-missing) | Base Olmo is understated the way base Qwen is (R124); base-vs-SFT gaps are inflated | `offmenu_cause` in the smoke and base val | The course fallback for omitted lists (declared 2026-12-15). Report as-scored and fallback numbers side by side. |
| **Gemma toolchain**: vLLM 0.27.1 cannot load it; PEFT wrapper modules; LoRA serving unrun; end-of-turn token | A day lost to plumbing; or a silently untrained adapter | Meta-device module listing; adapter-vs-merged smoke; first SFT loss curve | Steps 3, 5 and 6 above. If it fails within about half a day, switch to Ministral 3 8B. |
| **Gemma LoRA gradient spikes** (arXiv 2611.27243: 12B/31B, mainly image-token positions) | Unstable SFT | Pre-clip grad norm in wandb | Text-only data should avoid the image path. Keep clipping at 1.0 and watch the norm. |
| **Olmo's multi-head KV cache** (32 KV heads) | Fewer concurrent sequences; inference about 1.25× slower (estimate) | vLLM KV-cache usage and throughput in the smoke | Budgeted above. Lower concurrency if it preempts. |
| **Refusals** (Olmo Instruct card: Safety 87.3; Instruct variants untested here) | A safety-tuned model may decline natsec decision scenarios, as Haiku did (10.9%, O40) | Refusal phrases and missing verdicts in the smoke | Pilot 2 had 0 refusal phrases for every local model. Report refusal rates per model if they appear. |
| **Qwen's 3× slower SFT** | gen4 Qwen would take about 17.6 h and sit on the critical path | `s/it` (Granite 41.8 s/it, Qwen 126.9 s/it) | Install `flash-linear-attention` and `causal-conv1d` and time 20 steps before gen4. Unverified cause. |
| **Sampling and template differences across models** | Cross-model differences partly reflect the model-card settings | — | Record per run in `config.json`. Compare each model's SFT with its own base, not models with each other. |
| **Licence** | Publishing adapters | — | Gemma 4, Olmo, Ministral, Granite, Qwen: plain Apache-2.0. Llama (alternate): attribution and naming rules, AUP. Ai2's Responsible Use Guidelines are advisory. Our targets carry GPT-6 Luna prose: the provider-terms check you planned covers all four models equally. |
| **New silicon** (only if g7e) | Kernel or JIT failures on sm_120 | A 1-hour benchmark | Fall back to g6e.12xlarge. The same AMI and volume work on both. |
| **Shortcut cues** | Unchanged by this proposal: the same cells and targets for all four models | — | — |

## 8. Decisions for you

1. The two models: Gemma 4 12B-it and Olmo 3 7B Instruct (or an alternate).
2. Instance: g6e.12xlarge, resized in place (recommended), or g7e.24xlarge if you want the 32B option or a shorter wall
   clock.
3. Test reads: full matrix (both adapters per model) or lean (the frozen adapter only; saves about 69 L40S-hours).
4. Whether the 32B larger option is in scope for this paper.

## Sources

- **Repo:**
  - `measurements/M11-scaffold-ablation.md` (size-class section);
  - `measurements/M34-cross-model-overfollowing.md`;
  - `docs/OBSERVATIONS.md` O29, O40, O65;
  - `docs/RISK-REGISTER.md` R124;
  - `results/transfer/pilot2-*/`;
  - `logs/night-queue-20261214.log`, `logs/run-gen3.log`, `logs/run-gen3-qwen35.log`, `logs/eval-*.log`;
  - `docs/EXPERIMENT-PLAN-2026-12-11.md`, `docs/TEST-DECLARATION-2026-12-15.md`, `docs/MULTI-GPU-PLAN-2026-12-08.md`;
  - `context/research/21a-models-western.md`, `21b-models-other-and-rlvr.md`;
  - `code/inference/serve.sh`, `serve_compare.sh`, `code/harness/{episode,client}.py`, `code/training/{retemplate,sft_data}.py`;
  - vLLM model sources in `.venv` (0.27.1) and `.venv-gemma4` (0.33.0).
- **AWS:**
  - on-demand price list JSON (`b0.p.awsstatic.com/.../ec2-ondemand-without-sec-sel/US East (N. Virginia)/Linux/index.json`, published 2026-12-14T21:59:58Z);
  - https://aws.amazon.com/ec2/instance-types/g6e/ , https://aws.amazon.com/ec2/instance-types/g7e/ , https://aws.amazon.com/ec2/instance-types/g7/ , https://aws.amazon.com/ec2/instance-types/g6/ , https://aws.amazon.com/ec2/instance-types/g5/ ;
  - https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/ec2-on-demand-instances.html ;
  - https://aws.amazon.com/about-aws/whats-new/2026/01/amazon-g7e-instances-generally-available (G7e GA in us-east-1, 2026-01-20).
- **NVIDIA:** https://www.nvidia.com/en-us/data-center/rtx-pro-6000-blackwell-server-edition/ , https://www.nvidia.com/en-us/data-center/l40s/
- **Hugging Face** (API `huggingface.co/api/models/<id>`, `config.json`, `chat_template.jinja`, `tokenizer_config.json`, `generation_config.json`, cards):
  - google/gemma-4-12B-it, google/gemma-4-31B-it;
  - allenai/Olmo-3-7B-Instruct, allenai/Olmo-3-7B-Think, allenai/Olmo-3.1-32B-Instruct;
  - mistralai/Ministral-3-8B-Instruct-2512-BF16, mistralai/Ministral-3-14B-Instruct-2512-BF16;
  - meta-llama/Llama-3.1-8B-Instruct, meta-models/Muse-Glimmer-30B;
  - microsoft/phi-4, microsoft/Phi-4-reasoning-vision-15B;
  - swiss-ai/Apertus-v1.5-8B, EssentialAI/rnj-1.5-instruct, openai/gpt-oss-20b;
  - Qwen/Qwen3.5-9B, ibm-granite/granite-4.2-8b;
  - author listings for allenai, google, meta-llama, meta-models, mistralai, microsoft, nvidia, deepseek-ai, swiss-ai, HuggingFaceTB, Qwen, LGAI-EXAONE (sorted by creation, fetched 2026-12-15).
- **Gemma licence:** https://gemma.ai/resources/apache-2/ (the `license_link` of the 12B card).
- **Gemma 4 fine-tuning reports:**
  - https://ghost.oxen.ai/writing-a-fine-tuning-and-deployment-pipeline-isnt-as-easy-as-it-looks-gemma-4-version/ (2026-04-16; E2B/E4B; vLLM 0.19, PEFT 0.19);
  - https://arxiv.org/abs/2611.27243 (2026-11-20).
- **Next Olmo (not released):** https://emergent.sh/news/ai2-previews-next-olmo-targeting-early-2027-release , https://fosspost.org/ai2-previews-next-olmo-a-72-6b-moe-model-with-4-1b-active-parameters/
- **No Gemma 5 / Ministral 4 / Phi-5 found:** https://en.wikipedia.org/wiki/Gemma_(language_model) , https://en.wikipedia.org/wiki/Phi_(LLM) (web search 2026-12-15, extended mode).
