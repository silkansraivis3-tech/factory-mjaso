# -*- coding: utf-8 -*-
"""test_fill_estimate - the script-time fill estimate of a words-only slide (fill_estimate.py, 2.150.1).

    python test_fill_estimate.py

A slide of two short steps is "empty" even at the largest type; a worked example of three steps, its question and a
four-part answer is "ok" (the deck grows it to fill); a scenario of twelve long rows is "over" at 1024 x 768; a slide
beside a picture is left to its layout's budget; the estimate is a pure function and fast.
"""
from __future__ import annotations

import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fill_estimate import estimate, rows_of  # noqa: E402

PASS, FAIL = [], []


def check(name, ok, detail=""):
    (PASS if ok else FAIL).append(name)
    print(("  ok    " if ok else "  FAIL  ") + name + (("  -> " + str(detail)[:400]) if detail and not ok else ""))


def main():
    short = {"active": "worked-example", "text": "Open the log. | It opens\nSave it. | Saved"}
    work = {"active": "worked-example",
            "text": "Look at the photograph of the ship's office PC.\n"
                    "Each trainee names every port and the device that goes into it: screen, printer, network cable.\n"
                    "Then answer together: which one port must a stranger's memory stick never reach?",
            "ask": "Name each port and its device. Which one port must a stranger's memory stick never reach?",
            "reveal": "USB: keyboard, mouse, printer, memory stick.\nNetwork (RJ45): the ship's network cable.\n"
                      "Video: screen or projector.\nUSB: an infected stick is a known way for malware to reach the ship."}
    long_ = {"active": "scenario", "text": "\n".join("Situation line %d tells the room what happened on the bridge at night and "
                                                     "who saw it first." % i for i in range(9)),
             "ask": "What do you do first, and why?", "choices": "Call the master.\nStop the work.\nWait for daylight.",
             "why": "Yes - he decides.\nNo - not yet.\nNo - too late."}
    check("rows: the lines, the question, each choice with its why, each part of the answer",
          len(rows_of(work)) == 3 + 1 + 4 and len(rows_of(long_)) == 9 + 1 + 3, [len(rows_of(work)), len(rows_of(long_))])
    e = estimate(short, "worked-example", "text-only")
    check("two short steps: empty even at the largest type - say more, or give it a picture",
          e["verdict"] == "empty" and "largest type" in e["why"], e)
    e = estimate(work, "worked-example", "text-only")
    check("three steps, the question and a four-part answer (IT M01 s04): ok - the deck grows it past 60 %, under 100 % at "
          "1024 x 768", e["verdict"] == "ok" and all(v[1] >= 0.6 for v in e["fill"].values()), e)
    e = estimate(long_, "scenario", "text-only")
    check("nine long situation lines, a question and three choices: over at 1024 x 768 - split it or cut words",
          e["verdict"] == "over" and "1024 x 768" in e["why"], e)
    check("a slide beside a picture is left to its layout's word budget", estimate(work, "worked-example", "figure")["verdict"] == "ok")
    t = time.time()
    for _ in range(200):
        estimate(work, "worked-example", "text-only")
    check("fast: 200 slides in well under a second", time.time() - t < 1.0, time.time() - t)
    print("\n%d passed, %d failed" % (len(PASS), len(FAIL)))
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
