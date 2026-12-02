# Bloom - the level each outcome asks for, and the tasks that reach it

Read this lane at Stage 2, when the experts' pedagogy documents are made, and when an outcome or a task is judged. The
data is `knowledge/bloom.json` (levels, verbs, what each mechanic reaches) and `knowledge/ilo-elevation.json` (the
raise-or-keep method); the report is `scripts/bloom_map.py`. Bloom reach is measured and shown as notes; the gate is
only that a Sub-ILO's wording changes when the expert accepts it.

**One rule for the level.** Each Sub-ILO's level is decided once, outcome by outcome, by the elevation method (§4): raised
to the level its content naturally supports, or kept with a code and a reason; the expert accepts or rejects it. The
script then teaches and checks each Sub-ILO at that decided level. There is no blanket "one level a course".

**The rules (Instructor-Led Course Design Framework, `bloom.json` `"rules"`):** tag every outcome with one level (B1);
never raise a regulator's outcome by rewording it (B2); the job sets the level - a must-know rule stays at Remember
(B3); look for tags that are too low (B4); the trainee practises at the tagged level at least once and is assessed at it
(B5); lower levels are prerequisites, not separate lessons (B6); no quota of higher-level outcomes (B7). Bloom is a tag:
the task type chooses the method (`instructor-led/GUIDE.md`).

## 1 - The six levels

| | Level | The trainee can ... | Tablet tasks that reach it |
|---|---|---|---|
| 1 | Remember | recall a fact, a name, a number | choose one, label, tap the part |
| 2 | Understand | give the reason or the meaning in their own words | match, sort into groups, order |
| 3 | Apply | use a rule, a procedure or an aid | operate the panel, set the value, read the instrument |
| 4 | Analyse | find what matters or what is wrong; compare | find the fault, find the hazards, rebuild the incident, a scenario |
| 5 | Evaluate | decide and say why; judge a decision | choose-and-justify, spot the errors in a filled-in document, compare, build the plan |
| 6 | Create | make a plan, a procedure, a checklist | build the plan comes near; real creation is the practical exercise |

## 2 - Judging what the list cannot

- **An outcome's level is its highest leading verb.** "Identify the tank types and describe their construction" is
  Understand.
- **A verb that depends on the sentence** (select, determine, check, prepare): decide from what the trainee is seen
  doing and write `"bloom": n` on the Sub-ILO. The Stage 2 page asks the question that tells the levels apart.
- **A verb of the hands or the team** (dons, rigs, launches; orders, briefs, challenges) has no Bloom level. Give one only
  to the thinking inside it; name the standard instead (time, sequence, tolerance, must-pass step).
- **A question can sit above its mechanic's usual level** when the answer must be worked out from a real case:
  `"bloom": 4, "bloom_why": "<what the trainee works out>"`.
- **Difficulty is not level.** An obscure number is still Remember.
- **Weak verbs** (know, understand, be aware): a Main ILO stays verbatim; a Sub-ILO may be re-expressed with a verb an
  assessor can see, approved by the expert.

**Choosing the verb of an outcome we write** (a Sub-ILO added or re-expressed; never a regulator's wording): name the job
task, set the level from it, take the plainest verb of that level (`bloom.json` `"verb_guide"`), finish the sentence
(verb + object + condition + standard), and check two assessors would agree. One verb per outcome; plain verbs; third
person ("States", "Uses", "Decides"). Avoid understand, know, be aware of, demonstrate knowledge of, discuss.

| Level | Job task | Verbs | Assess with |
|---|---|---|---|
| Remember | recall with no aid | state, list, name, label, recognise | recall item, oral question |
| Understand | give the reason or meaning | explain, describe, summarise, classify | "explain why", teach-back |
| Apply | use a rule, procedure or aid | use, carry out, complete, calculate, operate, read, select | worked task with the aid |
| Analyse | find what matters or is wrong | compare, distinguish, diagnose, trace, find the cause of | scenario with data |
| Evaluate | judge and commit to a decision | decide, judge, justify, prioritise, recommend | scenario decision with justification |
| Create | produce a new plan or document | plan, draft, design, prepare, propose | product against a checklist |

## 3 - Tasks that reach a level

What the outcome asks to know by heart keeps its recall question; a higher task is added on top.

| From | To | On the tablet |
|---|---|---|
| choose the definition | Apply | set the value on a gauge, operate the panel, read the instrument and act on it |
| tap the part | Apply | tap where you would act - the valve to close, the point to measure |
| order the steps | Apply | line up the valves for the operation, in order |
| match term to definition | Analyse | match each symptom to its cause |
| choose the fact | Analyse | find the hazards in the scene; a wrong reading - what is the fault? |
| choose the action | Evaluate | choose-and-justify; a scenario that shows the consequence |
| - | Evaluate | spot the errors in a colleague's filled-in permit or plan |
| order the steps | Evaluate | build the plan from cards, some of which do not belong; rebuild the incident |

```
python scripts/bloom_map.py --course <course>              the whole course, from architecture.json
python scripts/bloom_map.py --course <course> --module 1   one module, from its content script
```

It prints the level of every outcome, the level each task reaches, the tasks below their Sub-ILO and the Sub-ILOs no
practice reaches before they are checked - all notes - with the tasks that would reach them.

## 4 - The experts' documents: raise or keep, one outcome at a time

Before any script, the experts get **Bloom now** (the old course), **Bloom proposed** and **Teaching and learning
activities**, topic by topic. The outcomes' words are read from the architecture; the documents cannot change one.

```
python scripts/pedagogy_review.py draft   --course <course>
python scripts/pedagogy_review.py next    --course <course>   the ONE outcome to decide - later, the ONE task to propose
python scripts/pedagogy_review.py propose --course <course> --module 4 --topic 4.1 --decision raise --level 4 \
        --text "<the re-worded outcome>" --does "<what the learner does at that level>" --why "<why>"
python scripts/pedagogy_review.py propose --course <course> --module 4 --topic 4.2 --decision keep --codes PRE,CNF --why "<why>"
python scripts/pedagogy_review.py task    --course <course> --module 4 --topic 4.1 --tla key-feature --how "<the task>" --fit strong
python scripts/pedagogy_review.py check   --course <course>
python scripts/pedagogy_review.py render  --course <course>   to_review\pedagogy\ (.docx, .html, .pdf)
```

Run `next`, answer that outcome only, run `next` again; never judge two at once or write a decision into the file by
hand. An answer that fails a check is not saved: answer it again.

- **Now** is what the old course made the trainee do: the highest level it both taught and asked. `how`, `checked`,
  `where` say how, by what and in which files.
- **Raise is the default**, to the level the content naturally supports (usually Apply or Analyse on a basic course;
  Evaluate needs a criterion in the content; Create only when the content is about producing a plan). A level is never
  lowered. The honesty test (`--does`): one sentence of what the learner would do at the new level - if it needs
  content the outcome does not contain, keep.
- **Keep** only with a code and a reason about this outcome: PRE, SAF, REC, CNF, FRQ, LOD, THN (at Remember or
  Understand), ALR (at Apply or above). Remember is a right answer for limits, definitions, alarm meanings.
- **The rewrite is the verb and a minimal fit**: one verb of the level, the technical content in the original words,
  nothing added or removed.
- **The task**: one TLA the code allows at the outcome's final level, one or two sentences under 60 words naming this
  outcome's equipment, values or situation. Fit `strong`, `adapted` or `gap`.
- **The expert decides.** The original wording is always beside the proposal; Take proposed ratifies it as re-expressed
  with its level; the expert's own wording or level is carried out as it is. A Main ILO is never re-worded: its raise is
  the level and the task. A review started before this method is moved to it with `draft --elevation`.
- After a change to this method, run the golden set (`pedagogy_review.py golden`).

**The experts answer in the editor.** `course_portal.py create`, `push --pedagogy`, `pull`, `status`. Each topic is a
card: **Keep as now**, **Take proposed** or **Fix with Claude**; then **Ready**, signed. `pull` carries out each answer,
writes notes into the rows and `FEEDBACK_LOG.md`; carry out every note and write its `done`, then `render` and `push`
again. After Ready the course is built unattended (SKILL.md, *Auto build*). Plain words for a ship's officer throughout.
