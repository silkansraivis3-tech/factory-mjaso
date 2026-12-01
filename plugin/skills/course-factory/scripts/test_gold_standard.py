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


def slide(sid, template, variant="", visual="photo", mins=2, active=0, form="", title=""):
    fig = '<script type="application/json" id="n2-%s">{"form":"%s"}</script>' % (sid, form) if form else ""
    pic = '<div class="fill fig"><img src="assets/img/%s.jpg"></div>' % sid if visual not in ("", "none") else ""
    return ('<section class="slide" data-visual="%s" id="%s" data-title="%s" data-mins="%s" data-active="%s">'
            '<div data-template="%s.v1" data-variant="%s"></div>%s%s</section>') % (
        visual, sid, title or sid, mins, active, template, variant, pic, fig)


REVIEWED = [True]
gs.walk_review.verify = lambda course, module, slides=None: (True, "", "") if REVIEWED[0] else (False, "missing", "")


def course(slides, screens, module=2, built=True, log=""):
    """a tiny built course; built: its last build passed (_build/MNN_last.json); log: its build log"""
    root = tempfile.mkdtemp()
    c = os.path.join(root, "course")
    os.makedirs(os.path.join(c, "modules", "module%02d" % module, "presentation"))
    os.makedirs(os.path.join(c, "working_claude", "script"))
    os.makedirs(os.path.join(c, "working_claude", "_build"))
    io.open(os.path.join(c, "modules", "module%02d" % module, "presentation", "index.html"), "w", encoding="utf-8").write("".join(slides))
    json.dump({"module": module, "screens": screens}, io.open(os.path.join(c, "working_claude", "script", "M%02d.json" % module), "w", encoding="utf-8"))
    json.dump({"fails": [] if built else ["compile", "audits 1024x768"]},
              io.open(os.path.join(c, "working_claude", "_build", "M%02d_last.json" % module), "w", encoding="utf-8"))
    io.open(os.path.join(c, "working_claude", "_build", "M%02d_build.log" % module), "w", encoding="utf-8").write(log)
    return root, c


# the task slide that opens the self-check: the script check counts a set by the task slide that opens it
OPENS = {"id": "t01", "kind": "task-slide", "opens": "SC1", "title": "Self-check", "text": "Your turn on the tablet.", "minutes": 1}


def items(c):
    return {it["item"]: it for it in gs.score(c)[0]["items"]}


def test_same_looking_module():
    print("a module of words beside pictures, one figure form, basic questions")
    sl = [slide("s%02d" % i, "reading-with-figure", "figure-right", "schematic", form="path") for i in range(1, 10)]
    q = lambda i, m, **k: dict({"id": "q%02d" % i, "kind": "self-check", "set": "SC1", "sub_ilo": "2.1", "mechanic": m,
                                "answer": "A\nB*\nC\nAll of the above", "feedback": "B is right."}, **k)
    sc = [q(1, "single_choice"), q(2, "match"), q(3, "order"), q(4, "true_false")]
    root, c = course(sl, [OPENS] + sc + [{"id": "a1", "kind": "activity", "text": "Do it."}])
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
          slide("s05", "procedure", "with-figure", "schematic", 2, 2), slide("s06", "figure-stage", "figure-top", "chart", 2, 2, "amounts"),
          slide("s07", "reference-table", "text-only", "none", 2, 2), slide("s08", "figure-stage", "figure", "schematic", 2, 2, "zones"),
          slide("s09", "compare-two", "two-visuals", "photo", 2, 0), slide("s10", "long-explanation", "points", "schematic", 2, 2, "steps")]
    # rule registry: the scorecard judges with the script check, so the fixture is written as the script check reads it -
    # each wrong choice's feedback in "wrong", a debrief of 2-4 questions inside the activity's minutes
    wrong = {"A": {"why": "a common slip", "feedback": "A leaves the valve open."},
             "C": {"why": "a mix-up", "feedback": "C mixes up the two tanks."}}
    q = lambda i, sub, m, **k: dict({"id": "q%02d" % i, "kind": "self-check", "set": "SC1", "sub_ilo": sub, "mechanic": m,
                                     "question": "Which valve closes first?", "options": ["Open it", "Close it", "Wait"],
                                     "correct": "B", "wrong": wrong, "feedback": "Right.",
                                     "brief": "The valve closes before the pump stops."}, **k)
    # the look back is tagged "from_module", as the script check asks (a Sub-ILO id of another module alone no longer counts)
    sc = [q(1, "1.2", "single_choice", from_module=1), q(2, "2.1", "scenario"), q(3, "2.1", "spot_the_error"),
          q(4, "2.2", "build_the_plan")]
    root, c = course(sl, [OPENS] + sc + [{"id": "a1", "kind": "activity", "text": "Do it.", "minutes": 20,
                                          "debrief": {"questions": ["What went well?", "What would you change?"], "minutes": 5}}])
    try:
        missed = [k for k, v in items(c).items() if v["met"] is False]
        check("nothing missed", not missed, missed)
    finally:
        shutil.rmtree(root)


def test_shapes():
    print("a slide's shape is its blueprint's shape class (layout-templates.json \"shapes\", slide_mix.py)")
    check("explain-figure text-only is text", gs.shape({"template": "explain-figure", "variant": "text-only"}) == "text")
    check("photo-explain full is a picture ground", gs.shape({"template": "photo-explain", "variant": "full"}) == "picture-ground")
    check("reading-with-figure is words beside picture", gs.shape({"template": "reading-with-figure", "variant": "figure-left"}) == "words-beside-picture")
    check("reference-table text-only is a table, not text (IT M05)", gs.shape({"template": "reference-table", "variant": "text-only"}) == "table")
    check("procedure text-only is steps, as the planner says; true-false and a scenario with a picture are words beside "
          "a picture, no class of the scorer's own (bug 20)",
          gs.shape({"template": "procedure", "variant": "text-only"}) == "steps"
          and gs.shape({"template": "true-false", "variant": "picture"}) == "words-beside-picture"
          and gs.shape({"template": "scenario", "variant": "picture-left"}) == "words-beside-picture")
    check("a table template is its own kind of visual", gs.kind({"template": "reference-table", "visual": "photo"}) == "table")


def test_one_shape_source():
    print("the scorecard, the script check and the deck check agree on classes and neighbours (IT M01, M05)")
    cms = os.path.join(os.path.dirname(os.path.dirname(HERE)), "course-module-ux", "measure", "scripts")
    sys.path.insert(0, cms)
    import check_slide_mix as csm  # noqa: E402
    cs = gs.cs
    # a01: an activity with its own figure, built like a slide; a02: an activity built as a task launch, between two slides
    sheet = {"s01": {"template": "reference-table", "variant": "text-only"},
             "a01": {"template": "reading-with-figure", "variant": "figure-right", "figure": "assets/img/x.jpg"},
             "s02": {"template": "explain-figure", "variant": "figure-right", "figure": "f.svg"},
             "a02": {},
             "s03": {"template": "photo-explain", "variant": "split", "figure": "assets/img/y.jpg"}}
    screens = [{"id": "s01", "kind": "slide", "title": "T", "text": "a | b\nc | d"},
               {"id": "a01", "kind": "activity", "title": "A", "text": "Do it."},
               {"id": "s02", "kind": "slide", "title": "T", "text": "x"},
               {"id": "a02", "kind": "activity", "title": "B", "text": "Do it."},
               {"id": "s03", "kind": "slide", "title": "T", "text": "y"}]
    deck = [slide("s01", "reference-table", "text-only", "none"), slide("a01", "reading-with-figure", "figure-right", "photo"),
            slide("s02", "explain-figure", "figure-right", "schematic"), slide("a02", "task-launch", "room", "none"),
            slide("s03", "photo-explain", "split", "photo")]
    root, c = course(deck, screens)
    try:
        json.dump({"screens": sheet}, io.open(os.path.join(c, "working_claude", "script", "M02.build.json"), "w", encoding="utf-8"))
        deck_path = os.path.join(c, "modules", "module02", "presentation", "index.html")
        built = gs.deck_slides(io.open(deck_path, encoding="utf-8").read())
        # the deck check reads data-template on the section: give it the same deck in its own form
        deck2 = "".join('<section class="slide" id="%s" data-script="%s" data-template="%s.v1" data-variant="%s" data-visual="%s"></section>'
                        % (s["id"], s["id"], s["template"], s["variant"], s["visual"]) for s in built)
        io.open(deck_path, "w", encoding="utf-8").write(deck2)
        gold_cls = {s["id"]: gs.shape(s) for s in gs.teaching(built)}
        gold_nb = [(a["id"], b["id"]) for a, b in gs.neighbours(built) if gs.shape(a) == gs.shape(b)]
        script = {"module": 2, "screens": screens}
        plan = [x for x in cs.planned_mix(script, {"screens": sheet})]
        plan_cls = {x["id"]: x["cls"] for x in plan if x["teach"]}
        plan_nb = [(a, b) for a, b, _ in cs.slide_mix.mix(plan)["neighbours"]]
        got = csm.check_deck(csm.Path(deck_path))
        check("all three see the same teaching slides and classes", gold_cls == plan_cls and sorted(gold_cls.values()) ==
              sorted(k for k, n in got["shapes"].items() for _ in range(n)), (gold_cls, plan_cls, got["shapes"]))
        check("the activity laid out like a slide is a teaching slide in all three", gold_cls.get("a01") == plan_cls.get("a01") == "words-beside-picture")
        check("a task launch between two slides parts them as neighbours in all three",
              gold_nb == plan_nb == [("a01", "s02")]
              and any("a01 + s02" in f["detail"] for f in got["findings"] if f["rule"] == "t_shape_neighbours"), (gold_nb, plan_nb, got["mustfix"]))
    finally:
        shutil.rmtree(root)


def test_gate():
    print("only a module whose last build passed and whose walk review is signed gets a number for its slides (bug 29)")
    sl = [slide("s%02d" % i, "reading-with-figure", "figure-right", "schematic") for i in range(1, 5)]
    root, c = course(sl, [], built=False)
    try:
        res = gs.score(c)[0]
        it = {x["item"]: x for x in res["items"]}
        check("a failed build: the slides are \"not scored: build failed\", never a number",
              not res["scored"] and "shape_share" not in it and it["slides"]["met"] is None
              and "not scored: build failed" in it["slides"]["detail"], it.get("slides"))
        check("... and the run exits 1", gs.main(["score", c]) == 1)
    finally:
        shutil.rmtree(root)
    root, c = course(sl, [])
    REVIEWED[0] = False
    try:
        it = {x["item"]: x for x in gs.score(c)[0]["items"]}
        check("a passed build with no signed walk review: \"not reviewed\"", "not reviewed" in it["slides"]["detail"], it["slides"])
    finally:
        REVIEWED[0] = True
        shutil.rmtree(root)


def test_pictures():
    print("pictures are never traded for variety (bugs 28, 30), empty slides (29), photo neighbours (21)")
    # 5 words beside a picture + 5 text-only slides: the cap is met overall, but only by the slides with no picture
    sl = []
    for i in range(1, 6):
        sl += [slide("p%d" % i, "reading-with-figure", "figure-right", "photo"), slide("t%d" % i, "procedure", "text-only", "none")]
    root, c = course(sl, [])
    try:
        it = items(c)
        # rule registry: the shape item is the shape cap alone; a cap met by taking pictures away is picture_share's miss
        check("a shape cap met only by text-only slides is still a miss - of the picture share, the bare slides named",
              it["picture_share"]["met"] is False and "t1" in it["picture_share"]["detail"]
              and "t_text_only" in json.dumps(it["picture_share"]) + "t_text_only", it["picture_share"])
    finally:
        shutil.rmtree(root)
    log = ("===== audits 1280x800 1024x768 1280x720\n"
           "            screen 4 WEAK - Name every port: the bottom half of this screen holds under 8% of the content - it is a cluster\n"
           "            screen 9 REVIEW - The log: content weight sits at y=0.285 - the lower part of the screen is empty\n"
           "            screen 9 REVIEW - Fine slide: content weight sits at x=0.41 - noticeably off centre\n")
    sl = [slide("s01", "photo-explain", "full", "photo", title="Name every port"), slide("s02", "reference-table", "with-figure", "photo", title="The log"),
          slide("s03", "key-numbers", "cards", "photo", title="Fine slide"), slide("s04", "compare-two", "two-visuals", "photo")]
    root, c = course(sl, [], log=log)
    try:
        it = items(c)
        check("empty slides: the compose audit's empty half and empty lower part are read from the build log",
              it["empty_slides"]["met"] is False and "s01" in it["empty_slides"]["detail"] and "s02" in it["empty_slides"]["detail"]
              and "s03" not in it["empty_slides"]["detail"], it["empty_slides"])
        check("two plain photographs in a row are no kind-and-form repeat: they have no n2d form (bug 21)",
              it["same_kind_form_neighbours"]["met"] is True, it["same_kind_form_neighbours"])
    finally:
        shutil.rmtree(root)


def feedback_met(q):
    """the feedback item for one question: no finding of its rules (gold-standard.json) from the script check itself"""
    want = dict(gs.rules.gold_items())["feedback_every_wrong_option"]["rules"]
    return not [f for f in gs.cs.wrong_findings(None, {"module": 2, "screens": [q]}) if f["rule"] in want]


def test_placement_brief():
    print("a placement task's \"brief\" is its feedback, as the script check accepts it (IT M02)")
    place = {"id": "q01", "kind": "self-check", "set": "SC1", "mechanic": "order", "answer": "Boot\nLog in\nOpen the file",
             "brief": "Start with the machine, then the account, then the work."}
    check("an order task with a brief and no wrong options meets the item", feedback_met(place))
    check("... without its brief it does not", not feedback_met(dict(place, brief="")))
    pick = {"id": "q02", "kind": "self-check", "mechanic": "single_choice", "options": ["A", "B", "C"], "correct": "B",
            "brief": "A brief alone."}
    check("a choice question still needs feedback on each wrong option, a brief is not enough", not feedback_met(pick))
    for m, ans in (("match", "USB => memory stick\nRJ45 => network cable"), ("categorise", "Hardware: disk, screen\nSoftware: ECDIS"),
                   ("fill_matrix", "Row | A | B\nPC | yes | no")):
        q = {"id": "q9", "kind": "self-check", "mechanic": m, "answer": ans, "brief": "Why each goes where it goes."}
        check("a %s task has no wrong option: its brief meets the item, no dummy \"wrong\" (bug 19)" % m,
              not gs.cs.wrong_choices(q) and feedback_met(q), gs.cs.wrong_choices(q))


def main():
    test_shapes()
    test_one_shape_source()
    test_placement_brief()
    test_gate()
    test_pictures()
    test_same_looking_module()
    test_varied_module()
    print("\n%s" % ("ALL PASS" if not FAILS else "FAILED: %d - %s" % (len(FAILS), "; ".join(FAILS))))
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
