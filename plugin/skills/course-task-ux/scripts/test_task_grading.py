# -*- coding: utf-8 -*-
"""test_task_grading - every question of templates/every_kind.json answered in a hidden browser, right and then wrong, by
its own keys, through the one task engine (course-module-ux/measure/scripts/review_sheets.mjs --grade-only): the engine
must say "right" for the right answer and "not right" for a wrong one, show a reason for a wrong one, and lay nothing
over the question. That is the proof a task is gradeable without a human reading prose.

    python test_task_grading.py

Skipped (not failed) when no Chrome or Edge, or no Node, is found.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import render_tasks as rt  # noqa: E402

SHEETS = os.path.join(rt.SKILLS, "course-module-ux", "measure", "scripts", "review_sheets.mjs")


def main():
    node, exe = shutil.which("node"), rt.find_browser()
    if not node or not exe:
        print("skipped - no %s found" % ("Node" if not node else "Chrome or Edge"))
        return 0
    tmp = tempfile.mkdtemp(prefix="cf_grade_")
    try:
        pages, probs, _ = rt.build(tmp)
        md = os.path.join(tmp, "course", "modules", "module01")
        r = subprocess.run([node, SHEETS, md, os.path.join(tmp, "grade"), "--grade-only", "--chrome=" + exe],
                           capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=400)
        bad = [x for x in (r.stdout + r.stderr).splitlines() if "FAIL" in x]
        ok = r.returncode == 0 and not bad and not probs
        print(("  ok    " if ok else "  FAIL  ") + "%d task pages: every question graded right and wrong by its keys" % len(pages))
        for x in probs + bad or ([] if ok else [(r.stdout + r.stderr)[-1500:]]):
            print("        " + x)
        print("\n%d passed, %d failed" % (1 if ok else 0, 0 if ok else 1))
        return 0 if ok else 1
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
