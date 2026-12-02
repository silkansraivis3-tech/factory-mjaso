---
name: course-factory
description: >
  Use for a WHOLE accredited course on the NOVIKONTAS tablets - building one from an approved
  programme, upgrading (retrofitting) one that exists, or fixing modules already built. Trigger on
  "make a new course", "build course X like GAS BASIC", "add a course to the tablets", "how many
  hours does this module get", "is this 1:1 with the programme", "redesign / upgrade / modernise this
  existing module", "make these modules presentable", "make this module more visual and
  interactive", "fix this in all modules", "text bigger everywhere" - also in Latvian or Russian, with
  no skill or folder named. Owns mode selection, the hours law, ILO immutability, content-lock /
  delivery-freedom, COURSE_LANGUAGE and adding a course to both terminals. NOT screen craft
  (course-module-ux), the look (course-module-ui), what visual teaches a concept (course-visuals),
  trainee task screens (course-task-ux), pptx or Word material (novikontas-* skills), or what a
  course teaches.
---

# Course factory - an accredited programme becomes two tablets

**The acceptance test.** Someone who has never seen the course opens the instructor terminal, picks the module, presses
**Start** and **Next** to the end - and a real accredited class is taught, in the programme's minutes, with the trainees'
tablets carrying every task the screens announce.

**The laws** are `docs/FACTORY_LAWS.md` in the factory repository: eight hard gates and a few principles. Only a gate
stops a script or a build; everything else is a note. Read it before bending anything.

## Talking to the operator

The operator knows the sea and the course, not computers. Every message at a stop, in their language: **Done** (what was
done, what it means for the course) - **Check now** (what to open, the full path) - **Next** (what happens next, what the
factory needs from them). Everyday words; a question is a choice with options in one pop-up; a problem says what, where,
how to see it and what to do. `scripts/check_plain_language.py` checks a report.

The operator's request on course material wins, inside the gates: do it, and record a stated fact as theirs. A design
wish that breaks a factory rule: name the rule and the risk once, then do it their way and record it
(`design_choices.py add`).

## Mode first, then one lane

| Mode | Asked to | Read |
|---|---|---|
| **plan** | turn a programme into modules with hours that add up | `hours/GUIDE.md` |
| **retrofit** | upgrade or redesign material that already exists | `retrofit/GUIDE.md` |
| **edit** | make the content or structure change the operator named | `retrofit/knowledge/routing.json` |
| **fix** | correct built modules, one or all; a rebuild | `fix/GUIDE.md` |
| **restyle** | one narrow cosmetic change | `retrofit/knowledge/routing.json` |
| **build** | build a whole course, one agent per module | `orchestration/GUIDE.md` |
| **ship** | put an approved course onto the terminals | `tablet/GUIDE.md`, `course-tablet-publisher` |
| **audit** | check a course against the programme and the terminals | `coverage/GUIDE.md` |

Outside this skill: screens `course-module-ux`, the look `course-module-ui`, visuals and assets `course-visuals`, task
screens `course-task-ux`, publishing `course-tablet-publisher`; the knowledge base only through `kb/scripts/kb_tool.py`.

## The course remembers

`scripts/course_memory.py`, kept in `course\working_claude\`. Every session starts with `COURSE_STATE.md` (a new course:
`course_memory.py start`), then `STANDARDS.md`, the last rows of `FEEDBACK_LOG.md` and `design_choices.py list` - never
re-ask what they hold. At every stop update it; every correction goes into `FEEDBACK_LOG.md` in the operator's words.

## The six stages

**1. Intake and knowledge base.** The operator gives a folder. `scripts/workspace.py <folder>` names `course\` beside it
(the master folder stays read only). Find the programme, the IMO model course and the old course (`old_course.py
inventory`, read whole). The knowledge base is built unasked the moment the course starts: `kb/scripts/kb_tool.py build
<folder> --course <course>` (`kb/GUIDE.md`); sort the sources (`kb_tool.py sources`). The course library:
`course-visuals/scripts/subject_library.py ensure ...`. Ask what is missing once, in one pop-up (`knowledge/intake.json`);
record it in `working_claude\intake.json`. No knowledge base, no script.

**2. Outcomes.** One page the operator approves: modules one per programme topic with minutes adding up, Main ILOs
verbatim, Sub-ILOs, the activities and tasks per module, the ILO map (`working_claude\ilo_map.json`), the knowledge-base
decision. `make_architecture_page.py --course <course> --check`, then without `--check`, then `--approve --by "<name>"`.
The experts see the pedagogy first: Bloom now and proposed per outcome, one at a time (`pedagogy_review.py next` /
`propose` / `task`, `bloom/GUIDE.md`); they answer in the editor (`course_portal.py push --pedagogy`, `pull`). Simulators
where the course has them (`coverage/scripts/sim_coverage.py needed`). Project work only where the course has it
(`project_work.py init`). In the same pop-up as "next": build with agents or module by module, and the picture budget -
recorded in `intake.json`, never asked again. No module before its map (`course_gate.py`).

**3. Script.** One writer per module reads `script/GUIDE.md` - the writer card - and nothing else of the factory, and
writes `working_claude/script/MNN.json` from its skeleton (`module_skeleton.py make`). Then the `fact-checker` and
`task-readiness` agents read it; `content_script.py check` until no gate fails; `render` once for the operator; corrections
through `propose` / `apply` (`script/OPERATOR.md`); `approve --by <name>` is the operator's own act.

**4. Build.** `compile/scripts/build_module.py <course> --module N` builds the deck and task pages from the approved
script and runs the checks; a module is built only when it prints PASS (`compile/GUIDE.md`; a workflow's builder reads
`compile/BUILDER_CARD.md` only). Pictures: Phase A places a placeholder of each slot's shape; Phase B fills them from the
photo catalogue and `MNN_VISUAL_NEEDS.md`. A placeholder never ships.

**5. Review.** The fact check against the knowledge base; the cold trainee; the visual review of every rendered slide and
task page; the scorecard (`scripts/gold_standard.py score <course>`, notes in plain words).

**6. Package and publish.** `compile_course.py`, `course_overview.py`, `check_course_package.py` (the LND package);
`course_portal.py upload --course <course>` is the last step of a build; `scripts/finished_course.py <course> --name
"<Course name>"` copies the finished course into the Course Libraries after every release or fix.

## Auto build - after the expert's Ready

`course_portal.py watch --once` (`NOVIKONTAS_AUTO_BUILD=1`) builds the course whose Ready queued it; nobody answers. Carry
out every expert note and write its `done`; pass every stop with `--by "<expert> (Ready in editor)"`; a question goes to
`working_claude/OPEN_EXPERT_QUESTIONS.md` with the choice made. No paid pictures: free sources first, then Nano Banana in
the Gemini app if a signed-in browser is there; an unfilled space keeps its brief. Never push to git or write outside the
course folder. End with `AUTO BUILD DONE`, `AUTO BUILD DONE - PICTURES PENDING: <n>` or `AUTO BUILD STOPPED: <why>`.

## Done

`build_module.py` printed PASS for every module; `gold_standard.py score` reported; `templates/factory-notes.md` written
into the course folder (what was made, every honesty marker with its source, what moved to the handout, feedback on this
skill). After a change to the factory itself, `scripts/factory_trial.py run` builds the trial modules and compares them
with the last trial.
