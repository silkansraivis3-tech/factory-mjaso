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
MAX_STOPS = 5                                            # Nexts a slide needs at most
FIG_STOPS = 6                                           # lines a drawing's steps may walk one stop each, beside the ask and its answer
PIN_EDGE = 3.0                                          # a pin stays at least this many % inside the photograph's edge
PIN_SPAN = 0.05                                          # the room kept round the outer pins when the photo is cropped
SIDE_LAYOUTS = ("section", "pins", "steps", "table", "task", "number", "case")    # a picture column beside the words
SHARE_LAYOUTS = SIDE_LAYOUTS
# a photograph beside the words (.keep) fills its column's full height, cropped by cover round its focus point; the
# column is one of three fixed widths (SHARE_VW, deck.css data-share), so one source photo needs no crop by hand and the
# words column keeps its width from slide to slide. FOCUS_SHOWN is the least of itself such a photo shows (fit_gate.py):
# a narrower crop needs a wider share or a photo of another shape
FOCUS_SHOWN = 0.4
SHARE_VW = {"third": 34, "half": 44, "most": 58}    # the picture column's width, vw: three fixed widths, the photo is cropped to
FIT_BOUNDS_43 = {"third": (26, 44), "half": (34, 56), "most": (44, 66)}   # ... except on a 4:3 tablet, where the words come first: there
FIT_LEAN = 0.42                                      # the column is only as wide as this share of the photo needs, within its share's bounds
WORDS_FIRST = ("table", "task", "case", "number")    # layouts whose words need the room: the picture never takes most
TIGHT_SCREEN = (1280, 800)                           # the screen of the fixed widths a column crops a photo most on; the photo bleeds PAD_X past it
PAD_X = 54
DARK_LAYOUTS = ("photo-full", "section", "number", "case")    # the layouts drawn on the Navy ground unless the writer says light

WIDE = 1.3          # a photograph at least this wide takes most of a side
FULL = (1.32, 1.8)  # a photograph 4:3 to 16:9 fills the slide in photo-full: 3/4 of it shows on every screen (fit_gate)
PANORAMA = 2.4      # and this wide runs as a band: the band box is about 3.1:1 at 16:9, and fit_gate wants ~3/4 of the photo shown
STAGE_AR = 1.6      # a drawing this wide goes across the slide

STEP_NUM = re.compile(r"^(\d{1,2})[.)]?\s+(?=\S)")
TERM = re.compile(r"^([^:]{2,60}?)(\s-\s|:\s)(?=\S)")
UNITS = (r"°\s?C|°\s?F|%|MΩ|kΩ|Ω|kV|mV|V|kA|mA|A|kHz|Hz|kVA|VA|kW|MW|W|MPa|kPa|Pa|mbar|bar|mm²|mm2|cm²|cm2|m²|m2|m³|m3|"
         r"mm|cm|km|ms|min|m|kg|kN|Nm|N|t|rpm|h|s|ppm|LEL|dB|lx")
# a range or a set of numbers is one value: "20-80 %", "4–20 mA", "18/16/13"
NUMBER = re.compile(r"(?<![\w.,])([-−]?\d+(?:[.,]\d+)?(?:[-–/]\d+(?:[.,]\d+)?)*)\s?(" + UNITS + r")?(?![\w²³/–])")
# a number and its unit never part at a line's end: "35 °C", "1 257 mm2", "4-20 mA"
UNIT_TIE = re.compile(r"(?<![\w.,])(\d{1,3}(?: \d{3})+|\d+(?:[.,]\d+)?) (" + UNITS + r")(?![\w²³])")
SQUARED = re.compile(r"(?<![A-Za-z])(mm|cm|dm|km|m)([23])(?![\w])")


def units(x):
    """escaped words with each number held to its unit and mm2 / m3 written mm² / m³ - in markup only, so the words
    (textContent) stay exactly the approved ones"""
    x = UNIT_TIE.sub(lambda m: '<span class="nb">%s %s</span>' % (m.group(1), m.group(2)), x)
    return SQUARED.sub(r"\1<sup>\2</sup>", x)


def e(x):
    return units(html.escape(str(x or ""), quote=False))


def a(x):
    return html.escape(str(x or ""), quote=True)


def wc(text):
    return len(re.findall(r"\S+", text or ""))


def said_already(line, said):
    """a short line whose words (nearly all) are already in the slide's words beside it"""
    w = lambda x: re.findall(r"[\w°%]+", (x or "").lower())
    have, own = set(w(said)), w(line)
    return bool(own) and sum(x in have for x in own) >= 0.8 * len(own)


def mark(x):
    """a line's words, the short term before ": " or " - " in bold; the words themselves unchanged. A "label | value"
    line outside a table shows its label in bold and the bar as a dash (deck.css .lt-sep) - never a bare "|" """
    if " | " in x:
        parts = [p.strip() for p in x.split(" | ")]
        return "<b>%s</b>" % e(parts[0]) + "".join(
            '<span class="lt-sep"> | </span><span class="lt-v">%s</span>' % e(p) for p in parts[1:])
    m = TERM.match(x)
    if m and 1 <= len(m.group(1).split()) <= 4 and not m.group(1)[:1].islower():
        return "<b>%s</b>%s%s" % (e(m.group(1)), e(m.group(2)), e(x[m.end():]))
    return e(x)


def numbered(lines):
    nums = [int(m.group(1)) for m in (STEP_NUM.match(x) for _, x in lines) if m]
    return len(nums) >= 2 and nums == list(range(1, len(nums) + 1))


def is_table(lines):
    return len(lines) >= 2 and all(" | " in x for _, x in lines)


def number_match(x):
    """the match of the value a number slide shows big in a line: its first number with a unit, or a number that starts it"""
    for m in NUMBER.finditer(x or ""):
        if m.group(2) or m.start() == 0:
            return m
    return None


def first_number(lines):
    """the value a number slide shows big: the first number with a unit in its first line, or a number that starts it"""
    m = number_match(lines[0][1]) if lines else None
    return (m.group(1), m.group(2) or "") if m else None


SAID = re.compile(r"\s*(?:[:,;]\s*|[-–—]\s+)?")


def number_lines(lines, field):
    """the number slide's value, very large, and its meaning: the value is shown once. A first line that is only the value
    ("1 MΩ") is the big value itself (its own words, marked as its field); a line the value starts ("1 MΩ at 500 V DC")
    shows only the rest under it - the value's words stay in the page, unseen (.said), so the approved line is unchanged"""
    (i1, x1), rest = lines[0], lines[1:]
    m = number_match(x1)
    val, unit = m.group(1), m.group(2) or ""
    # a long value (a range, a set) is drawn smaller so its characters fit the words' column on one line (deck.css --nc)
    big = '<p class="big"%s>%s%s</p>' if len(val) <= 4 else '<p class="big" style="--nc:%d"%%s>%%s%%s</p>' % len(val)
    small = lambda u: "<small>%s</small>" % e(u) if u else ""
    if m.start() == 0 and not x1[m.end():].strip():
        out = [big % (' data-script-field="%s" data-i="%d"' % (field, i1), e(val), small(x1[len(val):m.end()]))]
    else:
        out = [big % (" data-script-ignore aria-hidden=\"true\"", e(val), small(unit))]
        if m.start() == 0:
            k = SAID.match(x1, m.end()).end()
            out.append('<p class="lead" data-script-field="%s" data-i="%d"><span class="said">%s</span>%s</p>'
                       % (field, i1, e(x1[:k]), mark(x1[k:])))
        else:
            out.append('<p class="lead" data-script-field="%s" data-i="%d">%s</p>' % (field, i1, mark(x1)))
    return out + ['<p class="lead" data-script-field="%s" data-i="%d">%s</p>' % (field, i, mark(x)) for i, x in rest]


def pin_label(x, n):
    """a pins legend line: a line that already starts with its pin's number keeps it in the page, unseen (.legend .n) -
    the list numbers it once"""
    m = STEP_NUM.match(x)
    if m and int(m.group(1)) == n:
        return '<span class="n">%s</span> %s' % (e(m.group(1)), mark(x[m.end():]))
    return mark(x)


def pin_places(spots, ar, px_w):
    """[(x %, y %)] of each pin on the photograph, in the spots' order: the build sheet's spots are in the photo's own
    pixels (px_w: the width they were given in, the photo as shown - its camera turn applied); a pin never sits on or
    past the photo's edge (PIN_EDGE). pin_proof.py draws the pins with this same function"""
    pw = float(px_w or 1600)
    ph = pw / ar
    inside = lambda v: max(PIN_EDGE, min(100 - PIN_EDGE, v))
    return [(inside(100 * x / pw), inside(100 * y / ph)) for _, (x, y) in sorted(spots.items())]


def pin_crop(at):
    """(sx, sy, fx, fy): the photograph covers its column as far as every pin stays in view - sx / sy the share of the
    photo the pins span (a pin's width either side), fx / fy where the crop is placed (as object-position) so that span
    is on the screen (deck.css .pinbox)"""
    def span(v):
        lo, hi = (max(0.0, min(v) / 100 - PIN_SPAN), min(1.0, max(v) / 100 + PIN_SPAN)) if v else (0.0, 1.0)
        return hi - lo, (lo / (1 - (hi - lo)) if hi - lo < 1 else .5)
    (sx, fx), (sy, fy) = span([x for x, _ in at]), span([y for _, y in at])
    return sx, sy, fx, fy


GROW_LAYOUTS = ("steps", "table", "case", "pins", "section")      # a task slide's body is one size
GROW = ((16, 1.5), (22, 1.3), (28, 1.15))      # (words on screen at most, how much larger the type is set): 1.5 at most (it was
                                    # 1.7) - a short column is still filled by type first (gate: the words column 55 % full)


def grow(words):
    """how much larger a short words column is set (GROW); the rest of the column is filled by the picture, never by gaps
    between its blocks"""
    for most, g in GROW:
        if 0 < words <= most:
            return g
    return None


CLAUSE = re.compile(r"\s*(?:[,;:.]\s|\s[-–—]\s|\s(?:with|on|before|after|at|in|for|by|from|to|until|when|while|so)\s)")
BREAK = re.compile(r"\s*(?:[,;:.]\s|\s[-–—]\s|\.$)")
DANGLING = {"and", "or", "but", "the", "a", "an", "its", "their", "his", "her", "of", "with", "to", "in", "on", "at",
            "for", "from", "by", "as", "into", "each", "every", "any", "this", "that", "these", "those", "is", "are"}


def short_item(x, most=6):
    """a critical item named, not explained: its words up to the first clause break, at most `most` words"""
    m = CLAUSE.search(x)
    head = x[:m.start()] if m and len(x[:m.start()].split()) >= 2 else x
    return " ".join(head.split()[:most]).rstrip(",;:.")


def first_clause(x, most=8):
    """a field's first clause, at most `most` words - a line, never a paragraph"""
    m = BREAK.search(x)
    head = (x[:m.start()] if m and m.start() > 0 else x).split()
    cut = head[:most]
    if len(head) > most:        # cut short: never end on "and", "the", "its" ("... five headings and")
        while len(cut) > 1 and cut[-1].lower() in DANGLING:
            cut.pop()
    return " ".join(cut).rstrip(",;:.")


def first_sentence(x):
    m = re.search(r"(?<=[.!?])\s+(?=[A-Z0-9])", x or "")
    return (x[:m.start()] if m else x or "").strip()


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


def figure_alone(c):
    """the slide shows its drawing alone, large: the drawing already says every line in full (c["fig_says"], from
    figure_said.py) and the slide is a drawing over or beside its lines - never a case, a comparison, a table the writer
    chose, a recap or a photograph. Its lines are then the instructor's, in the notes, word for word"""
    return bool(c.get("fig_says") and c.get("fig") and c.get("lines") and not c.get("is_photo")
                and c.get("layout") in (None, "", "figure-stage", "steps")
                and not (c.get("claim") or c.get("options") or c.get("recap") or c.get("tiles") or c.get("task")))


def settled(c, layout):
    """the settings the slide is drawn with: the writer's, else the defaults that suit the picture"""
    ar = c.get("aspect") or c.get("fig_ar") or 1.4
    side = c.get("side") if c.get("side") in SIDES else ("left" if c.get("n", 1) % 2 == 0 else "right")
    share = c.get("share") if c.get("share") in SHARES else (
        "third" if layout == "task" or (layout in WORDS_FIRST and ar < 1.1) else
        "most" if ar >= WIDE and layout not in WORDS_FIRST else "half")
    return side, share, tone_of(c, layout)


def photo_share(share, ar):
    """the share a photograph of shape ar (width / height) beside the words is given: the one asked for, or - when its
    fixed column would crop the photo past FOCUS_SHOWN on the tightest screen (TIGHT_SCREEN) - the next one up. One of
    the three fixed widths either way: the photo's shape never sets a width"""
    w, h = TIGHT_SCREEN
    for s in SHARES[SHARES.index(share):]:
        ratio = (SHARE_VW[s] * w / 100.0 + PAD_X) / h
        if min(ratio, ar) / max(ratio, ar) >= FOCUS_SHOWN + 0.005:
            return s
    return SHARES[-1]


def tone_of(c, layout):
    """the ground a slide is drawn on: the writer's, else the layout's own - a full photograph, an opener, a value and a
    question are dark, unless the slide carries a drawing (a white sheet never sits on the Navy ground); the rest light"""
    if c.get("tone") in TONES:
        return c["tone"]
    drawing = bool(c.get("fig")) and not c.get("is_photo")
    return "dark" if layout in DARK_LAYOUTS and not drawing else "light"


# ------------------------------------------------------------------ parts
def items(lines, field, tag="li", k0=0, step=False, cls="", off=0):
    out = []
    for j, (i, x) in enumerate(lines):
        m = STEP_NUM.match(x)
        if m and int(m.group(1)) != i - off:            # a number that is not this line's own step number ("0 mA means ...") is words, not a step badge
            m = None
        words = ('<span class="n">%s</span> %s' % (e(m.group(1)), mark(x[m.end():]))) if m else mark(x)
        out.append('<%s%s data-script-field="%s" data-i="%d"%s>%s</%s>' % (
            tag, ' class="%s"' % cls if cls else "", field, i, ' data-k="%d"' % (k0 + j) if step else "", words, tag))
    return out


def figure_line_steps(fig):
    """how many steps of the slide's drawing name a slide line (and are not the answer's): the steps that light a line as
    the drawing changes"""
    n = 0
    for m in re.finditer(r'<script type="application/json"[^>]*>(.*?)</script>', fig or "", re.S):
        try:
            steps = json.loads(m.group(1).replace("<\\/", "</")).get("steps") or []
        except (ValueError, AttributeError):
            continue
        n += sum(1 for s in steps if isinstance(s, dict) and s.get("line") is not None and not s.get("reveal"))
    return n


def words_block(lines, field, step=False, steps=None, lead=True):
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


def has_header(lines, flag=None):
    """whether a table's first line is a header row: the writer's "header" (true / false) when given, else only a first
    line that reads as one - short cells with no number, no longer than the cells under them. A first data row is never
    drawn as a header"""
    if flag is not None:
        return bool(flag)
    if len(lines) < 3:
        return False
    first, rest = [c.strip() for c in lines[0][1].split(" | ")], [c.strip() for _, x in lines[1:] for c in x.split(" | ")]
    if any(re.search(r"\d", c) for c in first) or any(len(c.split()) > 3 for c in first):
        return False
    return sum(map(wc, first)) / float(len(first)) <= sum(map(wc, rest)) / float(len(rest))


def table_block(lines, field, step=False, header=None):
    rows = []
    head_row = has_header(lines, header)
    for j, (i, x) in enumerate(lines):
        cells = [cv.strip() for cv in x.split(" | ")]
        tag = "th" if j == 0 and head_row else "td"
        sep = '<span class="lt-sep"> | </span>'
        inner = "".join("<%s>%s%s</%s>" % (tag, mark(cv) if tag == "td" else e(cv), sep if q < len(cells) - 1 else "", tag)
                        for q, cv in enumerate(cells))
        rows.append('<tr data-script-field="%s" data-i="%d"%s>%s</tr>' % (field, i, ' data-k="%d"' % j if step and j else "", inner))
    return ['<table class="tbl"><tbody>'] + rows + ["</tbody></table>"]


def standin(text):
    """the line under a photograph that stands in for one still to take at the school"""
    return '<p class="standin" data-script-ignore><b>Stand-in.</b> Photo to take: %s</p>' % e(text) if text else ""


def pic(c, cls="", keep=False):
    """the slide's picture; keep: a photograph beside the words, filling its column round its focus point"""
    if not c.get("fig"):
        return ""
    kind = "photo" if c.get("is_photo") else ("panel" if c.get("panel") == "dark" else "sheet")
    keep = keep and kind == "photo"
    whole = c.get("fit") == "contain" and kind == "photo"       # the build sheet's "fit": "contain" - shown whole, centred, never cropped
    classes = " ".join(x for x in ("pic", kind, "keep" if keep and not whole else "", "contain" if whole else "", cls) if x)
    return '<div class="%s" data-script-ignore>%s%s</div>' % (classes, c["fig"], standin(c.get("standin")) if kind == "photo" else "")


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


SENTENCE = re.compile(r"(?<=[.!?;])\s+(?=[A-Z0-9\"'(])")


def short_lines(x):
    """an answer line as short lines: one a sentence, a "label: text" sentence with its label apart. Markup only: the
    words and the spaces between them (textContent) are the approved line exactly"""
    out = []
    for part in SENTENCE.split(x.strip()):
        m = TERM.match(part)
        if m and 1 <= len(m.group(1).split()) <= 4 and not m.group(1)[:1].islower():
            out.append('<span class="rv"><b class="rl">%s</b><span class="sep">%s</span><span class="rt">%s</span></span>'
                       % (e(m.group(1)), e(m.group(2)), e(part[m.end():])))
        else:
            out.append('<span class="rv"><span class="rt">%s</span></span>' % e(part))
    return " ".join(out)


def answer_lines(lines, field, i0=0, split=True):
    """each approved line of an answer, marked as its field, shown as short lines (split: False - one line each, as a
    choice's reason, lettered by the deck as its choice). Only a slide's own text lines carry data-i: an answer line
    numbered too is lit by the figure step that lights the slide line of that number, and counted as a slide line"""
    num = lambda j: ' data-i="%d"' % j if field == "text" else ""
    return ['<p class="rvs" data-script-field="%s"%s>%s</p>' % (
        field, num(j), short_lines(x) if split else '<span class="rv"><span class="rt">%s</span></span>' % e(x))
            for j, x in enumerate(lines, i0)]


def asked(c, k):
    """the slide's question at stop k and its answer at the next - or nothing when it asks none"""
    if not c.get("ask"):
        return []
    return ['<p class="ask" data-script-field="ask" data-k="%d">%s</p>' % (k, e(c["ask"]))] + answer_block(c, k + 1)


def over_answer(c, k):
    """([the question at stop k, and its answer when there is no photograph], [the answer laid over the photograph]) -
    beside a photograph the answer lies over its top on the last Next, so the words column never holds the answer too"""
    if not c.get("ask"):
        return [], []
    q = ['<p class="ask" data-script-field="ask" data-k="%d">%s</p>' % (k, e(c["ask"]))]
    ans = answer_block(c, k + 1)
    if c.get("is_photo") and c.get("fig") and ans:      # a drawing keeps its answer beside it: its own steps may show there
        return q, [ans[0].replace('class="answer', 'class="answer over', 1)] + ans[1:]
    return q + ans, []


def answer_block(c, k):
    rev = c.get("reveal_lines") or []
    if not rev:
        return []
    return ['<div class="answer reveal" data-k="%d">' % k] + answer_lines(rev, "reveal") + ["</div>"]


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
    alone = figure_alone(c)
    if alone:
        notes.append("its drawing says every line - the drawing is shown alone and the lines are in the instructor's notes")
        lay, c = "figure-stage", dict(c, lines=[], words=wc(c.get("ask") or ""))
    if not lay or lay not in LAYOUTS or needs(lay, c):
        chosen = pick(c)
        if not lay:
            notes.append("no layout chosen - drawn as %s; write the layout in the script" % chosen)
        lay = chosen
    lines, field = c.get("lines") or [], c.get("field") or "text"
    # a slide opens whole: its lines show at once, one stop. A line is its own stop only where it teaches in order - the
    # writer's "build" (a sequence that builds up), or a drawing that lights a line at each of its steps beside a question
    step = not c.get("static") and 2 <= len(lines) and (
        bool(c.get("build")) or
        bool(c.get("ask") and c.get("fig_walks") and len(lines) <= FIG_STOPS and figure_line_steps(c.get("fig")) >= 2))
    words = c.get("words", 0)
    if lay == "task" and not words:       # a task slide counts its own words: few of them are set larger
        t = c.get("task") or {}
        words = len(" ".join([x for _, x in lines] + list(t.get("before") or [])).split())
    side, share, tone = settled(c, lay)
    photo = (c.get("task") or {}).get("aspect") if lay == "task" and not (c.get("task") or {}).get("tablet") else \
        c.get("aspect") if c.get("is_photo") and c.get("fig") else None
    tablet_share = share        # the share a 4:3 tablet bounds the photo's column by (.fit)
    if photo:
        share = photo_share(share, photo)
    over = words > BUDGET.get(lay, 999)
    dense = over and lay != "task"        # a task slide's body stays one size: its words are cut, not shrunk (TASK_MAX_WORDS)
    if over:
        notes.append("%d words on screen - the %s layout holds about %d at the tablet%s. Move the rest to the instructor's "
                     "notes" % (words, lay, BUDGET[lay], "; set smaller (22 px floor)" if dense else ""))
    elif words > SLIDE_WORDS and lay not in ("task", "recap"):
        notes.append("%d words on screen - a slide carries about %d; the rest goes to the instructor's notes" % (words, SLIDE_WORDS))
    has_pic = bool(c.get("fig")) or (lay == "task" and (c.get("task") or {}).get("pic"))
    cls = ["side" if has_pic and lay in SIDE_LAYOUTS else "", "dark" if tone == "dark" else "", "dense" if dense else ""]
    data = {"side": side if has_pic and lay not in ("figure-stage", "compare", "band") else None,
            "share": share if has_pic and lay in SHARE_LAYOUTS else None,
            "fit": tablet_share if photo and has_pic and lay in SHARE_LAYOUTS else None,
            "lines": "figure" if alone else None}
    style = None
    body = []
    if photo and "side" in cls and not (lay == "section" and share == "most"):
        cls.append("fit")        # on a 4:3 tablet the column follows the photo's shape within its share (deck.css .fit)
        style = "--par:%.4f" % photo
    g = grow(words) if lay in GROW_LAYOUTS and "side" in cls and not dense and not (lay == "section" and share == "most") else None
    if lay == "table" and "side" in cls and not dense and 0 < len(lines) <= 6 and words <= 60:
        # a short table: its few rows set larger, so they fill the column
        g = max(g or 1, 1.35 if len(lines) <= 5 and words <= 45 else GROW[-1][1])
    if g:
        cls.append("grow")
        style = ";".join(x for x in (style, "--grow:%.2f" % g) if x)

    # an ask and its reveal are approved words: every layout shows them with the lines, then one Next shows the answer
    stp = step
    kq = len(lines) if stp else 0       # the stop the question is on: after the stepped lines, else the first
    if lay == "photo-full":
        body = [pic(c), '<div class="cap">'] + head(c) + ['<div class="words">'] + words_block(lines, field, stp, lead=False) + \
            asked(c, kq) + ["</div>", "</div>"]
    elif lay == "section":
        if share == "most" and c.get("fig"):
            body = [pic(c), '<div class="cap">'] + head(c) + ['<div class="words">'] + words_block(lines, field, stp, lead=False) + \
                asked(c, kq) + ["</div>", "</div>"]
        else:
            body = head(c) + [pic(c, keep=True), '<div class="words">'] + words_block(lines, field, stp, lead=False) + \
                asked(c, kq) + ["</div>"]
    elif lay == "pins":
        # the pins in percent of the photograph itself, in a box of the photo's own shape (.pinbox), so they stay on their
        # parts at every screen size; the spots are in the photo's own pixels (px_w: the width they were given in)
        spots = c.get("spots") or {}
        ar = c.get("aspect") or 1.5
        at = pin_places(spots, ar, c.get("px_w"))
        pins = "".join('<span class="pin" data-k="%d" style="left:%.2f%%;top:%.2f%%">%d</span>'
                       % (k, x, y, n) for n, (k, (x, y)) in enumerate(zip(sorted(spots), at), 1))
        sx, sy, fx, fy = pin_crop(at)
        fig = '<div class="pinbox" style="--ar:%.4f;--sx:%.3f;--sy:%.3f;--fx:%.3f;--fy:%.3f">%s' % (ar, sx, sy, fx, fy, c["fig"])
        pins += "</div>"
        hide = "reveal" if c.get("ask") else ""
        leg = ['<li%s data-script-field="%s" data-i="%d"%s>%s</li>' % (' class="%s"' % hide if hide else "", field, i,
               ' data-k="%d"' % (j + 1) if (j + 1) in spots or step else "", pin_label(x, j + 1)) for j, (i, x) in enumerate(lines)]
        kend = len(lines) + 1 if step else max(spots or [0]) + 1       # the answer after the last pin (or the last stepped line)
        ask = ['<p class="lead" data-script-field="ask" data-k="0">%s</p>' % e(c["ask"])] if c.get("ask") else []
        body = ['<div class="pic photo" data-script-ignore>%s%s</div>' % (fig, pins)] + head(c) + ['<div class="words">'] + ask + \
            ['<ol class="legend">'] + leg + ["</ol>"] + answer_block(c, kend) + ["</div>"]
    elif lay == "figure-stage":
        legend = len(lines) >= 2 and all(wc(x) <= 12 for _, x in lines)
        style = "--n:%d" % max(1, min(len(lines), 5))
        w = (['<ol class="legend">'] + items(lines, field, step=stp) + ["</ol>"]) if legend else words_block(lines, field, stp, lead=False)
        w = w + asked(c, kq) + extra(c)
        body = head(c) + [pic(c, "" if c.get("is_photo") else "")] + (['<div class="words">'] + w + ["</div>"] if w else [])
    elif lay == "steps":
        q, ans = over_answer(c, kq)
        body = head(c) + [pic(c, keep=True), '<div class="words">'] + words_block(lines, field, stp) + q + extra(c) + \
            ["</div>"] + ans
        if not c.get("fig"):
            notes.append("no visual - every layout carries a picture; give the slide one, or write it as a table, case or recap")
    elif lay == "compare":
        tiles = c.get("tiles") or []
        groups = split_lines(lines, len(tiles)) if lines and len(lines) >= len(tiles) else [[] for _ in tiles]
        rest = [] if lines and len(lines) >= len(tiles) else lines
        cols = []
        shapes = sorted(t["aspect"] for t in tiles if t.get("aspect"))
        tile_shape = min(1.6, max(0.8, shapes[len(shapes) // 2])) if shapes else None     # one box shape for every tile
        for t, ls in zip(tiles, groups):
            # each thing: its photograph in its own shape, its name, one line (the build sheet's "items") and the slide's words
            # the slide's own words already saying the tile's name or its line show them once (SCMA M02 s05: "PVC" and
            # "70 °C at the conductor" over "PVC | 70 °C at the conductor")
            under = "".join('<p data-script-field="%s" data-i="%d">%s</p>' % (field, i, mark(x)) for i, x in ls)
            said = " ".join(x for _, x in ls)
            cap = t.get("caption") or ""
            line = '<p class="line" data-script-ignore>%s</p>' % e(t["line"]) if t.get("line") and not said_already(t["line"], said) else ""
            cap = "" if ls and cap and re.match(r"\s*%s\s*(?:\||:|\s-\s)" % re.escape(cap.strip()), said, re.I) else cap
            # a tile far from the shared shape (a tall drawing among wide photographs) is fitted whole, never cropped to a strip
            far = bool(tile_shape and t.get("aspect") and not 0.85 <= t["aspect"] / tile_shape <= 1.18)
            cols.append('<div class="col"><div class="pic photo keep%s" data-script-ignore>%s</div><div class="lab">%s%s%s</div></div>'
                        % (" fit" if far else "", t["img"],
                           "<h3 data-script-ignore>%s</h3>" % e(cap) if cap or not ls else "",
                           line, under))
        tile = "--tile:%.3f;" % tile_shape if tile_shape else ""
        body = head(c) + ['<div class="cols" style="%s--n:%d">' % (tile, max(1, len(cols)))] + cols + ["</div>"]
        if rest or c.get("ask"):     # the words under the pictures, then the question and its answer
            body += ['<div class="words">'] + words_block(rest, field, stp, lead=False) + asked(c, len(rest) if stp else 0) + ["</div>"]
    elif lay == "number":
        val, unit = first_number(lines)
        # the value very large with its meaning under it, the picture of the thing beside them
        if not c.get("fig"):
            cls.append("solo")
        body = head(c) + [pic(c, keep=True), '<div class="words">'] + number_lines(lines, field) + asked(c, 0) + extra(c) + ["</div>"]
    elif lay == "table":
        q, ans = over_answer(c, kq)      # a worked example on a table: the rows, then the question, then the answer
        body = head(c) + [pic(c, keep=True), '<div class="words">'] + table_block(lines, field, stp, c.get("header")) + q + extra(c) + \
            ["</div>"] + ans
    elif lay == "case":
        # the picture of the thing beside its facts; the question and the room's answers right under them, the answer at
        # the foot of the words column - never over the picture, which fills its own column whole
        if not c.get("fig"):
            cls.append("solo")
        words, ans = case_words(c, lines, field, stp)
        body = head(c) + [pic(c, keep=True), '<div class="words">'] + words + ans + ["</div>"]
    elif lay == "band":
        style = "--n:%d" % max(1, min(len(lines), 5))
        body = head(c) + [pic(c), '<div class="words">'] + ['<ol class="steps">'] + items(lines, field, step=stp) + ["</ol>"] + \
            asked(c, kq) + ["</div>"]
    elif lay == "task":
        body, shown = task_body(c, c["task"], lines, field, cls)
        if shown > TASK_MAX_WORDS:
            notes.append("%d words on the task slide - it shows about %d: shorter steps, or a \"short\" name on each critical "
                         "item; the task page keeps the full words" % (shown, TASK_MAX_WORDS))
    else:   # recap - each line under its summary question ("asks", one a line), when the writer gave them
        asks = c.get("asks") or []
        rows = items(lines, field, step=step)
        rows = [r.replace(">", '><span class="asks" data-script-field="asks">%s</span>' % e(asks[j]), 1) if j < len(asks) else r
                for j, r in enumerate(rows)]
        body = head(c) + ['<div class="words">', '<ol class="steps">'] + rows + ["</ol>", "</div>"]

    stops = {k for x in body for k in re.findall(r'\bdata-k="(\d+)"', x)}
    if len(stops) > MAX_STOPS + 1:
        notes.append("%d stops on one slide (%d Nexts) - a slide needs about %d at most: let its lines show at once, or step "
                     "fewer of them" % (len(stops), len(stops) - 1, MAX_STOPS))

    data["items"] = len(c.get("tiles") or []) if lay == "compare" else len(c.get("spots") or {}) if lay == "pins" else len(lines) or None
    style = ";".join(x for x in (style, c.get("style")) if x) or None
    out = section_tag(c, lay, cls, data, style) + "\n  " + "\n  ".join(x for x in body if x) + "\n</section>"
    return out, lay, notes


def facts(lines, field, step):
    """a case's facts: one a line, ruled apart"""
    return ['<ul class="facts">'] + items(lines, field, step=step) + ["</ul>"] if lines else []


def case_words(c, lines, field, stp=False):
    """-> ([the case's words in reading order: the facts (or the claim), the question, the room's answers right under
    it], [the answer as short labelled lines]) - the answer goes at the foot of the words column, under the choices"""
    out = []
    if c.get("claim"):
        out.append('<p class="claim" data-script-field="claim" data-k="0">%s</p>' % e(c["claim"]))
        if c.get("ask"):
            out.append('<p class="ask" data-script-field="ask" data-k="0">%s</p>' % e(c["ask"]))
        ok = c.get("claim_is")
        out.append('<div class="vote" data-script-ignore><button type="button" data-v="t"%s><span>%s</span></button>'
                   '<button type="button" data-v="f"%s><span>%s</span></button></div>'
                   % (' class="ok"' if ok is True else "", e(c.get("true_word") or "True"),
                      ' class="ok"' if ok is False else "", e(c.get("false_word") or "False")))
        ans = ['<div class="answer reveal" data-k="1">'] + answer_lines([x for _, x in lines], field, 1) + ["</div>"] if lines else []
        return out, ans
    if c.get("options"):
        out += facts(lines, field, False)
        if c.get("ask"):
            out.append('<p class="ask" data-script-field="ask">%s</p>' % e(c["ask"]))
        # the choice's words in one span: a button lays out its children apart, and "4-20 mA" must not. A choice is no
        # slide line (no data-i): a figure step lighting line 1 would light choice 1 too, and choice 0 a line 0 no step may name
        out.append('<div class="opts" data-k="0">%s</div>' % "".join(
            '<button type="button" class="opt%s" data-script-field="choices" data-correct="%s"><span>%s</span></button>'
            % (" ok" if j == c.get("correct") else "", "true" if j == c.get("correct") else "false", e(o))
            for j, o in enumerate(c["options"])))
        why, rev = c.get("why_lines") or [], c.get("reveal_lines") or []
        ans, start = [], ""
        right = c.get("correct")
        if isinstance(right, int) and 0 <= right < len(why):
            # the slide shows the right choice's reason, lettered as its choice; the other reasons are the instructor's
            why, start = [why[right]], ' style="counter-reset:why %d"' % right
        if why or rev:          # the reason, then the answer itself - neither is dropped
            ans = ['<div class="answer reveal%s"%s data-k="1">' % (" why" if why else "", start)] + \
                answer_lines(why, "why", split=False) + answer_lines(rev, "reveal") + ["</div>"]
        return out, ans
    out += facts(lines, field, stp)
    k = len(lines) if stp else 0
    out.append('<p class="ask" data-script-field="ask" data-k="%d">%s</p>' % (k, e(c.get("ask"))))
    return out, answer_block(c, k + 1)


TASK_WORDS = {"time": "Time", "group": "Group", "where": "Where", "questions": "Tasks", "hand_in": "Hand in", "form": "The report form (%d items)",
              "fails": "Fails if missed:", "done": "Done when:", "safety": "Safety", "before": "Before you start"}
TASK_MAX_WORDS = 70      # words a task slide shows; the full roles, criteria and hand-in are on the task page and the form


def task_body(c, t, lines, field, cls):
    """a task slide: kicker, title, the meta row (time / group / where / what to hand in, its first clause), the roles
    when they fit, the steps as written, one line of what fails it (each critical item by its "short" name, else its
    first words) or when it is done, and the safety line - the picture of the place on the other half. About 70 words
    at most (TASK_MAX_WORDS): the slide names the work, the task page explains it. Each script field is marked as
    itself; the labels are the layout's own words"""
    body = ['<p class="slide-kind" data-script-ignore><b>%s</b> · %s</p>' % (e(c.get("label")), e(c.get("place") or ""))]
    if t.get("code_shown"):
        body.append('<p class="code" data-script-ignore>%s</p>' % e(t["code"]))
    body.append('<h2 data-script-field="title">%s</h2>' % e(c.get("title")))
    if t.get("pic"):
        kind = "tablet" if t.get("tablet") else t.get("pic_kind") or "photo"
        body.append('<div class="pic %s%s" data-script-ignore>%s%s</div>' % (
            kind, " keep" if kind == "photo" else "", t["pic"], standin(t.get("standin")) if kind == "photo" else ""))
    else:
        cls.append("solo")
    body.append('<div class="words">')
    meta, said = [], []
    for x in t.get("meta") or []:
        k, v = x if isinstance(x, (tuple, list)) else ("", x)
        meta.append("<div>%s<dd>%s</dd></div>" % ("<dt>%s</dt>" % e(TASK_WORDS.get(k, k)) if k else "", e(v)))
        said.append(v)
    if isinstance(t.get("report"), list):     # a simulator task's report is a form on the tablet: name it, never print its fields
        hand = TASK_WORDS["form"] % len(t["report"])
        meta.append('<div><dt>%s</dt><dd data-script-ignore>%s</dd></div>' % (TASK_WORDS["hand_in"], e(hand)))
    elif t.get("report"):
        hand = first_clause(t["report"])
        meta.append('<div><dt>%s</dt><dd data-script-field="report">%s</dd></div>' % (TASK_WORDS["hand_in"], e(hand)))
        said.append(hand)
    steps = []
    nums = [STEP_NUM.match(x) for _, x in lines]
    if t.get("before") and not any(nums):
        # what the set is and how it works are instructions, not steps: plain lines; only what the set covers is numbered
        steps = items(lines, field, "p", step=False, cls="intro")
    elif len(lines) >= 3 and not nums[0] and [int(m.group(1)) if m else 0 for m in nums[1:]] == list(range(1, len(lines))):
        # a lead line, then steps the writer numbered from 1 (SCMA M12 a04 showed "02 1 Write ..."): the lead stands above the list
        steps = items(lines[:1], field, "p", step=False, cls="lead") + \
            ['<ol class="steps">'] + items(lines[1:], field, step=False, off=1) + ["</ol>"]
    elif len(lines) >= 2:
        steps = ['<ol class="steps">'] + items(lines, field, step=False) + ["</ol>"]
    else:
        steps = words_block(lines, field, False)
    said += [x for _, x in lines]
    before = t.get("before") or []
    if before:
        steps += ['<ol class="steps before">'] + ['<li data-script-field="before">%s</li>' % e(x) for x in before] + ["</ol>"]
        said += before
    band = ""
    if t.get("fails"):
        names = [(f[0], (f[2] if len(f) > 2 and f[2] else short_item(f[1]))) for f in t["fails"]]
        band = '<p class="fails"><b data-script-ignore>%s</b> %s</p>' % (TASK_WORDS["fails"], "".join(
            '<span data-script-field="criteria" data-i="%d">%s</span>' % (i, e(x)) for i, x in names))
        said += [TASK_WORDS["fails"]] + [x for _, x in names]
    elif t.get("done"):
        done = first_sentence(t["done"])
        band = '<p class="done"><b data-script-ignore>%s</b> <span data-script-field="observe">%s</span></p>' % (TASK_WORDS["done"], e(done))
        said += [TASK_WORDS["done"], done]
    safety = ""
    if t.get("safety"):
        sf = first_clause(t["safety"], 10)
        safety = '<p class="safety"><b data-script-ignore>%s</b> <span data-script-field="safety">%s</span></p>' % (TASK_WORDS["safety"], e(sf))
        said += [TASK_WORDS["safety"], sf]
    if meta:
        body.append('<dl class="meta" data-script-ignore>%s</dl>' % "".join(meta))
    # the roles only when they fit in the slide's words: the task page and the instructor's notes carry them
    if t.get("roles") and wc(" ".join(said + [t["roles"]])) <= TASK_MAX_WORDS:
        body.append('<p class="roles" data-script-field="roles">%s</p>' % mark(t["roles"]))
    body += steps
    if band:
        body.append('<div class="tband">%s</div>' % band)
    if safety:
        body.append(safety)
    body.append("</div>")
    return body, wc(" ".join(said))


def lighten(seq, share):
    """[slide positions] to draw on the light ground so that at most `share` of the module's slides are dark (a full-screen
    photograph is its own ground and does not count). seq: [(id, layout, dark, has a drawing)] in deck order. The ones
    that go first are those that need the Navy ground least: a drawing (its white sheet), then a layout that is not
    dark by default, then the rest of the dark layouts; later slides before earlier ones, so the opener stays dark"""
    dark = [(k, x) for k, x in enumerate(seq) if x[2] and x[1] != "photo-full"]
    over = len(dark) - int(share * len(seq))
    if over <= 0:
        return []
    # a figure-stage lights its legend line by line, and that cue shows best on the Navy ground: it goes light last
    rank = lambda kx: (3 if kx[1][1] == "figure-stage" else 0 if kx[1][3] else 1 if kx[1][1] not in DARK_LAYOUTS else 2, -kx[0])
    return [k for k, _ in sorted(dark, key=rank)[:over]]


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
