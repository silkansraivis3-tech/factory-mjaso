#!/usr/bin/env python3
"""test_kit3d_parts.py - a still of every batch-4 kit part's example scene in a hidden browser, full light and lite:
does it build with no warning, stay within the tablet budget, stand on the floor, and put each label's anchor on the
part it names?

    python -I test_kit3d_parts.py [--out <folder>]      (--out keeps the stills, e.g. for a contact sheet)

Serves plugin/skills on a free local port and drives headless Chrome with shot3d.mjs. Needs Node and Chrome.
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

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.dirname(HERE)
SKILLS = os.path.dirname(os.path.dirname(KIT))
SHOT = os.path.join(HERE, "shot3d.mjs")
PARTS = ["worker", "scba_wearer", "cargo_manifold", "dew_point_meter", "jet_flame", "oxygen_resuscitator", "tank_c_section",
         "pressure_gauge", "loading_arm", "sea_surface", "jetty", "fire_monitor", "hydrant_station", "eyewash_shower",
         "rescue_tripod", "flange_leak", "lifeboat", "cargo_manifold_short"]
TYPE = {"cargo_manifold_short": "cargo_manifold"}     # an example of a part's other form: the type it shows
FLOATING_OK = {"sea_surface"}          # the sea lies at its own level, on nothing
TRI_MAX, CALLS_MAX = 30000, 60          # one part alone on a tablet (Lenovo Yoga Tab 11 holds 56-60 fps at about 3x this)
FAILS = []


def check(what, ok, detail=""):
    print(("PASS  " if ok else "FAIL  ") + what + ("" if ok else "  -> %s" % (detail,)))
    if not ok:
        FAILS.append(what)


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


class Server(http.server.ThreadingHTTPServer):
    def handle_error(self, request, client_address):
        pass


# in the page: the scene's report, each label's anchor against its part's box, and the lowest point of each part of
# the given type; then the same spec built again in lite light
PROBE = r"""JSON.stringify((function (k, type) {
  var i = k.info(), S = k.scene, bad = [], low = [], P = S.parts;
  S.labels.forEach(function (l) {
    var p = P[l.key]; if (!p) { bad.push(l.text + ': no part'); return; }
    if (p.box.isEmpty()) { bad.push(l.text + ': empty'); return; }
    var a = p.anchors.label; if (!a) { bad.push(l.text + ': no anchor'); return; }
    var b = p.box.clone().expandByScalar(0.05 + 0.02 * p.box.getSize(new THREE.Vector3()).length());
    if (!b.containsPoint(new THREE.Vector3(a[0], a[1], a[2]))) bad.push(l.text + ': anchor off its part');
  });
  Object.keys(P).forEach(function (id) { if (P[id].type === type && !P[id].parent) low.push([id, P[id].box.min.y]); });
  return {ok: i.ok, warn: i.warnings, tri: i.triangles, calls: i.calls, bad: bad, low: low, ats: S.spec.parts.filter(function (q) { return q.type === type; }).map(function (q) { return (q.at || [0, 0, 0])[1]; })};
})(%s, %s))"""
LITE = r"""(function () { var x = new XMLHttpRequest(); x.open('GET', '%s', false); x.send(); var s = JSON.parse(x.responseText); s.light = 'lite';
  var d = document.createElement('div'); d.style.cssText = 'position:absolute;left:0;top:0;width:640px;height:420px'; document.body.appendChild(d);
  window.k3l = KIT3D.mount(d, s); })()"""


def main():
    out = None
    if "--out" in sys.argv:
        out = sys.argv[sys.argv.index("--out") + 1]
        os.makedirs(out, exist_ok=True)
    srv = Server(("127.0.0.1", 0), functools.partial(Quiet, directory=SKILLS))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = "http://127.0.0.1:%d/course-visuals/kit3d/" % srv.server_address[1]
    tmp = tempfile.mkdtemp()
    plan = []
    for part in PARTS:
        spec = "examples/kit_%s.kit3d.json" % part
        plan.append({"url": base + "studio3d.html?spec=%s&w=960&h=640&still=1" % spec, "wait": "window.k3ready", "settle": 1200,
                     "out": os.path.join(out or tmp, part + ".png"), "probe": PROBE % ("k3", json.dumps(TYPE.get(part, part)))})
        plan.append({"do": LITE % (base + spec), "settle": 600, "probe": PROBE % ("k3l", json.dumps(TYPE.get(part, part)))})
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as f:
        json.dump(plan, f)
    try:
        p = subprocess.run(["node", SHOT, f.name, "--w=960", "--h=640"], capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=900)
    finally:
        os.remove(f.name)
        srv.shutdown()
    res = []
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
        res.append(r)
    check("every shot taken (%d)" % len(plan), len(res) == len(plan) and p.returncode == 0, (p.returncode, p.stderr[-300:]))
    for n, part in enumerate(PARTS):
        full = (res[2 * n] if 2 * n < len(res) else {}).get("probe") or {}
        lite = (res[2 * n + 1] if 2 * n + 1 < len(res) else {}).get("probe") or {}
        errs = [(res[j].get("errors") if j < len(res) else "missing") for j in (2 * n, 2 * n + 1)]
        check("%s: builds with no warning and no page error, full and lite" % part,
              full.get("ok") and lite.get("ok") and not full.get("warn") and not lite.get("warn") and not any(errs), (full.get("warn"), lite.get("warn"), errs))
        check("%s: within the tablet budget (%s triangles, %s draws)" % (part, full.get("tri"), full.get("calls")),
              0 < (full.get("tri") or 0) <= TRI_MAX and 0 < (full.get("calls") or 0) <= CALLS_MAX, full)
        check("%s: every label's anchor is on the part it names" % part, full.get("bad") == [], full.get("bad"))
        if part not in FLOATING_OK:
            low, ats = full.get("low") or [], full.get("ats") or []
            check("%s: stands on what it is placed on (its lowest point at or under its 'at')" % part,
                  low and all(lo[1] <= a + 0.06 for lo, a in zip(low, ats)), (low, ats))
    print()
    print("ALL PASS" if not FAILS else "%d FAILED: %s" % (len(FAILS), "; ".join(FAILS)))
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
