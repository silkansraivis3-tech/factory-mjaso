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
- **Variety.** Neighbouring slides look different: a photograph, then a worked example, then a comparison, then a
  scenario. Neighbouring questions are answered differently: tap a place, order steps, set a value, judge a case.
- **Trainees do, not watch.** Aim at two-thirds of the module's minutes where every trainee commits to an output: a
  prediction, a worked example then their own attempt, a scenario, an activity, a task. An outcome that asks Apply or
  higher is practised on a real case, not only shown.
- **Real things.** Real photographs of real equipment, real documents with real errors, the module's running case (the
  group's ship, project, company) rather than a new example each time.
- **Nothing invented.** Every fact - a value, a limit, a step, a name - comes from the course's knowledge base or the
  operator's stated facts, and you can say which passage. A gap is said in the notes, never filled from memory.

## The gates you must meet (everything else is a note)

1. The module's minutes add up to the programme's allocation exactly.
2. Main ILO verbatim; Sub-ILOs as the ILO map holds them.
3. Every fact traced to a knowledge-base passage; `"sources"` not empty.
4. Every Sub-ILO taught (a slide or activity tagged `"sub_ilo"`) and assessed (a question tagged with it); every tested
   answer taught before its task - on a slide, in its notes or in a worked example.
5. The words beside a picture fit the tablet (the check measures it).
6. Every question is gradeable: its answer key in the form its mechanic needs; a calculation names its unit and rounding.
7. Equipment a trainee must recognise is a real photograph or a drawing, never a generated picture.

## Before writing

```
python scripts/course_gate.py <course> --module N            open, or what has to happen first
python scripts/ilo_map.py show <course> --module N           topic, Main ILO verbatim, Sub-ILOs, model-course items
python scripts/module_skeleton.py make <course> --module N   writes working_claude/script/MNN.json, every word field empty
python kb/scripts/kb_tool.py search <kb> "<words>" --course <course>   the knowledge base, several phrasings
```

Also read the module's rows in `working_claude/pedagogy_review.json` (the level each Sub-ILO is taught and checked at, the
task decided for it, the experts' notes) and, in a rebuild, `architecture.json` → `from_old_course` and the old slides it
names: keep the old order and what each old slide explained, lift the delivery around it. Where a course library exists,
`course-visuals/scripts/subject_library.py find "<subject>" --course "<course>"` gives cited facts and photos; a row
marked CONFLICT is not settled - name it in the notes, never pick a value. Never open a whole `document.md`.

## The skeleton

The skeleton holds the module's structure: blocks of Sub-ILOs, each closed by a self-check; per Sub-ILO its slides with
minutes and a picture slot; activity screens in planned formats; task slides and questions in planned mechanics; the
team task; the recap; the module check. Every screen carries `"to_write"`: what its words are. Write the words in
place. You may change a screen's shape, its mechanic (another of the same family is the safe move, any other is fine
when the content asks for it), add a slide (take its minutes from a slide of the same Sub-ILO), or split one. Keep the
ids, the `sub_ilo` tags, the order of blocks and the minutes' sum.

## The script

`working_claude/script/MNN.json`, the lesson in teaching order. Instructor tablet: `slide`, `task-slide`, `activity`.
Trainee tablet: `self-check`, `module-check`, `final` questions, each with `"set"` (SC1, SC2 ..., MC, FA), straight after
the task slide that opens it.

```json
{"module": 1, "title": "...", "course_language": "English", "operator_language": "en", "status": "draft",
 "sources": ["IGF Code 2016 (MSC.391(95)): 6.7.1, 15.8.2"],
 "operator_facts": [{"fact": "...", "where": "s03", "said": "2026-12-01"}],
 "screens": [
  {"id": "s01", "kind": "slide", "sub_ilo": "1.a", "title": "...", "text": "line one\nline two",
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
- `"src"` on a slide: the passages its facts come from, as the search printed them (file and page). The module's
  `"sources"` lists every document with its edition and sections. An operator-stated fact goes in `operator_facts`.
- A task is never on a slide. A `task-slide` only says a task starts and what it is about; `"opens"` names the set; its
  minutes are the task's time.

### Slide shapes - pick the one the information has

| The information | Write | |
|---|---|---|
| a picture to talk over | `text`: 1-4 short lines naming what to see | the default |
| a long explanation | `"points"`: 2-6 short points on screen; `text` keeps the full words for the instructor | short points |
| a calculation or a reading | `"active": "worked-example"`, lines `what you do \| what you get`, `"ask"` the room's turn, `"reveal"` its answer | worked example |
| a common wrong belief | `"claim"` the belief, `"claim_is": "false"`, lines say why | true or false |
| what to do when something happens | `"active": "scenario"`, lines the situation, `"ask"`, `"choices"` (2-4), `"why"` (one each), `"right"` | scenario |
| a guess before the answer | `"active": "predict-then-reveal"` or `"explain-then-reveal"`, `"ask"`, `"reveal"` | predict |
| the trainees work a model or diagram | `"active": "explore"`, the notes say what they do | explore |
| several limits or values | 3-8 lines `value \| what it means` | key numbers |
| two states of one thing | first line `A \| B`, then `what \| in A \| in B` | compare |
| parts taught earlier | `"ask": "Name each number."`, the part names as lines | name the parts |
| before the module check | `"drill"`: `quick-fire` (lines `prompt \| answer`), `say-it` or `find-it`; `"seconds"` | drill |

A slide marked `"active"` is one where the trainees do something, and its notes say what. The recap is the slide just
before the module check's task slide: `"recap": true`, 3-6 points `Short title - one sentence`, the module's main points
in the words its slides used. `"before"` on a self-check's task slide: 2-4 things to check.

### Pictures

Every slide but the recap has a picture slot: `"picture": {"kind": "photo|figure|3d|none", "aspect": "4:3", "shows":
"what it must show"}` and `"visual_kind"` (`photo`, `annotated_photo`, `photo_to_take`, `technical_drawing`,
`schematic`, `cutaway`, `chart`, `comparison`, `step_animation`, `flow_animation`, `process_animation`,
`interactive_diagram`, `model_3d`, `video_real`, `ai_illustration`, or `none` where the words read on their own).

- A real photograph wherever a camera can show it - the course's own first, then the libraries, then free sources. One
  photo shows one thing; several of a sort go in `"items"`. A photo still to take is `photo_to_take` and goes on the
  photos-to-take list - never a stop.
- A drawing for what a camera cannot show: an inside, a flow, a state that changes, a principle. Motion only where the
  idea moves. 3D only where the idea is spatial (a shape, an inside, a layout in space).
- `ai_illustration` sets a scene no photo shows (people at work, an incident) - never equipment a trainee must recognise.

### Activities

An `activity` screen is a practical in class: `"format"` (from the plan - a case dilemma, scenario-run with `"events"`,
demonstration, planted-defect, closed-loop, challenge-response, ...), `"roles"`, `"safety"`, `"observe"`, `"minutes"`, and
`"debrief": {"questions": ["...", "..."], "minutes": 10}` - 2-4 questions inside the activity's minutes. Vary the formats
across the module; a team outcome is trained in a team format, a hands-on one at the equipment. A simulator activity
adds `"simulator"` (the code in `coverage/knowledge/simulators.json`), `"scenario"`, `"start"`, `"goal"`,
`"run_minutes"`, `"steps"`, `"report"` fields and `"criteria"` (the full block: `compile/scripts/sim_tasks.py`).

### Questions

`"mechanic"` is how the trainee answers; `knowledge/media-and-tasks.json` → `mechanics` gives each one's `"answer"`
format. By family:

| Family | Mechanics |
|---|---|
| choose | single_choice, multi_select, cloze, true_false |
| decide | choose_and_justify, scenario, compare, predict |
| arrange | order, match, categorise, timeline |
| locate | hotspot, label_diagram, spot_the_hazard, inspect_round, take_apart, deck_round, dress_for_job, lay_out |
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
```

`check` prints must-fix lines (the gates) and notes. Fix every must-fix. Read the notes - they are measurements (words
on screen, variety, picture share, active time, task families, Bloom reach); act on one when it makes the lesson better,
leave it when the content says otherwise. Then the `fact-checker` and `task-readiness` agents read the script; what they
find comes back as corrections. Nothing changes after approval except through `content_script.py propose` / `apply`
(`OPERATOR.md`), and approval is the operator's own act.
