# -*- coding: utf-8 -*-
"""test_audit_contrast - two browser checks of 2.148.0, on fixtures in headless Chrome or Edge.

    python test_audit_contrast.py

audit_contrast.js (measure/fixtures/deck_contrast.html, a light, a drawing and a dark slide): pinned, against what is
really painted behind each element:
  * words 4.5 : 1, large words (24 px, or bold 18.66 px) 3 : 1 - a grey body line fails, the same grey large passes;
  * a word on a card painted BESIDE it (a sibling, not an ancestor) is judged against that card;
  * a word still fading in is judged at rest;
  * a drawing's labels and marks 3 : 1 - an amber line on white fails, a navy one passes, a pale tint with no outline and
    a label's own panel are not marks, a part marked data-low-contrast is not judged;
  * the dark slide too: steel blue words and a green mark on navy fail, white passes; each finding names its ground.
audit_contrast.js on a drawing's parts (measure/fixtures/drawing_contrast_parts.html, 2.150.1): a picture of a thing
([data-picture]) is seen as one object; a sheen is light; an outline is seen against what is outside it; a line where it
runs, never against a card drawn over it.
audit_contrast.js on a stepped custom figure (measure/fixtures/deck_contrast_custom_steps.html): a part a spotlight step
dims is judged as its own step shows it; a part faint at every stop still fails.
audit_compose.js (compose_ground.html at 1920 x 1080, 1916 x 1193, 1280 x 800, 1024 x 768): a ground photograph covers
the slide; one drawn whole leaves a band and is found. compose_empty.html: a teaching slide 40 % empty is a must-fix.
audit_compose.js (measure/fixtures/compose_band.html): a photograph drawn whole and pushed to one side leaves an empty
band (IT M01 s01, 2.146), so does one drawn small across the slide; the same photograph filling the width (.lt-across), a
drawing centred narrower and a photograph filling its own column do not.
audit_compose.js (measure/fixtures/compose_column.html, 1920 x 1080 and 1280 x 800): a side layout's words column is
filled by its own content, never by the photo beside it - SCMA M01 s24 (a title and two short points) fails; the same
slide as a table and a worked example beside its photo pass.
Skips, and says so, when no Chrome or Edge is installed.
"""
from __future__ import annotations

import json
import re
import shutil
import sys
import tempfile
from html import unescape
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_audit_drawing import browser, browser_slots  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
FIX = Path(__file__).resolve().parent.parent / "fixtures"
PASS, FAIL = [], []


def check(name, ok, detail=""):
    (PASS if ok else FAIL).append(name)
    print(("  ok    " if ok else "  FAIL  ") + name + (("  -> " + str(detail)[:600]) if detail and not ok else ""))


def run(exe, prof, fix, size="1280,800"):
    p = browser_slots.run([exe, "--headless=new", "--disable-gpu", "--user-data-dir=" + prof, "--allow-file-access-from-files",
                           "--window-size=" + size, "--virtual-time-budget=6000", "--dump-dom", fix.as_uri()],
                          capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
    m = re.search(r'<pre id="out">(.*?)</pre>', p.stdout, re.S)
    return json.loads(unescape(m.group(1))) if m and m.group(1).strip() else None


def main():
    exe = browser()
    if not exe:
        print("  skip  no Chrome or Edge found - audit_contrast.js and audit_compose.js were not run")
        return 0
    prof = tempfile.mkdtemp(prefix="audit_contrast_")
    try:
        c = run(exe, prof, FIX / "deck_contrast.html") or {}
        low = c.get("low") or {}
        check("the probe walked the three slides and failed", c.get("slides") == 3 and c.get("verdict") == "FAIL n=3", c)
        check("light slide: grey body text and words on a navy card beside them fail; steel blue, grey large, grey bold "
              "19 px and a word fading in pass",
              low.get("light") == ["text:Grey body text is too faint.", "text:Navy-ish words on a navy card painted be"],
              low.get("light"))
        check("drawing: the amber line and the faint label fail; the navy line, the tint, the label on its panel and the "
              "quiet guide line do not", sorted(low.get("drawing") or []) == ["label:Faint label", "mark:line"], low.get("drawing"))
        check("dark slide: steel blue words and the green mark on navy fail, white passes",
              sorted(low.get("dark") or []) == ["mark:circle", "text:Steel blue on navy does not."], low.get("dark"))
        check("each finding names its ground, light or dark",
              c.get("grounds") == ["light=light", "drawing=light", "dark=dark"], c.get("grounds"))

        o = run(exe, prof, FIX / "deck_contrast_landing.html") or {}
        check("a deck of one slide on the light ground, measured while the start card still fades out over it (College M10 "
              "written test), is not judged against the card's Navy",
              o.get("verdict") == "PASS" and o.get("slides") == 1 and o.get("low") == [], o)

        p = run(exe, prof, FIX / "drawing_contrast_parts.html") or {}
        check("a drawing's parts (2.150.1): a pictogram is judged as one object by its body and an all-pale one is found; a "
              "device in two layers is one picture; a white sheen is light, not a mark; an outline round dark oil is seen against "
              "the white outside it; a line under a card is judged where it runs; an amber ring and a bent grey line still fail",
              sorted(p.get("low") or []) == ["mark:circle", "mark:path", "picture:pale 2"], p)

        s = run(exe, prof, FIX / "deck_contrast_custom_steps.html") or {}
        check("a custom figure whose steps dim the parts they are not on (SCMA M02 s13): each part is judged as its step "
              "shows it, so the groups dimmed at the last stop pass; a part faint at every stop still fails",
              s.get("verdict") == "FAIL n=1" and (s.get("low") or {}).get("spot") == ["label:Always faint"], s)

        b = run(exe, prof, FIX / "compose_band.html") or {}
        check("a photograph drawn whole and pushed right leaves an empty band (IT M01 s01)",
              len(b.get("pushed") or []) == 1 and "empty band" in b["pushed"][0] and "on its left" in b["pushed"][0], b.get("pushed"))
        check("a photograph drawn small in the middle of a box across the slide is found too",
              len(b.get("centred") or []) == 1 and "goes across the slide" in b["centred"][0], b.get("centred"))
        check("the photograph filling the width, a drawing centred narrower and a photograph filling its column pass",
              b.get("across") == [] and b.get("drawing") == [] and b.get("column") == [], b)
        e = run(exe, prof, FIX / "compose_empty.html") or {}
        check("a teaching slide whose content leaves 40 % or more of its body empty is a must-fix (IT M01 s04); the same words "
              "using the body pass; a stepping slide before its last stop and a task screen are not judged",
              e.get("top") and "of the slide body empty" in e["top"] and e.get("full") is None and e.get("early") is None
              and e.get("task") is None, e)
        for size in ("1920,1080", "1280,800"):
            k = run(exe, prof, FIX / "compose_column.html", size) or {}
            check("%s: SCMA M01 s24 (a title and two 4-word points beside a full-height photo) - its words column is mostly "
                  "empty, a must-fix whatever the photo half holds; the same slide as a table, a worked example beside its "
                  "photo pass; a task slide and a words-only slide have no words column to judge" % size.replace(",", " x "),
                  (k.get("s24") or {}).get("finding") and "words column is" in k["s24"]["finding"]
                  and "label | meaning" in k["s24"]["finding"] and k["s24"]["cover"] < 0.45
                  and (k.get("table") or {}).get("finding", 1) is None and (k.get("worked") or {}).get("finding", 1) is None
                  and k.get("task") is None and k.get("plain") is None, k)
            check("%s: a section slide (a big photograph, a title, a few words) is not asked to fill 55 %% of its column, and "
                  "a stepping slide is not judged before its last stop" % size.replace(",", " x "),
                  (k.get("section") or {}).get("finding", 1) is None and k.get("early") is None, k)
            check("%s: a handful of longer lines is judged against 45 %%, short lines against 40 %%, any other slide 55 %%" % size.replace(",", " x "),
                  (k.get("few") or {}).get("need") == 0.45 and (k.get("s24") or {}).get("need") == 0.4
                  and (k.get("worked") or {}).get("need") in (0.4, 0.45, 0.55), k)
    finally:
        shutil.rmtree(prof, ignore_errors=True)
    print("\n%d passed, %d failed" % (len(PASS), len(FAIL)))
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
