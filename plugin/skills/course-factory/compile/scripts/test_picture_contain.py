# -*- coding: utf-8 -*-
"""test_picture_contain - the build sheet's "fit": "contain": a scanned drawing shown whole, centred, never cropped.

    python test_picture_contain.py

Gas Basic M04 s36 (a scanned drawing, 1236 x 872, short locked words): figure-stage and photo-full cropped it to about 71 %,
steps showed it whole beside a half-empty words column. Slides drawn by deck_render with "fit": "contain" on the real
tokens.css and deck.css, a wide and a tall scan, at 1024 x 768, 1280 x 800 and 1920 x 1080: the picture is drawn whole
(object-fit contain, its whole natural shape inside its box), the caption of photo-full stands beside it and not over it,
and audit_compose.js finds no empty band. Without "fit" the same wide scan is cropped (object-fit cover). Skipped (not
failed) when no Chrome or Edge is found.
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
SIZES = (("1024,768", "1024x768"), ("1280,800", "1280x800"), ("1920,1080", "1920x1080"))


def check(name, ok, detail=""):
    (PASS if ok else FAIL).append(name)
    print(("  ok    " if ok else "  FAIL  ") + name + (("  -> " + str(detail)[:500]) if detail and not ok else ""))


def slide(sid, lay, img, fit, words=("The inert gas system", "Locked words of the drawing")):
    c = {"attrs": {"id": sid, "data-title": "T", "data-cue": "Say: the cue.", "data-kind": "Theory"}, "title": "Inert gas system",
         "label": "Theory", "place": "M04 · 36 / 55", "n": 36, "kind": "slide", "layout": lay, "tone": "dark" if lay == "photo-full" else "light",
         "lines": list(enumerate(words, 1)), "field": "text", "words": sum(dr.wc(x) for x in words),
         "fig": '<img src="%s" alt="the drawing">' % img, "is_photo": True, "aspect": 1236 / 872}
    if fit:
        c["fit"] = fit
    return dr.render(c)[0]


PROBE = r"""
<script>
window.addEventListener('load', function () { setTimeout(function () {
  var o = {};
  [].forEach.call(document.querySelectorAll('section.slide'), function (s) {
    s.classList.add('active'); s.style.display = 'grid';
    var im = s.querySelector('.pic img'), r = im.getBoundingClientRect(), cs = getComputedStyle(im), cap = s.querySelector('.cap');
    var nw = im.naturalWidth, nh = im.naturalHeight, sc = Math.min(r.width / nw, r.height / nh), dw = nw * sc, dh = nh * sc;
    var x = {fit: cs.objectFit, box: [Math.round(r.width), Math.round(r.height)], drawn: [Math.round(dw), Math.round(dh)], share: +(dw * dh / (innerWidth * innerHeight)).toFixed(2)};
    if (cap) { var q = cap.getBoundingClientRect(), dx = r.left + (r.width - dw) / 2, dy = r.top + (r.height - dh) / 2;
      x.capOver = q.left < dx + dw - 1 && q.right > dx + 1 && q.top < dy + dh - 1 && q.bottom > dy + 1; }
    x.bands = AuditCompose.emptyBands(s, s.querySelector('.slide-body') || s).length;
    o[s.id] = x; s.style.display = 'none'; s.classList.remove('active');
  });
  var p = document.createElement('pre'); p.id = 'out'; p.textContent = JSON.stringify(o); document.body.appendChild(p);
}, 300); });
</script>"""


def main():
    exe = drawing_check.find_browser()
    if not exe:
        print("  skip  no Chrome or Edge found - nothing was driven")
        return 0
    tmp = tempfile.mkdtemp(prefix="contain_")
    img = os.path.join(tmp, "img")
    os.makedirs(img)
    for name, size in (("wide.png", (1236, 872)), ("tall.png", (700, 1000))):
        with open(os.path.join(img, name), "wb") as fh:
            fh.write(tcm.png(*size))
    body = ""
    for pic in ("wide", "tall"):
        for lay in ("figure-stage", "photo-full", "steps"):
            body += slide("%s_%s" % (pic, lay.replace("-", "")), lay, "img/%s.png" % pic, "contain")
    body += slide("plain_wide", "photo-full", "img/wide.png", None)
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
        whole = {k: v for k, v in o.items() if k != "plain_wide"}
        check("%s: every contained slide draws its picture whole (object-fit contain, centred), %d of them" % (label, len(whole)),
              len(whole) == 6 and all(v["fit"] == "contain" for v in whole.values()), whole)
        check("%s: the caption of photo-full stands beside the picture, never over it" % label,
              all(v.get("capOver") is False for k, v in whole.items() if "photofull" in k), {k: v.get("capOver") for k, v in whole.items()})
        check("%s: the compose audit finds no empty band on a contained picture" % label, all(v["bands"] == 0 for v in whole.values()), {k: v["bands"] for k, v in whole.items()})
        check("%s: a contained picture fills a fair share of the screen (figure-stage and photo-full 25 %% or more)" % label,
              all(v["share"] >= 0.25 for k, v in whole.items() if "steps" not in k and k.startswith("wide")), {k: v["share"] for k, v in whole.items()})
        check("%s: without the knob the same scan is cropped (cover)" % label, (o.get("plain_wide") or {}).get("fit") == "cover", o.get("plain_wide"))
    print("\n%d passed, %d failed" % (len(PASS), len(FAIL)))
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
