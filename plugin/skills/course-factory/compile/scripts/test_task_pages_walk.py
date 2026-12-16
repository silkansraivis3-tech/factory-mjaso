# -*- coding: utf-8 -*-
"""test_task_pages_walk - the task-page fixes of the IT course walk review (2.138.0), pinned without a browser.

    python test_task_pages_walk.py

  * the group picker's wrapper is .grp-picks - it was ".grp", the class of a sort group, so every sort group took the
    picker's margin:auto and shrank to a sliver (M03 q03 / check m04);
  * a card that said "5 Server" for a drawing whose numbers are hidden says "Server" (its key is made from what it says);
  * five steps to put in order have their bank beside them; four do not;
  * order / sort / match say to drag (M02 q04, check m02), and every other way of answering says what to do under its
    question - a multi-select how many, a calculation its unit and rounding;
  * the engine's CSS holds the compact lines after Check, the label-beside layout and the zoom button's guard.
"""
from __future__ import annotations

import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

import task_pages as tp  # noqa: E402

SKILLS = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
CSS = open(os.path.join(SKILLS, "course-task-ux", "assets", "gb_task.css"), encoding="utf-8").read()
JS = open(os.path.join(SKILLS, "course-task-ux", "assets", "gb_task.js"), encoding="utf-8").read()
ZOOM = open(os.path.join(SKILLS, "course-module-ux", "assets", "gb_deck.js"), encoding="utf-8").read()   # the picture viewer

FAILS = []


def check(name, ok, detail=""):
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else " - %s" % (detail,)))
    if not ok:
        FAILS.append(name)


# the picker is not a sort group
html_ = tp.group_screen({"N": "Ship navigators", "T": "Ship technicians"}, tp.WORDS["en"])
check("the picker's wrapper is not .grp", 'class="grp"' not in html_ and 'class="grp-picks"' in html_, html_[:300])
check("the CSS styles .grp-picks, and no bare .grp{display:grid}", ".grp-picks{display:grid" in CSS and ".grp{display:grid" not in CSS)

# numbers that name hidden markers
check("every answer numbered: the cards lose the number",
      tp.unnumbered(["1 Firewall", "2 Router", "5 Server"]) == {"1 Firewall": "Firewall", "2 Router": "Router", "5 Server": "Server"})
check("one answer unnumbered: nothing is changed", tp.unnumbered(["1 Firewall", "Router"]) == {})
check("the same number twice: nothing is changed", tp.unnumbered(["2 Stroke engine", "2 Router"]) == {})
check("one answer alone: nothing is changed", tp.unnumbered(["3 Phase"]) == {})
a = tp.chips("q02", [("Server", "hit-sv"), ("Router", "hit-rt")])
check("a card's key is made from the words it shows",
      all(tp.cs.gb_key("q02", t, v) in "".join(a) for t, v in [("Server", "hit-sv"), ("Router", "hit-rt")]), a)

# the bank beside five steps
check("five steps in order: the bank beside", tp.many(5, at=tp.ORDER_MANY) == ' data-many="1"')
check("four steps in order: the bank below", tp.many(4, at=tp.ORDER_MANY) == "")
check("five pairs to match: the cards beside the names", tp.many(5, at=tp.MATCH_MANY) == ' data-many="1"')
check("four pairs to match: the cards below", tp.many(4, at=tp.MATCH_MANY) == "")

# the line that says to drag
for k in ("order_say", "sort_say", "match_say"):
    check("words: " + k, "rag" in tp.WORDS["en"].get(k, ""), tp.WORDS["en"].get(k))

# every way of answering says what to do: its own line, or the one under the question (what_to_do)
import json  # noqa: E402
import tempfile  # noqa: E402
MECHS = [k for k in json.load(open(os.path.join(SKILLS, "course-factory", "knowledge", "media-and-tasks.json"),
                                   encoding="utf-8"))["mechanics"] if not k.startswith("_")]
OWN = ("order", "categorise", "match", "cloze", "find_the_fault", "spot_the_error", "build_the_plan", "fill_matrix",
       "panel_operate", "timeline")
SPECIAL = ("multi_select", "hotspot", "spot_the_hazard", "calculate")
gap = [m for m in MECHS if m not in tp.SAY and m not in OWN and m not in SPECIAL and m not in tp.ip.fm.FRAMED]
check("every way of answering in media-and-tasks.json says what to do", not gap, gap)
W = tp.WORDS["en"]
check("a multi-select says how many to tap, from its answer",
      tp.what_to_do({"mechanic": "multi_select", "options": ["a", "b", "c", "d"], "correct": "A, C"}, W) == "Tap the 2 answers that are right.",
      tp.what_to_do({"mechanic": "multi_select", "options": ["a", "b", "c", "d"], "correct": "A, C"}, W))
check("tap the picture with two right places says two",
      "2 right places" in tp.what_to_do({"mechanic": "hotspot", "answer": "Valve A *\nValve B *\nPump"}, W))
check("a single hazard is 'the hazard'", tp.what_to_do({"mechanic": "spot_the_hazard", "answer": "Hose *\nRail"}, W) == W["hazard_1_say"])
calc = {"id": "q09", "mechanic": "calculate", "question": "How much a day?", "answer": "0.15 % vol ± 0.01\n! Meter: 0.006 % vol an hour",
        "feedback": "f"}
check("a calculation says its unit and rounding, from its answer",
      tp.what_to_do(calc, W) == "Work it out from what is on the screen. Give your answer in % vol, to 2 decimal places.", tp.what_to_do(calc, W))
check("... a whole number says so", "as a whole number" in tp.what_to_do(dict(calc, answer="12 t ± 1\n! Gauge: 12 t"), W))
check("a framed task (its own page says it) and a drag task (its own line) get no second line",
      tp.what_to_do({"mechanic": "deck_round"}, W) == "" and tp.what_to_do({"mechanic": "order"}, W) == "")
tmp = tempfile.mkdtemp(prefix="say_")
one = tp.question_html(1, {"id": "q01", "mechanic": "single_choice", "question": "What is LNG mostly?",
                           "options": ["Methane", "Propane"], "correct": "A", "feedback": "f"}, {}, tmp, tmp, {"_bands": set()}, [], W)
check("the line is on the page, straight under the question",
      '</h1>\n    <p class="opts-say">%s</p>' % W["one_say"] in one, one[:400])
lab = tp.question_html(2, calc, {}, tmp, tmp, {"_bands": set()}, [], W)
check("... an interactive one too (work it out)", '<p class="opts-say">Work it out from what is on the screen.' in lab, lab[:400])
os.makedirs(os.path.join(tmp, "assets", "fig"), exist_ok=True)
with open(os.path.join(tmp, "assets", "fig", "meter.svg"), "w", encoding="utf-8") as f:
    f.write('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 400 300"><rect width="400" height="300" fill="#ccc"/></svg>')
probs = []
pic_lab = tp.question_html(3, calc, {"figure": "assets/fig/meter.svg"}, tmp, tmp, {"_bands": set()}, probs, W)
check("a work-it-out task shows the build sheet's picture inside its lab, first, not over it (SCMA FINAL f08 f13)",
      -1 < pic_lab.find('data-lab="calc"') < pic_lab.find('class="instrument"') and not probs, (probs, pic_lab[:700]))
check("... a critique (picture beside the claims) and a true-or-false (picture left of the card) the same, each with its own CSS",
      {"critique", "calculate", "true_false"} <= tp.IP_ABOVE and ".gi-crit:has(>.instrument)" in CSS
      and ".gi-calc:has(>.instrument)>.instrument{grid-column:1" in CSS and ".gi-swipe:has(>.instrument){grid-template-columns" in CSS
      and ".gi-swipe>.instrument{grid-area:pic" in CSS)
tf = tp.question_html(5, {"id": "q05", "mechanic": "true_false", "question": "True or false?", "answer": "A is on => why a\nB is on => why b\nC is on* => why c\nD is on* => why d",
                         "feedback": "f"}, {"figure": "assets/fig/meter.svg"}, tmp, tmp, {"_bands": set()}, [], W)
check("... true-or-false markup: the picture is the lab's first child, before the cards",
      -1 < tf.find('data-lab="swipe"') < tf.find('class="instrument"') < tf.find('class="sw-card'), tf[:700])
crit = tp.question_html(4, {"id": "q04", "mechanic": "critique", "question": "Check the notes.", "answer": "Valves open => closed* | shut\nPump stops => * | runs | idles\nFan is on => off* | idle", "feedback": "f"},
                        {"figure": "assets/fig/meter.svg"}, tmp, tmp, {"_bands": set()}, [], W)
check("... critique markup: the picture is the lab's first child", 'data-lab="critique">\n<div class="instrument"' in crit.replace('\n    <div', '\n<div').replace('\n<div class="instrument"', '\n<div class="instrument"') or
      -1 < crit.find('data-lab="critique"') < crit.find('class="instrument"') < crit.find('class="cr-claim"'), crit[:700])
check("... and none when the build sheet names none", 'class="instrument"' not in lab, lab[:700])
check("CSS: the line spans the picture's layouts (tap the picture, label the drawing)",
      '.scr[data-pic="side"]>.opts-say' in CSS and '.scr[data-pic="lab"]>.opts-say{grid-row:2}' in CSS)

# the engine
check("CSS: the lines are shorter once checked", ".checked .doc .opt{min-height:42px" in CSS)
check("CSS: a drawing that is not wide has its cards beside it", '.scr[data-pic="lab"]' in CSS and tp.LAB_SIDE_AR > 1)
_lab = re.search(r'data-pic="lab"\] \.ga\.lab\{--gaw:min\(100%,calc\(\(100vh - (\d+)px\)', CSS)
check("CSS: the drawing to label leaves room for the Check bar under its lowest label box (Gas Basic M10 q18, 1024 x 768)",
      bool(_lab) and int(_lab.group(1)) >= 300, _lab and _lab.group(0))
check("CSS: the label box stays visible on the Navy screens", ".th-n .ga .lbox.zone{" in CSS)
check("CSS: a long match has its cards in one column beside the names",
      '.scr[data-many="1"][data-mech="match"].on>.tray{grid-template-columns:1fr}' in CSS)
check("JS: the verdict scroll keeps the heading in sight", "from = hd;" in JS)
check("zoom: the button never goes onto the question line", "qh.getBoundingClientRect()" in ZOOM)

print("\n%d failed" % len(FAILS) if FAILS else "\nall passed")
sys.exit(1 if FAILS else 0)
