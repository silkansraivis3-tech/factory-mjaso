# -*- coding: utf-8 -*-
"""test_slide_mix - a slide's shape class comes from its blueprint's grid, not its template's name (2.148.0).

    python test_slide_mix.py

Pinned:
  * every slide blueprint gets one of the classes of layout-templates.json "shapes", and the ones the eye sees as one
    shape share it: the five templates of the IT course's 94 look-alike slides are all words-beside-picture;
  * a mirror (figure-left) is the same class as its base; a template with no blueprint variant of that name falls back;
  * the kind of visual: photograph, a screen or document, figure, chart, table, cards, pair, annotated, 3D, none;
  * a photograph's recorded "shows" against the slide's words (IT M01 s01: no "shows" at all; a paper chart table on a
    slide about computers); the first slide must share a word with its own title or words;
  * the module's mix: the cap, neighbours of one class, too few kinds, neighbours of one kind and class.
"""
from __future__ import annotations

import os
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import slide_mix as sm  # noqa: E402

PASS, FAIL = [], []


def check(name, ok, detail=""):
    (PASS if ok else FAIL).append(name)
    print(("  ok    " if ok else "  FAIL  ") + name + (("  -> " + str(detail)[:500]) if detail and not ok else ""))


def main():
    every = [b["id"] for b in sm.BP["slides"]]
    check("every slide blueprint has a shape class, one of layout-templates.json \"shapes\"",
          set(sm.CLASS_OF) == set(every) and set(sm.CLASS_OF.values()) <= set(sm.CLASSES), sm.CLASS_OF)
    alike = ["reading-with-figure.figure-right", "worked-example.figure", "photo-explain.column", "explain-figure.figure-right",
             "long-explanation.model", "photo-explain.split", "scenario.picture-left", "true-false.picture"]
    check("the IT course's look-alike templates are one class: words-beside-picture",
          {sm.CLASS_OF[x] for x in alike} == {"words-beside-picture"}, {x: sm.CLASS_OF[x] for x in alike})
    want = {"figure-stage.figure": "picture-stage", "figure-stage.figure-top": "picture-stage",
            "photo-explain.full": "picture-ground", "opening.photo": "picture-ground", "drill.find-it": "picture-ground",
            "compare-two.two-visuals": "pair", "before-after.slider": "pair", "figure-stage.two": "pair",
            "reference-table.text-only": "table", "reference-table.with-figure": "table", "key-numbers.cards": "cards",
            "recap.cards": "cards", "procedure.text-only": "steps", "three-content-blocks.with-figure": "blocks-beside-picture",
            "explain-figure.text-only": "text", "opening.statement": "text", "worked-example.text-only": "text"}
    check("the other shapes, from their grids", {k: sm.CLASS_OF[k] for k in want} == want,
          {k: sm.CLASS_OF[k] for k in want if sm.CLASS_OF[k] != want[k]})
    check("a mirror is its base's class; a name with no such variant falls back to the template's first",
          sm.shape_class("reading-with-figure.v1", "figure-left") == "words-beside-picture"
          and sm.shape_class("key-numbers", "rows") == "cards" and sm.shape_class("task-x", "a") == ""
          and sm.template_class("procedure", picture=False) == "steps" and sm.template_class("procedure") == "words-beside-picture")
    vk = sm.visual_kind
    check("the kind of visual: photograph, screen or document, figure, chart, table, cards, pair, annotated, 3D, none",
          [vk("photo", "words-beside-picture", "a.jpg"), vk("photo", "", "log.png"),
           vk("photo", "", "a.jpg", "ransom message on a screen"), vk("schematic"), vk("flow_animation"), vk("chart"),
           vk("photo", "table"), vk("", "cards"), vk("photo", "pair"), vk("annotated_photo"), vk("model_3d"), vk("none"),
           vk("")]
          == ["photo", "screen", "screen", "figure", "figure", "chart", "table", "cards", "pair", "annotated", "3d", "none", "none"])
    title, text = "Information, data and computers", "Computers: their parts, ports and programs\nFiles: where they live"
    check("IT M01 s01: a photograph with no \"shows\" is named; one of a paper chart table is off the topic of the first slide",
          sm.photo_topic({}, title, text) == "no_shows"
          and sm.photo_topic({"shows": "chart table, paper chart, dividers"}, title, text,
                             "a ship's bridge office with a computer, a printer and a chart table", first=True) == "off_topic")
    check("... a photograph that shows the slide's words, or (past the first slide) what the script says its picture shows, "
          "passes - plural and -ing forms match",
          sm.photo_topic({"shows": "office computer, printer"}, title, text, first=True) is None
          and sm.photo_topic({"shows": "chart table"}, title, text, "a chart table and a computer") is None
          and sm.photo_topic({"shows": "port rows, link lights"}, "Ports", "A port takes a cable.") is None)
    check("a record from before 2.148 with \"seen\" and no \"shows\" is read by its \"seen\" (IT M01: every older course "
          "failed S2)", sm.photo_topic({"seen": "office computer with its printer"}, title, text, first=True) is None
          and sm.photo_topic({"seen": "chart table"}, title, text, first=True) == "off_topic"
          and sm.photo_topic({"shows": "office computer", "seen": "chart table"}, title, text, first=True) is None)
    import io
    import json
    import shutil
    import tempfile
    tmp = tempfile.mkdtemp()
    try:
        img = os.path.join(tmp, "modules", "module01", "assets", "img")
        os.makedirs(img)
        meta = {"a.jpg": {"seen": "a ship's office PC"}, "b.jpg": {"seen": "x", "shows": "the bridge"}, "c.jpg": {"title": "y"}}
        json.dump(meta, io.open(os.path.join(img, "_photo_meta.json"), "w", encoding="utf-8"))
        got = sm.migrate_shows(tmp)
        after = json.load(io.open(os.path.join(img, "_photo_meta.json"), encoding="utf-8"))
        check("migrate-shows writes \"shows\" from \"seen\" where it is missing, and touches nothing else",
              [n for _, ns in got for n in ns] == ["a.jpg"] and after["a.jpg"]["shows"] == "a ship's office PC"
              and after["b.jpg"]["shows"] == "the bridge" and "shows" not in after["c.jpg"] and not sm.migrate_shows(tmp), (got, after))
    finally:
        shutil.rmtree(tmp)
    tx = lambda pics: [{"id": "s%d" % i, "teach": True, "cls": "w" if p else "t", "kind": "f", "pic": p} for i, p in enumerate(pics)]
    m = sm.mix(tx([1, 0, 1, 1, 0, 0, 1, 1, 1, 1]))
    check("no picture on 3 of 10 teaching slides is over 20 %, and two in a row are named (IT 2.150 TEST, bug 28)",
          m["text_only"] and m["text_only"][0] == ["s1", "s4", "s5"] and m["text_pairs"] == [("s4", "s5")], m)
    check("... 2 of 10 apart is fine", not sm.mix(tx([1, 0, 1, 1, 1, 0, 1, 1, 1, 1]))["text_only"]
          and not sm.mix(tx([1, 0, 1, 1, 1, 0, 1, 1, 1, 1]))["text_pairs"])
    check("words that point at a picture are found; ordinary words are not",
          sm.refers_to_picture("Look at the photograph of the PC.") == "Look at" and sm.refers_to_picture("", "In the drawing, the pump")
          and not sm.refers_to_picture("Figure out the cost.") and not sm.refers_to_picture("The pump moves the fuel."))
    check("one shape source: a task launch and a recap are not teaching slides; an activity with its own figure is",
          not sm.teaching("task-launch.v1") and not sm.teaching("recap") and sm.teaching("reading-with-figure.v1")
          and sm.built_teaching("activity", {"figure": "a.jpg"}) and not sm.built_teaching("activity", {})
          and sm.shape_class("reference-table", "text-only") == "table")
    seq = lambda classes, kinds=None: [{"id": "s%d" % i, "teach": c != "-", "cls": c, "kind": (kinds or "f" * len(classes))[i]}
                                       for i, c in enumerate(classes)]
    m = sm.mix(seq(["w", "w", "t", "w", "s", "w", "w"]))
    check("the mix: 5 of 7 one class is over a third, two pairs of neighbours share one",
          m["cap"] and m["cap"][0] == "w" and len(m["cap"][1]) == 5 and [(a, b) for a, b, _ in m["neighbours"]]
          == [("s0", "s1"), ("s5", "s6")], m)
    m = sm.mix(seq(["w", "t", "s", "p", "w", "t", "s", "p"], "pfpfpfpf"))
    check("... a quarter is not over a third; a task screen between two slides parts them; 2 kinds of 8 slides are too few",
          m["cap"] is None and not m["neighbours"] and m["kinds"] == ["f", "p"]
          and not sm.mix(seq(["w", "-", "w"]))["neighbours"], m)
    m = sm.mix(seq(["w", "w", "t", "t"], "ppfx"))
    check("... neighbours of one kind and one class are named; one class, another kind is only a shape repeat",
          m["kind_pairs"] == [("s0", "s1", "p", "w")] and len(m["neighbours"]) == 2 and not m["kinds"], m)
    print("\n%d passed, %d failed" % (len(PASS), len(FAIL)))
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
