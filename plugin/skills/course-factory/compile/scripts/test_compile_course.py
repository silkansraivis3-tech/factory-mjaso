# -*- coding: utf-8 -*-
"""test_compile_course - the course's own pages are built from what is approved and built, never typed.

    python test_compile_course.py

Pinned:
  * COURSE.html carries the approved course title and a description the classroom's importer reads; the module list
    (course_map.js) is data, in folder order, each title from the module's approved script;
  * a planned module not built yet is named on the course page, never listed as if it were there;
  * START_HERE.html opens the deck at once; START_HERE_EXTENDED.html links every page the deck opens and the
    module's instructor files - and nothing outside the module (L43);
  * a task slide whose page is missing is reported (the worst failure in the room);
  * the same input gives the same bytes; a page changed by hand is not overwritten without --force;
  * the course title - the classroom's course ID - is intake.json course_name, else the architecture's; it never changes
    without --retitle, also against a hand-made page;
  * check_course_package.py finds nothing wrong with the course files and the start pages;
  * L19: a programme in Latvian - the course plan and the module plan the build writes show its Main ILOs and Sub-ILOs
    in English; a rendering missing is said, never silently shown in Latvian.
"""
from __future__ import annotations

import io
import json
import os
import re
import shutil
import sys
import tempfile

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
# its own browser slots and no queue behind other builds (39 s alone; beside the whole suite it waited 235 s)
os.environ.update(CF_BROWSER_SLOT_DIR=tempfile.mkdtemp(prefix="compile_course_slots_"), CF_COLD_WAIT="0")
sys.path.insert(0, HERE)
import test_compile_module as t  # noqa: E402  - the same fixture course, the same runner
from test_compile_module import cs, run  # noqa: E402
import compile_course as cc  # noqa: E402
import compile_module as cm  # noqa: E402
import day_sheets  # noqa: E402

COURSE = os.path.join(HERE, "compile_course.py")
PACKAGE = os.path.join(t.SKILL, "scripts", "check_course_package.py")
PASS, FAIL = [], []
TITLE = "Basic training for ships subject to the IGF Code"
# 2.138.0 - every compile writes the course overview, which needs the programme's topics and its document
PROG = {"academic_hour_min": 45, "total_row": {"total": 26}, "topics": {"1": {"title": "IGF ships", "theory": 26, "practical": 0}}}
PROG_FILE = "source_files/Programme.docx"


def give_programme_file(course):
    d = os.path.join(os.path.dirname(course), "source_files")
    os.makedirs(d, exist_ok=True)
    open(os.path.join(d, "Programme.docx"), "wb").write(b"programme")


ARCH = {"course": {"title": TITLE, "course_language": "English", "programme_file": PROG_FILE},
        "modules": [{"module": 1, "title": "Planned title of module 1"}, {"module": 2, "title": "Fuel systems"}],
        "final_assessment": {"topic": "3"}}


def check(name, ok, detail=""):
    (PASS if ok else FAIL).append(name)
    print(("  ok    " if ok else "  FAIL  ") + name + (("  -> " + str(detail)[:600]) if detail and not ok else ""))


def read(*p):
    return io.open(os.path.join(*p), encoding="utf-8").read()


def main():
    tmp = tempfile.mkdtemp(prefix="compile_course_")
    try:
        c, md = t.new_course(tmp, t.script())
        root = os.path.dirname(md)
        code, out = run(t.COMPILE, c, "--module", "1")
        assert code in (0, 1) and os.path.isfile(os.path.join(md, "presentation", "index.html")), out

        code, out = run(COURSE, c)
        check("no approved architecture - nothing is built", code == 2 and not os.path.isfile(os.path.join(root, "COURSE.html")), out)

        wc = os.path.join(c, "working_claude")
        give_programme_file(c)
        cs.save(os.path.join(wc, "architecture.json"), ARCH)
        cs.save(os.path.join(wc, "programme.json"), PROG)
        cs.save(os.path.join(wc, "course.build.json"), {"regulation": "STCW Regulation V/3", "programme": "LJA programme 13-51-306"})
        # 2.47.0 - instructor\M01_PLAN.html is the compiled plan (compile_module.py wrote it above), not a stub
        io.open(os.path.join(md, "assessment", "check_answer_key.html"), "w", encoding="utf-8").write("<title>Answer key</title>")

        code, out = run(COURSE, c)
        check("built from the approved architecture, script and deck", code == 0, out)
        check("the build writes the additional materials and the module's step-by-step plan, which its start page lists",
              os.path.isfile(os.path.join(c, "additional-materials", "INDEX.html"))
              and os.path.isfile(os.path.join(c, "additional-materials", "practical-tasks", "docx", "M01_SC1_the_new_spaces.docx"))
              and 'href="instructor/advanced_module_plan.html"' in read(md, "START_HERE_EXTENDED.html"), out)
        # 2.83.0 - the ILO coverage the admin reads is written with the course files, when the course has an ILO map
        cov_p = os.path.join(root, "_course_shell", "ilo_coverage.json")
        check("2.83.0 no ILO map yet: a line says so, no ilo_coverage.json, the build is not stopped",
              "No ILO map:" in out and not os.path.isfile(cov_p), out)
        cs.save(os.path.join(wc, "ilo_map.json"), {"rows": [{"module": "M01", "module_title": "IGF ships", "sub_ilo_id": "1.1", "sub_ilo": "Explain it"}]})
        io.open(os.path.join(root, "_course_shell", "raleway-variable.ttf"), "wb").write(b"old")
        code, out = run(COURSE, c)
        check("an older build's Raleway file leaves the course shell; Inter stays",
              not os.path.isfile(os.path.join(root, "_course_shell", "raleway-variable.ttf"))
              and os.path.isfile(os.path.join(root, "_course_shell", "inter-variable.ttf")), out)
        cov = json.loads(read(cov_p)) if os.path.isfile(cov_p) else {}
        check("2.83.0 with an ILO map: _course_shell/ilo_coverage.json is built, kind ilo-coverage, the course's title, the module's row",
              code == 0 and "Built _course_shell/ilo_coverage.json" in out and cov.get("kind") == "ilo-coverage" and cov.get("course") == TITLE
              and [r["id"] for r in cov.get("rows", [])] == ["1.1"], out)
        # 2.138.0 - the course overview LND shows: outline with hours, ILOs, the programme document among the materials
        ov_p = os.path.join(root, "_course_shell", "overview.json")
        ov = json.loads(read(ov_p)) if os.path.isfile(ov_p) else {}
        check("2.138.0 _course_shell/overview.json is built with the outline and the programme document copied into materials/",
              ov.get("kind") == "course-overview" and ov["hours"]["total"] == 26 and [r["module"] for r in ov["outline"]] == ["M01"]
              and any(m["group"] == "programme" and os.path.isfile(os.path.join(root, "_course_shell", *m["file"].split("/"))) for m in ov["materials"]), out)
        cs.save(os.path.join(wc, "programme.json"), dict(PROG, topics={}))
        os.remove(ov_p)
        code, out = run(COURSE, c)
        check("2.138.0 a programme with no topics: the build says plainly that no overview was written and why, writes none, does not crash",
              code == 1 and "No course overview was written" in out and "has no topics" in out and not os.path.isfile(ov_p) and "Traceback" not in out, out)
        cs.save(os.path.join(wc, "programme.json"), PROG)
        run(COURSE, c)
        # 2.69.0 - the trainee's handout: the one button on the tablet (owner, 2026-10-27)
        hp = os.path.join(md, "handout", "index.html")
        hand = read(hp) if os.path.isfile(hp) else ""
        check("2.69.0 the module's handout is written: handout/index.html, every slide's title and lines, a contents list and a search",
              "Gas as fuel" in hand and "Mandatory since 2017." in hand and "Tank connection space." in hand
              and 'href="#h-s02"' in hand and 'id="q"' in hand and 'type="search"' in hand, hand[:600])
        check("... never the instructor's notes or a check's answers", hand and "Stress the 60" not in hand and "Ask who has sailed" not in hand
              and "Press OPEN TASK" not in hand, hand[-800:])
        check("... and the instructor's start page links it", 'href="handout/index.html"' in read(md, "START_HERE_EXTENDED.html"))
        check("... it has a way back: a hidden a.gbt-topback that steps back in history, so a trainee is never trapped on it",
              re.search(r'<a class="gbt-topback" href="#" hidden>[^<]+</a>', hand) and "history.back()" in hand, hand[:900])
        check("... and it loads the one picture viewer, gb_deck.js (L51), with no viewer of its own",
              'src="../assets/gb_deck.js"' in hand and "classList.toggle" not in hand, hand[:900])
        nav = os.path.join(t.SKILL, "..", "course-module-ux", "measure", "scripts", "check_navigation.py")
        code, out = run(nav, os.path.join(md, "handout"))
        check("... and check_navigation.py passes it", code == 0 and "FAIL" not in out and "WARN" not in out, out)
        page = read(root, "COURSE.html")
        check("COURSE.html's <title> is the approved course title", "<title>%s</title>" % TITLE in page, page[:600])
        m = re.search(r'<meta name="description" content="([^"]+)">', page)
        check("... with a description the importer reads (20-400 letters): the regulation, programme, hours, modules",
              m and 20 <= len(m.group(1)) <= 400 and m.group(1) == "STCW Regulation V/3 · LJA programme 13-51-306 · 26 academic hours · 3 modules",
              m and m.group(1))
        check("... each built module opens from its START_HERE, with the script's title and minutes",
              '<a href="module01/START_HERE.html">M01 · IGF ships · 25 min</a>' in page, page)
        check("... a planned module not built yet is named, never listed", "Modules 2 to 3 are added" in page and "module02" not in page, page)
        check("... it wears the shared look, copied into _course_shell", all(os.path.isfile(os.path.join(root, "_course_shell", x))
                                                                             for x in ("tokens.css", "gb_page.css")))
        cmap = read(root, "_course_shell", "course_map.js")
        mm = re.match(r"window\.COURSE_MAP = (\[[\s\S]*\]);\n$", cmap)
        data = json.loads(mm.group(1)) if mm else None
        check("course_map.js is data: module01, its title from the approved script (not the plan)",
              data == [{"code": "module01", "title": "IGF ships", "entry": "presentation/index.html"}], cmap)

        # 2.63.0 - the photo credits off the slides (owner Raivis, 2026-10-21): a course credits page, linked from COURSE.html
        cred = read(root, "_course_shell", "credits.html") if os.path.isfile(os.path.join(root, "_course_shell", "credits.html")) else ""
        check("the course's credits page lists every photograph a page shows, with its credit, under its module",
              "<h2>M01 · IGF ships</h2>" in cred and "A ship taking gas." in cred and "Jane Doe" in cred and "CC BY-SA 4.0" in cred, cred[:900])
        check("... COURSE.html links it, and it leads back to COURSE.html",
              'href="_course_shell/credits.html"' in page and 'href="../COURSE.html"' in cred, page[-400:])

        # 2.63.2 (item 10, L52) - a cleared source-book figure is listed with its book and page; one without cleared_by
        # is listed with its plain credit
        import compile_course as cc
        rc = os.path.join(tmp, "credits_book")
        os.makedirs(os.path.join(rc, "module09", "assets", "img"))
        os.makedirs(os.path.join(rc, "module09", "presentation"))
        io.open(os.path.join(rc, "module09", "presentation", "index.html"), "w", encoding="utf-8").write(
            '<img src="../assets/img/book.jpg"><img src="../assets/img/bare.jpg">')
        book = {"source": "ITF Guideline on the IGF Code", "rights_state": "OWNER_CLEARED", "description": "A render of a fuel system.",
                "source_work": "ITF Guideline on the IGF Code, p. 10, Fig. 3"}
        cs.save(os.path.join(rc, "module09", "assets", "img", "_photo_meta.json"), {
            "book.jpg": dict(book, cleared_by="Aleksis Vejs, 2026-10-22 - classroom use decided by NOVIKONTAS"), "bare.jpg": dict(book)})
        rows = cc.credit_rows(rc, [{"code": "module09"}])
        check("the credits page lists a cleared source-book figure with its book and page, and one without cleared_by with its plain credit",
              rows == [("module09", "book.jpg", "A render of a fuel system.", "Source: ITF Guideline on the IGF Code, p. 10, Fig. 3"),
                       ("module09", "bare.jpg", "A render of a fuel system.", "Photo: ITF Guideline on the IGF Code")], rows)

        # 2.63.0 - a course's own module order (the instructors' review of IGF Basic: 1, 4, 6, 8, 2, 3 ...)
        infos = [{"n": n, "code": "module%02d" % n} for n in range(1, 6)]
        probs = []
        check("course.build.json \"module_order\" orders the course map; a module it leaves out follows, and is said",
              [i["n"] for i in cc.ordered({"module_order": [1, 4, 2]}, infos, probs)] == [1, 4, 2, 3, 5]
              and len(probs) == 1 and "leaves out module(s) [3, 5]" in probs[0], probs)
        probs = []
        check("... an order naming a module the course has not, or one twice, is a problem and the folder order stays",
              [i["n"] for i in cc.ordered({"module_order": [1, 9]}, infos, probs)] == [1, 2, 3, 4, 5] and "not there: [9]" in probs[0]
              and [i["n"] for i in cc.ordered({"module_order": [2, 2, 1, 3, 4, 5]}, infos, probs)] == [1, 2, 3, 4, 5], probs)
        check("... and no order is the folder's", cc.ordered({}, infos, []) == infos)

        sh, ext = read(md, "START_HERE.html"), read(md, "START_HERE_EXTENDED.html")
        check("START_HERE.html opens the deck at once", 'content="0; url=presentation/index.html"' in sh and "<title>M01 — Start</title>" in sh, sh)
        hrefs = re.findall(r'href="([^"]+)"', ext)
        check("START_HERE_EXTENDED.html links the deck, every task page the deck opens, and the instructor's files",
              all(x in hrefs for x in ("presentation/index.html", "tasks/sc1_the_new_spaces.html", "assessment/check.html",
                                       "instructor/M01_PLAN.html", "assessment/check_answer_key.html")), hrefs)
        check("... labelled by code: 'SC1 · The new spaces', 'MC · Module check', the instructor file by its title",
              "SC1 · The new spaces" in ext and "MC · Module check" in ext and ">Module 1 plan — IGF ships<" in ext, ext)
        check("... and nothing outside the module (L43)", not [x for x in hrefs if x.startswith("..") or ":" in x], hrefs)
        check("both are marked generated", "GENERATED by course-factory compile_course.py" in sh and "GENERATED" in page)

        code, out = run(PACKAGE, root)
        bad = [x for x in out.splitlines() if re.search(r"COURSE\.html|course_map|START_HERE", x)]
        check("check_course_package.py (with the classroom's importer) finds nothing wrong with them", not bad and TITLE in out, out[-1500:])
        check("... nor with the compiled plan: no problem names instructor/ or the plan",
              not [x for x in out.splitlines() if re.search(r"instructor|_PLAN", x)], out[-1500:])

        before = {f: read(root, f) for f in ("COURSE.html", "_course_shell/course_map.js", "module01/START_HERE_EXTENDED.html")}
        code, out = run(COURSE, c)
        check("built again: nothing changed, the same bytes", code == 0 and "Nothing changed" in out and
              all(read(root, f) == v for f, v in before.items()), out)

        io.open(os.path.join(root, "COURSE.html"), "a", encoding="utf-8").write("<!-- a hand edit -->")
        code, out = run(COURSE, c)
        check("a COURSE.html changed by hand is not overwritten", code == 1 and "changed by hand" in out and
              read(root, "COURSE.html").endswith("<!-- a hand edit -->"), out)
        code, out = run(COURSE, c, "--force")
        check("... --force overwrites it", code == 0 and "hand edit" not in read(root, "COURSE.html"), out)

        os.remove(os.path.join(md, "tasks", "sc1_the_new_spaces.html"))
        code, out = run(COURSE, c)
        check("a task slide whose page is missing is reported", code == 1 and "tasks/sc1_the_new_spaces.html, which is not in the module folder" in out, out)

        cs.save(os.path.join(wc, "architecture.json"), dict(ARCH, course={"title": "A new name", "course_language": "English"}))
        code, out = run(COURSE, c)
        check("a new course title stops the build - it would be a new course in the classroom", code == 2 and "A new name" in out
              and "<title>%s</title>" % TITLE in read(root, "COURSE.html"), out)
        code, out = run(COURSE, c, "--retitle")
        check("... --retitle accepts it", "<title>A new name</title>" in read(root, "COURSE.html"), out)
        cs.save(os.path.join(wc, "intake.json"), {"course_name": "GAS BASIC - IGF ships 2026"})
        code, out = run(COURSE, c, "--retitle")
        check("the name asked at intake is the classroom's title, before the programme's own",
              "<title>GAS BASIC - IGF ships 2026</title>" in read(root, "COURSE.html"), out)
        cs.save(os.path.join(wc, "intake.json"), {"course_name": "GAS BASIC - another"})
        code, out = run(COURSE, c)
        check("... and a changed name stops the build like any new title", code == 2 and "GAS BASIC - another" in out
              and "<title>GAS BASIC - IGF ships 2026</title>" in read(root, "COURSE.html"), out)

        # F7 (2.49.2) - a module built with --draft is a preview: marked, left out of the package, and said so
        base = os.path.join(tmp, "draft")
        os.makedirs(base)
        cd, mdd = t.new_course(base, t.script())
        run(t.COMPILE, cd, "--module", "1")
        sc2 = t.script(approved=False)
        sc2.update(module=2, title="Fuel systems")
        cs.save(os.path.join(cd, "working_claude", "script", "M02.json"), sc2)
        code, out = run(t.COMPILE, cd, "--module", "2", "--draft")
        wd = os.path.join(cd, "working_claude")
        give_programme_file(cd)
        cs.save(os.path.join(wd, "architecture.json"), ARCH)
        cs.save(os.path.join(wd, "programme.json"), PROG)
        rd = os.path.dirname(mdd)
        code, out = run(COURSE, cd)
        check("F7: a draft module is reported as 'draft - not packaged' and left out of COURSE.html and the module list",
              "module02: draft - not packaged" in out and "module02" not in read(rd, "COURSE.html")
              and "module02" not in read(rd, "_course_shell", "course_map.js")
              and not os.path.isfile(os.path.join(rd, "module02", "START_HERE.html")), out)
        code, out = run(PACKAGE, rd)
        check("F7: check_course_package.py leaves the draft out of its checks and the importer's run, and says so as a note (not a problem)",
              "module02: draft - not packaged" in out and "module02" not in out.split("Worth a look")[0], out[-1500:])
        # F6 - the start page names a final's variants
        sc_fin = t.final_script()
        cf = t.final_course(os.path.join(tmp, "fin"), "f", sc_fin)
        run(t.COMPILE, cf, "--module", "final")
        code, out = run(COURSE, cf)
        extf = read(cf, "modules", "module03", "START_HERE_EXTENDED.html")
        check("F6: START_HERE_EXTENDED links both final variants, each named",
              'href="assessment/final_a.html">FA · Final assessment A<' in extf and 'href="assessment/final_b.html">FB · Final assessment B<' in extf, extf)

        c2 = os.path.join(tmp, "two")                      # a course whose COURSE.html was made by hand, never compiled
        shutil.copytree(c, c2)
        os.remove(os.path.join(c2, "working_claude", "compiled_course.json"))
        io.open(os.path.join(c2, "modules", "COURSE.html"), "w", encoding="utf-8").write("<title>The hand-made name</title>")
        code, out = run(COURSE, c2, "--force")
        check("... a hand-made COURSE.html's title counts too, even with --force", code == 2 and "The hand-made name" in out, out)

        # L19 - the programme is in Latvian, everything the build writes into the course is English
        base = os.path.join(tmp, "lv_programme")
        os.makedirs(base)
        sc = t.script()
        sc["screens"][0]["sub_ilo"] = "1.1"
        sc.update(approved_hash=cs.content_hash(sc))
        cv, mdv = t.new_course(base, sc)
        run(t.COMPILE, cv, "--module", "1")
        wv = os.path.join(cv, "working_claude")
        main_lv, out_lv = "Veicināt drošas bunkurēšanas operācijas", "Nosaukt jaunās telpas uz kuģa, kas izmanto gāzi kā degvielu"
        arch_lv = dict(ARCH, main_ilos=[{"id": "1", "text": main_lv, "text_en": "Contribute to safe bunkering operations"}],
                       modules=[dict(ARCH["modules"][0], main_ilos=["1"], topic_en="Ships using gas as fuel",
                                     sub_ilos=[{"id": "1.1", "status": "original", "text_en": "Name the new spaces of a gas-fuelled ship"}]),
                                ARCH["modules"][1]])
        give_programme_file(cv)
        cs.save(os.path.join(wv, "architecture.json"), arch_lv)
        cs.save(os.path.join(wv, "programme.json"), {"language": "Latvian", "academic_hour_min": 45, "total_row": {"total": 26},
                                                     "main_ilos": {"1": main_lv}, "outcomes": {"1.1": out_lv},
                                                     "topics": {"1": {"title": "Kuģi, kas izmanto gāzi kā degvielu", "theory": 26, "practical": 0}}})
        import ilo_map
        ilo_map.build(cv, quiet=True)
        code, out = run(COURSE, cv, "--no-pdf")
        rv = os.path.dirname(mdv)
        plans = read(rv, "_course_shell", "advanced_course_plan.html") + read(mdv, "instructor", "advanced_module_plan.html")
        check("L19: the course plan and the module plan the build writes show the Main ILO and the Sub-ILO in English",
              "Contribute to safe bunkering operations" in plans and "Name the new spaces of a gas-fuelled ship" in plans
              and main_lv not in plans and out_lv not in plans and "English rendering" not in out, (out[-500:], plans[:1500]))
        del arch_lv["main_ilos"][0]["text_en"]
        cs.save(os.path.join(wv, "architecture.json"), arch_lv)
        code, out = run(COURSE, cv, "--no-pdf")
        check("... a rendering missing stops it being handed over: said, never silent (exit 1)",
              code == 1 and "the programme is in Latvian and Main ILO 1 has no English rendering" in out, out[-800:])

        # a script that kept the programme's Latvian topic title: the English course shows the English title everywhere
        lv_t, en_t = "Kuģi, kas izmanto gāzi kā degvielu", "Ships using gas as fuel"
        arch_lv["main_ilos"][0]["text_en"] = "Contribute to safe bunkering operations"
        arch_lv["modules"][0]["title"] = en_t
        cs.save(os.path.join(wv, "architecture.json"), arch_lv)
        cs.save(os.path.join(wv, "programme.json"), {"language": "Latvian", "academic_hour_min": 45, "total_row": {"total": 26},
                                                     "main_ilos": {"1": main_lv}, "outcomes": {"1.1": out_lv},
                                                     "topics": {"1": {"title": lv_t, "title_en": en_t, "theory": 26, "practical": 0}}})
        sp_lv = os.path.join(wv, "script", "M01.json")
        s_lv = cs.load(sp_lv)
        s_lv["title"] = lv_t
        cs.save(sp_lv, s_lv)
        info = cc.module_info(cv, arch_lv, "module01", [])
        check("an English course whose script kept the Latvian topic title: module_info shows the English one",
              info["title"] == en_t and info["script"]["title"] == en_t, info["title"])
        code, out = run(COURSE, cv, "--no-pdf")
        shown = "".join(read(mdv, f) for f in ("START_HERE.html", "START_HERE_EXTENDED.html")) + read(os.path.dirname(mdv), "COURSE.html")
        check("... COURSE.html and the start pages carry no Latvian letter and say the English title",
              en_t in shown and not re.search("[āčēģīķļņšūž]", shown), re.findall(".{20}[āčēģīķļņšūž].{20}", shown)[:3])
        row = [({"script": info["script"], "title": info["title"]}, 1, 1, 1, 0)]
        check("... a day sheet's name made from it has no Latvian letter",
              not re.search("[āčēģīķļņšūž]", day_sheets.day_title(1, row, {}, False)) and cm.slug(info["title"]) == "ships_using_gas_as_fuel",
              day_sheets.day_title(1, row, {}, False))

        # L19 - the start pages in the course language: lv and ru (PROVISIONAL, compile/TRANSLATIONS_REVIEW.md)
        want = {"Latvian": ("lv", "Viss šim modulim", "Kursantu uzdevumi", "26 akad. st. (45 min)", "Moduļa pārbaude"),
                "Russian": ("ru", "Всё для этого модуля", "Задания слушателей", "26 ак. ч. (45 мин)", "Проверка по модулю"),
                "Norwegian": ("no", None, None, None, None)}
        for lang, (code_l, everything, tasks, hours, mc) in want.items():
            base = os.path.join(tmp, "lang_" + code_l)
            os.makedirs(base)
            sc = t.script(screens=t.IN_LANGUAGE["Russian" if lang == "Russian" else "Latvian"])
            sc["course_language"] = lang
            sc.update(approved_hash=cs.content_hash(sc))
            cl, mdl = t.new_course(base, sc, build=False)
            run(t.COMPILE, cl, "--module", "1")
            wl = os.path.join(cl, "working_claude")
            give_programme_file(cl)
            cs.save(os.path.join(wl, "architecture.json"), dict(ARCH, course={"title": TITLE, "course_language": lang, "programme_file": PROG_FILE}))
            cs.save(os.path.join(wl, "programme.json"), PROG)
            code, out = run(COURSE, cl)
            if not everything:
                check("Norwegian: the start pages' words are not in the factory - reported, never silent",
                      code == 1 and "in English" in out, out)
                continue
            ext, page = read(mdl, "START_HERE_EXTENDED.html"), read(os.path.dirname(mdl), "COURSE.html")
            check("%s: START_HERE_EXTENDED and COURSE.html in %s, marked lang=\"%s\"" % (lang, lang, code_l),
                  code == 0 and '<html lang="%s">' % code_l in ext and everything in ext and tasks in ext and "MC · %s" % mc in ext
                  and hours in page and '<html lang="%s">' % code_l in page, (out, ext[:1200]))
            check("%s: a task page's file name is the title in plain letters (sc1_varsti / sc1_samoproverka...)" % lang,
                  re.search(r'href="tasks/sc1_(varsti|klapany)\.html"', ext), ext)
            check("%s: no English word of the factory's left on them" % lang,
                  not re.search(r">(Everything for this module|Trainee tasks|Instructor only|All files|Back|Start the presentation)<", ext + page))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("\n%d passed, %d failed" % (len(PASS), len(FAIL)))
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
