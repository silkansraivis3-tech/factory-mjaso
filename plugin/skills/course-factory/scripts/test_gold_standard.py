#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Tests for gold_standard.py: a tiny built course, scored item by item."""
import io
import json
import os
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import gold_standard as gs  # noqa: E402

FAILS = []


def check(name, ok, detail=""):
    print("  %-5s %s%s" % ("ok" if ok else "FAIL", name, "" if ok else "  -> %s" % (detail,)))
    if not ok:
        FAILS.append(name)


def slide(sid, template, variant="", visual="photo", mins=2, active=0, form=""):
    fig = '<script type="application/json" id="n2-%s">{"form":"%s"}</script>' % (sid, form) if form else ""
    return ('<section class="slide" data-visual="%s" id="%s" data-mins="%s" data-active="%s">'
            '<div data-template="%s.v1" data-variant="%s"></div>%s</section>') % (visual, sid, mins, active, template, variant, fig)


def course(slides, screens, module=2):
    root = tempfile.mkdtemp()
    c = os.path.join(root, "course")
    os.makedirs(os.path.join(c, "modules", "module%02d" % module, "presentation"))
    os.makedirs(os.path.join(c, "working_claude", "script"))
    io.open(os.path.join(c, "modules", "module%02d" % module, "presentation", "index.html"), "w", encoding="utf-8").write("".join(slides))
    json.dump({"module": module, "screens": screens}, io.open(os.path.join(c, "working_claude", "script", "M%02d.json" % module), "w", encoding="utf-8"))
    return root, c


def items(c):
    return {it["item"]: it for it in gs.score(c)[0]["items"]}


def test_same_looking_module():
    print("a module of words beside pictures, one figure form, basic questions")
    sl = [slide("s%02d" % i, "reading-with-figure", "figure-right", "schematic", form="path") for i in range(1, 10)]
    q = lambda i, m, **k: dict({"id": "q%02d" % i, "kind": "self-check", "set": "SC1", "sub_ilo": "2.1", "mechanic": m,
                                "answer": "A\nB*\nC\nAll of the above", "feedback": "B is right."}, **k)
    sc = [q(1, "single_choice"), q(2, "match"), q(3, "order"), q(4, "true_false")]
    root, c = course(sl, sc + [{"id": "a1", "kind": "activity", "text": "Do it."}])
    try:
        it = items(c)
        check("shape share missed (9 of 9 words beside picture)", it["shape_share"]["met"] is False, it["shape_share"])
        check("same shape on neighbours missed", it["same_shape_neighbours"]["met"] is False)
        check("one kind of visual missed", it["visual_kinds"]["met"] is False, it["visual_kinds"])
        check("one 2D form on every figure missed", it["figure_form_share"]["met"] is False)
        check("too few families missed", it["families_per_set"]["met"] is False)
        check("four basic questions in a self-check missed", it["basic_per_self_check"]["met"] is False)
        check("no look back at Module 1 missed", it["reask_earlier_module"]["met"] is False)
        check("'all of the above' missed", it["choice_options"]["met"] is False, it["choice_options"])
        check("feedback only on the right answer missed", it["feedback_every_wrong_option"]["met"] is False)
        check("passive deck missed", it["active_share"]["met"] is False)
        check("activity with no debrief missed", it["debrief_every_activity"]["met"] is False)
    finally:
        shutil.rmtree(root)


def test_varied_module():
    print("a varied module meets every item")
    sl = [slide("s01", "opening", "photo", "photo", 2, 2), slide("s02", "reading-with-figure", "figure-right", "schematic", 3, 3, "path"),
          slide("s03", "key-numbers", "cards", "none", 2, 2), slide("s04", "photo-explain", "full", "photo", 2, 2),
          slide("s05", "procedure", "text-only", "none", 2, 2), slide("s06", "explain-figure", "figure-right", "chart", 2, 2, "amounts"),
          slide("s07", "reference-table", "text-only", "none", 2, 2), slide("s08", "figure-stage", "figure", "schematic", 2, 2, "zones"),
          slide("s09", "compare-two", "two-visuals", "photo", 2, 0), slide("s10", "long-explanation", "points", "schematic", 2, 2, "steps")]
    fb = {"A": "A is a common slip because ...", "C": "C mixes up ..."}
    sc = [{"id": "q01", "kind": "self-check", "set": "SC1", "sub_ilo": "1.2", "mechanic": "single_choice", "options": ["A", "B", "C"], "feedback": fb},
          {"id": "q02", "kind": "self-check", "set": "SC1", "sub_ilo": "2.1", "mechanic": "scenario", "feedback": fb},
          {"id": "q03", "kind": "self-check", "set": "SC1", "sub_ilo": "2.1", "mechanic": "spot_the_error", "feedback": fb},
          {"id": "q04", "kind": "self-check", "set": "SC1", "sub_ilo": "2.2", "mechanic": "build_the_plan", "feedback": "Right.",
           "wrong": {"B": {"why": "the usual slip", "feedback": "B leaves out the spares."}}}]
    root, c = course(sl, sc + [{"id": "a1", "kind": "activity", "text": "Do it.", "debrief": ["What went well?"]}])
    try:
        missed = [k for k, v in items(c).items() if v["met"] is False]
        check("nothing missed", not missed, missed)
    finally:
        shutil.rmtree(root)


def test_shapes():
    print("a variant names the shape before its template")
    check("explain-figure text-only is text", gs.shape({"template": "explain-figure", "variant": "text-only"}) == "text")
    check("photo-explain full is a photo ground", gs.shape({"template": "photo-explain", "variant": "full"}) == "photo ground")
    check("reading-with-figure is words beside picture", gs.shape({"template": "reading-with-figure", "variant": "figure-left"}) == "words beside picture")
    check("a table template is its own kind of visual", gs.kind({"template": "reference-table", "visual": "photo"}) == "table")


def main():
    test_shapes()
    test_same_looking_module()
    test_varied_module()
    print("\n%s" % ("ALL PASS" if not FAILS else "FAILED: %d - %s" % (len(FAILS), "; ".join(FAILS))))
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
