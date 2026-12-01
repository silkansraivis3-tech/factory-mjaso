# Task pages and figures: release notes (for the parent to fold into the release records)

Base: `claude/fix-2150-integrate` (2.150.5). Proof was run on a copy of the IT course 2.150 TEST (`C:\rvt\tasks-figures\`),
never on the original. Not recorded here, as asked: `plugin.json`, `00_READ_ME_FIRST.md`, `_claude/CONTEXT.md`, any `MANIFEST.md`.

## What was wrong (IT M01 walk review, 18 of 41 screens)

| Cause | Where | Fix |
|---|---|---|
| Feedback after an answer was small dark words on a dark card (a Navy screen's glass card took the dark ink of the light page, and the bold words and the "in the debrief" line took tokens made for the other ground); the text was 15-17 px | `course-task-ux/assets/gb_task_look.css`, `gb_answer.css` | The feedback is always a light card with dark ink, on Navy screens too, in every state; every line (explanation, brief reason, each wrong choice's reason, "in the debrief") is 18 px. 4.5:1 against its own card |
| A photograph above steps (scenario, cloze, choose-and-justify) ran choices B and C under the Check bar at 1280x800 and 1024x768 | `gb_answer.css` | The picture sits beside the steps, as it does beside single choices |
| A timeline's five places and five cards stacked ran the last two cards 11 px under the Check bar at 1024x768 | `gb_answer.css` | Places beside the cards, as in a long order |
| A tap area on a small port was 40-42 px high | `gb_answer.js` `fitTaps` | A tap area on a picture is grown round its own centre to 44x44 (L42), kept inside the picture, and re-fitted when the window or the picture changes |
| An n2d figure on a slide in parts: the deck walked the text parts BEFORE the figure's steps, so the figure marked a thing while the part on show named another (s05, s14); s11's own three stops came before its five steps, so the figure stood empty for stops 1-3 | `course-visuals/n2d/n2d.js` | On a slide with `.lt-part`, the hook gives the deck each step's line and a `go`, so parts, lines and figure run on the deck's one counter (as kit.js does). Stop 0 is the arrival, stop k is step k-1 |

## The right answer after a wrong one - NOT changed on debrief pages

Every IT M01 page carries `data-reveal="debrief"` (the owner's 2026-10-28 rule, `course-task-ux/SKILL.md` "The debrief rule": a wrong
answer says Not right and a brief reason; the right answer is never shown on the tablet). Showing it there would break that rule, so
the engine is unchanged: a page with `"feedback": "now"` already marks the right answer on its place for every kind (choice, tap area,
match / sort row, label on its layer), and the new check asks for that on such pages only. If the owner drops the debrief rule for a
course, set `"feedback": "now"` in its build sheet; if the owner wants the mark on debrief pages too, that is a one-line change in
`gb_answer.js` `revealGroup` (the `LATER` branch) and in `review_sheets.mjs` `marked()` / its call. Question put to the parent session.

## The checks

`review_sheets.mjs` (the task-page walk and grader; also under `--grade-only` and `--walk-dir`) now fails a page for:
- feedback contrast under 4.5:1 or text smaller than max(17 px, the body's size), after a right and after a wrong answer (`feedback()`)
- on a question with a picture: a choice, card, drop zone or the stem under the Check bar or below the screen at 1280x800 and at 1024x768
  (`reach()`; a list that scrolls by design - a document, a long order, a critique's claims - is not judged, a picture is what must give way)
- a tap area under 44x44 px (`taps()`)
- on a page not under the debrief rule: after a wrong answer, no right answer marked (`marked()`)

`n2d_check.agree()` (called by the compiler after the slide is built, `compile_module.py` `n2d_built`) fails the build when, counted
over the slide AS BUILT (its own `[data-i]` lines, parts included):
- a step's line is not one of the built slide's lines (one finding for all such steps)
- the steps light fewer lines than the slide has: a line no step lights is a stop where Next stands still
- the slide's template walks its own stops (`data-stops` or `data-k`) and their number differs from the number of steps
- the thing a step marks or tags shares no word (stem) with the line it lights: names, tags, pictures' words, nested things
There is no "why" field. The writer answers by fixing the line or the step.

## Proof on the IT copy

- Before: `review_sheets.mjs` on the built module: 37 findings (feedback 2.00:1 contrast and 14.8 px on q01, q06, check m01, m02, m06; 15 px "in the debrief"
  on every wrong answer; q01 choices B and C under the Check bar at both sizes; q06 and check m01 tap areas 40-42 px high; check m03 under the bar at 1024).
  After: none (24 screens walked). Compile findings on the copy: s05 step 4 (marks both zones on the Updates line), a03 (lines 3 and 4 lit by no step), a05 (lines 2-4 lit by no step),
  s11 (steps name lines 1-5 of a slide with no numbered lines; 3 stops against 5 steps). s14 and s09 raise no finding: their figures agree with their lines in the
  copy (s09's figure is a photograph, not n2d); s14's fault was the parts-before-steps order, fixed in n2d.js.
- Figure fixes in the copy only, to show the checks pass: s05 step 4 marks nothing; a03 and a05 give every line a step; s11 has three steps for its three stops
  (a build-sheet `"template": "content-in-parts"` was not taken up by the layout solver - s11 stays long-explanation). After them the compile names none of the four.
- Walked in a browser (s05, s14): the part on show, the lit line and the figure step agree at every stop.

## Tests

`test_review_sheets.py` 26/0 (8 new: dark-on-dark and small feedback, a choice under the Check bar at both sizes, a tap area under 44 px,
the right answer unmarked, and the debrief page not asked for it); `test_n2d.py` 143 ok / ALL PASS (new: `agree` cases, the deck hook for
a slide in parts); `test_n2d_compile.py` 18 ok / ALL PASS (4 new: built-slide agreement); `test_compile_module.py` 633/0;
`test_interact_types.py` 37/0; `test_check_task_pages.py` 15/0; `test_task_engine.py` 250/4 - the four are not from these changes: three
are "the photograph has no `shows` in its _photo_meta.json" (m02, m03, m05 fixtures) and one is the compose contrast audit of a slide strip;
not re-run on the base commit.

## Left

- s09 is a photograph slide (`photos` per line), not an n2d figure: nothing here checks that a photo shows what its line names.
- a03's stop 3 "looks the same as stop 2": the steps differ in the spec; whether the path draws the second branch visibly was not looked at.
- s14 and s09 spec-level findings of the walk review were of an earlier figure; the current specs agree with their lines.
