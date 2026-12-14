# -*- coding: utf-8 -*-
"""test_audit_labels - labels readable on photos, on 3D models, at every step and part-way through it (Law 5).

    python test_audit_labels.py

Opens measure/fixtures/labels_photo.html and labels_midstep.html in headless Chrome or Edge (--dump-dom), and two
3D-kit scenes (course-visuals/kit3d/scripts/fixtures/pins_*.kit3d.json) through shot3d.mjs, and reads what
audit_labels.js found. Skips, and says so, when no Chrome or Edge (or no Node) is installed. Pinned:
  * a light label on a light region of a photo is found, with the ratio and the fix; the same label on a dark region, on
    its own plate, or with a halo is silent; so is the svg version of each (a photo drawn by <image>);
  * a label whose box lies on its pin (data-anchor) is found;
  * a label that crosses another one only part-way through a step is found at 50 %, though both ends of the step are clear
    (the figure walk), and the label that never meets another is silent;
  * 3D: two pins that meet only when the model is turned +45 / -45 degrees are found there and not at the default orbit; the
    kit's own label placing keeps them apart; a pin over the slide's words is found; a pin whose plate lets the model
    through, over a light model, fails readability and the kit's navy plate does not;
  * 3D: a pin whose point lies behind the model is dimmed by the kit (occluded) and its neighbour on the front is not; turned
    to the back the same pin is clear; two pins that meet only half-way through a step are found at that frame.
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
FIX = HERE.parent / "fixtures"
SKILLS = HERE.parents[2]
SHOT = SKILLS / "course-visuals" / "kit3d" / "scripts" / "shot3d.mjs"
sys.path.insert(0, str(HERE))
from test_audit_drawing import browser, page_out, check, PASS, FAIL  # noqa: E402

exe = browser()
if not exe:
    print("SKIP no Chrome or Edge installed")
    sys.exit(0)
prof = tempfile.mkdtemp(prefix="test_audit_labels_")

# ---------------------------------------------------------------- 1 labels on a photo
r = page_out(exe, FIX / "labels_photo.html", os.path.join(prof, "a")) or {}
found = {(f["check"], f["sel"]) for f in r.get("findings", [])}
bad = [f for f in r.get("findings", []) if f["sel"] == "span#light-bad"]
check("1 a light label on a light region of the photo is found", ("label on photo", "span#light-bad") in found, r)
check("1 the finding gives the ratio under 4.5 and names the fix",
      bool(bad) and bad[0]["ratio"] < 4.5 and "solid or halo background" in bad[0]["detail"] and "clear space" in bad[0]["detail"], bad)
check("1 the same words on the dark region, on a plate, with a halo are silent",
      not ({"span#dark-ok", "span#plate-ok", "span#halo-ok"} & {s for _, s in found}), r)
check("1 an svg label on a light part of an <image> photo is found; on the dark part and on a plate it is silent",
      ("label on photo", "text#svg-bad") in found and not ({"text#svg-ok", "text#svg-plate"} & {s for _, s in found}), r)
check("1 a label whose box lies on the pin it names is found",
      ("label covers its part", "span#covers") in found and ("label on photo", "span#covers") not in found, r)
check("1 the photo's pixels were read (nothing left unread)", r.get("skipped") == 0, r)

# ---------------------------------------------------------------- 3 every step, part-way through
m = page_out(exe, FIX / "labels_midstep.html", os.path.join(prof, "b")) or {}
mid = [f for f in m.get("findings", []) if f["check"] == "label over label"]
check("3 both ends of the step are clear (the old end-of-step view sees nothing)", m.get("ends") == [0, 0], m)
check("3 the label that crosses another label part-way through the step is found, with the frame it was seen at",
      len(mid) == 1 and mid[0]["step"] == 1 and 0 < mid[0]["phase"] < 1 and {mid[0]["sel"], mid[0]["other"]} == {"span#a", "span#b"}, m)
check("3 the label that never meets another is silent", not any("span#c" in (f.get("sel"), f.get("other")) for f in m.get("findings", [])), m)
check("3 every step was walked at 25 / 50 / 75 % and at its end", m.get("frames") == 5, m)       # step 0 once, step 1 four frames

# ---------------------------------------------------------------- 2 pins on a 3D model (shot3d, a hidden Chrome with WebGL)
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


class Server(http.server.ThreadingHTTPServer):
    def handle_error(self, request, client_address):
        pass


def run3d(plan):
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as f:
        json.dump(plan, f)
    try:
        p = subprocess.run(["node", str(SHOT), f.name, "--w=1280", "--h=720"], capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=400)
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


try:
    have_node = subprocess.run(["node", "--version"], capture_output=True).returncode == 0
except OSError:
    have_node = False
if not have_node:
    print("SKIP the 3D checks: no Node")
else:
    srv = Server(("127.0.0.1", 0), functools.partial(Quiet, directory=str(SKILLS)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    BASE = "http://127.0.0.1:%d/course-visuals/kit3d/studio3d.html?w=1280&h=720&spec=scripts/fixtures/" % srv.server_address[1]
    LOAD = ("(function(){var s=document.createElement('script');s.src='/course-module-ux/measure/scripts/audit_labels.js';"
            "document.head.appendChild(s);var st=document.getElementById('stage');st.setAttribute('data-kit3d','');st.__k3=k3;})()")
    # every frame of the scene: [check, orbit, step, phase, text]
    WALK = ("JSON.stringify((function(){var o=[];AuditLabels.walk(document,function(f){if(f.kind!=='3d')return;"
            "AuditLabels.pins3d(f.api,'t').forEach(function(x){o.push([x.check,f.orbit,f.step,f.phase,x.text,x.other||x.otherText||''])})});return o})())")
    NOSETTLE = "k3.scene.settle=function(){}"
    plan = [
        {"url": BASE + "pins_overlap.kit3d.json", "wait": "window.k3ready", "do": LOAD, "settle": 600},
        {"probe": WALK, "settle": 100},                                                  # the kit's own placing
        {"do": NOSETTLE, "settle": 100, "probe": WALK},                                  # no placing: what the audit has to catch
        {"do": ["(function(){var p=document.createElement('p');p.id='deckword';p.textContent='Deck words';"
                "p.style.cssText='position:absolute;left:0;top:0;margin:0;font-size:30px';document.body.appendChild(p);"
                "var l=k3.scene.labels[0].pill.getBoundingClientRect();p.style.left=l.left+'px';p.style.top=l.top+'px'})()"],
         "settle": 200, "probe": WALK},
        {"url": BASE + "pins_overlap.kit3d.json", "wait": "window.k3ready", "do": [LOAD, NOSETTLE], "settle": 600},
        {"do": ["document.head.insertAdjacentHTML('beforeend','<style>.k3-pill{background:rgba(255,255,255,.15)!important;color:#fff!important}</style>')"],
         "settle": 200, "probe": WALK},
        {"url": BASE + "pins_occluded.kit3d.json", "wait": "window.k3ready", "do": LOAD, "settle": 600,
         "probe": "JSON.stringify((function(){k3.render();return k3.info().labels.map(function(l){return [l.text,l.shown,l.occluded]})})())"},
        {"do": "k3.orbit(180,0)", "settle": 300,
         "probe": "JSON.stringify((function(){return k3.info().labels.map(function(l){return [l.text,l.shown,l.occluded]})})())"},
    ]
    R = run3d(plan)
    errs = [x.get("errors") for x in R if x.get("errors")]
    kit, nosettle, deck, _, light, occ0, occ180 = R[1], R[2], R[3], R[4], R[5], R[6], R[7]
    kp = kit.get("probe") or []
    ns = nosettle.get("probe") or []
    pp = [f for f in ns if f[0] == "pin over pin"]
    check("2 the kit's own label placing keeps two pins apart at every step, orbit and frame", kp == [] and not kit.get("error"), kit)
    check("2 with no placing, pins that meet only when the model is turned are found at +45 or -45, not at the default orbit",
          any(f[1] in (45, -45) and f[2] == 0 and f[3] == 1 for f in pp) and not any(f[1] == 0 and f[2] == 0 for f in pp), ns)
    check("2 two pins that meet only half-way through a step are found at that frame (and not at its ends)",
          any(f[2] == 1 and f[1] == 0 and 0 < f[3] < 1 for f in pp) and not any(f[2] == 1 and f[1] == 0 and f[3] == 1 for f in pp), ns)
    dp = deck.get("probe") or []
    check("2 a pin over the slide's words is found", any(f[0] == "pin over text" for f in dp), dp)
    lp = light.get("probe") or []
    check("2 a pin whose plate lets a light model through fails readability; the kit's navy plate does not",
          any(f[0] == "pin unreadable" for f in lp) and not any(f[0] == "pin unreadable" for f in ns), lp)
    o0 = {t: (s, o) for t, s, o in (occ0.get("probe") or [])}
    o1 = {t: (s, o) for t, s, o in (occ180.get("probe") or [])}
    check("2 a pin whose point lies behind the model is occluded (dimmed); the pin on the front of the wall is not",
          o0.get("Hidden valve") == (True, True) and o0.get("Wall") == (True, False), occ0)
    check("2 turned to the back, the same pin is in front and not occluded", o1.get("Hidden valve") == (True, False), occ180)
    check("2 no page error in the 3D runs", not errs, errs)
    srv.shutdown()

print("\n%d passed, %d failed" % (len(PASS), len(FAIL)))
sys.exit(1 if FAIL else 0)
