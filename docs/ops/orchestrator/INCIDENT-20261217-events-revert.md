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
