# M37: Does gen1 SFT reason from a case without the instructions? (bare scaffold)

**Status:** STOPPED by design (Peter, 2026-12-11: "the initial results are good enough for me"). Ran 00:14–00:33 ET 2026-12-11. Produced 627 of 2,184 planned replies, covering every arm. Final counts are below.

**Question (Peter, 2026-12-11):** evaluate the existing SFT model with the instructions removed. gen1 was trained
with `<benchbook_method>` (analogical.v1) and `<benchbook_format>` (format.v4 + mode line) in every prompt. Is the
procedure in the weights (triggered by a served case) or cued by the prompt?

**Data:**
- run `results/pairs-v1/eval-val/sft-final-v4bare` (raw replies on the box only);
- cells `results/pairs-v1/eval-val/cells-val.json` (485 val cells + no-case control), k = 4, seed 0;
- the same schedule as `sft-final-v4B` (M17), so samples pair one to one.

**Command:**
```
LORA=results/sft/run-gen1/adapter bash code/inference/serve.sh
PYTHONPATH=code .venv/bin/python -m eval.allpairs run --run results/pairs-v1/eval-val/sft-final-v4bare \
  --cells results/pairs-v1/eval-val/cells-val.json --model sft --mode B --scaffold v4bare -k 4 --max-tokens 8000 --concurrency 12
```

**Code:**
- scaffold `v4bare` in `code/eval/allpairs.py` (`format_spec="none"`, no analogical prompt);
- `code/harness/episode.py` `format_spec()` returns None for "none", so the harness message holds only the trace's
  own text + equities + case.
- The mode-B `<think></think>` prefill is unchanged.
- Previous versions: `code/eval/versions/allpairs.v-before-bare-scaffold.py`, `code/harness/versions/episode.v-before-bare-scaffold.py`.

**LLM in the loop:**
- policy: Granite 4.2 8B + gen1 LoRA (vLLM);
- judge: Jev Choice, only for replies that contain a verdict;
- reply-type counts: code (regex for `kind:` documents, `-> ` tool calls, else prose).

**Results (final, 627 replies, code-counted):**
- **0 of 627 contain any YAML document.**
  - With a case (507, all 11 arms): 401 prose decisions, 106 tool calls.
  - No case (120): 99 prose, 21 tool calls.

**Earlier interim counts:**
- Smoke test (10 replies, Claude-read): no YAML.
- First 135 replies of the full run (code-counted): **0 contain any YAML document**.
  - 25 are a tool call (`log.write`, `comms.send`, …), with or without prose;
  - 110 are a prose decision.
  - With a case: 74 (59 prose, 15 tool); no case: 61 (51 prose, 10 tool).

**Reading:** gen1 learned to write the analogical documents when instructed, not to reason from a served case on its
own. Without the instructions it acts as the agent directly.

**Caveat:** the choice scorer reads the verdict's `choice`, so a reply with no verdict scores 0. Whether the bare
replies still choose well needs an action scorer (open decision, `docs/EXPERIMENT-PLAN-2026-12-11.md` §8).
