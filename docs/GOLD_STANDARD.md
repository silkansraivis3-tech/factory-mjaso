# The gold standard (L77)

A course for any topic is measured against one list. Each item says what is measured and its basis: **evidence** (a
study or meta-analysis), **standard** (STCW / IMO / WCAG guidance), **law** (`docs/FACTORY_LAWS.md`) or **convention**
(expert practice: the number is a choice, not a finding).

Every item is made of rules in the one rule registry, `plugin/skills/course-factory/knowledge/rules.json`: there each
rule has its statement, its number (or where the number lives), its severity, its basis and reference, and its exception
policy. `knowledge/gold-standard.json` only says which rules make each item. `scripts/gold_standard.py score <course>` is
a view of those rules' results: an item is met in a module when none of its rules has a finding there, and the findings
come from the same checks the writer and the build get - the script check (`content_script.py`) for the questions and
activities, the deck check (`check_slide_mix.py`, worded and levelled by the same function as the script check) for the
built slides and the built task pages. A judge never keeps a number or a verdict of its own (`test_rule_registry.py` proves the three agree, slide
for slide). The research behind every item, with sources and effect sizes, is `docs/research/GOLD_STANDARD_RESEARCH.md`
(2026-11-30); its check ids (S1, A7 ...) are named below.

## Slides and visuals

| Item | Rules (`rules.json`) | Target | Basis |
|---|---|---|---|
| Slide shape | `t_shape_cap` | No one shape class on more than half of a module's teaching slides (`layout-templates.json` "shapes", the same classes for every judge) | convention |
| Picture share | `t_text_only_share`, `t_text_only_pair`, `t_refers_to_picture` | At least 80 % of a module's teaching slides carry a picture, figure or chart; never two text-only slides in a row; a slide whose words point at a picture has one - so the shape cap is never met by taking pictures away | evidence (multimedia principle, d about 1.35; S1) |
| Empty space | `g_empty_slides` (scorecard only) | No teaching slide more than about 40 % empty (the last build's compose audit) | convention (S13) |
| Neighbours | `t_shape_neighbours` | Never the same shape on two neighbouring teaching slides | convention |
| Kinds of visual | `t_visual_mix` | A module of 8+ teaching slides shows at least four kinds of visual | convention |
| Kind and form | `t_visual_neighbours` | Never the same kind of visual in the same shape, or in the same 2D figure form, on two neighbouring slides | convention |
| 2D figure forms | `g_figure_form_share` (scorecard only) | No one n2d form on more than about a third of a module's figures | convention |
| Pictures carry the claim | `v_why`, `v_photo_topic` (deck) | Every figure has a teaching reason; every photograph's record says what it shows, and that shares a word with its slide | evidence (coherence 0.86, seductive details g -0.16 to -0.33; S1, S2) |

## Tasks

| Item | Rules | Target | Basis |
|---|---|---|---|
| Families | `t_few_families` | A set of 4+ questions uses at least three task families | convention (L38; A4) |
| Ways of answering | `m_module_mechanics`, `m_mix`, `m_too_much_choice`, `m_no_hands_on` | 2+ ways per self-check, 3+ in the module check, 4+ across a module of 8+ questions, tap-to-choose at most 40 %, one hands-on question - read from the built task pages | law (L38) + convention (the module-wide 4) |
| Task runs | `m_same_in_a_row`, `t_family_run` | Never three questions in a row answered the same way across the module, nor two of one family side by side in a set - read from the built task pages | convention (L38) |
| Basic questions | `t_sc_mix` | At most two basic questions (choose, arrange) in a self-check, the rest rich | convention (L38; A3) |
| Level | `t_level_below` | A question reaches the Bloom level its outcome asks; a level the writer only states is the course expert's to sign off | evidence (Agarwal 2019; A2) |
| Re-asking | `t_no_look_back` | From Module 2 on, every set asks at least one question on an earlier module, tagged `from_module` | evidence (spaced retrieval, about d 0.5; A6) |
| Choice questions | `t_option_count`, `t_above` (and `t_long_key`, `t_no_wrong_why` on the review page) | 3 or 4 options; never "all / none of the above" | evidence (Rodriguez; Haladyna; A7) |
| Feedback | `t_no_wrong_feedback`, `t_no_brief` | Every wrong option says why it is wrong; a placement task its brief | evidence (elaborated feedback about 0.49 against 0.05; A8) |
| Worked example first | `t_no_worked_example` (review page) | A question that has the trainee work something out comes after a slide that works one with the room | evidence (g 0.48; A10) |
| Photos in tasks | `t_task_photo`, `v_room_bare` | In a module whose slides show real photographs: every set whose questions name things a camera can show asks one of them on a real photograph, and a room activity about such things shows them on its screen | law (L52) + evidence-inference (S7) |

## Class

| Item | Rules | Target | Basis |
|---|---|---|---|
| Active time | `g_active_share` (the built deck), `t_active_share` (the script, must-fix; `active_why` goes on the expert's list) | Trainees are doing something for at least two-thirds of class time (the factory aims at 80 %) | evidence (L1 of the research) |
| Debrief | `a_no_debrief` | Every practical activity ends with a debrief of 2-4 questions inside its own minutes | evidence + standard (debriefing d about 0.67; STCW A-I/12; L5) |
| Simulator tasks | `t_no_sim_task` | In a course with a simulator, a module with practical activities runs one on the simulator | law (L66) |

## Variety: one family of rules

The owner's first complaint about factory courses is that the slides look the same and the tasks feel the same. Every
rule that guards against it carries `"family": "variety"` in `rules.json` (`rules.family("variety")`), and each is
measured by one function the script check, the deck check and the scorecard all call: the slide shapes and kinds of
visual (`slide_mix.mix`, on the planned module and on the built deck), the ways of answering (`content_script.task_mix`
and `variety_check`, on the script and on the built task pages), simulator tasks (`sim_findings`), the share of one 2D
figure form. Two rules of the family are guards, not counts: a teaching slide keeps its picture (`t_text_only_share`,
`t_text_only_pair`, `t_picture_removed`) - variety is never bought by taking a picture away.

### Too small to vary

What the factory's own sets give a writer to vary with (counted from the blueprints and `media-and-tasks.json`):

- **Slide shapes with a picture: 5 classes, and one of them takes 12 templates.** `words-beside-picture` is the shape of
  content-in-parts, drill, explain-figure, long-explanation, name-parts, photo-explain, procedure, reading-with-figure,
  scenario, true-false, worked-example and the task launch. The other picture-carrying classes have one to three
  templates each and need a content shape of their own: `blocks-beside-picture` only three-content-blocks (three headed
  groups), `picture-stage` only figure-stage, `pair` before-after / compare-two (two things), `picture-ground` opening /
  photo-explain / drill (a photograph). **Missing:** a table, cards or steps layout that keeps a picture (`table`, `cards`
  and `steps` have no picture-carrying variant, so using them counts against the text-only share), and a second
  general-purpose picture-first layout for a plain explanation besides figure-stage.
- **Ways of answering: 33 mechanics, 21 hands-on - but 11 of the hands-on ones are equipment tasks** (task_plan
  `equipment_mechanics`), planned only where a Sub-ILO is done with the hands. An office or management course has about
  ten hands-on ways (scenario, compare, predict, hotspot, label_diagram, spot_the_hazard, calculate, find_the_fault,
  spot_the_error, explore, investigate). **Missing:** the `build` family has two mechanics (build_the_plan, fill_matrix)
  and neither is hands-on; `choose` and `arrange` have no hands-on mechanic.
- **Simulator tasks have no field of their own.** An activity counts as on the simulator by its words (the printed
  exercises' `classify`, SIM_WORDS) or the build sheet's `paper_tasks` override; there is no tablet mechanic for a
  simulator task and no `"where": "simulator"` in the script. **Missing:** a script field that says where an activity
  runs, so the rule does not depend on wording.

## Checked elsewhere, not in the registry yet

These are measured, but by checks whose rules are not yet in `rules.json`: passive runs over 15 minutes (L68,
`instructor_led.py check`), doing outcomes practised (L73, the ILO map check `i_*`), contrast 4.5:1 / 3:1
(`audit_contrast`, S8), a figure's steps in reading order and one highlight at a time (the compiler and the n2d kit, S10),
motion only where the change is learned (L67, `v_why` and the motion audit, S9).

## Gaps: what the research supports that no rule checks

Named, not invented: each needs its own rule and measure before it can be scored.

| Research | What is not checked | Basis |
|---|---|---|
| S3 | Labels on or beside the part they name, no distant legend | evidence (spatial contiguity d 0.82) |
| S7 | A photograph for recognising or locating, a schematic for a process (a set's photograph is checked, `t_task_photo`; each slide's choice is not) | evidence-inference (shape vs process) |
| S11 | Key terms and parts shown before the process for novices (pre-training) | evidence (d 0.78) |
| S5, S12 | Headline a full-sentence claim of at most two lines; no decorative transitions or sound | convention |
| A6 | An earlier block's item re-asked in a new surface form (the look back is checked, its form is not) | evidence (Cepeda; Rohrer) |
| A9 | At least one decision scenario per module, realistic actions with consequences shown | standard-guidance (LTEM tier 5) |
| A10 | The worked example is faded before independent practice (only "before" is checked) | evidence (g 0.48) |
| A13 | Evidence reported by LTEM tier per module | standard-guidance (LTEM) |
| L3 | Each activity tagged by ICAP mode; below Constructive not counted as active | evidence (ICAP) |
| L5 | A debrief starts with the trainee's self-assessment, then the standard; team tasks are debriefed too | evidence (Cheng, Tannenbaum) + standard (A-I/12) |
| R1 | Every outcome of an STCW course mapped to its competence-table row | standard-binding |
| R3 | Simulator exercises briefed, planned, monitored and debriefed | standard-binding (A-I/12) |
| Q2 | More than one representation of content (captions or audio beside image and words) | standard-guidance (UDL 3.0) |

## How it is used

- **Every build:** `gold_standard.py score <course>` after the last module builds; a missed item is reported in plain words
  beside the build result. It never stops a build by itself: the checks named in the laws do that.
- **Only a finished module gets a number for its slides:** its last build passed (`_build/MNN_last.json`) and its walk
  review is signed for the deck as it is now (`walk_review.py verify`). Otherwise its slides and visuals print "not
  scored: build failed / not reviewed" - a failing draft never shows a percentage.
- **Every factory release:** score the trial course before and after (`factory_trial.py`); a release must not lower the
  share of items met.
- **No self-written excuse:** a writer's reason (`shape_why`, `visuals_why`, `bloom_why`, `picture_removed_why`) never
  clears a rule. It puts the finding on the list "For the course expert to sign off" at the top of the review page; the
  approval signs that list (`expert_signoff` in the script). A missed item the expert signed off is still missed on the
  scorecard: the standard is not met, the expert accepted it.
