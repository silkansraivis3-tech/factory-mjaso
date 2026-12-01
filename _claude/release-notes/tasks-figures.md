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

## Debrief pages (agreed with the parent session)

On a page under the debrief rule the right answer stays off the tablet, so `review_sheets.mjs` asks for something else there: after a
wrong answer the question's brief reason must be shown, more than a word or two (it says what to look at again), and as readable as
every other line of feedback. **For `walk_review.py` (the build-loop session's file, not edited here): task rule 3 of the walk rubric
("after a wrong answer the right one is marked on the right thing") must treat a debrief page's withheld answer as by design, not a fail.**
The IT M01 fails of that kind (q02, q03, check m01, check m03) are rubric mismatches, not faults.

## No AI slop in the task look (owner: the left stripe is "a clear sign of AI-generated design")

What reads as generated UI (practitioner catalogues; opinion, not research - e.g. refero's anti-ai-slop list, Laith0003's ban list, the
"AI Slop Catalog" in wystack's agent kit, Kosta Canatselis' "Spot the slop"): a left accent stripe on a card (the most-cited tell);
every element a rounded card with a soft shadow, a border AND a tinted fill (pick one); one exaggerated radius everywhere; pill badges
on everything; an icon in a tinted circle; emoji as icons; purple-blue or cyan gradients, gradient borders, glassmorphism; a bold coloured
label then a sentence; three equal cards in a row; uniform spacing with no first thing to look at; decorative sparklines and stat tiles.

Removed from the task CSS (`gb_answer.css`, `gb_task.css`, `gb_task_look.css`, `gb_interact.css`):
- every left stripe: the feedback card, the situation card (`.sit`), the symptom card (`.sym`), a flagged line's reason (`.ewhy`), a moved card
  (`.chip.fixed`, `.gap.fixed`, `.mxc.fixed`), the interactive types' feedback and source rows (`.gi-fb`, `.iv-src`, the step heading), the team bar
- the drop shadows on choices, cards, pictures, the document and the Check button; the 14-18 px radii are 10 px
- the hand emoji on the "stop here" card
- right and wrong are the whole choice - its fill and outline - with a glyph AND a word: "Right", "Not right", "Moved", "Stop here" after a choice or
  card; the feedback's verdict word carries its glyph. (A label box on a drawing is too small for a word: the verdict under it carries it.)
- the feedback is one block at body size: the verdict word with its glyph, the reason as sentences, a rule, the debrief line

**The owner's order, "remove the left side stripes everywhere ... professional and modern with no AI-slop"** (second pass, same branch):
- The stripe count the order names (gb_answer.css 9, gb_task_look.css 6, gb_interact.css 5, gb_task.css 3, dress_for_job.html 6, lay_out.html 3)
  was a grep of `inset ... 0 0 Npx`, which also finds the inset RING (`inset 0 0 0 3px`, a full outline). The real side stripes (a left border or an
  inset bar from the left edge: the feedback card, `.sit`, `.sym`, `.ewhy`, the moved card and gap, `.gi-fb`, `.iv-src`, the step heading, the team bar)
  were removed in the first pass; the rings stay - they are the whole element outlined. Nothing in course-task-ux is a side stripe now.
- Also gone: the soft shadows (blur 12 px or more) under cards, the gradients on cards and buttons, the glow and glass of the lab engines
  (`engines/gb_lab.css`, then `engine_theme.py --write` for the Navy and white copies): backdrop blur, text glows, the button's gradient and sheen,
  the result ring's gradient and glow, the tinted circles round the result list's ticks, pill-shaped tags (4 px now), a drop shadow under the
  sheets and the completion card, the dial's knob shading. Kept, as the picture and not the card: the scrim that keeps words legible over a
  photograph, the engines' dark stage, the flame and spark.
- New `course-task-ux/scripts/test_no_slop.py` (7 checks, with a probe that proves each fires): fails on a `border-left` / `border-inline-start` over
  1 px, an inset box-shadow that is a bar from one edge, a `::before` / `::after` bar down the left of a card, an emoji in `content:`, a blur of 12 px
  or more, a gradient on anything not in its short allow list - over every stylesheet and every engine's `<style>`. `review_sheets.mjs stripes()` is the
  same rule on a built page.
- IT M01 rebuilt before and after (a copy: `C:\rvt\tasks-figures\`, never the original). Before: `C:\rvt\tf-base-out2\sheet_07.png` (check m01 and m02
  answered wrong; the owner's example is m02) and `sheet_02.png` (q01). After: `C:\rvt\tf-out11\sheet_07.png`, `sheet_02.png`. 24 screens, no finding.
- Not done: the brandbook look as such (Raleway is the course font already; no re-set of type or palette), the lettered badges, the white / Navy
  alternation, the picture-in-picture 3D stages' own art.

Third pass (parent's last round):
- **Letters:** the A B C D in front of a choice is a plain bold letter (no circle, no fill, in any state); a choose-all box is a hairline navy square
  that takes a tick. What was chosen is the whole choice - navy outline, pale fill, "● Chosen" after it - and after Check "✓ Right" / "✕ Not right".
  `review_sheets.mjs` names a letter that is a filled disc (`words()`).
- **One surface to a page:** every question's screen and the result are white (`task_pages.py theme_of`); the alternating white / Navy is gone. A
  build sheet may still ask `"theme": "navy"` for a screen whose photograph needs the dark. The Navy rules in `gb_task_look.css` stay for that case
  and for the interactive engines; the tests that asserted alternation now assert one surface, and the Navy page-follows-screen check runs on a page
  that asks for Navy.
- **The base:** `test_task_engine.py` fails the same four checks on 6044c85 (scratch worktree, removed) and on ec982bc: three "photograph has no
  `shows` in its _photo_meta.json" (m02, m03, m05 fixtures) and one slide-strip contrast (`compose FAIL WEAK n=1`). Not from this branch, not fixed
  here (a photo-meta rule against the fixtures, and a deck audit - other files).
- **Brandbook read once, palette and type checked:** Navy `#0A2463`, Steel `#415C8F`, Light Grey `#E7EBF0`, Pitch Black `#011111` (the ink) are the tokens;
  the look file uses Novikontas Blue `#53A7DB`. Raleway is the page font (Bold titles, Medium text, SemiBold subheads): two 400 weights raised to 500.
  The one primary button is Navy with white words and no other border: the Next bar was Blue with Navy words, now Navy (Blue stays for a Navy screen).
  **Mismatch outside these files:** `course-module-ui/templates/gb_tokens.css` has `--blue: #2EB6F8`, not the brand `#53A7DB`; `gb_answer.css` and
  `gb_task.css` still read `var(--blue)` for focus rings and the hot-spot selection, so those are the wrong blue until the token is changed (it
  is shared with the slides: the css-layers session's file). The right / wrong / amber signal colours (`#12805A`, `#B4453A`, the amber) are not in the
  brandbook and are kept: a correct-or-not mark needs them, each with a glyph and a word.

Still there, to decide: the dashed outlines of drop zones; the dark Navy screens are still built when asked for.

`review_sheets.mjs` now fails a page with a stripe (`stripes()`: a left border of 3 px or more wider than or another colour than the other
sides, or an inset shadow that is a bar from the left edge - on any visible element, as asked and after each answer) and a choice or card
marked right / wrong / moved with no glyph and word after it (`words()`).

## Task kinds that look alike to a trainee

`media-and-tasks.json` lists 34 mechanics in seven families (locate 8, operate 6, investigate 5, choose 4, decide 4, arrange 4, build 2). The
IT M01 set uses eleven of them (match, label_diagram, scenario, critique, categorise twice, spot_the_hazard, hotspot, choose_and_justify, timeline,
spot_the_error, build_the_plan). What the trainee sees is fewer: one frame (the progress bar, a bold stem, cards, one Check bar at the foot),
one card grammar (white rounded card, letter badge, the same tap then Check), and white and Navy alternating.
- **Tap one thing, then Check - one experience:** single_choice, multi_select, true_false (flick), cloze, hotspot, read_instrument,
  spot_the_hazard, find_the_fault, compare. Seven of them differ only in what is tapped.
- **Move cards into places, then Check - one experience:** match, order, categorise, timeline, build_the_plan, label_diagram, fill_matrix.
  Same grab-dots chip, same dashed place, same "Moved" result; a trainee cannot tell a sort from a match from an order except by the heading.
- **Pick an option card per step - one experience:** scenario, choose_and_justify, predict, the steps of take_apart and explore.
- Every page is the same length of answer (one tap or a few drags) and the same size of text, so a set of six reads as six of the same.

What would make them feel different (not done here; each a follow-up for the task engine):
1. **A different object for each family, not a card.** Order as a numbered vertical ladder with the cards snapping to rungs; sort as columns with
   column heads and a pile; match as two facing columns with a drawn line; the table to fill as a real table; spot-the-error on the document itself
   (a log extract, a form, an email) rather than a list of lines.
2. **A different gesture.** Dial or slider (set_value, calculate), swipe (true_false), press-and-hold, draw a line between two things, pinch to look
   closer at a photograph, tap a place in sequence (a walk-round) - not every answer a tap.
3. **The real artefact as the task.** The noon report, the checklist, the permit, the chart extract as the page itself, photographed or set in the
   document's own typography, with the question marked on it. At present the stem is a sentence and the artefact is a picture beside it.
4. **Feedback per kind.** A match shows the line corrected, an order shows the ladder re-ranked, a hotspot zooms to the right place - today every
   kind ends in the same coloured card and a sentence.
5. **A visible rhythm in the set.** Part A short and quick, Part B one long task that takes the page (a full-screen photograph, a document, a 3D
   scene), a closing task of another family; today the set is six equal screens. Vary the screen's structure (picture left / right / full,
   one column / two), not only its ground colour.
6. **Time and consequence.** A step that opens only after the one before (scenario with a consequence screen between), a clock on a drill, a
   reading that changes - the interactive types do this; the plain mechanics never.
7. **Fewer forms, more different.** Choosing the mechanic by the page's rotation (task_pages.py alternates grounds) leaves two of one family beside
   each other; the order of mechanics in a set could be chosen so no two neighbours share a family.

## Simulator tasks: what exists, what is missing

Exists: the coverage lane (`coverage/SIMULATORS.md`, `sim_coverage.py needed | init | check`): which simulators a course trains on, SIM_MAP.md from
the manuals, SIM_COVERAGE.json (one verdict per syllabus item: COVERED / PARTLY / GAP / NOT-SIM), proposed tasks for the gaps, and each gap task
drafted as a paper exercise - a Trainee card and an Instructor sheet (`novikontas-practical-exercises`, .docx, "may be on paper - grading on the
instructor's tablet comes later"). The task standard allows free typing in exactly one place, "a simulator or field reporting task"
(`course-task-ux/references/typed-input.md`, `kbd_escape.js` for the keyboard).

Missing (checked in `media-and-tasks.json`, `task_pages.py`, `gb_answer.js`, `gb_interact.js`): no mechanic for a simulator task at all.
- **Briefing:** no tablet screen that gives the scenario, the start state, the faults the instructor will inject, the safety limits and the time -
  today this is a paragraph on the paper card.
- **Actions on the simulator:** no checklist of the actions to do on the simulator that the trainee ticks as done (or the instructor ticks),
  no step timer, no place to note a reading or an alarm as it comes. The trainee is away from the tablet while the simulator runs.
- **Reporting:** the standard permits a text field, but there is no compiled reporting mechanic: `gb_answer.js` and `task_pages.py` emit no input,
  no structured report form (readings with units, the sequence done, what was found, what was reported to whom), no grading of one.
- **Grading sheet:** nothing grades it. A reporting task cannot be graded by key; it needs the instructor's sheet on the Trainer tablet (criteria, a
  3-level scale, the critical errors that fail it, the instructor's note) and a record sent to the classroom (`gb-task-done` carries answers by key
  only). That is the "comes later" of the paper exercise.
- **Link to the coverage:** a GAP row carries `draft: "<no>"` and nothing builds it into a module; the briefing, the actions and the report would
  be the same exercise as data (`SIM_COVERAGE.json` -> a task page + an instructor sheet), so a gap is closed by a build, not by a document.
Out of this change's scope (a new mechanic across `task_pages.py`, `gb_answer.js`, the Trainer app and the classroom's message format); a follow-up
session: "simulator exercise: briefing screen, action checklist with timer, structured report, instructor grading sheet on the Trainer tablet".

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

`test_review_sheets.py` 29/0 (11 new: dark-on-dark and small feedback, a choice under the Check bar at both sizes, a tap area under 44 px,
a left stripe, colour-only marks, a debrief page with no reason after a wrong answer, the right answer unmarked, and the debrief page not asked
for it; its fixtures now carry a brief reason); `test_n2d.py` 143 ok / ALL PASS (new: `agree` cases, the deck hook for
a slide in parts); `test_n2d_compile.py` 18 ok / ALL PASS (4 new: built-slide agreement); `test_compile_module.py` 633/0;
`test_interact_types.py` 37/0; `test_check_task_pages.py` 15/0; `test_task_engine.py` 250/4 (two of its checks now say a moved card and a
filled gap have an amber edge and no stripe, where they said "amber bar on the left") - the same four fail on the base commit ec982bc (run there): three
are "the photograph has no `shows` in its _photo_meta.json" (m02, m03, m05 fixtures) and one is the compose contrast audit of a slide strip;
`test_no_slop.py` 7/0 (new).

## Left

- s09 is a photograph slide (`photos` per line), not an n2d figure: nothing here checks that a photo shows what its line names.
- a03's stop 3 "looks the same as stop 2": the steps differ in the spec; whether the path draws the second branch visibly was not looked at.
- s14 and s09 spec-level findings of the walk review were of an earlier figure; the current specs agree with their lines.
