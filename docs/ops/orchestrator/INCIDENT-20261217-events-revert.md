# Incident 2026-12-17 10:39 PM ET: events.jsonl and state.json reverted to their git HEAD copies

- **What happened (VERIFIED, file mtimes and contents):** at 10:39:34 PM ET, during a subagent's commit
  (6fb90667a, amendment 2n), `docs/ops/orchestrator/events.jsonl` and `state.json` were replaced by their committed
  copies from Wed 2026-12-16 7:54 PM ET (20 events; 96 jobs). INFERRED cause: a `git checkout`/`git restore` of tracked
  files in that agent's session (no stash exists).
- **Effect:** the daemon keeps state in memory and rewrote a correct `state.json` at its next tick (10:40:38 PM;
  378 jobs, 15 running). `events.jsonl` stayed truncated. health_watch, which reads the event log, raised false
  STALE_PROGRESS alerts for Dec 16 jobs at 10:40 PM. No job was lost, relaunched or killed.
- **Response (main):** stopped the daemon and watchdog at 10:41 PM to rule out acting on stale state, verified the
  in-memory state had been rewritten correctly, rebuilt `events.jsonl` from `logs/orch/daemon.log` (every event since
  Wed 7:35 PM, 816 lines; the reverted 20-line copy is kept at /tmp/claude-1000/events.reverted-20261217-2239.jsonl),
  and restarted the watchdog at 10:41:44 PM. Daemon down about 1 minute; running jobs kept running. Not in the rebuilt
  log: the watchdog's own `daemon-restart` lines (11 of them, in `logs/orch/watchdog.log`).
- **Rule for every agent:** never `git checkout`, `git restore`, `git stash` or `git reset` anything under
  `docs/ops/`; these files are live and written by the daemon. Commit only your own paths.

**Correction (Fri 2026-12-18 12:20 AM ET, main): the revert was much wider than this record said.** VERIFIED (file mtimes 03:39:30-40Z,
intersected with `git ls-files`): 1,757 tracked files were rewritten to HEAD, not just the two orchestrator files:
data/store/traces 1,242, data/store/scenarios 421, data/store/transfer-hard 61, transfer-rejected 6, plus a few results
files (results/costs.json, results/COSTS.md, results/transfer/*, results/checkpoint2/*, 8 results/pairs-v1/eval-val*).
Their uncommitted working-copy edits (e.g. scenario `lineage` blocks) were discarded. Found by the box-sync agent
(docs/ops/box-data-sync-20261218.md). Recovery from pre-revert box copies, an impact check on analyses run since,
and a fix for a separate ledger overwrite are in progress: docs/ops/revert-recovery-20261218.md.
