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
              at a picture ("look at", "the photograph") without one
  tasks       the built task pages (tasks\\*.html, assessment\\check.html): the ways of answering they build, in their
              order - the same task-variety rules as the script check (content_script.task_mix, variety_check)
Every rule, its number and its severity is the rule registry's (course-factory knowledge/rules.json), worded as the
script check words it (content_script.mix_verdicts). A writer's reason in the script ("shape_why", "visuals_why") does
not clear a rule: it is printed as EXPERT, for the course expert's sign-off. Exit code 1 when a must-fix is found, 0 when
none, 2 when no deck was found.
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


FORM = re.compile(r'"form"\s*:\s*"([a-z_]+)"')
FIG_BOX = re.compile(r'<div\b[^>]*\bclass="([^"]*\bfill fig\b[^"]*)"')


def figure_form(body):
    """the figure form a slide's picture has: a 2D kit figure's own "form", else - for an authored drawing - the tone of the
    panel it stands on ("svg-navy" / "svg-light"), so two slides of one panel in one kind of visual read as the same look
    (IGF Basic M01 s04, s07, s08b and s09 ran on one navy panel); "" when the slide has no drawing"""
    form = FORM.search(body)
    if form:
        return form.group(1)
    box = FIG_BOX.search(body)
    if box and re.search(r"<svg\b", body) and not re.search(r"data-kit(?:2d|3d)?=", body):
        return "svg-light" if "lt-light" in box.group(1).split() else "svg-navy"
    return ""


def deck_seq(page, deck=None):
    """the built deck's screens in order, as slide_mix.mix reads them - each {"id", "teach", "cls", "kind", "pic", "form",
    "tid", "variant", "title", "text", "src", "rec", "visual"}. The one reading of a built deck, for this check and the
    gold-standard scorecard"""
    seq = []
    for attrs, body in SECTION.findall(page):
        a = dict(ATTR.findall(attrs))
        for k in ("data-template", "data-variant"):        # a deck built before the section carried them: its first box
            if not a.get(k):
                m = re.search(r'\b%s="([^"]+)"' % k, body)
                a[k] = m.group(1) if m else ""
        tid = (a.get("data-template") or "").split(".v")[0]
        lay = re.search(r"\bL-([a-z-]+)", a.get("class", ""))
        lay = lay.group(1) if lay and lay.group(1) in cs.LAYOUTS else ""
        teach = lay not in ("task", "recap") if lay else sm.teaching(tid)
        img = IMG.search(body)
        src = img.group(1) if img else ""
        rec = photo_record(deck, src) if deck and src and "assets/img/" in src else {}
        cls = (lay or sm.shape_class(tid, a.get("data-variant", ""))) if teach else ""
        vis = a.get("data-visual", "")
        form = figure_form(body)
        seq.append({"id": a.get("data-script") or a.get("id") or "", "teach": teach, "cls": cls, "tid": tid,
                    "variant": a.get("data-variant", ""), "visual": vis, "src": src, "rec": rec,
                    "kind": sm.visual_kind(vis, cls, src, sm.shows_of(rec)) if teach else "", "pic": bool(sm.PICTURE.search(body)),
                    "form": form, "title": html.unescape(a.get("data-title", "")),
                    "text": "\n".join(strip(x) for _, x in TEXT.findall(body)), "mins": float(a.get("data-mins") or 0),
                    "active": float(a.get("data-active") or 0)})
    return seq


def deck_findings(script, sheet, seq):
    """the findings of the built deck, by rule (knowledge/rules.json) - the mix rules worded by content_script.mix_verdicts
    as the script check words them, a slide whose words point at a picture with none, and each photograph's topic"""
    by = {s.get("id"): s for s in script.get("screens", [])}

    def fit_of(sid, cls):
        s = by.get(sid)
        fit = cs.promoted_fit(script, s, cls) if s and cs.plain_slide(s, sheet.get(sid) or {}) else None
        return fit[0] if fit else None
    found = cs.mix_verdicts(script, sm.mix(seq), lambda sid: sid, fit_of)
    first = next((x["id"] for x in seq if x["teach"]), None)
    for x in seq:
        if not x["teach"]:
            continue
        said = sm.refers_to_picture(x["title"], x["text"])
        if said and not x["pic"]:
            found.append(cs.finding(script, None, "text", cs.RULED, "t_refers_to_picture", said=said))
            found[-1].update(screen=x["id"], where=x["id"])
        if x["visual"] in PHOTO_VISUALS and x["src"] and "assets/img/" in x["src"]:
            s = by.get(x["id"]) or {}
            why = sm.photo_topic(x["rec"], x["title"], x["text"], cs.picture_of(s)["shows"] if s else "", x["id"] == first)
            if why:
                kw = dict(slide=x["id"], name=x["src"].split("/")[-1], shows=sm.shows_of(x["rec"]),
                          first=" - it opens the module" if x["id"] == first else "")
                found.append(cs.finding(script, None, "", cs.RULED, "v_photo_topic", **kw))
                found[-1].update(screen=x["id"], where=x["id"])
                if why == "no_shows":
                    found[-1]["detail"] = cs.T(script, "v_photo_no_shows", **kw)
    return found


TASK_SCREEN = re.compile(r'<section\b[^>]*?\bdata-script="([^"]+)"[^>]*?\bdata-mech="([^"]+)"')
PAGE_CODE = re.compile(r'\bdata-code="([^"]+)"')
CODE_KIND = (("SC", "self-check"), ("TT", "self-check"), ("MC", "module-check"), ("FA", "final"))


def built_script(mdir, script):
    """the module's script with its questions as the built task pages show them - in their order, with the way of
    answering each page builds (tasks\\*.html, then assessment\\check.html) - or None when no task page was built"""
    pages = sorted(glob.glob(str(Path(mdir) / "tasks" / "*.html"))) + sorted(glob.glob(str(Path(mdir) / "assessment" / "*.html")))
    by = {s.get("id"): s for s in script.get("screens", [])}
    sets = {st["id"]: st["kind"] for st in cs.plan_of(script)[1]}
    qs = []
    for p in pages:
        page = io.open(p, encoding="utf-8").read()
        code = PAGE_CODE.search(page)
        code = code.group(1) if code else Path(p).stem.split("_")[0].upper()
        kind = sets.get(code) or next((k for pre, k in CODE_KIND if code.upper().startswith(pre)), "self-check")
        for qid, m in TASK_SCREEN.findall(page):
            qs.append(dict(by.get(qid) or {"id": qid}, id=qid, kind=kind, set=code, mechanic=m))
    if not qs:
        return None
    return dict(script, screens=[s for s in script.get("screens", []) if s.get("kind") not in cs.TASKS] + qs)


def task_checks(script):
    """the task-variety rules (knowledge/rules.json family "variety") on a script - the planned one or the built one -
    counted per group version as the script check counts them"""
    final = str(script.get("module")).lower() == "final"
    check = lambda sc: cs.task_verdicts(sc, cs.task_mix(cs.plan_of(sc)[1], final)) + cs.variety_check(sc)
    return cs.by_group(script, check(script), check)


def check_deck(deck):
    script, build = course_files(deck)
    seq = deck_seq(io.open(deck, encoding="utf-8").read(), deck)
    found = deck_findings(script, build.get("screens") or {}, seq)
    built = built_script(deck.parent.parent, script) if script else None
    if built:
        found += task_checks(built)
    out = {"deck": str(deck), "module": cs.mid(script["module"]) if script.get("module") else deck.parent.parent.name,
           "teaching": sum(1 for x in seq if x["teach"]), "shapes": {}, "kinds": {}, "findings": found,
           "mustfix": [f["detail"] for f in found if f["level"] == cs.FAIL],
           "expert": [f["detail"] for f in found if f["level"] == cs.EXPERT],
           "notes": [f["detail"] for f in found if f["level"] == cs.NOTE]}
    for x in seq:
        if x["teach"]:
            out["shapes"][x["cls"]] = out["shapes"].get(x["cls"], 0) + 1
            out["kinds"][x["kind"]] = out["kinds"].get(x["kind"], 0) + 1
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
        for x in r["expert"]:
            print("    EXPERT    " + x)
        for x in r["notes"]:
            print("    note      " + x)
    if a.json:
        io.open(a.json, "w", encoding="utf-8").write(json.dumps(res, ensure_ascii=False, indent=1))
    return 1 if any(r["mustfix"] for r in res) else 0


if __name__ == "__main__":
    sys.exit(main())
