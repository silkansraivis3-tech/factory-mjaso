# -*- coding: utf-8 -*-
"""test_fill_estimate - the script-time fill estimate of a words-only slide (fill_estimate.py, 2.150.1).

    python test_fill_estimate.py

A slide of two short steps is "empty" even at the largest type; a worked example of three steps, its question and a
four-part answer is "ok" (the deck grows it to fill); a scenario of twelve long rows is "over" at 1024 x 768; a slide
beside a picture is left to its layout's budget; the estimate is a pure function and fast. A side layout's words
column (SCMA M01 s24: a title and two short points beside a full-height photo) is "empty"; the same slide as a table of
label | meaning rows, and M01's full side slides, are "ok".
"""
from __future__ import annotations

import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fill_estimate import COLUMN, GROW, beside, column, estimate, rows_of  # noqa: E402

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
    # beside a picture: measured from the lines, the shares fitted to the measured word budgets (55 beside, 75 under a band)
    step = "Read the pressure on the gauge and write it down"            # ten words a step
    ask = "Your turn: what does the next reading tell you?"
    w5 = {"text": "\n".join([step] * 5), "ask": ask}
    w7 = {"text": "\n".join([step] * 7), "ask": ask}
    check("a worked example of five steps (about 60 words) fits beside its drawing; of seven (about 80) it does not, nor "
          "under a band", beside(w5, "steps", "worked-beside")["verdict"] == "ok"
          and beside(w7, "steps", "worked-beside")["verdict"] == "over" and beside(w7, "steps")["verdict"] == "over",
          (beside(w5, "steps", "worked-beside"), beside(w7, "steps", "worked-beside"), beside(w7, "steps")))
    one = {"text": " ".join([step] * 7), "ask": ask}
    check("the same words in one paragraph fit under a band where seven step cards do not: the fit is measured from the "
          "lines, not counted in words", beside(one, "steps")["verdict"] == "ok", beside(one, "steps"))
    sit = lambda n: {"text": "\n".join(["The tank was gas-freed and ventilated before entry"] * n)}
    check("a scenario's situation of four lines fits beside its picture; of eight it does not",
          beside(sit(4), "situation")["verdict"] == "ok" and beside(sit(8), "situation")["verdict"] == "over",
          (beside(sit(4), "situation"), beside(sit(8), "situation")))
    # the words column of a side layout: the photo half fills nothing of it (SCMA M01 s24, gate 9)
    s24 = {"title": "At the busbars an arc can burn before you touch",
           "points": "Fault current, time, distance\nPPE is the last line"}
    e = column(s24, "steps", "half", 60)
    check("SCMA M01 s24 (a title and two 4-word points beside a full-height photo): its words column is empty at 1920 x "
          "1080, even with the type grown 1.7 times", e["verdict"] == "empty" and e["fill"]["1920x1080"] < COLUMN
          and "1920 x 1080" in e["why"], e)
    rows = dict(s24, points="Fault current | what the source can feed into the arc\nTime | how long before the protection "
                "clears it\nDistance | how far you stand from it\nFirst | work dead, operate and rack out remotely\n"
                "Last | PPE, never the first line")
    check("... the same slide said as a table of label | meaning rows fills it", column(rows, "table", "half", 70)["verdict"] == "ok",
          column(rows, "table", "half", 70))
    worked = {"title": "Worked example: isolating the cooling-water pump feeder",
              "text": "1 Feeder found on the drawing\n2 Open, lock, tag | gap secured\n3 Detector on the proving unit | it works"
                      "\n4 Detector proved again | reading trusted",
              "ask": "Dead at the board; the motor is a compartment away. What is missing?",
              "reveal": "Missing - prove dead at the motor, the point of work."}
    case = {"title": "Permit 07: does it stand?", "text": "Port thruster feeder, valid 36 hours.\nIssuer also leads the work.\n"
            "Dead proved at the board only.\nNo earths or notices listed.", "ask": "As chief engineer, what do you do?",
            "choices": "Stands; add the earths\nWithdraw it; issue a new one\nStands; a second engineer countersigns\n"
                       "Stands; re-prove dead at the motor"}
    pins = {"title": "Safe isolation is four things you can see on the isolator", "ask": "Name each number.",
            "text": "1 Isolator open - the isolating gap\n2 Hasp - takes every worker's lock\n3 Padlock - its key stays with "
                    "you\n4 Danger tag"}
    check("SCMA M01's full side slides (a worked example, a case, pins - measured 63-100 % of their column) are ok",
          all(column(x, lay, "half", 60)["verdict"] == "ok" for x, lay in ((worked, "steps"), (case, "case"), (pins, "pins"))),
          [column(x, lay, "half", 60) for x, lay in ((worked, "steps"), (case, "case"), (pins, "pins"))])
    check("a layout with no words column to judge here (photo-full, number, section, task) is None",
          all(column(s24, lay) is None for lay in ("photo-full", "number", "section", "task", "recap")))
    dr = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "course-factory", "compile", "scripts",
                           "deck_render.py"), encoding="utf-8").read()
    check("the type grown as the deck grows it (deck_render.GROW)", "GROW = %r" % (GROW,) in dr.replace("),  ", "), "), GROW)
    t = time.time()
    for _ in range(200):
        estimate(work, "worked-example", "text-only")
    check("fast: 200 slides in well under a second", time.time() - t < 1.0, time.time() - t)
    print("\n%d passed, %d failed" % (len(PASS), len(FAIL)))
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
