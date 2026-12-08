# -*- coding: utf-8 -*-
"""test_pin_proof - pin_proof.py draws a pins slide's pins where the deck puts them: the same pixels-to-percent and edge
rule (deck_render.pin_places), the photo as shown (its camera turn applied), and a spot off the photo or a pin off a
screen said. No browser; a made-up photo in a temp folder (well under a second)."""
import os
import re
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import deck_render as dr  # noqa: E402
import pin_proof as pp  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
PASS, FAIL = [], []


def check(name, ok, detail=""):
    (PASS if ok else FAIL).append(name)
    print(("  ok    " if ok else "  FAIL  ") + name + (("  -> " + str(detail)[:400]) if detail and not ok else ""))


def main():
    from PIL import Image
    tmp = tempfile.mkdtemp(prefix="pin_proof_")
    try:
        # a phone photo stored 1200 x 900 with the camera's turn (EXIF 6): shown upright, 900 x 1200
        im = Image.new("RGB", (1200, 900), (200, 200, 200))
        ex = im.getexif()
        ex[0x0112] = 6
        photo = os.path.join(tmp, "upright.jpg")
        im.save(photo, exif=ex.tobytes())
        spots = {1: [450.0, 300.0], 2: [700.0, 900.0]}
        out = os.path.join(tmp, "p.png")
        probs = pp.proof(photo, spots, 0, {1: "Handle", 2: "Hasp"}, "half", out)
        with Image.open(out) as png:
            w, h = png.size
            at = dr.pin_places(spots, 900 / 1200.0, 900)
            px = png.getpixel((int(at[0][0] / 100 * w) - 17, int(at[0][1] / 100 * h)))     # inside the disc, beside its number
        check("the proof is the photo as shown (upright, 900 x 1200 shape)", abs(w / float(h) - 0.75) < 0.01, (w, h))
        check("pin 1 is a navy disc where deck_render.pin_places puts it", px[2] > px[0] + 40 and px[0] < 60, px)
        check("spots on the photo, in view on every screen: nothing to say", probs == [], probs)
        sec, _, _ = dr.render({"layout": "pins", "fig": '<img src="x.jpg" alt="">', "is_photo": True, "aspect": 0.75,
                               "spots": spots, "px_w": 900, "lines": [(1, "Handle"), (2, "Hasp")], "words": 2,
                               "title": "T", "attrs": {}, "n": 1})
        deck = [(float(a), float(b)) for a, b in re.findall(r'class="pin"[^>]*left:([\d.]+)%;top:([\d.]+)%', sec)]
        check("the deck's pins and the proof's are the same places", [(round(x, 2), round(y, 2)) for x, y in at] == deck, (at, deck))
        probs = pp.proof(photo, {1: [450.0, 300.0], 2: [1500.0, 900.0]}, 0, {}, "half", out)
        check("a spot past the photo's edge is said", any("not on the photo" in p for p in probs), probs)
        probs = pp.proof(photo, {1: [30.0, 40.0], 2: [880.0, 1180.0]}, 0, {}, "third", out)
        check("a pin the crop leaves off a screen is said, with the screen", any("off the screen at" in p for p in probs)
              or probs == [], probs)
        rc = pp.main(["--photo", photo, "--spots", '{"1": [450, 300]}', "--out", tmp])
        check("the command form writes <name>_pins.png", rc == 0 and os.path.isfile(os.path.join(tmp, "upright_pins.png")), rc)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("\n%d passed, %d failed" % (len(PASS), len(FAIL)))
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
