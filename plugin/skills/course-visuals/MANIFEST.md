# course-visuals — maintainer file

Not loaded at runtime. Why this skill exists, what it deliberately does not do, and what was
measured to justify it.

**v1 · 2026-09-10 · plugin `course-factory` 2.1.0 · Phase 3**

---

## 2.152.0 · Authored drawings beside the kit; labels at 18 px (2026-12-01)

The owner chose authored SVG drawings (a builder writes the .svg; parts carry `data-k` and light with the step) over kit
figures for IGF Basic M01 after two reviews found the kit's equipment drawings unreadable. The kit contrast audit reads
kit.css through `@import ... layer()` again and judges a part over another part by its outline only; the gauge's tick
numbers stand outside the needle's sweep; an engine grown for its words stays in its room. `gb_fit.js` no longer widens
an authored drawing's frame. Every label of a figure on a slide needs 18 px at 1280x800. The comparison of figure
styles the owner saw is in `_claude/kit-alternatives/`.

---

## Why it exists

The four migrated skills cover whether a screen **works** (`course-module-ux`), whether it **looks
like a NOVIKONTAS page** (`course-module-ui`), how a trainee **answers** (`course-task-ux`) and
whether the course **adds up** (`course-factory`). None of them decides **what the picture should
be**.

That gap is where generic AI course material comes from. Asked for a course graphic with no owner
for the decision, the default output is a row of cards, three boxes joined by arrows, an icon, a
gradient and something that pulses.

It is also the owner for laws **L12** (asset provenance) and **L13** (animation must explain a
mechanism), which until Phase 3 had no enforcing skill and depended on a plugin-root `CLAUDE.md`
that Claude Code does not load.

## The boundary, stated once

| Skill | Owns |
|---|---|
| `course-module-ui` | how a page **looks like a NOVIKONTAS page** — tokens, type, cards, semantic colour |
| `course-module-ux` | how the **delivery works** — composition, fill, overflow, the screen floor, the run script |
| `course-task-ux` | how a trainee **answers or completes** |
| **`course-visuals`** | **what representation best teaches the concept**, and where the asset comes from |

The line that gets blurred: `course-module-ui` owns the **card as a component**. Using cards as
the *answer to a teaching need* is `course-visuals` failing to name the need. Neither skill should
restate the other.

`course-visuals` deliberately does **not** restate a single colour, radius, contrast ratio, tap
size or overflow rule. It cites the floor in `course-module-ux` and the tokens in
`course-module-ui`.

## What the reference course showed, measured

Read 2026-09-10 across eight modules. Numbers, not impressions:

| Finding | Measurement |
|---|---|
| Stepped reveal is the dominant teaching idiom | `data-step` — **373** occurrences; `replay` — **282** |
| Canvas is used in **zero** teaching visuals | 8 modules, 0 `getContext` in any deck |
| Visual investment is wildly uneven | M01 90 inline SVG / 21 keyframes · M02 0 SVG in its deck · M05 159 card classes, 0 deck SVG |
| Engines are copy-pasted, not shared | M04 and M07 each carry **4 dead visualisation engines** copied from M01, self-disabling because the host elements do not exist. M01's own quiz engine is dead too. |
| Motion mixes three categories with no naming | teaching (`svpMerc`/`svpNeedle`/`svpUp`/`svpVap` — four properties animating one causal story) · ambient (`wvDrift*`, `vpDrift*`, `fleetA/B`) · chrome (`slideIn`, `pulseDot`) |

The strongest single artefact is the seven-step vapour-cloud sequence: `data-step` layers, one
caption per step, play/pause/step/replay, `enter`/`leave` lifecycle, evidence cited in the banner —
and **one of its seven steps exists purely to correct a misconception the learner arrives with**.
That is the pattern `decide/GUIDE.md` names as the second-commonest legitimate animation.

The strongest technical figure is a piping schematic generated from a typed segment table
(`SEG = { id -> {d, kind} }`), with liquid and vapour services distinguished, tanks drawn showing
their phase split, and real spatial arrangement. It is the counter-example to boxes and arrows,
and it became `resources/patterns/system-schematic/`.

## Structure

```
SKILL.md                        router · the learning-first law · the animation law · L12/L13
decide/GUIDE.md                 learning need -> representation -> storyboard
  knowledge/learning-needs.json     15 needs, candidates, what to avoid, a test each
  knowledge/representations.json    20 representations + 6 named non-representations
source/GUIDE.md                 the 4-level pipeline, rights, provenance
  knowledge/asset-pipeline.json     levels, authority ranking, 6 rights states
  schemas/*.schema.json             _photo_meta / _figure_meta contracts
  schemas/GENERATED_ASSET_BRIEF.md  the contract for a future image-generation MCP
review/GUIDE.md                 the quality gate that asks whether it teaches
  knowledge/motion-rules.json       categories, four questions, 9 rejected patterns
  knowledge/visual-floor.json       measurable floor + 14 human review questions
scripts/resolve_asset.py        pipeline levels 1-2, mechanically (2a: the subject library, by description)
scripts/subject_library.py      the course libraries: ensure (at intake) / create / locate / covers / find / route /
                                contribute / sync
scripts/test_subject_library.py the locator, the rights gate, an absent library
scripts/test_course_libraries.py  create, ensure, route, contribute, find across libraries, the template's tools
source/knowledge/subject-libraries.json   how the libraries are found, where a finding goes, what may ship
source/library_template/        what a new library starts with: tools/ (find, search, use_asset, contribute,
                                build_library), empty knowledge files, library_config.json
scripts/check_visuals.py        deterministic visual checks
scripts/check_assets.py         provenance, licences, rights
templates/                      VISUAL_STORYBOARD.md · visual-notes.md
kit/                            the figure kit (L55): a figure is a spec of parts and steps, never a drawing
  kit.js · kit.css                  parts, step engine, and (2.48.0) the layout: labels clear with leaders, the
                                    12.5 px floor (--kit-up), boxes sized to their words, the frame grown or zoomed to
                                    fit, light/dark panel by construction (.kit-light remaps the course tokens)
  SPEC.md · PARTS.md                the spec format; making a part the kit does not have yet
  GALLERY.html                      every part moving, on the dark or the light panel (switch at the top)
  scripts/studio.py                 the figure studio: one spec on its real slide, every step, 1280x800 + 1024x768,
                                    every drawing audit, a screenshot - in seconds, no module compile
  scripts/check_kit.py · kit_parts.py   spec and part checks; list / promote a course's parts into kit.js (--pr: the
                                    branch, commit, push and pull request too); 2.108.0 a figure is a drawing: WORDS
                                    ONLY, STEPS SHOW ONLY WORDS, DECORATION, BROKEN CHARACTERS, a part of boxes and words
  patterns/ · Concepts family       2.108.0 tradeoff, cycle, timeline - an idea drawn as its shape, on the light panel;
                                    routine_vs_project, triple_constraint (Project Management M01 rebuilt)
  scripts/kit_meaning.py            what a figure MEANS (every build); BOX (2.77.0): a box labelled with a machine
                                    (knowledge/figure-truths.json "equipment") with none drawn in it fails - the
                                    gas valve unit, switchboard, motor, propeller and LNG truck are kit parts now;
                                    STILL (2.80.0): steps that only bring in words beside parts that never move
  scripts/test_kit.py · test_studio.py · test_gallery.py   the contract; the studio; every gallery figure clean at
                                    every step on both panels (browser tests skip without Chrome or Edge)
kit3d/                          the 3D kit: a 3D scene is a spec of parts, labels and steps (three.js r128), made
                                from the nine hand-made IGF scenes - their look, labels on the parts that never
                                collide, framing that fills the box, tap / label select, Next-walked steps, full
                                screen, build-ahead, poster fallback; static meshes merged per part
  kit3d.js · kit3d.css              the engine, its parts (catalogue block = what check_kit3d.py reads) and the labels
  SPEC.md · PARTS.md                the spec format; every part's settings; adding a part (KIT3D.define)
  studio3d.html                     one spec in a slide-sized box (?spec=&w=&h=&step=&dark=), from a local server
  examples/                         m01_hull, m02_tank, m03_station (the IGF ports) and catalogue (every part)
  scripts/check_kit3d.py            is a spec drawable: types, ids, sub-parts, states, labels, steps, controls
  scripts/shot3d.mjs                PNG shots of scenes from a hidden Chrome (plans of url / wait / do / clip)
  scripts/test_kit3d.py · test_check_kit3d.py   the kit in a browser (build, labels on parts, framing, select,
                                    steps in a real deck, full screen, no WebGL); the checker
```

## Deliberate omissions

- **No image-generation MCP.** `GENERATED_ASSET_REQUIRED` plus a complete brief is the contract; a
  server can be added later without changing the skill. Most technical figures should be authored
  SVG anyway.
- **No Canvas helper.** The reference course needed none in eight modules of technical teaching.
- **No colour, type or spacing rules.** `course-module-ui` owns those and a copy would go stale.
- **Level 3 of the pipeline is not automated.** Judging whether a source is technically credible is
  not a regex. It belongs to the `visual-sourcer` agent.

## n2d - a put-in-order slide, and refusals that say where they stand (2.150.2)

The reading-order rules refused the figures of IT M06 s05 and s11 - slides whose lines are shuffled on purpose for the
trainees to put in order - and the slides were built without them. `"order": "shuffled"` on the figure exempts it from
the line-order and reading-order checks (no other value is taken); the refusal messages name it, and say a step's `line`
is the slide's own line number over all its lines, never per block. The compiler now stops with the refusal and shows it
in the figure's slot. The layer note stays at 4 words: it shares its band with the layer's name (two lines in under half
its width), and `n2d.js` checks the same limit; the message says where the rest goes.

## Contrast of n2d and kit2d marks (2.150.1)

The 2.148.0 contrast audit failed n2d's links (`#8E9DB4`, 2.75 : 1 on white), its amber rings (2.13 : 1) and the
pictograms' details. n2d: `C.line` `#66768F` and `C.ring` `#A86B00` (3 : 1 on white and on every pale tone panel); amber
stays the fill of a tag under dark words; a failed thing greys to 0.55; words on a scale's light band in navy; a
pictogram is `data-picture` (one object to the audit); quiet texture (ripples, mortar, ticks, a wall's guide) is
`data-low-contrast`. kit2d: the parts that are drawn devices (pump, tank, pipe, gate valve, gauge, tanker section,
radar, kanban, motherboard, person, email) mark what they draw `data-picture`, one key per part; the marker's halo is
`data-low-contrast`. No figure shows anything else. n2d pictures carry no small words: the conning display's "045°" (12 px on
a slide), the detector's "O₂ 21" and the tester's port digits are drawn marks (`test_n2d.py` checks every picture). `test_n2d.py` and `test_kit2d.py` run the audit at each figure's last
step.

## n2d - 2D figures as words and data (2.146.0)

`n2d/` draws the 2D figures of new courses; `kit2d/` stays for courses already built. Why: eight rounds of rules and
repairs on kit2d (2.113-2.137) never satisfied the owner, because the writer placed every part by hand and most
concept parts restated the slide's sentences in shapes. In n2d the writer writes things, links and steps; code
lays them out in the box and works out what the picture shows. A spec over its form's capacity is refused, never
shrunk. Code chooses the form from the slide's words (`scripts/figure_plan.py`). `SPEC.md` is the writer's reference,
`demos.html` shows every form, and `scripts/test_n2d.py` walks them all. A highlight comes on with its motion and
goes off at once - no ring fading, no lit line sliding back (2.146.2).

2.147.0 added eight forms, so a course with many visuals and little 3D (IT, project management) is not one path after
another: `layers`, `timeline`, `cycle`, `tree`, `matrix`, `gantt`, `chart` (2-4 measured lines) and `screen` (a real
screenshot with numbered callouts). Where the subject has numbers code works them out: the time between two events,
a tree's totals, a gantt's dates, float and critical path, the gap between two lines. The path form's links that
arrive at one point join before the thing with one arrowhead, and a cut's ✖ sits clear of every name. The check
refuses steps that jump back through the figure (reading order) or light the slide's lines out of order, unless the
step says why in `"back"`.

2.147.1: a planned drawing no form fits is drawn as a custom figure instead of being dropped (`figure_plan.py` routes it to
`custom`), and two slides needing the same kind are flagged to become a new form.
Open: tap-to-explore figures, the owner's review of the pictograms, a real Yoga Tab 11 run of every form, and the
compile refusing a `screen` whose picture is not in the module folder.

## The 2D kit (2.113.0)

`kit2d/` replaced the figure kit for new 2D figures (owner, 2026-11-06: the 2D kit was "awful", made for one gas
course; the figure kit stays for control screens). Built from the owner's reference (`2d-kit-reference/`, outside the
repository): one hero, the cause moves the picture, depth from layers, words beside with a halo, colour that means
something. Measured, not judged by eye: a frame-by-frame probe found no jump in any figure after the motion rewrite;
`KIT2D.audit` is clean at every step of the seven demo figures at both tablet sizes, and caught the week labels and
the Today tag colliding inside a compiled deck before they were fixed. 2.114.0: more parts (bars, pyramid, balance,
events, compare, person, tank, pump) and `kit2d/scripts/test_kit2d.py`, which walks every demo figure through the audit.
2.115.0: four detailed scene parts (tanker section, radar, kanban, motherboard), pipes joined to pumps and tanks by
ports, and the composer in `compile_module.py`: each 2D starter is chosen from its slide's own words, never the same
look within 5 slides (the compile fails it), with a `_brief` the builder reads before changing the kind.
2.116.0: words that change with the story (`{pick, of}`), readouts in words, time lines whose words take a free side or
lane, `trace` and `region` on charts, and the minified copy modules ship (`min/kit2d.js`; run `minify_engines.py` after
changing the kit - `test_minify_engines.py` fails a stale copy).
Not yet: a light-page review, gallery cards per part, and the layout chooser that gives a wide figure a wide box.

## Known limits

- `check_visuals.py` reads **static** markup. A figure assembled by JavaScript at runtime is
  invisible to it, exactly as `audit_navigation.py` found for JS-built navigation. The human review
  is not optional.
- The decorative-vocabulary check is a **question, not proof** — a `pulse` can legitimately be a
  state indicator. It warns; a human decides.
- The rendered-SVG-label check assumes a 380 px column. It catches the common case (a label sized
  in viewBox units without thinking about scale) and will miss an unusual layout.
- **Nothing here has been run against a real new course yet.** Everything was validated on
  synthetic fixtures. The first real module is the test.

## Token cost

Always-on ~330 (the description). On invoke, SKILL.md only; each lane is read on demand.
Three lanes, not four — animation is a representation choice, so its law sits in SKILL.md, its
design mechanics in `decide/`, and its rejection checklist in `review/`, rather than earning a
lane of its own.
