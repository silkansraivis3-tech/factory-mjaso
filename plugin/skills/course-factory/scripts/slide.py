#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""One slide of a built module changed, end to end.

    slide.py <course> --module 1 --slide s14 [--title "..."] [--text "..."] [--ask "..."] [--choices "A|B|C" --right B]
             [--reveal "..."] [--picture <file> [--credit "<owner, licence, source url>"] [--focus x,y]] [--layout <name>]
             [--text-only-why "..."] [--by "<approver>"] [--no-build] [--dry-run]

The words go to the module script through the factory's own flow - content_script.py propose, apply, the fact check of
that slide's claims, approve. The picture, layout, focus and text-only reason go to the build sheet (MNN.build.json) and
the picture's record (_photo_meta.json). Then the module is built: after a whole PASS that is a changed-slides build.

A step that stops prints its stop and ends with exit 1; nothing is forced. Words applied before a later stop stay applied
(the script is a draft again, as after any change): run the step named in the stop, then this command again for the rest.
A script that was not approved stays a draft: only a module that was approved is approved again.
--dry-run prints what would change and changes nothing.

Exit 0 done, 1 a step stopped or the build failed, 2 bad input.
"""
from __future__ import annotations

import argparse
import glob
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import content_script as cs  # noqa: E402
import fact_check  # noqa: E402
import workspace  # noqa: E402

BUILD = os.path.join(os.path.dirname(HERE), "compile", "scripts", "build_module.py")
IMAGES = (".jpg", ".jpeg", ".png", ".webp")


class Stop(Exception):
    pass


def load(p, default=None):
    if not os.path.isfile(p):
        return default
    with io.open(p, encoding="utf-8") as f:
        return json.load(f)


def save(p, obj):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with io.open(p, "w", encoding="utf-8", newline="\n") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)
        f.write("\n")


def word_entries(a):
    """[{"field": "s14.title", "new": ...}] for the word fields given"""
    given = {"title": a.title, "text": a.text, "ask": a.ask, "reveal": a.reveal, "right": a.right}
    if a.choices is not None:
        given["choices"] = "\n".join(x.strip() for x in a.choices.split("|"))
    return [{"field": "%s.%s" % (a.slide, f), "new": v} for f, v in given.items() if v is not None]


def sheet_entry(a, picture_name):
    """{key: value} for the slide's entry of the build sheet"""
    out = {}
    if picture_name:
        out["figure"] = "assets/img/" + picture_name
    if a.layout is not None:
        out["layout"] = a.layout
    if a.focus is not None:
        try:
            x, y = [float(v) for v in a.focus.split(",")]
        except ValueError:
            raise Stop("--focus is x,y: the percent across and down where the subject is, e.g. 40,60")
        out["focus"] = [x, y]
    if a.text_only_why is not None:
        out["text_only_why"] = a.text_only_why
    return out


def next_picture_name(imgdir, module, slide):
    n = 1
    while os.path.exists(os.path.join(imgdir, "m%02d_%s_%d.jpg" % (module, slide, n))):
        n += 1
    return "m%02d_%s_%d.jpg" % (module, slide, n)


def split_credit(credit):
    """"owner, licence, source url" -> owner, licence, source"""
    parts = [x.strip() for x in credit.split(",", 2)]
    parts += [""] * (3 - len(parts))
    return parts


def photo_record(a, module, name, dest):
    rec = {"title": os.path.basename(a.picture), "modification": "none", "used_in": "M%02d presentation, slide %s" % (module, a.slide)}
    try:
        from PIL import Image
        with Image.open(dest) as im:
            rec["width"], rec["height"] = im.size
    except Exception:
        pass
    if a.credit:
        owner, licence, source = split_credit(a.credit)
        if not (owner and source):
            raise Stop("--credit is \"<owner, licence, source url>\": a web photo ships only with who made it and where it is from")
        rec.update(owner=owner, author=owner, licence=licence, source=source, url_or_origin=source, real_photo=True,
                   attribution_required=True, rights_state="WEB_CREDITED")
    else:
        rec.update(rights_state="RIGHTS_REVIEW_REQUIRED", note="no credit given with the picture - it is not placed until the rights are cleared")
    return rec


def copy_picture(src, dest):
    ext = os.path.splitext(src)[1].lower()
    if ext in (".jpg", ".jpeg"):
        shutil.copyfile(src, dest)
        return
    try:
        from PIL import Image
        with Image.open(src) as im:
            im.convert("RGB").save(dest, "JPEG", quality=92)
    except ImportError:
        raise Stop("%s is not a .jpg and Pillow is not installed to convert it - give a .jpg" % os.path.basename(src))


def run(script, *args):
    p = subprocess.run([sys.executable, "-I", os.path.join(HERE, script)] + list(args), capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    return p.returncode, (p.stdout + p.stderr).strip()


def step(name, script, *args):
    code, out = run(script, *args)
    if out:
        print(out)
    if code != 0:
        raise Stop("%s stopped (exit %d)" % (name, code))


def fact_check_slide(course, module, slide):
    """the claims of this slide only: searched, and each must be judged and proved. Raises Stop for one that is not"""
    if not fact_check.course_kbs(course):
        print("Fact check: skipped - the course has no knowledge base to check against.")
        return
    fact_check.prepare(course, module)
    script = cs.load(cs.paths(course, module)["script"])
    have = fact_check.load_store(course, module).get("claims") or {}
    left, bad, n = [], [], 0
    for cid, sid, field, _, text in fact_check.claims_of(script):
        if sid != slide:
            continue
        n += 1
        row = have.get(cid) or {}
        if not row.get("verdict"):
            left.append("%s: %s" % (field, text[:100]))
        elif row["verdict"] in ("partly", "not_found"):
            bad.append("%s: %s (%s)" % (field, text[:100], row["verdict"]))
    if left or bad:
        raise Stop("fact check of %s: %d of %d claim(s) not proved in the course's sources\n  %s\n  The words are applied. Judge them "
                   "(fact_check.py next / judge, the fact-checker agent), fix or cut what no source says, then run this command again "
                   "with the same words." % (slide, len(left) + len(bad), n, "\n  ".join(left + ["not proven - " + x for x in bad])))
    print("Fact check: %s - %d claim(s), all proved." % (slide, n))


def walk_tile(course, module, slide):
    tiles = glob.glob(os.path.join(workspace.claude_path(course, "_build", "walk", cs.mid(module)), "%s_k*.png" % slide))
    return max(tiles, key=lambda p: int(re.search(r"_k(\d+)", p).group(1))) if tiles else None


def build(course, module, slide):
    p = subprocess.run([sys.executable, "-I", BUILD, course, "--module", str(module), "--no-course-pages"], capture_output=True,
                       text=True, encoding="utf-8", errors="replace")
    lines = (p.stdout + p.stderr).strip().splitlines()
    keep = [x for x in lines if re.search(r"PASS|FAIL|NOT SIGNABLE|STOP|STILL BUILDING|Stopped", x)] or lines[-15:]
    print("\n".join(keep))
    tile = walk_tile(course, module, slide)
    print("Walk tile (last stop of %s): %s" % (slide, tile or "none yet - the walk runs at a whole build"))
    return p.returncode


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("course")
    ap.add_argument("--module", required=True, type=int)
    ap.add_argument("--slide", required=True)
    for f in ("title", "text", "ask", "choices", "right", "reveal", "credit", "focus", "layout", "text-only-why", "by"):
        ap.add_argument("--" + f)
    ap.add_argument("--picture")
    ap.add_argument("--no-build", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args(argv)
    course = workspace.work_folder(a.course, create=False)
    p = cs.paths(course, a.module)
    script = load(p["script"])
    if script is None:
        print("Stopped - module %d has no content script yet." % a.module)
        return 1
    s = cs.screen_of(script, a.slide)
    if s is None or s.get("kind") != "slide":
        print("Stopped - there is no slide %s in module %d's script." % (a.slide, a.module))
        return 1
    if a.credit and not a.picture:
        print("Stopped - --credit goes with --picture.")
        return 1
    try:
        entries = word_entries(a)
        sheet_path = os.path.join(p["dir"], cs.mid(a.module) + ".build.json")
        imgdir = os.path.join(course, workspace.MODULES, "module%02d" % a.module, "assets", "img")
        if a.picture and not os.path.isfile(a.picture):
            raise Stop("the picture file %s is not there" % a.picture)
        if a.picture and os.path.splitext(a.picture)[1].lower() not in IMAGES:
            raise Stop("the picture must be one of %s" % ", ".join(IMAGES))
        name = next_picture_name(imgdir, a.module, a.slide) if a.picture else None
        sheet = sheet_entry(a, name)
        if not entries and not sheet and not a.picture:
            print("Nothing to change - give words (--title, --text, ...), a --picture, a --layout, --focus or --text-only-why.")
            return 2
        was_approved = script.get("status") == "approved"
        approver = (a.by or "").strip()
        if entries and was_approved and not approver:
            raise Stop("the script is approved: say who approves the new words again with --by \"<name>\"")
        if a.dry_run:
            print("Dry run - nothing is changed.\nModule %d, slide %s (%s)" % (a.module, a.slide, s.get("title", "")))
            for e in entries:
                f = e["field"].split(".", 1)[1]
                print("  script %s: %r -> %r" % (f, str(s.get(f) or "")[:60], e["new"][:60]))
            if entries:
                print("  then: apply%s, fact check of %s's claims, %s" % (" (confirmed by %s)" % (approver or "not stated"), a.slide,
                      "approve by %s" % approver if was_approved else "no approve (the script is a draft)"))
            if a.picture:
                print("  picture: %s -> %s (record: %s)" % (a.picture, os.path.join(imgdir, name),
                      "WEB_CREDITED, " + a.credit if a.credit else "RIGHTS_REVIEW_REQUIRED, no credit given"))
            if sheet:
                old = (load(sheet_path, {}).get("screens") or {}).get(a.slide, {})
                for k, v in sheet.items():
                    print("  build sheet %s.%s: %r -> %r" % (a.slide, k, old.get(k), v))
            print("  then: %s" % ("no build (--no-build)" if a.no_build else "build_module.py --module %d --no-course-pages" % a.module))
            return 0
        if entries:
            if os.path.isfile(p["pending"]):
                raise Stop("a list of changes is already waiting for the operator (%s) - apply or discard it first" % p["pending"])
            fd, chg = tempfile.mkstemp(suffix=".changes.json", dir=p["dir"])
            os.close(fd)
            try:
                save(chg, entries)
                step("propose", "content_script.py", "propose", course, "--module", str(a.module), "--changes", chg,
                     "--proposed-by", "slide.py")
            finally:
                os.remove(chg)
            try:
                step("apply", "content_script.py", "apply", course, "--module", str(a.module), "--confirmed",
                     "--confirmed-by", approver or "not stated")
            except Stop:
                if os.path.isfile(p["pending"]):
                    run("content_script.py", "discard", course, "--module", str(a.module))
                raise
            fact_check_slide(course, a.module, a.slide)
            if was_approved:
                step("approve", "content_script.py", "approve", course, "--module", str(a.module), "--by", approver)
            else:
                print("The script was a draft: not approved here.")
        if a.picture:
            os.makedirs(imgdir, exist_ok=True)
            dest = os.path.join(imgdir, name)
            copy_picture(a.picture, dest)
            mp = os.path.join(imgdir, "_photo_meta.json")
            meta = load(mp, {})
            meta[name] = photo_record(a, a.module, name, dest)
            save(mp, meta)
            print("Picture: %s, record in _photo_meta.json (%s)." % (name, meta[name]["rights_state"]))
        if sheet:
            build_sheet = load(sheet_path, {})
            build_sheet.setdefault("screens", {}).setdefault(a.slide, {}).update(sheet)
            save(sheet_path, build_sheet)
            print("Build sheet %s: %s" % (os.path.basename(sheet_path), ", ".join("%s.%s" % (a.slide, k) for k in sheet)))
        if a.no_build:
            print("Not built (--no-build): build_module.py %s --module %d" % (course, a.module))
            return 0
        return 1 if build(course, a.module, a.slide) else 0
    except Stop as err:
        print("Stopped - %s" % err)
        return 1


if __name__ == "__main__":
    sys.exit(main())
