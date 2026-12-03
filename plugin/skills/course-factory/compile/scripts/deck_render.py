"""The deck's slide layouts: the approved library, the writer's settings, and the markup.

The writer picks one approved layout per slide and its settings (the script's or the build sheet's "layout", "side",
"share", "tone"); this module fills exactly that layout. It never renders a layout the owners have not approved
(course-module-ui knowledge/layout-templates.json "layouts"; proposals wait in "candidates"). Only when the writer chose
none does `pick()` choose one from the slide's picture and words, and the compile says so. compile_module.py gathers a
slide's content into a plain dict and calls render(); deck.css draws each layout (`.L-<name>`); the approved look is
design/layout-preview/index.html.

Settings on the section: data-side (left | right), data-share (third | half | most), class "dark", data-items.
"""
import html
import io
import json
import os
import re

KNOWLEDGE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "course-module-ui", "knowledge",
                         "layout-templates.json")
_K = json.load(io.open(KNOWLEDGE, encoding="utf-8"))
SPEC = _K["layouts"]
LAYOUTS = tuple(SPEC)                                    # approved, in the library's order
CANDIDATES = tuple(_K.get("candidates") or {})           # proposed by a writer, waiting for the owners
BUDGET = {k: v["words"] for k, v in SPEC.items()}         # words of screen text a layout holds at the tablet
SIDES, SHARES, TONES = ("left", "right"), ("third", "half", "most"), ("light", "dark")
MAX_SHARE = 1 / 3.0                                      # no layout on more than about a third of a module (a note)
SLIDE_WORDS = 35                                         # words on screen a slide carries; past it a note
PIN_EDGE = 3.0                                           # a pin stays at least this many % inside the photograph's edge
SIDE_LAYOUTS = ("section", "pins", "steps", "table", "task")           # a picture column beside the words
SHARE_LAYOUTS = SIDE_LAYOUTS + ("number", "case")                      # number: the block's width; case: the photo's

WIDE = 1.3          # a photograph at least this wide takes most of a side
FULL = (1.32, 1.8)  # a photograph 4:3 to 16:9 fills the slide in photo-full: 3/4 of it shows on every screen (fit_gate)
PANORAMA = 2.0      # and this wide runs as a band
STAGE_AR = 1.6      # a drawing this wide goes across the slide

STEP_NUM = re.compile(r"^(\d{1,2})[.)]?\s+(?=\S)")
TERM = re.compile(r"^([^:]{2,60}?)(\s-\s|:\s)(?=\S)")
NUMBER = re.compile(r"(?<![\w.,])([-−]?\d+(?:[.,]\d+)?)\s?(%|°\s?C|MPa|kPa|bar|mbar|m³|m|mm|km|kg|t|kW|MW|min|h|s|ppm|LEL)?(?![\w])")


def e(x):
    return html.escape(str(x or ""), quote=False)


def a(x):
    return html.escape(str(x or ""), quote=True)


def wc(text):
    return len(re.findall(r"\S+", text or ""))


def mark(x):
    """a line's words, the short term before ": " or " - " in bold; the words themselves unchanged"""
    m = TERM.match(x)
    if m and 1 <= len(m.group(1).split()) <= 4 and not m.group(1)[:1].islower():
        return "<b>%s</b>%s%s" % (e(m.group(1)), e(m.group(2)), e(x[m.end():]))
    return e(x)


def numbered(lines):
    nums = [int(m.group(1)) for m in (STEP_NUM.match(x) for _, x in lines) if m]
    return len(nums) >= 2 and nums == list(range(1, len(nums) + 1))


def is_table(lines):
    return len(lines) >= 2 and all(" | " in x for _, x in lines)


def first_number(lines):
    """the value a number slide shows big: the first number with a unit in its first line, or a number that starts it"""
    if not lines:
        return None
    x = lines[0][1]
    for m in NUMBER.finditer(x):
        if m.group(2) or m.start() == 0:
            return m.group(1), (m.group(2) or "")
    return None


# ------------------------------------------------------------------ the writer's choice, checked
def needs(layout, c):
    """what a layout must have - "" when the slide has it, else what is missing"""
    pic = c.get("fig") or c.get("tiles")
    # (has it, what is missing) - "has it" is the slide's own value, which may itself be text (a claim, a figure's HTML)
    want = {"photo-full": (c.get("is_photo"), "a photograph"),
            "pins": (c.get("is_photo") and c.get("spots"), "a photograph and \"spots\""),
            "figure-stage": (c.get("fig"), "a drawing or 3D scene"),
            "compare": (len(c.get("tiles") or []) >= 2, "\"tiles\" (2-3 photographs)"),
            "number": (first_number(c.get("lines")), "a number with its unit in its first line"),
            "table": (is_table(c.get("lines") or []), "table lines (\"a | b\")"),
            "case": (c.get("claim") or c.get("options") or (c.get("ask") and c.get("reveal")), "a claim, choices, or ask + reveal"),
            "band": (c.get("is_photo"), "a wide photograph"), "task": (c.get("task"), "a task slide")}
    has, missing = want.get(layout, (True, ""))
    return "" if has else missing


def check(c):
    """[problems] with the writer's layout and settings; each is a must-fix (the renderer never draws an unapproved
    layout, and a setting it does not have is not quietly dropped)"""
    out = []
    lay = c.get("layout")
    if lay and lay not in LAYOUTS:
        out.append("\"layout\": %s %s - the approved layouts are %s" % (
            lay, "is a proposal still waiting for the owners' approval" if lay in CANDIDATES else "is not an approved layout",
            ", ".join(LAYOUTS)))
    elif lay:
        miss = needs(lay, c)
        if miss:
            out.append("\"layout\": %s needs %s" % (lay, miss))
    for k, ok in (("side", SIDES), ("share", SHARES), ("tone", TONES)):
        if c.get(k) and c[k] not in ok:
            out.append("\"%s\": %s - it is one of %s" % (k, c[k], ", ".join(ok)))
    return out


def pick(c):
    """the layout when the writer chose none (said as a note): from the slide's picture and words"""
    if c.get("task"):
        return "task"
    if c.get("recap"):
        return "recap"
    fig, photo, ar, words = c.get("fig"), c.get("is_photo"), c.get("aspect") or 0, c.get("words", 0)
    if c.get("claim") or c.get("options") or (c.get("ask") and c.get("reveal") and not c.get("fig_walks")):
        return "case"
    if len(c.get("tiles") or []) >= 2:
        return "compare"
    if photo and c.get("spots"):
        return "pins"
    if is_table(c.get("lines") or []):
        return "table"
    if c.get("n") == 1 and photo:
        return "section"
    if fig and words <= BUDGET["number"] and len(c.get("lines") or []) <= 2 and first_number(c.get("lines")):
        return "number"
    if photo and ar >= PANORAMA and words <= BUDGET["band"]:
        return "band"
    if photo and FULL[0] <= ar <= FULL[1] and words <= BUDGET["photo-full"]:
        return "photo-full"
    if fig and not photo and (c.get("is_3d") or ((c.get("fig_ar") or 1.4) >= STAGE_AR and words <= BUDGET["figure-stage"])):
        return "figure-stage"
    return "steps"


def settled(c, layout):
    """the settings the slide is drawn with: the writer's, else the defaults that suit the picture"""
    ar = c.get("aspect") or c.get("fig_ar") or 1.4
    side = c.get("side") if c.get("side") in SIDES else ("left" if c.get("n", 1) % 2 == 0 else "right")
    share = c.get("share") if c.get("share") in SHARES else (
        "third" if layout in ("table", "task") and ar < 1.1 else "most" if ar >= WIDE and layout not in ("table", "task") else "half")
    tone = c.get("tone") if c.get("tone") in TONES else ("dark" if layout in ("photo-full", "case") else "light")
    return side, share, tone


# ------------------------------------------------------------------ parts
def items(lines, field, tag="li", k0=0, step=True, cls=""):
    out = []
    for j, (i, x) in enumerate(lines):
        m = STEP_NUM.match(x)
        if m and int(m.group(1)) != i:                  # a number that is not this line's own step number ("0 mA means ...") is words, not a step badge
            m = None
        words = ('<span class="n">%s</span> %s' % (e(m.group(1)), mark(x[m.end():]))) if m else mark(x)
        out.append('<%s%s data-script-field="%s" data-i="%d"%s>%s</%s>' % (
            tag, ' class="%s"' % cls if cls else "", field, i, ' data-k="%d"' % (k0 + j) if step else "", words, tag))
    return out


def words_block(lines, field, step=True, steps=None, lead=True):
    """a lead line and its points, or numbered steps"""
    if not lines:
        return []
    if steps is None:
        steps = numbered(lines)
    if steps:
        return ['<ol class="steps">'] + items(lines, field, step=step) + ["</ol>"]
    if len(lines) == 1:
        return items(lines, field, "p", step=step, cls="lead")
    if lead and wc(lines[0][1]) <= 16 and len(lines) >= 3:
        return items(lines[:1], field, "p", step=step, cls="lead") + \
            ['<ul class="pts">'] + items(lines[1:], field, k0=1, step=step) + ["</ul>"]
    return ['<ul class="pts">'] + items(lines, field, step=step) + ["</ul>"]


def table_block(lines, field, step=True):
    rows = []
    for j, (i, x) in enumerate(lines):
        cells = [cv.strip() for cv in x.split(" | ")]
        tag = "th" if j == 0 else "td"
        sep = '<span class="lt-sep"> | </span>'
        inner = "".join("<%s>%s%s</%s>" % (tag, mark(cv) if tag == "td" else e(cv), sep if q < len(cells) - 1 else "", tag)
                        for q, cv in enumerate(cells))
        rows.append('<tr data-script-field="%s" data-i="%d"%s>%s</tr>' % (field, i, ' data-k="%d"' % j if step and j else "", inner))
    return ['<table class="tbl"><tbody>'] + rows + ["</tbody></table>"]


def pic(c, cls=""):
    if not c.get("fig"):
        return ""
    kind = "photo" if c.get("is_photo") else ("panel" if c.get("panel") == "dark" else "sheet")
    classes = " ".join(x for x in ("pic", kind, cls) if x)
    return '<div class="%s" data-script-ignore>%s</div>' % (classes, c["fig"])


def head(c):
    return ['<p class="slide-kind" data-script-ignore><b>%s</b> · %s</p>' % (e(c.get("label") or "Theory"), e(c.get("place") or "")),
            '<h2 data-script-field="title">%s</h2>' % e(c.get("title"))]


def section_tag(c, layout, cls, data, style=None):
    d = dict(c.get("attrs") or {})
    names = ["slide", "L-" + layout] + [x for x in cls if x]
    if c.get("own_class"):
        names.append(c["own_class"])
    d["class"] = " ".join(names)
    d["data-layout"] = layout
    d.update({"data-" + k: v for k, v in data.items() if v not in (None, "")})
    if style:
        d["style"] = style
    order = ["class"] + [k for k in d if k != "class"]
    return "<section %s>" % " ".join('%s="%s"' % (k, a(d[k])) for k in order if d[k] not in (None, ""))


def answer_block(c, k):
    rev = c.get("reveal_lines") or []
    if not rev:
        return []
    return ['<div class="answer reveal" data-k="%d">' % k] + ['<p data-script-field="reveal">%s</p>' % e(x) for x in rev] + ["</div>"]


def extra(c):
    return [x for x in (c.get("inset"), c.get("aside")) if x]


def split_lines(lines, n):
    """the lines shared out under n pictures, in order"""
    if n <= 0:
        return []
    k, r = divmod(len(lines), n)
    out, at = [], 0
    for j in range(n):
        take = k + (1 if j < r else 0)
        out.append(lines[at:at + take])
        at += take
    return out


# ------------------------------------------------------------------ the layouts
def render(c):
    """(the slide's <section>, its layout, [notes]) - c["layout"] is the writer's choice; an unapproved or unusable one is
    reported by check() and the slide is drawn in pick()'s approved layout instead, so nothing unapproved is ever shown"""
    notes = []
    lay = c.get("layout")
    if not lay or lay not in LAYOUTS or needs(lay, c):
        chosen = pick(c)
        if not lay:
            notes.append("no layout chosen - drawn as %s; write the layout in the script" % chosen)
        lay = chosen
    lines, field = c.get("lines") or [], c.get("field") or "text"
    step = not c.get("fig_walks") and not c.get("static") and len(lines) >= 2
    words = c.get("words", 0)
    side, share, tone = settled(c, lay)
    dense = words > BUDGET.get(lay, 999)
    if dense:
        notes.append("%d words on screen - the %s layout holds about %d at the tablet; set smaller (22 px floor). Move the "
                     "rest to the instructor's notes" % (words, lay, BUDGET[lay]))
    elif words > SLIDE_WORDS and lay not in ("task", "recap"):
        notes.append("%d words on screen - a slide carries about %d; the rest goes to the instructor's notes" % (words, SLIDE_WORDS))
    has_pic = bool(c.get("fig")) or (lay == "task" and (c.get("task") or {}).get("pic"))
    cls = ["side" if has_pic and lay in SIDE_LAYOUTS else "", "dark" if tone == "dark" else "", "dense" if dense else ""]
    data = {"side": side if has_pic and lay not in ("figure-stage", "compare", "band", "case") else None,
            "share": share if has_pic and lay in SHARE_LAYOUTS else None}
    style = None
    body = []

    if lay == "photo-full":
        body = [pic(c), '<div class="cap">'] + head(c) + ['<div class="words">'] + words_block(lines, field, step, lead=False) + \
            ["</div>", "</div>"]
    elif lay == "section":
        if share == "most" and c.get("fig"):
            body = [pic(c), '<div class="cap">'] + head(c) + ['<div class="words">'] + words_block(lines, field, step, lead=False) + \
                ["</div>", "</div>"]
        else:
            body = head(c) + [pic(c), '<div class="words">'] + words_block(lines, field, step, lead=False) + ["</div>"]
    elif lay == "pins":
        # the pins in percent of the photograph itself, in a box of the photo's own shape (.pinbox), so they stay on their
        # parts at every screen size; the spots are in the photo's own pixels (px_w: the width they were given in)
        spots = c.get("spots") or {}
        ar = c.get("aspect") or 1.5
        pw = float(c.get("px_w") or 1600)
        ph = pw / ar
        inside = lambda v: max(PIN_EDGE, min(100 - PIN_EDGE, v))     # a pin never sits on or past the photo's edge
        pins = "".join('<span class="pin" data-k="%d" style="left:%.2f%%;top:%.2f%%">%d</span>'
                       % (k, inside(100 * x / pw), inside(100 * y / ph), n) for n, (k, (x, y)) in enumerate(sorted(spots.items()), 1))
        fig = '<div class="pinbox" style="--ar:%.4f">%s' % (ar, c["fig"])
        pins += "</div>"
        hide = "reveal" if c.get("ask") else ""
        leg = ['<li%s data-script-field="%s" data-i="%d"%s>%s</li>' % (' class="%s"' % hide if hide else "", field, i,
               ' data-k="%d"' % (j + 1) if (j + 1) in spots or step else "", mark(x)) for j, (i, x) in enumerate(lines)]
        ask = ['<p class="lead" data-script-field="ask" data-k="0">%s</p>' % e(c["ask"])] if c.get("ask") else []
        body = ['<div class="pic photo" data-script-ignore>%s%s</div>' % (fig, pins)] + head(c) + ['<div class="words">'] + ask + \
            ['<ol class="legend">'] + leg + ["</ol>"] + answer_block(c, len(lines) + 1) + ["</div>"]
    elif lay == "figure-stage":
        legend = len(lines) >= 2 and all(wc(x) <= 12 for _, x in lines)
        style = "--n:%d" % max(1, min(len(lines), 5))
        w = (['<ol class="legend">'] + items(lines, field, step=step) + ["</ol>"]) if legend else words_block(lines, field, step, lead=False)
        body = head(c) + [pic(c, "" if c.get("is_photo") else "")] + ['<div class="words">'] + w + extra(c) + ["</div>"]
    elif lay == "steps":
        q = []
        if c.get("ask"):
            q = ['<p class="ask" data-script-field="ask" data-k="%d">%s</p>' % (len(lines), e(c["ask"]))] + answer_block(c, len(lines) + 1)
        body = head(c) + [pic(c), '<div class="words">'] + words_block(lines, field, step or bool(q)) + q + extra(c) + ["</div>"]
        if not c.get("fig"):
            notes.append("no visual - every layout carries a picture; give the slide one, or write it as a table, case or recap")
    elif lay == "compare":
        tiles = c.get("tiles") or []
        groups = split_lines(lines, len(tiles)) if lines and len(lines) >= len(tiles) else [[] for _ in tiles]
        rest = [] if lines and len(lines) >= len(tiles) else lines
        cols = []
        for t, ls in zip(tiles, groups):
            under = "".join('<p data-script-field="%s" data-i="%d">%s</p>' % (field, i, mark(x)) for i, x in ls)
            cols.append('<div class="col"><div class="pic photo" data-script-ignore>%s</div><div class="lab"><h3 data-script-ignore>%s</h3>%s</div></div>'
                        % (t["img"], e(t.get("caption") or ""), under))
        body = head(c) + ['<div class="cols" style="--n:%d">' % max(1, len(cols))] + cols + ["</div>"]
        if rest:
            body += ['<div class="words">'] + words_block(rest, field, step, lead=False) + ["</div>"]
    elif lay == "number":
        val, unit = first_number(lines)
        # the photograph is the ground; the value, very large, on a solid block over it
        if not c.get("fig"):
            cls.append("solo")
        body = [pic(c), '<div class="cap">'] + head(c) + ['<div class="words">',
                '<p class="big" data-script-ignore aria-hidden="true">%s%s</p>' % (e(val), "<small>%s</small>" % e(unit) if unit else "")] + \
            items(lines, field, "p", step=False, cls="lead") + extra(c) + ["</div>", "</div>"]
    elif lay == "table":
        q = []
        if c.get("ask"):        # a worked example on a table: the rows, then the question, then the answer
            q = ['<p class="ask" data-script-field="ask" data-k="%d">%s</p>' % (len(lines), e(c["ask"]))] + answer_block(c, len(lines) + 1)
        body = head(c) + [pic(c), '<div class="words">'] + table_block(lines, field, step or bool(q)) + q + extra(c) + ["</div>"]
    elif lay == "case":
        # a case is the headline band: the photograph as the ground, the claim or question across the band, the room's answers beside it
        if not c.get("fig"):
            cls.append("solo")
        words, room = case_words(c, lines, field)
        body = [pic(c), '<div class="band">', '<div class="words">'] + head(c) + words + ["</div>"] + room + ["</div>"]
    elif lay == "band":
        style = "--n:%d" % max(1, min(len(lines), 5))
        body = head(c) + [pic(c), '<div class="words">'] + ['<ol class="steps">'] + items(lines, field, step=step) + ["</ol>"] + ["</div>"]
    elif lay == "task":
        t = c["task"]
        meta = "".join("<span>%s</span>" % e(x) for x in t.get("meta") or [])
        body = ['<p class="slide-kind" data-script-ignore><b>%s</b> · %s</p>' % (e(c.get("label")), e(c.get("place") or ""))]
        if t.get("code_shown"):
            body.append('<p class="code" data-script-ignore>%s</p>' % e(t["code"]))
        body.append('<h2 data-script-field="title">%s</h2>' % e(c.get("title")))
        if t.get("pic"):
            body.append('<div class="pic%s" data-script-ignore>%s</div>' % (" tablet" if t.get("tablet") else " photo", t["pic"]))
        else:
            cls.append("solo")
        body.append('<div class="words">')
        if meta:
            body.append('<p class="meta" data-script-ignore>%s</p>' % meta)
        body += words_block(lines, field, False, lead=len(lines) >= 3)
        before = t.get("before") or []
        if before:
            body += ['<ol class="steps before">'] + ['<li data-script-field="before">%s</li>' % e(x) for x in before] + ["</ol>"]
        body.append("</div>")
    else:   # recap - each line under its summary question ("asks", one a line), when the writer gave them
        asks = c.get("asks") or []
        rows = items(lines, field, step=step)
        rows = [r.replace(">", '><span class="asks" data-script-field="asks">%s</span>' % e(asks[j]), 1) if j < len(asks) else r
                for j, r in enumerate(rows)]
        body = head(c) + ['<div class="words">', '<ol class="steps">'] + rows + ["</ol>", "</div>"]

    data["items"] = len(c.get("tiles") or []) if lay == "compare" else len(c.get("spots") or {}) if lay == "pins" else len(lines) or None
    style = ";".join(x for x in (style, c.get("style")) if x) or None
    out = section_tag(c, lay, cls, data, style) + "\n  " + "\n  ".join(x for x in body if x) + "\n</section>"
    return out, lay, notes


def case_words(c, lines, field):
    """-> ([the band's words], [the room's answers beside them])"""
    out = []
    if c.get("claim"):
        out.append('<p class="claim" data-script-field="claim" data-k="0">%s</p>' % e(c["claim"]))
        if c.get("ask"):
            out.append('<p class="ask" data-script-field="ask" data-k="0">%s</p>' % e(c["ask"]))
        ok = c.get("claim_is")
        room = ['<div class="vote" data-script-ignore><button type="button" data-v="t"%s>%s</button>'
                '<button type="button" data-v="f"%s>%s</button></div>'
                % (' class="ok"' if ok is True else "", e(c.get("true_word") or "True"),
                   ' class="ok"' if ok is False else "", e(c.get("false_word") or "False"))]
        if lines:
            out += ['<div class="answer reveal" data-k="1">'] + items(lines, field, "p", step=False) + ["</div>"]
        return out, room
    if c.get("options"):
        if lines:
            out += words_block(lines, field, False, lead=False)
        if c.get("ask"):
            out.append('<p class="ask" data-script-field="ask">%s</p>' % e(c["ask"]))
        room = ['<div class="opts" data-k="0">%s</div>' % "".join(
            '<button type="button" class="opt%s" data-script-field="choices" data-i="%d" data-correct="%s">%s</button>'
            % (" ok" if j == c.get("correct") else "", j, "true" if j == c.get("correct") else "false", e(o))
            for j, o in enumerate(c["options"]))]
        why = c.get("why_lines") or []
        if why:
            out += ['<div class="answer reveal" data-k="1">'] + [
                '<p data-script-field="why" data-i="%d">%s</p>' % (j, e(x)) for j, x in enumerate(why)] + ["</div>"]
        else:
            out += answer_block(c, 1)
        return out, room
    out += words_block(lines, field, True, lead=False)
    k = len(lines)
    out.append('<p class="ask" data-script-field="ask" data-k="%d">%s</p>' % (k, e(c.get("ask"))))
    out += answer_block(c, k + 1)
    return out, []


def variety(seq):
    """[notes] on a module's slides in order, [(its name, its layout)]: the same layout on two neighbouring slides, one
    layout on more than about a third of the teaching slides"""
    out = []
    seq = [(n, x) for n, x in seq if x]
    for (pn, p), (qn, q) in zip(seq, seq[1:]):
        if p == q and p != "task":
            out.append("%s and %s are both %s - neighbouring slides take different layouts" % (pn, qn, p))
    teach = [x for _, x in seq if x not in ("task", "recap", "section")]
    for lay in sorted(set(teach)):
        n = teach.count(lay)
        if len(teach) >= 6 and n > MAX_SHARE * len(teach):
            out.append("%s on %d of %d teaching slides - more than about a third" % (lay, n, len(teach)))
    return out
