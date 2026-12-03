---
name: course-task-ux
description: >
  Apply whenever building, converting or reviewing an interactive TRAINEE TASK screen for a
  course delivered on a tablet — a self-check, a scored module check, tap-on-the-photo,
  sequencing, matching, a scenario with consequences, a team task, or a simulator task. The task
  standard: the one task engine and its mechanics, how a trainee answers, what every task screen
  must say and do, and what makes a task gradeable without a human reading prose. Trigger on
  "task page", "module check", "trainee task", "tablet task", "tasks feel the same", "the
  keyboard won't close", or any request to make course tasks tablet-friendly, varied or
  consistent across modules. Course-agnostic. Task screens only — not the deck or module page
  (course-module-ux), never what a module teaches or assesses.
---

# Course task UX

The trainee answers on an Android tablet: landscape 1280 x 800, offline, inside the NOVIKONTAS app's WebView (no
external hosts, no new windows), with a finger. The test for every task screen: **someone who has never held a tablet
does it without help, and it is worth doing.** Tasks are compiled from the approved content script by
`course-factory/compile/scripts/task_pages.py` (sets), `sim_tasks.py` (simulator runs) and `interact_pages.py`
(GB_MECH mechanics) - never written by hand.

Design is the person's: tell them the risk first, then record their choice with `design_choices.py add` (course-factory);
it is never changed back.

## The engine

One engine, one stylesheet, copied into every module's `assets/` by `course-module-ui/scripts/design_system.py`:

| File | What it is |
|---|---|
| `assets/gb_task.js` | 1. `GB_MECH` - the registry of interactive mechanics (swipe, critique, calc); 2. the keyboard's way out; 3. the simulator run page; 4. the set runner, whose parts are built from its `CONTROLS` registry (choose, place, matrix, dial, mech) |
| `assets/gb_task.css` | controls, screens at 1280 x 800, the mechanics, the look (white and Navy screen themes, colours only), the Done pill, the simulator page |

A page reports once to the classroom (`gb-task-done`: code, title, ok, total, items), obeys the classroom timer
(`gb-timer`), and never holds its answers: every answer element carries `data-key = gbKey(screen, its words, value)`
and the engine grades by working out the key of what the trainee did. A new mechanic is one `GB_MECH` entry, its
markup in `interact_pages.py`, its format in `scripts/interact_formats.py` and its line in
`course-factory/knowledge/media-and-tasks.json` ("mechanics" and "answer_kinds").

## Variety: how the trainee answers

Variety is counted by **how the trainee answers** (`media-and-tasks.json` "answer_kinds") and by family, never by
mechanic name. Seven ways, each mechanic in exactly one:

| Way of answering | Mechanics |
|---|---|
| Tap an option | single_choice, multi_select, cloze, true_false, read_instrument, critique |
| Drag cards into place | order, match, categorise, label_diagram, timeline |
| Type or set a value | calculate (the page's own keypad), set_value (a dial) |
| Tap the picture or document | hotspot, spot_the_hazard (on a real photograph), spot_the_error (a real document), where_it_sits (on an n2d map; the right tap opens the part's real photo) |
| Operate equipment | panel_operate; a simulator task |
| Build a plan or a table | build_the_plan, fill_matrix |
| Decide and see what follows | scenario (with consequences), choose_and_justify, compare, find_the_fault |

Tap-an-option is the cheapest to write and the most over-used: a set leans on the other six. The rich kinds, and
what the script writes for each:

- **Tap on a real photograph** (hotspot, spot_the_hazard): the build sheet's `"figure": "assets/img/x.jpg"` (a real
  photo with its record in `_photo_meta.json`) and `"areas": {"what to tap": [left, top, width, height]}` in % of the
  photo. Never an AI image of equipment the trainee must recognise.
- **Spot the error in a real document** (spot_the_error): the lines as filled in, wrong ones `*` and `=> why`; the
  build sheet's `"document": {"title": "Permit to work", "ref": "..."}` sets the lines as that paper.
- **Scenario with consequences**: `situation => right action* -> what happens | wrong action -> what happens`. After
  each step's Check the trainee sees what their own choice caused, then the next step.
- **Build the plan / the matrix**: build_the_plan (the cards that belong `*`, in order; decoys unmarked), fill_matrix
  (a RACI-style table from a palette of values).
- **Team task**: on the task slide, `"team": {"size": "3", "scope": "team" | "member", "roles": ["Name: what this role
  does", ...], "debrief": [2 to 4 questions]}`. The page opens on the roles (the member's own one marked when the
  classroom assigns it), the team hands in one answer (scope team), and the result screen carries the team's debrief.
  Never on a module check or a final.
- **Simulator task**: an activity with `"simulator": {...}` (`sim_tasks.py`): briefing (scenario, start, goal,
  limits, roles), the actions as a checklist with a clock, a report of fields (numbers with units, choices, times),
  and the instructor's grading sheet. A course with a simulator runs one in every module with practical activities.

## Every task screen

1. **Says plainly what to do**, on its own screen, under the question: how many to pick (`Tap the 2 answers that are
   right`, `2 lines of this document are wrong`), how many cards to order, and for a calculation the unit and the
   rounding (`Give your answer in h, to 1 decimal place` - the decimals written in the script's answer).
2. **Explains every wrong answer.** Each wrong option carries its own reason (`"wrong": {"B": "why B is wrong"}`); each
   question has a `"brief"` - what to look at again, never the right answer. Under the debrief rule (the default) a
   wrong answer is told "not right" and its reason; the right answer waits for the class debrief. `"feedback": "now"`
   in the build sheet shows it at once.
3. **Is gradeable without a human**: every answer keyed, nothing typed as prose; the instructor's answer key
   (`answer_key.py`) has a line for every question, a scenario's right action with what follows it.
4. **Only tap and drag.** Every drag also works as tap-then-tap; no double-tap, long-press or pinch as the only way;
   targets at least 56 px, text at least 16 px (the question 17), contrast 4.5:1; one question per screen; the big
   button at the foot, in the same place, never covering what must be read first.
5. **Shows the thing it asks about** - a real photograph, a drawing or a static 3D render - wherever the question is
   about something a camera can show.
6. **Has no furniture**: no course name, module code, ILO code, timer of its own or "screen 1 of 4" counter.

## Look at it

`scripts/render_tasks.py <out> --shots` builds one task of every kind (`templates/every_kind.json`: a real
photograph, a document, a scenario, a table, a plan, a team task, a simulator run) and photographs each at 1280 x 800.
Change the engine or a builder - render, look, fix. `scripts/check_task_pages.py` sweeps built pages for the static
rules (`references/verify.md`); `course-module-ux/measure/scripts/review_sheets.mjs --grade-only` answers every
question right and wrong by its keys.

## Tests

`python scripts/test_task_engine.py` (one engine, the registry, every screen's words, keys and answer key, the rich
kinds - no browser) and `python scripts/test_task_grading.py` (every question graded in a hidden browser).
