# -*- coding: utf-8 -*-
"""kit3d_still - a still PNG of a 3D-kit scene (.kit3d.json), for a task screen that may show only a picture.

    still_png(spec_text, mdir, parts_path=None) -> (relative path from the module folder, "")  or  ("", reason)

The picture is the scene itself - its own camera, frame and labels - drawn by the kit's still renderer
(course-visuals/kit3d/scripts/shot3d.mjs) from studio3d.html with &still=1, which leaves out the viewer's buttons and
caption. It is kept in assets/img/still3d/ under the hash of the scene, the kit's files and the size, so a rebuild with
nothing changed draws nothing.
"""
from __future__ import annotations

import base64
import hashlib
import http.server
import io
import json
import os
import shutil
import subprocess
import tempfile
import threading
import urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
SKILLS = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
KIT = os.path.join(SKILLS, "course-visuals", "kit3d")
SHOT = os.path.join(KIT, "scripts", "shot3d.mjs")
OUT_DIR = "assets/img/still3d"                  # the stills a page shows: no underscore - the classroom's importer skips a folder that starts with one
CACHE_DIR = "assets/img/_still3d"               # what only the build reads: the tap boxes beside a still, and stills made before 3.4.15
W, H = 1280, 720


def _kit_hash(parts_text):
    h = hashlib.sha256()
    for f in (os.path.join(KIT, "kit3d.js"), os.path.join(KIT, "kit3d.css"), os.path.join(KIT, "studio3d.html"), SHOT):
        with open(f, "rb") as fh:
            h.update(fh.read())
    h.update(parts_text.encode("utf-8"))
    return h


def still_name(spec_text, parts_text="", tap=False):
    h = _kit_hash(parts_text)
    h.update(spec_text.encode("utf-8"))
    h.update(("%dx%d%s" % (W, H, "tap" if tap else "")).encode())
    return "k3_%s.png" % h.hexdigest()[:16]


class _Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


BOXES_JS = ("JSON.stringify({size: [k3.scene.W, k3.scene.H], boxes: k3.info().parts.map(function (id) {"
            " var b = k3.scene.boxOf([id]); return [id, b ? k3.scene.screenBox(b) : null]; })})")


def _sidecar(mdir, rel):
    """where the tap boxes of the still `rel` are kept (the internal folder, never shipped)"""
    return os.path.join(mdir, CACHE_DIR.replace("/", os.sep), os.path.basename(rel)[:-4] + ".json")


def still_boxes(mdir, rel):
    """{part id: [left, top, width, height] in % of the still} of a tap still (still_png tap=True), {} when none"""
    try:
        with io.open(_sidecar(mdir, rel), encoding="utf-8") as fh:
            d = json.load(fh)
    except (OSError, ValueError):
        return {}
    w, h = d["size"]
    out = {}
    for pid, b in d["boxes"]:
        if b and all(abs(v) < 1e6 for v in b):
            x0, y0, x1, y1 = max(b[0], 0), max(b[1], 0), min(b[2], w), min(b[3], h)
            if x1 - x0 >= 4 and y1 - y0 >= 4:
                out[pid] = [round(100.0 * x0 / w, 2), round(100.0 * y0 / h, 2), round(100.0 * (x1 - x0) / w, 2), round(100.0 * (y1 - y0) / h, 2)]
    return out


def still_png(spec_text, mdir, parts_path=None, tap=False):
    """tap: a still with no labels, and the screen box of every tappable part kept beside it (still_boxes)"""
    parts_text = ""
    if parts_path and os.path.isfile(parts_path):
        with io.open(parts_path, encoding="utf-8") as fh:
            parts_text = fh.read()
    name = still_name(spec_text, parts_text, tap)
    rel = "%s/%s" % (OUT_DIR, name)
    out = os.path.join(mdir, rel.replace("/", os.sep))
    old = os.path.join(mdir, CACHE_DIR.replace("/", os.sep), name)             # a still made before 3.4.15 is moved, not drawn again
    if not os.path.isfile(out) and os.path.isfile(old):
        os.makedirs(os.path.dirname(out), exist_ok=True)
        shutil.copy2(old, out)
    if os.path.isfile(out) and os.path.getsize(out) > 0 and (not tap or os.path.isfile(_sidecar(mdir, rel))):
        return rel, ""
    try:
        json.loads(spec_text)
    except ValueError as e:
        return "", "the 3D scene is not valid JSON - %s" % e
    if not shutil.which("node"):
        return "", "node is not installed, so the 3D scene cannot be drawn as a still picture"
    handler = lambda *a, **k: _Quiet(*a, directory=SKILLS, **k)          # noqa: E731
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    tmp = tempfile.mkdtemp(prefix="k3still-")
    try:
        base = "http://127.0.0.1:%d/course-visuals/kit3d/studio3d.html" % srv.server_address[1]
        data = "data:application/json;base64," + base64.b64encode(spec_text.encode("utf-8")).decode("ascii")
        q = {"spec": data, "w": W, "h": H, "still": 1}
        if tap:
            q["nolabels"] = 1
        if parts_text:
            q["parts"] = "data:text/javascript;base64," + base64.b64encode(parts_text.encode("utf-8")).decode("ascii")
        os.makedirs(os.path.dirname(out), exist_ok=True)
        part = os.path.join(tmp, name)
        plan = os.path.join(tmp, "plan.json")
        with io.open(plan, "w", encoding="utf-8") as fh:
            json.dump([{"url": base + "?" + urllib.parse.urlencode(q), "wait": "window.k3ready", "settle": 1500,
                        "clip": "#box", "out": part.replace("\\", "/"), **({"probe": BOXES_JS} if tap else {})}], fh)
        r = subprocess.run(["node", SHOT, plan, "--w=%d" % W, "--h=%d" % H], capture_output=True, text=True, timeout=300)
        if r.returncode != 0 or not os.path.isfile(part):
            return "", "the still picture of the 3D scene could not be drawn: %s" % ((r.stdout + r.stderr).strip()[-300:] or "no output")
        if tap:
            probe = json.loads(r.stdout.strip().splitlines()[-1]).get("probe")
            if not probe:
                return "", "the 3D scene's tappable parts could not be measured on the still"
            os.makedirs(os.path.dirname(_sidecar(mdir, rel)), exist_ok=True)
            with io.open(_sidecar(mdir, rel), "w", encoding="utf-8") as fh:
                fh.write(probe)
        shutil.move(part, out)
        return rel, ""
    except (OSError, subprocess.SubprocessError) as e:
        return "", "the still picture of the 3D scene could not be drawn: %s" % e
    finally:
        srv.shutdown()
        shutil.rmtree(tmp, ignore_errors=True)
