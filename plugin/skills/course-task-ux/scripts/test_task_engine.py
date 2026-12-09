# -*- coding: utf-8 -*-
"""test_task_engine - the one task engine and what the factory builds on it, from templates/every_kind.json (one task of
every way of answering, a team task, a simulator run). No browser: test_task_grading.py answers the pages.

    python test_task_engine.py

Pinned:
  * one engine and one stylesheet: gb_task.js / gb_task.css are the only task files a page or the installer names; the
    engine parses; its GB_MECH registry holds exactly the mechanics interact_formats.py builds;
  * the registry: every mechanic in exactly one way of answering (media-and-tasks.json "answer_kinds"), and the page
    builder builds exactly the mechanics a script may name;
  * every question says what to do on its own screen - how many to pick, the unit and the rounding of a calculation;
  * every wrong option of a choice question carries its reason; no right answer is readable in the page; the answer key
    has a line for every question;
  * the rich kinds: a photograph with tap areas, the real document's title band, a scenario's consequences, a table to
    fill, a plan to build, the team task's roles and debrief, the simulator run on the same engine.
"""
from __future__ import annotations

import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import render_tasks as rt  # noqa: E402

import content_script as cs  # noqa: E402
import interact_formats as fm  # noqa: E402
import task_pages as tp  # noqa: E402
import answer_key as ak  # noqa: E402

ASSETS = os.path.join(rt.SKILL, "assets")
PLUGIN = os.path.dirname(rt.SKILLS)
OLD = re.compile(r"gb_answer\.(?:js|css)|gb_interact\.|gb_sim\.(?:js|css)|kbd_escape\.|task_complete\.|gb_task_look|gb_lab")
USED = re.compile(r"""["'/](?:gb_answer\.(?:js|css)|gb_interact\.(?:js|css)|gb_sim\.(?:js|css)|kbd_escape\.(?:js|css)|task_complete\.(?:js|css)|"""
                  r"""gb_task_look\.css|gb_lab[\w.]*)["']""")          # a file name in quotes: a page, a copy or a check uses it
PASS, FAIL = [], []


def check(name, ok, detail=""):
    (PASS if ok else FAIL).append(name)
    print(("  ok    " if ok else "  FAIL  ") + name + (("  -> " + str(detail)[:600]) if detail and not ok else ""))


def section(page, qid):
    m = re.search(r'<section class="scr[^"]*" data-script="%s".*?</section>' % qid, page, re.S)
    return m.group(0) if m else ""


def engine_part():
    print("\n-- one engine, one stylesheet")
    check("the task skill ships exactly gb_task.js and gb_task.css", sorted(os.listdir(ASSETS)) == ["gb_task.css", "gb_task.js"],
          os.listdir(ASSETS))
    js = io.open(os.path.join(ASSETS, "gb_task.js"), encoding="utf-8").read()
    node = shutil.which("node")
    if node:
        r = subprocess.run([node, "--check", os.path.join(ASSETS, "gb_task.js")], capture_output=True, text=True)
        check("gb_task.js parses", r.returncode == 0, r.stderr)
    mech = set(re.findall(r"\bMECH\.(\w+) = function", js))
    check("GB_MECH holds swipe, critique, calc and map - the mechanics interact_formats.py builds", mech == {"swipe", "critique", "calc", "map"}
          and set(fm.TYPES) == {"true_false", "critique", "calculate", "where_it_sits"}, mech)
    check("the set runner builds every part from its CONTROLS registry", "var CONTROLS = [" in js and "each(CONTROLS," in js)
    # SCMA M05 q10 / check m05: a picture over a plan's places or a choice's two halves ran them under the Check bar
    css = io.open(os.path.join(ASSETS, "gb_task.css"), encoding="utf-8").read()
    check("a picture beside a question gives way: the engine draws it smaller while an answer (or the picture) is under the "
          "Check bar, on showing the question and on a resize", "function fitPic(sec)" in js and re.search(
              r"function replace\(\) \{[^}]*fitPic\(qs\[cur\]\.sec\)", js) and re.search(r"addEventListener\('resize'[^\n]*fitPic\(", js))
    beside = re.search(r'\n *(\.scr:is\([^\n{]*):not\(\[data-pic\]\):not\(\[data-many\]\):has\(>\.instrument\)\.on>\.instrument~\*\{', css)
    check("... and the picture sits beside the steps, gaps, two halves, plan and timeline - everything after it in the "
          "right column", beside and all('[data-mech="%s"]' % m in beside.group(1) for m in
                                        ("scenario", "cloze", "choose_and_justify", "build_the_plan", "timeline")), beside)
    check("... and beside a long list (data-many) or cards to sort, order or match it sits under the first column",
          '.scr[data-many="1"]:has(>.instrument).on>.instrument{grid-column:1;grid-row:5' in css
          and re.search(r'\.scr\[data-pic="beside"\]:is\(\[data-mech="categorise"\],\[data-mech="order"\],\[data-mech="match"\]\) '
                        r'\.instrument\{grid-column:1;grid-row:4', css))
    ds = json.load(io.open(os.path.join(rt.SKILLS, "course-module-ui", "knowledge", "design-system.json"), encoding="utf-8"))
    task_files = sorted(f["name"] for f in ds["files"] if f["from"].startswith("course-task-ux/"))
    check("the installer copies the two task files and nothing else of the task skill", task_files == ["gb_task.css", "gb_task.js"], task_files)
    stale = []
    for root, _, files in os.walk(PLUGIN):
        for f in files:
            if f.endswith((".py", ".mjs", ".js", ".json")) and not f.startswith("test_"):
                p = os.path.join(root, f)
                try:
                    t = io.open(p, encoding="utf-8").read()
                except (OSError, UnicodeDecodeError):
                    continue
                if USED.search(t) and "design-system-history" not in f:
                    stale.append(os.path.relpath(p, PLUGIN))
    check("no code or knowledge file uses a removed engine file", stale == [], stale)


def registry_part():
    print("\n-- the registry: mechanics by way of answering")
    M = {k: v for k, v in cs.MEDIA["mechanics"].items() if not k.startswith("_")}
    K = {k: v for k, v in cs.MEDIA["answer_kinds"].items() if not k.startswith("_")}
    where = {}
    for k, v in K.items():
        for m in v["mechanics"]:
            where.setdefault(m, []).append(k)
    check("seven ways of answering", sorted(K) == ["build", "decide", "drag", "operate", "set_value", "tap_option", "tap_picture"], sorted(K))
    check("every mechanic is in exactly one way of answering", all(len(where.get(m, [])) == 1 for m in M) and set(where) == set(M),
          {m: where.get(m) for m in M if len(where.get(m, [])) != 1})
    check("the page builder builds exactly the mechanics a script may name", tp.BUILT == set(M) == set(cs.USES), set(M) ^ tp.BUILT)


def pages_part(tmp):
    print("\n-- the fixture, built")
    pages, probs, sc = rt.build(tmp)
    check("every task of the fixture is written as an approved script may write it, and builds without a problem", probs == [], probs)
    sets = {os.path.basename(p): h for p, h in pages.items()}
    sc1 = next((h for n, h in sets.items() if n.startswith("sc1_")), "")
    sc2 = next((h for n, h in sets.items() if n.startswith("sc2_")), "")
    sim = next((h for h in pages.values() if 'class="sim"' in h), "")
    check("two set pages and the simulator run page are built", bool(sc1 and sc2 and sim), sorted(sets))
    for name, h in (("SC1", sc1), ("SC2", sc2), ("the simulator run", sim)):
        loads = re.findall(r'(?:src|href)="\.\./assets/([^"]+\.(?:js|css))"', h)
        check("%s loads gb_task.js / gb_task.css and no other task file" % name,
              "gb_task.js" in loads and "gb_task.css" in loads and not any(OLD.search(x) for x in loads), loads)
    qs = [q for q in sc["screens"] if q.get("kind") in cs.TASKS]
    say = {}
    for q in qs:
        sec = section(sc1 + sc2, q["id"])
        m = re.search(r'<p class="opts-say[^"]*">([^<]+)</p>', sec)
        say[q["id"]] = m.group(1) if m else ""
    check("every question says on its own screen what to do", all(say.values()), [k for k, v in say.items() if not v])
    check("... a calculation names its unit and its rounding", "in h, to 1 decimal place" in say["q03"], say["q03"])
    check("... the document says how many lines are wrong", say["q05"].startswith("2 lines"), say["q05"])
    check("... the order says how many cards", "5 cards" in say["q02"], say["q02"])
    check("no right answer is readable in the page", not re.search(r"data-correct|data-answer|data-right", sc1 + sc2 + sim))
    wfb = re.findall(r'<li data-for="([^"]+)">', section(sc1, "q01"))
    check("every wrong option says why it is wrong (choose one)", sorted(wfb) == sorted(["The drip tray", "The hose&#x27;s own dry-break coupling"])
          or len(wfb) == 2, wfb)
    hot = re.findall(r'<button type="button" class="hot"', section(sc1, "q04"))
    check("tap on a real photograph: the photo and its three tap areas", len(hot) == 3 and "spectacle_blind.jpg" in section(sc1, "q04"))
    check("the real document: its title band above the lines", '<div class="doc-head"><b>Bunker checklist - Part B</b>' in section(sc1, "q05"))
    csq = re.findall(r'<li data-for="[^"]+" data-script-field="answer">', section(sc1, "q06"))
    check("a scenario with consequences: one per action, shown for the action chosen", len(csq) == 5 and 'class="csq"' in section(sc1, "q06"), len(csq))
    check("a table to fill and a plan to build", 'class="mx' in section(sc1, "q07") and 'data-need="slots"' in section(sc2, "q09"))
    check("the team task: roles for the classroom, each role's job on its opening, the team's debrief under the result",
          '<meta name="task-roles" content="Person in charge|Watchkeeper|Recorder">' in sc2 and sc2.count('<li data-role=') == 3
          and 'class="debrief"' in sc2 and sc2.count('data-script-field="debrief"') == 6, re.findall(r'<meta name="task-[^>]+>', sc2))
    check("... each member taps their own role (a button), and the debrief questions are shown before the start too",
          sc2.count('role="button" tabindex="0" aria-pressed="false"') == 3 and 'class="debrief-ahead"' in sc2)
    check("build the plan: the decoys have a 'not used' place of their own", 'class="tray unused"' in section(sc2, "q09"))
    check("fill the table: the legend of its values", '<dl class="mxleg">' in section(sc1, "q07") and "<dt>R</dt>" in section(sc1, "q07"))
    check("compare: a named first column and a Choose label on every column's button",
          '<th class="what">What is compared</th>' in section(sc2, "q10") and section(sc2, "q10").count('data-go="Choose"') == 2)
    check("a scenario's consequence panel waits on the screen before the choice", section(sc1, "q06").count('<li class="wait">') == 2)
    check("spot the error shows a real photograph", "checking_a_sheet.jpg" in section(sc1, "q05"))
    check("the simulator run: briefing, actions, report on the same engine", all(x in sim for x in ('id="simBrief"', 'id="simRun"', 'id="simRep"')))
    import task_variety as tv
    v = tv.from_pages(os.path.join(tmp, "course", "modules", "module01"))
    check("task_variety counts the built pages by way of answering: all seven, a team task, a simulator task",
          not v["unused_ways"] and v["team_tasks"] == 1 and v["simulator_tasks"] == 1 and v["questions"] == 14, v)
    q12 = section(sc1, "q12")
    check("tap where it sits: the map drawn by n2d.js, no numbers, every spot keyed, one the script's answer",
          'data-lab="map"' in q12 and '"tap":true' in q12 and q12.count("<li data-spot=") == 5
          and q12.count('data-script-field="answer"') == 1 and "../assets/n2d.js" in sc1, q12[:600])
    lines = {q["id"]: ak.right_answer(q, {}, ak.WORDS["en"]) for q in qs}
    check("the answer key has the right answer of every question", all(lines.values()), [k for k, v in lines.items() if not v])
    check("... and a scenario's right action with what follows it", "the transfer stops" in " ".join(lines["q06"]), lines["q06"])


def main():
    tmp = tempfile.mkdtemp(prefix="cf_task_")
    try:
        engine_part()
        registry_part()
        pages_part(tmp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("\n%d passed, %d failed" % (len(PASS), len(FAIL)))
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
