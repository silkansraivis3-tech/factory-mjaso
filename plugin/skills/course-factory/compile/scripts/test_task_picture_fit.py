# -*- coding: utf-8 -*-
"""test_task_picture_fit - build the plan, rebuild a timeline and put in order, each with a picture: everything to tap is above the Check bar.

    python test_task_picture_fit.py

Gas Basic M04 q14, q23, q44, M08 q03, M12 m06, M13 q02: the picture took the height and the cards or places sat under the
Check bar at 1024 x 768 and 1280 x 800. A 3D scene as the task's picture (a still), at four sizes, one fixture per way of
answering: the lowest card, place or choice is above the bar. Skipped (not failed) when no Chrome or Edge is found.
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
BASE = {"kind": "self-check", "set": "SC1", "feedback": "That is the order.", "visual": "the scene"}
PLAN = dict(BASE, id="q01", mechanic="build_the_plan", question="Build the plan for entering the tank. Not every card belongs.",
            answer="Ventilate the tank until the oxygen reads 20.9 % *\nMeasure the atmosphere at three levels *\nIssue the entry permit signed by the master *\n"
                   "Start loading cargo through the open manifold")
PLAN_HEAVY = dict(BASE, id="q04", mechanic="build_the_plan", question="Build the plan for entering the tank. Not every card belongs.",
                  answer="Ventilate the tank until the oxygen reads 20.9 % at every level *\nMeasure the atmosphere at three levels and record each reading *\n"
                         "Issue the entry permit signed by the master and the responsible officer *\nStart loading cargo through the open manifold before the entry ends\n"
                         "Follow the procedure's steps in the order the shore terminal gives them")
PLAN_SHORT = dict(BASE, id="q05", mechanic="build_the_plan", question="Build the plan. Not every card belongs.",
                  answer="Ventilate *\nMeasure *\nIssue the permit *\nLoad cargo")
PLAN_MANY = dict(BASE, id="q06", mechanic="build_the_plan", question="Put the terminal checks in the order they are made before the transfer starts.",
                 answer="Agree the transfer rate and the stop signals with the terminal and write them down *\nConfirm that the emergency shutdown link between ship and shore works *\n"
                        "Check that the cargo tank pressures and levels are within the limits for the transfer *\nPurge and inert the transfer hose with nitrogen before it is connected *\n"
                        "Connect the liquid hose and the vapour return line and test them for leaks *\nOpen the manifold valves slowly and start the transfer at the slow rate *")
TIMELINE = dict(BASE, id="q02", mechanic="timeline", question="Rebuild the night, then tap where it should have stopped.",
                answer="The compressor tripped at 02:10 and the standby did not start\nTank pressure rose past the alarm set point *\n"
                       "The alarm was silenced and was not reported to the officer\nThe relief valve lifted at 04:30 and vented to the mast\nThe cargo was moved to the other tank after the alarm")
ORDER = dict(BASE, id="q03", mechanic="order", question="Put the bunkering steps in order.",
             answer="Check the hose and the coupling for damage\nConnect the bunker hose to the manifold flange\nStart pumping at the slow initial rate\nIncrease to the full agreed rate\nStop pumping and disconnect the hose")
BUILD = {"module": 1, "screens": {"t01": {"try_tablet": False}, **{q: {"figure": "s01.kit3d.json", "alt": "the scene"} for q in ("q01", "q02", "q03", "q04", "q05", "q06")}}}
REACH = r"""
var s = document.querySelector('.scr[data-script="%s"]'), dock = document.getElementById('dock');
window.scrollTo(0, 0);
var els = s.querySelectorAll('.chip, .zone, .slot, .opt, .rows .row, .cmp .opt'), low = 0, n = 0, small = [];
[].forEach.call(els, function (e) { var r = e.getBoundingClientRect(); if (r.width && r.height) { n++; low = Math.max(low, r.bottom); if (e.matches('.chip') && (r.height < 43.5 || r.width < 43.5)) { small.push(Math.round(r.width) + 'x' + Math.round(r.height)); } } });
var ins = s.querySelector('.instrument');
window.scrollTo(0, 1e5);   /* the picture may be below the first screen: at the end of the page it must stand clear of the bar */
var picLow = ins ? ins.getBoundingClientRect().bottom : 0, picTop = ins ? ins.getBoundingClientRect().top : 0, dtop = dock.getBoundingClientRect().top;
window.scrollTo(0, 0);
out.fit = {n: n, small: small, low: low, picLow: picLow, picTop: picTop, picBar: dtop, top: dock.getBoundingClientRect().top, ih: innerHeight,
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
    tmp = tempfile.mkdtemp(prefix="picfit_")
    try:
        c, md = tcm.figures_course(tmp, build=BUILD, screens=[tcm.FIGURE_TASKS[0], PLAN, TIMELINE, ORDER, PLAN_HEAVY, PLAN_SHORT, PLAN_MANY])
        shutil.copy(os.path.join(kit3d_still.KIT, "examples", "catalogue.kit3d.json"), os.path.join(md, "s01.kit3d.json"))
        code, out = tcm.run(tcm.COMPILE, c, "--module", "1", "--only", "tasks")
        pages = [os.path.join(md, "tasks", f) for f in os.listdir(os.path.join(md, "tasks")) if f.endswith(".html")]
        check("the page is built", code == 0 and pages, out[-600:])
        for q, name in (("q01", "build the plan"), ("q02", "timeline"), ("q03", "order"), ("q04", "build the plan, five long cards"), ("q05", "build the plan, short cards"), ("q06", "build the plan, six long cards")):
            for size in ((1024, 768), (1280, 720), (1280, 800), (1920, 1080)):
                only = ("new MutationObserver(function () { document.querySelectorAll('.scr').forEach(function (x) { if (x.getAttribute('data-script') !== '%s') { x.remove(); } }); })"
                        ".observe(document, {childList: true, subtree: true});" % q)
                r = tte.drive(exe, pages[0], [[q, [["eval", REACH % q]], True]], tmp, size=size, pre=only)
                f = r.get("fit") or {}
                check("%s %dx%d: all %s cards and places above the Check bar, every card at least 44 px (picture %s px)" % (name, size[0], size[1], f.get("n"), f.get("pic")),
                      f.get("n") and f.get("low", 9999) <= f.get("top", 0) + 0.5 and not f.get("small"), (f, r.get("errors")))
                if q == "q06":
                    check("%s %dx%d: scrolled to the end, the whole picture is above the Check bar (foot %s, bar %s)" % (name, size[0], size[1], round(f.get("picLow", 0)), round(f.get("picBar", 0))),
                          f.get("picTop", 0) >= 0 and 0 < f.get("picLow", 9999) <= f.get("picBar", 0) + 0.5, f)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("\n%d passed, %d failed" % (len(PASS), len(FAIL)))
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
