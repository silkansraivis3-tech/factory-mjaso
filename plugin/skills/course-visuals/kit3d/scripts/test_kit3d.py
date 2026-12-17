#!/usr/bin/env python3
"""test_kit3d.py - the 3D kit in a hidden browser: does it build, put its labels on the parts, fill its box, select a
part from its label and from a tap, walk its steps with the deck's Next, go full screen, and say so without WebGL?

    python -I test_kit3d.py

Serves plugin/skills on a free local port, drives headless Chrome with shot3d.mjs (one browser per run, from the
computer's pool - every run started at once, the pool sets the pace), and reads each scene's own report (KIT3D api
.info()). Needs Node and Chrome; under a minute.
"""
from __future__ import annotations

import concurrent.futures
import functools
import glob
import http.server
import json
import os
import subprocess
import sys
import tempfile
import shutil
import threading
import urllib.parse

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.dirname(HERE)
SKILLS = os.path.dirname(os.path.dirname(KIT))
SHOT = os.path.join(HERE, "shot3d.mjs")
FAILS = []


def check(what, ok, detail=""):
    print(("PASS  " if ok else "FAIL  ") + what + ("" if ok else "  -> %s" % (detail,)))
    if not ok:
        FAILS.append(what)


TMP = tempfile.mkdtemp(prefix="test_kit3d_")         # the specs this test writes: never in the factory's own folders


class Quiet(http.server.SimpleHTTPRequestHandler):
    def translate_path(self, path):
        p = urllib.parse.unquote(urllib.parse.urlsplit(path).path)
        if p.startswith("/_tmp/"):
            return os.path.join(TMP, p[len("/_tmp/"):])
        return super().translate_path(path)

    def log_message(self, *a):
        pass


class Server(http.server.ThreadingHTTPServer):
    def handle_error(self, request, client_address):     # a browser that closes its connection early is not a test failure
        pass


srv = Server(("127.0.0.1", 0), functools.partial(Quiet, directory=SKILLS))
threading.Thread(target=srv.serve_forever, daemon=True).start()
BASE = "http://127.0.0.1:%d/" % srv.server_address[1]
STUDIO = BASE + "course-visuals/kit3d/studio3d.html?spec=examples/%s.kit3d.json&w=%d&h=%d"
TSTUDIO = BASE + "course-visuals/kit3d/studio3d.html?spec=/_tmp/%s.kit3d.json&w=%d&h=%d"

# helpers in the page: labels whose dot is off their part; pills that overlap each other, the controls or the box edge
HELP = r"""window.T3 = {
  off: function () {
    var S = k3.scene, out = [], p = new THREE.Vector3();
    S.labels.forEach(function (l) {
      if (!l.shown || !l.key || !S.parts[l.key] || S.parts[l.key].box.isEmpty()) return;
      var b = S.parts[l.key].box, x0 = 1e9, x1 = -1e9, y0 = 1e9, y1 = -1e9, i, sx, sy;
      for (i = 0; i < 8; i++) {
        p.set(i & 1 ? b.max.x : b.min.x, i & 2 ? b.max.y : b.min.y, i & 4 ? b.max.z : b.min.z).project(S.camera);
        sx = (p.x * 0.5 + 0.5) * S.W; sy = (-p.y * 0.5 + 0.5) * S.H;
        x0 = Math.min(x0, sx); x1 = Math.max(x1, sx); y0 = Math.min(y0, sy); y1 = Math.max(y1, sy);
      }
      if (!(l.sx >= x0 - 24 && l.sx <= x1 + 24 && l.sy >= y0 - 24 && l.sy <= y1 + 24)) out.push(l.text);
    });
    return out;
  },
  overlaps: function () {
    var S = k3.scene, wr = S.wrap.getBoundingClientRect(), out = [], rs = [];
    [].forEach.call(S.wrap.querySelectorAll('.k3-lab:not(.k3-off) .k3-pill'), function (e) { rs.push([e.textContent, e.getBoundingClientRect()]); });
    var ctl = S.ctl.offsetWidth ? S.ctl.getBoundingClientRect() : null;
    function hit(a, b) { return a.left < b.right - 2 && b.left < a.right - 2 && a.top < b.bottom - 2 && b.top < a.bottom - 2; }
    rs.forEach(function (a, i) {
      if (a[1].left < wr.left - 1 || a[1].right > wr.right + 1 || a[1].top < wr.top - 1 || a[1].bottom > wr.bottom + 1) out.push(a[0] + ' / the box edge');
      if (ctl && hit(a[1], ctl)) out.push(a[0] + ' / the controls');
      rs.slice(i + 1).forEach(function (b) { if (hit(a[1], b[1])) out.push(a[0] + ' / ' + b[0]); });
    });
    return out;
  },
  shown: function () { return k3.info().labels.filter(function (l) { return l.shown; }).map(function (l) { return l.text; }); }
};"""


def run(plan, *args):
    """the plan's shots in one browser -> one dict per shot (probe parsed from JSON)"""
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as f:
        json.dump(plan, f)
    try:
        p = subprocess.run(["node", SHOT, f.name] + list(args), capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=400)
    finally:
        os.remove(f.name)
    out = []
    for line in p.stdout.splitlines():
        try:
            r = json.loads(line)
        except ValueError:
            continue
        if isinstance(r.get("probe"), str):
            try:
                r["probe"] = json.loads(r["probe"])
            except ValueError:
                pass
        out.append(r)
    if len(out) < len(plan):
        out += [{"error": "no answer: " + (p.stderr or p.stdout)[-300:]}] * (len(plan) - len(out))
    return out


J = "JSON.stringify(%s)"
INFO = "(function(i){return {ok:i.ok,warn:i.warnings,calls:i.calls,tri:i.triangles,parts:i.parts,fill:i.fill,size:i.size,step:i.step," \
       "sel:i.selected,states:i.states,view:i.view,off:T3.off(),over:T3.overlaps(),shown:T3.shown()}})(k3.info())"
PLANS = {}


def plan(name, shots, *args):
    """a run of shots in one browser, started with every other run once all are planned"""
    PLANS[name] = (shots, args)


# ---------------------------------------------------------------- the M01 port at a slide's size: build, labels, steps, select, tap
plan("m01", [
    {"url": STUDIO % ("m01_hull", 1280, 720), "wait": "window.k3ready", "do": HELP, "settle": 500, "probe": J % INFO},
    {"do": "k3.step(1)", "settle": 1300, "probe": J % ("(function(o){o.btn=k3.scene.btns[0].getAttribute('aria-pressed');return o})(%s)" % INFO)},
    {"do": "k3.step(0)", "settle": 1300, "probe": J % INFO},
    {"do": "document.querySelector('.k3-pill[data-3d-part=\"tank\"]').click()", "settle": 1200,
     "probe": J % ("(function(o){var p=document.querySelector('.k3-pill[data-3d-part=\"tank\"]');o.hl=p.className;o.pressed=p.getAttribute('aria-pressed');o.role=p.getAttribute('role');return o})(%s)" % INFO)},
    {"do": "document.querySelector('.k3-pill[data-3d-part=\"tank\"]').click()", "settle": 1200, "probe": J % INFO},
    {"do": "(function(){var S=k3.scene,c=new THREE.Vector3();S.parts.tank.box.getCenter(c);c.project(S.camera);var r=S.wrap.getBoundingClientRect();"
           "k3.tap(r.left+(c.x*0.5+0.5)*S.W, r.top+(-c.y*0.5+0.5)*S.H);})()", "settle": 1200, "probe": J % INFO},
    {"do": ["k3.select(null)", "k3.scene.labelsBtn.click()"], "settle": 1000,
     "probe": J % "(function(){k3.render();return {n:T3.shown().length,pressed:k3.scene.labelsBtn.getAttribute('aria-pressed')}})()"},
    {"do": "k3.scene.labelsBtn.click()", "settle": 400,
     "probe": J % "(function(){k3.render();return {n:T3.shown().length,pressed:k3.scene.labelsBtn.getAttribute('aria-pressed')}})()"},
], "--w=1280", "--h=720")

# ---------------------------------------------------------------- framing at other sizes (a small column, a portrait tablet)
plan("framing", [
    {"url": STUDIO % ("m01_hull", 690, 418), "wait": "window.k3ready", "do": HELP, "settle": 500, "probe": J % INFO},
    {"url": STUDIO % ("m01_hull", 600, 800), "wait": "window.k3ready", "do": HELP, "settle": 500, "probe": J % INFO},
], "--w=1280", "--h=900")

# ---------------------------------------------------------------- full screen outside a deck (the kit's own button)
plan("fs", [
    {"url": STUDIO % ("m01_hull", 800, 500), "wait": "window.k3ready", "do": HELP, "settle": 300,
     "probe": J % "(function(){var b=document.querySelector('.k3-fs');return {btn:!!b,w:b&&b.offsetWidth,h:b&&b.offsetHeight}})()"},
    {"do": "document.querySelector('.k3-fs').click()", "settle": 900,
     "probe": J % "(function(){k3.render();var s=document.getElementById('stage').getBoundingClientRect();return {w:s.width,h:s.height,size:k3.info().size,pressed:document.querySelector('.k3-fs').getAttribute('aria-pressed'),over:T3.overlaps()}})()"},
    {"do": "document.querySelector('.k3-fs').click()", "settle": 900,
     "probe": J % "(function(){k3.render();return {size:k3.info().size,pressed:document.querySelector('.k3-fs').getAttribute('aria-pressed')}})()"},
], "--w=1280", "--h=720")

# ---------------------------------------------------------------- every part in the kit (the catalogue) and its states
plan("catalogue", [
    {"url": STUDIO % ("catalogue", 1280, 720), "wait": "window.k3ready", "do": HELP, "settle": 400,
     "probe": J % "(function(){var S=k3.scene,e=[];Object.keys(S.parts).forEach(function(k){var p=S.parts[k];if(p.type!=='gas'&&p.type!=='flow'&&(!p.box||p.box.isEmpty()||isNaN(p.box.min.x)))e.push(k)});"
                  "var t={};Object.keys(S.parts).forEach(function(k){if(S.parts[k].type)t[S.parts[k].type]=1});return {warn:k3.info().warnings,empty:e,types:Object.keys(t),all:Object.keys(KIT3D.types())}})()"},
    {"do": "k3.step(1)", "settle": 2200, "probe": J % "k3.info().states"},
], "--w=1280", "--h=720")

# ---------------------------------------------------------------- in a deck: built ahead, Next walks the steps, the deck wires the labels
DECK = BASE + "course-visuals/kit3d/scripts/fixtures/deck_kit3d.html"
API = "document.querySelector('[data-kit3d]').__k3"
plan("deck", [
    {"url": DECK, "wait": "document.getElementById('startBtn')", "do": ["document.getElementById('startBtn').click()"], "settle": 1500,
     "probe": J % "(function(){return {n:document.querySelectorAll('#s2 .k3-lab').length,drawn:document.querySelectorAll('#s2 .k3-lab:not(.k3-off)').length}})()"},
    {"do": "document.getElementById('btnNext').click()", "settle": 1200,
     "probe": J % ("(function(){var i=%s.info(),sc=window.__scene3d||{};return {active:document.querySelector('.slide.active').id,first:sc.firstFrameT>0,prepared:!!sc.prepared,"
                   "wired:i.wired,fs:!!document.querySelector('#s2 .gb-fs3d-btn'),step:i.step,line1:document.querySelector('[data-i=\"1\"]').className}})()" % API)},
    {"do": "document.getElementById('btnNext').click()", "settle": 1300,
     "probe": J % ("(function(){var i=%s.info();return {active:document.querySelector('.slide.active').id,step:i.step,cut:i.states['pipe.cut'],line2:document.querySelector('[data-i=\"2\"]').className}})()" % API)},
    {"do": "document.querySelector('#s2 .k3-pill[data-3d-part=\"tank\"]').click()", "settle": 1200,
     "probe": J % ("(function(){var p=document.querySelector('#s2 .k3-pill[data-3d-part=\"tank\"]');return {sel:%s.current(),pressed:p.getAttribute('aria-pressed'),cls:p.className,role:p.getAttribute('role')}})()" % API)},
    {"do": ["document.querySelector('#s2 .k3-pill[data-3d-part=\"tank\"]').click()", "document.getElementById('btnNext').click()"], "settle": 600,
     "probe": J % "document.querySelector('.slide.active').id"},
    {"do": "document.getElementById('btnPrev').click()", "settle": 900,
     "probe": J % ("(function(){return {active:document.querySelector('.slide.active').id,step:%s.info().step}})()" % API)},
], "--w=1280", "--h=800")

# ---------------------------------------------------------------- in a deck: four lines, four scene steps and a question (Gas Basic M11 s05b)
ASK = BASE + "course-visuals/kit3d/scripts/fixtures/deck_kit3d_ask.html"
_AT = J % ("(function(){var i=%s.info();return {step:i.step,at:document.querySelector('.slide.active').getAttribute('data-at'),"
           "cur:[].map.call(document.querySelectorAll('#s2 .cur'),function(x){return x.getAttribute('data-k')}).join(',')}})()" % API)
plan("ask", [
    {"url": ASK, "wait": "document.getElementById('startBtn')", "do": ["document.getElementById('startBtn').click()", "document.getElementById('btnNext').click()"],
     "settle": 1500, "probe": _AT},
    {"do": "document.getElementById('btnNext').click()", "settle": 1200, "probe": _AT},
    {"do": "document.getElementById('btnNext').click()", "settle": 1200, "probe": _AT},
    {"do": "document.getElementById('btnNext').click()", "settle": 1200, "probe": _AT},
    {"do": "document.getElementById('btnNext').click()", "settle": 1200, "probe": _AT},
], "--w=1280", "--h=800")

ASK5 = BASE + "course-visuals/kit3d/scripts/fixtures/deck_kit3d_ask5.html"
plan("ask5", [
    {"url": ASK5, "wait": "document.getElementById('startBtn')", "do": ["document.getElementById('startBtn').click()", "document.getElementById('btnNext').click()"],
     "settle": 1500, "probe": _AT},
] + [{"do": "document.getElementById('btnNext').click()", "settle": 1200, "probe": _AT}] * 5, "--w=1280", "--h=800")

# ---------------------------------------------------------------- in a deck: a picture side running to the corner where Back and Next sit
SIDE = BASE + "course-visuals/kit3d/scripts/fixtures/deck_kit3d_side.html"
CLEAR = J % ("(function(){var c=document.getElementById('chrome').getBoundingClientRect(),out=[];"
             "[].forEach.call(document.querySelectorAll('#s1 .k3-btn'),function(b){var r=b.getBoundingClientRect(),"
             "t=document.elementFromPoint(r.left+r.width/2,r.top+r.height/2);"
             "if(r.left<c.right&&c.left<r.right&&r.top<c.bottom&&c.top<r.bottom||!(t===b||b.contains(t)))out.push(b.textContent)});"
             # the deck puts its Full screen button in whatever corner is free; the worst case is the bottom right, beside the scene's buttons
             "var fs=document.querySelector('#s1 .gb-fs3d-btn');fs.style.top='auto';fs.style.left='auto';fs.style.bottom='8px';fs.style.right='8px';"
             "var all=[].slice.call(document.querySelectorAll('#s1 .k3-btn'));all.push(fs);"
             "all.forEach(function(b,i){var r=b.getBoundingClientRect();"
             "all.forEach(function(o,j){if(j<=i)return;var q=o.getBoundingClientRect();"
             "if(r.left<q.right&&q.left<r.right&&r.top<q.bottom&&q.top<r.bottom)out.push((b.textContent||'fs')+' over '+(o.textContent||'fs'))})});"
             # the scene stays inside the picture's box: the box does not scroll
             "var pc=document.querySelector('#s1 .pic');if(pc.scrollHeight-pc.clientHeight>1)out.push('pic scrolls '+(pc.scrollHeight-pc.clientHeight)+' px');"
             # the label pills' own font size (the floor is 20 px at 1920 wide, 18 px at any size) and none runs out of the stage
             "var pf=[],cut=[];[].forEach.call(document.querySelectorAll('#s1 .k3-lab:not(.k3-off) .k3-pill'),function(e){"
             "pf.push(parseFloat(getComputedStyle(e).fontSize));var r=e.getBoundingClientRect(),w=e.closest('.k3-labels').getBoundingClientRect();"
             "if(r.left<w.left-1||r.right>w.right+1||r.top<w.top-1||r.bottom>w.bottom+1)cut.push(e.textContent)});"
             "return {n:document.querySelectorAll('#s1 .k3-btn').length,under:out,pills:pf.length,minfont:pf.length?Math.min.apply(null,pf):0,cut:cut}})()")
STAGE = BASE + "course-visuals/kit3d/scripts/fixtures/deck_kit3d_stage.html"      # a figure-stage slide: the scene across the slide
SIZES = ((1024, 768), (1280, 720), (1280, 800), (1920, 1080))
for _w, _h in SIZES:
    for _k, _url in (("side", SIDE), ("stage", STAGE)):
        plan("%s%dx%d" % (_k, _w, _h), [{"url": _url, "wait": "document.getElementById('startBtn')",
                                         "do": ["document.getElementById('startBtn').click()"], "settle": 4000, "probe": CLEAR}],
             "--w=%d" % _w, "--h=%d" % _h)

# ---------------------------------------------------------------- no WebGL: it says so, nothing breaks
plan("nogl", [{"url": STUDIO % ("m01_hull", 800, 500), "settle": 3000,
               "probe": J % "(function(){var i=window.k3&&k3.info();return {ok:i&&i.ok,msg:(document.querySelector('.k3-msg')||{}).textContent||''}})()"}],
     "--gl=none")

# ---------------------------------------------------------------- 2.68.0 the ground shadow: under a model with no floor, never doubling a floor
GROUND = os.path.join(TMP, "_t_ground.kit3d.json")
GP = J % "(function(){var g=k3.scene.groundMesh;return {ok:k3.info().ok,g:!!g,vis:!!(g&&g.visible),dpr:k3.scene.r.getPixelRatio()}})()"
plan("ground", [
    {"url": TSTUDIO % ("_t_ground", 800, 500), "wait": "window.k3ready", "settle": 400, "probe": GP},
    {"url": STUDIO % ("m03_station", 800, 500), "wait": "window.k3ready", "settle": 400, "probe": GP},
    {"url": (STUDIO % ("m02_tank", 800, 500)), "wait": "window.k3ready", "settle": 300,
     "do": "(function(){var S=k3.scene,t=0;S.r.setPixelRatio(2);for(var i=0;i<22;i++){t+=60;S.steady(true,t);}})()",
     "probe": J % "(function(){return {dpr:k3.scene.r.getPixelRatio(),seen:window.__scene3d&&window.__scene3d.dpr}})()"},
    {"url": (STUDIO % ("m02_tank", 800, 500)), "wait": "window.k3ready", "settle": 300,
     "do": "(function(){var S=k3.scene,t=0;S.r.setPixelRatio(2);for(var i=0;i<40;i++){t+=16;S.steady(true,t);}})()",
     "probe": J % "(function(){return {dpr:k3.scene.r.getPixelRatio()}})()"},
    {"url": (STUDIO % ("m02_tank", 800, 500)), "wait": "window.k3ready", "settle": 300,
     "do": "(function(){Object.defineProperty(window,'devicePixelRatio',{value:2,configurable:true});var S=k3.scene;"
           "S.bufW=0;S.size(760,480);window.__p1=S.r.getPixelRatio();S.bufW=0;S.size(1280,800);window.__p2=S.r.getPixelRatio();})()",
     "probe": J % "({box:window.__p1,full:window.__p2})"},
    {"url": (STUDIO % ("m02_tank", 800, 500)), "wait": "window.k3ready", "settle": 300,
     "do": "(function(){var S=k3.scene,t=0;window.__l0=S.lite;S.r.setPixelRatio(1.5);for(var i=0;i<22;i++){t+=40;S.steady(true,t);}"
           "window.__l1={lite:S.lite,dpr:S.r.getPixelRatio(),env:!!S.scene.environment,sh:S.r.shadowMap.enabled,"
           "mem:localStorage.getItem('kit3d.lite')};localStorage.removeItem('kit3d.lite');})()",
     "probe": J % "({before:window.__l0,after:window.__l1})"},
], "--w=900", "--h=600")

# ---------------------------------------------------------------- a label whose point is just past the picture's edge
EDGE = ("(function(){var S=k3.scene,l=S.labels.filter(function(x){return x.shown;})[0];"
        "l.v=new THREE.Vector3(0,1.04,0.5).unproject(S.camera);S.updateLabels();"
        "var p=l.pill.getBoundingClientRect(),w=S.wrap.getBoundingClientRect();"
        "return JSON.stringify({text:l.text,shown:l.shown,cut:l.shown&&p.top<w.top-1});})()")
plan("edge", [{"url": STUDIO % ("m01_hull", 1280, 720), "wait": "window.k3ready", "do": HELP, "settle": 500, "probe": EDGE}],
     "--w=1280", "--h=720")

# ---------------------------------------------------------------- the camera fits the panel it is in, at every step, whatever the builder set
# a scene whose steps carry hand-set distances (zoom), a hand-set target and an over-full "fill": each step's box must still
# sit inside the panel and fill a fair share of it, at each deck size
FRAMED = os.path.join(TMP, "_t_framed.kit3d.json")
FRAME_MIN = 0.45          # the share of the panel the model fills (kit3d.js FRAMING_MIN_SHARE)
FRAMED_PROBE = (
    "(function(){var S=k3.scene,n=k3.steps(),o=[],p=new THREE.Vector3(),i;"
    "function px(b){var x0=1e9,x1=-1e9,y0=1e9,y1=-1e9,j,x,y;for(j=0;j<8;j++){"
    "p.set(j&1?b.max.x:b.min.x,j&2?b.max.y:b.min.y,j&4?b.max.z:b.min.z).project(S.camera);"
    "x=(p.x*0.5+0.5)*S.W;y=(-p.y*0.5+0.5)*S.H;x0=Math.min(x0,x);x1=Math.max(x1,x);y0=Math.min(y0,y);y1=Math.max(y1,y);}"
    "return [x0,y0,x1,y1];}"
    "for(i=0;i<n;i++){k3.step(i);k3.hold(1);var st=S.steps()[i],f=st.view&&st.view.frame,b=(f&&S.boxOf(f))||S.box;"
    "o.push({i:i,W:S.W,H:S.H,framed:!!f,box:px(S.box),focus:px(b)});}return o;})()")
for _w, _h in SIZES:
    plan("framed%dx%d" % (_w, _h), [{"url": TSTUDIO % ("_t_framed", _w, _h), "wait": "window.k3ready", "settle": 600,
                                     "probe": J % FRAMED_PROBE}], "--w=%d" % (_w + 40), "--h=%d" % (_h + 40))

# ---------------------------------------------------------------- placement: a label on its part, nothing floating (Gas Basic review:
# a dot in the air above the meter, a dot on a see-through copy, a loose hose end, a cylinder hanging beside the towers, a vapour cloud
# with no tank round it)
PLACED = os.path.join(TMP, "_t_placed.kit3d.json")
PLACE = J % "(function(){k3.hold(1);return k3.placement();})()"
plan("placed", [{"url": TSTUDIO % ("_t_placed", 1000, 620), "wait": "window.k3ready", "settle": 600, "probe": PLACE},
                {"do": "k3.step(1)", "settle": 1200, "probe": PLACE}], "--w=1040", "--h=660")

# every run at once, each its own browser; the computer's pool (browser_slots.mjs) holds them to its slots
with open(PLACED, "w", encoding="utf-8") as f:
    json.dump({"label": "test: what stands where", "units": "m", "view": {"az": 20, "el": 25},
               "parts": [{"id": "floor", "type": "box", "size": [14, 0.2, 9], "at": [0, -0.1, 0]},
                         {"id": "crate", "type": "box", "size": [1, 1, 1], "at": [0, 0.5, 0]},
                         {"id": "floater", "type": "box", "size": [1, 1, 1], "at": [3, 3, 0]},
                         {"id": "ghosty", "type": "box", "size": [1, 1, 1], "at": [-3, 0.5, 0]},
                         {"id": "h", "type": "hose", "r": 0.08, "path": [[0.5, 0.5, 0], [2, 0.4, 1], [2.5, 1.6, 1.5]]},
                         {"id": "tank", "type": "tank_c", "at": [3, 2.5, -3], "r": 1.2, "len": 4, "cut": True, "base": -2.5},
                         {"id": "held", "type": "gas", "kind": "spread", "at": [3, 2.0, -3], "area": [-1, -0.6, 1, 0.6]},
                         {"id": "loose", "type": "gas", "kind": "rise", "at": [-4, 4, -3], "to": 1, "area": [-0.6, -0.6, 0.6, 0.6]}],
               "labels": [{"part": "crate", "text": "On the crate"}, {"part": "crate", "text": "In the air", "at": [0, 3.2, 0]},
                          {"part": "ghosty", "text": "Ghost"}],
               "steps": [{"state": {"held.on": 1, "loose.on": 1}}, {"state": {"ghosty.ghost": 1}, "labels": ["ghosty"]}]}, f)
with open(FRAMED, "w", encoding="utf-8") as f:
    json.dump({"label": "test: a tank and a valve, steps with hand-set distances", "units": "m",
               "view": {"az": 30, "el": 22, "fill": 1.5},
               "parts": [{"id": "tank", "type": "tank_c", "at": [0, 3, 0], "r": 3, "len": 12, "head": 1.5},
                         {"id": "valve", "type": "valve", "at": [9, 2, 0]}],
               "steps": [{}, {"view": {"zoom": 0.35}}, {"view": {"zoom": 2.6}},
                         {"view": {"frame": ["valve"], "target": [30, 0, 0]}},
                         {"view": {"frame": ["tank"], "zoom": 0.3, "fill": 1.8}}, {"view": {"fill": 0.3, "az": 80}}]}, f)
with open(GROUND, "w", encoding="utf-8") as f:
    json.dump({"label": "test: a tank standing on nothing", "units": "m",
               "parts": [{"id": "tank", "type": "tank_c", "at": [0, 5, 0], "r": 3, "len": 10, "head": 1.5}]}, f)
try:
    with concurrent.futures.ThreadPoolExecutor(max_workers=len(PLANS)) as ex:
        futures = {name: ex.submit(run, shots, *args) for name, (shots, args) in PLANS.items()}
        R = {name: fu.result() for name, fu in futures.items()}
finally:
    shutil.rmtree(TMP, ignore_errors=True)

r = R["placed"]
a, b = (x.get("probe") or {} for x in r)
off = {l["text"]: l["fault"] for l in a.get("labels") or []}
check("placement: a label on its part passes; one whose dot is in the air above it fails as 'air'",
      "On the crate" not in off and off.get("In the air") == "air" and "On the crate" in [l["text"] for l in a.get("checked") or []], a)
check("placement: a box hanging in the air stands on nothing; the floor, the crate and the hose that touches it do not",
      [u["part"] for u in a.get("unsupported") or [] if u["fault"] == "floats"] == ["floater"], a.get("unsupported"))
check("placement: the hose's free end meets nothing (a loose end), its other end on the crate is fine",
      len([u for u in a.get("unsupported") or [] if u["fault"] == "loose_end" and u["part"] == "h"]) == 1, a.get("unsupported"))
check("placement: gas hanging in the open fails, gas inside the cut tank does not",
      [e["part"] for e in a.get("effects") or []] == ["loose"], a.get("effects"))
check("placement: a label on a part turned see-through lands only on a ghost copy",
      [(l["text"], l["fault"]) for l in b.get("labels") or []] == [("Ghost", "ghost")], (b, r[1].get("errors")))

for _w, _h in SIZES:
    for s in (R["framed%dx%d" % (_w, _h)][0].get("probe") or [{"i": "no answer"}]):
        if "focus" not in s:
            check("framed %dx%d: the scene answered" % (_w, _h), False, s)
            continue
        W, H = s["W"], s["H"]
        for what, b in (("focus", s["focus"]),) + ((("box", s["box"]),) if not s["framed"] else ()):
            inside = b[0] >= -1 and b[1] >= -1 and b[2] <= W + 1 and b[3] <= H + 1
            check("framed %dx%d step %d: the %s stays inside the panel" % (_w, _h, s["i"], what), inside, (b, W, H))
        share = max((s["focus"][2] - s["focus"][0]) / W, (s["focus"][3] - s["focus"][1]) / H)
        check("framed %dx%d step %d: the picture fills >= %d %% of the panel (%d %%)" % (_w, _h, s["i"], FRAME_MIN * 100, share * 100),
              share >= FRAME_MIN, round(share, 2))

r = R["m01"]
a = r[0].get("probe") or {}
check("M01 builds with no warning and no page error", a.get("ok") and not a.get("warn") and not r[0].get("errors"), r[0])
check("M01 has its parts and sub-parts", set(["tank", "tcs", "fpr", "er", "pipe", "inner", "annulus", "outer", "lng"]) <= set(a.get("parts") or []), a.get("parts"))
check("M01 is merged to few draw calls (< 120)", 0 < (a.get("calls") or 0) < 120, a.get("calls"))
check("M01 has the hand-made scene's detail (> 10,000 triangles)", (a.get("triangles") or a.get("tri") or 0) > 10000, a.get("tri"))
check("M01 fills its box (>= 80 % of the width)", (a.get("fill") or {}).get("w", 0) >= 0.8, a.get("fill"))
check("M01 labels stand on their parts", a.get("off") == [], a.get("off"))
check("M01 labels touch nothing (each other, the controls, the box edge)", a.get("over") == [], a.get("over"))
check("M01 shows its 7+ labels", len(a.get("shown") or []) >= 7, a.get("shown"))
b = r[1].get("probe") or {}
check("step 2: the pipe is cut open", (b.get("states") or {}).get("pipe.cut") == 1, b.get("states"))
check("step 2: the cut pipe's own labels show", "Inner pipe: gas" in (b.get("shown") or []), b.get("shown"))
check("step 2: the control that cuts the pipe shows pressed", b.get("btn") == "true", b.get("btn"))
check("step 2: the labels stand on their parts and touch nothing", b.get("off") == [] and b.get("over") == [], (b.get("off"), b.get("over")))
c = r[2].get("probe") or {}
check("back to step 1: the pipe closed, its inner labels gone", (c.get("states") or {}).get("pipe.cut") == 0 and "Inner pipe: gas" not in (c.get("shown") or []), c)
d = r[3].get("probe") or {}
check("a label selects its part (outside a deck: the kit's own button)", d.get("sel") == "tank" and "k3-hl" in (d.get("hl") or "")
      and d.get("pressed") == "true" and d.get("role") == "button", d)
check("the selected part is framed (the camera moves in)", (d.get("view") or {}).get("zoom", 1) < 0.9, d.get("view"))
e = r[4].get("probe") or {}
check("the label again lets it go", e.get("sel") is None and abs((e.get("view") or {}).get("zoom", 0) - 1) < 0.02, e)
f = r[5].get("probe") or {}
check("a tap on the tank selects the tank (or its liquid)", f.get("sel") in ("tank", "lng"), f.get("sel"))
g, h = r[6].get("probe") or {}, r[7].get("probe") or {}
check("the Labels button hides every label (the class names the parts)", g.get("n") == 0 and g.get("pressed") == "false", g)
check("the Labels button again shows them", h.get("n", 0) >= 7 and h.get("pressed") == "true", h)

r = R["framing"]
for i, what in enumerate(("a small slide column 690 x 418", "a portrait box 600 x 800")):
    a = r[i].get("probe") or {}
    check("framing in %s: the hull fills the width (>= 75 %%)" % what, (a.get("fill") or {}).get("w", 0) >= 0.75, a.get("fill"))
    check("framing in %s: labels on their parts, touching nothing" % what, a.get("off") == [] and a.get("over") == [], (a.get("off"), a.get("over")))

r = R["fs"]
a, b, c = (x.get("probe") or {} for x in r)
check("outside a deck the scene has a 44 px Full screen button", a.get("btn") and a.get("w", 0) >= 44 and a.get("h", 0) >= 44, a)
check("Full screen: the scene fills the window and redraws at that size", b.get("w", 0) >= 1270 and (b.get("size") or [0])[0] >= 1270
      and b.get("pressed") == "true", b)
check("Full screen: the labels still touch nothing", b.get("over") == [], b.get("over"))
check("the button again leaves full screen", (c.get("size") or [0])[0] == 800 and c.get("pressed") == "false", c)

r = R["catalogue"]
a, b = (x.get("probe") or {} for x in r)
check("the catalogue builds every part with no warning and no page error", not a.get("warn") and not r[0].get("errors") and not r[1].get("errors"),
      (a.get("warn"), r[0].get("errors"), r[1].get("errors")))
check("the catalogue has one of every part type the kit defines", set(a.get("all") or ["?"]) <= set(a.get("types") or []),
      sorted(set(a.get("all") or []) - set(a.get("types") or [])))
check("every part draws something (a box to frame)", a.get("empty") == [], a.get("empty"))
check("every state a step sets arrives (cut, open, alarm, shut, gas, flow)", all(b.get(k) == 1 for k in
      ("pipe_dw.cut", "tcs.open", "detector.alarm", "valve_act.shut", "gas.on", "plume.on", "flow.on", "relief.open", "tank_c.ghost")), b)

r = R["deck"]
a, b, c, d, e = (x.get("probe") or {} for x in r[1:])
ahead = r[0].get("probe") or {}
check("in a deck: a scene built ahead draws none of its label boxes until it is shown (none stacked on one spot)",
      ahead.get("n", 0) > 0 and ahead.get("drawn") == 0, ahead)
check("in a deck: the scene is built ahead on the slide before and draws on entering", a.get("active") == "s2" and a.get("first") and a.get("prepared"), a)
check("in a deck: the labels are wired to the deck (GB3D.wire) and the box has the deck's Full screen button", a.get("wired") and a.get("fs"), a)
check("in a deck: step 1 lights the slide's line 1", a.get("step") == 0 and "cur" in (a.get("line1") or ""), a)
check("in a deck: Next walks the scene's step - the pipe cut, line 2 lit, the slide kept", b.get("active") == "s2" and b.get("step") == 1
      and b.get("cut") == 1 and "cur" in (b.get("line2") or ""), b)
check("in a deck: a label is the deck's button for its part", c.get("sel") == "tank" and c.get("pressed") == "true" and c.get("role") == "button", c)
check("in a deck: Next after the last step turns the slide", d == "s3", d)
check("in a deck: Back returns to the scene", e.get("active") == "s2", e)
check("in a deck: no page error", not any(x.get("errors") for x in r), [x.get("errors") for x in r])

r = R["ask5"]
seq5 = [(x.get("probe") or {}).get("step") for x in r]
check("in a deck: five lines, six scene steps (the first with no line) and a question - every scene step 1 to 5 gets its own Next, the "
      "question on the last view (Gas Basic M17 s07)", all(n in seq5 for n in (1, 2, 3, 4, 5)) and seq5[-1] == 5 and seq5 == sorted(seq5), seq5)

r = R["ask"]
seq = [(x.get("probe") or {}).get("step") for x in r]
check("in a deck: four lines, four scene steps and a question - each Next shows its own step (0, 1, 2, 3), the question on the last view "
      "(Gas Basic M11 s05b: the fourth step was never shown alone)", seq == [0, 1, 2, 3, 3], seq)
check("in a deck: the fourth line is lit with its step, the question after it",
      (r[3].get("probe") or {}).get("cur") == "3" and "4" in ((r[4].get("probe") or {}).get("cur") or ""), [(x.get("probe") or {}).get("cur") for x in r])

for (_w, _h), (_k, _what) in ((s, k) for s in SIZES for k in (("side", "a picture side on the right"), ("stage", "a figure-stage slide"))):
    a = R["%s%dx%d" % (_k, _w, _h)][0]
    p = a.get("probe") or {}
    check("in a deck at %dx%d: a scene in " % (_w, _h) + _what + " keeps its buttons clear of each other, the Full screen button and the deck's Back and Next",
          p.get("n", 0) >= 2 and p.get("under") == [] and not a.get("errors"), a)
    floor = 20 if _w >= 1920 else 18
    check("in a deck at %dx%d: " % (_w, _h) + _what + " has labels no smaller than %d px, none run out of the stage" % floor,
          p.get("pills", 0) >= 1 and p.get("minfont", 0) >= floor and p.get("cut") == [], p)

r = R["nogl"]
a = r[0].get("probe") or {}
check("without WebGL the scene says it cannot show, with no page error", a.get("ok") is False and "not available" in a.get("msg", "")
      and not r[0].get("errors"), r[0])

r = R["ground"]
pb = r[4].get("probe") or {}
check("2.70.0 the pixel budget on a 2x screen: a slide's box keeps 2x, full screen 1280 x 800 is drawn at 1.5x",
      pb.get("box") == 2 and pb.get("full") == 1.5, pb)
a, b, c, d = [x.get("probe") or {} for x in r[:4]]
check("a model with no floor stands on a soft ground shadow", a.get("ok") and a.get("g") and a.get("vis"), (a, r[0].get("errors")))
check("a model with its own deck or floor gets no second ground", not b.get("vis"), b)
check("a slow screen (frames of 60 ms) is drawn one step less sharp: 2 -> 1.5", c.get("dpr") == 1.5, c)
check("a fast screen (frames of 16 ms) keeps its sharpness", d.get("dpr") == 2, d)
pl = r[5].get("probe") or {}
la = pl.get("after") or {}
check("2.75.2 a slow screen at 1.5x (frames of 40 ms) goes lite before it loses sharpness, and the device is remembered",
      pl.get("before") is False and la.get("lite") is True and la.get("dpr") == 1.5 and not la.get("env") and not la.get("sh")
      and la.get("mem") == "1", pl)

r = R["edge"]
ed = r[0].get("probe") or {}
check("a label whose point is just above the picture is hidden, not cut at the box's edge (the factory trial: a step that "
      "framed one tank left its neighbour's name cut off)", ed.get("text") and ed.get("shown") is False, (ed, r[0].get("errors")))

# ---------------------------------------------------------------- every example spec passes the checker
specs = sorted(glob.glob(os.path.join(KIT, "examples", "*.kit3d.json")))
p = subprocess.run([sys.executable, "-I", os.path.join(HERE, "check_kit3d.py"), "spec"] + specs, capture_output=True, text=True)
check("check_kit3d.py passes every example (%d)" % len(specs), p.returncode == 0, p.stdout[-400:])

srv.shutdown()
print()
print("ALL PASS" if not FAILS else "%d FAILED: %s" % (len(FAILS), "; ".join(FAILS)))
sys.exit(1 if FAILS else 0)
