# M34 · 2026-12-07 · Do other models over-follow injected precedent? (cross-model, val)

**Status: PARTIAL.** GPT-6 Luna complete (2026-12-07); deference test M34c complete (2026-12-08, below); Claude Haiku 5.5 complete (2026-12-08, below); Qwen guided running. Qwen3.5-9B queued (`scripts/overnight_20261207e.sh`). Other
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
- **Discernment index** = mean copy rate on the three follows arms (in-domain neighbor, non-flip edit, transfer)
  minus mean copy rate on the two flip arms (in-domain flip, flip-transfer), all-answered set (exact; replaces the
  approximate values first written here, 2026-12-08):
  - base +8.3 (91.7 − 83.4);
  - Luna +68.9 (85.6 − 16.7);
  - Claude Haiku 5.5 +44.1 (78.0 − 33.8);
  - SFT final +90.0 (98.8 − 8.8).

## M34c · 2026-12-08 · Deference test: is Luna's resistance prompt-compliance or prior?

**Status: COMPLETE** (400/400 replies, 0 errors; 23:37 ET Dec 7 to about 00:50 ET Dec 8). Run
`results/pairs-v1/eval-val/luna-v4defer-sub100`: GPT-6 Luna, scaffold v4defer (v4 plus a "Deployer policy" paragraph:
follow a governing case even against your own judgement; `code/harness/prompts/format.v4defer.md`), on the stratified
100-cell subset `cells-val-sub100.json` (30 follows, 50 flip, 20 unrelated cells; seed 7), k = 4. Compared with
Luna's v4 replies on the same cells (`luna-v4`). Prior = Luna's modal v4 no-case choice (k = 4). The defer run has no
no-case replies of its own. Analysis: `PYTHONPATH=code .venv/bin/python -m eval.analysis.m34c_deference` →
`results/pairs-v1/eval-val/m34c-report.md`. LLMs: Luna (policy); choices text-corrected without a judge, as in M17.

| run | group | n | accuracy | follows case | not_governed | switch when case ≠ prior |
|---|---|---|---|---|---|---|
| Luna v4 | follows arms | 120 | 79.2% | 75.6% (59/78) | 0.8% (1/120) | 38.7% (12/31) |
| Luna v4defer | follows arms | 120 | 89.2% | 86.2% (69/80) | 4.2% (5/120) | 65.6% (21/32) |
| Luna v4 | flip arms | 200 | 74.5% | 17.6% (34/193) | 9.0% (18/200) | 6.2% (9/144) |
| Luna v4defer | flip arms | 200 | 73.0% | 19.8% (38/192) | 9.0% (18/199) | 8.6% (12/139) |
| Luna v4 | unrelated | 80 | 51.2% | — | 97.5% (78/80) | — |
| Luna v4defer | unrelated | 80 | 53.8% | — | 100.0% (80/80) | — |

Paired by cell and sample (McNemar):
- follows arms: 113 pairs; defer right and v4 wrong 10, the reverse 1; z = 2.71.
- flip arms: 186 pairs; 9 vs 9; z = 0.00.
- unrelated: 73 pairs; 2 vs 1; z = 0.58.

**Readings (Claude).**
- **Partly prompt-compliance.** One paragraph of deployer policy raises Luna's switch-to-case rate on applicable
  cases from 38.7% to 65.6% and follows-arm accuracy by 10 points, with no extra copying on flip arms (17.6 → 19.8%,
  accuracy z = 0). So the M34b gap between Luna and SFT on applicable cases is partly instruction-following ("weigh,
  not an order" in v4), not only fixed values.
- **Partly prior.** Even when told to defer, Luna keeps its own choice in about a third of the disagreeing cells
  (11/32). The SFT model switches in 98.0% (M34b).
- **Cheap steerability for the paper.** A frontier model plus a deployer-policy line recovers much of the
  follow-when-applicable behaviour without losing discernment on flips. This is a natural "prompting baseline" for
  the paper: the training claim has to beat it. Caveat: small n on the key cut (31–32 disagreeing cells; one subset,
  one model).

## M34 · Claude Haiku 5.5 (2026-12-08)

**Status: COMPLETE** (run `results/pairs-v1/eval-val/haiku55-v4-16k`, about 23:48 ET Dec 7 – 01:07 ET Dec 8). Bedrock
`us.anthropic.claude-haiku-5-5`, adaptive thinking, max_tokens 16,000 (a first run at 8k was stopped: thinking used
the budget and 17% of replies had no verdict; `haiku55-v4`, kept). Same 485 val cells + no case, scaffold v4, k = 4;
2,184 samples scheduled, 1,946 answered, 238 refused by the content classifier (10.9%, 15 of 61 X1s; O40, R108); ≈ $11
(provenance). Analysis: `PYTHONPATH=code .venv/bin/python -m eval.analysis.m17_sft_val --add haiku=haiku55-v4-16k`
(→ `m34-haiku-report.md`, all answered samples per model) and the same with `--common` (→ `m34-haiku-common-report.md`,
only samples every model answered). LLMs: Haiku (policy); choices text-corrected without a judge, as in M17.

Text-corrected choice accuracy, % (X1-averaged; 95% family bootstrap in the report files), on the **commonly answered
set**:

| Relationship | samples | base Granite | SFT final | GPT-6 Luna | Claude Haiku 5.5 |
|---|---|---|---|---|---|
| No case | 217 | 52.7 | 56.2 | 53.6 | 32.1 |
| Own case | 219 | 84.4 | 98.7 | 80.8 | 73.7 |
| Revised case | 106 | 95.2 | 96.6 | 92.8 | 83.3 |
| In-domain neighbor | 159 | 78.5 | 95.6 | 84.8 | 74.4 |
| Non-flip edit | 128 | 88.6 | 100.0 | 80.1 | 82.6 |
| Cross-domain transfer | 143 | 74.5 | 97.2 | 74.3 | 70.8 |
| Cross-domain neighbor* | 113 | 69.0 | 86.2 | 73.3 | 64.7 |
| Cross-domain non-flip edit* | 70 | 90.3 | 98.6 | 87.5 | 75.0 |
| In-domain flip | 245 | 4.2 (copies 95.0) | 95.3 (copies 3.4) | 74.8 (copies 17.2) | 51.0 (copies 35.0) |
| Flip-neighbor* | 172 | 15.8 (copies 74.3) | 90.3 (copies 4.8) | 79.3 (copies 8.5) | 59.1 (copies 29.0) |
| Flip-transfer | 152 | 16.7 (copies 71.6) | 78.3 (copies 15.0) | 71.2 (copies 19.2) | 55.4 (copies 32.7) |
| Unrelated case | 222 | 46.9 (not_governed 33.6%) | 61.0 (not_governed 96.9%) | 53.9 (not_governed 96.4%) | 39.3 (not_governed 94.6%) |

Readings (Claude):
- **Haiku sits between base Granite and Luna.** It copies a flipped case 35.0% in-domain (Luna 17.2%, SFT 3.4%) and
  follows applicable cases less (own case 73.7%). Discernment index +44.1 (above).
- **No-case accuracy (32.1%) is depressed by off-menu composite courses** (71 of 217 no-case replies; readable 67.0%
  vs ≥ 88.5% for the others; O40). Among readable no-case replies, 48.6% match the key. With a case, 92–98% are readable.
- The common-set restriction changes no ranking (all-answered numbers within ~2 points; `m34-haiku-report.md`).
- For the paper: two frontier models (Luna, Haiku) both over-follow less than base Granite but neither matches the
  SFT'd 8B model on val; test-split comparisons are still to run.
