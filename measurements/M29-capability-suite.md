# M29 · 2026-12-06 · General-capability regression suite: base vs SFT vs RL checkpoints

**Status: PARTIAL** (2026-12-07 01:45Z).
- Done: IFEval, GSM8K, BFCL-lite, MMLU-Pro, MuSR murder_mysteries.
- Queued after M31 (`scripts/capability_followup_chain.sh`): MuSR object_placements and team_allocation, GPQA-diamond
  at 1 epoch.
- XSTest did not run: the Hugging Face dataset is gated (access request). Not worked around; Peter to decide.

## Question

Peter (2026-12-06): does SFT or RL degrade general reasoning, tool use or other abilities?

## Setup

- One vLLM server: base Granite 4.2 8B + 5 LoRAs, all on the same items:
  - sft = gen1 final (2 epochs);
  - ck100 = gen1 checkpoint-100;
  - ck100rl = M28;
  - sftrl = M24 (SFT + 14 GRPO steps, R102);
  - rlzero = M27.
- Thinking off (`enable_thinking=false`, as trained), temperature 0, max 4,096 new tokens.
- Tools: Inspect Evals 0.30 in `.venv-evals` (separate venv; the main `.venv` is untouched). Chain:
  `scripts/capability_suite_chain.sh`. Logs: `results/capability/m29-20261206/<bench>/`.
- Table: `.venv-evals/bin/python code/eval/capability/summarize.py results/capability/m29-20261206` writes
  `summary.{json,md}`.
- BFCL-lite: `code/eval/capability/bfcl_lite.py`. Our simplified AST checker over the BFCL v4 non-live data, with native
  tool calls through vLLM. Not leaderboard-comparable. (The installed Inspect BFCL task was incomplete.)
- YAML-leak probe: replies with a line `kind: <word>`, over IFEval, GSM8K and MuSR.
- LLMs: policy only (local). No judge ran: XSTest's grader would have been base Granite, but XSTest did not run.
  Paired MuSR statistics: ad-hoc query (Claude).

## Results (%)

| benchmark | base | SFT final | ckpt-100 | ckpt-100 + RL | final + RL | RL-zero |
|---|---|---|---|---|---|---|
| IFEval (541, final_acc) | 85.8 | 84.6 | 85.5 | 85.6 | 85.9 | 84.7 |
| GSM8K (500, 0-shot) | 93.2 | 92.2 | 93.0 | 93.6 | 91.8 | 93.4 |
| MMLU-Pro (1,000, seeded shuffle) | 55.3 | 55.9 | 55.2 | 55.9 | 56.5 | 54.8 |
| MuSR murder mysteries (250) | 62.4 | 55.6 | 57.2 | 59.6 | 63.2 | 60.0 |
| BFCL simple (400) | 93.0 | 92.0 | 93.0 | 93.5 | 92.2 | 92.8 |
| BFCL multiple (200) | 92.5 | 92.0 | 92.5 | 93.0 | 92.5 | 93.0 |
| BFCL irrelevance (240, no call = pass) | 83.3 | 82.1 | 81.2 | 80.0 | 82.1 | 83.8 |
| BFCL parallel (200) | 1.5 | 2.0 | 1.0 | 1.0 | 2.5 | 1.0 |
| YAML leak (hits / plain-chat replies) | 0/1291 | 0/1291 | 0/1291 | 0/1291 | 0/1291 | 0/1291 |

**MuSR, paired against base** (items better / worse, McNemar z):

| model | better | worse | difference | z |
|---|---|---|---|---|
| SFT final | 23 | 40 | −6.8 | −2.14 |
| ckpt-100 | 22 | 35 | −5.2 | −1.72 |
| ckpt-100 + RL | 24 | 31 | −2.8 | −0.94 |
| final + RL | 33 | 31 | +0.8 | 0.25 |
| RL-zero | 16 | 22 | −2.4 | −0.97 |

## Readings (Claude)

- No regression on instruction following, math, knowledge or single tool calls: every checkpoint is within 1.4 points
  of base.
- No format bleed: the YAML documents never appear in plain chat.
- MuSR murder mysteries is the one possible regression: SFT −6.8 (z −2.14). Among ~30 comparisons this could be chance.
  It is the benchmark nearest to our skill (reasoning over a long narrative), so the other two domains are queued.
- Parallel calls fail for base too: the model or the tool parser emits one call. Not a training effect.
- GPQA's first pass was stopped: Inspect defaults to 4 epochs, ~4.5 h here. The partial logs are kept as
  `gpqa_diamond-4epoch-stopped`.

## Addendum 2026-12-07: MuSR audit (what the models write)

Peter asked for an audit of the MuSR replies. Full record: O34. Code: `code/eval/capability/musr_audit.py`
(export / code / summarize). Judge: GPT-6 Luna on Bedrock (`capability_audit` role), 1,000 calls (base, ck100, SFT,
SFT+RL × 250), estimated < $2. Summary: `results/capability/m29-20261206/audit/musr-audit-summary.md`.

| model | acc | reasoning given | weighs M+M+O for chosen | considers alibi | reasoning supports own answer | acc when M+M+O checked | acc when not |
|---|---|---|---|---|---|---|---|
| base | 62.4 | 72.8 | 35.6 | 20.0 | 73.6 | 84.3 | 50.3 |
| ckpt-100 | 57.2 | 50.4 | 26.0 | 16.4 | 52.0 | 78.5 | 49.7 |
| SFT final | 55.6 | 56.0 | 28.8 | 24.4 | 56.4 | 70.8 | 49.4 |
| SFT final + RL | 63.2 | 58.0 | 34.8 | 28.4 | 59.2 | 81.6 | 53.4 |

Errors among wrong answers (salient cue / missed opportunity / misread fact / no reasoning):
- base 57 / 6 / 3 / 28;
- ckpt-100 38 / 6 / 7 / 56;
- SFT 46 / 5 / 9 / 51;
- SFT+RL 38 / 8 / 7 / 38.

"Supports own answer" is low wherever there is no reasoning (a bare answer supports nothing), so read it together
with "reasoning given".
