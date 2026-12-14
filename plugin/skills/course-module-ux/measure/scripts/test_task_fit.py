# -*- coding: utf-8 -*-
"""test_task_fit - a task slide's words column never scrolls (gas basic M04 t12 scrolled 24 px at 1024x768).

    python test_task_fit.py

Draws a task slide (the big code, the title, the meta row, two lead lines and four numbered steps beside the tablet) with
deck_render.py, in the real tokens.css, deck.css and gb_deck.js, in headless Chrome or Edge at 1024x768, 1280x720,
1280x800 and 1920x1080, and measures the words column and the slide against their own boxes. The code, a decoration,
was set as large as a wide screen allows and, on a squarer screen, took the room the steps need. Pinned: nothing scrolls
at any size. Skips, and says so, when no Chrome or Edge is installed.
"""
from __future__ import annotations

import json
import re
import shutil
import sys
import tempfile
from html import unescape
from pathlib import Path

HERE = Path(__file__).resolve().parent
SKILLS = HERE.parents[2]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(SKILLS / "course-factory" / "compile" / "scripts"))
from test_audit_drawing import browser, browser_slots  # noqa: E402
import deck_render as dr  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
PASS, FAIL = [], []
UI = SKILLS / "course-module-ui" / "templates"
ENGINE = SKILLS / "course-module-ux" / "assets" / "gb_deck.js"
SIZES = ((1024, 768), (1280, 720), (1280, 800), (1920, 1080))

LEAD = ["Four tasks: a gauge to tap, a plant description to correct, a sorting of vapour pressure methods, a space classification to check.",
        "Work alone on your tablet."]
BEFORE = ["Tap the reading that follows the temperature", "Find the errors in a plant description",
          "Sort the four ways of controlling pressure", "Check a space classification sheet"]


def check(name, ok, detail=""):
    (PASS if ok else FAIL).append(name)
    print(("  ok    " if ok else "  FAIL  ") + name + (("  -> " + str(detail)[:600]) if detail and not ok else ""))


def page():
    lines = list(enumerate(LEAD, 1))
    task = {"code": "SC12", "code_shown": True, "meta": [("time", "5 min"), "Questions: 4", ("group", "On your own")],
            "before": BEFORE, "pic": '<img src="x.png" alt="">', "tablet": True}
    c = {"attrs": {"id": "t12", "data-title": "T", "data-cue": "Say: the cue.", "data-kind": "Task"},
         "title": "Self-check 12 - vapour pressure, reliquefaction, compressors", "label": "Task", "place": "M04 - SC12", "n": 12,
         "kind": "task-slide", "layout": "task", "lines": lines_of(lines), "field": "text", "words": 40, "task": task,
         "dark": True, "side": "left", "share": "half"}
    html = dr.render(c)[0]
    css = "".join("<link rel=\"stylesheet\" href=\"%s\">" % (UI / f).as_uri() for f in ("tokens.css", "deck.css"))
    probe = """<script>
window.addEventListener("load", function () {
  var s = document.querySelector(".slide"); s.classList.add("active");
  setTimeout(function () {
    var w = s.querySelector(".words"), ol = s.querySelector("ol.steps"), r = ol.getBoundingClientRect(), b = s.getBoundingClientRect();
    var ink = function (el) { var g = document.createRange(); g.selectNodeContents(el); return g.getBoundingClientRect(); };
    var code = s.querySelector(".code"), h2 = s.querySelector("h2");
    var gap = code && h2 ? Math.round((ink(h2).top - ink(code).bottom) * 10) / 10 : 99;
    document.getElementById("out").textContent = JSON.stringify({words: w.scrollHeight - w.clientHeight, gap: gap,
      slide: s.scrollHeight - s.clientHeight, over: Math.round((r.bottom - b.bottom) * 10) / 10,
      fs: parseFloat(getComputedStyle(ol.querySelector("li")).fontSize)});
  }, 900);
});
</script>"""
    return ("<!DOCTYPE html><html><head><meta charset=\"utf-8\">%s</head><body><main id=\"stage\">%s</main>"
            "<div id=\"chrome\"><button class=\"cbtn\"></button></div><pre id=\"out\"></pre><script src=\"%s\"></script>%s</body></html>"
            % (css, html, ENGINE.as_uri(), probe))


def lines_of(x):
    return x


def measure(exe, prof, f, w, h):
    p = browser_slots.run([exe, "--headless=new", "--disable-gpu", "--user-data-dir=" + prof, "--allow-file-access-from-files",
                           "--window-size=%d,%d" % (w, h), "--virtual-time-budget=4000", "--dump-dom", f.as_uri()],
                          capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
    m = re.search(r'<pre id="out">(.*?)</pre>', p.stdout, re.S)
    return json.loads(unescape(m.group(1))) if m and m.group(1).strip() else None


def main():
    exe = browser()
    if not exe:
        print("  skip  no Chrome or Edge found - the task slide was not measured")
        return 0
    tmp = Path(tempfile.mkdtemp(prefix="task_fit_"))
    try:
        f = tmp / "task.html"
        f.write_text(page(), encoding="utf-8")
        for w, h in SIZES:
            r = measure(exe, str(tmp / "prof"), f, w, h)
            ok = bool(r) and r["words"] <= 1 and r["slide"] <= 0 and r["over"] <= 1
            check("a task slide's words do not scroll at %dx%d" % (w, h), ok, r)
            check("... and the code's text stays clear of the title at %dx%d" % (w, h), bool(r) and r.get("gap", -9) > -2, r)      # the collide audit's own tolerance
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("\n%d passed, %d failed" % (len(PASS), len(FAIL)))
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
