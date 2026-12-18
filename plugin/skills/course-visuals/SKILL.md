---
name: course-visuals
description: >
  Decide WHAT REPRESENTATION TEACHES A CONCEPT, then source or build it. Use whenever a course
  screen needs a picture, diagram, schematic, animation, chart, cutaway or interactive figure —
  and to decide when it needs none. Owns the learning-need-first decision, the visual storyboard,
  the instructional-animation law (motion must explain a mechanism, flow, state change, sequence
  or cause and effect — decorative motion is rejected), the four-level asset pipeline
  (project → factory → internet → create), provenance and licence records, RIGHTS_REVIEW_REQUIRED,
  GENERATED_ASSET_REQUIRED, and the visual quality gate that asks whether a figure actually
  teaches. Trigger on "add a diagram", "animate this", "we need an image of", "make this visual",
  "draw the system", "this looks like generic AI slop", "find a photo of", "is this animation
  worth it", "storyboard the visuals", or any request for a graphic in a course. Course-agnostic.
  NOT the palette, typography or card styling (course-module-ui), NOT screen composition, fill or
  overflow (course-module-ux), NOT how a trainee answers (course-task-ux), and never what a module
  teaches.
---

# Course visuals — what representation actually teaches this?

> **Every reply to the operator** (L25): three parts as short points - **Done · Check now · Next** -
> in everyday words, for someone who knows nothing about IT. The full rule: `course-factory/SKILL.md`.

Technically working HTML is not the bar. A screen can validate, fit, contrast correctly and still
teach nothing. This skill exists because the default output of a language model asked for a course
graphic is a row of cards, three boxes joined by arrows, an icon, a gradient and something that
pulses — and none of those is a representation of anything.

**The acceptance test.** Point at any figure in a finished module and ask: *what can the learner do
now that they could not before?* If that sentence cannot be said out loud, the figure should not
have been built.

---

Design is the person's (L26): tell them the risk first, then record their choice with `design_choices.py add` (course-factory); it is never changed back.

## The one law: learning first, format second

**Never start from "what visual goes here". Start from what the learner must understand.**

1. **Name the learning need** — `decide/knowledge/learning-needs.json` lists the fifteen:
   physical appearance · location · internal structure · system relationships · flow · sequence ·
   state change · mechanism · cause and effect · comparison · hazard · trend · decision ·
   troubleshooting · procedure.
2. **Only then choose the representation** — `decide/knowledge/representations.json` gives the
   candidates for that need, what each costs, and how each behaves on a tablet.
3. **Record the decision** in the storyboard, including a decision of *no visual*.

**When the operator asks for a picture, the screen gets one (L26)** — this skill decides what kind
and where it comes from, never whether.

**Plain text is a valid outcome.** A definition, a limit, an exact regulatory phrase, a set point —
text carries those precisely and a picture only decorates them. Never add a visual to fill space or
to make a screen look finished. An empty area is cheaper than a misleading figure.

---

## L23 — a topic screen leads with the thing that shows it

For a topic screen, find the visual first: the source files and knowledge base, then a real photograph from the
internet, author it if it is structural, generate only when all of that comes back empty. A screen without a figure
is a declared decision (`data-novisual="<reason>"`), never silence. `scripts/check_visual_first.py --strict` enforces
this (does each topic screen have a figure, and does it come before the body text; authority
`knowledge/visual-first-rules.json`).

As many real photographs as possible (L52) — in the presentation and the trainee tasks; a drawing of real things gets
their real photographs beside it when the build sheet names `photo_row` or the figure's why is
real-thing-recognition (L57). Every drawing whole and clean (L54): nothing reaches past the frame, every label keeps
4 px clear — proven by `course-module-ux/measure/scripts/audit_drawing.js`, numbers in
`review/knowledge/visual-floor.json`.

**The figure carries the full point, no second copy in words.** A 2D figure whose parts are the slide's terms carries
each term's point too, in the short words under its part, so nothing is lost when the words go: the compiler then shows
the figure alone, large, and the slide's lines go to the instructor's notes (course-factory `compile/GUIDE.md`, "A drawing
that says every line"). Every word on the figure is fact-checked like a line: it says only what the line and its source
say.

### When this model cannot make the picture

Build the module as far as it goes, then **leave the request with it**.
`scripts/write_visual_handoff.py` writes one `VISUAL_HANDOFF.md`: a paste-ready prompt, every brief
in full, the destination path and mount line for each asset, and the verification command. Where the
agents are available, the factory spawns the work instead of writing a note — `visual-sourcer` to find;
to generate, the free Gemini-app route (`nano-banana:gemini-browser`, run in the main session because it needs the
browser) or, on the paid route, `nano-banana:image-director` — and the run continues. A module never stops because
one image is missing, and a missing image is never closed by inventing a schematic.

**Picture consent (L47).** In a course build the operator's one yes at Stage 2 sets the picture budget (count and
euros) and covers paid generation inside it; the free Gemini-app route (`gemini-browser`) needs no yes per picture.
Outside a course build, the person describes each paid picture and says yes to it. The count and cost are reported
every time; nothing is generated past the budget without a new yes. The picture order for every slot: a real photo from
the web (any licence, credited in the lightbox), then a generated picture (any subject - a person checks it), then a 2D /
3D figure, and only then a photo to take (a 3D scene is for what is genuinely spatial - about 1 to 3 a module, a
recommendation only). A real photo still missing
is listed in `PHOTOS_TO_TAKE.md` - a list, never a stop and never a question to the operator.

---

## Pick the mode, then read one lane

`decide/GUIDE.md` (what a concept should look like; the storyboard) · `source/GUIDE.md` (finding or creating the
asset; licences, provenance, rights) · `review/GUIDE.md` (judging whether a built visual teaches). Load only the lane
the task needs.

Not here, point at them: palette and styling → `course-module-ui` · composition, fill, overflow, the deck →
`course-module-ux` · how a trainee answers → `course-task-ux` · hours, ILOs, build order → `course-factory` · what a
module teaches → the operator's sources (L4).

The division that matters: **`course-module-ui` owns how a page looks like a NOVIKONTAS page.
This skill owns what the picture on it should be.** A figure obeys the token set; the token set has
no opinion on whether the figure should have been a photograph.

---

## The animation law — L13, and this skill owns it

> **Animation is instructional only when it explains movement, flow, state change, sequence,
> mechanism, cause and effect, spatial relationship, progression over time, or system response.**
> **Decorative motion is not instructional animation.**

Every substantial animation answers all four questions **in the storyboard, before it is built**:

1. **What changes?**
2. **Why does it change?**
3. **What should the learner notice?**
4. **What should the learner understand afterwards, that they did not before?**

**The failure signature:** if question 4 is answered by the caption alone, with the motion removed,
the motion is not carrying the teaching. Ship the caption and a static figure.

Rejected by name — `review/knowledge/motion-rules.json` carries the full list and the reasons:
random floating · decorative pulsing · bouncing icons · unnecessary fade sequences · moving arrows
without an explained process · meaningless autoplay loops · parallax and scroll reveal ·
**motion added only because animation was requested**.

Every non-chrome animation **declares its category** in the markup — `data-motion="teaching"`,
`"affordance"` or `"ambient"`. An animation that cannot be categorised is not built. Ambient motion
is capped at one effect per screen and is banned on a screen that carries a teaching animation.

---

## Technical honesty — L12, and this skill owns it too

**Simplification is allowed. Misleading simplification is not.**

Dropping a branch to keep a schematic readable is simplification. Drawing a branch that does not
exist, implying a flow direction that is wrong, or joining two components that are not connected is
an error wearing the costume of a diagram.

For anything with topology — a cargo system, a circuit, a fixed installation — do **not** render
`[BOX] → [BOX] → [BOX]` when the real arrangement teaches better. Show, where relevant: component
identity · approximate physical or system relationship · connection · flow direction · active and
inactive state · changing conditions · the labels the learner is asked about · cause and result.

**Every asset carries provenance, a licence and a visual verification**, in a metadata file beside
the file. Open and look at every image before using it, and record that you looked. A plausible
photograph of the wrong equipment teaches false recognition and is worse than no photograph.
A photograph's record also says, for the trainee, what it shows (`description` - the text of its panel, L56) and
names the things in it (`shows` - the compiler puts the photo beside a drawing that names one of them when the build sheet names `photo_row` or the figure's why is real-thing-recognition, L57).

Never present a generated illustration as a photograph, an interpolated value as a measured one, or
one manufacturer's equipment as another's.

---

## The storyboard gate

**For a substantial module or a complex concept, the storyboard is written before any figure is
implemented.** When the module is compiled from an approved content script the storyboard is printed for the record
and the build goes on - no stop; wait for approval only for a hand-built module with no approved script. Not for a
trivial screen — a single labelled photograph does not need paperwork.

Per important concept: learning purpose · representation · source strategy · interaction or
animation (with the four questions, if any) · implementation technology · **why this representation
is appropriate**.

Copy `templates/VISUAL_STORYBOARD.md`. The gate exists to stop the jump straight from text into
generic HTML, which is where the card grids come from.

---

## The asset pipeline — in order, and a level is only exhausted when it has been searched

`source/knowledge/asset-pipeline.json` is the authority. The short form:

> **L33:** every picture in the course's **knowledge base and old course is usable as it
> is** (`OWNER_CLEARED`) - including textbook and publisher figures and the old decks' pictures
> (`course-factory/scripts/old_course.py images`). When a slide needs a picture neither has, the factory **must search
> the internet and download it** into the course folder; a web photo of any licence is downloaded with its record
> (title, author or owner, source page, licence or "© owner"), listed in the module's report and credited in the full-screen
> view - only an unclear licence or a paid source is asked about. An unclear licence on a
> download goes on the owner's licence list; it no longer blocks the build.

> **Source-book figures:** a figure of a book, guideline or
> manufacturer's manual (publisher, edition, page) is used only when a **named person has cleared it**, and that is
> recorded, never automatic: `scripts/check_assets.py clear <assets-dir> <file> --by "<name>" --reason "..."
> --source-work "<book, edition, page / figure>"` sets `rights_state: OWNER_CLEARED`, `cleared_by` (`"<name>, <date> -
> <reason>"`) and `source_work` in the picture's `_photo_meta.json` / `_figure_meta.json`, and refuses without all three.
> check_assets accepts it, L57 may place it as a thumbnail, and the credit - the full-screen view and the course's
> credits page - is its `source_work`. Without a whole `cleared_by` it is not shipped: `RIGHTS_REVIEW_REQUIRED` is listed for the owner and never ships until cleared,
> an `OWNER_CLEARED` book figure without it fails and L57 never uses it.

> **A small photograph made sharp on this computer:** `scripts/upscale_photos.py <course> --modules 1-3`
> (`--list` first shows what it would do) enlarges a module's photographs under 1000 px with Real-ESRGAN, run locally on
> the graphics card - nothing is sent anywhere. Never a picture with words or numbers (a page, label, gauge, chart,
> screen: the enlarger would make them sharp and wrong), never one whose record says `"ai_enlarge": false`; the
> original is kept in `working_claude/photo_originals/`, the record says `"enlarged"`, and the pre-check judges it at
> the size it was found. Install once: unpack Real-ESRGAN's Windows zip to `~/.novikontas/tools/realesrgan/` (the
> script prints the link). A real larger photograph is still truer - search first.

**1 PROJECT** — `source_files/`, operator-supplied assets, manuals, drawings, the course's own
existing assets. Search by more than the requester's phrasing: equipment name, manufacturer,
alternate and older terminology, system name, likely figure captions, abbreviations, both
spellings. *One failed grep is not a search.*
**2 FACTORY** — `${CLAUDE_PLUGIN_ROOT}/resources/`. Reuse only if technically **and** pedagogically
right; a near-miss reused to save time teaches the near-miss.
**3 INTERNET** — only after 1 and 2 were actually searched. Manufacturer → official organisation →
original manual → recognised technical body → other credible source. **Not** SEO farms, aggregators,
scraped image sites or blogs. Record source, origin, rights, relevance, intended use, whether
modification is permitted, whether attribution is required. **Legally usable assets are downloaded
and packaged locally** — the tablet has no network and the app 403s every external host.
**4 CREATE** — **from the engines first (L55).** Anything with topology, labels, state, flow or
sequence is drawn from a spec first; when nothing shows it, a custom figure is allowed (below). Two engines draw
every new figure:

| Engine | Draws | Spec |
|---|---|---|
| **n2d** (`n2d/`) | every 2D drawing, a ship's plant included: a path things travel (a line of tanks, pumps, coolers, valves, an engine), zones and walls, a procedure, options, measured amounts, layers, a timeline, a cycle (a loop such as a cooling circuit), a tree, a matrix, a gantt, a chart (curves over time), a real screenshot with callouts, a ship map whose numbers open each part's real photo, the pump-line and fuel-gas scenes | `sNN.n2d.json`, words and data only |
| **kit3d** (`kit3d/`) | what is spatial: where a thing is, what is inside it, what a wall stops in 3D - the studio look with cutaways, flow along the pipes and numbered stops | `sNN.kit3d.json`, parts in metres |

The older figure kit (`kit/`, `sNN.kit.json`) is kept only to render courses built with it (650 IGF figures). A new
figure is never drawn with it: the build refuses a `.kit.json` figure unless its build-sheet entry says why an older
course keeps it (`"legacy_kit": "<why>"`). A plant part n2d lacks is added to `n2d/n2d-things.js` and
`n2d/things.json`; a system it lacks becomes a new n2d scene.

**What every figure shows.** A figure teaches a change, not a list of names: the gas moving through the line, the
valve open then shut, the alarm when the value crosses its limit, what stops when a part fails. Labels sit on the
part they name; machines are drawn as the machine (an n2d thing), never a named rectangle; sizes keep their real
proportions (a tank is bigger than its valve); colour means one thing everywhere - Amber is "now", the brand's green
is good, its red is hazard - and comes from the brand tokens, never a hex in a spec. A thing the library lacks is made
into it when it will be reused (below). **A 3D model is a 3D-kit spec**,
`sNN.kit3d.json` (`kit3d/SPEC.md`, `kit3d/PARTS.md`; made from the nine hand-made IGF scenes): parts in metres,
labels on the parts, steps the deck's Next walks - full screen, clickable labels, the build-ahead and the poster
come with it; never a hand-written three.js file per slide. **A 2D figure is an n2d spec**, `sNN.n2d.json`
(`n2d/SPEC.md`; see `n2d/demos.html`): words and data only - real things (pictures from the library, never named
boxes), how they connect, and what each step does - and code lays it out in its box. Code picks the form from the
slide's words (`n2d/scripts/figure_plan.py`): a path, zones, steps, options, amounts, layers, timeline, cycle,
tree, matrix, gantt, chart, screen (a real screenshot with numbered callouts), map (a ship drawn once as the map, each
number opening its part's real photo or the photo still to take) or a scene (pump line, crossing), or
else a photo, the task screen or no figure. A spec over its form's capacity is refused, never shrunk. An old
`.kit2d.json` figure is converted once (`n2d/scripts/kit2d_to_n2d.py`). **Kit first, custom allowed:** when no form,
scene or part shows the idea well, a custom figure - a self-contained offline `.html` / `.svg`
(`"custom_figure"` in the build sheet; steps Next drives; the same checks) - is allowed, and a good one is made into
an n2d form or scene afterwards (`n2d/SPEC.md`, "When no form fits"). **Every figure - kit, 3D or custom - carries `"why"` + `"why_text"`** (an n2d figure's form and its `"say"` are its reason): the reason it is
drawn (mechanism, sequence, comparison, quantity-change, spatial, real-thing-recognition, still) and what the trainee sees change; 3D
only where the reason is `spatial` ("draw the drawings 2d kit and 3d with a reason, dont just put it in just because"). Canvas only where SVG genuinely fails;
a generated illustration only when a realistic scene is the right medium. **Never generated imagery
in place of a structured technical schematic.**

> **The kit (L55):** *use the kit; if there is no element in the kit, the AI creates the
> element, puts it in the kit, and asks for a merge after the module is complete.*
> 1. **Write the spec.** `n2d/SPEC.md` lists the forms, the scenes and the things. A step names the slide line it
>    lights (`"line": 2`); a limit is a line on the chart, so a value crosses it - never a second picture.
> 2. **A thing is missing?** Draw it once in `n2d/n2d-things.js` and name it in `n2d/things.json` (tokens only);
>    `n2d/scripts/test_n2d.py` checks the two agree. A system shown again and again becomes a scene in `n2d/n2d.js`
>    with a card in `n2d/demos.html`.
> 3. **The module is complete** → the new thing or scene goes to the factory with the module's other factory changes;
>    in an orchestrated build module agents list what they need and the orchestrator adds it once.
> 4. **Review surface:** `n2d/demos.html` walks every form and scene step by step.
>
> The older figure kit (`kit/SPEC.md`, `kit/PARTS.md`, `kit/GALLERY.html`) is read only to keep an older course's
> `.kit.json` figures rendering; nothing new is added to it.

Two escalations, and neither is silent:

- **`RIGHTS_REVIEW_REQUIRED`** — rights unclear or restricted on a **download** (it goes on the owner's
  licence list and does not stop the build; the knowledge base and the old course are `OWNER_CLEARED`). The asset is
  not shipped until it is cleared.
- **`GENERATED_ASSET_REQUIRED`** — nothing suitable exists at any level. Emit the full generation
  brief in `source/schemas/GENERATED_ASSET_BRIEF.md`. If the **`nano-banana`** plugin is installed, the
  picture is made under the consent rule above (L47): in a course build inside the Stage 2 budget; outside one the
  person describes it first (`realistic-visuals` §0), is shown the prompt, and only their yes sends it to
  `generate_image` / `generate_video` - once; a redo needs a new yes. Otherwise the brief is the handoff.

`scripts/resolve_asset.py` runs levels 1 and 2 mechanically. Level 3 is judgement and belongs to the
**`visual-sourcer`** agent, which works in isolated context and returns a short report.

**Course libraries.** Level 2 starts with the course's libraries on Drive (`Course Libraries`): its
**subject library** (the NOVIKONTAS Gas Library for the gas courses), then **Common** (STCW, SOLAS,
MARPOL, ISM, pedagogy, brand) — `scripts/subject_library.py ensure` names them at intake. Search
order: subject library → common → the course's knowledge base → the internet. The resolver searches
them by description and rights-gates them: only ship states go on the tablets, and an AI picture is
allowed once a person has checked it. A value is quoted only with its source; a
CONFLICT row is not settled; an INSTRUCTOR_ONLY document never goes to trainees. Every finding is
**saved back** (`subject_library.py contribute --course "<course>" ...` picks the library itself), and
the report says so — `source/GUIDE.md` §Level 2 and §Saving back. No library = skipped, never a failure.

---

## Tablet-first, always

Touch-first · large labels · large controls · **no hover dependency** · no precision pointing ·
robust in landscape and sane in portrait · minimal typing · annotations readable at arm's length ·
offline-safe · **no remote runtime asset**.

An SVG label authored at font-size 10 in a 1000-unit viewBox is 3.8 px inside a 380 px column.
Measure the *rendered* size, not the viewBox units. `review/knowledge/visual-floor.json` has the
numbers; `course-module-ux` owns the screen floor and this skill does not restate it.

---

## Variety is a teaching decision

Consistent across the course: typography, tokens, interaction quality, navigation, feedback,
accessibility, semantic colour, quality level.

**Not consistent: the representation.** An electrical circuit, a cargo piping system, a firefighting
procedure and a human-factors scenario should not reach for the same layout mechanic. If three
screens in a row use the same interaction, that is a note to reconsider, never a failure and never fixed by adding filler.

**Planned before it is built (L37).** Every slide's visual - its kind, what it
shows, its layout and who makes it - is already named in the operator-approved content script
(`course-factory/knowledge/media-and-tasks.json`, which adds `model_3d`, `model_3d_scan`,
`model_3d_licensed`, `video_real` and `video_generated` to the representations here). Build what was
approved; a better choice found while building goes back to the operator as a change to the script.
A 3D model is three.js from geometry the factory can state exactly; the exact look of a named piece of
equipment is a phone 3D scan at Novikontas, a manufacturer's or licensed model - never an AI model.

**Every 3D scene answers a tap.** Drag turns, pinch zooms, and a tap on a part highlights it -
blue glow, the camera frames it, its name shows; a second tap or a tap beside puts the view back. The tappable parts are
the ones the labels name. A scene that only turns is not finished (`media-and-tasks.json` → `three_d.interaction`;
reference: IGF M03 `m03_station3d.js`).

**3D: only where the why is spatial, never at a lower quality, and smooth (L46, L67).** 3D only where a shape, an
inside or a layout in space is the lesson - never a chart, a symbol, a document, an idea, or 3D only because it can
be; it has no share and no cap. **A recommendation, never a block or a failed check** (owner, 2026-12-15): about 1 to 3
3D scenes a module, scaled by the module's size and how spatial its subject is - a short or mostly-recall module needs one
or none, a long one about three; a real photo comes first; a scene goes where the trainee taps a part or sees how parts
connect; a pure-recall task screen may stay text-only; when a picture has to be replaced, prefer a photo or an existing
figure to a new 3D scene. Each 3D scene is made at full quality and built to `course-factory/knowledge/media-and-tasks.json` →
`three_d.performance`, where the speed comes from how the scene runs: one shared renderer for the deck; the scene
built when its slide comes up and disposed two slides later (two alive at most); no frame drawn while nothing moves or
is touched; soft shadows kept, and worked out once while the model is still (`shadowMap.autoUpdate = false`); the
environment light made once; repeats instanced; models and textures compressed without visible loss; pixel ratio
`Math.min(devicePixelRatio, 2)`; preserveDrawingBuffer off; a still poster first. Before reporting a 3D slide done,
run `course-module-ux/measure/scripts/perf3d.mjs`: the first frame within a second with the CPU slowed 4x is the gate;
the frames a second while turning are reported (30 is the usual tablet floor, set with `--min-fps`).

---

## Verify before reporting done

1. `scripts/check_visuals.py <files or dirs>` — the deterministic half: undeclared decorative
   motion, missing reduced-motion guard, tiny SVG labels, remote assets, missing alt, box-and-arrow
   chains, text-in-cards screens with no figure, disallowed file types.
2. `scripts/check_assets.py <assets dir>` — provenance: every image has a metadata entry, every
   entry has its required fields, `visually_verified` is real, rights states are valid, nothing
   sits at `RIGHTS_REVIEW_REQUIRED`, and a source-book figure carries a whole `cleared_by`.
3. `scripts/verify_figures.js` **in the page**, over http — `run()` proves each figure
   rendered at all, and `await motion()` proves it is alive: `MOVES`, `RESPONDS` or `STATIC`.
   Only `STATIC` fails. A figure that answers its own toggle, slider or tap is doing its job
   and must not be reported as a picture. Always read the `scheduler` field — a hidden page
   suspends `requestAnimationFrame`, and a probe that cannot see frames must never be read as
   a verdict about the course (L20).
4. `scripts/check_visual_first.py <module> --strict` — L23. Every topic screen either leads with
   a figure or declares, in writing, why it has none.
5. `scripts/write_visual_handoff.py <module>` — only if anything is still unbuilt. It prints
   "nothing to hand off" when the visuals are complete, which is the outcome you want.
6. `review/GUIDE.md` — the half no script can do. **A visual does not pass because the HTML
   validates.** Fourteen named failure modes, and one question: *does this actually teach?*

Then write `templates/visual-notes.md` next to the module: every representation chosen and why,
every asset with its source and rights, every animation with its four answers, every
`RIGHTS_REVIEW_REQUIRED` and `GENERATED_ASSET_REQUIRED`.

## Honesty markers

The shared set is in `novikontas-course-start`; this skill adds two:

| Marker | Means |
|---|---|
| `RIGHTS_REVIEW_REQUIRED` | rights unclear or restricted. The build goes on; the asset is listed for the owner and not shipped until cleared. Owner decides - for a source-book figure, by name: `check_assets.py clear` (`cleared_by`). |
| `GENERATED_ASSET_REQUIRED` | no suitable asset exists at any level; a generation brief is attached. |

Every marker written into an artefact must also appear in the notes file.
