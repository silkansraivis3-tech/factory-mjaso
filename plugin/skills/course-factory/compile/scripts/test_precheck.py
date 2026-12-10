# -*- coding: utf-8 -*-
"""test_precheck - what would fail a build is found in seconds, before it is built; photographs are found large enough;
a rebuild of a built module is a fix (2.65.0).

    python test_precheck.py
"""
from __future__ import annotations

import io
import json
import re
import os
import shutil
import subprocess
import sys
import tempfile
import time

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
os.environ["CF_UPSCALE"] = "off"     # 2.73.2: the build enlarges small photos first - off here, the same on every PC
HERE = os.path.dirname(os.path.abspath(__file__))
SKILLS = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), "scripts"))
sys.path.insert(0, os.path.join(SKILLS, "course-visuals", "scripts"))
import test_compile_module as tc  # noqa: E402  - its sample course, script, png() and build sheet helpers
from image_size import pixel_size, found_size  # noqa: E402

PRE = os.path.join(HERE, "precheck.py")
BUILD = os.path.join(HERE, "build_module.py")
FIX = os.path.join(os.path.dirname(os.path.dirname(HERE)), "scripts", "fix.py")
ASSETS = os.path.join(SKILLS, "course-visuals", "scripts", "check_assets.py")
PASS, FAIL = [], []


def check(name, ok, detail=""):
    (PASS if ok else FAIL).append(name)
    print(("  ok    " if ok else "  FAIL  ") + name + (("  -> " + str(detail)[:700]) if detail and not ok else ""))


# its own browser slots and no queue behind other builds: beside the whole suite its builds waited out the 900 s
ENV = dict(os.environ, CF_BROWSER_SLOT_DIR=tempfile.mkdtemp(prefix="precheck_slots_"), CF_COLD_WAIT="0")


AUTO = [True]       # a passing subject verdict for each picture before a run - off in the tests of the check itself


def run(*args):
    for a in args[1:3] if AUTO[0] else ():
        if os.path.isdir(os.path.join(str(a), "modules")):
            tc.pass_pictures(a)
    p = subprocess.run([sys.executable] + list(args), capture_output=True, text=True, encoding="utf-8", errors="replace", env=ENV)
    return p.returncode, p.stdout + p.stderr


def course(tmp, name, screens=None, sheet=None, photos=None):
    os.makedirs(os.path.join(tmp, name))
    c, md = tc.new_course(os.path.join(tmp, name), tc.script(screens=screens or tc.SCREENS))
    meta = tc.cs.load(os.path.join(md, "assets", "img", "_photo_meta.json"))
    for fname, (w, h) in (photos or {}).items():
        io.open(os.path.join(md, "assets", "img", fname), "wb").write(tc.png(w, h, (w % 200, 90, 150)))
        meta[fname] = dict(tc.PHOTO_META["ship.jpg"], description=fname, url_or_origin="https://example.org/" + fname)
    tc.cs.save(os.path.join(md, "assets", "img", "_photo_meta.json"), meta)
    if sheet:
        tc.build_of(c, lambda b: b["screens"].update(sheet))
    return c, md


def main():
    tmp = tempfile.mkdtemp(prefix="pre_")
    try:
        print("-- the pre-check: seconds, from the files alone")
        c, md = course(tmp, "clean")
        t = time.time()
        code, out = run(PRE, c, "--module", "1")
        check("the sample module has nothing that stops its build", code == 0 and "nothing stops module 1" in out, out)
        check("... and it answers in seconds - no browser, no build", time.time() - t < 20, time.time() - t)

        print("\n-- photographs are found large enough (point 2)")
        c, md = course(tmp, "small", sheet={"s01": {"figure": "assets/img/tiny.png"}}, photos={"tiny.png": (400, 300)})
        code, out = run(PRE, c, "--module", "1")
        check("a 400 x 300 photograph stops the build: find a larger original, or say why it stays",
              code == 1 and "tiny.png (on s01) is only 400 x 300 px" in out and "low_resolution_ok" in out, out)
        meta = tc.cs.load(os.path.join(md, "assets", "img", "_photo_meta.json"))
        meta["tiny.png"]["low_resolution_ok"] = "the only photograph of this ship there is"
        tc.cs.save(os.path.join(md, "assets", "img", "_photo_meta.json"), meta)
        code, out = run(PRE, c, "--module", "1")
        check("... a reason recorded in its record lets it through", code == 0, out)
        c, md = course(tmp, "old", sheet={"s01": {"figure": "assets/img/old.png"}, "s02": {"figure": "assets/img/still.png"}},
                       photos={"old.png": (400, 300), "still.png": (798, 497)})
        meta = tc.cs.load(os.path.join(md, "assets", "img", "_photo_meta.json"))
        meta["old.png"].update(source="old course, Liquefied Gas tankers, slide 23", url_or_origin="working_claude/old_course_images/x.jpg")
        meta["still.png"].update(source="NOVIKONTAS - render of the module's own 3D model", url_or_origin="render of assets/m_3d.js")
        tc.cs.save(os.path.join(md, "assets", "img", "_photo_meta.json"), meta)
        code, out = run(PRE, c, "--module", "1")
        check("2.73.2 (owner, 2026-10-28) a small picture from the old course is reused and enlarged - a note, never a stop",
              "old.png" not in out.split("PRE-CHECK notes")[0] and "reused and enlarged" in out and "old.png 400x300" in out, out)
        check("a still rendered from the module's own 3D model is a note - render it again larger - never a stop",
              "still.png" not in out.split("PRE-CHECK notes")[0] and "render again at 1600 px or more: still.png 798x497" in out, out)
        code, out = run(PRE, c, "--module", "1", "--rebuild")
        check("--rebuild (a module already built): its small pictures are a note, not a stop",
              code == 0 and "1 picture(s) under 800 px" in out and "reused and enlarged" in out, out)
        c, md = course(tmp, "mid", sheet={"s01": {"figure": "assets/img/mid.png"}}, photos={"mid.png": (1200, 800)})
        code, out = run(PRE, c, "--module", "1")
        check("a 1200 px photograph is a note - the compile enlarges it - never a stop",
              code == 0 and "1 photograph(s) found under 1600 px" in out and "mid.png 1200x800" in out, out)
        code, out = run(tc.COMPILE, c, "--module", "1", "--no-drawing-check")
        keep = os.path.join(c, "working_claude", "photo_originals", "M01", "mid.png")
        check("built: the photograph is enlarged to 1600 px, its original kept",
              pixel_size(os.path.join(md, "assets", "img", "mid.png")) == (1600, 1067) and pixel_size(keep) == (1200, 800))
        code, out = run(PRE, c, "--module", "1")
        check("... and the pre-check still judges the photograph as it was found (1200 px), not its enlargement",
              "mid.png 1200x800" in out, out)
        io.open(os.path.join(md, "assets", "img", "mid.png"), "wb").write(tc.png(2400, 1600))
        check("a new, larger picture put in its place is judged as itself - the old kept original no longer counts",
              found_size(os.path.join(md, "assets", "img", "mid.png"), keep) == (2400, 1600))
        code, out = run(ASSETS, os.path.join(md, "assets", "img"))
        check("the asset check (photo-finding time) has no size warning for the 2400 px one",
              "under 1600 px" not in out and "no enlargement makes it sharp" not in out, out)
        c2, md2 = course(tmp, "assets", photos={"a.png": (500, 400), "b.png": (1000, 700)})
        code, out = run(ASSETS, os.path.join(md2, "assets", "img"))
        check("the asset check warns on a photograph under 800 px - no enlargement makes it sharp",
              "only 500 x 400 px - no enlargement makes it sharp" in out, out)
        check("... and on one under 1600 px - the original would be sharper", "1000 x 700 px - under 1600 px" in out, out)

        # the compare layout's "items" name their photos by "figure", as the compile reads them: each is judged, a missing one stops
        c, md = course(tmp, "items", sheet={"s01": {"figure": "", "items": [{"figure": "assets/img/it.png", "name": "Float"},
                                                                             {"figure": "assets/img/gone.png", "name": "Radar"}]}},
                       photos={"it.png": (400, 300)})
        code, out = run(PRE, c, "--module", "1")
        check("compare \"items\" photos (\"figure\") are judged like tiles: a small one, a missing one",
              code == 1 and "it.png (on s01) is only 400 x 300 px" in out and "its tile assets/img/gone.png is not in the module folder" in out, out)

        print("\n-- the pre-check finds what would fail the build (point 1)")
        c, md = course(tmp, "missing", sheet={"s02": {"figure": "assets/fig/none.svg"}})
        code, out = run(PRE, c, "--module", "1")
        check("a picture the build sheet names that is not there", code == 1 and "s02) : its figure assets/fig/none.svg".replace(") :", "):") in out, out)
        c, md = course(tmp, "parked", sheet={"s02": {"figure": "assets/img/back.png"}}, photos={"back.png": (1800, 1200)})
        os.makedirs(os.path.join(md, "assets", "img", "_unused"))
        os.replace(os.path.join(md, "assets", "img", "back.png"), os.path.join(md, "assets", "img", "_unused", "back.png"))
        code, out = run(PRE, c, "--module", "1")
        check("2.66.0: a picture waiting in assets/img/_unused/ is there - the build brings it back (gas M02 run 5 was stopped)",
              code == 0 and "waits in assets/img/_unused/ - the build brings it back" in out, out)
        c, md = course(tmp, "tmpl", sheet={"s02": {"figure": "assets/fig/scale.svg", "layout": "fancy"},
                                           "s03": {"figure": "ga.html", "template": "explain-figure", "variant": "diagonal"}})
        code, out = run(PRE, c, "--module", "1")
        check("a layout the factory does not have is a must-fix; the old \"template\" is said to be no longer read",
              code == 1 and "the layout \"fancy\"" in out and "\"template\" in the build sheet is no longer read" in out, out)
        dense = {"id": "s05", "kind": "slide", "title": "Why gas needs rules", "visual_kind": "none", "minutes": 3,
                 "text": " ".join(["Natural gas is stored cold and every part that touches it must stay cold and tight."] * 6)}
        scr = json.loads(json.dumps(tc.SCREENS))
        scr.insert(4, dense)
        c, md = course(tmp, "dense", screens=scr)
        code, out = run(PRE, c, "--module", "1")
        # 2.116.0 (operator, 2026-11-09): "dense text always has a picture" was the rule - now a note, a slide may have no picture
        check("more than 60 words with no picture beside them is a note only (no picture quota)",
              code == 0 and "(s05): 96 words and no picture" in out and "fine when the words read on their own" in out, out)
        short = lambda i: {"id": "x%d" % i, "kind": "slide", "title": "Point %d" % i, "visual_kind": "none", "minutes": 1,
                           "text": "A short point."}
        scr = json.loads(json.dumps(tc.SCREENS))
        scr[4:4] = [short(1), short(2), short(3)]
        c, md = course(tmp, "three", screens=scr)
        code, out = run(PRE, c, "--module", "1")
        check("three teaching slides in a row without a picture are fine (L61's 'two in a row' removed, 2.116.0)",
              code == 0 and "three teaching slides in a row" not in out, out)
        drawn = [{"id": "d%d" % i, "kind": "slide", "title": "Drawing %d" % i, "layout": "split", "visual_kind": "schematic",
                  "visual": "x", "minutes": 2, "text": "A line about the drawing."} for i in range(1, 5)]
        c, md = course(tmp, "forced", screens=drawn + tc.SCREENS[-2:],
                       sheet={x["id"]: {"figure": "ga.html", "layout": "steps"} for x in drawn})
        code, out = run(PRE, c, "--module", "1")
        check("the same layout forced on 4 slides in a row is a note - the compiler picks each slide's layout itself",
              code == 0 and "forces the layout steps on 4 slides in a row (d1 ... d4)" in out, out)

        print("\n-- L58 across the course: a slide's or a question's photograph another module places too (SCMA M04 s01 = M05 q04)")
        import precheck
        c, md = course(tmp, "twins", sheet={"s01": {"figure": "assets/img/big.png"}}, photos={"big.png": (2000, 1500)})
        sdir = os.path.join(c, "working_claude", "script")
        mods = os.path.dirname(md)
        m2 = os.path.join(mods, "module02", "assets", "img")
        os.makedirs(m2)
        shutil.copyfile(os.path.join(md, "assets", "img", "big.png"), os.path.join(m2, "m02_q04.png"))
        io.open(os.path.join(m2, "m02_q04.png"), "ab").write(b"\0")          # saved again: other bytes, the same web address
        tc.cs.save(os.path.join(m2, "_photo_meta.json"), {"m02_q04.png": {"url_or_origin": "https://EXAMPLE.org/big.png?utm_source=x"}})
        tc.cs.save(os.path.join(sdir, "M02.build.json"), {"module": 2, "screens": {"q04": {"figure": "assets/img/m02_q04.png"},
                                                                                  "s02": {"figure": "assets/img/_placeholder_s02.png"}}})
        fin = os.path.join(mods, "module03")
        os.makedirs(os.path.join(fin, "assets", "img", "_unused"))
        os.makedirs(os.path.join(fin, "presentation"))
        io.open(os.path.join(fin, "presentation", "index.html"), "w", encoding="utf-8").write('<section data-block="FINAL">')
        shutil.copyfile(os.path.join(md, "assets", "img", "big.png"), os.path.join(fin, "assets", "img", "_unused", "m13_f01.png"))
        tc.cs.save(os.path.join(sdir, "FINAL.build.json"), {"module": "final", "screens": {"f01": {"figure": "assets/img/m13_f01.png"}}})
        must, notes = precheck.course_twins(c, 2)
        check("the later module's question: a must naming both modules and places, matched by its web address however written",
              len(must) == 1 and "M02 q04" in must[0] and "M01 s01" in must[0] and "L58" in must[0] and "reuse_why" in must[0], must)
        must, notes = precheck.course_twins(c, "final")
        check("the final assessment's question (no record, waiting in _unused): the same bytes are the same photograph",
              len(must) == 1 and "FINAL f01" in must[0] and "M01 s01" in must[0], (must, notes))
        must, notes = precheck.course_twins(c, 1)
        check("the earlier module keeps it: a note naming each later place, never a must",
              must == [] and len(notes) == 2 and any("M02 q04" in x for x in notes) and any("FINAL f01" in x for x in notes), (must, notes))
        tc.cs.save(os.path.join(sdir, "M02.build.json"), {"module": 2, "screens": {"q04": {"figure": "assets/img/m02_q04.png",
                                                                                          "reuse_why": "the same valve, asked"}}})
        check("\"reuse_why\" in the build sheet lets it stand", precheck.course_twins(c, 2) == ([], []), precheck.course_twins(c, 2))
        code, out = run(PRE, c, "--module", "1")
        check("the pre-check says it (a note in the earlier module)", code == 0 and "FINAL f01" in out and "L58" in out, out)

        print("\n-- build_module.py runs it first: nothing is built on a module that could not pass")
        c, md = course(tmp, "stop", sheet={"s01": {"figure": "assets/img/tiny.png"}}, photos={"tiny.png": (400, 300)})
        t = time.time()
        code, out = run(BUILD, c, "--module", "1", "--no-review", "--no-course-pages")
        check("the build stops at the pre-check, before the figures, and says what to fix",
              code == 1 and "nothing built: the pre-check found 1 thing(s) to fix first" in out and "tiny.png" in out, out[-800:])
        check("... in seconds, not a build's minutes", time.time() - t < 60, time.time() - t)
        check("... and nothing was built", not os.path.isfile(os.path.join(md, "presentation", "index.html")))
        clock = os.path.join(c, "working_claude", "_build", "M01_clock.json")
        check("... but the module's clock runs from its first build run (its sheet was not written by --init-build)",
              os.path.isfile(clock) and json.load(io.open(clock))["since"] == "its first build run")

        print("\n-- the gold standard: 30-40 min a module, 20 for its fixes (owner, 2026-10-26)")
        c, md = course(tmp, "clock")
        os.remove(os.path.join(c, "working_claude", "script", "M01.build.json"))
        tc.gate_fixture.open_gate(c)
        run(tc.COMPILE, c, "--module", "1", "--init-build")
        clock = os.path.join(c, "working_claude", "_build", "M01_clock.json")
        started = json.load(io.open(clock))["started"] if os.path.isfile(clock) else None
        check("--init-build (a new starter build sheet) starts the module's clock", started and abs(time.time() - started) < 120)
        import cf_timing
        line = cf_timing.clock_pass(c, "M01", now=started + 34 * 60)
        check("its first PASS says its minutes, inside the gold standard",
              line == "TIME M01: 34 min from its starter build sheet to its first PASS - inside the gold standard (30-40 min a module)", line)
        check("... once: a later PASS (a fix round) does not move it", cf_timing.clock_pass(c, "M01", now=started + 90 * 60) is None
              and json.load(io.open(clock))["minutes"] == 34)
        cf_timing.clock_start(c, "M01", reset=True)
        st = json.load(io.open(clock))["started"]
        check("a module over 40 min is said loud, with where to look",
              "OVER the gold standard of 30-40 min by 12 min" in cf_timing.clock_pass(c, "M01", now=st + 52 * 60))
        check("a fix inside 20 min / over it", "inside the gold standard's 20 min" in cf_timing.fix_line(17 * 60)
              and "OVER the gold standard's 20 min" in cf_timing.fix_line(25 * 60))
        check("... a fix under a minute says its seconds, never \"0 min\"", "this fix took 24 s" in cf_timing.fix_line(24))

        print("\n-- the compiler picks each slide's layout; one asked for by name is built as asked")
        import compile_module as cm
        c, md = course(tmp, "spill")
        run(tc.COMPILE, c, "--module", "1", "--no-drawing-check")
        sc = tc.cs.load(os.path.join(c, "working_claude", "script", "M01.json"))
        sheet = tc.cs.load(cm.build_path(c, 1))["screens"]
        sid = next(x["id"] for x in sc["screens"] if x["kind"] == "slide" and (sheet.get(x["id"]) or {}).get("figure")
                   and len(tc.cs.lines_of(x.get("text"))) >= 2)
        deck_html = io.open(os.path.join(md, "presentation", "index.html"), encoding="utf-8").read()
        tag = re.search(r'<section [^>]*data-script="%s"[^>]*>' % sid, deck_html).group(0)
        check("a slide the compiler laid out itself names its layout", re.search(r'data-layout="[\w-]+"', tag), tag)
        tc.build_of(c, lambda b: b["screens"][sid].update({"layout": "steps"}))
        run(tc.COMPILE, c, "--module", "1", "--no-drawing-check")
        tag2 = re.search(r'<section [^>]*data-script="%s"[^>]*>' % sid, io.open(os.path.join(md, "presentation", "index.html"),
                                                                               encoding="utf-8").read()).group(0)
        check("... and a layout the builder asked for by name is built as asked", 'data-layout="steps"' in tag2, tag2)

        print("\n-- a rebuild of a built module is a fix (fix.py rebuild)")
        c, md = course(tmp, "rebuild")
        run(tc.COMPILE, c, "--module", "1", "--no-drawing-check")
        t = time.time()
        code, out = run(FIX, "rebuild", c, "--modules", "1")
        check("fix.py rebuild: the module built again from its approved words, then ONE check - the build's own audits at "
              "1280x800, 1024x768 and 1280x720 (not the 16 px sweep) - and the package check",
              "Module 1: rebuilt from its approved words" in out and "One check for the rebuilt modules (1) - the build's own "
              "audits, 1280x800, 1024x768 and 1280x720" in out and ("Module 1: the audits pass" in out or "For the full build: module(s) 1" in out)
              and "layout at 1280x800" not in out, out[-900:])
        check("... no figure stage, no review sheets", "figure_fit" not in out and "review sheets" not in out.lower(), out[-600:])
        check("... and it says its minutes against the 20 a fix gets", "TIME: this fix took" in out
              and "inside the gold standard's 20 min for fixes" in out, out[-300:])
        meta = tc.cs.load(os.path.join(md, "assets", "img", "_photo_meta.json"))
        io.open(os.path.join(md, "assets", "img", "tiny.png"), "wb").write(tc.png(300, 200))
        meta["tiny.png"] = dict(tc.PHOTO_META["ship.jpg"], description="tiny", url_or_origin="https://example.org/tiny")
        tc.cs.save(os.path.join(md, "assets", "img", "_photo_meta.json"), meta)
        tc.build_of(c, lambda b: b["screens"].update({"s01": {"figure": "assets/img/tiny.png"}}))
        code, out = run(FIX, "rebuild", c, "--modules", "1")
        check("... a small picture the module already has does not stop a rebuild - it is a note to replace it",
              "Module 1: rebuilt from its approved words" in out and "1 picture(s) under 800 px" in out
              and "tiny.png 300x200" in out, out[-900:])
        code, out = run(BUILD, c, "--module", "1", "--no-review", "--no-course-pages")
        check("... and build_module.py on a module built before (the full build fix.py names) is not stopped by it either",
              "nothing built: the pre-check" not in out and "Pre-check: 1 picture(s) under 800 px" in out,
              out[-900:])
        tc.build_of(c, lambda b: b["screens"].update({"s01": {"figure": "assets/img/gone.png"}}))
        code, out = run(FIX, "rebuild", c, "--modules", "1")
        check("... a module the pre-check stops (a picture that is not there) is not rebuilt, and says why",
              code == 1 and "Module 1: not rebuilt - the pre-check found" in out and "Nothing rebuilt." in out, out[-600:])
        print("\n-- the independent subject check of the pictures (picture_check.py)")
        import picture_check as pc
        AUTO[0] = False
        c, md = course(tmp, "subject", sheet={"s01": {"figure": "assets/img/ship.jpg"}})
        shutil.rmtree(os.path.join(c, "working_claude", "picture_checks"))       # the fixture's own passing verdict
        code, out = run(PRE, c, "--module", "1")
        check("a shipped picture with no subject verdict stops the build",
              code == 1 and "ship.jpg (on s01) has no subject verdict" in out, out)
        pic = os.path.join(md, "assets", "img", "ship.jpg")
        good = {"sha256": pc.sha(pic), "slots": ["s01"], "sees": "a gas-fuelled ship at a bunkering quay", "subject_match": "yes",
                "subject_kind": "place", "ship_context": "aboard", "wrong_subject": [], "picked_by": "picker A", "checked_by": "checker B"}

        def verdict(**kw):
            pc.save(c, "M01", {"assets/img/ship.jpg": dict(good, **kw)})
            return run(PRE, c, "--module", "1")
        code, out = verdict()
        check("... a passing verdict by another agent lets it through", code == 0, out)
        for name, kw, words in (
                ("a studio flag", dict(wrong_subject=["studio"]), "wrong-subject flag: studio"),
                ("a picture that is not the slide's subject", dict(subject_match="no"), "not the thing the slide names"),
                ("a place seen ashore", dict(ship_context="ashore"), "ashore, not aboard"),
                ("a room or panel called neutral", dict(ship_context="neutral"), "must be aboard, not neutral"),
                ("a checker who is the picker", dict(checked_by="Picker A"), "the checker is the picker"),
                ("a verdict made for another file", dict(sha256="0" * 64), "out of date"),
                ("a verdict that did not cover the slide", dict(slots=["s09"]), "out of date")):
            code, out = verdict(**kw)
            check("... " + name + " stops it", code == 1 and words in out, out)
        code, out = verdict(subject_kind="component", ship_context="neutral")
        check("... a component that looks the same at sea and ashore may be neutral", code == 0, out)
        pc.save(c, "M01", {"assets/img/ship.jpg": dict(good, subject_match="no", accepted={"by": "Aleksis", "reason": "the only photograph there is"})})
        code, out = run(PRE, c, "--module", "1")
        check("... a named person's accept with a reason is the escape", code == 0, out)
        pc.save(c, "M01", {"assets/img/ship.jpg": dict(good, subject_match="no", accepted={"by": "", "reason": "x"})})
        code, out = run(PRE, c, "--module", "1")
        check("... an accept with no name is no escape", code == 1 and "not the thing the slide names" in out, out)
        c, md = course(tmp, "standin", sheet={"s01": {"figure": "assets/img/_placeholder_s01.png"}}, photos={"_placeholder_s01.png": (1700, 1200)})
        code, out = run(PRE, c, "--module", "1")
        check("a Phase A placeholder is flagged in a note, not looked at",
              "subject verdict" not in out.split("PRE-CHECK notes")[0] and "Phase A placeholders or photo_to_take stand-ins" in out, out)
        AUTO[0] = True
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("\n" + "=" * 72 + "\n%d passed, %d failed" % (len(PASS), len(FAIL)))
    if not FAIL:
        print("What would fail a build is found before it, photographs are found large enough, and a rebuild is a fix.")
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
