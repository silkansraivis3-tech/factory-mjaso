# The deck vocabulary - every layout, part and token, and when each is used

**Read this instead of the style files.** They are copied, never read: `scripts/design_system.py install <module folder>`
puts every file of `knowledge/design-system.json` into the module's `assets/` byte for byte, and
`scripts/design_system.py check <module folder>` proves the copies are still identical. `scripts/test_design_system.py`
fails if a class in `deck.css` or a token in `tokens.css` is missing here, or is named here and does not exist.

The writer picks one layout per slide from the approved library and its settings (the script's "layout", "side",
"share", "tone"); `compile/scripts/deck_render.py` fills exactly that and never draws a layout that is not approved
(`knowledge/layout-templates.json` "layouts"; proposals wait in "candidates"). The approved look, every layout with its
settings side by side: `design/layout-preview/index.html` in the factory repository. Nobody writes deck HTML by hand.

## The files

| File | What it is |
|---|---|
| `tokens.css` | the brand values - the only place a colour, the typeface or a radius is written; loaded first on every page |
| `deck.css` | the deck: its frame (landing, controls, overview, cue) and its layouts |
| `gb_deck.js` | the deck engine; on every page also the full-screen picture viewer and the drawing fit |
| `raleway-variable.ttf` | Raleway, bundled so it works offline (`tokens.css` loads it) |
| `gb_page.css` | document pages and the frame of task pages |
| `novikontas_logo.svg` | the landing screen |
| `task_tablet.png` | a task slide's picture when the exercise has no photograph |
| `na_pattern_on_light.svg`, `na_pattern_on_navy.svg` | the brandbook pattern on task screens |

The task, simulator and figure files in the list (`gb_task.css`, `gb_task.js`, `gb_answer.css`, `gb_task_look.css`, `gb_lab.js`,
`gb_lab_navy.css`, `gb_lab_white.css`, `gb_answer.js`, `gb_interact.js`, `gb_interact.css`, `kbd_escape.css`,
`kbd_escape.js`, `task_complete.css`, `task_complete.js`, `gb_sim.js`, `gb_sim.css`, `kit.js`, `kit.css`, `kit3d.js`,
`kit3d.css`, `n2d.js`, `n2d-things.js`, `n2d.css`) belong to course-task-ux and course-visuals.

## The layouts (one per slide: `.slide` plus `.L-<name>` and `data-layout`)

| Class | Shows | Needs |
|---|---|---|
| `.L-photo-full` | the photograph is the slide; title and a line on a solid block (`.cap`) in a bottom corner | a photograph 1.3 wide or more |
| `.L-section` | opens the module or a part: its photograph on half the slide, or (share most) as the ground with the title on a `.cap` | a photograph |
| `.L-pins` | numbered pins (`.pin`, in percent of the photo) on a photograph held in a box of its own shape (`.pinbox`), their names beside it (`.legend`), one per Next | a photograph and "spots" |
| `.L-figure-stage` | one drawing or 3D scene fills the slide, its numbered `.legend` in a row under it | a drawing or 3D scene |
| `.L-steps` | a photograph or drawing beside its numbered `.steps` (or `.pts`) | a picture |
| `.L-compare` | the slide split into two or three photographs edge to edge (`.cols`, each a `.col`), each one's `h3` and line on a block (`.lab`) at its foot | "tiles" |
| `.L-number` | the photograph as ground, one value very large (`.big`) on a solid block (`.cap`) over it; data-side the block's side, data-share its width | a number with its unit in the first line |
| `.L-table` | a short table (`.tbl`, from "a \| b \| c" lines) beside its picture | table lines |
| `.L-case` | the headline band: the photograph is the ground, a `.band` across the full width (white, or Navy when dark) carries a claim to vote on (`.claim`, `.vote` buttons, the right one `.ok`) or a question (`.ask`, `.opts` / `.opt`, lettered A, B, C), the answers beside the words; on the last Next the right one fills green, the others fade, and the `.answer` shows | "claim", "choices", or "ask" + "reveal" |
| `.L-band` | a panoramic photograph across the slide, the stages of a sequence in a row (`.steps`) under it | a wide photograph |
| `.L-task` | a task: its `.code`, title, `.meta` (how long, how many questions, alone or in teams), what to do, the photo or the `.tablet`; `.act-now` is the classroom app's hook | a task slide or room activity |
| `.L-recap` | what to take away, numbered `.steps` across the slide, each over the question it answers (`.asks`) | "recap" (and "asks") |

The writer's settings, on the section: data-side (left or right - the picture's side), data-share (third, half or most
of the slide), `.dark` (the Navy ground; light by default) and data-items (how many lines, pins, pictures or stages).
`.side` marks a layout drawn with its picture column. `.solo` is a number slide without its picture; `.dense` sets the
words smaller when there are more than the layout holds - never under 22 px at the tablet. A slide never scrolls: the
engine steps the words down to that floor if they still do not fit, and the audit reports what is left. Variety is
measured, never forced: the compile notes two neighbouring slides in one layout, and one layout on more than about a
third of a module.

## The parts of a slide

- `.slide-kind` - the small line over the title: kind, module, slide n / total. The `h2` is the title.
- `.pic` - the picture's box: `.photo` (a photograph, Navy behind it, bleeding to the slide's edges), `.panel` (a
  figure-kit drawing on Navy), `.sheet` (a drawing on its white sheet). A drawing sits in a `.fill` box.
  `.cap-line` is a credit line where one must show.
- `.words` - the words' column: a `.lead` line, then `.pts` (points) or `.steps` (numbered); a `.note` is smaller.
  A term before ": " is bold. `.lt-sep` is the hidden " | " between table cells, so a row still says its approved words.
- Stepped reveals: every line carries `data-k`; Next lights one stop at a time - the line now `.cur`, the ones before
  `.lit`, the rest faint. `.reveal` waits hidden until its stop (the answer, the names of pins). A figure that steps
  with its lines (`data-i`) keeps them unmarked and lights them itself. `.picked` is what the room tapped.
- A 3D scene: `.gb-fs3d` is its box, `.gb-fs3d-btn` the button that fills the screen with it (`.gb-fs3d-on` while it
  does; `html.gb-fs3d-faked` where the browser has no full screen of its own). `.gb3d-lbl` is a tappable label on the
  scene, `.gb3d-on` the one picked.
- `.kit-tap` is a control drawn inside a figure; on a slide it keeps the 44 px touch target.

## The frame

`#landing` (`.landing-card`, `.brand-chip`, `.landing-rule`, `.landing-mod`, `.landing-title`, `#startBtn`,
`.landing-hint`, `.landing-links`; `.gone` once started), `#progress`, `#blockTag`, `#chrome` (`.cbtn` buttons,
`#btnPrev`, `#btnNext`, `#counter`; `.idle` fades it), `#overview` (`.on`; `.ov-head`, `.ov-grid` of `.ov-item` with
`.n`, `.t`, `.k`; `.fbtn` closes it - on a slide `.fbtn` is a figure's own step button, `.primary` its Next), `#cue` (`.on`; its `.tag`), `.gbt-topback` (the Android Back hook), `#stage`.
`body.dark-active` while a `.dark` slide is on screen; `.active` is the slide on screen.

## The tokens (`tokens.css`)

Brand: `--navy`, `--blue`, `--blue2`, `--steel`, `--ink`, `--grey`, `--white`, `--amber`, `--amber-ink`.
Grounds: `--paper` (the slide), `--deep`, `--deep-2`, `--deep-3`.
On a light ground: `--dim-l`, `--faint-l`, `--line-l`. On a dark ground: `--txt-d`, `--dim-d`, `--faint-d`, `--line-d`.
Washes: `--blue-wash-l`, `--blue-wash-d`, `--amber-wash-l`, `--amber-wash-d`.
Meanings: right `--good`, `--good-d`, `--good-wash-l`; wrong or hazard `--warn`, `--warn-d`, `--warn-wash-l`; cold
`--cold`; an alarm `--alarm`. Text on a filled surface: `--on-blue`, `--on-navy`. The figure kit's alarm:
`--kit-alarm`, `--kit-alarm-ink`, `--kit-alarm-wash-d`, `--kit-alarm-wash-l`.
Flat by rule: `--sh`, `--sh-d` are none. Radii `--r-l`, `--r-m`, `--r-s`. Type `--font` (Raleway), `--mono`.

## What the deck never has

No side stripes, no drop shadows, no gradients, no pills or chips, no icon circles, no cards for their own sake, no
`!important`. A state marks a whole element. `test_design_system.py` and `test_deck_render.py` pin these.
