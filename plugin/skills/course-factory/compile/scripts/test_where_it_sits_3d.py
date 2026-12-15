# -*- coding: utf-8 -*-
"""test_where_it_sits_3d - 'tap where it sits' on a 3D-kit scene: a still with no labels and a tap area for each part.

    python test_where_it_sits_3d.py

The still is drawn by the kit, each pickable part's tap area is the kit's own projection of the part on that still, the
part the question names is the right tap. Skipped (not failed) when no Chrome or Edge is found.
"""
from __future__ import annotations

import json
import os
import re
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
WHERE = {"id": "q01", "kind": "self-check", "set": "SC1", "mechanic": "where_it_sits", "question": "Tap where the spherical tank sits.",
         "answer": "tank_sphere", "feedback": "It is the sphere.", "visual": "a scene"}
BUILD = {"module": 1, "screens": {"t01": {"try_tablet": False}, "q01": {"figure": "s01.kit3d.json", "alt": "a scene"}}}


def check(name, ok, detail=""):
    (PASS if ok else FAIL).append(name)
    print(("  ok    " if ok else "  FAIL  ") + name + (("  -> " + str(detail)[:600]) if detail and not ok else ""))


def main():
    exe = drawing_check.find_browser()
    if not exe:
        print("  skip  no Chrome or Edge found - nothing was driven")
        return 0
    tmp = tempfile.mkdtemp(prefix="where3d_")
    try:
        c, md = tcm.figures_course(tmp, build=BUILD, screens=[tcm.FIGURE_TASKS[0], WHERE])
        shutil.copy(os.path.join(kit3d_still.KIT, "examples", "catalogue.kit3d.json"), os.path.join(md, "s01.kit3d.json"))
        code, out = tcm.run(tcm.COMPILE, c, "--module", "1", "--only", "tasks")
        pages = [os.path.join(md, "tasks", f) for f in os.listdir(os.path.join(md, "tasks")) if f.endswith(".html")]
        check("a 3D scene is accepted as the picture of 'tap where it sits'", code == 0 and pages and "refused" not in out, out[-600:])
        html = open(pages[0], encoding="utf-8").read() if pages else ""
        sec = re.search(r'<section[^>]*data-script="q01".*?</section>', html, re.S)
        sec = sec.group(0) if sec else ""
        hots = re.findall(r'<button[^>]*class="hot"', sec)
        check("the picture is a PNG still and every part is a tap area", ".png" in sec and "kit3d" not in sec and len(hots) >= 5, (len(hots), sec[:300]))
        check("the still names no part (no label on it)", "k3-pill" not in sec and "k3-labels" not in sec)
        sidecar = [f for f in os.listdir(os.path.join(md, "assets", "img", "_still3d")) if f.endswith(".json")]
        boxes = kit3d_still.still_boxes(md, "assets/img/_still3d/" + sidecar[0].replace(".json", ".png")) if sidecar else {}
        check("tap areas lie inside the still", boxes and all(0 <= b[0] and 0 <= b[1] and b[0] + b[2] <= 100.01 and b[1] + b[3] <= 100.01 for b in boxes.values()), boxes)
        r = tte.drive(exe, pages[0], [["q01", [["eval", "var h = s.querySelectorAll('.hot'); var r = [].filter.call(h, function (x) { return x.getAttribute('data-key') && /tank_sphere/.test(x.textContent); })[0]; r.click();"]], True]], tmp, size=(1280, 800))
        check("the page runs and a tap on the named part is taken", not r.get("errors") and "q01" in str(r.get("steps")), r)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("\n%d passed, %d failed" % (len(PASS), len(FAIL)))
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
