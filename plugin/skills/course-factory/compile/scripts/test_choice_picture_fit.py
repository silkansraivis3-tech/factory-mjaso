# -*- coding: utf-8 -*-
"""test_choice_picture_fit - a single choice with a picture and long options: every option is above the Check bar, at least 44 px high.

    python test_choice_picture_fit.py

Gas Basic M19 sc1 q02 (a 3D still, four long options): the last option ended 8 px under the Check bar at 1024 x 768. A
compiled task page, the still of a 3D scene as the picture, at four sizes: the lowest option's foot is above the bar and no
option is under 44 px. Skipped (not failed) when no Chrome or Edge is found.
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
import kit3d_still  # noqa: E402
import test_compile_module as tcm  # noqa: E402
sys.path.insert(0, os.path.join(tcm.SKILLS, "course-task-ux", "scripts"))
import task_driver as tte  # noqa: E402

PASS, FAIL = [], []
LONG = ["Raise the alarm at once and pass on what you have seen to the officer of the watch and the cargo control room",
        "Report it at the end of the watch and write the reading in the log book with the time it was taken",
        "Ask the nearest person on deck to check the reading first and only then decide whether to report it",
        "Wait for the next gas reading before doing anything, because a single reading may be a false alarm"]
CHOICE = {"id": "q01", "kind": "self-check", "set": "SC1", "mechanic": "single_choice", "visual": "the scene",
          "question": "The fixed gas detector on the cargo deck shows a rising reading and the alarm has not yet sounded. What do you do first?",
          "options": LONG, "correct": "A", "feedback": "Raise the alarm."}
JUSTIFY = dict(CHOICE, id="q02", mechanic="choose_and_justify", question="A yard draws a new gas tanker with the foam system of a terminal repeated on its open cargo deck. Pick the answer, then pick the reason.",
               answer="*Foam is only appropriate in bounded areas, and so is found at terminals, not on gas tankers\nFoam on a liquefied gas fire cools the liquid so it stops vaporizing and the fire goes out\n"
                      "Foam covers an open deck fire as well as it covers a bounded area of the terminal\nFoam on a liquefied gas fire is held back only by the ship's water spray system",
               wrong={"B": {"why": "w", "feedback": "No."}, "C": {"why": "w", "feedback": "No."}, "D": {"why": "w", "feedback": "No."}})
BUILD = {"module": 1, "screens": {"t01": {"try_tablet": False}, **{q: {"figure": "s01.kit3d.json", "alt": "the scene", "why_text": "the scene"} for q in ("q01", "q02")}}}
REACH = r"""
var s = document.querySelector('.scr[data-script="q01"]'), dock = document.getElementById('dock');
window.scrollTo(0, 0);
var all = s.querySelectorAll('.opt'), low = 0, small = [];
[].forEach.call(all, function (o) { var r = o.getBoundingClientRect(); low = Math.max(low, r.bottom); if (r.height < 43.5) { small.push(Math.round(r.height)); } });
out.fit = {n: all.length, low: low, small: small, top: dock.getBoundingClientRect().top,
           pic: Math.round((s.querySelector('.instrument') || {getBoundingClientRect: function () { return {}; }}).getBoundingClientRect().height || 0)};
"""


def check(name, ok, detail=""):
    (PASS if ok else FAIL).append(name)
    print(("  ok    " if ok else "  FAIL  ") + name + (("  -> " + str(detail)[:500]) if detail and not ok else ""))


def main():
    exe = drawing_check.find_browser()
    if not exe:
        print("  skip  no Chrome or Edge found - nothing was driven")
        return 0
    tmp = tempfile.mkdtemp(prefix="chpicfit_")
    try:
        c, md = tcm.figures_course(tmp, build=BUILD, screens=[tcm.FIGURE_TASKS[0], CHOICE, JUSTIFY])
        shutil.copy(os.path.join(kit3d_still.KIT, "examples", "catalogue.kit3d.json"), os.path.join(md, "s01.kit3d.json"))
        code, out = tcm.run(tcm.COMPILE, c, "--module", "1", "--only", "tasks")
        pages = [os.path.join(md, "tasks", f) for f in os.listdir(os.path.join(md, "tasks")) if f.endswith(".html")]
        check("the page is built", code == 0 and pages, out[-600:])
        only = ("new MutationObserver(function () { document.querySelectorAll('.scr').forEach(function (x) { if (x.getAttribute('data-script') !== 'q01') { x.remove(); } }); })"
                ".observe(document, {childList: true, subtree: true});")
        for q, name in (("q01", "single choice"), ("q02", "choose the answer and the reason")):
          for size in ((1024, 768), (1280, 720), (1280, 800), (1920, 1080)):
            only = only.replace("'q01'", "'%s'" % q).replace("'q02'", "'%s'" % q)
            r = tte.drive(exe, pages[0], [[q, [["eval", REACH.replace('q01', q)]], True]], tmp, size=size, pre=only)
            f = r.get("fit") or {}
            check(name + " %dx%d: all %s options above the Check bar (foot %s, bar %s, picture %s px) and none under 44 px" % (size + (f.get("n"), round(f.get("low", 0)), round(f.get("top", 0)), f.get("pic"))),
                  f.get("n") and f.get("low", 9999) <= f.get("top", 0) + 0.5 and not f.get("small"), (f, r.get("errors")))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("\n%d passed, %d failed" % (len(PASS), len(FAIL)))
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
