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

# "panel": "light" on an authored drawing in a template of its own (worked-example)
import compile_module as cm  # noqa: E402

WSLIDE = {"id": "s1", "title": "T", "text": "Step one\nStep two", "active": "worked-example", "ask": "Why?", "reveal": "Because"}


def worked(b):
    return cm.shaped_html({"screens": [WSLIDE]}, WSLIDE, b, "worked-example", "figure", '<svg viewBox="0 0 1 1"></svg>',
                          ["Step one", "Step two"], {}, "M01", 1, 3, ".", None, [], "s1", "svg") or ""


check("a worked example's .svg gets the light panel", 'lt-light' in worked({"panel": "light"}))
check("... and the Navy panel when the build sheet does not ask", 'lt-light' not in worked({}))

# a labelled drawing of our own gets at least half the slide when the build sheet gives no "split"
LABELLED = '<svg viewBox="0 0 1 1">' + "<text>a</text>" * 5 + "</svg>"
COLS = '<div class="slide-body lt-split" style="--cols:%s"><div class="copy">w</div><div class="lt-scol">%s</div></div>'
check("a labelled drawing: the text column is cut from 60 to 50 %",
      'cols:50fr 50fr' in cm.split_cols(COLS % ("60fr 40fr", LABELLED), {}))
check("a drawing with few words, a kit figure and a text share under 50 % keep their columns",
      'cols:60fr 40fr' in cm.split_cols(COLS % ("60fr 40fr", '<svg viewBox="0 0 1 1"><text>a</text></svg>'), {})
      and 'cols:60fr 40fr' in cm.split_cols(COLS % ("60fr 40fr", LABELLED.replace("<svg ", "<svg data-kit=\"#k\" ")), {})
      and 'cols:40fr 60fr' in cm.split_cols(COLS % ("40fr 60fr", LABELLED), {}))
check("the build sheet's split still wins", 'cols:30fr 70fr' in cm.split_cols(COLS % ("60fr 40fr", LABELLED), {"split": 0.3}))

print("\n%d failed" % len(FAILS) if FAILS else "\nall passed")
sys.exit(1 if FAILS else 0)
