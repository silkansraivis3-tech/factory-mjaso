#!/usr/bin/env python
"""slide_mix - what the eye sees of a module's slides: each slide's shape class (from its blueprint's grid), the kind of
visual it shows, and whether a photograph shows the slide's topic. Pure functions; the script check
(course-factory content_script.mix_findings), the compiler and the deck check (course-module-ux check_slide_mix.py) word
and level what these find.

    slide_mix.py                            print every blueprint variant's shape class
    slide_mix.py migrate-shows <course>     a course built before 2.148: every photograph record with a "seen" and no
                                            "shows" gets "shows" from its "seen" (the photo-topic check reads "seen" when
                                            "shows" is missing anyway; this writes it down)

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
sys.path.insert(0, os.path.join(os.path.dirname(SKILL), "course-factory", "scripts"))
import rules as registry  # noqa: E402  - the rules' numbers (course-factory knowledge/rules.json)

SHAPES = LAYOUTS["shapes"]
CLASSES = tuple(SHAPES["classes"])
NOT_TEACHING = tuple(SHAPES["not_teaching"])
PICTURE_KINDS = ("Picture", "3D")


def teaching(tid):
    """a built screen of this template is a teaching slide (layout-templates.json "shapes" not_teaching)"""
    tid = (tid or "").split(".v")[0]
    return bool(tid) and tid not in NOT_TEACHING


def built_teaching(kind, build_entry=None):
    """a script screen of this kind is built as a teaching slide: a slide (not the recap - the caller knows), or an
    activity with its own figure, which the compiler lays out like a teaching slide; an activity without one is a task
    launch"""
    return kind == "slide" or (kind == "activity" and bool((build_entry or {}).get("figure")))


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


def picture_carrying(tid):
    """the template is built with a picture on it in some variant (a text-only variant is not one)"""
    return any(k.split(".")[0] == tid and "text-only" not in k and v not in ("text", "steps", "cards")
               for k, v in CLASS_OF.items())


# a picture on a built slide: a figure box, a photograph, a drawing, a 3D or kit canvas
PICTURE = re.compile(r'class="fill fig|<img\b|data-n2d=|data-kit(?:2d|3d)?=|<svg\b|<canvas\b')

# words that point at a picture on the slide: such a slide must have one (IT M01 s04, "Look at the photograph" with none)
REFERS = re.compile(r"\blook at\b|\b(?:the|this|these) (?:photo(?:graph)?s?|pictures?|drawings?|diagrams?|images?|figures?|"
                    r"screenshots?)\b|\b(?:in|on) the (?:photo(?:graph)?|picture|drawing|diagram|image|screenshot)\b", re.I)


def refers_to_picture(*texts):
    """the words that point at a picture ("look at", "the photograph" ...), or "" when none does"""
    m = REFERS.search(" ".join(str(t or "") for t in texts))
    return m.group(0) if m else ""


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


def shows_of(meta):
    """what a photograph's record says it shows: its "shows", else the "seen" of a record written before "shows" existed"""
    return (meta or {}).get("shows") or (meta or {}).get("seen") or ""


def photo_topic(meta, title, text, shows="", first=False):
    """None when the photograph's recorded "shows" (or a legacy "seen") shares a key word with the slide's title and words,
    or with what the script says its picture shows (picture.shows); else "no_shows" (nothing recorded) or "off_topic". The
    module's first slide is the topic's own picture: its photograph must share a word with the slide's title or words"""
    rec = shows_of(meta)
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
def limits():
    """the mix rules' numbers, read through the rule registry (course-factory knowledge/rules.json)"""
    L = registry.limit
    return {"max_share": L("t_shape_cap", "max_share"), "min_slides": L("t_shape_cap", "min_slides"),
            "text_only_max_share": L("t_text_only_share", "max_share"),
            "kinds": {"kinds_min": L("t_visual_mix", "min"), "kinds_from": L("t_visual_mix", "from")}}


def mix(seq, rules=None):
    """seq: the module's screens in order, each {"id", "teach": bool, "cls", "kind", "pic": bool - a picture on it, "form":
    its 2D figure's form when known}. The one measure of the mix rules, for the script check, the deck check and the
    scorecard alike: {"cap": (class, [ids], share) or None, "neighbours": [(id, id, class)], "kinds": [kind, ...] when
    too few else [], "kind_pairs": [(id, id, kind, class or form)] - one kind in one shape, or one kind in one figure form,
    "text_only": ([ids], share) when over the share else None, "text_pairs": [(id, id)] two text-only neighbours,
    "n": teaching slides}"""
    base = limits()
    R = dict(base, **(rules or {}))
    K = dict(base["kinds"], **((rules or {}).get("kinds") or {}))
    teach = [x for x in seq if x.get("teach")]
    out = {"cap": None, "neighbours": [], "kinds": [], "kind_pairs": [], "text_only": None, "text_pairs": [], "n": len(teach)}
    bare = [x["id"] for x in teach if "pic" in x and not x["pic"]]
    if len(teach) >= R["min_slides"] and len(bare) > R["text_only_max_share"] * len(teach):
        out["text_only"] = (bare, len(bare) / float(len(teach)))
    for a, b in zip(seq, seq[1:]):
        if a.get("teach") and b.get("teach") and a["id"] in bare and b["id"] in bare:
            out["text_pairs"].append((a["id"], b["id"]))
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
        same_kind = a.get("kind") and a["kind"] == b.get("kind") and a["kind"] != "none"
        if a.get("cls") and a["cls"] == b.get("cls"):
            out["neighbours"].append((a["id"], b["id"], a["cls"]))
            if same_kind:
                out["kind_pairs"].append((a["id"], b["id"], a["kind"], a["cls"]))
        elif same_kind and a.get("form") and a["form"] == b.get("form"):
            out["kind_pairs"].append((a["id"], b["id"], a["kind"], a["form"]))
    kinds = sorted({x.get("kind") or "none" for x in teach})
    if len(teach) >= K["kinds_from"] and len(kinds) < K["kinds_min"]:
        out["kinds"] = kinds
    return out


def form_share(forms):
    """(the form, its share) of the 2D figure form used most among a module's figures, or None when there are fewer than
    the rule's min_figures"""
    forms = [f for f in forms if f]
    if len(forms) < registry.limit("g_figure_form_share", "min_figures"):
        return None
    f = max(set(forms), key=forms.count)
    return f, forms.count(f) / float(len(forms))


def migrate_shows(course):
    """every _photo_meta.json under the course: a record with "seen" and no "shows" gets "shows" from its "seen".
    -> [(file, [photo names])] of what was written"""
    import glob
    out = []
    for p in sorted(glob.glob(os.path.join(course, "**", "_photo_meta.json"), recursive=True)):
        try:
            d = json.load(io.open(p, encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if not isinstance(d, dict):
            continue
        done = [n for n, r in d.items() if isinstance(r, dict) and not r.get("shows") and str(r.get("seen") or "").strip()]
        for n in done:
            d[n]["shows"] = d[n]["seen"]
        if done:
            with io.open(p, "w", encoding="utf-8", newline="\n") as f:
                f.write(json.dumps(d, ensure_ascii=False, indent=1))
            out.append((p, done))
    return out


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if len(sys.argv) == 3 and sys.argv[1] == "migrate-shows":
        got = migrate_shows(sys.argv[2])
        for p, names in got:
            print("%s: \"shows\" written from \"seen\" for %d photograph(s)" % (p, len(names)))
        print("%d file(s) changed" % len(got))
        return 0
    by = {}
    for k, v in CLASS_OF.items():
        by.setdefault(v, []).append(k)
    for c in CLASSES:
        print("%-22s %2d  %s" % (c, len(by.get(c, [])), ", ".join(by.get(c, []))))
    return 0


if __name__ == "__main__":
    sys.exit(main())
