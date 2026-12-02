"""The deck's slide layouts: which one a slide gets, and its markup.

compile_module.py gathers a slide's content (its words, its picture, the photo's real pixel shape, its question) into a
plain dict and calls render(). It reads only the layouts list (course-module-ui knowledge/layout-templates.json
"layouts") and reports no problems; it only lays out. deck.css styles each
layout (`.L-<name>`). A slide is a visual plus a few words; the instructor's talk is in data-cue.

The layouts, each clearly different on the screen:

  photo-full    the photograph is the slide; title and a line on a solid block in its corner
  photo-side    a photograph bleeds top to bottom on one side; its column width follows its real shape
  photo-band    a panoramic photograph runs edge to edge; the words under it
  pins          numbered points on a photograph, their names beside it
  figure-stage  one drawing or 3D scene across the slide, a caption row under it
  figure-side   a drawing beside its steps
  compare       two or three pictures side by side, a name and a line under each
  number        one value to remember, very large, its picture beside it
  table         a table, its picture beside it
  case          a claim or question to the room beside its picture; the answer on the last Next
  section       opens the module, its photograph on half the slide
  task          a task: its code, what to do, how long, the photograph of the place or the tablet
  recap         what to take away, numbered
  text          words that stand alone (no visual - a note on the scorecard)
"""
import html
import io
import json
import os
import re

KNOWLEDGE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "course-module-ui", "knowledge",
                         "layout-templates.json")
_SPEC = json.load(io.open(KNOWLEDGE, encoding="utf-8"))["layouts"]
LAYOUTS = tuple(_SPEC)

# about how many words of screen text each layout holds at the tablet (1280 x 800, 22 px); past it the slide is set
# dense (smaller type, never under 22 px) and a note says so
BUDGET = {k: v["words"] for k, v in _SPEC.items()}

WIDE = 1.3          # a photograph at least this wide (w / h) fills the slide in photo-full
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
    """the value a number slide shows big: the first number with a unit in its first line, or a bare number that starts it"""
    if not lines:
        return None
    x = lines[0][1]
    for m in NUMBER.finditer(x):
        if m.group(2) or m.start() == 0:
            return m.group(1), (m.group(2) or "")
    return None


# ------------------------------------------------------------------ choosing
def choose(c):
    """the layout for a slide's content dict, and why when the choice is worth a note"""
    want = c.get("layout")
    if want in LAYOUTS and fits(want, c):
        return want
    if c.get("task"):
        return "task"
    if c.get("recap"):
        return "recap"
    fig, photo, ar = c.get("fig"), c.get("is_photo"), c.get("aspect") or 0
    words = c.get("words", 0)
    if c.get("claim") or c.get("options") or (c.get("ask") and c.get("reveal") and not c.get("fig_walks")):
        return "case"
    if c.get("tiles") or c.get("fig_b"):
        return "compare"
    if photo and c.get("spots"):
        return "pins"
    if is_table(c.get("lines") or []):
        return "table"
    if not fig:
        return "text"
    if c.get("n") == 1 and photo and words <= BUDGET["section"]:
        return "section"
    if (c.get("number") or (words <= BUDGET["number"] and len(c.get("lines") or []) <= 2)) and first_number(c.get("lines")):
        return "number"
    if photo:
        if ar >= PANORAMA and words <= BUDGET["photo-band"]:
            return "photo-band"
        if ar >= WIDE and words <= BUDGET["photo-full"]:
            return "photo-full"
        return "photo-side"
    if c.get("is_3d") or ((c.get("fig_ar") or 1.4) >= STAGE_AR and words <= BUDGET["figure-stage"]):
        return "figure-stage" if words <= BUDGET["figure-stage"] * 1.5 else "figure-side"
    return "figure-side"


def fits(layout, c):
    """a layout asked for by name is used only when the slide has what it needs"""
    need = {"photo-full": c.get("is_photo"), "photo-side": c.get("is_photo"), "photo-band": c.get("is_photo"),
            "pins": c.get("is_photo") and c.get("spots"), "figure-stage": c.get("fig"), "figure-side": c.get("fig"),
            "compare": c.get("tiles") or c.get("fig_b"), "number": first_number(c.get("lines")),
            "table": is_table(c.get("lines") or []), "task": c.get("task"), "recap": c.get("recap")}
    return bool(need.get(layout, True))


# ------------------------------------------------------------------ parts
def items(lines, field, tag="li", k0=0, step=True, cls=""):
    out = []
    for j, (i, x) in enumerate(lines):
        m = STEP_NUM.match(x)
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
        cells = [c.strip() for c in x.split(" | ")]
        tag = "th" if j == 0 else "td"
        sep = '<span class="lt-sep"> | </span>'
        inner = "".join("<%s>%s%s</%s>" % (tag, mark(cv) if tag == "td" else e(cv), sep if q < len(cells) - 1 else "", tag)
                        for q, cv in enumerate(cells))
        rows.append('<tr data-script-field="%s" data-i="%d"%s>%s</tr>' % (field, i, ' data-k="%d"' % j if step and j else "", inner))
    return ['<table class="tbl"><tbody>'] + rows + ["</tbody></table>"]


def pic(c, cls="", style=""):
    if not c.get("fig"):
        return ""
    kind = "photo" if c.get("is_photo") else ("panel" if c.get("panel") == "dark" else "sheet" if c.get("panel") == "light" else "")
    classes = " ".join(x for x in ("pic", kind, cls) if x)
    return '<div class="%s"%s data-script-ignore>%s</div>' % (classes, ' style="%s"' % style if style else "", c["fig"])


def head(c):
    return ['<p class="slide-kind" data-script-ignore><b>%s</b> · %s</p>' % (e(c.get("label") or "Theory"), e(c.get("place") or "")),
            '<h2 data-script-field="title">%s</h2>' % e(c.get("title"))]


def section_tag(c, layout, extra_cls=(), style=None):
    d = dict(c.get("attrs") or {})
    cls = ["slide", "L-" + layout] + [x for x in extra_cls if x]
    if c.get("own_class"):
        cls.append(c["own_class"])
    d["class"] = " ".join(cls)
    d["data-layout"] = layout
    if style:
        d["style"] = style
    order = ["class"] + [k for k in d if k != "class"]
    return "<section %s>" % " ".join('%s="%s"' % (k, a(d[k])) for k in order if d[k] not in (None, ""))


def answer_block(c, k):
    rev = c.get("reveal_lines") or []
    if not rev:
        return []
    return ['<div class="answer reveal" data-k="%d">' % k] + \
        ['<p data-script-field="reveal">%s</p>' % e(x) for x in rev] + ["</div>"]


# ------------------------------------------------------------------ the layouts
def render(c):
    """(the slide's <section>, its layout, a note or "")"""
    layout = choose(c)
    lines, field = c.get("lines") or [], c.get("field") or "text"
    step = not c.get("fig_walks") and not c.get("static") and len(lines) >= 2
    words = c.get("words", 0)
    dense = words > BUDGET.get(layout, 999)
    note = ""
    if dense:
        note = "%d words on screen - the %s layout holds about %d at the tablet; set smaller (22 px floor). Move the rest " \
               "to the instructor's notes" % (words, layout, BUDGET[layout])
    if layout == "text" and c.get("kind") == "slide":
        note = (note + "; " if note else "") + "no visual - the words stand alone"
    flip = c.get("flip")
    ar = c.get("aspect") or 0
    cls = ["dense" if dense else ""]
    style = None
    body = []

    if layout == "photo-full":
        cls.append("dark")
        body = [pic(c), '<div class="cap">'] + head(c) + ['<div class="words">'] + words_block(lines, field, step, lead=False) + \
            ["</div>", "</div>"]
    elif layout == "section" and c.get("is_photo") and ar >= WIDE:
        # a wide photograph is the whole ground; the module's title on a Navy block over it
        cls += ["dark", "wide"]
        body = [pic(c), '<div class="cap">'] + head(c) + ['<div class="words">'] + words_block(lines, field, step, lead=False) + \
            ["</div>", "</div>"]
    elif layout in ("photo-side", "section"):
        if layout == "section" and c.get("fig"):
            cls.append("dark")
        if layout == "photo-side" and flip:
            cls.append("flip")
        if not c.get("fig"):
            cls.append("solo")
        style = "--ar:%.3f" % (ar or 1)
        body = head(c) + [pic(c)] + ['<div class="words">'] + words_block(lines, field, step) + extra(c) + ["</div>"]
    elif layout == "photo-band":
        style = "--bh:clamp(30vh,%.1fvw,55vh);--cols:%d" % (100.0 / max(ar, 1), 2 if len(lines) >= 3 else 1)
        body = head(c) + [pic(c)] + ['<div class="words">'] + words_block(lines, field, step, lead=False) + extra(c) + ["</div>"]
    elif layout == "pins":
        style = "--ar:%.3f" % (ar or 1.5)
        spots = c.get("spots") or {}
        pins = "".join('<span class="pin" data-k="%d" data-x="%g" data-y="%g">%d</span>' % (k, x, y, n)
                       for n, (k, (x, y)) in enumerate(sorted(spots.items()), 1))
        fig = c["fig"].replace("<img ", '<img data-px-w="%d" ' % c["px_w"], 1) if c.get("px_w") else c["fig"]
        # the names wait for their pin when the room is asked to name the parts first
        hide = " reveal" if c.get("ask") else ""
        leg = []
        for j, (i, x) in enumerate(lines):
            leg.append('<li class="%s" data-script-field="%s" data-i="%d"%s>%s</li>' % (
                hide.strip(), field, i, ' data-k="%d"' % (j + 1) if (j + 1) in spots or step else "", mark(x)))
        ask = ['<p class="lead" data-script-field="ask" data-k="0">%s</p>' % e(c["ask"])] if c.get("ask") else []
        body = head(c) + ['<div class="pic photo" data-script-ignore>%s%s</div>' % (fig, pins), '<div class="words">'] + ask + \
            ['<ol class="legend">'] + leg + ["</ol>"] + answer_block(c, len(lines) + 1) + ["</div>"]
        # pins sit on line numbers (1-based); the stops count from 0 (the question, or the first line)
        body = [x.replace('class="" ', "") for x in body]
    elif layout == "figure-stage":
        legend = len(lines) >= 3 and all(wc(x) <= 12 for _, x in lines)
        w = (['<ol class="legend">'] + items(lines, field, step=step) + ["</ol>"]) if legend else \
            [x for x in words_block(lines, field, step, lead=False)]
        body = head(c) + [pic(c)] + ['<div class="words">'] + w + extra(c) + ["</div>"]
    elif layout == "figure-side":
        if flip:
            cls.append("flip")
        q = []
        if c.get("ask"):
            q = ['<p class="ask" data-script-field="ask" data-k="%d">%s</p>' % (len(lines), e(c["ask"]))] + \
                answer_block(c, len(lines) + 1)
        body = head(c) + [pic(c)] + ['<div class="words">'] + words_block(lines, field, step or bool(q)) + q + extra(c) + ["</div>"]
    elif layout == "compare":
        tiles = c.get("tiles") or []
        cols = []
        groups = split_lines(lines, len(tiles)) if c.get("tiles_lines") else [[] for _ in tiles]
        for t, ls in zip(tiles, groups):
            cols.append('<div class="col"><div class="pic photo" data-script-ignore>%s</div><h3 data-script-ignore>%s</h3>%s</div>'
                        % (t["img"], e(t.get("caption") or ""), "".join(['<ul class="pts">'] + items(ls, field, step=False) + ["</ul>"]) if ls else ""))
        rest = [] if c.get("tiles_lines") else lines
        body = head(c) + ['<div class="cols" style="--n:%d">' % max(1, len(cols))] + cols + ["</div>"]
        if rest:
            body += ['<div class="foot words">'] + words_block(rest, field, step, lead=False) + ["</div>"]
    elif layout == "number":
        val, unit = first_number(lines)
        if not c.get("fig"):
            cls.append("solo")
        body = head(c) + [pic(c), '<div class="words">',
                          '<p class="big" data-script-ignore aria-hidden="true">%s%s</p>' % (e(val), "<small>%s</small>" % e(unit) if unit else "")] + \
            words_block(lines, field, step, lead=False) + extra(c) + ["</div>"]
    elif layout == "table":
        if c.get("fig"):
            cls.append("with-pic")
            if ar >= 1.25:
                cls.append("wide-pic")
            style = "--ar:%.3f" % (ar or 1)
        body = head(c) + [pic(c), '<div class="words">'] + table_block(lines, field, step) + extra(c) + ["</div>"]
    elif layout == "case":
        if not c.get("fig"):
            cls.append("solo")
        body = head(c) + [pic(c), '<div class="words">'] + case_words(c, lines, field) + ["</div>"]
    elif layout == "task":
        t = c["task"]
        if not t.get("pic"):
            cls.append("solo")
        meta = "".join("<span>%s</span>" % e(x) for x in t.get("meta") or [])
        before = t.get("before") or []
        body = ['<p class="slide-kind" data-script-ignore><b>%s</b> · %s</p>' % (e(c.get("label")), e(c.get("place") or ""))]
        if t.get("code_shown"):
            body.append('<p class="code" data-script-ignore>%s</p>' % e(t["code"]))
        body.append('<h2 data-script-field="title">%s</h2>' % e(c.get("title")))
        if t.get("pic"):
            body.append('<div class="pic%s" data-script-ignore>%s</div>' % (" tablet" if t.get("tablet") else " photo", t["pic"]))
        body.append('<div class="words">')
        if meta:
            body.append('<p class="meta" data-script-ignore>%s</p>' % meta)
        body += words_block(lines, field, False, lead=len(lines) >= 3)
        if before:
            body += ['<ol class="before">'] + ['<li data-script-field="before">%s</li>' % e(x) for x in before] + ["</ol>"]
        body.append("</div>")
    elif layout == "recap":
        style = "--cols:%d" % (2 if len(lines) >= 4 else 1)
        body = head(c) + ['<div class="words">', '<ol class="steps">'] + items(lines, field, step=step) + ["</ol>", "</div>"]
    else:   # text
        style = "--cols:%d" % (2 if len(lines) >= 6 and words <= 90 else 1)
        body = head(c) + ['<div class="words">'] + words_block(lines, field, step) + extra(c) + ["</div>"]

    style = ";".join(x for x in (style, c.get("style")) if x) or None
    out = section_tag(c, layout, cls, style) + "\n  " + "\n  ".join(x for x in body if x) + "\n</section>"
    return out, layout, note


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


def case_words(c, lines, field):
    out = []
    k = 0
    if c.get("claim"):
        out.append('<p class="claim" data-script-field="claim" data-k="0">%s</p>' % e(c["claim"]))
        if c.get("ask"):
            out.append('<p class="ask" data-script-field="ask" data-k="0">%s</p>' % e(c["ask"]))
        ok = c.get("claim_is")
        out.append('<div class="vote" data-script-ignore><button type="button" data-v="t"%s>%s</button>'
                   '<button type="button" data-v="f"%s>%s</button></div>'
                   % (' class="ok"' if ok is True else "", e(c.get("true_word") or "True"),
                      ' class="ok"' if ok is False else "", e(c.get("false_word") or "False")))
        k = 1
        if lines:
            out += ['<div class="answer reveal" data-k="%d">' % k] + items(lines, field, "p", step=False) + ["</div>"]
        return out
    if c.get("options"):
        if lines:
            out += words_block(lines, field, False, lead=False)
        if c.get("ask"):
            out.append('<p class="ask" data-script-field="ask">%s</p>' % e(c["ask"]))
        out.append('<div class="opts" data-k="0" data-script-ignore>%s</div>' % "".join(
            '<button type="button" class="opt%s">%s</button>' % (" ok" if j == c.get("correct") else "", e(o))
            for j, o in enumerate(c["options"])))
        out += answer_block(c, 1)
        return out
    out += words_block(lines, field, True, lead=False)
    k = len(lines)
    out.append('<p class="ask" data-script-field="ask" data-k="%d">%s</p>' % (k, e(c.get("ask"))))
    out += answer_block(c, k + 1)
    return out
