# course-module-ui — maintainer notes

Created 2026-09-09, after the owner asked why four course skills covered UX and none covered
how anything looks.

## Why it exists

`course-module-ux` owns a **floor** — `floor.json` is contrast ≥ 4.5, text ≥ 12.5 px, targets
≥ 44 px, fill 85–100 %, no spill. Every one of those is a minimum. None of them says what
colour, what typeface, what a header band is. Two people could pass the whole audit and ship
courses that look unrelated.

They did. See *Findings*.

## What was measured, and how

Everything in `knowledge/tokens.json` and `references/anatomy.md` was extracted from the
shipped GAS BASIC course on 2026-09-09 by script, not written from memory:

- 85 stylesheets, 1.44 MB of CSS, across 8 modules
- 12 of those are deck stylesheets (`presentation/` or `instructor_screens/`)
- `tokens.json` and `templates/gb_tokens.css` are both **generated** from
  `Module_01/presentation/presentation.css`, so they cannot disagree with each other

Module 1 is canonical because the owner ruled it the UX/UI reference on 2026-09-01. That
ruling was about interface; extending it to the visual layer is this skill's inference from
it, not a second ruling — if the owner disagrees, the canonical source changes and both
generated files are rebuilt from the new one.

## Findings recorded at build time

| Finding | Detail |
|---|---|
| Two dialects | Modules 04, 07, 08 match the reference exactly. Modules 03, 05, 06 rename four wash tokens to `-soft-`, miss 16 canonical tokens, and differ on 10 values by a shade. |
| Radius names split | Reference uses `--r-l/-m/-s`; 19 other files use `--r-lg/-md/-sm`. Same values, two vocabularies. Aliased, not renamed. |
| No `:root` at all | Every `gb_review.css` inherits whatever loaded first. |
| Tokens barely adopted | The reference module itself carries 134 raw chrome colours (81 distinct) outside `:root`. The system is real but partial. |
| Hazard colours missing | 03/05/06 invented `--red`, `--flame`, `--toxic`. A gas course needs them; the reference set has none. Left as an open question, deliberately unresolved. |

## Deliberate omissions

**No auto-fix.** The obvious next feature is `--fix` to rewrite drifted values. It is not here
on purpose: repainting a signed-off, accredited deck is a content decision. The script reports
and names files; a human decides.

**`--strict` is off by default.** A gate that fails all eight shipped modules on day one is a
gate people learn to ignore. Default is a report; `--strict` is for new decks and does exit 1.

**Nothing about the handout or task palettes.** Tasks and handouts measurably run their own
colour sets (tasks lead with `#fffbf1`/`#0f6047`, handouts invert the deck's navy/amber
emphasis and use a 16 px radius). Whether that is intentional design or more drift was not
established, so this skill does not rule on it. That is the first thing to settle next.

## Wired into the pipeline, 2026-09-10

This skill shipped in the bundle on 2026-09-09, but nothing routed to it: no step of
`course-factory/knowledge/build-order.json` named it and `course-factory/SKILL.md` never
mentioned it, so it only ran if someone remembered to ask for it by name. A module could pass
the hours law, the coverage check, the link and navigation audits and the whole `course-module-ux`
measurement lane and still ship looking like default white HTML.

It is now step **8** of that build order (*establish the visual system*, before any HTML exists)
and part of step **15** (verify), where `audit_ui.py --strict` is the visual sign-off for new
work. See the repository README for the change record.

## Copied, never read — 2.11.1 (2026-09-30, Phase 5 step 11b)

Setting up a module's look used to mean reading about 82 KB of files (this `SKILL.md`,
`tokens.json`, `anatomy.md`, and the style files `gb_tokens.css`, `gb_shell.css`, `gb_compose.css`,
`gb_shell.html`) — roughly 20,600 tokens — of which the style files, about 58 KB, only ever needed
to be **copied**. Owner decision: a script copies them, the model reads a short vocabulary instead,
and a check proves the copies identical.

| file | job |
|---|---|
| `knowledge/design-system.json` | the list of canonical files every module carries in `assets/`, and where each comes from (edit the list, not the script) |
| `scripts/design_system.py install` | copies them byte for byte; `--start-deck` writes `module.html` from the frame if there is none; refuses to overwrite a differing file without `--update`; refuses anything inside the Android project (L21); writes `_factory/design_system.json` |
| `scripts/design_system.py check` | OK / MISSING / OUTDATED (the factory's file improved since) / CHANGED (edited in the module) |
| `references/vocabulary.md` | every composition, component, page and task class and every token, by name and when to use it |
| `scripts/test_design_system.py` | copy, catch, never-overwrite, Android refusal, the record is INTERNAL to the publisher — and **vocabulary completeness**: every class and token in the style files is named, nothing named is invented |

The completeness test earned its place on its first run: it found `.caption` in `gb_compose.css`,
which the hand-written vocabulary had missed. `course-tablet-publisher`'s `internal_globs` gained
`(^|/)_factory/` in the same change — the expert-edit build record already lived there and was not
covered. `anatomy.md` and `tokens.json` stay: read only when a component itself is being built or
changed, or when a value itself is the question.

## The factory's own files pass the strict check — 2.11.2 (2026-09-30, Phase 5 step 11c)

Until 2.11.2 the factory's own shared files failed `audit_ui.py --strict`, which meant every
correctly built new module failed its sign-off on files it did not write. Owner decision: fix at
the source, never teach the check to skip files. 128 raw chrome colour uses in four files
(`gb_compose.css` 8, `gb_shell.css` 10, `course-module-ux/assets/gb_run.css` 108,
`course-task-ux/assets/task_complete.css` 2) became 78 named custom properties in each file's own
`:root` — prefixes `--cmp-`, `--shl-`, `--run-`, `--task-` — holding the exact text that was inline.
They are file-local, not canonical tokens: each file keeps working on its own, and the canonical
set (and `references/vocabulary.md` §8) did not grow by 78 names nobody builds with.

Proven identical three ways: (1) putting each token's value back reproduces every original file
exactly; (2) specimen pages with an element for every selector those files style, opened before
and after in headless Chrome — 0 of ~464,000 computed values differ; (3) the same pages'
screenshots are identical pixel for pixel. A deliberate one-shade change to one token was caught by
both (2) and (3). `test_design_system.py` now asserts the strict check passes on a freshly set-up
module, so this cannot quietly return.

## Cascade layers; flat, no AI slop — 2.151.0 (2026-12-01)

The deck stylesheets declare their layer order at the top and keep every rule in a layer, with state (`.cur`, `.lit`,
revealed) last, so a template's look can never out-rank where the slide is. `gb_upgrade.css` is folded into the files
it patched and deleted; no `!important`, no hashed `--up-*` tokens, no version stamps. The zoom, kit and module sheets
load with `@import url(...) layer(...)`. Flat look (owner: "professional and modern with no AI-slop"): no side stripes,
soft shadows, glows, gradients, recap top rule or decorative pills; only the current step's number is filled.
`test_design_system.py` fails a missing layer order, a rule outside a layer, `!important`, a state class outside the
state layer, a position selector that sets a colour, and a side stripe anywhere in the plugin. `@layer` needs Chrome 99
(tablets 156, projector 155). Notes: `_claude/release-notes/css-layers.md`.

## The highlight follows the step — 2.150.5 (2026-12-01)

`gb_layouts.css` marked step 1 by its place - the procedure card and the filled number on `li:first-child` - at every stop,
and out-ranked the amber `.cur` look (IT M01 s08). The number now fills on `li.cur`, the procedure card is gone, and the
current step's words go navy. `gb_compose.css`: no amber top rule on every second summary block. No rule marks a line or
block by its position; `audit_deck.js` fails one that looks selected at rest (course-module-ux).

## One shape source, legacy photo records — 2.150.2 (2026-11-30)

`layout-templates.json` shapes now names what a teaching slide is (`not_teaching`) and says that the script check, the
deck check and the gold-standard scorecard all read it; `slide_mix.teaching()` / `built_teaching()` are the one test
(an activity with its own figure is a teaching slide). `slide_mix.shows_of()` reads a photo record's legacy `"seen"` when
it has no `"shows"` (every course before 2.148 failed S2), and `slide_mix.py migrate-shows <course>` writes `"shows"`
from `"seen"`. Budgets `worked_beside` 55 / `worked_band` 75 measured with `measure_word_budgets.py`. The
reference-table and three-content-blocks entries name the per-line `"photos"` map. Shapes gained `text_only_max_share`
0.2 and `text_only_neighbours` 0: `slide_mix.mix` reports `text_only` and `text_pairs` from each screen's `"pic"`;
`slide_mix.PICTURE` (a picture on a built slide), `refers_to_picture()` and `picture_carrying()` are the shared tests.
## An earlier factory version is not a hand edit — 2.150.3 (2026-11-30)

`scripts/design_system.py`: `states()` called a module's design file CHANGED unless it matched the module's record - so a
copied course, or a file the record never knew (`n2d.js`), was "edited inside the module" until `install --update` was run by
hand (IT test rebuild, bugs 8 and 17). `knowledge/design-system-history.json` holds the sha256 of every version each design file
was ever shipped in (git history, the minified engines too); a file that matches one is OUTDATED, which `build_module.py`
(`ensure_design`) puts right by itself with one line. No factory version matching = a real hand edit = CHANGED, still stops the
build. After changing any design file run `python design_system.py history` (needs the factory's git checkout);
`test_design_system.py` fails until the current hash is in it. Tests: `test_design_system.py` (`history_part`).

## Drill, compare-two and the text-only worked example — 2.150.1 (2026-11-30)

`gb_upgrade.css`: the quick-fire cards off the current one are `visibility:hidden` after their slide-out (the compiler marks
them `data-alt-face`), so the collide audit no longer reads the stack as words over words; the answer is `--lt-steel`
(the light blue was 2.65 : 1 on the white card). The compare-two box numbers are at the 12.5 px reading floor. A worked
example with no picture centres its steps in the body - its blueprint is one text area, not a column beside a missing
picture. The room's answer parts are rows at the body size (they were side-by-side columns of small type, IT M01 s04); a
text-only slide may grow its type to `--lt-fs-max` 44 px (gb_fit.js); a text-only scenario uses the body's width. A wrong
choice's red words are `#8c1c14`, 4.5 : 1 through its 0.75 fade. `gb_compose.css`: a ground photograph covers the slide
(`object-fit: cover`, its record's focus as `object-position`); a framed one and the zoom view stay whole. A words-only slide
still short at its largest type spreads its blocks (`.lt-spread`, set by gb_fit.js). `scripts/fill_estimate.py`: a words-only
slide's fill estimated from its words before any build (pure function, `test_fill_estimate.py`) - for the script check.

## Shape classes from the grids — 2.148.0 (2026-11-30)

`scripts/slide_mix.py`: a slide's shape class is worked out from its blueprint's grid in `knowledge/blueprints.json`
(where the picture slots sit against the words; a mirror is its base's class), so two template names with one shape are
one class - 19 of the 43 slide variants are `words-beside-picture`. It also gives each slide's kind of visual, judges a
photograph's `"shows"` against its slide's words, and reads a module's mix. The rules and numbers are
`knowledge/layout-templates.json` `"shapes"` (max_share 0.5, kinds_min 4 from kinds_from 8, the templates to promote) -
convention, not evidence, so settings. `templates/gb_layouts.css`: a photograph across the slide (`.lt-across`) is
`object-fit: cover` - drawn whole and moved by its focus point it left a 390 px empty band (IT M01 s01); a lead line over
labelled lines spans the two columns of `figure-top`. Tested in `scripts/test_slide_mix.py`.

## The task slide's tablet and chips — 2.103.1 (2026-11-05)

`templates/gb_upgrade.css`, the `task-launch` template: the row is the body's height (`grid-template-rows:minmax(0,1fr)`)
and the tablet fades in (`lt-fade`) - rising, it started 19 px below the body's edge and the L54 drawing check found it
cut off on every task slide; long words stretched it 99 px past the slide. The chips are `clamp(14px,2vmin,18px)` - they
were 12.2 px at 1280 x 720, under the 12.5 px floor. Tested in `course-factory/compile/scripts/test_compile_module.py`.

## The picture's box — 2.111.0 (2026-11-06)

`knowledge/layout-templates.json` `"boxes"`: a picture beside words is one of four boxes - text-wide, even (the
default), picture-wide, picture-large (40, 45, 58, 65 % of the width) - with each box's words budget and the share a
picture needs by the names it shows. The compiler's `compile/scripts/layout_fit.py` chooses the box, the words' parts,
the stage, or says to make the picture another kind; `gb_layouts.css` needs nothing new (`--lt-text` takes any share).

## The blueprints — 2.91.0 (2026-11-03)

`knowledge/blueprints.json`: every slide template and variant and every task screen as slots of six kinds (Title, Text,
Info, Picture, Animation, 3D) on a grid, what fills each, and its live reference. `scripts/blueprints.py` writes the
empty catalogue `design/template-blueprints/index.html` from it and checks it (`--check`); `scripts/test_blueprints.py`
holds the file, the catalogue and the references in `design/slide-templates` and `design/task-templates` together.

## Seven templates for kinds of information — 2.90.0 (2026-11-03)

`knowledge/layout-templates.json` names seven more templates - worked-example, true-false, scenario, name-parts,
key-numbers, before-after, drill - and long-explanation's `points` variant, and holds the owner's "picking" table: which
information gets which slide. `templates/gb_upgrade.css`: the true-or-false answer marked by a class (`button.ok`, not
the button's value), the quick-fire seconds from the slide (`--qf-s`), numbered spots on a framed picture (name the
parts), the worked example, the choices and the say-it drill on the light ground, the why of a true-or-false stacked.
The reference deck `design/slide-templates/` carries the same files.

## The compiler writes the upgraded bodies — 2.89.0 (2026-11-03)

`course-factory/compile/scripts/compile_module.py` now writes, for the classes of vocabulary §0b: the summary that opens
card by card (`lt-ask4`), the task slide (`lt-task2`, the chips, `task_tablet.png` when the exercise has no photograph),
step boxes for numbered steps with no picture (`lt-steps`), a comparison's boxed lines (`lt-boxes`), the two-column large
figure (`lt-duo`, build sheet `"figure_b"`), photo spots and a split photo's zoom (`lt-spots`, `lt-zoom`). New here:
the rules those bodies needed on the light ground and without an illustration (step boxes), the tap mark's words from
its `data-label`, the tablet render and the exercise photograph filling the task slide's picture box, compare boxes that
follow the card's name. `task_tablet.png` (`resources/brand/`) is a still of the tablet scene with its screen's words
left out; `design-system.json` ships it.

## The upgraded templates and the brandbook's colours — 2.88.0 (2026-11-03)

The owner approved, in the template gallery, a new body for every L61 template, six learning layouts and quick drills,
and ruled out flat line drawings as pictures (L67). This skill now owns:

- `templates/gb_layouts.css`, last block: Blue as the one accent, dark and photo slides on Navy (never Pitch Black),
  the NA pattern behind opening, task, check and summary slides and the start screen. `--lt-deep` is Navy.
- `templates/gb_upgrade.css`: the upgraded bodies (vocabulary §0b), every colour a token in its own `:root`, nothing
  tied to one slide's stop number. Made from the gallery's six proposal files; the flat-drawing animations of the
  three-blocks slide are left out (the live scene replaced them).
- `knowledge/design-system.json`: ships `gb_upgrade.css`, `gb_steps.js` (course-module-ux), `gb_scene.js`
  (course-visuals/scene) and the two pattern files.

The compiler loads `gb_upgrade.css` and `gb_steps.js` in every deck; neither changes a slide that does not use the new
markup. `design/slide-templates/` is the reference, built from these files only. `scripts/test_design_system.py` checks
the grounds, the pattern's places, that no rule names a stop number or a slide id, that no flat-drawing motion is left,
and that `gb_steps.js` is valid.

## The logo's gap — 2.84.1 (2026-11-02)

The owner: the logo was padded on the right but close to the top; it should be padded the same both ways. Measured on the
compiled slides at 1280 x 800, the artwork stood 64 px from the right edge and 14 px from the top. The official file
carries the brandbook's clear space inside its own box (X = 2/3 of the symbol's height: artwork x 143-757, y 142-606 of
900 x 747, symbol 214 units tall), and the box let that space run off the top of the slide, so the top was also under X
(about 26 px there).

`templates/gb_layouts.css` now places the artwork with one gap, `--lt-logo-gap: min(6vmin, 48px)`, from the top and the
right. Tried on the real slides at 1280 x 800 and 1024 x 768 first: 64 px both ways lines up with the slide margins but
brings the logo within about 14 px of a figure panel under it; 32 px moves it past the content edge and onto the photo
slide's full-screen button. The logo's size is unchanged. The photo slide's full-screen button (`gb_zoom.js`) moves from
the logo's corner to just under the artwork.

`course-factory/compile/scripts/test_compile_module.py` (L62 block) checks that the top and right both use the gap less
the file's own margin and that the gap is never under X at either classroom size; it fails on 2.84.0.

## Known gaps

1. **Not eval-tested.** No `evals/` directory, consistent with the rest of the family — and the
   same real gap the others record.
2. **Anatomy is deck-only — still open after the 2026-09-10 wiring.** The header band, card,
   zoom and takeaway specs come from decks. **Task screens and handouts have no visual anatomy
   here**, and `course-factory` step 8 therefore covers the deck's visual layer plus the shared
   token set only. Do not claim this skill defines a task or handout visual standard; it does
   not yet. Settling whether the measured task and handout palettes are intentional design or
   more drift (see *Deliberate omissions*) is the next piece of work.
3. **The `--warn` conflict is unresolved.** Across all 85 stylesheets `--warn` is `#B4453A`
   (a red) in 7 files and `#b8791a` (an orange) in 5. Those mean different things. The
   reference says red; the skill follows it, but the orange files were not investigated.
4. **No contrast verification of the token set itself.** The canonical pairs are recorded as
   used, not proven to pass WCAG AA on every ground they appear on. `course-module-ux` owns
   measurement; this skill hands it values. Someone should close that loop.
