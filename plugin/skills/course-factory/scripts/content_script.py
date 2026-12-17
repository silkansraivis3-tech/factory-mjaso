#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Stage 3 - the module content script, word for word, and the operator's corrections to it (L29).

    content_script.py render   <course> --module 1           review page + Word file for the operator
    content_script.py check    <course> --module 1           the findings render prints, nothing written - the writer's rounds
    content_script.py read     <course> --module 1 [--docx F] [--pdf F]   what the operator changed -> PENDING
    content_script.py propose  <course> --module 1 --changes changes.json [--proposed-by "<who>"]   a chat correction / a new or removed screen / a script field -> PENDING
    content_script.py apply    <course> --module 1 --confirmed [--confirmed-by "<name>"]   apply PENDING - only after the operator said yes
    content_script.py approve  <course> --module 1 --by "<name>"         the operator's "next" - the operator's own act (--by is the person)
    content_script.py status   <course> --module 1
    content_script.py readiness <course> --module 1 [--record findings.json]   the cold trainee's packets / its findings (agents/task-readiness.md)

WHY THIS EXISTS
Until 2.16.0 the operator saw the real words of a module for the first time in finished HTML, and
every correction landed on built pages. Now the words are approved first. The script is a file -
working_claude/script/M01.json - holding the whole lesson in the order it is taught. What the operator checks -
the review page, the Word file, the instructor notes - goes into to_review/ (L44).

TWO TABLETS (owner, 2026-09-30 - L35)
The course runs on two tablets, and the script is shown the same way:
  * INSTRUCTOR TABLET - the slides, mirrored to the classroom screen: each slide's exact text, its
    planned picture, its minutes and the instructor notes (on the instructor's panel only). When it
    is time for a task, the slide is a TASK SLIDE (kind "task-slide", "opens": "SC1"): its words only
    say that a task starts now and what it is about, and the instructor's panel has one button,
    OPEN TASK. The task itself is never on a slide.
  * TRAINEE TABLET - only the tasks: self-checks, the module check, the final assessment. A task
    opens on every trainee tablet when the instructor presses OPEN TASK, and only then; no task list,
    no browsing, no "all tasks" or "back" button. One question per screen ("set": "SC1"), and at the
    end the trainee sees their own score - for them, not counted. Only the final assessment is graded.

ENOUGH THEORY BEFORE ANY TASK (owner, 2026-09-30 - L36)
knowledge/theory-rules.json sets the floors, and every finding is shown at the top of the review
page: more words on a slide than the trainee reads while listening (a note: short points, the full
words to the instructor), instructor notes too thin or too long (a note), a module whose words
do not fill its minutes, a self-check with too little theory before it, a question whose answer is
not in the slides already taught, a task written onto a slide, minutes that do not add up to the
programme's. For every question the page names the slide that teaches its answer. A task that has the
trainee work something out (a calculation, a value to set, anything at Apply or higher) comes after a
worked example on its Sub-ILO; a slide of short points teaches its full words (the instructor says them),
its points show the term a task asks. The cold trainee (agents/task-readiness.md) reads only the slides
before each task and says what it could not answer, or where it would not know what to do.

WHERE IT GOES IN THE CLASSROOM (owner, 2026-10-05 - L45, knowledge/classroom-system.json)
Each slide becomes a .slide in module01/presentation/index.html with its title as data-title and its instructor notes as
data-cue - that is how the notes reach the instructor's panel. A task slide becomes data-kind="Task" (a module check
"Check") with data-activity=<its set: SC1, MC, FA> and data-task-href to the set's one page: tasks/sc1_<slug>.html,
assessment/check.html, assessment/final.html. check_script_match.py proves the built words are the approved ones.

PICTURES AND TASKS (owner, 2026-09-30 - L37, L38)
Every slide leaves room for its picture and says what it is: "visual_kind" (a photograph, a schematic, a
step animation, a 3D model, a video ... - knowledge/media-and-tasks.json), "visual" (what it shows) and
"layout". The review page draws that place on the slide, says who makes each picture - the factory, the
image generator, the sources, Novikontas (a photo, a film, a 3D scan) or outside help - and lists what
Novikontas has to capture. Every task says how the trainee answers ("mechanic"): choose one, choose all
that are right, choose-and-justify, order, match, sort into groups, complete the sentence, tap the place,
label the drawing, find the hazards, read the instrument, set the value, operate the panel, a scenario.
The answer of all but the choosing ones is one editable text box, one line per item, "*" marking what is
right. The floors - no module of plain "choose one", a hands-on question in every module, something that
moves where the theory is long - are checked like the theory.

THE OPERATOR'S COPY IS A WORD FILE (owner, 2026-09-30)
render writes review/M01_SCRIPT.docx beside a review page that prints to PDF. Every editable text is
its own Word box (a content control, tagged with the screen and field, locked against deletion but
not against typing). The operator may type in the boxes, or add Word comments; read takes both.
Tracked changes are read as they would stand if accepted; the list says which were tracked, and by
whom. What it cannot read reliably, it says plainly: a box deleted outright, text typed outside the
boxes, a comment it cannot place on a screen.

NOTHING IS APPLIED UNTIL THE OPERATOR SAYS YES (owner, 2026-09-30)
read and propose never change the script. They write working_claude/script/M01.pending.json and print the
plain list of what was understood - "slide 7: X becomes Y; self-check 1, question 3: the correct
answer becomes B". Only apply --confirmed changes the script, logs each change in FEEDBACK_LOG.md,
and re-renders both files. Any change after approval puts the module back to draft; approve records
who approved which version.

WHAT A CHANGES FILE MAY HOLD (propose)  - a JSON list, applied in order on a working copy, so a later entry may
target a screen an earlier one added:
    {"field": "q04.feedback", "new": "..."}                 one field of an existing screen (as always)
    {"add_screen": {"id": "q05", "kind": "self-check", ...}, "after": "s05"}   a whole new screen, placed
                                                             "after" or "before" a screen id; neither = at the end
    {"remove_screen": "q05"}                                 the screen goes
    {"script_field": "sources", "new": [...]}                a top-level field: title, minutes_allocated, sources,
                                                             pass_mark (whole number 1-100), operator_facts. Anything
                                                             else (status, approved_*, module, docx_hash, screens)
                                                             is refused, exit 2. Nothing is written when an entry is refused.
Problems the result would have that the script does not have now (validate) are listed as notes, not blocking. apply replays every change
the same way, refuses (exit 1) when the screens or a script field changed since the list was made, and logs one
FEEDBACK_LOG.md row per change ("3 · M01 · q05", or "3 · M01 · script" for a script field).

THE ILO MAP AND THE KNOWLEDGE BASE COME FIRST (owner, 2026-10-16 - 2.42.0)
render (of a script not yet approved) and approve stop, exit 2, until the course has its ILO map
(working_claude/ilo_map.json), the Stage 2 page is approved with it, and the knowledge-base decision is
recorded - scripts/course_gate.py says what is missing. The review page then checks the module against
its rows of the map: every Sub-ILO it owes taught on a slide ("sub_ilo" on the slide) and checked by a
question ("sub_ilo" on every question), and "sources" not empty - must-fix findings like the theory
check's, approvable --despite-findings. A script approved before this gate keeps its approval; its
findings are only reported. Re-approving it after a change that does not touch Sub-ILO tags, the
sources or the screens (a picture, a word - apply remembers what changed in "since_approval") does not
hold it to those rules either (2.49.2); propose says which applies. A new approval is checked in full,
and records it ("approved_checks").

WHO PROPOSED, WHO SAID YES (2.49.2)
propose --proposed-by and apply --confirmed-by name them; FEEDBACK_LOG.md keeps both ("[proposed by X;
confirmed by Y]"). A Word or PDF read is "the operator (their Word file)". Left out, a name is "not stated" -
never assumed to be the operator's. Approval is the operator's own act: see script/GUIDE.md.

A SCRIPT STARTED FROM ITS SKELETON
module_skeleton.py writes a module's structure with every word field empty and a "to_write" on each screen. While such a
field is empty, validate says one thing - the words still to write, screens grouped by what they miss - and check holds
back the findings that read those words (WAIT_FOR_WORDS); a structural finding is said at once. render drops "to_write"
from a written screen; the content hash leaves it out.

Standard library only - it runs on any colleague's computer. PDF comments need the pypdf package;
without it, read says so and asks for the comments in Word or in the chat instead.
"""
from __future__ import annotations

import argparse
import copy
import difflib
import functools
import glob
import hashlib
import html
import io
import json
import os
import re
import shutil
import sys
import zipfile
from datetime import date, datetime
from xml.etree import ElementTree as ET

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)
SKILLS = os.path.dirname(SKILL)
LABELS = json.load(io.open(os.path.join(SKILL, "knowledge", "page-labels.json"), encoding="utf-8"))
RULES = json.load(io.open(os.path.join(SKILL, "knowledge", "theory-rules.json"), encoding="utf-8"))
W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
Q = lambda t: "{%s}%s" % (W, t)

sys.path.insert(0, HERE)
import check_slide_text as slide_text  # noqa: E402  - the same four rules the built slides get (L22)
import workspace  # noqa: E402  - the factory works in course\ beside the operator's material (L40)
import bloom_map  # noqa: E402  - what level each question reaches, against its Sub-ILO (L48)
import design_choices  # noqa: E402  - the operator's design choices are theirs, not must-fixes (L26, 2.30.0)
import interact_formats  # noqa: E402  - the interactive task types' formats (2.74.0), read in one place
import ilo_map  # noqa: E402  - what this module owes: its rows of the ILO map (2.42.0)
import course_gate  # noqa: E402  - no module starts before the ILO map is approved and the KB decided (2.42.0)
import activity_formats as af  # noqa: E402  - the practical-activity formats, chosen by task type (L68, 2.128.0)
import task_plan  # noqa: E402  - the order that keeps neighbouring questions of one family apart
sys.path.append(os.path.join(SKILLS, "course-module-ui", "scripts"))
import slide_mix  # noqa: E402  - a slide's shape class and visual kind, and the module's mix (2.148.0)
import fill_estimate  # noqa: E402  - whether a slide's words fit or fill it, from its words alone
import rules  # noqa: E402  - the one rule registry (knowledge/rules.json): each rule's severity, exception and numbers

MEDIA = json.load(io.open(os.path.join(SKILL, "knowledge", "media-and-tasks.json"), encoding="utf-8"))
KINDS = ("slide", "task-slide", "activity", "self-check", "module-check", "final")
TASKS = ("self-check", "module-check", "final")          # trainee tablet - one question per screen
INSTRUCTOR = ("slide", "task-slide", "activity")          # instructor tablet - the classroom screen
SLIDE_FIELDS = ("title", "text", "visual_kind", "visual", "notes", "minutes")
TASK_SLIDE_FIELDS = ("title", "text", "notes", "minutes")
# the words a slide's own layout needs: only the ones a slide has are its boxes, and every one is approved like its text
SLIDE_EXTRA = ("points", "asks", "claim", "claim_is", "ask", "choices", "why", "right", "reveal", "drill", "seconds")
TASK_SLIDE_EXTRA = ("before",)
DRILLS = ("quick-fire", "say-it", "find-it")
FAIL, NOTE = slide_text.FAIL, slide_text.NOTE
EXPERT = rules.EXPERT     # no rule produces it now; kept for old callers
RULED = object()          # a finding's level: the rule registry's


def gated(fn):
    """every finding's code is one a rule owns (knowledge/rules.json - an unowned code is refused), and only a gate's code
    is a must-fix (docs/FACTORY_LAWS.md): any other code a check calls FAIL is a note"""
    @functools.wraps(fn)
    def run(*a, **kw):
        out = fn(*a, **kw)
        for f in (out[0] if isinstance(out, tuple) else out):
            rules.code(f.get("rule"))
            if f.get("level") in (FAIL, EXPERT) and not rules.gate(f.get("rule")):
                f["level"] = NOTE
        return out
    return run

# how a trainee answers (L38) - which parts of a task each mechanic uses; knowledge/media-and-tasks.json names them
MECHANICS = [k for k in MEDIA["mechanics"] if not k.startswith("_")]
USES = {"single_choice": {"options"}, "multi_select": {"options"}, "choose_and_justify": {"options", "answer"},
        "order": {"answer"}, "match": {"answer"}, "categorise": {"answer"}, "cloze": {"answer"},
        "hotspot": {"answer", "visual"}, "label_diagram": {"answer", "visual"}, "spot_the_hazard": {"answer", "visual"},
        "read_instrument": {"options", "visual"}, "set_value": {"answer", "visual"}, "panel_operate": {"answer", "visual"},
        "scenario": {"answer"},
        # L49 step 4 (2.28.0) - the higher Bloom levels: investigate, judge a document, build, rebuild, compare
        "find_the_fault": {"answer", "visual"}, "spot_the_error": {"answer"}, "build_the_plan": {"answer"},
        "timeline": {"answer"}, "compare": {"options", "answer"},
        # 2.109.0 - fill a grid (a RACI matrix): "values" is the palette, "answer" the header row then one row per line
        "fill_matrix": {"values", "answer"}}
USES.update(interact_formats.USES)          # 2.74.0 - true or false, check a colleague, work it out, predict, explore, investigate,
                                            # line it up, inspection round, take it apart, test before entry
OLD_MECHANIC = {"tap to choose": "single_choice", "": "single_choice", None: "single_choice"}
VISUAL_KINDS = [k for k in MEDIA["visual_kinds"] if not k.startswith("_")]
ACTIVE = RULES["split"]["active_techniques"]        # what makes a slide active learning (L49)


def mech(s):
    m = s.get("mechanic")
    return OLD_MECHANIC.get(m, m)


def uses(s, part):
    return part in USES.get(mech(s), {"options"})


def matrix_of(s):
    """fill_matrix (2.109.0): the script's "values" (the palette: 'R, A, C, I, -') and "answer" (the header line, then one line per
    row, cells separated by |) taken apart as (values, header cells, [(row label, [right value per column])]).
    The first header cell titles the row-label column; the other header cells are the columns."""
    vals = [x.strip() for x in str(s.get("values") or "").split(",") if x.strip()]
    ls = lines_of(s.get("answer"))
    cells = [[c.strip() for c in x.split("|")] for x in ls]
    head = cells[0] if cells else []
    return vals, head, [(r[0], r[1:]) for r in cells[1:]]


# ------------------------------------------------------------------ files
def mid(module):
    return "FINAL" if str(module).lower() == "final" else "M%02d" % int(module)


def paths(course, module):
    m = mid(module)
    d = workspace.claude_path(course, "script")          # the factory's own copy (L44)
    r = workspace.review_dir(course)                     # what the operator checks (L44)
    return {"script": os.path.join(d, m + ".json"), "pending": os.path.join(d, m + ".pending.json"),
            "old": os.path.join(d, "old"), "review": os.path.join(r, m + "_SCRIPT_REVIEW.html"),
            "docx": os.path.join(r, m + "_SCRIPT.docx"), "dir": d, "rdir": r,
            "notes_md": os.path.join(r, m + "_INSTRUCTOR_NOTES.md")}


def load(p):
    with io.open(p, encoding="utf-8") as f:
        return json.load(f)


def _norm_title(t):
    return re.sub(r"\s+", " ", str(t or "")).strip().lower()


def english_title(course, module, title):
    """the title to show for a module whose script says `title`. A script that kept the programme's own wording (the topic's
    "title") is shown by ilo_map.module_title - in an English course the English one; a title the writer made is left as
    it is. The programme's wording stays in the files as a reference only"""
    try:
        prog, arch = ilo_map.course_files(course)
        topic = ((prog or {}).get("topics") or {}).get(str(ilo_map.mkey(module))) or {}
        native = topic.get("title")
        if not native or _norm_title(topic.get("title_en")) in ("", _norm_title(native)):
            return title                                         # the programme has no second wording: nothing to swap
        if _norm_title(title) not in ("", _norm_title(native)):
            return title
        return ilo_map.module_title(prog, arch, module) or title
    except (OSError, ValueError, AttributeError, TypeError):
        return title


def file_indent(raw, default=2):
    """The indent a JSON file already uses (a number of spaces, or a tab; None when it is one line), so a
    rewrite does not change how the file looks to an editor."""
    for line in raw.splitlines()[1:]:
        m = re.match(r"^([ \t]+)\S", line)
        if m:
            return "\t" if m.group(1).startswith("\t") else len(m.group(1))
    return None if raw.strip() and "\n" not in raw.strip() else default


def save(p, obj):
    """Write obj as JSON in the file's own formatting - and only when something actually changed."""
    os.makedirs(os.path.dirname(p), exist_ok=True)
    indent, raw = 2, None
    if os.path.isfile(p):
        try:
            with io.open(p, encoding="utf-8", newline="") as f:
                raw = f.read()
            if json.loads(raw) == obj:
                return False
            indent = file_indent(raw)
        except ValueError:
            raw = None
    text = json.dumps(obj, ensure_ascii=False, indent=indent) + "\n"
    if raw is not None and "\r\n" in raw:
        text = text.replace("\n", "\r\n")
    with io.open(p, "w", encoding="utf-8", newline="") as f:
        f.write(text)
    return True


def content_hash(script):
    """the screens' content - a skeleton's "to_write" hints left out (render drops them once a screen is written)"""
    screens = [{k: v for k, v in s.items() if k != "to_write"} if isinstance(s, dict) else s for s in script.get("screens", [])]
    return hashlib.sha256(json.dumps(screens, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()[:16]


def T(script, key, **kw):
    lang = script.get("operator_language", "en")
    s = LABELS.get(lang, {}).get(key) or LABELS["en"].get(key) or key
    return s.format(**kw) if kw else s


def course_lang(script):
    return LABELS["course_language_codes"].get(script.get("course_language", ""), "en")


# ------------------------------------------------------------------ where things are, in words
def plan_of(script):
    """Slide numbers on the instructor tablet, and the task sets on the trainee tablet, in order."""
    slide_no, sets, set_of = {}, [], {}
    n = 0
    for s in script.get("screens", []):
        if s.get("kind") in INSTRUCTOR:
            n += 1
            slide_no[s["id"]] = n
        elif s.get("kind") in TASKS:
            k = s.get("set") or {"self-check": "SC", "module-check": "MC", "final": "FA"}[s["kind"]]
            if k not in set_of:
                set_of[k] = {"id": k, "kind": s["kind"], "questions": [], "opened_by": None}
                sets.append(set_of[k])
            set_of[k]["questions"].append(s)
    for s in script.get("screens", []):
        if s.get("kind") == "task-slide" and s.get("opens") in set_of and not set_of[s["opens"]]["opened_by"]:
            set_of[s["opens"]]["opened_by"] = s["id"]
    k = 0
    for st in sets:
        if st["kind"] == "self-check":
            k += 1
            st["no"] = k
    return slide_no, sets, set_of


def percent(v):
    """a pass mark as a whole number 1-100 - 70, 70.0, "70", "70%" and "70 %" are all 70; anything else None"""
    if isinstance(v, bool):
        return None
    m = re.match(r"^\s*(\d+(?:[.,]0+)?)\s*%?\s*$", str(v)) if isinstance(v, (int, float, str)) else None
    n = int(float(m.group(1).replace(",", "."))) if m else None
    return n if n is not None and 1 <= n <= 100 else None


def groups_of(script):
    """the script's groups of trainees, {id: name} in the script's order - {} for a script with none. Slides are the same
    for every group; a trainee-tablet question with "group" is for that group only, one without is for all"""
    g = script.get("groups")
    return {str(k).strip(): str(v).strip() for k, v in g.items()} if isinstance(g, dict) else {}


def group_of(s):
    return str(s.get("group") or "").strip()


def for_group(script, g):
    """the script as the trainees of group g go through it: the questions of the other groups left out"""
    out = dict(script)
    out["screens"] = [s for s in script.get("screens", []) if group_of(s) in ("", g)]
    return out


def group_problems(script):
    """the groups are declared once, two or more, and every question's group is one of them; slides carry none"""
    probs, groups = [], groups_of(script)
    g = script.get("groups")
    if g is not None and (not isinstance(g, dict) or len(groups) < 2 or any(not k or not v for k, v in groups.items())):
        probs.append("\"groups\" is two or more groups, each an id and the name the trainee taps - {\"T\": \"Ship technicians\", "
                     "\"N\": \"Ship navigators\"}")
    for s in script.get("screens", []):
        gid = group_of(s)
        if not gid:
            continue
        if s.get("kind") not in TASKS:
            probs.append("%s: a %s is the same for every group - only a trainee-tablet question (self-check, module check, "
                         "final) carries \"group\"" % (s.get("id"), s.get("kind")))
        elif gid not in groups:
            probs.append("%s: its group %r is not one of the script's \"groups\" (%s)" % (
                s.get("id"), gid, ", ".join(groups) or "none declared"))
    _, sets, _ = plan_of(script)
    for st in sets:
        for gid, name in groups.items():
            if st["questions"] and not any(group_of(q) in ("", gid) for q in st["questions"]):
                probs.append("%s has no question for the group %s - every group answers every set" % (set_name(script, st), name))
    return probs


def group_label(script, s):
    """'Ship technicians' for a question of one group, '' for a question for everyone"""
    gid = group_of(s)
    return groups_of(script).get(gid, gid) if gid else ""


def groups_line(script):
    """the review page's and Word file's one line on the groups: who they are and how a question is marked"""
    return T(script, "s_groups", groups=", ".join("%s (%s)" % (n, g) for g, n in groups_of(script).items()))


def set_name(script, st):
    if st["kind"] == "self-check":
        return T(script, "s_sc_name", k=st.get("no", "?"))
    return T(script, "s_mc_name" if st["kind"] == "module-check" else "s_fa_name")


def place(script, sid):
    """'slide 7' or 'self-check 1, question 3' - how the operator finds it on the page."""
    slide_no, sets, _ = plan_of(script)
    if sid in slide_no:
        return T(script, "s_slide_n", n=slide_no[sid])
    for st in sets:
        for q, s in enumerate(st["questions"], 1):
            if s["id"] == sid:
                return T(script, "s_question_in", set=set_name(script, st), q=q)
    return sid


# ------------------------------------------------------------------ fields
def letters(n):
    return [chr(ord("A") + i) for i in range(n)]


def kind_label(kind, lang="en"):
    """The operator's words for a kind of visual - 'none' and an unknown kind are shown as written."""
    k = MEDIA["visual_kinds"].get(kind)
    if kind == "none":
        return {"lv": "nav - kopsavilkuma slaids", "ru": "нет - итоговый слайд"}.get(lang, "none - a summary slide")
    return (k.get(lang) or k["en"]) if k else (kind or "")


def parse_kind(text):
    """A kind as the operator typed it - its id or its name in any language - back to its id."""
    t = (text or "").strip().lower()
    if t in MEDIA["visual_kinds"] or t == "none":
        return t
    for k in VISUAL_KINDS:
        for lang in ("en", "lv", "ru"):
            if MEDIA["visual_kinds"][k].get(lang, "").lower() == t:
                return k
    if t.startswith(("none", "nav", "нет")):
        return "none"
    return text


def mech_label(m, lang="en"):
    k = MEDIA["mechanics"].get(m) or {}
    return k.get(lang) or k.get("en") or m


def fields_of(screen, lang="en"):
    """Every editable field of one screen as (field id, value) - options become opt.A, opt.B ...; the kind of
    visual is shown in the operator's words. How the trainee answers is not a box: changing it changes what the
    answer is, so it goes through the chat."""
    out = []
    if screen["kind"] in TASKS:
        out.append(("question", screen.get("question", "")))
        if uses(screen, "visual"):
            out += [("visual_kind", kind_label(screen.get("visual_kind", ""), lang)), ("visual", screen.get("visual", ""))]
        if uses(screen, "options"):
            for L, o in zip(letters(len(screen.get("options", []))), screen.get("options", [])):
                out.append(("opt." + L, o))
            out.append(("correct", screen.get("correct", "")))
        if uses(screen, "values"):
            out.append(("values", screen.get("values", "")))
        if uses(screen, "answer"):
            out.append(("answer", screen.get("answer", "")))
        out.append(("feedback", screen.get("feedback", "")))
    else:
        names = TASK_SLIDE_FIELDS if screen["kind"] == "task-slide" else SLIDE_FIELDS
        for f in names:
            v = screen.get(f, "")
            out.append((f, kind_label(v, lang) if f == "visual_kind" else ("" if v is None else str(v))))
        for f in TASK_SLIDE_EXTRA if screen["kind"] == "task-slide" else SLIDE_EXTRA:
            if screen.get(f) not in (None, ""):
                out.append((f, str(screen[f])))
    return out


def get_field(screen, f, lang="en"):
    if f.startswith("opt."):
        i = ord(f[4]) - ord("A")
        opts = screen.get("options", [])
        return opts[i] if 0 <= i < len(opts) else None
    v = screen.get(f, "")
    if f == "visual_kind":
        return kind_label(v, lang)
    return "" if v is None else str(v)


def set_field(screen, f, value):
    if f.startswith("opt."):
        i = ord(f[4]) - ord("A")
        opts = screen.setdefault("options", [])
        while len(opts) <= i:
            opts.append("")
        opts[i] = value
    elif f == "visual_kind":
        screen[f] = parse_kind(value)
    elif f in ("minutes", "seconds") and isinstance(value, (int, float)) and not isinstance(value, bool):
        screen[f] = value
    elif f in ("minutes", "seconds"):
        try:
            screen[f] = float(value) if "." in value else int(value)
        except ValueError:
            screen[f] = value
    else:
        screen[f] = value


def minutes(s):
    try:
        return float(s.get("minutes") or 0)
    except (TypeError, ValueError):
        return 0.0


SET_VALUE = re.compile(r"^\s*(-?\d+(?:[.,]\d+)?)\s*([^\s±+]*)\s*(?:±|\+/-)\s*(\d+(?:[.,]\d+)?)\s*,\s*range\s+"
                       r"(-?\d+(?:[.,]\d+)?)\s*(?:to|–|-)\s*(-?\d+(?:[.,]\d+)?)\s*$", re.I)


def lines_of(text):
    if isinstance(text, (list, tuple)):
        text = "\n".join(str(x) for x in text)
    return [x.strip() for x in (text or "").split("\n") if x.strip()]


def starred(line):
    return line.rstrip().endswith("*") or line.lstrip().startswith("*")


def unstar(line):
    return line.strip().strip("*").strip()


def correct_letters(s):
    return [x.strip().upper() for x in re.split(r"[,\s;]+", str(s.get("correct", ""))) if x.strip()]


def read_answer(s):
    """A task's answer as the operator wrote it, taken apart: (problems, the right answer's words, the wrong
    answers' words). The right answer's words feed the 'was it taught?' check (L36); the wrong ones are left out
    of it, so a word every option shares does not count as taught."""
    m, sid, probs, right, wrong = mech(s), s.get("id"), [], [], []
    opts = s.get("options", [])
    if m not in USES:
        return ["%s: unknown way of answering %r - use one of: %s" % (sid, s.get("mechanic"), ", ".join(MECHANICS))], [], []
    if uses(s, "options"):
        L = correct_letters(s)
        if len(opts) < 2:
            probs.append("%s: a task needs at least two answers to choose from" % sid)
        if not L or any(x not in letters(len(opts)) for x in L):
            probs.append("%s: the correct answer %r is not one of %s" % (sid, s.get("correct"), "/".join(letters(len(opts)))))
        elif m != "multi_select" and len(L) != 1:
            probs.append("%s: '%s' has exactly one correct answer, not %s" % (sid, mech_label(m), ", ".join(L)))
        elif m == "multi_select" and len(L) == len(opts):
            probs.append("%s: in 'choose all that are right', not every answer may be right" % sid)
        right += [o for x, o in zip(letters(len(opts)), opts) if x in L]
        wrong += [o for x, o in zip(letters(len(opts)), opts) if x not in L]
    if uses(s, "visual") and not (s.get("visual") or "").strip():
        probs.append("%s: '%s' needs the picture, drawing or panel it is done on - say what it shows" % (sid, mech_label(m)))
    brief = (s.get("brief") or "").strip()
    if brief and right and uses(s, "options") and any(len(o) > 3 and o.lower() in brief.lower() for o in right):
        # 2.74.0 - a wrong answer is told only "not right" and this brief reason; the right answer waits for the debrief
        probs.append("%s: the brief reason gives the right answer away (\"%s\") - say why the answer is wrong, not which one is right" % (sid, brief))
    if m in interact_formats.TYPES:
        p2, _, r2, w2, _ = interact_formats.parse(m, s)
        return probs + p2, right + r2, wrong + w2
    if not uses(s, "answer"):
        return probs, right, wrong
    ls = lines_of(s.get("answer"))
    if m in ("order", "label_diagram"):
        if len(ls) < 3:
            probs.append("%s: '%s' needs at least three items, one per line" % (sid, mech_label(m)))
        right += ls
    elif m == "match":
        bad = [x for x in ls if x.count("=") != 1]
        if len(ls) < 3 or bad:
            probs.append("%s: 'match the pairs' needs at least three lines written as: left = right" % sid)
        right += ls
    elif m == "categorise":
        groups = [x.split(":", 1) for x in ls]
        if len(groups) < 2 or any(len(g) != 2 or not [i for i in g[1].split(";") if i.strip()] for g in groups):
            probs.append("%s: 'sort into groups' needs at least two lines written as: Group: item; item" % sid)
        right += ls
    elif m in ("hotspot", "spot_the_hazard", "choose_and_justify"):
        good = [unstar(x) for x in ls if starred(x)]
        if len(ls) < 3 or not good:
            probs.append("%s: '%s' needs at least three lines, the right one(s) marked *" % (sid, mech_label(m)))
        if m == "choose_and_justify" and len(good) != 1:
            probs.append("%s: 'choose the action, then the reason' needs exactly one reason marked *" % sid)
        right += good
        wrong += [unstar(x) for x in ls if not starred(x)]
    elif m == "cloze":
        gaps = re.findall(r"\[([^\]]+)\]", s.get("answer", ""))
        if not gaps:
            probs.append("%s: 'complete the sentence' needs at least one gap written as [right* | wrong | wrong]" % sid)
        for g in gaps:
            parts = [p.strip() for p in g.split("|")]
            good = [unstar(p) for p in parts if starred(p)]
            if len(parts) < 2 or len(good) != 1:
                probs.append("%s: every gap needs two or more choices, exactly one marked * - [%s]" % (sid, g))
            right += good
            wrong += [unstar(p) for p in parts if not starred(p)]
    elif m == "set_value":
        mm = SET_VALUE.match(s.get("answer", "") or "")
        if not mm:
            probs.append("%s: 'set the value' is written as one line: value unit ± tolerance, range low to high "
                         "(e.g. -42 °C ± 2, range -60 to 20)" % sid)
        else:
            v, lo, hi = (float(mm.group(i).replace(",", ".")) for i in (1, 4, 5))
            if not lo <= v <= hi:
                probs.append("%s: the value %g is outside its own range %g to %g" % (sid, v, lo, hi))
            right.append("%s %s" % (mm.group(1), mm.group(2)))
    elif m == "panel_operate":
        if not ls or any(x.count("=") != 1 for x in ls):
            probs.append("%s: 'operate the panel' needs one line per control: control = the state it must end in" % sid)
        right += ls
    elif m == "scenario":
        if len(ls) < 2:
            probs.append("%s: a scenario needs at least two steps, one per line" % sid)
        for x in ls:
            if "=>" not in x:
                probs.append("%s: each scenario step is written as: situation => right action* | wrong | wrong" % sid)
                continue
            acts = [a.split("->", 1)[0].strip() for a in x.split("=>", 1)[1].split("|")]    # "action* -> what happens"
            good = [unstar(a) for a in acts if starred(a)]
            if len(acts) < 2 or len(good) != 1:
                probs.append("%s: every scenario step needs two or more actions, exactly one marked *" % sid)
            right += good
            wrong += [unstar(a) for a in acts if not starred(a)]
    elif m == "find_the_fault":
        symptoms = [x for x in ls if x.lstrip().startswith("!")]
        parts = [x for x in ls if not x.lstrip().startswith("!")]
        good = [x for x in parts if starred(x)]
        if not symptoms:
            probs.append("%s: 'find the fault' starts with what the trainee notices - at least one symptom, on a line starting !" % sid)
        if len(parts) < 3 or any(":" not in unstar(x) for x in parts):
            probs.append("%s: 'find the fault' needs at least three parts to check, each written as: part: what you see when you check it" % sid)
        if len(good) != 1:
            probs.append("%s: 'find the fault' needs exactly one faulty part, marked *" % sid)
        right += [unstar(x).split(":", 1)[0] for x in good]          # the readings are given in the task, not taught
        wrong += [unstar(x).split(":", 1)[0] for x in parts if not starred(x)]
    elif m == "spot_the_error":
        rows = [x.split("=>", 1) for x in ls]
        errors = [r for r in rows if starred(r[0])]
        if len(ls) < 4:
            probs.append("%s: 'spot the errors' shows the filled-in document - at least four lines" % sid)
        if not errors:
            probs.append("%s: 'spot the errors' needs at least one wrong line, marked *" % sid)
        if len(errors) == len(rows):
            probs.append("%s: in 'spot the errors' not every line may be wrong" % sid)
        for r in errors:
            if len(r) < 2 or not r[1].strip():
                probs.append("%s: every wrong line says why after =>: %s" % (sid, unstar(r[0])))
        right += [r[1].strip() for r in errors if len(r) > 1]
    elif m == "fill_matrix":
        vals, head, rows = matrix_of(s)
        if len(vals) < 2 or len(set(vals)) != len(vals):
            probs.append("%s: 'fill the table' needs at least two different values to choose from, written as: R, A, C, I" % sid)
        if len(head) < 3 or len(rows) < 2 or any(not x.strip() for x in head):
            probs.append("%s: 'fill the table' needs a header line (the row title, then at least two column names) and at least two rows, "
                         "cells separated by |" % sid)
        if len(set(x.strip().lower() for x in head)) != len(head) or len({r[0].lower() for r in rows}) != len(rows) or any(not r[0] for r in rows):
            probs.append("%s: 'fill the table' - every column name and every row name is different, none empty" % sid)
        for label, cs_ in rows:
            if len(cs_) != len(head) - 1:
                probs.append("%s: 'fill the table' - the row '%s' has %d cell(s), the header has %d column(s)" % (sid, label, len(cs_), len(head) - 1))
            for c in cs_:
                if c not in vals:
                    probs.append("%s: 'fill the table' - '%s' in the row '%s' is not one of the values (%s)" % (sid, c, label, ", ".join(vals)))
        right += [c for _, cs_ in rows for c in cs_ if c]
    elif m == "build_the_plan":
        good = [x for x in ls if starred(x)]
        if len(good) < 3 or len(ls) - len(good) < 2:
            probs.append("%s: 'build the plan' needs at least three cards that belong (marked *, in order) and two that do not" % sid)
        right += [unstar(x) for x in good]
        wrong += [unstar(x) for x in ls if not starred(x)]
    elif m == "timeline":
        good = [x for x in ls if starred(x)]
        if len(ls) < 4:
            probs.append("%s: 'rebuild the incident' needs at least four events, one per line, in the order they happened" % sid)
        if len(good) != 1:
            probs.append("%s: 'rebuild the incident' needs exactly one moment marked * - where it should have been stopped" % sid)
        right += [unstar(x) for x in good]                         # the events are the case, given; the stop point is what was taught
    elif m == "compare":
        n = len(opts)
        rows = [x for x in ls if ":" in x]
        if len(rows) < 2 or len(rows) != len(ls):
            probs.append("%s: 'compare' needs at least two lines of figures, each written as: what is compared: value A | value B" % sid)
        for x in rows:
            if len(x.split(":", 1)[1].split("|")) != n:
                probs.append("%s: '%s' has %d value(s) - one per option (%d)" % (sid, x.split(":", 1)[0].strip(), len(x.split(":", 1)[1].split("|")), n))
        # the figures are given in the task; the right option (above) is what was taught
    return probs, right, wrong


def answer_items(s):
    """The visible pieces of an answer-box task - what a built task page shows, one element each with
    data-script-field="answer" - and the ones marked right (data-correct="true"). check_script_match compares
    them as a set, since the tablet shuffles them."""
    m, ls, items, right = mech(s), lines_of(s.get("answer")), [], []
    if m in interact_formats.TYPES:              # their pieces are keyed in other ways (gb_interact.js), so none is "marked right"
        return interact_formats.parse(m, s)[4], []
    if m in ("order", "label_diagram"):
        items = [unstar(x) for x in ls]
    elif m in ("hotspot", "spot_the_hazard", "choose_and_justify"):
        items = [unstar(x) for x in ls]
        right = [unstar(x) for x in ls if starred(x)]
    elif m in ("match", "panel_operate"):
        items = [p.strip() for x in ls for p in x.split("=", 1)]
    elif m == "categorise":
        for x in ls:
            g, _, rest = x.partition(":")
            items += [g.strip()] + [i.strip() for i in rest.split(";") if i.strip()]
    elif m == "cloze":
        text = s.get("answer", "")
        items = [t.strip() for t in re.split(r"\[[^\]]+\]", text) if t.strip()]
        for g in re.findall(r"\[([^\]]+)\]", text):
            parts = [p.strip() for p in g.split("|")]
            items += [unstar(p) for p in parts]
            right += [unstar(p) for p in parts if starred(p)]
    elif m == "find_the_fault":
        for x in ls:
            if x.lstrip().startswith("!"):
                items.append(x.strip().lstrip("!").strip())
                continue
            part, _, seen = unstar(x).partition(":")
            items += [part.strip(), seen.strip()]
            if starred(x):
                right.append(part.strip())
    elif m == "spot_the_error":
        for x in ls:
            line, _, why = x.partition("=>")
            items.append(unstar(line))
            if why.strip():
                items.append(why.strip())
            if starred(line):
                right.append(unstar(line))
    elif m in ("build_the_plan", "timeline"):
        items = [unstar(x) for x in ls]
        right = [unstar(x) for x in ls if starred(x)]
    elif m == "fill_matrix":                     # the cells themselves are empty on the page: its words are the grid's names and the palette
        vals, head, rows = matrix_of(s)
        items = list(head) + [r for r, _ in rows] + vals
    elif m == "compare":
        for x in ls:
            what, _, vals = x.partition(":")
            items += [what.strip()] + [v.strip() for v in vals.split("|")]
    elif m == "scenario":
        for x in ls:
            sit, _, acts = x.partition("=>")
            items.append(sit.strip())
            for a in acts.split("|"):
                act, _, then = a.partition("->")
                if act.strip():
                    items.append(unstar(act))
                if then.strip():
                    items.append(then.strip())
                    if starred(a):
                        right.append(unstar(a))
    return items, right


def gb_key(sid, text, value):
    """The answer key a trainee page carries instead of the answer itself (classroom-system.json task_page.answer_keys):
    FNV-1a, 32 bits, over "<screen id>|<text, spaces collapsed>|<value>", as 8 hex digits - the page's gbKey() is the same."""
    h = 0x811c9dc5
    for b in ("%s|%s|%s" % (sid, re.sub(r"\s+", " ", str(text)).strip(), value)).encode("utf-8"):
        h = ((h ^ b) * 0x01000193) & 0xffffffff
    return "%08x" % h


TEAM_SCOPES = ("team", "member")


def team_problems(script, s, set_of):
    """A task slide's "team" (classroom rulebook 4b): {"size": "3" or "3-4", "roles": ["Leader", ...], "scope": "team" | "member"}."""
    t = s.get("team")
    if t is None:
        return []
    sid, probs = s.get("id"), []
    if not isinstance(t, dict):
        return ["%s: \"team\" is {\"size\": \"3\", \"roles\": [\"Leader\", \"Recorder\"], \"scope\": \"team\" or \"member\"}" % sid]
    if not re.match(r"^\d+(-\d+)?$", str(t.get("size", "")).strip()):
        probs.append("%s: the team size is %r - a number, or a range such as 3-4" % (sid, t.get("size")))
    if t.get("scope") not in TEAM_SCOPES:
        probs.append("%s: a team task says how it hands in - \"scope\": \"team\" (one answer per team) or \"member\" (everyone answers)" % sid)
    roles = t.get("roles", [])
    if isinstance(roles, str):
        roles = [x for x in roles.split("|")]
    if any(not str(x).strip() or "|" in str(x) for x in roles):
        probs.append("%s: every team role has a name, and none contains |" % sid)
    st = set_of.get(s.get("opens"))
    if st and st["kind"] in ("module-check", "final"):
        probs.append("%s: %s is answered by each trainee alone - it cannot be a team task" % (sid, set_name(script, st)))
    return probs


def team_roles(t):
    r = (t or {}).get("roles", [])
    return [x.strip() for x in (r.split("|") if isinstance(r, str) else r) if str(x).strip()]


def team_line(script, t):
    roles = team_roles(t)
    return T(script, "s_team", size=t.get("size", "?"), roles=T(script, "s_team_roles", roles=", ".join(roles)) if roles else "",
             scope=T(script, "s_scope_" + (t.get("scope") if t.get("scope") in TEAM_SCOPES else "team")))


# the words a skeleton leaves to write (module_skeleton.py): a word field there and empty. The checks that read those words
# wait for them (WAIT_FOR_WORDS) - the structure is checked from the first run
WORD_FIELDS = ("title", "text", "points", "notes", "visual", "ask", "reveal", "choices", "why", "right", "claim", "asks", "before",
               "roles", "safety", "observe", "events", "question", "options", "correct", "answer", "values", "feedback", "brief")
WAIT_FOR_WORDS = ("t_before_sc", "t_no_worked_example", "t_not_taught", "t_room_not_taught",
                  "t_calc_unit", "t_task_on_slide", "t_thin_notes", "t_merge_neighbours", "i_no_sources", "i_clause_not_checked",
                  "v_no_what", "p_shows", "r_recap_points", "t_level_below", "t_long_key", "t_no_wrong_why",
                  "t_no_wrong_feedback", "t_wrong_gives_away", "t_no_brief", "t_above", "a_no_debrief")


def to_write(script):
    """{screen id: [its empty word fields]} of a skeleton's screens (those that still carry "to_write") - "" for the script's
    own (title, sources). Only a field that is there counts: "points" stays optional, and "visual" only where a picture is
    planned"""
    out = {}
    if script.get("skeleton"):
        for f in ("title", "sources"):
            if not script.get(f):
                out.setdefault("", []).append(f)
    for s in script.get("screens", []):
        if "to_write" not in s:
            continue
        pic = parse_kind(s.get("visual_kind", "")) not in ("", "none") or (s.get("kind") in TASKS and uses(s, "visual"))
        miss = [f for f in WORD_FIELDS if f in s and f != "points" and (f != "visual" or pic)
                and (s[f] in ("", None) or (isinstance(s[f], list) and not any(str(x).strip() for x in s[f])))]
        if isinstance(s.get("wrong"), dict) and any(not wrong_part(v, "feedback") for v in s["wrong"].values()):
            miss.append("wrong")
        if isinstance(s.get("debrief"), dict) and not any(str(x).strip() for x in s["debrief"].get("questions") or []):
            miss.append("debrief.questions")
        p = s.get("picture")
        if isinstance(p, dict) and p.get("kind") not in (None, "", "none") and not str(p.get("shows") or "").strip():
            miss.append("picture.shows")
        if miss:
            out[s.get("id")] = miss
    return out


def to_write_line(tw):
    """the words still to write, screens grouped by the fields they miss"""
    by = {}
    for sid, fs in tw.items():
        by.setdefault(", ".join(fs), []).append(sid or "the script")
    n = sum(len(v) for v in tw.values())
    return ("words still to write - %d field(s) on %d screen(s) (the checks that read them wait for them): %s"
            % (n, len([k for k in tw if k]), "; ".join("%s: %s" % (", ".join(ids), fs) for fs, ids in by.items())))


def validate(script):
    probs, seen = [], set()
    screens = script.get("screens", [])
    tw = to_write(script)
    if tw:
        probs.append(to_write_line(tw))
    for i, s in enumerate(screens):
        sid = s.get("id")
        if not sid or sid in seen:
            probs.append("screen %d has no id, or an id used twice (%s)" % (i + 1, sid))
        seen.add(sid)
        if s.get("kind") not in KINDS:
            probs.append("screen %s: unknown kind %r" % (sid, s.get("kind")))
        if s.get("kind") == "activity" and s.get("simulator"):      # the tablet page is built from these fields: found here, not at the build
            sys.path.insert(0, os.path.join(SKILL, "compile", "scripts"))
            import sim_tasks
            probs += ["simulator task " + p for p in sim_tasks.spec(s)[1]]
        elif s.get("kind") == "activity" and any(s.get(k) for k in ("record", "instrument", "equipment", "hands_on")):
            sys.path.insert(0, os.path.join(SKILL, "compile", "scripts"))
            import bench_sheets                  # the bench sheet is built from these fields: found here, not at the build
            probs += ["hands-on task " + p for p in bench_sheets.spec(s)[1]]
        if s.get("kind") == "slide" and s.get("active") and s["active"] not in ACTIVE:
            probs.append("%s: unknown kind of active learning %r - use one of: %s" % (sid, s["active"], ", ".join(ACTIVE)))
        if s.get("kind") == "activity" and s.get("format") and not af.get(str(s["format"])):
            probs.append("%s: %s" % (sid, T(script, "a_unknown_format", fmt=s["format"], keys=", ".join(
                k for k in af.ORDER if af.FORMATS[k]["drafts"] == "activity"))))
        if s.get("kind") == "slide" and s.get("visual_kind") and parse_kind(s["visual_kind"]) not in VISUAL_KINDS + ["none"]:
            probs.append("%s: unknown kind of visual %r - use one of: %s" % (sid, s["visual_kind"], ", ".join(VISUAL_KINDS)))
        if s.get("kind") in TASKS and sid not in tw:
            probs += read_answer(s)[0]
            if not s.get("feedback"):
                probs.append("%s: no feedback for the trainee after answering" % sid)
            if s.get("kind") == "module-check" and s.get("graded"):
                probs.append("%s: a module check is not graded (L27)" % sid)
    slide_no, sets, set_of = plan_of(script)
    kinds = [s.get("kind") for s in screens]
    index = {s.get("id"): i for i, s in enumerate(screens)}
    for s in screens:
        if s.get("kind") == "task-slide" and s.get("opens") not in set_of:
            probs.append("%s: a task slide must say which task it opens (\"opens\": the task's set) - %r opens nothing" % (s["id"], s.get("opens")))
        if s.get("kind") == "task-slide":
            probs += team_problems(script, s, set_of)
    for st in sets:
        name = set_name(script, st)
        if not st["opened_by"]:
            probs.append("%s: no task slide opens it - on the tablet a task opens only when the instructor presses "
                         "OPEN TASK on a task slide (L35)" % name)
            continue
        start = index[st["opened_by"]]
        qi = [index[q["id"]] for q in st["questions"]]
        if qi != list(range(start + 1, start + 1 + len(qi))):
            probs.append("%s: its questions must come straight after the task slide that opens it (%s), one after another"
                         % (name, st["opened_by"]))
    if script.get("module") != "final" and str(script.get("module")).lower() != "final":
        if "module-check" not in kinds:
            probs.append("the module has no module check - every teaching module ends with one (L27)")
        else:
            first = kinds.index("module-check")
            if any(k in ("slide", "activity") for k in kinds[first:]):
                probs.append("a slide comes after the module check starts - the module check is the end of the module")
    probs += shape_problems(script)
    probs += group_problems(script)
    alloc = script.get("minutes_allocated")
    if alloc:
        got = sum(minutes(s) for s in screens if s.get("kind") in INSTRUCTOR)
        if abs(got - float(alloc)) > 0.5:
            probs.append("the minutes add up to %g, the programme gives this module %g - they must be equal (L1)" % (got, float(alloc)))
    return probs


def cells(x):
    return [c.strip() for c in x.split(" | ")]


REVEALS = ("worked-example", "explain-then-reveal", "predict-then-reveal")   # built with the room's turn (compile_module.shaped_template)


def shape_of(s):
    """what a slide's own words make of it - the compiler builds the same (compile_module.shaped_template)"""
    if s.get("kind") != "slide":
        return None
    if s.get("drill"):
        return "drill " + str(s["drill"])
    for f, k in (("claim", "true-false"), ("choices", "scenario"), ("points", "points")):
        if s.get(f):
            return k
    if (s.get("active") in REVEALS and (s.get("ask") or s.get("reveal"))) or (s.get("ask") and s.get("reveal")):
        return "worked-example"
    return None


def shape_problems(script):
    """L61, L62 - the new words each template needs, and where it may stand"""
    probs, prev = [], None
    screens = script.get("screens", [])
    sets = plan_of(script)[2]
    for i, s in enumerate(screens):
        sid, k, ls = s.get("id"), s.get("kind"), lines_of(s.get("text"))
        L = lambda f: lines_of(s.get(f))
        if k == "slide":
            for f in ("text", "points", "choices", "why", "ask", "reveal", "claim"):
                if isinstance(s.get(f), list):
                    probs.append("%s: \"%s\" is text, one line a line (lines joined with \\n) - not a list" % (sid, f))
            for f in ("before",):
                if s.get(f):
                    probs.append("%s: \"%s\" is for the task slide that opens a self-check" % (sid, f))
            if s.get("asks"):
                if not s.get("recap"):
                    probs.append("%s: \"asks\" are the summary's questions - this is not the summary (\"recap\": true)" % sid)
                elif len(L("asks")) != len(ls):
                    probs.append("%s: the summary has %d lines and %d questions in \"asks\" - one question for each line"
                                 % (sid, len(ls), len(L("asks"))))
            if s.get("points"):
                pts, P = L("points"), RULES["points"]
                if not P["min"] <= len(pts) <= P["max"]:
                    probs.append("%s: \"points\" are %d-%d short points, one a line - it has %d" % (sid, P["min"], P["max"], len(pts)))
                if any(wc(x) > P["max_words_each"] for x in pts):
                    probs.append("%s: a point is short - %d words or fewer; the full words stay in the text, for the instructor"
                                 % (sid, P["max_words_each"]))
                if wc(*pts) >= wc(s.get("text", "")):
                    probs.append("%s: the points say as much as the text - they are the short version of it" % sid)
            if s.get("claim"):
                if str(s.get("claim_is", "")).strip().lower() not in ("true", "false"):
                    probs.append("%s: \"claim_is\" says whether the claim is true or false - \"true\" or \"false\"" % sid)
                if not ls:
                    probs.append("%s: a true-or-false slide's text says why - it has none" % sid)
            if s.get("choices"):
                ch = L("choices")
                if s.get("active") != "scenario":
                    probs.append("%s: a slide with choices is a scenario - \"active\": \"scenario\"" % sid)
                if not 2 <= len(ch) <= 4:
                    probs.append("%s: a scenario has 2-4 choices, one a line - it has %d" % (sid, len(ch)))
                if len(L("why")) != len(ch):
                    probs.append("%s: \"why\" has one line for each choice - %d choices, %d lines" % (sid, len(ch), len(L("why"))))
                if (s.get("right") or "").strip().upper() not in letters(len(ch)):
                    probs.append("%s: \"right\" is the letter of the right choice (%s)" % (sid, ", ".join(letters(len(ch)))))
                if not s.get("ask"):
                    probs.append("%s: a scenario asks the room something - \"ask\"" % sid)
            if (s.get("active") in REVEALS or s.get("points")) and bool(s.get("ask")) != bool(s.get("reveal")):
                probs.append("%s: the room's turn needs both its question (\"ask\") and its answer (\"reveal\")" % sid)
            if s.get("drill"):
                d = s["drill"]
                if d not in DRILLS:
                    probs.append("%s: unknown drill %r - use one of: %s" % (sid, d, ", ".join(DRILLS)))
                if d == "quick-fire" and not (ls and all(len(cells(x)) == 2 for x in ls)):
                    probs.append("%s: a quick-fire drill's lines are \"prompt | answer\"" % sid)
                if d == "say-it" and not (s.get("ask") and s.get("reveal") and ls):
                    probs.append("%s: a say-it drill needs the situation (text), what to say (\"ask\") and the answer (\"reveal\")" % sid)
                sec = s.get("seconds")
                if sec not in (None, "") and not (isinstance(sec, int) and not isinstance(sec, bool) and 5 <= sec <= 120):
                    probs.append("%s: \"seconds\" is a whole number from 5 to 120" % sid)
                if any(x.get("kind") == "slide" and not x.get("drill") and not x.get("recap") for x in screens[i + 1:]):
                    probs.append("%s: a drill comes after the module's last teaching slide - only drills, the summary and the "
                                 "module check may follow it" % sid)
        elif k == "task-slide" and s.get("before"):
            st = sets.get(s.get("opens"))
            if not st or st["kind"] != "self-check":
                probs.append("%s: \"before\" is the list for a self-check - this task slide opens %s" % (sid, s.get("opens")))
            if not 2 <= len(L("before")) <= 4:
                probs.append("%s: \"before\" is 2-4 short things to check, one a line" % sid)
        sh = shape_of(s)
        if sh and sh == prev:
            probs.append("%s: the slide before it is built the same way (%s) - never the same look twice in a row (L62)" % (sid, sh))
        if k in ("slide", "task-slide", "activity"):
            prev = sh
    return probs


# ------------------------------------------------------------------ enough theory (L36)
STOP = set("""about above after again against also among another around because been before being below between both
could does doing down during each either every from further have having here into itself just least less made make
many more most much must near never only other over same should since some such than that their them then there these
they this those through under until upon very were what when where which while will with within without would your
kas kad kur kurš kura kuri kuras kuru tiek tikt tiem tās tajā tiek būt būs bija arī tikai ļoti starp pirms pēc
vairāk mazāk visi visas viss katrs katra tāpēc tomēr nevis gan kādā kāda kādi
это этот эта эти если когда также только между может может быть более менее очень после перед который которая
которые которых""".split())
NUM = re.compile(r"[-−–]?\d+(?:[.,]\d+)?")


def words(text):
    return re.findall(r"\w+", text or "", re.UNICODE)


def wc(*texts):
    return sum(len(words(t)) for t in texts)


def screen_words(s):
    """the BODY a trainee reads on a slide at its last stop: every line (both columns of a table), the table's header, the
    reveal, a recap's step captions, and the on-screen question of a teaching slide. Never the title (TITLE_WORDS has its
    own cap), the notes or cue; a question slide's claim, choices and whys are judged by the question rules"""
    question = bool(s.get("choices") or s.get("claim") or s.get("why"))
    fields = ["points" if s.get("points") else "text", "header", "reveal", "asks"] + ([] if question else ["ask"])
    return wc(*(as_text(s.get(f)) for f in fields))


TITLE_WORDS = 10


def terms(text):
    t = (text or "").lower()
    nums = {n.replace("−", "-").replace("–", "-").replace(",", ".") for n in NUM.findall(t)}
    ws = {w[:5] for w in re.findall(r"[^\W\d_]{4,}", t, re.UNICODE) if w not in STOP}
    return nums, ws


def taught_share(answer, taught, others=(), words_only=False):
    """How much of an answer's key words are in the taught text: numbers exactly, words by their first
    five letters (so 'membrane' finds 'membranes', and Latvian and Russian endings still match). Words
    the wrong answers share are left out when anything is left - 'semi-refrigerated' is taught by
    'semi', not by 'refrigerated', which every option about cold cargo has.
    words_only: a question that APPLIES a taught rule to new cases (Bloom 3 and up) brings its own numbers -
    the mixtures it is given are not taught on any slide - so only its words and groups are judged: a
    number the slides do teach still counts as taught, a new one is neither taught nor untaught."""
    an, aw = terms(answer)
    if words_only:
        tn_ = {x.lstrip("-") for x in taught[0]}
        an = {n for n in an if n in taught[0] or n.lstrip("-") in tn_}
    on, ow = set(), set()
    for o in others:
        n, w = terms(o)
        on |= n
        ow |= w
    if (an - on) or (aw - ow):
        an, aw = an - on, aw - ow
    if not an and not aw:
        return None
    tn, tw = taught
    tn_abs = {x.lstrip("-") for x in tn}
    hit = sum(1 for n in an if n in tn or n.lstrip("-") in tn_abs) + sum(1 for w in aw if w in tw)
    return hit / float(len(an) + len(aw))


def slide_terms(s):
    return terms("%s\n%s\n%s" % (s.get("title", ""), s.get("text", ""), s.get("notes", "")))


def shown_text(s):
    """the words a slide puts in front of the trainee: its title, its lines - or, on a slide of short points, only the
    points (its lines go to the instructor's notes) - and the room's question and its answer. Never the notes: GAS BASIC
    M01's first task passed as "taught" on words only the instructor's notes held"""
    body = s.get("points") if s.get("points") else s.get("text", "")
    return "\n".join(as_text(x) for x in (s.get("title", ""), body, s.get("ask"), s.get("reveal")) if x)


def shown_terms(s):
    return terms(shown_text(s))


def taught_terms(s):
    """what a slide teaches: what it shows and what the instructor says - its full words on a slide of short points, and
    its notes. A worked example's steps and the room's answer are in what it shows"""
    return terms("\n".join((shown_text(s), s.get("text", "") if s.get("points") else "", as_text(s.get("notes")))))


# a task that has the trainee work something out - a sum, a value to set, anything at Apply or higher - comes after a
# slide on its Sub-ILO that works one with the room (owner: "not theory about addition and then a test on multiplication")
WORK_OUT = ("calculate", "set_value")


def works_it_out(q):
    return mech(q) in WORK_OUT or bloom_map.task_level(mech(q), q.get("bloom"))["level"] >= 3


def worked_example(s):
    """a screen that works an example with the room: a worked example, a question to the room with its answer, a
    scenario with the why of each choice, or an activity screen - the trainees work it themselves, with a debrief"""
    if s.get("kind") == "activity":
        return True
    return s.get("kind") == "slide" and bool(s.get("active") == "worked-example" or (s.get("ask") and s.get("reveal"))
                                             or (s.get("choices") and s.get("why")))


def same_sub_ilo(a, b):
    return any(x == y or x.startswith(y + ".") or y.startswith(x + ".") for x in a for y in b)


# the task rules that are about a set or a module's questions as a trainee goes through them: with groups, each group's
# path (the questions for everyone and the group's own) must meet them, never the mix of all groups no trainee sees
GROUP_RULES = ("t_sc_small", "t_sc_big", "t_sc_mix", "t_no_challenge", "t_ab_order", "t_not_spaced", "t_mc_small", "m_mix",
               "m_too_much_choice", "m_no_hands_on", "m_same_in_a_row", "m_module_mechanics", "t_family_run", "t_family_share", "t_few_families",
               "t_no_challenge_task")


def by_group(script, found, check):
    """found as it stands for a script with no grouped questions; else the GROUP_RULES findings worked out again over each
    group's path by check(sub-script), said once when every group has it and with the group's name when only some do"""
    groups = groups_of(script)
    if not groups or not any(group_of(s) for s in script.get("screens", [])):
        return found
    per = {}
    for gid, name in groups.items():
        for f in check(for_group(script, gid)):
            if f["rule"] in GROUP_RULES:
                per.setdefault((f["rule"], f["screen"], f["field"], f["level"], f["detail"], f.get("fix") or ""), []).append(name)
    out = [f for f in found if f["rule"] not in GROUP_RULES]
    for (rule, sid, field, level, detail, fix), names in per.items():
        out.append({"where": place(script, sid) if sid else T(script, "s_the_module"), "screen": sid, "field": field,
                    "level": level, "rule": rule, "fix": fix, "detail": detail if len(names) == len(groups) else
                    T(script, "g_for_group", group=", ".join(names), detail=detail)})
    return out


@gated
def theory_findings(script):
    """theory_check's findings, the task rules counted per group (by_group), and the slides that teach each answer"""
    found, taught_on = theory_check(script)
    return by_group(script, found, lambda sub: theory_check(sub)[0]), taught_on


def active_shape(s):
    return bool(s.get("choices") or s.get("claim") or (s.get("ask") and s.get("reveal")))


def text_only(s, b=None):
    """a teaching slide with no picture: none planned in the script and none given in the build sheet (an opening
    statement and the recap are words by design)"""
    b = b or {}
    return (s.get("kind") == "slide" and not s.get("recap") and s.get("layout") not in ("section", "recap")
            and picture_of(s)["kind"] in ("", "none") and not (b.get("figure") or b.get("tiles") or b.get("custom_figure")))


def text_only_why(s, b=None):
    """the written reason a slide stays words only, for the reviewer: "text_only_why" in the build sheet"""
    return str((b or {}).get("text_only_why") or "").strip()


def overfull(s, b=None):
    """[(the part, its fill, "over" | "empty", the window size)] - measured from the slide's lines, not counted in words:
    a scenario or a worked example beside a picture whose words do not fit beside it on a 1024 x 768 tablet
    (fill_estimate.beside), or a words-only slide whose words do not fit (1024 x 768) or leave it half empty even at the
    largest type (1920 x 1080, 1280 x 800; fill_estimate.estimate). b: the slide's build-sheet entry"""
    if text_only(s, b):
        e = fill_estimate.estimate(s, s.get("layout") or "", "text-only")
        if e["verdict"] == "over":
            return [("t_part_words", e["fill"][fill_estimate.BINDING][0], "over", fill_estimate.BINDING)]
        if e["verdict"] == "empty":
            size = next(x for x in ("1920x1080", "1280x800") if e["fill"][x][1] < fill_estimate.EMPTY)
            return [("t_part_words", e["fill"][size][1], "empty", size)]
        return []
    if picture_of(s)["kind"] in ("", "none"):
        return []
    if s.get("choices"):
        parts = (("t_part_situation", "situation"), ("t_part_choices", "choices"))
    elif s.get("ask") and s.get("reveal") and not s.get("claim"):
        parts = (("t_part_steps", "steps"),)
    else:
        return []
    got = [(p, fill_estimate.beside(s, part)) for p, part in parts]
    return [(p, e["fill"], "over", fill_estimate.BINDING) for p, e in got if e["verdict"] == "over"]


WORDS_FIRST = ("table", "task", "case", "number")     # deck_render.settled: their picture never takes most of a side


def photo_shape(mdir, rel):
    """width / height of the build sheet's photograph, or None (no module folder, no such raster, unreadable)"""
    path = os.path.join(mdir, str(rel).replace("\\", "/")) if mdir and rel else ""
    if not re.search(r"\.(jpe?g|png|webp)$", path, re.I) or not os.path.isfile(path):
        return None
    try:
        from PIL import Image, ImageOps
        with Image.open(path) as im:
            w, h = ImageOps.exif_transpose(im).size
        return float(w) / h if w > 0 and h > 0 else None
    except Exception:
        return None


def side_column(s, b=None, mdir=None):
    """fill_estimate.column of a slide drawn with its picture beside its words (a side layout), or None: the layout the
    deck draws (the build sheet's, else the writer's; a plain one never demotes a rich one) and its share (written, else
    as deck_render.settled picks it from the photograph's real shape, else the script's planned aspect)"""
    b = b or {}
    lay = b.get("layout") or s.get("layout")
    if lay in ("steps", "table") and s.get("layout") in ("case", "number", "compare", "pins"):
        lay = s.get("layout")
    if s.get("kind") != "slide" or s.get("recap") or lay not in LAYOUTS or "share" not in LAYOUTS[lay].get("settings", []):
        return None
    if not (b.get("figure") or b.get("custom_figure") or (not b and picture_of(s)["kind"] not in ("", "none"))):
        return None
    share, photo = b.get("share") or s.get("share"), photo_shape(mdir, b.get("figure"))
    if share not in SETTINGS["share"]:
        m = ASPECT.match(picture_of(s)["aspect"]) if photo is None else None
        ar = photo or (float(m.group(1)) / float(m.group(2)) if m and float(m.group(2)) else 1.4)
        share = "third" if lay in WORDS_FIRST and ar < 1.1 else "most" if ar >= 1.3 and lay not in WORDS_FIRST else "half"
    return fill_estimate.column(s, lay, share, LAYOUTS[lay].get("words"), photo)


def key_words(s):
    """the key words a slide puts in front of the room (its title, lines, question, choices and answer): numbers exactly,
    words by their first five letters (terms)"""
    n, w = terms(slide_words(s))
    return n | w


def repeats(a, b):
    """(the share, [the shared key words]) of the smaller slide's key words its neighbour says again"""
    ka, kb = key_words(a), key_words(b)
    if not ka or not kb:
        return 0.0, []
    shared = sorted(ka & kb)
    return len(shared) / float(min(len(ka), len(kb))), shared


def theory_check(script):
    """Everything L36 asks, as findings shown at the top of the review page. Also returns, for every
    question, the slide(s) that teach its answer - the page shows them beside the question."""
    R = RULES
    screens = script.get("screens", [])
    slide_no, sets, set_of = plan_of(script)
    found, taught_on = [], {}
    final = str(script.get("module")).lower() == "final"

    def add(sid, field, level, key, **kw):
        found.append(finding(script, sid, field, level, key, **kw))

    for s in screens:
        if s.get("kind") != "slide":
            continue
        w_notes = wc(s.get("notes", ""))
        w_screen = wc(s.get("title", ""), as_text(s.get("points") or s.get("text", "")))
        if not s.get("recap") and w_screen > R["slide"]["target_words"]:      # recap_findings checks a recap's points
            add(s["id"], "text", RULED, "t_long_slide", w=w_screen, max=R["slide"]["target_words"])
            if s.get("points"):              # the same rule, said for a slide of short points
                found[-1]["detail"] = T(script, "t_long_points", w=w_screen, max=R["slide"]["target_words"])
        for part, fill, verdict, _size in overfull(s):
            if verdict != "over":            # half empty: the slides check says it, with the build sheet's picture
                continue
            add(s["id"], "text", RULED, "t_overfull", part=T(script, part), pct=round(100 * fill), why="")
            if part == "t_part_steps":       # a worked example: where the rest of its steps go
                found[-1]["detail"] = T(script, "t_overfull_steps", pct=round(100 * fill))
            elif part == "t_part_words":
                found[-1]["detail"] = T(script, "t_overfull_words", pct=round(100 * fill))
        if w_notes < R["notes"]["min_words"]:
            add(s["id"], "notes", RULED, "t_thin_notes", w=w_notes, min=R["notes"]["min_words"])
    prev = None
    for s in screens:                     # neighbours on one Sub-ILO that make one point: the same point twice
        teach = s.get("kind") == "slide" and not s.get("recap") and bool(sub_ilos_of(s))
        if teach and prev and sub_ilos_of(prev) == sub_ilos_of(s):
            plain = not any(x.get("active") or active_shape(x) for x in (prev, s))
            together = wc(prev.get("title", ""), prev.get("text", "")) + wc(s.get("text", ""))
            share, shared = repeats(prev, s)
            if plain and together <= R["slide"]["merge_words"]:
                add(s["id"], "text", RULED, "t_merge_neighbours", prev=prev["id"], w=together, max=R["slide"]["merge_words"])
            elif share >= R["slide"]["merge_overlap"] and len(shared) >= R["slide"]["merge_shared_min"]:
                add(s["id"], "text", RULED, "t_merge_neighbours", prev=prev["id"], w=together, max=R["slide"]["merge_words"])
                found[-1]["detail"] = T(script, "t_merge_repeat", prev=prev["id"], pct=round(100 * share),
                                        shared=", ".join(shared[:8]), max=round(100 * R["slide"]["merge_overlap"]))
        prev = s if teach else None

    # a block of new theory before every self-check; every answer taught before its task opens
    since_min = since_words = 0.0
    seen_slides = []
    earlier_subs, block_subs, n_sc = set(), set(), 0        # 2.74.0 - Part A also checks the blocks before this one
    for s in screens:
        k = s.get("kind")
        if k == "slide":
            since_min += minutes(s)
            since_words += wc(s.get("title", ""), s.get("text", ""), s.get("notes", ""))
            if s.get("ask") and s.get("reveal") and not final:
                # the room's own question: its answer comes from this slide's lines and the slides before it
                # (GAS BASIC M01 s05 asked what cooling gains a ship one slide before semi-refrigerated ships were taught)
                before = seen_slides + [dict(s, ask="", reveal="")]
                share = taught_share(as_text(s.get("reveal")), (set().union(*[taught_terms(x)[0] for x in before]),
                                                                set().union(*[taught_terms(x)[1] for x in before])))
                if share is not None and share < R["answers_taught_first"]["min_share"]:
                    add(s["id"], "reveal", RULED, "t_room_not_taught", share="%d" % round(share * 100))
            for field, said in (("reveal", as_text(s.get("reveal"))), ("text", s.get("text", "") if s.get("claim") else "")):
                if wc(said) > R["answer"]["max_words"]:
                    add(s["id"], field, RULED, "t_long_answer", w=wc(said), max=R["answer"]["max_words"])
            seen_slides.append(s)
            block_subs |= set(sub_ilos_of(s))
        elif k == "activity":
            # an activity screen has taught and worked its Sub-ILO too: the tasks after it are taught first
            seen_slides.append(s)
            block_subs |= set(sub_ilos_of(s))
        elif k == "task-slide":
            st = set_of.get(s.get("opens"))
            if st and st["kind"] == "self-check":
                # a team task is a self-check's Part B (theory-rules.json team_task): it follows its self-check with no
                # new theory between, may be one or two big tasks, and is not a block of its own for the spacing rule
                team = isinstance(s.get("team"), dict)
                rb = R["before_self_check"]
                if not team and (since_min < rb["min_minutes"] or since_words < rb["min_words"]):
                    add(s["id"], "", RULED, "t_before_sc", set=set_name(script, st), min="%g" % since_min, w=int(since_words),
                        fmin=rb["min_minutes"], fw=rb["min_words"])
                n = len(st["questions"])
                if not team and n < R["self_check"]["min_questions"]:
                    add(s["id"], "", RULED, "t_sc_small", set=set_name(script, st), q=n, lo=R["self_check"]["min_questions"])
                elif n > R["self_check"]["max_questions"]:
                    add(s["id"], "", RULED, "t_sc_big", set=set_name(script, st), q=n, hi=R["self_check"]["max_questions"])
                RS = R["self_check"]        # owner: of five, three rich tasks and two basic
                rich = sum(1 for q in st["questions"] if rich_task(q))
                basic = sum(1 for q in st["questions"] if not rich_task(q) and family_of(q) in RS["basic_families"])
                need = min(RS["rich_min"], max(0, n - RS["basic_max"]))
                if basic > RS["basic_max"] or rich < need:
                    add(s["id"], "", RULED, "t_sc_mix", set=set_name(script, st), b=basic, r=rich, q=n, lo=need)
                # 2.74.0 (owner, 2026-10-28) - a self-check is Part A, checking what was taught before it in the module (Bloom
                # 1-2), then Part B, a harder task the trainee solves alone (Bloom 3 or higher). Suggestions, never blocking.
                lv = [bloom_map.task_level(mech(q), q.get("bloom"))["level"] for q in st["questions"]]
                if (n >= 3 or team) and lv and not any(x >= 3 for x in lv):
                    add(s["id"], "", RULED, "t_no_challenge", set=set_name(script, st))
                if any(a >= 3 and b < 3 for a, b in zip(lv, lv[1:])):
                    add(s["id"], "", RULED, "t_ab_order", set=set_name(script, st))
                if not team:
                    n_sc += 1
                    asked = {t for q in st["questions"] for t in sub_ilos_of(q)}
                    if n_sc >= 2 and earlier_subs and asked and not asked & earlier_subs:
                        add(s["id"], "", RULED, "t_not_spaced", set=set_name(script, st))
                    earlier_subs |= block_subs
                    block_subs = set()
            if st and st["kind"] == "module-check" and len(st["questions"]) < R["module_check"]["min_questions"]:
                add(s["id"], "", RULED, "t_mc_small", q=len(st["questions"]), lo=R["module_check"]["min_questions"])
            if st:
                slide_words = terms("%s %s" % (s.get("title", ""), s.get("text", "")))[1]
                for q in st["questions"]:
                    qw = terms(q.get("question", ""))[1]
                    if len(qw) >= 3 and len(qw & slide_words) >= 0.8 * len(qw):
                        add(s["id"], "text", RULED, "t_task_on_slide", set=set_name(script, st))
                        break
                if not final:
                    for q in st["questions"]:
                        if look_back_of(q):                # taught in its own module, before this one (look_back)
                            continue
                        _, right, others = read_answer(q)
                        answer = "\n".join(right)
                        if not any(terms(answer)):
                            answer, others = q.get("feedback", ""), []
                        try:
                            applying = int(q.get("bloom") or 0) >= 3      # applies a taught rule to new cases: judge words, not new numbers
                        except (TypeError, ValueError):
                            applying = False
                        each = [(taught_share(answer, taught_terms(x), others, applying) or 0, x) for x in seen_slides]
                        union = (set().union(*[taught_terms(x)[0] for x in seen_slides]) if seen_slides else set(),
                                 set().union(*[taught_terms(x)[1] for x in seen_slides]) if seen_slides else set())
                        share = taught_share(answer, union, others, applying)
                        work = works_it_out(q)
                        if share is None and work:           # its own numbers: the question's key words are judged
                            share = taught_share(q.get("question", ""), union, (), True)
                        best = sorted([e for e in each if e[0] >= 0.3], key=lambda e: -e[0])[:2]
                        taught_on[q["id"]] = sorted(slide_no[x["id"]] for _, x in best)
                        if share is not None and share < R["answers_taught_first"]["min_share"]:
                            add(q["id"], "question", RULED, "t_not_taught")
                        subs = sub_ilos_of(q)
                        if work and not any(worked_example(x) and (not subs or same_sub_ilo(subs, sub_ilos_of(x)))
                                            for x in seen_slides):
                            add(q["id"], "question", RULED, "t_no_worked_example", task=place(script, q["id"]),
                                s=", ".join(subs) or "-")
            since_min = since_words = 0.0
    return found + variety_check(script) + team_check(script) + challenge_check(script) + clarity_check(script) \
        + choice_check(script) + debrief_check(script), taught_on


# ------------------------------------------------------------------ the tasks vary, a team task, each task clear
def family_of(q):
    """how the trainee answers (media-and-tasks.json mechanics "family"): choose, decide, arrange, locate, operate,
    investigate, build"""
    return MEDIA["mechanics"].get(mech(q), {}).get("family") or mech(q) or ""


def rich_task(q):
    """a rich task (theory-rules.json self_check): one of the rich families, a choice with a consequence, or a question
    on a 3D model, an animation or a simulator"""
    RS = RULES["self_check"]
    shown = MEDIA["visual_kinds"].get(parse_kind(q.get("visual_kind", "")), {}).get("family")
    return family_of(q) in RS["rich_families"] or mech(q) in RS["rich_mechanics"] or shown in RS["rich_visual_families"]


def ruled(key, level):
    """the level of a finding: the registry's for a rule in knowledge/rules.json (level RULED), else the one given. A
    registered rule given a level of its own is a second source - refused"""
    if level is RULED:
        return rules.level(key)
    if key in rules.CODES:
        raise ValueError("%s is in knowledge/rules.json - its level comes from there (pass RULED)" % key)
    return level


def finding(script, sid, field, level, key, **kw):
    return {"where": place(script, sid) if sid else T(script, "s_the_module"), "screen": sid or "", "field": field,
            "level": ruled(key, level), "rule": key, "detail": T(script, key, **kw), "fix": ""}


def expert_finding(script, sid, field, key, kept, kind=None, **kw):
    """a finding of a rule whose exception is the expert's: a must-fix, or - with the writer's reason - an item on the
    expert's sign-off list, the reason beside it (rules.json "exceptions"). kind: the screen's kind, for a rule whose
    severity depends on it"""
    lv = rules.level(key, kind, kept)
    detail = T(script, key, **kw) + ((" " + T(script, "x_expert_kept", why=str(kept).strip())) if lv == EXPERT else "")
    return {"where": place(script, sid) if sid else T(script, "s_the_module"), "screen": sid or "", "field": field,
            "level": lv, "rule": key, "detail": detail, "fix": ""}


def variety_check(script):
    """every set varies how the trainee answers, counted by family, not by mechanic name (theory-rules.json task_variety):
    no two neighbouring questions of one family (the finding names the order that breaks the runs; a self-check keeps
    Part A before Part B where it can), no family over its share, enough families. Each at its registry level for the
    set's kind (knowledge/rules.json: the runs and too few families are must-fixes, the final's are notes)."""
    V = RULES["task_variety"]
    found = []
    for st in plan_of(script)[1]:
        qs, sid = st["questions"], st["opened_by"]
        if not qs or not sid:
            continue
        level, name = RULED, set_name(script, st)
        fams = [family_of(q) for q in qs]
        word = lambda f: T(script, "fam_" + f) if LABELS["en"].get("fam_" + f) else f
        runs = [i for i in range(1, len(fams)) if fams[i] == fams[i - 1]]
        if runs:
            parts = ([int(bloom_map.task_level(mech(q), q.get("bloom"))["level"] >= 3) for q in qs]
                     if st["kind"] == "self-check" else None)
            order = task_plan.spread(fams, parts) or task_plan.spread(fams)      # Part A before B is only a note
            f = finding(script, sid, "", level, "t_family_run", set=name,
                        pairs=", ".join("%d-%d (%s)" % (i, i + 1, word(fams[i])) for i in runs))
            f["fix"] = (T(script, "t_family_order", order=", ".join(str(i + 1) for i in order)) if order
                        else T(script, "t_family_none"))
            found.append(f)
        if len(qs) < V["from_questions"]:
            continue
        most = max(1, int(V["max_family_share"] * len(qs) + 0.5))
        for f in sorted(set(fams), key=fams.index):
            if fams.count(f) > most:
                found.append(finding(script, sid, "", level, "t_family_share", set=name, fam=word(f), n=fams.count(f),
                                     q=len(qs), most=most, pct="%.0f" % (100 * V["max_family_share"])))
        if len(set(fams)) < V["min_families"]:
            found.append(finding(script, sid, "", level, "t_few_families", set=name, n=len(set(fams)), lo=V["min_families"],
                                 fams=", ".join(word(f) for f in sorted(set(fams), key=fams.index))))
        for f in found:
            if f["screen"] == sid:
                f["level"] = rules.level(f["rule"], st["kind"])
    return found


def challenge_check(script):
    """a module that asks Apply or higher (a question at Bloom 3+) has one question of a challenge mechanic
    (media-and-tasks.json "part": "challenge" - the one task_plan.py plans) - a note"""
    if str(script.get("module")).lower() == "final":
        return []
    qs = [q for st in plan_of(script)[1] for q in st["questions"]]
    if not any(bloom_map.task_level(mech(q), q.get("bloom"))["level"] >= 3 for q in qs):
        return []
    if any(MEDIA["mechanics"].get(mech(q), {}).get("part") == "challenge" for q in qs):
        return []
    names = [v.get("en", k) for k, v in MEDIA["mechanics"].items()
             if not k.startswith("_") and v.get("part") == "challenge" and k not in RULES["task_plan"]["equipment_mechanics"]]
    return [finding(script, None, "", RULED, "t_no_challenge_task", some="; ".join(names))]


def team_check(script):
    """a module of team_task.from_module_minutes or more plans a team task (a task slide with "team") - a note"""
    if str(script.get("module")).lower() == "final":
        return []
    screens = script.get("screens", [])
    total = float(script.get("minutes_allocated") or 0) or sum(minutes(s) for s in screens)
    TT = RULES["team_task"]
    if total < TT["from_module_minutes"] or any(s.get("kind") == "task-slide" and isinstance(s.get("team"), dict) for s in screens):
        return []
    return [finding(script, None, "", RULED, "t_no_team", min="%g" % total, lo=TT["from_module_minutes"], roles=", ".join(TT["roles"]))]


# ------------------------------------------------------------------ re-asked later, at the outcome's level, written well
def module_no(script):
    k = ilo_map.mkey(script.get("module"))
    return k if isinstance(k, int) else 0


def look_back_of(q):
    """the earlier module a look-back question asks ("from_module": 2 or "M02"), else 0"""
    k = ilo_map.mkey(q.get("from_module")) if q.get("from_module") not in (None, "") else None
    return k if isinstance(k, int) else 0


def earlier_modules(course, script):
    """the modules before this one in the course's ILO map; None when there is no map (the module's number decides)"""
    m = ilo_map.read(course) if course else None
    if not m:
        return None
    ks = {ilo_map.mkey(r.get("module")) for r in m.get("rows") or [] if isinstance(r, dict)}
    return {k for k in ks if isinstance(k, int) and k < module_no(script)}


@gated
def look_back_check(script, earlier=None):
    """MUST-FIX (theory-rules.json look_back): from Module from_module on, every self-check (a team task is a self-check's
    Part B and needs none) and the module check ask at least one question on an earlier module's Sub-ILO - tagged with
    "from_module", a module before this one. earlier: the modules before this one in the ILO map - none, nothing to ask"""
    n = module_no(script)
    if n < RULES["look_back"]["from_module"] or earlier is not None and not earlier:
        return []
    found = []
    opener = {s.get("id"): s for s in script.get("screens", []) if s.get("kind") == "task-slide"}
    for st in plan_of(script)[1]:
        if st["kind"] not in ("self-check", "module-check") or not st["questions"] or not st["opened_by"] \
                or isinstance(opener.get(st["opened_by"], {}).get("team"), dict):
            continue
        if not any(0 < look_back_of(q) < n for q in st["questions"]):
            found.append(finding(script, st["opened_by"], "", RULED, "t_no_look_back", set=set_name(script, st), n=n))
    for q in script.get("screens", []):
        if q.get("kind") in TASKS and look_back_of(q) >= n:
            found.append(finding(script, q["id"], "from_module", RULED, "t_look_back_not_earlier", m=q.get("from_module"), n=n))
    return found


def option_words(o):
    return len(str(o).split())


def choice_check(script):
    """Choice questions written as the item-writing evidence asks (theory-rules.json choices): MUST-FIX an option "all / none
    of the above" (t_above) and a keyed option that stands out by its length (t_long_key); a NOTE for fewer or more options
    than the range (t_option_count). One keyed answer where one is asked is validate's (read_answer)."""
    C = RULES["choices"]
    found = []
    for q in script.get("screens", []):
        if q.get("kind") not in TASKS:
            continue
        m = mech(q)
        opts = [str(o) for o in q.get("options") or []] if uses(q, "options") else []
        _, right, wrong = read_answer(q)
        above = [c for c in (opts or right + wrong) if any(a in c.lower() for a in C["above"])]
        if above:
            found.append(finding(script, q["id"], "options" if opts else "answer", RULED, "t_above", opt=short(above[0], 60)))
        if not opts or m == "compare":
            continue
        hi = C["multi_max_options"] if m == "multi_select" else C["max_options"]
        if not C["min_options"] <= len(opts) <= hi:
            found.append(finding(script, q["id"], "options", RULED, "t_option_count", n=len(opts), lo=C["min_options"], hi=hi))
        keyed = [i for i, x in enumerate(letters(len(opts))) if x in correct_letters(q)]
        if m == "multi_select" or len(keyed) != 1 or len(opts) < 3:
            continue
        found += obvious_answer(script, q["id"], "options", opts, keyed[0])
    for s in script.get("screens", []):          # a slide's own choices, answered by the room (a scenario, a go / no-go)
        if s.get("kind") != "slide" or not s.get("choices"):
            continue
        opts = lines_of(as_text(s.get("choices")))
        right = str(s.get("right") or "").strip().upper()[:1]
        keyed = [i for i, x in enumerate(letters(len(opts))) if x == right]
        if len(keyed) == 1 and len(opts) >= 2:
            found += obvious_answer(script, s["id"], "choices", opts, keyed[0])
    return found


def giveaway_why(script, opt, key):
    """why a wrong option gives the answer away, or "": a joke or plainly careless option (theory-rules.json
    choices.giveaway_words), or a few words beside a full right answer"""
    C = RULES["choices"]
    low = " %s " % re.sub(r"[^\w\s]", " ", str(opt).lower())
    word = next((w for w in C["giveaway_words"] if " %s " % w in low), None)
    if word:
        return T(script, "t_giveaway_word", word=word)
    w, k = option_words(opt), option_words(key)
    if w <= C["giveaway_short_words"] and k >= C["giveaway_short_ratio"] * w:
        return T(script, "t_giveaway_short", w=w, right=k)
    return ""


def obvious_answer(script, sid, field, opts, key):
    """the findings of an answer that is obvious from its options alone: the right one stands out by its length
    (t_long_key), or a wrong one no trainee would choose (t_giveaway)"""
    found = []
    if any(not str(o).strip() for o in opts):       # options not written yet (a fresh skeleton): nothing to judge
        return found
    k = option_words(opts[key])
    others = [option_words(o) for i, o in enumerate(opts) if i != key]
    C = RULES["choices"]
    if k >= C["long_ratio"] * (sum(others) / float(len(others))) and k - max(others) >= C["long_extra_words"]:
        found.append(finding(script, sid, field, RULED, "t_long_key", w=k, most=max(others)))
    for i, o in enumerate(opts):
        why = giveaway_why(script, o, opts[key]) if i != key else ""
        if why:
            found.append(finding(script, sid, field, RULED, "t_giveaway", opt=short(o, 60), why=why))
    return found


def wrong_part(v, part):
    """one wrong choice's "why" or "feedback" ({"why", "feedback"}; a plain string is its feedback)"""
    if isinstance(v, dict):
        return str(v.get(part) or "").strip()
    return str(v or "").strip() if part == "feedback" else ""


def same_words(a, b):
    return re.sub(r"\s+", " ", str(a)).strip().lower() == re.sub(r"\s+", " ", str(b)).strip().lower()


def wrong_choices(q):
    """[(letter or None, words)] - a question's wrong choices: its wrong options by letter, else its wrong actions, tap
    areas, cards or parts (read_answer); [] for a task that only places things"""
    if uses(q, "options") and q.get("options"):
        L = correct_letters(q)
        return [(x, str(o)) for x, o in zip(letters(len(q["options"])), q["options"]) if x not in L]
    out = []
    for w in read_answer(q)[2]:
        if str(w).strip() and not any(same_words(w, o) for _, o in out):
            out.append((None, str(w)))
    return out


def wrong_entry(q, key, words):
    """the script's "wrong" entry of one wrong choice - by its letter, or by its words"""
    w = q.get("wrong") if isinstance(q.get("wrong"), dict) else {}
    if key and key in w:
        return w[key]
    return next((v for k, v in w.items() if same_words(k, words)), None)


def debrief_tags(course, script):
    """{question id: {choice words: misconception id}} - the module's debrief tags (debrief_map.py), where there are any"""
    p = os.path.join(workspace.claude_path(course, "script"), mid(script.get("module")) + ".debrief.json") if course else ""
    try:
        d = load(p) if p and os.path.isfile(p) else {}
    except (OSError, ValueError):
        d = {}
    return {k: {c: t for c, t in (v.get("choices") or {}).items() if str(t).strip()}
            for k, v in ((d or {}).get("questions") or {}).items() if isinstance(v, dict)}


@gated
def wrong_findings(course, script):
    """Elaborated feedback (theory-rules.json wrong_feedback): every wrong choice of a self-check or module-check question
    has its own feedback (MUST-FIX t_no_wrong_feedback), which never names the right answer (t_wrong_gives_away); a
    placement task has its "brief" (t_no_brief). A NOTE for a wrong choice no "why" or debrief tag names the mistake of
    (t_no_wrong_why, choices) - in the final too."""
    tags = debrief_tags(course, script)
    found = []
    for q in script.get("screens", []):
        if q.get("kind") not in TASKS:
            continue
        practice = q.get("kind") in ("self-check", "module-check")
        wc_ = wrong_choices(q)
        right = read_answer(q)[1]
        if practice and not wc_ and not str(q.get("brief") or "").strip():
            found.append(finding(script, q["id"], "brief", RULED, "t_no_brief"))
        if not wc_:
            continue
        entries = [(words, wrong_entry(q, key, words)) for key, words in wc_]
        if practice:
            miss = [words for words, e in entries if not wrong_part(e, "feedback")]
            if miss:
                found.append(finding(script, q["id"], "wrong", RULED, "t_no_wrong_feedback", n=len(miss), of=len(wc_),
                                     which="; ".join(short(x, 40) for x in miss[:3]) + (" ..." if len(miss) > 3 else "")))
            gives = [words for words, e in entries if any(len(r) > 3 and r.lower() in wrong_part(e, "feedback").lower()
                                                          for r in right)]
            if gives:
                found.append(finding(script, q["id"], "wrong", RULED, "t_wrong_gives_away", which=short(gives[0], 40)))
        mine = tags.get(q["id"]) or {}
        nowhy = [words for words, e in entries if not wrong_part(e, "why") and not any(same_words(c, words) for c in mine)]
        if nowhy:
            found.append(finding(script, q["id"], "wrong", RULED, "t_no_wrong_why", n=len(nowhy), of=len(wc_)))
    return found


REACH_WORDS = {"plain": "a bare ask", "situation": "a situation to work from", "situation_scene": "a situation on a real scene"}


def sub_ilo_levels(course):
    """{Sub-ILO id: its Bloom level} over every module of the course - the level the outcome review settled on where it
    settled one (as bloom_of reads a module)"""
    rd = lambda n: load(workspace.claude_path(course, n)) if course and os.path.isfile(workspace.claude_path(course, n)) else None
    try:
        arch, prog = rd("architecture.json"), rd("programme.json")
    except (OSError, ValueError):
        return {}
    out = {}
    for am in (arch or {}).get("modules") or []:
        settled = course_gate.settled_levels(course, am.get("module"))
        if settled:
            am = dict(am, sub_ilos=[dict(s, bloom=settled[str(s.get("id"))]) if isinstance(s, dict) and str(s.get("id")) in settled
                                    else s for s in am.get("sub_ilos") or []])
        for s in bloom_map._sub_ilos(prog, arch, am):
            if s.get("level"):
                out[s["id"]] = int(s["level"])
    return out


def level_findings(course, script, levels=None):
    """The question reaches its Sub-ILO's level (theory-rules.json level_match): the level it can reach from how it is
    written (bloom_map.reach), or the "bloom" it states with its "bloom_why", against the Sub-ILO's (Evaluate at most).
    MUST-FIX in the module check (t_level_below), a NOTE in a self-check or the final. A look-back question is held to its
    own earlier Sub-ILO."""
    levels = sub_ilo_levels(course) if levels is None else levels
    if not levels:
        return []
    found = []
    for q in script.get("screens", []):
        if q.get("kind") not in TASKS:
            continue
        want = min(max([levels.get(t, 0) for t in sub_ilos_of(q)] or [0]), 5)
        if not want:
            continue
        try:
            stated = int(q.get("bloom") or 0) if str(q.get("bloom_why") or "").strip() else 0
        except (TypeError, ValueError):
            stated = 0
        got, how = bloom_map.reach(q, mech(q))
        if got >= want:
            continue
        if stated >= want:
            # a level the writer states clears nothing by itself: it goes on the expert's sign-off list with the reason
            f = expert_finding(script, q["id"], "bloom_why", "t_level_below", q.get("bloom_why"), q.get("kind"))
            f["detail"] = T(script, "t_level_stated", s=", ".join(sub_ilos_of(q)), want=bloom_map.level_name(want),
                            got=bloom_map.level_name(got), why=str(q.get("bloom_why")).strip())
            found.append(f)
            continue
        m = mech(q)
        lift = (bloom_map.B["mechanics"].get(m) or {}).get("higher") or ""
        if bloom_map.B["mechanics"].get(m, {}).get("ceiling", 0) < want or not lift:
            lift = bloom_map.lift_text(want, "en")
        f = finding(script, q["id"], "question", RULED, "t_level_below", s=", ".join(sub_ilos_of(q)),
                    want=bloom_map.level_name(want), got=bloom_map.level_name(max(got, stated)), m=mech_label(m),
                    how="the level it states" if stated > got else REACH_WORDS[how], lift=lift)
        f["level"] = rules.level("t_level_below", q.get("kind"))
        found.append(f)
    return found


def final_cover_findings(course, script):
    """MUST-FIX (look_back): a written final assessment asks at least one question on every teaching module of the ILO map -
    a final of practicals only is not a written one"""
    if str(script.get("module")).lower() != "final" or not course or not any(q.get("kind") in TASKS for q in script.get("screens", [])):
        return []
    m = ilo_map.read(course)
    if not m:
        return []
    of = {}
    for r in m.get("rows") or []:
        k = ilo_map.mkey(r.get("module")) if isinstance(r, dict) else None
        if isinstance(k, int):
            of[str(r.get("sub_ilo_id"))] = k
    asked = set()
    for q in script.get("screens", []):
        if q.get("kind") in TASKS:
            for t in sub_ilos_of(q):
                asked |= {k for sid, k in of.items() if sid == t or sid.startswith(t + ".") or t.startswith(sid + ".")}
    miss = sorted(set(of.values()) - asked)
    return [finding(script, None, "", RULED, "t_final_uncovered", mods=", ".join("M%02d" % k for k in miss))] if miss else []


def debrief_check(script):
    """MUST-FIX (theory-rules.json debrief): every activity screen has its debrief - 2-4 questions the instructor asks and its
    minutes, inside the activity's own and fewer than them (a_no_debrief)"""
    D = RULES["debrief"]
    found = []
    for s in script.get("screens", []):
        if s.get("kind") != "activity":
            continue
        db = s.get("debrief") if isinstance(s.get("debrief"), dict) else {}
        n = len([x for x in db.get("questions") or [] if str(x).strip()])
        try:
            mins = float(db.get("minutes") or 0)
        except (TypeError, ValueError):
            mins = 0.0
        why = []
        if not D["min_questions"] <= n <= D["max_questions"]:
            why.append("%d question(s) - %d-%d" % (n, D["min_questions"], D["max_questions"]))
        if not 0 < mins < minutes(s):
            why.append("%g min - more than none, and fewer than the activity's %g" % (mins, minutes(s)))
        if why:
            found.append(finding(script, s["id"], "debrief", RULED, "a_no_debrief", why="; ".join(why)))
    return found


@gated
def assessment_findings(course, script):
    """the gold-standard question rules that read the course beside the script: the level, the wrong choices' feedback and
    mistakes, the final covering every module"""
    return look_back_check(script, earlier_modules(course, script)) + level_findings(course, script) \
        + wrong_findings(course, script) + final_cover_findings(course, script)


ROUNDING = re.compile(r"(?i)\b(round\w*|decimals?|nearest|whole|significant|d\.?p\.?|places?)\b")
NEGATIVE = re.compile(r"(?<![\w'’-])(not|except)(?![\w'’-])", re.I)


def clarity_check(script):
    """the trainee sees at once what to do: a calculation says its unit and rounding, a question asks one thing, and a
    negative question stresses its NOT"""
    found = []
    for q in script.get("screens", []):
        if q.get("kind") not in TASKS:
            continue
        ask = str(q.get("question") or "")
        if mech(q) == "calculate":
            d = interact_formats.parse("calculate", q)[1] or {}
            unit = str(d.get("unit") or "").strip()
            has_unit = not unit or str(q.get("unit") or "").strip() or unit.lower() in ask.lower()
            has_round = str(q.get("rounding") or "").strip() or ROUNDING.search(ask)
            if not (has_unit and has_round):
                found.append(finding(script, q["id"], "question", RULED, "t_calc_unit", unit=unit or "-",
                                     dec=d.get("dec", 0)))
        if ask.count("?") >= 2:
            found.append(finding(script, q["id"], "question", RULED, "t_two_asks"))
        neg = [x for x in NEGATIVE.findall(ask) if not x.isupper()]
        if neg:
            found.append(finding(script, q["id"], "question", RULED, "t_not_stressed", word=neg[0], up=neg[0].upper()))
    return found


# ------------------------------------------------------------------ the text check, before HTML (2.16.1)
@gated
def text_findings(script):
    """check_slide_text's four rules on every screen of the script - internal abbreviations, a model
    course cited as a source, version control on the opening slide, the factory's own markers.
    What the trainee sees is checked as a presentation page (a finding must be fixed); the
    instructor notes and the planned-picture note are instructor-only (reported, never failed)."""
    rules = slide_text.load_rules(slide_text.RULES)
    first_slide = next((s["id"] for s in script.get("screens", []) if s.get("kind") in INSTRUCTOR), None)
    found, seen = [], set()
    for s in script.get("screens", []):
        course_facing = ["title", "text"] if s["kind"] not in TASKS else \
            ["question"] + ["opt." + L for L in letters(len(s.get("options", [])))] + (["values"] if uses(s, "values") else []) + (["answer"] if uses(s, "answer") else []) + ["feedback"]
        opening = ("%s\n%s" % (s.get("title", ""), s.get("text", ""))) if s["id"] == first_slide else ""
        for f, kind in [(x, "presentation") for x in course_facing] + [("notes", "instructor"), ("visual", "instructor")]:
            text = get_field(s, f) or ""
            if not text.strip():
                continue
            out = []
            slide_text.scan_text(text, opening if f in ("title", "question") else "", "%s.%s" % (s["id"], f), kind, rules, out)
            for x in out:
                key = (s["id"], f, x.rule, x.detail)
                if key not in seen:
                    seen.add(key)
                    found.append({"where": place(script, s["id"]), "screen": s["id"], "field": f, "level": x.level,
                                  "rule": x.rule, "detail": x.detail, "fix": x.fix})
    return found


def said_words(s, vocab, but=(), fields=("title", "text", "visual")):
    """the words of vocab a slide's title, text or planned picture names - whole words, any case, each once; words
    inside one of the phrases in but ("room temperature") are not counted. fields narrows where to look."""
    said = " ".join(str(s.get(f) or "") for f in fields)
    for p in but:
        said = re.sub(r"(?i)%s" % re.escape(p), " ", said)
    return [w for w in vocab if re.search(r"(?i)(?<![\w-])%s(?![\w-])" % re.escape(w), said)]


def is_step_list(text):
    """a text that is a list - three or more lines that begin with a number or a bullet"""
    return sum(1 for ln in str(text or "").splitlines() if re.match(r"\s*(\d+[.)]?\s|[-*•]\s)", ln)) >= 3


def propose_3d(teach, three, declined):
    """2.49.0 - in a module with no 3D yet, the teaching slides where a shape, an inside or a layout in space is the
    lesson (knowledge/media-and-tasks.json three_d.fit_words), best first: (screen, the words, rule). Never a slide whose
    picture is a real photograph (L52), a flat one (flat_words), or one the person struck (the script's "declined").
    2.49.2 - and not a procedure, a document or an idea: the fit words must be in the title or the planned picture (not
    only in the text), no sequence/document/idea word there (procedure_words), no flow or process animation, no worked
    example whose text is a list. The words returned are the ones in the title and the picture."""
    TD, F = MEDIA["three_d"], MEDIA["floors"]
    if three:
        return []
    out = []
    for s in teach:
        k = parse_kind(s.get("visual_kind", ""))
        fam = MEDIA["visual_kinds"].get(k, {}).get("family")
        if s["id"] in declined or k in F["real_photo_kinds"] or fam in ("3d", "video") or k in TD["not_fit_kinds"] \
                or MEDIA["visual_kinds"].get(k, {}).get("made_by") == "nano_banana" or said_words(s, TD["flat_words"]):
            continue
        if s.get("active") in TD["skip_active_lists"] and is_step_list(s.get("text")):
            continue
        pic = {"title": s.get("title"), "visual": re.sub(r"(?i)\b3D model\b", " ", str(s.get("visual") or ""))}
        if said_words(pic, TD["procedure_words"]):
            continue
        words = said_words(pic, TD["fit_words"], TD["not_fit_phrases"])
        if len(words) >= TD["pic_min_words"]:           # a drawn thing before an animated sequence, then the most words
            out.append((k not in TD["propose_first_kinds"], -len(said_words(s, TD["fit_words"], TD["not_fit_phrases"])),
                        len(out), s["id"], words))
    return [(sid, words, "v_3d_propose") for _f, _n, _i, sid, words in sorted(out)[:TD["propose_max"]]]


def propose_ai(teach, kinds, declined):
    """2.49.0 - in a module with no AI picture yet, a teaching slide with no picture whose words name a scene or a
    situation (floors.ai_scene_words): (screen, the words, rule). Context only - never equipment to recognise (L33);
    each picture is still described, priced and said yes to before it is made (L47)."""
    F = MEDIA["floors"]
    if any(MEDIA["visual_kinds"][k]["made_by"] == "nano_banana" for k in kinds):
        return []
    out = []
    for s in teach:
        if s["id"] in declined or parse_kind(s.get("visual_kind", "")) not in ("none", ""):
            continue
        words = said_words(s, F["ai_scene_words"])
        if words:
            out.append((-len(words), len(out), s["id"], words))
    return [(sid, words, "v_ai_propose") for _n, _i, sid, words in sorted(out)[:F["ai_propose_max"]]]


# 2.49.7 (IGF M01 s05) - a slide planned as 3D whose build sheet gives it a 2D figure was built without a word: the compiler
# never looked at the kind. A 3D scene is an .html figure that holds one ([data-stage], data-3d, data-scene or a canvas -
# what perf3d.mjs measures); anything else is 2D. The operator may keep the 2D figure with their reason: "declined_3d".
SCENE_MARK = re.compile(r"\bdata-(?:stage|3d|scene)\b|<canvas\b", re.I)


def is_3d(s):
    return MEDIA["visual_kinds"].get(parse_kind(s.get("visual_kind", "")), {}).get("family") in MEDIA["three_d"]["families"]


def flat_word(s):
    """the word that makes this slide's visual a flat idea (a chart, a matrix, a checklist ...), else "" - the L67 v_3d_flat
    word list (media-and-tasks.json three_d.flat_words), read from the slide's picture description and title"""
    if s.get("kind") == "activity":
        return ""       # an activity's picture is the place or equipment it is done on; "a table" there is furniture
    said = " %s %s " % (s.get("visual", ""), s.get("title", ""))
    return next((x for x in MEDIA["three_d"]["flat_words"] if re.search(r"(?i)\b%s\b" % re.escape(x), said)), "")


def why_problems(kind, spec, entry, s):
    """2.116.0 - every figure has a teaching reason (figure_why.py): the figure's why / why_text (build-sheet entry first, then
    the spec) and whether its steps serve it. -> [problem, ...]. kind: kit | kit2d | kit3d | custom; spec: the figure's spec
    (a dict) or None for a custom figure; for a custom figure the steps are read by the caller"""
    import figure_why
    why, text = figure_why.declared(entry, spec)
    steps = (spec or {}).get("steps") if isinstance(spec, dict) else (entry or {}).get("_steps")
    flat = flat_word(s) if (why == "spatial" or kind == "kit3d") else ""
    return figure_why.check(why, text, steps, kind, (spec or {}).get("state") if isinstance(spec, dict) else None, flat,
                            bool((entry or {}).get("figure_b")))


def flat_3d(s, b, body):
    """the build sheet's 2D figure of a slide the script plans as 3D, else "". b is the slide's build-sheet entry, body the
    figure file's text (None for a picture). No figure, a 3D scene, or a 2D figure kept with a reason -> "". A photograph
    wanted on the slide (photo_wanted, 2.63.2) is that reason."""
    rel = (b or {}).get("figure") or ""
    if not rel or not is_3d(s) or any(str(x.get(k) or "").strip() for x in (b or {}, s) for k in ("declined_3d", "photo_wanted")):
        return ""
    if rel.lower().endswith((".html", ".htm")) and body and SCENE_MARK.search(body):
        return ""
    if rel.lower().endswith(".kit3d.json"):               # a 3D-kit scene spec (course-visuals/kit3d) is a 3D scene
        return ""
    return rel


def photo_wanted(script, build=None):
    """2.63.2 (L60) - {screen id: who asked and why} for the slides where a photograph is wanted, never a 3D scene: the
    script's top-level "photo_wanted" {sid: reason} (outside the approved screens, like "declined"), a screen's own
    "photo_wanted", and a build sheet screen's "photo_wanted". In the 2.62.0 build IGF M02 s07 became a live 3D scene - the
    slide where the instructors asked for a photograph instead of a diagram."""
    out = {str(k): str(v) for k, v in (script.get("photo_wanted") or {}).items() if str(v or "").strip()}
    for s in script.get("screens", []):
        if str(s.get("photo_wanted") or "").strip():
            out[s["id"]] = str(s["photo_wanted"])
    for sid, b in ((build or {}).get("screens") or {}).items():
        if str((b or {}).get("photo_wanted") or "").strip():
            out[sid] = str(b["photo_wanted"])
    return out


def best_3d(script, skip=(), build=None):
    """L60 (2.49.7) - the module's best slide for a 3D scene, as (screen id, why) or None: a slide the script already plans
    as 3D first, else the one propose_3d ranks first - its lesson a shape, an inside or a layout in space, never a slide
    whose picture is a real photograph (L52) or a flat thing (L46). Slides in `skip`, in the script's "declined" 3d and
    where a photo is wanted (photo_wanted, 2.63.2) are passed over. `why` is the words that make it fit ("" for a slide the
    script plans as 3D)."""
    slides = [s for s in script.get("screens", []) if s.get("kind") == "slide"]
    teach = [s for s in slides if not s.get("recap")]
    if len(teach) == len(slides) and len(slides) > 1:     # a script from before the recap: its last slide sums up
        teach = slides[:-1]
    skip = set(skip) | set((script.get("declined") or {}).get("3d") or {}) | set(photo_wanted(script, build))
    planned = [s for s in teach if is_3d(s) and s["id"] not in skip]
    if planned:
        return planned[0]["id"], ""
    got = propose_3d(teach, [], skip)
    return (got[0][0], ", ".join(got[0][1])) if got else None


def scene_in(body):
    """does a figure's markup hold a 3D scene?"""
    return bool(body and SCENE_MARK.search(body))


STEP_LINE = re.compile(r"^\d{1,2}[.)]?\s+\S")


# ------------------------------------------------------------------ the layout for the information
# The writer names each slide's layout - one of the approved set in course-module-ui/knowledge/layout-templates.json
# "layouts" - with its settings. A slide with no layout whose words already have the shape of one gets a suggestion.
LAYOUTS = json.load(io.open(os.path.join(SKILLS, "course-module-ui", "knowledge", "layout-templates.json"),
                            encoding="utf-8"))["layouts"]
SETTINGS = {"side": ("left", "right"), "share": ("third", "half", "most"), "tone": ("light", "dark")}
SIGNS = {"predict": ["predict", "guess", "think first"],
         "belief": ["myth", "misconception", "common mistake", "many people think", "many believe", "often thought",
                    "it is not true", "contrary to"],
         "scenario": ["what would you do", "what do you do", "what should you do", "you are the", "imagine", "suppose"],
         "sequence": ["first", "second", "third", "then", "next", "after that", "finally", "lastly", "step"],
         "compare": [" vs ", " vs. ", " versus ", "compared", "difference between", "before and after"],
         "states": ["before and after", "used to", "old way", "new way", "in the past", "nowadays", "instead of"]}
LABEL_WORDS = 4
BULLET = re.compile(r"^[•\-–—*·]\s+")
LABEL_LINE = re.compile(r"^([^:|]{2,60}?)(?::\s+|\s+[-–—]\s+)\S")
CALC_LINE = re.compile(r"\d[^=]*=\s*[^=]*\d")


def bare(x):
    """a line without its bullet"""
    return BULLET.sub("", x.strip())


def numbered_steps(lines):
    """the script numbers its own steps 1, 2, 3 ... - all lines but at most one (compile_module.is_steps: the procedure slide)"""
    nums = [int(re.match(r"\d+", x).group(0)) for x in lines if STEP_LINE.match(x)]
    return len(nums) >= 2 and nums == list(range(1, len(nums) + 1)) and len(nums) >= len(lines) - 1


def table_rows(lines):
    """table rows (compile_module.is_table: the table slide, or numbers to remember)"""
    rows = [x for x in lines if " | " in x]
    return len(rows) >= 2 and len({len(x.split(" | ")) for x in rows}) == 1


def plain_slide(s, b=None):
    """a teaching slide with no layout named, whose fields and lines have the shape of no layout"""
    b = b or {}
    if s.get("kind") != "slide" or s.get("recap") or s.get("layout") or shape_of(s) or (s.get("ask") and b.get("spots")):
        return False
    lines = lines_of(s.get("text"))
    return not (numbered_steps(lines) or table_rows(lines))


def sign_in(words, text):
    return any(re.search(r"\b%s\b" % re.escape(w.strip()), text) for w in words)


def headed_groups(lines):
    """[(first line, last line)] of the groups a heading opens - a line ending with ":" and the lines under it"""
    heads = [i for i, x in enumerate(lines, 1) if bare(x).endswith(":")]
    ends = heads[1:] + [len(lines) + 1]
    groups = [(h, e - 1) for h, e in zip(heads, ends)]
    return groups if all(hi > lo for lo, hi in groups) else []


def label_run(lines, most):
    """(first, last) of the longest run of lines "Label: text" / "Label - text" whose label is `most` words or fewer"""
    best, start = (0, 0), None
    for i, x in enumerate(list(lines) + [""], 1):
        m = LABEL_LINE.match(bare(x))
        if m and wc(m.group(1)) <= most and not re.search(r"[.,;?!]", m.group(1)):
            start = start or i
        else:
            if start and i - start > best[1] - best[0] + (1 if best[0] else 0):
                best = (start, i - 1)
            start = None
    return best


def layout_fits(script, s):
    """[(layout, label key, its values)] - every layout a PLAIN slide's own words already have the shape of, the best
    first, each layout once. The lines' shape is read first (it needs no language); the sign words are English only"""
    S = SIGNS if course_lang(script) == "en" else {}
    lines = lines_of(s.get("text"))
    low = [bare(x).lower() for x in lines]
    text = " ".join([str(s.get("title") or "").lower()] + low)
    kind = picture_of(s)["kind"]
    pic = kind not in ("", "none")
    blocks = lambda rs: json.dumps([list(r) for r in rs])
    out = []
    add = lambda t, key, kw: out.append((t, key, kw)) if t not in [x[0] for x in out] else None
    if sign_in(S.get("scenario", ()), text):
        add("case", "fit_scenario", {})
    for i, x in enumerate(low, 1):
        if x.endswith("?") or any(x.startswith(w + ":") for w in S.get("predict", ())):
            add("case", "fit_question", {"n": i})
            break
    if sign_in(S.get("belief", ()), text):
        add("case", "fit_belief", {})
    for i, x in enumerate(low, 1):
        if CALC_LINE.search(x):
            add("case", "fit_calc", {"n": i})
            break
    steps = sum(1 for x in lines if STEP_LINE.match(x))
    seq = sum(1 for x in low if any(re.match(r"%s\b" % re.escape(w), x) for w in S.get("sequence", ())))
    if len(lines) >= 3 and (steps >= 2 or seq >= max(3, len(lines) - 1)):
        add("steps", "fit_steps", {"k": max(steps, seq), "n": len(lines)})
    groups = headed_groups(lines)
    if pic and len(groups) == 2:
        add("compare", "fit_two_groups", {"a": groups[0][0], "b": groups[1][0]})
    a, b_ = label_run(lines, LABEL_WORDS)
    k = b_ - a + 1 if a else 0
    if kind in ("photo", "3d") and k >= 3:
        add("pins", "fit_name_parts", {"a": a, "b": b_})
    if pic and k >= 3:
        add("table", "fit_table", {"a": a, "b": b_, "k": k})
    if pic and k == 2 and len(lines) <= 4:
        add("compare", "fit_two_labels", {"a": a, "b": b_})
    if 3 <= len(lines) <= 8 and all(re.search(r"\d", x) and wc(x) <= 14 for x in lines):
        add("table", "fit_numbers", {})
    if pic and (sign_in(S.get("compare", ()), text) or (s.get("visual_kind") or "") == "comparison"):
        add("compare", "fit_compare", {})
    if pic and sign_in(S.get("states", ()), text):
        add("compare", "fit_states", {})
    return out


def layout_fit(script, s):
    """(layout, label key, its values) - the layout a PLAIN slide's own words fit best, or None"""
    fits = layout_fits(script, s)
    return fits[0] if fits else None


def promoted_fit(script, s, over=""):
    """the fit to suggest: the best one - or, when one layout is on too many slides (over), the best other one"""
    fits = layout_fits(script, s)
    return next((f for f in fits if f[0] != over), None) if over else (fits[0] if fits else None)


def layout_problems(s):
    """what is wrong with a slide's named layout and its settings: [(key, values)]"""
    name = s.get("layout")
    if s.get("kind") != "slide" or not name:
        return []
    if name not in LAYOUTS:
        return [("t_layout_unknown", {"layout": name, "known": ", ".join(LAYOUTS)})]
    out = []
    for k, ok in SETTINGS.items():
        v = s.get(k)
        if v in (None, ""):
            continue
        if k not in LAYOUTS[name].get("settings", ()) or v not in ok:
            out.append(("t_layout_setting", {"layout": name, "setting": k, "value": v,
                                             "allowed": ", ".join("%s: %s" % (x, " | ".join(SETTINGS[x]))
                                                                  for x in LAYOUTS[name].get("settings", ()))}))
    return out


def layout_findings(script, build=None):
    """a named layout the compiler refuses (t_layout_unknown, t_layout_setting), and a suggestion on every plain slide whose
    words fit a layout (t_fits_layout). How many slides of one layout a module may have is mix_findings' t_shape_cap"""
    teach = [s for s in script.get("screens", []) if s.get("kind") == "slide" and not s.get("recap")]
    found = []
    for s in script.get("screens", []):
        for key, kw in layout_problems(s):
            found.append(finding(script, s["id"], "layout", RULED, key, **kw))
    cap = slide_mix.mix(planned_mix(script, build))["cap"]
    for s in teach:
        if not plain_slide(s, ((build or {}).get("screens") or {}).get(s.get("id")) or {}):
            continue
        fit = promoted_fit(script, s, cap[0] if cap else "")
        if fit:
            found.append(finding(script, s["id"], "text", RULED, "t_fits_layout", layout=fit[0],
                                 how=T(script, fit[1], **fit[2])))
    return found


# ------------------------------------------------------------------ what the eye sees of the module
# Every slide looking the same is the course office's first complaint. A slide's look is its layout: the one the writer
# named, else the one its fields and words make it. The numbers: knowledge/theory-rules.json "variety".
def planned_class(s, b=None):
    """the layout a slide will be built in: the writer's, else the one its fields, words and picture make it ("text" for a
    slide with no picture, which no layout is)"""
    b = b or {}
    if s.get("layout") in LAYOUTS:
        return s["layout"]
    pic = picture_of(s)["kind"] not in ("", "none") or bool(b.get("figure"))
    if s.get("recap"):
        return "recap"
    if s.get("kind") != "slide":
        return "task"
    own = shape_of(s)
    if own and not own.startswith("drill") and own != "points":
        return "case"
    lines = lines_of(s.get("text"))
    if table_rows(lines):
        return "table"
    if not pic:
        return "text"
    if own == "points" or numbered_steps(lines):
        return "steps"
    kind = picture_of(s)["kind"]
    if kind in ("figure", "3d") or b.get("composition") == "stage":
        return "figure-stage"
    if b.get("spots"):
        return "pins"
    return "photo-full" if wc(s.get("text") or "") <= LAYOUTS["photo-full"]["words"] else "steps"


def planned_mix(script, build=None):
    """the module's classroom screens in order, as slide_mix.mix reads them: each teaching slide's shape class and kind"""
    sheet = (build or {}).get("screens") or {}
    seq = []
    for s in script.get("screens", []):
        if s.get("kind") not in INSTRUCTOR:
            continue
        b = sheet.get(s.get("id")) or {}
        cls = planned_class(s, b)
        teach = slide_mix.built_teaching(s.get("kind"), b) and cls not in ("task", "recap")
        cls = cls if teach else ""
        vis = b.get("visual_kind") or parse_kind(s.get("visual_kind") or "") or picture_of(s)["kind"]
        seq.append({"id": s.get("id"), "teach": teach, "cls": cls,
                    "kind": slide_mix.visual_kind(vis, cls, b.get("figure") or "") if teach else "",
                    "pic": picture_of(s)["kind"] not in ("", "none") or bool(b.get("figure"))})
    return seq


def mix_verdicts(script, got, at, fit_of=None):
    """the findings of the mix rules (knowledge/rules.json t_shape_cap, t_shape_neighbours, t_visual_mix,
    t_visual_neighbours, t_text_only_share, t_text_only_pair) from slide_mix.mix's result - worded and levelled the same
    for the planned module (mix_findings) and the built deck (check_slide_mix.py). at(id): how a slide is named; fit_of(id,
    class): the template a slide in the class used too much fits, or None. A writer's "shape_why" / "visuals_why" no longer
    clears a rule: it puts the finding on the expert's sign-off list"""
    found = []
    listed = lambda xs, most=6: ", ".join(xs[:most]) + (" " + T(script, "t_and_more", k=len(xs) - most) if len(xs) > most else "")
    module = lambda key, **kw: found.append(expert_finding(script, None, "", key, rules.escape_text(script, key), **kw))
    if got["cap"]:
        cls, ids, share = got["cap"]
        fits = [T(script, "t_shape_fit", where=at(sid), template=t) for sid, t in ((x, (fit_of or (lambda *a: None))(x, cls))
                                                                                  for x in ids) if t]
        module("t_shape_cap", k=len(ids), n=got["n"], cls=cls, pct=round(100 * share),
               max=round(100 * rules.limit("t_shape_cap", "max_share")), where=", ".join(at(x) for x in ids),
               how=T(script, "t_shape_fits", fits="; ".join(fits)) if fits else T(script, "t_shape_other"))
    if got["neighbours"]:
        module("t_shape_neighbours", pairs=listed(["%s + %s (%s)" % (at(a), at(b), c) for a, b, c in got["neighbours"]]))
    if got["kinds"]:
        module("t_visual_mix", n=got["n"], k=len(got["kinds"]), kinds=", ".join(got["kinds"]), min=rules.limit("t_visual_mix", "min"))
    if got["kind_pairs"]:
        module("t_visual_neighbours", pairs=listed(["%s + %s (%s, %s)" % (at(a), at(b), k, c) for a, b, k, c in got["kind_pairs"]]))
    if got["text_only"]:
        ids, share = got["text_only"]
        module("t_text_only_share", k=len(ids), n=got["n"], pct=round(100 * share),
               max=round(100 * rules.limit("t_text_only_share", "max_share")), where=listed([at(x) for x in ids]))
    if got["text_pairs"]:
        module("t_text_only_pair", pairs=listed(["%s + %s" % (at(a), at(b)) for a, b in got["text_pairs"]]))
    return found


@gated
def mix_findings(script, build=None):
    """the module's shapes and kinds of visual, the one measure slide_mix.mix and its words mix_verdicts (the deck check
    says the same of the built deck); a slide whose words point at a picture has one; an opening slide and a drill before
    the module check where the script has the words for them (suggestions)"""
    seq = planned_mix(script, build)
    sheet = (build or {}).get("screens") or {}
    by = {s.get("id"): s for s in script.get("screens", [])}
    at = lambda sid: place(script, sid)

    def fit_of(sid, cls):
        s = by.get(sid)
        fit = promoted_fit(script, s, cls) if s and plain_slide(s, sheet.get(sid) or {}) else None
        return fit[0] if fit else None
    found = mix_verdicts(script, slide_mix.mix(seq), at, fit_of)
    for s in script.get("screens", []):
        if not slide_mix.built_teaching(s.get("kind"), sheet.get(s.get("id"))) and s.get("kind") != "activity":
            continue
        said = slide_mix.refers_to_picture(s.get("title"), s.get("text"), as_text(s.get("ask")))
        if said and picture_of(s)["kind"] in ("", "none") and not (sheet.get(s.get("id")) or {}).get("figure"):
            found.append(finding(script, s["id"], "text", RULED, "t_refers_to_picture", said=said))
    teach = [x for x in seq if x["teach"]]
    first = by.get(teach[0]["id"]) if teach else None
    if first is not None and seq and seq[0]["id"] == first.get("id"):
        b = sheet.get(first.get("id")) or {}
        opening = (b.get("layout") or first.get("layout")) in ("section", "photo-full") or b.get("composition") == "opener"
        if not opening and str(first.get("title") or "").strip():
            found.append(finding(script, first["id"], "", RULED, "t_opening"))
    screens = script.get("screens", [])
    recap = next((s for s in screens if s.get("kind") == "slide" and s.get("recap")), None)
    if any(s.get("kind") == "module-check" for s in screens) and not any(s.get("drill") for s in screens) \
            and recap is not None and len(lines_of(recap.get("asks"))) >= 3:
        found.append(finding(script, None, "", RULED, "t_drill", n=len(lines_of(recap.get("asks"))), recap=at(recap["id"])))
    return found


def empty_findings(script, build=None, mdir=None):
    """a words-only teaching slide that leaves its screen half empty even at the largest type (overfull, gate 9) - unless
    its build-sheet entry gives the picture, or says why it stays words only ("text_only_why", shown to the reviewer; every
    words-only slide still counts in the module's text-only share, t_text_only_share). And a slide with its picture beside
    its words whose words column is mostly empty (side_column): the photo half fills nothing of the words half, and no
    reason keeps it so. mdir: the module's folder, where the build sheet's photographs are (their shape sets the share)"""
    sheet = (build or {}).get("screens") or {}
    found = []
    for s in script.get("screens", []):
        b = sheet.get(s.get("id")) or {}
        col = side_column(s, b, mdir) if s.get("kind") == "slide" else None
        if col and col["verdict"] == "empty":
            size = next(x for x in fill_estimate.COLUMN_SIZES if col["fill"][x] < fill_estimate.COLUMN)
            found.append(finding(script, s["id"], "text", RULED, "t_empty", pct=round(100 * col["fill"][size]),
                                 size=size.replace("x", " x ")))
            found[-1]["detail"] = T(script, "t_empty_column", empty=round(100 * (1 - col["fill"][size])),
                                    pct=round(100 * col["fill"][size]), min=round(100 * fill_estimate.COLUMN),
                                    size=size.replace("x", " x "))
        if s.get("kind") != "slide" or text_only_why(s, b):
            continue
        for _part, fill, verdict, size in overfull(s, b):
            if verdict == "empty":
                found.append(finding(script, s["id"], "visual_kind", RULED, "t_empty", pct=round(100 * fill),
                                     size=size.replace("x", " x ")))
    return found


def slide_findings(course, script):
    """gate 9 - every slide teaches: the findings of the slides check (the module's words-only share, half-empty slides)
    with the build sheet's pictures, for check and approve; the review page shows them with the pictures check"""
    return [f for f in build_findings(course, script) if rules.gate(f["rule"]) == 9]


@gated
def build_findings(course, script):
    """what the module's build sheet does to the planned pictures, shown with the script's own findings on the review page:
    a 3D slide built as a 2D figure, and (L60) a module built with no 3D scene at all - its best candidate named, until the
    operator declines it ("declined_3d" at the top of the build sheet). Notes - the build sheet is no part of the approved
    words, and L60 is a strong recommendation, never a block."""
    m = mid(script.get("module"))
    build = None
    if course:
        try:
            bp = os.path.join(paths(course, script.get("module"))["dir"], m + ".build.json")
            build = load(bp) if os.path.isfile(bp) else None
        except (OSError, ValueError):
            build = None
    mdir = os.path.join(course, workspace.MODULES, "module%02d" % int(script["module"])) \
        if course and str(script.get("module")).isdigit() else None
    paged = layout_findings(script, build) + mix_findings(script, build) + empty_findings(script, build, mdir)
    if not build or not course:
        return paged
    figdir, found, scene = workspace.claude_path(course, "figures", m), list(paged), False
    for s in script.get("screens", []):
        b = (build.get("screens") or {}).get(s.get("id")) or {}
        rel, body = (b.get("figure") or "").replace("\\", "/"), None
        if rel.lower().endswith((".html", ".htm")) and os.path.isfile(os.path.join(figdir, rel)):
            body = io.open(os.path.join(figdir, rel), encoding="utf-8").read()
        scene = scene or rel.lower().endswith(".kit3d.json") or (rel.lower().endswith((".html", ".htm")) and scene_in(body))
        flat = flat_3d(s, b, body)
        if flat:
            found.append(finding(script, s["id"], "visual_kind", RULED, "v_3d_flat_figure", fig=flat))
        # 2.116.0 - every figure has a teaching reason: its why must be declared and its steps must serve it (figure_why.py)
        kind = ("kit3d" if rel.lower().endswith(".kit3d.json") else "kit2d" if rel.lower().endswith(".kit2d.json")
                else "kit" if rel.lower().endswith(".kit.json") else "")
        if b.get("custom_figure"):
            kind, rel = "custom", str(b["custom_figure"]).replace("\\", "/")
        if kind:
            spec, p_ = None, os.path.join(figdir, rel)
            if kind != "custom" and os.path.isfile(p_):
                try:
                    spec = load(p_)
                except (OSError, ValueError):
                    spec = None
            elif kind == "custom" and os.path.isfile(p_):
                import figure_why
                b = dict(b, _steps=figure_why.custom_steps(io.open(p_, encoding="utf-8").read()))
            if kind == "custom" or spec is not None:
                for why in why_problems(kind, spec, b, s):
                    found.append(finding(script, s["id"], "visual", RULED, "v_why", detail=why))
    return found


@gated
def media_findings(script):
    """media_check's findings, the task rules counted per group (by_group)"""
    return by_group(script, media_check(script), media_check)


def media_check(script):
    """L37, L38 - every slide leaves room for a named visual, a module moves where it can, and the tasks are
    varied and hands-on. Floors: knowledge/media-and-tasks.json."""
    F = MEDIA["floors"]
    found = []
    lang = script.get("operator_language", "en")

    def add(sid, field, level, key, **kw):
        found.append(finding(script, sid, field, level, key, **kw))

    slides = [s for s in script.get("screens", []) if s.get("kind") == "slide"]
    kinds = []
    for s in slides:
        k = parse_kind(s.get("visual_kind", ""))
        if k == "none" or not (k or "").strip():
            continue                         # the module's share of slides with no picture is t_text_only_share's
        if k not in VISUAL_KINDS:
            add(s["id"], "visual_kind", RULED, "v_no_kind")
        elif not (s.get("visual") or "").strip():
            add(s["id"], "visual", RULED, "v_no_what", kind=kind_label(k, lang))
        if k in VISUAL_KINDS:
            kinds.append(k)
            # 2.116.0: a why the script declares must be one of the seven (v_why). 2.125.1: a scenario slide's "why" is
            # the reasons of its "choices" (one line each, scenario template), not the figure's teaching reason - skip it
            if str(s.get("why") or "").strip() and not s.get("choices"):
                import figure_why
                if s["why"] not in figure_why.WHYS or (s["why"] == "spatial" and flat_word(s)):
                    add(s["id"], "visual", RULED, "v_why", detail=(
                        "\"why\": %r is not one of %s" % (s["why"], ", ".join(figure_why.WHYS)) if s["why"] not in figure_why.WHYS
                        else "\"spatial\" on a slide whose visual is a flat idea (\"%s\")" % flat_word(s)))
            if MEDIA["visual_kinds"][k]["made_by"] == "nano_banana":
                add(s["id"], "visual_kind", RULED, "v_generated", kind=kind_label(k, lang))
    final = str(script.get("module")).lower() == "final"
    if not final and slides:
        # the kinds of visual are counted once, by t_visual_mix (mix_findings); motion is asked slide by slide (v_why)
        # L52 (owner, 2026-10-15): as many real photographs as possible - the recap aside (L51), a suggestion.
        # A script from before the recap (no slide marked "recap") still sets its last slide aside.
        teach = [s for s in slides if not s.get("recap")]
        if len(teach) == len(slides) and len(slides) > 1:
            teach = slides[:-1]
        real = [s for s in teach if parse_kind(s.get("visual_kind", "")) in F["real_photo_kinds"]
                or any(w in (s.get("visual") or "").lower() for w in F["real_photo_words"])]
        if teach and len(real) < rules.limit("v_few_photos", "min_share") * len(teach):
            add(None, "visual_kind", RULED, "v_few_photos", n=len(real), tot=len(teach))
        # 2.116.0: the L67 3D share (60-80 %) is gone (operator, 2026-11-09) - 3D only where its "why" is spatial (v_why below)
        TD = MEDIA["three_d"]
        is3d = lambda s: MEDIA["visual_kinds"].get(parse_kind(s.get("visual_kind", "")), {}).get("family") in TD["families"]
        three = [s for s in slides if is3d(s)]
        teach = [s for s in slides if not s.get("recap")]       # the recap closes the module; it teaches nothing new (L51)
        for s in three:
            said = " %s %s " % (s.get("visual", ""), s.get("title", ""))
            word = next((x for x in TD["flat_words"] if re.search(r"(?i)\b%s\b" % re.escape(x), said)), None)
            if word:                                            # 2.116.0: a FAIL - a 3D model of a flat idea teaches nothing
                add(s["id"], "visual", RULED, "v_3d_flat", word=word)
        # 2.49.0 (operator, 2026-10-16): 3D and AI pictures proposed unasked, slide by slide - kept or struck
        declined = script.get("declined") or {}
        for sid, words, rule in propose_3d(teach, three, set(declined.get("3d") or {}) | set(photo_wanted(script))):
            add(sid, "visual_kind", RULED, rule, words=", ".join(words))
        for sid, words, rule in propose_ai(teach, kinds, declined.get("ai") or {}):
            add(sid, "visual_kind", RULED, rule, words=", ".join(words))

    return (found + task_verdicts(script, task_mix(plan_of(script)[1], final)) + recap_findings(script) + picture_findings(script)
            + photo_task_findings(script))


@gated
def photo_task_findings(script):
    """t_task_photo, v_room_bare - a tablet set whose questions name things a camera can show asks at least one of them on
    a real photograph (tap the place, label the photo, read the instrument, spot the hazard), and a room activity about
    such things shows them on its screen. Only in a module whose slides show real photographs: its subject is one a camera
    shows, and those photographs are there to reuse (an office course's words "button" or "panel" are a screen's). The
    task pages and the picture-needs list already take a photograph on a question; the writer plans it: "visual_kind":
    "photo", or "photo_to_take" when Novikontas must take it."""
    F = MEDIA["floors"]

    def things(text):
        return [w for w in F["photo_things"] if re.search(r"(?i)\b%ss?\b" % re.escape(w), text or "")]

    def real(s):
        return any(parse_kind(k) in F["real_photo_kinds"] for k in re.split(r"\s*\+\s*", str(s.get("visual_kind") or "")))

    found = []
    if not any(real(s) for s in script.get("screens", []) if s.get("kind") == "slide"):
        return found
    for st in plan_of(script)[1]:
        qs = st["questions"]
        if st["kind"] not in ("self-check", "module-check") or not qs:
            continue
        named = things(" ".join("%s %s" % (q.get("question") or "", q.get("answer") or "") for q in qs))
        if named and not any(real(q) for q in qs):
            found.append(finding(script, st["opened_by"] or qs[0]["id"], "visual_kind", RULED, "t_task_photo",
                                 set=set_name(script, st), things=", ".join(named[:4])))
    for s in script.get("screens", []):
        if s.get("kind") != "activity" or parse_kind(s.get("visual_kind", "")) not in ("", "none"):
            continue
        named = things("%s %s" % (s.get("title") or "", s.get("text") or ""))
        if named:
            found.append(finding(script, s["id"], "visual_kind", RULED, "v_room_bare", things=", ".join(named[:4])))
    return found


def programme_minutes(course, module):
    """(theory, practical) minutes of the module from programme.json - its topic's hours times academic_hour_min - or None
    where the programme has no hours for it"""
    path = workspace.claude_path(course, "programme.json") if course else ""
    if not path or not os.path.isfile(path):
        return None
    prog = load(path)
    hour = (prog or {}).get("academic_hour_min")
    topic = ((prog or {}).get("topics") or {}).get(str(ilo_map.mkey(module)))
    if not hour or not isinstance(topic, dict):
        return None
    h = lambda k: float(topic.get(k) or 0)
    return int(round(h("theory") * hour)), int(round(h("practical") * hour))


@gated
def hours_findings(course, script):
    """the programme's split holds: the module's practical minutes (its activity screens) are the programme's practical
    time, its theory minutes (slides and task slides, active slides among them) the theory time. More hands-on work goes
    in the theory time as an active slide, a demonstration or a worked example."""
    mm = programme_minutes(course, script.get("module"))
    if not mm:
        return []
    want = mm[1]
    sc = [s for s in script.get("screens", []) if s.get("kind") in INSTRUCTOR]
    acts = [s for s in sc if s.get("kind") == "activity"]
    got = sum(minutes(s) for s in acts)
    if abs(got - want) <= 0.5:
        return []
    kw = {"got": "%g" % got, "want": "%g" % want, "theory": "%g" % mm[0], "diff": "%g" % abs(got - want),
          "ids": ", ".join("%s (%g min)" % (place(script, s["id"]), minutes(s)) for s in acts) or "none"}
    return [finding(script, None, "minutes", RULED, "t_practical_over" if got > want else "t_practical_short", **kw)]


@gated
def active_findings(script):
    """t_active_share - trainees do something for at least two-thirds of the module's minutes (the gold standard's one
    measured threshold, g_active_share); the writer's "active_why" goes on the expert's list, it does not clear it"""
    sp = split_of(script)
    lo = rules.limit("g_active_share", "min")
    if not sp["total"] or str(script.get("module")).lower() == "final" or not rules.below(sp["share"], lo):
        return []
    return [expert_finding(script, None, "minutes", "t_active_share", rules.escape_text(script, "t_active_share"),
                           ap="%.0f" % (100 * sp["share"]), lo="%.0f" % (100 * lo))]


# ------------------------------------------------------------------ what the trainee does: the module's task mix
def task_mix(sets, final=False):
    """the one measure of the module's task variety (knowledge/rules.json, family "variety"), for the script check and the
    built task pages alike (check_slide_mix.py reads the built ones into the same sets). sets: plan_of's sets in order,
    each {"id", "kind", "questions": [{"id", "mechanic" ...}], "opened_by"}. -> {"few": [(set, ways, lo)], "choice_share":
    share when over, "hands_on": count, "runs": [(question, n, mechanic)], "ways": (n, lo) when too few, "n": questions}"""
    qs = [q for st in sets if st["kind"] != "final" for q in st["questions"]]
    out = {"few": [], "choice_share": None, "hands_on": None, "runs": [], "ways": None, "n": len(qs)}
    if final:
        return out
    for st in sets:
        if st["kind"] == "final":
            continue
        ms = {mech(q) for q in st["questions"]}
        lo = rules.limit("m_mix", "self_check" if st["kind"] == "self-check" else "module_check")
        if len(st["questions"]) >= lo and len(ms) < lo:
            out["few"].append((st, len(ms), lo))
    if not qs:
        return out
    share = sum(1 for q in qs if mech(q) == "single_choice") / float(len(qs))
    if share > rules.limit("m_too_much_choice", "max_share"):
        out["choice_share"] = share
    out["hands_on"] = sum(1 for q in qs if MEDIA["mechanics"].get(mech(q), {}).get("hands_on"))
    run, most = 1, rules.limit("m_same_in_a_row", "max")
    for a, b in zip(qs, qs[1:]):
        run = run + 1 if mech(a) == mech(b) else 1
        if run == most + 1:
            out["runs"].append((b, run, mech(b)))
    ways, W = len({mech(q) for q in qs}), rules.limit("m_module_mechanics", "min")
    if len(qs) >= rules.limit("m_module_mechanics", "from_questions") and ways < W:
        out["ways"] = (ways, W)
    return out


def task_verdicts(script, got):
    """the findings of the module's task mix (task_mix), worded and levelled the same for the script and the built pages"""
    lang = script.get("operator_language", "en")
    found = [finding(script, st["opened_by"], "", RULED, "m_mix", set=set_name(script, st), n=n, lo=lo) for st, n, lo in got["few"]]
    if got["choice_share"] is not None:
        found.append(finding(script, None, "", RULED, "m_too_much_choice", pct="%.0f" % (100 * got["choice_share"]),
                             max="%.0f" % (100 * rules.limit("m_too_much_choice", "max_share"))))
    if got["hands_on"] is not None and got["hands_on"] < RULES["variety"]["hands_on_min_per_module"]:
        found.append(finding(script, None, "", RULED, "m_no_hands_on"))
    for q, n, m in got["runs"]:
        found.append(finding(script, q.get("id"), "", RULED, "m_same_in_a_row", n=n, how=mech_label(m, lang)))
    if got["ways"]:
        found.append(finding(script, None, "", RULED, "m_module_mechanics", n=got["ways"][0], lo=got["ways"][1], q=got["n"]))
    return found


@gated
def sim_findings(course, script, build=None):
    """a course with a simulator (coverage sim_coverage.needed, L66): a module with practical activities runs at least one
    of them on the simulator (t_no_sim_task) - read as the printed exercises read it (additional_materials.classify)"""
    if not course or str(script.get("module")).lower() == "final":
        return []
    acts = [s for s in script.get("screens", []) if s.get("kind") == "activity"]
    if not acts:
        return []
    try:
        sys.path.insert(0, os.path.join(SKILL, "coverage", "scripts"))
        import sim_coverage
        need = sim_coverage.needed(course)
    except Exception:                       # a course the coverage step cannot read: no simulator known
        return []
    if not need.get("needed"):
        return []
    sys.path.insert(0, os.path.join(SKILL, "compile", "scripts"))
    import additional_materials as am      # here, not at the top: it imports the compiler, which imports this file
    over = (build or {}).get("paper_tasks") or {}
    on_sim = [s for s in acts if am.classify(" ".join(str(s.get(f) or "") for f in ("title", "text")),
                                             over.get("%s.%s" % (mid(script.get("module")), s["id"].upper()))) == "simulator"]
    if on_sim:
        return []
    return [finding(script, None, "", RULED, "t_no_sim_task", n=len(acts), sims=", ".join(need.get("codes") or []) or "-")]


# 2.73.0 - every slide's picture SLOT is fixed in the script: its kind (photo, figure, 3d, none), its shape and what it must
# show. The layout template follows from the kind before anything is built, so the build's first step needs no agent: a photo
# slot gets a placeholder of its shape, a figure slot its starter kit spec, a 3D slot its kit3d starter (compile --init-build)
PICTURE_KINDS = ("photo", "figure", "3d", "none")
SLOT_KIND = {"model_3d": "3d", "model_3d_scan": "3d", "model_3d_licensed": "3d", "none": "none",
             "schematic": "figure", "cutaway": "figure", "chart": "figure", "comparison": "figure", "step_animation": "figure",
             "flow_animation": "figure", "process_animation": "figure", "interactive_diagram": "figure"}
DEFAULT_ASPECT = {"photo": "4:3", "figure": "4:3", "3d": "16:9"}
ASPECT = re.compile(r"^\s*(\d+(?:\.\d+)?)\s*:\s*(\d+(?:\.\d+)?)\s*$")
LINE_WORDS = rules.limit("b_line", "most")


def slot_kind(visual_kind):
    """the picture slot a planned visual kind needs: a real picture (photo, document drawing, film still, generated) is a photo"""
    k = parse_kind(visual_kind or "")
    return SLOT_KIND.get(k, "photo") if (k or "").strip() else "none"


def on_picture(s):
    """a slide that is not the recap, or a question answered on a picture"""
    if s.get("kind") in ("slide", "activity"):
        return not s.get("recap") and s.get("kind") == "slide"
    return s.get("kind") in TASKS and "visual" in USES.get(mech(s), set())


def picture_of(s):
    """{"kind", "aspect", "shows", "declared"} - the screen's "picture", or (a script from before 2.73.0) its visual_kind and
    visual read as one"""
    p = s.get("picture") if isinstance(s.get("picture"), dict) else {}
    kind = str(p.get("kind") or "").strip().lower() or slot_kind(s.get("visual_kind"))
    if kind == "none" and s.get("kind") in TASKS and on_picture(s):
        kind = "figure"
    items = [str(x).strip() for x in (p.get("items") or []) if str(x).strip()] if isinstance(p.get("items"), list) else []
    return {"kind": kind, "aspect": str(p.get("aspect") or DEFAULT_ASPECT.get(kind) or ""),
            "shows": str(p.get("shows") or s.get("visual") or "").strip(), "declared": bool(p), "items": items}


SIDE_BY_SIDE = re.compile(r"(?i:\bside by side\b|\bin a row\b)|\b[A-F] ?(?:to|-) ?[B-F]\b")
COUNTED = re.compile(r"\b(?:two|three|four|five|six|seven|eight|[2-8])\s+(?:[\w-]+\s+){0,3}?(?:ships|carriers|tankers|vessels)\b",
                     re.I)


def many_things(shows):
    """the things one photograph is asked to show at once, when they are several of one sort ("LPG carrier, ethylene carrier,
    Moss LNG carrier and small chemical carrier side by side", "six gas carriers A-F") - [] when it is one thing. One
    picture asked for four kinds of ship came back as one ship four times (GAS BASIC M01 s02): each is its own picture"""
    text = re.sub(r"\([^)]*\)", "", shows or "")
    parts = [x.strip(" .") for x in re.split(r",|;|\band\b|\bvs\.?|\bversus\b", SIDE_BY_SIDE.sub("", text)) if x.strip(" .")]
    heads = [re.split(r"\s+(?:with|of|in|on|at|for|from|carrying)\s+", x, 1)[0].split()[-1].lower().rstrip("s") for x in parts if x.split()]
    if len(parts) >= 2 and SIDE_BY_SIDE.search(text):
        return parts
    if len(parts) >= 3 and max(heads.count(h) for h in heads) >= 3:      # three or more of one sort: carrier, carrier, carrier
        return parts
    m = COUNTED.search(text)
    return [m.group(0)] if m else []


def aspect_of(text):
    """"16:9" -> 1.778; None when it is not a ratio"""
    m = ASPECT.match(str(text or ""))
    return float(m.group(1)) / float(m.group(2)) if m and float(m.group(2)) else None


@gated
def picture_findings(script):
    """2.73.0 - the picture slot of every slide and every question answered on a picture, and the words its layout holds.
    MUST: a slot that names no known kind, a kind that is not what visual_kind says, a photo or figure with no shape, a picture
    that does not say what it shows, and a line longer than a column holds (theory-rules.json slide.line_max_words) - the
    compiler never cuts a line. NOTE: no "picture" written (an older
    script - the slot is read from visual_kind)."""
    found = []
    lang = script.get("operator_language", "en")

    def add(sid, field, level, key, **kw):
        found.append({"where": place(script, sid), "screen": sid, "field": field, "level": level, "rule": key,
                      "detail": T(script, key, **kw), "fix": ""})

    for s in script.get("screens", []):
        if not on_picture(s):
            continue
        p = picture_of(s)
        vk = parse_kind(s.get("visual_kind", ""))
        if not p["declared"]:
            if s.get("kind") == "slide":
                add(s["id"], "picture", NOTE, "p_missing", kind=p["kind"])
        elif p["kind"] not in PICTURE_KINDS:
            add(s["id"], "picture", FAIL, "p_kind", kind=p["kind"])
        else:
            if vk in VISUAL_KINDS and slot_kind(vk) != p["kind"] and not (s.get("kind") in TASKS and p["kind"] in ("photo", "figure")):
                add(s["id"], "picture", FAIL, "p_kind_differs", kind=p["kind"], vk=kind_label(vk, lang), want=slot_kind(vk))
            if p["kind"] in ("photo", "figure") and not aspect_of(p["aspect"]):
                add(s["id"], "picture", FAIL, "p_aspect", aspect=p["aspect"] or "-")
            if p["kind"] != "none" and not p["shows"]:
                add(s["id"], "picture", FAIL, "p_shows")
            # one picture, one thing: several of a sort are each their own picture, shown as tiles
            if p["items"]:
                seen = [x.lower() for x in p["items"]]
                if len(p["items"]) < 2 or len(p["items"]) > 6 or len(set(seen)) < len(seen):
                    add(s["id"], "picture", FAIL, "p_items", n=len(p["items"]))
            elif p["kind"] == "photo" and many_things(p["shows"]):
                add(s["id"], "picture", FAIL, "p_many", n=len(many_things(p["shows"])), things="; ".join(many_things(p["shows"])))
        if s.get("kind") == "slide" and p["kind"] != "none":
            lines = lines_of(s.get("text"))
            for i, x in enumerate(lines, 1):
                if wc(x) > LINE_WORDS:
                    add(s["id"], "text", FAIL, "b_line", n=i, words=wc(x), most=LINE_WORDS)
    return found


# 2.73.0 - the course's own ship: STANDARDS.md's "Ship profile" names what the exercise ship has and has not; a script naming a
# space or a machine the ship does not have is said at render (chem advanced, 2026-10-27: four scripts written in parallel set
# scenes in a cargo "pump room" on a ship with deepwell pumps and no pump room)
SHIP_HEAD = re.compile(r"^#{1,6}[^\n]*\bship profile\b[^\n]*$", re.I | re.M)
NOT_ON_BOARD = re.compile(r"^(?:not on board|does not have|has no|no)\b", re.I)


def ship_profile(course):
    """{"rows": [(key, value)], "absent": [terms]} from the "Ship profile" section of working_claude\\STANDARDS.md - or None"""
    try:
        text = io.open(workspace.claude_path(course, "STANDARDS.md"), encoding="utf-8").read()
    except (OSError, ValueError, TypeError):
        return None
    m = SHIP_HEAD.search(text)
    if not m:
        return None
    body = re.split(r"^#{1,6}\s", text[m.end():], 1, flags=re.M)[0]
    rows, absent = [], []
    for line in body.splitlines():
        mm = re.match(r"^\s*[-*|]\s*\**([^:*|]+?)\**\s*[:|]\s*(.+?)\s*\|?\s*$", line)
        if not mm:
            continue
        key, value = mm.group(1).strip(), mm.group(2).strip()
        rows.append((key, value))
        if NOT_ON_BOARD.match(key):
            absent += [t.strip().strip(".") for t in re.split(r"[,;]", value) if t.strip().strip(".")]
    return {"rows": rows, "absent": absent} if rows else None


@gated
def ship_findings(course, script):
    """NOTE (never a stop - a slide may contrast another ship): a screen that names what the course's ship does not have"""
    prof = ship_profile(course) if course else None
    if not prof or not prof["absent"]:
        return []
    have = "; ".join("%s: %s" % kv for kv in prof["rows"] if not NOT_ON_BOARD.match(kv[0]))
    found = []
    for s in script.get("screens", []):
        said = " ".join(as_text(s.get(f)) for f in ("title", "text", "notes", "visual", "question", "options", "answer", "feedback"))
        for t in prof["absent"]:
            if re.search(r"(?i)(?<![\w-])%ss?(?![\w-])" % re.escape(t), said):
                found.append({"where": place(script, s["id"]), "screen": s["id"], "field": "", "level": NOTE, "rule": "sp_absent",
                              "detail": T(script, "sp_absent", term=t, ship=have or "-"), "fix": ""})
    return found


# ------------------------------------------------------------------ a retrofit keeps the old course
# a course rebuilt from an old one: the new module follows the old course's order, keeps every slide that taught
# something, carries at least as much theory and every fact of it - the old order was good and only its Bloom level needed lifting
OLD_REF = re.compile(r"([^;]+?\.pptx)\s*,?\s*slides?\s+([0-9][0-9\s,\-\u2013]*(?:\s*and\s*[0-9]+)*)", re.I)
OLD_RULES = {"back": 2, "content_words": 20, "thin_fail": 0.6, "thin_note": 0.8, "new_share": 0.3, "min_old_words": 200}


def old_refs(text):
    """{deck file name (lower case): [slide numbers]} from a "from_old" line: "1. Liquefied Gas tankers.pptx, slides 16-18
    and 20 - ..." (several decks split by ";")"""
    out = {}
    for deck, nums in OLD_REF.findall(text or ""):
        got = []
        for a, b in re.findall(r"(\d+)(?:\s*[-\u2013]\s*(\d+))?", nums):
            lo, hi = int(a), int(b or a)
            got += list(range(lo, min(hi, lo + 200) + 1))
        out.setdefault(deck.strip().split("/")[-1].lower(), []).extend(got)
    return out


def slide_words(s):
    """every word a slide carries for the room - on the screen, or in the instructor's cue - never its notes"""
    return "\n".join(as_text(s.get(f)) for f in ("title", "text", "points", "ask", "reveal", "claim", "choices", "why") if s.get(f))


def key_terms(text):
    """(numbers, abbreviations, subject words) of an old slide: every number, every abbreviation (LNG, IGC, CO2) and the
    words it says twice or more"""
    nums = terms(text)[0]
    abbr = sorted(set(re.findall(r"(?<!\w)(?=\w*[A-Z]\w*[A-Z])[A-Z0-9][A-Za-z0-9]{1,9}(?!\w)", text or "")))
    seen = {}
    for w in re.findall(r"[^\W\d_]{4,}", (text or "").lower(), re.UNICODE):
        if w not in STOP:
            seen.setdefault(w[:5], [0, w])[0] += 1
    return nums, abbr, sorted(v[1] for v in seen.values() if v[0] >= 2)


def old_decks(course):
    """{deck file name (lower case): {slide number: (title, words, text)}} from working_claude/old_course_inventory.json - None
    when the course has no old course"""
    try:
        inv = json.load(io.open(workspace.claude_path(course, "old_course_inventory.json"), encoding="utf-8"))
    except (OSError, ValueError, TypeError):
        return None
    out = {}
    for sec in inv.get("sections") or []:
        for f in sec.get("files") or []:
            if f.get("slides"):
                out[str(f.get("file", "")).split("/")[-1].lower()] = {x["n"]: (x.get("title", ""), x.get("words", 0), x.get("text", ""))
                                                                     for x in f["slides"]}
    return out


@gated
def old_course_findings(course, script):
    """the old course, kept: a slide that moves earlier than the old order (MUST, unless "moved_why" says the expert agreed),
    an old slide that taught something and no module cites (MUST, unless the script's "dropped_old" says why), theory thinner
    than the old slides it replaces (MUST under 60 %, a note under 80 %), a number or key term of an old slide that the new
    slides citing it no longer carry, on screen or in the cue (MUST), and a note when many slides are new"""
    decks = old_decks(course) if course else None
    if not decks or str(script.get("module")).lower() == "final":
        return []
    R = OLD_RULES
    found = []

    def add(sid, level, key, **kw):
        found.append({"where": place(script, sid) if sid else T(script, "s_the_module"), "screen": sid or "", "field": "from_old",
                      "level": level, "rule": key, "detail": T(script, key, **kw), "fix": ""})

    slides = [x for x in script.get("screens", []) if x.get("kind") == "slide"]
    refs = {x["id"]: old_refs(as_text(x.get("from_old"))) for x in slides}
    furthest = {}
    for x in slides:
        for deck, nums in refs[x["id"]].items():
            first = min(nums)
            if first < furthest.get(deck, 0) - R["back"] and not str(x.get("moved_why") or "").strip():
                add(x["id"], FAIL, "o_moved", deck=deck, n=first, after=furthest[deck])
            furthest[deck] = max(furthest.get(deck, 0), first)
    # every module's citations count: a slide another module took is not dropped
    cited = {}
    try:
        others = [load(p) for p in sorted(glob.glob(os.path.join(os.path.dirname(paths(course, script.get("module"))["script"]), "M*.json")))
                  if re.match(r"M\w+\.json$", os.path.basename(p))]          # each module's script, not its build sheet or drafts
    except (OSError, ValueError, KeyError):
        others = []
    others = [x for x in others if str(x.get("module")) != str(script.get("module"))]   # this module as it is now, not as saved
    for sc in others + [script]:
        for y in sc.get("screens", []):
            for deck, nums in old_refs(as_text(y.get("from_old"))).items():
                cited.setdefault(deck, set()).update(nums)
        for d in sc.get("dropped_old") or []:
            if str((d or {}).get("why") or "").strip():
                for deck, nums in old_refs(as_text(d.get("from"))).items():
                    cited.setdefault(deck, set()).update(nums)
    mine = {}
    for r in refs.values():
        for deck, nums in r.items():
            mine.setdefault(deck, set()).update(nums)
    old_words = 0
    for deck, nums in mine.items():
        have = decks.get(deck)
        if not have:
            continue
        old_words += sum(have[n][1] for n in nums if n in have)
        for n in range(min(nums), max(nums) + 1):
            if n in have and have[n][1] >= R["content_words"] and n not in cited.get(deck, ()):
                add(None, FAIL, "o_dropped", deck=deck, n=n, title=have[n][0][:60], w=have[n][1])
    new_words = sum(wc(shown_text(x)) for x in slides if refs[x["id"]])
    if old_words >= R["min_old_words"]:                 # L71: the slides show at least 60 % of the old slides' words
        share = new_words / float(old_words)
        if share < R["thin_fail"]:
            add(None, FAIL, "o_thinner", new=new_words, old=old_words, pct=round(share * 100))
        elif share < R["thin_note"]:
            add(None, NOTE, "o_thinner", new=new_words, old=old_words, pct=round(share * 100))
    # compact, never cut: the form may change (points, a table, a labelled figure, numbered steps, the full words in the
    # instructor's cue), every number and key term of an old slide stays in the new slides that cite it
    for deck, nums in mine.items():
        have = decks.get(deck) or {}
        new_text = "\n".join(slide_words(x) for x in slides if deck in refs[x["id"]])
        new_n, new_w = terms(new_text)
        new_n = {y.lstrip("-") for y in new_n}
        for n in sorted(set(nums)):
            if n not in have or have[n][1] < R["content_words"] or not have[n][2]:
                continue
            old_n, abbr, subj = key_terms(have[n][2])
            lost = sorted(x for x in old_n if x.lstrip("-") not in new_n) \
                + [a for a in abbr if not re.search(r"(?<!\w)%s(?!\w)" % re.escape(a), new_text)] \
                + [w for w in subj if not any(s.startswith(w[:5]) or w[:5].startswith(s) for s in new_w)]
            if lost:
                add(None, FAIL, "o_lost", deck=deck, n=n, title=have[n][0][:60], lost=", ".join(lost[:8]) + (" ..." if len(lost) > 8 else ""))
    fresh = [x["id"] for x in slides if not refs[x["id"]]]
    if slides and len(fresh) > R["new_share"] * len(slides):
        add(None, NOTE, "o_new_share", n=len(fresh), all=len(slides), ids=", ".join(fresh[:8]))
    return found


# ------------------------------------------------------------------ every number from a source the course holds
# A value on a slide - a pressure, a temperature, a limit - is found in the course's own sources: its retrieval packs, its
# knowledge base, the old course, the programme and model course, the operator's stated facts. A number found in none of
# them was written from memory, and a ship's officer learns it as a fact (L4: no source, no claim).
MEASURE = re.compile(r"(?<![\w.])(\d{1,3}(?:[ ,]\d{3})+|\d+(?:[.,]\d+)?)\s*(?:(?:-|\u2013|to)\s*(?:\d{1,3}(?:[ ,]\d{3})+|\d+(?:[.,]\d+)?)\s*)?"
                     r"(bar|\u00b0C|\u00baC|%|m3|m\u00b3|ppm|kPa|MPa|kg|kW|tonnes|mm|mg|mbar|vol)(?![\w])", re.I)


def plain_number(n):
    """"7,500" and "7 500" are 7500; "0,5" is 0.5"""
    n = n.strip()
    if re.fullmatch(r"\d{1,3}(?:[ ,]\d{3})+", n):
        return n.replace(",", "").replace(" ", "")
    return n.replace(",", ".")


def numbers_in(text):
    """every number in a text as plain_number writes it - "7,500 m3" and "7500" are the same number"""
    return {plain_number(x) for x in re.findall(r"\d{1,3}(?:[ ,]\d{3})+(?!\d)|\d+(?:[.,]\d+)?", text or "")}


def course_sources_text(course):
    """the words of every source the course holds, but its knowledge base: retrieval packs, the old course's slides, the
    programme and the model course the factory transcribed, the feedback log's operator facts"""
    parts = []
    for p in glob.glob(workspace.claude_path(course, "retrieval", "*.md")):
        try:
            parts.append(io.open(p, encoding="utf-8").read())
        except OSError:
            pass
    for name in ("old_course_inventory.json", "programme.json", "model_course_syllabus.json", "FEEDBACK_LOG.md", "STANDARDS.md"):
        try:
            parts.append(io.open(workspace.claude_path(course, name), encoding="utf-8").read())
        except (OSError, TypeError):
            pass
    return "\n".join(parts)


def kb_numbers(course):
    """every number in the course's knowledge base (its search index's pieces) - read only when a slide's number is not in
    the smaller sources"""
    try:
        src = json.load(io.open(workspace.claude_path(course, "kb_sources.json"), encoding="utf-8"))
    except (OSError, ValueError, TypeError):
        return set()
    kbs = [x.get("knowledge_base") for x in (src if isinstance(src, list) else src.get("entries") or [src]) if isinstance(x, dict)]
    out = set()
    for kb in [k for k in kbs if k]:
        for p in glob.glob(os.path.join(kb, "search_index", "chunks.jsonl")) + glob.glob(os.path.join(kb, "*", "chunks.jsonl")):
            try:
                for line in io.open(p, encoding="utf-8"):
                    try:
                        out |= numbers_in(json.loads(line).get("text", ""))
                    except ValueError:
                        pass
            except OSError:
                pass
    return out


@gated
def fact_findings(course, script):
    """MUST: a measured value on a slide (a number with its unit) that no source of the course holds - checked only when the
    course has its sources (a knowledge base or retrieval packs); a value the operator stated is in the script's
    operator_facts"""
    if not course:
        return []
    known = course_sources_text(course) + "\n" + "\n".join(as_text(f.get("fact")) for f in script.get("operator_facts") or []) \
        + "\n" + "\n".join(as_text(f.get("value")) for f in script.get("case_data") or [] if str(f.get("what") or "").strip())
    have = numbers_in(known)
    kb = None
    found = []
    for s in script.get("screens", []):
        if s.get("kind") != "slide":
            continue
        for m in MEASURE.finditer(shown_text(s)):
            nums = [plain_number(x) for x in re.findall(r"\d{1,3}(?:[ ,]\d{3})+(?!\d)|\d+(?:[.,]\d+)?", m.group(0))]
            missing = [n for n in nums if n not in have]
            if missing and kb is None:
                kb = kb_numbers(course)
                if not kb and not glob.glob(workspace.claude_path(course, "retrieval", "*.md")):
                    return []                          # a course with no sources of its own: nothing to check against
            missing = [n for n in missing if n not in (kb or set())]
            if missing:
                found.append({"where": place(script, s["id"]), "screen": s["id"], "field": "text", "level": rules.level("f_untraced"), "rule": "f_untraced",
                              "detail": T(script, "f_untraced", value=m.group(0).strip()), "fix": ""})
    return found


@gated
def proof_findings(course, script):
    """MUST, in a course with a knowledge base: every claim of the script judged by the fact-checker (fact_check.py), and
    none judged not found or partly still in it - the change list cuts or corrects them"""
    if not course or str(script.get("module")).lower() == "final":
        return []
    import fact_check
    if not fact_check.course_kbs(course):
        return []
    st = fact_check.status(course, script.get("module"), script, "script")      # the figures are held by the compile
    found = []
    if st["unchecked"]:
        found.append({"where": T(script, "s_the_module"), "screen": "", "field": "", "level": rules.level("c_unchecked"), "rule": "c_unchecked",
                      "detail": T(script, "c_unchecked", n=len(st["unchecked"]), all=st["claims"], m=script.get("module")), "fix": ""})
    for sid, text, verdict in st["unproven"]:
        found.append({"where": place(script, sid), "screen": sid, "field": "", "level": rules.level("c_unproven"), "rule": "c_unproven",
                      "detail": T(script, "c_unproven", text=text[:120], verdict=verdict.replace("_", " ")), "fix": ""})
    return found


# ------------------------------------------------------------------ the cold trainee (agents/task-readiness.md)
# A reviewer that knows only the slides before a task and the task itself tries to answer it, and says what it could not
# answer from them, or where it would not know what to do. Its findings are must-fix until the writer clears them.
def readiness_path(course, module):
    return os.path.join(paths(course, module)["dir"], mid(module) + ".readiness.json")


def cold_items(q):
    """what the trainee's screen offers: the options or the items, the right ones not marked and in no telling order"""
    if q.get("options"):
        return [as_text(x) for x in q["options"]]
    if mech(q) in ("calculate", "set_value", "predict"):
        return []                                   # the trainee types or sets the value
    out = []
    for x in lines_of(as_text(q.get("answer"))):
        x = x.replace("*", "").strip()
        if "=>" in x:
            head, tail = x.split("=>", 1)
            out.append(head.strip() + (" => " + " | ".join(sorted(c.strip() for c in tail.split("|") if c.strip())) if "|" in tail else ""))
        elif " = " in x:
            out += [p.strip() for p in x.split(" = ", 1)]
        elif ":" in x and ";" in x:
            g, items = x.split(":", 1)
            out += [g.strip()] + [i.strip() for i in items.split(";") if i.strip()]
        else:
            out.append(x)
    return sorted(set(o for o in out if o))


def readiness_packets(script):
    """[{id, where, mechanic, slides, question, items}] - for each self-check and module-check question, the words of every
    slide before its task opens (on screen, or the instructor's cue of a slide of short points) and the question as the
    trainee sees it - never its answer"""
    slide_no, sets, set_of = plan_of(script)
    out, seen = [], []
    for s in script.get("screens", []):
        if s.get("kind") == "slide":
            seen.append("Slide %d: %s" % (slide_no[s["id"]], slide_words(s)))
        elif s.get("kind") == "task-slide":
            st = set_of.get(s.get("opens"))
            for q in st["questions"] if st and st["kind"] in ("self-check", "module-check") else []:
                out.append({"id": q["id"], "where": place(script, q["id"]), "mechanic": mech(q), "slides": list(seen),
                            "question": as_text(q.get("question")), "items": cold_items(q)})
    return out


@gated
def readiness_findings(course, script):
    """MUST: every finding of the cold trainee (agents/task-readiness.md) the writer has not cleared"""
    p = readiness_path(course, script.get("module")) if course and str(script.get("module")).lower() != "final" else ""
    if not p or not os.path.isfile(p):
        return []
    found = []
    for f in (load(p).get("findings") or []):
        if isinstance(f, dict) and not str(f.get("cleared") or "").strip():
            found.append({"where": place(script, f.get("id")) if screen_of(script, f.get("id")) else T(script, "s_the_module"),
                          "screen": f.get("id") or "", "field": "question", "level": rules.level("r_cold"), "rule": "r_cold",
                          "detail": T(script, "r_cold_" + ("unclear" if f.get("kind") == "unclear" else "missing"),
                                      what=str(f.get("what") or "").strip()), "fix": str(f.get("fix") or "").strip()})
    return found


def cmd_readiness(course, module, record=None):
    """no --record: the packets for the cold trainee, as JSON; --record <file>: its findings kept beside the script"""
    script = load(paths(course, module)["script"])
    if not record:
        print(json.dumps(readiness_packets(script), ensure_ascii=False, indent=1))
        return 0
    got = load(record)
    ids = {q["id"] for q in readiness_packets(script)}
    bad = [f for f in got if not (isinstance(f, dict) and f.get("id") in ids and f.get("kind") in ("missing", "unclear")
                                  and str(f.get("what") or "").strip() and str(f.get("fix") or "").strip())] if isinstance(got, list) else [got]
    if bad:
        print("Not recorded - each finding is {\"id\": a question's id, \"kind\": \"missing\" or \"unclear\", \"what\", \"fix\"}:\n"
              + "\n".join("  - " + json.dumps(f, ensure_ascii=False)[:200] for f in bad[:8]))
        return 1
    save(readiness_path(course, module), {"script_hash": content_hash(script), "on": date.today().isoformat(), "findings": got})
    print("Recorded - %d finding(s) for module %s; each is a must-fix on the review page until the script is changed and the "
          "reviewer run again (or its 'cleared' says what was changed)." % (len(got), script.get("module")))
    return 0


@gated
def recap_findings(script):
    """L51 (owner, 2026-10-15) - every teaching module closes with ONE recap slide ("what to take away"),
    straight before the task slide that opens the module check: 3-6 points, one line each, read at a
    glance. The design is the same in every module (deck.css); this checks the words.
    A FAIL here blocks approval like any other - the operator who wants it otherwise approves
    --despite-findings, and that choice is recorded (L26)."""
    if str(script.get("module")).lower() == "final":
        return []
    R = RULES["recap"]
    screens = script.get("screens", [])
    _, sets, _ = plan_of(script)
    found = []

    def add(sid, field, level, key, **kw):
        found.append({"where": place(script, sid) if sid else T(script, "s_the_module"), "screen": sid or "", "field": field,
                      "level": level, "rule": key, "detail": T(script, key, **kw), "fix": ""})

    mc = next((st["opened_by"] for st in sets if st["kind"] == "module-check" and st["opened_by"]), None)
    recaps = [s for s in screens if s.get("kind") == "slide" and s.get("recap")]
    if not recaps:
        if mc:
            add(None, "", FAIL, "r_no_recap")
        return found
    if len(recaps) > 1:
        add(recaps[1]["id"], "", FAIL, "r_recap_twice", n=len(recaps))
    rc = recaps[-1]
    if mc:
        i = next(n for n, s in enumerate(screens) if s.get("id") == mc)
        if i == 0 or screens[i - 1] is not rc:
            add(rc["id"], "", FAIL, "r_recap_place")
    points = lines_of(rc.get("text", ""))
    if not R["min_points"] <= len(points) <= R["max_points"]:
        add(rc["id"], "text", FAIL, "r_recap_points", n=len(points), lo=R["min_points"], hi=R["max_points"])
    for n, line in enumerate(points, 1):
        w = len(words(line))
        if w > R["max_words_per_point"]:
            add(rc["id"], "text", NOTE, "r_recap_long", i=n, w=w, max=R["max_words_per_point"])
    return found


# the design rules (knowledge/design-rules.json) a finding enforces - an operator's choice against one waives it (L26)
DESIGN_FINDINGS = {"recap": "r_"}


def sub_ilos_of(s):
    """The Sub-ILO(s) a screen names: "sub_ilo": "1.a" or ["1.a", "1.b"]."""
    v = s.get("sub_ilo")
    return [str(x).strip() for x in (v if isinstance(v, list) else [v]) if x not in (None, "") and str(x).strip()]


# 2.132.0 (Aigars Kluga, course expert, 2026-11-16, on the Project Management ILO map: "if the outcome has an action
# verb - 'perform' and the like - it cannot be taught from slides; something else is needed"). 14 of the 16 Sub-ILOs of
# Project Management 1.0.2 ("Build a Gantt schedule", "Prepare a budget") were met by slides and quiz questions alone.
# A Sub-ILO whose verb asks the trainee to DO something (Apply or higher) is practised only where the trainee does it:
# an activity screen tagged to it, or an exercise assessment_map.json assigns to it. A question checks; it is not practice.
def practised_sub_ilos(course, script):
    """The Sub-ILOs this module practises: its activity screens' tags, and the exercises assessment_map.json gives it."""
    out = {t for s in script.get("screens", []) if s.get("kind") == "activity" for t in sub_ilos_of(s)}
    num = lambda m: [int(x) for x in re.findall(r"\d+", str(m or ""))][:1]     # 2, "2", "M02", "Module_02" -> [2]
    mine = num(script.get("module"))
    for e in (_course_json(course, "assessment_map.json").get("exercises") or []) if course and mine else []:
        if isinstance(e, dict) and num(e.get("module")) == mine:
            out |= {str(x).strip() for x in (e.get("sub_ilos") or [])}
    return out


def doing_level(row, script):
    """{"level", "verb"} when the Sub-ILO asks for Apply or higher - a level written on the row ("bloom") wins over
    its verb; None for Remember / Understand, or a verb not in the list."""
    lvl, verb = row.get("bloom"), ""
    if not lvl:
        text = row.get("sub_ilo", "")
        info = bloom_map.ilo_level(text, course_lang(script))
        if not info["level"] and course_lang(script) != "en":
            info = bloom_map.ilo_level(text, "en")
        lvl, verb = info["level"], info["verb"]
    try:
        lvl = int(lvl)
    except (TypeError, ValueError):
        return None
    return {"level": lvl, "verb": verb or "-"} if lvl >= bloom_map.B["apply_level"] else None


@gated
def ilo_findings(course, script):
    """2.42.0 (owner, 2026-10-16) - the module against its rows of the ILO map, and its sources. Every Sub-ILO it
    owes taught on a slide and checked by a question; every question naming its Sub-ILO; the sources listed.
    Only for a course that has an ILO map - every course past the Stage 2 gate has one."""
    m = ilo_map.read(course) if course else None
    if m is None:
        return []
    found = []

    def add(sid, field, key, **kw):
        found.append({"where": place(script, sid) if sid else T(script, "s_the_module"), "screen": sid or "", "field": field,
                      "level": rules.level(key), "rule": key,
                      "detail": T(script, key, **kw), "fix": ""})

    if not [x for x in (script.get("sources") or []) if str(x).strip()]:
        add("", "sources", "i_no_sources")
    final = str(script.get("module")).lower() == "final"
    rows = [r for r in m.get("rows", []) if isinstance(r, dict)] if final else ilo_map.module_rows(m, script.get("module"))
    screens = script.get("screens", [])
    qs = [s for s in screens if s.get("kind") in TASKS]
    missing = [s.get("id") for s in qs if not sub_ilos_of(s)]
    if missing:
        add("", "sub_ilo", "i_q_no_sub", n=len(missing),
            ids="; ".join(place(script, x) for x in missing[:8]) + ((" (+%d more)" % (len(missing) - 8)) if len(missing) > 8 else ""))
    if not rows:                                  # the gate says so; nothing to check against
        return found
    known = {str(r.get("sub_ilo_id")) for r in rows}
    for s in screens:
        back = look_back_of(s) if not final and s.get("kind") in TASKS else 0     # a look-back: the earlier module's own
        own = {str(r.get("sub_ilo_id")) for r in ilo_map.module_rows(m, back)} if back else known
        for t in sub_ilos_of(s):
            if t not in own:
                add(s.get("id"), "sub_ilo", "i_unknown_sub", s=t, known=", ".join(sorted(own)))
    if final:
        return found
    taught = {t for s in screens if s.get("kind") in ("slide", "activity") for t in sub_ilos_of(s)}
    checked = {t for s in qs for t in sub_ilos_of(s)}
    practised = practised_sub_ilos(course, script)
    settled = course_gate.settled_levels(course, script.get("module"))      # the level the outcome review settled on
    for r in rows:
        sid = str(r.get("sub_ilo_id"))
        if sid not in ilo_map.leaves(rows):
            continue
        if sid not in taught:
            add("", "sub_ilo", "i_not_taught", s=sid, text=short(r.get("sub_ilo", ""), 90))
        elif sid not in practised:
            lv = doing_level(dict(r, bloom=settled[sid]) if sid in settled else r, script)
            if lv:
                add("", "sub_ilo", "i_not_practised", s=sid, verb=lv["verb"], level=bloom_map.level_name(lv["level"]),
                    text=short(r.get("sub_ilo", ""), 90))
        if sid not in checked:
            add("", "sub_ilo", "i_not_checked", s=sid)
            continue
        # 2.52.0 (IGF M01: "explain the operating modes and who on board is involved" - 'who is involved' taught in one
        # line, never asked) - each part of the Sub-ILO that no question tagged to it asks about. A NOTE: whether it ever
        # blocks is the owner's decision. A row's own "clauses" list, when the map gives one, is used as it is
        tagged = [q for q in qs if sid in sub_ilos_of(q)]
        asked = set(stems(" ".join(str(x) for q in tagged for x in [q.get("question"), q.get("answer"), q.get("visual")]
                                   + list(q.get("options") or []))))
        parts = r.get("clauses") if isinstance(r.get("clauses"), list) else clauses(r.get("sub_ilo", ""))
        for c in parts if len(parts) > 1 else []:
            want = stems(c, drop_verb=True)
            if want and sum(w in asked for w in want) * 2 < len(want):
                found.append({"where": T(script, "s_the_module"), "screen": "", "field": "sub_ilo", "level": NOTE,
                              "rule": "i_clause_not_checked", "detail": T(script, "i_clause_not_checked", s=sid, clause=c,
                                                                           n=len(tagged)), "fix": ""})
    # framework rule B5 for a course whose outcomes were raised or kept by the elevation method: every Sub-ILO practised
    # at its level at least once, and checked at it - a note, as all Bloom reach (ilo-elevation.json "enforced" "stage3")
    import ilo_elevation
    if ilo_elevation.enforced(course):
        bm = bloom_of(course, script)
        for k, kw in bm["findings"]:
            if k in ilo_elevation.ENF["stage3"]["must_fix"]:
                found.append({"where": T(script, "s_the_module"), "screen": "", "field": "sub_ilo", "level": NOTE, "rule": k,
                              "detail": bloom_map.T(bm["lang"], k, **kw), "fix": ""})
    return found


# 2.52.0 - the parts of a Sub-ILO, each something to be able to do. Conservative: split on ";", and on ", " / " and " only
# where what follows opens a clause of its own - a verb of the ILO's ("... and state that ...") or who / what / where / how
# ("the operating modes and who on board is involved" is two parts). Objects in a list ("fuel tank, tank connection space")
# stay one part, and so does anything in brackets, between " - " dashes or after a colon (an example list)
CLAUSE_STOP = {"the", "and", "of", "on", "in", "a", "an", "to", "for", "with", "its", "their", "his", "her", "is", "are", "be",
               "by", "from", "at", "as", "or", "who", "what", "where", "when", "why", "how", "which", "that", "this", "these",
               "those", "each", "every", "all", "any", "it", "they", "them", "can", "may", "must", "will", "shall", "into", "under"}
CLAUSE_WH = ("who", "what", "where", "when", "why", "how", "which", "whom", "whose")
ILO_VERBS = {"explain", "describe", "identify", "name", "list", "state", "define", "recognise", "recognize", "demonstrate",
             "apply", "use", "outline", "understand", "know", "compare", "distinguish", "locate", "read", "interpret", "select",
             "perform", "operate", "check", "show", "give", "recall", "summarise", "summarize", "discuss", "classify", "calculate",
             "say", "point", "find", "follow", "carry", "take", "prepare", "complete", "report", "respond", "act"}
CLAUSE_CUT = re.compile(r"(?:,\s*(?:and\s+)?|\s+and\s+)(?=(?:%s)\b)" % "|".join(sorted(ILO_VERBS | set(CLAUSE_WH))), re.I)


def stems(text, drop_verb=False):
    """the content words of a text, cut to a stem: "Operating modes" -> ["opera", "mode"]"""
    words = re.findall(r"[a-z0-9]+", re.sub(r"\([^)]*\)", " ", str(text or "")).lower())
    if drop_verb and words and words[0] in ILO_VERBS:
        words = words[1:]
    out = []
    for w in words:
        if len(w) < 3 or w in CLAUSE_STOP:
            continue
        w = w[:-1] if len(w) > 3 and w.endswith("s") and not w.endswith("ss") else w
        out.append(w[:5])
    return out


def clauses(text):
    """["explain the operating modes", "who on board is involved"] - a Sub-ILO cut into its parts, conservatively"""
    t = re.sub(r"\([^)]*\)", " ", str(text or ""))
    t = re.sub(r"\s[-–—]\s[^;]*?\s[-–—]\s", " ", t)          # " - gas mode, fuel-oil mode ... - " is an example list
    out = []
    for piece in t.split(";"):
        parts, lead = [], False
        for p in CLAUSE_CUT.split(piece):
            p = " ".join(p.split(":")[0].split()).strip(" .,")
            if not p:
                continue
            if len(parts) == 1 and not lead and parts[0].split()[0].lower() not in ILO_VERBS:
                parts[0] += ", " + p                  # "On a fire control plan, identify ..." - one part
                lead = True
            else:
                parts.append(p)
        out += parts
    return out


def finding_groups(script, course=None):
    """every check, with the heading check and render print it under - the one list approve reads too (all_findings), so
    check can never say a script is clean while approve refuses it"""
    th, _ = theory_findings(script)
    return [("The theory check", th + readiness_findings(course, script)),
            ("The questions check (re-asked, level, choices, feedback)", assessment_findings(course, script)),
            ("The pictures-and-tasks check", media_findings(script)),
            ("The slides check (gate 9: a picture, a full screen, no repeat)", slide_findings(course, script)),
            ("The text check", text_findings(script)), ("The ILO map and sources check", ilo_findings(course, script)),
            ("The ship profile check (STANDARDS.md)", ship_findings(course, script)),
            ("The old course check", old_course_findings(course, script)),
            ("The facts check (the fact-checker's verdicts, numbers proved in a source)",
             fact_findings(course, script) + proof_findings(course, script)),
            ("The activities check (formats, simulator tasks)", activity_findings(course, script)),
            ("The hours check (practical against the programme)", hours_findings(course, script)),
            ("The class-time check (active share)", active_findings(script))]


def all_findings(script, course=None):
    return [f for _, found in finding_groups(script, course) for f in found]


# ------------------------------------------------------------------ varied practical-activity formats (2.128.0, L68)
# Aigars Kluga, course expert, 2026-11-11: "the factory is good but cannot vary - fine for one-direction courses like Gas,
# but narrow". Every practical of Project Management was solo or pair project work until the guideline file was filled by
# hand. The guideline picks the format by the task type (task type -> method -> modality); activity_formats.py does it while
# the script is written (instructor_led.py plan), and this says, as a must-fix, when a module came out one direction anyway.
def _course_json(course, name):
    p = workspace.claude_path(course, name) if course else None
    if not p or not os.path.isfile(p):
        return {}
    try:
        d = load(p)
    except (OSError, ValueError):
        return {}
    return d if isinstance(d, dict) else {}


@gated
def activity_findings(course, script):
    """MUST-FIX: a module whose activity screens (two or more) - or all its practice moments, activity screens and active
    slides (three or more) - are one format (a_one_direction); a team, real-time or hands-on Sub-ILO that no activity of
    the module trains in a format of its kind (a_type_unserved: a lecture or solo paperwork does not train a team). The
    task type is the register's (instructor_led.json), else read from the Sub-ILO's verb. "formats_why" at the top of the
    script keeps both a note. Thresholds and formats: knowledge/instructor-led.json "formats"."""
    if str(script.get("module")).lower() == "final":
        return []
    O = af.F["one_direction"]
    mom = af.moments(script)
    acts = [(s, f) for s, f in mom if s.get("kind") == "activity"]
    why = str(script.get("formats_why") or "").strip()
    rows, reg, exp = [], {}, False
    if course:
        m = ilo_map.read(course)
        lr = ilo_map.module_rows(m, script.get("module")) if m else []
        ids = set(ilo_map.leaves(lr)) if lr else set()
        rows = [r for r in lr if str(r.get("sub_ilo_id")) in ids]
        reg = _course_json(course, "instructor_led.json").get("register") or {}
        exp = str((_course_json(course, "architecture.json").get("course") or {}).get("course_type") or "").upper() == "EXPERIENCED"
    plan = af.plan(rows, reg, bloom_map.lang_code(script.get("course_language") or "English"), exp) if rows else []
    found, mod = [], T(script, "s_the_module")
    add = lambda level, key, **kw: found.append({"where": mod, "screen": "", "field": "", "level": level, "rule": key.replace("_kept", ""),
                                                 "fix": "", "detail": T(script, key, **kw)})
    one = None
    if len(acts) >= O["min_activities"] and len({f for _, f in acts}) == 1:
        one = ("a_the_activities", len(acts), acts[0][1])
    elif len(mom) >= O["min_moments"] and len({f for _, f in mom}) == 1:
        one = ("a_the_moments", len(mom), mom[0][1])
    if one:
        what, fmt = T(script, one[0], n=one[1]), af.label(one[2])
        if why:
            add(NOTE, "a_one_direction_kept", what=what, fmt=fmt, why=why)
        else:
            kinds = ("activity",) if one[0] == "a_the_activities" else ("activity", "slide")
            picks = []
            for p in plan:
                for k in p["picks"]:
                    x = "[%s] %s (%s)" % (k, af.label(k), p["sid"])
                    if k != one[2] and af.FORMATS[k]["drafts"] in kinds and not any(y.startswith("[%s]" % k) for y in picks):
                        picks.append(x)
            if not picks:                  # the plan picked none of that kind: the activity formats of the module's task types
                tts = {p["task_type"] for p in plan} or set(af.TASK_TYPES)
                picks = ["[%s] %s" % (k, af.label(k)) for k in af.ORDER if af.FORMATS[k]["drafts"] == "activity"
                         and k != one[2] and af.FORMATS[k]["task_type"] in tts and af.FORMATS[k].get("only") is None][:4]
            add(FAIL, "a_one_direction", what=what, fmt=fmt, picks="; ".join(picks[:4]))
    for p in plan:
        if p["task_type"] == "decision":
            continue
        tagged = [f for s, f in mom if p["sid"] in sub_ilos_of(s)]
        pool = tagged or [f for _, f in mom]
        if any(af.serves(f) == p["task_type"] for f in pool):
            continue
        tt = af.KNOW["task_types"][p["task_type"]]["label"].lower()
        if why:
            add(NOTE, "a_type_unserved_kept", sid=p["sid"], tt=tt, why=why)
            continue
        have = ", ".join(sorted({af.label(f) for f in pool})) or "none"
        picks = "; ".join("[%s] %s" % (k, af.label(k)) for k in p["picks"] if af.FORMATS[k]["drafts"] != "feature")
        add(FAIL, "a_type_unserved", sid=p["sid"], tt=tt, src=p["source"], have=have, picks=picks)
    return found + sim_findings(course, script) + equipment_findings(script)


INSTRUMENT_WORDS = re.compile(r"\b(multimeters?|insulation testers?|megger|megohmmeters?|oscilloscopes?|clamp meters?|ammeters?|"
                              r"voltmeters?|manometers?|pressure gauges?|thermometers?|calibrators?|gas detectors?|analy[sz]ers?)\b", re.I)


@gated
def equipment_findings(script):
    """a module that teaches an instrument has at least one activity where the trainee uses the real one and records readings
    (a_no_real_equipment): an activity with "instrument" or "equipment" and "record" fields. A self-check never stands in for it."""
    if str(script.get("module")).lower() == "final":
        return []
    screens = script.get("screens", [])
    taught = sorted({m.group(1).lower() for s in screens if s.get("kind") == "slide"
                     for m in INSTRUMENT_WORDS.finditer(" ".join(str(s.get(f) or "") for f in ("title", "text", "notes")))})
    if not taught:
        return []
    if any(s.get("kind") == "activity" and s.get("record") and (s.get("instrument") or s.get("equipment")) for s in screens):
        return []
    return [finding(script, None, "", RULED, "a_no_real_equipment", what=", ".join(taught[:3]))]


def blocking(findings):
    return [f for f in findings if f["level"] == FAIL]


def expert_list(course, script):
    """the findings waiting on the course expert's sign-off: a rule whose exception is the expert's, with the writer's
    reason (knowledge/rules.json "exceptions"). The approval signs them ("expert_signoff")"""
    seen, out = set(), []
    for f in all_findings(script, course) + build_findings(course, script):
        k = (f["rule"], f["screen"], f["detail"])
        if f["level"] == EXPERT and k not in seen:
            seen.add(k)
            out.append(f)
    for x in script.get("pictures_removed") or []:
        out.append(expert_finding(script, x.get("screen") or None, "visual_kind", "t_picture_removed", x.get("why"),
                                  slide=x.get("screen", "")))
    return out


def level_word(script, level):
    return T(script, {FAIL: "s_textcheck_must", EXPERT: "s_textcheck_expert"}.get(level, "s_textcheck_note"))


# ------------------------------------------------------------------ operator-stated facts
def operator_facts(course, script):
    facts = [dict(f) for f in script.get("operator_facts", [])]
    fb = workspace.claude_path(course, "FEEDBACK_LOG.md")
    if os.path.isfile(fb):
        for line in io.open(fb, encoding="utf-8").read().splitlines():
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if len(cells) >= 6 and cells[0].isdigit() and cells[5].lower().startswith("yes"):
                if str(script.get("module")) in cells[2] or mid(script.get("module")) in cells[2] or "M%s" % script.get("module") in cells[2]:
                    facts.append({"fact": cells[3], "where": cells[2], "said": cells[1]})
    return facts


def summary(script):
    screens = script.get("screens", [])
    sl = [s for s in screens if s.get("kind") == "slide"]
    th_min = sum(minutes(s) for s in sl)
    return {"slides": len([s for s in screens if s.get("kind") in INSTRUCTOR]), "theory_min": th_min,
            "task_min": sum(minutes(s) for s in screens if s.get("kind") == "task-slide"),
            "practice_min": sum(minutes(s) for s in screens if s.get("kind") == "activity"),
            "slide_words": sum(wc(s.get("title", ""), s.get("text", "")) for s in sl),
            "note_words": sum(wc(s.get("notes", "")) for s in sl),
            "total_min": sum(minutes(s) for s in screens if s.get("kind") in INSTRUCTOR)}


def split_of(script):
    """L49 - how the class spends the module's minutes: plain theory against everything the trainees do.
    The programme's hours never change; every theory slide stays - only its minutes shrink (owner, 2026-10-15)."""
    sc = [s for s in script.get("screens", []) if s.get("kind") in INSTRUCTOR]
    plain = sum(minutes(s) for s in sc if s.get("kind") == "slide" and not s.get("active"))
    act = sum(minutes(s) for s in sc if s.get("kind") == "slide" and s.get("active"))
    tasks = sum(minutes(s) for s in sc if s.get("kind") == "task-slide")
    practice = sum(minutes(s) for s in sc if s.get("kind") == "activity")
    total = plain + act + tasks + practice
    target = RULES["split"]["target_active_share"]
    share = (total - plain) / total if total else 0.0
    found = []
    if total and rules.below(share, target) and str(script.get("module")).lower() != "final":
        big = sorted((s for s in sc if s.get("kind") == "slide" and not s.get("active")), key=lambda s: -minutes(s))[:3]
        found.append(("a_low", {"pp": "%.0f" % (100 * (1 - share)), "tp": "%.0f" % (100 * (1 - target)),
                                "ids": ", ".join("%s (%g min)" % (place(script, s["id"]), minutes(s)) for s in big),
                                "how": ", ".join(T(script, "tech_" + k) for k in ACTIVE)}))
    return {"plain": plain, "active_slides": act, "tasks": tasks, "practice": practice, "total": total,
            "share": share, "target": target, "findings": found}


def split_html(e, script):
    if str(script.get("module")).lower() == "final":
        return ""
    sp = split_of(script)
    if not sp["total"]:
        return ""
    rows = "".join('<tr><td>%s</td><td><b>%g</b> %s</td></tr>' % (e(T(script, k)), sp[f], e(T(script, "s_min")))
                   for k, f in (("a_plain", "plain"), ("a_active_slides", "active_slides"), ("a_tasks", "tasks"), ("a_practice", "practice")))
    line = T(script, "a_line", p="%g" % sp["plain"], pp="%.0f" % (100 * (1 - sp["share"])), a="%g" % (sp["total"] - sp["plain"]),
             ap="%.0f" % (100 * sp["share"]), tp="%.0f" % (100 * (1 - sp["target"])), ta="%.0f" % (100 * sp["target"]))
    tail = "".join("<li>%s</li>" % e(T(script, k, **kw)) for k, kw in sp["findings"])
    return '<div class="card"><h3>%s</h3><p class="note">%s</p><p><b>%s</b></p><table class="nums">%s</table>%s</div>' % (
        e(T(script, "a_title")), e(T(script, "a_intro")), e(line), rows,
        ("<ul>%s</ul>" % tail) if tail else '<p class="note">%s</p>' % e(T(script, "a_on_target")))


def bloom_of(course, script):
    """The Bloom map of this module (L48) - its Sub-ILOs from working_claude/architecture.json when there is one, each at
    the level the outcome review settled on (pedagogy_review.json) where it settled one."""
    rd = lambda n: load(workspace.claude_path(course, n)) if course and os.path.isfile(workspace.claude_path(course, n)) else None
    arch, prog = rd("architecture.json"), rd("programme.json")
    am = next((m for m in (arch or {}).get("modules", []) if str(m.get("module")) == str(script.get("module"))), None)
    settled = course_gate.settled_levels(course, script.get("module")) if am and course else {}
    if settled:
        am = dict(am, sub_ilos=[dict(s, bloom=settled[str(s.get("id"))]) if isinstance(s, dict) and str(s.get("id")) in settled
                                else s for s in am.get("sub_ilos") or []])
    return bloom_map.module_map(script, am, prog, arch, mech=mech, where=lambda sid: place(script, sid))


# ------------------------------------------------------------------ the review page
FAMILY_MARK = {"still": "▣", "moving": "▶", "interactive": "☝", "3d": "⬢", "video": "●"}


def media_summary(script):
    """What the module shows and asks, counted - and every picture someone outside the factory has to make."""
    lang = script.get("operator_language", "en")
    slide_no, sets, _ = plan_of(script)
    kinds, who, mechs = {}, {}, {}
    for s in script.get("screens", []):
        if s.get("kind") in ("slide",) or (s.get("kind") in TASKS and uses(s, "visual")):
            k = parse_kind(s.get("visual_kind", ""))
            if k in VISUAL_KINDS:
                kinds[k] = kinds.get(k, 0) + 1
                who.setdefault(MEDIA["visual_kinds"][k]["made_by"], []).append(
                    (place(script, s["id"]), kind_label(k, lang), s.get("visual", "")))
        if s.get("kind") in TASKS and s.get("kind") != "final":
            mechs[mech(s)] = mechs.get(mech(s), 0) + 1
    return {"kinds": kinds, "who": who, "mechs": mechs}


def media_summary_html(e, V, script):
    lang = script.get("operator_language", "en")
    sm = media_summary(script)
    fam = lambda k: MEDIA["visual_kinds"][k]["family"]
    kinds = ", ".join("%s %s × %d" % (FAMILY_MARK[fam(k)], kind_label(k, lang), n) for k, n in sorted(sm["kinds"].items(), key=lambda x: -x[1]))
    mechs = ", ".join("%s × %d" % (mech_label(m, lang), n) for m, n in sorted(sm["mechs"].items(), key=lambda x: -x[1]))
    o = ['<div class="card"><h3>%s</h3><table class="nums"><tr><td>%s</td><td>%s</td></tr><tr><td>%s</td><td>%s</td></tr></table>' % (
        e(T(script, "s_msum_title")), e(T(script, "s_msum_kinds")), e(kinds) or "—", e(T(script, "s_msum_mechs")), e(mechs) or "—")]
    for key in ("novikontas", "outside", "nano_banana"):
        items = sm["who"].get(key)
        if not items:
            continue
        mb = MEDIA["made_by"][key]
        o.append('<h4>%s (%d)</h4><p class="note">%s</p><ul>%s</ul>' % (
            e(mb.get(lang) or mb["en"]), len(items), e(mb["how"]),
            "".join("<li><b>%s</b> · %s — %s</li>" % (e(w), e(k), V(d)) for w, k, d in items)))
    made_here = sum(len(sm["who"].get(k, [])) for k in ("factory", "sources"))
    o.append('<p class="note">%s</p></div>' % e(T(script, "s_msum_factory", n=made_here)))
    return "".join(o)


def visual_box(e, V, script, kind, desc, small=False):
    """The place the picture takes on the slide or the task, with what it is and who makes it (L37)."""
    lang = script.get("operator_language", "en")
    k = parse_kind(kind)
    info = MEDIA["visual_kinds"].get(k)
    if k == "none":
        return '<div class="vbox none"><span class="vk">%s</span></div>' % e(kind_label("none", lang))
    who = MEDIA["made_by"].get(info["made_by"], {}) if info else {}
    return ('<div class="vbox%s%s"><span class="vk">%s %s</span><span class="vd">%s</span><span class="vw">%s</span></div>' % (
        " small" if small else "", " f-" + info["family"] if info else " unknown",
        FAMILY_MARK.get(info["family"], "?") if info else "?", e(kind_label(k, lang) if info else kind or T(script, "v_no_kind_short")),
        V(desc) if desc else "<b>%s</b>" % e(T(script, "v_no_what_short")), e(who.get(lang) or who.get("en") or "")))


def task_body(e, V, script, s):
    """The task as the trainee's tablet shows it - one mock per way of answering (L38)."""
    m, L, lang = mech(s), correct_letters(s), script.get("operator_language", "en")
    ls = lines_of(s.get("answer"))
    out = []
    if uses(s, "visual"):
        out.append(visual_box(e, V, script, s.get("visual_kind", ""), s.get("visual"), small=True))
    if uses(s, "options"):
        box = "☐" if m == "multi_select" else ""
        out.append("".join('<div class="opt%s"><b>%s%s</b> %s</div>' % (" right" if x in L else "", box, x, V(o))
                           for x, o in zip(letters(len(s.get("options", []))), s.get("options", []))))
    if m == "choose_and_justify":
        out.append('<p class="mh">%s</p>%s' % (e(T(script, "mm_reason")), "".join(
            '<div class="opt%s">%s</div>' % (" right" if starred(x) else "", V(unstar(x))) for x in ls)))
    elif m == "order":
        out.append('<p class="mh">%s</p><ol class="steps">%s</ol>' % (e(T(script, "mm_order")), "".join("<li>%s</li>" % V(x) for x in ls)))
    elif m == "match":
        out.append('<p class="mh">%s</p><table class="pairs">%s</table>' % (e(T(script, "mm_match")), "".join(
            "<tr><td>%s</td><td>⟷</td><td>%s</td></tr>" % (V(x.split("=", 1)[0].strip()), V(x.split("=", 1)[-1].strip())) for x in ls)))
    elif m == "categorise":
        cols = []
        for x in ls:
            g, _, items = x.partition(":")
            cols.append('<div class="grp"><b>%s</b>%s</div>' % (V(g.strip()), "".join(
                '<span class="chip">%s</span>' % V(i.strip()) for i in items.split(";") if i.strip())))
        out.append('<p class="mh">%s</p><div class="grps">%s</div>' % (e(T(script, "mm_categorise")), "".join(cols)))
    elif m == "fill_matrix":
        vals, head, rows = matrix_of(s)
        out.append('<p class="mh">%s</p><p>%s</p><table class="pairs"><tr>%s</tr>%s</table>' % (
            e(T(script, "mm_matrix")), "".join('<span class="chip">%s</span>' % V(v) for v in vals),
            "".join("<th>%s</th>" % V(h) for h in head),
            "".join("<tr><td><b>%s</b></td>%s</tr>" % (V(r), "".join("<td>%s</td>" % V(c) for c in cs_)) for r, cs_ in rows)))
    elif m == "cloze":
        def gap(mo):
            parts = [p.strip() for p in mo.group(1).split("|")]
            return '<span class="gap">%s</span>' % " / ".join(
                ('<b class="ok">%s</b>' if starred(p) else "%s") % html.escape(unstar(p)) for p in parts)
        out.append('<p class="mh">%s</p><p class="cloze" lang="%s">%s</p>' % (
            e(T(script, "mm_cloze")), course_lang(script), re.sub(r"\[([^\]]+)\]", gap, html.escape(s.get("answer", "")))))
    elif m in ("hotspot", "spot_the_hazard", "label_diagram"):
        key = {"hotspot": "mm_hotspot", "spot_the_hazard": "mm_hazard", "label_diagram": "mm_label"}[m]
        out.append('<p class="mh">%s</p>%s' % (e(T(script, key)), "".join(
            '<span class="chip%s">%s</span>' % (" ok" if (starred(x) or m == "label_diagram") else "", V(unstar(x))) for x in ls)))
    elif m == "set_value":
        mm = SET_VALUE.match(s.get("answer", "") or "")
        if mm:
            v, lo, hi = (float(mm.group(i).replace(",", ".")) for i in (1, 4, 5))
            pos = 0 if hi == lo else 100.0 * (v - lo) / (hi - lo)
            out.append('<p class="mh">%s</p><div class="slider"><span class="lo">%s</span><span class="track"><span class="knob" style="left:%.1f%%"></span></span>'
                       '<span class="hi">%s</span></div><p><b>%s %s</b> ± %s</p>' % (
                           e(T(script, "mm_set")), e(mm.group(4)), pos, e(mm.group(5)), e(mm.group(1)), e(mm.group(2)), e(mm.group(3))))
    elif m == "panel_operate":
        out.append('<p class="mh">%s</p><table class="pairs">%s</table>' % (e(T(script, "mm_panel")), "".join(
            "<tr><td>%s</td><td>→</td><td><b>%s</b></td></tr>" % (V(x.split("=", 1)[0].strip()), V(x.split("=", 1)[-1].strip())) for x in ls)))
    elif m == "find_the_fault":
        sym = [x.strip().lstrip("!").strip() for x in ls if x.lstrip().startswith("!")]
        parts = [x for x in ls if not x.lstrip().startswith("!")]
        out.append('<p class="mh">%s</p><ul>%s</ul><p class="mh">%s</p><table class="pairs">%s</table>' % (
            e(T(script, "mm_symptoms")), "".join("<li>%s</li>" % V(x) for x in sym), e(T(script, "mm_fault")), "".join(
                '<tr%s><td><b>%s</b></td><td>%s</td></tr>' % (' class="ok"' if starred(x) else "", V(unstar(x).partition(":")[0].strip()),
                                                             V(unstar(x).partition(":")[2].strip())) for x in parts)))
    elif m == "spot_the_error":
        rows = []
        for x in ls:
            line, _, why = x.partition("=>")
            rows.append('<tr><td>%s</td><td>%s</td></tr>' % (
                ('<b class="ok">%s</b>' % V(unstar(line))) if starred(line) else V(unstar(line)), V(why.strip()) if why.strip() else ""))
        out.append('<p class="mh">%s</p><table class="pairs doc">%s</table>' % (e(T(script, "mm_error")), "".join(rows)))
    elif m == "build_the_plan":
        good = [x for x in ls if starred(x)]
        out.append('<p class="mh">%s</p><ol class="steps">%s</ol><p class="mh">%s</p>%s' % (
            e(T(script, "mm_plan")), "".join("<li>%s</li>" % V(unstar(x)) for x in good), e(T(script, "mm_plan_out")),
            "".join('<span class="chip">%s</span>' % V(unstar(x)) for x in ls if not starred(x)) or "—"))
    elif m == "timeline":
        out.append('<p class="mh">%s</p><ol class="steps">%s</ol>' % (e(T(script, "mm_timeline")), "".join(
            '<li%s>%s%s</li>' % (' class="ok"' if starred(x) else "", V(unstar(x)), (" ← <b>%s</b>" % e(T(script, "mm_stop"))) if starred(x) else "")
            for x in ls)))
    elif m == "compare":
        opts = s.get("options", [])
        head = "".join("<th>%s</th>" % V(o) for o in opts)
        rows = "".join("<tr><td>%s</td>%s</tr>" % (V(x.partition(":")[0].strip()), "".join(
            "<td>%s</td>" % V(v.strip()) for v in x.partition(":")[2].split("|"))) for x in ls)
        out.append('<p class="mh">%s</p><table class="pairs"><tr><th></th>%s</tr>%s</table>' % (e(T(script, "mm_compare")), head, rows))
    elif m == "scenario":
        steps = []
        for n, x in enumerate(ls, 1):
            sit, _, acts = x.partition("=>")
            steps.append('<div class="step"><p><b>%d.</b> %s</p>%s</div>' % (n, V(sit.strip()), "".join(
                '<div class="opt%s">%s</div>' % (" right" if starred(a) else "", V(unstar(a))) for a in acts.split("|") if a.strip())))
        out.append('<p class="mh">%s</p>%s' % (e(T(script, "mm_scenario")), "".join(steps)))
    return "".join(out)


def render_html(course, script):
    e = lambda s: html.escape(str(s if s is not None else ""))
    cl = course_lang(script)
    V = lambda s: '<span class="verb" lang="%s">%s</span>' % (cl, e(s).replace("\n", "<br>")) if s else "—"
    css = "".join(io.open(os.path.join(SKILLS, "course-module-ui", "templates", n), encoding="utf-8").read() + "\n"
                  for n in ("tokens.css", "gb_page.css"))
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)   # the style files' comments are for maintainers (L25)
    css += bloom_map.CSS
    css += """
.verb{font-family:var(--font)} .screen{page-break-inside:avoid;break-inside:avoid}
.sid{font-family:var(--mono);color:var(--faint-l);font-size:13px}
.kind{display:inline-block;padding:.15em .6em;border-radius:var(--r-s);font-size:13px;font-weight:700;background:var(--grey)}
.k-slide,.k-activity{background:var(--blue-wash-l);color:var(--navy)} .k-task-slide{background:var(--amber-wash-l);color:var(--amber-ink)}
.k-self-check,.k-module-check{background:var(--good-wash-l);color:var(--good)} .k-final{background:var(--amber-wash-l);color:var(--amber-ink)}
.part{border-top:4px solid var(--navy);margin-top:34px;padding-top:4px}
.slidetext{font-size:17px;line-height:1.5;background:var(--white);border:1px solid var(--line-l);border-radius:var(--r-m);padding:12px 16px}
.slidetext h3{margin:0 0 8px;color:var(--navy)}
.tablet{border:1px solid var(--line-l);border-radius:var(--r-l);padding:16px;max-width:520px;background:var(--white)}
.opt{display:flex;gap:10px;align-items:center;min-height:56px;border:1.5px solid var(--line-l);border-radius:var(--r-m);padding:10px 14px;margin:8px 0}
.opt.right{border-color:var(--good);background:var(--good-wash-l)} .opt b{min-width:1.6em}
.openbtn{display:inline-block;background:var(--navy);color:var(--white);font-weight:700;letter-spacing:.04em;padding:10px 22px;border-radius:var(--r-m)}
.panel{display:flex;gap:14px;align-items:center;flex-wrap:wrap;margin-top:10px}
.result{border:2px dashed var(--line-l);border-radius:var(--r-l);padding:12px 16px;max-width:520px}
dl{display:grid;grid-template-columns:12em 1fr;gap:6px 14px;margin:8px 0 0} dt{color:var(--dim-l);font-weight:700} dd{margin:0}
.instr{background:var(--amber-wash-l);padding:8px 12px;border-radius:var(--r-s)}
.nums td{padding:4px 12px 4px 0}
.slidebox{display:grid;grid-template-columns:55fr 45fr;gap:12px;align-items:stretch}
.slidebox.l-visual_wide{grid-template-columns:35fr 65fr} .slidebox.l-visual_full{grid-template-columns:1fr}
.slidebox.l-visual_full .vbox{min-height:220px;order:-1}
.vbox{display:flex;flex-direction:column;justify-content:center;gap:6px;min-height:170px;border:2px dashed var(--line-l);
  border-radius:var(--r-m);padding:12px 14px;background:var(--grey);font-size:14.5px}
.vbox.small{min-height:110px;margin:0 0 10px} .vbox.f-moving,.vbox.f-3d,.vbox.f-video,.vbox.f-interactive{border-color:var(--navy)}
.vbox.unknown{border-color:var(--warn)} .vbox.none{min-height:60px;opacity:.7}
.vk{font-weight:700;color:var(--navy)} .vw{color:var(--dim-l);font-size:13px}
.mh{margin:10px 0 4px;color:var(--dim-l);font-size:13.5px;font-weight:700}
.steps li{border:1.5px solid var(--line-l);border-radius:var(--r-m);padding:8px 12px;margin:6px 0;list-style-position:inside}
.pairs td{padding:6px 8px;border-bottom:1px solid var(--line-l)}
.grps{display:flex;gap:10px;flex-wrap:wrap} .grp{flex:1 1 140px;border:1.5px solid var(--line-l);border-radius:var(--r-m);padding:8px}
.grp b{display:block;margin-bottom:6px;color:var(--navy)}
.chip{display:inline-block;border:1.5px solid var(--line-l);border-radius:var(--r-m);padding:4px 10px;margin:3px}
.chip.ok{border-color:var(--good);background:var(--good-wash-l)}
.gap{border-bottom:2px solid var(--navy);padding:0 4px} .ok{color:var(--good)}
.slider{display:flex;align-items:center;gap:10px} .track{position:relative;flex:1;height:8px;background:var(--line-l);border-radius:4px}
.knob{position:absolute;top:-7px;width:22px;height:22px;margin-left:-11px;border-radius:50%;background:var(--navy)}
.step{margin:8px 0}
.mech{display:inline-block;padding:.15em .6em;border-radius:var(--r-s);font-size:13px;font-weight:700;background:var(--blue-wash-l);color:var(--navy)}
.mech.hands{background:var(--amber-wash-l);color:var(--amber-ink)}
.grp{display:inline-block;padding:.15em .6em;border-radius:var(--r-s);font-size:13px;font-weight:700;border:1px solid var(--navy);color:var(--navy)}
h1,h2{color:var(--navy)} @media (max-width:640px){dl{grid-template-columns:1fr}.slidebox{grid-template-columns:1fr}} @media print{body{background:#fff}.card{box-shadow:none}}
"""
    status = (T(script, "s_status_approved", by=script.get("approved_by", ""), on=script.get("approved_on", ""))
              if script.get("status") == "approved" and script.get("approved_hash") == content_hash(script)
              else T(script, "s_status_draft"))
    title = T(script, "s_page_title", m=script.get("module"))
    slide_no, sets, set_of = plan_of(script)
    th_found, taught_on = theory_findings(script)
    th_found = th_found + readiness_findings(course, script)       # the cold trainee's (agents/task-readiness.md)
    o = ['<!DOCTYPE html><html lang="%s"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
         '<title>%s</title><style>%s</style></head><body><div class="wrap">' % (e(script.get("operator_language", "en")), e(title), css),
         "<h1>%s</h1><p class=\"sub\">%s · <b>%s</b></p><p class=\"lead\">%s</p>" % (e(title), V(script.get("title", "")), e(status), e(T(script, "s_intro")))]
    sm = summary(script)
    alloc = script.get("minutes_allocated")
    o.append('<div class="card key"><h3>%s</h3><table class="nums">'
             '<tr><td>%s</td><td><b>%d</b></td></tr><tr><td>%s</td><td><b>%g</b> %s</td></tr><tr><td>%s</td><td><b>%g</b> %s</td></tr>%s'
             '<tr><td>%s</td><td><b>%g</b> %s%s</td></tr><tr><td>%s</td><td><b>%d</b> + <b>%d</b> = <b>%d</b> (%s)</td></tr></table></div>' % (
                 e(T(script, "s_sum_title")), e(T(script, "s_sum_slides")), sm["slides"],
                 e(T(script, "s_sum_theory")), sm["theory_min"], e(T(script, "s_min")),
                 e(T(script, "s_sum_tasks")), sm["task_min"], e(T(script, "s_min")),
                 ("<tr><td>%s</td><td><b>%g</b> %s</td></tr>" % (e(T(script, "s_sum_practice")), sm["practice_min"], e(T(script, "s_min")))) if sm["practice_min"] else "",
                 e(T(script, "s_sum_total")), sm["total_min"], e(T(script, "s_min")),
                 (" — " + e(T(script, "s_sum_alloc", a="%g" % float(alloc)))) if alloc else "",
                 e(T(script, "s_sum_words")), sm["slide_words"], sm["note_words"], sm["slide_words"] + sm["note_words"],
                 e(T(script, "s_sum_rate", r="%.0f" % ((sm["slide_words"] + sm["note_words"]) / sm["theory_min"]) if sm["theory_min"] else "—"))))
    facts = operator_facts(course, script)
    if facts:
        o.append('<div class="card hot"><h3>%s</h3><p class="note">%s</p><ul>%s</ul></div>' % (
            e(T(script, "s_facts_title")), e(T(script, "s_facts_intro")),
            "".join("<li>%s <span class=\"sid\">(%s%s)</span></li>" % (V(f.get("fact")), e(f.get("where", "")),
                    (", " + e(f["said"])) if f.get("said") else "") for f in facts)))
    row = lambda f: '<li><b>%s%s</b> — %s%s <i>(%s)</i></li>' % (
        e(f["where"]), (" · " + e(f["field"])) if f["field"] else "", e(f["detail"]),
        (" <b>%s:</b> %s" % (e(T(script, "s_textcheck_instead")), e(f["fix"]))) if f["fix"] else "",
        e(level_word(script, f["level"])))
    signoff = expert_list(course, script)
    if signoff:                                            # the writer's reasons, for the expert - never cleared by the writer
        o.append('<div class="card hot"><h3>%s</h3><p class="note">%s</p><ul>%s</ul></div>' % (
            e(T(script, "s_expert_title")), e(T(script, "s_expert_intro")), "".join(row(f) for f in signoff)))
    if th_found:
        o.append('<div class="card warn"><h3>%s</h3><p class="note">%s</p><ul>%s</ul></div>' % (
            e(T(script, "s_theory_title")), e(T(script, "s_theory_intro")), "".join(row(f) for f in th_found)))
    else:
        o.append('<p class="note">%s</p>' % e(T(script, "s_theory_clean")))
    mf = media_findings(script) + build_findings(course, script)
    if mf:
        o.append('<div class="card warn"><h3>%s</h3><p class="note">%s</p><ul>%s</ul></div>' % (
            e(T(script, "s_media_title")), e(T(script, "s_media_intro")), "".join(row(f) for f in mf)))
    else:
        o.append('<p class="note">%s</p>' % e(T(script, "s_media_clean")))
    tf = text_findings(script)
    if tf:
        o.append('<div class="card warn"><h3>%s</h3><p class="note">%s</p><ul>%s</ul></div>' % (
            e(T(script, "s_textcheck_title")), e(T(script, "s_textcheck_intro")), "".join(row(f) for f in tf)))
    else:
        o.append('<p class="note">%s</p>' % e(T(script, "s_textcheck_clean")))
    jf = ilo_findings(course, script)                     # 2.42.0 - the ILO map and the sources
    if jf:
        o.append('<div class="card warn"><h3>%s</h3><p class="note">%s</p><ul>%s</ul></div>' % (
            e(T(script, "s_ilo_title")), e(T(script, "s_ilo_intro")), "".join(row(f) for f in jf)))
    else:
        o.append('<p class="note">%s</p>' % e(T(script, "s_ilo_clean" if ilo_map.read(course) is not None else "s_ilo_none")))
    qf = assessment_findings(course, script)
    if qf:
        o.append('<div class="card warn"><h3>%s</h3><p class="note">%s</p><ul>%s</ul></div>' % (
            e(T(script, "s_questions_title")), e(T(script, "s_questions_intro")), "".join(row(f) for f in qf)))
    o.append(media_summary_html(e, V, script))
    o.append(split_html(e, script))                        # L49 - plain theory against active learning
    bm = bloom_of(course, script)                         # L48 - suggestions only
    o.append(bloom_map.module_html(bm, V))
    blevel = {r["id"]: r for r in bm["rows"]}

    # ---- part 1: the instructor tablet
    o.append('<div class="part"><h2>%s</h2><p class="note">%s</p></div>' % (e(T(script, "s_part1")), e(T(script, "s_part1_intro"))))
    for s in script.get("screens", []):
        k = s.get("kind")
        if k not in INSTRUCTOR:
            continue
        label = {"slide": "s_slide", "task-slide": "s_task_slide", "activity": "s_activity"}[k]
        o.append('<div class="card screen"><h2>%s <span class="kind k-%s">%s</span> <span class="sid">%s</span></h2>' % (
            e(T(script, "s_slide_n", n=slide_no[s["id"]])), e(k), e(T(script, label)), e(s.get("id"))))
        if k == "task-slide":
            o.append('<div class="slidetext"><h3>%s</h3>%s</div>' % (V(s.get("title")), V(s.get("text"))))
        else:
            o.append('<div class="slidebox l-%s"><div class="slidetext"><h3>%s</h3>%s</div>%s</div>' % (
                e(s.get("layout") or "split"), V(s.get("title")), V(s.get("text")),
                visual_box(e, V, script, s.get("visual_kind", ""), s.get("visual"))))
        if k == "task-slide":
            st = set_of.get(s.get("opens"))
            o.append('<div class="panel"><span class="openbtn">%s</span><span>%s</span></div>' % (
                e(T(script, "s_open_task")), e(T(script, "s_opens", set=set_name(script, st) if st else "?",
                                                 q=len(st["questions"]) if st else 0))))
            if isinstance(s.get("team"), dict):                                   # rulebook 4b - a team task
                o.append('<p class="teamline">%s</p>' % e(team_line(script, s["team"])))
            o.append('<dl><dt>%s</dt><dd>%s</dd></dl>' % (e(T(script, "s_minutes_task")), e(s.get("minutes", "—"))))
        else:
            o.append('<dl><dt>%s</dt><dd>%s</dd><dt>%s</dt><dd>%s</dd><dt>%s</dt><dd>%s</dd></dl>' % (
                e(T(script, "s_layout")), e((MEDIA["layouts"].get(s.get("layout") or "split") or {}).get(script.get("operator_language", "en"), s.get("layout", ""))),
                e(T(script, "s_minutes")), e(s.get("minutes", "—")),
                e(T(script, "s_words")), e(T(script, "s_words_n", a=wc(s.get("title", ""), s.get("text", "")), b=wc(s.get("notes", ""))))))
        extra = [f for f in (TASK_SLIDE_EXTRA if k == "task-slide" else SLIDE_EXTRA) if s.get(f) not in (None, "")]
        if extra:                    # the words of the slide's own template, approved with the rest
            o.append("<dl>%s</dl>" % "".join("<dt>%s</dt><dd>%s</dd>" % (e(T(script, "s_" + f)), V(str(s[f]))) for f in extra))
        if s.get("active"):          # L49 - the trainees do something on this slide
            o.append('<p class="note"><b>%s:</b> %s</p>' % (e(T(script, "s_active")), e(T(script, "tech_" + s["active"]))))
        if k == "activity":          # 2.128.0 - the activity's format, and the words its practical's cards are drafted from
            fk = af.format_of(s)
            f = af.get(fk) or af.UNNAMED
            kind = ("s_format_kind_team" if f.get("team") or s.get("team") is True else
                    "s_format_kind_solo" if af.needs_practical(fk, "room") else "s_format_kind_none")
            o.append('<p class="note"><b>%s:</b> %s</p>' % (e(T(script, "s_format")), e(T(script, "s_format_line", label=af.label(fk)
                                                                                                    + ("" if s.get("format") else " [%s]" % fk), kind=T(script, kind)))))
            own = [(x, s[x]) for x in ("objective", "roles", "safety", "observe", "events") if s.get(x)]
            if own:
                o.append("<dl>%s</dl>" % "".join("<dt>%s</dt><dd>%s</dd>" % (e(x), V("\n".join(af.lines(v)))) for x, v in own))
        if s.get("from_old"):        # L41 - where in the old course this slide comes from, and what changed
            o.append('<p class="note"><b>%s:</b> %s</p>' % (e(T(script, "s_from_old")), e(s["from_old"])))
        if s.get("notes"):
            o.append('<div class="instr"><b>%s</b><ul lang="%s">%s</ul></div>' % (
                e(T(script, "s_notes")), cl, "".join("<li>%s</li>" % e(x[2:]) for x in note_lines(s.get("notes")))))
        o.append("</div>")

    # ---- part 2: the trainee tablet
    o.append('<div class="part"><h2>%s</h2><p class="note">%s</p></div>' % (e(T(script, "s_part2")), e(T(script, "s_part2_intro"))))
    if groups_of(script):
        o.append('<p class="note">%s</p>' % e(groups_line(script)))
    for st in sets:
        opener = st["opened_by"]
        o.append('<h2>%s <span class="kind k-%s">%s</span></h2><p class="note">%s</p>' % (
            e(set_name(script, st)), e(st["kind"]),
            e(T(script, {"self-check": "s_self_check", "module-check": "s_module_check", "final": "s_final"}[st["kind"]])),
            e(T(script, "s_set_intro", slide=slide_no.get(opener, "?"), q=len(st["questions"])))))
        for qn, s in enumerate(st["questions"], 1):
            hands = MEDIA["mechanics"].get(mech(s), {}).get("hands_on")
            o.append('<div class="card screen"><h3>%s <span class="mech%s">%s</span>%s <span class="sid">%s</span></h3>' % (
                e(T(script, "s_question_n", q=qn, of=len(st["questions"]))), " hands" if hands else "",
                e(mech_label(mech(s), script.get("operator_language", "en"))),
                ' <span class="grp">%s</span>' % e(T(script, "s_group", group=group_label(script, s))) if group_of(s) else "", e(s["id"])))
            o.append('<div class="tablet"><p><b>%s</b></p>%s</div>' % (V(s.get("question")), task_body(e, V, script, s)))
            tn = taught_on.get(s["id"])
            o.append('<dl>%s<dt>%s</dt><dd>%s</dd><dt>%s</dt><dd>%s</dd>%s</dl></div>' % (
                ("<dt>%s</dt><dd>%s</dd>" % (e(T(script, "s_correct")), e(s.get("correct", "")))) if uses(s, "options") else "",
                e(T(script, "s_feedback")), V(s.get("feedback")),
                e(T(script, "s_mechanic")), e(mech_label(mech(s), script.get("operator_language", "en"))) + (
                    "<br><span class=\"note\">%s: %s</span>" % (e(T(script, "b_q_level")), e(bloom_map.question_line(
                        blevel[s["id"]], script.get("operator_language", "en")))) if s["id"] in blevel else ""),
                "" if st["kind"] == "final" else "<dt>%s</dt><dd>%s</dd>" % (
                    e(T(script, "s_taught_on")),
                    e(", ".join(T(script, "s_slide_n", n=n) for n in tn)) if tn else "<b>%s</b>" % e(T(script, "s_taught_nowhere")))))
        o.append('<div class="result"><b>%s</b> %s</div>' % (
            e(T(script, "s_result", q=len(st["questions"]))),
            e(T(script, "s_result_graded" if st["kind"] == "final" else "s_result_own"))))
    o.append('<p class="foot">%s %s %s</p></div></body></html>' % (e(T(script, "s_prepared")), date.today().isoformat(), e(T(script, "s_by_factory"))))
    return "\n".join(o)


# ------------------------------------------------------------------ the Word file
def _run(text, lang=None, bold=False, color=None):
    rpr = ""
    if bold or lang or color:
        rpr = "<w:rPr>%s%s%s</w:rPr>" % ("<w:b/>" if bold else "", '<w:color w:val="%s"/>' % color if color else "",
                                         '<w:lang w:val="%s"/>' % lang if lang else "")
    return '<w:r>%s<w:t xml:space="preserve">%s</w:t></w:r>' % (rpr, html.escape(text, quote=False))


def _para(text, style=None, lang=None, bold=False, shade=None, color=None):
    ppr = ""
    if style or shade:
        ppr = "<w:pPr>%s%s</w:pPr>" % ('<w:pStyle w:val="%s"/>' % style if style else "",
                                       '<w:shd w:val="clear" w:color="auto" w:fill="%s"/>' % shade if shade else "")
    return "<w:p>%s%s</w:p>" % (ppr, _run(text, lang, bold, color) if text else "")


def _box(tag, alias, text, lang):
    paras = "".join(_para(line, lang=lang, shade="EEF2F6") for line in (str(text).split("\n") if text != "" else [""]))
    return ('<w:sdt><w:sdtPr><w:alias w:val="%s"/><w:tag w:val="%s"/><w:lock w:val="sdtLocked"/></w:sdtPr>'
            '<w:sdtContent>%s</w:sdtContent></w:sdt>' % (html.escape(alias), html.escape(tag), paras))


def docx_labels(course, script):
    """The fixed text of the Word file - headings and field names. Rebuilt from the script, never
    trusted from the file, because Word may drop parts of a package it does not know when it saves."""
    return build_docx(course, script)[1]


def render_docx(course, script, out):
    doc, _ = build_docx(course, script)
    write_docx_package(doc, out)


def build_docx(course, script):
    cl = course_lang(script)
    body, labels = [], []

    def label(text, style=None, bold=False, color=None):
        labels.append(text)
        body.append(_para(text, style=style, bold=bold, color=color))

    label(T(script, "s_page_title", m=script.get("module")), style="Title")
    labels.append(script.get("title", ""))
    body.append(_para(script.get("title", ""), lang=cl, bold=True))
    label(T(script, "s_docx_help"), color="41556A")
    lang = script.get("operator_language", "en")
    label("%s %s" % (T(script, "s_docx_kinds"), "; ".join(kind_label(k, lang) for k in VISUAL_KINDS)), color="41556A")
    facts = operator_facts(course, script)
    if facts:
        label(T(script, "s_facts_title"), style="Heading1")
        for f in facts:
            body.append(_para("• " + f.get("fact", ""), lang=cl))
    th_found, taught_on = theory_findings(script)
    for head, found in (("s_theory_title", th_found), ("s_media_title", media_findings(script) + build_findings(course, script)),
                        ("s_textcheck_title", text_findings(script)), ("s_ilo_title", ilo_findings(course, script)),
                        ("s_questions_title", assessment_findings(course, script))):
        if found:
            label(T(script, head), style="Heading1")
            for f in found:
                label("%s%s — %s%s (%s)" % (
                    f["where"], (" · " + f["field"]) if f["field"] else "", f["detail"],
                    (" %s: %s" % (T(script, "s_textcheck_instead"), f["fix"])) if f["fix"] else "",
                    level_word(script, f["level"])), color="B4453A")
    names = {"title": "s_title", "text": "s_text", "visual": "s_visual", "notes": "s_notes", "minutes": "s_minutes",
             "question": "s_question", "correct": "s_correct", "feedback": "s_feedback", "mechanic": "s_mechanic",
             "visual_kind": "s_visual_kind", "answer": "s_answer", "values": "s_values"}
    names.update({f: "s_" + f for f in SLIDE_EXTRA + TASK_SLIDE_EXTRA})
    slide_no, sets, set_of = plan_of(script)

    def boxes(s):
        for f, v in fields_of(s, lang):
            nm = T(script, "s_options") + " " + f[4] if f.startswith("opt.") else T(script, names[f])
            if s["kind"] == "task-slide" and f == "minutes":
                nm = T(script, "s_minutes_task")
            label(nm, bold=True, color="0A2463")
            body.append(_box("%s.%s" % (s["id"], f), "%s · %s" % (s["id"], nm), v, cl))

    label(T(script, "s_part1"), style="Title")
    label(T(script, "s_part1_intro"), color="41556A")
    for s in script.get("screens", []):
        if s["kind"] not in INSTRUCTOR:
            continue
        label("%s · %s · %s" % (T(script, "s_slide_n", n=slide_no[s["id"]]),
                                T(script, {"slide": "s_slide", "task-slide": "s_task_slide", "activity": "s_activity"}[s["kind"]]), s["id"]),
              style="Heading1")
        if s["kind"] == "task-slide":
            st = set_of.get(s.get("opens"))
            label("%s — %s" % (T(script, "s_open_task"), T(script, "s_opens", set=set_name(script, st) if st else "?",
                                                           q=len(st["questions"]) if st else 0)), color="41556A")
            if isinstance(s.get("team"), dict):
                label(team_line(script, s["team"]), color="41556A")
        boxes(s)
    label(T(script, "s_part2"), style="Title")
    label(T(script, "s_part2_intro"), color="41556A")
    if groups_of(script):
        label(groups_line(script), color="41556A")
    for st in sets:
        label(set_name(script, st), style="Heading1")
        label(T(script, "s_set_intro", slide=slide_no.get(st["opened_by"], "?"), q=len(st["questions"])), color="41556A")
        for qn, s in enumerate(st["questions"], 1):
            label("%s · %s · %s%s" % (T(script, "s_question_n", q=qn, of=len(st["questions"])), mech_label(mech(s), lang), s["id"],
                                      (" · " + T(script, "s_group", group=group_label(script, s))) if group_of(s) else ""), bold=True)
            if uses(s, "answer"):
                label("%s %s" % (T(script, "s_answer_how"), T(script, "fmt_" + mech(s))), color="41556A")
            if st["kind"] != "final":
                tn = taught_on.get(s["id"])
                label("%s: %s" % (T(script, "s_taught_on"), ", ".join(T(script, "s_slide_n", n=n) for n in tn) if tn
                                  else T(script, "s_taught_nowhere")), color="41556A")
            boxes(s)
    doc = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:document xmlns:w="%s"><w:body>%s'
           '<w:sectPr><w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="1134" w:right="1134" w:bottom="1134" w:left="1134" w:header="708" w:footer="708" w:gutter="0"/></w:sectPr>'
           '</w:body></w:document>' % (W, "".join(body)))
    return doc, labels


def write_docx_package(doc, out):
    styles = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:styles xmlns:w="%s">'
              '<w:docDefaults><w:rPrDefault><w:rPr><w:rFonts w:ascii="Calibri" w:hAnsi="Calibri" w:cs="Calibri"/><w:sz w:val="22"/></w:rPr></w:rPrDefault></w:docDefaults>'
              '<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/><w:pPr><w:spacing w:after="80"/></w:pPr></w:style>'
              '<w:style w:type="paragraph" w:styleId="Title"><w:name w:val="Title"/><w:basedOn w:val="Normal"/><w:rPr><w:b/><w:color w:val="0A2463"/><w:sz w:val="36"/></w:rPr></w:style>'
              '<w:style w:type="paragraph" w:styleId="Heading1"><w:name w:val="heading 1"/><w:basedOn w:val="Normal"/><w:pPr><w:keepNext/><w:spacing w:before="360" w:after="120"/><w:outlineLvl w:val="0"/></w:pPr><w:rPr><w:b/><w:color w:val="0A2463"/><w:sz w:val="28"/></w:rPr></w:style>'
              '</w:styles>' % W)
    ct = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
          '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/>'
          '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
          '<Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/></Types>')
    rels = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>')
    drels = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
             '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/></Relationships>')
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", ct)
        z.writestr("_rels/.rels", rels)
        z.writestr("word/document.xml", doc)
        z.writestr("word/styles.xml", styles)
        z.writestr("word/_rels/document.xml.rels", drels)


def _text(el):
    """Text of an element as it stands with every tracked change accepted."""
    parts = []

    def walk(x, deleted=False):
        tag = x.tag
        if tag in (Q("del"), Q("moveFrom")):
            deleted = True
        if not deleted:
            if tag == Q("t"):
                parts.append(x.text or "")
            elif tag == Q("tab"):
                parts.append("\t")
            elif tag in (Q("br"), Q("cr")):
                parts.append("\n")
        for c in x:
            walk(c, deleted)
    walk(el)
    return "".join(parts)


def read_docx(path, known_labels=()):
    """Fields, comments, tracked changes, text outside the boxes - from the operator's Word file."""
    with zipfile.ZipFile(path) as z:
        doc = ET.fromstring(z.read("word/document.xml"))
        comments = {}
        if "word/comments.xml" in z.namelist():
            for c in ET.fromstring(z.read("word/comments.xml")).iter(Q("comment")):
                comments[c.get(Q("id"))] = {"author": c.get(Q("author"), ""),
                                            "text": "\n".join(_text(p) for p in c.iter(Q("p"))).strip()}
    fields, tracked, placed, outside = {}, [], {}, []
    labels = set(l.strip() for l in known_labels)
    state = {"last": None}
    pending_comments = []

    def walk(x, in_tag=None):
        if x.tag == Q("sdt"):
            tag_el = x.find("%s/%s" % (Q("sdtPr"), Q("tag")))
            tag = tag_el.get(Q("val")) if tag_el is not None else None
            content = x.find(Q("sdtContent"))
            if tag and content is not None:
                paras = [p for p in content.iter(Q("p"))] or [content]
                fields[tag] = "\n".join(_text(p) for p in paras)
                for kind in ("ins", "del", "moveTo", "moveFrom"):
                    for ch in content.iter(Q(kind)):
                        tracked.append({"field": tag, "type": {"ins": "inserted", "del": "deleted", "moveTo": "moved", "moveFrom": "moved"}[kind],
                                        "author": ch.get(Q("author"), "")})
                for cid in pending_comments:
                    placed[cid] = tag
                pending_comments.clear()
                state["last"] = tag
                for c in content.iter(Q("commentRangeStart")):
                    placed[c.get(Q("id"))] = tag
                return
        if x.tag == Q("commentRangeStart"):
            pending_comments.append(x.get(Q("id")))
        if x.tag == Q("p") and in_tag is None:
            t = _text(x).strip()
            if t and t not in labels and not t.startswith("• "):
                outside.append({"after": state["last"], "text": t})
        for c in x:
            walk(c, in_tag)
    walk(doc.find(Q("body")))
    for cid in pending_comments:            # a comment after the last box belongs to it
        placed[cid] = state["last"]
    out_comments = [{"field": placed.get(cid), **c} for cid, c in comments.items()]
    return {"fields": fields, "comments": out_comments, "tracked": tracked, "outside": outside}


def read_pdf(path):
    try:
        import pypdf  # noqa: F401
    except ImportError:
        return None
    import pypdf
    found = []
    r = pypdf.PdfReader(path)
    for n, page in enumerate(r.pages, 1):
        ids = sorted(set(re.findall(r"\b([smqftca]\d{2,3})\b", page.extract_text() or "")))
        for a in (page.get("/Annots") or []):
            a = a.get_object()
            txt = a.get("/Contents")
            if txt:
                found.append({"page": n, "text": str(txt), "author": str(a.get("/T", "")), "screens_on_page": ids})
    return found


# ------------------------------------------------------------------ pending changes
def screen_of(script, sid):
    for s in script.get("screens", []):
        if s["id"] == sid:
            return s
    return None


def as_text(v):
    """a field may hold a list (options, an answer's lines) or a number / true - shown to the operator as words (2.44.1:
    a value that was not text crashed the understood list and the log, after the script was already written)"""
    if isinstance(v, (list, tuple)):
        return " / ".join(as_text(x) for x in v)
    if isinstance(v, bool):
        return "yes" if v else "no"
    return "" if v is None else str(v)


def short(s, n=90):
    s = as_text(s).replace("\n", " / ")
    return s if len(s) <= n else s[:n - 1] + "…"


def changed_words(old, new):
    """Only the words that changed: "rely on the hull for strength" -> "are thin barriers supported by the hull"."""
    a, b = (old or "").split(), (new or "").split()
    parts = []
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b).get_opcodes():
        if op == "replace":
            parts.append("\"%s\" becomes \"%s\"" % (" ".join(a[i1:i2]), " ".join(b[j1:j2])))
        elif op == "delete":
            parts.append("\"%s\" is removed" % " ".join(a[i1:i2]))
        elif op == "insert":
            parts.append("\"%s\" is added%s" % (" ".join(b[j1:j2]), (" after \"%s\"" % " ".join(a[max(0, i1 - 3):i1])) if i1 else " at the start"))
    return "; ".join(parts) or "only line breaks or spacing change"


SCREEN_WORDS = {"slide": "slide", "task-slide": "task slide", "activity": "activity slide", "self-check": "self-check question",
                "module-check": "module check question", "final": "final assessment question"}
SCRIPT_FIELD_WORDS = {"minutes_allocated": "minutes allocated", "pass_mark": "pass mark", "operator_facts": "operator facts"}
SCRIPT_FIELDS = ("title", "minutes_allocated", "sources", "pass_mark", "operator_facts")   # the top-level fields a change may touch
NEW_PROBLEMS = "after these changes the script would have: "


def screen_label(s):
    """what a screen is called in a list: its question, else its title"""
    return s.get("question") or s.get("title") or s.get("id") or ""


def describe(script, ch):
    op = ch.get("op")
    if op == "add":
        s = ch["new"]
        return "a new screen %s (%s, \"%s\") is added %s" % (ch["screen"], SCREEN_WORDS.get(s.get("kind"), s.get("kind")),
                                                              short(screen_label(s)), ch.get("where") or "at the end")
    if op == "remove":
        return "%s (%s) is removed: \"%s\"" % (ch.get("where") or ch["screen"], ch["screen"], short(screen_label(ch["old"])))
    if op == "script":
        name, old, new = SCRIPT_FIELD_WORDS.get(ch["field"], ch["field"]), as_text(ch["old"]), as_text(ch["new"])
        if len(old) > 60 or len(new) > 60:
            return "the script's %s: %s" % (name, changed_words(old, new))
        return "the script's %s becomes \"%s\" (was \"%s\")" % (name, new, old)
    s = screen_of(script, ch["screen"])
    where = "%s (%s)" % (place(script, ch["screen"]), ch["screen"]) if s else (ch.get("where") or ch["screen"])
    f = ch["field"]
    if f == "correct":
        return "%s: the correct answer becomes %s (was %s)" % (where, ch["new"], ch["old"])
    if f.startswith("opt."):
        return "%s: answer %s becomes \"%s\" (was \"%s\")" % (where, f[4], short(ch["new"]), short(ch["old"]))
    name = {"title": "the title", "text": "the slide text", "visual": "the planned picture", "notes": "the instructor notes",
            "minutes": "the minutes", "question": "the question", "feedback": "the feedback", "mechanic": "how the trainee answers",
            "visual_kind": "the kind of picture", "answer": "the answer", "values": "the values to choose from"}.get(f, f)
    old, new = as_text(ch["old"]), as_text(ch["new"])
    if len(old) > 60 or len(new) > 60:
        return "%s, %s: %s" % (where, name, changed_words(old, new))
    return "%s: %s becomes \"%s\" (was \"%s\")" % (where, name, new, old)


NOT_STATED = "not stated"
ILO_CHECK = "ilo_map"          # approved_checks: the approval was made with the ILO map and sources rules (2.42.0) checked in full


def change_entry(ch):
    """one applied change as it is remembered until the next approval: what kind, which screen, which field"""
    return {"op": ch.get("op") or "edit", "screen": ch.get("screen", ""), "field": ch.get("field", "")}


def touches_ilo_rules(entries):
    """2.49.2 - does a change touch what the ILO map and sources rules read: a Sub-ILO tag, the sources, a screen added or removed"""
    return any(e.get("op") in ("add", "remove") or e.get("field") == "sub_ilo" or (e.get("op") == "script" and e.get("field") == "sources")
               for e in entries or [])


def approved_before_ilo_rules(script):
    """2.49.2 - a script approved earlier, without the ILO map and sources rules checked in full (approved before 2.42.0)"""
    return bool(script.get("approved_hash")) and ILO_CHECK not in (script.get("approved_checks") or [])


def approval_note(script, changes):
    """what the next approval will check of the ILO map and sources rules, said when the list is shown (F9)"""
    if not approved_before_ilo_rules(script):
        return ""
    if touches_ilo_rules(list(script.get("since_approval") or []) + [change_entry(c) for c in changes]):
        return ("This script was approved before the ILO map and sources rules (2.42.0). These changes touch Sub-ILO tags, the sources or "
                "add or remove a screen, so approve will check those rules in full: every Sub-ILO taught on a slide and checked by a question, "
                "every question tagged, sources listed.")
    return ("This script was approved before the ILO map and sources rules (2.42.0). These changes do not touch Sub-ILO tags, the sources "
            "or the screens, so approve will not hold the script to those rules - they stay suggestions, as they are on the review page.")


def write_pending(p, script, changes, notes, source, proposed_by=NOT_STATED):
    if not changes and not notes:
        if os.path.isfile(p["pending"]):
            os.remove(p["pending"])
        print("What I understood: nothing - the file says exactly what the script says. Nothing is waiting.")
        return 0
    pend = {"_what": "Understood, NOT applied. Show the list to the operator; apply only after they confirm.",
            "source": source, "proposed_by": proposed_by or NOT_STATED, "made": datetime.now().isoformat(timespec="seconds"),
            "base_hash": content_hash(script), "changes": changes, "notes": notes}
    save(p["pending"], pend)
    show_pending(script, changes, notes)
    return 0


def show_pending(script, changes, notes):
    print("What I understood - nothing has been changed yet:\n")
    for ch in changes:
        print("  - " + describe(script, ch))
    for nt in notes:
        print("  - " + nt)
    if changes and approval_note(script, changes):
        print("\n  " + approval_note(script, changes))
    print("\nShow this list to the operator. Only when they confirm:  content_script.py apply <course> --module %s --confirmed"
          % script.get("module"))


def cmd_read(course, module, docx, pdf):
    p = paths(course, module)
    script = load(p["script"])
    changes, notes = [], []
    p["docx"] = docx or workspace.review_path(course, os.path.basename(p["docx"]), for_reading=True)
    if not os.path.isfile(p["docx"]) and not pdf and os.path.isfile(p["pending"]):
        # no file to read: this is a look at what waits (e.g. a proposal from `propose`), never a reason to drop it
        pend = load(p["pending"])
        print("No Word or PDF file was given - showing the proposal that is already waiting (left in place; only `discard` removes it).\n")
        show_pending(script, pend.get("changes") or [], pend.get("notes") or [])
        return 0
    if os.path.isfile(p["docx"]):
        got = read_docx(p["docx"], docx_labels(course, script))
        expected = {}
        for s in script["screens"]:
            for f, v in fields_of(s, script.get("operator_language", "en")):
                expected["%s.%s" % (s["id"], f)] = str(v)
        for tag, old in expected.items():
            if tag not in got["fields"]:
                notes.append("the box for %s was deleted in Word - I cannot tell what was meant; ask the operator" % tag)
                continue
            new = got["fields"][tag]
            if new.strip() != old.strip():
                sid, f = tag.split(".", 1)
                changes.append({"screen": sid, "field": f, "old": old, "new": new.strip()})
        by_field = {}
        for t in got["tracked"]:
            by_field.setdefault(t["field"], set()).add("%s by %s" % (t["type"], t["author"] or "someone"))
        for f, how in sorted(by_field.items()):
            notes.append("tracked changes in %s (%s) - read as if accepted" % (f, ", ".join(sorted(how))))
        for c in got["comments"]:
            where = c["field"] or "a place I could not match to a screen"
            notes.append("comment on %s from %s: \"%s\" - I will say what I would change for it, and do it only when you confirm"
                         % (where, c["author"] or "the operator", short(c["text"], 200)))
        for x in got["outside"]:
            notes.append("text typed outside the boxes (after %s): \"%s\" - I will not guess where it belongs; tell me" % (x["after"] or "the start", short(x["text"], 160)))
        made = script.get("docx_hash")
        if made and made != content_hash(script):
            notes.append("this Word file was made from an older version of the script - the list compares it with the current one")
    if pdf:
        found = read_pdf(pdf)
        if found is None:
            notes.append("PDF comments cannot be read on this computer (the pypdf package is missing) - please give them in the Word file or in the chat")
        else:
            for a in found:
                notes.append("PDF comment on page %d (screens on that page: %s) from %s: \"%s\"" % (
                    a["page"], ", ".join(a["screens_on_page"]) or "not found", a["author"] or "the operator", short(a["text"], 200)))
    word = os.path.isfile(p["docx"])
    return write_pending(p, script, changes, notes, "word" if word else "pdf",
                         "the operator (their %s)" % ("Word file" if word else "PDF"))      # the operator's own file


class Stop(Exception):
    """an entry of a changes file that cannot be understood - the message is shown after "Stopped - " and nothing is written"""


def check_script_field(name, v):
    """the value a top-level script field may take (2.46.0) - returned as it will be stored"""
    if name not in SCRIPT_FIELDS:
        raise Stop("the script field %r cannot be changed this way - only %s can; status and approval are the operator's \"next\", "
                   "screens are added, removed or edited one at a time" % (name, ", ".join(SCRIPT_FIELDS)))
    num = isinstance(v, (int, float)) and not isinstance(v, bool)
    if name == "pass_mark":
        if percent(v) is None:
            raise Stop("pass_mark must be a whole number from 1 to 100, not %r" % (v,))
        return percent(v)
    if name == "minutes_allocated":
        if not num or v < 0:
            raise Stop("minutes_allocated must be a number, not %r" % (v,))
        return v
    if name in ("sources", "operator_facts") and not isinstance(v, list):
        raise Stop("%s must be a list, not %r" % (name, v))
    if name == "title" and not (isinstance(v, str) and v.strip()):
        raise Stop("title must be text, not %r" % (v,))
    return v


def index_of(script, sid):
    for i, s in enumerate(script.get("screens", [])):
        if s.get("id") == sid:
            return i
    return None


def build_changes(script, entries):
    """The list of understood changes (2.46.0). Entries apply in order on a working copy, so a later one may target a
    screen an earlier one added, and every "old" value is the one that entry will really replace. Returns
    (changes, the script as it would stand); raises Stop for an entry that cannot be understood."""
    work, lang, changes = copy.deepcopy(script), script.get("operator_language", "en"), []
    if not isinstance(entries, list):
        raise Stop("the changes file must be a list of changes")
    for n, c in enumerate(entries, 1):
        if not isinstance(c, dict):
            raise Stop("entry %d is not a change" % n)
        if "add_screen" in c:
            s = c["add_screen"]
            if not isinstance(s, dict) or not isinstance(s.get("id"), str) or not s["id"].strip():
                raise Stop("entry %d: a new screen needs an id" % n)
            if s.get("kind") not in KINDS:
                raise Stop("entry %d: the new screen %s has an unknown kind %r - use one of: %s" % (n, s["id"], s.get("kind"), ", ".join(KINDS)))
            if index_of(work, s["id"]) is not None:
                raise Stop("entry %d: there is already a screen %s - a new screen needs an id of its own" % (n, s["id"]))
            if c.get("after") and c.get("before"):
                raise Stop("entry %d: a new screen goes after or before another screen, not both" % n)
            anchor = c.get("after") or c.get("before")
            if anchor is not None and index_of(work, anchor) is None:
                raise Stop("entry %d: there is no screen %r to put the new screen %s" % (n, anchor, "after" if c.get("after") else "before"))
            ch = {"op": "add", "screen": s["id"], "new": copy.deepcopy(s),
                  "where": ("%s %s (%s)" % ("after" if c.get("after") else "before", place(work, anchor), anchor)) if anchor else "at the end"}
            if c.get("after"):
                ch["after"] = anchor
            elif c.get("before"):
                ch["before"] = anchor
        elif "remove_screen" in c:
            sid = c["remove_screen"]
            i = index_of(work, sid)
            if i is None:
                raise Stop("entry %d: there is no screen %r to remove" % (n, sid))
            ch = {"op": "remove", "screen": sid, "old": copy.deepcopy(work["screens"][i]), "where": place(work, sid)}
        elif "script_field" in c:
            name = c["script_field"]
            if "new" not in c:
                raise Stop("entry %d: the script field %s has no \"new\" value" % (n, name))
            ch = {"op": "script", "screen": "", "field": name, "old": copy.deepcopy(work.get(name)), "new": check_script_field(name, c["new"])}
        else:
            if "field" not in c or "new" not in c:
                raise Stop("entry %d is not a change I know - it needs \"field\" and \"new\" (or add_screen, remove_screen, script_field)" % n)
            sid, f = c["field"].split(".", 1) if "." in c["field"] and not c["field"].startswith("opt.") else (c.get("screen"), c["field"])
            s = screen_of(work, sid)
            if s is None:
                raise Stop("there is no screen %r in this module's script." % sid)
            ch = {"screen": sid, "field": f, "old": get_field(s, f, lang) or "", "new": c["new"]}
            if screen_of(script, sid) is None:
                ch["where"] = "the new screen %s" % sid
        apply_change(work, ch)
        changes.append(ch)
    return changes, work


def apply_change(script, ch):
    """one understood change, onto a script - the same for propose's working copy and for apply. A script field whose
    value is no longer the one the list saw raises Stop: content_hash covers the screens only."""
    op = ch.get("op")
    if op == "add":
        screens = script.setdefault("screens", [])
        at = len(screens)
        if ch.get("after") or ch.get("before"):
            i = index_of(script, ch.get("after") or ch.get("before"))
            if i is None:
                raise Stop("the screen %s, where the new screen goes, is gone" % (ch.get("after") or ch.get("before")))
            at = i + 1 if ch.get("after") else i
        screens.insert(at, copy.deepcopy(ch["new"]))
    elif op == "remove":
        i = index_of(script, ch["screen"])
        if i is None:
            raise Stop("the screen %s to remove is gone" % ch["screen"])
        del script["screens"][i]
    elif op == "script":
        if script.get(ch["field"]) != ch["old"]:
            raise Stop("the script's %s is not what it was when the list was made" % ch["field"])
        script[ch["field"]] = copy.deepcopy(ch["new"])
    else:
        set_field(screen_of(script, ch["screen"]), ch["field"], ch["new"])


def new_problems(before, after):
    def probs(sc):
        try:
            return validate(sc)
        except Exception as e:                       # a screen too broken for validate to read - say so instead of crashing
            return ["could not be checked (%s: %s)" % (type(e).__name__, e)]
    old = probs(before)
    return [NEW_PROBLEMS + x for x in probs(after) if x not in old]


def pictures_lost(before, after, entries):
    """[screen id] - teaching screens that had a picture and would have none after the changes. Variety is never bought by
    taking a picture away; a change list keeps such a change only when one of
    its entries names the screen with "picture_removed_why" (the picture was wrong, not in the way)"""
    why = {str(c.get("field") or c.get("screen") or "").split(".")[0] for c in entries if isinstance(c, dict)
           and str(c.get("picture_removed_why") or "").strip()}
    out = []
    for s in before.get("screens", []):
        if s.get("kind") not in ("slide", "activity") or s.get("recap") or picture_of(s)["kind"] in ("", "none"):
            continue
        a = screen_of(after, s["id"])
        if a is not None and picture_of(a)["kind"] in ("", "none") and s["id"] not in why:
            out.append(s["id"])
    return out


def cmd_propose(course, module, changes_file, proposed_by=None):
    p = paths(course, module)
    script = load(p["script"])
    entries = load(changes_file)
    try:
        changes, work = build_changes(script, entries)
    except Stop as e:
        print("Stopped - %s" % e)
        return 2
    lost = pictures_lost(script, work, entries if isinstance(entries, list) else [])
    if lost:
        print("Stopped - the changes take the picture away from %s: a slide keeps its picture through any template change "
              "(variety is never bought by removing one). Give it another template that carries a picture; or, when the "
              "picture itself was wrong, say so with \"picture_removed_why\" on that screen's change" % ", ".join(lost))
        return 2
    return write_pending(p, script, changes, new_problems(script, work) if changes else [], "chat", (proposed_by or "").strip() or NOT_STATED)


def append_feedback(course, script, changes, source, proposed_by=NOT_STATED, confirmed_by=NOT_STATED):
    fb = workspace.claude_path(course, "FEEDBACK_LOG.md")
    if not os.path.isfile(fb):
        return
    text = io.open(fb, encoding="utf-8").read()
    nums = [int(c.split("|")[1]) for c in text.splitlines() if re.match(r"^\|\s*\d+\s*\|", c)]
    n = max(nums or [0])
    rows = []
    for ch in changes:
        n += 1
        op = ch.get("op")
        said = short(screen_label(ch["new"] if op == "add" else ch["old"]) if op in ("add", "remove") else ch["new"], 120)
        # 2.49.2 (F10): who proposed it and who said yes are named - never the operator's words by default
        rows.append("| %d | %s | 3 · %s · %s | %s (%s) [proposed by %s; confirmed by %s] | %s | no |" % (
            n, date.today().isoformat(), mid(script["module"]), "script" if op == "script" else ch["screen"], said.replace("|", "/"), source,
            str(proposed_by).replace("|", "/"), str(confirmed_by).replace("|", "/"), describe(script, ch).replace("|", "/")))
    with io.open(fb, "a", encoding="utf-8", newline="\n") as f:
        f.write(("\n" if not text.endswith("\n") else "") + "\n".join(rows) + "\n")


def archive_name(folder, stem, ext):
    """A name in the archive folder that is not taken. A timestamp alone is not enough: two corrections
    applied in the same second gave the same name, the rename failed, and the pending list stayed behind
    and blocked the approval (found by the 2.16.1 test, one run in five)."""
    base = "%s_%s" % (stem, datetime.now().strftime("%Y%m%d_%H%M%S"))
    path, n = os.path.join(folder, base + ext), 2
    while os.path.exists(path):
        path, n = os.path.join(folder, "%s_%d%s" % (base, n, ext)), n + 1
    return path


def cmd_apply(course, module, confirmed, confirmed_by=None):
    p = paths(course, module)
    if not confirmed:
        print("Stopped - apply needs --confirmed, and that is only given after the operator has read the list and said yes.")
        return 2
    if not os.path.isfile(p["pending"]):
        print("Nothing to apply - there is no list of understood changes waiting.")
        return 2
    script, pend = load(p["script"]), load(p["pending"])
    asked = [n for n in pend["notes"] if not n.startswith(NEW_PROBLEMS)]      # problems the result would have are notes too, not instructions
    if pend["base_hash"] != content_hash(script):
        print("Stopped - the script changed after the list was made. Read the corrections again, and show the new list.")
        return 1
    try:
        for ch in pend["changes"]:
            apply_change(script, ch)
    except Stop as e:
        print("Stopped - the script changed after the list was made (%s). Read the corrections again, and show the new list." % e)
        return 1
    was_approved = script.get("status") == "approved"
    for ch in pend["changes"]:                       # a picture taken away with a reason waits on the expert's sign-off
        if isinstance(ch, dict) and str(ch.get("picture_removed_why") or "").strip():
            script.setdefault("pictures_removed", []).append(
                {"screen": str(ch.get("field") or ch.get("screen") or "").split(".")[0], "why": str(ch["picture_removed_why"]).strip()})
    if pend["changes"]:
        script["status"] = "draft"
        if script.get("approved_hash"):             # 2.49.2 (F9): what changed since the approval - approve checks only that
            log = script.setdefault("since_approval", [])
            log += [e for e in map(change_entry, pend["changes"]) if e not in log]
    save(p["script"], script)
    proposed_by = pend.get("proposed_by") or NOT_STATED
    confirmed_by = (confirmed_by or "").strip() or NOT_STATED
    append_feedback(course, script, pend["changes"], {"word": "Word file", "pdf": "PDF", "chat": "chat"}.get(pend["source"], pend["source"]),
                    proposed_by, confirmed_by)
    os.makedirs(p["old"], exist_ok=True)
    if os.path.isfile(p["docx"]):
        shutil.move(p["docx"], archive_name(p["old"], "%s_SCRIPT" % mid(module), ".docx"))
    pend["confirmed_by"], pend["applied_on"] = confirmed_by, date.today().isoformat()
    save(p["pending"], pend)
    os.replace(p["pending"], archive_name(p["old"], "%s.applied" % mid(module), ".json"))
    render(course, module, quiet=True)
    print("Applied %d change(s), logged in FEEDBACK_LOG.md, and made a fresh review page and Word file.%s%s"
          % (len(pend["changes"]), " The module is back to draft: it needs the operator's \"next\" again." if was_approved and pend["changes"] else "",
             ("\n  %d comment(s) and note(s) were NOT applied - they are instructions, not edits. Propose the change for "
              "each (content_script.py propose), show it, and apply it when the operator confirms." % len(asked)) if asked else ""))
    return 0


def cmd_discard(course, module):
    p = paths(course, module)
    if not os.path.isfile(p["pending"]):
        print("Nothing is waiting - there is nothing to discard.")
        return 0
    os.makedirs(p["old"], exist_ok=True)
    os.replace(p["pending"], archive_name(p["old"], "%s.discarded" % mid(module), ".json"))
    print("Discarded - the list of understood changes was not applied. The script is unchanged.")
    return 0


def unattended_signer(course):
    """the one approval an unattended run may record (L70): the expert's own Ready, signed by name in the training
    app's editor and pulled into pedagogy_review.json - "<name> (Ready in editor)". None when there is none."""
    if os.environ.get("NOVIKONTAS_TRIAL") == "1" and os.path.isfile(os.path.join(workspace.master_of(course), "FACTORY_TRIAL.json")):
        return "Factory trial"                 # a factory trial (factory_trial.py) has no expert; it signs its own STOPs
    rev = workspace.claude_path(course, "pedagogy_review.json")
    data = (load(rev) if os.path.isfile(rev) else {}) or {}
    by = (data.get("ready") or {}).get("by", "").strip()
    rows, answered = unanswered(data)
    # a Ready over rows nobody answered is not a review (GAS BASIC: Ready with 0 of 124 rows answered approved every script)
    return "%s (Ready in editor)" % by if by and rows and not answered else None


def unanswered(rev):
    """(rows, [module/topic not answered]) - every topic row of the experts' documents, and the ones the expert gave no
    answer on: no OK, no note, no decision of their own"""
    rows, left = 0, []
    for n, m in sorted(((rev or {}).get("modules") or {}).items()):
        for i, x in sorted(((m or {}).get("rows") or {}).items()):
            rows += 1
            if not (x.get("expert_review") or x.get("expert_notes") or ((x.get("proposed") or {}).get("expert"))):
                left.append("%s/%s" % (n, i))
    return rows, left


def cmd_approve(course, module, by, despite=False):
    p = paths(course, module)
    signer = unattended_signer(course) if os.environ.get("NOVIKONTAS_AUTO_BUILD") == "1" else None
    if signer and by != signer:
        # the run has its signer: the refusal names it, not the expert's Ready (a factory trial's writers were told the
        # expert had left every row unanswered, which hid the script's own findings)
        print("Not approved - an unattended run approves with --by \"%s\" only." % signer)
        return 1
    if os.environ.get("NOVIKONTAS_AUTO_BUILD") == "1" and not signer:
        rp = workspace.claude_path(course, "pedagogy_review.json")
        rows, left = unanswered(load(rp) if os.path.isfile(rp) else {})
        why = ("the expert pressed Ready with %d of %d topic rows unanswered (%s%s) - a Ready is a review only when every row "
               "has the expert's answer" % (len(left), rows, ", ".join(left[:6]), " ..." if len(left) > 6 else "")) if left else \
            "nobody pressed Ready"
        print("Not approved - an unattended run approves only with the expert's own Ready from the editor: %s. "
              "Build --draft and say which scripts wait (script/GUIDE.md §4)." % why)
        return 1
    script = load(p["script"])
    if os.path.isfile(p["pending"]):
        print("Not approved - there are understood changes waiting. Apply them (after the operator confirms) or discard them first.")
        return 1
    probs = validate(script)
    if probs:
        print("Not approved - the script still has problems:\n" + "\n".join("  - " + x for x in probs))
        return 1
    must = blocking(all_findings(script, course))
    # 2.49.2 (F9): a script approved before the ILO map and sources rules (2.42.0), changed in a way that does not touch what those
    # rules read (a picture, a word), is not held to them again - they stay suggestions. A new approval is checked in full.
    ilo = ilo_findings(course, script)
    lenient = approved_before_ilo_rules(script) and not touches_ilo_rules(script.get("since_approval"))
    if lenient and ilo:
        must = [f for f in must if f not in ilo]
        print("  %d finding(s) of the ILO map and sources check stay suggestions: this script was approved before those rules (2.42.0) "
              "and nothing changed since touches Sub-ILO tags, the sources or the screens. They are on the review page." % len(ilo))
    chosen = design_choices.load(course)                     # L26: a design rule the operator chose against stops nothing
    waived = [f for f in must if any(f["rule"].startswith(pre) and rule in chosen for rule, pre in DESIGN_FINDINGS.items())]
    must = [f for f in must if f not in waived]
    for f in waived:
        print("  %s: %s - %s" % (f["where"], f["detail"], design_choices.label(chosen[next(r for r, pre in DESIGN_FINDINGS.items() if f["rule"].startswith(pre))])))
    if must and not despite:
        print("Not approved - the checks found %d thing(s) that must be fixed first:\n%s\n\n"
              "  Fix them in the script (propose, confirm, apply) - or, if the operator has read them and wants the\n"
              "  script as it is (L26), approve with --despite-findings; that decision is recorded with the approval."
              % (len(must), "\n".join("  - %s%s: %s" % (f["where"], (", " + f["field"]) if f["field"] else "", f["detail"]) for f in must)))
        return 1
    script["approved_despite_findings"] = [dict(f, date=date.today().isoformat()) for f in must] if must else []
    signed = expert_list(course, script)                     # the approval signs the expert's list (knowledge/rules.json)
    script["expert_signoff"] = [{"rule": f["rule"], "where": f["where"], "detail": f["detail"], "by": by,
                                 "date": date.today().isoformat()} for f in signed]
    for f in signed:
        print("  signed off by %s: %s - %s" % (by, f["where"], f["detail"]))
    script.pop("pictures_removed", None)                     # signed with this approval
    script.update({"status": "approved", "approved_by": by, "approved_on": date.today().isoformat(), "approved_hash": content_hash(script),
                   "based_on": course_gate.basis(course, script.get("module"))})
    script.pop("since_approval", None)
    if not lenient or not ilo:                       # the ILO map and sources rules were checked in full (or the script meets them)
        script["approved_checks"] = sorted(set(script.get("approved_checks") or []) | {ILO_CHECK})
    save(p["script"], script)
    render(course, module, quiet=True)
    print("Module %s's script is approved by %s. The slides built from it must say exactly this (check_script_match.py)." % (script["module"], by))
    return 0


def basis_changes(course, script):
    """what changed under an approved script since it was approved (course_gate.basis): [] when nothing, None for a
    script approved before "based_on" was recorded"""
    b = script.get("based_on")
    return course_gate.basis_changes(course, script.get("module"), b) if isinstance(b, dict) else None


BASIS_NOTE = ("  note: this script was approved before the factory recorded what it was written against (\"based_on\") - a "
              "change to its Sub-ILOs or the outcome review since then is not seen. Approve it again to record it.")


def cmd_status(course, module):
    p = paths(course, module)
    script = load(p["script"])
    ok = script.get("status") == "approved" and script.get("approved_hash") == content_hash(script)
    print("Module %s: %s%s" % (script.get("module"), "approved by %s on %s" % (script.get("approved_by"), script.get("approved_on")) if ok else "draft - not approved",
                               "; understood changes are waiting for confirmation" if os.path.isfile(p["pending"]) else ""))
    if ok:
        ch = basis_changes(course, script)
        if ch:
            print(course_gate.basis_message(script.get("module"), ch, "built"))
            return 1
        if ch is None:
            print(BASIS_NOTE)
    return 0 if ok else 1


def note_lines(text):
    """Instructor notes one line each (Say:, Ask:, Show: ...) - '- ' added where the line has none."""
    out = []
    for x in (text or "").split("\n"):
        x = x.strip()
        if x:
            out.append(x if x.startswith(("- ", "* ")) else "- " + x)
    return out


def instructor_notes_md(script):
    """The module's instructor notes as the instructor's panel shows them (owner, 2026-09-30, 2.18.1): the
    labelled lines per slide (theory-rules.json "notes"), the OPEN TASK prompt at every task - in the course language, and never on a slide.
    Made from the content script, so the approved script stays the one source."""
    slide_no, sets, set_of = plan_of(script)
    ok = script.get("status") == "approved" and script.get("approved_hash") == content_hash(script)
    total = sum(minutes(s) for s in script.get("screens", []) if s.get("kind") in INSTRUCTOR)
    o = ["# Module %s · %s — instructor notes" % (script.get("module"), script.get("title", "")), "",
         "<!-- Made from the content script (working_claude/script/%s.json) by content_script.py. It is shown on the "
         "instructor's panel, never on a slide. Corrections go through the review Word file or the chat, not "
         "this file. -->" % mid(script.get("module")), "",
         "%s · %g min" % ("Approved by %s on %s" % (script.get("approved_by"), script.get("approved_on")) if ok else "Draft - not yet approved", total), ""]
    for s in script.get("screens", []):
        k = s.get("kind")
        if k not in INSTRUCTOR:
            continue
        o.append("## Slide %d · %s · %g min" % (slide_no[s["id"]], s.get("title", ""), minutes(s)))
        if k == "task-slide":
            st = set_of.get(s.get("opens"))
            if st:
                o.append("**OPEN TASK** → %s, %d question%s, on every trainee tablet." % (
                    {"self-check": "Self-check %s" % st.get("no", ""), "module-check": "Module check",
                     "final": "Final assessment"}[st["kind"]], len(st["questions"]), "" if len(st["questions"]) == 1 else "s"))
        o += note_lines(s.get("notes"))
        o.append("")
    return "\n".join(o).rstrip() + "\n"


def render(course, module, quiet=False):
    p = paths(course, module)
    script = load(p["script"])
    probs = validate(script)
    os.makedirs(p["rdir"], exist_ok=True)
    io.open(p["review"], "w", encoding="utf-8", newline="\n").write(render_html(course, script))
    render_docx(course, script, p["docx"])
    os.makedirs(os.path.dirname(p["notes_md"]), exist_ok=True)
    io.open(p["notes_md"], "w", encoding="utf-8", newline="\n").write(instructor_notes_md(script))
    tw = to_write(script)
    for s in script.get("screens", []):          # a written screen keeps no skeleton hint
        if "to_write" in s and s.get("id") not in tw:
            del s["to_write"]
    script["docx_hash"] = content_hash(script)
    save(p["script"], script)
    if not quiet:
        print("Ready for the operator:\n    %s   (opens in the browser, prints to PDF)\n    %s   (Word - correct it here)"
              "\n    %s   (the instructor's panel - short notes per slide, never on a slide)"
              % (p["review"], p["docx"], p["notes_md"]))
        print_findings(course, script, probs)
    return 1 if probs else 0


def print_findings(course, script, probs):
    """every check's findings, as render prints them -> the number of must-fixes (the shape problems counted)"""
    if probs:
        print("\nThe script still has problems - fix them before showing it:\n" + "\n".join("  - " + x for x in probs))
    must = len(probs)
    wait = bool(to_write(script))
    for head, found in finding_groups(script, course):
        found = [f for f in found if not (wait and f.get("rule") in WAIT_FOR_WORDS)]
        if found:
            print("\n%s found %d thing(s) - they are at the top of the review page and the Word file:" % (head, len(found)))
            for f in found:
                must += f["level"] == FAIL
                print("  - [%s] %s%s: %s%s" % ({FAIL: "must fix", EXPERT: "expert sign-off"}.get(f["level"], "note"), f["where"],
                                              (", " + f["field"]) if f["field"] else "", f["detail"],
                                              (" - use instead: " + f["fix"]) if f["fix"] else ""))
    sp = split_of(script)
    if sp["total"] and str(script.get("module")).lower() != "final":
        print("\nPlain theory %g min, active %g min (%.0f %% active; the aim is %.0f %%)." % (
            sp["plain"], sp["total"] - sp["plain"], 100 * sp["share"], 100 * sp["target"]))
        for k, kw in sp["findings"]:
            print("  - [suggestion] " + T(script, k, **kw))
    bm = bloom_of(course, script)
    sug = [(k, kw) for k, kw in bm["findings"] if k != "b_q_below"]        # the questions check says it (t_level_below)
    if sug:
        print("\nThe Bloom map has %d suggestion(s) - on the review page, they never stop the module:" % len(sug))
        for k, kw in sug:
            print("  - " + bloom_map.T(bm["lang"], k, **kw))
    return must


def cmd_check(course, module):
    """the findings render prints, with nothing written: no review page, no Word file, the script's JSON untouched - for
    the writer's fixing rounds. Exit 1 while a must-fix is open."""
    script = load(paths(course, module)["script"])
    must = print_findings(course, script, validate(script))
    print("\n%s" % ("%d must-fix(es) open." % must if must else "No must-fix open - render it for the operator."))
    return 1 if must else 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("render", "check", "read", "propose", "apply", "discard", "approve", "status", "readiness", "preflight"):
        s = sub.add_parser(name)
        s.add_argument("course")
        s.add_argument("--module", required=True)
        if name == "preflight":
            s.add_argument("--slides", help="the changed slides for the fit check, s05,s10 (default: every slide)")
            s.add_argument("--no-fit", action="store_true", help="the script rules only, no fit check")
        if name == "readiness":
            s.add_argument("--record", help="the cold trainee's findings, a JSON list (agents/task-readiness.md)")
        if name == "read":
            s.add_argument("--docx"); s.add_argument("--pdf")
        if name == "propose":
            s.add_argument("--changes", required=True)
            s.add_argument("--proposed-by", help="who proposed these changes - the operator's own words, or the agent (default: not stated)")
        if name == "apply":
            s.add_argument("--confirmed", action="store_true")
            s.add_argument("--confirmed-by", help="who read the list and said yes - the operator's name (default: not stated)")
        if name == "approve":
            s.add_argument("--by", required=True)
            s.add_argument("--despite-findings", action="store_true",
                           help="the operator read the findings and wants the script as it is")
    a = ap.parse_args(argv)
    a.course = workspace.work_folder(a.course)
    if not os.path.isfile(paths(a.course, a.module)["script"]):
        print("Stopped - there is no content script for module %s yet:\n    %s" % (a.module, paths(a.course, a.module)["script"]))
        if course_gate.problems(a.course, a.module):        # say what comes first, before anyone writes one (2.42.0)
            print("\n" + course_gate.stop_message(a.module, course_gate.problems(a.course, a.module)))
        return 2
    if a.cmd in ("render", "approve"):                      # 2.42.0 - the approved ILO map and the KB decision come first
        script = load(paths(a.course, a.module)["script"])
        approved = script.get("status") == "approved" and script.get("approved_hash") == content_hash(script)
        probs = course_gate.problems(a.course, a.module) if (a.cmd == "approve" or not approved) else []
        if probs:
            print(course_gate.stop_message(a.module, probs, "started" if a.cmd == "render" else "approved"))
            return 2
        ch = basis_changes(a.course, script) if a.cmd == "render" and approved else []
        if ch:
            print(course_gate.basis_message(script.get("module"), ch, "rendered"))
            return 2
        if ch is None:
            print(BASIS_NOTE)
    return {"render": lambda: render(a.course, a.module), "check": lambda: cmd_check(a.course, a.module), "read": lambda: cmd_read(a.course, a.module, a.docx, a.pdf),
            "propose": lambda: cmd_propose(a.course, a.module, a.changes, a.proposed_by),
            "apply": lambda: cmd_apply(a.course, a.module, a.confirmed, a.confirmed_by),
            "discard": lambda: cmd_discard(a.course, a.module),
            "approve": lambda: cmd_approve(a.course, a.module, a.by, a.despite_findings), "status": lambda: cmd_status(a.course, a.module),
            "readiness": lambda: cmd_readiness(a.course, a.module, a.record),
            "preflight": lambda: __import__("preflight").main(a.course, a.module, a.slides, not a.no_fit)}[a.cmd]()


if __name__ == "__main__":
    sys.exit(main())
