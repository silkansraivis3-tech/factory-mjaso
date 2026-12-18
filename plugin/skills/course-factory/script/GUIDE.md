# Writer card - one module's content script (Stage 3)

You write one module's script: every word the class sees and hears, every task the trainees answer. Code builds the
deck and the task pages from it; the operator approves it before anything is built. This card is all you read besides
the course's own material. The choices - layouts, visuals, task kinds, how a topic is taught - are yours.

## What good looks like

- **A slide is a picture with a few words.** The picture teaches; the words on screen name what to look at - a title
  and a few short lines, aim at about 35 words. The full explanation is the instructor's, in the notes.
- **The notes are the lesson.** Every slide's `"notes"` holds what the instructor says, in labelled lines:
  `Say:` the full explanation in full sentences, `Ask:` the question to the room, `Show:` what to point at. As long as the
  teaching needs. The notes count as taught: a task may test what a slide's notes or a worked example taught.
- **One idea a slide, said once.** Each teaching slide carries one real idea of its Sub-ILO. Never follow a slide with
  a question about what it just said: that is the same slide twice. The active work applies or combines what several
  slides taught.
- **Variety.** Neighbouring slides look different: a photograph, then a worked example, then a comparison, then a
  scenario. Neighbouring questions are answered differently: tap a place, order steps, set a value, judge a case.
- **Trainees do, not watch.** Aim at two-thirds of the module's minutes where every trainee commits to an output. That
  time is in a few strong cases and activities (10-20 minutes each, a debrief in it), not in a question after every
  slide. An outcome that asks Apply or higher is practised on a real case, not only shown.
- **Real things.** Real photographs of real equipment, real documents with real errors, the module's running case (the
  group's ship, project, company) rather than a new example each time.
- **Nothing invented.** Every fact - a value, a limit, a step, a name - comes from the course's knowledge base or the
  operator's stated facts, and you can say which passage. A gap is said in the notes, never filled from memory.

## Before writing

```
python scripts/course_gate.py <course> --module N            open, or what has to happen first
python scripts/ilo_map.py show <course> --module N           topic, Main ILO verbatim, Sub-ILOs, model-course items
python scripts/module_skeleton.py make <course> --module N   writes working_claude/script/MNN.json, every word field empty
python kb/scripts/kb_tool.py search <kb> "<words>" --course <course>   the knowledge base, several phrasings
```

Search in the order `kb/GUIDE.md` sets: **the online Knowledge Base first** (the "Knowledge Base" connector:
`search_knowledge` in English, open each hit with `read_document_node`, save what you read with `kb_tool.py online
save`), then the course's own knowledge base (`kb_tool.py search`, which reads the saved passages first and stops when
one answers), the course libraries, the web. Not connected or offline: say so in one line and go on with steps 2-4.

Also read the module's rows in `working_claude/pedagogy_review.json` (the level each Sub-ILO is taught and checked at, the
task decided for it, the experts' notes) and, in a rebuild, `architecture.json` → `from_old_course` and the old slides it
names: keep the old order and what each old slide explained, lift the delivery around it. Where a course library exists,
`course-visuals/scripts/subject_library.py find "<subject>" --course "<course>"` gives cited facts and photos; a row
marked CONFLICT is not settled - name it in the notes, never pick a value. Never open a whole `document.md`.

Module 1 is written, built and looked at (the visual review) before the other modules are written; every later writer
reads `working_claude/SEEN_IN_EARLIER_MODULES.md` first. Ten modules written side by side before any look repeat the
same faults in every one.

## The skeleton

The skeleton holds the module's structure: blocks of Sub-ILOs, each closed by a self-check; per Sub-ILO one plain slide
for each point its wording names (the content sets the count, never the minutes), with minutes and a picture slot; at
the end of each block one or more cases that apply or combine its points, tagged with the Sub-ILOs they combine and
carrying `"picture_from"` (the slide whose thing the case is about); activity screens in planned formats; task slides
and questions in planned mechanics; the team task; the recap; the module check. Every screen carries `"to_write"`: what
its words are. Write the words in place. You may change a screen's shape, its mechanic (another of the same family is
the safe move, any other is fine when the content asks for it), add a slide for a real idea the wording hides (take its
minutes from a slide of the same Sub-ILO), or split one. Never add an active slide that asks what the slide before it
just said. Keep the ids, the `sub_ilo` tags, the order of blocks and the minutes' sum.

## The script

`working_claude/script/MNN.json`, the lesson in teaching order. Instructor tablet: `slide`, `task-slide`, `activity`.
Trainee tablet: `self-check`, `module-check`, `final` questions, each with `"set"` (SC1, SC2 ..., MC, FA), straight after
the task slide that opens it.

```json
{"module": 1, "title": "...", "course_language": "English", "operator_language": "en", "status": "draft",
 "sources": ["IGF Code 2016 (MSC.391(95)): 6.7.1, 15.8.2"],
 "operator_facts": [{"fact": "...", "where": "s03", "said": "2026-12-01"}],
 "screens": [
  {"id": "s01", "kind": "slide", "sub_ilo": "1.a", "layout": "steps", "side": "right", "title": "...", "text": "line one\nline two",
   "visual_kind": "photo", "visual": "what it shows and why", "picture": {"kind": "photo", "aspect": "4:3", "shows": "..."},
   "notes": "Say: ...\nAsk: ...\nShow: ...", "src": ["IGF_Code_2016.pdf p.112"], "minutes": 4},
  {"id": "t01", "kind": "task-slide", "opens": "SC1", "title": "Self-check 1 - ...", "text": "what the task is about",
   "notes": "...", "minutes": 4},
  {"id": "q01", "kind": "self-check", "set": "SC1", "sub_ilo": "1.a", "mechanic": "single_choice",
   "question": "...", "options": ["...", "...", "..."], "correct": "A", "feedback": "...", "brief": "...",
   "wrong": {"B": {"why": "the mistake behind it", "feedback": "why it is wrong, never the right answer"}}}]}
```

- `text` is the exact words on screen, one line a line. `title`, `text`, questions, answers and feedback are in the
  course language (English); the notes follow the operator.
- **Quote as you write.** Copy the source's own words into a line where you can, and record each fact's quote as you
  write it: `"quotes": {"<the line, as written>": "<the source sentence, copied word for word>"}` on its screen (a
  slide's line or point, a reveal, a question's answer or feedback). A quote the knowledge base holds word for word,
  with the line's numbers and at least half its words, proves the line - the fact-checker never has to judge it. A quote
  no passage holds proves nothing: the line goes to the fact-checker.
- `"src"` on a slide: the passages its facts come from, as the search printed them (file and page; an online one as
  `KB: <document> (<edition>) p.<page> node <node id>`). The module's
  `"sources"` lists every document with its edition and sections. An operator-stated fact goes in `operator_facts`.
  A value made up for a teaching case (a reading on a sample record, a planted error) goes in `"case_data"`:
  `[{"value": "131 %", "where": "s16", "what": "the course's sample protection test record"}]` - never a rule or a limit.
- A task is never on a slide. A `task-slide` only says a task starts and what it is about; `"opens"` names the set; its
  minutes are the task's time.
- A course taught at two levels from one deck: `"layer": "operational"` or `"management"` on each slide, task slide and
  activity. A topic's operational slides come first; its management slides follow and build ON them - the decision,
  the responsibility, the survey or the record on what the operational slides taught - and never teach an operational
  point again (the skeleton leaves out a management point its operational slides already teach, and its `"to_write"`
  names the slides it builds on). The management layer is marked on its slides (`data-layer`, the kicker), so the
  operational cohort's version is the same deck with that layer left out; a case on both layers is `"management"`.

### Slides that work

- **Picture-led:** the real thing fills the slide - a photo of the brake, the cable gland, the panel - and the words
  name what to look at.
- **Compare:** 2-4 real things side by side (`compare`, `"tiles"`), a name and one line under each - what differs is
  the lesson.
- **Worked example as a drawn figure:** the steps drawn (`n2d` steps or a path), lines `what you do | what you get`,
  the room's own turn with one step left out.
- **Spot it on the photo:** the question is on the photo - what is wrong, missing or next here - and the reveal marks
  it on the same photo.
- **A number with its picture:** one value to remember, very large, beside the thing it belongs to (`number`).
- **A task slide** says what the trainees do, with the roles, the safety line, what makes it fail and what they hand
  in - never only the steps.

A case (`"choices"`) is a judgement an officer really makes: 3-4 options, each a plausible mistake a competent person
could make, about the same length, none a joke and none the "obviously safe" one. A reveal is 2-4 short labelled
lines (`Cause - ...`, `Action - ...`), never a paragraph. Never ask the room to "write your list" with a paragraph as
the answer: turn it into choosing, ordering or tapping the place on a picture.

### Layouts - pick the one the information has

Every slide names one of the twelve approved layouts with `"layout"`, and may set what it takes: `"side"` (`left` |
`right`, where the picture stands), `"share"` (`third` | `half` | `most`, the picture's share), `"tone"` (`light` |
`dark`). Any other name or value is refused. Neighbouring slides take different layouts - or at least another side or
tone - and no one layout is on more than a third of the module's teaching slides.

| Layout | It shows | It needs | Settings | Items | Words |
|---|---|---|---|---|---|
| `photo-full` | the photograph is the slide; title and a line on a block in a corner | a photo 1.3 wide or wider | side, tone | 1-3 | 28 |
| `section` | opens the module or a part: its photo on half, or the whole ground (`most`) | a photo | side, share, tone | 1-2 | 35 |
| `pins` | numbered pins on a photo, their names beside it, one per Next | a photo and `"spots"` | side, share, tone | 2-5 | 55 |
| `figure-stage` | one drawing or 3D scene fills the slide, its numbered names under it | a drawing or 3D scene | tone | 2-5 | 30 |
| `steps` | a photo or drawing beside its numbered steps or points | a picture | side, share, tone | 2-5 | 60 |
| `compare` | two or three pictures side by side, a name and a line under each | `"tiles"` (2-3 photos) | tone | 2-3 | 45 |
| `number` | one value to remember, very large, its picture beside it | a number with its unit in the first line | side, share, tone | 1-2 | 25 |
| `table` | a short table (`a \| b \| c` lines) beside its picture | table lines | side, share, tone | 2-5 | 70 |
| `case` | a claim to vote on, or a question with choices, beside its picture; the answer on the last Next | `"claim"`, `"choices"`, or `"ask"` + `"reveal"` | side, share, tone | 2-4 | 60 |
| `band` | a panoramic photo across the slide, the stages of a sequence under it | a wide photo | tone | 3-5 | 36 |
| `task` | a task: its code, what to do, how long, the photo of the place or the tablet | a task slide or room activity | side, share, tone | 1-5 | 60 |
| `recap` | what to take away, numbered across the slide | `"recap": true` | tone | 3-6 | 70 |

**A slide opens whole - one click, not one a line.** A slide's words (a list, a table, steps, compare tiles, a number, a
task) all show at once: one stop. The deck adds a stop only where something is revealed or a drawing teaches in order:

- a question and its answer: the `"ask"` shows with the words, then one Next shows the `"reveal"` (a `case`'s choices, then
  its answer);
- a drawing that lights its parts in order: a `pins` photo (one pin and its line per Next), or a figure whose steps name
  lines (`"line"`) beside an `"ask"` - at most 4 lines walk one stop each;
- a slide never needs more than about 5 Nexts.

Do not write a slide so that each point waits for its own Next. A genuine build-up (a sequence the room must see grow,
one item at a time) is the rare case: set `"build": true` on the slide in the build sheet, and keep it to 5 lines or fewer.

**A drawing that says it all is shown alone.** When a slide's 2D figure says each line in full - the line's term on one
of its parts and the line's point in that part's own words - the lines are not printed under it as well: the slide shows
the drawing alone, large, and the lines are the instructor's, in the notes, word for word (`compile/scripts/figure_said.py`
says when a line counts as said). Write such a slide so the figure carries the whole point (the term on the part, its
meaning in the short words under it, at most 3 a name); keep the line in `text` as it is - it is still the approved line.
A figure that names the parts and leaves their points to the lines keeps every line on screen.

The fields a layout reads:

- **Points.** Where `text` is the full sentence, put the screen words in `"points"` (2-6 short points); the screen shows
  the points, the instructor has the text.
- **Steps.** Lines numbered `1 ...`, `2 ...`; a calculation as lines `what you do | what you get`.
- **Case.** A wrong belief: `"claim"`, `"claim_is": "false"`, lines say why. What to do when something happens:
  `"active": "scenario"`, the situation as lines, `"ask"`, `"choices"` (2-4), `"why"` (one each), `"right"`. A guess or a
  worked example: `"active": "predict-then-reveal"`, `"explain-then-reveal"` or `"worked-example"`, `"ask"`, `"reveal"`.
- **Pins.** `"ask": "Name each number."`, the part names as lines, `"spots"` where each is on the photo.
- **Table.** 3-8 lines `value | what it means`, or `a | b | c` rows.
- **Drill** before the module check: `"drill"`: `quick-fire` (lines `prompt | answer`), `say-it` or `find-it`;
  `"seconds"`.
- **Explore.** `"active": "explore"` when the trainees work a model or diagram; the notes say what they do.

A slide marked `"active"` is one where the trainees do something, and its notes say what. It applies or combines what
the slides before it taught to a new situation and has a picture: its own, or the one on the slide `"picture_from"`
names - never `"visual_kind": "none"`. The recap is the slide just
before the module check's task slide: `"recap": true`, 3-6 points `Short title - one sentence`, the module's main points
in the words its slides used. `"before"` on a self-check's task slide: 2-4 things to check.

### Pictures

Every slide but the recap has a picture slot: `"picture": {"kind": "photo|figure|3d|none", "aspect": "4:3", "shows":
"what it must show"}` and `"visual_kind"` (`photo`, `annotated_photo`, `photo_to_take`, `technical_drawing`,
`schematic`, `cutaway`, `chart`, `comparison`, `step_animation`, `flow_animation`, `process_animation`,
`interactive_diagram`, `model_3d`, `video_real`, `ai_illustration`, or `none` where the words read on their own).

- **A camera first.** The order for every slot: a real photo from the web (any licence, credited in the full-screen
  view) - the course's own, the knowledge base, the old course and the libraries first; then a generated picture (a
  person checks it); then a 2D / 3D figure; only then a photo to take at Novikontas. One photo shows one thing; several
  of a sort go in `"items"`. A photo still to take is `photo_to_take` and goes on the photos-to-take list - never a stop.
- **A drawing for what a camera cannot show:** a flow, an inside, a state, a cause, an order, numbers. Code builds it
  from words and data you write in its starter - never x/y or sizes:
  - `sNN.n2d.json` (`course-visuals/n2d/SPEC.md`) for every 2D drawing, a ship's plant included: forms path, zones,
    steps, options, amounts, layers, timeline, cycle, tree, matrix, gantt, chart, screen (a real screenshot with
    callouts), map (where each part sits on the ship, its real photo or the photo still to take beside it); scenes
    `pump_line`, `fuel_gas`, `crossing`. A line of plant parts (tank, pump, cooler, valve, engine) is a path, a loop
    that comes round (a cooling circuit) a cycle, a curve measured over time a chart. Code picks the form from the
    slide's words.
  - `sNN.kit3d.json` (`kit3d/SPEC.md`) only when the reason is spatial - where it is, what is inside, what a wall stops.
    At least one per module where the subject allows.
  - Never a new `sNN.kit.json`: the older figure kit only renders courses built with it, and the build refuses a new one.
- **A figure teaches a change, not a list of names.** Each step makes something happen - gas moves, a valve shuts, an
  alarm sounds when a value crosses its limit, what stops when a part fails. A figure whose steps only light names is a
  list: make it a path or scene with go / fail / flow / esd, or drop it. Steps walk the figure in reading order with the
  slide's lines (step k names line k); motion only where a change is learned.
- **The right photo, said in one line.** Write `"shows"` as the exact thing on a ship ("butterfly valve with a pneumatic
  actuator, engine room"), not its family ("valve"), and search with those words. Before a photo goes on a slide, say in
  one line what it really shows; if that line does not match the slide's title, it is the wrong photo - a ball valve for
  a butterfly valve, shore gear for ship gear, a museum panel for a working one. A blurry or upscaled screenshot is worse
  than a clean drawing of the same thing; a row of icons is never a stand-in for a machine or a meter.
- **Things are pictures, never named boxes.** Labels sit on the part; real proportions (a valve small, a tank big).
  Words on a figure are short - a name 3 words at most, a tag 4; the rest goes in the notes.
- **You never choose colours.** No hex in a spec: amber is "now", green good, red a hazard (one red); the engines take
  every colour from the brand tokens. A spec over a form's limits is refused with the reason - change the words, never
  shrink them.
- `ai_illustration` is a generated picture, for anything no web photo gives - a scene or equipment; a person checks it
  before the module is signed.

### Activities

The activities' minutes add up to the programme's practical time for the module, no more and no fewer; more hands-on work goes in the theory time as a demonstration or a worked example (a slide marked active).

An `activity` screen is a practical in class: `"format"` (from the plan - a case dilemma, scenario-run with `"events"`,
demonstration, planted-defect, closed-loop, challenge-response, ...), `"roles"`, `"safety"`, `"observe"`, `"minutes"`, and
`"debrief": {"questions": ["...", "..."], "minutes": 10}` - 2-4 questions inside the activity's minutes. Vary the formats
across the module; a team outcome is trained in a team format, a hands-on one at the equipment. A simulator activity
adds `"simulator"` (the code in `coverage/knowledge/simulators.json`), `"scenario"`, `"start"`, `"goal"`,
`"run_minutes"`, `"steps"`, `"report"` fields and `"criteria"` (the full block: `compile/scripts/sim_tasks.py`).
**Real equipment.** A module that teaches an instrument or a piece of equipment (a multimeter, an insulation tester, an
oscilloscope, a gas detector ...) has at least one activity where the trainee uses the real one and records what it shows.
The activity names `"instrument"` (the real tool), `"equipment"` (the rig, a string or a list), `"setup"` (what the
instructor prepares: faults to plant, the start state) and `"record"`: the readings the trainee writes on the tablet, each
`{"id", "ask", "kind": "number" | "choice" | "multi" | "time" | "text", "unit", "min" / "max" or "limit"}`. A number carries
its unit and its limit or expected range from the course's sources ("limit": ">= 1 MOhm"); a reading outside it is flagged on
the tablet and its verdict and reason are asked. A verdict is a `"choice"` (Accept / Reject). `"steps"` may carry what the
instructor watches (`{"do", "watch"}`); `"criteria"` with `"critical": true` decide pass or fail, observed by the instructor
on the tablet. Add `"mistakes"` (the common ones) and, where it applies, `"supervision"`. The tablet builds the trainee's
bench sheet from this and the instructor's printable sheet beside `MNN_PLAN.html`; a field the script lacks is an empty
line on the instructor's sheet. The trainee's readings are their own, never graded against a key. A tablet self-check
never stands in for the hands-on time: the activities' minutes stay the programme's practical time. An activity with no
`"record"` still gets a plain sheet from its `"report"`, but a module that teaches an instrument and has none with `"record"`
is flagged (`a_no_real_equipment`).

A critical item (`"critical": true`) may carry `"short"`, its 2-5 word name on the task slide ("Own lock fitted"); without
it the slide shows the item's first words - the slide holds about 70 words, the task page the full criteria.

### Questions

`"mechanic"` is how the trainee answers; `knowledge/media-and-tasks.json` → `mechanics` gives each one's `"answer"`
format. By family:

| Family | Mechanics |
|---|---|
| choose | single_choice, multi_select, cloze, true_false |
| decide | choose_and_justify, scenario, compare, predict |
| arrange | order, match, categorise, timeline |
| locate | hotspot, label_diagram, spot_the_hazard, where_it_sits, inspect_round, take_apart, deck_round, dress_for_job, lay_out |
| operate | read_instrument, set_value, panel_operate, calculate, line_up, test_atmosphere |
| investigate | find_the_fault, spot_the_error, critique, explore, investigate |
| build | build_the_plan, fill_matrix |

- `single_choice`, `multi_select` (`"correct": "A, C"`) and `read_instrument` use `options` + `correct`; the rest use
  `"answer"`. Mechanics on a picture name it in `visual_kind` and `visual` - on a real photograph wherever the thing is
  real.
- Every question carries `"sub_ilo"`. Aim it at its Sub-ILO's level (`pedagogy_review.json`); write `"bloom"` and
  `"bloom_why"` only when it is above its mechanic's usual level. A bare ask reaches its mechanic's usual level; a case
  to work from (15 words or more) reaches higher; a case on a real photo, video or 3D scene higher still.
- Every wrong choice says why it is wrong (`"wrong"`), never which answer is right; `"brief"` is the line a wrong
  placement gets. Three or four options, each a real mistake; the right one no longer than the others; never "all / none
  of the above". One ask per question; NOT in capitals; a calculation states unit and rounding (`"unit"`, `"rounding"`).
- **How to write options nobody can guess.** Write the wrong options first, each from a mistake a real trainee makes
  (the module's debrief wrong ideas, the knowledge base's common faults), then write the right one in the same style.
  All options the same length and detail; never only one technical, safe or complete one. A wrong option is what a tired
  or half-trained engineer would pick - never a joke and never plainly unsafe. Not this: "A: Isolate, prove dead with a
  tested detector, lock and tag" against "B: Just switch it off". This: four steps of the same length, three of them each
  missing one real step. Reading only the options, a trainee who did not attend should not find the answer.
- **How to ask after a slide.** Ask the trainee to use what was taught on a new case - another machine, another number,
  another symptom - never the slide's own example or numbers again. The stem gives the situation, not the answer: no
  word in it that only the right option repeats, no table on the screen that already holds the answer. A compare table
  never has one column all good and the others all bad.
- A self-check: Part A quick questions on what was just taught (at least one on an earlier block), then Part B, one
  harder task the trainee works out alone. From Module 2 on, every set re-asks an earlier module: `"from_module": 1`.
- A team task where a Sub-ILO is Apply or higher: a task slide with
  `"team": {"size": "3", "roles": ["Leader", "Recorder", "Checker"], "scope": "team"}` opening its own set (TT1).
- Groups of trainees checked differently (`"groups": {"T": "Ship technicians", "N": "Navigators"}` at the top): a
  question with `"group"` is asked of that group only.
- The module check is never graded; a final assessment script (`--module final`) holds a task slide and `final`
  questions, the pass mark 70 %.

## Check, then show

```
python scripts/content_script.py check  <course> --module N     the findings, nothing written; exit 1 while a gate fails
python scripts/content_script.py render <course> --module N     once, for the operator: to_review/MNN_SCRIPT_REVIEW.html + .docx
python scripts/content_script.py preflight <course> --module N  every script rule, the words per slide and the fit check at four sizes: one green/red list
```

Before any hand-over, run `preflight` and hand over only on all green (claims the fact-checker has not judged yet are noted, never red).

You do not need the factory's rules: `check` reads them for you and prints what it finds. A `must fix` line is fixed;
a `note` is a measurement (words on screen, variety, pictures, active time, Bloom reach) - act on it when it makes the
lesson better, leave it when the content says otherwise. Then the `fact-checker` and `task-readiness` agents read the script; what they
find comes back as corrections. Nothing changes after approval except through `content_script.py propose` / `apply`
(`OPERATOR.md`), and approval is the operator's own act.
