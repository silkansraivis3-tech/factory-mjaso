#!/usr/bin/env python
"""slide_mix - what the eye sees of a module's slides: each slide's shape class (from its blueprint's grid), the kind of
visual it shows, and whether a photograph shows the slide's topic. Pure functions; the script check
(course-factory content_script.mix_findings), the compiler and the deck check (course-module-ux check_slide_mix.py) word
and level what these find.

    slide_mix.py            print every blueprint variant's shape class

Rules and numbers: knowledge/layout-templates.json "shapes".
"""
from __future__ import annotations

import io
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from blueprints import BP, LAYOUTS, resolved  # noqa: E402

SHAPES = LAYOUTS["shapes"]
CLASSES = tuple(SHAPES["classes"])
PICTURE_KINDS = ("Picture", "3D")


def grid_class(bp):
    """the shape class of one blueprint, from its grid: where its picture slots sit against its words"""
    rows = [r.split() for r in bp.get("grid") or []]
    fill = bp.get("fill") or {}
    kind = lambda k: (fill.get(k) or ["", ""])[0]
    what = lambda k: (fill.get(k) or ["", ""])[1]
    slots = list(dict.fromkeys(c for r in rows for c in r if c != "."))
    # an Animation in the picture slot is the picture (a meter, a model); elsewhere it is a clock or a bar
    pics = [k for k in slots if kind(k) in PICTURE_KINDS or (kind(k) == "Animation" and k == "p")]
    if bp.get("bg"):
        return "picture-ground"
    if len(pics) >= 2 or any("figure_b" in what(k) for k in pics):
        return "pair"
    if any(kind(k) == "Info" and "cell" in what(k) for k in slots):
        return "table"
    if not pics:
        per_row = [len(set(r) - {"."}) for r in rows]
        if sum(1 for n in per_row if n >= 2) >= 2:
            return "cards"
        return "steps" if max(per_row or [0]) >= 3 else "text"
    p = pics[0]
    if any(all(c == p for c in r) for r in rows):
        return "picture-stage"
    beside = [k for k in slots if k not in pics and kind(k) in ("Text", "Info") and any(p in r and k in r for r in rows)]
    return "blocks-beside-picture" if len(beside) >= 3 else "words-beside-picture"


def class_table():
    """{"template.variant": shape class} for every slide blueprint"""
    pool = BP["slides"]
    return {b["id"]: grid_class(resolved(b, pool)) for b in pool}


CLASS_OF = class_table()


def shape_class(tid, variant):
    """the shape class of a built or planned slide; "" for one with no blueprint (a task screen)"""
    tid = (tid or "").split(".v")[0]
    if "%s.%s" % (tid, variant) in CLASS_OF:
        return CLASS_OF["%s.%s" % (tid, variant)]
    first = next((v for k, v in CLASS_OF.items() if k.split(".")[0] == tid), "")
    return first


def template_class(tid, picture=True):
    """the class a template is built in: its first variant with a picture, or its first with none"""
    ids = [k for k in CLASS_OF if k.split(".")[0] == tid]
    want = [k for k in ids if ("text-only" in k) != picture] or ids
    return CLASS_OF[want[0]] if want else ""


# ------------------------------------------------------------------ the kind of visual
KINDS = ("photo", "screen", "figure", "chart", "table", "cards", "pair", "annotated", "3d", "video", "none")
SCREEN_WORDS = re.compile(r"\b(screenshots?|documents?|forms?|reports?|e-?mails?|inbox|spreadsheets?|dialog|message|"
                          r"certificates?|log ?book|web ?page|window)\b", re.I)
DRAWN = ("technical_drawing", "schematic", "cutaway", "comparison", "step_animation", "flow_animation",
         "process_animation", "interactive_diagram", "figure", "drawing", "diagram")


def visual_kind(visual, cls="", src="", shows=""):
    """one of KINDS: the slide's planned or built visual kind (media-and-tasks.json visual_kinds, or a picture slot kind),
    its shape class, and the photograph's file and recorded "shows" when it has one"""
    v = (visual or "").strip().lower()
    shows = ", ".join(str(x) for x in shows) if isinstance(shows, list) else str(shows or "")
    if cls in ("table", "cards", "pair"):
        return cls
    if v.startswith("model_3d") or v == "3d":
        return "3d"
    if v.startswith("video"):
        return "video"
    if v == "annotated_photo":
        return "annotated"
    if v == "chart":
        return "chart"
    if v in ("photo", "photo_to_take", "ai_illustration", "real_photo"):
        if (src or "").lower().endswith((".png", ".svg")) or SCREEN_WORDS.search(shows or ""):
            return "screen"
        return "photo"
    if v in ("screen", "document"):
        return "screen"
    if v in DRAWN:
        return "figure"
    return "none" if v in ("", "none") else "figure"


# ------------------------------------------------------------------ does the photograph show the topic
STOP = set("""a an and are as at be been but by can do does for from has have how if in into is it its of on one or our
so than that the their them then there these they this those to two up was we were what when where which who why will
with you your about after all also any before between both each every here just more most must not now only other out
over same should some such through under very while would three four five lines line slide slides today use used using
way ways""".split())


def key_words(*texts):
    """the content words of some text, lower case and stemmed lightly (plural, -ing, -ed), three letters or more"""
    out = set()
    for t in texts:
        for w in re.findall(r"[^\W\d_]{3,}", str(t or "").lower()):
            if w in STOP:
                continue
            for end in ("ing", "ies", "es", "ed", "s"):
                if w.endswith(end) and len(w) - len(end) >= 3:
                    w = w[:-len(end)] + ("y" if end == "ies" else "")
                    break
            out.add(w)
    return out


def photo_topic(meta, title, text, shows="", first=False):
    """None when the photograph's recorded "shows" shares a key word with the slide's title and words, or with what the
    script says its picture shows (picture.shows); else "no_shows" (nothing recorded) or "off_topic". The module's first
    slide is the topic's own picture: its photograph must share a word with the slide's title or words"""
    rec = (meta or {}).get("shows") or ""
    rec = ", ".join(str(x) for x in rec) if isinstance(rec, list) else str(rec).strip()     # a list of names, or words
    if not rec:
        return "no_shows"
    got = key_words(rec)
    if got & key_words(title, text):
        return None
    if not first and got & key_words(shows):
        return None
    return "off_topic"


# ------------------------------------------------------------------ a module's mix
def mix(seq, rules=None):
    """seq: the module's screens in order, each {"id", "teach": bool, "cls", "kind"}. What the mix rules find:
    {"cap": (class, [ids], share) or None, "neighbours": [(id, id, class)], "kinds": [kind, ...] when too few else [],
     "kind_pairs": [(id, id, kind, class)], "n": teaching slides}"""
    R = dict(SHAPES, **(rules or {}))
    K = dict(SHAPES["kinds"], **((rules or {}).get("kinds") or {}))
    teach = [x for x in seq if x.get("teach")]
    out = {"cap": None, "neighbours": [], "kinds": [], "kind_pairs": [], "n": len(teach)}
    if len(teach) >= R["min_slides"]:
        count = {}
        for x in teach:
            count.setdefault(x.get("cls") or "", []).append(x["id"])
        cls, ids = max(count.items(), key=lambda p: len(p[1]))
        if cls and len(ids) > R["max_share"] * len(teach):
            out["cap"] = (cls, ids, len(ids) / float(len(teach)))
    for a, b in zip(seq, seq[1:]):
        if not (a.get("teach") and b.get("teach")):
            continue
        if a.get("cls") and a["cls"] == b.get("cls"):
            out["neighbours"].append((a["id"], b["id"], a["cls"]))
            if a.get("kind") and a["kind"] == b.get("kind"):
                out["kind_pairs"].append((a["id"], b["id"], a["kind"], a["cls"]))
    kinds = sorted({x.get("kind") or "none" for x in teach})
    if len(teach) >= K["kinds_from"] and len(kinds) < K["kinds_min"]:
        out["kinds"] = kinds
    return out


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    by = {}
    for k, v in CLASS_OF.items():
        by.setdefault(v, []).append(k)
    for c in CLASSES:
        print("%-22s %2d  %s" % (c, len(by.get(c, [])), ", ".join(by.get(c, []))))
    return 0


if __name__ == "__main__":
    sys.exit(main())
