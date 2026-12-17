#!/usr/bin/env python3
"""scene3d_check.py - a module's 3D-kit scenes checked and photographed for a reviewer who did not build them (2.71.0).

  scene3d_check.py <course> --module 2 [--out <folder>] [--size 720x450] [--no-perf]

WHY (the 3D kit, 2.64.0 - "the 3D is shit compared to the handmade"): a builder judged its own scene, and the 2.63.2
whole-course run's scenes passed every check while showing "a bare pipe" and "labels as buttons below". The workflow's
3D step runs this, then gives the pictures to a SEPARATE reviewer (build_course.js, review3d) - 3D never relies on the
builder's own judgement. One command, in this order, each part judged as the build judges it:

  1 SPEC     check_kit3d.py spec on every *.kit3d.json the module's build sheet names (with assets/kit3d_parts.js)
  2 SMOKE    smoke3d.py on the built deck's slides that show them - loads, draws, stays quiet
  3 PERF     perf3d.mjs at 4x CPU, the warm first frame against the 1,000 ms budget (--no-perf skips it)
  4 SHOTS    shot3d.mjs: the scene at each of its steps (it opens on the first), in a box of the slide's size, PNG files in
             --out (default working_claude\\review\\MNN_3d\\) - what the reviewer looks at
  5 PLACE    with each picture, kit3d.js placement(): every shown label's dot lands on its own part (not on empty space, a
             see-through copy or another part in front), every part rests on the floor or another part, each hose end
             meets something, gas sits inside a tank or space or on a surface

  scene3d_check.py --specs <figures>\\*.kit3d.json [--parts kit3d_parts.js] [--json]   steps 1, 4 and 5 for spec files
             alone (no build sheet, no deck) - a whole course's scenes audited at once

Prints one block per scene and the PNG paths; with --json the same as data. Exit 0 every scene passed 1-3 (the pictures
are for the review), 1 a check failed, 2 nothing to check (no 3D-kit scene in the build sheet) or bad input.
"""
from __future__ import annotations

import argparse
import functools
import http.server
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
KIT3D = os.path.dirname(HERE)
SKILLS = os.path.dirname(os.path.dirname(KIT3D))
FACTORY = os.path.join(SKILLS, "course-factory", "scripts")
MEASURE = os.path.join(SKILLS, "course-module-ux", "measure", "scripts")
sys.path.insert(0, FACTORY)
import workspace  # noqa: E402

PY = sys.executable
SPEC = ".kit3d.json"


def scenes(course, module):
    """[(slide id, spec path)] - every 3D-kit scene the module's build sheet puts on a slide"""
    mid = "M%02d" % int(module)
    sheet = workspace.claude_path(course, "script", mid + ".build.json")
    try:
        build = json.load(io.open(sheet, encoding="utf-8"))
    except (OSError, ValueError):
        return []
    figdir = workspace.claude_path(course, "figures", mid)
    out = []
    for sid, e in sorted((build.get("screens") or {}).items()):
        f = str((e or {}).get("figure") or "").replace("\\", "/")
        if f.lower().endswith(SPEC):
            out.append((sid, os.path.normpath(os.path.join(figdir, f))))
    return out


def run(cmd, timeout=600):
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout, env=env)
        return p.returncode, (p.stdout or "") + (p.stderr or "")
    except subprocess.TimeoutExpired:
        return 1, "timed out after %d s" % timeout
    except OSError as err:
        return 2, str(err)


class _Quiet(http.server.SimpleHTTPRequestHandler):
    """the factory's skills folder, plus /_spec/<name> (the spec's folder) and /_parts.js (the module's kit3d_parts.js)"""
    mounts = {}

    def translate_path(self, path):
        p = urllib.parse.unquote(urllib.parse.urlsplit(path).path)
        for pre, folder in self.mounts.items():
            if p.startswith(pre):
                return os.path.join(folder, p[len(pre):].lstrip("/"))
        return super().translate_path(path)

    def log_message(self, *a):
        pass


class _Server(http.server.ThreadingHTTPServer):
    def handle_error(self, request, client_address):
        pass


# read with each picture: the step's camera arrived, then kit3d.js placement() - labels on their parts, nothing floating
PLACE_JS = "(function(){k3.hold(1);var p=k3.placement();p.warnings=k3.info().warnings||[];return JSON.stringify(p);})()"
FAULT = {"air": "its dot is on empty space, not on the part", "ghost": "its dot is only on a see-through copy of the part",
         "over": "its dot is on %s, not on the part"}


def placement_problems(steps):
    """[sentence] from the placement() of each step: a label off its part (once per label), a body standing on nothing,
    a hose end that meets nothing, gas in the open"""
    out, seen = [], set()
    for k, p in enumerate(steps):
        if not isinstance(p, dict):
            continue
        for lb in p.get("labels") or []:
            key = ("label", lb.get("part"), lb.get("text"), lb.get("fault"), lb.get("on"))
            if key in seen:
                continue
            seen.add(key)
            why = FAULT.get(lb.get("fault"), lb.get("fault"))
            out.append("step %d: label %r (part %s): %s%s" % (k + 1, lb.get("text"), lb.get("part"),
                                                               why % lb.get("on") if "%s" in why else why,
                                                               " - \"at\": %s is on it" % json.dumps(lb["fix"]) if lb.get("fix") else
                                                               " - the part is not seen at this step"))
        for u in (p.get("unsupported") or []) + (p.get("effects") or []):
            key = ("body", u.get("part"), u.get("fault"), str(u.get("at")))
            if key in seen:
                continue
            seen.add(key)
            f, pid = u.get("fault"), u.get("part")
            if f == "floats":
                out.append("part %s (%s) stands on nothing - rest it on the floor or on another part (%s m down onto %s; nearest: %s, %s m away)"
                           % (pid, u.get("type"), u.get("drop"), u.get("onto"), u.get("near"), u.get("gap")))
            elif f == "loose_end":
                out.append("hose %s has an end that meets nothing at %s - lead it to a valve, a coupling or the deck (nearest: %s at %s)"
                           % (pid, u.get("at"), u.get("onto"), u.get("to")))
            elif f == "in_the_open":
                out.append("gas %s hangs in the open - put it inside a tank or a space, or on a surface" % pid)
            else:
                out.append("part %s: %s" % (pid, f))
    return out


def shots(specs, parts, out, size, settle=1400):
    """[(slide id, [png ...], error, [placement() of each step])] - each scene at rest and after each step, from
    studio3d.html in a box of `size`"""
    if not shutil.which("node"):
        return [(sid, [], "Node.js is not on this computer", []) for sid, _ in specs]
    handler = type("H", (_Quiet,), {"mounts": {}})
    for i, (sid, sp) in enumerate(specs):
        handler.mounts["/_spec%d/" % i] = os.path.dirname(sp)
    if parts:
        handler.mounts["/_parts/"] = os.path.dirname(parts)
    srv = _Server(("127.0.0.1", 0), functools.partial(handler, directory=SKILLS))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = "http://127.0.0.1:%d/" % srv.server_address[1]
    plan, want = [], []
    try:
        for i, (sid, sp) in enumerate(specs):
            try:
                spec = json.load(io.open(sp, encoding="utf-8"))
            except (OSError, ValueError):
                want.append((sid, []))
                continue
            n = len(spec.get("steps") or [])
            url = base + "course-visuals/kit3d/studio3d.html?spec=%s&w=%d&h=%d%s" % (
                urllib.parse.quote("/_spec%d/%s" % (i, os.path.basename(sp))), size[0], size[1],
                "&parts=/_parts/" + os.path.basename(parts) if parts else "")
            pngs = []
            for k in range(max(1, n)):                  # the scene opens on its first step (kit3d goStep, 0-based)
                png = os.path.join(out, "%s_%s.png" % (sid, "step%d" % (k + 1) if n else "rest"))
                shot = {"out": png, "clip": "#box", "settle": settle, "probe": PLACE_JS}
                if k == 0:
                    shot.update(url=url, wait="window.k3ready")
                else:
                    shot["do"] = "k3.step(%d)" % k
                plan.append(shot)
                pngs.append(png)
            want.append((sid, pngs))
        tmp = tempfile.mkdtemp(prefix="scene3d_")
        try:
            pf = os.path.join(tmp, "plan.json")
            io.open(pf, "w", encoding="utf-8").write(json.dumps(plan))
            code, text = run(["node", os.path.join(HERE, "shot3d.mjs"), pf, "--w=%d" % (size[0] + 40), "--h=%d" % (size[1] + 40)])
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
    finally:
        srv.shutdown()
    bad, probes = {}, {}
    for line in text.splitlines():
        try:
            r = json.loads(line)
        except ValueError:
            continue
        if r.get("error") or r.get("errors"):
            bad[r.get("out")] = r.get("error") or "; ".join(r["errors"])[:200]
        try:
            probes[r.get("out")] = json.loads(r.get("probe") or "null")
        except (TypeError, ValueError):
            pass
    out_ = []
    for sid, pngs in want:
        err = "; ".join("%s: %s" % (os.path.basename(p), bad[p]) for p in pngs if p in bad)
        if not pngs:
            err = "the spec could not be read"
        elif code not in (0, 1) and not err:
            err = text.strip().splitlines()[-1] if text.strip() else "shot3d did not run"
        out_.append((sid, [p for p in pngs if os.path.isfile(p)], err, [probes.get(p) for p in pngs]))
    return out_


def check(course, module, out=None, size=(720, 450), perf=True):
    """{"scenes": [...], "ok": bool} or None when the module has no 3D-kit scene"""
    specs = scenes(course, module)
    if not specs:
        return None
    mid = "M%02d" % int(module)
    mdir = os.path.join(course, workspace.MODULES, "module%02d" % int(module))
    parts = os.path.join(mdir, "assets", "kit3d_parts.js")
    parts = parts if os.path.isfile(parts) else None
    deck = os.path.join(mdir, "presentation", "index.html")
    out = out or workspace.claude_path(course, "review", mid + "_3d")
    shutil.rmtree(out, ignore_errors=True)
    os.makedirs(out, exist_ok=True)
    res = {sid: {"slide": sid, "spec": sp, "problems": []} for sid, sp in specs}
    # 1 the specs
    cmd = [PY, os.path.join(HERE, "check_kit3d.py"), "spec"] + [sp for _, sp in specs] + (["--parts", parts] if parts else [])
    code, text = run(cmd, 120)
    for sid, sp in specs:
        mine = [x.strip() for x in text.splitlines() if os.path.basename(sp) in x and re.search(r"\b(problem|not|unknown|missing|"
                                                                                                 r"no such|invalid|error)\b", x, re.I)]
        if code not in (0,) and mine:
            res[sid]["problems"] += ["spec: " + x for x in mine]
        elif code not in (0,) and len(specs) == 1:
            res[sid]["problems"] += ["spec: " + x.strip() for x in text.splitlines() if x.strip()][:6]
    # 2 smoke, 3 perf - on the built deck's slides
    if os.path.isfile(deck):
        ids = ",".join(sid for sid, _ in specs)
        code, text = run([PY, os.path.join(MEASURE, "smoke3d.py"), deck, "--slide", ids], 300)
        for sid in res:
            line = next((x.strip() for x in text.splitlines() if re.search(r"\b%s\b" % re.escape(sid), x)), "")
            res[sid]["smoke"] = line
            if code != 0 and ("FAIL" in line or not line):
                res[sid]["problems"].append("smoke3d: " + (line or (text.strip().splitlines() or ["did not run"])[-1]))
        if perf and shutil.which("node"):
            code, text = run(["node", os.path.join(MEASURE, "perf3d.mjs"), deck, "--slides=" + ids, "--budget-ms=1000",
                              "--throttle=4", "--gate=warm"], 600)
            for sid in res:
                line = next((x.strip() for x in text.splitlines() if re.search(r"\b%s\b" % re.escape(sid), x)), "")
                res[sid]["perf"] = line
                if code == 1 and re.search(r"\b(FAIL|over)\b", line):
                    res[sid]["problems"].append("perf3d: " + line)
    else:
        for sid in res:
            res[sid]["problems"].append("the deck is not built yet (%s) - build_module.py first" % deck)
    # 4 the pictures, 5 each step's placement: labels on their parts, nothing floating
    for sid, pngs, err, steps in shots(specs, parts, out, size):
        res[sid]["shots"] = pngs
        if err:
            res[sid]["problems"].append("shots: " + err)
        res[sid]["problems"] += ["placement: " + x for x in placement_problems(steps)]
    rows = [res[sid] for sid, _ in specs]
    return {"module": mid, "out": out, "scenes": rows, "ok": not any(r["problems"] for r in rows)}


def audit(files, parts=None, out=None, size=(720, 450)):
    """spec files with no build sheet or deck (a course's whole figures folder): 1 SPEC and 4-5 the pictures and placement.
    {"scenes": [{"spec", "labels_checked", "labels_off", "problems", "notes", "shots"}], "ok"}"""
    out = out or tempfile.mkdtemp(prefix="scene3d_audit_")
    os.makedirs(out, exist_ok=True)
    specs = [(os.path.splitext(os.path.splitext(os.path.basename(f))[0])[0], os.path.abspath(f)) for f in files]
    res = {sid: {"slide": sid, "spec": sp, "problems": [], "notes": [], "labels_checked": 0, "labels_off": 0} for sid, sp in specs}
    cmd = [PY, os.path.join(HERE, "check_kit3d.py"), "spec", "--json"] + [sp for _, sp in specs] + (["--parts", parts] if parts else [])
    code, text = run(cmd, 300)
    try:
        rep = json.loads(text[text.index("{"):])
    except ValueError:
        rep = {}
    for sid, sp in specs:
        base = os.path.basename(sp)
        res[sid]["problems"] += ["spec: " + x["text"] for x in rep.get("problems") or [] if x.get("file") == base]
        res[sid]["notes"] += [x["text"] for x in rep.get("notes") or [] if x.get("file") == base and "nobody names" in x["text"]]
    for sid, pngs, err, steps in shots(specs, parts, out, size, settle=900):
        res[sid]["shots"] = pngs
        if err:
            res[sid]["problems"].append("shots: " + err)
        res[sid]["labels_checked"] = len({(l["part"], l["text"]) for p in steps if isinstance(p, dict) for l in p.get("checked") or []})
        res[sid]["labels_off"] = len({(l["part"], l["text"]) for p in steps if isinstance(p, dict) for l in p.get("labels") or []})
        res[sid]["problems"] += ["placement: " + x for x in placement_problems(steps)]
    rows = [res[sid] for sid, _ in specs]
    return {"module": "specs", "out": out, "scenes": rows, "ok": not any(r["problems"] for r in rows)}


def report(r):
    lines = ["3D scenes of %s - %d (pictures in %s)" % (r["module"], len(r["scenes"]), r["out"])]
    for s in r["scenes"]:
        lines.append("  %s  %s  %s" % (s["slide"], os.path.basename(s["spec"]), "OK" if not s["problems"] else "PROBLEMS"))
        for k in ("smoke", "perf"):
            if s.get(k):
                lines.append("      %s: %s" % (k, s[k]))
        lines += ["      - " + p for p in s["problems"]]
        lines += ["      picture: " + p for p in s.get("shots") or []]
    lines.append("3D: every scene loads, draws and is in time - now the separate visual review" if r["ok"] else
                 "3D: problems above - fix them in the spec (or kit3d_parts.js), rebuild, run this again")
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("course", nargs="?")
    ap.add_argument("--module")
    ap.add_argument("--specs", nargs="+", help="spec files alone, no build sheet or deck: the spec check, the pictures and placement")
    ap.add_argument("--parts", help="with --specs: the module's kit3d_parts.js")
    ap.add_argument("--out")
    ap.add_argument("--size", default="720x450", help="the scene's box, WxH (a two-column slide's at 1280 x 800)")
    ap.add_argument("--no-perf", action="store_true")
    ap.add_argument("--json", action="store_true")
    o = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    size = tuple(int(v) for v in o.size.lower().split("x"))
    if o.specs:
        r = audit(o.specs, o.parts, o.out, size)
        print(json.dumps(r, ensure_ascii=False, indent=1) if o.json else report(r))
        return 0 if r["ok"] else 1
    if not (o.course and o.module):
        ap.error("give a course and --module, or --specs")
    course = workspace.work_folder(o.course, create=False)
    r = check(course, o.module, o.out, size, not o.no_perf)
    if r is None:
        print("No 3D-kit scene in M%02d's build sheet (no *.kit3d.json figure) - nothing to check" % int(o.module))
        return 2
    print(json.dumps(r, ensure_ascii=False, indent=1) if o.json else report(r))
    return 0 if r["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
