# -*- coding: utf-8 -*-
"""test_english_titles - a programme in Latvian with an English title per topic: every title the course shows is the English one.

    python test_english_titles.py

Gas Basic: module titles on COURSE.html, START_HERE, the plans, the deck, the handout and in file names such as
Day_1_..._saskidrinatas_gazes_fizikala.html were the programme's Latvian wording. A fixture course (programme.json with
"title" in Latvian and "title_en", architecture.json with the English module title, a script that kept the Latvian title):
the title the compile shows, the day sheet's file name stem and the overview outline say only the English words; a title the
writer made is left alone.
"""
from __future__ import annotations

import json
import os
import shutil
import sys
import tempfile

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "compile", "scripts"))
import content_script as cs  # noqa: E402
import course_overview as co  # noqa: E402
import compile_course as cc  # noqa: E402
import compile_module as cm  # noqa: E402
import english_titles as et  # noqa: E402
import ilo_map  # noqa: E402
import workspace  # noqa: E402

LV = "Sašķidrinātās gāzes fizikālās īpašības"
EN = "Physical properties of liquefied gases"
FAILS = []


def check(name, ok, detail=""):
    print(("  ok    " if ok else "  FAIL  ") + name + ("" if ok else "  -> %s" % (detail,)))
    if not ok:
        FAILS.append(name)


def put(p, obj):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, ensure_ascii=False)


tmp = tempfile.mkdtemp(prefix="entitles_")
try:
    course = os.path.join(tmp, "course")
    wc = workspace.claude_path(course, "x")
    wc = os.path.dirname(wc)
    prog = {"language": "English", "programme_language": "Latvian", "academic_hour_min": 45,
            "topics": {"2": {"title": LV, "title_en": EN, "theory": 2, "practical": 0,
                             "subtopics": [{"ref": "2.1", "title": "Gāzes īpašības", "title_en": "Gas properties"}]}}}
    put(os.path.join(wc, "programme.json"), prog)
    put(os.path.join(wc, "architecture.json"), {"course": {"course_language": "English", "title": "Gas Basic"},
                                                "modules": [{"module": 2, "title": EN, "topic_lv": LV}]})
    check("a script that kept the programme's Latvian title is shown by the English one", cs.english_title(course, 2, LV) == EN, cs.english_title(course, 2, LV))
    check("... also written as 'M02' and with other spacing", cs.english_title(course, "M02", "  " + LV.upper() + " ") == EN)
    check("a title the writer made is left as it is", cs.english_title(course, 2, "Why liquefied gases behave as they do") == "Why liquefied gases behave as they do")
    put(os.path.join(wc, "script", "M02.json"), {"module": 2, "title": LV, "status": "approved", "minutes_allocated": 90, "screens": []})
    info = cc.module_info(course, json.load(open(os.path.join(wc, "architecture.json"), encoding="utf-8")), "module02", [])
    check("compile_course: the module's title and its script's title are English", info["title"] == EN and info["script"]["title"] == EN, info["title"])
    check("a file name made from it carries no Latvian letters or words", cm.slug(info["title"]) == "physical_properties_of_liquefied_gases" or "saskidrinatas" not in cm.slug(info["title"]), cm.slug(info["title"]))
    sc2 = {"module": 2, "title": LV, "status": "approved", "minutes_allocated": 90, "screens": []}
    sc2["approved_hash"] = cs.content_hash(sc2)
    put(os.path.join(wc, "script", "M02.json"), sc2)
    put(os.path.join(wc, "script", "M03.json"), dict(sc2, module=3, title="A title the writer made"))
    got = et.changes(course)
    check("the migration lists the script that kept the programme's title, not the writer's", [(g[1], g[3]) for g in got] == [(2, EN)], got)
    et.main([course, "--apply"])
    after = cs.load(os.path.join(wc, "script", "M02.json"))
    check("... --apply writes the title, and the approval still holds", after["title"] == EN
          and after["approved_hash"] == cs.content_hash(after) and after["status"] == "approved", after)
    arch = json.load(open(os.path.join(wc, "architecture.json"), encoding="utf-8"))
    rows = co.outline_of(prog, arch)
    check("the course overview's outline and its subtopics are English", rows[0]["title"] == EN and rows[0]["topics"][0]["title"] == "Gas properties", rows)
    check("module_title: the architecture's, else title_en, else the programme's",
          ilo_map.module_title(prog, arch, 2) == EN and ilo_map.module_title(prog, {}, "M02") == EN
          and ilo_map.module_title({"topics": {"2": {"title": LV}}}, {}, 2) == LV and ilo_map.module_title({}, {}, 2) == "")
    lv_arch = dict(arch, course={"course_language": "Latvian"})
    check("a Latvian course: the programme's own title, the overview's outline too",
          ilo_map.module_title(prog, lv_arch, 2) == LV and co.outline_of(prog, lv_arch)[0]["title"] == LV
          and co.outline_of(prog, lv_arch)[0]["topics"][0]["title"] == "Gāzes īpašības")
    put(os.path.join(wc, "architecture.json"), lv_arch)
    check("... and a script is left as it is", cs.english_title(course, 2, LV) == LV)
    put(os.path.join(wc, "architecture.json"), arch)
    check("the programme topic a plan page quotes is the English one",
          ilo_map.english(prog, arch)["topic"][2] == EN, ilo_map.english(prog, arch)["topic"])

    # the build sheet's "foot" overrides the deck footer, so it kept the programme's Latvian words too
    sheets = {2: "SAŠĶIDRINĀTĀS GĀZES FIZIKĀLĀS ĪPAŠĪBAS", 3: "PHYSICAL PROPERTIES", 4: LV, 5: ""}
    for n, foot in sheets.items():
        put(os.path.join(wc, "script", "M%02d.build.json" % n), dict({"module": n, "screens": {"s01": {"figure": "a.svg"}}}, **({"foot": foot} if foot else {})))
    got = et.foot_changes(course)
    check("the migration lists a build sheet's Latvian foot and one equal to the programme's topic, not an English foot or none",
          [(g[1], g[2]) for g in got] == [(2, sheets[2]), (4, LV)], got)
    et.main([course])
    check("a dry run writes nothing", cs.load(os.path.join(wc, "script", "M02.build.json")).get("foot") == sheets[2])
    et.main([course, "--apply"])
    after = {n: cs.load(os.path.join(wc, "script", "M%02d.build.json" % n)) for n in sheets}
    check("--apply drops the Latvian foot, so the deck builds its footer from the English title, and keeps the rest of the sheet",
          "foot" not in after[2] and "foot" not in after[4] and after[2]["screens"] == {"s01": {"figure": "a.svg"}}, after)
    check("... an English foot the office wrote stays, and a sheet with no foot is untouched",
          after[3]["foot"] == "PHYSICAL PROPERTIES" and "foot" not in after[5])
    check("... a second run finds nothing", et.foot_changes(course) == [])
    put(os.path.join(wc, "script", "M02.build.json"), {"module": 2, "foot": sheets[2]})
    put(os.path.join(wc, "architecture.json"), lv_arch)
    check("a Latvian course keeps its Latvian foot", et.foot_changes(course) == [])
    put(os.path.join(wc, "architecture.json"), arch)
finally:
    shutil.rmtree(tmp, ignore_errors=True)
print("\n%d failed" % len(FAILS) if FAILS else "\nall passed")
sys.exit(1 if FAILS else 0)
