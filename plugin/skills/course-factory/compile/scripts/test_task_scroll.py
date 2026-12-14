# -*- coding: utf-8 -*-
"""test_task_scroll - where the page scrolls to after a wrong answer and Check, in a hidden browser.

    python test_task_scroll.py

A hotspot question whose feedback lies below the screen: after Check the page scrolls the feedback into view, and the
question's title - when title and feedback fit the screen together - stays below the sticky top bar (Gas Basic M01 m15:
the title's top 33 px sat under the bar). Skipped (not failed) when no Chrome or Edge is found.
"""
from __future__ import annotations

import os
import shutil
import sys
import tempfile

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import drawing_check  # noqa: E402
import test_compile_module as tcm  # noqa: E402
sys.path.insert(0, os.path.join(tcm.SKILLS, "course-task-ux", "scripts"))
import task_driver as tte  # noqa: E402

PASS, FAIL = [], []
HOT = {"id": "q01", "kind": "self-check", "set": "SC1", "mechanic": "hotspot", "question": "Tap the relief valve.", "visual": "the pump room",
       "answer": "Relief valve*\nPump\nStrainer", "feedback": "It is the small red valve."}
CHOICE = {"id": "q02", "kind": "self-check", "set": "SC1", "mechanic": "single_choice", "question": "What is this?",
          "options": ["A pump", "A boiler"], "correct": "A", "feedback": "A pump."}
TABLE = {"id": "q03", "kind": "self-check", "set": "SC1", "mechanic": "compare", "question": "Which of three ways in can the master approve? Compare them, then choose.",
         "options": ["Way A", "Way B", "Way C"], "correct": "B", "feedback": "Way B.",
         "answer": "\n".join("Row %d of the comparison: %s | %s | %s" % (n, "two self-closing steel doors", "two steel doors, one held open", "a single door") for n in range(1, 9))}
BUILD = {"module": 1, "screens": {"t01": {"try_tablet": False},
         "q01": {"figure": "assets/img/pump.png", "areas": {"Relief valve": [62.5, 31, 12, 18], "Pump": [20, 40, 30, 35], "Strainer": [5, 5, 15, 20]}},
         "q02": {"figure": "assets/img/pump.png"}}}

# a question with a tall table, the only one on the page: tap an option, Check, then the last row against the fixed bottom
# bar (the dock) - where the page stands after Check, and at the end of the scroll
TABLEPICK = "s.querySelector('.cmp .opt').click();"
TABLEEND = r"""
var rows = s.querySelectorAll('.cmp tbody tr'), dock = document.getElementById('dock');
function at() { return {last: rows[rows.length - 1].getBoundingClientRect().bottom, dock: dock.getBoundingClientRect().top, y: window.pageYOffset}; }
out.tbl = {rows: rows.length, ih: innerHeight, h: document.documentElement.scrollHeight, checked: at()};
window.scrollTo(0, document.documentElement.scrollHeight);
out.tbl.end = at();
"""
ONLY_TABLE = ("new MutationObserver(function () { ['q01', 'q02'].forEach(function (id) { var x = document.querySelector('.scr[data-script=\"' + id + '\"]');"
              " if (x) { x.remove(); } }); }).observe(document, {childList: true, subtree: true});")      # the engine opens on the table

# a wrong tap on the hotspot, then room under the figure so that the feedback lies below the screen while the title and
# the feedback still fit it together; Check; the title against the top bar
PREP = r"""
var why = s.querySelector('.why'), hd = s.querySelector('.q'), bar = document.querySelector('.state'), dock = document.getElementById('dock');
var top = bar.getBoundingClientRect().bottom + 8, bot = Math.min(innerHeight - 8, dock.getBoundingClientRect().top - 8);
var want = bot - top - 5 - 30, m = 0;                      /* 30: the verdict and the feedback's words are not in yet */
function gap() { return why.getBoundingClientRect().bottom - hd.getBoundingClientRect().top; }
while (gap() < want && m < 2000) { m += 4; why.style.marginTop = m + 'px'; }
out.prep = {top: top, bot: bot, hd: hd.getBoundingClientRect().top, why: why.getBoundingClientRect().bottom};
s.querySelectorAll('.hot')[1].click();                                                   /* the pump: wrong */
"""
AFTER = r"""
var s = document.querySelector('.scr[data-script="q01"]'), hd = s.querySelector('.q'), why = s.querySelector('.why');
out.after = {hd: hd.getBoundingClientRect().top, bar: document.querySelector('.state').getBoundingClientRect().bottom,
             why: why.getBoundingClientRect().bottom, ih: innerHeight, bad: why.classList.contains('bad'), y: window.pageYOffset};
"""


def check(name, ok, detail=""):
    (PASS if ok else FAIL).append(name)
    print(("  ok    " if ok else "  FAIL  ") + name + (("  -> " + str(detail)[:600]) if detail and not ok else ""))


def main():
    exe = drawing_check.find_browser()
    if not exe:
        print("  skip  no Chrome or Edge found - nothing was driven")
        return 0
    tmp = tempfile.mkdtemp(prefix="taskscroll_")
    try:
        c, md = tcm.figures_course(tmp, build=BUILD, screens=[tcm.FIGURE_TASKS[0], HOT, CHOICE, TABLE])
        code, out = tcm.run(tcm.COMPILE, c, "--module", "1", "--only", "tasks")
        pages = [os.path.join(md, "tasks", f) for f in os.listdir(os.path.join(md, "tasks")) if f.endswith(".html")]
        check("the page is built", code == 0 and pages, out[-600:])
        for size in ((1280, 800), (1024, 768)):
            r = tte.drive(exe, pages[0], [["q01", [["eval", PREP]], True], ["eval", AFTER]], tmp, size=size)
            a = r.get("after") or {}
            check("%dx%d: after a wrong tap and Check the feedback is on screen and the page did scroll" % size,
                  a.get("bad") and a.get("y", 0) > 0 and a.get("why", 9999) <= a.get("ih", 0), (a, r.get("errors")))
            check("%dx%d: the question's title stays below the top bar" % size, a.get("hd", 0) >= a.get("bar", 1), a)
        for size in ((1024, 768), (1280, 720), (1280, 800), (1920, 1080)):
            r = tte.drive(exe, pages[0], [["q03", [["eval", TABLEPICK], ["dock"], ["eval", TABLEEND]], True]], tmp, size=size, pre=ONLY_TABLE)
            t = r.get("tbl") or {}
            for where in ("checked", "end"):
                p = t.get(where) or {}
                check("%dx%d: a tall table - %s no row is under the bottom bar" % (size + ("after Check" if where == "checked" else "at the end of the page",)),
                      t.get("rows") and p.get("last", 9999) <= p.get("dock", 0) + 0.5, (t, r.get("errors")))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("\n%d passed, %d failed" % (len(PASS), len(FAIL)))
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
