# -*- coding: utf-8 -*-
"""fill_estimate.py - how full a words-only slide will be, from its words alone, in milliseconds (2.150.1).

    from fill_estimate import estimate
    estimate(screen, "worked-example", "text-only")   -> {"fill": {...}, "verdict": "ok" | "empty" | "over", "why": "..."}

A pure function a script check can call before any build (content_script.py may import it): no browser, no files. The
owner: "can't we make it so the AI doesn't build the half-empty slides?" - the deck fills a slide by construction
(gb_fit.js grows a teaching slide's type up to its template's largest, then spreads a words-only slide's blocks), and
this says beforehand whether that will be enough, or whether the words will not fit at all.

THE MODEL. The slide's words are laid out as rows (a line, a step, a choice, an answer part): each row wraps at the
words a line holds at the window's body width and type size, and costs a little air of its own (its padding and the gap
to the next). The rows' lines over the lines the body holds is the fill at the body type; the deck may grow the type by
up to TYPE_MAX / its base size, which multiplies the fill by about the square of that (the lines get longer and taller).
  empty  - even at the largest type it fills under EMPTY of the body: the slide needs more to say or a picture
  over   - at the body type it does not fit the body at 1024 x 768 (the binding size): split it or cut words
Calibrated on the IT course's text-only worked examples and scenarios (M01 s04, s08, s12, s17; 2.150.1) measured in a
browser at 1920 x 1080 and 1280 x 800. Slides beside a picture have word budgets of their own (layout-templates.json
"budgets"); their picture takes the rest of the body.
"""
from __future__ import annotations

import math
import re

# the slide body of a text-only template, px, and the body type (--lt-fs: clamp(22px, 2.75vmin, 33px)) at each size
BODY = {"1920x1080": (1792, 768), "1280x800": (1152, 538), "1280x720": (1165, 475), "1024x768": (901, 513)}
TYPE_MAX = 44.0          # --lt-fs-max of a text-only template (gb_upgrade.css)
LINE = 1.32              # line height, in type sizes
CHAR = 0.50              # mean width of a character, in type sizes (Raleway, with its space)
# a row's own padding and the gap after it, in lines: a worked example's step card, a scenario's situation line, the
# question, a choice card with its why, a part of the answer (fitted to the IT M01 measurements, within ~10 points)
AIR = {"step": 0.9, "sit": 0.8, "ask": 0.5, "choice": 1.2, "ans": 0.1}
ROW_INDENT = 90          # a row's number badge and padding, px at the body type (scaled with it)
EMPTY = 0.60             # under this, the slide is half empty however its type grows
BINDING = "1024x768"
# the share of the body (width, height) the words get when a picture takes the rest. Fitted so that the model gives the
# word budgets measure_word_budgets.py measured with the real compiler, on the same test texts (the IGF course's script
# lines, its text_of): a worked example's steps and question beside the drawing fit 55 words and spill at 60, under a
# drawing band 75 and 80; a scenario's situation 53, its question with three choices and their whys 75
BESIDE = {"worked-beside": (0.44, 1.0), "worked-band": (1.0, 0.79), "situation": (0.38, 1.0), "choices": (0.65, 1.0)}


def _fs(size):
    w, h = (int(x) for x in size.split("x"))
    return min(max(22.0, 0.0275 * min(w, h)), 33.0)


def _lines(text):
    return [x.strip() for x in re.split(r"\n+", str(text or "")) if x.strip()]


def rows_of(screen):
    """[(words, air)]: the rows a words-only slide shows on its last stop - its lines (a "|" step is one row), the room's
    question, each choice with its why, each part of the answer"""
    first = "sit" if screen.get("active") == "scenario" else "step"
    rows = [(x, AIR[first]) for x in _lines(screen.get("text"))]
    if screen.get("ask"):
        rows.append((str(screen["ask"]), AIR["ask"]))
    choices, whys = _lines(screen.get("choices")), _lines(screen.get("why"))
    rows += [(c + (" " + whys[i] if i < len(whys) else ""), AIR["choice"]) for i, c in enumerate(choices)]
    rows += [(x, AIR["ans"]) for x in _lines(screen.get("reveal"))]
    return rows


def fill_at(rows, size, scale=1.0, share=(1.0, 1.0)):
    """the share of the body's height the rows take at this window size, the type scaled by `scale`; `share`: the part of
    the body's width and height the words get beside a picture (BESIDE)"""
    bw, bh = BODY[size]
    bw, bh = bw * share[0], bh * share[1]
    fs = _fs(size) * scale
    chars_per_line = max(8.0, (bw - ROW_INDENT * scale) / (fs * CHAR))
    lines = sum(math.ceil(len(text) / chars_per_line) + air for text, air in rows)
    return lines * fs * LINE / bh


def estimate(screen, template="", variant="text-only"):
    """{"fill": {size: [at body type, grown]}, "verdict", "why"} for a words-only slide; a slide beside a picture is "ok"
    here (its budget is checked at compile)"""
    if variant != "text-only":
        return {"fill": {}, "verdict": "ok", "why": "a picture takes the rest of the body"}
    rows = rows_of(screen)
    out = {}
    for size in BODY:
        base = fill_at(rows, size)
        top, k = TYPE_MAX / _fs(size), 1.0
        while k + 0.05 <= top + 1e-9 and fill_at(rows, size, k + 0.05) <= 0.94:
            k += 0.05
        out[size] = [round(base, 2), round(min(1.0, fill_at(rows, size, k)), 2)]
    if out[BINDING][0] > 1.0:
        return {"fill": out, "verdict": "over", "why": "%d rows of words take %d%% of the body at %s - split the slide or cut "
                "words" % (len(rows), round(out[BINDING][0] * 100), BINDING.replace("x", " x "))}
    low = [s for s in ("1920x1080", "1280x800") if out[s][1] < EMPTY]
    if low:
        return {"fill": out, "verdict": "empty", "why": "%d rows of words fill only %d%% of the body at %s even at the largest "
                "type - say more, or give it a picture" % (len(rows), round(out[low[0]][1] * 100), low[0].replace("x", " x "))}
    return {"fill": out, "verdict": "ok", "why": ""}


def part_rows(screen, part):
    """the rows of one part of a slide beside its picture: "situation" (a scenario's lines), "choices" (its question, each
    choice with its why), "steps" (a worked example's lines and the room's question)"""
    if part == "situation":
        return [(x, AIR["sit"]) for x in _lines(screen.get("text"))]
    if part == "choices":
        whys = _lines(screen.get("why"))
        return ([(str(screen["ask"]), AIR["ask"])] if screen.get("ask") else []) + \
            [(c + (" " + whys[i] if i < len(whys) else ""), AIR["choice"]) for i, c in enumerate(_lines(screen.get("choices")))]
    return [(x, AIR["step"]) for x in _lines(screen.get("text"))] + ([(str(screen["ask"]), AIR["ask"])] if screen.get("ask") else [])


def beside(screen, part, layout=None):
    """{"fill", "verdict": "ok" | "over", "why"} - whether one part of a slide fits beside its picture on the tablet (the
    binding size, at the body type): the measure of content_script t_overfull. layout: a BESIDE key; by default the part's
    own (a worked example's steps under a drawing band, the most its template holds)"""
    layout = layout or {"steps": "worked-band"}.get(part, part)
    rows = part_rows(screen, part)
    f = fill_at(rows, BINDING, 1.0, BESIDE[layout])
    if f > 1.0:
        return {"fill": round(f, 2), "verdict": "over", "why": "%d%% of the room beside the picture at %s" % (
            round(f * 100), BINDING.replace("x", " x "))}
    return {"fill": round(f, 2), "verdict": "ok", "why": ""}
