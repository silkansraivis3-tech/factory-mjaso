#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""pin_proof - a pins slide's photograph with its pins drawn where the deck will put them, as a PNG, before any build.

    python pin_proof.py <course> --module 1 [--slides s02,s11] [--out <folder>]
    python pin_proof.py --photo <photo.jpg> --spots '{"1": [820, 410], "2": [1210, 660]}' [--px-w 1600] [--out <folder>]

The first form reads the module's build sheet: every slide with "spots" (or only --slides), its photograph ("figure",
from the module's folder) and the script's lines - the pins' names. The second tries spots on any photo, with no course.

Each PNG is the photograph as the deck shows it (its camera turn applied), each pin a numbered disc at the place
deck_render.pin_places() gives the deck - the same pixels-to-percent and edge rule - and the part of the photo each
screen shows (1280 x 800, 1024 x 768, 1920 x 1080) outlined, by the same cover crop as deck.css .pinbox
(deck_render.pin_crop, the picture column's width from FIT_BOUNDS). A pin outside a screen's outline is named in the
output: it would be cut off there. The console lists each pin with its line, so a pin on the wrong part, or on a blank
wall, is seen before the build. Writes <slide>_pins.png (default folder: the course's working_claude/_pin_proof).

Exit 0 written, 1 a pin off a screen or a spot that is not on the photo, 2 nothing to do (no spots, no photo).
"""
from __future__ import annotations

import argparse
import json
import os
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(SKILL, "scripts"))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import deck_render as dr  # noqa: E402

SCREENS = ((1280, 800), (1024, 768), (1920, 1080))
NAVY, WHITE, AMBER = (10, 36, 99), (255, 255, 255), (233, 165, 30)
SHOWN = ((233, 165, 30), (92, 192, 230), (255, 255, 255))     # each screen's outline


def column(w, h, par, share):
    """(width, height) in px of the pins slide's photo column at a w x h screen - deck.css data-share: the share's fixed
    width; on a 4:3 screen (deck.css .fit) as wide as the photo's shape needs (FIT_LEAN of it) within the share's bounds;
    bled to the edge"""
    four3 = w / float(h) <= 1.4
    if four3:
        lo, hi = dr.FIT_BOUNDS_43[share]
        pw = max(lo * w / 100.0, min(h * par * dr.FIT_LEAN, hi * w / 100.0))
    else:
        pw = dr.SHARE_VW[share] * w / 100.0
    pad_x = max(28.0, min(0.042 * w, 88.0))
    return pw + pad_x, float(h)


def shown_part(cw, ch, ar, crop):
    """(x0, y0, x1, y1) the share of the photo (0..1) the column shows - deck.css .pinbox: cover, never wider than the
    pins' span allows, placed by fx / fy"""
    sx, sy, fx, fy = crop
    wb = min(max(cw, ch * ar), cw / sx, ch * ar / sy)
    hb = wb / ar
    left, top = (cw - wb) * fx, (ch - hb) * fy
    return max(0.0, -left / wb), max(0.0, -top / hb), min(1.0, (cw - left) / wb), min(1.0, (ch - top) / hb)


def proof(photo, spots, px_w, names, share, out_png):
    """draw one proof; -> [problems]"""
    from PIL import Image, ImageDraw, ImageFont, ImageOps
    with Image.open(photo) as im:
        img = ImageOps.exif_transpose(im).convert("RGB")
    ar = img.width / float(img.height)
    px_w = float(px_w or img.width)
    probs = []
    for n, (x, y) in sorted(spots.items()):
        if not (0 <= x <= px_w and 0 <= y <= px_w / ar):
            probs.append("pin %s at [%g, %g] is not on the photo (%d x %d px as shown)" % (n, x, y, px_w, px_w / ar))
    at = dr.pin_places(spots, ar, px_w)
    crop = dr.pin_crop(at)
    scale = min(1.0, 1600.0 / img.width)
    img = img.resize((int(img.width * scale), int(img.height * scale)))
    W, H = img.size
    d = ImageDraw.Draw(img)
    r = max(14, int(min(W, H) * 0.028))
    try:
        font = ImageFont.truetype("arialbd.ttf", int(r * 1.1))
        small = ImageFont.truetype("arial.ttf", max(14, int(r * 0.7)))
    except OSError:
        font = small = ImageFont.load_default()
    for k, (sw, sh) in enumerate(SCREENS):
        x0, y0, x1, y1 = shown_part(*column(sw, sh, ar, share), ar=ar, crop=crop)
        box = (x0 * W + 2 + 3 * k, y0 * H + 2 + 3 * k, x1 * W - 3 - 3 * k, y1 * H - 3 - 3 * k)
        d.rectangle(box, outline=SHOWN[k], width=3)
        d.text((box[0] + 8, box[1] + 6 + k * (r + 4)), "%d x %d" % (sw, sh), fill=SHOWN[k], font=small)
        for n, (px, py) in zip(sorted(spots), at):
            if not (x0 <= px / 100 <= x1 and y0 <= py / 100 <= y1):
                probs.append("pin %s is off the screen at %d x %d (the photo is cropped to fit its column there)" % (n, sw, sh))
    for j, (n, (px, py)) in enumerate(zip(sorted(spots), at), 1):
        cx, cy = px / 100 * W, py / 100 * H
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=NAVY, outline=WHITE, width=3)
        d.text((cx, cy), str(j), fill=WHITE, font=font, anchor="mm")
    os.makedirs(os.path.dirname(os.path.abspath(out_png)), exist_ok=True)
    img.save(out_png)
    print("  %s" % out_png)
    for j, (n, (px, py)) in enumerate(zip(sorted(spots), at), 1):
        print("    pin %d  (%5.1f %%, %5.1f %%)  %s" % (j, px, py, names.get(n, "")))
    return probs


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("course", nargs="?")
    ap.add_argument("--module")
    ap.add_argument("--slides", help="only these slide ids, comma-separated")
    ap.add_argument("--photo", help="a photo to try spots on, with --spots (no course)")
    ap.add_argument("--spots", help='{"1": [x, y], ...} in the photo\'s own pixels')
    ap.add_argument("--px-w", type=float, default=0, help="the width the spots were given in (default: the photo's, as shown)")
    ap.add_argument("--share", choices=dr.SHARES, help="the picture column's share (default: the deck's own for the photo)")
    ap.add_argument("--out", help="the folder the PNGs go to")
    a = ap.parse_args(argv)
    jobs = []      # (name, photo, spots, px_w, names, share)
    if a.photo:
        if not a.spots:
            ap.error("--photo needs --spots")
        spots = {int(k): [float(v) for v in xy] for k, xy in json.loads(a.spots).items()}
        jobs.append((os.path.splitext(os.path.basename(a.photo))[0], a.photo, spots, a.px_w, {}, a.share))
        out = a.out or os.path.dirname(os.path.abspath(a.photo))
    else:
        if not (a.course and a.module):
            ap.error("give <course> --module N, or --photo with --spots")
        import content_script as cs
        import compile_module as cm
        import workspace
        course = workspace.work_folder(a.course, create=False)
        mdir, why = cm.module_folder(course, a.module)
        if not mdir:
            print("Stopped - %s" % why)
            return 2
        script = cs.load(cs.paths(course, a.module)["script"])
        sheet = (cs.load(cm.build_path(course, a.module)).get("screens") or {}) if os.path.isfile(cm.build_path(course, a.module)) else {}
        want = set(x.strip() for x in a.slides.split(",")) if a.slides else None
        for s in script.get("screens") or []:
            b = sheet.get(s["id"]) or {}
            if not b.get("spots") or (want and s["id"] not in want):
                continue
            rel = (b.get("figure") or b.get("photo") or "").replace("\\", "/")
            photo = next((p for p in (os.path.join(mdir, rel), os.path.join(course, rel)) if rel and os.path.isfile(p)), None)
            if not photo:
                print("%s: its photo \"%s\" is not in %s - build the module once, or try it with --photo" % (s["id"], rel, mdir))
                continue
            lines = [x for x in cs.lines_of(s.get("text")) if x.strip()]
            spots = {int(k): [float(v) for v in xy] for k, xy in b["spots"].items()}
            names = {i: lines[i - 1] for i in spots if 1 <= i <= len(lines)}
            share = a.share or b.get("share") or s.get("share")
            jobs.append((s["id"], photo, spots, a.px_w or cm.spot_width(mdir, cs.mid(a.module), rel), names,
                         share if share in dr.SHARES else None))
        out = a.out or os.path.join(workspace.claude_path(course, "_pin_proof"))
    if not jobs:
        print("Nothing to draw - no slide with \"spots\"%s" % (" among %s" % a.slides if a.slides else ""))
        return 2
    probs = []
    for name, photo, spots, px_w, names, share in jobs:
        from PIL import Image, ImageOps
        if not share:
            with Image.open(photo) as im:
                w, h = ImageOps.exif_transpose(im).size
            share = dr.settled({"aspect": w / float(h), "n": 1}, "pins")[1]
        probs += ["%s: %s" % (name, p) for p in proof(photo, spots, px_w, names, share, os.path.join(out, name + "_pins.png"))]
    for p in probs:
        print("  ! " + p)
    return 1 if probs else 0


if __name__ == "__main__":
    sys.exit(main())
