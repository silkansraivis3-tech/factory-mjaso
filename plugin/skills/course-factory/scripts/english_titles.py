#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Give the module scripts of an existing course their English titles.

    english_titles.py <course>            list what would change, write nothing
    english_titles.py <course> --apply    rewrite "title" in working_claude/script/MNN.json

A script made before the skeleton picked the English title kept the programme's own wording (Latvian) as its "title".
Only a title that is still that wording is rewritten, by the one the course shows (ilo_map.module_title); a title the
writer made is left alone, and so is every other field. The approval hash covers the screens only, so an approved script
stays approved. Standard library only.
"""
from __future__ import annotations

import argparse
import glob
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import content_script as cs  # noqa: E402
import ilo_map  # noqa: E402
import workspace  # noqa: E402


def changes(course):
    """[(script path, module, old title, new title)] - the scripts whose title is the programme's wording and has an English one"""
    out = []
    for p in sorted(glob.glob(os.path.join(workspace.claude_path(course, "script"), "M[0-9][0-9].json"))):
        script = cs.load(p)
        old = script.get("title") or ""
        new = cs.english_title(course, script.get("module"), old)
        if new and new != old:
            out.append((p, script.get("module"), old, new))
    return out


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("course")
    ap.add_argument("--apply", action="store_true", help="write the titles (without it nothing is written)")
    o = ap.parse_args(argv)
    course = workspace.work_folder(o.course, create=False)
    rows = changes(course)
    for p, module, old, new in rows:
        print("%s  %s  ->  %s" % (ilo_map.mname(module), old, new))
        if o.apply:
            script = cs.load(p)
            script["title"] = new
            cs.save(p, script)
    print("%s %d title(s)." % ("Rewrote" if o.apply else "Would rewrite", len(rows)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
