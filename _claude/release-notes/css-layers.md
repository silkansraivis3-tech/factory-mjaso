# CSS layers: state always wins, the patch file gone

Branch `claude/css-layers-12296d`, on `claude/fix-2150-integrate` (2.150.5). For the parent to record as a release
(suggested: minor - the deck's cascade and the compiler's head change).

## What changed and why

The IT M01 s08 bug (step 1 carded at every stop) came from one structural fault: a template's selector could out-rank
a state class (`.cur`, `.lit`, `.on` ...) on specificity, and `gb_upgrade.css` patched each case with `!important`,
hashed tokens and version-tagged comments. Now the cascade decides it.

- **Layers.** `@layer tokens, base, components, templates, state, motion;` declared first in `gb_tokens.css` and at the
  top of each deck file. `gb_shell.css` = base, `gb_compose.css` = components, `gb_layouts.css` = templates. Every rule
  that names a state class (`.cur .lit .on .open .picked .hot .low .done .active`, `[data-last] [data-reveal]
  [data-running] [data-at]`, `aria-pressed`) is in an `@layer state` block at the end of its file; reduced motion is
  the last layer (`motion`), with no `!important`.
- **The other sheets join the cascade.** Unlayered sheets beat every layer, so the compiler now imports the zoom viewer
  and the kits (`gb_zoom.css`, `kit.css`, `kit2d.css`, `kit3d.css`, `n2d.css`) into `components` and a module's own
  sheets (build sheet `"styles"`) into `templates`: `<style>@import url("../assets/kit.css") layer(components);</style>`.
  Left unlayered they flipped ~20 fights our more specific selectors used to win (kit panel background, figure gap,
  zoom button place) and module sheets could hide a state. The tablet packager (`package-core.mjs`) follows `url(...)`,
  so the files still ship; `audit_ui.py` now reads imported sheets too; the kit studio builds its head the same way.
- **`gb_upgrade.css` folded and deleted.** Its template bodies are in `gb_layouts.css` (templates layer), their states in
  its state layer, in the same order. Its 69 hashed `--up-*` tokens are named tokens in `gb_tokens.css` (`--lt-navy-45`,
  `--lt-green-ink`, `--lt-wash` ...; `#4fd6a0`/`#ff8c82` reuse `--good-d`/`--warn-d`), with the template tokens that were
  in `gb_layouts.css`.
- **Dead rules dropped** - a class neither the compiler, the deck scripts nor any of 89 built decks (IT, IGF, PM,
  Drošības) ever writes: the proposal bodies `.lt-rail .lt-blocks/.lt-blk/.lt-show .lt-3d/.lt-read .lt-ill .lt-qfig/
  .lt-qcol/.lt-think/.lt-ans .lt-pts .lt-concl .lt-edge .lt-pill .lt-alarm .lt-meter .dev`, and compose's hand-built
  quiz vocabulary `.quiz .q-* .warnbox .bigcall .bigq .ans-grid .photo-badge .act-note .srcline .landing-note`
  (`design/slide-templates/` keeps its own copies). `vocabulary.md` updated.
- **No emphasis by position.** No position selector paints a line, card or block except a table's rows and cells; the
  three heading-by-position rules left (text-only lead, a block's first line, a card's first lead) are pinned in the
  test until the compiler gives the heading line a class (see "left").
- **Comments**: every version number, date and owner stamp removed; the plain reason kept.
- **The `!important`s**, one by one: the reduced-motion ones are the `motion` layer; `#landing` wins as a template; the
  breathing photograph (`lt-kb`) now excludes what must hold still (`:not(.lt-zoom)`, `img:not([data-ph])`, not on
  name-the-parts) instead of being overridden; `.lt-ask2`'s size by a selector of the template's own weight; the rest
  were not needed.

## Rendering: unchanged except where it was wrong (and the stripes, on purpose)

Proof: every built deck (58: IT 2.150 TEST M01-M07, IGF Advanced M01-M30, PM M01-M04, IT M03 with a find-it drill,
Drošības 17 untemplated), every Next stop, 37 computed properties + geometry of every element, old CSS vs new CSS on the
same compiled HTML (headless Chrome 1280 x 800). Remaining differences, all intended:

- a state now shows where a template look hid it: the done/current step number of a worked example on the light ground
  (green / blue), the room's own-turn row's blue border when current, a done point's number on dark, a revealed wrong
  choice's letter;
- a template rule that lost to a more specific compose rule now applies as written: a worked example's room answer
  without the dark answer-card frame (PM M02 s13 - the template's own comment says that frame is not for it);
- the current line keeps its own weight (no semibold): in templated decks the template's weight always won, so nothing
  changes there; untemplated (Drošības) and box lines lose the semibold - the mark is the wash, ring and bar, and
  nothing re-wraps when a line lights;
- the side stripes removed (below);
- kit figures mid-animation differ between any two runs (noise, same values when explained rule by rule).

Found and fixed on the way, each a fight the old cascade settled by specificity and the layers would have flipped: the
kit panel's transparent ground and figure gap, the zoom button's place (kit and zoom sheets now in `components`); the
light recap's number chip, the photo column's carousel shown whole, the photo lead's line height (now said in the
template itself).

## No AI slop: the side stripe is gone (owner directive)

What reads as generated UI in 2025-26, from design-community catalogues and reviews (heuristics, not research - several
are vendor checklists; no single trait proves anything) and the factory's own experience:

1. **A coloured stripe down the left (or top) edge of a card, callout or line** - called the most recognisable signature
   of generated UI; one survey counts an edge stripe on 13 % of sites.
2. Everything boxed in rounded white cards with a soft shadow on a grey ground ("the canonical AI card").
3. The same large radius on every element.
4. Purple-to-blue gradients, gradient borders and gradient text; glassmorphism (blurred translucent panels).
5. Pill badges and status dots on everything, whether or not they say anything.
6. An icon in a tinted circle on every item; emoji as icons.
7. Hero + three "feature cards" in a row; uniform spacing; one stock sans in the same weights everywhere.
8. A bold coloured label followed by a sentence ("Key point: ..."); decorative numbers in circles.
9. Several saturated accents at once; generic copy.

Sources: [How to detect AI slop in your design](https://github.com/Laith0003/ux-skill/wiki/How-to-detect-AI-slop-in-your-design),
[Anti AI slop ban list](https://github.com/Laith0003/ux-skill/wiki/Anti-AI-slop-ban-list),
[impeccable - anti-patterns](https://www.mintlify.com/pbakaus/impeccable/concepts/anti-patterns),
[Spot the slop: a UI designer's guide](https://world.hey.com/kostac/spot-the-slop-a-ui-designer-s-guide-to-fixing-ai-defaults-4c448c9c),
[AI design slop: overused UI patterns (2026)](https://noqta.tn/blog/ai-design-slop-overused-ui-patterns-fix-2026),
[Gigazine: design slop](https://www.gigazine.net/gsc_news/en/20260423-design-slop),
[7 tells that a UI is AI-generated](https://pages.thefountaininstitute.com/posts/7-tells-that-a-ui-is-ai-generated),
[The purple prison of AI frontends](https://www.youware.com/blog/how-we-escaped-the-purple-prison-of-ai-frontends),
[Built In: AI makes bad design look good enough](https://builtin.com/articles/ai-design-slop-era).

**Removed in my files (31 stripes, `templates/*.css`):** `.copy .box` (and `.alt`, and the template's tint) is a fill
only; `.card.key/.step/.warn/.good` (deck) and `.card.key/.step/.hot/.good/.warn` (documents) show their meaning in the
whole outline; `.ans`, `.law`, `.fin`, `.crit`, `.stop`, `.takeaway`, `.act-now` lost their side bar (fill and/or a full
1 px border, all corners rounded); the split photo's lead lines lost their amber rule; the true-or-false claim lost its
blue bar; the two-column figure card lost its blue top band. State: the current line was "wash + ring + amber bar", now
wash + ring around the whole line; the current point (`.lt-points li.cur`) a full ring instead of a left inset; the
current table row is the whole row lit, no bar in its first cell. Amber still means "where we are now";
`audit_deck.js` "mark" compares background, left border, shadow and outline together, so it passes unchanged.

**Test:** `test_design_system.py` "no stripe down one side" fails on any rule in `templates/*.css` that sets a left
border (or its colour) or an inset shadow with a sideways offset (a CSS-triangle arrow is the one exception). It finds
31 in the old files, 0 now.

**Not mine, still striped** (the owner's two examples are here): `course-task-ux/assets/gb_answer.css` (8 - the "Not
right." feedback card, the chosen answer), `gb_task_look.css` (6), `gb_interact.css` (5). The same test, pointed at the
design system's whole file list, would catch them; it is scoped to my folder so it does not fail on files another
session owns.

### Second pass (owner: "remove the left side stripes everywhere ... professional and modern with no AI-slop")

Flat, editorial, brandbook - Raleway, the brand palette, hairlines; type and spacing do the work:

- **Shadows:** `--sh` / `--sh-d` are `none` (cards, trio, insets, photo strip, task photo); every literal drop shadow
  gone (two-column cards, step boxes, live-scene and picture boxes, compare boxes, vote buttons, why card, number
  cards, quick-fire cards, summary card, landing chip, start button, progress-bar glow). The marker on a photograph
  keeps its white ring; the zoom ring keeps the dimming of the rest of the photo.
- **Gradients:** the Navy panel glows (figure panel, two-column figure, reading-with-figure, live-scene box), the recap's
  two radial glows (dark and light), the recap card's fade, the number cards' face, the detector screen, the landing
  glows and the summary's light sweep are flat colours. Kept on purpose: the photo scrims and the scenario/picture
  caption scrims (they keep words readable on a photograph), the brandbook pattern's fade, the meter's safe-to-alarm
  scale, the dashed blank of a name-the-parts line.
- **The recap's top rule** across every card (and its draw-in animation) is gone; the summary card's rule too.
- **Pills:** the task's facts are plain words in a row; tabs, name tags, photo labels, meter status, slider sides and
  the landing chip are small rectangles (4-8 px), not capsules; the recap's "Next" is a line with an arrow.
- **Numbers:** plain figures - procedure numbers, worked-example and step badges, points, compare boxes, name-the-parts,
  legend, photo-strip, card numbers, the recap's `01`, part tabs. Only the step now is filled (its state); a step done
  turns its figure green (dark ground) / keeps Navy on light, with the row's own fade. Numbers that sit ON a picture
  (3D tags, photo spots, tile numbers) keep a plate so they read over the image.
- **Tinted icon circle** (the summary's tap hint) and its ping ring: gone; the module check's glowing end station: still.
- **Outside the decks:** the handout's cards (`additional_materials.py`), the script review page's instruction box and
  step list (`content_script.py`), the architecture page's verbs (`make_architecture_page.py`) and the tablet preview's
  file list (`course-tablet-publisher/scripts/preview.py`) lost their side bars. `deck_mark.html` is the audit's
  negative fixture (the old look that must fail) and stays as it is.
- **Plugin-wide test** (`test_design_system.py`, `plugin_side_stripes`): every .css/.html/.py/.js/.mjs under
  `plugin/skills` - a left border over 1 px, an inset shadow with a sideways offset, or a thin `::before`/`::after` bar
  pinned to the left edge. It finds 30 in the old snapshot, 0 now; `course-task-ux` is skipped (`STRIPE_SKIP`) and still
  holds 19 - drop it from the list when that session lands.

**IT M01, measured before and after the second pass** (run_audits twice each, 1280 x 800 and 1024 x 768): contrast PASS
-> PASS (a done number in green on a faded light row was 4.41 : 1 on the first try - now Navy); every deck total equal
(low, small, spill, tap, collide, scroll, mark: 0; over-filled slide 22 at 101 % in both); type medians identical; the
only fill that moves is slide 24, the recap, 81 -> 80 % (1280 x 800) and 85 -> 84 % (1024 x 768) - its pill and chips
gone. Compose (REVIEW n=1), collide and motion verdicts unchanged.

Suites after the second pass: `test_design_system.py` 104/0, `test_fill_estimate.py` 6/0, `test_audit_deck.py` 12/0,
`test_audit_contrast.py` 14/0, `test_run_audits.py` 29/0, `test_fit_gate.py` 20/0, `test_compile_module.py` 633/0,
`test_additional_materials.py` 48/0, `test_content_script.py` 388/0, `test_publisher.py` 43/0.

## The numbers

| deck stylesheets | before (5 files) | after (4 files) |
|---|---|---|
| lines | 2,598 | 2,460 |
| rules | 1,262 | 1,127 |
| `!important` | 21 | 0 |
| hashed `--up-*` tokens (uses) | 69 (156) | 0 |
| version / date stamps in comments | 76 | 0 |
| side stripes (`templates/*.css`, with `gb_page.css`) | 31 | 0 |
| state rules outside the state layer | ~190 in 5 files | 0 |

**IT M01, built before and after** (`build_module.py --module 1 --draft --full` on copies under `C:\rvt\css-layers\`):
run_audits per slide, 1280 x 800 and 1024 x 768 - all 25 fills and type medians identical; over-filled: slide 22
(a05) 101 % at 1024 x 768 in both (the course's own words); deck, collide, compose, motion, contrast verdicts identical.
The first after-build showed two new contrast misses - the revealed wrong choice's letter on the light ground took the
dark ground's coral tint (4.46 : 1); its light-ground rule now keeps the pale wash it always had, and contrast passes.
A 1024 x 768 "svgSmall" on a05 in that build was load noise (not in two clean re-runs, nor on identical HTML).
Both builds FAIL the same draft-only gates (unapproved script words, course pages, package) - expected for `--draft`.

**Tests:** `test_design_system.py` 103/0 (new: layer order first in each file, every rule in a layer, no `!important`,
no state class outside the state layer, no position selector that paints, no side stripe, no patch file shipped);
`test_fill_estimate.py` 6/0; `test_audit_deck.py` 12/0; `test_audit_contrast.py` 14/0; `test_run_audits.py` 29/0;
`test_fit_gate.py` 20/0; `test_compile_module.py` 633/0.

## Files outside my list that I touched (for the merge)

- `compile_module.py`: only the `STYLES` line and the head's stylesheet lines (the `@import ... layer()` imports).
- `test_compile_module.py`: the checks that read `gb_upgrade.css` or looked for `<link ... kit*.css>` on a deck.
- `course-visuals/kit/scripts/studio.py`: its preview head's stylesheet lines, to match the deck's cascade.
- `course-module-ui/scripts/audit_ui.py`: one loader that also follows `@import url(...)`; `fill_estimate.py` a comment.

## Left

- **Heading lines marked by position** (pinned in `HEADING_BY_POSITION`): the text-only slide's first `.lead`, a
  three-blocks block's first line, a compare card's first `.lead` are bold/Navy because they come first. The compiler
  should give the heading line a class (e.g. `lt-head`); then the five selectors become class selectors and the list
  empties.
- **Task-page stripes** (`course-task-ux`): `gb_answer.css` (the owner's two examples), `gb_task_look.css`,
  `gb_interact.css` - 19 stripes. Point `side_stripes()` at the design system's whole file list once they are gone.
- Not touched (another session's files): the kits' own label pills and shadows (`kit3d.css` "label pills"), n2d's
  pictogram plates, gb_zoom's viewer. The same flat rules apply when their owners pass over them.
- Not re-run after the second pass: the 58-deck computed-style comparison (the second pass changes the look on purpose);
  IT M01 audits were re-run instead.
- Stale words naming `gb_upgrade.css` outside my files: `compile_module.py` comment at the upgraded-bodies section,
  `test_compile_module.py` `upgrade_part` docstring, `course-factory/compile/GUIDE.md`, `course-module-ui/SKILL.md`,
  `course-module-ux/assets/gb_fit.js` comment, the MANIFESTs.
- A course built before this keeps a stale `assets/gb_upgrade.css`; nothing loads it. `design_system.py install` could
  remove files that left the list.
- `design/slide-templates/` keeps its own copies of the old files (the reference deck); not touched.
