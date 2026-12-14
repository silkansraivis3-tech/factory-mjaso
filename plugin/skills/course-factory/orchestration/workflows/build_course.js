/* NOVIKONTAS Course Factory - build a whole course in the six stages of orchestration/GUIDE.md.
 *
 * Pass this to the Workflow tool as `script`, with `args`:
 *
 *   { master:  "<absolute path to the operator's folder - it holds source_files/>",
 *     title:   "<the course's name>",
 *     factory: "<the course-factory skill folder>"             (optional: the installed plugin's otherwise)
 *     modules: [1, 2, 3, ...]                                   (pass 2: the module numbers to write and build)
 *     ai:      { session: "<the orchestrating session>", for: "<the expert>" }   (optional - see below)
 *     wave:    4                                                (optional: module pipelines at once)
 *     first_ok: true                                            (pass 2: the owner has looked at the first module)
 *     notes:   "<the operator's words for every agent>" }       (optional)
 *
 * The first module is built alone and the run stops: the owner looks at its deck before any other module starts, so a
 * fault in a layout or a rule is caught once, not in every module. Run again with first_ok when he is content.
 *
 * Pass 1 (no `modules`): stage 1 (intake + KB) and stage 2 (outcomes), then STOP for the expert's approval - unless `ai`
 * is given, when the AI accepts the Sub-ILO proposals and the page for the expert, records it, and returns the modules.
 * Pass 2 (with `modules`): per module, stage 3 (script + its two reviewers), the approval (the expert's, or the AI's with
 * `ai`), stage 4 (build) and stage 5 (the one-sheet visual review); then stage 6 for the whole course.
 * `ai` is used only when the owner said in words that the AI decides for the expert tonight; every such decision is
 * signed "AI (<session>) for <expert>" and listed for the expert's later review.
 */

export const meta = {
  name: 'novikontas-build-course',
  description: 'Build a course in six stages: intake + KB, outcomes, scripts, build, visual review, package',
  phases: [
    { title: 'Intake', detail: 'The knowledge base from source_files, unasked' },
    { title: 'Outcomes', detail: 'Modules, minutes, ILO map, Sub-ILO proposals - then the expert approves' },
    { title: 'Script', detail: 'One writer a module, then the fact-checker and the cold trainee' },
    { title: 'Build', detail: 'One builder a module, until MODULE CLEAN' },
    { title: 'Review', detail: 'One contact sheet a module, judged by someone who did not build it' },
    { title: 'Package', detail: 'The course pages, the scorecard and the LND package check' },
  ],
}

const A = args || {}
const F = A.factory || '<the course-factory skill folder: Glob **/course-factory/scripts/course_gate.py, the newest plugin version>'
const UX = A.factory ? `${A.factory}/../course-module-ux/measure/scripts` : '<the course-module-ux skill folder>/measure/scripts'
const AGENTS = A.factory ? `${A.factory}/../../agents` : '<the plugin folder>/agents'
const C = `${A.master}/course`
const NOTES = A.notes ? `\n\nTHE OPERATOR SAYS, FOR THIS RUN: ${A.notes}` : ''
const AI_BY = A.ai ? `AI (${A.ai.session}) for ${A.ai.for}` : ''
const SEEN = `\n\nSEEN IN EARLIER MODULES: if ${C}/working_claude/SEEN_IN_EARLIER_MODULES.md exists, read it first - the faults the
visual reviewers found in the modules built before this one. This module must not have them.`
const SONNET = { model: 'sonnet', effort: 'medium' }
const two = (n) => String(n).padStart(2, '0')
const ONE_SHELL = 'Run every command in the FOREGROUND with the longest timeout the shell allows; never end your turn while one runs.'

/* ---------------------------------------------------------------- 1 · intake + knowledge base */
phase('Intake')
const INTAKE = {
  type: 'object', required: ['kb_ok', 'output'],
  properties: { kb_ok: { type: 'boolean' }, skipped: { type: 'array', items: { type: 'string' } }, output: { type: 'string' } },
}
const intake = await agent(`Run, in ONE shell call, and report. ${ONE_SHELL}

    python "${F}/scripts/course_memory.py" start "${A.master}" --title "${A.title}"

kb_ok = true when it printed "Knowledge base made", "refreshed", "already up to date" or "already recorded"; else false.
skipped = each line of ${A.master}/source_files/KNOWLEDGE_BASE/SKIPPED_FILES.md that starts with "- ". output = the last
15 lines printed. Fix nothing, write nothing else.`, { label: 'intake:kb', phase: 'Intake', schema: INTAKE, model: 'sonnet', effort: 'low' })
if (!intake || !intake.kb_ok) return { stopped: 'no knowledge base - no script', intake }

/* ---------------------------------------------------------------- 2 · outcomes */
if (!A.modules) {
  phase('Outcomes')
  const OUT = {
    type: 'object', required: ['modules', 'page', 'proposals'],
    properties: {
      modules: { type: 'array', items: { type: 'number' } }, page: { type: 'string' },
      proposals: { type: 'number' }, approved: { type: 'boolean' }, open: { type: 'string' },
    },
  }
  const outcomes = await agent(`Stage 2 of ${F}/orchestration/GUIDE.md for the course in ${A.master}. Read that page, then
${F}/orchestration/INPUTS.md and ${F}/bloom/GUIDE.md - nothing else of the factory. Find the programme and the model course
in source_files; search the knowledge base with ${F}/kb/scripts/kb_tool.py search (cite what you use).

Write working_claude/architecture.json (modules one per programme topic, minutes adding up to the programme's, Main ILOs
verbatim, Sub-ILOs), then:
    python "${F}/scripts/make_architecture_page.py" --course "${C}" --check      until it has nothing that stops approval
    python "${F}/scripts/make_architecture_page.py" --course "${C}"
    python "${F}/scripts/pedagogy_review.py" draft --course "${C}"
    python "${F}/scripts/pedagogy_review.py" next --course "${C}"    and answer each with propose / task, until it says done
Propose a better Sub-ILO only where it gains a clearer verb, the right Bloom level or a measurable standard; never touch a
Main ILO. Then:
    python "${F}/scripts/pedagogy_review.py" proposals --course "${C}"
${A.ai ? `The owner asked the AI to decide for the expert tonight. Then run, and say so in "open":
    python "${F}/scripts/pedagogy_review.py" accept-all --course "${C}" --ai "${A.ai.session}" --for "${A.ai.for}"
    python "${F}/scripts/make_architecture_page.py" --course "${C}"
    python "${F}/scripts/make_architecture_page.py" --course "${C}" --approve --by "${AI_BY}"
approved = the approve printed no stop.` : 'Do NOT approve anything: the expert does. approved = false.'}
modules = the module numbers of the architecture. page = the path of ARCHITECTURE_REVIEW.html. proposals = how many
Sub-ILO proposals. open = what the expert must still decide, in plain words.${NOTES}`,
    { label: 'outcomes', phase: 'Outcomes', schema: OUT })
  if (!A.ai || !(outcomes && outcomes.approved)) {
    return { stage: 2, intake, outcomes, next: 'The expert approves the page and the Sub-ILO proposals; then run again with modules.' }
  }
  A.modules = outcomes.modules
}

/* ---------------------------------------------------------------- the gate, checked - not trusted */
const GATE = { type: 'object', required: ['open', 'output'], properties: { open: { type: 'boolean' }, output: { type: 'string' } } }
const gate = await agent(`Run exactly this and report: python "${F}/scripts/course_gate.py" "${C}"
open = true only if it exited 0. output = what it printed, word for word. Fix nothing.`,
  { label: 'gate', phase: 'Script', schema: GATE, model: 'sonnet', effort: 'low' })
if (!gate || !gate.open) return { stopped: 'the gate is closed', gate }

/* ---------------------------------------------------------------- 3 · script, its reviewers, the approval */
const SCRIPT = {
  type: 'object', required: ['module', 'gates_failing', 'approved'],
  properties: { module: { type: 'number' }, gates_failing: { type: 'number' }, approved: { type: 'boolean' }, said: { type: 'string' } },
}
const write = (n) => `Write module ${n}'s content script. Read ${F}/script/GUIDE.md - the writer card - and NOTHING else of the
factory; never a rule file (the check reads the rules and prints findings). Course: ${A.master}.
    python "${F}/scripts/module_skeleton.py" make "${C}" --module ${n}
    python "${F}/kb/scripts/kb_tool.py" search <the KB> "<words>" --course "${C}"     for every fact; cite it in "src"
    python "${F}/scripts/content_script.py" check "${C}" --module ${n}               until no gate fails
${ONE_SHELL} gates_failing = the gate fails check still prints. approved = false.${SEEN}${NOTES}`
const review = (n, who) => `Act as the ${who} agent: read ${AGENTS}/${who}.md and do exactly what it says for module ${n} of
${A.master} (script: ${C}/working_claude/script/M${two(n)}.json). Return its change list as "said".`
const carryOut = (n, fc, tr) => `The two reviewers of module ${n} left these change lists. Carry out each item in the script
(${C}/working_claude/script/M${two(n)}.json) once - the writer card ${F}/script/GUIDE.md says how; nothing else of the factory.
Then run python "${F}/scripts/content_script.py" check "${C}" --module ${n} until no gate fails, and
python "${F}/scripts/content_script.py" render "${C}" --module ${n}.
${A.ai ? `The owner asked the AI to decide for the expert tonight: then run
    python "${F}/scripts/content_script.py" approve "${C}" --module ${n} --by "${AI_BY}"
approved = it printed no stop.` : 'Do NOT approve: the expert does. approved = false.'}

FACT-CHECKER:
${(fc && fc.said) || '(nothing returned)'}

COLD TRAINEE:
${(tr && tr.said) || '(nothing returned)'}${NOTES}`

/* ---------------------------------------------------------------- 4 · build, 5 · visual review */
const BUILT = {
  type: 'object', required: ['clean', 'last_line'],
  properties: { clean: { type: 'boolean' }, last_line: { type: 'string' }, builder: { type: 'string' } },
}
const build = (n, fails) => `Build module ${n} of ${A.master}. Read ${F}/compile/BUILDER_CARD.md - it is your whole job - and
nothing else of the factory.
    python "${F}/compile/scripts/build_module.py" "${A.master}" --module ${n} --no-course-pages
until it prints MODULE CLEAN (or PASS). ${ONE_SHELL}
${fails ? `The visual reviewer failed these - fix exactly them, then build again:\n${fails}\n` : ''}Never run walk_review.py: the
review is someone else's. clean = it printed MODULE CLEAN or PASS. builder = "build:${n} (workflow builder)".${SEEN}${NOTES}`
const VIS = {
  type: 'object', required: ['signed', 'fails'],
  properties: { signed: { type: 'boolean' }, fails: { type: 'array', items: { type: 'string' } }, notes: { type: 'string' } },
}
const pictures = (n) => `Picture pass for module ${n} of ${A.master}, before its build. Act as the visual-sourcer agent: read
${AGENTS}/visual-sourcer.md and follow it. From the approved script (${C}/working_claude/script/M${two(n)}.json) list every
slide and task that shows a thing (its "picture", "visual", a case or question about a thing, a task's rig), and find each
picture in ONE pass: the subject libraries first - python course-visuals/scripts/photo_search.py library "<words>" searches every
library on G:/My Drive/Course Libraries (aboard photos before neutral before ashore, cleared before credited; one a subject check
failed is left out) - then the course's found_sources, then the web (Wikimedia Commons, the makers' own pages) only for what the
libraries lack. A web photo of any licence is used with its credit; take it with photo_search.py take ... --subject <the course's
library id> so it joins that library (a library photo is placed with use_asset.py and its credit kept). Save each into ${C}/modules/module${two(n)}/assets/img with its credit in _photo_meta.json, and name it in the
build sheet (${C}/working_claude/script/M${two(n)}.build.json) as the slide's "figure". Never crop by hand - the deck fits one
image to every screen. Each photo once in the course. What is not found in about five minutes is a "photo_to_take" with the
best stand-in. Write "picked_by": "pictures:${n} (workflow picker)" in each record. ${ONE_SHELL} found = how many placed; to_take = the slides left as photo_to_take.${SEEN}${NOTES}`
const PICS = {
  type: 'object', required: ['found'],
  properties: { found: { type: 'number' }, to_take: { type: 'array', items: { type: 'string' } } },
}
const pictureCheck = (n) => `Subject check of the pictures of module ${n} of ${A.master}, before its build. You did NOT pick them.
Read ${AGENTS}/picture-checker.md and follow it: ${F}/scripts/picture_check.py queue "${A.master}" --module ${n}, look at each
picture it lists once, and record what you see with picture_check.py record, checker "picture-check:${n} (workflow checker)".
${ONE_SHELL} checked = pictures recorded; failed = each picture whose verdict does not pass, with the reason.${NOTES}`
const CHECKED = {
  type: 'object', required: ['checked', 'failed'],
  properties: { checked: { type: 'number' }, failed: { type: 'array', items: { type: 'string' } } },
}
const compose3d = (n) => `Compose the 3D scenes of module ${n} of ${A.master}. The builder placed the parts only. Read
${AGENTS}/scene-composer.md and follow it: it sets each scene's camera, framing and what each step lights, looking at the
rendered picture of every step before it reports. If ${C}/working_claude/figures/M${two(n)} holds no .kit3d.json, change
nothing and answer composed = 0. ${ONE_SHELL} composed = the scenes you looked at and set; problems = each part the builder
must fix.${NOTES}`
const COMPOSED = {
  type: 'object', required: ['composed'],
  properties: { composed: { type: 'number' }, problems: { type: 'array', items: { type: 'string' } } },
}
const look = (n, builders) => `You did NOT build or fix module ${n}. Review it as the owner would: gate 9 first - a slide that does not
teach is a fail (the wrong subject or a shore photo on a ship slide, a half-empty slide, a question that only repeats the
slide before it, the right option plainly the longest, a box standing in for a machine) - then gates 5 and 6.
    python "${UX}/walk_review.py" sheet "${A.master}" --module ${n}
Read the brief it names (visual_brief.md) and each contact sheet once: it shows the module as a whole (variety, rhythm,
the same point twice). The tiles are too small to judge a slide by: open each slide's last-stop tile (sNN_kK.png, the
highest K) at FULL SIZE for EVERY unit the sheet raises any question on, and for every picture of a thing and every
question with options. A fail you did not open at full size is not allowed; a pass of a slide you doubted and did not open
is not allowed either.
Write your JSON exactly as the brief says to a file beside the brief (visual.json), with "reviewed_by":
"visual:${n} (workflow reviewer)", then:
    python "${UX}/walk_review.py" sign-visual "${A.master}" --module ${n} --review <that file> ${builders.map((b) => `--built-by "${b}"`).join(' ')}
signed = it exited 0 or 1. fails = each line it printed under OPEN FAILS. notes = your five notes in one line each.`

async function oneModule(n) {
  const s = await agent(write(n), { label: `script:${n}`, phase: 'Script', schema: SCRIPT })
  const [fc, tr] = await parallel([
    () => agent(review(n, 'fact-checker'), { label: `facts:${n}`, phase: 'Script', ...SONNET }),
    () => agent(review(n, 'task-readiness'), { label: `cold:${n}`, phase: 'Script', model: 'haiku' }),
  ])
  const done = await agent(carryOut(n, fc, tr), { label: `script-fix:${n}`, phase: 'Script', schema: SCRIPT })
  if (!done || !done.approved) return { module: n, stage: 3, script: done || s, next: 'the expert approves the script' }
  const pics = await agent(pictures(n), { label: `pictures:${n}`, phase: 'Build', schema: PICS, ...SONNET })
  const seen = await agent(pictureCheck(n), { label: `picture-check:${n}`, phase: 'Build', schema: CHECKED, ...SONNET })
  if (seen && seen.failed && seen.failed.length) {            /* one more pass of the picker for the failed ones, then a new look */
    await agent(`${pictures(n)}\n\nOnly these failed the independent subject check - replace each with a picture of what its slide names, aboard a ship:\n${seen.failed.join('\n')}`,
      { label: `pictures2:${n}`, phase: 'Build', schema: PICS, ...SONNET })
    await agent(pictureCheck(n), { label: `picture-check2:${n}`, phase: 'Build', schema: CHECKED, ...SONNET })
  }
  const builders = [`build:${n} (workflow builder)`]
  let b = await agent(build(n),{ label: `build:${n}`, phase: 'Build', schema: BUILT, ...SONNET })
  if (!b || !b.clean) return { module: n, stage: 4, build: b }
  await agent(compose3d(n), { label: `compose3d:${n}`, phase: 'Build', schema: COMPOSED, model: 'opus', effort: 'medium' })   /* the camera is an Opus job, never the builder's */
  let v = await agent(look(n, builders), { label: `visual:${n}`, phase: 'Review', schema: VIS, ...SONNET })
  if (v && v.fails && v.fails.length) {                       /* one fix round, one more look - never a third; the slot takes the next module only after this */
    builders.push(`fix:${n} (workflow fixer)`)
    b = await agent(build(n, v.fails.join('\n')).replace(`build:${n} (workflow builder)`, builders[1]),
      { label: `fix:${n}`, phase: 'Build', schema: BUILT, ...SONNET })
    v = await agent(look(n, builders), { label: `visual2:${n}`, phase: 'Review', schema: VIS, ...SONNET })
  }
  const open = (v && v.fails) || []
  /* done only when the look is signed with no open fail; what is left goes to a named person (walk_review.py accept) */
  return { module: n, stage: 5, done: !!(v && v.signed && !open.length), build: b, visual: v, pictures: pics, for_operator: open }
}

if (!A.first_ok && A.modules.length > 1) {                    /* the owner looks at the first module before the rest */
  const first = await oneModule(A.modules[0]).catch((e) => ({ module: A.modules[0], error: String(e) }))
  return { stopped: 'the owner looks at the first module before any other is built', first,
    next: `Open module ${A.modules[0]}'s deck and judge about ten slides; fix the factory if a layout or rule is wrong, then run again with first_ok: true and the other modules.` }
}

const WAVE = Math.max(1, A.wave || 4)
let free = WAVE
const waiting = []
async function place(work) {
  while (free === 0) await new Promise((go) => waiting.push(go))
  free--
  try { return await work() } finally { free++; const next = waiting.shift(); if (next) next() }
}
const results = await parallel(A.modules.map((n) => () => place(() => oneModule(n).catch((e) => ({ module: n, error: String(e) })))))

/* ---------------------------------------------------------------- 6 · package */
phase('Package')
const built = results.filter((r) => r && r.stage === 5).map((r) => r.module)
const pack = built.length ? await agent(`Run, in the FOREGROUND, and report the last lines of each:
    python "${F}/compile/scripts/compile_course.py" "${A.master}"
${built.map((n) => `    python "${F}/compile/scripts/build_module.py" "${A.master}" --module ${n}`).join('\n')}
    python "${F}/scripts/gold_standard.py" score "${C}"
    python "${F}/scripts/course_overview.py" "${C}"
    python "${UX}/walk_review.py" order "${A.master}"
    python "${F}/scripts/check_course_package.py" "${A.master}"
Fix nothing. Say which modules printed PASS, whether walk_review order passed and whether the package check passed.`, { label: 'package', phase: 'Package', ...SONNET }) : null

return {
  intake: { skipped: intake.skipped || [] },
  modules: results,
  waiting_for_expert: results.filter((r) => r && r.stage === 3).map((r) => r.module),
  not_done: results.filter((r) => r && r.stage === 5 && !r.done).map((r) => r.module),
  not_built: results.filter((r) => r && (r.stage === 4 || r.error)).map((r) => r.module),
  for_operator: results.filter((r) => r && r.for_operator && r.for_operator.length).map((r) => ({ module: r.module, fails: r.for_operator })),
  ai_decided: A.ai ? `every approval in this run is signed "${AI_BY}"; ${C}/working_claude/AI_ACCEPTED_SUB_ILOS.md lists the Sub-ILOs` : '',
  package: pack,
}
