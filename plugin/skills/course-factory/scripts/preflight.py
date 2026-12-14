# -*- coding: utf-8 -*-
"""preflight - every script-level rule of one module at once, one green/red list, before any hand-over.

    python content_script.py preflight <course> --module N [--slides s05,s10] [--no-fit]

What it runs: the script's shape rules, every check's must-fix (the same list approve reads), the words on each slide
(35 hard, or the layout's own limit where it sets one), and the quick fit check of the slides at 1024x768, 1280x720,
1280x800 and 1920x1080 (build_module.py --slides --draft; all slides unless --slides names the changed ones).
Claims the fact-checker has not judged yet are reported, never red. Exit 1 while anything is red.
"""
from __future__ import annotations

import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import content_script as cs  # noqa: E402

HARD_WORDS = 35
TITLE_WORDS = 10
SIZES = ("1024x768", "1280x720", "1280x800", "1920x1080")
BUILD = os.path.join(os.path.dirname(HERE), "compile", "scripts", "build_module.py")


def word_limit(s):
    """35 words on a slide, or the words its own layout allows where the script's slide names one"""
    lay = cs.LAYOUTS.get(s.get("layout") or "") or {}
    return lay.get("words") or HARD_WORDS


def screen_words(s):
    """the BODY a trainee reads on a slide at its last stop: every line (both columns of a table), the table's header, the
    reveal, a recap's step captions, and the on-screen question of a teaching slide. Never the title (TITLE_WORDS), the
    notes or cue; a question slide's claim, choices and whys are judged by the question rules.
    The same count as content_script.screen_words in the build's branch; this one stands alone until the two meet"""
    question = bool(s.get("choices") or s.get("claim") or s.get("why"))
    fields = ["points" if s.get("points") else "text", "header", "reveal", "asks"] + ([] if question else ["ask"])
    return cs.wc(*(cs.as_text(s.get(f)) for f in fields))


def word_problems(script):
    out = []
    for s in script.get("screens", []):
        if s.get("kind") != "slide" or s.get("recap"):
            continue
        if cs.wc(s.get("title")) > TITLE_WORDS:
            out.append("%s: a title of %d words - %d at most" % (s.get("id"), cs.wc(s.get("title")), TITLE_WORDS))
        w, lim = screen_words(s), word_limit(s)
        if w > lim:
            out.append("%s: %d words on the screen - %d at most" % (s.get("id"), w, lim))
    return out


def fit_run(course, module, sids):
    """-> (exit code 0 clean / 1 not clean / 2 not measured, output)"""
    cmd = [sys.executable, BUILD, course, "--module", str(module), "--slides", ",".join(sids), "--draft"]
    for v in SIZES:
        if v not in ("1280x800", "1024x768"):
            cmd += ["--viewport", v]
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r.returncode, (r.stdout or "") + (r.stderr or "")


def run(course, module, slides=None, fit=True, fit_fn=None):
    """-> (lines, red): the list printed, and how many things are red"""
    script = cs.load(cs.paths(course, module)["script"])
    lines, red = [], 0

    def item(ok, name, found=()):
        nonlocal red
        lines.append("%s  %s" % ("GREEN" if ok else "RED  ", name))
        for x in found:
            lines.append("        - " + x)
        red += 0 if ok else 1

    probs = cs.validate(script)
    item(not probs, "shape rules (what each slide needs, the points against the text)", probs)
    wait = bool(cs.to_write(script))
    found = [f for _, g in cs.finding_groups(script, course) for f in g if not (wait and f.get("rule") in cs.WAIT_FOR_WORDS)]
    unjudged = [f for f in found if f["rule"] == "c_unchecked"]
    must = ["%s%s: %s" % (f["where"], (", " + f["field"]) if f["field"] else "", f["detail"])
            for f in found if f["level"] == cs.FAIL and f["rule"] != "c_unchecked"]
    item(not must, "every check's must-fix (theory, questions, pictures, slides, text, ILO map, hours, duplication, figure steps)", must)
    item(not word_problems(script), "words on screen per slide (%d hard, a layout's own limit where set)" % HARD_WORDS,
         word_problems(script))
    if fit:
        sids = slides or [s["id"] for s in script.get("screens", []) if s.get("kind") in ("slide", "task-slide")]
        code, out = (fit_fn or fit_run)(course, module, sids)
        name = "quick fit check at %s" % ", ".join(SIZES)
        if code == 2:
            lines.append("SKIP   %s - not measured" % name)
            lines += ["        - " + x.strip() for x in out.strip().splitlines()[-3:]]
        else:
            item(code == 0, name, [x.strip() for x in out.splitlines() if "DOES NOT FIT" in x or "compile:" in x
                                   or "same layout" in x][:12])
    for f in unjudged:
        lines.append("NOTE   not red: %s" % f["detail"])
    lines.append("\n%s" % ("%d thing(s) red - fix them before the hand-over." % red if red else "All green."))
    return lines, red


def main(course, module, slides=None, fit=True):
    lines, red = run(course, module, [x.strip() for x in slides.split(",") if x.strip()] if slides else None, fit)
    print("\n".join(lines))
    return 1 if red else 0
