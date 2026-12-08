# -*- coding: utf-8 -*-
"""test_check_slide_mix - the built deck's shapes, kinds of visual and photographs' topics (2.148.0).

    python test_check_slide_mix.py

A small course is written to a temporary folder: a module deck of seven teaching slides, a task launch and a recap, its
photographs' records and its script. Pinned:
  * six of seven teaching slides of one shape under three template names (reading-with-figure, worked-example,
    photo-explain column) - over the cap, the neighbours named, and the slide whose words fit an unused template is named
    with it (key-numbers);
  * the task launch between two slides parts them; two kinds of visual from seven slides is not judged (under eight);
  * a photograph with no "shows" on the first slide, and one whose "shows" is not a word of its slide, are named; a
    photograph that shows its slide's words passes;
  * "shape_why" in the script turns the shape findings into notes; a varied deck passes with exit code 0.
"""
from __future__ import annotations

import io
import json
import os
import shutil
import sys
import tempfile

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check_slide_mix as csm  # noqa: E402

PASS, FAIL = [], []


def check(name, ok, detail=""):
    (PASS if ok else FAIL).append(name)
    print(("  ok    " if ok else "  FAIL  ") + name + (("  -> " + str(detail)[:600]) if detail and not ok else ""))


def section(sid, tid, variant, visual="schematic", img="", title="", text=""):
    pic = ('<div class="fill fig"><img src="../assets/img/%s"></div>' % img if img else
           '<div class="fill fig"><svg viewBox="0 0 10 10"></svg></div>' if visual not in ("", "none") and variant != "text-only" else "")
    return ('<section class="slide" id="%s" data-script="%s" data-title="%s" data-visual="%s" data-template="%s.v1" '
            'data-variant="%s"><h2>%s</h2>%s<p data-script-field="text" data-i="1">%s</p></section>'
            % (sid, sid, title or sid, visual, tid, variant, title or sid, pic, text))


def course(root, sections, meta, screens, **top):
    mdir = os.path.join(root, "modules", "module01")
    os.makedirs(os.path.join(mdir, "presentation"))
    os.makedirs(os.path.join(mdir, "assets", "img"))
    os.makedirs(os.path.join(root, "working_claude", "script"))
    io.open(os.path.join(mdir, "presentation", "index.html"), "w", encoding="utf-8").write("<main>%s</main>" % "".join(sections))
    io.open(os.path.join(mdir, "assets", "img", "_photo_meta.json"), "w", encoding="utf-8").write(json.dumps(meta))
    script = dict({"module": 1, "course_language": "English", "operator_language": "en", "screens": screens}, **top)
    io.open(os.path.join(root, "working_claude", "script", "M01.json"), "w", encoding="utf-8").write(json.dumps(script))
    return root


def sl(sid, text, kind="schematic"):
    return {"id": sid, "kind": "slide", "title": sid, "visual_kind": kind, "visual": "x", "text": text, "notes": "- n", "minutes": 2}


def main():
    tmp = tempfile.mkdtemp(prefix="slide_mix_")
    try:
        dull = "The tank holds the fuel."
        nums = "First fill to 98 %.\nThen open at 10 bar.\nNext cool to -162 °C.\nFinally test 5 times."
        secs = [section("s01", "reading-with-figure", "figure-right", "photo", "open.jpg", "Information and computers", "Computers hold data."),
                section("s02", "worked-example", "figure", "photo", "chart.jpg", "Ports", "A port takes a cable."),
                section("s03", "photo-explain", "column", "photo", "port.jpg", "Ports again", "The port row."),
                section("t01", "task-launch", "tablet"),
                section("s04", "reading-with-figure", "figure-right", "schematic", "", "Numbers", nums.replace("\n", " ")),
                section("s05", "reading-with-figure", "figure-right"),
                section("s06", "figure-stage", "figure-top", "schematic"),
                section("s07", "reading-with-figure", "figure-left"),
                section("r01", "recap", "cards")]
        meta = {"open.jpg": {"title": "x"}, "chart.jpg": {"shows": "paper chart, dividers"},
                "port.jpg": {"shows": "port row, link lights"}}
        screens = [sl("s01", "Computers hold data.", "photo"), sl("s02", "A port takes a cable.", "photo"),
                   sl("s03", "The port row.", "photo"), sl("s04", nums), sl("s05", dull), sl("s06", dull), sl("s07", dull)]
        r = csm.check_deck(csm.decks(course(os.path.join(tmp, "a"), secs, meta, screens))[0])
        mf = r["mustfix"]
        # rule registry: the deck check words and levels its findings as the script check does (content_script.mix_verdicts)
        by = {}
        for f in r["findings"]:
            by.setdefault(f["rule"], []).append(f)
        check("six of seven teaching slides of one shape under three template names: over the cap, the slide that fits an "
              "unused template named with it", [f["level"] for f in by.get("t_shape_cap", [])] == ["NOTE"]
              and "6 of the module's 7 teaching slides have one layout - words-beside-picture" in by["t_shape_cap"][0]["detail"]
              and "s04 fits steps" in by["t_shape_cap"][0]["detail"], mf)
        nb = by.get("t_shape_neighbours", [{}])[0].get("detail", "")
        check("neighbours of one shape are named; the task launch between s03 and s04 parts them",
              "s01 + s02" in nb and "s03 + s04" not in nb and "s04 + s05" in nb, mf)
        check("under eight teaching slides the kinds of visual are not judged", "t_visual_mix" not in by, mf)
        check("the first slide's photograph with no \"shows\" and one off its slide's words are named; one that shows its "
              "slide's words passes",
              [f["detail"] for f in by.get("v_photo_topic", [])] == [
                  "photo topic: s01 open.jpg has no \"shows\" in its _photo_meta.json - it opens the module",
                  "photo topic: s02 chart.jpg shows \"paper chart, dividers\" - not a word of the slide's title or words"], mf)
        r2 = csm.check_deck(csm.decks(course(os.path.join(tmp, "b"), secs, meta, screens, shape_why="An old course."))[0])
        check("the shape findings are notes, with or without an old script's \"shape_why\"; notes never fail the deck check",
              [f for f in r2["findings"] if f["rule"].startswith("t_shape")]
              and not [f for f in r2["findings"] if f["rule"].startswith("t_shape") and f["level"] != "NOTE"]
              and csm.main([os.path.dirname(os.path.dirname(r2["deck"]))]) == 0, r2)
        navy = '<div class="fill fig"><svg viewBox="0 0 10 10"><text>x</text></svg></div>'
        light = '<div class="fill fig lt-light"><svg viewBox="0 0 10 10"><text>x</text></svg></div>'
        kit = '<div class="fill fig kit-fig"><svg data-kit="#k"></svg></div>'
        check("an authored drawing's form is the tone of its panel; a kit figure keeps its own form, a photo has none",
              csm.figure_form(navy) == "svg-navy" and csm.figure_form(light) == "svg-light" and csm.figure_form(kit) == ""
              and csm.figure_form('{"form": "flow"}') == "flow" and csm.figure_form('<img src="a.jpg">') == "", "")
        two = [{"id": "s04", "teach": True, "cls": "words-beside-picture", "kind": "figure", "form": csm.figure_form(navy)},
               {"id": "s07", "teach": True, "cls": "picture-stage", "kind": "figure", "form": csm.figure_form(navy)}]
        other = [dict(two[0]), dict(two[1], form=csm.figure_form(light))]
        check("two neighbouring figure slides on one navy panel are a pair of one look; on different panels they are not",
              [p[:2] for p in csm.sm.mix(two)["kind_pairs"]] == [("s04", "s07")] and not csm.sm.mix(other)["kind_pairs"], csm.sm.mix(two))
        varied = [section("s01", "opening", "photo", "photo", "ok.jpg", "Ports", "Ports and cables."),
                  section("s02", "reading-with-figure", "figure-right"), section("s03", "key-numbers", "cards", "none"),
                  section("s04", "reading-with-figure", "figure-left", "chart"), section("s05", "reference-table", "text-only", "none")]
        root = course(os.path.join(tmp, "c"), varied, {"ok.jpg": {"shows": "port, cable"}}, [sl("s01", "Ports and cables.", "photo")])
        check("a varied deck passes, exit code 0", csm.main([root]) == 0 and csm.check_deck(csm.decks(root)[0])["mustfix"] == [])
        bare = [section("s0%d" % i, "procedure" if i % 2 else "reference-table", "text-only", "none") for i in range(1, 7)] + \
               [section("s07", "reading-with-figure", "figure-right"),
                section("s08", "worked-example", "text-only", "none", text="Look at the photograph of the PC.")]
        root = course(os.path.join(tmp, "d"), bare, {}, [], shape_why="kept", visuals_why="kept")
        got = {f["rule"]: f["level"] for f in csm.check_deck(csm.decks(root)[0])["findings"]}
        check("pictures traded for variety: no picture on most slides, two in a row, and \"look at the photograph\" with no "
              "photograph are all found (IT 2.150 TEST); the words-only share is a must-fix (gate 9)",
              got.get("t_text_only_share") == "FAIL" and got.get("t_text_only_pair") == got.get("t_refers_to_picture") == "NOTE", got)
        check("no deck: exit code 2", csm.main([os.path.join(tmp, "none")]) == 2)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("\n%d passed, %d failed" % (len(PASS), len(FAIL)))
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
