# Rule registry: every rule once, every judge reads it from there

Branch `claude/rule-registry-7cf286`, on `claude/fix-2150-integrate` (2.150.5). Not pushed, not merged; no version
bump here (the merging session records the release).

## What

- **One registry:** `plugin/skills/course-factory/knowledge/rules.json`, read through `scripts/rules.py`. 68 rules, each
  with its statement, measure (the one function that computes it), severity (must-fix / note / scorecard-only), basis
  (evidence / standard / law / convention) and reference (a law or a section of `docs/GOLD_STANDARD_RESEARCH.md`),
  exception policy (none / measured / expert), the old escape field where there was one, its judges and its numbers.
  It lives in course-factory `knowledge/` beside the other rule files (theory-rules, bloom, gold-standard), and all three
  judges already import course-factory's `content_script.py`, so the deck check and the scorecard reach it with no new
  path. A number other tools also read (the skeleton, the compiler, the architecture page) stays in its file and the
  registry names it (`"layout-templates.json:shapes.max_share"`): it is still written once, and no other reader breaks.
  The words the writer sees stay in `page-labels.json` under the rule's id (they have lv/ru beside them).
- **Rewired:**
  - `content_script.py`: every registered rule's level comes from the registry (`RULED`); a registered rule handed a
    level of its own raises. The mix rules are worded once, `mix_verdicts()`, for the script and the deck.
  - `check_slide_mix.py`: reads the deck once (`deck_seq`), judges it with `slide_mix.mix` and words it with
    `content_script.mix_verdicts` - same rule ids, words and levels as the script check; the photo-topic rule now has an
    id (`v_photo_topic`).
  - `slide_mix.py`: `mix()` takes its numbers through the registry; the kind-and-form neighbour rule now also sees two
    neighbours of one kind in the same n2d form (the scorecard's old `same_kind_form_neighbours`, now one measure).
  - `gold_standard.py`: no judge of its own. An item is met when none of its registered rules has a finding; slides use
    the deck check's findings, tasks and class the script check's. `gold-standard.json` only lists which rules make each
    item. Three rules only the scorecard reads (`g_empty_slides`, `g_figure_form_share`, `g_active_share`) are in the
    registry with their numbers.
  - `compile_module.py` (warning code only): prints every build-sheet finding at its registry level instead of picking
    two rule ids.
- **No self-excuse:** `shape_why`, `visuals_why`, `bloom_why`, `picture_removed_why` no longer clear a rule. A finding
  with the writer's reason gets level `EXPERT`: it is listed under "For the course expert to sign off" at the top of the
  review page (and in the Word file, the check output, the deck check and the compiler), and `approve` records it in
  `expert_signoff` with the signer and date. Old scripts with those fields load unchanged; their words move to that list.
  `plain_why` went with its rule (`t_template_mix`, deleted). A picture taken away with `picture_removed_why` is kept in
  `pictures_removed` until the approval signs it (rule `t_picture_removed`).
- **Measure instead of count:** `t_overfull` (a scenario's situation, its choices, a worked example's steps beside a
  picture) is measured by `fill_estimate.beside()` from the lines, not by the 53 / 75 / 75 word caps
  (`theory-rules.json` `beside_picture`, dropped). The model's share of the body per layout was fitted so it gives the
  word budgets `measure_word_budgets.py` measured with the real compiler, on the same test texts (the IGF course's
  lines through its `text_of`): worked example 55 beside / 75 under a band, situation 53, choices 75. It now tells
  apart what a count could not: twelve step cards do not fit where the same words in one paragraph do.
  Caps kept because they are the real rule: the on-screen words a trainee reads while listening (`t_long_slide`,
  redundancy), an answer's length (`t_long_answer`), notes (`t_thin_notes`, `t_long_notes`).

## Variety, a rule family (owner, 2026-12-01: "slides look the same, tasks are the same")

- 19 rules carry `"family": "variety"` (`rules.family("variety")`): slide shapes, kinds of visual and figure forms; the
  picture guards (`t_text_only_share`, `t_text_only_pair`, `t_picture_removed`); the ways of answering (`m_mix`,
  `m_too_much_choice`, `m_no_hands_on`, `m_same_in_a_row`, `m_module_mechanics`, `t_family_run`, `t_family_share`,
  `t_few_families`, `t_sc_mix`); simulator tasks (`t_no_sim_task`).
- One measure each at all three times: `content_script.task_mix` (new) + `variety_check` judge the script and the built
  task pages alike - `check_slide_mix.built_script` reads tasks\*.html and assessment\check.html (each question's
  `data-mech`, in page order) into the same sets; the scorecard scores task variety from the built pages when they exist.
- New: `m_module_mechanics` (must-fix, convention: 4+ ways of answering across a module of 8+ questions);
  `m_same_in_a_row` restored as a module-wide must-fix (never 3 questions in a row answered the same way, across sets -
  it was a note; the first round wrongly merged it into the per-set `t_family_run`); `t_no_sim_task` (note, L66: a module
  with practical activities in a simulator course runs one on the simulator, read as the printed exercises read it).
- Scorecard items added: `ways_of_answering`, `task_runs`, `simulator_tasks`.
- Too small to vary (the gaps, in `docs/GOLD_STANDARD.md` "Too small to vary"): 12 templates share the
  words-beside-picture shape and the other picture classes have 1-3 templates each; table, cards and steps have no
  picture-carrying variant; the `build` family has two mechanics and no hands-on one, `choose` and `arrange` none either;
  an office course has about ten hands-on ways (the other 11 are equipment tasks); a simulator task has no script field.
- Decided (owner via the orchestrator, 2026-12-01): `t_family_run` and `t_few_families` are must-fixes, `t_family_share`
  stays a note; in the final, which keeps the programme's own format (L1, L27), all three are notes (`severity_by`).
  Measured on every built course's module sets (built task pages where there are any, group versions apart as the check
  counts them; finals left out), read-only:

  | Course | Sets | t_family_run | of them fixed by reordering alone | t_few_families | t_family_share |
  |---|---|---|---|---|---|
  | IT 2.150 TEST | 15 | 4 | 4 | 0 | 2 |
  | Project Management 2.146 | 9 | 6 | 6 | 1 | 2 |
  | Safety basic (Drošības pamatkurss) | 36 | 19 | 17 | 4 | 8 |
  | IGF Advanced | 47 | 17 | 16 | 1 | 8 |
  | IGF Basic NEW | 3 | 0 | 0 | 0 | 0 |
  | **All** | **110** | **46** | **43** | **6** | **20** |

  No threshold tuned. `t_family_run`: 43 of 46 are cleared by putting the questions in the order the finding names; the
  3 others are sets of 4-6 with three drag tasks, which need another kind of task - the complaint itself.
  `t_few_families`: every hit is a set of 4-6 questions in two families (e.g. "find on a picture, drag cards"). The
  first count without group versions apart (IT M02's N/T versions of one question side by side) gave 11 IT runs - an
  artefact the real check does not have. `t_family_share` stays a note: it fires on 20 sets, most "3 of a 5-question
  module check are drag cards" (match, order, categorise), which is a reasonable check.
  Fixed on the way: in a script with group versions (IT), `by_group` dropped the order a run's finding names, so the
  new must-fix would have reached the writer without its fix; it now keeps it (test_rule_registry checks it).

## Rules before and after

Before: 67 `t_*`/`v_*` rules (82 codes, 15 of them message pieces), 4 `m_*`, `a_no_debrief`, 14 gold-standard items
with their own numbers and own measures, and two uncoded checks (the deck's photo topic, the change list's picture
gate) - 88 judged rules across three judges. After: **71** (62 `t_`/`v_`, 5 `m_`, 1 `a_`, 3 `g_`; 3 of them new for
variety, 1 for the deck's photo topic, 1 for the picture gate).

**Merged (5 codes + 11 gold items)**

| Gone | Into | Why |
|---|---|---|
| t_long_points | t_long_slide | the same measure; kept as its wording |
| t_overfull_steps | t_overfull | one case of "the words beside the picture do not fit"; both measured by fill_estimate |
| t_level_stated | t_level_below | a stated level is the writer's exception to the rule; now its expert form |
| v_few_kinds | t_visual_mix | the same rule judged twice with other numbers (3 from 6 note; 4 from 8 must-fix; the scorecard 4 from 8 with its own kind table) |
| v_none | t_text_only_share | a note per slide beside the must-fix that names the same slides |
| gold shape_share, picture_share, same_shape_neighbours, visual_kinds, same_kind_form_neighbours | t_shape_cap, t_text_only_share / t_text_only_pair / t_refers_to_picture, t_shape_neighbours, t_visual_mix, t_visual_neighbours | the scorecard's own numbers and measures for the deck check's rules |
| gold families_per_set, basic_per_self_check, reask_earlier_module, choice_options, feedback_every_wrong_option, debrief_every_activity | t_few_families, t_sc_mix, t_no_look_back, t_option_count / t_above, t_no_wrong_feedback / t_no_brief, a_no_debrief | the scorecard's looser copies of the script check's rules (another basic list, "debrief" anywhere in the notes, a Sub-ILO id of another module as a look back, any feedback list) |

**Deleted (3)**

| Rule | Why |
|---|---|
| t_template_mix | duplicates t_shape_cap: "ordinary lines beside a picture" is the words-beside-picture class the shape cap counts; its escape `plain_why` goes with it |
| v_no_motion | counted theory minutes, not whether anything changes; the research supports motion only where the change is learned (g about 0 otherwise) - v_why and L67 ask that slide by slide |
| v_3d_none_built | never emitted since 2.116.0; the review page still looked for it |

**Added ids for checks that had none (2):** `v_photo_topic` (deck), `t_picture_removed` (change list).

## Proof

- `test_rule_registry.py` (new): the registry is complete and consistent, every number it names resolves, no judge
  gives a registered rule a level of its own, merged/deleted rules are found nowhere, a writer's reason gives EXPERT.
  **Parity:** four decks (nine of one shape; varied; pictures traded for variety; one kind in alternating shapes), each
  with and without the writer's reasons, built as a script + build sheet + deck from the same slides: the script check
  and the deck check find the same rules at the same level for all 7 shared deck rules, and the scorecard misses exactly
  the items whose rules they found. Task variety: three modules (all tap-to-choose; varied; varied in the script but
  built as tap-to-choose) - the built task pages are judged by the script check's own rules on what was built, and the
  scorecard misses exactly `ways_of_answering` / `task_runs` where those rules fire. Simulator: a simulator course with
  only a room activity gets `t_no_sim_task`, one with a simulator activity does not, a course without one is n/a.
- Suites (each changed test has a one-line reason beside it): test_content_script 387/0, test_gold_standard all pass,
  test_assessment_rules 61/0, test_slide_mix 16/0, test_check_slide_mix 8/0, test_fill_estimate 9/0 (3 new),
  test_compile_module 633/0, test_old_course_kept 27/0, test_module_skeleton pass, test_rule_registry all pass.
- Scored read-only before / after (`gold_standard.py score`): IT 2.150 TEST 41 / 41 of 42 items met (slides not scored:
  no passed, reviewed build); IGF Advanced 119 / 105 of 190. The IGF drop is the judges agreeing now: debriefs
  (11 -> 20 missed: the scorecard counted the word "debrief" anywhere in the notes; the rule asks 2-4 questions inside the
  activity's minutes) and basic questions (0 -> 5: the scorecard's own list of basic mechanics against the script
  check's families).

## Gold standard gaps (in `docs/GOLD_STANDARD.md`)

Research-supported, not checked by any rule: label contiguity (S3), photo for recognising vs schematic for process (S7),
pre-training (S11), headline claims and no decorative transitions (S5, S12), re-asking in a new surface form (A6), a
decision scenario per module (A9), fading worked examples (A10), LTEM tiers (A13), ICAP tags (L3), self-assessment-first
debriefs and team-task debriefs (L5), STCW competence-table mapping (R1), simulator brief/debrief (R3), more than one
representation (Q2). Checked outside the registry so far: passive runs (L68), doing outcomes (L73), contrast (S8), step
order and one highlight (S10), motion (S9).

## Left

- The other finding families (`i_`, `p_`, `r_`, `o_`, `c_`, `f_`, `b_`, `sp_`, `a_` beyond the debrief) are not in the
  registry yet; their escapes `moved_why` (o_moved), `formats_why` (activity formats), `above_why` (pedagogy review),
  `passive_why` (module plan) still clear their rules.
- The script-only rules read their numbers from `theory-rules.json` directly (the registry names the same keys, so each
  number is still written once); the mix rules and the scorecard read through `rules.limit`.
- The compiler's own word budgets (`layout-templates.json` "budgets", its layout choice and early warning) and the
  paging trigger behind `v_paged_slide` still count words; they choose the layout, which this session did not own.
- `t_merge_neighbours` still uses `merge_words`; it could ask fill_estimate whether the two slides' words fit one.
- The fill model's beside-picture shares are fitted to the measured budgets, not yet measured on a built deck's columns
  (a browser run of measure_word_budgets per layout would confirm them).
- Dead words in page-labels.json (en/lv/ru) for the deleted rules (v_none, v_no_motion, v_few_kinds, v_3d_none_built,
  s_3d_title, t_template_mix*, t_shape_cap_kept, t_kept) are left for the merge, to keep the diff of a
  file other sessions edit small.
- Release records (`plugin.json`, `00_READ_ME_FIRST.md`, `_claude/CONTEXT.md`, MANIFEST.md, which still describes
  `t_overfull` against `beside_picture`) are the merging session's.
