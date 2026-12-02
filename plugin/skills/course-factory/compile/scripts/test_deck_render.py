"""deck_render.py: which layout a slide gets, and the markup contract the deck engine, the editor and the checks read.
No browser, no build: plain dicts in, HTML out (well under a second)."""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import deck_render as dr  # noqa: E402

PASS, FAIL = [], []


def check(name, ok, detail=""):
    (PASS if ok else FAIL).append(name)
    print(("  ok    " if ok else "  FAIL  ") + name + (("  -> " + str(detail)[:400]) if detail and not ok else ""))


IMG = '<img src="../assets/img/x.jpg" alt="x">'
SVG = '<div class="fill fig"><svg viewBox="0 0 800 400"><rect width="800" height="400"/></svg></div>'


def slide(**kw):
    c = {"attrs": {"id": "s05", "data-title": "T", "data-cue": "Say: the cue.", "data-kind": "Theory"},
         "title": "The fuel tank", "label": "Theory", "place": "M01 · 5 / 19", "n": 5, "kind": "slide",
         "lines": [], "field": "text", "words": 0}
    c.update(kw)
    if "lines" in kw and "words" not in kw:
        c["words"] = sum(dr.wc(x) for _, x in kw["lines"])
    return c


def lines(*xs):
    return list(enumerate(xs, 1))


def layout_of(c):
    return dr.render(c)[1]


def main():
    few = lines("Filled to the top less a margin", "Room to expand")
    many = lines(*(["A line of about nine words that says one thing"] * 6))
    lots = lines(*(["A line of about nine words that says one thing"] * 8))

    # the photograph's real shape picks the layout
    check("a wide photo with few words fills the slide (photo-full)",
          layout_of(slide(fig=IMG, is_photo=True, aspect=1.6, lines=lines("Two tanks on the open deck"))) == "photo-full")
    check("a tall photo goes beside the words, never across (photo-side)",
          layout_of(slide(fig=IMG, is_photo=True, aspect=0.75, lines=lines("Two tanks on the open deck"))) == "photo-side")
    check("a wide photo with many words: beside them, its column as wide as it goes (photo-side)",
          layout_of(slide(fig=IMG, is_photo=True, aspect=1.6, lines=many)) == "photo-side")
    check("a panorama with some words runs as a band (photo-band)",
          layout_of(slide(fig=IMG, is_photo=True, aspect=2.6, lines=lines("Along the quay", "The bunker vessel alongside"))) == "photo-band")
    out, lay, _ = dr.render(slide(fig=IMG, is_photo=True, aspect=0.75, lines=few))
    check("photo-side carries the photo's shape (--ar) so its column follows it", "--ar:0.750" in out, out[:300])
    check("the first slide with a photo opens the module (section)",
          layout_of(slide(n=1, fig=IMG, is_photo=True, aspect=1.5, lines=few)) == "section")
    out, _, _ = dr.render(slide(n=1, fig=IMG, is_photo=True, aspect=1.5, lines=few))
    check("a wide photo on the opener is the whole ground, the title on a block over it",
          'class="slide L-section' in out and " wide" in out and '<div class="cap">' in out, out[:300])
    check("pins: a photograph with spots", layout_of(slide(fig=IMG, is_photo=True, aspect=1.5, spots={1: (10, 20)},
                                                         lines=lines("Hose", "Valve"))) == "pins")

    # drawings
    check("a wide drawing with a caption goes across the slide (figure-stage)",
          layout_of(slide(fig=SVG, fig_ar=2.0, lines=lines("The fuel's path"))) == "figure-stage")
    check("a drawing with its steps goes beside them (figure-side)",
          layout_of(slide(fig=SVG, fig_ar=1.2, lines=many)) == "figure-side")
    check("a 3D scene takes the stage", layout_of(slide(fig=SVG, is_3d=True, lines=few)) == "figure-stage")

    # what the slide's words are
    check("one value to remember, very large (number)",
          layout_of(slide(fig=IMG, is_photo=True, aspect=1.2, lines=lines("Filled to 98 %", "Room to expand"))) == "number")
    check("a table: \"a | b\" lines", layout_of(slide(lines=lines("Concept | Gas safe | ESD", "Failure | none | may"))) == "table")
    check("a claim to vote on (case)", layout_of(slide(claim="Methanol cannot meet the Code.", claim_is=False, lines=few)) == "case")
    check("ask + reveal beside a picture (case)", layout_of(slide(fig=IMG, is_photo=True, aspect=1, ask="Why?",
                                                                 reveal="Because.", reveal_lines=["Because."], lines=few)) == "case")
    check("two or three photos side by side (compare)",
          layout_of(slide(tiles=[{"img": IMG, "caption": "A"}, {"img": IMG, "caption": "B"}], lines=few)) == "compare")
    check("the recap", layout_of(slide(recap=True, lines=few)) == "recap")
    check("no picture: text, with a note", dr.render(slide(lines=lines("Words alone, said plainly.", "And again.")))[1:] ==
          ("text", "no visual - the words stand alone"))
    check("a task", layout_of(slide(task={"code": "SC1", "code_shown": True, "meta": ["10 min"], "before": [], "pic": ""},
                                    lines=few)) == "task")
    check("a layout asked for by name is used when the slide has what it needs",
          layout_of(slide(layout="figure-side", fig=SVG, fig_ar=2.0, lines=lines("x"))) == "figure-side")
    check("... and not when it lacks it (pins without a photo)", layout_of(slide(layout="pins", lines=few)) != "pins")

    # the contract the engine, the editor and the checks read
    out, lay, note = dr.render(slide(fig=SVG, fig_ar=1.2, lines=many))
    sec = re.match(r"<section ([^>]*)>", out).group(1)
    check("the section is .slide with its layout class and data-layout", 'class="slide L-figure-side' in sec
          and 'data-layout="figure-side"' in sec, sec)
    check("the cue and the title stay on the section (the classroom app reads them)",
          'data-cue="Say: the cue."' in sec and 'data-title="T"' in sec and 'id="s05"' in sec, sec)
    check("every approved line is marked for the editor and numbered in script order",
          re.findall(r'data-script-field="text" data-i="(\d+)"', out) == [str(i) for i in range(1, 7)], out)
    check("lines walk on Next: one stop each", re.findall(r'data-k="(\d+)"', out) == [str(i) for i in range(6)], out)
    check("the title is marked for the editor", '<h2 data-script-field="title">The fuel tank</h2>' in out)
    out, _, note = dr.render(slide(fig=SVG, fig_ar=1.2, lines=lots))
    sec = re.match(r"<section ([^>]*)>", out).group(1)
    check("more words than the layout holds: dense, and a note says how many", " dense" in sec and "80 words" in note, (sec, note))
    out, _, _ = dr.render(slide(fig=SVG, fig_ar=1.2, fig_walks=True, lines=many))
    check("a figure that walks its own lines leaves them unmarked (its steps light them)", "data-k=" not in out, out[:400])
    out, _, _ = dr.render(slide(fig=IMG, is_photo=True, aspect=1, lines=lines("Bunkering: fuel comes on board", "Two")))
    check("the term before \": \" is bold; the words are unchanged",
          "<b>Bunkering</b>: fuel comes on board" in out, out)
    out, _, _ = dr.render(slide(claim="Methanol cannot meet the Code.", claim_is=False, lines=lines("False - it can.")))
    check("a claim: its vote buttons, the right one marked, the answer waiting for the last Next",
          'data-v="f" class="ok"' in out and '<div class="answer reveal" data-k="1">' in out
          and 'data-script-field="claim"' in out, out)
    out, _, _ = dr.render(slide(fig=IMG, is_photo=True, aspect=1.5, spots={1: (100, 50), 2: (300, 60)}, px_w=1200,
                                ask="Name each part.", lines=lines("Hose", "Valve")))
    check("pins: one numbered pin per spot, placed in the photo's own pixels, the photo's width on the img",
          out.count('class="pin"') == 2 and 'data-x="100" data-y="50"' in out and 'data-px-w="1200"' in out, out)
    check("pins with a question: the names wait for their pin", 'class="reveal"' in out and 'data-script-field="ask"' in out, out)

    # the layouts list, the CSS and the knowledge file agree
    css = open(os.path.join(HERE, "..", "..", "..", "course-module-ui", "templates", "deck.css"), encoding="utf-8").read()
    missing = [x for x in dr.LAYOUTS if ".L-%s" % x not in css]
    check("deck.css styles every layout", not missing, missing)
    kn = json.load(open(os.path.join(HERE, "..", "..", "..", "course-module-ui", "knowledge", "layout-templates.json"),
                        encoding="utf-8"))["layouts"]
    check("layout-templates.json \"layouts\" lists the same layouts, in the same order", list(kn) == list(dr.LAYOUTS), list(kn))
    check("no colour is written in deck.css - every one comes from tokens.css",
          not re.findall(r"#[0-9a-fA-F]{3,8}\b|rgba?\(", css), re.findall(r"#[0-9a-fA-F]{3,8}\b|rgba?\(", css)[:5])
    check("no gradient, no drop shadow in the deck", not re.search(r"gradient\(|box-shadow:\s*(?!none)", css))

    print("\n%d passed, %d failed" % (len(PASS), len(FAIL)))
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
