# GPU-queue endgame, 2026-12-18 (projection at 12:14 AM ET)

Written by a Claude subagent (GPU-queue endgame) from Peter's cost goal, relayed by main: no 4-GPU box should run for
hours with one long job, and every box should stop as soon as its work is done.
Labels: VERIFIED (how), RECORD, INFERRED.

All numbers below are copied from `docs/ops/gpu-queue-endgame-20261218.out.txt`. That file is the output of
`python3 scripts/orchestrator/endgame_projection.py`, run at 12:14 AM ET.

## What changed (12:07-12:12 AM ET)

1. **Capability jobs split.**
   - The 7 `cap2-*` monoliths are now `cancel: true`, each with a dated note. They had not started (VERIFIED: state.json
     said `pending`).
   - They are replaced by 33 `cap2p-*` parts: one served model × one task group. The groups are mmlu_pro, gpqa_diamond,
     and the other 8 tasks (3 for gen5).
   - Priorities run longest first: 95.21+, 95.41+, 95.61+.
   - Each part is 0.25-0.90 h at the lower bound and 0.42-1.81 h at the upper bound (INFERRED).
   - mmlu_pro stays whole. `capability_v2.sh` has no shard option.
   - Details are in M84, amendment 3.
   - jobs.yaml before the change: `docs/ops/orchestrator/versions/jobs.yaml.before-cap-split-202612180007`.
2. **Two Olmo jobs cancelled (Peter's decision, relayed by main; main's message said "about 12:20 AM ET", but the edit was made at 12:10 AM ET by `TZ=America/New_York date`).**
   - `olmo-sft-val` and `jr-olmosft-gen5-v4minB-r69h`. Their note reads: "Peter: not needed (old adapter
     run-gen5-olmo3, superseded by olmo3b)".
   - The partial run stays on disk (1,875/2,176 samples).
   - Neither job is counted in any plan below.
3. **Orchestrator v10.**
   - Cheap-first placement.
   - `--idle-min` default lowered from 20 to 10.
   - Pre-stop sync gate.
   - See `scripts/orchestrator/README.md`, section v10.
   - The daemon was restarted at 12:11:39 AM ET. `daemon-start` came at 12:12:09 AM ET (pid 93390). state.json at
     12:12:40 AM ET still showed all 15 jobs `running` (VERIFIED).

## Timeline, new plan (INFERRED)

| | capability at lower bound | capability at upper bound |
|---|---|---|
| `t-lp1-v4-gen2dist` (gpubox-1, GPU 0) ends | 12:27 AM | 12:27 AM |
| running Olmo m49 parts end | 1:08-2:04 AM | 1:08-2:04 AM |
| Olmo wave done (incl. the 8 pending parts, 1.8-3.0 h each) | 4:08 AM | 4:08 AM |
| all capability parts done | 4:24 AM | 5:55 AM |
| gpubox-1 / gpubox-2 stop | 4:34 / 4:28 AM | 6:08 / 6:04 AM |
| g6e.xlarge boxes stop | 4:11-4:37 AM | 5:20-6:08 AM |

The idle rule keeps every box up while any job is still pending that could run there. So the 4-GPU boxes stop shortly
after the last part *starts*, not after the Olmo wave ends. Cheap-first placement means the parts that start last go to
single-GPU boxes when those are free.

## Cost of the remaining gpubox time (from 12:14 AM ET; firo excluded; INFERRED)

| plan | lower | upper | all work done |
|---|---|---|---|
| **new**: 33 parts, cheap first, idle 10 min | **$136** | **$185** | 4:24 / 5:55 AM |
| old: 7 monoliths, old placement, idle 20 min | $143 | $218 | 5:24 / 9:12 AM |
| drain: parts on firo + the six g6e.xlarge only; gpubox-1/2 stop after their Olmo jobs (~4:20 AM) | $146 | $178 | 5:40 / 8:31 AM |

- **New vs old.** At the upper bound, the new plan saves about $33 and finishes about 3.3 h sooner. At the lower bound it
  saves $7 and finishes 1 h sooner. In the old plan at the upper bound, gpubox-1 kept one monolith until 8:23 AM.
- **New vs drain.** Draining gpubox-1/2 right after the Olmo wave costs $10 more at the lower bound and $7 less at the
  upper bound, and finishes 1.3-2.6 h later. The cost difference is small because a GPU-hour on a 4-GPU box (~$2.62) is
  only ~1.4× one on a g6e.xlarge (~$1.86), as long as all 4 GPUs are busy.
- **Not done: drain.** I did not implement drain (no jobs are pinned). Doing it means adding a rule that keeps `cap2p-*`
  jobs off 4-GPU boxes. That is Peter's call.

## Assumptions (all INFERRED)

- **Olmo ETAs.** Linear in each job's own rate since its start: samples.jsonl lines against expected lines, where
  expected = (in-set cells + X1 controls) × 4. The median Olmo rate is 4.71 lines/min.
- **Pending Olmo parts.** Expected lines divided by that median rate, plus 5 min. This gives 1.8-3.0 h, above the 1.55-2.0
  h `est_hours` in jobs.yaml. Long-reply tails would make it later.
- **Capability hours.** Taken from `estimate_v3_8k.py`'s rates at Granite token counts, plus 0.1 h serve start per part.
  Qwen, Llama and Olmo token counts are unknown. Monolith hours are M84's amendment 2 table.
- **Dispatch and stop delays.**
  - A freed GPU is refilled after 2 min.
  - A box stops idle-min + 3 min after its last job, including about 1 min for the pre-stop sync.
- **Prices.** $10.49/h (g6e.12xlarge) and $1.861/h (g6e.xlarge).
- **Preemption.** None is modelled.
- **Sync time.** The pre-stop sync can take longer if a box holds files that firo lacks. gpubox-1 had 1.2 GB at 12:07 AM
  ET; another agent is catching that up.

## What would prove this wrong

- **Olmo rates.** If the Olmo parts slow down at their tails (stragglers at max_tokens 8,000), the wave ends after
  4:08 AM.
- **Model output length.** If Qwen, Llama or Olmo write much longer capability replies than Granite, parts can exceed
  the upper bound.
- **Events to watch.**
  - A `stop-blocked-sync` event means a box is held up by the gate.
  - A `preempt` event means a cap part was stopped and must re-run its task.
- **Cost.** Any box still running after 6:10 AM ET with no running job means this projection is wrong.

*Correction (main, Fri 2026-12-18 12:16 AM ET): "about 12:20 AM ET" in main's relay was an estimate, not a clock reading; Peter's decision came before the 12:10 AM edit (no exact time recorded).*
