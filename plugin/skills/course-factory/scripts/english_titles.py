#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Give the module scripts of an existing course their English titles.

    english_titles.py <course>            list what would change, write nothing
    english_titles.py <course> --apply    rewrite "title" in working_claude/script/MNN.json, drop a Latvian "foot" from MNN.build.json

A script made before the skeleton picked the English title kept the programme's own wording (Latvian) as its "title".
Only a title that is still that wording is rewritten, by the one the course shows (ilo_map.module_title); a title the
writer made is left alone, and so is every other field. The approval hash covers the screens only, so an approved script
stays approved.

A build sheet's "foot" overrides the deck footer, so it kept the Latvian words too. In a course not taught in Latvian a
"foot" with Latvian letters, or the programme's own topic title, is removed: the deck then builds its footer from the
module's English title (upper case, whole words, 40 letters), so there is no second copy of the title to fall out of
step. An English "foot" the course office wrote is left alone. Standard library only.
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


def _norm(text):
    return " ".join(str(text or "").split()).lower()


def foot_changes(course):
    """[(build sheet path, module, foot)] - the sheets whose "foot" is the programme's wording in a course not taught in Latvian"""
    prog, arch = ilo_map.course_files(course)
    if ilo_map.latvian(arch):
        return []
    out = []
    for p in sorted(glob.glob(os.path.join(workspace.claude_path(course, "script"), "M[0-9][0-9].build.json"))):
        sheet = cs.load(p)
        foot = sheet.get("foot")
        if not isinstance(foot, str) or not foot.strip():
            continue
        module = sheet.get("module") or int(os.path.basename(p)[1:3])
        topic = ((prog or {}).get("topics") or {}).get(str(ilo_map.mkey(module))) or {}
        planned = next((m for m in (arch or {}).get("modules") or [] if ilo_map.mkey(m.get("module")) == ilo_map.mkey(module)), {})
        native = {_norm(topic.get("title")), _norm(planned.get("topic_lv"))} - {""}
        if ilo_map.latvian_letters(foot) or _norm(foot) in native:
            out.append((p, module, foot))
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
    feet = foot_changes(course)
    for p, module, foot in feet:
        print("%s  foot %s  ->  (dropped: the footer follows the English title)" % (ilo_map.mname(module), foot))
        if o.apply:
            sheet = cs.load(p)
            sheet.pop("foot", None)
            cs.save(p, sheet)
    print("%s %d footer(s)." % ("Dropped" if o.apply else "Would drop", len(feet)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
