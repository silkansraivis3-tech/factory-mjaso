# -*- coding: utf-8 -*-
"""test_recap_fit - the recap's numbered list always stands above the footer bar (gas basic M01 s15 "spills ol.steps by 6 px").

    python test_recap_fit.py

Draws a recap of 3 to 6 lines with deck_render.py, in the real tokens.css, deck.css and gb_deck.js, in headless Chrome or
Edge at 1024x768, 1280x720, 1280x800 and 1920x1080, and measures where the list ends against the slide's own foot (the
room above the footer bar). The recap's type was a fixed size per line count that the engine's fit loop could not step
down once the body size was at the 22 px floor. Pinned: the list ends above the foot at every size, and the type is not
set below the 22 px floor. Skips, and says so, when no Chrome or Edge is installed.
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

SHORT = [("Permit", "A permit is the written approval you hold before any work."), ("Proving", "Test the detector on a known gas before and after the job."),
         ("Isolate", "Close the valve, lock it and tag it before you open the line."), ("Report", "Tell the officer of the watch at once when a reading is high.")]
LONG = SHORT + [("Ventilate", "Keep the space ventilated for as long as people work inside."), ("Record", "Write every reading and the time into the permit log.")]
ASKS = ["What is a permit and who signs it?", "When is a gas detector proved on site?", "How is a gas line made safe to open?",
        "Who is told when a reading is too high?", "Why is the space kept ventilated at all times?", "Where is every reading written down?"]


def check(name, ok, detail=""):
    (PASS if ok else FAIL).append(name)
    print(("  ok    " if ok else "  FAIL  ") + name + (("  -> " + str(detail)[:600]) if detail and not ok else ""))


def page(n):
    rows = (SHORT if n <= 4 else LONG)[:n]
    lines = [(i + 1, "%s - %s" % r) for i, r in enumerate(rows)]
    c = {"attrs": {"id": "s15", "data-title": "T", "data-cue": "Say: the cue.", "data-kind": "Theory"}, "title": "What to take away",
         "label": "Recap", "place": "M01 - 15 / 20", "n": 15, "kind": "slide", "layout": "recap", "recap": True, "lines": lines,
         "field": "text", "words": sum(dr.wc(x) for _, x in lines), "asks": ASKS[:n]}
    html = dr.render(c)[0]
    css = "".join("<link rel=\"stylesheet\" href=\"%s\">" % (UI / f).as_uri() for f in ("tokens.css", "deck.css"))
    probe = """<script>
window.addEventListener("load", function () {
  var s = document.querySelector(".slide"); s.classList.add("active");
  setTimeout(function () {
    var ol = s.querySelector("ol.steps"), r = ol.getBoundingClientRect(), b = s.getBoundingClientRect();
    var foot = b.bottom - parseFloat(getComputedStyle(s).paddingBottom), li = ol.querySelector("li");
    document.getElementById("out").textContent = JSON.stringify({over: Math.round((r.bottom - foot) * 10) / 10,
      scroll: ol.parentNode.scrollHeight - ol.parentNode.clientHeight, fs: parseFloat(getComputedStyle(li).fontSize),
      slide: s.scrollHeight - s.clientHeight});
  }, 900);
});
</script>"""
    return ("<!DOCTYPE html><html><head><meta charset=\"utf-8\">%s</head><body><main id=\"stage\">%s</main>"
            "<div id=\"chrome\"><button class=\"cbtn\"></button></div><pre id=\"out\"></pre><script src=\"%s\"></script>%s</body></html>"
            % (css, html, ENGINE.as_uri(), probe))


def measure(exe, prof, f, w, h):
    p = browser_slots.run([exe, "--headless=new", "--disable-gpu", "--user-data-dir=" + prof, "--allow-file-access-from-files",
                           "--window-size=%d,%d" % (w, h), "--virtual-time-budget=4000", "--dump-dom", f.as_uri()],
                          capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
    m = re.search(r'<pre id="out">(.*?)</pre>', p.stdout, re.S)
    return json.loads(unescape(m.group(1))) if m and m.group(1).strip() else None


def main():
    exe = browser()
    if not exe:
        print("  skip  no Chrome or Edge found - the recap was not measured")
        return 0
    tmp = Path(tempfile.mkdtemp(prefix="recap_fit_"))
    try:
        for n in (3, 4, 5, 6):
            f = tmp / ("recap%d.html" % n)
            f.write_text(page(n), encoding="utf-8")
            for w, h in SIZES:
                r = measure(exe, str(tmp / "prof"), f, w, h)
                ok = bool(r) and r["over"] <= 1 and r["scroll"] <= 1 and r["slide"] <= 0 and r["fs"] >= 22
                check("a recap of %d lines stands above the footer bar at %dx%d" % (n, w, h), ok, r)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("\n%d passed, %d failed" % (len(PASS), len(FAIL)))
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
