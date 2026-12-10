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

# "unlabel" on an authored drawing
DRAW = ('<svg viewBox="0 0 10 10"><g id="p1" data-k="p1"><rect/><text>Pump</text></g>'
        '<g id="p2"><rect/><text>Valve</text></g><text data-label="p2">Relief</text><text>Title</text></svg>')
probs = []
one = tp.svg_unlabel(DRAW, {"unlabel": ["p1"]}, probs, "q01", "d.svg")
check("a list takes the words off the named part only", "Pump" not in one and "Valve" in one and "Title" in one and not probs, (one, probs))
two = tp.svg_unlabel(DRAW, {"unlabel": ["p2"]}, probs, "q01", "d.svg")
check("a text marked data-label for the part goes too", "Valve" not in two and "Relief" not in two and "Pump" in two, two)
check("\"all\" takes every text off", "<text" not in tp.svg_unlabel(DRAW, {"unlabel": "all"}, probs, "q01", "d.svg"))
ans = tp.svg_unlabel(DRAW, {"unlabel": "answers", "areas": {"Pump": "p1"}}, probs, "q01", "d.svg")
check("\"answers\" takes the words off the parts the areas name", "Pump" not in ans and "Valve" in ans, ans)
check("no unlabel: the drawing is as it was", tp.svg_unlabel(DRAW, {}, probs, "q01", "d.svg") == DRAW)
warn = []
tp.svg_unlabel(DRAW, {"unlabel": ["nope"]}, warn, "q01", "d.svg")
check("an unlabel that takes nothing off says so", len(warn) == 1 and "takes no words off" in warn[0], warn)

# the box behind a removed word goes with it - no bare rect left where a label was
TAG = ('<svg viewBox="0 0 10 10"><g id="p1" class="pt"><rect class="hit" x="1" y="1" width="3" height="3"/>'
       '<rect class="tagr" x="1" y="1" width="4" height="4"/><text class="tagn">1</text></g>'
       '<rect data-label="p2" x="5" y="5" width="2" height="2"/><text data-label="p2">Relief</text></svg>')
bare = tp.svg_unlabel(TAG, {"unlabel": ["p1", "p2"]}, [], "q01", "d.svg")
check("unlabel takes the tag box off with its number, and keeps the part's own shapes",
      "tagr" not in bare and "<text" not in bare and 'class="hit"' in bare and "data-label" not in bare, bare)
check("\"all\" takes the tag boxes off too", "tagr" not in tp.svg_unlabel(TAG, {"unlabel": "all"}, [], "q01", "d.svg"))

# a 2D figure (.n2d.json) with a question: shown at its last step beside it; never tapped on (no "no viewBox")
import json  # noqa: E402
import tempfile  # noqa: E402
tmp = tempfile.mkdtemp(prefix="n2dtask_")
spec = {"form": "path", "say": "A reading travels to shore.", "things": [{"id": "s", "is": "sensor", "name": "Sensor"},
        {"id": "o", "is": "office", "name": "Office ashore"}], "links": ["s>o"], "steps": [{"line": 1, "go": "s>o"}]}
with open(os.path.join(tmp, "path.n2d.json"), "w", encoding="utf-8") as fh:
    json.dump(spec, fh)
pr = []
q = {"id": "t01", "mechanic": "read_instrument"}
shown = tp.figure_for(q, {"figure": "path.n2d.json"}, tmp, tmp, pr, "q01", show_only=True)
page = shown.html(False, "t01") if shown else ""
check("a 2D figure shown with a question is drawn by n2d.js, still, at its last step", shown is not None and shown.kind == "n2d" and not pr
      and 'data-n2d="#n2-t01"' in page and "data-n2d-end" in page and '"form":"path"' in page, (pr, page[:200]))
pr = []
tapped = tp.figure_for({"id": "t02", "mechanic": "hotspot"}, {"figure": "path.n2d.json"}, tmp, tmp, pr, "q02")
check("... but on a tap-the-place question it is refused in plain words, not as 'no viewBox'",
      tapped is None and len(pr) == 1 and "no viewBox" not in pr[0] and "has none to tap" in pr[0], pr)

print("\n%d failed" % len(FAILS) if FAILS else "\nall passed")
sys.exit(1 if FAILS else 0)
