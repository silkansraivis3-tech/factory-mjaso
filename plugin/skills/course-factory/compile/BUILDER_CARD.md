# Builder card - one approved module, start to MODULE CLEAN (2.72.0)

The whole job of a module builder in the whole-course workflow (`orchestration/workflows/build_course.js`). Read this card,
not the course-factory SKILL.md: the SKILL is the operator's process (intake, approval, the laws); the build is below.
WHY (the 2.63.3 M01-M03 run): every builder read SKILL.md, most of compile/GUIDE.md, CATALOGUE.md and the kit's SPEC.md
first - ~130,000 characters carried in every later turn (M02's builder: 98 M cache-read tokens, $19.6 of its $25).

## The rules that never bend
- The words are the APPROVED script's (`working_claude/script/MNN.json`). Never edit it - not a word, a kind, a minute; never
  `content_script.py approve`/`apply`. A finding whose fix is in the script is the operator's: report it, leave it.
- Never type a deck's or a task page's HTML - the compiler writes them. Write only in your module folder, your
  `script/MNN.build.json` (+ `MNN.*` beside it) and `figures/MNN/`.
- A part a person fixed by hand (`data-sme`, an SME comment) is content (L24): the build stops on it and says what to do.
- Honesty markers (`TBD_FROM_SME`, `RIGHTS_REVIEW_REQUIRED` ...) are reported, never deleted to make a check pass.

## The commands (from `<factory>/course-factory`, every python with `-I`)
```
python ../course-module-ui/scripts/design_system.py install <course>/modules/moduleNN
python compile/scripts/compile_module.py <course> --module N --init-build [--seed-from <predecessor>]   once, no sheet yet
python compile/scripts/build_module.py <course> --module N --no-course-pages [--long-pole]               after every change
python compile/scripts/build_module.py <course> --module N --slides s05,s10                             a slide check, seconds
```
- **Iterate narrow, finish whole.** `--slides s05,s10` is the iteration path: the deck laid out in memory as the next build
  lays it out, those slides audited at 1280 x 800 and 1024 x 768, their neighbours compared (L62), what the build's layout
  solver would settle - nothing built, nothing written, seconds. Use it after every change to a slide's layout or words'
  room (a "split", "parts", a template, a picture), and only then build. WHY: most of the 2.72.5 run's 53 builds were one
  layout tried by hand, 60-180 s a try. The whole build is what ends the work: PASS and MODULE CLEAN need every slide at
  1280 x 800, 1024 x 768 and 1280 x 720.
- **A build stops where it fails.** The figures or the compile failed: the answer has them and the words check only, and
  says `NOT RUN: the audits, the fit walk ...` - fix them, build again. The audits and the fit walk run at 1280 x 800
  first; 1024 x 768 and 1280 x 720 run once 1280 x 800 is clean (the answer says `were not run` until then), or all at
  once with `--full`. Do not read a missing size as a clean one: only PASS is.
- **`--draft`** (the script is not approved yet): `the script is not approved` and what follows from it - the words check,
  the course pages, the package's `draft - not packaged` - are expected and never count toward `SAME FINDING 3 BUILDS`.
  The deck and the task pages are walked too: a draft whose only fails are those ends with `DRAFT CLEAN`, and
  `walk_review.py prepare <course> --module N` works on it. A draft is never packaged or uploaded, and never PASS.
- **`WALK FAULTS`** in the answer are measured on the walk's pictures by a machine and are must-fix: a stop whose picture
  is the one before it (Next changes nothing), a figure panel with nothing drawn in it at a stop. Take the stop out, or
  give each stop something to show. The reviewers' brief lists them as already found.
- `--init-build` writes the build sheet and starters. Screens marked `"_seeded"` start from a hand-fixed predecessor's
  drawing or photo: build them AS THEY ARE, change only what the build reports. (2.72.3) It also fills what the module's
  own files decide - a photo slide's photograph (its record's `used_in`, or its description), a question "on the GA from
  slide 4" with that drawing and the places its labels name - and prints each: check them, fill only what is left.
- (2.73.0) **Phase A, no agent:** `--init-build` then puts a PLACEHOLDER of its shape in every picture slot still empty
  (photo slots, a question's picture with its answers' boxes on a grid) - never a blank. A build with placeholders (or a 3D
  starter still `"_todo"`) answers `PHASE A CLEAN MNN` (exit 4) at best, never PASS. Usually Phase A has run already
  (`phase_a.py`): your brief is then `working_claude\visuals\MNN_VISUAL_NEEDS.md` - each slot's kind, shape, real px size,
  words, what it must show and the course catalogue's candidates. Run `build_module.py ... --auto` first (it takes the
  catalogue's good picks), then fill the rest: a photograph 800 px or more into `assets/img` with its `_photo_meta.json`
  record, its entry's `"figure"` on it, the `"placeholder"` keys and file gone. A placeholder never ships.
- Fill the build sheet (each slide's picture, layout, photos - photos from `assets/img` or the Gas Library copy the
  operator names); a starter figure spec is edited only for what the build prints (`figures/MNN/sNN.kit.json`; parts and options:
  `course-visuals/kit/CATALOGUE.md`; never kit.js). **Kit first, a custom figure allowed (L55):** a machine, vessel, device or
  structure the kit lacks is a kit part made in the module's `assets/kit_parts.js` (`course-visuals/kit/PARTS.md`), or a
  `custom_figure` when no kit part shows the idea; a labelled box standing for equipment - a `space` box a pipe runs into,
  or one named for equipment - fails the build (BOX). A 3D slide, only where the figure's why is spatial: its `sNN.kit3d.json` (`course-visuals/kit3d/SPEC.md`,
  `PARTS.md`) - place the parts as on board, delete `"_todo"`. The workflow's 3D step checks and photographs it after you.
- **BUILD FIRST, then fix only what the build prints (2.72.0 - the first 2.72.0 proof run: builders deleted the starters
  and redrew every figure by hand in the studio, 50 minutes and no module built).** Fill the blanks the build names and
  run the build - the starters are drawn already: never delete or rewrite a starter, never open the studio on a figure
  the build did not name. A starter marked `"_pattern"` is a tested, physically correct IGF figure: change only its words
  (to the script's) and its steps' lines. A figure you DO change: place parts by what they stand on or join
  (`"on": "G.deck"`, `"in"`, `"at"`, pipes `"from"`/`"to"` - SPEC.md "Relations"), never a guessed y.
- Run build_module.py IN THE FOREGROUND with the shell's longest timeout (600000 ms). `STILL BUILDING` (exit 3): run the
  SAME command with `--wait` until it answers. Never a second build meanwhile, never an edit while it runs, never end your
  turn while it runs. A first build waits its turn behind another module's first build (one at a time on this computer) -
  expected: it answers STILL BUILDING meanwhile; keep running the same command with `--wait`.

## What a builder must also know
- Fill in the 2D figure starters code chose (`course-visuals/n2d/SPEC.md`): words and data only, never positions; 3D only where the figure's why is spatial.
- Every figure spec carries `"why"` + `"why_text"` - what the figure's steps serve.
- When no kit part shows the idea, write a `custom_figure` (an offline, self-contained file whose steps Next drives).
- The walk review is never the builder's: the workflow's walk judge runs it (by hand: the lead session). The "WALK REVIEW"
  line under MODULE CLEAN says where it stands; never run `walk_review.py` - a builder's own signature is refused.

## Reading its answer - one line per problem, with its fix and file
The answer lists only what fails (the full log's path is its last line - open it only when a line is not enough).

| the line says | do |
|---|---|
| `FIGURE sNN ... small text / label / text zone / inside / cut off` | fix the spec in the studio: `python ../course-visuals/kit/scripts/studio.py <spec> --quick` (its findings in seconds, every step, its real slide, no pictures) until clean, then ONE look with `--step all`, then ONE build. Change the parts it names together. Fewer or shorter words, a part moved, the spec's `size` closer to the panel's shape. At most six studio runs a figure: still not clean, then build and report it |
| `spec: sNN.kit.json: NAMED / LOOSE END / INSIDE / NO GAS / AIM / GRID / TRUTH / LABEL / WAY / READOUT / JOINS <part> ...` | a BLOCK (2.72.0): the figure shows a clear physical error - draw the thing the words name (or take the words out), end the pipe on a part (`"to": "<id>.<port>"`), stand the part on the deck (`"on": "G.deck"`), play the vent in the step that vents, aim the spray (`"aim"`), a drawing under every named caption, a callout's leader on the part it names (LABEL, 2.72.3: `"for": "<id>.top@0.1"` for a space with a part in its middle); (2.72.7) play the valve / pump the way the step's title says (WAY), the tank's liquid with its level readout (READOUT), a valve or pump on its pipe (`"at": "P1@0.4"`, JOINS). The line says which. A pattern that fits does it all (`course-visuals/kit/patterns/`). Sure it is RIGHT on purpose (the line runs on to the shore)? Accept it with its reason in the spec - `"meaning_ok": {"LOOSE END P1": "runs on to the bunker vessel"}` (the key is the line's `<KIND> <part>`) - never twice the same build for one finding. Notes are the figure reviewer's, not yours |
| `FIGURE sNN ... empty` | crop what no step shows, spread the parts, or give the slide `"composition": "wide-left"` when the drawing is tall and narrow |
| `the closer fit was applied to the spec by the build` | nothing to copy (2.72.3): fix only what it lists, in the spec as it now is |
| `... a fit was saved as ... candidate.kit.json` | it was not applied (it would add a meaning BLOCK, or needs the photo row off): fix the spec yourself |
| `COMPILE ... nothing built: ... starter's blanks` | fill exactly what it names in the build sheet (or `compile_module.py ... --fill-slots`: placeholders, 2.73.0) |
| `PHASE A CLEAN MNN ... picture slot(s) still hold Phase A's stand-ins` | fill each from the needs file (above), then ONE build |
| `COMPILE ... the words say X, the drawing's readout shows Y` | make the step's readout agree (`play`), or `"numbers_differ": "<why>"` |
| `COMPILE ... line(s) the module's figures draw are not judged` / `its figure draws "X" - judged not found` | not judged: run the fact-checker on the module once more (`agents/fact-checker.md`); it judges only the figure lines. Judged: change the figure's spec as `fact_check.py fixes` lists it (cut the words, or the source's own words) |
| `COMPILE ... the photo ... is "not a X" by its own record` | a picture of the thing itself, or `"photo_ok": "<why>"` |
| `COMPILE ... the real photograph ... could carry` a question | use the line it gives (areas in % of the photo), or `"photo_declined": "<why>"` |
| `AUDITS ... scrolls / over-filled` | the factory never pages the words: a smaller picture beside them, the words' column wider, or `"parts"` in the build sheet - try it with `--slides` (seconds), then build |
| `LAYOUT (pre-check) - <slide> ... settled` | nothing - the build did it (kept beside the measured-out ways in `MNN_layout_avoid.json`) |
| `AUDITS ... small / low contrast` on a drawing | the figure's column is too narrow - a wider layout, fewer words in the drawing |
| `TASK PAGES - FAIL` | a question graded wrong or a leader line crosses words: the sheet's `"labels"` / `"areas"`, or the drawing |
| `(nothing changed since this build's last answer ...)` | the same report again, nothing built (2.72.3): change what it lists first - a build with no change only repeats it |
| `WALK FAULTS - N to fix` `slide sNN, stops 1, 2, 3: the figure area is blank` / `stop 3: the picture is the same as the stop before it` | the figure shows nothing (or only its title) until a later stop, or a Next shows nothing new: start the figure's steps at the first stop, give every stop its own line or step, or take the stop out |
| `SAME FINDING 3 BUILDS RUNNING: ...` | your changes have not moved it (2.72.7): never build for it again - list it in your report; fix only what else the build prints |
| `STOP - everything this build prints has failed 3 builds running` | STOP now and report: the judges and the one fix round take it from here |

Anything the table does not cover: `compile/GUIDE.md` - §2 layout, §2b photos and empty space, §2c sheet choices, §2d task
pages, §2e drawings - read only that section.

## Stop
At **PASS**, or **`FAIL MNN - course package`** with **`MODULE CLEAN`** under it (the package is judged after assembly).
Or (2.72.7) when everything the build prints has failed three builds running - the build says **`STOP`**: report it with
its FAIL line and list what is left. WHY: the 2.72.5 run's M02 / M03 made 20 builds each without PASS (s05 over-filled in
all 20); a FAIL with what is left listed goes straight to the judges - no fresh agent carries on (that is only for a
builder that ended mid-build or with no build answer).
Do NOT review your own module and do not polish - the workflow's FIGURE review (every figure at projector size, a reviewer
who did not build it), the WALK judge (every slide at every stop and every question of every task page - the one visual
review; never run walk_review.py yourself) and the QA agent look after you. Anything you would polish: list it.

## Report (your final message)
First line: the PASS / FAIL line build_module.py printed. Then: the full log's path, how many build_module.py runs, every
honesty marker with its source, the Track A buckets and Track B ratio the build printed, what moved to the handout, every
line under "To fix" or "left as it is", and what you would polish.
