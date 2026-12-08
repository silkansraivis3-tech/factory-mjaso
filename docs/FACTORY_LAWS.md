# Factory laws

The only must-fix list is the nine gates below. Gate 9 is slide quality, and it stops a script, a build and a review
like any other gate: a slide about a thing with no picture of it, a half-empty slide, a run of slides that say the same
point twice, and a question whose answer is obvious. Everything else the checks measure - layout variety, words on
screen, active time, Bloom reach, task families - is a note: shown on the review page and the scorecard, never a stop. A
reviewer may turn a note into a fix; the writer decides how.

The rules live in one place, `plugin/skills/course-factory/knowledge/rules.json`: about fifteen - one per gate and a few
notes - each owning the finding codes its checks print. A code no rule owns is refused. Every number the checks use
(active share, word aims, question counts) is in one numbers file, `knowledge/theory-rules.json`, which the module plan
reads too, and a share is compared with its limit in whole percent, as printed. The writer never reads the rules, only
the findings.

## The nine gates

| | Gate | Checked by |
|---|---|---|
| 1 | **Programme topics 1:1 and the accredited hours add up.** One module per programme topic, in its order; each module's minutes are exactly its allocation; the final assessment is the last module. Official hours are never changed to fit a schedule. | `hours/scripts/check_hours.py`, `make_architecture_page.py --check` |
| 2 | **Main ILOs verbatim; a Sub-ILO changes only when the expert accepts it.** The factory may propose a clearer verb or another Bloom level for a Sub-ILO (`ilo_elevation.py`), one at a time; the expert accepts or rejects it in editor mode. | `pedagogy_review.py check`, `ilo_map.py` |
| 3 | **Every claim is traced to a passage of the course's knowledge base. No knowledge base, no script.** A gap is said, never filled from memory. A fact the operator states is a source, recorded as theirs. | `course_gate.py`, `kb_coverage.py`, `fact_check.py` + the `fact-checker` agent |
| 4 | **Every Sub-ILO is taught and assessed, and a tested answer is taught before its task** - on a slide, in the instructor's notes or in a worked example before it. | `content_script.py check` (`t_not_taught`, ILO coverage), the `task-readiness` agent |
| 5 | **Nothing spills, scrolls or overlaps; text is at least 22 px on the tablet; contrast is at least 4.5:1.** | the deck audits (`course-module-ux/measure`), `t_overfull` |
| 6 | **Every task is gradeable and has its answer key; nothing instructor-only reaches a trainee.** | `check_task_pages.py`, `check_course_package.py`, `check_slide_text.py` |
| 7 | **Every AI picture is checked by a person before the module is signed.** AI is allowed for any picture; the picture order is a web photo (credited in the lightbox), a generated picture, a 2D / 3D figure, then a photo to take at Novikontas. | `walk_review.py` (`ai-check`, `sign-visual`, `verify`) |
| 8 | **The LND package check passes.** | `check_course_package.py` |
| 9 | **Every slide teaches.** A slide about a thing shows it (a photo, a figure or a chart); at most a fifth of a module's teaching slides are words only, each with its reason written for the reviewer (`text_only_why` in the build sheet); no slide is left half empty, at 1920 x 1080 as well; two neighbouring slides never make the same point twice; the right answer never stands out (the longest, the only serious option, or beside a joke or plainly unsafe distractor). | `content_script.py check` (`t_empty`, `t_text_only_share`, `t_merge_neighbours`, `t_long_key`, `t_giveaway`), the deck audits (compose WEAK), `walk_review.py` (gate 9) |

## Principles

- **The programme is law.** Minutes are its units; what does not fit goes to the handout. Course facts and learning
  outcomes are never changed by the factory's own code.
- **Content is locked, delivery is free.** Meaning, outcomes, hours, assessment intent and facts need the operator's
  word; screens, layouts, visuals, interaction and code are the factory's to rebuild. The operator's request on course
  material is done as asked, inside the gates; a design wish that breaks a factory rule is named once and then done
  their way (`design_choices.py`).
- **Slides show, the instructor talks.** A slide is a picture with a few words (aim at about 35); the full talk is in the
  notes as `Say:` / `Ask:` / `Show:`, as long as it needs. Long words on a slide are a note, never a stop.
- **Trainees do, not watch.** Aim for two-thirds of class time where every trainee commits to an output; a doing
  outcome (Apply or higher) is practised, not only shown; every practical ends with a debrief.
- **Variety.** Slides differ in layout and kind of visual; tasks differ in how the trainee answers. The writer chooses
  and the scorecard measures - until it shows on the screen: three slides of one layout in a row, or more words-only
  slides than gate 9 allows, is a stop at the visual review.
- **Pictures are found before they are made.** Knowledge base, old course, source files, the course libraries, free
  sources, then generated within the budget the operator said yes to. Every asset has provenance and a licence; a missing
  real photo goes on `PHOTOS_TO_TAKE.md`. A visual explains something; 3D only where the idea is spatial.
- **Two tablets.** Slides on the instructor's, tasks only on the trainee's, opened with OPEN TASK. A self-check and the
  module check show the trainee's own score and never count; only the final assessment has the pass mark (70 %).
- **English.** Every course is in English; the programme is quoted as written. Chat follows the operator.
- **The old course is the foundation** of a rebuild: its order and what each slide explained are kept unless the
  operator or expert says otherwise.
- **The factory builds and reports; people approve.** The operator approves each script in their own session; the
  owner publishes. The one exception is the build after the expert's Ready in editor mode.
- **Read only:** the reference course, the master folder's sources and knowledge base, and the Android app.
- **Honest.** `UNKNOWN`, `PROVISIONAL`, `[VERIFY: ...]` are listed in `factory-notes.md`, never on a slide. A green exit
  is not proof: read the output.
- **Plain words to the operator.** Every reply at a stop: what was done, what to open now, what happens next.
