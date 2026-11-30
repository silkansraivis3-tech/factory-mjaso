#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""A built course scored against the gold standard (L77, knowledge/gold-standard.json, docs/GOLD_STANDARD.md).

    gold_standard.py score <course> [--module 3] [--json]     one line per item and module: MET, MISSED or n/a

It reads what the trainee and the room actually get: each module's built deck (modules/moduleNN/presentation/
index.html - every slide's template, variant, kind of visual, minutes and active minutes, and the 2D figure's form) and
the module's content script (working_claude/script/MNN.json - the questions and activities). Nothing is written.

    slides   shape share (missed when met only by slides with no picture), picture share, largely empty slides (the
             last build's compose audit), same shape on neighbours, kinds of visual, same kind and form on neighbours,
             2D form share
    tasks    families per set, basic questions per self-check, re-asking an earlier module, choice options, feedback
             on every wrong option
    class    active share of the deck's minutes, a debrief on every activity

The slides and visuals of a module are scored only when its last build passed (_build/MNN_last.json) and its walk
review is signed for the deck as it is now (walk_review.py verify); otherwise they print "not scored", never a number.

Exit 0 when every item is met or n/a and every module was scored, 1 when one is missed or not scored, 2 when there is no
built module to score.
Standard library only."""
from __future__ import annotations

import argparse
import glob
import io
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
KNOW = os.path.join(os.path.dirname(HERE), "knowledge")
sys.path.insert(0, HERE)
import content_script as cs  # noqa: E402  - a question's wrong choices, the same as the script check reads them
slide_mix = cs.slide_mix     # a slide's shape class and what is a teaching slide (layout-templates.json "shapes")
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), "course-module-ux", "measure", "scripts"))
import walk_review  # noqa: E402  - is the module's walk review signed for the deck as it is now
GS = json.load(io.open(os.path.join(KNOW, "gold-standard.json"), encoding="utf-8"))
MECH = json.load(io.open(os.path.join(KNOW, "media-and-tasks.json"), encoding="utf-8"))["mechanics"]
QUESTION_KINDS = ("self-check", "module-check")
ALL_OF = re.compile(r"\b(all|none) of the above\b", re.I)


def family(m):
    return (MECH.get(m) or {}).get("family") or m


# ------------------------------------------------------------------ what the deck shows
SECTION = re.compile(r'<section class="slide[^"]*"([^>]*)>(.*?)(?=<section class="slide|\Z)', re.S)


def attr(tag, name):
    m = re.search(r'\b%s="([^"]*)"' % re.escape(name), tag)
    return m.group(1) if m else ""


def deck_slides(html):
    """[{id, title, template, variant, visual, pic, mins, active, form}] in deck order"""
    out = []
    for tag, body in SECTION.findall(html):
        t = re.search(r'data-template="([^".]+)', body) or re.search(r'data-template="([^".]+)', tag)
        v = re.search(r'data-variant="([^"]+)"', body) or re.search(r'data-variant="([^"]+)"', tag)
        f = re.search(r'"form"\s*:\s*"([a-z_]+)"', body)
        out.append({"id": attr(tag, "id"), "title": attr(tag, "data-title"), "template": t.group(1) if t else "",
                    "variant": v.group(1) if v else "", "visual": attr(tag, "data-visual"), "form": f.group(1) if f else "",
                    "pic": bool(slide_mix.PICTURE.search(body)),
                    "mins": float(attr(tag, "data-mins") or 0), "active": float(attr(tag, "data-active") or 0)})
    return out


# ------------------------------------------------------------------ is the module ready to be scored
def build_dir(course):
    return os.path.join(course, "working_claude", "_build")


def gate(course, label):
    """"" when the module's last build passed and its walk review is signed for the deck as it is now; else why not, in
    a few words. A failing or unreviewed draft is never given a number for its slides (IT 2.150 TEST: 93 % on decks the
    owner rejected)"""
    why = []
    try:
        last = json.load(io.open(os.path.join(build_dir(course), "%s_last.json" % label), encoding="utf-8"))
        if last.get("fails"):
            why.append("build failed (%s)" % ", ".join(str(x) for x in last["fails"][:3]))
    except (OSError, ValueError):
        why.append("never built with build_module.py")
    try:
        ok, state, _ = walk_review.verify(course, "final" if label == "FINAL" else str(module_no(label)))
    except Exception as e:                 # a course the walk review cannot read: not reviewed
        ok, state = False, type(e).__name__
    if not ok:
        why.append("not reviewed (walk review %s)" % state)
    return "; ".join(why)


# the compose audit's findings that mean a large part of a teaching slide is empty (course-module-ux audit_compose.js)
EMPTY = re.compile(r"half of this screen holds under|an empty band of|content weight sits at y=(0\.[0-2]\d*|0\.[89]\d*|0\.7\d*)")
SCREEN_LINE = re.compile(r"^\s*screen \d+ [A-Z]+ - (.+?): (.*)$")


def empty_slides(course, label, slides):
    """[slide id] - teaching slides the last build's compose audit found with a large empty part (_build/MNN_build.log)"""
    try:
        log = io.open(os.path.join(build_dir(course), "%s_build.log" % label), encoding="utf-8", errors="replace").read()
    except OSError:
        return None
    titles = [(html_unescape(s["title"]), s["id"]) for s in teaching(slides) if s["title"]]
    out = []
    for line in log.splitlines():
        m = SCREEN_LINE.match(line)
        if not m or not EMPTY.search(m.group(2)):
            continue
        sid = next((i for t, i in titles if m.group(1).startswith(t) or t.startswith(m.group(1))), None)
        if sid and sid not in out:
            out.append(sid)
    return out


def html_unescape(s):
    import html
    return html.unescape(s or "")


def shape(s):
    """the slide's shape class, from its blueprint's grid - the one the script check and the deck check use"""
    return slide_mix.shape_class(s["template"], s["variant"])


def kind(s):
    vk = GS["visual_kinds"]
    if s["template"] in vk["by_template"]:
        return vk["by_template"][s["template"]]
    return vk.get(s["visual"], vk["_default"])


def teaching(slides):
    return [s for s in slides if slide_mix.teaching(s["template"])]


def neighbours(slides):
    """[(a, b)] two teaching slides one after the other in the deck - a task launch or recap between them parts them"""
    return [(a, b) for a, b in zip(slides, slides[1:]) if slide_mix.teaching(a["template"]) and slide_mix.teaching(b["template"])]


# ------------------------------------------------------------------ the items
def item(key, met, says, detail):
    return {"item": key, "met": met, "says": says, "detail": detail}


def slide_items(slides, empty=None):
    """the slide and visual items; empty: the teaching slides the last build's compose audit found largely empty, or None
    when there is no build log"""
    R, out = GS["slides"], []
    teach = teaching(slides)
    if not teach:
        return [item("slides", None, "no teaching slides", "")]
    shapes = [shape(s) for s in teach]
    top = max(set(shapes), key=shapes.count)
    share = shapes.count(top) / float(len(shapes))
    met, detail = share <= R["shape_max_share"]["value"], "%s on %d of %d teaching slides (%d %%)" % (
        top, shapes.count(top), len(shapes), round(100 * share))
    pics = [shape(s) for s in teach if s["pic"]]
    if met and pics:
        # met only because slides were built with no picture: among the slides with one, a shape is still over the cap
        ptop = max(set(pics), key=pics.count)
        psh = pics.count(ptop) / float(len(pics))
        if psh > R["shape_max_share"]["value"] and len(pics) < len(teach):
            met, detail = False, ("met only by text-only slides: of the %d teaching slides with a picture, %d are %s (%d %%); "
                                  "%d have no picture" % (len(pics), pics.count(ptop), ptop, round(100 * psh), len(teach) - len(pics)))
    out.append(item("shape_share", met, R["shape_max_share"]["says"], detail))
    P = R["picture_share"]
    with_pic = sum(1 for s in teach if s["pic"])
    bare = [s["id"] for s in teach if not s["pic"]]
    out.append(item("picture_share", with_pic >= P["value"] * len(teach), P["says"],
                    "%d of %d teaching slides have a picture (%d %%)%s" % (with_pic, len(teach), round(100.0 * with_pic / len(teach)),
                                                                          ("; none on: " + ", ".join(bare[:8])) if bare else "")))
    E = R["empty_slides"]
    if empty is None:
        out.append(item("empty_slides", None, E["says"], "no build log with the compose audit"))
    else:
        out.append(item("empty_slides", len(empty) <= E["value"], E["says"],
                        "%d teaching slide(s) largely empty%s" % (len(empty), (": " + ", ".join(empty[:8])) if empty else "")))
    pairs = neighbours(slides)
    rep = [b["id"] for a, b in pairs if shape(a) and shape(a) == shape(b)]
    out.append(item("same_shape_neighbours", len(rep) <= R["same_shape_neighbours"]["value"], R["same_shape_neighbours"]["says"],
                    "%d repeat(s)%s" % (len(rep), (": " + ", ".join(rep[:8])) if rep else "")))
    kinds = [kind(s) for s in teach]
    real = set(k for k in kinds if k != "none")
    if len(teach) >= R["visual_kinds_min"]["min_slides"]:
        out.append(item("visual_kinds", len(real) >= R["visual_kinds_min"]["value"], R["visual_kinds_min"]["says"],
                        "%d kind(s): %s" % (len(real), ", ".join(sorted(real)))))
    else:
        out.append(item("visual_kinds", None, R["visual_kinds_min"]["says"], "fewer than %d teaching slides" % R["visual_kinds_min"]["min_slides"]))
    # a form is an n2d figure's: two photographs in a row have no form to repeat (the shape item sees them)
    kf = lambda s: (kind(s), s["form"])
    rep = [b["id"] for a, b in pairs if kf(a) == kf(b) and kind(b) != "none" and b["form"]]
    out.append(item("same_kind_form_neighbours", len(rep) <= R["same_kind_form_neighbours"]["value"], R["same_kind_form_neighbours"]["says"],
                    "%d repeat(s)%s" % (len(rep), (": " + ", ".join(rep[:8])) if rep else "")))
    forms = [s["form"] for s in slides if s["form"]]
    if len(forms) >= R["figure_form_max_share"]["min_figures"]:
        f = max(set(forms), key=forms.count)
        sh = forms.count(f) / float(len(forms))
        out.append(item("figure_form_share", sh <= R["figure_form_max_share"]["value"], R["figure_form_max_share"]["says"],
                        "%s on %d of %d figures (%d %%)" % (f, forms.count(f), len(forms), round(100 * sh))))
    else:
        out.append(item("figure_form_share", None, R["figure_form_max_share"]["says"], "%d n2d figure(s)" % len(forms)))
    return out


def options_of(q):
    if isinstance(q.get("options"), list):
        return [str(x) for x in q["options"]]
    lines = [x for x in str(q.get("answer") or "").split("\n") if x.strip()]
    return [x.rstrip("*").strip() for x in lines] if lines and "=>" not in lines[0] and "|" not in lines[0] and ":" not in lines[0] else []


def per_option_feedback(q):
    """every wrong option explained; a task that only places things has no wrong option - its "brief" is what the script
    check asks of it (content_script t_no_brief)"""
    if not cs.wrong_choices(q) and str(q.get("brief") or "").strip():
        return True
    fb = q.get("feedback")
    return bool(q.get("wrong")) or isinstance(fb, (list, dict)) or isinstance(q.get("why"), (list, dict)) \
        or isinstance(q.get("option_feedback"), (list, dict))


def module_no(m):
    n = re.findall(r"\d+", str(m or ""))
    return int(n[0]) if n else None


def task_items(script):
    T, out = GS["tasks"], []
    qs = [s for s in script.get("screens", []) if s.get("kind") in QUESTION_KINDS]
    if not qs:
        return [item("tasks", None, "no trainee questions in this module", "")]
    me = module_no(script.get("module"))
    sets, first_group = {}, next((q.get("group") for q in qs if q.get("group")), None)
    for q in qs:
        if q.get("group") and q.get("group") != first_group:
            continue                                         # a question in two group versions counts once
        sets.setdefault(q.get("set") or q["kind"], []).append(q)
    few, many_basic, no_reask = [], [], []
    for name, set_qs in sets.items():
        mech = [q.get("mechanic") or q.get("type") for q in set_qs]
        if len(set_qs) >= T["families_min_per_set"]["min_questions"] and len(set(family(m) for m in mech)) < T["families_min_per_set"]["value"]:
            few.append(name)
        if set_qs[0]["kind"] == "self-check" and sum(1 for m in mech if m in GS["basic_mechanics"]) > T["basic_max_per_self_check"]["value"]:
            many_basic.append(name)
        if me and me >= T["reask_per_set"]["from_module"]:
            back = [q for q in set_qs if q.get("from_module") or any(module_no(str(t).split(".")[0]) not in (None, me)
                                                                    for t in ([q.get("sub_ilo")] if not isinstance(q.get("sub_ilo"), list) else q["sub_ilo"]))]
            if len(back) < T["reask_per_set"]["value"]:
                no_reask.append(name)
    out.append(item("families_per_set", not few, T["families_min_per_set"]["says"], ("set(s) below: " + ", ".join(few)) if few else "%d set(s) checked" % len(sets)))
    out.append(item("basic_per_self_check", not many_basic, T["basic_max_per_self_check"]["says"], ("over: " + ", ".join(many_basic)) if many_basic else "ok"))
    if me and me >= T["reask_per_set"]["from_module"]:
        out.append(item("reask_earlier_module", not no_reask, T["reask_per_set"]["says"], ("no look back in: " + ", ".join(no_reask)) if no_reask else "every set looks back"))
    else:
        out.append(item("reask_earlier_module", None, T["reask_per_set"]["says"], "the first module"))
    choice = [q for q in qs if (q.get("mechanic") or q.get("type")) in ("single_choice", "multi_select", "choose_and_justify")]
    bad = [q["id"] for q in choice if not (T["choice_options"]["min"] <= len(options_of(q)) <= T["choice_options"]["max"])
           or any(ALL_OF.search(o) for o in options_of(q))]
    out.append(item("choice_options", not bad if choice else None, T["choice_options"]["says"],
                    ("outside 3-4 options or 'all / none of the above': " + ", ".join(bad)) if bad else "%d choice question(s)" % len(choice)))
    with_fb = sum(1 for q in qs if per_option_feedback(q))
    share = with_fb / float(len(qs))
    place = sum(1 for q in qs if not cs.wrong_choices(q))
    out.append(item("feedback_every_wrong_option", share >= T["option_feedback_share"]["value"], T["option_feedback_share"]["says"],
                    "%d of %d questions explain each wrong option%s" % (with_fb, len(qs), (
                        " (%d place-only task(s) - match, sort, order, fill the table - have no wrong option: their "
                        "\"brief\" counts)" % place) if place else "")))
    return out


def class_items(slides, script):
    C, out = GS["class"], []
    mins = sum(s["mins"] for s in slides)
    act = sum(s["active"] for s in slides)
    if mins:
        out.append(item("active_share", act / mins >= C["active_share_min"]["value"], C["active_share_min"]["says"],
                        "%d of %d minutes active (%d %%)" % (act, mins, round(100 * act / mins))))
    acts = [s for s in script.get("screens", []) if s.get("kind") == "activity"]
    if acts:
        deb = [s for s in acts if s.get("debrief") or re.search(r"\bdebrief", str(s.get("notes") or "") + str(s.get("text") or ""), re.I)]
        out.append(item("debrief_every_activity", len(deb) == len(acts), C["debrief_every_activity"]["says"],
                        "%d of %d activities have a debrief" % (len(deb), len(acts))))
    else:
        out.append(item("debrief_every_activity", None, C["debrief_every_activity"]["says"], "no activity screens"))
    return out


# ------------------------------------------------------------------ the course
def modules(course):
    """[(label, deck path, script dict)] - module folders in order; the script is MNN.json, else FINAL.json"""
    sdir = os.path.join(course, "working_claude", "script")
    out = []
    for d in sorted(glob.glob(os.path.join(course, "modules", "module[0-9]*"))):
        deck = os.path.join(d, "presentation", "index.html")
        if not os.path.isfile(deck):
            continue
        n = module_no(os.path.basename(d))
        p = os.path.join(sdir, "M%02d.json" % n)
        if not os.path.isfile(p):
            p = os.path.join(sdir, "FINAL.json")
        script = json.load(io.open(p, encoding="utf-8")) if os.path.isfile(p) else {}
        label = os.path.splitext(os.path.basename(p))[0] if os.path.isfile(p) else "M%02d" % n
        out.append((label, deck, script))
    return out


def score(course, only=None):
    res = []
    for label, deck, script in modules(course):
        if only and label.lstrip("M0") != str(only).lstrip("M0") and label != str(only):
            continue
        slides = deck_slides(io.open(deck, encoding="utf-8").read())
        no = gate(course, label)
        if no:                           # slides and visuals are scored only on a passed, reviewed build
            looks = [item("slides", None, "not scored: " + no, "not scored: " + no)]
        else:
            looks = slide_items(slides, empty_slides(course, label, slides))
        res.append({"module": label, "scored": not no, "items": looks + task_items(script) + class_items(slides, script)})
    return res


def main(argv=None):
    ap = argparse.ArgumentParser(description="a built course scored against the gold standard (L77)")
    ap.add_argument("cmd", choices=("score",))
    ap.add_argument("course")
    ap.add_argument("--module")
    ap.add_argument("--json", action="store_true")
    o = ap.parse_args(argv)
    course = o.course if os.path.basename(os.path.normpath(o.course)) == "course" or not os.path.isdir(os.path.join(o.course, "course")) else os.path.join(o.course, "course")
    res = score(course, o.module)
    if not res:
        print("gold_standard: no built module in %s" % course)
        return 2
    if o.json:
        print(json.dumps(res, ensure_ascii=False, indent=1))
    else:
        for m in res:
            print("\n%s" % m["module"])
            for it in m["items"]:
                print("  %-7s %-28s %s" % ({True: "MET", False: "MISSED", None: "n/a"}[it["met"]], it["item"], it["detail"]))
        tot = [it for m in res for it in m["items"] if it["met"] is not None]
        met = sum(1 for it in tot if it["met"])
        unscored = [m["module"] for m in res if not m.get("scored", True)]
        if unscored:                     # no headline number while slides are unscored: it would read as the course's
            print("\nGold standard: not scored - the slides and visuals of %d module(s) (%s) wait for a passed build and a "
                  "signed walk review. Tasks and class so far: %d of %d items met" % (len(unscored), ", ".join(unscored), met, len(tot)))
        else:
            print("\nGold standard: %d of %d items met (%d %%)" % (met, len(tot), round(100.0 * met / len(tot)) if tot else 0))
    return 0 if all(it["met"] is not False for m in res for it in m["items"]) and all(m.get("scored", True) for m in res) else 1


if __name__ == "__main__":
    sys.exit(main())
