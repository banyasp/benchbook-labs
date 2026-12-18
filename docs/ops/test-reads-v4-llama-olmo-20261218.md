# Base Llama and base Olmo v4 test reads queued (amendments 2p, 2q)

*Claude subagent for main, Fri 2026-12-18 2:46-2:50 AM ET (times from `TZ=America/New_York date`).*

What was added (RECORD; no test result was read):

- `scripts/test_once_runbook.sh` v9 read type `llamabase-v4` (`both llamaraw-v4B llamaraw v4`), v10 read type
  `olmobase-v4` (`both olmoraw-v4B olmoraw v4`). Previous versions: `scripts/versions/test_once_runbook.v8-before-llamabase-v4.sh`,
  `.v9-before-olmobase-v4.sh`. Installed by temp file + `mv`. Run dirs `results/pairs-v1/eval-test/{llamaraw,olmoraw}-v4B-r69h*`
  did not exist before (checked, also `_parts/`).
- `measurements/runs.yaml`: one entry each (amendment 2p, 2q). Backup `measurements/versions/runs.v20261218-before-llamabase-v4-test.yaml`.
- `docs/ops/orchestrator/jobs.yaml` (backups in `docs/ops/orchestrator/versions/jobs.yaml.before-{llamabase,olmobase}-v4-test-2026121802{47,48}`):
  - Llama, priority 41.6, gate `logs/GO-llama-test`, env as llamabase-v4box (`REASONING_PARSER=none`):
    `t-llamabase-v4-m49-p1of2`, `-p2of2` (est 3.0 h each), `t-llamabase-v4-gen2dist-p1of1` (est 1.3 h). 7.3 GPU-h.
  - Olmo, priority 41.7, no gate (as olmobase-v4box), env as olmobase-v4box: `t-olmobase-v4-m49-p1of16..p16of16`
    (est 1.2 h each), `t-olmobase-v4-gen2dist-p1of4..p4of4` (est 1.0 h each). 23.2 GPU-h.

How the estimates were made (INFERRED):

- Llama: the llamabase-v4box test parts' real hours (1.38, 1.35, 0.57; events.jsonl) x ~2.2. The ratio is between Llama val
  v4/v4box (llama-baseval-v4 1.64 h vs llama-baseval-v4box 0.65 h, same 2,176 m48 samples) and Qwen test v4/v4box per X1
  (t-qwenbase-v4 quarter parts 1.96-2.41 h vs t-qwenbase-v4box eighth part 0.53 h, ~1.9x).
- Olmo: the only Olmo v4 rate on record, olmo-baseval (val v4, 2,176 + 488 samples in 4.88 h, ~546/h), applied to the
  olmobase-v4box test line counts (m49 10,492, gen2dist 2,188): 19.2 + 4.0 GPU-h, split so each part is <= ~1.5 h.
  The olmobase-v4box test parts ran at ~2,250/h (0.49-0.66 h per eighth), so the v4 estimate assumes ~4x slower with
  the longer prompt; it may be pessimistic.

Side effect (VERIFIED from events.jsonl): priorities 41.6/41.7 are below `preempt.max_priority` 50, so the daemon
preempts running Olmo refill evals (95.x) for these jobs (first: `t-olmosft3b-v4min-m49-p10of16-refill` for
`t-llamabase-v4-m49-p1of2` at 2:48:55 AM ET). Preempted jobs go back to pending and resume (allpairs skips done samples).
To stop further preemption, move these jobs' priority to 50-94 (still ahead of the refills and `cap2p-*`).

## Amendment 2r (Fri 2026-12-18 3:14 AM ET): no-equities no-case reads for Qwen, Llama, Olmo

- Runbook v11 (`scripts/versions/test_once_runbook.v10-before-noeq-nocase-qwen-llama-olmo.sh` = v10): read types
  `{qwen,llama,olmo}base-v4box-noeq-nocase` (`ev <m>raw-v4boxB-noeq-nocase-r69h <m>raw v4box $M --control-only --equities none`),
  as Granite's `base-v4box-noeq-nocase`.
- Jobs `t-{qwen,llama,olmo}base-v4box-noeq-nocase-p{1,2}of2`, priority 60.5 (no preemption), est 0.5 / 0.4 / 0.6 h per
  part = 3.0 GPU-h (INFERRED from Granite's test parts 0.44 / 0.49 h and the val E0 jobs). Llama gated on `logs/GO-llama-test`.
- Val: not re-run. `results/pairs-v1/eval-val/{qwenraw,llamaraw,olmoraw}-v4boxB-noeq-nocase-r69h` already exist (M79,
  jobs e0-*-val on 2026-12-16, 300 lines each = 75 X1s x k 4), made exactly as Granite's val run (ev.sh ... --control-only --equities none).
