#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Does a slide's figure already say its lines? A figure that carries every line in full is shown alone.

    python figure_said.py <course folder> [--module 2]      # read-only: the slides whose figure says their lines

A slide whose 2D figure (an .n2d.json) already shows each of its lines - the term on a part and its point in that part's
own words - says everything twice when the lines are printed under it too (Gas Basic M02 s08: a tree of five terms with
their meanings, and the same five terms with their meanings as lines under it). The compiler then shows the figure
alone, large; the lines go to the instructor's notes, word for word. The script's words are never changed: they are
still the slide's approved words, only not printed twice (check_script_match finds them in the notes).

WHEN A LINE IS CARRIED (kept narrow on purpose: one part of the figure says the whole line)
  A part is any named thing of the figure; what it shows is its name, its note, its reading, its action, its value
  (with the figure's unit) and the same words of the things directly inside it (a tree part and its leaves) - never
  deeper, never a step's tag, never the picture's own word ("is").
  A line is carried by a part when
    - its term (the words before " | ", ": " or " - ") is all in the part's own name, and
    - every word of the line (stems, small words like "or", "at", "the" left out) is in what the part shows, and
    - every number of the line, with its sign and decimals, and every %, °, <, >, ≤, ≥, ± is there too.
  A line with no term is carried only when the part's whole name is in it.
  Only 2D figures are read: a 3D scene's labels name its parts, never a line's point, and a photograph has no words.
A slide is shown figure-alone only when EVERY line is carried. A figure that says only some lines keeps all its lines.
The build sheet's "keep_lines": true keeps the lines on screen anyway.
"""
from __future__ import annotations

import argparse
import glob
import io
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SKILLS = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(SKILLS, "course-visuals", "n2d", "scripts"))
sys.path.insert(0, os.path.join(SKILLS, "course-factory", "scripts"))
import n2d_check  # noqa: E402

SHOWN = ("name", "note", "read", "do", "label", "text")
TERM = re.compile(r"^([^:|]{2,60}?)(\s\|\s|\s[-–—]\s|:\s)(?=\S)")
NUM = re.compile(r"[-−]?\d+(?:[.,]\d+)?")
SIGNS = "%°<>≤≥±"


def _own(x, unit=""):
    """the words one thing of the figure shows itself"""
    out = [x[k] for k in SHOWN if isinstance(x.get(k), str)]
    if isinstance(x.get("value"), (int, float)) and not isinstance(x.get("value"), bool):
        out.append("%g %s" % (x["value"], unit))
    return out


def _kids(x):
    for v in x.values():
        for y in (v if isinstance(v, list) else [v]):
            if isinstance(y, dict):
                yield y
            elif isinstance(y, str) and isinstance(v, list) and v is x.get("parts"):
                yield {"name": y}


def parts(spec):
    """[(the part's name, every word it shows with the things directly inside it)] for every named thing of a 2D figure"""
    out = []
    if not isinstance(spec, dict):
        return out
    unit = str(spec.get("unit") or "")

    def walk(x):
        if not isinstance(x, dict):
            return
        if isinstance(x.get("name"), str) and x["name"].strip():
            shown = _own(x, unit)
            for k in _kids(x):
                shown += _own(k, unit)
            out.append((x["name"], " ".join(shown)))
        for k in _kids(x):
            walk(k)
    for key, v in spec.items():
        if key == "steps":
            continue
        for y in (v if isinstance(v, list) else [v]):
            walk(y)
    return out


def _marks(text):
    t = str(text or "")
    return n2d_check.stems(t), {n.replace("−", "-").replace(",", ".") for n in NUM.findall(t)}, {c for c in SIGNS if c in t}


def term_of(line):
    """the words before the line's " | ", ": " or " - " - or "" when it has none"""
    m = TERM.match(line.strip())
    return m.group(1).strip() if m and 1 <= len(m.group(1).split()) <= 4 else ""


def carried_by(line, figure_parts):
    """the name of the one part of the figure that says the whole line, or None"""
    words, nums, signs = _marks(line)
    if not words:
        return None
    term = term_of(line)
    for name, shown in figure_parts:
        own = n2d_check.stems(name)
        if not own:
            continue
        if term:
            if not n2d_check.stems(term) <= own:
                continue
        elif not own <= words:
            continue
        w, n, s = _marks(shown)
        if words <= w and nums <= n and signs <= s:
            return name
    return None


def carried(lines, spec):
    """[the part that says each line, or None], in the lines' order"""
    p = parts(spec)
    return [carried_by(x, p) for x in lines]


def says_all(lines, spec):
    """the figure says every one of the slide's lines"""
    got = carried(lines, spec)
    return bool(got) and all(got)


def spec_in(fig, sid):
    """the 2D figure's spec as it went into the page (worlds joined in), or None"""
    m = re.search(r'<script type="application/json" id="n2-%s">(.*?)</script>' % re.escape(sid), fig or "", re.S)
    if not m:
        return None
    try:
        return json.loads(m.group(1).replace("<\\/", "</"))
    except ValueError:
        return None


# ------------------------------------------------------------------ read-only over a course
def module_report(script, build, figdir):
    """[(slide id, title, lines, [part or None])] for the module's slides drawn with a 2D figure"""
    import content_script as cs
    out = []
    worlds = n2d_check.load_worlds(figdir)
    sheet = (build or {}).get("screens") or {}
    for s in script.get("screens") or []:
        if s.get("kind") != "slide" or s.get("points") or s.get("recap"):
            continue
        rel = str((sheet.get(s["id"]) or {}).get("figure") or "")
        if not rel.lower().endswith(".n2d.json"):
            continue
        p = os.path.join(figdir, os.path.basename(rel.replace("\\", "/")))
        if not os.path.isfile(p):
            continue
        try:
            spec, _ = n2d_check.resolve(json.load(io.open(p, encoding="utf-8")), worlds)
        except (ValueError, TypeError, AttributeError):
            continue
        lines = cs.lines_of(s.get("text"))
        if lines:
            out.append((s["id"], s.get("title") or "", lines, carried(lines, spec)))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("course")
    ap.add_argument("--module", action="append", help="a module (repeat it); default every module with a script")
    a = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    import content_script as cs
    import workspace
    course = workspace.work_folder(a.course, create=False)
    sdir = workspace.claude_path(course, "script")
    mods = [cs.mid(m) for m in a.module] if a.module else sorted(
        os.path.basename(f)[:-5] for f in glob.glob(os.path.join(sdir, "M*.json")) if re.fullmatch(r"M\d+\.json", os.path.basename(f)))
    alone, some = 0, 0
    for m in mods:
        sp, bp = os.path.join(sdir, m + ".json"), os.path.join(sdir, m + ".build.json")
        if not os.path.isfile(sp):
            continue
        build = cs.load(bp) if os.path.isfile(bp) else {}
        for sid, title, lines, got in module_report(cs.load(sp), build, workspace.claude_path(course, "figures", m)):
            n = sum(1 for g in got if g)
            if not n:
                continue
            keep = bool(((build.get("screens") or {}).get(sid) or {}).get("keep_lines"))
            if n == len(lines):
                alone += 1
                print("%s %s  figure alone%s - the figure says all %d lines: %s" % (
                    m, sid, " (keep_lines: shown anyway)" if keep else "", n, title))
            else:
                some += 1
                print("%s %s  lines kept - the figure says %d of %d (%s): %s" % (
                    m, sid, n, len(lines), ", ".join(str(i) for i, g in enumerate(got, 1) if g), title))
    print("\n%d slide(s) shown figure-alone, %d with some lines the figure already says" % (alone, some))
    return 0


if __name__ == "__main__":
    sys.exit(main())
