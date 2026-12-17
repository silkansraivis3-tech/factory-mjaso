# How every session runs its jobs

Copy this page into every run sheet and every queue brief. It holds for the orchestrator, each queue and each module agent.

- **Every build, check and review a session starts runs as a harness-tracked background command (`run_in_background`) or
  in a subagent**, so its exit wakes the session. A session never ends a turn "waiting" on a job nothing tracks (a command
  started with `&`, a console left running): in one run a stale "running" marker with no process behind it left a queue
  idle for 15 hours.
- **After a pin move** a queue reads `working_claude/FACTORY_PIN.json` and retries the same command; a pin move is never a
  reason to stop. Then `compile/scripts/course_refresh.py <course>` brings every module's design files and task pages to the
  new pin (two modules at a time, then the package check; no deck, words, claims or pictures are touched).
- **The stall watcher watches three things**: `working_claude/_build`, `working_claude/figures` and
  `working_claude/COURSE_STATE.md`. One that watches only `_build` reports a stall while a scene composer works in
  `figures`. It ends itself before its own timeout.
- **Builds start only through the gate** (`build_gate.py`, the course's slot), and never alongside factory tests in the
  shared factory tree: run the tests in a worktree. A scratch file in the factory tree makes it dirty and stops every build.
