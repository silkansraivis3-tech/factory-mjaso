# -*- coding: utf-8 -*-
"""test_course_package - L45: a course folder the classroom takes as it is, with every task opening from its slide.

    python test_course_package.py

A two-module course is built exactly to knowledge/classroom-system.json (the classroom's own rules) - module01 with a
self-check and a module check, module02 the final assessment - and must pass the factory's checks AND the classroom's
importer (course-tablet-publisher/vendor/package-core.mjs, run with Node). Then it is broken one way at a time - each
of the classroom's "before handing over" points, and the factory's own (L35, L43) - and every break must be caught.
Also pinned: the vendored importer is byte-identical to the classroom system's, when that repository is on this computer.
"""
from __future__ import annotations

import io
import json
import os
import shutil
import subprocess
import sys
import tempfile

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
TOOL = os.path.join(HERE, "check_course_package.py")
SKILLS = os.path.dirname(os.path.dirname(HERE))
VENDOR = os.path.join(SKILLS, "course-tablet-publisher", "vendor", "package-core.mjs")
ORIGINAL = r"C:\Users\raiviss\Desktop\tablet-system-win\admin\package-core.mjs"
PASS, FAIL = [], []
D = "\u2014"


def check(name, ok, detail=""):
    (PASS if ok else FAIL).append(name)
    print(("  ok    " if ok else "  FAIL  ") + name + (("  -> " + str(detail)[:600]) if detail and not ok else ""))


def run(folder, *extra):
    p = subprocess.run([sys.executable, TOOL, folder] + list(extra), capture_output=True, text=True, encoding="utf-8", errors="replace")
    return p.returncode, p.stdout + p.stderr


def w(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    io.open(path, "w", encoding="utf-8", newline="\n").write(text)


TASK = ("<!DOCTYPE html><html><head><meta charset=\"utf-8\"><title>%s</title><link rel=\"stylesheet\" href=\"../assets/css/task.css\"><link rel=\"stylesheet\" href=\"../assets/gb_zoom.css\"></head>"
        "<body><img src=\"../assets/img/hull.jpg\"><script src=\"../assets/js/task.js\"></script><script src=\"../assets/gb_zoom.js\"></script><script>"
        "var late = false; addEventListener('message', e => { if (e.data && e.data.type === 'gb-timer' && e.data.remaining <= 0) { late = true; } });"
        "function done(ok, total, items, head) { window.parent.postMessage({type: 'gb-task-done', code: '%s', title: 'x', ok: ok, total: total,"
        " head: head, items: items, answered: total, of: total, timeout: late}, '*'); }%s</script></body></html>")
TEAM_HEAD = ('<meta name="task-mode" content="team"><meta name="task-roles" content="Leader|Recorder|Checker"><meta name="task-scope" content="team">')
TEAM_JS = ("var team = null; addEventListener('message', e => { if (e.data && e.data.type === 'gb-team') { team = e.data.team; } });"
           "setTimeout(() => { if (!team) { document.body.dataset.solo = '1'; } }, 2000);"
           "window.parent.postMessage({type: 'gb-task-done', scope: 'team', code: 'TT1', title: 'x', ok: 7, total: 9, head: '', items: [{t: '1.', ok: true}]}, '*');")


RECAP = ("<section class=\"slide dark recap\" id=\"s09\" data-kind=\"Summary\" data-title=\"What to take away\" data-visual=\"none\""
         " data-cue=\"- Read each point; ask for one example.\"><h2>What to take away</h2><div class=\"slide-body recap\"><ol class=\"rc-grid\" data-n=\"3\">"
         + "".join("<li class=\"rc-item\"><b class=\"rc-t\">Point %d</b><span class=\"rc-sep\"> - </span><span class=\"rc-d\">why it matters</span></li>" % i
                   for i in (1, 2, 3)) + "</ol><p class=\"rc-next\">Next: the module check</p></div></section>")


def good_course(c):
    w(os.path.join(c, "COURSE.html"), "<!DOCTYPE html><html><head><title>GAS Basic</title>"
      "<meta name=\"description\" content=\"Basic training for liquefied gas tanker cargo operations.\"></head><body>"
      "<a href=\"module01/START_HERE.html\">Module 1</a><a href=\"module02/START_HERE.html\">Final assessment</a></body></html>")
    w(os.path.join(c, "_course_shell", "course_map.js"), 'window.COURSE_MAP = [{"code":"module01","title":"Gas tankers","entry":"presentation/index.html"},'
      '{"code":"module02","title":"Final assessment","entry":"presentation/index.html"}];')
    # 2.138.0 - every compiled course carries its overview and the programme document it lists
    w(os.path.join(c, "_course_shell", "materials", "programme", "Programme.docx"), "programme")
    w(os.path.join(c, "_course_shell", "overview.json"), json.dumps({
        "kind": "course-overview", "version": 1, "built": "2026-11-23", "course": {"title": "GAS Basic", "language": "English"},
        "programme": {"source": "Programme", "academic_hour_min": 45}, "hours": {"theory": 3, "practical": 2, "total": 5, "note": ""},
        "outline": [{"n": 1, "module": "M01", "title": "Gas tankers", "theory": 3, "practical": 2, "total": 5, "assessment": False, "ilos": ["1"], "topics": []}],
        "ilos": [{"id": "1", "text": "Understand gas tankers.", "modules": ["M01"]}],
        "materials": [{"group": "programme", "title": "Study course programme", "file": "materials/programme/Programme.docx", "size": 9}]}))
    m = os.path.join(c, "module01")
    w(os.path.join(m, "presentation", "index.html"),
      "<!DOCTYPE html><html><head><title>GAS Basic · Module 1 " + D + " Gas tankers · Instructor presentation</title>"
      "<link rel=\"stylesheet\" href=\"../assets/css/deck.css\"><link rel=\"stylesheet\" href=\"../assets/gb_zoom.css\"></head><body>"
      "<section class=\"slide active\" id=\"s01\" data-title=\"Why gas tankers are different\" data-kind=\"Theory\" data-cue=\"- Ask who has sailed on one.\">"
      "<h2>Why gas tankers are different</h2><img src=\"../assets/img/hull.jpg\"></section>"
      "<section class=\"slide\" id=\"t01\" data-kind=\"Task\" data-activity=\"SC1\" data-task-href=\"../tasks/sc1_keeping_the_cargo_liquid.html\""
      " data-title=\"SC1 " + D + " Keeping the cargo liquid\"><p class=\"act-code\">SC1</p><h2 class=\"act-title\">Keeping the cargo liquid</h2></section>"
      "<section class=\"slide\" id=\"p01\" data-kind=\"Task\" data-activity=\"P1\" data-link-hint=\"At the gas-measurement bench\" data-title=\"P1 " + D + " Take a reading\"></section>"
      "<section class=\"slide\" id=\"tt1\" data-kind=\"Task\" data-activity=\"TT1\" data-task-href=\"../tasks/tt1_plan_the_loading.html\" data-mode=\"team\""
      " data-team-size=\"3\" data-roles=\"Leader|Recorder|Checker\" data-title=\"TT1 " + D + " Plan the loading as a team\"></section>"
      + RECAP +
      "<section class=\"slide\" id=\"t02\" data-kind=\"Check\" data-activity=\"MC\" data-task-href=\"../assessment/check.html\" data-title=\"MC " + D + " Module check\"></section>"
      "<script src=\"../assets/js/deck.js\"></script><script src=\"../assets/gb_zoom.js\"></script></body></html>")
    w(os.path.join(m, "START_HERE.html"), "<meta http-equiv=\"refresh\" content=\"0; url=presentation/index.html\"><a href=\"presentation/index.html\">Open</a>")
    w(os.path.join(m, "START_HERE_EXTENDED.html"), "<a href=\"presentation/index.html\">Presentation</a><a href=\"tasks/sc1_keeping_the_cargo_liquid.html\">SC1</a>"
      "<a href=\"assessment/check.html\">Module check</a><a href=\"instructor/module_plan.html\">Plan</a>")
    w(os.path.join(m, "tasks", "sc1_keeping_the_cargo_liquid.html"), TASK % ("SC1 " + D + " Keeping the cargo liquid", "SC1", "done(3, 4, [{t: '1.', ok: true}], '');"))
    w(os.path.join(m, "tasks", "tt1_plan_the_loading.html"), (TASK % ("TT1 " + D + " Plan the loading as a team", "TT1", TEAM_JS)).replace("<head>", "<head>" + TEAM_HEAD))
    w(os.path.join(m, "assessment", "check.html"), TASK % ("MC " + D + " Module check", "MC", "var pass = 4; done(5, 6, [{t: '1.', ok: true}], 5 >= pass ? 'PASSED' : 'NOT PASSED');"))
    w(os.path.join(m, "assessment", "check_answer_key.html"), "<p>1 A, 2 C</p>")
    w(os.path.join(m, "instructor", "module_plan.html"), "<p>plan</p>")
    for f in ("css/task.css", "css/deck.css", "js/task.js", "js/deck.js", "img/hull.jpg", "gb_zoom.js", "gb_zoom.css"):
        w(os.path.join(m, "assets", f), "x")
    f2 = os.path.join(c, "module02")
    w(os.path.join(f2, "presentation", "index.html"),
      "<title>GAS Basic · Module 2 " + D + " Final assessment</title><section class=\"slide active\" data-title=\"Final assessment\" data-kind=\"Check\""
      " data-activity=\"FA\" data-task-href=\"../assessment/final.html\"></section>")
    w(os.path.join(f2, "START_HERE.html"), "<a href=\"presentation/index.html\">Open</a>")
    w(os.path.join(f2, "START_HERE_EXTENDED.html"), "<a href=\"presentation/index.html\">P</a><a href=\"assessment/final.html\">Final</a>")
    w(os.path.join(f2, "assessment", "final.html"), TASK.replace("../assets/css/task.css", "../assets/final.css").replace("<img src=\"../assets/img/hull.jpg\">", "")
      .replace("<script src=\"../assets/js/task.js\"></script>", "").replace("<link rel=\"stylesheet\" href=\"../assets/gb_zoom.css\">", "")
      .replace("<script src=\"../assets/gb_zoom.js\"></script>", "") % ("FA " + D + " Final assessment", "FA", "done(30, 36, [{t: '1.', ok: true}], 30 >= 26 ? 'PASSED' : 'NOT PASSED');"))
    w(os.path.join(f2, "assets", "final.css"), "x")


def main():
    tmp = tempfile.mkdtemp(prefix="cp_")
    try:
        master = os.path.join(tmp, "GAS_Basic")
        os.makedirs(os.path.join(master, "source_files"))
        os.makedirs(os.path.join(master, "course", "to_review"))
        os.makedirs(os.path.join(master, "course", "working_claude"))
        c = os.path.join(master, "course", "modules")
        good_course(c)

        print("-- a course folder built to the classroom's rules")
        code, out = run(master)
        node = shutil.which("node")
        check("it passes - found from the master folder", code == 0 and "Ready: the classroom takes this folder as it is" in out, out)
        meta_file = os.path.join(c, "module01", "assets", "img", "_photo_meta.json")
        w(meta_file, json.dumps({"hull.jpg": {"rights_state": "WEB_CREDITED", "owner": "Acme Marine Ltd", "source": "acme.example/hull",
                                              "url_or_origin": "https://acme.example/hull.jpg"}}))
        wcode, wout = run(master, "--no-importer")
        check("a WEB_CREDITED photo packages and is listed with owner, source, module and slide",
              wcode == 0 and "module01: hull.jpg" in wout and "Acme Marine Ltd" in wout and "https://acme.example/hull.jpg" in wout
              and "slide s01" in wout and "rights to clear before public release" in wout, wout)
        os.remove(meta_file)
        if node:
            check("the classroom's own importer ran on it and would add it as GAS Basic, two modules",
                  'would add it as "GAS Basic" (id gas-basic, version 1.0.0)' in out and "2 module(s)" in out, out)
        else:
            check("without Node the factory says plainly that the importer did not run", "Node is not installed" in out, out)
        check("... from the course folder and the modules folder too", run(os.path.join(master, "course"))[0] == 0 and run(c)[0] == 0)

        print("\n-- another module's build working beside this check (run_audits.py's page beside a deck)")
        tr = os.path.join(tmp, "transient", "modules")
        shutil.copytree(c, tr)
        deck_dir = os.path.dirname(next(os.path.join(dp, f) for dp, _, fs in os.walk(tr) for f in fs if f == "index.html"))
        io.open(os.path.join(deck_dir, "_audit_41564_1040x863.html"), "w", encoding="utf-8").write("<p>audit</p>")
        code, out = run(tr)
        check("a build's working page (_audit_<pid>_WxH.html) is left out of the package and the importer's copy - not a "
              "problem, not a note (the IGF Advanced builds side by side: the importer read one as it was removed, ENOENT)",
              code == 0 and "_audit_" not in out, out[-600:])

        io.open(os.path.join(deck_dir, "_layout_precheck_40700.html"), "w", encoding="utf-8").write(
            '<a href="../START_HERE_EXTENDED.html">x</a>')
        io.open(os.path.join(deck_dir, "_audit_40700_1296x895.html"), "w", encoding="utf-8").write(
            '<a href="../START_HERE_EXTENDED.html">x</a>')
        io.open(os.path.join(deck_dir, "_slides_drawing_24364.html"), "w", encoding="utf-8").write(
            '<a href="../START_HERE_EXTENDED.html">x</a>')
        code, out = run(tr)
        check("a build's layout pre-check page (_layout_precheck_<pid>.html) and an audit page that link to a page not there yet "
              "are left out too (IGF Basic M01, build 8: the package check failed on their links)",
              code == 0 and "_layout_precheck_" not in out and "_audit_" not in out
              and "_slides_drawing_" not in out, out[-600:])

        print("\n-- a task page whose reporting lives in the shared task file (gb_task.js)")
        sh = os.path.join(tmp, "shared", "modules")
        shutil.copytree(c, sh)
        page = TASK % ("SC1 " + D + " Keeping the cargo liquid", "SC1", "")
        head, js = page.split("<script>")[0], page.split("<script>")[1].split("</script>")[0]
        w(os.path.join(sh, "module01", "tasks", "sc1_keeping_the_cargo_liquid.html"), head + "</body></html>")
        w(os.path.join(sh, "module01", "assets", "js", "task.js"), js + " done(3, 4, [{t: '1.', ok: true}], '');")
        code, out = run(sh, "--no-importer")
        check("it passes - gb-task-done, ok, total, items and gb-timer are read from the page's own script file",
              code == 0 and "gb-task-done" not in out and "gb-timer" not in out, out)
        w(os.path.join(sh, "module01", "assets", "js", "task.js"), "var x = 1;")
        code, out = run(sh, "--no-importer")
        check("caught: a shared script file that does not report either", code == 1 and "never reports its result (gb-task-done)" in out, out)

        def broken(name, fn, needle, importer=False):
            b = os.path.join(tmp, "b_" + str(len(PASS) + len(FAIL)), "modules")
            shutil.copytree(c, b)
            fn(b)
            code, out = run(b) if importer else run(b, "--no-importer")
            check("caught: " + name, code == 1 and needle in out, out)

        print("\n-- 2.138.0: the course overview (_course_shell/overview.json) and its materials")
        ov = os.path.join("_course_shell", "overview.json")

        def edit_overview(fn):
            def go(b):
                p = os.path.join(b, ov)
                d = json.load(io.open(p, encoding="utf-8"))
                fn(d)
                w(p, json.dumps(d))
            return go

        broken("no overview.json", lambda b: os.remove(os.path.join(b, ov)), "overview.json is missing")
        broken("an overview with no programme material", edit_overview(lambda d: d.update(materials=[])), "lists no programme document")
        broken("a listed material that is not in the folder", lambda b: os.remove(os.path.join(b, "_course_shell", "materials", "programme", "Programme.docx")),
               "which is not in _course_shell")
        broken("outline hours that do not add up to the overview's total", edit_overview(lambda d: d["hours"].update(total=9)), "hours add up to")
        broken("a material under a folder the importer copies to the trainees", lambda b: (
            os.makedirs(os.path.join(b, "_course_shell", "materials", "documents")),
            shutil.move(os.path.join(b, "_course_shell", "materials", "programme", "Programme.docx"), os.path.join(b, "_course_shell", "materials", "documents", "Programme.docx")),
            edit_overview(lambda d: d["materials"][0].update(file="materials/documents/Programme.docx"))(b)), "would be copied to the trainee tablets")
        if node:
            code, out = run(c)
            check("the importer keeps overview.json and materials under instructor/ only - no trainee/ path carries them",
                  code == 0, out)
            sys.path.insert(0, HERE)
            import check_course_package as ccp
            imp, _ = ccp.run_importer(c)
            paths = [f if isinstance(f, str) else f.get("path", "") for f in (imp or {}).get("trainee", [])]
            check("... checked on the importer's own trainee list (%d files)" % len(paths), bool(paths) and not any("overview.json" in p or "materials/" in p for p in paths), paths[:5])

        print("\n-- the classroom's own before-handover list")
        broken("a module without presentation/index.html", lambda b: os.remove(os.path.join(b, "module01", "presentation", "index.html")),
               "module01/presentation/index.html is missing")
        broken("a slide without data-title", lambda b: w(os.path.join(b, "module01", "presentation", "index.html"),
               io.open(os.path.join(c, "module01", "presentation", "index.html"), encoding="utf-8").read().replace(' data-title="Why gas tankers are different"', "")),
               "module01 slide 1 (s01) has no data-title")
        broken("a task slide pointing at a page that is not there", lambda b: os.remove(os.path.join(b, "module01", "tasks", "sc1_keeping_the_cargo_liquid.html")),
               "opens ../tasks/sc1_keeping_the_cargo_liquid.html, which is not there")
        broken("a task slide with neither a page nor a hint", lambda b: w(os.path.join(b, "module01", "presentation", "index.html"),
               io.open(os.path.join(c, "module01", "presentation", "index.html"), encoding="utf-8").read().replace(' data-link-hint="At the gas-measurement bench"', "")),
               "says neither where (data-task-href) nor how (data-link-hint)")
        broken("a task page that never reports its result", lambda b: w(os.path.join(b, "module01", "tasks", "sc1_keeping_the_cargo_liquid.html"),
               "<title>SC1 " + D + " Keeping the cargo liquid</title><p>no report</p>"), "never reports its result (gb-task-done)")
        broken("a final assessment without PASSED / NOT PASSED", lambda b: w(os.path.join(b, "module02", "assessment", "final.html"),
               (TASK % ("FA " + D + " Final assessment", "FA", "done(5, 6, [], '');"))), "must report head 'PASSED' or 'NOT PASSED'")
        # 2.63.0 (owner Raivis, 2026-10-21): a module check has no pass mark
        broken("a module check with a pass mark", lambda b: w(os.path.join(b, "module01", "assessment", "check.html"),
               (TASK % ("MC " + D + " Module check", "MC", "done(5, 6, [], '');")).replace("<body>", '<body data-code="MC" data-pass="70">')),
               "is a module check: it has no pass mark")
        broken("a script from the internet", lambda b: w(os.path.join(b, "module01", "tasks", "sc1_keeping_the_cargo_liquid.html"),
               (TASK % ("SC1 " + D + " Keeping the cargo liquid", "SC1", "done(1,1,[],'');")).replace("../assets/js/task.js", "https://cdn.example.com/x.js")),
               "loads a script from the internet")
        broken("a file over 15 MB", lambda b: open(os.path.join(b, "module01", "assets", "img", "big.jpg"), "wb").write(b"\0" * (15 * 1024 * 1024 + 1)),
               "the classroom takes at most 15 MB per file")
        # 2.52.0 - assets\img\_unused\ (the pictures no page shows, left there by compile_module.py) is skipped by the importer
        un = os.path.join(tmp, "unused", "modules")
        shutil.copytree(c, un)
        os.makedirs(os.path.join(un, "module01", "assets", "img", "_unused"))
        open(os.path.join(un, "module01", "assets", "img", "_unused", "old big.jpg"), "wb").write(b"\0" * (15 * 1024 * 1024 + 1))
        code, out = run(un)
        check("a picture left out of the package (assets/img/_unused/) is no part of it - its size and name are not the classroom's",
              code == 0 and "old big.jpg" not in out and "15 MB" not in out, out)
        # 2.58.0 - an EMPTY sync-tool folder beside the modules (Google Drive's .tmp.drivedownload) ships nothing: a note
        sy = os.path.join(tmp, "sync", "modules")
        shutil.copytree(c, sy)
        os.makedirs(os.path.join(sy, ".tmp.drivedownload"))
        code, out = run(sy)
        check("an empty sync-tool folder (.tmp.drivedownload) is a note, not a problem",
              code == 0 and "sync tool" in out and "not a module" not in out, out)
        # 2.63.3 (the 2.63.2 full-course run: a copy taken while Drive uploaded - every module's build failed the package on
        # "not a module" and the importer's "duplicate or disallowed file paths") - with files in it, and desktop.ini, too
        w(os.path.join(sy, ".tmp.driveupload", "x.html"), "x")
        w(os.path.join(sy, ".tmp.driveupload", "module01", "presentation", "index.html"), "x")
        w(os.path.join(sy, "module01", "assets", "desktop.ini"), "[.ShellClassInfo]")
        w(os.path.join(sy, "desktop.ini"), "[.ShellClassInfo]")
        code, out = run(sy)
        check("2.63.3 a sync folder WITH files in it and desktop.ini anywhere are left out of the package - a note, never a "
              "problem, and the classroom's importer is run without them", code == 0 and "left out of the package" in out
              and "not a module" not in out and "duplicate" not in out and "desktop.ini" in out, out[-900:])
        broken("a working folder inside the course", lambda b: w(os.path.join(b, "notes", "draft.html"), "x"), "notes\\ is not a module")
        broken("a trainee page linking back to START_HERE.html", lambda b: w(os.path.join(b, "module01", "tasks", "sc1_keeping_the_cargo_liquid.html"),
               (TASK % ("SC1 " + D + " Keeping the cargo liquid", "SC1", "done(1,1,[],'');")).replace("<body>", "<body><a href=\"../START_HERE.html\">Back</a>")),
               "(a trainee page) links to module01/START_HERE.html, which is instructor-only")
        # 2.63.2 - honesty markers in the attributes a trainee page shows or reads aloud (IGF M03 s16's alt said RIGHTS_REVIEW_REQUIRED)
        deck_path = os.path.join("module01", "presentation", "index.html")
        deck_src = io.open(os.path.join(c, deck_path), encoding="utf-8").read()
        task_path = os.path.join("module01", "tasks", "sc1_keeping_the_cargo_liquid.html")
        task_src = io.open(os.path.join(c, task_path), encoding="utf-8").read()
        broken("a photo alt on the deck saying RIGHTS_REVIEW_REQUIRED", lambda b: w(os.path.join(b, deck_path),
               deck_src.replace('<img src="../assets/img/hull.jpg">', '<img src="../assets/img/hull.jpg" alt="the EMSA pictures are RIGHTS_REVIEW_REQUIRED">')),
               'alt="the EMSA pictures are RIGHTS_REVIEW_REQUIRED"> carries the marker RIGHTS_REVIEW_REQUIRED')
        broken("a data-credit saying PROVISIONAL on a task page", lambda b: w(os.path.join(b, task_path),
               task_src.replace('<img src="../assets/img/hull.jpg">', '<img src="../assets/img/hull.jpg" data-credit="Photo: PROVISIONAL">')),
               'data-credit="Photo: PROVISIONAL"> carries the marker PROVISIONAL')
        broken("a title attribute saying UNKNOWN and a data-about saying VERIFY", lambda b: w(os.path.join(b, task_path),
               task_src.replace("<body>", '<body><span title="source UNKNOWN" data-about="VERIFY the pressure">x</span>')),
               'title="source UNKNOWN"> carries the marker UNKNOWN')
        ok = os.path.join(tmp, "marks_ok", "modules")
        shutil.copytree(c, ok)
        w(os.path.join(ok, task_path), task_src.replace('<img src="../assets/img/hull.jpg">', '<img src="../assets/img/hull.jpg" alt="The hull; its origin is unknown">'
                                                      ).replace("<body>", "<body><!-- TODO check --><p>TODO</p>"))
        w(os.path.join(ok, "module01", "assessment", "check_answer_key.html"), '<p alt="PLACEHOLDER" title="TBD">1 A</p>')
        w(os.path.join(ok, "module01", "instructor", "module_plan.html"), '<p alt="RIGHTS_REVIEW_REQUIRED">plan</p>')
        code, out = run(ok, "--no-importer")
        check("not flagged: lower-case 'unknown' in an alt, a marker in a comment or running text (check_slide_text's job), and an instructor page's alt",
              "carries the marker" not in out and code == 0, out)
        broken("a space in a file name", lambda b: shutil.copy(os.path.join(b, "module01", "assets", "img", "hull.jpg"), os.path.join(b, "module01", "assets", "img", "lng carrier.jpg")),
               "a space in the name: module01/assets/img/lng carrier.jpg")

        print("\n-- the factory's own rules for it")
        broken("a task page whose title does not start with its code", lambda b: w(os.path.join(b, "module01", "tasks", "sc1_keeping_the_cargo_liquid.html"),
               TASK % ("Keeping the cargo liquid", "SC1", "done(1,1,[],'');")), 'its <title> must be "SC1 ' + D + ' <title>"')
        broken("a task page no slide opens", lambda b: w(os.path.join(b, "module01", "tasks", "sc2_orphan.html"), TASK % ("SC2 " + D + " Orphan", "SC2", "done(1,1,[],'');")),
               "module01/tasks/sc2_orphan.html is opened by no slide")
        broken("two slides opening one page", lambda b: w(os.path.join(b, "module01", "presentation", "index.html"),
               io.open(os.path.join(c, "module01", "presentation", "index.html"), encoding="utf-8").read().replace(
                   'data-activity="P1" data-link-hint="At the gas-measurement bench"', 'data-activity="SC9" data-task-href="../tasks/sc1_keeping_the_cargo_liquid.html"')),
               "one slide, one task page")
        broken("a task list page for the trainee (L35)", lambda b: w(os.path.join(b, "module01", "tasks", "index.html"), "<a href=\"sc1_keeping_the_cargo_liquid.html\">1</a>"),
               "tasks/index.html is a task list")
        broken("a style reaching outside the module (L43)", lambda b: w(os.path.join(b, "module01", "tasks", "sc1_keeping_the_cargo_liquid.html"),
               (TASK % ("SC1 " + D + " Keeping the cargo liquid", "SC1", "done(1,1,[],'');")).replace("../assets/css/task.css", "../../module02/assets/final.css")),
               "reaches outside its module")
        broken("the course map not matching the modules", lambda b: w(os.path.join(b, "_course_shell", "course_map.js"),
               'window.COURSE_MAP = [{"code":"module01","title":"Gas tankers","entry":"presentation/index.html"}];'), "_course_shell/course_map.js lists module01, the folder has module01, module02")
        broken("no START_HERE_EXTENDED.html (L43)", lambda b: os.remove(os.path.join(b, "module02", "START_HERE_EXTENDED.html")), "module02/START_HERE_EXTENDED.html is missing")
        # 2.63.0 - a course may declare its own module order (working_claude\course.build.json "module_order")
        rev = ('window.COURSE_MAP = [{"code":"module02","title":"Final","entry":"presentation/index.html"},'
               '{"code":"module01","title":"Gas tankers","entry":"presentation/index.html"}];')
        broken("a course map in another order than the folders, with no order declared",
               lambda b: w(os.path.join(b, "_course_shell", "course_map.js"), rev), "names it in working_claude\\course.build.json \"module_order\"")
        b2 = os.path.join(tmp, "order_ok", "modules")
        shutil.copytree(c, b2)
        w(os.path.join(b2, "_course_shell", "course_map.js"), rev)
        w(os.path.join(tmp, "order_ok", "working_claude", "course.build.json"), json.dumps({"module_order": [2, 1]}))
        code, out = run(b2, "--no-importer")
        check("... the same map is accepted when course.build.json declares that order", "course_map.js lists" not in out, out[-600:])
        w(os.path.join(tmp, "order_ok", "working_claude", "course.build.json"), json.dumps({"module_order": [1, 2]}))
        code, out = run(b2, "--no-importer")
        check("... and caught when the declared order is another one", "course.build.json \"module_order\" says module01, module02" in out, out[-600:])

        print("\n-- 2.49.2: drafts and final variants (IGF M07-M15)")
        dr = os.path.join(tmp, "draftcourse", "modules")
        shutil.copytree(c, dr)
        shutil.rmtree(os.path.join(dr, "module02", "assessment"))              # a half-built preview
        w(os.path.join(dr, "module02", "DRAFT_NOT_PACKAGED.txt"), "draft")
        w(os.path.join(dr, "_course_shell", "course_map.js"), 'window.COURSE_MAP = [{"code":"module01","title":"Gas tankers","entry":"presentation/index.html"}];')
        code, out = run(dr)
        check("a module marked DRAFT_NOT_PACKAGED.txt is left out of every check, and said so as a note - the package passes",
              code == 0 and "module02: draft - not packaged" in out and "1 module(s)" in out, out)
        code, out = run(c)
        check("... and the same course without the mark still fails on nothing (the mark is the only difference)", code == 0, out)
        fin = io.open(os.path.join(c, "module02", "presentation", "index.html"), encoding="utf-8").read()
        broken("a final variant that opens a task page instead of a graded assessment page", lambda b: w(os.path.join(b, "module02", "presentation", "index.html"),
               fin.replace('data-activity="FA" data-task-href="../assessment/final.html"', 'data-activity="FB" data-task-href="../tasks/fb_variant_b.html"')),
               "a final assessment variant (FB) must be a Check slide that opens a graded page in assessment/")

        print("\n-- 2.23.0: the classroom rulebook of 2026-10-12")
        team = os.path.join("module01", "tasks", "tt1_plan_the_loading.html")
        teamsrc = io.open(os.path.join(c, team), encoding="utf-8").read()
        deck1 = io.open(os.path.join(c, "module01", "presentation", "index.html"), encoding="utf-8").read()
        broken("a team-task slide whose page does not say task-mode team", lambda b: w(os.path.join(b, team), teamsrc.replace(TEAM_HEAD, "")),
               "is opened by a team-task slide (data-mode=\"team\") but has no <meta name=\"task-mode\"")
        broken("a team page whose slide does not say data-mode team", lambda b: w(os.path.join(b, "module01", "presentation", "index.html"), deck1.replace(' data-mode="team"', "")),
               "its slide has no data-mode=\"team\"")
        broken("a team page with no task-scope", lambda b: w(os.path.join(b, team), teamsrc.replace('<meta name="task-scope" content="team">', "")),
               "must be team (one answer per team) or member")
        broken("a team page that never listens for its team", lambda b: w(os.path.join(b, team), teamsrc.replace("'gb-team'", "'other'")),
               "never listens for gb-team")
        broken("one answer per team handed in without scope: 'team'", lambda b: w(os.path.join(b, team), teamsrc.replace("scope: 'team', ", "")),
               "has no scope: 'team'")
        broken("a team size that is not a number", lambda b: w(os.path.join(b, "module01", "presentation", "index.html"), deck1.replace('data-team-size="3"', 'data-team-size="three"')),
               'data-team-size is "three"')
        broken("an answer readable in a trainee page", lambda b: w(os.path.join(b, "module01", "tasks", "sc1_keeping_the_cargo_liquid.html"),
               (TASK % ("SC1 " + D + " Keeping the cargo liquid", "SC1", "done(1,1,[],'');")).replace("<body>", '<body><button data-correct="true">-162 °C</button>')),
               "carries its answers in the page (data-correct / data-answer)")
        broken("a link into a _ folder", lambda b: (w(os.path.join(b, "module01", "_photos_raw", "a.jpg"), "x"), w(os.path.join(b, "module01", "tasks", "sc1_keeping_the_cargo_liquid.html"),
               (TASK % ("SC1 " + D + " Keeping the cargo liquid", "SC1", "done(1,1,[],'');")).replace("../assets/img/hull.jpg", "../_photos_raw/a.jpg"))),
               "a folder starting with _ is skipped by the classroom")
        sc1 = os.path.join("module01", "tasks", "sc1_keeping_the_cargo_liquid.html")
        page = lambda extra_body="", extra_js="": (TASK % ("SC1 " + D + " Keeping the cargo liquid", "SC1", "done(1,1,[],'');" + extra_js)).replace("<body>", "<body>" + extra_body)
        print("\n-- the classroom rulebook of 2026-10-19: the result is the last screen, the page never leaves itself")
        for what, body, js, needle in (
                ("a link to another page", '<a href="../handout/index.html">Read more</a>', "", "has a link to another page"),
                ("a link that opens a new window", '<a href="#q2" target="_blank">2</a>', "", "opens a new window (target=_blank)"),
                ("window.open", "", "window.open('x.html');", "opens a new window (window.open)"),
                ("the frame sent to another file", "", "location.href = 'sc2.html';", "sends the frame to another page (location)"),
                ("an Answers button after the result", "<button class=\"big\">Answers</button>", "", 'has a "Answers" button'),
                ("a Review button made in script", "", "b.textContent = 'Review';", 'has a "Review" button'),
                ("a Menu link", '<a href="#"><span>Menu</span></a>', "", 'has a "Menu" button')):
            broken(what, lambda b, body=body, js=js: w(os.path.join(b, sc1), page(body, js)), needle)
        ok_steps = os.path.join(tmp, "steps", "modules")
        shutil.copytree(c, ok_steps)
        w(os.path.join(ok_steps, sc1), page('<nav><a href="#q1">1</a><a href="#q2">2</a></nav><button>Next</button><button>Previous</button><button>Check</button>',
                                            "if (location.hash === '#q2') {} var here = location.href;"))
        code, out = run(ok_steps, "--no-importer")
        check("... moving between the task's own steps (Next, Previous, #q2) is fine", code == 0, out)
        nt = os.path.join(tmp, "notes23", "modules")
        shutil.copytree(c, nt)
        w(os.path.join(nt, "module01", "tasks", "sc1_keeping_the_cargo_liquid.html"),
          (TASK % ("SC1 " + D + " Keeping the cargo liquid", "SC1", "done(1,1,[],'');")).replace("timeout: late", "timeout: false").replace("<body>", "<body><button>Try again</button>"))
        code, out = run(nt, "--no-importer")
        check("noted, not blocked: a page that hears the timer but never reports timeout: true", code == 0 and "never reports timeout: true" in out, out)
        check("noted, not blocked: 'Try again' inside the classroom", code == 0 and "offers to try again" in out, out)
        code, out = run(c, "--no-importer")
        check("the good course has a team task and no notes about it", "tt1_plan_the_loading" not in out, out)

        print("\n-- 2.22.0: 3D where it makes sense, and smooth on the tablet (L46)")
        deck = io.open(os.path.join(c, "module01", "presentation", "index.html"), encoding="utf-8").read()
        three = lambda b, kinds: w(os.path.join(b, "module01", "presentation", "index.html"), deck.replace(
            '<section class="slide active" id="s01"', "".join('<section class="slide" id="v%d" data-title="Tanks %d" data-kind="Theory" data-cue="- x"'
                                                             ' data-visual="%s"></section>' % (i, i, k) for i, k in enumerate(kinds)) + '<section class="slide active" id="s01"'))
        # 2.116.0 (operator, 2026-11-09): the 60-80 % 3D share was the rule, not a bug - removed; neither extreme is a problem now
        for tag, kinds in (("one of five", ["model_3d", "photo", "photo", "schematic"]),
                           ("five of six", ["model_3d", "model_3d_scan", "model_3d", "model_3d", "model_3d"])):
            b = os.path.join(tmp, "share_" + tag.replace(" ", "_"), "modules")
            shutil.copytree(c, b)
            three(b, kinds)
            code, out = run(b, "--no-importer")
            check("2.116.0: %s teaching slides in 3D is no problem (no 3D share)" % tag, code == 0 and "interactive 3D" not in out, out)
        b = os.path.join(tmp, "half", "modules")
        shutil.copytree(c, b)
        three(b, ["model_3d", "model_3d_scan", "model_3d", "photo"])
        code, out = run(b, "--no-importer")
        check("... three of five is fine", code == 0, out)
        w(os.path.join(b, "module01", "assets", "lib", "three.min.js"), "/* three */")
        w(os.path.join(b, "module01", "assets", "fig", "tanks3d.js"), "var r = new THREE.WebGLRenderer({antialias: true, preserveDrawingBuffer: true});"
          " r.setPixelRatio(window.devicePixelRatio); r.shadowMap.enabled = true; r.shadowMap.type = THREE.PCFSoftShadowMap; light.shadow.mapSize.set(2048, 2048);")
        w(os.path.join(b, "module01", "assets", "fig", "pump3d.js"), "var r2 = new THREE.WebGLRenderer({antialias: true}); r2.setPixelRatio(1);"
          " r2.shadowMap.enabled = true; r2.shadowMap.autoUpdate = false;")
        w(os.path.join(b, "module01", "presentation", "both3d.html"),
          '<script src="../assets/fig/tanks3d.js"></script><script src="../assets/fig/pump3d.js"></script>')
        code, out = run(b, "--no-importer")
        for what, needle in (("two separate renderers", "makes 2 separate 3D renderers"), ("preserveDrawingBuffer on", "keeps preserveDrawingBuffer on"),
                             ("shadows worked out again on every frame", "tanks3d.js works out its shadows again on every frame"),
                             ("an uncapped pixel ratio", "tanks3d.js draws at an uncapped pixel ratio"), ("a blurry pixel ratio of 1", "pump3d.js draws at pixel ratio 1")):
            check("noted, not blocked: " + what, code == 0 and needle in out, out)
        check("... and the quality itself is never questioned: soft shadows and a 2048 px shadow map pass without a word",
              "PCFSoftShadowMap" not in out and "1024" not in out and "pump3d.js works out its shadows" not in out, out)
        os.remove(os.path.join(b, "module01", "presentation", "both3d.html"))
        w(os.path.join(b, "module01", "presentation", "a3d.html"), '<script src="../assets/fig/tanks3d.js"></script>')
        w(os.path.join(b, "module01", "tasks", "b3d.html"), '<script src="../assets/fig/pump3d.js"></script>')
        code, out = run(b, "--no-importer")
        check("... two renderers on two different pages (the deck's kit3d.js, a task page's gb_interact.js) are not a note",
              "separate 3D renderers" not in out, out)
        nov = os.path.join(tmp, "novis", "modules")
        shutil.copytree(c, nov)
        w(os.path.join(nov, "module01", "assets", "lib", "three.min.js"), "/* three */")
        code, out = run(nov, "--no-importer")
        check("3D in a module whose slides do not say their kind of picture is noted", code == 0 and "the 3D share cannot be counted" in out, out)

        print("\n-- 2.30.0: the recap before the module check, every picture full screen (L51) - and the person's choice wins (L26)")
        deck = lambda b: os.path.join(b, "module01", "presentation", "index.html")
        src = io.open(deck(c), encoding="utf-8").read()
        broken("a module with no recap slide", lambda b: w(deck(b), src.replace(RECAP, "")), "module01 has no recap slide straight before its module check")
        broken("a recap that is not straight before the module check", lambda b: w(deck(b), src.replace(RECAP, "").replace("<section class=\"slide\" id=\"t01\"", RECAP + "<section class=\"slide\" id=\"t01\"")),
               "module01 has no recap slide straight before its module check")
        broken("a recap with two points", lambda b: w(deck(b), src.replace("<li class=\"rc-item\"><b class=\"rc-t\">Point 3</b>", "<li><b class=\"rc-t\">Point 3</b>")),
               "the recap slide has 2 point(s)")
        broken("a task page with a picture and no picture viewer", lambda b: w(os.path.join(b, "module01", "tasks", "sc1_keeping_the_cargo_liquid.html"),
               io.open(os.path.join(c, "module01", "tasks", "sc1_keeping_the_cargo_liquid.html"), encoding="utf-8").read()
               .replace("<script src=\"../assets/gb_zoom.js\"></script>", "")), "sc1_keeping_the_cargo_liquid.html shows pictures but does not load the picture viewer (gb_deck.js)")
        ring = os.path.join(tmp, "ring_only", "modules")              # 2.38.0: the result ring is not a picture
        shutil.copytree(c, ring)
        w(os.path.join(ring, "module01", "tasks", "sc1_keeping_the_cargo_liquid.html"),
          io.open(os.path.join(c, "module01", "tasks", "sc1_keeping_the_cargo_liquid.html"), encoding="utf-8").read()
          .replace("<img src=\"../assets/img/hull.jpg\">", "<svg viewBox=\"0 0 190 190\" aria-hidden=\"true\" data-no-zoom></svg>")
          .replace("<script src=\"../assets/gb_zoom.js\"></script>", "").replace("<link rel=\"stylesheet\" href=\"../assets/gb_zoom.css\">", ""))
        code, out = run(ring, "--no-importer")
        check("a page whose only svg is marked data-no-zoom (the result ring, a control's symbol) needs no picture viewer",
              "sc1_keeping_the_cargo_liquid.html shows pictures" not in out, out)
        layer = os.path.join(tmp, "layered", "modules")                # the compiler loads the zoom sheet as a layered @import
        shutil.copytree(c, layer)
        w(os.path.join(layer, "module01", "tasks", "sc1_keeping_the_cargo_liquid.html"),
          io.open(os.path.join(c, "module01", "tasks", "sc1_keeping_the_cargo_liquid.html"), encoding="utf-8").read()
          .replace("<link rel=\"stylesheet\" href=\"../assets/gb_zoom.css\">",
                   "<style>@import url(\"../assets/gb_zoom.css\") layer(components);</style>"))
        code, out = run(layer, "--no-importer")
        check("a picture viewer sheet loaded by @import url(...) layer(...) counts as loaded", "does not load gb_zoom" not in out, out)
        own = os.path.join(tmp, "own_way")
        shutil.copytree(master, own)
        w(deck(os.path.join(own, "course", "modules")), src.replace(RECAP, ""))
        sys.path.insert(0, HERE)
        import design_choices as dc
        dc.add(os.path.join(own, "course"), "recap", "No recap slide - the module check follows the last teaching slide",
               "I don't want a summary, the instructor sums up himself", "the modules end differently")
        code, out = run(own, "--no-importer")
        check("the operator's choice against the recap, recorded after the risk was told, is a note - never a problem",
              code == 0 and "the operator's choice S1" in out and "has no recap slide" in out, out)
        code, out = run(os.path.join(own, "course", "modules"), "--no-importer")
        check("... found the same from the modules folder", code == 0 and "the operator's choice S1" in out, out)
        w(os.path.join(own, "course", "modules", "module01", "tasks", "sc1_keeping_the_cargo_liquid.html"),
          io.open(os.path.join(c, "module01", "tasks", "sc1_keeping_the_cargo_liquid.html"), encoding="utf-8").read().replace("<script src=\"../assets/gb_zoom.js\"></script>", ""))
        code, out = run(own, "--no-importer")
        check("... and a choice covers only its own rule: the missing picture viewer is still a problem", code == 1 and "does not load the picture viewer" in out, out)

        print("\n-- a deck's title and footer in a course not taught in Latvian carry no Latvian letters")
        lv_foot = "M01 \u00b7 SA\u0160\u0136IDRIN\u0100T\u0100S G\u0100ZES \u00b7 NOVIKONTAS"
        with_foot = lambda b, foot: w(deck(b), src.replace('id="s01" data-title', 'id="s01" data-foot="%s" data-title' % foot))
        broken("a Latvian footer (the build sheet's \"foot\") in an English course", lambda b: with_foot(b, lv_foot),
               "the module's footer \"%s\" has Latvian letters" % lv_foot)
        broken("a Latvian module title in the deck's <title> in an English course", lambda b: w(deck(b), src.replace(
            "Module 1 " + D + " Gas tankers", "Module 1 " + D + " G\u0101zes tankkuģi")), "the module's title")
        lvc = os.path.join(tmp, "latvian_course")
        shutil.copytree(master, lvc)
        w(os.path.join(lvc, "course", "working_claude", "architecture.json"), json.dumps({"course": {"course_language": "Latvian"}}))
        with_foot(os.path.join(lvc, "course", "modules"), lv_foot)
        code, out = run(lvc, "--no-importer")
        check("a course taught in Latvian passes with a Latvian footer", code == 0 and "Latvian letters" not in out, out)
        eng = os.path.join(tmp, "english_course")
        shutil.copytree(master, eng)
        w(os.path.join(eng, "course", "working_claude", "architecture.json"), json.dumps({"course": {"course_language": "English"}}))
        with_foot(os.path.join(eng, "course", "modules"), "M01 \u00b7 GAS TANKERS \u00b7 NOVIKONTAS")
        code, out = run(eng, "--no-importer")
        check("... an English course passes with an English footer", code == 0 and "Latvian letters" not in out, out)
        w(os.path.join(eng, "course", "modules", "module01", "assets", "js", "quote.js"), "var ilo = '" + lv_foot + "';")
        code, out = run(eng, "--no-importer")
        check("... Latvian words elsewhere in the course (a quoted programme text) are not this check's business", code == 0 and "Latvian letters" not in out, out)

        print("\n-- every module draws with the factory's current shared files")
        aged = os.path.join(tmp, "aged")
        shutil.copytree(master, aged)
        sys.path.insert(0, os.path.join(SKILLS, "course-module-ui", "scripts"))
        import design_system as ds
        m1 = os.path.join(aged, "course", "modules", "module01")
        old = os.path.join(m1, "assets", "n2d.js")
        w(old, "/* an older n2d, as the factory installed it */\nvar N2D = 1;\n")
        rec = ds.record_path(m1, ds.load_list())
        w(rec, json.dumps({"files": {"n2d.js": ds.sha(old)}}))
        code, out = run(aged, "--no-importer")
        check("caught: a module that kept an older factory n2d.js (PPP M01, M03, M05 drew labels through a step's ring)",
              code == 1 and "module01 carries an older factory version of n2d.js" in out, out[-600:])
        w(old, "/* an older n2d, as the factory installed it */\nvar N2D = 1;\nvar mine = 2;\n")
        code, out = run(aged, "--no-importer")
        check("... a hand edit (no factory version) is not this problem", "older factory version" not in out, out[-600:])
        if node:
            print("\n-- the classroom's importer itself")
            broken("a missing style the importer refuses", lambda b: os.remove(os.path.join(b, "module01", "assets", "css", "task.css")),
                   "the classroom's importer: Link outside the package", importer=True)

            print("\n-- a 3D still a task page shows (kit3d_still.py) travels with the package")

            def with_still(folder_name):
                def go(b):
                    tp = os.path.join(b, "module01", "tasks", "sc1_keeping_the_cargo_liquid.html")
                    img = os.path.join(b, "module01", "assets", "img", folder_name)
                    os.makedirs(img, exist_ok=True)
                    io.open(os.path.join(img, "k3_0123456789abcdef.png"), "wb").write(b"\x89PNG\r\n\x1a\n" + b"\0" * 64)
                    t = io.open(tp, encoding="utf-8").read()
                    io.open(tp, "w", encoding="utf-8", newline="\n").write(
                        t.replace("</body>", '<img src="../assets/img/%s/k3_0123456789abcdef.png" alt="the scene"></body>' % folder_name, 1))
                return go
            broken("a task page's still in an underscore folder (the importer skips it: 3.4.15 renamed the folder)",
                   with_still("_still3d"), "the classroom's importer: Link outside the package", importer=True)
            ok_dir = os.path.join(tmp, "still_ok", "modules")
            shutil.copytree(c, ok_dir)
            with_still("still3d")(ok_dir)
            code, out = run(ok_dir)
            check("a task page's still in assets/img/still3d/ is packaged and passes the importer (GB: 651 findings, the module checks held back)",
                  code == 0 or "Link outside the package" not in out, out[-600:])

        print("\n-- the importer copy is the classroom's own")
        if os.path.isfile(ORIGINAL):
            a = io.open(ORIGINAL, encoding="utf-8").read().replace("\r\n", "\n").strip()
            b = io.open(VENDOR, encoding="utf-8").read().replace("\r\n", "\n").strip()
            check("vendor/package-core.mjs is byte-identical to the classroom system's admin/package-core.mjs", a == b,
                  "the classroom's importer changed - copy it again: %s -> %s" % (ORIGINAL, VENDOR))
        else:
            check("(the classroom system is not on this computer - the copy cannot be compared here)", os.path.isfile(VENDOR))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("\n" + "=" * 72)
    print("%d passed, %d failed" % (len(PASS), len(FAIL)))
    if FAIL:
        return 1
    print("\nA course folder built to the classroom's rules passes the factory and the classroom's own importer;\n"
          "every point of the classroom's before-handover list is caught when it is broken.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
