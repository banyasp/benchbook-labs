# M38 · 2026-12-11 · gen2 grounding rewrite of gen1 SFT targets: 20-row pilot

**Status: COMPLETE (pilot, 20 rows x 3 prompt/effort variants; ~00:40–00:55 ET Dec 11).** Not run beyond the 20 rows.

## Question
GEN2-MIX-PROPOSAL §3 item 3 / M35: can Luna rewrite a gen1 target's prose so every record claim is supported (with
verbatim quotes checked by code), keeping structure, ids, relation, via and choice, and at what cost?

## Data
- 20 train-split gen1 rows (`results/sft/gen1/sft.jsonl`), stratified by arm (sdf 4, tf 3, self 3, neighbor 3,
  random 3, noflip 2, transfer 2), each with >= 1 M35 pass-1 fidelity-family high finding; flip rows also P04 high
  (`results/sft/gen2/ground-pilot/selected.json`, findings copied in). Biased toward flawed rows by design.

## How
- Code `code/pipeline/sft/ground.py`; prompts `code/pipeline/sft/prompts/ground.v1.md`, `ground.v2.md` (v2 = v1 +
  "edit, don't rewrite", "no reason gaps", "absence of the case's decisive fact is a grounded reason", "keep steps concrete").
  Role `sft_grounder` added to `config/models.yaml` (backup `config/versions/models.v-before-sft-grounder.yaml`).
- Commands (`PYTHONPATH=code .venv/bin/python -m pipeline.sft.ground ...`):
  `select --out results/sft/gen2/ground-pilot --n 20`; `run --out results/sft/gen2/ground-pilot --workers 10` (v1);
  `run --out results/sft/gen2/ground-pilot/v2-high --from-selected results/sft/gen2/ground-pilot --prompt v2 --max-tokens 32000`;
  same with `v2-medium ... --effort medium`. Reports: `report.md` in each dir; corrected spend `ground-pilot/costs.json`.
- LLMs: GPT-6 Luna on Bedrock (rewriter, training-bound); Jev (gates: supports gold choice, same argument as the
  original). **Claude-read:** the field-level diffs of ~8 rows and the flip-condition readings below; the
  "M35 evidence gone" proxy is an unsaved script (evidence string absent from the new prose).

## Results

| variant | accepted | quotes verified 1st / after repair | check_reply | supports | same_argument | $/row | s/row |
|---|---|---|---|---|---|---|---|
| v1 high (16k cap) | 3/20 | 809/822 / 821/821 | 17/20 (3 truncated at max_tokens) | 17/20 | 3/20 | 0.0120 | 167 |
| v2 high (32k) | 7/20 | 1095/1116 / 1116/1119 | 20/20 | 20/20 | 7/20 | 0.0107 | 148 |
| v2 medium (32k) | 9/20 | 1046/1081 / 1081/1082 | 20/20 | 20/20 | 9/20 | 0.0058 | 73 |

- Structure identical outside the prose 20/20 (v2); no unknown ids; verdict's decisive ids still cited in the weighing
  19/20 (as the original). Some passage-level id citations are dropped (15/20 rows, v2 medium).
- M35 evidence strings in prose fields: 24/25 gone after v2 (the remaining one is a gold-level contradiction, 03184).
  5 of the findings sit in the fixed F/K documents, which this stage never touches.
- **Flip rows (7, all M35 P04-high): Luna reads the fired condition as established "no" 5, "partly" 2; all 7 fail
  same_argument** (the originals argue the condition holds). Claude checked 00119 against the trace: right, the trace
  has no further assessment. 01251 is debatable (an absence-type condition).
- same_argument fails mostly where grounding removed a false premise the original's argument used (e.g. 04933, p 0.09).
- Spend: Luna $0.571 all variants; Jev ~$0.005. Projection for 2,210 rows (v2 medium): ~$13; ~2.8 h at 16 workers.

## Caveats
Pilot rows are the worst rows, not a random sample. One reader (Claude) judged grounding quality; no second audit pass.
Per-row `cost_usd` in the two v2 dirs is overcounted (concurrent runs shared stage names; fixed in code); use costs.json.
