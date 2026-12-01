# Simulator tasks - release note (branch claude/blissful-jang-e9aae5, cut from tasks-figures 41dc588)

For the orchestrator to record in the release (no plugin.json, READ_ME header, CONTEXT.md or MANIFEST history touched here).
Suggested: a minor version - something new.

## What a course with a simulator now gets from the factory

An activity screen with `"simulator"` becomes two built pages, from the approved script like every other page:

| Page | Where | Who |
|---|---|---|
| Briefing -> checklist with a clock -> report -> handed in | `tasks/sim<N>_<title>.html` | trainee tablet |
| Grading sheet | `instructor/MNN_SIM<N>_grading.html` | instructor only (by its folder) |

1. **Briefing:** the simulator, scenario, start state, goal, time, safety limits (the screen's `"safety"`), roles (its
   `"roles"`). Nothing to answer.
2. **Checklist:** each action a row with **Done** / **Could not do it**; the whole row states it with a glyph and a word
   ("✓ Done at 02:14", "✕ Not done"). Clock: its button or the first mark starts it, pause, "Over time" past the run's
   minutes; the classroom's `gb-timer` at 0 hands in what is there with `timeout: true`.
3. **Report:** numbers with their unit (decimal pad, kbd_escape), one or several choices, times taken from the clock.
   Hand in opens when every field is answered. Choices carry `data-key`, numbers one key per accepted value
   (`expect` ± `tol`), never the answer. No right/wrong shown (debrief rule). `gb-task-done` gets `kind: "simulator"`,
   ok/total over the tablet-graded fields, items `{t, ok, a}`, and `sim: {sim, elapsed, steps: [{n, state, t}], report}`.
4. **Grading sheet:** outcomes with their Bloom level (architecture `bloom` where settled, else the verb), set-up with the
   manual pages, the injects (the screen's `"events"` - never on the trainee page), the tablet checklist, criteria with
   pass/fail boxes (a critical one fails the run), expected report (and whether the tablet grades each field), debrief
   (what to cover, the screen's debrief questions). Printed-manual look, prints clean.
5. **Declaration and check:** the script's activity `"simulator"` block (whole shape in `sim_tasks.py`'s docstring and
   `script/GUIDE.md`); a bare `"simulator": "LNG"` falls back to the screen's own words (numbered lines -> steps,
   `observe` -> criteria) and says what is missing. The course map is `intake.json` `"simulators"` + `"sim_outcomes"`
   (`{"1.c": ["LNG"]}`), plus SIM_COVERAGE.json proposed tasks. The compiler (and `sim_tasks.py check <course>`, exit 2)
   reports a module whose outcome maps to a simulator but has no simulator task on one of those codes. It also checks
   unknown simulator codes, answers that are not options, criteria naming no field or step, and outcomes with no criterion.

The deck's activity slide gets `data-task-href` to the trainee page, so the classroom can open it on the tablets.

## Files

- new `course-factory/compile/scripts/sim_tasks.py`, `test_sim_tasks.py`
- new `course-task-ux/assets/gb_sim.js`, `gb_sim.css`; listed in `course-module-ui/knowledge/design-system.json` and `references/vocabulary.md`
- `compile_module.py`: sim pages written with the task pages; activity slide `data-task-href`
- `review_sheets.mjs`: the question walk skips `sim<N>_*.html` (no `.scr` questions; test_sim_tasks drives it)
- docs: `course-task-ux/SKILL.md` §5a, `course-factory/script/GUIDE.md`, `course-factory/coverage/SIMULATORS.md` §6

## Checked

- **IGF Basic NEW M01, a01** (1.b Identify -> Bloom 1, 1.c Distinguish -> Bloom 4) on the LNG Bunkering TechSim, built on
  a copy: `C:\rvt\sim-tasks\course` (script copy + `intake.json` map; the real course is untouched).
  `compile_module.py --draft` built `tasks/sim1_simulator_run_follow_the_fuel_then_a_gas_alarm.html` and
  `instructor/M01_SIM1_grading.html`, no simulator problem; `sim_tasks.py check` exit 0. The report's expected values
  (20 % LEL alarm, 40 % LEL shutdown: gas supply off + non-certified electrical equipment off; DF engines on fuel oil)
  are the script's own slides s09 and s10.
- `check_task_pages.py` on the trainee page: all checks pass (syntax, dead markup, numbers, floor, kbd, states).
- `test_sim_tasks.py` 60/0, including a hidden-browser run (right run 4/4; reading off tolerance 3/4; step states, times,
  report values in `gb-task-done`).
- `test_no_slop.py` 7/0 (gb_sim.css included).
- Suites: test_compile_module 633/0, test_compile_course 53/0, test_review_sheets 30/0, test_task_pages_walk,
  test_module_plan, test_additional_materials, test_sim_coverage, test_publisher, test_check_task_pages all exit 0.
  test_task_engine 250/4 and test_design_system 94/1: the same failures on the base tasks-figures 41dc588 (the m02/m03/m05
  photo-and-recap fixture, one strip contrast caption; the design-system history), none from this change.
- Visual QA at 1280x800 in a subagent: the grading sheet passed. The trainee page had a time field that collapsed and
  scrolled the page sideways, a Done word at 4.41:1, tinted rows, and text at 15-16 px. All four are fixed: the row stays
  white and its frame changes with the glyph and the word; green #0E6B49; 17 px minimum. test_sim_tasks now checks that
  the report has no sideways scroll at 1280 px.

## For the IGF Basic M01 rebuild

Put the `"simulator"` block from `C:\rvt\sim-tasks\course\working_claude\script\M01.json` (screen a01) into the real
script through `content_script.py propose`, and the two `intake.json` keys (`"simulators": ["LNG", "ERS"]`,
`"sim_outcomes": {"1.b": ["LNG"], "1.c": ["LNG", "ERS"], "1.d": ["ERS", "LNG"]}`, from SIMULATORS.md). The block's
words are a draft for the writer and the expert: the report options and the criteria are content and are approved
with the script.

## Not done / follow-ups

- The Trainer app and the classroom do not yet show a `kind: "simulator"` record specially (steps, times); today they
  get the usual ok/total + items. The grading sheet is an HTML page, not yet a form on the instructor's tablet.
- The review walk (`review_sheets.mjs`) does not photograph or judge the simulator page; its rules are covered by
  test_sim_tasks, check_task_pages and the subagent's QA only.
- `design-system-history.json` lacks the current hashes of gb_sim.* - as it already lacked gb_task.css, gb_answer.*,
  task_complete.css, n2d.js on the base (test_design_system's one failure is pre-existing); run
  `design_system.py history` once at the release.
- FACTORY_FINDINGS 40 (simulator facts live in the IGF Advanced SIM_MAP, not this course's KB) stays open.
