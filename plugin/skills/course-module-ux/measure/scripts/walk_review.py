#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""walk_review - "walk it like a trainee": the deck's stops and the task pages' questions looked at together, by an AI
reviewer, before a module is done.

THE VISUAL REVIEW (the default - one contact sheet a module):
    python walk_review.py sheet <course> --module N
    python walk_review.py sign-visual <course> --module N --review visual.json --built-by "<who built it>"
    python walk_review.py order <course>        (1 when a module was built after one that had no clean visual review)
    python walk_review.py seen <course>         (working_claude/SEEN_IN_EARLIER_MODULES.md; sign-visual keeps it current)
  sheet makes the module's contact sheet (every slide at its last stop, every task page's first question and last
  screen; twelve tiles a picture) for variety and rhythm, and visual_brief.md: the units to judge, each with its own
  picture at full size (every hard gate is judged there, never on a tile), gates 5, 6 and 9 as the fails (gate 9: the
  same point twice, a half-empty slide, an obvious answer, callouts that match nothing, a wrong-subject photo; variety and
  picture first too when the deck has three slides of one layout in a row or too many words-only slides), the rest as
  notes. Only the units with no verdict for what they show now are judged (--all: every one). A module with AI pictures (a record with generated: true) has them marked on the sheet
  ("AI picture - human check") and listed in the brief; neither sign-visual nor verify passes it until a person who did not
  build, fix or review it has looked and recorded it:
    python walk_review.py ai-check <course> --module N --by "<name>" [--built-by "<who built it>"]
  (MNN_ai_check.json: the name, the date, how it was run, and each picture's hash - a changed picture needs a new look).
  sign-visual signs the reviewer's {reviewed_by, notes, fails: [{unit, gate, what}], fixed_by_reviewer: [{unit, kind, what}]}
  (kind: line colour / picture height / contrast / label position - the trivial findings the reviewer fixed itself in the
  build sheet or a drawn asset, never words or the script; recorded, never a fail) as the walk review of every unit on the sheet, so verify, accept and reopen below work on it unchanged; the notes go to
  working_claude/_build/MNN_visual_notes.json.

THE STOP-BY-STOP WALK (a slide at a time - only when a module's sheet raised a question it cannot settle):
    python walk_review.py prepare <course> --module N [--slides s03,s07,<task page>] [--stale]
    python walk_review.py walk-tasks <course> --module N
    python walk_review.py faults  <course> --module N
    python walk_review.py sign   <course> --module N --review reviewer.json --built-by "<who built it>" [--built-by "<who fixed it>"]
    python walk_review.py verify  <course> --module N
    python walk_review.py accept  <course> --module N --by "<operator>" --why "<why it can ship>" [--slides s04]
    python walk_review.py reopen  <course> --module N --by "<operator>"

<course> is the course root (the folder build_module.py takes) or its course\\ folder. --module is a number or "final". The
final assessment has ONE name, FINAL, whether it is asked for as "final" (the build)
or by the number of the folder that holds it (the portal walks the folders): canon().

WHY (operator Aleksis Vejs, 2026-11-09, after the Project Management review): the checks measure fit and overflow; they never
look at the slides the way a trainee does - a drawing that never moves, an empty chart, a picture that says the opposite of
the lit line all passed. fit_gate.py walks the deck (Start, every Next) and, at 1280x800 only, saves each stop as a full-size
picture with walk.json (the lit line's text, the room's question / its answer, the figure's signature, and each slide's
fingerprint as the walk began) into working_claude/_build/walk/MNN/. This script turns them into something a reviewer can
judge several slides at once:

  prepare  one CONTACT SHEET per slide (all its stops in a numbered grid) -> walk/MNN/sheets/sNN.png, sheets/manifest.json
           (each sheet's slide fingerprint) and walk/MNN/review_brief.md: the sheets in batches of up to 4 slides, each
           slide's stop texts and its figure's why / why_text, and the RUBRIC. --stale: only the slides with no verdict for
           what they show now (never reviewed, changed since, or reopened by the operator) - after a fix that is the changed
           slides alone. Refused when the pictures are older than the deck. Needs Pillow (python -m pip install pillow).
  faults   the walk faults a machine can see, from the stops' pictures and walk.json: a Next that changes nothing (the
           stop's picture is the one before it), a figure panel with nothing drawn in it at a stop. The build lists them
           as must-fix (before any reviewer), and prepare lists them in the brief so no reviewer spends a look on them.
           A slide whose last stop leaves its lower half empty is not here: audit_compose.js (emptyBody) judges it.
  sign     the reviewer's answer {"reviewed_by": "...", "slides": {"s03": {"ok": true, "fails": []}}} ->
           working_claude/_build/MNN_walk_review.json: who built and fixed the module, who reviewed it, the round, and for
           every slide its verdict with the fingerprint of the sheet the reviewer SAW (the manifest's, never the deck's at
           sign time). Refused: a slide with no sheet, a sheet older than the walk or the deck, an "ok" that is not true or
           false, a reviewer whose name is a builder's or a fixer's. A slide that already has a verdict for what it shows
           now keeps it - a verdict is replaced only once the slide changes, or the operator reopens it.
  verify   exit 0 only when EVERY slide of the deck has a verdict for what it shows NOW and no fail is open. Exit 1
           otherwise: missing / stale (names the changed slides only) / incomplete / failing.
  accept   the operator lets fails stand: recorded on each slide with who, when, why and how the command was run. A slide
           that changes afterwards needs its review again - the accept was for what the reviewer saw.
  reopen   the operator has the leftovers fixed after all: the two rounds start again, and the open slides may be reviewed
           again as they are.

ONE SLIDE, ONE FINGERPRINT - the same one the audits use (course-factory/scripts/check_cache.py): the slide's own markup, its
place in the deck, the deck around the slides, every file of the module's assets\\ but the pictures (stylesheets, gb_*.js,
kit_parts.js, kit3d_parts.js ...) and every file the slide names (its photographs, a 3D scene). A fix to one slide leaves
every other slide's verdict standing; a changed stylesheet or script makes them all stale; a replaced photograph makes the
slides that show it stale.

THE TASK PAGES ARE WALKED TOO (operator Aleksis Vejs, 2026-11-10: "add trainee task pages as well"). Every page of
tasks\\ and assessment\\ (self-checks, the module check, the final assessment - never an answer key) is answered like a
trainee by review_sheets.mjs --walk-dir, which saves into walk/MNN/tasks/<page>/ each question as asked at 1280 x 800 and at
1024 x 768, answered wrong and checked (its tap areas outlined), answered right and checked - and the page's last screen
after each run, once a group of trainees - with tasks.json. One verdict covers one UNIT: a slide ("s03"), a question of a
task page ("<page>.<question>") or a page's last screen ("<page>.result"). A task page has ONE fingerprint for all of its
units - the page and every file it loads (check_cache.py's, the audits' own) - written by stamp_tasks() before the page is
walked: a changed page makes its own questions stale and no other page's, and no slide's. A task page never walked is a unit
with no picture: verify fails it. Its questions are judged by TASK_RUBRIC. Everything else - the sheets a reviewer saw, the
two rounds, the accept, who may sign - is the same machinery; "slide" below also stands for a task-page unit.

TWO ROUNDS AT MOST. The first review, one fix, the review of what the fix changed - then no third: what still fails is the
operator's, listed with its slide and stop (accept, or reopen). sign refuses a third round, and a fail on a slide that was
renamed or removed still counts toward it.

WHO IS WHO is an honour system the factory records, not one it can enforce: the reviewer is an AI agent that did not build
or fix the module, the accept and the reopen are the operator's own decisions. sign refuses a reviewer named like a builder
or a fixer; accept and reopen refuse a builder's, a fixer's or a reviewer's name and record whether they were typed in a
terminal or run by a session. In the whole-course workflow the reviewer is the walk judge (one a module, reading the sheets
a batch at a time - orchestration/workflows/build_course.js); in a single session compile/GUIDE.md 2i and fix/GUIDE.md say
how: one Sonnet subagent per batch of up to 4 contact sheets (several images in one look), returning the reviewer JSON.
"""
from __future__ import annotations

import argparse
import glob
import hashlib
import json
import math
import os
import re
import sys
from datetime import date

HERE = os.path.dirname(os.path.abspath(__file__))
FACTORY_SCRIPTS = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(HERE))), "course-factory", "scripts")
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

BATCH = 4
MAX_ROUNDS = 2
SALT = "walk"       # the walk's part of a fingerprint: no checker script is in it - a factory update is no change of a slide
RUBRIC = [
    "Something visibly changes on each Next (the lit line, the figure, the question or its answer) - a stop that looks like the one before it is a fail. A slide whose words all show at once, with no Next to press, is correct: do not ask for its lines to be stepped.",
    "The picture shows what the lit line says (a bar rises when the line says it rises; the highlighted part is the part named).",
    "Nothing is empty, hidden, cut, duplicated or contradictory - an empty chart or axis, a label off the edge, the same thing drawn twice, a figure that says one thing while the words say another.",
    "A trainee would know what to do / what the slide teaches - the slide has one point and it is readable from the sheet.",
    "The drawing has a reason and serves it - its why / why_text (below) is what the trainee sees change or see; a drawing that is decoration, or a 3D model of a flat idea, fails.",
    "The answer / reveal is visible when it should be and does not cover the figure.",
    "Nothing on screen is the factory's instead of the trainee's - a file path, a drive letter, a placeholder, a credit line that is cut or lies over the picture.",
    "The picture is the thing the words name, and a seafarer would not call it wrong - another instrument, part or place than the slide names, a part drawn where it cannot be, a pipe or label ending on nothing.",
]
TASK_RUBRIC = [
    "The question and every choice are readable and whole at 1280 x 800 (picture 1) and at 1024 x 768 (picture 2) - nothing cut, overlapping, off the edge or too small to read; every line and label of a drawing stands out from what is behind it, and no leader line runs through words.",
    "The picture is the one the question is about - the instrument, part or place the words name, drawn so that a seafarer would not call it wrong (a part where it cannot be, a pipe or label ending on nothing) - and its tap areas / drop zones (the pink dashes of picture 3) sit on the right parts: each covers the whole thing it stands for; an area on nothing, on the wrong part, or two areas on one part is a fail.",
    "The feedback after Check says which it was and explains (why it is right, or what to look at again; after a wrong answer the right one is marked on the right thing) and does not hand over the answer of a later question of the same page (each page's questions are listed below, in order).",
    "Nothing a trainee needs is under the Check bar or below the screen - the last choice, the lower part of the picture, a drop zone.",
    "A trainee with zero tablet experience can do it: tap and drag only, big controls well apart, and the screen says what to do (L42).",
    "The page's last screen (<page>.result) is the last screen: the trainee's own score, and no way onward to another task or back into the questions (L27, L45). A blind page (the final assessment) does not tell right from wrong after a question, by design - that alone is no fail.",
    "Nothing on screen is the factory's instead of the trainee's - a file path, a drive letter, a placeholder, a question's id, a note to the builder.",
]


def mid(module):
    return "FINAL" if str(module).lower() == "final" else "M%02d" % int(module)


def _work(course):
    """the course's work folder: the course root (the master folder, as build_module.py takes it) or its course\\ folder"""
    if FACTORY_SCRIPTS not in sys.path:
        sys.path.insert(0, FACTORY_SCRIPTS)
    import workspace
    return workspace.work_folder(course, create=False)


def build_dir(course):
    p = os.path.join(_work(course), "working_claude", "_build")
    if os.path.isdir(p):
        return p
    for old in (os.path.join(_work(course), "_build"), os.path.join(_work(course), "_factory", "_build")):
        if os.path.isdir(old):
            return old
    return p


def _deck_in(folder):
    for n in (os.path.join("presentation", "index.html"), "module.html", "index.html"):
        if folder and os.path.isfile(os.path.join(folder, n)):
            return os.path.join(folder, n)
    return None


def _numbered(course, n):
    """modules\\module01, else modules\\M01_<title>, else modules\\m1 - the folder fix.py also finds"""
    mods = os.path.join(_work(course), "modules")
    for pat, rx in (("module[0-9][0-9]", r"module(\d+)$"), ("M[0-9][0-9]_*", r"M(\d+)_"), ("m[0-9]*", r"m(\d+)$")):
        for d in sorted(glob.glob(os.path.join(mods, pat))):
            m = re.match(rx, os.path.basename(d))
            if m and os.path.isdir(d) and int(m.group(1)) == n:
                return d
    return None


def holds_final(folder):
    """the folder's deck is the final assessment's (its block is FINAL...) - the rule compile_module.module_folder finds
    the final by"""
    deck = _deck_in(folder)
    try:
        with open(deck, encoding="utf-8", errors="replace") as f:
            return 'data-block="FINAL' in f.read()
    except (OSError, TypeError):
        return False


def canon(course, module):
    """one name for one module -> "final" or its number. The final assessment is "final" however it is asked for: by name
    (the build: --module final) or by the number of the folder that holds it (the portal and fix.py go by folder)"""
    m = str(module).strip().lower()
    if m == "final":
        return "final"
    n = int(m)
    return "final" if holds_final(_numbered(course, n)) else n


def walk_dir(course, module):
    return os.path.join(build_dir(course), "walk", mid(canon(course, module)))


def review_file(course, module):
    return os.path.join(build_dir(course), "%s_walk_review.json" % mid(canon(course, module)))


def manifest_file(course, module):
    return os.path.join(walk_dir(course, module), "sheets", "manifest.json")


def module_dir(course, module):
    """the module's folder; for the final assessment the folder whose deck is the final's"""
    module = canon(course, module)
    if module != "final":
        return _numbered(course, module)
    mods = os.path.join(_work(course), "modules")
    found = [d for pat in ("module[0-9][0-9]", "M[0-9][0-9]_*", "m[0-9]*") for d in sorted(glob.glob(os.path.join(mods, pat)))
             if os.path.isdir(d)]
    return next((d for d in found if holds_final(d)), None)


def deck_file(course, module):
    return _deck_in(module_dir(course, module))


STAMP = re.compile(r"\b20\d\d-\d\d-\d\d[T ]\d\d:\d\d(?::\d\d)?(?:\.\d+)?(?:Z|[+-]\d\d:?\d\d)?")
COMMENT = re.compile(r"<!--.*?-->", re.S)


def deck_sha256(path):
    """the deck's markup alone, ignoring HTML comments and build timestamps - what a review signed before the fingerprints
    was signed for. Nothing new is signed with it"""
    with open(path, encoding="utf-8") as f:
        text = STAMP.sub("", COMMENT.sub("", f.read()))
    return hashlib.sha256(re.sub(r"\s+", " ", text).encode("utf-8")).hexdigest()


def _check_cache():
    if FACTORY_SCRIPTS not in sys.path:
        sys.path.insert(0, FACTORY_SCRIPTS)
    import check_cache
    return check_cache


def fingerprints(path):
    """-> (the whole deck's fingerprint, {slide id: fingerprint}, [slide ids in the deck's order]) - check_cache.py's
    fingerprint, the one the audits skip a clean slide by. A deck with no slide of its own id has the whole's alone"""
    cc = _check_cache()
    fps = cc.fingerprints(path, True, SALT)
    each, order = {}, []
    for name, fp in fps or []:
        m = re.match(r"slide \d+ \((.+)\)$", name)
        if m and m.group(1) not in each:
            each[m.group(1)] = fp
            order.append(m.group(1))
    if fps:
        return cc.sha(*[fp for _, fp in fps]), each, order
    page = cc.fingerprints(path, False, SALT)
    return (page[0][1] if page else cc.sha(cc.read(path))), each, order


def walk_stamp(deck):
    """what fit_gate.py writes into walk.json as the walk BEGINS: each slide's fingerprint and the whole deck's - so a
    picture of an older slide, or of a deck that changed while it was walked, is told from a picture of this one"""
    whole, each, _ = fingerprints(str(deck))
    return {"fingerprints": each, "deck": whole}


def _id(name):
    return re.sub(r"[^\w-]+", "_", str(name), flags=re.ASCII)


SIM_PAGE = re.compile(r"sim\d+_", re.I)   # a simulator task: no questions to answer; review_sheets.mjs skips it too


def task_pages(folder):
    """{page id: {"file": "tasks/x.html", "fingerprint": ...}} - every task page of a module folder as it is now: tasks\\
    and assessment\\, never an answer key or a simulator task (the pages review_sheets.mjs answers). The fingerprint is check_cache.py's for a
    page: the page and every file it loads"""
    cc, out = _check_cache(), {}
    for sub in ("tasks", "assessment"):
        for p in sorted(glob.glob(os.path.join(folder or "", sub, "*.html"))):
            base = os.path.basename(p)
            if "answer_key" in base.lower() or SIM_PAGE.match(base):
                continue
            pid = _id(os.path.splitext(base)[0])
            fp = cc.fingerprints(p, False, SALT)
            out[sub + "_" + pid if pid in out else pid] = {"file": sub + "/" + base,
                                                           "fingerprint": fp[0][1] if fp else cc.sha(SALT, cc.read(p))}
    return out


DEBRIEF_PAGE = re.compile(r"""data-reveal\s*=\s*["']?debrief\b""")
DEBRIEF_NOTE = ("debrief page: the right answer is withheld by design; judge that the wrong-answer reason is readable and says what "
                "to look at again")


def debrief_pages(folder, pages):
    """{page id} of the task pages that withhold the right answer by design (data-reveal="debrief"): the tablet never shows it,
    so a reviewer must not fail the page for not showing it"""
    out = set()
    for pid, e in pages.items():
        try:
            with open(os.path.join(folder or "", *e["file"].split("/")), encoding="utf-8", errors="replace") as f:
                if DEBRIEF_PAGE.search(f.read()):
                    out.add(pid)
        except OSError:
            pass
    return out


def page_named(pages, name):
    """the id of the task page a name stands for - its id, its file (tasks/x.html) or the file's name - or None"""
    f = str(name).replace("\\", "/")
    return name if name in pages else next((p for p, e in pages.items() if f in (e["file"], e["file"].split("/")[-1])), None)


def touches_tasks(pages, names):
    """the names (fix.py check --slides) reach a task page: none given, a page, or one of its questions"""
    return bool(pages) and (not names or any(page_named(pages, n) or str(n).split(".")[0] in pages for n in names))


def stamp_tasks(course, module):
    """-> the module's walk folder, with tasks_stamp.json in it: each task page's id and its fingerprint as its walk
    BEGINS. review_sheets.mjs --walk-dir copies them into tasks.json beside the pictures it takes, so a picture of an older
    page is told from a picture of this one"""
    wdir = walk_dir(course, module)
    save_json(os.path.join(wdir, "tasks_stamp.json"), {"pages": task_pages(module_dir(course, module))})
    return wdir


def walk_tasks(course, module):
    """-> (exit code, output). The module's task pages walked now: stamped, then answered and photographed by
    review_sheets.mjs (0 walked and every answer graded as expected, 1 an answer graded wrongly, 2 could not run). A page
    unchanged since it was walked clean keeps its pictures"""
    import subprocess
    folder = module_dir(course, module)
    if not folder:
        return 2, "walk_review: no module folder for %s" % mid(canon(course, module))
    wdir = stamp_tasks(course, module)
    r = subprocess.run(["node", os.path.join(HERE, "review_sheets.mjs"), folder, wdir, "--tasks-only", "--walk-dir=" + wdir],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r.returncode, ((r.stdout or "") + (r.stderr or "")).strip()


def load_json(p, default=None):
    try:
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def save_json(p, data):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8", newline="\n") as f:
        json.dump(data, f, indent=1, ensure_ascii=False, sort_keys=True)


def figure_why(course, module):
    """{slide id: (why, why_text)} from the module's build sheet (kit figure, kit3d model or custom figure)"""
    name, out, named = mid(canon(course, module)), {}, {}
    for d in (os.path.join(_work(course), "working_claude", "script"), os.path.join(_work(course), "script")):
        b = load_json(os.path.join(d, name + ".build.json"))
        if b:
            for sid, e in (b.get("screens") or {}).items():
                if isinstance(e, dict) and "figure" in e:
                    named[sid] = os.path.basename(str(e.get("figure") or ""))
                if isinstance(e, dict) and (e.get("why") or e.get("why_text")):
                    out[sid] = (e.get("why", ""), e.get("why_text", ""))
            break
    # the reason may live in the figure's own spec (figures/MNN/sNN.kit.json, .kit2d.json, .kit3d.json). 2.137.6 - only the
    # spec the build sheet names: an old sNN.kit.json left beside the sNN.kit2d.json that replaced it gave the reviewer the
    # old drawing's purpose (IT course M04 s08 "entry points"), and a slide whose drawing was taken off still "declared" one
    figs = os.path.join(_work(course), "working_claude", "figures", name)
    for spec in sorted(glob.glob(os.path.join(figs, "*.kit*.json")) + glob.glob(os.path.join(figs, "s*.n2d.json"))):
        base = os.path.basename(spec)
        sid = base.split(".")[0]
        if sid in named and named[sid] != base:
            continue
        s = load_json(spec) or {}
        if sid not in out and isinstance(s, dict) and (s.get("why") or s.get("why_text")):
            out[sid] = (s.get("why", ""), s.get("why_text", ""))
        elif sid not in out and isinstance(s, dict) and s.get("form") and s.get("say"):    # n2d: its form is its reason
            out[sid] = (s.get("scene") or s["form"], s["say"])
    return out


def is_open(v):
    """a slide's verdict still has a fail nobody accepted"""
    return bool(not v.get("ok") or v.get("fails")) and not v.get("accepted")


def who(name):
    return re.sub(r"[^a-z0-9]+", " ", str(name or "").lower()).strip()


def same(a, b):
    """two labels name the same agent: the same words, or one's words inside the other's ("build:1 (workflow builder)" and
    "build 1 workflow-builder agent")"""
    a, b = who(a), who(b)
    return bool(a and b and (" %s " % a in " %s " % b or " %s " % b in " %s " % a))


def _names(*given):
    out = []
    for g in given:
        for n in (g if isinstance(g, (list, tuple)) else [g]):
            n = str(n or "").strip()
            if n and not any(who(n) == who(x) for x in out):
                out.append(n)
    return out


class Deck(object):
    """a module as it is now: every slide's and every task page's fingerprint, the walk beside them and the review signed
    so far. A unit is what one verdict covers: a slide of the deck ("s03"), a question of a task page
    ("<page>.<question>"), a task page's last screen ("<page>.result") - or a task page never walked ("<page>", no picture)"""

    def __init__(self, course, module):
        self.module = canon(course, module)
        self.name = mid(self.module)
        self.path = deck_file(course, self.module)
        self.whole, self.each, self.ids = fingerprints(self.path) if self.path else ("", {}, [])
        wdir = walk_dir(course, self.module)
        self.walk = load_json(os.path.join(wdir, "walk.json"), {}) or {}
        self.stops = {}
        # 2.125.0 - a stop whose picture could not be taken (fit_gate.py records it with no file): its slide has no
        # picture a reviewer can pass it on
        self.unshot = sorted({s["slide"] for s in self.walk.get("stops", []) if not s.get("file")})
        for s in self.walk.get("stops", []):
            if s["slide"] not in self.unshot:
                self.stops.setdefault(s["slide"], []).append(s)
        self.walked = list(self.stops)                       # the deck's walked slides
        self.pages = task_pages(module_dir(course, self.module))
        self.debrief = debrief_pages(module_dir(course, self.module), self.pages)
        self.tasks = (load_json(os.path.join(wdir, "tasks.json"), {}) or {}).get("pages") or {}
        self.tasks_whole = _check_cache().sha(*[p["fingerprint"] for p in self.pages.values()]) if self.pages else ""
        self.units, self.about = {}, {}                      # unit -> its page's id; unit -> the walked question, or None
        for pid in self.pages:
            page = self.tasks.get(pid) or {}
            if not page.get("questions"):
                self.units[pid] = pid
                # a page with no graded question (a practical's bench sheet) is judged on the screens the walk shot of it;
                # with none it stays a unit with no picture, which prepare names and verify fails
                if page.get("result"):
                    self.about[pid] = None
                    self.stops[pid] = [{"slide": pid, "k": k, "file": s["file"], "title": "the page", "state": s.get("state", ""),
                                        "said": ""} for k, s in enumerate(page["result"], 1)]
                continue
            for q in page["questions"]:
                u = "%s.%s" % (pid, _id(q.get("id", "")))
                self.units[u], self.about[u] = pid, q
                ask = q["ask"] = re.sub(r"^(\d{1,2})(?=[^\d\s.])", r"\1. ", q.get("ask", ""))   # the number's badge, then the words
                self.stops[u] = [{"slide": u, "k": k, "file": s["file"], "title": ask, "state": s.get("state", ""),
                                  "said": s.get("said", "")} for k, s in enumerate(q.get("states") or [], 1)]
            # 2.125.0 - a question the walk did not show whole (review_sheets.mjs names it in "missed"; "ids" is every
            # question the page has): a unit with no picture - prepare names it, verify fails it
            shown = {q.get("id", "") for q in page["questions"]}
            for name in [m.get("id", "") for m in page.get("missed") or []] + [i for i in page.get("ids") or [] if i not in shown]:
                u = "%s.%s" % (pid, _id(name))
                self.units[u] = pid
                self.about.setdefault(u, {"id": name, "ask": ""})
                self.stops.pop(u, None)
            u = pid + ".result"
            self.units[u], self.about[u] = pid, None
            self.stops[u] = [{"slide": u, "k": k, "file": s["file"], "title": "the last screen", "state": s.get("state", ""),
                              "said": ""} for k, s in enumerate(page.get("result") or [], 1)]
        self.review = load_json(review_file(course, self.module), {}) or {}
        self.got = self.review.get("slides") or {}
        self._older = None

    def is_task(self, sid):
        return sid in self.units or ("." in sid and sid not in self.each and sid not in self.walked)

    def page_of(self, sid):
        return self.units.get(sid) or sid.split(".")[0]

    def gone(self, sid):
        """a verdict's slide, question or task page is no longer in the module"""
        return sid not in self.units if self.is_task(sid) else bool(self.ids and sid not in self.ids)

    def now(self, sid):
        if self.is_task(sid):
            return (self.pages.get(self.page_of(sid)) or {}).get("fingerprint", "")
        return self.each.get(sid, self.whole)

    def slides(self):
        """the units a review must cover: every slide of the deck (a deck with no slide of its own id: the walked ones)
        and every task page - its questions and its last screen once walked, the page itself until then"""
        return (self.ids or self.walked + self.unshot) + list(self.units)

    def expand(self, names):
        """a task page named by its id or its file (tasks/x.html, x.html) stands for all of its units"""
        out = []
        for n in names or []:
            p = page_named(self.pages, n)
            out += [u for u, q in self.units.items() if q == p] if p else [n]
        return out

    def short(self, units):
        """the units named for a person: a task page all of whose units are meant is named once"""
        out, done = [], set()
        for u in units:
            p = self.units.get(u)
            if p is None:
                out.append(u)
            elif p not in done and all(x in units for x, q in self.units.items() if q == p):
                done.add(p)
                out.append("task page " + p)
            elif p not in done:
                out.append(u)
        return out

    def walked_as(self, sid):
        """the unit's fingerprint as its walk began; None for a walk that does not say (an older factory's)"""
        if self.is_task(sid):
            return (self.tasks.get(self.page_of(sid)) or {}).get("fingerprint") or None
        fps = self.walk.get("fingerprints")
        return fps.get(sid, self.walk.get("deck")) if isinstance(fps, dict) else None

    def same_as_signed(self):
        """nothing the deck or a task page shows changed since the last sign"""
        if self.review.get("deck"):
            return self.review["deck"] == self.whole and self.review.get("tasks", self.tasks_whole) == self.tasks_whole
        return bool(self.got) and not self.stale(next(iter(self.got)))

    def stale(self, sid):
        """the unit changed after its verdict. A slide's verdict from before the fingerprints stands only for the deck it
        was signed for (its markup - the files around it were not recorded then)"""
        v = self.got[sid]
        if v.get("fingerprint") or self.is_task(sid):
            return v.get("fingerprint") != self.now(sid)
        if self._older is None:
            self._older = deck_sha256(self.path)
        return self.review.get("deck_sha256") != self._older

    def to_review(self):
        """the slides with no verdict for what they show now: never reviewed, changed since, or reopened by the operator"""
        return [s for s in self.slides() if s not in self.got or self.stale(s) or self.got[s].get("reopened")]

    def open(self, slides=None):
        slides = self.expand(slides) if slides else None
        return [s for s in self.slides() if s in self.got and is_open(self.got[s]) and (not slides or s in slides)]


def stops_by_slide(course, module):
    return Deck(course, module).stops


def to_review(course, module):
    return Deck(course, module).to_review()


def contact_sheet(stops, wdir, out_path, cols=3):
    """all of a slide's stops in a numbered grid -> out_path (needs Pillow). The number - and, for a task page, what the
    picture shows - stands in a band above its picture: on the picture it hid the screen's own first words"""
    from PIL import Image, ImageDraw, ImageFont
    ims = []
    for s in stops:
        p = os.path.join(wdir, s["file"])
        if os.path.isfile(p):
            ims.append((s["k"], re.split(r" \(| - ", s.get("state") or "")[0], Image.open(p).convert("RGB")))
    if not ims:
        return False
    w, h = max(i.width for _, _, i in ims), max(i.height for _, _, i in ims)
    cols = min(cols, len(ims))
    rows = (len(ims) + cols - 1) // cols
    pad, band = 8, 30
    sheet = Image.new("RGB", (cols * (w + pad) + pad, rows * (h + band + pad) + pad), (255, 255, 255))
    try:
        font, words = ImageFont.load_default(size=22), ImageFont.load_default(size=17)
    except TypeError:
        font = words = ImageFont.load_default()
    d = ImageDraw.Draw(sheet)
    for n, (k, state, im) in enumerate(ims):
        x, y = pad + (n % cols) * (w + pad), pad + (n // cols) * (h + band + pad)
        d.rectangle([x, y, x + 34, y + band - 1], fill=(10, 36, 99))
        d.text((x + 8, y + 3), str(k), fill=(255, 255, 255), font=font)
        while state and d.textlength(state, font=words) > w - 50:
            state = state[:-1]
        if state:
            d.text((x + 44, y + 5), state, fill=(10, 36, 99), font=words)
        y += band
        sheet.paste(im, (x, y))
        d.rectangle([x, y, x + im.width - 1, y + im.height - 1], outline=(180, 180, 180))
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    sheet.save(out_path)
    return True


# What a machine sees on the stop pictures (shares of the picture, so any width), before any reviewer looks. Measured on the IT course's walk: the
# stop a reviewer called "the same as the one before" moved 0.16 % of its pixels by under 48 levels (a card finishing its
# fade); a Next that took a highlight off one card moved 0.2 % by up to 156; the figure panel that held only its title drew
# 1 % of its area, filled it drew 7-8 %.
STEP_LUMA = 48       # a pixel whose brightness moved by more than this between two stops has changed
STEP_SHARE = 0.0002  # a Next that changes less than this share of the picture changes nothing a trainee can see
INK_LUMA = 24        # a pixel this far from its area's own background is drawn
BLANK_INK = 0.015    # a figure area with less drawn than this (its title alone is about 1 %) is blank when a later stop draws
BLANK_AFTER = 3      # at least this many times as much; a figure that never draws more is blank only under BLANK_NEVER
BLANK_NEVER = 0.003


STEP_BROAD = 0.01    # ... or more than this share of it moved by even a little (a card or the ground changing tone)


def _same(a, b):
    """two stops' pictures show the same: no visible change of any size, and no broad change of tone"""
    from PIL import ImageChops
    d = ImageChops.difference(a.convert("L"), b.convert("L"))
    area = float(max(1, a.width * a.height))
    strong = d.point(lambda v: 255 if v > STEP_LUMA else 0).histogram()[255] / area
    slight = d.point(lambda v: 255 if v > 12 else 0).histogram()[255] / area
    return strong < STEP_SHARE and slight < STEP_BROAD


def _ink(im, box):
    """the share of the figure's box (x, y, w, h as shares of the picture) that is drawn: pixels away from its background"""
    from PIL import Image, ImageChops
    w, h = im.size
    c = im.crop((round(box[0] * w), round(box[1] * h), round((box[0] + box[2]) * w), round((box[1] + box[3]) * h))).convert("L")
    if c.width < 4 or c.height < 4:
        return None
    hist = c.histogram()
    back = max(range(256), key=hist.__getitem__)
    d = ImageChops.difference(c, Image.new("L", c.size, back)).point(lambda v: 255 if v > INK_LUMA else 0)
    return d.histogram()[255] / float(c.width * c.height)


def stop_faults(stops, wdir, image_of=None):
    """[{slide, stops, kind, what}] for the deck's walked stops (walk.json's list, each with its file and, from the fit walk
    of this factory on, the box of its figure). kind "same": a stop whose picture is the one before it - Next changes nothing;
    "blank": a figure area with nothing drawn in it (an empty panel, or its title alone) at a stop"""
    from PIL import Image
    open_ = image_of or (lambda s: Image.open(os.path.join(wdir, s["file"])).convert("RGB"))
    by, out = {}, []
    for s in stops:
        if s.get("file"):
            by.setdefault(s["slide"], []).append(s)
    for sid, st in by.items():
        same, inks, pics = [], {}, {}
        for s in st:
            try:
                pics[s["k"]] = open_(s)
            except (OSError, ValueError):
                continue
        for a, b in zip(st, st[1:]):
            pa, pb = pics.get(a["k"]), pics.get(b["k"])
            if pa is not None and pb is not None and pa.size == pb.size and _same(pa, pb):
                same.append(b["k"])
        if same:
            out.append({"slide": sid, "stops": same, "kind": "same",
                        "what": "the picture is the same as the stop before it - Next changes nothing (take the stop out, or make it show "
                                "something)"})
        for s in st:
            if s.get("figbox") and s["k"] in pics:
                v = _ink(pics[s["k"]], s["figbox"])
                if v is not None:
                    inks[s["k"]] = v
        top = max(inks.values()) if inks else 0
        blank = [k for k, v in inks.items()
                 if v < BLANK_NEVER or (v < BLANK_INK and top >= max(v * BLANK_AFTER, BLANK_INK * 2))]
        if blank:
            out.append({"slide": sid, "stops": sorted(blank), "kind": "blank",
                        "what": "the figure area is blank - nothing drawn in it but its title, if that (draw each step's part, or start the "
                                "figure at the first stop that has something to show)"})
    return out


def faults(course, module, slides=None):
    """-> [{slide, stops, kind, what}] - what stop_faults finds in this module's last walk (none without Pillow or a walk)"""
    try:
        import PIL  # noqa: F401
    except ImportError:
        return []
    wdir = walk_dir(course, module)
    stops = (load_json(os.path.join(wdir, "walk.json"), {}) or {}).get("stops") or []
    return [f for f in stop_faults(stops, wdir) if not slides or f["slide"] in slides]


def fault_lines(found):
    """the faults as one line each: `slide s11, stops 1, 2, 3: ...`"""
    return ["slide %s, stop%s %s: %s" % (f["slide"], "s" if len(f["stops"]) > 1 else "", ", ".join(str(k) for k in f["stops"]), f["what"])
            for f in found]


BUILD_AGAIN = "build again (build_module.py, or fit_gate.py --walk-dir), then prepare"


def prepare(course, module, slides=None, stale_only=False):
    """-> (exit code, [lines]). Makes the sheets, their manifest and the brief for every walked slide, only `slides`, or
    (stale_only) only the slides with no verdict for what they show now"""
    d = Deck(course, module)
    wdir = walk_dir(course, d.module)
    by = d.stops
    if not d.walked:
        return 2, ["walk_review: no walk for %s in %s - run the build (or fit_gate.py --walk-dir) first" % (d.name, wdir)]
    try:
        import PIL  # noqa: F401
    except ImportError:
        return 2, ["walk_review: Pillow is not installed - python -m pip install pillow"]
    if not d.path:
        return 2, ["walk_review: no deck for %s" % d.name]
    if not isinstance(d.walk.get("fingerprints"), dict):
        return 2, ["walk_review: the walk of %s does not say which deck it was made of (an older factory made it) - %s"
                   % (d.name, BUILD_AGAIN)]
    want = d.expand([x.strip() for x in slides if x.strip()]) if slides else None
    ids = [s for s in by if not want or s in want]
    missing = [s for s in (want or []) if s not in by]
    if not ids:
        return 2, ["walk_review: none of %s was walked" % ", ".join(d.short(want or []))]
    due = d.to_review()
    if stale_only:
        ids = [s for s in ids if s in due]
    # a slide of the deck or a task page with no picture: added after the walk, or one the walk did not reach
    lost = [s for s in (due if stale_only else d.slides()) if s not in by and (not want or s in want)]
    old = [s for s in ids if d.walked_as(s) != d.now(s)]
    if old:
        return 2, ["walk_review: %s was walked before the deck changed (%s) - the pictures are of an older slide; %s"
                   % (d.name, ", ".join(d.short(old)), BUILD_AGAIN)]
    gap = ["walk_review: the walk of %s has no picture of %s - no reviewer can pass a slide it was not shown; %s"
           % (d.name, ", ".join(d.short(lost)), BUILD_AGAIN)] if lost else []
    if not ids:
        return (2, gap) if lost else (0, ["walk_review: nothing to review for %s - every slide%s has a verdict for "
                                          "what it shows now" % (d.name, " and task-page screen" if d.units else "")])
    why = figure_why(course, d.module)
    sheets = {}
    for sid in ids:
        out = os.path.join(wdir, "sheets", sid + ".png")
        if contact_sheet(by[sid], wdir, out, cols=2 if d.is_task(sid) else 3):
            sheets[sid] = out
    # the manifest: what each sheet is a picture of - sign records THIS, never what the deck is when the answer comes back
    seen = (load_json(manifest_file(course, d.module), {}) or {}).get("slides") or {}
    seen = {s: fp for s, fp in seen.items() if fp == d.walked_as(s)}
    seen.update({s: d.walked_as(s) for s in sheets})
    save_json(manifest_file(course, d.module), {"slides": seen})
    order = [s for s in by if s in sheets and not d.is_task(s)]
    asked = [s for s in by if s in sheets and d.is_task(s)]
    lines = ["# Walk review - %s" % d.name, ""]
    found = faults(course, d.module, set(order))
    if found:
        lines += ["ALREADY FOUND BY THE BUILD (a machine measured these on the pictures; the builder must fix them - do not spend "
                  "a look on them, and judge everything else on the slide as usual):", ""]
        lines += ["- " + x for x in fault_lines(found)] + [""]
    if order:
        lines += ["Look at each contact sheet below: every stop of the slide, numbered, as the trainee sees it at 1280x800 "
                  "(Start, then each Next). Judge the whole set of a batch in one look. Judge by this RUBRIC - one slide, each point:", ""]
        lines += ["%d. %s" % (i, r) for i, r in enumerate(RUBRIC, 1)]
        lines += ["", "A slide also fails on any of these (gate 9, every slide teaches):", ""]
        lines += ["- **%s** - %s" % r for r in SLIDE_GATES]
        lines += ["", "Judge every fail on the picture itself at full size, never on its small copy in a contact sheet - the "
                  "last stop of each slide:", ""] + ["- %s: `%s`" % (s, full_size(d, wdir, s)) for s in order]
        lines += [""]
    if asked:
        lines += ["TASK PAGES - the trainee's own pages on the tablet, answered like a trainee. A question's contact sheet "
                  "(\"<page>.<question>\") has numbered pictures: 1 as asked at 1280 x 800, 2 as asked at 1024 x 768, 3 answered "
                  "WRONG and checked (the pink dashes outline every tap area / drop zone - the review's overlay, not the page's), "
                  "4 answered RIGHT and checked. A blind page (the final assessment) records an answer and goes straight on, "
                  "with no verdict and no feedback: its pictures 3 and 4 show the answer in place before the press that "
                  "records it, and point 3 has nothing to judge there. A page's last screen (\"<page>.result\") is shown after "
                  "a whole run answered wrong and one answered right, once a group of trainees - and scrolled to its end "
                  "where it is longer than the screen (a list longer than two screens: its start and its end). The band above a picture says what it shows. Judge by this TASK "
                  "RUBRIC - one question, each "
                  "point (points 6 and 7 for a last screen):", ""]
        lines += ["%d. %s" % (i, r) for i, r in enumerate(TASK_RUBRIC, 1)]
        lines += [""]
        if any(d.page_of(s) in d.debrief for s in asked):
            lines += ["A DEBRIEF page (marked below) never shows the right answer on the tablet, by design: in its pictures 3 and 4 "
                      "the right answer is not marked, and that is no fail for points 2 and 3. %s." % DEBRIEF_NOTE, ""]
    lines += ["Return ONLY this JSON (every slide of the batch and no other; \"ok\" is true or false, never a word in "
              "quotes; \"fails\" are short, concrete sentences naming the stop number):", "",
              "    {\"reviewed_by\": \"<your name / model>\", \"slides\": {\"s03\": {\"ok\": true, \"fails\": []},",
              "                                                     \"s07\": {\"ok\": false, \"fails\": [\"stop 3: the chart is still an empty axis\"]}}}",
              ""]
    if asked:
        lines += ["A task-page question or last screen goes into \"slides\" under its own name, exactly as its heading has "
                  "it (\"%s\"); its fails name the picture number." % asked[0], ""]
    lines += ["You did not build or fix this module: a builder never signs its own walk (walk_review.py sign --built-by refuses it)."]
    batches = [order[b:b + BATCH] for b in range(0, len(order), BATCH)] + [asked[b:b + BATCH] for b in range(0, len(asked), BATCH)]
    listed = False
    for n, batch in enumerate(batches, 1):
        if d.is_task(batch[0]) and not listed:                 # each page's questions in order, once: point 3 needs them
            listed = True
            lines += ["", "## The task pages of this review", ""]
            for pid in dict.fromkeys(d.page_of(s) for s in asked):
                page = d.tasks.get(pid) or {}
                lines += ["- `%s` (%s%s%s): %s" % (page.get("file", pid), pid, ", a blind page" if page.get("blind") else "",
                                                   ", a DEBRIEF page - " + DEBRIEF_NOTE if pid in d.debrief else "", "; ".join(
                    "%s%s %s" % (q.get("id", ""), " [group %s]" % q["group"] if q.get("group") else "", q.get("ask", ""))
                    for q in page.get("questions") or []))]
        lines += ["", "## Batch %d - %s" % (n, ", ".join(batch)), ""]
        for sid in batch:
            lines += ["### %s - %s" % (sid, by[sid][0].get("title", "")), "", "Sheet: `%s`" % sheets[sid]]
            was = (d.got.get(sid) or {}).get("fails") or []
            if d.is_task(sid):
                q, page = d.about.get(sid), d.tasks.get(d.page_of(sid)) or {}
                lines += ["Task page: %s - %s" % (page.get("file", ""), "question %s (%s)%s" % (
                    q.get("id", ""), q.get("mech", "") or "?", ", shown to group %s only" % q["group"] if q.get("group") else "")
                    if q else "its last screen%s" % (" (a blind page)" if page.get("blind") else ""))]
                if d.page_of(sid) in d.debrief:
                    lines += ["DEBRIEF PAGE: " + DEBRIEF_NOTE]
            else:
                w = why.get(sid)
                lines += ["Figure why: %s - %s" % w if w else "Figure why: (none declared - a slide with no drawing, or the build sheet has no why)"]
            if was:
                lines += ["Failed in the last review - say for each whether it is fixed now: %s" % " | ".join(was)]
            for s in by[sid]:
                if d.is_task(sid):
                    lines.append("- picture %d: %s%s" % (s["k"], s.get("state", ""),
                                                        " - the screen says: \"%s\"" % s["said"][:160] if s.get("said") else ""))
                    continue
                bits = ["lit: " + " / ".join(s.get("lit") or []) if s.get("lit") else "lit: -"]
                if s.get("ask"):
                    bits.append("question on screen: " + " / ".join(s["ask"])[:120])
                if s.get("reveal"):
                    bits.append("answer on screen: " + " / ".join(s["reveal"])[:120])
                lines.append("- stop %d: %s" % (s["k"], "; ".join(bits)))
            lines.append("")
    if missing or lost:
        lines += ["", "(not walked: %s)" % ", ".join(d.short(missing + [s for s in lost if s not in missing]))]
    path = os.path.join(wdir, "review_brief.md")
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")
    return 0, ["walk_review: %d contact sheet(s) in %s%s%s" % (
                   len(sheets), os.path.join(wdir, "sheets"),
                   " (%d slide(s), %d task-page question(s) and last screen(s))" % (len(order), len(asked)) if asked else "",
                   " - only the slides not reviewed as they are now: %s" % ", ".join(d.short(order + asked)) if stale_only else ""),
               "walk_review: the brief for the reviewer: %s (%d batch(es) of up to %d slides)" % (path, len(batches), BATCH)] + gap


# ------------------------------------------------------------------ the visual review: ONE contact sheet a module
SHEET = "MODULE.png"
VISUAL_RUBRIC = [
    ("variety", "Neighbouring slides look different (layout, picture side, light/dark); no one layout fills the module; the "
                "task pages do not all look like tap-an-option."),
    ("picture first", "Most slides are led by a picture that teaches - a real photograph of the real thing, or a figure that "
                      "shows a flow, a state or a change - not a labelled box, an icon row or decoration."),
    ("words on screen", "A slide carries a picture and a few words (about 35); a slide that is a wall of text, or bullet "
                        "after bullet, is a note."),
    ("spill", "Nothing is cut, overlapping, off the edge, scrolled or too small to read; contrast is plain."),
    ("brand", "One look across the module: the same type, colours, header and logo; no slide from another design."),
]
VISUAL_GATES = {
    5: "something spills, scrolls, overlaps or is cut; text too small to read on the tablet; poor contrast",
    6: "instructor-only matter on a trainee screen (an answer key, a note to the instructor or the builder, a file path)",
    9: "a slide that does not teach (docs/FACTORY_LAWS.md gate 9) - one of the slide-quality items below",
}
# gate 9 as the reviewer judges it: every one a fail, named on the tile where it shows
SLIDE_GATES = [
    ("same point twice", "the slide makes the same point as its neighbour again (a case that only re-asks what the slide "
                         "before just said, two slides with the same lines)"),
    ("half empty", "at its last stop half of the slide's body is blank - words in one half and nothing in the other"),
    ("obvious answer", "the right option is plainly the longest or the only serious one, or a wrong option is a joke or "
                       "plainly unsafe - no trainee at the course's level would hesitate"),
    ("callouts", "numbers, pins or arrows on a picture that match nothing in the slide's words, or sit beside the thing "
                 "rather than on it"),
    ("wrong subject", "a stand-in photo of the wrong subject: shore equipment on a ship slide, another machine, a place or "
                      "a scale the slide is not about"),
]
RUN_GATE = 3          # slides of one layout in a row that make variety a gate
THEORY_RULES = os.path.join(os.path.dirname(FACTORY_SCRIPTS), "knowledge", "theory-rules.json")


def text_only_cap():
    """the most of a module's teaching slides that may be words only (theory-rules.json variety.text_only_max_share)"""
    try:
        return float(load_json(THEORY_RULES, {})["variety"]["text_only_max_share"])
    except (KeyError, TypeError, ValueError):
        return 0.2


def deck_mix(path):
    """{"n", "runs": [(layout, [slide ids])] of RUN_GATE or more teaching slides of one layout in a row, "text_only": [ids]}
    read from the built deck: a teaching slide is data-kind="Theory", its layout its L-<name> class, words only when its
    data-visual is none (an opening statement and the recap are words by design)"""
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            html = f.read()
    except (OSError, TypeError):
        return {"n": 0, "runs": [], "text_only": []}
    seq = []                                  # every slide in order; a task or check slide between two breaks a run
    for m in re.finditer(r"<section\b[^>]*>", html):
        tag = m.group(0)
        if 'data-kind="' not in tag:
            continue
        cls = re.search(r'\bclass="([^"]*)"', tag)
        lay = re.search(r"\bL-([\w-]+)", cls.group(1) if cls else "")
        sid = re.search(r'\bid="([^"]+)"', tag)
        vis = re.search(r'\bdata-visual="([^"]*)"', tag)
        seq.append((sid.group(1) if sid else "?", (lay.group(1) if lay else "") if 'data-kind="Theory"' in tag else "",
                    (vis.group(1) if vis else "").strip(), 'data-kind="Theory"' in tag))
    teach = [x for x in seq if x[3]]
    runs, k = [], 0
    while k < len(seq):
        j = k
        while seq[k][1] and j + 1 < len(seq) and seq[j + 1][1] == seq[k][1]:
            j += 1
        if seq[k][1] and j - k + 1 >= RUN_GATE:
            runs.append((seq[k][1], [x[0] for x in seq[k:j + 1]]))
        k = j + 1
    words = [x[0] for x in teach if x[2] in ("", "none") and x[1] not in ("section", "recap")]
    return {"n": len(teach), "runs": runs, "text_only": words}


def mix_gates(mix, cap=None):
    """[(the rubric item that becomes a gate, why)] - variety when RUN_GATE slides of one layout follow each other, picture
    first when more of the module's teaching slides are words only than gate 9 allows"""
    cap = text_only_cap() if cap is None else cap
    out = []
    if mix["runs"]:
        out.append(("variety", "%s: %s slides of one layout in a row - fail the third and each one after it" % (
            "; ".join("%s (%s)" % (", ".join(ids), lay) for lay, ids in mix["runs"]), RUN_GATE)))
    if mix["n"] and round(100.0 * len(mix["text_only"]) / mix["n"]) > round(100 * cap):
        out.append(("picture first", "%d of %d teaching slides are words only (%d %%; at most %d %%): %s - fail each one "
                    "whose subject a photo or a figure could show and whose build sheet gives no reason" % (
                        len(mix["text_only"]), mix["n"], round(100.0 * len(mix["text_only"]) / mix["n"]), round(100 * cap),
                        ", ".join(mix["text_only"]))))
    return out


def text_only_reasons(course, module):
    """{slide: the reason it stays words only} - "text_only_why" in the module's build sheet, for the reviewer to judge"""
    p = os.path.join(_work(course), "working_claude", "script", "%s.build.json" % mid(canon(course, module)))
    sheet = (load_json(p, {}) or {}).get("screens") or {}
    return {k: str(v.get("text_only_why")).strip() for k, v in sheet.items()
            if isinstance(v, dict) and str(v.get("text_only_why") or "").strip()}


def whole_build_problem(course, module):
    """why the deck cannot be signed yet, or "": after a changed-slides build (build_module.py) the script or the build sheet
    is no longer what the last whole build passed from - one whole build first"""
    last = load_json(os.path.join(build_dir(course), "%s_last.json" % mid(canon(course, module))), {}) or {}
    if not last.get("whole_inputs") or not last.get("files"):
        return ""
    h = hashlib.sha256()
    for p in last["files"]:
        try:
            with open(p, "rb") as f:
                h.update(f.read())
        except OSError:
            h.update(b"-")
    if h.hexdigest()[:16] == last["whole_inputs"]:
        return ""
    return ("the script or the build sheet of %s changed since its last whole build - build_module.py <course> --module %s "
            "--whole first, then the sheet; a review is signed only on a deck a whole build passed" % (
                mid(canon(course, module)), module))


SHEET_TILES = 12      # tiles a sheet: at 3 columns of 600 px a slide's body text stays readable once the image is scaled
SHEET_COLS = 3


def result_tile_file(stops):
    """the picture a task page's result stands for on the module sheet: the last one taken at the top of the screen; the
    picture scrolled to the screen's end is the way onward, and as a tile it shows the score ring cut off by the header"""
    top = [s for s in stops if "the end of the last screen" not in (s.get("state") or "")]
    return (top or stops)[-1]["file"]


AI_MARK = "AI picture - human check"


def _is_ai(rec):
    """a picture record that says an image model made it (compile_module.is_generated's test)"""
    return isinstance(rec, dict) and (rec.get("generated") is True or str(rec.get("source") or "").upper() == "GENERATED"
                                      or bool(rec.get("generated_by") or rec.get("ai_generated")))


def ai_pictures(course, module):
    """{picture file: [units that show it]} - the module's generated pictures (assets\\img\\_photo_meta.json), and the slides
    and task pages whose markup names each one. A picture no unit names is listed with no unit"""
    folder = module_dir(course, module)
    meta = load_json(os.path.join(folder or "", "assets", "img", "_photo_meta.json"), {}) or {}
    names = sorted(n for n, r in meta.items() if _is_ai(r))
    out = {n: [] for n in names}
    if not names:
        return out
    deck = deck_file(course, module)
    text = open(deck, encoding="utf-8", errors="replace").read() if deck else ""
    for s, e in _check_cache().slide_spans(text):
        m = re.search(r'\bid="([^"]+)"', text[s:text.find(">", s) + 1])
        for n in names:
            if m and n in text[s:e]:
                out[n].append(m.group(1))
    for pid, page in task_pages(folder).items():
        body = open(os.path.join(folder, page["file"]), encoding="utf-8", errors="replace").read()
        for n in names:
            if n in body:
                out[n].append(pid)
    return out


def ai_check_file(course, module):
    return os.path.join(build_dir(course), "%s_ai_check.json" % mid(canon(course, module)))


def _picture_sha(course, module, name):
    p = os.path.join(module_dir(course, module) or "", "assets", "img", name)
    try:
        with open(p, "rb") as f:
            return hashlib.sha256(f.read()).hexdigest()
    except OSError:
        return ""


def ai_unchecked(course, module):
    """the module's AI pictures no person has checked as they are now (none checked, or the picture changed since)"""
    done = (load_json(ai_check_file(course, module), {}) or {}).get("pictures") or {}
    return [n for n in ai_pictures(course, module) if not done.get(n) or done[n] != _picture_sha(course, module, n)]


def ai_check(course, module, by, built_by=None, how=""):
    """-> (exit code, [lines]). A person looks at the module's AI pictures and records it: who, when, how the command ran,
    and each picture's hash (a changed picture needs a new look). A name that built, fixed or reviewed the module is
    refused, as sign-visual refuses a builder"""
    d = Deck(course, module)
    if not who(by):
        return 2, ["walk_review: say who looked at the AI pictures - ai-check --by \"<name>\""]
    pics = ai_pictures(course, module)
    if not pics:
        return 2, ["walk_review: %s has no AI picture to check" % d.name]
    rv = d.review
    names = _names(rv.get("builders"), rv.get("built_by"), rv.get("reviewed_by"), built_by,
                   [v.get("reviewed_by") for v in (rv.get("slides") or {}).values()],
                   (load_json(os.path.join(walk_dir(course, module), "visual_signed.json"), {}) or {}).get("reviewed_by"))
    own = [n for n in names if same(by, n)]
    if own:
        return 2, ["walk_review: \"%s\" built, fixed or reviewed %s (\"%s\") - the check of an AI picture is a person's own, "
                   "never the builder's or the reviewer's" % (by, d.name, own[0])]
    if sorted((load_json(manifest_file(course, module), {}) or {}).get("ai") or []) != sorted(pics):
        return 2, ["walk_review: the contact sheet of %s does not mark these AI pictures (%s) - walk_review.py sheet first, "
                   "look at the marked tiles, then ai-check" % (d.name, ", ".join(pics))]
    save_json(ai_check_file(course, module), dict({"by": str(by).strip(), "date": date.today().isoformat(),
                                                   "pictures": {n: _picture_sha(course, module, n) for n in pics}},
                                                  **({"how": how} if how else {})))
    return 0, ["walk_review: %s - %s checked %d AI picture(s) (%s)" % (d.name, str(by).strip(), len(pics), ", ".join(pics))]


def full_size(d, wdir, unit):
    """the full-size picture a hard gate is judged on: a slide's last stop (its fullest state), a question as asked, a task
    page's last screen"""
    stops = d.stops.get(unit) or []
    if not stops:
        return ""
    f = result_tile_file(stops) if unit.endswith(".result") else (stops[0] if d.is_task(unit) else stops[-1])["file"]
    return os.path.join(wdir, f)


def module_sheet(course, module, out_path=None, width=600, judge_all=False):
    """-> (exit code, [lines]). The module's contact sheet: every slide at its last stop (its fullest state) and every
    task page at its first question as asked and its last screen, in module order, each tile labelled - SHEET_TILES a
    picture (MODULE.png, MODULE_2.png ...: a module of 23 tiles is two pictures) - plus visual_brief.md with the
    one-page rubric. The sheet is for variety and rhythm; every hard gate is judged on the unit's own picture at full size
    (the brief lists them). The units to judge are the ones with no verdict for what they show now - all of them on a first
    review, or with judge_all; a unit unchanged since its verdict keeps it. The manifest records them, so the verdict
    signed from this brief (sign-visual) covers exactly them."""
    d = Deck(course, module)
    wdir = walk_dir(course, d.module)
    if not d.walked:
        return 2, ["walk_review: no walk for %s in %s - run the build (or fit_gate.py --walk-dir) first" % (d.name, wdir)]
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError:
        return 2, ["walk_review: Pillow is not installed - python -m pip install pillow"]
    old = [s for s in d.stops if d.walked_as(s) != d.now(s)]
    if old:
        return 2, ["walk_review: %s was walked before it changed (%s); %s" % (d.name, ", ".join(d.short(old)), BUILD_AGAIN)]
    tiles = []                                               # (label, file)
    for sid in [s for s in d.stops if not d.is_task(s)]:
        tiles.append((sid, d.stops[sid][-1]["file"]))
    for k, pid in enumerate(dict.fromkeys(d.page_of(s) for s in d.stops if d.is_task(s)), 1):
        units = [u for u, p in d.units.items() if p == pid and u in d.stops and d.stops[u]]
        first = next((u for u in units if not u.endswith(".result")), None)
        if first:
            tiles.append(("task %d q1 of %d" % (k, sum(1 for u in units if not u.endswith(".result"))), d.stops[first][0]["file"], pid))
        if d.stops.get(pid + ".result"):
            tiles.append(("task %d end" % k, result_tile_file(d.stops[pid + ".result"]), pid))
    tiles = [t if len(t) == 3 else t + (t[0],) for t in tiles]
    ai = ai_pictures(course, d.module)
    marked = {u for units in ai.values() for u in units}
    ims = []
    for label, f, unit in tiles:
        p = os.path.join(wdir, f)
        if os.path.isfile(p):
            im = Image.open(p).convert("RGB")
            ims.append((label + (" · " + AI_MARK if unit in marked else ""), im.resize((width, max(1, round(im.height * width / float(im.width)))))))
    if not ims:
        return 2, ["walk_review: the walk of %s has no pictures; %s" % (d.name, BUILD_AGAIN)]
    h = max(i.height for _, i in ims)
    pad, band = 8, 30
    try:
        font = ImageFont.load_default(size=22)
    except TypeError:
        font = ImageFont.load_default()
    sheet_dir = os.path.dirname(out_path) if out_path else os.path.join(wdir, "sheets")
    os.makedirs(sheet_dir, exist_ok=True)
    for old in glob.glob(os.path.join(sheet_dir, "MODULE*.png")):
        os.remove(old)
    paths = []
    for first in range(0, len(ims), SHEET_TILES):
        part = ims[first:first + SHEET_TILES]
        cols = min(SHEET_COLS, len(part))
        sheet = Image.new("RGB", (cols * (width + pad) + pad, ((len(part) + cols - 1) // cols) * (h + band + pad) + pad),
                          (255, 255, 255))
        dr = ImageDraw.Draw(sheet)
        for k, (label, im) in enumerate(part):
            x, y = pad + (k % cols) * (width + pad), pad + (k // cols) * (h + band + pad)
            dr.rectangle([x, y, x + width - 1, y + band - 1], fill=(10, 36, 99))
            dr.text((x + 8, y + 3), label, fill=(255, 255, 255), font=font)
            sheet.paste(im, (x, y + band))
            dr.rectangle([x, y + band, x + im.width - 1, y + band + im.height - 1], outline=(180, 180, 180))
        n = len(paths) + 1
        p = out_path if out_path and n == 1 else os.path.join(sheet_dir, SHEET if n == 1 else "MODULE_%d.png" % n)
        sheet.save(p)
        paths.append(p)
    covered = [s for s in d.slides() if s in d.stops]
    stale = set(d.to_review())
    due = [s for s in covered if judge_all or not d.got or s in stale]
    save_json(manifest_file(course, d.module), {"slides": {s: d.walked_as(s) for s in due},
                                                "all": {s: d.walked_as(s) for s in covered}, "sheet": SHEET,
                                                "tiles": {label: unit for label, _f, unit in tiles}, "ai": sorted(ai)})
    found = faults(course, d.module, {s for s in covered if not d.is_task(s)})
    gated = mix_gates(deck_mix(d.path))
    lines = ["# Visual review - %s" % d.name, "",
             "**The standard: a slide that does not teach is a fail - gate 9 first.** Judge as a trainee, and as the instructor "
             "who must teach from it: is the picture the right thing, at the right scale, on a ship; is the slide full; does "
             "the question only repeat the slide before it; is the right option the longest; is a box standing in for a "
             "machine. Any unit the sheet raises a question on is opened at full size before you pass or fail it - never "
             "decided from its tile, and never failed unopened.", "",
             "%d picture(s), %d tiles: every slide at its last stop and every task page (its first question as asked, and "
             "its last screen), labelled, in module order. The sheet is for the module as a whole - variety and rhythm "
             "only; its tiles are too small to judge a slide by:" % (len(paths), len(ims)), ""] + ["- `%s`" % p for p in paths]
    lines += ["", "## Judge at full size - every hard gate", ""]
    if due:
        lines += ["Open each picture below at its full size and judge it against every hard gate - never from its tile on "
                  "the sheet. %s" % ("These are the units with no verdict for what they show now; every other unit keeps "
                                     "the verdict it has (unchanged since)." if len(due) < len(covered) else ""), ""]
        lines += ["- %s: `%s`" % (u, full_size(d, wdir, u)) for u in due]
    else:
        lines += ["Nothing to judge: every unit has a verdict for what it shows now. Return the JSON with no fails."]
    lines += ["", "## Hard-gate fails (only these block the module)", ""]
    for g, w in sorted(VISUAL_GATES.items(), reverse=True):      # gate 9 leads
        lines.append("- gate %d: %s" % (g, w))
        if g == 9:
            lines += ["  - **%s** - %s" % r for r in SLIDE_GATES]
            lines += ["  - **%s** (a gate in this module) - %s" % r for r in gated]
    reasons = text_only_reasons(course, d.module)
    if reasons:
        lines += ["", "Slides kept words only, with the builder's reason (fail one under gate 9 when its reason does not "
                  "hold - a subject a camera or a drawing can show):", ""] + ["- %s: %s" % kv for kv in sorted(reasons.items())]
    lines += ["", "Text size, overflow and contrast are also MEASURED by the build (a module is not MODULE CLEAN while they "
              "fail); judge gate 5 on the full-size picture, never on the sheet."]
    lines += ["", "## Notes (say what you see, one short line each)", ""]
    lines += ["- **%s** - %s" % r for r in VISUAL_RUBRIC if r[0] not in {g for g, _ in gated}]
    if found:
        lines += ["", "Already found by the build (do not spend a look on them):", ""] + ["- " + x for x in fault_lines(found)]
    if ai:
        lines += ["", "## AI pictures - a person checks them (the tiles are marked \"%s\")" % AI_MARK, ""]
        lines += ["- `%s` - %s" % (n, ", ".join(u) or "no slide or task page names it") for n, u in ai.items()]
        lines += ["", "The module is not signed off until a person who did not build, fix or review it looks at them: "
                  "walk_review.py ai-check <course> --module %s --by \"<name>\"" % d.module]
    lines += ["", "Return ONLY this JSON (a fail names the tile's label, the gate and what is wrong):", "",
              "    {\"reviewed_by\": \"<your name / model>\",",
              "     \"notes\": {%s}," % ", ".join("\"%s\": \"...\"" % r[0] for r in VISUAL_RUBRIC if r[0] not in {g for g, _ in gated}),
              "     \"fails\": [{\"unit\": \"s07\", \"gate\": 5, \"what\": \"the label of the pump runs off the right edge\"},",
              "               {\"unit\": \"s16\", \"gate\": 9, \"what\": \"obvious answer: A is the only full, technical option\"}]}", "",
              "You did not build or fix this module: sign-visual refuses a builder's name.",
              "", "Tiles: " + ", ".join("%s%s" % (label, " (%s)" % unit if unit != label else "") for label, _f, unit in tiles)]
    path = os.path.join(wdir, "visual_brief.md")
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")
    return 0, ["walk_review: the contact sheet of %s - %d tiles on %d picture(s): %s" % (d.name, len(ims), len(paths), ", ".join(paths)),
               "walk_review: the brief for the reviewer: %s" % path]


# What the visual reviewer may fix itself, in the build sheet and the drawn assets - never a word, never the script
REVIEWER_FIXES = {
    "line colour": "the colour of a drawn line or mark",
    "picture height": "a picture's height or crop",
    "contrast": "the contrast of a drawn mark",
    "label position": "where a label sits",
}


def reviewer_fixes(rv):
    """-> ([{unit, kind, what}], problem or None): the trivial findings the reviewer fixed itself, recorded in visual.json as
    "fixed_by_reviewer": [{unit, kind, what}]. A kind outside REVIEWER_FIXES (words, the script, a question) is refused"""
    out = []
    for f in rv.get("fixed_by_reviewer") or []:
        kind = str((f or {}).get("kind") or "").strip().lower() if isinstance(f, dict) else ""
        if kind not in REVIEWER_FIXES or not str(f.get("unit") or "").strip() or not str(f.get("what") or "").strip():
            return [], ("a reviewer's own fix needs \"unit\", \"what\" and a \"kind\" of %s - never words or the script; "
                        "that goes to the builder as a fail: %s" % (" / ".join(REVIEWER_FIXES), json.dumps(f, ensure_ascii=False)))
        out.append({"unit": str(f["unit"]).strip(), "kind": kind, "what": str(f["what"]).strip()})
    return out, None


def sign_visual(course, module, review_path, built_by=None):
    """-> (exit code, [lines]). The visual reviewer's JSON ({reviewed_by, notes, fails: [{unit, gate, what}],
    fixed_by_reviewer: [{unit, kind, what}]}) signed as a walk review of every unit on the module's sheet: a unit with a gate
    fail fails, every other passes; a fail on a task page's tile fails all of that page's units. The notes go to
    MNN_visual_notes.json and never block; so do the reviewer's own trivial fixes, kept there as "fixed_by_reviewer" (the
    reviewer is still refused when it built or fixed the module's words or build)."""
    d = Deck(course, module)
    rv = load_json(review_path)
    if not isinstance(rv, dict) or not str(rv.get("reviewed_by") or "").strip():
        return 2, ["walk_review: %s is not visual-review JSON ({\"reviewed_by\", \"notes\", \"fails\"})" % review_path]
    mine, bad = reviewer_fixes(rv)
    if bad:
        return 2, ["walk_review: " + bad]
    seen = load_json(manifest_file(course, d.module), {}) or {}
    if seen.get("sheet") != SHEET or not (seen.get("slides") or seen.get("all")):
        return 2, ["walk_review: no module sheet was made for %s - walk_review.py sheet first" % d.name]
    units = list(seen.get("slides") or {})
    every = list(seen.get("all") or units)
    slides = {u: {"ok": True, "fails": []} for u in units}
    for f in rv.get("fails") or []:
        if not isinstance(f, dict) or f.get("gate") not in VISUAL_GATES or not str(f.get("what") or "").strip():
            return 2, ["walk_review: a fail needs \"unit\", \"gate\" (%s) and \"what\": %s" % (
                ", ".join(str(g) for g in sorted(VISUAL_GATES)), json.dumps(f, ensure_ascii=False))]
        raw_name = str(f.get("unit") or "").strip()
        name = (seen.get("tiles") or {}).get(raw_name) or re.sub(r"\s*\(.*\)$", "", raw_name).strip()
        hit = [u for u in units if u == name or d.page_of(u) == name and d.is_task(u)]
        if not hit and any(u == name or d.page_of(u) == name and d.is_task(u) for u in every):
            return 2, ["walk_review: %r keeps the verdict it has for what it shows now (unchanged since) - to fail it, the "
                       "operator reopens the module (walk_review.py reopen), or the slide is changed and built again"
                       % f.get("unit")]
        if not hit:
            return 2, ["walk_review: the fail names %r, which is not a tile of the sheet" % f.get("unit")]
        for u in hit:
            slides[u] = {"ok": False, "fails": slides[u]["fails"] + ["gate %d: %s" % (f["gate"], f["what"].strip())]}
    if not units:
        why = whole_build_problem(course, d.module)
        if why:
            return 2, ["walk_review: " + why]
        pending = ai_unchecked(course, d.module)
        return (1 if pending else 0), ["walk_review: %s - nothing changed since the last review; every verdict stands" % d.name] + (
            ["walk_review: NOT DONE - %s: %s not checked by a person; ai-check <course> --module %s --by \"<name>\"" % (
                d.name, ", ".join(pending), d.module)] if pending else [])
    tmp = os.path.join(walk_dir(course, d.module), "visual_signed.json")
    save_json(tmp, {"reviewed_by": rv["reviewed_by"], "built_by": rv.get("built_by"), "slides": slides})
    save_json(os.path.join(build_dir(course), "%s_visual_notes.json" % d.name),
              {"reviewed_by": rv["reviewed_by"], "date": date.today().isoformat(), "notes": rv.get("notes") or {},
               "fails": rv.get("fails") or [], "fixed_by_reviewer": mine})
    rc, lines = sign(course, d.module, tmp, built_by)
    if mine and rc != 2:
        lines = lines + ["walk_review: fixed by the reviewer itself, not sent to the builder: %s" % "; ".join(
            "%s (%s) %s" % (m["unit"], m["kind"], m["what"]) for m in mine)]
    pending = ai_unchecked(course, d.module)
    if pending:
        lines = lines + ["walk_review: NOT DONE - %s: %s not checked by a person; ai-check <course> --module %s --by \"<name>\"" % (
            d.name, ", ".join(pending), d.module)]
    lines = lines + ["walk_review: the list for the next writers and builders: %s" % seen_earlier(course)]
    return (rc or 1 if pending else rc), lines


SEEN_FILE = "SEEN_IN_EARLIER_MODULES.md"
SEEN_MAX = 12


def seen_earlier(course):
    """-> the path of working_claude/SEEN_IN_EARLIER_MODULES.md: the faults the visual reviewers found in the modules reviewed
    so far, one line each (gate 9 first, the same words once), for the writer and builder briefs of the modules still to come"""
    found, seen_words = [], set()
    for p in sorted(glob.glob(os.path.join(build_dir(course), "M[0-9][0-9]_visual_notes.json"))):
        for f in (load_json(p, {}) or {}).get("fails") or []:
            what = str(f.get("what") or "").strip()
            key = re.sub(r"\W+", " ", what.lower())
            if what and key not in seen_words:
                seen_words.add(key)
                found.append((-int(f.get("gate") or 0), "gate %s, %s: %s" % (f.get("gate"), os.path.basename(p)[:3], what)))
    lines = ["# Seen in earlier modules", "",
             "Faults the visual reviewers found in modules already built. Do not make them again.", ""]
    lines += ["- " + t for _g, t in sorted(found, key=lambda x: x[0])[:SEEN_MAX]] or ["- (none yet)"]
    path = os.path.join(_work(course), "working_claude", SEEN_FILE)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")
    return path


def built_modules(course):
    """-> [(number, deck path)] of every module that has a built deck, in the order they were built"""
    out = []
    for pat, rx in (("module[0-9][0-9]", r"module(\d+)$"), ("M[0-9][0-9]_*", r"M(\d+)_")):
        for d in glob.glob(os.path.join(_work(course), "modules", pat)):
            m = re.match(rx, os.path.basename(d))
            deck = _deck_in(d) if m and os.path.isdir(d) else None
            if deck:
                out.append((int(m.group(1)), deck))
    return sorted(out, key=lambda x: (os.path.getmtime(x[1]), x[0]))


def early_look(course):
    """-> (exit code, [lines]). 1 when a module was built and the next one built after it before the first had a visual
    review signed with no open fail (a person's accept counts): the visual review belongs to the module's own turn"""
    mods = built_modules(course)
    late = []
    for k, (n, _deck) in enumerate(mods):
        if k == len(mods) - 1:
            break                                           # the newest one may still be waiting for its look
        if not load_json(os.path.join(build_dir(course), "M%02d_visual_notes.json" % n)):
            late.append("M%02d: no visual review, and module M%02d was built after it" % (n, mods[k + 1][0]))
        elif not verify(course, n)[0]:
            late.append("M%02d: visual review not signed clean, and module M%02d was built after it" % (n, mods[k + 1][0]))
    if late:
        return 1, ["walk_review: NOT EARLY - a module is looked at right after its first clean build, before the next is built:"] + [
            "  " + x for x in late]
    return 0, ["walk_review: every module built so far was looked at before the next was built (%d built)" % len(mods)]


def choices(module):
    """what the operator can do with fails left after the last round"""
    return ("accept them: walk_review.py accept <course> --module %s --by \"<operator>\" --why \"<why it can ship>\"; or have "
            "them fixed and start again: walk_review.py reopen <course> --module %s --by \"<operator>\"" % (module, module))


def _fails(d, slides=None):
    return ["%s - %s" % (s, f) for s in d.open(slides) for f in (d.got[s].get("fails") or ["not ok"])]


def open_fails(course, module, slides=None):
    """["s04 - stop 3: the chart is still an empty axis", ...] - every fail nobody accepted, with its slide and stop"""
    return _fails(Deck(course, module), slides)


def accepted(course, module):
    """["s04 - stop 3: ... - accepted by <operator>, <date> (<how>): <why>", ...] - every fail the operator let stand on a
    slide as it is now: what an upload shows before the course leaves"""
    d = Deck(course, module)
    out = []
    for s in d.slides():
        a = (d.got.get(s) or {}).get("accepted")
        if a and not d.stale(s):
            out += ["%s - %s - accepted by %s, %s%s: %s" % (s, f, a.get("by", "?"), a.get("date", "?"),
                                                           " (%s)" % a["how"] if a.get("how") else "", a.get("why", ""))
                    for f in (a.get("fails") or ["not ok"])]
    return out


def _verdict(sid, r):
    """-> why the reviewer's answer for a slide cannot be signed, or '' """
    if not isinstance(r, dict) or "ok" not in r:
        return "slide %s has no \"ok\" in the reviewer JSON" % sid
    if not isinstance(r["ok"], bool):
        return "slide %s: \"ok\" must be true or false, not %s" % (sid, json.dumps(r["ok"]))
    f = r.get("fails")
    if f is not None and not (isinstance(f, list) and all(isinstance(x, str) for x in f)):
        return "slide %s: \"fails\" must be a list of sentences" % sid
    return ""


def sign(course, module, review_path, built_by=None):
    """-> (exit code, [lines]). Writes MNN_walk_review.json from the reviewer's JSON: 0 signed and clean, 1 signed with open
    fails, 2 refused (bad input, a builder's or fixer's own signature, a slide the reviewer was not shown as it is now, a
    verdict that already stands), 3 refused (a third round). built_by: one name or several - who built and who fixed"""
    d = Deck(course, module)
    if not d.path:
        return 2, ["walk_review: no deck for %s" % d.name]
    why = whole_build_problem(course, d.module)
    if why:
        return 2, ["walk_review: " + why]
    rv = load_json(review_path)
    if not isinstance(rv, dict) or not isinstance(rv.get("slides"), dict) or not rv["slides"]:
        return 2, ["walk_review: %s is not reviewer JSON ({\"reviewed_by\", \"slides\": {...}})" % review_path]
    by = str(rv.get("reviewed_by") or "").strip()
    if not by:
        return 2, ["walk_review: the reviewer JSON has no \"reviewed_by\""]
    prior = d.review
    builders = _names(prior.get("builders") or prior.get("built_by"), built_by, rv.get("built_by"))
    if not builders:
        return 2, ["walk_review: say who built %s - sign ... --built-by \"<who built the module>\" (the reviewer is someone else)" % d.name]
    own = [b for b in builders if same(by, b)]
    if own:
        return 2, ["walk_review: \"%s\" built or fixed %s (\"%s\") - a builder never signs its own walk review; a reviewer "
                   "that did not build or fix it looks at the sheets and signs" % (by, d.name, own[0])]
    for sid, r in rv["slides"].items():
        no = _verdict(sid, r)
        if no:
            return 2, ["walk_review: " + no]
    seen = (load_json(manifest_file(course, d.module), {}) or {}).get("slides") or {}
    unseen = [s for s in rv["slides"] if s not in seen]
    if unseen:
        return 2, ["walk_review: no contact sheet was made for %s - a reviewer signs only what prepare showed it: "
                   "walk_review.py prepare (--stale), look at the sheets, then sign" % ", ".join(d.short(unseen))]
    moved = [s for s in rv["slides"] if seen[s] != d.walked_as(s) or seen[s] != d.now(s)]
    if moved:
        return 2, ["walk_review: %s changed after its contact sheet was made (%s) - the reviewer saw an older slide; run "
                   "prepare --stale again (it says so when the module must be built first) and review the sheets it makes"
                   % (d.name, ", ".join(d.short(moved)))]
    was = d.got
    stands = [s for s in rv["slides"] if s in was and not d.stale(s) and not was[s].get("reopened")]
    new = [s for s in rv["slides"] if s not in stands]
    if not new:
        return 2, ["walk_review: %s already has a verdict for what %s - a verdict is replaced only once the slide changes "
                   "(fix, build, prepare --stale) or the operator reopens it (walk_review.py reopen)"
                   % (", ".join(stands), "it shows now" if len(stands) == 1 else "they show now")]
    # the round counts every fail still open - also one on a slide renamed or removed since
    was_open = sorted(s for s, v in was.items() if is_open(v))
    if not was:
        rnd = 1
    elif d.same_as_signed():                                 # more batches of the same review
        rnd = max(1, int(prior.get("rounds", 1)))
    elif not was_open:                                       # the last review ended clean: a new change, a new first round
        rnd = 1
    else:
        rnd = int(prior.get("rounds", 1)) + 1
    if rnd > MAX_ROUNDS:
        return 3, ["walk_review: %s has had its %d walk rounds - no third. Still failing: %s" % (
            d.name, MAX_ROUNDS, ", ".join(s if s in d.slides() else s + " (no longer in the deck)" for s in was_open)),
            "  The operator's choice - %s" % choices(d.module)]
    today = date.today().isoformat()
    slides = {}
    for sid in new:
        r = rv["slides"][sid]
        fails = [x for x in (r.get("fails") or []) if x.strip()]
        slides[sid] = {"ok": r["ok"] and not fails, "fails": fails or ([] if r["ok"] else ["(the reviewer failed this slide without saying why)"]),
                       "fingerprint": seen[sid], "reviewed_by": by, "date": today, "round": rnd}
    kept, history = {}, list(prior.get("history") or [])
    for k, v in was.items():
        if k in slides:
            continue
        if d.gone(k):                                        # its slide or question is gone: counted above, then out of the way
            history.append(dict(v, slide=k, left=today, why="no longer in the deck"))
        else:
            # a verdict from before the fingerprints: it stands for the deck it was signed for, and for no other
            kept[k] = v if v.get("fingerprint") else dict(v, fingerprint="signed-for-an-older-deck" if d.stale(k) else d.now(k))
    out = dict({k: v for k, v in prior.items() if k == "reopened"}, deck=d.whole, tasks=d.tasks_whole, reviewed_by=by,
               built_by=builders[0], builders=builders, date=today, rounds=rnd, slides=dict(kept, **slides))
    if history:
        out["history"] = history
    save_json(review_file(course, d.module), out)
    d = Deck(course, d.module)
    bad = d.open()
    head = "walk_review: signed %s by %s (round %d of %d; built by %s) - %s reviewed now%s" % (
        d.name, by, rnd, MAX_ROUNDS, ", ".join(builders), count(d, slides),
        "; %s kept the verdict it has (unchanged since)" % ", ".join(stands) if stands else "")
    if not bad:
        return 0, [head]
    if rnd < MAX_ROUNDS:
        head += "; OPEN FAILS on %s - fix them, build, then prepare --stale and ONE more review of what changed" % ", ".join(bad)
        return 1, [head] + ["  " + x for x in _fails(d)]
    head += "; OPEN FAILS on %s - that was the last round" % ", ".join(bad)
    return 1, [head] + ["  " + x for x in _fails(d)] + ["  The operator's choice - %s" % choices(d.module)]


def verify(course, module, slides=None):
    """-> (ok, "missing" | "stale" | "failing" | "incomplete" | "", message). Every slide of the deck needs a verdict for
    what it shows now - walked or not; `slides`: only these must be covered"""
    d = Deck(course, module)
    if not d.review:
        return False, "missing", "walk review missing for %s - walk the module, then run the reviewer (walk_review.py prepare / sign)" % d.name
    if not d.path:
        return False, "missing", "no deck for %s" % d.name
    got = d.got
    slides = d.expand(slides) if slides else None
    need = [s for s in d.slides() if not slides or s in slides]
    judged = [s for s in need if s in got]
    stale = [s for s in judged if d.stale(s)]
    if stale:
        return False, "stale", ("walk review stale for %s - %d of %d slide(s)%s changed after the review: %s; build, then "
                                "walk_review.py prepare --stale shows the reviewer only those%s" % (
                                    d.name, len(stale), len(judged), " and task-page screen(s)" if d.units else "",
                                    ", ".join(d.short(stale)),
                                    " (the two rounds are used: the operator reopens it first - walk_review.py reopen)"
                                    if int(d.review.get("rounds", 1)) >= MAX_ROUNDS and d.open() else ""))
    gaps = [s for s in need if s not in got]
    if gaps or not need:
        return False, "incomplete", "walk review incomplete for %s - not reviewed: %s%s" % (
            d.name, ", ".join(d.short(gaps)) or "any slide", "" if all(s in d.stops for s in gaps) and need
            else " (the walk has no picture of every one: build, then walk_review.py prepare --stale)")
    bad = [s for s in judged if is_open(got[s])]
    if bad:
        last = int(d.review.get("rounds", 1)) >= MAX_ROUNDS
        return False, "failing", "walk review failing for %s - open fails on %s (%s) - round %s of %d%s" % (
            d.name, ", ".join(bad), "; ".join(got[bad[0]].get("fails") or ["not ok"])[:160], max(1, int(d.review.get("rounds", 1))), MAX_ROUNDS,
            ", no third: the operator accepts what is left or reopens it (walk_review.py accept / reopen)" if last
            else ": fix them, build, and one more review of what changed")
    pending = ai_unchecked(course, module)
    if pending:
        return False, "ai_unchecked", ("AI picture(s) of %s not checked by a person: %s - walk_review.py ai-check <course> "
                                       "--module %s --by \"<name>\" (a name that did not build, fix or review it)" % (
                                           d.name, ", ".join(pending), d.module))
    let = sorted({(got[s].get("accepted") or {}).get("by", "?") for s in judged if got[s].get("accepted")})
    n = [s for s in judged if got[s].get("accepted")]
    return True, "", "walk review passed for %s (%s, %s%s)" % (
        d.name, d.review.get("reviewed_by", "?"), d.review.get("date", "?"),
        "; fails on %s accepted by %s" % (count(d, n), ", ".join(let)) if n else "")


def count(d, units):
    """how many of what, for a person: "3 slide(s)", "2 task-page question(s) and last screen(s)", or both"""
    asked = sum(1 for u in units if u in d.units)
    return " and ".join(x for x in ("%d slide(s)" % (len(units) - asked) if len(units) > asked or not asked else "",
                                    "%d task-page question(s) and last screen(s)" % asked if asked else "") if x)


def _operator(rv, by):
    """-> why this name cannot act as the operator, or '' """
    if not who(by):
        return "say who decides - --by \"<operator>\""
    names = _names(rv.get("builders"), rv.get("built_by"), rv.get("reviewed_by"),
                   [v.get("reviewed_by") for v in (rv.get("slides") or {}).values()])
    if any(same(by, n) for n in names):
        return "\"%s\" built, fixed or reviewed this module - the accept is the operator's, never the builder's or the reviewer's" % by
    return ""


def accept(course, module, by, why, slides=None, how=""):
    """-> (exit code, [lines]). The operator lets the open fails (of `slides`, or all) stand - recorded on each slide.
    how: how the command was run (typed in a terminal, or run by a session) - recorded beside the name"""
    d = Deck(course, module)
    rv = d.review
    if not rv or not d.path:
        return 2, ["walk_review: no walk review to accept for %s" % d.name]
    no = _operator(rv, by)
    if no:
        return 2, ["walk_review: " + no]
    if not str(why or "").strip():
        return 2, ["walk_review: say why it can ship - --why \"...\" (it is recorded beside the fail)"]
    todo = d.open(slides)
    if not todo:
        return 2, ["walk_review: no open fail to accept for %s%s" % (d.name, " on %s" % ", ".join(slides) if slides else "")]
    changed = [s for s in todo if d.stale(s)]
    if changed:
        return 2, ["walk_review: %s changed after the review (%s) - an accept is for what the reviewer saw; have it reviewed "
                   "first (build, prepare --stale)%s" % (
                       d.name, ", ".join(changed), " - its two rounds are used, so reopen it for that: walk_review.py reopen "
                       "<course> --module %s --by \"<operator>\"" % d.module if int(rv.get("rounds", 1)) >= MAX_ROUNDS else "")]
    lines = []
    for s in todo:
        d.got[s]["accepted"] = dict({"by": str(by).strip(), "date": date.today().isoformat(), "why": str(why).strip(),
                                     "fails": list(d.got[s].get("fails") or [])}, **({"how": how} if how else {}))
        lines += ["  %s - %s" % (s, f) for f in d.got[s]["accepted"]["fails"] or ["not ok"]]
    save_json(review_file(course, d.module), rv)
    return 0, ["walk_review: %s - %s accepted %s as they are (%s): %s" % (d.name, str(by).strip(), count(d, todo), str(why).strip(), ", ".join(todo))] + lines


def reopen(course, module, by, how=""):
    """-> (exit code, [lines]). The operator has the leftovers fixed after all: the rounds start again, and the open
    slides may be reviewed again as they are"""
    d = Deck(course, module)
    rv = d.review
    if not rv:
        return 2, ["walk_review: no walk review to reopen for %s" % d.name]
    no = _operator(rv, by)
    if no:
        return 2, ["walk_review: " + no]
    today, again = date.today().isoformat(), []
    for s, v in list(d.got.items()):
        if not is_open(v):
            continue
        if d.gone(s):
            rv.setdefault("history", []).append(dict(d.got.pop(s), slide=s, left=today, why="no longer in the deck"))
        else:
            v["reopened"] = True
            again.append(s)
    rv["rounds"] = 0
    rv.setdefault("reopened", []).append(dict({"by": str(by).strip(), "date": today, "slides": again}, **({"how": how} if how else {})))
    save_json(review_file(course, d.module), rv)
    return 0, ["walk_review: %s reopened by %s - fix what is open, build, prepare --stale, and the rounds start again (%d at most)" % (
        d.name, str(by).strip(), MAX_ROUNDS)]


AGENT_ENV = ("AI_AGENT", "CLAUDECODE", "CLAUDE_CODE_ENTRYPOINT")


def how_run(env=None, tty=None):
    """how this command was run, for the record of an accept or a reopen: an agent's shell says so in its environment
    (and may still have a terminal for its input), a script has no terminal"""
    env = os.environ if env is None else env
    tty = bool(sys.stdin and sys.stdin.isatty()) if tty is None else tty
    return "typed in a terminal" if tty and not any(env.get(k) for k in AGENT_ENV) else "run by a session or a script"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("cmd", choices=("sheet", "sign-visual", "ai-check", "prepare", "faults", "sign", "verify", "accept", "reopen",
                                    "walk-tasks", "seen", "order"))
    ap.add_argument("course", help="the course root or its course\\ folder")
    ap.add_argument("--module")
    ap.add_argument("--slides")
    ap.add_argument("--stale", action="store_true", help="prepare: only the slides with no verdict for what they show now "
                                                         "(the default; kept so older commands still run)")
    ap.add_argument("--all", action="store_true", help="prepare / sheet: judge every slide and task page again, not only the "
                                                       "ones with no verdict for what they show now")
    ap.add_argument("--review")
    ap.add_argument("--built-by", action="append", help="sign: who built the module, and again for each one who fixed it - "
                                                         "the reviewer must be someone else")
    ap.add_argument("--by", help="accept / reopen: the operator")
    ap.add_argument("--why", help="accept: why the fails can ship")
    o = ap.parse_args(argv)
    slides = [x for x in (o.slides or "").split(",") if x.strip()] or None
    # the accept and the reopen are the operator's own: the factory cannot tell who runs them, so it records how
    how = how_run()
    if o.cmd == "seen":
        print(seen_earlier(o.course))
        return 0
    if o.cmd == "order":
        rc, lines = early_look(o.course)
        print("\n".join(lines))
        return rc
    if not o.module:
        ap.error("--module is needed for %s" % o.cmd)
    if o.cmd == "sheet":
        rc, lines = module_sheet(o.course, o.module, judge_all=o.all)
    elif o.cmd == "sign-visual":
        if not o.review:
            print("walk_review: sign-visual needs --review <visual.json>")
            return 2
        rc, lines = sign_visual(o.course, o.module, o.review, o.built_by)
    elif o.cmd == "ai-check":
        rc, lines = ai_check(o.course, o.module, o.by, o.built_by, how)
    elif o.cmd == "prepare":
        rc, lines = prepare(o.course, o.module, slides, not o.all)
    elif o.cmd == "walk-tasks":
        rc, said = walk_tasks(o.course, o.module)
        lines = [said] if said else []
    elif o.cmd == "faults":
        found = faults(o.course, o.module, set(slides) if slides else None)
        print("\n".join(fault_lines(found)) or "walk_review: no walk fault found on the pictures")
        return 1 if found else 0
    elif o.cmd == "sign":
        if not o.review:
            print("walk_review: sign needs --review <reviewer.json>")
            return 2
        rc, lines = sign(o.course, o.module, o.review, o.built_by)
    elif o.cmd == "accept":
        rc, lines = accept(o.course, o.module, o.by, o.why, slides, how)
    elif o.cmd == "reopen":
        rc, lines = reopen(o.course, o.module, o.by, how)
    else:
        ok, kind, msg = verify(o.course, o.module, slides)
        print(("OK: " if ok else "NOT DONE: ") + msg)
        if kind == "failing":
            print("\n".join("  " + x for x in open_fails(o.course, o.module, slides)))
        return 0 if ok else 1
    print("\n".join(lines))
    return rc


if __name__ == "__main__":
    sys.exit(main())
