#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""A built course scored against the gold standard (L77, knowledge/gold-standard.json, docs/GOLD_STANDARD.md).

    gold_standard.py score <course> [--module 3] [--json]     one line per item and module: MET, MISSED or n/a

It reads what the trainee and the room actually get: each module's built deck (modules/moduleNN/presentation/
index.html - every slide's template, variant, kind of visual, minutes and active minutes, and the 2D figure's form) and
the module's content script (working_claude/script/MNN.json - the questions and activities). Nothing is written.

    slides   shape share, same shape on neighbours, kinds of visual, same kind and form on neighbours, 2D form share
    tasks    families per set, basic questions per self-check, re-asking an earlier module, choice options, feedback
             on every wrong option
    class    active share of the deck's minutes, a debrief on every activity

Exit 0 when every item is met or n/a, 1 when one is missed, 2 when there is no built module to score.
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
    """[{id, template, variant, visual, mins, active, form}] in deck order"""
    out = []
    for tag, body in SECTION.findall(html):
        t = re.search(r'data-template="([^".]+)', body) or re.search(r'data-template="([^".]+)', tag)
        v = re.search(r'data-variant="([^"]+)"', body) or re.search(r'data-variant="([^"]+)"', tag)
        f = re.search(r'"form"\s*:\s*"([a-z_]+)"', body)
        out.append({"id": attr(tag, "id"), "template": t.group(1) if t else "", "variant": v.group(1) if v else "",
                    "visual": attr(tag, "data-visual"), "form": f.group(1) if f else "",
                    "mins": float(attr(tag, "data-mins") or 0), "active": float(attr(tag, "data-active") or 0)})
    return out


def shape(s):
    sh = GS["shapes"]
    return sh["variant"].get(s["variant"]) or sh["template"].get(s["template"]) or "words beside picture"


def kind(s):
    vk = GS["visual_kinds"]
    if s["template"] in vk["by_template"]:
        return vk["by_template"][s["template"]]
    return vk.get(s["visual"], vk["_default"])


def teaching(slides):
    return [s for s in slides if s["template"] and s["template"] not in GS["not_teaching_templates"]]


# ------------------------------------------------------------------ the items
def item(key, met, says, detail):
    return {"item": key, "met": met, "says": says, "detail": detail}


def slide_items(slides):
    R, out = GS["slides"], []
    teach = teaching(slides)
    if not teach:
        return [item("slides", None, "no teaching slides", "")]
    shapes = [shape(s) for s in teach]
    top = max(set(shapes), key=shapes.count)
    share = shapes.count(top) / float(len(shapes))
    out.append(item("shape_share", share <= R["shape_max_share"]["value"], R["shape_max_share"]["says"],
                    "%s on %d of %d teaching slides (%d %%)" % (top, shapes.count(top), len(shapes), round(100 * share))))
    rep = [teach[i]["id"] for i in range(1, len(teach)) if shapes[i] == shapes[i - 1]]
    out.append(item("same_shape_neighbours", len(rep) <= R["same_shape_neighbours"]["value"], R["same_shape_neighbours"]["says"],
                    "%d repeat(s)%s" % (len(rep), (": " + ", ".join(rep[:8])) if rep else "")))
    kinds = [kind(s) for s in teach]
    real = set(k for k in kinds if k != "none")
    if len(teach) >= R["visual_kinds_min"]["min_slides"]:
        out.append(item("visual_kinds", len(real) >= R["visual_kinds_min"]["value"], R["visual_kinds_min"]["says"],
                        "%d kind(s): %s" % (len(real), ", ".join(sorted(real)))))
    else:
        out.append(item("visual_kinds", None, R["visual_kinds_min"]["says"], "fewer than %d teaching slides" % R["visual_kinds_min"]["min_slides"]))
    kf = [(k, s["form"]) for k, s in zip(kinds, teach)]
    rep = [teach[i]["id"] for i in range(1, len(teach)) if kf[i] == kf[i - 1] and kf[i][0] != "none"]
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
    out.append(item("feedback_every_wrong_option", share >= T["option_feedback_share"]["value"], T["option_feedback_share"]["says"],
                    "%d of %d questions explain each wrong option" % (with_fb, len(qs))))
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
        res.append({"module": label, "items": slide_items(slides) + task_items(script) + class_items(slides, script)})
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
        print("\nGold standard: %d of %d items met (%d %%)" % (met, len(tot), round(100.0 * met / len(tot)) if tot else 0))
    return 0 if all(it["met"] is not False for m in res for it in m["items"]) else 1


if __name__ == "__main__":
    sys.exit(main())
