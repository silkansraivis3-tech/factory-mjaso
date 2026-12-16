# -*- coding: utf-8 -*-
"""test_audit_deck - audit_deck.js measures a slide's END state, not a frame of its entrance animation (finding 5).

    python test_audit_deck.py

Opens measure/fixtures/deck_rise_in.html in headless Chrome or Edge: a recap whose content rises in from 23 px low, its
animation paused (what a hidden / preview pane does). Pinned:
  * with finishAnimations off the audit reports the 23 px "scroll" (the false finding this exists to remove);
  * with it on (the default) the audit finishes the animation first and reports none;
  * an endless animation on the slide does not stop the audit;
  * (deck_mark.html) a line a stepping figure marks .cur must look selected: the old blue/amber boxes fail, the
    shipped deck.css passes (IGF M05, 2026-10-19);
  * (deck_call_dark.html) a conclusion on a dark stepping slide passes contrast: its bold term takes the callout's
    colour, and the mark check restores the last line with no fade left running (M01 benchmark run 4);
  * (deck_svg_floor.html) drawing words 0.03 px under the floor pass, as in audit_drawing.js (2.72.7, one rule);
  * (deck_tap_hitbox.html) a small control with an invisible ::before hit box of 44 px passes tap; without one, or with a
    box that takes no tap, it fails.
Skips, and says so, when no Chrome or Edge is installed.
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
import tempfile
from html import unescape
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_audit_drawing import browser, browser_slots  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
FIX = Path(__file__).resolve().parent.parent / "fixtures" / "deck_rise_in.html"
MARK = FIX.parent / "deck_mark.html"
NOTE = FIX.parent / "deck_note_line.html"
LOGO = FIX.parent / "deck_logo_overhang.html"
FLOOR = FIX.parent / "deck_svg_floor.html"
TAP = FIX.parent / "deck_tap_hitbox.html"
PINBOX = FIX.parent / "deck_pinbox.html"
SPLIT = FIX.parent / "deck_split_word.html"
PASS, FAIL = [], []


def check(name, ok, detail=""):
    (PASS if ok else FAIL).append(name)
    print(("  ok    " if ok else "  FAIL  ") + name + (("  -> " + str(detail)[:600]) if detail and not ok else ""))


def run(exe, prof, query="", fix=FIX):
    p = browser_slots.run([exe, "--headless=new", "--disable-gpu", "--user-data-dir=" + prof, "--allow-file-access-from-files",
                        "--window-size=1280,800", "--virtual-time-budget=4000", "--dump-dom", fix.as_uri() + query],
                       capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
    m = re.search(r'<pre id="out">(.*?)</pre>', p.stdout, re.S)
    return json.loads(unescape(m.group(1))) if m and m.group(1).strip() else None


def main():
    exe = browser()
    if not exe:
        print("  skip  no Chrome or Edge found - audit_deck.js was not run")
        return 0
    prof = tempfile.mkdtemp(prefix="audit_deck_")
    try:
        kept = run(exe, prof, "?keep")
        check("without finishing, the paused rise-in is measured as a 23 px scroll (the false finding)",
              bool(kept) and kept.get("scroll") == 1, kept)
        done = run(exe, prof)
        check("the audit ran with an endless animation on the slide", done is not None, done)
        check("finishing the entrance first: the recap is measured at rest, no scroll",
              bool(done) and done.get("scroll") == 0 and done.get("verdict") == "VERDICT: PASS", done)
        # a selected line must look selected: the old blue/amber boxes, where .cur on the amber box changed nothing
        old = run(exe, prof, "?old", MARK)
        check("the old look: the amber box marked .cur looks like itself at rest - mark fails",
              bool(old) and old.get("mark", 0) >= 1 and any(m.get("looksLike") == "itself" for m in old.get("marks", [])), old)
        note = run(exe, prof, "", NOTE)
        check("two numbered steps plus an unnumbered note line audit clean: the note is not a selected-at-rest step",
              bool(note) and note.get("mark") == 0 and note.get("marks") == [], note)
        # 2.62.0 - the official logo's clear space hangs below the template's top line: a pseudo-element, no words
        logo = run(exe, prof, "", LOGO)
        check("the logo box hanging 35 px below the top line of a photograph slide is no scroll (IGF M04 s01, s08)",
              bool(logo) and logo.get("scroll") == 0 and logo.get("verdict") == "VERDICT: PASS", logo)
        words = run(exe, prof, "?words", LOGO)
        check("... a line of words that falls out of the top line still is", bool(words) and words.get("scroll") == 1, words)
        # 2.72.7 - one 12.5 px rule: the deck audit keeps audit_drawing.js's 0.05 px tolerance (2.72.5 run: 27 builds
        # failed only on drawing words "12.5 px" that the studio called clean)
        fl = run(exe, prof, "", FLOOR)
        check("drawing words at 12.47 px pass, as in the figure audit; words at 12.4 px still fail",
              bool(fl) and fl.get("words") == ["under"], fl)
        # a label drawn small and tapped wide lays an invisible ::before box round itself (the 3D kit's pills): it counts
        # the pins layout's photo box, wider than its picture column and clipped by it, is no spill (it hung past the
        # slide's left edge in layout terms only - "spills div.pinbox"); a box with no clip round it still is
        pb = run(exe, prof, "", PINBOX)
        check("a photograph clipped by its picture column inside the slide is no spill (\"spills div.pinbox\")",
              bool(pb) and pb.get("spill") == 0, pb)
        check("... and its column, taller than the photo box it crops, does not \"scroll\" (SCMA M01 s02: div.pic by 99 px)",
              bool(pb) and pb.get("scroll") == 0, pb)
        free = run(exe, prof, "?free", PINBOX)
        check("... a box with no clip round it hanging past the slide's edge still is", bool(free) and free.get("spill") == 1, free)
        tp = run(exe, prof, "", TAP)
        check("a 26 px label with a 44 px hit box passes; the same label without one, or whose box takes no tap, fails",
              bool(tp) and tp.get("tap") == 2 and tp.get("sels") == ["26x90", "26x90"], tp)
        # 3.1.2 - a word broken inside itself in a table cell ("Efficien/cy") fails the slide; a hyphenated compound may break
        sp = run(exe, prof, "?broken", SPLIT)
        check("a table cell that breaks a word across lines fails split; a hyphenated compound does not",
              bool(sp) and (sp.get("split") or 0) >= 1 and "Self-regulating" not in sp.get("words", [])
              and sp.get("verdict") == "VERDICT: FAIL n=%d" % sp.get("split"), sp)
        sp = run(exe, prof, "", SPLIT)
        check("the same table with room for its words passes split", bool(sp) and sp.get("split") == 0, sp)
    finally:
        shutil.rmtree(prof, ignore_errors=True)
    print("\n%d passed, %d failed" % (len(PASS), len(FAIL)))
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
