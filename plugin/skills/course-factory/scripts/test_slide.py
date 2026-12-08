# -*- coding: utf-8 -*-
"""test_slide - one slide changed end to end (slide.py).

    python test_slide.py

On a temp copy of the example course of test_content_script: the words go through propose and apply and only that slide
changes; the picture goes to the build sheet and _photo_meta.json; a dry run changes nothing; a step that stops exits 1.
The build is never run (--no-build).
"""
from __future__ import annotations

import io
import json
import os
import shutil
import subprocess
import sys
import tempfile

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import test_content_script as tc  # noqa: E402
import content_script as cs  # noqa: E402

TOOL = os.path.join(HERE, "slide.py")
PASS, FAIL = [], []


def check(name, ok, detail=""):
    (PASS if ok else FAIL).append(name)
    print(("  ok    " if ok else "  FAIL  ") + name + (("  -> " + str(detail)[:500]) if detail and not ok else ""))


def slide(course, *a):
    p = subprocess.run([sys.executable, "-I", TOOL, course] + list(a), capture_output=True, text=True, encoding="utf-8", errors="replace")
    return p.returncode, p.stdout + p.stderr


def tree(course):
    out = {}
    for root, _, files in os.walk(course):
        for f in files:
            full = os.path.join(root, f)
            out[os.path.relpath(full, course)] = io.open(full, "rb").read()
    return out


def main():
    tmp = tempfile.mkdtemp()
    try:
        c = tc.new_course(tmp, "course")
        p = cs.paths(c, 1)
        before = json.load(io.open(p["script"], encoding="utf-8"))
        jpg = os.path.join(tmp, "hull.jpg")
        io.open(jpg, "wb").write(b"\xff\xd8\xff\xe0not really a picture")

        snap = tree(c)
        code, out = slide(c, "--module", "1", "--slide", "s02", "--title", "A new title", "--layout", "number", "--picture", jpg,
                          "--credit", "Acme Marine Ltd, CC BY 4.0, https://acme.example/hull", "--dry-run")
        check("a dry run says what it would change and changes nothing", code == 0 and "A new title" in out and "WEB_CREDITED" in out
              and tree(c) == snap, out)

        code, out = slide(c, "--module", "1", "--slide", "nope", "--title", "x", "--no-build")
        check("a slide that is not there stops with exit 1", code == 1 and "no slide nope" in out, out)
        code, out = slide(c, "--module", "1", "--slide", "s02", "--no-build")
        check("nothing to change is exit 2", code == 2, out)

        code, out = slide(c, "--module", "1", "--slide", "s02", "--title", "A new title", "--by", "Test Person", "--no-build")
        after = json.load(io.open(p["script"], encoding="utf-8"))
        changed = [x["id"] for x, y in zip(after["screens"], before["screens"]) if x != y]
        check("words go through propose and apply: only that slide changes", code == 0 and changed == ["s02"]
              and cs.screen_of(after, "s02")["title"] == "A new title", out)
        log = io.open(os.path.join(c, "working_claude", "FEEDBACK_LOG.md"), encoding="utf-8").read()
        check("the change is logged with who confirmed it", "confirmed by Test Person" in log and not os.path.isfile(p["pending"]), log[-300:])
        check("a draft script is not approved by it", after.get("status") != "approved" and "not approved here" in out, out)

        code, out = slide(c, "--module", "1", "--slide", "s02", "--picture", jpg, "--credit", "Acme Marine Ltd, CC BY 4.0, https://acme.example/hull",
                          "--layout", "number", "--focus", "40,60", "--text-only-why", "words only on purpose", "--no-build")
        sheet = json.load(io.open(os.path.join(p["dir"], "M01.build.json"), encoding="utf-8"))["screens"]["s02"]
        img = os.path.join(c, "modules", "module01", "assets", "img")
        meta = json.load(io.open(os.path.join(img, "_photo_meta.json"), encoding="utf-8"))
        check("a picture is copied as mNN_<slide>_<n>.jpg", code == 0 and os.path.isfile(os.path.join(img, "m01_s02_1.jpg")), out)
        check("the build sheet has the figure, layout, focus and reason", sheet == {"figure": "assets/img/m01_s02_1.jpg", "layout": "number",
              "focus": [40.0, 60.0], "text_only_why": "words only on purpose"}, sheet)
        rec = meta.get("m01_s02_1.jpg", {})
        check("its record is WEB_CREDITED with owner, licence and source", rec.get("rights_state") == "WEB_CREDITED" and rec.get("owner") == "Acme Marine Ltd"
              and rec.get("licence") == "CC BY 4.0" and rec.get("source") == "https://acme.example/hull", rec)
        check("the script is not touched by a picture-only change", json.load(io.open(p["script"], encoding="utf-8")) == after)
        code, out = slide(c, "--module", "1", "--slide", "s02", "--picture", jpg, "--no-build")
        meta = json.load(io.open(os.path.join(img, "_photo_meta.json"), encoding="utf-8"))
        check("a picture with no credit is not cleared, and the next one gets the next number",
              code == 0 and meta.get("m01_s02_2.jpg", {}).get("rights_state") == "RIGHTS_REVIEW_REQUIRED", out)

        code, out = slide(c, "--module", "1", "--slide", "s02", "--choices", "A|B|C", "--right", "B", "--no-build")
        got = cs.screen_of(json.load(io.open(p["script"], encoding="utf-8")), "s02")
        check("choices become one per line and the right letter is set", code == 0 and got.get("choices") == "A\nB\nC" and got.get("right") == "B", out)

        io.open(p["pending"], "w", encoding="utf-8").write("{}")
        snap = tree(c)
        code, out = slide(c, "--module", "1", "--slide", "s02", "--text", "More words here", "--by", "Test Person", "--no-build")
        check("a step that stops (a list already waiting) exits 1 and changes nothing", code == 1 and "Stopped" in out and tree(c) == snap, out)
        os.remove(p["pending"])

        code, out = slide(c, "--module", "1", "--slide", "s02", "--picture", os.path.join(tmp, "missing.jpg"), "--no-build")
        check("a missing picture file stops with exit 1", code == 1 and "not there" in out, out)
        code, out = slide(c, "--module", "1", "--slide", "s02", "--picture", jpg, "--credit", "Acme", "--no-build")
        check("a credit with no source stops with exit 1", code == 1 and "credit" in out, out)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("\n%d passed, %d failed" % (len(PASS), len(FAIL)))
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
