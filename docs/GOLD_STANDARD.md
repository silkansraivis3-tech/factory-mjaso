# The gold standard (L77)

A course for any topic is measured against one list. Each item says what is measured, the number, and its basis:
**evidence** (a study or meta-analysis), **standard** (STCW / IMO / WCAG guidance) or **convention** (expert practice: the
number is a choice, not a finding). The numbers live in `plugin/skills/course-factory/knowledge/gold-standard.json`;
`scripts/gold_standard.py score <course>` measures a built course against them. The research behind every item, with
sources and effect sizes, is `docs/GOLD_STANDARD_RESEARCH.md` (2026-11-30).

## Slides and visuals

| Item | Target | Basis |
|---|---|---|
| Slide shape | No one shape class (words beside a picture, blocks beside a picture, picture stage, picture ground, pair, table, cards, steps, text - `layout-templates.json` "shapes", the same classes the script and deck checks use) on more than half of a module's teaching slides; never met by taking pictures away (the scorecard says when the cap is met only by slides with no picture) | convention |
| Picture share | Every teaching slide whose idea can be shown has a picture or figure that carries its claim: at least 80 % of a module's teaching slides; a slide whose words point at a picture ("look at the photograph") has one; text-only slides never two in a row | evidence (multimedia principle, Mayer: words and pictures over words alone, d about 1.35) |
| Empty space | No teaching slide more than about 40 % empty (the last build's compose audit: an empty half, an empty band, the content's weight far off centre) | convention |
| Neighbours | Never the same shape on two neighbouring teaching slides | convention |
| Kinds of visual | A module of 8+ teaching slides mixes at least four kinds: real photo, real screen or document, 2D figure, chart, table, cards, pair, annotated photo (3D only where the idea is a real shape; office courses rarely need it) | convention |
| Kind and form | Never the same kind of visual in the same form on two neighbouring slides | convention |
| 2D figure forms | No one n2d form on more than about a third of a module's figures; the form follows the idea (flow = path, separation = zones, procedure = steps, choice = options, measured change = amounts or chart, hierarchy = tree, stack = layers, events = timeline, loop = cycle, grid = matrix, schedule = gantt, real screen = screen) | convention |
| Order | A figure's steps walk it in reading order, and the slide's lines follow the steps | evidence (contiguity, signalling) |
| Pictures carry the claim | Every picture shows what its slide says; nothing decorative (decorative pictures lower learning, g -0.16 to -0.33) | evidence |
| Motion | Animate only where the change itself is learned (g 0.34-0.65 then, about 0 otherwise); one highlight at a time; a highlight ends with its step, at once | evidence |
| Contrast | Text 4.5:1, large text and diagram marks 3:1 | standard (WCAG 2.2) |

## Tasks

| Item | Target | Basis |
|---|---|---|
| Families | A set of 4+ questions uses at least three task families (L38) | convention |
| Basic questions | At most two basic questions (choose, arrange) in a self-check (L38) | convention |
| Level | A question asks at the level its outcome asks; practice at that level transfers, fact quizzes do not help higher-order tests | evidence |
| Re-asking | From Module 2 on, every set asks at least one question on an earlier module (spaced retrieval, about d 0.5) | evidence |
| Choice questions | 3 or 4 options (3 are as good as 4-5); wrong options are real mistakes; never "all / none of the above" | evidence |
| Feedback | Every wrong option says why it is wrong (elaborated feedback about 0.49 against 0.05 for right / wrong only) | evidence |
| Worked example first | A question that has the trainee work something out comes after a slide that works one with the room (g 0.48) | evidence |

## Class

| Item | Target | Basis |
|---|---|---|
| Active time | Trainees are doing something for at least two-thirds of class time (the factory aims at 80 %) | evidence |
| Passive runs | No passive run over 15 minutes (L68) | convention |
| Debrief | Every practical activity ends with a debrief (d about 0.67); simulator exercises are briefed, monitored and debriefed | evidence + standard (STCW A-I/12) |
| Doing outcomes practised | An outcome that asks the trainee to do something has an activity or exercise (L73) | evidence |

## How it is used

- **Every build:** `gold_standard.py score <course>` after the last module builds; a missed item is reported in plain words
  beside the build result. It never stops a build by itself: the checks named in the laws do that.
- **Only a finished module gets a number for its slides:** its last build passed (`_build/MNN_last.json`) and its walk
  review is signed for the deck as it is now (`walk_review.py verify`). Otherwise its slides and visuals print "not
  scored: build failed / not reviewed" - a failing draft never shows a percentage (the IT 2.150 test scored 93 % on
  decks the owner rejected).
- **Every factory release:** score the trial course before and after (`factory_trial.py`); a release must not lower the
  share of items met.
- **Conventions stay notes where the subject cannot meet them** (a two-slide module cannot mix four kinds of visual);
  evidence and standard items are fixed, or accepted on record by the operator.
