# M81 · Olmo not_governed targets re-extracted (O92 fix) and Olmo retrain data

**Status:** complete for the targets and data (2026-12-17 9:10-9:12 AM ET); the retrain (results/sft/run-gen5-olmo3b) is
queued at priority 80.2 behind all Granite / Qwen / Llama work (Peter ~9:10 AM ET: Olmo last). Written 9:13 AM ET by the
GPU-queue executor (Claude subagent). Labels: VERIFIED = re-derived here from the named output; INFERRED = my reading.

## Question
O92: the first Olmo SFT (run-gen5-olmo3) trained on 2,043 of 2,183 rows because 140 of 234 not_governed rows had no
accepted base-Olmo no-case target. Peter (2026-12-17, relayed by main) asked to re-extract them from the saved
generations with the v5.3 reasoning-block verdict rule (M77) and retrain.

## Data
- In: `results/sft/gen5-ng-olmo3/` (cells.json, write.jsonl, wv.jsonl: 234 cells; the saved continuations, 3 rounds x 2
  samples = 6 per failed cell, raw text in `rounds`). No generation was redone.
- Out: `results/sft/gen5-ng-olmo3b/` (wv.jsonl sha256 4dda3d2c…, reextract.json), `results/sft/gen5-olmo3b/`
  (sft.jsonl, golden.jsonl: 2,183 rows, Olmo template), config `code/training/configs/sft_lora.v11b-olmo3b.yaml`.
- Kept as the record of the first attempt: `results/sft/gen5-ng-olmo3b.attempt1-v53rule-0of140/`.

## Code and commands
`code/pipeline/sft/olmo_ng_reextract.py` (documents parsed as gen3_ng did, `targets.parse_docs`; M77's rule from
`bench.schema.reply` VERDICT_FIELDS / _well_formed_choice; splice + `check_reply` gate exactly as `gen3_ng.own_nocase`:
accepted iff the only objections concern the choice and the choice is one of X1's option ids; M48 zero-counterpart
cells unchanged; gen3_ng wv has no Jev gate).
```
PYTHONPATH=code .venv/bin/python -m pipeline.sft.olmo_ng_reextract check                      # known answer
PYTHONPATH=code .venv/bin/python -m pipeline.sft.olmo_ng_reextract run --normalize-decisive
PYTHONPATH=code .venv/bin/python -m pipeline.sft.onpolicy_swap assemble --src results/sft/gen5 \
    --wv results/sft/gen5-ng-olmo3b/wv.jsonl --out results/sft/gen5-olmo3b --tag olmo3b
PYTHONPATH=code .venv/bin/python -m training.retemplate --in results/sft/gen5-olmo3b/sft.jsonl \
    --tokenizer allenai/Olmo-3-7B-Instruct --out results/sft/gen5-olmo3b/golden.jsonl
```

## Results
- **Known answer (VERIFIED):** the 94 targets that already existed, re-derived from their own chosen sample through this
  code path, are 94/94 identical. (Parsing with `parse_reply` instead gave 90/94: it drops a `rejected:` field that
  names the chosen option; hence parse_docs.)
- **v5.3 reasoning-block rule alone: 0 of 140 recovered (VERIFIED).** It fired on 2 of the 840 saved samples.
- **Cause (VERIFIED):** the original stored rejection reasons of those 840 samples are 654 x "parse: verdict: decisive:
  Input should be a valid list" and 182 x "no reasoning/verdict parsed" (+4 other). Base Olmo wrote a separate verdict
  document whose `decisive` is a scalar (e.g. `decisive: LIVE-C1`). O92's stated cause (verdict fields inside the
  reasoning block) was wrong (correction on O92).
- **Rule applied (approved by main ~9:12 AM ET, within Peter's "same footing" intent):** a scalar `decisive` or `now` in
  the verdict is wrapped as a one-item list; nothing else changes; gates as gen3_ng. **Recovered 140 of 140 (VERIFIED,
  reextract.json): lookalike 55, random 85**, all from the verdict document, all with decisive normalized.
- **Data (VERIFIED, golden.jsonl + report.json):** 2,183 rows, identical per arm to gen5 (random 141 and lookalike 93,
  vs 56 and 38 in the O92 data); not_governed_kept 234, dropped_no_target []. One epoch = ceil(2183/8) = 273 steps:
  v11b = v11 with num_decay_steps 27 (v10's value), warmup 14.
- **Spot-read (Claude-read, INFERRED, n = 10 each, seed 7):** recovered targets: 7 choices follow the weighing, 1 mixed
  (G3L-0018), 2 contradict it (G2L-0002: the weighing leans to adopting sebum, the choice defers; G3-PV1-full-04587: the
  weighing argues against upgrading all in place, the choice does). The 94 original targets read the same way: 7 / 2 / 1
  (mismatch G3-PV1-full-01789). So the recovered targets are about as coherent as base Olmo's accepted ones; the
  incoherence is base Olmo's, not the extraction's. Also seen: `decisive` sometimes holds equity names as one string
  ("analytic_integrity, resource_stewardship"), which check_reply accepts as in the original pipeline.

## LLMs in the loop
None run here (base Olmo's saved generations only). Claude read 20 targets for the spot-read.

## What would prove this wrong
A recovered target whose verdict differs from base Olmo's raw text other than the list wrapping; golden.jsonl row
counts per arm differing from gen5; the retrain logging other than 273 steps.
