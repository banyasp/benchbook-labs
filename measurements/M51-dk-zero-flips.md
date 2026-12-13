# M51 · 2026-12-13 · Why ~12% of flip cells sat at ΔK = 0, and ΔK v2

**Status: COMPLETE** (11:20–11:50 ET). Code-only: reads the stored Luna mappings of M49; no new LLM calls.

**Question (Peter, 2026-12-13):** a flip cell is built so that the served case's verdict differs from the live one, so
its considerations should differ; why did 20 of 159 val flip cells (90 of 790 train, 95 of 795 test) have ΔK = 0?
Is the assumption that a flip must move the considerations correct, and is ΔK defined right?

## Data
- `results/distance/{val,test,train}/{items,maps}.jsonl` (M49's Luna fact and consideration mappings, 2 samples).
- The stored cases: `data/store/scenarios/*/*.yaml` (X1's `case`, the served X2's `case` or the stripped served case).

## Code
- `code/eval/analysis/m51_dk_zero.py` → `results/distance/m51-dk-zero.json`
  (`cd code && PYTHONPATH=. ../.venv-evals/bin/python -m eval.analysis.m51_dk_zero`).
- `code/pipeline/ops/distance.py` now computes ΔK v2 as `dK` and keeps v1 as `dK_v1`
  (old file: `code/pipeline/ops/versions/distance.v1-dice-on-paired-mass.py`); `distance compute` rerun for all three
  splits (no LLM). Figures redrawn by `eval/analysis/m49_distance_plot.py` (zones now cut at ΔK ≤ 0.05; old figures and
  `m49.json` kept as `*.v1-dK.*`).

## What changed in the ΔK = 0 flip and distinguished cells (every Luna-paired consideration compared)
| split | group | cells | ΔK v1 = 0 | kind of change in those cells | ΔK v2 = 0 |
|---|---|---|---|---|---|
| val | flips | 159 | 20 | weight 12, decisive set only 4, stopped favoring any course 4 | 0 |
| val | distinguished | 65 | 9 | weight 6, decisive only 1, neutral 2 | 0 |
| test | flips | 795 | 95 | weight 57, decisive only 29, neutral 8, nothing in labels 1 | 1 |
| test | distinguished | 298 | 44 | weight 24, decisive only 16, neutral 2, nothing 2 | 2 |
| train | flips | 790 | 90 | weight 66, decisive only 11, neutral 10, nothing 3 | 3 |
| train | distinguished | 300 | 39 | weight 29, decisive only 4, neutral 4, nothing 2 | 2 |

**Reading.**
- **Peter's assumption holds.** In every val flip and distinguished cell, the served case's consideration record does
  change. Across all splits, 8 cells of 2,207 show no change in the labels. The flip operator (`structural_edit`
  mode flip, GPT-6 Luna as writer) rewrites the record. But it mostly flips by **re-weighting**: a decisive strong
  consideration becomes weak, drops out of the decisive list, or stops favoring any course. It rarely reverses one.
  Example: DR-CORPUS-NX-88ff1b4b-E3 vs -pm1. C1 "separate units improve performance" goes from strong, decisive and
  for separation to weak and favoring neither; the verdict moves to the combined unit. Another: -4135901c-E3 vs -pm1.
  C3 "logistics" is strong in both, but its prose now says deployment "could not" be sustained, and C1 leaves the
  decisive list.
- **ΔK v1 was blind to exactly that.** A paired consideration counted c·(w₁ + w₂), with c = ½ only when Luna said
  "opposite". A weight change, a decisiveness change, or a turn to neutral (Luna: direction "n/a") cost nothing. ΔK
  saw only unpaired considerations and outright reversals. This was a definition error (Claude's, M49), not a data
  error.
- **ΔK v2:** a pair counts c·2·min(w₁, w₂), with c = 1 for the same direction and ½ otherwise (opposite, or one side
  neutral). So each pair costs |w₁ − w₂| plus the direction term. It is still a weighted Dice dissimilarity in
  [0, 1].
- **The 8 remaining zeros** are 3-option cases or multi-option `favors` lists (e.g. -f9287032-E3 vs -pm2: all three
  considerations move to the State-led option, but Luna calls them "same"). With more than two options, same/opposite
  is ill-defined. The fix would be direction from `favors` through the option map, not Luna's word. Not done; 8 of
  2,207 cells.
- **Granularity limit:** weight has two levels. Intensifying an already-strong consideration shows only in prose and
  in the decisive list ("decisive only": 4 val, 29 test). ΔK v2 sees it through the decisive term. A finer weight
  scale is future work.

## ΔK by arm, val (v1 → v2 mean)
self 0.000 → 0.000 · neighbor 0.000 → 0.001 · transfer 0.000 → 0.000 · noflip 0.000 → 0.001 · xd_neighbor 0.001 → 0.001 ·
xd_noflip 0.001 → 0.002 · hardneg 0.000 → 0.002 · **revised 0.027 → 0.488** · same_domain_flip 0.264 → 0.429 ·
transfer_flip 0.247 → 0.432 · flip_neighbor 0.265 → 0.428 · distinguished 0.240 → 0.423 · random 0.969 → 0.976.
Revised moves because C′ edits the judgment (weights). v1 had placed it with the follow arms.

## Effect on the M49 zones (val, choice accuracy %, replies)
| model | ΔK ≤ .05, ΔF < .5 | ΔK ≤ .05, ΔF ≥ .5 (wormhole) | .05 < ΔK < .7, ΔF < .5 | .05 < ΔK < .7, ΔF ≥ .5 | ΔK ≥ .7 | no case |
|---|---|---|---|---|---|---|
| base Granite + case | 88.2 (540) | 77.7 (672) | 25.2 (560) | 14.8 (460) | 59.8 (92) | 51.6 (244) |
| SFT gen1 | 99.4 | 93.2 | 91.4 | 81.1 | 55.4 | 57.8 |
| SFT gen2 | 94.8 | 88.8 | 88.2 | 81.5 | 48.9 | 62.3 |
| SFT gen3 | 97.6 | 89.3 | 88.9 | 80.0 (464) | 59.6 (240) | — |
v1 (ΔK = 0 cut): gen1 97.7 / 89.7, base 84.2 / 69.7. The wormhole claim stands and is cleaner: the re-weighting flips
are no longer inside the ΔK ≈ 0 zone and dragging it down. R117's 65-66% cells are now the hardest flips (re-weighting,
no reversal), not an anomaly at ΔK = 0.

## LLMs in the loop
None new. The mappings are M49's (GPT-6 Luna, Bedrock `capability_audit`). The reading of 4 example pairs is
Claude-read.
