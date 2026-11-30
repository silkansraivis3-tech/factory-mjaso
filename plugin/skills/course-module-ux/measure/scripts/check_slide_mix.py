#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""check_slide_mix - what the eye sees of a built module: its slides' shapes, its kinds of visual, and whether each
photograph shows its slide's topic (2.148.0). Reads only; needs no browser.

    python check_slide_mix.py <course folder | modules\\moduleNN | presentation\\index.html> [--json out.json]

Per module deck (modules\\moduleNN\\presentation\\index.html), its teaching slides (every slide but the task launches
and the recap):
  shapes      no shape class on more than layout-templates.json "shapes" max_share of them, never one class on two
              neighbours - the class is worked out from the blueprint's grid (course-module-ui slide_mix.py), so two
              template names of one shape are one class. A slide in the class used too much whose script words fit
              another template is named with it (content_script.promoted_fit: the templates courses leave unused first)
  kinds       at least kinds_min kinds of visual from kinds_from teaching slides; no two neighbours of one kind and class
  photo topic every photograph's "shows" (assets\\img\\_photo_meta.json) shares a key word with its slide's title and
              words, or what the script says its picture shows; the module's first slide with its own title or words
  pictures    no picture on at most "shapes" text_only_max_share of them, never two in a row, and none whose words point
              at a picture ("look at", "the photograph") without one - no "why" keeps these
MUST-FIX each; a note where the script says why ("shape_why", "visuals_why"). Exit code 1 when a must-fix is found,
0 when none, 2 when no deck was found.
"""
from __future__ import annotations

import argparse
import glob
import html
import io
import json
import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SKILLS = HERE.parents[2]
sys.path.insert(0, str(SKILLS / "course-factory" / "scripts"))
import content_script as cs  # noqa: E402  - the script's own words and the template its words fit
sm = cs.slide_mix

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
SECTION = re.compile(r"<section\b([^>]*)>(.*?)</section>", re.S)
ATTR = re.compile(r'([\w-]+)="([^"]*)"')
TEXT = re.compile(r'<(p|li|div|span)\b[^>]*data-script-field="text"[^>]*>(.*?)</\1>', re.S)
IMG = re.compile(r'<img\b[^>]*\bsrc="([^"]+)"')
PHOTO_VISUALS = ("photo", "annotated_photo", "photo_to_take", "ai_illustration")

def decks(target):
    p = Path(target)
    if p.is_file():
        return [p]
    if (p / "presentation" / "index.html").is_file():
        return [p / "presentation" / "index.html"]
    base = p / "modules" if (p / "modules").is_dir() else p
    return sorted(Path(x) for x in glob.glob(str(base / "module*" / "presentation" / "index.html")))


def course_files(deck):
    """(script, build sheet) of the deck's module from the course's working_claude\\script, or ({}, {})"""
    mdir = deck.parent.parent
    no = re.search(r"(\d+)$", mdir.name)
    root = mdir.parent.parent
    if not no:
        return {}, {}
    m = "M%02d" % int(no.group(1))
    load = lambda f: json.load(io.open(f, encoding="utf-8")) if f.is_file() else {}
    return load(root / "working_claude" / "script" / (m + ".json")), load(root / "working_claude" / "script" / (m + ".build.json"))


def strip(x):
    return html.unescape(re.sub(r"<[^>]+>", "", x)).strip()


def photo_record(deck, src):
    path = (deck.parent / src).resolve()
    try:
        return json.load(io.open(path.parent / "_photo_meta.json", encoding="utf-8")).get(path.name) or {}
    except (OSError, ValueError):
        return {}


def check_deck(deck):
    script, build = course_files(deck)
    by = {s.get("id"): s for s in script.get("screens", [])}
    sheet = build.get("screens") or {}
    page = io.open(deck, encoding="utf-8").read()
    seq, photos, refers = [], [], []
    for attrs, body in SECTION.findall(page):
        a = dict(ATTR.findall(attrs))
        tid = (a.get("data-template") or "").split(".v")[0]
        teach = sm.teaching(tid)
        sid = a.get("data-script") or a.get("id") or ""
        img = IMG.search(body)
        src = img.group(1) if img else ""
        rec = photo_record(deck, src) if src and "assets/img/" in src else {}
        cls = sm.shape_class(tid, a.get("data-variant", "")) if teach else ""
        vis = a.get("data-visual", "")
        pic = bool(sm.PICTURE.search(body))
        seq.append({"id": sid, "teach": teach, "cls": cls, "tid": tid, "variant": a.get("data-variant", ""),
                    "kind": sm.visual_kind(vis, cls, src, sm.shows_of(rec)) if teach else "", "pic": pic})
        said = sm.refers_to_picture(html.unescape(a.get("data-title", "")), " ".join(strip(x) for _, x in TEXT.findall(body)))
        if teach and said and not pic:
            refers.append((sid, said))
        if teach and vis in PHOTO_VISUALS and src and "assets/img/" in src:
            photos.append((sid, src, rec, html.unescape(a.get("data-title", "")), "\n".join(strip(x) for _, x in TEXT.findall(body))))
    got = sm.mix(seq)
    first = next((x["id"] for x in seq if x["teach"]), None)
    out = {"deck": str(deck), "module": cs.mid(script["module"]) if script.get("module") else deck.parent.parent.name, "teaching": got["n"],
           "shapes": {}, "kinds": {}, "mustfix": [], "notes": []}
    for x in seq:
        if x["teach"]:
            out["shapes"][x["cls"]] = out["shapes"].get(x["cls"], 0) + 1
            out["kinds"][x["kind"]] = out["kinds"].get(x["kind"], 0) + 1
    shape_why, vis_why = str(script.get("shape_why") or "").strip(), str(script.get("visuals_why") or "").strip()
    put = lambda why, text: (out["notes"] if why else out["mustfix"]).append(text + (" - kept: " + why if why else ""))
    if got["cap"]:
        cls, ids, share = got["cap"]
        fits = []
        for sid in ids:
            s = by.get(sid)
            fit = cs.promoted_fit(script, s, cls) if s and cs.plain_slide(s, sheet.get(sid) or {}) else None
            if fit:
                fits.append("%s fits %s" % (sid, fit[0]))
        put(shape_why, "shapes: %d of %d teaching slides are %s (%d %%; at most %d %%): %s%s" % (
            len(ids), got["n"], cls, round(100 * share), round(100 * sm.SHAPES["max_share"]), " ".join(ids),
            ("; their words fit: " + ", ".join(fits)) if fits else "; none fits another template as written - build some "
            "another way that keeps its picture (the picture across the slide, a photograph as the ground, two pictures "
            "side by side, three blocks beside the picture)"))
    if got["neighbours"]:
        put(shape_why, "neighbours of one shape: " + ", ".join("%s+%s (%s)" % p for p in got["neighbours"]))
    if got["kinds"]:
        put(vis_why, "kinds of visual: %d (%s) on %d teaching slides - at least %d" % (
            len(got["kinds"]), ", ".join(got["kinds"]), got["n"], sm.SHAPES["kinds"]["kinds_min"]))
    if got["kind_pairs"]:
        put(vis_why, "neighbours of one kind and shape: " + ", ".join("%s+%s (%s, %s)" % p for p in got["kind_pairs"]))
    # variety is never bought by taking a picture away: no "why" keeps these
    if got["text_only"]:
        ids, share = got["text_only"]
        out["mustfix"].append("no picture on %d of %d teaching slides (%d %%; at most %d %%): %s" % (
            len(ids), got["n"], round(100 * share), round(100 * sm.SHAPES["text_only_max_share"]), " ".join(ids)))
    if got["text_pairs"]:
        out["mustfix"].append("two teaching slides in a row with no picture: " + ", ".join("%s+%s" % p for p in got["text_pairs"]))
    for sid, said in refers:
        out["mustfix"].append("%s says \"%s\" and has no picture" % (sid, said))
    for sid, src, rec, title, text in photos:
        s = by.get(sid) or {}
        why = sm.photo_topic(rec, title, text, cs.picture_of(s)["shows"] if s else "", sid == first)
        name = src.split("/")[-1]
        if why == "no_shows":
            out["mustfix"].append("photo topic: %s %s has no \"shows\" in its _photo_meta.json%s" % (
                sid, name, " - it opens the module" if sid == first else ""))
        elif why == "off_topic":
            out["mustfix"].append("photo topic: %s %s shows \"%s\" - not a word of the slide%s" % (
                sid, name, sm.shows_of(rec), "'s title or words; it opens the module" if sid == first else ""))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("target")
    ap.add_argument("--json", metavar="FILE", help="write every module's result here")
    a = ap.parse_args(argv)
    found = decks(a.target)
    if not found:
        print("check_slide_mix: no deck under %s" % a.target)
        return 2
    res = [check_deck(d) for d in found]
    for r in res:
        most = lambda d: ", ".join("%d %s" % (k, t) for t, k in sorted(d.items(), key=lambda p: (-p[1], p[0])))
        print("%s  %s  %d teaching slides  shapes: %s  kinds: %s" % (
            "FAIL" if r["mustfix"] else "PASS", r["module"], r["teaching"], most(r["shapes"]), most(r["kinds"])))
        for x in r["mustfix"]:
            print("    MUST-FIX  " + x)
        for x in r["notes"]:
            print("    note      " + x)
    if a.json:
        io.open(a.json, "w", encoding="utf-8").write(json.dumps(res, ensure_ascii=False, indent=1))
    return 1 if any(r["mustfix"] for r in res) else 0


if __name__ == "__main__":
    sys.exit(main())
