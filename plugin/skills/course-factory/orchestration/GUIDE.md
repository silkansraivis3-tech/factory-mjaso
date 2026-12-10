# Build a whole course - the six stages, what each reads and writes

One page. Each stage names the only files it reads; an agent of a stage reads nothing else of the factory (no rule
files: the checks read the rules and print findings). `workflows/build_course.js` runs these stages with agents; a session
working by hand runs the same commands in the same order. The input formats are in `INPUTS.md`.

Paths: `<master>` is the operator's folder (it holds `source_files/`); `<course>` is `<master>\course` (the factory's own
folder; `workspace.py` names it). Scripts are under the course-factory skill folder.

| # | Stage | Who | Reads | Runs | Writes | Done when |
|---|---|---|---|---|---|---|
| 1 | Intake + KB | one agent, Sonnet low | `source_files/` | `scripts/course_memory.py start <master> --title "<name>"` (builds the KB unasked); `kb/scripts/kb_tool.py sources <kb> --course <course>` | `course/working_claude/COURSE_STATE.md`, `intake.json` (the KB decision), `source_files/KNOWLEDGE_BASE/` with `SKIPPED_FILES.md` | the KB decision is recorded; the skipped list is told to the operator |
| 2 | Outcomes | the session's model | `INPUTS.md`, the programme, the KB (`kb_tool.py search`), `bloom/GUIDE.md` | `make_architecture_page.py --course <course> --check`, then without `--check`; `pedagogy_review.py draft / next / propose` per outcome; `pedagogy_review.py proposals` | `working_claude/architecture.json`, `ilo_map.json`, `pedagogy_review.json`, `to_review/ARCHITECTURE_REVIEW.html` | the expert approved the page (`make_architecture_page.py --approve --by`) and accepted or rejected each Sub-ILO proposal |
| 3 | Script, per module | one writer a module, session's model | `script/GUIDE.md` (the writer card) and the KB - nothing else | `module_skeleton.py make <course> --module N`; `kb_tool.py search`; `content_script.py check` until no gate fails; `render` | `working_claude/script/MNN.json`, `to_review/MNN_SCRIPT_REVIEW.html` | no gate fails |
| 3b | Script review | `fact-checker` + `task-readiness` agents, side by side | the script and the KB (fact-checker); the slides before each question (task-readiness) | their own commands (`plugin/agents/*.md`) | their change lists | the writer carried out both lists once, `check` has no gate fail, the expert approved (`content_script.py approve --by`) |
| 3c | Pictures, per module | one picture agent a module (`plugin/agents/visual-sourcer.md`), Sonnet medium | the approved script, the Gas Library index, the course's `found_sources` | the libraries first, then the web, in ONE pass | the photos in `modules/moduleNN/assets/img` with `_photo_meta.json` credits; each slide's `figure` in `MNN.build.json` | every slide about a thing has its picture or a `photo_to_take` with a stand-in |
| 4 | Build, per module | one builder a module, Sonnet medium | `compile/BUILDER_CARD.md` and nothing else | `compile/scripts/build_module.py <master> --module N --no-course-pages` until `MODULE CLEAN` | `modules/moduleNN/` | `MODULE CLEAN` (the walk review is stage 5's) |
| 5 | Review, per module | one visual reviewer a module, Sonnet medium - never the builder | the contact sheet: `walk_review.py sheet` -> `_build/walk/MNN/sheets/MODULE*.png` (12 tiles a picture, usually two) and its `visual_brief.md` | `course-module-ux/measure/scripts/walk_review.py sheet <master> --module N`; `sign-visual ... --review <json> --built-by "<builder>"`; `gold_standard.py score <course>` | `_build/MNN_walk_review.json`, `_build/MNN_visual_notes.json` | `walk_review.py verify` passes; `build_module.py` prints `PASS MNN` |
| 6 | Package + publish | the orchestrator alone | the built modules | `compile_course.py`, `course_overview.py`, `check_course_package.py`, then `course_portal.py upload` | `COURSE.html`, the LND package | the package check passes |

## The rules that hold it together

- **Everything shared is decided at stage 2**, before any module starts: the minutes per module, the module split, the
  ILO map, the Sub-ILO wording. `scripts/course_gate.py` refuses a module until the page is approved and the KB exists.
- **One slide changed after the build: `scripts/slide.py`.** Words (propose, apply, that slide's fact check, approve), picture,
  layout and focus (build sheet, `_photo_meta.json`) and the build of that slide in one command; a step that stops says so.
- **No KB, no script.** Stage 1 builds the knowledge base from `source_files/`; a decline counts only when there is no
  source file at all.
- **The factory is frozen during a run.** A course is built with one factory commit, pinned in
  `working_claude/FACTORY_PIN.json` (the first build on a clean tree pins it); `build_module.py` stamps every log and
  `_last.json` with the commit and a dirty flag, and refuses to build on another commit or an uncommitted tree unless
  started with `--factory-change "<why>"`. A factory bug a builder meets goes to `working_claude/FACTORY_FIXES.md`
  (`factory_freeze.py queue add <course> "<finding>" --file F --module N --slide sNN`), never into the factory the
  builds read. Between rounds the orchestrator fixes the whole queue in a separate factory worktree or branch, runs the
  tests, merges, moves the pin once (`factory_freeze.py pin <course>`), then rebuilds only what `factory_freeze.py stale
  <course>` lists (modules whose last build used another commit).
- **One agent, one folder.** A module's agents write only `modules/moduleNN/` and `working_claude/script/MNN.*`; the
  course pages, the package and the publish are the orchestrator's alone (stage 6).
- **The owner looks at the first module before the rest are built.** Pass 2 builds the first module alone and stops; a
  fault in a layout or a rule is fixed in the factory once, then the other modules run (`first_ok`).
- **Pictures before the build.** Stage 3c finds every picture in one pass; the builder only places them and never crops
  by hand (the deck fits one image to every screen).
- **A second agent looks at the pictures (stage 3c, before the build).** The picker never judges its own picks:
  `plugin/agents/picture-checker.md` runs `scripts/picture_check.py` and records, for each new or changed picture, what it
  sees, whether that is what the slide names, aboard / ashore / neutral, and any wrong-subject flag. Verdicts are kept with
  the file's hash; the pre-check refuses a module whose pictures lack a passing, current one (a named person's `accept`
  with a reason is the only escape; placeholders and `photo_to_take` stand-ins are only flagged).
- **Photos fast (stage 3c), about 2 minutes a picture** - `course-visuals/scripts/photo_search.py`: `needs <course>` once
  for the whole course (each subject searched once), then per picture `library "<words>"` first (every subject library,
  aboard before neutral before ashore, cleared before credited), else the web only for what the libraries lack:
  `search "<words>" --shape ...` -> ONE look at the contact sheet -> `take <candidates.json> <n> --course ... --module N --slide sNN --subject <library id>`
  (every web photo taken joins the subject library). When a course is finished, `photo_search.py harvest <course> --subject <library id>`
  adds its used photos to that library once each (never on a course still being built).
- **Agents never wait for pictures.** At most 2 minutes a picture on the web; a web call that hangs past 60 s is
  dropped; place the best stand-in the course or its libraries already have, with `photo_to_take`, and move on. The
  build never waits on a search; real photos are swapped in later.
- **A one-slide fix rebuilds that slide.** After a PASS, `build_module.py` rebuilds and re-reviews only what changed;
  one full build before signing.
- **Models.** Builders, picture agents and reviewers on Sonnet, in waves of `args.wave`; the session's own model only
  for design, rules and the outcomes stage.
- **A reviewer is never the builder.** `walk_review.py sign-visual` refuses a builder's name.
- **A module is looked at right after its first clean build, not after the course.** The next module in a builder's queue
  starts only when this one's review is signed with no open fail (or a named person accepted it). Each signed review
  refreshes `working_claude/SEEN_IN_EARLIER_MODULES.md`, which the writer, picture and builder briefs read, so one fault
  is not made twelve times. `walk_review.py order <master>` fails a course where a module was built after one with no clean look.
- **Two looks, never a third.** Stage 5: the first review, one fix round by the builder, one review of the new sheet.
  What still fails goes on the operator's list (`walk_review.py accept` / `reopen` are the operator's own).
- **Fixes after the build** are not this workflow: `fix/GUIDE.md`, one sweep, one check.

## The expert's decisions, and the AI standing in

The expert accepts the Stage 2 page, each Sub-ILO proposal (`pedagogy_review.py accept / reject`) and each script
(`content_script.py approve`). Main ILOs never change. When the owner has said in words that the orchestrating AI decides
for an expert (an overnight run), the AI does it and records that it did:

    pedagogy_review.py accept-all --course <course> --ai "<session>" --for "<expert>"
    make_architecture_page.py --course <course> --approve --by "AI (<session>) for <expert>"
    content_script.py approve <course> --module N --by "AI (<session>) for <expert>"

`working_claude/AI_ACCEPTED_SUB_ILOS.md` lists every Sub-ILO the AI accepted; the expert rejects any of them later and
the programme's words come back.

## Visual review rubric (stage 5)

The reviewer reads the contact sheet for the module as a whole and judges every slide at full size (its last-stop tile).
Fails: gate 5 (spills, cut, overlaps, too small, contrast, half-empty, a slide about a thing without its picture, the same
point twice, an obvious answer, callouts that match nothing), gate 6 (instructor-only matter on a trainee screen).
Notes: brand, and variety short of a run of three alike. Gate 7 is a person's check of every AI
picture (`walk_review.py ai-check`; verify does not pass the module without it). The full wording is in `walk_review.py` (`VISUAL_RUBRIC`, `VISUAL_GATES`) and in each module's
brief. `walk_review.py prepare` (a contact sheet a slide) stays for the one slide a module sheet cannot settle.

## Limits of one computer

Builds queue on the browser slots (`scripts/browser_slots.py`); more builders than slots buy nothing. Run at most
`args.wave` module pipelines at once (default 4). The Workflow tool caps subagents at 20.
