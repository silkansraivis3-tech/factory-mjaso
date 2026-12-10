---
name: course-module-ui
description: The locked LOOK of a course module - the one brand file (tokens.css - Inter, Navy, the meanings for right/wrong/hazard) every deck, task screen and handout draws from, and the deck's layouts (deck.css) that the compiler picks per slide from its picture. Use when building or reviewing the visual layer of a module - "what colour", "which typeface", "why does this module look different", "make it match Module 1", "the palette", "restyle this screen", "these two decks don't match", "the slides all look the same" - or before shipping any new deck. Course-agnostic. NOT fill, overflow or contrast measurement (course-module-ux), NOT task behaviour (course-task-ux), NOT the corporate logo and print identity (novikontas-brandbook), and never what a module teaches.
---

# The look of a module

> **Every reply to the operator** (L25): three parts as short points - **Done · Check now · Next** -
> in everyday words, for someone who knows nothing about IT. The full rule: `course-factory/SKILL.md`.

One NOVIKONTAS look across every course: Inter (the course font - owner's decision, 2026-12-10; Bold 700 titles, 400-500 body), Navy `#0A2463`, Blue as the one accent, flat and editorial - type,
hairlines and real pictures carry a slide; no shadows, gradients, side stripes, pills or icon circles. A slide is what
the instructor talks over: one strong visual and a few words; the talk is in the instructor notes.

Design is the person's (L26): tell them the risk first, then record their choice with `design_choices.py add`
(course-factory); it is never changed back.

## The files (copied, never read, never retyped)

    python scripts/design_system.py install <module folder>

copies every file of `knowledge/design-system.json` into the module's `assets/`, byte for byte;
`scripts/design_system.py check <module folder>` proves the copies are still the factory's. A module's copy is never
edited: a shared gap is fixed in the canonical file here; course-specific styling goes in the module's own stylesheet,
loaded after them. `references/vocabulary.md` names every layout, part and token and when each is used - read it
instead of the style files.

- `templates/tokens.css` - the brand values. The only place a colour, the typeface or a radius is written; every deck,
  task page, handout and figure reads these names (`var(--navy)`, never `#0A2463`). A value a screen needs and this
  set lacks is an owner decision.
- `templates/deck.css` - the deck: frame (landing, controls, overview, cue) and the layouts.
- `course-module-ux/assets/gb_deck.js` - the engine, the stepped reveals, the words' fit, the drawing fit and the
  picture viewer, one file.

## The layouts

Twelve approved layouts, each a different shape: photo-full, section, pins, figure-stage, steps, compare, number,
table, case, band, task, recap (`knowledge/layout-templates.json` "layouts"; the approved look:
`design/layout-preview/index.html` in the factory repository). The writer picks one per slide in the script with its
settings - side (left / right), share (third / half / most), tone (light / dark) - and
`course-factory/compile/scripts/deck_render.py` draws exactly that. A layout the owners have not approved is refused and
never drawn; a writer whose slide fits none proposes one in "candidates" with a sample slide, and it joins the library
once approved (and `deck.css` draws it). With no layout written, the compile picks one from the slide's picture and
says so. Variety is measured as notes: never one layout on two neighbouring slides, none on more than about a third of
a module.

A photo slide's text sits on a solid block, never on a gradient over the photo. Navy slides at most about a fifth of a
deck (a note, never a block).

## Checks

- `scripts/test_design_system.py` - the copies, the vocabulary, the brand values, no colour written in `deck.css`, no
  stripe down one side anywhere in the plugin, body text at least 22 px at the tablet.
- `course-factory/compile/scripts/test_deck_render.py` - which layout a slide gets and the markup contract.
- `scripts/audit_ui.py <course folder>` - a class the markup uses that no stylesheet defines, a `var(--x)` nothing
  defines (it voids the whole declaration), raw colours outside `:root`.
- The visual review looks at every slide: `course-module-ux/measure/scripts/review_sheets.mjs`.

## Boundaries

Not this skill: fill, overflow, contrast, tap size → `course-module-ux` · how a trainee answers → `course-task-ux` ·
logo, print identity, company brand colour → `novikontas-brandbook` (it wins on brand colour and typeface) · hours,
ILOs, build order → `course-factory`.
