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
    r = subprocess.run([sys.executable, os.path.join(SKILLS, "course-module-ui", "scripts", "design_system.py"), "install", md],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    probs = [] if r.returncode == 0 else ["design_system.py install: " + r.stdout[-400:]]
    for name in fx.get("photo_meta") or {}:
        shutil.copyfile(os.path.join(os.path.dirname(fixture), name), os.path.join(md, "assets", "img", name))
    io.open(os.path.join(md, "assets", "img", "_photo_meta.json"), "w", encoding="utf-8").write(
        json.dumps(fx.get("photo_meta") or {}, ensure_ascii=False, indent=1))
    for q in sc["screens"]:
        if q.get("kind") in cs.TASKS:
            probs += ["script: " + x for x in cs.read_answer(q)[0]]
    pages, p2, _ = tp.compile_tasks(sc, fx.get("build") or {}, md, os.path.join(course, "working_claude", "figures", "M01"), "render", True)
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
            made.append(("sim_task", dest))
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
    return made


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
                            "--screenshot=" + png, Path(path).as_uri()], capture_output=True, timeout=90)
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
