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

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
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
    check("a scenario slide carries its choices, the right one marked, and only the right choice's reason, lettered as it "
          "(the other reasons go to the instructor - a 1024 x 768 tablet holds four facts and four choices, not four reasons too)",
          out.count('data-script-field="choices"') == 2 and 'data-correct="true"><span>Hold it' in out
          and out.count('data-script-field="why"') == 1 and "Right: hold" in out and "Not proved" not in out
          and 'counter-reset:why 1' in out, out)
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
    st_out, _, _ = dr.render(slide(layout="steps", fig=IMG, is_photo=True, aspect=1.5,
                                   lines=lines("Reading at 1 minute | 120 MOhm", "Reading at 10 minutes | 300 MOhm")))
    check("a 'label | value' line outside a table shows its label bold and the bar as a dash, never a bare '|' (owner: "
          "'why are there these | lines?'); the approved bar stays in the words, hidden, so the words check still matches",
          '<b>Reading at 1 minute</b><span class="lt-sep"> | </span><span class="lt-v">120 MOhm</span>'
          in st_out and re.search(r"\.lt-sep\{display:none\}", css) and '.lt-v::before{content:"\\2013"' in css, st_out[-600:])
    sc_out, _, _ = dr.render(slide(layout="task", kind="task-slide", lines=lines("Alone on the tablet: isolation."),
                                   task=dict(task, pic=IMG, tablet=True, before=["What proves dead", "The insulation test"])))
    check("a task slide is one body size - few words are not set larger (no .grow), and what the set covers reads at body "
          "size, not small (SCMA M01 SC1: 'too small text')", " grow" not in tag(sc_out) and " dense" not in tag(sc_out)
          and re.search(r"\.L-task \.words>\.steps\.before\{[^}]*font-size:var\(--fs\)", css), tag(sc_out))
    # M01 a01: the deck showed the title, the minutes and the steps - the roles, the safety, what fails it and what to hand
    # in were in the script and dropped
    full = dict(task, meta=[("time", "46 min"), ("group", "Pairs"), ("where", "LV isolation board")],
                roles="A isolates and issues, B checks and signs; swap halfway.", report="The checklist, signed.",
                fails=[(1, "Own lock on the isolator"), (2, "Detector proved before and after")], done="Every lock checked.",
                safety="Isolation board only; no live testing.", pic=IMG, aspect=1.33,
                standin="The workshop LV isolation board with the lock-out kit.")
    out, lay, _ = dr.render(slide(layout="task", kind="activity", task=full,
                                  lines=lines("1 Identify the feeder.", "2 Isolate, lock off and tag.", "3 Prove dead.")))
    order = [out.find(x) for x in ('class="meta"', 'data-script-field="roles"', 'class="steps"', 'class="tband"', 'class="safety"')]
    check("task: meta row, roles, the steps, the bottom band, the safety line - in that order, each script field marked",
          lay == "task" and -1 not in order and order == sorted(order) and out.count('data-script-field="criteria"') == 2
          and 'data-script-field="report"' in out and 'data-script-field="safety"' in out, (order, out[:900]))
    check("task: the meta row names time, group, place and what to hand in; the band is one line of what fails it",
          '<dt>Time</dt><dd><span class="nb">46 min</span></dd>' in out and "<dt>Where</dt>" in out
          and '<dt>Hand in</dt><dd data-script-field="report">The checklist</dd>' in out
          and '<p class="fails"><b data-script-ignore>Fails if missed:</b> <span data-script-field="criteria" data-i="1">Own lock</span>'
          '<span data-script-field="criteria" data-i="2">Detector proved</span></p>' in out and "Done when" not in out, out)
    # SCMA M12: a03's report form printed raw ("HAND IN {'id'..."), a04's hand-in ended "... five headings and"
    form = [{"id": "rd", "ask": "Reading of the decisive test", "kind": "number"}, {"id": "dec", "ask": "Decision", "kind": "choice"}]
    out, _, _ = dr.render(slide(layout="task", kind="activity", task=dict(full, report=form), lines=lines("1 Run.", "2 Report.")))
    check("task: a simulator's report form is named with its size, never printed raw",
          "<dt>Hand in</dt><dd data-script-ignore>The report form (2 items)</dd>" in out and "{" not in tag(out) and "'id'" not in out, out[:900])
    check("a clause cut short never ends on a joining word",
          dr.first_clause("The root-cause report with its five headings and the feedback line.") == "The root-cause report with its five headings"
          and dr.first_clause("The checklist, signed.") == "The checklist")
    out, _, _ = dr.render(slide(layout="task", kind="activity", task=full,
                                lines=lines("Each trainee takes one fault.", "1 Write the report.", "2 Swap with a partner.", "3 Defend it.")))
    check("task: a lead line, then steps numbered from 1 - the lead above the list, each script number its own badge (SCMA M12 a04 '02 1 Write')",
          '<p class="lead" data-script-field="text" data-i="1">Each trainee' in out and out.count('<span class="n">') == 3
          and '<span class="n">1</span> Write' in out and out.index('class="lead"') < out.index('<ol class="steps">'), out[:1200])
    # SCMA M01 a01: about 150 words on the task slide - roles, five steps, a hand-in sentence, four fail sentences, safety
    a01 = dict(full, meta=[("time", "45 min"), ("group", "Pairs")],
               roles="A isolates and issues the permit, B checks and countersigns; swap halfway.",
               report="The isolation checklist signed by the instructor, with the permit as written and cancelled.",
               fails=[(1, "Isolator opened, locked off and tagged with the worker's own lock", ""),
                      (2, "Voltage detector proved on the proving unit before the test", ""),
                      (3, "Every phase tested dead at the point of work", ""),
                      (4, "The permit cancelled and the last lock removed only by its owner", "Last lock by its owner")],
               safety="Isolation board and proving unit only; no live testing on the feeder. The instructor checks every lock "
                      "before any test lead is touched.")
    out, _, notes = dr.render(slide(layout="task", kind="activity", task=a01, lines=lines(
        "1 Find the feeder on the drawing; check its label.", "2 Open, lock off and tag; one lock each.",
        "3 Prove the detector, test every phase at the point of work, prove it again.",
        "4 Write the permit for your partner's job; the partner checks it.", "5 Swap roles; cancel the permit; last lock off.")))
    w = out[out.index('<div class="words">'):]
    shown = " ".join(re.sub(r"<[^>]+>", " ", w[:w.index('<ol class="steps">')] + w[w.index("</ol>"):]).split())
    check("task (SCMA M01 a01): around the steps as written, about 30 words - a critical item by its \"short\" name or its "
          "first words, what to hand in and the safety line each its first clause, the roles left to the task page",
          dr.wc(shown) <= 40 and "no live testing" not in shown and "Last lock by its owner" in shown and "Isolator opened" in shown and "Every phase tested dead" in shown
          and "with the worker's own lock" not in shown and "The isolation checklist signed by the instructor" in shown
          and "as written and cancelled" not in shown and "The instructor checks every lock" not in shown
          and 'data-script-field="roles"' not in out, (dr.wc(shown), shown))
    check("... and with its five long steps the slide is still over 70 words: a note asks for shorter steps",
          any("words on the task slide" in x and "shorter steps" in x for x in notes), notes)
    _, _, notes = dr.render(slide(layout="task", kind="activity", task=dict(a01, roles=""), lines=lines(
        "1 Find and label the feeder.", "2 Lock off and tag.", "3 Prove dead at the point of work.", "4 Write the permit.",
        "5 Swap; cancel; last lock off.")))
    check("task: short steps keep the slide within about 70 words - no note", not [x for x in notes if "task slide" in x], notes)
    check("task: the tablet picture stands on the slide's own ground - no grey panel behind it (SCMA M01 t01)",
          re.search(r"\.L-task \.pic\.tablet\{background:none", css) and not re.search(r"\.L-task \.pic\.tablet\{background:var", css))
    check("task: a photo still to take shows its stand-in, and says so",
          '<p class="standin" data-script-ignore><b>Stand-in.</b> Photo to take: The workshop LV isolation board' in out
          and 'class="pic photo keep"' in out, out)
    out, _, _ = dr.render(slide(layout="task", kind="activity", lines=few, task=dict(full, fails=[])))
    check("task: no critical item - the band says when it is done (observe) instead",
          ">Done when:</b>" in out and 'data-script-field="observe"' in out and "Fails if" not in out, out)
    check("task: long fields are clamped by the layout, never spill (deck.css line-clamp on the roles, the band, the safety)",
          re.search(r"\.L-task \.roles\{[^}]*-webkit-line-clamp", css) and re.search(r"\.L-task \.tband p\{[^}]*-webkit-line-clamp", css)
          and re.search(r"\.L-task \.safety\{[^}]*-webkit-line-clamp", css))
    check("task: the lists keep their own height (no stretching; test_task_slide_rhythm.py measures the gaps)",
          re.search(r"\.L-task \.words>\.steps\{flex:0 0 auto", css) and not re.search(r"\.steps>li\{margin-top:auto\}", css))

    # one source photograph fits every screen: beside the words it fills its column's full height round its focus point
    # (SCMA M01 s05 and a01: a photo in the top half, Navy below); the column is one of three fixed widths
    out, _, _ = dr.render(slide(layout="table", fig=IMG, is_photo=True, aspect=1.0, share="third",
                                lines=lines("50 V | 1 MOhm", "500 V | 0.3 MOhm")))
    check("a photo beside the words: the picture .keep, in a share's column (.fit only narrows it on a 4:3 tablet)",
          "fit" in tag(out).split('"')[1].split() and "--par:1.0000" in tag(out) and 'class="pic photo keep"' in out
          and 'data-share="third"' in tag(out), out[:500])
    keep = re.search(r"\.pic\.keep>img\{([^}]*)\}", css)
    check("deck.css: a .keep photo fills its whole column (100 % by 100 %, cover) - never a band of Navy under it",
          keep and "width:100%" in keep.group(1) and "height:100%" in keep.group(1) and "object-fit:cover" in keep.group(1),
          keep and keep.group(1))
    widths = {k: float(re.search(r'\.side\[data-share="%s"\]\{--pw:([\d.]+)vw\}' % k, css).group(1)) for k in ("third", "half", "most")}
    check("deck.css's three column widths are deck_render.SHARE_VW; outside a 4:3 screen nothing makes a column follow its photo",
          widths == {k: float(v) for k, v in dr.SHARE_VW.items()} and ".fit" not in css.split("@media (max-aspect-ratio:7/5){")[0].split("/* ... and there")[0].replace(".side.fit[data-share]", ""), widths)
    four3 = re.search(r"@media \(max-aspect-ratio:7/5\)\{\s*\.side\.fit\[data-fit\]\{--pw:clamp\(var\(--pw-lo\),calc\(100vh \* var\(--par\) \* ([\d.]+)\)", css)
    b43 = {k: tuple(float(x) for x in re.findall(r'\.side\.fit\[data-fit="%s"\]\{--pw-lo:([\d.]+)vw;--pw-hi:([\d.]+)vw\}' % k, css)[0])
           for k in ("third", "half", "most")}
    check("... and on a 4:3 screen the lean column (FIT_LEAN, FIT_BOUNDS_43), the words first",
          four3 and float(four3.group(1)) == dr.FIT_LEAN and b43 == {k: tuple(map(float, v)) for k, v in dr.FIT_BOUNDS_43.items()},
          (four3 and four3.group(0), b43))
    check("a table never runs past its column over the photograph (SCMA M02 s14, M03 s21, s28): the words column is never "
          "narrower than its longest word, so the picture gives way and no cell breaks a word (3.1.2)",
          re.search(r"\.L-table \.words\{[^}]*min-width:0", css) and re.search(r"\.L-table \.tbl\{max-width:100%\}", css)
          and re.search(r"\.L-table\.side\{grid-template-columns:minmax\(min-content,1fr\) minmax\(0,var\(--pw\)\)\}", css)
          and re.search(r"\.L-table \.tbl th,\.L-table \.tbl td\{overflow-wrap:normal;word-break:normal", css)
          and "overflow-wrap:anywhere" not in css)
    case43 = {k: re.search(r'\.L-case\.side\.fit\[data-fit%s\]:has\(\.opts\)\{--pw:clamp\(([\d.]+)vw,calc\(100vh \* var\(--par\) \* \.42\),[\d.]+vw\)\}' % ("" if k == "half" else '="%s"' % k), css)
              for k in ("third", "half", "most")}
    check("a case with choices on a 4:3 screen: the share still sets the picture's width (third < half < most), never one width for all",
          all(case43.values()) and float(case43["third"].group(1)) < float(case43["half"].group(1)) < float(case43["most"].group(1)),
          {k: v and v.group(1) for k, v in case43.items()})
    # pins: M01 s13 showed 76 % and s02's pin 1 sat on blank wall - the generic ".pic>div" rule made the pin box the
    # column's shape, so the pins (in % of the box) left their parts
    pinrule = re.search(r"\.L-pins \.pic>\.pinbox\{([^}]*)\}", css)
    check("pins: the pin box keeps the photo's own shape over the generic .pic>div rule (higher specificity), covering the "
          "column no further than the pins' span allows",
          pinrule and "aspect-ratio:var(--ar" in pinrule.group(1) and "height:auto" in pinrule.group(1)
          and "max(100cqw,calc(100cqh * var(--ar,1.3333)))" in pinrule.group(1) and "calc(100cqw / var(--sx,1))" in pinrule.group(1)
          and "calc(100cqh * var(--ar,1.3333) / var(--sy,1))" in pinrule.group(1), pinrule and pinrule.group(1))
    out, _, _ = dr.render(slide(layout="pins", fig=IMG, is_photo=True, aspect=1.5, spots={1: (300, 400), 2: (1500, 600)}, px_w=1800,
                                lines=lines("Hose", "Valve")))
    m = re.search(r'class="pinbox" style="--ar:1.5000;--sx:([\d.]+);--sy:([\d.]+);--fx:([\d.]+);--fy:([\d.]+)"', out)
    sx, sy, fx, fy = map(float, m.groups()) if m else (0, 0, 0, 0)

    def window(s, f, v):
        """the part of the photo (0-1) a crop showing share v of it at object-position f shows"""
        return f * (1 - v), f * (1 - v) + v
    xs, ys = (300 / 1800.0, 1500 / 1800.0), (400 / 1200.0, 600 / 1200.0)
    ok = all(window(sx, fx, v)[0] <= xs[0] and window(sx, fx, v)[1] >= xs[1] for v in (sx, (sx + 1) / 2, 1)) \
        and all(window(sy, fy, v)[0] <= ys[0] and window(sy, fy, v)[1] >= ys[1] for v in (sy, (sy + 1) / 2, 1))
    check("pins: the span the pins take (--sx, --sy) and the crop's place (--fx, --fy) keep every pin in view at any crop the "
          "box allows (M01 s02: pin 1 on blank wall)", m and ok, out[:600])

    # every layout shows an ask and its reveal (SCMA M01 s22 compare and s13 photo-full dropped them)
    for lay, extra in (("compare", {"tiles": [TILE, TILE]}), ("photo-full", {"fig": IMG, "is_photo": True, "aspect": 1.5}),
                       ("figure-stage", {"fig": SVG, "fig_ar": 2.0}), ("band", {"fig": IMG, "is_photo": True, "aspect": 2.6}),
                       ("number", {"fig": IMG, "is_photo": True, "aspect": 1.3}), ("steps", {"fig": IMG, "is_photo": True, "aspect": 1.3}),
                       ("section", {"fig": IMG, "is_photo": True, "aspect": 1.3, "share": "most"})):
        out, got, _ = dr.render(slide(layout=lay, lines=lines("CAT IV 300 V", "CAT III 600 V"), ask="Which do you stop?",
                                      reveal="CAT IV 300 V - stop.", reveal_lines=["CAT IV 300 V - stop."], **extra))
        check("%s: its ask and its reveal are on the slide with the lines, the answer the next stop - two stops" % lay,
              got == lay and 'data-script-field="ask" data-k="0"' in out
              and re.search(r'class="answer (over )?reveal" data-k="1"', out)
              and 'data-script-field="reveal"' in out and sorted(set(re.findall(r'data-k="(\d+)"', out))) == ["0", "1"], out[-700:])
    # a slide opens whole: a plain list is one stop, an ask and its reveal two (fewer-clicks rule)
    for lay, extra in (("steps", {"fig": IMG, "is_photo": True, "aspect": 1.3}), ("table", {"fig": IMG, "is_photo": True, "aspect": 1.3}),
                       ("recap", {}), ("band", {"fig": IMG, "is_photo": True, "aspect": 2.6}), ("section", {"fig": IMG, "is_photo": True, "aspect": 1.3})):
        ls = lines("Alpha | one", "Bravo | two", "Charlie | three", "Delta | four", "Echo | five", "Foxtrot | six")
        out, _, _ = dr.render(slide(layout=lay, lines=ls, recap=lay == "recap", **extra))
        check("%s: a plain list of six lines shows whole - no stop at all, one view" % lay, "data-k=" not in out, out[:400])
    out, _, _ = dr.render(slide(layout="case", lines=lines("A", "B", "C", "D"), ask="Which?", reveal="B.", reveal_lines=["B."]))
    check("case: facts shown at once, the question, then the answer on one Next",
          sorted(set(re.findall(r'data-k="(\d+)"', out))) == ["0", "1"] and 'class="facts"' in out, out)
    LINED = SVG + '<script type="application/json" id="n2-s05">{"steps":[{"line":1},{"line":2},{"line":3}]}</script>'
    out, _, _ = dr.render(slide(layout="steps", fig=LINED, fig_walks=True, lines=lines("One", "Two", "Three"), ask="Why?",
                                reveal="Because.", reveal_lines=["Because."]))
    check("a drawing that lights its lines beside a question: a stop a line, the question, its answer",
          sorted(set(re.findall(r'data-k="(\d+)"', out))) == ["0", "1", "2", "3", "4"], out)
    out, _, _ = dr.render(slide(layout="steps", fig=LINED, fig_walks=True, lines=lines("1", "2", "3", "4", "5"), ask="Name each part."))
    check("five lines a drawing lights beside a question, no answer: a stop a line and the question (GB M17 s07)",
          sorted(set(re.findall(r'data-k="(\d+)"', out))) == ["0", "1", "2", "3", "4", "5"], out)
    out, _, notes = dr.render(slide(layout="steps", fig=LINED, fig_walks=True, lines=lines("1", "2", "3", "4", "5", "6", "7"), ask="Why?",
                                    reveal="Because.", reveal_lines=["Because."]))
    check("... but past six lines the lines show whole and only the answer is a Next",
          sorted(set(re.findall(r'data-k="(\d+)"', out))) == ["0", "1"], out)
    out, _, notes = dr.render(slide(layout="steps", fig=IMG, is_photo=True, aspect=1.3, build=True, lines=lines("1", "2", "3", "4", "5", "6", "7")))
    check("the writer's \"build\" steps a list one line a stop - and a note says it is too many Nexts",
          len(set(re.findall(r'data-k="(\d+)"', out))) == 7 and any("Nexts" in x for x in notes), (out[:300], notes))
    # M01 s19: "Next walks its lines twice" - the answer's lines carried data-i 0.., so a figure step lighting line 1 lit an
    # answer line too, and n2d_check counted them as slide lines
    out, _, _ = dr.render(slide(layout="steps", fig=SVG, fig_walks=True, lines=lines("One", "Two", "Three"), ask="PI?",
                                reveal_lines=["PI - 0.9.", "Action - not in service."]))
    nums = re.findall(r'data-i="(\d+)"', out)
    check("only the slide's own lines carry data-i - each number once; the answer lines carry none",
          nums == ["1", "2", "3"] and 'data-script-field="reveal" data-i' not in out, nums)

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
    check("... a 2.2:1 photo is not a band: the band box would show under 3/4 of it (SCMA M09 s10)",
          pick(fig=IMG, is_photo=True, aspect=2.2, lines=lines("Hose on", "Transfer"))[1] != "band")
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
    out, lay, notes = dr.render(slide(layout="steps", fig=SVG, fig_ar=1.2, build=True, lines=lots))
    t = tag(out)
    check("the section is .slide with its layout class and data-layout", 'class="slide L-steps' in t and 'data-layout="steps"' in t, t)
    check("the cue and the title stay on the section", 'data-cue="Say: the cue."' in t and 'data-title="T"' in t and 'id="s05"' in t, t)
    check("every approved line is marked for the editor and numbered in script order",
          re.findall(r'data-script-field="text" data-i="(\d+)"', out) == [str(i) for i in range(1, 9)], out)
    check("a \"build\" list walks on Next: one stop each", re.findall(r'data-k="(\d+)"', out) == [str(i) for i in range(8)], out)
    check("the title is marked for the editor", '<h2 data-script-field="title">The fuel tank</h2>' in out)
    check("more words than the layout holds: dense, and a note says how many", " dense" in t and any("80 words" in x for x in notes), (t, notes))
    out, _, _ = dr.render(slide(layout="steps", fig=SVG, fig_ar=1.2, fig_walks=True, lines=lots))
    check("a figure that walks its own lines leaves them unmarked", "data-k=" not in out, out[:300])
    out, _, _ = dr.render(slide(layout="steps", fig=IMG, is_photo=True, aspect=1, lines=lines("Bunkering: fuel comes on board", "Two")))
    check("the term before \": \" is bold; the words are unchanged", "<b>Bunkering</b>: fuel comes on board" in out, out)
    out, _, _ = dr.render(slide(layout="pins", fig=IMG, is_photo=True, aspect=1.5, spots={1: (100, 50), 2: (300, 60)}, px_w=1200,
                                lines=lines("1 Isolator open - the isolating gap", "2 Hasp")))
    check("a pins legend numbers its lines once: a line that starts with its own number keeps it unseen (.n) - SCMA M01 s02 "
          "read \"1 1 Isolator open\"",
          re.search(r"\.steps \.n,\.legend \.n\{display:none\}", css)
          and '<span class="n">1</span> <b>Isolator open</b> - the isolating gap' in out and '<span class="n">2</span> Hasp' in out
          and "1 Isolator open - the isolating gap" in re.sub(r"<[^>]+>", "", out), out)
    out, _, _ = dr.render(slide(layout="case", claim="Methanol cannot meet the Code.", claim_is=False, lines=lines("False - it can.")))
    check("a claim: its vote, the right one marked, the answer waiting for the last Next",
          'data-v="f" class="ok"' in out and '<div class="answer reveal" data-k="1">' in out and 'data-script-field="claim"' in out, out)
    out, _, _ = dr.render(slide(layout="pins", fig=IMG, is_photo=True, aspect=1.5, spots={1: (100, 50), 2: (300, 60)}, px_w=1200,
                                ask="Name each part.", lines=lines("Hose", "Valve")))
    check("pins: one pin per spot, in percent of the photo (its own pixels over the width they were given in), in a box of "
          "the photo's shape, the names waiting",
          out.count('class="pin"') == 2 and "left:8.33%;top:6.25%" in out and '<div class="pinbox" style="--ar:1.5000;' in out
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
    out, _, _ = dr.render(slide(layout="number", side="right", share="third", fig=IMG, is_photo=True, aspect=1.0, lines=lines("98 %: never full")))
    check("number: the picture beside the value (a picture column), the value very large, its meaning under it",
          "side" in tag(out).split('"')[1].split() and 'data-share="third"' in tag(out) and '<div class="cap">' not in out
          and out.index('class="big"') < out.index('data-script-field="text"'), out[:400])
    # M01 s14 "The floor to remember": the value is megohms - a unit the number layout did not know showed a bare "1"
    out, lay, _ = dr.render(slide(layout="number", fig=IMG, is_photo=True, aspect=1.33,
                                  lines=lines("1 MΩ at 500 V DC", "the least a circuit above 50 V should show")))
    check("number: 1 MΩ is a number with its unit - drawn big, the photo beside it, both lines its meaning",
          lay == "number" and '<p class="big" data-script-ignore aria-hidden="true">1<small>MΩ</small></p>' in out
          and out.count('class="lead"') == 2, out[:600])
    check("... and the value is shown once: the line it starts shows only its meaning, its words still the approved line",
          '<span class="said"><span class="nb">1 MΩ</span> </span>at <span class="nb">500 V</span> DC</p>' in out
          and re.search(r"\.L-number \.said\{display:none\}", css), out[:900])
    # SCMA M01 s25: the big "1 MΩ", then the same "1 MΩ" line again under it
    out, _, _ = dr.render(slide(layout="number", fig=IMG, is_photo=True, aspect=1.33,
                                lines=lines("1 MΩ", "at 500 V DC - below it, find the cause")))
    w = out[out.index('<div class="words">'):]
    check("number: a first line that is only the value IS the big value (its own field) - never shown twice",
          '<p class="big" data-script-field="text" data-i="1">1<small> MΩ</small></p>' in w and w.count("MΩ") == 1
          and w.count('class="lead"') == 1, w)
    # SCMA M05 s05 / s28: "20-80 %" and "18/16/13" showed only the first number big, the rest on a small line under it
    for first, val, unit in (("20-80 %", "20-80", "<small> %</small>"), ("18/16/13", "18/16/13", ""), ("4–20 mA", "4–20", "<small> mA</small>")):
        out, lay, _ = dr.render(slide(layout="number", fig=IMG, is_photo=True, aspect=1.33, lines=lines(first, "what it means")))
        w = out[out.index('<div class="words">'):]
        nc = ' style="--nc:%d"' % len(val) if len(val) > 4 else ""
        check("number: a range or a set of numbers (%s) is the big value as a whole, on one line" % first,
              lay == "number" and '<p class="big"%s data-script-field="text" data-i="1">%s%s</p>' % (nc, val, unit) in w
              and w.count('class="lead"') == 1, w)
    out, _, _ = dr.render(slide(layout="number", fig=IMG, is_photo=True, aspect=1.33, lines=lines("20-80 % of the travel", "below 10 % it struggles")))
    w = out[out.index('<div class="words">'):]
    check("... and a range that starts a line is drawn whole, the line showing only its meaning",
          '<p class="big" style="--nc:5" data-script-ignore aria-hidden="true">20-80<small>%</small></p>' in w
          and '<span class="said">20-<span class="nb">80 %</span> </span>of the travel' in w, w)
    check("... and deck.css keeps a long value on one line, sized to its characters",
          re.search(r'\.big\[style\*="--nc"\]\{white-space:nowrap;font-size:min\(', css), "")
    # SCMA M05 s25: compare with a question and its reveal - the words shared the tiles' grid area, the reveal lay over the
    # middle photograph and was cut
    tiles = [{"name": n, "line": "a line", "img": '<img src="x.jpg" alt="">', "aspect": 1.3} for n in ("A", "B", "C")]
    out, lay, _ = dr.render(slide(layout="compare", tiles=tiles, ask="Which one?", reveal_lines=["A - because"],
                                  lines=lines("A | one", "B | two", "C | three")))
    check("compare: the question and its reveal come after the tiles, in their own block",
          lay == "compare" and out.index('class="cols"') < out.index('<div class="words">') < out.index('class="ask"')
          < out.index('class="answer reveal"'), out[:900])
    check("... and deck.css gives that block its own row under the tiles, never the tiles' area",
          re.search(r'\.L-compare:has\(>\.words\)\{grid-template-rows:auto auto minmax\(0,1fr\) auto;grid-template-areas:"kick" "head" "body" "under"\}', css)
          and re.search(r"\.L-compare>\.words\{grid-area:under", css), "")
    out, _, _ = dr.render(slide(layout="case", fig=IMG, is_photo=True, aspect=1.3, claim="A claim.", claim_is=True, lines=few))
    check("case: the picture of the thing beside the words (a picture column), the claim with its vote right under it",
          "side" in tag(out).split('"')[1].split() and "data-side=" in tag(out) and '<div class="band">' not in out
          and out.index('class="claim"') < out.index('class="vote"') < out.index('class="answer'), out[:600])
    # M02 s16: the choices sat apart in the lower right, far from the question
    out, _, _ = dr.render(slide(layout="case", fig=IMG, is_photo=True, aspect=1.33, ask="What is the first corrective work?",
                                lines=lines("70 m screened motor cable", "Occasional over-current trips"),
                                options=["End the screen 360°", "Earth it halfway", "Replace the transmitter"], correct=0,
                                why_lines=["Makers: a 360-degree termination.", "One whitepaper warns.", "The victim."]))
    w = out[out.index('<div class="words">'):]
    check("case with choices: facts, then the question, then the choices directly under it, then the reasons - one column",
          w.index('class="facts"') < w.index('class="ask"') < w.index('class="opts"') < w.index('class="answer')
          and "</div>" not in w[w.index('class="ask"'):w.index('class="opts"')], w[:900])
    check("case: the choices are buttons, the right one marked", len(re.findall(r'class="opt[ "]', out)) == 3 and 'class="opt ok"' in out)
    check("case: the answer takes the room under the question and the choices, its lines in the middle of it - never over the "
          "picture (SCMA M01 s07, s15: \"answers should be on the bottom\"; GB M07 s05: large, in the free space)",
          'answer over' not in out and w.index('class="opts"') < w.index('class="answer reveal why"') < w.rindex("</div>")
          and re.search(r"\.L-case:not\(\.solo\) \.words>\.answer\{flex:1 1 auto;align-content:center", css)
          and "margin-top:auto" not in re.search(r"\.L-case:not\(\.solo\) \.words>\.answer\{[^}]*\}", css).group(0), out[-900:])
    o2, _, _ = dr.render(slide(layout="case", fig=IMG, is_photo=True, aspect=0.61, lines=lines("The pump is running.", "It reads zero."),
                               ask="What does he do first?", reveal="First - fit the shorting link.",
                               reveal_lines=["First - fit the shorting link."]))
    w2 = o2[o2.index('<div class="words">'):]
    check("case with ask and reveal beside a photo: the reveal in the words column, after the question",
          'data-layout="case"' in o2 and 'answer over' not in o2 and w2.index('class="ask"') < w2.index('class="answer reveal"'), w2)
    check("case: a choice's words are one span, so a button never lays \"4-20 mA\" out in pieces",
          '<span>End the screen <span class="nb">360°</span></span>' in out or "<span>End the screen 360°</span>" in out, out)
    # M02 s04: a 60-word answer paragraph - the answer is shown as short lines, a label apart where a line has one
    rev = ("Not emergency service. Two cooling units, so one lost still holds the temperature. Safe start at 45 °C. "
           "Alarm: audible and visual at a manned control station.")
    out, _, _ = dr.render(slide(layout="case", fig=IMG, is_photo=True, aspect=1.33, lines=lines("Base ambient: 45 °C"),
                                ask="What would you demand?", reveal=rev, reveal_lines=[rev]))
    ans = out[out.index('class="answer'):]
    field = re.search(r'data-script-field="reveal"[^>]*>(.*?)</p>', ans).group(1)
    check("case: the reveal is short lines, one a sentence, a \"label: text\" line with its label apart",
          ans.count('class="rv"') == 4 and '<b class="rl">Alarm</b><span class="sep">: </span>' in ans, ans[:900])
    check("... and its words (what check_script_match reads) are the approved answer exactly",
          " ".join(re.sub(r"<[^>]+>", "", field).split()) == " ".join(rev.split()), field)
    out, _, _ = dr.render(slide(layout="case", fig=IMG, is_photo=True, aspect=1.33, lines=few, ask="Which?", options=["A", "B"],
                                correct=0, why_lines=["Because."], reveal_lines=["The answer."]))
    check("case with choices: a reveal written beside the reasons is shown too, never dropped",
          'data-script-field="why"' in out and 'data-script-field="reveal"' in out, out[-500:])
    out, _, _ = dr.render(slide(layout="case", claim="A claim.", claim_is=False, lines=few))
    check("case without a picture: the words take the slide (the compile reports it)", ' solo' in tag(out) and 'class="pic' not in out, out[:300])
    out, _, _ = dr.render(slide(layout="compare", tiles=[TILE, TILE], lines=lines("One", "Two")))
    check("compare: each picture's name and line under it (.lab)", out.count('<div class="lab">') == 2, out)
    out, lay, _ = dr.render(slide(layout="compare", tiles=[dict(TILE, caption=n, line="One line.", aspect=1.33) for n in
                                                           ("Float", "Radar", "Capacitive", "Pressure")]))
    check("compare: 2-4 real things side by side, each its photo (in its own shape), its name and one line",
          lay == "compare" and out.count('class="col"') == 4 and out.count('<p class="line" data-script-ignore>One line.</p>') == 4
          and out.count('class="pic photo keep"') == 4 and 'data-items="4"' in out, out[:700])
    out, _, _ = dr.render(slide(layout="compare", tiles=[dict(TILE, caption="PVC", line="70 °C at the conductor"),
                                                         dict(TILE, caption="XLPE", line="90 °C; more current at the same size")],
                                lines=lines("PVC | 70 °C at the conductor", "XLPE | 90 °C; more current than PVC at the same size")))
    check("compare: a tile's name and line already in the slide's words under it show once (SCMA M02 s05)",
          "<h3" not in out and 'class="line"' not in out and out.count("<b>PVC</b>") == 1 and out.count("<b>XLPE</b>") == 1, out[-900:])
    out, _, _ = dr.render(slide(layout="compare", tiles=[dict(TILE, caption="Float", line="Rides the level"),
                                                         dict(TILE, caption="Radar", line="Times the echo")],
                                lines=lines("Cheap and simple", "No moving parts")))
    check("compare: a name and line the slide's words do not say stay",
          out.count("<h3") == 2 and out.count('class="line"') == 2, out[-900:])

    # a number and its unit stay together, and mm2 / m3 are written with their small 2 and 3 - every layout, words unchanged
    out, _, _ = dr.render(slide(layout="case", title="A cooled room: 35 °C instead of 45 °C?", lines=lines("Cable 20 mm | 314 mm2"),
                                ask="Seven cables: 7 x 314 = 2 199 mm2, 44 % of 5 000 - allowed?", reveal_lines=["No."]))
    check("units: \"35 °C\", \"2 199 mm2\", \"44 %\" each one unbreakable piece; mm2 drawn mm²",
          '<span class="nb">35 °C</span>' in out and '<span class="nb">2 199 mm<sup>2</sup></span>' in out
          and '<span class="nb">44 %</span>' in out and "mm<sup>2</sup>" in out, out[:900])
    check("... and the text the editor and the script check read is still the approved words",
          "35 °C instead of 45 °C?" in re.sub(r"<[^>]+>", "", out) and "2 199 mm2, 44 %" in re.sub(r"<[^>]+>", "", out))
    check("... the CSS keeps the piece on one line", re.search(r"\.nb\{white-space:nowrap\}", css))
    check("units: a number with no unit, a word after a number, and an M02-style module code are left alone",
          dr.units("Step 3 to 5 steps, M02 m2x") == "Step 3 to 5 steps, M02 m2x", dr.units("Step 3 to 5 steps, M02 m2x"))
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
    check("case: a claim is the headline, so the title is not shown twice",
          re.search(r"\.L-case:has\(\.claim\)>h2\{display:none\}", css))
    check("the title and its words are one group from the top: no auto margins or spreading between the blocks (SCMA M01 "
          "s24: two points floated mid-screen) and never centring (PPP M06 s14 pushed its title off the top)",
          not re.search(r"\.side>\.words>\*[^{]*\{margin-top:auto\}", css) and not re.search(r"\.side>\.words::after", css)
          and not re.search(r"\.(?:side>|L-case |L-number |L-task )\.words\{[^}]*justify-content:(?:center|space-)", css))
    out, _, _ = dr.render(slide(layout="steps", fig=IMG, is_photo=True, aspect=1.4,
                                lines=lines("Fault current, time, distance", "PPE is the last line")))
    big_out, _, _ = dr.render(slide(layout="steps", fig=IMG, is_photo=True, aspect=1.4, lines=lots))
    check("a short words column is filled by larger type (.grow, --grow), a full one is not",
          " grow" in tag(out) and "--grow:1.50" in tag(out) and " grow" not in tag(big_out)
          and re.search(r"\.slide\.grow\{--fs:calc\([^}]*var\(--grow", css), (tag(out), tag(big_out)))
    check("a short column is set larger by 1.5 at most (it was 1.7)",
          dr.GROW == ((16, 1.5), (22, 1.3), (28, 1.15)) and dr.grow(8) == 1.5 and dr.grow(20) == 1.3 and dr.grow(29) is None)
    out, _, _ = dr.render(slide(layout="case", fig=SVG, fig_ar=1.4, lines=few, ask="Why?", reveal_lines=["Because."]))
    check("case: a drawing is never under the words - it stands whole in its own column beside them (PPP M02 s06, M03 s32)",
          "side" in tag(out).split('"')[1].split() and 'class="pic sheet"' in out, out[:400])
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

    # one title size, a table's header only when it is one, the tone of a layout, the dark cap
    check("title sizes: the case and the task share one smaller title (the two with most beside it), the rest the one size",
          re.search(r"\.L-case h2,\.L-task h2\{[^}]*font-size:calc\(var\(--fs-h\) \* \.9\)", css)
          and not re.search(r"(?<!,)\.L-task h2\{[^}]*font-size", css))
    cells = lines("Duty | Choose | Because", "Fuse | Short circuit | Cuts the current", "Relay | Overload | Opens the circuit")
    out, _, _ = dr.render(slide(layout="table", fig=IMG, is_photo=True, aspect=1.3, lines=cells))
    check("a table whose first line reads as a header draws it as one", out.count("<th>") == 3, out)
    data = lines("Supply swing | +6 %", "Load swing | -10 %", "Dead band | 2 %")
    out, _, _ = dr.render(slide(layout="table", fig=IMG, is_photo=True, aspect=1.3, lines=data))
    check("a first data row (it has numbers) is never drawn as a header", "<th>" not in out, out)
    out, _, _ = dr.render(slide(layout="table", fig=IMG, is_photo=True, aspect=1.3, lines=data, header=True))
    check("... unless the writer says it is one (\"header\": true), and the writer's false wins over a header look",
          out.count("<th>") == 2 and "<th>" not in dr.render(slide(layout="table", fig=IMG, is_photo=True, aspect=1.3,
                                                                 lines=cells, header=False))[0], out)
    out, _, _ = dr.render(slide(layout="table", fig=IMG, is_photo=True, aspect=1.8, share="third", lines=cells))
    check("a wide photo in a third takes a half (data-share), and a 4:3 tablet still bounds its column by the third asked for "
          "(data-fit)", 'data-share="half"' in tag(out) and 'data-fit="third"' in tag(out), tag(out))
    check("a photo that its column would crop past the floor on a 1280 x 800 screen takes the next share up - three widths "
          "only; every photo from 3:5 to 16:9 is then shown at the floor",
          [dr.photo_share("third", ar) for ar in (0.6, 1.0, 1.4, 1.6, 1.8)] == ["third", "third", "third", "half", "half"]
          and dr.photo_share("most", 0.6) == "most"
          and all(min(r, ar) / max(r, ar) >= dr.FOCUS_SHOWN for ar in (0.6, 1.0, 1.4, 1.8) for r in [
              (dr.SHARE_VW[dr.photo_share("third", ar)] * 12.8 + dr.PAD_X) / 800.0]))
    check("tone follows the layout: a value, an opener, a question and a full photograph dark; a drawing never on Navy; "
          "the writer's tone wins",
          [dr.tone_of(slide(), x) for x in ("number", "section", "case", "photo-full", "steps", "table")] ==
          ["dark", "dark", "dark", "dark", "light", "light"]
          and dr.tone_of(slide(fig=SVG), "case") == "light" and dr.tone_of(slide(tone="dark", fig=SVG), "steps") == "dark"
          and dr.tone_of(slide(tone="light"), "case") == "light")
    mix = [("s%02d" % k, lay, True, k % 2 == 1) for k, lay in enumerate(["section", "steps", "steps", "case", "number", "table",
                                                                       "steps", "steps", "steps", "steps"])]
    gone = dr.lighten(mix, 0.2)
    check("the dark cap: ten slides, all dark, two may stay - the drawings go light first, then the layouts that are not dark "
          "by default, the opener and the value stay dark", sorted(gone) == [1, 2, 3, 5, 6, 7, 8, 9], gone)
    check("... under the cap nothing is lightened, and a full photograph is not counted",
          dr.lighten(mix[:4], 1.0) == [] and dr.lighten([("a", "photo-full", True, False)] * 5, 0.2) == [])

    # a tall drawing among wide tiles is fitted whole, never cropped to a strip (Gas Basic M04 s27: deepwell pump at 48 %)
    out, got, _ = dr.render(slide(layout="compare", lines=lines("Deepwell | motor outside", "Submerged | motor inside"),
                                  tiles=[dict(TILE, aspect=0.5), dict(TILE, aspect=1.2), dict(TILE, aspect=1.2)]))
    pics = re.findall(r'<div class="pic photo keep( fit)?"', out)
    check("compare: a tile whose shape is far from the slide's tile shape is fitted whole (class fit), the others are not",
          got == "compare" and pics == [" fit", "", ""], (got, pics))
    css = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "course-module-ui", "templates",
                            "deck.css"), encoding="utf-8").read()
    check("... and deck.css draws a fit tile with contain", re.search(r"\.col \.pic\.fit>img\{[^}]*object-fit:contain", css) is not None)

    print("\n%d passed, %d failed" % (len(PASS), len(FAIL)))
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
