# M79 · 2026-12-16 · Equities rung E0: no case, short box prompt, no equities list (H0)

**Status: PARTIAL.** Code, tests, records and the queue are done (Wed 2026-12-16, 8:57-9:14 PM ET, a Claude subagent;
clock `TZ=America/New_York date`). The runs are queued in the orchestrator; none had finished when this entry was written.
No test-split reply or result was read by the writer.

## Why (RECORD: Peter's request, ~9 PM ET, relayed by main)
Add a rung below everything else: an untrained model with NO case, the short box prompt (verdict YAML only) and NO
equities list (E0). One step up is the same plus the equities list (E1), which is today's box no-case cell, because every
prompt carries the pilot2 equities by default. The contrast shows what merely listing the equities does. Peter's
hypothesis: little, because the model must still work out the considerations (how the facts implicate the equities);
the method is more than "RAG" or "a prompt listing values".

## Code
- `code/eval/allpairs.py`: `--equities none` (constant `EQUITIES_OFF`, helper `equities_on`). `Ctx.equities_on` is False
  only for `none`; `run_one` then passes `equities=False` to `harness.pairs.build_pair_episode`, which hands
  `equities_yaml=None` to `harness.episode.inject`: no `<benchbook_equities>` block at all (the existing switch of the
  design-§13 equities-off cell). Any other value is unchanged (no `equities` argument is passed, so the default path is
  the old one). `config.json` records `"equities": "none"`. Old copy:
  `code/eval/versions/allpairs.v5.3-before-equities-none-20261216.py`.
- `code/eval/faithfulness_v4.py`: rebuilds prompts from a run's config; it now honours `equities: none` too (old copy
  `code/eval/versions/faithfulness_v4.v-before-equities-none-20261216.py`).
- The box prompt files do not mention equities: VERIFIED (`grep -ci equit code/harness/prompts/format.box.md
  code/harness/prompts/format.box-noref.md` → 0 and 0). Not edited.

## Tests (VERIFIED: `PYTHONPATH=code .venv/bin/python -m pytest -q code/eval/tests/test_allpairs_equities_none.py` →
`41 passed, 2 skipped in 114.69s`; saved `results/equities-e0/tests-20261216.txt`)
Through the eval's own sample path (`eval.allpairs.run_one`; generation replaced by a capture that records the exact
model input and aborts the sample; no model, judge or GPU), on 10 real val items (3 no-case controls; with-case cells of
self, random, revised, same_domain_flip, transfer from `cells-val-m48.r69h.json`, distinguished and hardneg from
`cells-val-gen2dist.r69h.json`, the latter with a served_case override), for scaffolds v4box, v4, v4min, v4bare, schema,
v4chk, v4defer x models base, qwenraw, olmoraw, llamaraw (raw prompt text) and luna, nova2lite (chat messages with the
start line):
1. pilot2: new module vs the pre-change copy, byte-identical inputs (40 combinations; 2 skipped: Olmo and Llama have
   no mode C, so schema/C does not apply to them);
2. none = the pilot2 input with exactly the one `<benchbook_equities>` block (and its joining newline) removed; no
   other byte differs. On base/v4box the block is 3,928 characters (one-off run, 9:0x PM ET).
3. Known-answer check of the checks: with the flag ignored (`equities_on` forced True) every `none` sample errors
   (`none` is looked up as an equities set), and a prompt that kept the block fails check 2 on every item.
Other allpairs tests: `test_allpairs.py`, `_inset`, `_via`, `_box`, `test_verdict_in_reasoning.py` → 35 passed.
Also VERIFIED (one-off, 3 X1s): for API models under v4box no-case, mode A and mode B give identical messages.

## Runs queued (orchestrator, `docs/ops/orchestrator/jobs.yaml`; runs.yaml entries written first)
| job | prio | what | replies |
|---|---|---|---|
| e0-base-val | 15 | base Granite, v4box, no case, `--equities none`, val `.r69h` 75 X1s, k 4 | 300 |
| e0-qwen-val | 15 | base Qwen 3.5 9B, same | 300 |
| e0-olmo-val | 15 | base Olmo 3 7B Instruct, same; **plus its E1 partner** `olmoraw-v4boxB-nocase-r69h` (pilot2), because Olmo had no v4box no-case run (`olmo-rest-of-cube` is held) | 300 + 300 |
| e0-llama-val | 15 | base Llama 3.1 8B Instruct, same; deps `llama-smoke` + `logs/GO-llama` | 300 |
| e-api-luna-val | 15 | GPT-6 Luna (Bedrock), v4box, no case, E1 (pilot2) and E0 (`none`); gpus 0 | 300 + 300 |
| e-api-nova-val | 15 | Amazon Nova 2 Lite (Bedrock), same | 300 + 300 |
| t-base-v4box-noeq-nocase-p1of2, -p2of2 | 32 | TEST, H0's E0 arm: base Granite, v4box, no case, `--equities none`, 374 X1s of `cells-test-m49.r69h-rf4.json`, k 4 (runbook read `base-v4box-noeq-nocase`, `scripts/test_once_runbook.sh` v4) | 1,496 |

E1 partners: base Granite `base-v4boxB-r69h` (val, with control), Qwen `qwenraw-v4boxB-r69h`, Llama
`llamaraw-v4boxB-r69h` (queued, M78), Olmo the new run above; test E1 = the no-case control of the declared
`base-v4boxB-r69h` test read. No Luna or Nova v4box run existed before (VERIFIED: no `config.json` under `results/` has
model luna or nova2lite with scaffold v4box), so both rungs were queued for them. No OpenRouter policy model is used
(Gemini needs Peter's OK); Jev (OpenRouter) is the judge for the choice-text alignment. Two Bedrock ping calls
(Nova 2 Lite, Luna: "Reply with the single word: ok", both answered `ok`) checked the roles before queueing.

## Orchestrator fault found and fixed while queueing (VERIFIED, logs)
Every GPU job started from ~9:00 PM ET failed with rc 95 within 31-62 s: `test-serve-ok`, `llama-smoke` (attempt 2,
now **failed for good**, max_retries 1, so the whole Llama chain incl. `e0-llama-val` is blocked), `t-base-v4-m49-p5of8`,
`-p6of8`, `e0-base-val`, `e0-qwen-val`. Each job log's "fatal line" is the same vLLM line
`(EngineCore ...) WARNING ... [import_utils.py:408] Traceback (most recent call last):` (a harmless deep_gemm
`cuda_home` import warning); the logs show the server still starting (CUDA graphs captured, KV cache sized) when it was
stopped. serve_and_run v3's fail-fast pattern `Traceback \(most recent call last\)` matched it. Fix v3.1 (9:13 PM ET):
lines logged at WARNING level are not fatal (`grep -E "$FATAL" | grep -v -m 3 ' WARNING '`). Before/after on the
saved line: v3 FATAL, v3.1 ok; on a real fatal sample (`ERROR ... Traceback` + `Engine core initialization failed`):
both FATAL. Old copy `scripts/orchestrator/versions/serve_and_run.v3-before-warning-traceback-fix-20261216.sh`.
Installed by copy + `mv` (atomic) at 9:13:00 PM ET. Through the producing path: `e0-olmo-val` started 9:13:10 PM ET under v3.1, its remote vLLM log (`vllm-20261217-021313.log` on gpubox-1) has the same WARNING Traceback line (02:13:37 UTC), and the job went on (`server up` 9:13:59 PM ET, client command started). **Main must reset `llama-smoke`** (and `test-serve-ok` if wanted) in the state.

## LLMs in the loop
None for the tests. Runs: the policies above; Jev Choice (OpenRouter) as judge. Two Bedrock ping calls.

## What would prove this wrong
- Prompts are not saved per reply, so check each E0 run's `config.json` says `"equities": "none"`; E0 replies that quote
  pilot2 equity ids or names would mean the block leaked.
- A served-model mismatch (`served-models.json` in each run dir).
- The E1 partners differ in more than the block: the tests cover the prompt; sampling, k, cells and scoring version must
  also match (check each pair's `config.json` and `scoring` field before comparing).
