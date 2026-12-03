# -*- coding: utf-8 -*-
"""render_tasks - every kind of task screen, built by the factory from one fixture and photographed at the tablet's
1280 x 800, so a person (or the visual reviewer) can look at all of them side by side.

    python render_tasks.py <out dir> [--shots] [--fixture <every_kind.json>]

Writes <out>/course/modules/module01 (the module, with the one task engine installed), the set pages and the simulator
run page as the compiler builds them, one page per question in <out>/screens (that question alone on show, and the team
task's opening), and with --shots a PNG of each in <out>/shots. Prints what the compiler reported. The fixture is
templates/every_kind.json: one task of every way of answering, a team task and a simulator run.
"""
from __future__ import annotations

import argparse
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)
SKILLS = os.path.dirname(SKILL)
COMPILE = os.path.join(SKILLS, "course-factory", "compile", "scripts")
FIXTURE = os.path.join(SKILL, "templates", "every_kind.json")
sys.path.insert(0, COMPILE)
sys.path.insert(0, os.path.join(SKILLS, "course-factory", "scripts"))

import content_script as cs  # noqa: E402
import task_pages as tp  # noqa: E402
import sim_tasks as st  # noqa: E402
from measure_slides import find_browser  # noqa: E402

SECTION = re.compile(r'\n  <!-- (q\d+) : (\w+) -->\n  <section class="scr[^"]*" data-script="\1".*?</section>', re.S)
INTRO = re.compile(r'\n  <!-- a team task[^\n]*-->\n  <section class="scr th-w" id="introScr".*?</section>', re.S)


def build(out, fixture=FIXTURE):
    """the module built from the fixture: ({page path: html}, problems, script)"""
    fx = json.load(io.open(fixture, encoding="utf-8"))
    sc = dict(fx["script"], status="approved", approved_by="render_tasks")
    sc["approved_hash"] = cs.content_hash(sc)
    course = os.path.join(out, "course")
    md = os.path.join(course, "modules", "module01")
    if os.path.isdir(course):
        shutil.rmtree(course)
    os.makedirs(os.path.join(md, "assets", "img"))
    sdir = os.path.join(course, "working_claude", "script")                    # where the compiler and its tools read it
    os.makedirs(sdir)
    cs.save(os.path.join(sdir, "M01.json"), sc)
    cs.save(os.path.join(sdir, "M01.build.json"), fx.get("build") or {"module": 1, "screens": {}})
    r = subprocess.run([sys.executable, os.path.join(SKILLS, "course-module-ui", "scripts", "design_system.py"), "install", md],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    probs = [] if r.returncode == 0 else ["design_system.py install: " + r.stdout[-400:]]
    meta = {}
    for name, rec in (fx.get("photo_meta") or {}).items():       # "_file": a photo kept elsewhere in the plugin
        rec = dict(rec)
        shutil.copyfile(os.path.normpath(os.path.join(os.path.dirname(fixture), rec.pop("_file", name))),
                        os.path.join(md, "assets", "img", name))
        meta[name] = rec
    io.open(os.path.join(md, "assets", "img", "_photo_meta.json"), "w", encoding="utf-8").write(
        json.dumps(meta, ensure_ascii=False, indent=1))
    figdir = os.path.join(course, "working_claude", "figures", "M01")
    os.makedirs(figdir)
    for name, spec in (fx.get("figures") or {}).items():           # figure specs the build sheet names
        io.open(os.path.join(figdir, name), "w", encoding="utf-8").write(json.dumps(spec, ensure_ascii=False, indent=1))
    for q in sc["screens"]:
        if q.get("kind") in cs.TASKS:
            probs += ["script: " + x for x in cs.read_answer(q)[0]]
    pages, p2, _ = tp.compile_tasks(sc, fx.get("build") or {}, md, figdir, "render", True)
    probs += p2
    sp = []
    pages.update(st.module_pages(sc, md, course, "render", True, sp))
    probs += [x for x in sp if "simulator" not in x.lower() or "map" not in x.lower()]
    for path, html in pages.items():
        os.makedirs(os.path.dirname(path), exist_ok=True)
        io.open(path, "w", encoding="utf-8").write(html)
    return pages, probs, sc


def screens(pages, out):
    """one page per question - that question alone, so the engine opens on it - and the team task's opening:
    [(name, path)]"""
    sdir = os.path.join(out, "screens")
    os.makedirs(sdir, exist_ok=True)
    made = []
    for path, html in sorted(pages.items()):
        if "data-sim=" in html:                          # the simulator run: its briefing, as the trainee opens it
            dest = os.path.join(os.path.dirname(path), "_shot_sim.html")
            io.open(dest, "w", encoding="utf-8").write(html)
            made.append(("sim_task", dest + "#run"))          # the run screen: the actions and the clock
            continue
        if "instructor" in path.replace("\\", "/").split("/"):
            continue
        qs = SECTION.findall(html)
        if INTRO.search(html):                           # the team task opens on its roles
            dest = os.path.join(os.path.dirname(path), "_shot_team.html")
            io.open(dest, "w", encoding="utf-8").write(SECTION.sub("", html))
            made.append(("team_roles", dest))
        for qid, mech in qs:
            one = SECTION.sub(lambda mo: mo.group(0) if mo.group(1) == qid else "", INTRO.sub("", html))
            dest = os.path.join(os.path.dirname(path), "_shot_%s_%s.html" % (qid, mech))
            io.open(dest, "w", encoding="utf-8").write(one)
            made.append(("%s_%s" % (qid, mech), dest))
    io.open(os.path.join(sdir, "index.txt"), "w", encoding="utf-8").write("\n".join("%s\t%s" % m for m in made) + "\n")
    preview(made, out)
    return made


# each task layout of the preview: (screen name's start, the layout, how the trainee answers, its settings)
LAYOUTS = [
    ("q04_", "Tap the photograph", "Tap the picture", "a real photo with its record; tap areas from the build sheet; one or several to find"),
    ("q05_", "Spot the error in the document", "Tap the picture or document", "the paper's own title band; how many lines are wrong is said"),
    ("q06_", "Scenario with consequences", "Decide and see what follows", "steps one at a time; after each Check, what the chosen action caused"),
    ("q09_", "Build the plan (a team task)", "Build", "numbered slots, cards that belong and decoys; the team hands in one answer"),
    ("team_roles", "Team task: roles", "Team", "the roles and each one's job; the member's own role marked by the classroom"),
    ("sim_task", "Simulator task", "Operate", "briefing, actions with a clock, a report of fields; the instructor's grading sheet beside"),
    ("q07_", "Fill the table", "Build", "a palette of values, an empty grid; up to 6 rows by 5 columns"),
    ("q03_", "Work it out", "Type or set a value", "the device's reading, the data sheet, the page's own keypad; unit and rounding said"),
    ("q02_", "Put in order", "Drag", "numbered places and a tray; how many cards is said; drag or tap-then-tap"),
    ("q08_", "True or false cards", "Tap an option", "one card at a time, flick or tap a side; a recap after the last"),
    ("q10_", "Compare side by side", "Decide", "the options as columns, a row per figure; choose at the top of a column"),
    ("q01_", "Choose one, and how sure", "Tap an option", "options with a reason for each wrong one; how sure, asked with the answer"),
]


def preview(made, out):
    """<out>/preview.html: every task layout, live, at the tablet's 1280 x 800 shown at half size - the page the owners
    approve before a layout is built into courses"""
    cards = []
    for start, name, way, settings in LAYOUTS:
        hit = next((p for n, p in made if n.startswith(start)), None)
        if not hit:
            continue
        rel = os.path.relpath(hit, out).replace("\\", "/")
        cards.append('<figure><div class="fr"><iframe src="%s" title="%s" loading="lazy"></iframe></div><figcaption><b>%s</b>'
                     '<span>%s</span><em>%s</em><a href="%s">open at full size</a></figcaption></figure>'
                     % (rel, name, name, way, settings, rel))
    page = ("<!DOCTYPE html><html lang=\"en\"><head><meta charset=\"utf-8\"><title>Task layouts</title><style>"
            "body{margin:0;padding:24px;font:16px/1.45 Raleway,'Segoe UI',Arial,sans-serif;background:#F7F8FA;color:#0A2463}"
            "h1{margin:0 0 4px;font-size:26px}p.lead{margin:0 0 20px;color:#415C8F;max-width:900px}"
            "main{display:grid;grid-template-columns:repeat(auto-fill,minmax(660px,1fr));gap:28px 24px}"
            "figure{margin:0}.fr{width:640px;height:400px;overflow:hidden;border:1px solid #DCE3EB;background:#fff}"
            "iframe{width:1280px;height:800px;border:0;transform:scale(.5);transform-origin:0 0}"
            "figcaption{display:grid;gap:2px;margin-top:8px;max-width:640px}figcaption b{font-size:18px}"
            "figcaption span{font-weight:700;color:#415C8F;font-size:14px;letter-spacing:.06em;text-transform:uppercase}"
            "figcaption em{font-style:normal}figcaption a{color:#0A2463;font-size:14px}</style></head><body>"
            "<h1>Task layouts</h1><p class=\"lead\">One real-looking task of each layout, as the tablet shows it (1280 x 800, at half "
            "size here; every one can be tapped). Sample words, never course text. Built by course-task-ux/scripts/render_tasks.py "
            "from templates/every_kind.json.</p><main>%s</main></body></html>" % "".join(cards))
    io.open(os.path.join(out, "preview.html"), "w", encoding="utf-8").write(page)


def shots(made, out, size=(1280, 800)):
    """a PNG of each page at the tablet's size, from a hidden Chrome or Edge; [] when there is none"""
    exe = find_browser()
    if not exe:
        print("no Chrome or Edge found - no pictures taken")
        return []
    import drawing_check
    win = drawing_check.window_for(exe, size)
    sdir = os.path.join(out, "shots")
    os.makedirs(sdir, exist_ok=True)
    prof = tempfile.mkdtemp(prefix="cf_shots_")
    done = []
    try:
        for name, path in made:
            png = os.path.join(sdir, name + ".png")
            subprocess.run([exe, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--no-first-run",
                            "--user-data-dir=" + prof, "--window-size=%d,%d" % win, "--virtual-time-budget=3000",
                            "--screenshot=" + png, Path(path.partition("#")[0]).as_uri() + (
                                "#" + path.partition("#")[2] if "#" in path else "")], capture_output=True, timeout=90)
            if os.path.isfile(png):
                done.append(png)
    finally:
        shutil.rmtree(prof, ignore_errors=True)
    return done


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("out")
    ap.add_argument("--shots", action="store_true")
    ap.add_argument("--fixture", default=FIXTURE)
    a = ap.parse_args(argv)
    out = os.path.abspath(a.out)
    pages, probs, _ = build(out, a.fixture)
    made = screens(pages, out)
    print("%d pages, %d screens" % (len(pages), len(made)))
    for p in probs:
        print("  problem: " + p)
    if a.shots:
        got = shots(made, out)
        print("%d pictures in %s" % (len(got), os.path.join(out, "shots")))
    return 1 if probs else 0


if __name__ == "__main__":
    sys.exit(main())
