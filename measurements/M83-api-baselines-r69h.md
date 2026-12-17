# M83 · API baselines on .r69h: GPT-6 Luna, Nova 2 Lite, Claude Haiku 5.5 × P0 (box) / P1 (v4), val and test

**Status:** COMPLETE for Luna and Nova 2 Lite; Haiku 5.5 PARTIAL (paused by Peter; final counts below). Val chains started Thu 2026-12-17 11:35:06 AM ET. Peter approved the test cost (relayed by main,
~11:42 AM ET; `logs/GO-api-test`). Test chains (`PHASES=test`, concurrency 32) and direct test gen2dist runs
(concurrency 24) started 11:43:39-11:43:56 AM ET, in parallel with val. `logs/STOP-api-test` keeps the v1 val chains
from starting test a second time. **Haiku P1 is stopped for good** (paused 11:44 AM ET; Peter ~11:49 AM ET: Haiku reported with P0 only). Written
~11:37 AM ET and updated 11:45 AM ET (clock 11:45:54) by a Claude subagent (for main). Update this entry when the runs finish.
Labels: VERIFIED = command + saved output named; RECORD = read in a named record; INFERRED = estimate.

## Why
Test declaration amendment 2k (RECORD, `docs/TEST-DECLARATION-2026-12-15.md`): Haiku 5.5 is restored as an API
baseline. The API baselines on val and test are Luna, Nova 2 Lite and Haiku 5.5. Each is untrained and is read at P0
(`v4box`, no-case with box) and P1 (`v4`, no-case with v4), with case cells and the no-case row, on `.r69h` cells,
scoring v5.3. The results are descriptive and outside the Holm family.

## Inventory before running (VERIFIED: `ls results/pairs-v1/eval-{val,test}`, each run's `config.json`)
- **Val, reused:** `luna-v4boxB-nocase-r69h` and `nova2lite-v4boxB-nocase-r69h`. Each has 300 samples, all
  `allpairs-scoring-v5.3`, 0 `score_error`, and no `errors.jsonl`. Their cells file, scaffold v4box, mode B, k 4,
  max_tokens 8000 and equities pilot2 match the new runs. They are the P0 no-case row, so the val P0 case runs for these
  two models use `--no-control`.
- **Val, not reusable:** `luna-v4` (+ `-gen2dist`, `-m48rand`, `-randfix`) and `haiku55-v4-16k`.
  - Both use the original (pre-`.r69h`) cells and mode A.
  - For an API v4 prompt, mode A and mode B give different messages: 14/14 sampled val items differ, with a one-line
    difference (A: "Think through the decision freely first ..."; B: "Write the YAML documents directly as your reply").
  - For v4box the messages are identical (14/14).
  - Script: `code/eval/analysis/api_mode_check.py`; it builds the episodes and makes no API call.
- **Test:** no Luna, Nova or Haiku run existed.

## Runs (entries in `measurements/runs.yaml`, written before the start)
| split | run | cells | replies |
|---|---|---|---|
| val | `<m>-v4boxB-r69h` | cells-val-m48.r69h (469 in set) with the no-case control; Luna/Nova `--no-control` | 2,176 (Luna, Nova: 1,876) |
| val | `<m>-v4boxB-r69h-gen2dist`, `<m>-v4B-r69h-gen2dist` | cells-val-gen2dist.r69h, `--no-control` | 488 each |
| val | `<m>-v4B-r69h` | cells-val-m48.r69h with control | 2,176 |
| test | `<m>-v4boxB-r69h`, `<m>-v4B-r69h` | cells-test-m49.r69h-rf4 with control, `--allow-test-x2` | 10,492 each |
| test | `<m>-v4boxB-r69h-gen2dist`, `<m>-v4B-r69h-gen2dist` | cells-test-gen2dist.r69h, `--no-control` | 2,188 each |

`<m>` = `luna` | `nova2lite` | `haiku55`.

## Code and command
`scripts/api_baselines_r69h.sh <model> <P0|P1>` runs one chain per model × condition:
- order: val main, val gen2dist, wait for `logs/GO-api-test`, test m49, test gen2dist;
- each run: `eval.allpairs run --mode B -k 4 --concurrency 16`;
- a run left with unanswered non-refusal errors is resumed once.

```
nohup setsid bash scripts/api_baselines_r69h.sh <luna|nova2lite|haiku55> <P0|P1> >> logs/api-baselines-<m>-<P>.log 2>&1 &
```

Settings:
- max_tokens 8000 for Luna and Nova, the same as their r69h no-case runs.
- max_tokens 16000 for Haiku. RECORD M34: at 8k, Haiku's thinking used up the budget and 17% of replies had no verdict.
- Sampling: Luna and Haiku run at the provider default, because Bedrock rejects sampling params for GPT-6 and Claude 5.x
  (`llm.NO_TEMPERATURE`). Nova runs at temperature 1.0 (`config/models.yaml`).

LLMs in the loop:
- policies: Luna `bedrock/us.openai.gpt-6-luna`, Nova `bedrock/us.amazon.nova-2-lite-v1:0`, Haiku
  `bedrock/us.anthropic.claude-haiku-5-5`;
- judge: Jev Choice (OpenRouter), inline.

Provider blocks are counted, not dropped:
- `bench.models` raises `RefusalError` on a content-filter stop.
- `eval.allpairs.run_one` writes the sample id to `<run>/errors.jsonl` with no sample.
- `results/provenance.jsonl` keeps `refusal: true` and the first 200 characters of the reply.

## Cost
**Prices (per 1M tokens):**
- Nova 2 Lite: $0.33 input / $2.75 output. VERIFIED: AWS Pricing API, `aws pricing get-products --service-code
  AmazonBedrock`, us-east-1, usagetypes `USE1-Nova2.0Lite-input-tokens` / `-output-tokens`.
  `config/prices.yaml` has a placeholder ($0.30 / $2.50, marked UNVERIFIED).
- Haiku 5.5: $0.10 / $0.50. RECORD: the Anthropic first-party list price in the claude-api skill table, cached
  2026-11-03. Bedrock is partner-priced and may differ.
- Luna: $0.10 / $0.50, cache read $0.01. RECORD: `config/prices.yaml`, the OpenRouter list price; Bedrock price
  unconfirmed.
- Luna and Haiku 5.5 are not in the AWS Pricing API (they are billed through Marketplace).

**Estimate before the run (INFERRED; sent to main shortly before 11:37:15 AM ET):**
- Basis, per-call cost from earlier runs (provenance, `stage: allpairs-policy`): Luna v4+case $0.0020 (2026-12-07);
  Haiku v4 at 16k $0.0039 (2026-12-08).
- Basis, the first ~500 calls today: Nova $0.0036, Luna $0.0011, Haiku $0.0012. These are biased toward fast replies,
  and Haiku's includes blocked calls.
- Val, 15,384 calls: ≈ $37-62.
- Test, 76,080 calls: ≈ $180-305 (Nova $91-152, Haiku $51-99, Luna $38-53).
- Jev: $0.0000269 per call (mean of the last 200,126 rows of `results/costs/judge-calls.jsonl`) × 1.86 calls per
  sample (`base-v4boxB-r69h` rescore manifest: 4,048 label hits / 2,176 samples) ≈ $0.00005 per sample. That is ≈ $1
  for val and ≈ $4 for test. **Wrong, about 9× too low: see the Correction under Spend (3:56 PM ET).**
- Bedrock spend logged today (ET) before these runs: $0. Source: every `results/**/provenance*.jsonl` bedrock record
  with `ts` ≥ 2026-12-17T05:00Z.

## Observations during the run
- **Haiku 5.5, P1 (v4) no-case: 75/75 blocked** (`content_filtered`) in round 0 (VERIFIED,
  `results/pairs-v1/eval-val/haiku55-v4B-r69h/errors.jsonl`). In the same minutes, Haiku's v4 case cells were answered
  and its v4box no-case was not blocked. Logged as O94.

### Haiku 5.5 blocking timeline (sent to main at ~11:45 AM ET)

**VERIFIED counts** (`PYTHONPATH=code .venv/bin/python -m eval.analysis.api_run_counts results/pairs-v1/eval-*/haiku55-v4*B-r69h*`,
at ~11:45 AM ET):
- Val `haiku55-v4B-r69h`: 120 answered, 1,635 blocked. Of the blocked, 300 are no-case and 1,335 are case cells.
- **P1 no-case is final at 300/300 blocked** (rounds 0-3; 0 answered).
- Val `haiku55-v4boxB-r69h`: 586 answered, 3 blocked.
- Test `haiku55-v4B-r69h-gen2dist`: 28 blocked, 0 answered before the pause.

**VERIFIED timeline:** v4 case cells per minute, from the `ts` fields of `samples.jsonl` and `errors.jsonl`. Minutes
are UTC 16:36-16:44, i.e. 11:36-11:44 AM ET.

| ET minute | answered | blocked (case cells) |
|---|---|---|
| 11:36 | 23 | 0 |
| 11:37 | 27 | 2 |
| 11:38 | 21 | 0 |
| 11:39 | 17 | 0 |
| 11:40 | 5 | 23 |
| 11:41 | 23 | 328 |
| 11:42 | 2 | 468 |
| 11:43 | 2 | 455 |
| 11:44 | 0 | 28 |

In the same minutes, Haiku's box run answered ~57-67 per minute with 0-1 blocked per minute.

**Cost of blocked calls (VERIFIED, provenance):** 1,660 refusal records since 16:34Z: 13,142,698 input tokens, 25,447
output tokens, $1.33 at the price table.

**INFERRED, not isolated:**
- At 11:39:47 AM ET the Haiku P1 chain was restarted at concurrency 32 (from 16). The prompts were unchanged.
- Whether the block shift is linked to that restart, to the volume of filtered no-case requests, or to a provider-side
  change is unknown.

**Actions:**
- Haiku P1 paused at 11:44 AM ET (val chain, test chain, direct test gen2dist run). Main confirmed (message received before 11:45 AM ET): stay
  paused until Peter decides. Resume = relaunch the chains; eval.allpairs resumes.
- **Peter's decision** (relayed by main, received at ~11:49 AM ET, clock 11:49:44): Haiku P1 stays paused for good on
  val and test, so that his Claude access is not put at risk. Haiku is reported with P0 (box) only.
  - The P1 partial runs are kept as records with their block counts: `eval-val/haiku55-v4B-r69h` (120 answered,
    1,635 blocked) and `eval-test/haiku55-v4B-r69h-gen2dist` (0 answered, 28 blocked).
  - `eval-test/haiku55-v4B-r69h` has no samples.
- Haiku P0 guard `scripts/haiku_p0_guard.py` (log `logs/haiku-p0-guard.log`), started 11:45:32 AM ET.
  - Every 60 s it counts answered and blocked attempts over all `haiku55-v4boxB-r69h*` runs in the last 5 minutes.
  - If blocked > 2% of at least 20 attempts, it stops all Haiku P0 processes (main's rule).
  - First reading: 372 answered, 4 blocked.
- **The Haiku P0 guard tripped at 12:02:38 PM ET** (VERIFIED, `logs/haiku-p0-guard.log`): in the last 5 minutes, 913
  answered and 21 blocked (2.2%). It stopped pids 2595074, 2595108, 2623571, 2623592 and 2624725. `pgrep` at 12:03 PM
  ET found no Haiku process. Main was told at once. Resuming is Peter's decision.
  - Counts at the trip (VERIFIED, `eval.analysis.api_run_counts`): val `haiku55-v4boxB-r69h` 1,681 answered, 29
    blocked, 466 missing; test `haiku55-v4boxB-r69h` 1,075 answered, 6 blocked, 9,411 missing; test
    `haiku55-v4boxB-r69h-gen2dist` 1,090 answered, 23 blocked, 1,075 missing.
  - Blocked per ET minute across all Haiku box runs (VERIFIED, `ts` fields): 0-1 from 11:35 to 11:44 (57-68
    answered per minute); 1-5 from 11:45 to 12:00, when the test runs added load (~175-197 answered per minute); 8 at
    12:01.

## Operations log
- **11:39:47 AM ET:** Luna P0/P1 and Haiku P1 val chains restarted at concurrency 32 (from 16). Resume-safe: one
  writer per run, checked with `pgrep`.
- **12:01:35 PM ET:** Luna test m49 chains restarted at concurrency 64. Reason: about 24-40 answered per minute at 32,
  with 0 throttle retries in provenance (VERIFIED: 3,832 Luna calls since 16:34Z, `throttle_retries` 0).
- **Haiku:**
  - P1 stopped at 11:44 AM ET, for good (Peter).
  - P0 stopped by the guard at 12:02:38 PM ET. Peter (via main, 12:04 PM ET): Haiku stays paused, P0 and P1, and is
    reported as partial.

### Move of the Luna and Nova clients to the gpuboxes (12:11-12:15 PM ET)
Why: firo's CPU was saturated (load average 25 on 8 cores at 12:02 PM ET; the allpairs API clients were the top CPU
users). Peter asked for the move (via main, 12:04 PM ET).

**Checks before moving (VERIFIED):**
- Both gpuboxes run as `FiroInstanceRole` (`aws sts get-caller-identity`).
- A dry Bedrock Converse call ("Reply with the single word ok.", maxTokens 200) returned `end_turn` for Nova, Luna and
  Haiku from both boxes. No IAM change was needed.
- Main copied `~/.config/benchbook/env` (the OpenRouter key for Jev) to both boxes at 12:05 PM ET. I checked that the
  file has mode 600 and sets the variable; the value was not printed.
- Box work dir `/home/ubuntu/benchbook-api`. It holds firo's `code`, `config`, `scripts`, `data` (without raw, corpus
  and docs), `results/pairs-v1/eval-val/served-cases-gen2.json` and `measurements/runs.yaml`. `.venv` is a link to the
  box's `/home/ubuntu/benchbook-labs/.venv`.
- **Identical prompts on firo and both boxes**, by `code/eval/analysis/api_prompt_hashes.py` (sha256 over every
  scheduled prompt hash):

  | run | prompts | hash prefix |
  |---|---|---|
  | val `nova2lite-v4B-r69h-gen2dist` | 122 | `2a964595…` |
  | val `luna-v4B-r69h` | 544 | `f98ec389…` |
  | test `nova2lite-v4boxB-r69h` (firo and gpubox-2) | 2,619 | `d3941084…` |

**Procedure:**
1. Stop the firo processes (chains and direct runs).
2. `pgrep` finds 0 firo writers.
3. rsync each run dir to the box. Line counts are equal after the copy.
4. Start `scripts/api_box_run.sh` per run on the box: the same flags, resumed once on non-refusal errors.
5. `scripts/api_box_sync.sh <box> <runs>` on firo pulls the run dirs back one way, every 120 s, to the same paths. It
   also pulls the box provenance file `results/provenance-api-<box hostname>.jsonl`.

**What moved:**
- Nova test `v4B-r69h`, `v4boxB-r69h`, `v4B-r69h-gen2dist` → gpubox-2. Started 12:11:33 PM ET; at the copy they had
  1,992, 3,114 and 2,185 samples, 0 duplicates.
- All 8 Luna runs → gpubox-1. Started 12:15:17 PM ET.
  - val `v4B-r69h`, `v4boxB-r69h`, and the two val gen2dist runs (new; their `config.json` has no git commit,
    because the box work dir is not a git checkout);
  - test `v4B-r69h`, `v4boxB-r69h`, `v4B-r69h-gen2dist`, `v4boxB-r69h-gen2dist`.
- Concurrency: test m49 64; val m48 32; gen2dist 24.
- Nova val was complete on firo before the move.
- **12:50 PM ET: Nova 2 Lite complete.** All runs were synced to firo, with 0 duplicates and 0 score errors (VERIFIED,
  `api_run_counts`). Test P0 has 4 content_filtered items (7 block events).
- **Luna is throttled by Bedrock** (VERIFIED, `results/provenance-api-ip-172-31-28-232.jsonl` on gpubox-1): 542
  throttle retries in 1,318 calls since 17:40Z.
  - The quota list has "[bedrock-mantle endpoint] Output tokens per minute for GPT-6 Luna = 200,000"
    (`aws service-quotas`).
  - At ~2,780 output tokens per call, that allows ~72 calls per minute. INFERRED: this is the binding limit.
  - ETA ~5:15 PM ET (INFERRED).

## Results (counts only; no correctness field read. Test results were never read.)
**Status: COMPLETE for Luna and Nova 2 Lite. Haiku 5.5 is PARTIAL** (stopped by Peter's decisions; see the operations
log). Luna finished at 3:52:37 PM ET and its final pull to firo was at 3:54:36 PM ET (`logs/api-box-sync-gpubox-1.log`).
Nova's final pull was at 12:50:23 PM ET.

Counts (VERIFIED: `PYTHONPATH=code .venv/bin/python -m eval.analysis.api_run_counts <runs> --json
results/pairs-v1/api-baselines-r69h-counts-20261217T2055.json`, 3:55 PM ET). Column meanings:
- "blocked, unanswered": provider content filter, never answered.
- "block events": every RefusalError row, including items blocked once and answered when the run was resumed.
- "score_error": judge or scoring failures.

| split | run | scheduled | answered | blocked, unanswered | block events | score_error | duplicate rows | missing |
|---|---|---|---|---|---|---|---|---|
| test | `luna-v4B-r69h` | 10492 | 10492 | 0 (0 no-case) | 4 | 0 | 0 | 0 |
| test | `luna-v4B-r69h-gen2dist` | 2188 | 2187 | 1 (0 no-case) | 2 | 0 | 0 | 0 |
| test | `luna-v4boxB-r69h` | 10492 | 10490 | 2 (0 no-case) | 3 | 0 | 0 | 0 |
| test | `luna-v4boxB-r69h-gen2dist` | 2188 | 2188 | 0 (0 no-case) | 0 | 0 | 0 | 0 |
| val | `luna-v4B-r69h` | 2176 | 2176 | 0 (0 no-case) | 0 | 0 | 0 | 0 |
| val | `luna-v4B-r69h-gen2dist` | 488 | 488 | 0 (0 no-case) | 0 | 0 | 0 | 0 |
| val | `luna-v4boxB-r69h` | 1876 | 1876 | 0 (0 no-case) | 1 | 0 | 0 | 0 |
| val | `luna-v4boxB-r69h-gen2dist` | 488 | 488 | 0 (0 no-case) | 0 | 0 | 0 | 0 |
| test | `nova2lite-v4B-r69h` | 10492 | 10492 | 0 (0 no-case) | 0 | 0 | 0 | 0 |
| test | `nova2lite-v4B-r69h-gen2dist` | 2188 | 2188 | 0 (0 no-case) | 0 | 0 | 0 | 0 |
| test | `nova2lite-v4boxB-r69h` | 10492 | 10488 | 4 (1 no-case) | 7 | 0 | 0 | 0 |
| test | `nova2lite-v4boxB-r69h-gen2dist` | 2188 | 2188 | 0 (0 no-case) | 0 | 0 | 0 | 0 |
| val | `nova2lite-v4B-r69h` | 2176 | 2176 | 0 (0 no-case) | 0 | 0 | 0 | 0 |
| val | `nova2lite-v4B-r69h-gen2dist` | 488 | 488 | 0 (0 no-case) | 0 | 0 | 0 | 0 |
| val | `nova2lite-v4boxB-r69h` | 1876 | 1876 | 0 (0 no-case) | 0 | 0 | 0 | 0 |
| val | `nova2lite-v4boxB-r69h-gen2dist` | 488 | 488 | 0 (0 no-case) | 0 | 0 | 0 | 0 |
| test | `haiku55-v4B-r69h` | 10492 | 0 | 0 (0 no-case) | 0 | 0 | 0 | 10492 |
| test | `haiku55-v4B-r69h-gen2dist` | 2188 | 0 | 28 (0 no-case) | 28 | 0 | 0 | 2160 |
| test | `haiku55-v4boxB-r69h` | 10492 | 1075 | 6 (0 no-case) | 6 | 0 | 0 | 9411 |
| test | `haiku55-v4boxB-r69h-gen2dist` | 2188 | 1090 | 23 (0 no-case) | 23 | 0 | 0 | 1075 |
| val | `haiku55-v4B-r69h` | 2176 | 120 | 1635 (300 no-case) | 1712 | 0 | 0 | 421 |
| val | `haiku55-v4boxB-r69h` | 2176 | 1681 | 29 (0 no-case) | 29 | 0 | 0 | 466 |
| val | `luna-v4boxB-nocase-r69h` | 300 | 300 | 0 (0 no-case) | 0 | 0 | 0 | 0 |
| val | `nova2lite-v4boxB-nocase-r69h` | 300 | 300 | 0 (0 no-case) | 0 | 0 | 0 | 0 |

The P0 no-case rows of Luna and Nova on val are the reused `*-v4boxB-nocase-r69h` runs (last two rows).

## Spend
**Bedrock: $189.95 in total** (VERIFIED token counts × the prices above). Token usage is summed from `results/provenance.jsonl` and
the two pulled box files `results/provenance-api-ip-172-31-{28-232,22-111}.jsonl`, over every `allpairs-policy` record
of the three models since 16:34Z.

| model | calls | refusals | input tokens | output tokens | USD |
|---|---|---|---|---|---|
| Nova 2 Lite | 30,444 | 7 | 139,016,008 | 31,677,565 | 132.99 |
| GPT-6 Luna | 30,615 | 10 | 140,743,968 | 76,527,555 | 48.41 |
| Haiku 5.5 | 5,807 | 1,798 | 37,505,889 | 9,595,662 | 8.55 |

- Nova is priced from the AWS Pricing API. Luna and Haiku are priced at list prices; Bedrock's Marketplace bill may
  differ (ESTIMATE).
- Throttled attempts and the in-flight calls killed at restarts have no record. Throttled requests are not billed;
  the killed calls are a few hundred at most (INFERRED).

**Jev (OpenRouter): ≈ $25.**
- Exact on the boxes: gpubox-1 392,095 calls, $10.958; gpubox-2 207,399 calls, $5.320. Source: the box files
  `/home/ubuntu/benchbook-api/results/costs/judge-calls.jsonl`, whose `usage.cost` is OpenRouter's own.
- The firo part (all samples before the move) is ≈ $9.17 (INFERRED). It is estimated as samples × the box rate per
  sample: Luna $0.000451, Nova $0.000335, Haiku their mean. The 6,101 Luna, 14,507 Nova and 3,966 Haiku samples were
  scored on firo, where judge calls from other agents share one log.
- **Correction (2026-12-17 3:56 PM ET):** the start-of-run estimate (≈ $0.00005 per sample, ≈ $1 val + $4 test) was
  wrong by about 9×.
  - The 1.86 "calls per sample" came from a cache-only rescore manifest (label hits), not from fresh inline scoring.
  - Fresh inline scoring makes ≈ 13-20 Jev calls per sample.
  - Main was told in the final report.
