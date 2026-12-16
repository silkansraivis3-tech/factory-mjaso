# -*- coding: utf-8 -*-
"""test_recap_fill - the recap layout spreads its rows over the screen height.

    python test_recap_fill.py

Gas Basic M10 s16 "What to take away" (six summary lines each under an "asks" question): at 1920 x 1080 the rows sat in the
top of the screen and audit_compose.js failed it: the bottom half held under 8 % of the content. Recap slides of 3, 4 and
6 rows drawn by deck_render on the real tokens.css and deck.css at 1280 x 720, 1024 x 768, 1280 x 800 and 1920 x 1080: the
compose audit finds no dead half, no row runs past the screen, and the rows are not cut off. Skipped (not failed) when no
Chrome or Edge is found.
"""
from __future__ import annotations

import html
import json
import os
import re
import sys
import tempfile
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import deck_render as dr  # noqa: E402
import drawing_check  # noqa: E402
import test_compile_module as tcm  # noqa: E402

SKILLS = tcm.SKILLS
UI = Path(os.path.join(SKILLS, "course-module-ui", "templates")).as_uri()
COMPOSE = os.path.join(SKILLS, "course-module-ux", "measure", "scripts", "audit_compose.js")
PASS, FAIL = [], []
SIZES = (("1280,720", "1280x720"), ("1024,768", "1024x768"), ("1280,800", "1280x800"), ("1920,1080", "1920x1080"))
LINES = ["Enclosed spaces - authority and permit", "Tank entry - three readings", "Gas-free - regular measurements",
         "Hot work - last choice, permit", "Arc welding - earth by the work", "Checklist - used, not only signed"]
ASKS = ["Who lets you open or enter an enclosed space?", "Which three readings must a cargo tank meet?", "What keeps a space proven gas-free?",
        "When is hot work outside the machinery spaces allowed?", "Where is the earth for arc welding?", "What makes a checklist worth anything?"]


def check(name, ok, detail=""):
    (PASS if ok else FAIL).append(name)
    print(("  ok    " if ok else "  FAIL  ") + name + (("  -> " + str(detail)[:500]) if detail and not ok else ""))


def slide(sid, n, words):
    c = {"attrs": {"id": sid, "data-title": "T", "data-cue": "Say: the cue.", "data-kind": "Theory"}, "title": "What to take away",
         "label": "Theory", "place": "M10 · 16 / 20", "n": 16, "kind": "slide", "layout": "recap", "recap": True, "tone": "dark",
         "lines": list(enumerate(LINES[:n], 1)), "field": "text", "words": words, "asks": ASKS[:n]}
    return dr.render(c)[0]


PROBE = r"""
<script>
window.addEventListener('load', function () { setTimeout(function () {
  var o = {};
  [].forEach.call(document.querySelectorAll('section.slide'), function (s) {
    s.classList.add('active'); s.style.display = 'grid';
    var m = AuditCompose.measure(s), r = s.querySelector('.steps').getBoundingClientRect(), sr = s.getBoundingClientRect();
    var lis = [].slice.call(s.querySelectorAll('.steps>li')), last = lis[lis.length - 1].getBoundingClientRect();
    o[s.id] = {bottom: +m.halves.bottom.toFixed(3), top: +m.halves.top.toFixed(3), runs: Math.round(last.bottom - sr.bottom),
               clipped: s.scrollHeight > s.clientHeight + 1, rows: lis.length};
    s.style.display = 'none'; s.classList.remove('active');
  });
  var p = document.createElement('pre'); p.id = 'out'; p.textContent = JSON.stringify(o); document.body.appendChild(p);
}, 300); });
</script>"""


def main():
    exe = drawing_check.find_browser()
    if not exe:
        print("  skip  no Chrome or Edge found - nothing was driven")
        return 0
    tmp = tempfile.mkdtemp(prefix="recap_")
    # the words counted are the whole script's (75 on M10 s16), so the slide is "dense"; the plain ones are the same rows undense
    body = "".join(slide("r%d" % n, n, 20) + slide("d%d" % n, n, 75) for n in (3, 4, 5, 6))
    page = os.path.join(tmp, "p.html")
    with open(page, "w", encoding="utf-8") as fh:
        fh.write('<!DOCTYPE html><html><head><meta charset="utf-8"><link rel="stylesheet" href="%s/tokens.css"><link rel="stylesheet" href="%s/deck.css"></head>'
                 '<body><div id="stage">%s</div><script>%s</script>%s</body></html>' % (UI, UI, body, open(COMPOSE, encoding="utf-8").read(), PROBE))
    import browser_slots  # noqa: E402
    for size, label in SIZES:
        p = browser_slots.run([exe, "--headless=new", "--disable-gpu", "--user-data-dir=" + os.path.join(tmp, "prof" + size[:4]), "--allow-file-access-from-files",
                               "--hide-scrollbars", "--window-size=" + size, "--virtual-time-budget=6000", "--dump-dom", Path(page).as_uri()],
                              capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
        m = re.search(r'<pre id="out">(.*?)</pre>', p.stdout, re.S)
        o = json.loads(html.unescape(m.group(1))) if m else {}
        check("%s: eight recap slides measured" % label, len(o) == 8, o)
        check("%s: the bottom half of a recap holds 8 %% or more of its content (3 to 6 rows)" % label,
              all(v["bottom"] >= 0.08 for v in o.values()), {k: v["bottom"] for k, v in o.items()})
        check("%s: no recap row runs past the screen and nothing is cut off" % label,
              all(v["runs"] <= 0 and not v["clipped"] for v in o.values()), o)
    print("\n%d passed, %d failed" % (len(PASS), len(FAIL)))
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
