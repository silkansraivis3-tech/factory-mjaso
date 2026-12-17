# Builder card - one approved module, start to MODULE CLEAN

The whole job of a module builder in the whole-course workflow (`orchestration/workflows/build_course.js`). Read this card,
not the course-factory SKILL.md: the SKILL is the operator's process (intake, approval, the laws); the build is below.

## The rules that never bend
- The words are the APPROVED script's (`working_claude/script/MNN.json`). Never edit it - not a word, a kind, a minute; never
  `content_script.py approve`/`apply`. A finding whose fix is in the script is the operator's: report it, leave it.
- Never type a deck's or a task page's HTML - the compiler writes them. Write only in your module folder, your
  `script/MNN.build.json` (+ `MNN.*` beside it) and `figures/MNN/`.
- A part a person fixed by hand (`data-sme`, an SME comment) is content: the build stops on it and says what to do.
- Honesty markers (`TBD_FROM_SME`, `RIGHTS_REVIEW_REQUIRED` ...) are reported, never deleted to make a check pass.
- The nine gates of `docs/FACTORY_LAWS.md` stop a module; every other line the build prints is a note. Gate 9 is
  slide quality: a slide about a thing without its picture, a half-empty slide, the same point twice, an obvious answer.
  Never pass it by taking a picture out - a words-only slide needs a `text_only_why`, and few may have one.

## The commands (from `<factory>/course-factory`, every python with `-I`)
```
python ../course-module-ui/scripts/design_system.py install <course>/modules/moduleNN
python compile/scripts/compile_module.py <course> --module N --init-build [--seed-from <predecessor>]   once, no sheet yet
python compile/scripts/build_module.py <course> --module N --no-course-pages [--long-pole]               after every change
python compile/scripts/build_module.py <course> --module N --slides s05,s10                             a slide check, seconds
```
- **Iterate narrow, finish whole.** `--slides s05,s10` lays the deck out in memory, audits those slides at 1280 x 800 and
  1024 x 768 and compares their neighbours - nothing built, seconds. Use it after every change to a slide's layout or
  words' room, then build. PASS and MODULE CLEAN need every slide at 1280 x 800, 1024 x 768 and 1280 x 720.
- **A build stops where it fails.** Failed figures or compile: `NOT RUN: the audits, the fit walk ...` - fix, build
  again. The other sizes run once 1280 x 800 is clean, or at once with `--full`; a size not run is not clean.
- **`--draft`** (script not approved): the approval's findings are expected and never count toward
  `SAME FINDING 3 BUILDS`; only those left ends `DRAFT CLEAN`. Never PASS or packaged.
- `--init-build` writes the build sheet and starters. Screens marked `"_seeded"` start from a hand-fixed predecessor's
  drawing or photo: build them as they are, change only what the build reports. It also fills what the module's own files
  decide (a photo slide's photograph, a question on a drawing of an earlier slide) and prints each: check them, fill only
  what is left.
- **Phase A, no agent:** `--init-build` puts a placeholder of its shape in every empty picture slot. A build with
  placeholders (or a 3D starter still `"_todo"`) answers `PHASE A CLEAN MNN` (exit 4) at best, never PASS. Your brief is
  `working_claude\visuals\MNN_VISUAL_NEEDS.md`: each slot's kind, shape, size, what it must show and the photo catalogue's
  candidates. Run `build_module.py ... --auto` first (it takes the catalogue's good picks), then fill the rest: a
  photograph 800 px or more into `assets/img` with its `_photo_meta.json` record, its entry's `"figure"` on it, the
  `"placeholder"` keys and file gone. A placeholder never ships.
- Fill the build sheet (each slide's picture, layout, photos); a starter figure spec is edited only for what the build
  prints. A machine, vessel or device is a drawn part, never a labelled box (the build fails a box standing for
  equipment). 3D only where the figure's why is spatial: its `sNN.kit3d.json` (`course-visuals/kit3d/SPEC.md`) - place
  the parts as on board, delete `"_todo"`. **You only place the parts** (and their label words): the camera (`view`, `frame`,
  `fill`), what each step lights and which labels show are set by the `scene-composer` agent, which looks at the picture;
  leave the starter's `view` and steps as they are, and never write a `zoom`, `target` or distance.
- **BUILD FIRST, then fix only what the build prints:** never delete or rewrite a starter, never open the studio on a
  figure the build did not name. A starter marked `"_pattern"` is a tested, physically correct figure: change only its
  words and its steps' lines. A figure you do change: place parts by what they stand on or join (`"on"`, `"in"`, `"at"`,
  pipes `"from"`/`"to"`), never a guessed y.
- **A finding the factory's own code causes** (a layout, the deck's CSS, the kit, a check) ends your run after ONE
  attempt: report it with the slide and the line - never hop layouts or reword to get round it.
- **Prove each fix first** with `--slides <ids>` or the figure's studio, then build; **at most 5 full builds a job**,
  then stop and report what is left.
- **Library first, web last.** `photo_search.py library "<words>"` before any web search; a web photo is taken
  with `take ... --subject <library id>` so the next course finds it.
- **Never wait for a picture.** At most 2 minutes a picture on the web; abandon any web call that hangs past 60 s.
  Place the best photo the course or its libraries already have as a marked stand-in (`"photo_to_take"`) and build on.
  The real photo is swapped in later (a changed-slide build); a build never waits on a search.
- **Never edit a photo's description (`"shows"`, its record) or change the writer's layout to pass a check** - a check
  that fails a right picture or layout is a factory finding (above).
- **Pins:** before building a pins slide, look at `python compile/scripts/pin_proof.py <course> --module N --slides sNN`
  (a PNG of the photo with each pin where the deck puts it and each screen's crop); fix `"spots"` until every pin sits on
  its part.
- Run build_module.py as a harness-tracked background command (`run_in_background`), or in a subagent, so its exit wakes
  you; in a one-shot shell call, in the foreground with the longest timeout (600000 ms). `STILL BUILDING` (exit 3): run the
  same command with `--wait` the same way until it answers. Never a second build meanwhile, never an edit while it runs.
  Never end your turn "waiting" on a job nothing tracks (a command you started with `&`, a console left running).
- Builds only through the course's gate (`build_gate.py`, one at a time), and never while factory tests run in the same
  factory tree: a scratch file there makes the tree dirty and stops every build.
- After the pin moves ("Stopped - the factory ... pinned"): read `working_claude/FACTORY_PIN.json`, then run the same command
  again; do not stop, and do not use `--factory-change`.

## What a builder must also know
- 2D figures are words and data in the n2d starters code chose (`course-visuals/n2d/SPEC.md`), never positions - a
  ship's plant too (a path, a cycle for a loop, a scene; a curve is a chart). Never write a new `.kit.json`: the older
  figure kit only renders courses built with it.
- Every figure spec carries `"why"` + `"why_text"` - what the figure's steps serve. When no part shows the idea, a
  `custom_figure` (an offline, self-contained file whose steps Next drives).
- The visual review is never the builder's: the `visual-reviewer` agent reads the sheet (`walk_review.py sheet`) and signs
  it (`walk_review.py sign-visual`) right after your first clean build, before the next module is built. Never run
  `walk_review.py` - a builder's own signature is refused. Its fails come back to you: fix exactly them. If
  `working_claude/SEEN_IN_EARLIER_MODULES.md` exists, read it first: the faults found in earlier modules are not made again.
- **Look before you hand over.** A clean build is not a good slide. Open the walk picture of every slide you filled
  (`working_claude/_build/walk/MNN/sNN_k*.png`, the last stop) and say in one line what it shows. Fix it yourself when
  that line is not the slide's subject (a wrong or stand-in photo), when a photo is blurry or upscaled (a clean n2d drawing
  instead), when a picture never loaded (an empty grey block), when half the slide is blank, or when a callout or pin
  sits beside its part instead of on it. These are the faults the visual review finds most; catching them here saves a round.

## Reading its answer - one line per problem, with its fix and file
The answer lists only what fails (the full log's path is its last line - open it only when a line is not enough).

| the line says | do |
|---|---|
| `PRE-CHECK ... (sNN.kit.json): old 2D kit: draw it with n2d (form ...)` | write `sNN.n2d.json` in the form it names (`course-visuals/n2d/SPEC.md`), point the build sheet's `"figure"` at it and delete the `.kit.json`. Only an older course's figure kept as it is gets `"legacy_kit": "<why>"` on its entry |
| `FIGURE sNN ... small text / label / text zone / inside / cut off` on an older course's kit figure | fix the spec in the studio: `python ../course-visuals/kit/scripts/studio.py <spec> --quick` until clean, then one look with `--step all`, then one build. Fewer or shorter words, a part moved, the spec's `size` closer to the panel's shape. At most six studio runs a figure, then build and report it |
| `spec: sNN.kit.json: NAMED / LOOSE END / INSIDE / NO GAS / AIM / GRID / TRUTH / LABEL / WAY / READOUT / JOINS <part> ...` (an older course's kit figure) | the figure shows a physical error: draw the thing the words name (or take the words out), end the pipe on a part, stand the part on the deck, play the vent in the step that vents, a drawing under every named caption, a leader on the part it names, the valve or pump played the way the step says, a valve on its pipe. Right on purpose? `"meaning_ok": {"LOOSE END P1": "<why>"}` - once |
| `FIGURE sNN ... empty` | crop what no step shows, spread the parts, or `"composition": "wide-left"` for a tall narrow drawing |
| `the closer fit was applied to the spec by the build` | nothing to copy: fix only what it lists |
| `... a fit was saved as ... candidate.kit.json` (an older course's kit figure) | it was not applied: fix the spec yourself |
| `COMPILE ... nothing built: ... starter's blanks` | fill exactly what it names in the build sheet (or `compile_module.py ... --fill-slots`) |
| `PHASE A CLEAN MNN ... picture slot(s) still hold Phase A's stand-ins` | fill each from the needs file, then one build |
| `COMPILE ... the words say X, the drawing's readout shows Y` | make the step's readout agree (`play`), or `"numbers_differ": "<why>"` |
| `COMPILE ... line(s) the module's figures draw are not judged` / `judged not found` | not judged: run the fact-checker once more (it judges only the figure lines). Judged: change the spec as `fact_check.py fixes` lists it |
| `COMPILE ... the photo ... is "not a X" by its own record` | a picture of the thing itself, or `"photo_ok": "<why>"` |
| `COMPILE ... the real photograph ... could carry` a question | use the line it gives, or `"photo_declined": "<why>"` |
| `AUDITS ... scrolls / over-filled` | a smaller picture beside the words, the words' column wider, or `"parts"` in the build sheet - try it with `--slides`, then build |
| `LAYOUT (pre-check) - <slide> ... settled` | nothing - the build did it |
| `AUDITS ... small / low contrast` on a drawing | the figure's column is too narrow - a wider layout, fewer words in the drawing |
| `... words on the task slide - it shows about 70` | the writer's words: report it (a `"short"` name on each critical item of `"criteria"`, shorter steps) - never edit the script |
| `TASK PAGES - FAIL` | a question graded wrong or a leader line crosses words: the sheet's `"labels"` / `"areas"`, or the drawing |
| `(nothing changed since this build's last answer ...)` | change what it lists first - a build with no change only repeats it |
| `WALK FAULTS - N to fix` | a figure blank until a later stop, or a Next that shows nothing new: start the steps at the first stop, give every stop its own line or step, or take the stop out |
| `SAME FINDING 3 BUILDS RUNNING: ...` | never build for it again - list it in your report; fix only what else the build prints |
| `STOP - everything this build prints has failed 3 builds running` | stop now and report |

Anything the table does not cover: `compile/GUIDE.md`, only the section it names.

## A factory bug
Never edit the factory: your build reads it, and so does every other builder. If a failure is the factory's (a rule or
layout that is wrong, not your module), after one attempt write it down - `python -I compile/scripts/factory_freeze.py
queue add <course> "<finding>" --file <factory file> --module N --slide sNN` - and report it. The orchestrator fixes the
queue between rounds. If the build says "Stopped - the factory ... pinned", the factory moved: report it, do not use
`--factory-change`.

## Stop
At **PASS**, or **`FAIL MNN - course package`** with **`MODULE CLEAN`** under it (the package is judged after assembly),
or when the build says **`STOP`** (everything it prints has failed three builds running): report it with its FAIL line and
what is left. Do not review your own module and do
not polish - the figure review, the visual reviewer and the QA agent come after you. Anything you would polish: list it.

## Report (your final message)
First line: the PASS / FAIL line build_module.py printed. Then: the full log's path, how many build_module.py runs, every
honesty marker with its source, the active-time ratio the build printed, what moved to the handout, every line under
"To fix" or "left as it is", and what you would polish.
