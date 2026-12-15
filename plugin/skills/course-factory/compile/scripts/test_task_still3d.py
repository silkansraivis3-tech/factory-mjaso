# -*- coding: utf-8 -*-
"""test_task_still3d - a task screen whose figure is a 3D-kit scene (.kit3d.json) shows a still PNG of it.

    python test_task_still3d.py

  * the figure compiles to an <img> of a PNG the build drew, not a refusal;
  * the picture carries no viewer button (the page it is drawn from hides them with &still=1);
  * a second build finds the picture by the hash of the scene and draws nothing.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

import kit3d_still as ks  # noqa: E402
import task_pages as tp  # noqa: E402

FAILS = []


def check(name, ok, detail=""):
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else " - %s" % (detail,)))
    if not ok:
        FAILS.append(name)


ex = os.path.join(ks.KIT, "examples")
spec_file = os.path.join(ex, sorted(f for f in os.listdir(ex) if f.endswith(".kit3d.json"))[0])
tmp = tempfile.mkdtemp(prefix="t3still-")
try:
    shutil.copy(spec_file, os.path.join(tmp, "s01.kit3d.json"))
    probs = []
    q = {"id": "q01", "mechanic": "show", "visual": "the scene"}
    fig = tp.figure_for(q, {"figure": "s01.kit3d.json", "alt": "the scene"}, tmp, None, probs, "q01", show_only=True)
    check("a task screen with a kit3d figure compiles", fig is not None and not probs, probs)
    html = fig.html(False) if fig else ""
    check("it shows an <img> of a PNG", '<img' in html and ".png" in html and "kit3d" not in html.replace("_still3d", ""), html)
    png = os.path.join(tmp, "assets", "img", "_still3d")
    files = os.listdir(png) if os.path.isdir(png) else []
    p = os.path.join(png, files[0]) if files else ""
    head = open(p, "rb").read(8) if p else b""
    check("the file is a PNG", head == b"\x89PNG\r\n\x1a\n", head)
    t0 = os.path.getmtime(p) if p else 0
    fig2 = tp.figure_for(q, {"figure": "s01.kit3d.json", "alt": "the scene"}, tmp, None, [], "q01", show_only=True)
    check("a rebuild keeps the picture (cached by the scene's hash)", fig2 is not None and os.path.getmtime(p) == t0 and len(os.listdir(png)) == 1)

    # no viewer button is visible on the page the still is drawn from
    spec = open(spec_file, encoding="utf-8").read()
    import base64, urllib.parse, http.server, threading
    h = lambda *a, **k: http.server.SimpleHTTPRequestHandler(*a, directory=ks.SKILLS, **k)  # noqa: E731
    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), lambda *a, **k: Q(*a, directory=ks.SKILLS, **k))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    qs = urllib.parse.urlencode({"spec": "data:application/json;base64," + base64.b64encode(spec.encode()).decode(), "w": 1280, "h": 720, "still": 1})
    url = "http://127.0.0.1:%d/course-visuals/kit3d/studio3d.html?%s" % (srv.server_address[1], qs)
    plan = os.path.join(tmp, "plan.json")
    json.dump([{"url": url, "wait": "window.k3ready", "settle": 600,
                "probe": "JSON.stringify([].filter.call(document.querySelectorAll('button'), function(b){return b.offsetParent !== null}).length)"}], open(plan, "w"))
    r = subprocess.run(["node", ks.SHOT, plan], capture_output=True, text=True, timeout=300)
    srv.shutdown()
    out = json.loads(r.stdout.strip().splitlines()[-1]) if r.stdout.strip() else {}
    check("no visible button in the still's page", out.get("probe") == "0", r.stdout + r.stderr)
finally:
    shutil.rmtree(tmp, ignore_errors=True)

print("\n%d failed" % len(FAILS) if FAILS else "\nall passed")
sys.exit(1 if FAILS else 0)
