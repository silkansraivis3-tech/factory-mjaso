# Current state

- **Version:** `course-factory` 2.153.0 on `main`; the rework to 3.0.0 runs on branch `factory-rework`.
- **Plan:** `docs/REWORK_PLAN.md` (what we found, the new shape, the eight hard gates, work streams A-F).
- **History:** the old 107 KB state file, the MANIFEST changelogs and the release notes are in git history before
  the rework (`git show f0a5e8d:_claude/CONTEXT.md`). Nothing in them is needed to build a course.
- **Known:** 14 files (`compile_module.py`, `fix.py` ...) cannot be re-created in the main folder until Windows
  restarts (a delete-pending handle). Work in worktrees, or restart and run `git restore -- plugin/`.

- **Main is frozen** at 2.153.0 for real courses (Raivis's audit, 2026-12-02); no releases per complaint until 3.0.0.

## Next

Streams A-D run in parallel worktree sessions (started 2026-12-02, stopped at once by the org's monthly spend limit;
restart after the limit resets on 2026-12-05 or is raised); E after A; F (golden modules, then IGF Basic NEW M01 and
PM M01) last.
