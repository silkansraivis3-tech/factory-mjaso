# Factory rework (branch `factory-rework`, target 3.0.0)

Started 2026-12-02. The owner's brief: delete what does not help a course, keep what is really good, test everything
with our own eyes, stop looping. This file is the plan and the verdict behind it. When the rework is done it shrinks to
the "How the factory works" section and moves into `00_READ_ME_FIRST.md`.

## What we found (measured 2026-12-02, factory 2.153.0)

| Area | Today | Effect on courses |
|---|---|---|
| Rules | 77 laws written four times (SKILL table, `laws-in-full.md` 79 KB, `owner-decisions.md` 44 KB, `FACTORY_LAWS.md` 69 KB); 74 rule codes; 19 knowledge JSON files, 464 KB, 19 % of it `_why`/history | A module writer reads ~45K tokens of rules; rules contradict each other (text on slide vs notes, 80 % vs two-thirds active time, "lift one level" vs elevation) |
| Text | Notes capped at 50 words (must-fix), a words-per-minute density rule, "every tested fact on screen" | Built slides median ~100 words on screen, max 263. The opposite of "instructor talks, slide shows" |
| Layouts | 20 templates; 4 of them make 65 % of 1,205 built slides; before-after never used | Slides look the same (owner's complaint no. 1) |
| Render | `compile_module.py` 413 KB; 5 deck CSS files (193 KB, 6 cascade layers), 6 task CSS files, 4 deck JS files | Every fix is a patch on a patch |
| Figures | Three 2D engines (kit 933 KB, kit2d 442 KB "legacy", n2d 182 KB) + kit3d; kits hard-code ~500 colours, three different "warning" reds | Labelled boxes and icons that name parts but do not teach |
| Tasks | 33 mechanics over 7 engines; by how the trainee answers: ~45 % tap an option, ~35 % drag cards; 0 team tasks in four courses | Tasks feel the same |
| Cost | PM build 2026-11-05: 75 agents, 6.7M tokens, 3 modules, all failed QA | Slow, expensive, still not good |
| Paperwork | Each fix written into 4-6 release records (MANIFEST 285 KB, CONTEXT 107 KB ...) | Time spent on records, not courses |

Good and kept: the knowledge-base builder and the fact check against it; the programme/hours/ILO discipline; the LND
package and overview (`course_overview.py`, `check_course_package.py`); one brand (Raleway, navy, logo) that is already
consistent across courses; real photographs where used; stepped reveals with instructor cues; n2d and kit3d as the two
figure engines; the cold-trainee and fact-checker agents; the gold-standard research (`docs/research/`).

## Raivis's audit (2026-12-02) - agreed, and what it adds

He reached the same verdict independently (ran all 116 test files, built a mock 3-module course): the engine is good,
the way it is driven is broken; 240 releases in 12 weeks, faults per night trial 140 -> 87 -> 199 -> 89, IGF M01 took
19 builds and 332 minutes to its first PASS (target 30-40); 254 finding codes against 74 registered rules; about half of
every round of findings came from the factory's own module plan fighting its own checks. Decisions taken from it:

1. **Main is frozen** at 2.153.0 for real courses. No release per complaint until 3.0.0; complaints go on the rework list.
2. **No rewrite from zero.** Keep the compiler core, the task engine, n2d and kit3d, the KB search, the fact-checker, the
   hours check, the publisher and the tablet rules. Cut and consolidate around them; do not re-implement them.
3. **Approved layouts first.** About 12 slide layouts that are really different shapes and about 10 task layouts,
   shown as one preview page and approved by the owners before the code is wired. Each layout has a few tested
   settings the writer chooses (picture side, picture share, light/dark, item count). The writer picks a layout per
   slide and per task; the code fills it and never renders an unapproved one. When nothing fits, the writer proposes a
   new layout with a sample slide; once approved, it joins the library. Variety is measured: never the same layout
   on neighbouring slides, none on more than about a third of a module.
4. **About 15 rules, each in one place** (`rules.json`), as checks the writer never reads: the 8 hard gates plus notes.
   Every finding code a script prints is a registered rule; anything else is deleted.
5. **One numbers file** feeds both the module plan and the checks (active share, Bloom level, minutes), so the plan
   can never fail its own checks (e.g. 67 % rounded against a 67 % limit).
6. **Golden test modules.** Three small modules (an equipment course, a management course, a simulator course) that
   every release must build and pass, in time and cost limits, before it ships.
7. **Inputs written down.** The formats of the programme, the course plan and the source files; the KB lists every
   file it skipped and why (today `.md` and `.txt` are skipped silently).
8. **No red tests on main** - the 11 failing files are fixed or deleted (e.g. the 18 px label rule against the
   drawing library's own parts).

## The new shape (same stages, same folders, same course package)

1. **Intake + knowledge base.** The KB is built automatically from `source_files/` the moment a course starts
   (`kb_tool.py build`); no KB, no writing. Every passage has an id.
2. **Outcomes.** Programme -> modules, hours, ILOs (verbatim), Sub-ILOs. The factory may propose better Sub-ILOs
   (clearer verb, right Bloom level, measurable); the expert accepts or rejects in editor mode; nothing else changes them.
3. **Script.** One writer per module reads one short writer card (target under 8K tokens) and the KB. Each slide is a
   visual plus at most ~35 words on screen; the talk goes to the instructor notes (Say / Ask / Show, as long as needed).
   Every fact cites a KB passage id. The AI picks each slide's and task's layout from the approved set and chooses the
   visuals and task kinds; it never reads the rules, only the findings they produce.
4. **Build.** A deterministic renderer: one `tokens.css`, one `deck.css`, one `deck.js`, one task engine with a
   mechanic registry, n2d for 2D and kit3d for spatial figures. ~10 layouts that each look clearly different.
5. **Review.** Four reviewers, each short: fact check against the KB; the cold trainee (can I answer from the slides
   before?); a visual reviewer that looks at a contact sheet of every rendered slide and task page and judges with a
   one-page rubric; and the scorecard (measured variety, words, pictures, active time) as notes.
6. **Package + publish.** Unchanged contract with LND and the tablets.

### Hard gates (the only must-fix list)

1. Programme topics 1:1 and accredited hours add up.
2. Main ILOs verbatim; Sub-ILO changes only expert-accepted.
3. Every claim traced to a KB passage; no KB = no script.
4. Every Sub-ILO is taught and assessed; a tested answer is on a slide or in a worked example before the task.
5. Nothing spills, scrolls or overlaps; text at least 22 px on the tablet; contrast 4.5:1.
6. Every task is gradeable and has its answer key; nothing instructor-only reaches a trainee.
7. No AI image of equipment a trainee must recognise.
8. The LND package check passes.

Everything else (variety, word counts, picture share, active time, Bloom reach) is measured and shown as notes on the
scorecard and to the visual reviewer. A note never blocks; a reviewer can turn it into a fix.

## Work streams

Each runs in its own worktree session; file ownership is disjoint. Each deletes what it replaces and runs its tests.

| Stream | Owns | Done when |
|---|---|---|
| A. Rules diet + writer card | `course-factory/SKILL.md`, `script/`, `compile/GUIDE.md` + `BUILDER_CARD.md`, `references/`, `bloom/`, `knowledge/*.json` except layout/design files, `content_script.py` rule code, `rules.json`, `docs/FACTORY_LAWS.md`, `docs/RETROFIT_MODE.md` | One `LAWS.md` (the 8 gates + short principles), one writer card < 8K tokens, knowledge JSON without `_why`/history, contradictions gone, text/notes rules as above |
| B. Deck render + layouts | `course-module-ui/`, `course-module-ux/`, `compile_module.py` (deck part), `layout-templates.json`, `design-system*.json`, `design/` | First a preview page of ~10 clearly different picture-first layouts, approved by the owners; then one tokens/deck CSS and deck JS that render exactly those; photo shape picks the box; dead `gb_run`, `scene`, `runscript`, `design/` gone |
| C. Tasks | `course-task-ux/`, `task_pages.py`, `interact_formats.py`, task engines and CSS | Keep the engine; first a preview page of ~10 task layouts, approved; unused engines and CSS layers cut; families counted by how the trainee answers; photo tasks, scenario with consequences, team task, simulator task |
| D. Figures | `course-visuals/` (kit, kit2d, n2d, kit3d, scene, decide), `plugin/resources/` | n2d + kit3d only (kit's HMI parts ported or kit kept with a reason); all colours from tokens; figures that show flow/state, not boxes |
| E. Pipeline + review (after A) | `orchestration/`, `kb/`, `pedagogy_review.py`, `walk_review.py`, `agents/`, the module plan code | KB built unasked and reports skipped files; input formats documented; one numbers file for plan and checks; Sub-ILO proposals in editor mode; the visual contact-sheet reviewer; one lean workflow |
| F. Proof + golden modules (last) | three small golden modules, and a copy of IGF Basic NEW M01 and PM M01 | The golden modules pass in time and cost limits and become the release gate; IGF M01 and PM M01 built from source on 3.0.0, looked at slide by slide against the 2.153 build; numbers and screenshots |

## Tests

Today: 107 test files, 1.9 MB of tests for about 1.1 MB of code, several failing on `main`. One runner now:
`python plugin/run_tests.py [words]` runs them side by side, prints only failures and the slowest files, and re-runs a
failure alone to tell a real one from a parallel-only one. Every stream, for the files it owns:

- Delete the tests of code it deletes, and tests that only check wording in docs, version stamps or history files.
- Keep tests that prove behaviour a course depends on (a gate, the renderer's output, the package for LND); merge
  overlapping ones; each test file under ~30 s - build fixtures once, no real browser or full build where a small
  fixture proves the same.
- Fix or delete every test that fails on `main` today (it is either a real bug or a stale test).
- Done when its part of `run_tests.py` is green.

## Records from now on

One line per change in `CHANGELOG.md` and the version in `plugin/.claude-plugin/plugin.json`. Nothing else.
