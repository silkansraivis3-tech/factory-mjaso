# -*- coding: utf-8 -*-
"""test_label_width_empty - a tap or label task with a drawing but no labelled places is not a crash.

    python test_label_width_empty.py
"""
from __future__ import annotations

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

import task_pages as tp  # noqa: E402

try:
    out = tp.label_width_problems([], [0, 0, 100, 60], "q03")
    ok = out == []
except ValueError as e:
    ok = False
    out = e
print(("PASS " if ok else "FAIL ") + "no places: no problem and no crash" + ("" if ok else " - %s" % (out,)))
sys.exit(0 if ok else 1)
