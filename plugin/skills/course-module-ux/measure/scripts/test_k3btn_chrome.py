# -*- coding: utf-8 -*-
"""test_k3btn_chrome - the 3D scene's Labels button on a right-hand task slide is clear of Back, Next and the counter.

    python test_k3btn_chrome.py

Gas Basic M08 a01, a02 (L-task side, picture on the right): the button stood under the deck's Next button, and the
contrast audit took the navy Next button as its ground (#0a182e on #0a2463 = 1.22 : 1). On the page built from the real
tokens.css, deck.css and kit3d.css at four tablet and projector sizes: the button does not touch #chrome or #counter,
and its words are 4.5 : 1 or better on its own ground. Skipped (not failed) when no Chrome or Edge is found.
"""
from __future__ import annotations

import html
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
SKILLS = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(SKILLS, "course-factory", "scripts"))
import browser_slots  # noqa: E402

PAGE = """<!DOCTYPE html><html><head><meta charset="utf-8">
<link rel="stylesheet" href="%(ui)s/tokens.css"><link rel="stylesheet" href="%(ui)s/deck.css"><link rel="stylesheet" href="%(k3)s/kit3d.css"></head>
<body>
<section class="slide L-task side active" data-layout="task" data-side="right" data-share="third" data-items="5">
  <p class="slide-kind"><b>Task</b> · M08</p><h2>Locker walk-through</h2>
  <div class="pic panel"><div class="fill fig kit3d-fig" data-3d-box><div class="kit3d-stage" data-stage>
    <div class="k3-ctl"><button type="button" class="k3-btn" aria-pressed="true">Labels</button></div></div></div></div>
  <div class="words"><p>Write the list.</p></div>
</section>
<div id="chrome"><span id="counter">7 / 22</span><button class="cbtn" id="btnPrev">&lt;</button><button class="cbtn" id="btnNext">&gt;</button></div>
<script>
function lum(c){var a=c.match(/[\\d.]+/g).slice(0,3).map(function(v){v/=255;return v<=0.03928?v/12.92:Math.pow((v+0.055)/1.055,2.4)});return .2126*a[0]+.7152*a[1]+.0722*a[2]}
window.addEventListener('load',function(){setTimeout(function(){
  var b=document.querySelector('.k3-btn'),r=b.getBoundingClientRect(),cs=getComputedStyle(b),o={hits:[]};
  ['#chrome','#counter','#btnNext','#btnPrev'].forEach(function(s){var q=document.querySelector(s).getBoundingClientRect();
    if(r.left<q.right&&r.right>q.left&&r.top<q.bottom&&r.bottom>q.top)o.hits.push(s)});
  var l1=lum(cs.color),l2=lum(cs.backgroundColor);o.ratio=(Math.max(l1,l2)+.05)/(Math.min(l1,l2)+.05);o.btn=[r.left,r.top,r.width,r.height];
  var p=document.createElement('pre');p.id='o';p.textContent=JSON.stringify(o);document.body.appendChild(p)},300)});
</script></body></html>"""


def main():
    exe = browser_slots.find_browser() if hasattr(browser_slots, "find_browser") else None
    if not exe:
        sys.path.insert(0, os.path.join(SKILLS, "course-factory", "compile", "scripts"))
        import drawing_check
        exe = drawing_check.find_browser()
    if not exe:
        print("  skip  no Chrome or Edge found - nothing was driven")
        return 0
    bad = 0
    tmp = tempfile.mkdtemp(prefix="k3btn_")
    page = os.path.join(tmp, "p.html")
    with open(page, "w", encoding="utf-8") as fh:
        fh.write(PAGE % {"ui": Path(os.path.join(SKILLS, "course-module-ui", "templates")).as_uri(), "k3": Path(os.path.join(SKILLS, "course-visuals", "kit3d")).as_uri()})
    for w, h in ((1024, 768), (1280, 720), (1280, 800), (1920, 1080)):
        p = browser_slots.run([exe, "--headless=new", "--disable-gpu", "--no-first-run", "--user-data-dir=" + os.path.join(tmp, "prof%d" % w),
                               "--allow-file-access-from-files", "--hide-scrollbars", "--window-size=%d,%d" % (w, h + 95), "--virtual-time-budget=4000",
                               "--dump-dom", Path(page).as_uri()], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
        m = re.search(r'<pre id="o">(.*?)</pre>', p.stdout, re.S)
        o = json.loads(html.unescape(m.group(1))) if m else {}
        ok = bool(o) and not o["hits"] and o["ratio"] >= 4.5
        bad += 0 if ok else 1
        print(("  ok    " if ok else "  FAIL  ") + "%dx%d: Labels button clear of %s, ratio %.1f" % (w, h, "the slide controls" if not o.get("hits") else o["hits"], o.get("ratio", 0)) + ("" if ok else "  -> %s" % o))
    print("\n%d failed" % bad if bad else "\nall passed")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
