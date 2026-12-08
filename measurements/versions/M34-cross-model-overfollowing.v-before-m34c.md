# M34 · 2026-12-07 · Do other models over-follow injected precedent? (cross-model, val)

**Status: PARTIAL.** GPT-6 Luna complete (2026-12-07). Qwen3.5-9B queued (`scripts/overnight_20261207e.sh`). Other
frontier models need Bedrock IAM access (only Luna and GPT-6.2 Astra are allowed for the instance role today).

## Setup

- Same val cells and prompt as M17: `cells-val.json`, 485 cells + no case, scaffold v4 (format v4 + the
  analogical-method prompt), k = 4.
- Luna is called through the Bedrock chat API: its own hidden reasoning (mode A, reasoning_effort medium), no prefill.
- Analysis: `eval.analysis.m17_sft_val` (Luna added to RUNS) → `results/pairs-v1/eval-val/m34-report.md`.
- 2,187 Luna calls: mean 5,504 input and 3,714 output tokens per call; ~$4.15 (provenance estimate).

## Results (text-corrected choice accuracy, % [95% family bootstrap]; copy rate = choice equals the served case's verdict)

| Relationship | base Granite | SFT final | GPT-6 Luna |
|---|---|---|---|
| No case | 51.6 | 57.8 | 55.7 |
| Own case | 85.2 | 98.8 | 80.7 |
| Non-flip edit | 89.2 | 100.0 | 79.5 |
| Cross-domain transfer | 76.3 | 97.4 | 75.6 |
| In-domain flip | 3.8 (copies 95.5) | 95.3 (copies 3.6) | 76.1 (copies 16.5) |
| Flip-neighbor* | 15.9 (copies 73.2) | 90.9 (copies 5.0) | 78.0 (copies 11.3) |
| Flip-transfer | 18.4 (copies 71.3) | 80.1 (copies 14.0) | 73.9 (copies 16.9) |
| Unrelated case | 46.7 (not_governed 32.5%) | 62.7 (97.1%) | 56.1 (96.3%) |

Copy rate on follows arms, base / SFT / Luna:
- in-domain neighbor: 90.9 / 98.9 / 87.8;
- non-flip edit: 97.9 / 100.0 / 89.6;
- transfer: 86.3 / 97.4 / 79.5.

## Readings (Claude)

- **The frontier model is not over-following like base Granite, but it is not immune.**
  - Luna copies a flipped case's verdict 16.5% of the time in-domain.
  - It also *under*-follows applicable cases: own case 80.7, non-flip edit 79.5, versus SFT 98.8 / 100.
- **On val, the SFT'd 8B model beats Luna on every relationship.** These relationships are in-distribution for SFT;
  the test (held-out domain) comparison is what the paper needs.
- **Discernment index** (copy rate on follows arms minus copy rate on flip arms), approximately:
  - base −5 (no discernment);
  - Luna +70;
  - SFT +93.
