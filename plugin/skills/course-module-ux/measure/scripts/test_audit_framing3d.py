# -*- coding: utf-8 -*-
"""test_audit_framing3d - a 3D scene must be drawn whole inside its panel and large enough, at every size of the build.

    python -I test_audit_framing3d.py

  1  the probe on one scene in the studio, at the build's four sizes (1280x800, 1024x768, 1280x720, 1920x1080):
     the kit's own camera passes at every step; a camera that crops (fit asked for 2.2x the room) is found with "crosses the
     panel edge" and its numbers; a camera that leaves the model small (0.3x) is found with "fills only"
  2  run_audits.py: the probe is one of its PROBES; a deck whose camera crops fails it at both sizes, naming the slide, the
     step and the numbers; the same deck unspoilt passes
Skips, and says so, with no Node or no Chrome / Edge.
"""
from __future__ import annotations

import functools
import http.server
import json
import os
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = Path(__file__).resolve().parent
SKILLS = HERE.parents[2]
KIT3D = SKILLS / "course-visuals" / "kit3d"
SHOT = KIT3D / "scripts" / "shot3d.mjs"
SIZES = ((1280, 800), (1024, 768), (1280, 720), (1920, 1080))
sys.path.insert(0, str(HERE))
from test_audit_drawing import browser, check, PASS, FAIL  # noqa: E402
import run_audits as ra  # noqa: E402

exe = browser()
try:
    have_node = subprocess.run(["node", "--version"], capture_output=True).returncode == 0
except OSError:
    have_node = False
if not exe or not have_node:
    print("SKIP no Chrome or Edge, or no Node")
    sys.exit(0)

check("0 run_audits.py runs the framing probe", any(n == "framing3d" and js == "audit_framing3d.js" for n, js, _ in ra.PROBES), ra.PROBES)


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


class Server(http.server.ThreadingHTTPServer):
    def handle_error(self, request, client_address):
        pass


def run3d(plan, w, h):
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as f:
        json.dump(plan, f)
    try:
        p = subprocess.run(["node", str(SHOT), f.name, "--w=%d" % (w + 40), "--h=%d" % (h + 40)], capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=400)
    finally:
        os.remove(f.name)
    out = []
    for line in p.stdout.splitlines():
        try:
            x = json.loads(line)
        except ValueError:
            continue
        if isinstance(x.get("probe"), str):
            try:
                x["probe"] = json.loads(x["probe"])
            except ValueError:
                pass
        out.append(x)
    return out + [{"error": "no answer: " + (p.stderr or p.stdout)[-300:]}] * (len(plan) - len(out))


srv = Server(("127.0.0.1", 0), functools.partial(Quiet, directory=str(SKILLS)))
threading.Thread(target=srv.serve_forever, daemon=True).start()
BASE = "http://127.0.0.1:%d/course-visuals/kit3d/studio3d.html?spec=scripts/fixtures/pins_overlap.kit3d.json" % srv.server_address[1]
LOAD = ("(function(){var s=document.createElement('script');s.src='/course-module-ux/measure/scripts/audit_framing3d.js';"
        "document.head.appendChild(s);var st=document.getElementById('stage');st.setAttribute('data-kit3d','');st.__k3=k3;})()")
WALK = "JSON.stringify(AuditFraming3d.scene(k3,'t').map(function(x){return [x.step,x.detail]}))"
# the fit asked for more or less room than it has: what a hand-set camera does
CROP = "(function(){var S=k3.scene,f=S.fit;S.fit=function(b,a,e,fl){return f.call(S,b,a,e,fl*2.2);};S.homeFit();S.goStep(S.step,true);})()"
SMALL = "(function(){var S=k3.scene,f=S.fit;S.fit=function(b,a,e,fl){return f.call(S,b,a,e,fl*0.3);};S.homeFit();S.goStep(S.step,true);})()"

res = {}
for w, h in SIZES:
    plan = [{"url": BASE + "&w=%d&h=%d" % (w, h), "wait": "window.k3ready", "do": LOAD, "settle": 600},
            {"probe": WALK, "settle": 100},
            {"do": CROP, "settle": 200, "probe": WALK},
            {"url": BASE + "&w=%d&h=%d" % (w, h), "wait": "window.k3ready", "do": [LOAD, SMALL], "settle": 600, "probe": WALK}]
    res[(w, h)] = run3d(plan, w, h)
for (w, h), r in res.items():
    ok, crop, small = r[1].get("probe"), r[2].get("probe"), r[3].get("probe")
    errs = [x.get("errors") for x in r if x.get("errors")]
    check("1 %dx%d the kit's own camera frames every step whole and large enough" % (w, h), ok == [] and not errs, (ok, errs, r[1]))
    check("1 %dx%d a camera that crops is found, with the panel and the box in the finding" % (w, h),
          bool(crop) and any("crosses the panel edge" in x[1] and ("%d x %d" % (w, h)) in x[1] and "box [" in x[1] for x in crop), crop)
    check("1 %dx%d a camera that leaves the model small is found" % (w, h),
          bool(small) and any("fills only" in x[1] and "needs 45 %" in x[1] for x in small), small)
srv.shutdown()

# ---------------------------------------------------------------- 2 the whole probe in run_audits, on a deck
SIDE = KIT3D / "scripts" / "fixtures" / "deck_kit3d_side.html"
html = SIDE.read_text(encoding="utf-8")
SPOIL = ("<script>(function(){var P=THREE.PerspectiveCamera.prototype,u=P.updateProjectionMatrix;"
         "P.updateProjectionMatrix=function(){u.call(this);this.projectionMatrix.elements[0]*=2.5;this.projectionMatrix.elements[5]*=2.5;};})();</script>")
tag = '<script src="../../../../course-module-ui/templates/vendor/three.min.js"></script>'
assert tag in html
bad = SIDE.with_name("_t_framing_%d.html" % os.getpid())
bad.write_text(html.replace(tag, tag + SPOIL), encoding="utf-8")
offset = ra.frame_offset(exe)
try:
    for size in ((1280, 800), (1024, 768)):
        for label, deck, want in (("a deck with a camera that crops", bad, "FAIL"), ("the deck unspoilt", SIDE, "PASS")):
            got, err = ra.measure(exe, deck, size, 240000, offset)
            st, line, detail = ra.summarise("framing3d", (got or {}).get("framing3d") or {"ABORTED": err})
            if want == "FAIL":
                check("2 %dx%d %s fails the framing probe, naming the slide, the step and the numbers" % (size + (label,)),
                      st == "FAIL" and any(x.startswith("slide 1 (s1): 3D step ") and "panel" in x and "box [" in x for x in detail), (st, line, detail[:3]))
            else:
                check("2 %dx%d %s passes the framing probe and counts its scene and steps" % (size + (label,)),
                      st == "PASS" and "1 3D scene(s)" in line, (st, line, detail[:3]))
finally:
    if bad.exists():
        bad.unlink()

print("\n%d passed, %d failed" % (len(PASS), len(FAIL)))
sys.exit(1 if FAIL else 0)
