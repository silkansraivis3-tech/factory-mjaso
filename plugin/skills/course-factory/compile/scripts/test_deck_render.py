"""deck_render.py: the approved layout library, the writer's choice and settings drawn exactly, an unapproved layout
never drawn, the markup contract the deck engine, the editor and the checks read, and the variety notes.
No browser, no build: plain dicts in, HTML out (well under a second)."""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import deck_render as dr  # noqa: E402

PASS, FAIL = [], []
UI = os.path.join(HERE, "..", "..", "..", "course-module-ui")


def check(name, ok, detail=""):
    (PASS if ok else FAIL).append(name)
    print(("  ok    " if ok else "  FAIL  ") + name + (("  -> " + str(detail)[:400]) if detail and not ok else ""))


IMG = '<img src="../assets/img/x.jpg" alt="x">'
SVG = '<div class="fill fig"><svg viewBox="0 0 800 400"><rect width="800" height="400"/></svg></div>'
TILE = {"img": IMG, "caption": "A"}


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


def tag(out):
    return re.match(r"<section ([^>]*)>", out).group(1)


def main():
    few = lines("Filled to the top less a margin", "Room to expand")
    lots = lines(*(["A line of about nine words that says one thing"] * 8))

    # the library: twelve approved layouts, proposals apart
    check("the library is the twelve approved layouts, in order",
          dr.LAYOUTS == ("photo-full", "section", "pins", "figure-stage", "steps", "compare", "number", "table", "case", "band",
                         "task", "recap"), dr.LAYOUTS)
    kn = json.load(open(os.path.join(UI, "knowledge", "layout-templates.json"), encoding="utf-8"))
    check("every layout says what it shows, what it needs, its settings and how many items",
          all(set(v) >= {"shows", "needs", "settings", "items", "words"} for v in kn["layouts"].values()))
    css = open(os.path.join(UI, "templates", "deck.css"), encoding="utf-8").read()
    missing = [x for x in dr.LAYOUTS if ".L-%s" % x not in css]
    check("deck.css draws every approved layout", not missing, missing)
    check("deck.css draws every setting: side, share (third, half, most), the Navy ground",
          all(x in css for x in ('[data-side="left"]', '[data-share="third"]', '[data-share="half"]', '[data-share="most"]', ".slide.dark")))

    # what a layout needs: the slide's own value counts even when it is text
    check("a case with its claim as text, and a figure-stage with its drawing as HTML, have what they need",
          dr.needs("case", {"claim": "A tag stops the breaker closing."}) == ""
          and dr.needs("figure-stage", {"fig": "<div class=\"fig\"></div>"}) == ""
          and dr.needs("case", {}) == "a claim, choices, or ask + reveal" and dr.needs("steps", {}) == "",
          [dr.needs("case", {"claim": "x"}), dr.needs("figure-stage", {"fig": "<div>"}), dr.needs("case", {})])

    # every approved word reaches the deck, tagged for check_script_match: a scenario's choices, the right one and their
    # reasons; a worked example's ask and reveal on a table; the recap's summary questions
    out, _, _ = dr.render(slide(layout="case", fig=IMG, is_photo=True, aspect=1.5, lines=few, ask="What now?",
                                options=["Issue it", "Hold it"], correct=1, why_lines=["Not proved", "Right: hold"]))
    check("a scenario slide carries its choices, the right one marked, and one reason a choice",
          out.count('data-script-field="choices"') == 2 and 'data-correct="true">Hold it' in out
          and out.count('data-script-field="why"') == 2, out)
    out, _, _ = dr.render(slide(layout="table", fig=IMG, is_photo=True, aspect=1.5, lines=lines("50 V | 1 MOhm", "500 V | 0.3 MOhm"),
                                ask="Which applies?", reveal_lines=["The first"]))
    check("a worked example on a table carries its ask and its reveal",
          'data-script-field="ask"' in out and 'data-script-field="reveal"' in out, out)
    out, _, _ = dr.render(slide(layout="recap", recap=True, lines=lines("Permit - what it is", "Proving - before and after"),
                                asks=["What is a permit?", "When is a tester proved?"]))
    check("the recap shows each line under its summary question",
          out.count('data-script-field="asks"') == 2 and out.index("What is a permit?") < out.index("Permit"), out)

    task = {"code": "A1", "code_shown": False, "meta": ["20 min"], "before": [], "pic": "", "tablet": False}
    out, _, _ = dr.render(slide(layout="task", kind="activity", lines=few, task=task))
    pic_out, _, _ = dr.render(slide(layout="task", kind="activity", lines=few, task=dict(task, pic=IMG)))
    check("a room activity with no picture takes the width (no empty picture column); with a picture it keeps it",
          "solo" in tag(out).split('"')[1].split() and "solo" not in tag(pic_out).split('"')[1].split(), [tag(out), tag(pic_out)])

    # the writer's choice is drawn exactly
    out, lay, notes = dr.render(slide(layout="steps", side="left", share="most", tone="dark", fig=IMG, is_photo=True, aspect=1.5,
                                      lines=few))
    t = tag(out)
    check("the writer's layout and settings, exactly", lay == "steps" and 'data-side="left"' in t and 'data-share="most"' in t
          and " dark" in t and "side" in t.split('"')[1].split(), t)
    check("... and no note when the writer chose", not [x for x in notes if "no layout chosen" in x], notes)
    out, lay, _ = dr.render(slide(layout="steps", fig=SVG, fig_ar=2.2, lines=few))
    check("a wide drawing the writer put beside its steps stays beside them (the code never re-chooses)", lay == "steps", lay)

    # an unapproved layout is never drawn
    c = slide(layout="hexagon-grid", fig=IMG, is_photo=True, aspect=1.5, lines=few)
    probs = dr.check(c)
    out, lay, _ = dr.render(c)
    check("a layout that is not approved is a must-fix and is never drawn",
          probs and "not an approved layout" in probs[0] and lay in dr.LAYOUTS and "hexagon-grid" not in out, (probs, lay))
    saved = dr.CANDIDATES
    dr.CANDIDATES = ("timeline",)
    probs = dr.check(slide(layout="timeline", lines=few))
    dr.CANDIDATES = saved
    check("a proposal waiting for the owners is refused as such", probs and "waiting for the owners' approval" in probs[0], probs)
    probs = dr.check(slide(layout="pins", fig=IMG, is_photo=True, aspect=1.5, lines=few))
    check("a layout without what it needs (pins with no spots) is a must-fix", probs and "needs" in probs[0], probs)
    probs = dr.check(slide(layout="steps", side="up", share="all", tone="grey", fig=IMG, is_photo=True, lines=few))
    check("a setting the layout does not have is a must-fix, each named", len(probs) == 3, probs)

    # no choice: picked from the slide, and said
    pick = lambda **kw: dr.render(slide(**kw))
    out, lay, notes = pick(fig=IMG, is_photo=True, aspect=1.6, lines=lines("Two tanks on the open deck"))
    check("no choice: a wide photo with few words is photo-full, and the compile says no layout was chosen",
          lay == "photo-full" and any("no layout chosen" in x for x in notes), (lay, notes))
    check("... a 4:3 or a 16:9 photo is photo-full; a 1.9:1 or a 1.3:1 one is not (the fit gate's full-bleed 4:3 to 16:9)",
          [pick(fig=IMG, is_photo=True, aspect=a, lines=lines("Two tanks on the open deck"))[1] == "photo-full"
           for a in (4 / 3, 16 / 9, 1.9, 1.3)] == [True, True, False, False])
    check("... a panorama with a sequence is a band", pick(fig=IMG, is_photo=True, aspect=2.6, lines=lines("Hose on", "Transfer"))[1] == "band")
    check("... a photo with spots is pins", pick(fig=IMG, is_photo=True, aspect=1.5, spots={1: (10, 20)}, lines=few)[1] == "pins")
    check("... a wide drawing is figure-stage", pick(fig=SVG, fig_ar=2.0, lines=lines("The fuel's path"))[1] == "figure-stage")
    check("... a picture with many words is steps", pick(fig=SVG, fig_ar=1.2, lines=lots)[1] == "steps")
    check("... a number to remember", pick(fig=IMG, is_photo=True, aspect=1.2, lines=lines("Filled to 98 %", "Room"))[1] == "number")
    check("... table lines", pick(lines=lines("Concept | Gas safe | ESD", "Failure | none | may"))[1] == "table")
    check("... a claim", pick(claim="Methanol cannot meet the Code.", claim_is=False, lines=few)[1] == "case")
    check("... tiles", pick(tiles=[TILE, TILE], lines=few)[1] == "compare")
    check("... the recap", pick(recap=True, lines=few)[1] == "recap")
    check("... the first slide with a photo opens the module", pick(n=1, fig=IMG, is_photo=True, aspect=1.5, lines=few)[1] == "section")

    # defaults that suit the picture when the writer gave no setting
    t = tag(pick(layout="steps", fig=IMG, is_photo=True, aspect=0.75, lines=few)[0])
    check("a tall photo beside the words takes half the slide by default", 'data-share="half"' in t, t)
    t = tag(pick(layout="steps", fig=IMG, is_photo=True, aspect=1.6, lines=few)[0])
    check("a wide photo beside the words takes most of it by default", 'data-share="most"' in t, t)
    sides = [tag(pick(layout="steps", n=k, fig=IMG, is_photo=True, aspect=1, lines=few)[0]) for k in (1, 2)]
    check("the picture's side alternates by slide when the writer gave none", 'data-side="right"' in sides[0] and 'data-side="left"' in sides[1], sides)

    # the contract the engine, the editor and the checks read
    out, lay, notes = dr.render(slide(layout="steps", fig=SVG, fig_ar=1.2, lines=lots))
    t = tag(out)
    check("the section is .slide with its layout class and data-layout", 'class="slide L-steps' in t and 'data-layout="steps"' in t, t)
    check("the cue and the title stay on the section", 'data-cue="Say: the cue."' in t and 'data-title="T"' in t and 'id="s05"' in t, t)
    check("every approved line is marked for the editor and numbered in script order",
          re.findall(r'data-script-field="text" data-i="(\d+)"', out) == [str(i) for i in range(1, 9)], out)
    check("lines walk on Next: one stop each", re.findall(r'data-k="(\d+)"', out) == [str(i) for i in range(8)], out)
    check("the title is marked for the editor", '<h2 data-script-field="title">The fuel tank</h2>' in out)
    check("more words than the layout holds: dense, and a note says how many", " dense" in t and any("80 words" in x for x in notes), (t, notes))
    out, _, _ = dr.render(slide(layout="steps", fig=SVG, fig_ar=1.2, fig_walks=True, lines=lots))
    check("a figure that walks its own lines leaves them unmarked", "data-k=" not in out, out[:300])
    out, _, _ = dr.render(slide(layout="steps", fig=IMG, is_photo=True, aspect=1, lines=lines("Bunkering: fuel comes on board", "Two")))
    check("the term before \": \" is bold; the words are unchanged", "<b>Bunkering</b>: fuel comes on board" in out, out)
    out, _, _ = dr.render(slide(layout="case", claim="Methanol cannot meet the Code.", claim_is=False, lines=lines("False - it can.")))
    check("a claim: its vote, the right one marked, the answer waiting for the last Next",
          'data-v="f" class="ok"' in out and '<div class="answer reveal" data-k="1">' in out and 'data-script-field="claim"' in out, out)
    out, _, _ = dr.render(slide(layout="pins", fig=IMG, is_photo=True, aspect=1.5, spots={1: (100, 50), 2: (300, 60)}, px_w=1200,
                                ask="Name each part.", lines=lines("Hose", "Valve")))
    check("pins: one pin per spot, in percent of the photo (its own pixels over the width they were given in), in a box of "
          "the photo's shape, the names waiting",
          out.count('class="pin"') == 2 and "left:8.33%;top:6.25%" in out and '<div class="pinbox" style="--ar:1.5000">' in out
          and 'class="reveal"' in out and 'data-items="2"' in out, out)
    out, _, _ = dr.render(slide(layout="compare", tiles=[TILE, TILE, TILE], lines=lines("One", "Two", "Three")))
    check("compare: one column a picture, its name, its line; data-items is the pictures",
          out.count('class="col"') == 3 and 'data-items="3"' in out and out.count('data-script-field="text"') == 3, out)
    out, _, _ = dr.render(slide(layout="section", share="most", fig=IMG, is_photo=True, aspect=1.5, lines=few))
    check("section with share most: the photograph is the ground, the title on its block", '<div class="cap">' in out, out[:300])
    out, _, _ = dr.render(slide(layout="band", fig=IMG, is_photo=True, aspect=2.6, lines=lines("A", "B", "C", "D")))
    check("band: the stages in a row, as many columns as stages", "--n:4" in out and out.count("<li ") == 4, out)

    out, _, _ = dr.render(slide(layout="pins", fig=IMG, is_photo=True, aspect=1.5, spots={1: (0, 0), 2: (1600, 1066)}, px_w=1600,
                                lines=lines("Hose", "Valve")))
    check("a pin on the photo's edge is kept 3 % inside it", "left:3.00%;top:3.00%" in out and "left:97.00%;top:97.00%" in out, out)
    _, _, notes = dr.render(slide(layout="steps", fig=IMG, is_photo=True, aspect=1, lines=lines(*(["seven words in this one line here"] * 6)) [:6]))
    check("a slide over about 35 words on screen is a note", any("a slide carries about 35" in x for x in notes), notes)
    out, _, _ = dr.render(slide(layout="number", side="right", share="third", fig=IMG, is_photo=True, aspect=1.4, lines=lines("98 %: never full")))
    check("number: the photo is the ground, the value on a block over it (no picture column)",
          '<div class="cap">' in out and ' side' not in tag(out).split('"')[1] and 'data-share="third"' in tag(out), out[:300])
    out, _, _ = dr.render(slide(layout="case", fig=IMG, is_photo=True, aspect=1.3, claim="A claim.", claim_is=True, lines=few))
    check("case: the photo is the ground, the claim on a band under it with the vote beside it",
          '<div class="band">' in out and out.index('class="pic') < out.index('<div class="band">') < out.index('class="claim"') < out.index('class="vote"')
          and out.index('class="vote"') > out.index("</div>", out.index('class="claim"')), out[:600])
    out, _, _ = dr.render(slide(layout="case", fig=IMG, is_photo=True, aspect=1.3, options=["One", "Two", "Three"], correct=1, lines=few))
    check("case: the choices sit beside the words on the band, the right one marked", len(re.findall(r'class="opt[ "]', out)) == 3 and 'class="opt ok"' in out
          and out.index('class="words"') < out.index('class="opts"'), out[:600])
    out, _, _ = dr.render(slide(layout="case", claim="A claim.", claim_is=False, lines=few))
    check("case without a picture: the band is the whole slide", ' solo' in tag(out) and 'class="pic' not in out, out[:300])
    out, _, _ = dr.render(slide(layout="compare", tiles=[TILE, TILE], lines=lines("One", "Two")))
    check("compare: each picture's name and line on a block (.lab) over it", out.count('<div class="lab">') == 2, out)
    check("on the tablet the small kicker line is dropped (it would fall under 22 px)",
          re.search(r"@media \(max-width:1440px\),\(max-height:880px\)\{\.slide-kind\{display:none\}\}", css))

    # variety: measured, a note
    v = dr.variety([("Slide 1", "steps"), ("Slide 2", "steps"), ("Slide 3", "task"), ("Slide 4", "task")])
    check("two neighbouring slides in one layout is a note (task launches excepted)", len(v) == 1 and "Slide 1 and Slide 2" in v[0], v)
    v = dr.variety([("s%d" % k, x) for k, x in enumerate(["steps", "case", "steps", "number", "steps", "table", "steps"])])
    check("one layout on more than a third of the teaching slides is a note", any("steps on 4 of 7" in x for x in v), v)

    # the audits' defects found building a real module
    big = re.search(r"\.big\{[^}]*line-height:([\d.]+)", css)
    check("number: the very large value's line box holds its glyphs, so it never prints over the title or the lead",
          big and float(big.group(1)) >= 1.15, big and big.group(0))
    check("a line a step is on is marked by a tint behind it, on the light and the dark ground",
          re.search(r"\.slide \[data-i\]\.cur\{background:var\(--amber-wash-l\)\}", css)
          and re.search(r"\.slide\.dark \[data-i\]\.cur\{background:var\(--amber-wash-d\)\}", css))
    q = re.search(r"\.L-recap \.asks\{[^}]*font-size:var\(--fs\)", css)
    check("recap: the summary question is at the body size, not a fraction of the line's", bool(q))
    check("a 4:3 tablet gives the words more room on a half-and-half slide",
          re.search(r"max-aspect-ratio:7/5\)[^{]*\{\.side\[data-share=\"half\"\]\{--pw:4[0-9]vw\}", css))
    check("a 4:3 tablet gives a most-share slide's words more room too", re.search(r"\.side\[data-share=\"most\"\]\{--pw:5[0-9]vw\}\}", css))
    check("case: a claim is the band's headline, so the title is not shown twice",
          re.search(r"\.L-case \.words:has\(\.claim\) h2\{display:none\}", css))
    check("case: points before the choices take the wider column, and a band with no photograph is centred - PPP M06 s14 "
          "pushed its title off the top at 1024 x 768",
          re.search(r"\.L-case \.band:has\(\.opts\):has\(\.words \.pts,\.words \.steps\)\{grid-template-columns:minmax\(0,1\.25fr\)", css)
          and re.search(r"\.L-case\.solo \.band\{[^}]*align-items:center", css))
    check("case: a drawing is never under the band - it stands on the left, the band a column beside it (PPP M02 s06, "
          "M03 s32: the band hid the chart and the board drawing)",
          re.search(r"\.L-case:has\(>\.pic:not\(\.photo\)\)\{grid-template-columns:[^}]*grid-template-areas:\"pic band\"", css))
    check("case: on the last Next the answers that are not right fade, on either band",
          re.search(r"\.slide\.L-case\[data-last\] \.vote button:not\(\.ok\)", css) and re.search(r"\.slide\.L-case\.dark\[data-last\] \.vote button\.ok", css))
    check("a control in a slide keeps the 44 px touch target", re.search(r"\.slide \.kit-tap\{min-height:44px\}", css))
    check("table: the rows are at the body size (22 px floor), not larger", re.search(r"\.tbl\{[^}]*font-size:1em", css))

    no_colour = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    check("no colour is written in deck.css - every one comes from tokens.css",
          not re.findall(r"#[0-9a-fA-F]{3,8}\b|rgba?\(", no_colour), re.findall(r"#[0-9a-fA-F]{3,8}\b|rgba?\(", no_colour)[:5])
    check("no gradient, no drop shadow in the deck", not re.search(r"gradient\(|box-shadow:\s*(?!none)", no_colour))

    out = "".join(dr.items([(1, "Zero is 4 mA."), (2, "A broken wire drops the loop."), (3, "0 mA means the circuit has failed.")], "text"))
    check("a line that starts with a number that is not its own step number gets no step badge", out.count('class="n"') == 0, out)
    out = "".join(dr.items([(1, "1 Isolate"), (2, "2 Lock"), (3, "3 Test")], "text"))
    check("a numbered list keeps its step badges", out.count('class="n"') == 3, out)

    print("\n%d passed, %d failed" % (len(PASS), len(FAIL)))
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
