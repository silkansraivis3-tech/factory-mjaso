# Build loop: fast to fail, honest drafts, walk faults found by machine

Base: `claude/fix-2150-integrate` (2.150.5). Not versioned here: the parent records the release.

## Why (IT M01, 2026-12-01)
- One build took 3-9 minutes: it audited and walked every Next at three sizes on every run, even when the compile had
  already failed. The builder agent needed 5 builds and hit "SAME FINDING 3 BUILDS".
- A `--draft` build never walked the task pages, so `walk_review.py prepare` refused ("walked before the deck changed").
- `walk_review.py` took the `course\` folder, `build_module.py` the course root.
- Reviewers failed what a machine could catch: a stop identical to the one before (a03 stop 3), a figure panel empty except
  its title for stops 1-3 (s11).

## What changed
`build_module.py`
- The figures or the compile failed: no audits, fit walks, task pages, course pages or package (the words and navigation
  checks, which only read files, still run). The answer says `NOT RUN: ...`. `--full` runs every stage as before.
- Audits and fit walk at 1280x800 first; 1024x768 / 1280x720 / `--viewport` run once 1280x800 is clean (`run_checks(then=)`),
  or at once with `--full`. PASS and MODULE CLEAN still need all three; a build that skipped them says so and is a FAIL.
- `--draft`: the approval findings and their consequences (words check, course pages, package "draft - not packaged", the
  importer's link to a draft's start page) are expected: they stay in the fail list (a draft is never PASS, never packaged
  or uploaded) but no longer stop the build, and never count toward SAME FINDING 3 BUILDS (the course pages' "draft - not
  packaged" lines did). The task pages are walked, and a draft with nothing else open prints `DRAFT CLEAN`.
- `WALK FAULTS` (must-fix, slide and stop) from `walk_review.faults()`, run after the 1280x800 fit walk.
- `--slides` documented as the iteration path (BUILDER_CARD, GUIDE, `--help`).

`walk_review.py`: takes the course root or its `course\` folder; new `faults` command and `faults()` function;
`prepare` lists the faults at the top of the brief as already found.
`walk_review.py` also reads each task page's reveal mode: a page with `data-reveal="debrief"` (the owner's debrief rule,
course-task-ux SKILL.md) never shows the right answer on the tablet by design, so `prepare` marks it in the brief (the page
list, an intro line under the task rubric, and each of its questions): "debrief page: the right answer is withheld by
design; judge that the wrong-answer reason is readable and says what to look at again". IT M01's review failed q02, q03,
check m01 and check m03 on this mismatch. The mark is read from the page's HTML (page level); nothing in the factory writes
it yet.
`fit_gate.py`: each stop's record carries `figbox` (the biggest figure as shares of the slide).

Walk checks (measured on the ~480 px stop pictures):
- same: the stop's picture equals the one before (no pixel moved by more than 48 levels beyond 0.02 % of the picture, and
  under 1 % moved at all). The IT a03 stop 3 moved 0.16 % by under 48 levels (a card finishing its fade); a Next that took
  a highlight off one card moved 0.2 % by up to 156 and is not flagged.
- blank: the figure's box has under 1.5 % drawn (its title alone is about 1 %) while a later stop of the slide draws at
  least 3 times as much, or under 0.3 % at any stop.
- Lower half empty at the last stop: not added. `audit_compose.js` `emptyBody` already judges it with every step revealed
  (and `deadHalf`); the build log carries it. Its default sizes include 1280x720 (16:9, the shape of 1920x1080).

## Proof
Timings, `--draft --no-pull` on a copy of the IT 2.150 TEST course (`C:\rvt\build-loop`, before = the base commit's scripts on
a second copy), cold caches, one computer, runs not simultaneous:

| build | before | after |
|---|---|---|
| M01 failing at the compile (9 real figure-fact problems) | 386 s (figures 14, compile 211, checks 161) | 73 s (checks 0) |
| M02 failing at the compile | 338 s (compile 134, checks 198) | 69 s (checks 1) |
| M03 failing at the compile | not run | 164 s (compile 151, checks 1) |
| M01 with the course's fact check off, audits fail at 1280x800 | not comparable (the old build replayed its last answer) | 378 s: audits 192 s, fit walk 286 s, task pages walked (86 s); 1024x768 and 1280x720 not run |
| `--slides s05,s08` (code unchanged) | 160 s | 104 s |

No IT module compiles clean as a draft (real findings), so a clean build, the second wave and `DRAFT CLEAN` are proven by
`test_build_module.py` (run_checks with a second wave, draft_only on the real output lines), not by a clean IT build.

Walk checks on the IT M01 walk (93 stops, rebuilt with this `fit_gate.py`): exactly `a03 stop 3` (same as the stop before)
and `s11 stops 1, 2, 3` (blank figure panel). Nothing on M02-M06 or FINAL (their older walks: only the same-picture check
can run on them).

Tests: `test_build_module.py` 138 ok (loop and draft parts new), `test_walk_review.py` 156 ok (faults, course-path and debrief parts;
fixtures for same / blank), `test_fit_gate.py` 22 ok (figbox), `test_run_audits.py` 29 ok, `test_compile_module.py` 633 ok.
`test_phase_a.py` has 4 failures on the base commit too (untouched).

## Known cost
A clean build is slower by about one 1280x800 fit walk (~100-150 s on IT M01): the other sizes start after it. A failing
build is far faster. If that matters, start the second wave when the 1280x800 audits pass instead of waiting for the walk.
