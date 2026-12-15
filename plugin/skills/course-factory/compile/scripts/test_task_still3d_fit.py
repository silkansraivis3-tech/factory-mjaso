# -*- coding: utf-8 -*-
"""test_task_still3d_fit - a task screen with the still of a 3D scene keeps its choices above the Check bar.

    python test_task_still3d_fit.py

Gas Basic M15 m02 (choose the answer, then the reason, with the scene of the carrier at the jetty): at 1024 x 768 the
options sat under the Check bar. Skipped (not failed) when no Chrome or Edge is found.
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
JUSTIFY = {"id": "q01", "kind": "self-check", "set": "SC1", "mechanic": "choose_and_justify",
           "question": "A yard draws a new gas tanker with the foam system of a terminal's bunded storage area repeated on its open cargo deck. Pick the answer, then pick the reason.",
           "options": ["Leave the foam system out of the plan for liquefied gas fires on the ship",
                       "Keep the foam system but fit a smaller one, covering the manifold area only",
                       "Keep the foam system and add a second one at the stern for backup cover"],
           "correct": "A", "wrong": {"B": {"why": "w", "feedback": "No."}, "C": {"why": "w", "feedback": "No."}},
           "answer": "*Foam is only appropriate in bounded areas, and so is found at terminals, not on gas tankers\nFoam on a liquefied gas fire cools the liquid so it stops vaporizing\nFoam covers an open deck fire as well as it covers a bounded area\nFoam on a liquefied gas fire is held back only by the ship's water spray system",
           "feedback": "Foam needs a substantial depth, which only a bounded area allows.", "brief": "Think about where foam can be held."}
BUILD = {"module": 1, "screens": {"t01": {"try_tablet": False}, "q01": {"figure": "s01.kit3d.json", "visual_kind": "model_3d",
                                                                                       "why_text": "A gas carrier at a jetty"}}}
REACH = r"""
var s = document.querySelector('.scr[data-script="q01"]'), dock = document.getElementById('dock');
var all = s.querySelectorAll('.opt'), last = all[all.length - 1];
window.scrollTo(0, 0);
out.fit = {n: all.length, top: dock.getBoundingClientRect().top, ih: innerHeight,
           bottoms: [].map.call(all, function (o) { return o.getBoundingClientRect().bottom; }),
           pic: (s.querySelector('.instrument') || {getBoundingClientRect: function () { return {}; }}).getBoundingClientRect().height};
"""


def check(name, ok, detail=""):
    (PASS if ok else FAIL).append(name)
    print(("  ok    " if ok else "  FAIL  ") + name + (("  -> " + str(detail)[:600]) if detail and not ok else ""))


def main():
    exe = drawing_check.find_browser()
    if not exe:
        print("  skip  no Chrome or Edge found - nothing was driven")
        return 0
    tmp = tempfile.mkdtemp(prefix="still3dfit_")
    try:
        c, md = tcm.figures_course(tmp, build=BUILD, screens=[tcm.FIGURE_TASKS[0], JUSTIFY])
        shutil.copy(os.path.join(kit3d_still.KIT, "examples", "catalogue.kit3d.json"), os.path.join(md, "s01.kit3d.json"))
        code, out = tcm.run(tcm.COMPILE, c, "--module", "1", "--only", "tasks")
        pages = [os.path.join(md, "tasks", f) for f in os.listdir(os.path.join(md, "tasks")) if f.endswith(".html")]
        check("the page is built", code == 0 and pages, out[-600:])
        for size in ((1024, 768), (1280, 800), (1920, 1080)):
            r = tte.drive(exe, pages[0], [["q01", [["eval", REACH]], True]], tmp, size=size)
            f = r.get("fit") or {}
            check("%dx%d: every choice is above the Check bar (picture %s px high)" % (size + (f.get("pic"),)),
                  f.get("n") and max(f.get("bottoms") or [9999]) <= f.get("top", 0) + 0.5, (f, r.get("errors")))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("\n%d passed, %d failed" % (len(PASS), len(FAIL)))
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
