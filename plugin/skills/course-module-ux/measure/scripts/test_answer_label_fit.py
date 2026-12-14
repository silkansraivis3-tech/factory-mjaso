# -*- coding: utf-8 -*-
"""test_answer_label_fit - a label of the answer block never prints over its text (gas basic M02 s07: "ACETALDEHYDE" ran
into "tank inerted, oxygen 0.2 % or less").

    python test_answer_label_fit.py

Draws an answer block (.answer .rv with a .rl label and a .rt text) in the real tokens.css and deck.css, in headless
Chrome or Edge at 1024x768, 1280x720, 1280x800 and 1920x1080, with a short and a long label, and measures where the label's
ink ends against where its text starts. The label column was a fixed 5.6em, so a long label ran past it. Pinned: the label
ends before the text at every size. Skips, and says so, when no Chrome or Edge is installed.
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
from test_audit_drawing import browser, browser_slots  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
PASS, FAIL = [], []
UI = SKILLS / "course-module-ui" / "templates"
SIZES = ((1024, 768), (1280, 720), (1280, 800), (1920, 1080))
ROWS = (("Borderland", "between liquefied gas and chemicals"), ("Examples", "acetaldehyde, propylene oxide"),
        ("Acetaldehyde", "tank inerted, oxygen 0.2 % or less"), ("Propylene oxide", "specially certified ships only"))


def check(name, ok, detail=""):
    (PASS if ok else FAIL).append(name)
    print(("  ok    " if ok else "  FAIL  ") + name + (("  -> " + str(detail)[:600]) if detail and not ok else ""))


def page():
    rows = "".join('<p class="rvs"><span class="rv"><b class="rl">%s</b><span class="sep">: </span><span class="rt">%s</span></span></p>' % r
                   for r in ROWS)
    css = "".join('<link rel="stylesheet" href="%s">' % (UI / f).as_uri() for f in ("tokens.css", "deck.css"))
    probe = """<script>
window.addEventListener("load", function () {
  setTimeout(function () {
    var out = [];
    document.querySelectorAll(".rv").forEach(function (rv) {
      var l = rv.querySelector(".rl"), t = rv.querySelector(".rt"), lr = document.createRange();
      lr.selectNodeContents(l);
      var ink = lr.getBoundingClientRect(), tr = t.getBoundingClientRect();
      out.push({label: l.textContent, gap: Math.round((tr.left - ink.right) * 10) / 10});
    });
    document.getElementById("out").textContent = JSON.stringify(out);
  }, 600);
});
</script>"""
    return ('<!DOCTYPE html><html><head><meta charset="utf-8">%s</head><body><section class="slide L-case active" style="position:static">'
            '<div class="words" style="width:34vw"><div class="answer reveal on">%s</div></div></section><pre id="out"></pre>%s</body></html>'
            % (css, rows, probe))


def measure(exe, prof, f, w, h):
    p = browser_slots.run([exe, "--headless=new", "--disable-gpu", "--user-data-dir=" + prof, "--allow-file-access-from-files",
                           "--window-size=%d,%d" % (w, h), "--virtual-time-budget=4000", "--dump-dom", f.as_uri()],
                          capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
    m = re.search(r'<pre id="out">(.*?)</pre>', p.stdout, re.S)
    return json.loads(unescape(m.group(1))) if m and m.group(1).strip() else None


def main():
    exe = browser()
    if not exe:
        print("  skip  no Chrome or Edge found - the answer labels were not measured")
        return 0
    tmp = Path(tempfile.mkdtemp(prefix="answer_label_"))
    try:
        f = tmp / "answer.html"
        f.write_text(page(), encoding="utf-8")
        for w, h in SIZES:
            r = measure(exe, str(tmp / "prof"), f, w, h)
            ok = bool(r) and len(r) == len(ROWS) and all(x["gap"] > 0 for x in r)
            check("every answer label ends before its text at %dx%d" % (w, h), ok, r)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("\n%d passed, %d failed" % (len(PASS), len(FAIL)))
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
