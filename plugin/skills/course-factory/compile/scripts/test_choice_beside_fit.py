# -*- coding: utf-8 -*-
"""test_choice_beside_fit - a single choice with a picture beside four long options ends above the Check bar at 1024 x 768.

    python test_choice_beside_fit.py

A page with the task stylesheet, one single-choice screen (a 16:9 picture, four 120-character options) and the dock is
measured in headless Chrome: the last option's foot must be above the dock's top. Skipped (not failed) with no Chrome.
"""
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import drawing_check  # noqa: E402

CSS = os.path.normpath(os.path.join(HERE, "..", "..", "..", "course-task-ux", "assets", "gb_task.css"))
OPT = "Both the regulations and the weather are taken into account for this mixture, as for any cargo vapour, in port and at sea %d"
PAGE = """<!doctype html><html><head><meta charset="utf-8"><link rel="stylesheet" href="file:///%s"></head><body>
<header class="state"><div class="bar"><i></i></div></header><main class="wrap">
<section class="scr th-w on" data-mech="single_choice" data-pic="beside"><h1 class="q"><span class="stem">A tank has to be vented before
arrival. The vapour is a mixture of cargo vapour and inert gas. Which view is right?</span></h1><p class="opts-say">Tap the one answer.</p>
<div class="instrument"><div class="ga" style="--ar:1.778"><img class="taskfig" alt="" src="data:image/svg+xml,%%3Csvg xmlns='http://www.w3.org/2000/svg' width='160' height='90'/%%3E"></div></div>
<div class="opts">%s</div></section></main><div class="dock" id="dock"></div>
<script>window.addEventListener('load',function(){setTimeout(function(){var o=document.querySelectorAll('.opt');
document.title='R '+Math.round(o[o.length-1].getBoundingClientRect().bottom)+' '+Math.round(document.getElementById('dock').getBoundingClientRect().top);},500);});</script>
</body></html>"""


def main():
    exe = drawing_check.find_browser()
    if not exe:
        print("  skip  no Chrome or Edge found")
        return 0
    opts = "".join('<button type="button" class="opt">%s</button>' % (OPT % i) for i in range(4))
    tmp = tempfile.mkdtemp(prefix="cbf-")
    page = os.path.join(tmp, "p.html")
    with open(page, "w", encoding="utf-8") as fh:
        fh.write(PAGE % (CSS.replace("\\", "/"), opts))
    out = subprocess.run([exe, "--headless=new", "--disable-gpu", "--window-size=1024,863", "--virtual-time-budget=5000", "--dump-dom",
                          "file:///" + page.replace("\\", "/")], capture_output=True, text=True, encoding="utf-8").stdout
    m = out.split("<title>R ")
    foot, top = (int(x) for x in m[1].split("</title>")[0].split()) if len(m) > 1 else (9999, 0)
    ok = foot <= top
    print(("  ok    " if ok else "  FAIL  ") + "the last option ends at %d px, the Check bar starts at %d px" % (foot, top))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
