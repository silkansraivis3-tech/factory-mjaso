# -*- coding: utf-8 -*-
"""test_k3_controls_clear - on a full-picture slide with a caption card over it, no 3D control or label sits under the card.

    python test_k3_controls_clear.py

Gas Basic M04 s01 (L-section, share most, side right): the Labels / Reset view buttons and a label pill stood under the white
caption card, white on white 1 : 1 in the contrast audit; s37 a pill under the navy Back / Next, 1.22 : 1. A scene is mounted
by the real kit3d.js on a page of the real tokens.css, deck.css and kit3d.css; at four sizes every shown .k3-btn and .k3-pill
is clear of the card and of #chrome, and each one's words are 4.5 : 1 on their own ground. Skipped when no Chrome or Edge.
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
SKILLS = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(SKILLS, "course-factory", "scripts"))
sys.path.insert(0, os.path.join(SKILLS, "course-factory", "compile", "scripts"))
import browser_slots  # noqa: E402
import drawing_check  # noqa: E402

UI = Path(os.path.join(SKILLS, "course-module-ui", "templates")).as_uri()
K3 = Path(os.path.join(SKILLS, "course-visuals", "kit3d")).as_uri()
SPEC = json.load(open(os.path.join(SKILLS, "course-visuals", "kit3d", "examples", "m01_hull.kit3d.json"), encoding="utf-8"))
SPEC.pop("box", None)            # the scene frames every part
SPEC = json.dumps(SPEC)
PAGE = """<!DOCTYPE html><html><head><meta charset="utf-8">
<link rel="stylesheet" href="%(ui)s/tokens.css"><link rel="stylesheet" href="%(ui)s/deck.css"><link rel="stylesheet" href="%(k3)s/kit3d.css"></head>
<body>
<section class="slide L-section side active" data-layout="section" data-side="right" data-share="most">
  <div class="pic panel"><div class="fill fig kit3d-fig" data-3d-box><div class="kit3d-stage" id="st" data-stage></div></div></div>
  <div class="cap"><h2>A caption card</h2><div class="words"><ul class="pts"><li>One point.</li><li>Another point.</li></ul></div></div>
</section>
<div id="chrome"><span id="counter">1 / 9</span><button class="cbtn" id="btnPrev">&lt;</button><button class="cbtn" id="btnNext">&gt;</button></div>
<script src="%(ui)s/vendor/three.min.js"></script><script src="%(k3)s/kit3d.js"></script>
<script>
var SPEC = %(spec)s;
function parse(c){return c.match(/[\\d.]+/g).map(Number)}
function lum(c){var a=parse(c).slice(0,3).map(function(v){v/=255;return v<=0.03928?v/12.92:Math.pow((v+0.055)/1.055,2.4)});return .2126*a[0]+.7152*a[1]+.0722*a[2]}
function ratio(a,b){var x=lum(a),y=lum(b);return (Math.max(x,y)+.05)/(Math.min(x,y)+.05)}
window.addEventListener('load',function(){
  var k3 = KIT3D.mount(document.getElementById('st'), SPEC);
  setTimeout(function(){
    var cap=document.querySelector('.cap').getBoundingClientRect(), ch=document.getElementById('chrome').getBoundingClientRect(), o={bad:[],n:0};
    var sr=document.getElementById('st').getBoundingClientRect();
    k3.info().labels.forEach(function(l){if(l.shown&&l.x+sr.left>cap.left)o.bad.push('the point of "'+l.text+'" is under the card')});
    function hit(r,q){return r.left<q.right&&r.right>q.left&&r.top<q.bottom&&r.bottom>q.top}
    [].forEach.call(document.querySelectorAll('.k3-btn,.k3-pill'),function(e){
      var cs=getComputedStyle(e), r=e.getBoundingClientRect();
      if(!r.width||cs.display==='none'||cs.visibility==='hidden'||+cs.opacity<.5||e.closest('.k3-off'))return;
      o.n++;
      var name=(e.textContent||'').trim().slice(0,20);
      if(hit(r,cap))o.bad.push(name+' under the card');
      if(hit(r,ch))o.bad.push(name+' under Back/Next');
      var bg=cs.backgroundColor; if(/rgba\\(.*,\\s*0\\)/.test(bg))return;
      var q=ratio(cs.color,bg); if(q<4.5)o.bad.push(name+' '+q.toFixed(2)+':1');
    });
    var p=document.createElement('pre');p.id='o';p.textContent=JSON.stringify(o);document.body.appendChild(p)},3500)});
</script></body></html>"""


def main():
    exe = drawing_check.find_browser()
    if not exe:
        print("  skip  no Chrome or Edge found - nothing was driven")
        return 0
    bad = 0
    tmp = tempfile.mkdtemp(prefix="k3clear_")
    page = os.path.join(tmp, "p.html")
    with open(page, "w", encoding="utf-8") as fh:
        fh.write(PAGE % {"ui": UI, "k3": K3, "spec": SPEC})
    for w, h in ((1024, 768), (1280, 720), (1280, 800), (1920, 1080)):
        p = browser_slots.run([exe, "--headless=new", "--use-angle=swiftshader", "--use-gl=angle", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist",
                               "--no-first-run", "--user-data-dir=" + os.path.join(tmp, "prof%d" % w), "--allow-file-access-from-files", "--hide-scrollbars",
                               "--window-size=%d,%d" % (w, h + 95), "--virtual-time-budget=9000", "--dump-dom", Path(page).as_uri()],
                              capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=180)
        m = re.search(r'<pre id="o">(.*?)</pre>', p.stdout, re.S)
        o = json.loads(html.unescape(m.group(1))) if m else {}
        ok = bool(o) and o.get("n", 0) > 0 and not o["bad"]
        bad += 0 if ok else 1
        print(("  ok    " if ok else "  FAIL  ") + "%dx%d: %s controls and labels shown, %s" % (w, h, o.get("n"), "all clear" if ok else (o.get("bad") or p.stdout[-200:])))
    print("\n%d failed" % bad if bad else "\nall passed")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
