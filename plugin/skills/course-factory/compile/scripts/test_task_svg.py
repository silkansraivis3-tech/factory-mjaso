# -*- coding: utf-8 -*-
"""test_task_svg - an authored .svg as the picture of a task page, pinned without a browser.

    python test_task_svg.py

  * the drawing's own class is joined to taskfig in one class attribute, not a second attribute that the browser drops;
  * an element is found by its id=, never by a data-id= that ends the same way.
"""
from __future__ import annotations

import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

import task_pages as tp  # noqa: E402

FAILS = []


def check(name, ok, detail=""):
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else " - %s" % (detail,)))
    if not ok:
        FAILS.append(name)


# one class attribute
plain = tp.task_svg('<svg viewBox="0 0 10 10"><g/></svg>')
check("a drawing with no class gets taskfig", plain.startswith('<svg class="taskfig" viewBox'), plain)
own = tp.task_svg('<svg class="pump-fig" viewBox="0 0 10 10"><g class="x"/></svg>', "pump")
head = re.match(r"<svg\b[^>]*>", own).group(0)
check("a drawing's own class is joined, in one attribute", head.count("class=") == 1 and "taskfig" in head and "pump-fig" in head, head)
check("the shared figure keeps its data-fig", 'data-fig="pump"' in head, head)
check("only the <svg> tag is touched", '<g class="x"/>' in own, own)

fig = tp.svg_fig('<svg class="pump-fig" viewBox="0 0 10 10"><g id="a"/></svg>', "pump", (0.0, 0.0, 10.0, 10.0), "q01", "pump.svg", [], False)
shown = fig.html(True)
check("svg_fig makes the same one-class tag", shown.count("class=\"") == 1 and "taskfig pump-fig" in shown, shown)

# id= and not data-id=
svg = '<svg viewBox="0 0 10 10"><g data-id="p1"><rect/></g><g id="p1"><circle/></g></svg>'
found = tp.element(svg, "p1")
check("element() finds the id=, not the data-id=", found == "<g id=\"p1\"><circle/></g>", found)
check("element() with only a data-id finds nothing", tp.element('<svg><g data-id="p1"/></svg>', "p1") is None)

print("\n%d failed" % len(FAILS) if FAILS else "\nall passed")
sys.exit(1 if FAILS else 0)
