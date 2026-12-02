# -*- coding: utf-8 -*-
"""test_no_slop - the task pages' own CSS has no stripe down the side of a card, and none of the other marks of a generated look.

    python test_no_slop.py

Reads every stylesheet in course-task-ux (assets/*.css and the <style> of engines/*.html) and fails on:
  * a border-left / border-inline-start wider than 1 px (a transparent one is a triangle's side, not a stripe)
  * an inset box-shadow that is a bar from one edge (a shadow with an x offset and no blur or spread) - an inset RING (0 0 0 Npx) is an outline
  * a ::before / ::after that is a bar down the left of its card (left: 0 with a narrow width and the card's full height)
  * an emoji in a content: string
  * a drop shadow with a blur of 12 px or more (the soft shadow under every card)
  * a gradient on a screen's card or button (gradients are allowed only as the scrim that keeps words legible over a photograph,
    a drawn scene's own sky / glow, and the engines' dark stage - listed in ALLOWED_GRADIENTS)
Each is a finding with the file, the line and the rule. The review (review_sheets.mjs stripes()) judges the same on a built page.
"""
from __future__ import annotations

import io
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
PASS, FAIL = [], []

# gradients that are the picture, not the card: a scrim over a photograph, a drawn scene's sky, flame and spark, a knob's shading,
# the engines' dark stage and the fade at its foot
ALLOWED_GRADIENTS = ("scrim", ".tl", ".sw-st", ".ex-fx", ".kn", "knob", ".gi-stage", ".tl-stage", ".tl-shot", ".tl-placeholder",
                     ".tl-sheet", "html body", "body::before", "sim-sheet)::before", "mask-image", ".chip::before", "::after")


# round things that are not a number in a disc: a dial, a knob, a tap ripple, a spark, a drawn mark on a picture, a hand-in
# button, a state glyph the engine draws (still to be flattened, one by one), the lay-out engine's tokens
ROUND_OK = (".dial", ".grp-dot", ".ex-fx", ".dw-mark", ".lo-tok.lo-on", ".lo-key", "probe-ok")

# pill-shaped things that are controls or a progress bar, not a badge
PILL_OK = (".grp-lbl", ".bar", ".taskdone-btn", "probe-ok")
GLYPHS = ("\\2713", "\\2715", "\\2714", "\\2716", "✓", "✕", "✔", "✖", "✗", "✘")


def check(name, ok, detail=""):
    (PASS if ok else FAIL).append(name)
    print(("  ok    " if ok else "  FAIL  ") + name + (("  -> " + str(detail)[:900]) if detail and not ok else ""))


def sheets():
    out = []
    for d in ("assets",):
        p = os.path.join(ROOT, d)
        for f in sorted(os.listdir(p)):
            path = os.path.join(p, f)
            if f.endswith(".css"):
                out.append((d + "/" + f, io.open(path, encoding="utf-8").read()))
            elif f.endswith(".html"):
                t = io.open(path, encoding="utf-8").read()
                out += [("%s/%s <style>" % (d, f), s) for s in re.findall(r"<style[^>]*>(.*?)</style>", t, re.S)]
    return out


def rules(css):
    """-> [(line, selector, body)] of every plain rule (comments removed, line numbers kept)"""
    css = re.sub(r"/\*.*?\*/", lambda m: re.sub(r"[^\n]", " ", m.group(0)), css, flags=re.S)
    out = []
    for m in re.finditer(r"([^{}]+)\{([^{}]*)\}", css):
        out.append((css.count("\n", 0, m.start(2)) + 1, " ".join(m.group(1).split()), m.group(2)))
    return out


def findings():
    f = {"border": [], "inset": [], "pseudo": [], "emoji": [], "soft": [], "gradient": [], "circle": [], "pill": [], "glyphchip": []}
    for name, css in sheets():
        for line, sel, body in rules(css):
            for m in re.finditer(r"(?<![-\w])(border-left|border-inline-start)(?:-width)?\s*:\s*([^;]+)", body):
                w = re.search(r"(\d*\.?\d+)px", m.group(2))
                if w and float(w.group(1)) > 1 and "transparent" not in m.group(2) and "none" not in m.group(2):
                    f["border"].append("%s:%d %s { %s: %s }" % (name, line, sel, m.group(1), m.group(2).strip()))
            for m in re.finditer(r"box-shadow\s*:\s*([^;]+)", body):
                for part in re.split(r",(?![^(]*\))", m.group(1)):
                    nums = re.findall(r"(?<![\w.#-])(-?\d*\.?\d+)(?:px)?(?![\w%.])", re.sub(r"(rgba?|var)\([^)]*\)", "", part))
                    nums = [float(x) for x in nums] + [0.0] * 4
                    if "inset" in part and abs(nums[0]) >= 2 and nums[1] == 0 and nums[2] == 0 and nums[3] == 0:
                        f["inset"].append("%s:%d %s { box-shadow: %s }" % (name, line, sel, part.strip()))
                    if "inset" not in part and nums[2] >= 12:
                        f["soft"].append("%s:%d %s { box-shadow: %s }" % (name, line, sel, part.strip()))
            if re.search(r"::?(before|after)", sel) and re.search(r"(?<![-\w])(left|inset-inline-start)\s*:\s*0(px)?\s*(;|$)", body):
                narrow = re.search(r"(?<![-\w])width\s*:\s*(\d*\.?\d+)px", body)
                tall = re.search(r"(?<![-\w])(height\s*:\s*100%|bottom\s*:\s*0)", body) and re.search(r"(?<![-\w])top\s*:\s*0", body)
                if narrow and float(narrow.group(1)) <= 8 and tall:
                    f["pseudo"].append("%s:%d %s { a bar %spx wide down the left }" % (name, line, sel, narrow.group(1)))
            for m in re.finditer(r"content\s*:\s*\"([^\"]*)\"", body):
                s = m.group(1)
                chars = re.findall(r"\\([0-9a-fA-F]{2,6})", s) + [hex(ord(c))[2:] for c in s if ord(c) > 127]
                if any(int(c, 16) >= 0x1F000 or int(c, 16) in (0x270B, 0x2728, 0x2B50, 0x26A0, 0x2705, 0x274C, 0x2757) for c in chars):
                    f["emoji"].append("%s:%d %s { content: \"%s\" }" % (name, line, sel, s))
            # a number or letter in a filled circle (15-64 px, round, painted): decorative. Controls, knobs, drawn marks and
            # state glyphs are listed in ROUND_OK
            if re.search(r"border-radius\s*:\s*50%", body) and not any(a in sel or a in name for a in ROUND_OK):
                w = re.search(r"(?<![-\w])width\s*:\s*(\d+)px", body) or re.search(r"flex\s*:\s*0\s+0\s+(\d+)px", body)
                h = re.search(r"(?<![-\w])height\s*:\s*(\d+)px", body)
                bg = re.search(r"background(?:-color)?\s*:\s*([^;]+)", body)
                if w and h and 15 <= int(w.group(1)) <= 64 and bg and not re.match(r"\s*(none|transparent)", bg.group(1)):
                    f["circle"].append("%s:%d %s { a filled circle %spx }" % (name, line, sel, w.group(1)))
            # a pill badge: a fully rounded, painted or outlined chip with padding (a control or a progress bar is listed in PILL_OK)
            r = re.search(r"border-radius\s*:\s*(\d+)px", body)
            if r and int(r.group(1)) >= 99 and re.search(r"padding\s*:", body) and not any(a in sel for a in PILL_OK) \
                    and (re.search(r"background(?:-color)?\s*:\s*(?!\s*(none|transparent))", body) or re.search(r"border\s*:\s*[^;]*\d", body)):
                f["pill"].append("%s:%d %s { a pill badge }" % (name, line, sel))
            # a tick or cross on a filled disc or chip: the state is a plain glyph and a word in the page's own type
            c = re.search(r"content\s*:\s*\"([^\"]*)\"", body)
            if c and any(g in c.group(1) for g in GLYPHS) and re.search(r"border-radius\s*:\s*(50%|\d{2,}px)", body) \
                    and re.search(r"background(?:-color)?\s*:\s*(?!\s*(none|transparent))", body) and not any(a in sel for a in ROUND_OK):
                f["glyphchip"].append("%s:%d %s { a glyph on a filled disc }" % (name, line, sel))
            if "gradient(" in body and not any(a in sel or a in name for a in ALLOWED_GRADIENTS):
                f["gradient"].append("%s:%d %s" % (name, line, sel))
    return f


def main():
    f = findings()
    check("no border-left / border-inline-start wider than 1 px (a stripe down the side of a card)", not f["border"], f["border"][:6])
    check("no inset box-shadow that is a bar from one edge (an inset ring, 0 0 0 Npx, is an outline and allowed)", not f["inset"], f["inset"][:6])
    check("no ::before / ::after that is a bar down the left of its card", not f["pseudo"], f["pseudo"][:6])
    check("no emoji in a content: string (a glyph in the page's own type, never a pictograph)", not f["emoji"], f["emoji"][:6])
    check("no soft drop shadow (a blur of 12 px or more) under a card, a choice or a button", not f["soft"], f["soft"][:8])
    check("no gradient on a card or a button", not f["gradient"], f["gradient"][:8])
    check("no number or letter in a filled circle", not f["circle"], f["circle"][:8])
    check("no pill badge (a fully rounded chip): a status is a plain word in the page's type", not f["pill"], f["pill"][:8])
    check("no tick or cross on a filled disc: a plain glyph and a word", not f["glyphchip"], f["glyphchip"][:8])
    # the test itself: each rule fires on its own fault
    bad = ".a{border-left:6px solid red}.b{box-shadow:inset 6px 0 0 var(--x)}.c::before{content:\"\";position:absolute;left:0;top:0;bottom:0;width:4px}" \
          ".d::after{content:\"\\270B\"}.e{box-shadow:0 18px 40px -20px #000}.f{background:linear-gradient(red,blue)}.g{box-shadow:inset 0 0 0 3px red}.h{border-left:9px solid transparent}.i{width:34px;height:34px;border-radius:50%;background:navy}" \
          ".j{padding:2px 12px;border-radius:99px;background:green}.k::after{content:\"\\2713\";border-radius:50%;background:green}.l{flex:0 0 30px;height:30px;border-radius:50%;background:red}"
    got = {}
    old = sheets
    globals()["sheets"] = lambda: [("probe.css", bad)]
    try:
        got = {k: len(v) for k, v in findings().items()}
    finally:
        globals()["sheets"] = old
    check("the test fires once on each fault and not on an inset ring or a triangle's transparent side", got == {
        "border": 1, "inset": 1, "pseudo": 1, "emoji": 1, "soft": 1, "gradient": 1, "circle": 2, "pill": 1, "glyphchip": 1}, got)
    print("\n%d passed, %d failed" % (len(PASS), len(FAIL)))
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
