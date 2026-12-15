# -*- coding: utf-8 -*-
"""test_check_script_match_taps - the other parts of a 3D scene are wrong taps, not a changed answer.

    python test_check_script_match_taps.py
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import check_script_match as csm  # noqa: E402

ok = True


def check(name, cond):
    global ok
    ok = ok and cond
    print(("  ok    " if cond else "  FAIL  ") + name)


items = ["tank wall above the liquid level"]
built = ["tank wall above the liquid level", "relief valve", "tank_liquid"]
check("where_it_sits: other tap areas of the scene are dropped", csm.without_other_taps("where_it_sits", items, built) == items)
check("where_it_sits: an answer that is missing still fails", csm.without_other_taps("where_it_sits", items, ["relief valve"]) == ["relief valve"])
check("another mechanic keeps every built item", csm.without_other_taps("hotspot", items, built) == built)
sys.exit(0 if ok else 1)
