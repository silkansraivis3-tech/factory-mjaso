# Measure lane — the discipline that makes a number trustworthy

**v1 (2026-09-03) · Maintained by Raivis · part of the `course-factory` plugin, shared with colleagues through the marketplace**

Read this whenever anything is being measured, audited or signed off.

**The reason this lane exists.** A probe once reported *"zero contrast failures across all 16
slides."* The real number was **40**, including body text at **1.08:1**. Nothing in the probe
was wrong about contrast. It measured 150 ms after activating a slide, when every element still
computed `visibility:hidden`, skipped them all as hidden, found nothing, and reported a clean
sweep. A separate pass reported spills and sub-floor text that **did not exist**, because the
browser pane was collapsed and laid out at 0×0.

**A confidently wrong measurement is worse than no measurement**, because it gets signed off.
So the order is: know the traps, run the probes, then read the numbers.

The two authorities for this lane are data. Read them; they are not restated here:

- `measure/knowledge/traps.json` — every trap, its mechanism, and what it actually cost.
- `measure/knowledge/floor.json` — the sign-off floor. The probes read these thresholds.

---

## Before any probe runs

1. **Serve over HTTP on a fresh port.** `file://` hides real behaviour and blocks storage.
   ```bash
   python measure/scripts/serve_fresh.py <course dir>
   ```
   It prints the URL and the **PID**. Kill that PID and nothing else — a broad pattern kill once
   destroyed about forty unrelated servers on this machine.

2. **A fresh, previously-unused port after every edit.** Disk cache will hand you the previous
   build and your fix will measure as having done nothing. `serve_fresh.py` remembers which
   ports it has used.

3. **Check the viewport is real.** Every geometry probe reads `window.innerWidth` first and
   aborts loudly if it is small. Do not defeat that guard: a collapsed or backgrounded pane lays
   out at 0×0 and every number it produces is garbage that looks like data.

4. **Resize, then reload.** `clamp()` does not recompute on resize, so measurements taken after
   a resize describe the previous viewport.

---

## Run these, in this order

### 1 · The static checks — no browser needed

```bash
python measure/scripts/check_static.py selftest              # first, always
python measure/scripts/check_static.py slide-links  <module page>
python measure/scripts/check_static.py check-screen <module page>
python measure/scripts/check_static.py mins         <landing page>
python measure/scripts/check_static.py links        <course dir>
python measure/scripts/check_static.py paper        <course dir>
```

Exit `0` clean, `1` findings printed, `2` usage or parse error.

**Run `selftest` first, every session.** A checker that returns "clean" on every input is worse
than no checker, because it produces a signed-off report. `selftest` runs the checks against a
deliberately broken fixture and fails if they come back clean.

`slide-links` is the one worth understanding: it **carves each `section.slide` out of the
source** and searches inside it. Counting `<a href>` in the whole file is not this check —
landing-screen and footer links are legitimate and will drown a single bad link inside a slide.

### 2 · The browser probes

Serve the page, open it, and load each probe. Loading a probe only **defines** it; every entry
point returns a Promise and **must be awaited**. Each prints one line —
`VERDICT: PASS` or `VERDICT: FAIL n=<count>` — and sets `window.__auditExit` to `0` or `1`, so a
wrapper can turn it into an exit code. An abort is `FAIL n=1` preceded by a `console.error`,
never a pass.

```js
await AuditOpacity.all();     // or .slice(0, 9)
await AuditCollide.all();
await AuditDeck.all();
await AuditCompose.all();     // is each screen composed, or a corner cluster? (.run() is the same call)
await AuditDrive.run();       // .run(0, 12)
```

They also register on `window.__audit` (`.opacity`, `.collide`, `.deck`, `.compose`, `.drive`).
`AuditCompose.all()` sets `__auditExit` like the others: `1` on a WEAK screen or an abort, `0` otherwise
(a REVIEW screen is for a person to look at, not a failure).

**No browser pane needed:** `python measure/scripts/run_audits.py <deck index.html or its folder>
[--viewport 1920x1080 ...] [--json out.json] [--quiet]` loads `audit_deck.js`, `audit_collide.js`,
`audit_compose.js`, `audit_motion.js` (2.78.0) and `audit_contrast.js` (2.148.0) into the deck in headless Chrome or Edge, runs each `.all()` at 1280×800 (and every
`--viewport`, laid out at exactly that size), and prints one line per probe and viewport with the failing
slides underneath. Exit `0` every probe passed, `1` one failed, `2` something could not be measured (no
browser, the page did not answer, a probe aborted — never a pass). The page it injects is written beside the
deck as `_audit_<pid>.html` and always removed again; `--json` goes outside the course.
`audit_drive.js` **depends on the other two being loaded first** and aborts naming the missing
file rather than throwing.

| Probe | What it decides | Portability to a new course |
|---|---|---|
| `audit_deck.js` | the sweep: text size (including **effective** SVG size), contrast, control size, fill per screen, links inside slides, document h-scroll | **Portable.** CONFIG edit only |
| `audit_collide.js` | collisions and overlaps — **run this even when the fill probe is silent** | **Portable with one gap**: check 3 (text under page furniture) needs the chrome selectors set, or it silently reports an unearned pass. See `traps.json#chrome-selectors-not-discoverable` |
| `audit_drawing.js` | inside every **drawing** (`<svg>`), where the others do not look: a part poking out of the hull, tank, room or box it sits in (judged on the real shape), anything **cut off** at the drawing's frame (also a part that only shows in a later step), and every label's **4 px safe zone** to other shapes, lines and labels (L54, 2.25.2). `AuditDrawing.all()` for a deck, `.page()` for a task page or a figure, `.show(findings)` outlines them | **Portable.** No course selectors beyond `.slide` and the start button |
| `audit_motion.js` | (2.78.0, L65) a drawing that **moves for ever** (a flow, a fan, any endless CSS or SMIL animation) with a **filter or a mask** in it or round it on the slide - it judders on the classroom tablets (32-43 fps measured). Walks every step of every kit figure; `AuditMotion.all()` for a deck, `.page()` for a page. A drawing with no own layer and the `stroke-dashoffset` count are notes. Run by `run_audits.py` | **Portable.** `.slide` and the start button only |
| `audit_framing3d.js` | every `kit3d` scene at every step, at each size the run measures (1280x800, 1024x768, 1280x720, 1920x1080): the model, or the step's `frame` parts, may not cross the panel edge (nor a shown label) and must fill at least 45 % of the panel (its longer side; the kit's `FRAMING_MIN_SHARE`, one constant). The finding names the slide, the step, the panel, the box in px and the share. Run by `run_audits.py`; `build_module.py --slides` judges all four sizes when a slide holds a 3D scene | **Portable.** `.slide`, the Start button |
| `audit_labels.js` | (Law 5) a label against the **pixels** behind it: a label over a photograph (the photo is read into a canvas; 4.5 : 1 on all but a fifth of it, or a solid / halo background; its box may not cover the pin or `data-anchor` it names), the HTML pins over a `kit3d` scene at every step, at the default orbit and turned ±45° (pin over pin, over the slide's words, over the point of another pin; words readable on a see-through plate against the WebGL canvas; a pin whose point is behind the model is dimmed by the kit and not judged). Every stepped figure (n2d `__n2`, figure-kit `__kit`, 3D `__k3`, or `el.__auditSteps = {count, n, go}`) is walked step by step and held at 25 / 50 / 75 % of each step's animation and at its end, so a label covered only for a moment is found. Run by `run_audits.py`; `AuditLabels.page()` on any page | **Portable.** `.slide`, the Start button |
| `audit_contrast.js` | (2.148.0, S8, WCAG 2.2) every word 4.5 : 1, large words (24 px, or bold 18.66 px) 3 : 1, a drawing's labels and marks 3 : 1 - against what is **really painted behind** each one (`elementsFromPoint`: an svg panel, a card beside it, the slide), on the light and the dark slides, each stepping slide at its last step with its fades finished. Not judged: a kit drawing (`audit_drawing.js` does), `data-low-contrast`, a panel or a tint (a filled shape with no outline under 1.5 : 1), words over a photograph (counted). Run by `run_audits.py` | **Portable.** `.slide` and the Next button only |
| `audit_compose.js` empty band | (2.148.0, S13) a picture drawn whole (`contain`) that leaves a large empty band beside it in its box: one side's band a quarter of the slide body and twice the other's, or a photograph across the slide drawn under 60 % of its width - WEAK. IT M01 s01 (2.146): 594 px of photograph in a 1152 px box, 390 px empty on its left | as `audit_compose.js` |
| `check_slide_mix.py` | (2.148.0, no browser) a built module's **shape classes** (from the blueprints' grids: no class on more than half the teaching slides, none on two neighbours), its **kinds of visual** (4 from 8 teaching slides, no neighbours of one kind and class), and each photograph's `"shows"` against its slide's words (S2). `python measure/scripts/check_slide_mix.py <course or module folder>` - exit 1 on a must-fix; `"shape_why"` / `"visuals_why"` in the script make them notes | **Portable.** Reads the deck, `_photo_meta.json` and the script |
| `audit_opacity.js` | that what you are measuring is actually **visible** — inherited `opacity` composited into the text alpha, which the contrast sweep cannot see | **Portable.** Least coupled of the four |
| `audit_drive.js` | drives the deck through its real Next control so the others see every screen | **Portable in form, coupled in substance.** It encodes a navigation model — one forward control advancing frags and slides linearly from a start button — that CONFIG cannot abstract. Separate frag/slide controls or keyboard-only nav need code changes |

**Read the CONFIG block at the top of each before the first run on a new course.** All
structural selectors and thresholds live there and nothing course-specific lives below them.
Then do one thing before trusting any pass: **print the match count for every CONFIG selector.**
A selector that matches nothing runs its check against an empty set and reports clean — four
selectors in the original probe set had been passing vacuously for the life of a deck for
exactly that reason.

**Front the tab.** A backgrounded tab throttles timers, so a sweep that takes about 16 seconds
fronted appears to hang indefinitely hidden. That is not a broken probe.

**Check what a probe enforces, not only what it prints.** `audit_deck.js` used to assemble
`linksInsideSlides` and `docHScroll` into its output and emit `fills` as a list, while its
failure predicate tested six other categories only — so a deck whose sole fault was a link
inside a slide printed `VERDICT: PASS` with the link count visible next to the pass. Those
numbers were **true**; the verdict was weak. It is fixed here, and the general form is
`traps.json#weak-verdict-not-wrong-data`: for every field a probe prints, ask whether the
verdict can fail on it.

**Overfill is counted as a failure; under-fill is not.** Fill above 100 % is overflow even when
the spill probe is silent, because the flex-centred body pushes it upward. Under-fill stays a
human call, because openers, summaries and the check screen are legitimately sparer.

**Run the fill probe and the collision probe both.** The slide body is flex-centred, so residual
overflow does not appear at the bottom — it pushes the top element **up into the header band**.
One probe reports 100–102 % fill and zero spill while the other finds a real overlap. Neither
result alone is evidence.

**Measure the whole document at least once, not only the slides.** Every probe walks `.slide`,
so a footer, a corner tag or the landing screen is never visited — a footer and a corner tag sat
capped at 11.5 px for the life of one deck for exactly this reason.

### 2b · The 3D speed test — `perf3d.mjs`

A 3D slide can pass every probe above and still show an empty box for three seconds on the
classroom tablet. `scripts/perf3d.mjs` measures that: Node plus headless Chrome over the DevTools
protocol, no npm packages, CPU slowed 4x as a stand-in for the tablet.

```
node scripts/perf3d.mjs <deck.html | url> [--slides=id1,id2|all] [--budget-ms=1000] [--throttle=4]
                        [--gate=warm|cold|both] [--no-cold] [--no-fps] [--min-fps=0] [--dwell=2000]
                        [--ms=2000] [--wait-ms=10000] [--w=1280 --h=800] [--gl=swiftshader|gpu|none]
                        [--chrome=PATH] [--json] [--help]
```

Chrome is found through `--chrome`, env `CHROME_PATH`, or the usual Windows/macOS/Linux places.
Default `--slides=all` is every slide that holds a `<canvas>`, `[data-3d]` or `[data-scene]`; a scene
that creates its canvas only on enter must be named with `--slides`. The deck is the factory shell:
`.slide` sections that get class `active`, `#btnNext`, optional `#startBtn` (else Enter); the 3D slide
reports itself in `window.__scene3d = { enterT, firstFrameT, frames, [spin(ms, cb)], [prepared], [marks] }`
(`performance.now()` stamps set by the slide's enter hook and its first drawn frame). No `__scene3d`
means exit 2: the tool cannot measure it, and says so rather than passing it.

What the numbers mean:

- **warm ms** — enter hook to first drawn frame after dwelling on the slide before it, as a person
  does. This is the number judged against the budget: **first frame < 1 s on the 4x CPU throttle**.
- **cold ms** — the same on a jump straight to the slide with `window.__noPrepare = true`. A cold
  number far above the warm one shows the scene relies on build-ahead; it is judged only with
  `--gate=cold|both`.
- **fps** — frames the scene drew per second over `--ms` while it turns (its `spin`, else passively).
  Reported, not judged, unless `--min-fps` is set (30 is the usual tablet floor). The throttle slows
  scripts, not the GL back end, so a poor fps on `--gl=swiftshader` can be the software stand-in.

Exit 0 = every measured slide within budget, 1 = over budget (or no first frame), 2 = bad input, no
Chrome, no 3D slide, no `__scene3d`. `--json` prints one JSON document instead of the table.

**To reach < 1 s a 3D slide must build its scene on the slide BEFORE it ("build-ahead").** Create the
renderer, geometry, materials and textures while the slide before is on screen (its idle time), keep
them hidden, and make the enter hook only reveal the canvas and draw. Building on enter costs the
whole scene setup in the first frame, which at 4x CPU is seconds. Honour `window.__noPrepare` (skip the
build-ahead) so this tool can show the cold number, and set `__scene3d.prepared = true` when the
scene was built ahead. The test is `scripts/test_perf3d.py` (fixture `scripts/fixtures/deck_3d_perf.html`;
skips when Node or Chrome is missing).

### 3 · The console

After any scripted edit to inline JavaScript, **load the page and read the console.** Not the
diff — the console. A comment replacement once left the old comment's tail as bare JavaScript
and killed an entire script while the page still looked fine; a missing comma in a generated
object literal silently disabled **every button** on two task pages. `node` may not be installed
on the machine, in which case the browser console is the only syntax check you have.

### 4 · The walk review

`python measure/scripts/walk_review.py prepare <course> --module N` walks Start, then Next to the end at
1280 × 800 and lays every stop of every slide out as a contact sheet for one look (`--stale`: only the
slides with no verdict for what they show now - the walk keeps each slide's fingerprint, the one the audits'
cache uses (`check_cache.py`: its markup, the module's stylesheet and scripts, the files it names), so a
one-slide fix makes one slide stale and a changed stylesheet all of them); `walk_review.py sign --built-by
"<who built it>"` (once more for each fixer) records the reviewer's answer, who reviewed and who built, and
refuses a builder's or fixer's own, and a slide that is not what its sheet showed; `walk_review.py verify`
exits 0 only when every slide of the deck was walked and reviewed as it is. **The task pages are part of it**:
`review_sheets.mjs <module> <walk folder> --tasks-only --walk-dir=<walk folder>` (the build runs it) answers
every page of `tasks\` and `assessment\` like a trainee and saves each question as asked at 1280 × 800 and
1024 × 768, answered wrong, answered right, and the page's last screen; `prepare` makes one sheet per
question (`<page>.<question>`) and per last screen (`<page>.result`) and gives the reviewer a task rubric
beside the deck's; a page is one fingerprint, so a changed page makes only its own questions stale; a page
never walked or never reviewed is `incomplete`. Two rounds at most; what still
fails the operator - never an agent - accepts on record (`walk_review.py accept --by --why`) or has fixed
(`reopen`). The final assessment is `--module final`. The build prints `NOT DONE` until it is
signed and fresh (`course-factory` `compile/GUIDE.md` 2i); the visual reviewer (agent `visual-reviewer`) looks at the
module's contact sheet (`walk_review.py sheet`) and signs it (`walk_review.py sign-visual`).
Every screen must be actionable without opening anything; the module check is second-to-last and the
hand-off screen is last.

---

## Reading a clamp() failure before turning any dial

`clamp(min, coefficient, max)` has three dials and **only one binds at a given viewport**.
Turning the wrong one is a no-op that reads as "the fix did not work".

At a 768-line viewport **1 vmin is 7.68 px**, so **any coefficient below about 1.63vmin paints
under a 12.5 px floor whatever the minimum says.** One deck had **65 sub-floor instances caused
by coefficients, not minimums**. Elsewhere the *ceiling* was binding and the coefficient never
engaged at all: **43 rules capped under 20 px**.

So: compute all three at the target viewport, name which one is binding, then turn that one.

And for SVG text, never read the declared value:

```
effective px = declared font-size × (rendered width ÷ viewBox width)
```

A label declared at 12 px measured **28.9 px**, because a 340-unit viewBox rendered at 820 px.
Reading the declared value alone nearly caused a "fix" to correct type.

---

## Sign-off

Report the numbers from `floor.json`, per viewport, as numbers. Then state plainly:

- what failed, and what passed;
- anything you could not verify in the session, and **what would verify it**;
- every honesty marker you left in the artefact, copied into the delivery notes.

A report that says "all clear" without naming the settle time, the viewport it measured at, and
whether both the fill and the collision probes ran is not a sign-off. It is the report that said
zero contrast failures.


---

## The probe that finds lost text, and the three that lie *(added 2026-09-07)*

### `scrollHeight > clientHeight` — the one that actually found something

On any element, `scrollHeight - clientHeight > 0` means its content does not fit. With
`overflow:hidden` the text is **cut**; with `overflow:visible` it **spills** onto whatever is laid
out below it.

That second case is how a real defect hid: a card in the first row of a module screen spilled
36px and printed its last bullet *underneath* the second row. The words the room lost were a
whole bullet. And **no other probe saw it** — the slide did not overflow, nothing painted past
the slide edge, and `.slide-body` fill read a comfortable 100 %, because the loss was entirely
inside a card.

Two calibrations, both learned the hard way:

- **`scrollHeight` rounds up and counts descender space**, so a text element routinely reads
  4–10px "over" with nothing wrong. Set the floor at **one `line-height`** or you get dozens of
  false hits. That threshold is what separates the real 36px spill from the noise.
- Report **cut** and **spill** differently. They look different on screen and they have different
  fixes.

### `elementsFromPoint` lies when slides are stacked

Every slide is absolutely positioned at the same coordinates, so `elementsFromPoint` /
`elementFromPoint` return the **topmost element in DOM order regardless of opacity**. A contrast
or occlusion probe built on them composites the slide you are measuring against **the last slide
in the file**. That reported 16 of 27 screens failing, with white headings at "1.09:1", on text
that is about 15:1.

Two ways out:

- walk the element's **own ancestor chain** for background colour and gradient stops — that is its
  real paint context. It cannot see a background painted by a *sibling* band, so it under-reports
  where a page paints its header that way;
- or **isolate first**: `display:none` every other slide for the duration of the measurement, then
  the paint stack is real and you also get a free occlusion check. Live DOM only; restore after.

Even isolated, contrast in a preview pane stayed unreliable enough to stop reporting a number.
**The probes that need no hit-testing are the trustworthy ones:** bottom-edge overflow, computed
`font-size`, `scrollHeight` vs `clientHeight`, control rects, and Range-based text ink.

### Element boxes are not text ink

Hunting overlaps by comparing element **bounding boxes** flagged 11 clean screens: one deck's
`<h2>` is a full-bleed `[0,0,1280,73]` band, so every top-right kicker sits inside its box.

Compare **text ink** via `Range.getClientRects()` on the text nodes. And know its own trap:
`getClientRects()` returns **one rect per inline box**, so a `<b>` inside a paragraph yields a
rect identical to its line. Two identical rects are one line counted twice, not a collision —
that artefact made a perfectly good banner look like three layers of overprinted text, and it
took a measurement to disprove what a downscaled screenshot seemed to show.

**When a probe and a screenshot disagree, the screenshot wins.** Measurement bugs are as common
as layout bugs. Today three of four reported defects were probe artefacts.

### Two mechanical traps

- **Address a screen by its `data-title`, never by its index in a list of `<section` matches.**
  Comment blocks above new screens quote the tag, so the file has more matches than the deck has
  slides — I raised a label on the wrong screen that way. The DOM order from
  `querySelectorAll('#stage .slide')` is correct; a regex over the file is not.
- **A declared SVG `font-size` is not the rendered size.** It scales by
  (rendered width ÷ viewBox width). And look for *generated* labels: one deck's axis ticks are not
  in the markup at all — the deck's script builds them with `{"font-size": 12}`, which is why
  grepping the HTML found nothing.
- **A CSS or JS edit needs a fresh, previously unused port.** Busting the HTML with `?v=` does not
  revalidate `presentation.js`; the same audit kept reporting the old value until the deck was
  served from a new port.
