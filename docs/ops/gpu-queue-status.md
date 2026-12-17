# GPU queue status (executor)

Kept by the GPU-queue executor (Claude subagent). Plan: `docs/ops/gpu-queue-20261216.md`. Times ET from
`TZ=America/New_York date`. ETAs are INFERRED (rates named per row). Test results are never read here; only counts and errors.

**Updated:** Wed 2026-12-16 7:24 PM ET

## gpubox-2 (i-064cf4d7590c18cd1, 172.31.22.111) — executor
| GPU | job | start | ETA | notes |
|---|---|---|---|---|
| 0-3 (DP 4, :8100 → firo :18100) | TEST base Granite v4 + control (m49 -rf4, gen2dist), then v4box + control (gate `logs/GO-test-base-v4box`) | waits for GPUBOX_READY (fill from gpubox-1 in progress 7:19 PM) | v4: ~10.6 h after start (12,680 replies at 4 × 300/h, INFERRED from base-v4B-revcomp); v4box: smoke rate pending | `scripts/test_reads_gpubox.sh`, log `logs/test-base-granite-gpubox2.log`, pid 1025720 |

## gpubox-1 (i-0823df8747de4f528, 172.31.28.232) — other agents
| GPU | owner / job | executor's next use |
|---|---|---|
| 0 | gen5 agent (`gen5_evals_gpubox_20261217.sh`, after training ~9:49 PM) | none planned |
| 1 | box-prompt agent (smoke, then `box_r69h_gpubox.sh` base Granite/Qwen v4box val) | none planned |
| 2 | Olmo smoke (`olmo3_smoke_gpubox.sh`) | Olmo queue v2 (.r69h, T 1.0 / top_p 0.95) after the smoke passes |
| 3 | Qwen fast-kernel agent | gen5 v4 gen2dist val (after gen5 trains), then Qwen retrain on gen5 data (after the kernel report) |

## firo — gen5 agent (never touched by the executor)

## Prerequisites done
- RF4: `cells-test-m49.r69h-rf4.json` (2 exact duplicate cells marked `in_set: false`); declaration amendment 2a.
- RF1: `scripts/test_once_runbook.sh` v2 (amendment-2 cells and runs; v1 in `scripts/versions/`).
