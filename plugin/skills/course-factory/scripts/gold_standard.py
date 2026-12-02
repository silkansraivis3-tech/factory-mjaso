#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""A built course scored against the gold standard (L77, knowledge/gold-standard.json, docs/GOLD_STANDARD.md).

    gold_standard.py score <course> [--module 3] [--json]     one line per item and module: MET, MISSED or n/a

The scorecard is a view of the rule registry (knowledge/rules.json), not a judge of its own: an item is met in a module
when none of its rules has a finding there, and those findings come from the same checks the writer and the build get -
the built deck through the deck check (course-module-ux check_slide_mix.deck_findings, the same words and levels as the
script check), the questions and activities through the script check (content_script.py). A rule only the scorecard
reads (the empty slides of the compose audit, the share of one figure form, the active share of class time) is in the
registry too, with its number. Nothing is written.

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
sys.path.insert(0, HERE)
import content_script as cs  # noqa: E402  - the script check: the questions' and activities' rules
import rules  # noqa: E402  - the rule registry
slide_mix = cs.slide_mix     # a slide's kind of visual, and what is a teaching slide
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), "course-module-ux", "measure", "scripts"))
import walk_review  # noqa: E402  - is the module's walk review signed for the deck as it is now
import check_slide_mix as csm  # noqa: E402  - the deck check: the built deck read once, judged by the registry's rules
QUESTION_KINDS = ("self-check", "module-check")
CHOICE = ("single_choice", "multi_select", "choose_and_justify")


# ------------------------------------------------------------------ what the deck shows
def deck_slides(html):
    """[{id, title, template, variant, visual, pic, mins, active, form, ...}] in deck order - the deck check's reading"""
    return [dict(x, template=x["tid"]) for x in csm.deck_seq(html)]


def shape(s):
    """the slide's layout as the deck check reads it - the one the script check uses too; a deck built before the
    layouts by its template's shape class"""
    return s.get("cls") or slide_mix.shape_class(s.get("template", ""), s.get("variant", ""))


def kind(s):
    """the slide's kind of visual, as the deck check reads it"""
    return slide_mix.visual_kind(s.get("visual", ""), shape(s), s.get("src", ""), slide_mix.shows_of(s.get("rec")))


def is_teaching(s):
    return s["teach"] if "teach" in s else slide_mix.teaching(s.get("template", ""))


def teaching(slides):
    return [s for s in slides if is_teaching(s)]


def neighbours(slides):
    """[(a, b)] two teaching slides one after the other in the deck - a task slide or recap between them parts them"""
    return [(a, b) for a, b in zip(slides, slides[1:]) if is_teaching(a) and is_teaching(b)]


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
    """[slide id] - teaching slides the last build's compose audit found with a large empty part (_build/MNN_build.log);
    the measure of g_empty_slides"""
    try:
        log = io.open(os.path.join(build_dir(course), "%s_build.log" % label), encoding="utf-8", errors="replace").read()
    except OSError:
        return None
    titles = [(s["title"], s["id"]) for s in teaching(slides) if s["title"]]
    out = []
    for line in log.splitlines():
        m = SCREEN_LINE.match(line)
        if not m or not EMPTY.search(m.group(2)):
            continue
        sid = next((i for t, i in titles if m.group(1).startswith(t) or t.startswith(m.group(1))), None)
        if sid and sid not in out:
            out.append(sid)
    return out


def module_no(m):
    n = re.findall(r"\d+", str(m or ""))
    return int(n[0]) if n else None


# ------------------------------------------------------------------ the rule results
VARIETY_TASKS = ("m_mix", "m_too_much_choice", "m_no_hands_on", "m_same_in_a_row", "m_module_mechanics", "t_family_run",
                 "t_family_share", "t_few_families")


def script_findings(course, script, built=None, build=None):
    """the script check's findings on the module's questions and activities: the theory check (choices, debriefs), the
    wrong choices' feedback, the look back and the simulator tasks; the task variety from the built task pages when the
    module has them (built: check_slide_mix.built_script), else from the script - the deck check's own reading"""
    if not script.get("screens"):
        return []
    found = [f for f in cs.theory_findings(script)[0] if f["rule"] not in VARIETY_TASKS] + cs.wrong_findings(course, script)
    try:
        earlier = cs.earlier_modules(course, script)
    except Exception:                       # a course the ILO map cannot be read from: the module's number decides
        earlier = None
    return (found + cs.look_back_check(script, earlier) + csm.task_checks(built or script) + cs.sim_findings(course, script, build)
            + cs.photo_task_findings(script))


def sim_course(course):
    try:
        sys.path.insert(0, os.path.join(os.path.dirname(HERE), "coverage", "scripts"))
        import sim_coverage
        return bool(sim_coverage.needed(course).get("needed"))
    except Exception:
        return False


def scorecard_findings(slides, course, label):
    """the findings of the rules only the scorecard reads (knowledge/rules.json severity "scorecard-only"), with whether
    each applies: {rule: (applies, [what breaks it], detail)}"""
    out = {}
    empty = empty_slides(course, label, slides)
    if empty is None:
        out["g_empty_slides"] = (False, [], "no build log with the compose audit")
    else:
        out["g_empty_slides"] = (True, empty, "%d teaching slide(s) largely empty%s" % (len(empty), (": " + ", ".join(empty[:8])) if empty else ""))
    fs = slide_mix.form_share([s["form"] for s in slides])
    if fs is None:
        out["g_figure_form_share"] = (False, [], "%d n2d figure(s)" % len([s for s in slides if s["form"]]))
    else:
        f, sh = fs
        over = sh > rules.limit("g_figure_form_share", "max_share")
        out["g_figure_form_share"] = (True, [f] if over else [], "%s on %d %% of the figures" % (f, round(100 * sh)))
    mins = sum(s["mins"] for s in slides)
    act = sum(s["active"] for s in slides)
    if mins:
        low = rules.below(act / mins, rules.limit("g_active_share", "min"))
        out["g_active_share"] = (True, ["%d %%" % round(100 * act / mins)] if low else [],
                                 "%d of %d minutes active (%d %%)" % (act, mins, round(100 * act / mins)))
    else:
        out["g_active_share"] = (False, [], "no minutes in the deck")
    return out


def applies(item, slides, script, course=None):
    """"" when a gold item has something to judge in this module, else why not - the item's scope, never its verdict"""
    if item == "simulator_tasks":
        if not any(s.get("kind") == "activity" for s in script.get("screens", [])):
            return "no activity screens"
        if not sim_course(course):
            return "the course has no simulator"
    teach = teaching(slides)
    qs = [s for s in script.get("screens", []) if s.get("kind") in QUESTION_KINDS]
    me = module_no(script.get("module"))
    if item in ("shape_share", "picture_share", "same_shape_neighbours", "same_kind_form_neighbours") and not teach:
        return "no teaching slides"
    if item == "visual_kinds" and len(teach) < rules.limit("t_visual_mix", "from"):
        return "fewer than %d teaching slides" % rules.limit("t_visual_mix", "from")
    if item in ("families_per_set", "basic_per_self_check", "feedback_every_wrong_option", "ways_of_answering", "task_runs") and not qs:
        return "no trainee questions in this module"
    if item == "reask_earlier_module" and not (qs and me and me >= rules.limit("t_no_look_back", "from_module")):
        return "the first module" if qs else "no trainee questions in this module"
    if item == "choice_options" and not [q for q in qs if cs.mech(q) in CHOICE]:
        return "no choice questions"
    if item == "photos_in_tasks" and not qs and not any(s.get("kind") == "activity" for s in script.get("screens", [])):
        return "no trainee questions or activities in this module"
    if item == "debrief_every_activity" and not any(s.get("kind") == "activity" for s in script.get("screens", [])):
        return "no activity screens"
    return ""


def item(key, met, says, detail):
    return {"item": key, "met": met, "says": says, "detail": detail}


def items_of(parts, slides, script, found, only_g, course=None):
    """the gold items of these parts, each met when none of its rules has a finding (an expert's exception is still a
    miss: the standard is not met, the expert accepted it)"""
    out = []
    for key, g in rules.gold_items():
        if g["part"] not in parts:
            continue
        why = applies(key, slides, script, course)
        g_rules = [r for r in g["rules"] if r in only_g]
        if g_rules:
            ok, broken, detail = only_g[g_rules[0]]
            out.append(item(key, (not broken) if ok else None, g["says"], detail))
            continue
        if why:
            out.append(item(key, None, g["says"], why))
            continue
        hits = [f for f in found if f["rule"] in g["rules"]]
        detail = "; ".join("%s%s: %s" % ("on the expert's list - " if f["level"] == rules.EXPERT else "", f["where"],
                                         cs.short(f["detail"], 140)) for f in hits[:4]) or "none of %s found" % ", ".join(g["rules"])
        out.append(item(key, not hits, g["says"], detail))
    return out


# ------------------------------------------------------------------ the course
def modules(course):
    """[(label, deck path, script dict, build sheet dict)] - module folders in order; the script is MNN.json, else FINAL.json"""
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
        bp = os.path.join(sdir, label + ".build.json")
        build = json.load(io.open(bp, encoding="utf-8")) if os.path.isfile(bp) else {}
        out.append((label, deck, script, build))
    return out


def score(course, only=None):
    res = []
    for label, deck, script, build in modules(course):
        if only and label.lstrip("M0") != str(only).lstrip("M0") and label != str(only):
            continue
        seq = csm.deck_seq(io.open(deck, encoding="utf-8").read(), csm.Path(deck))
        slides = [dict(x, template=x["tid"]) for x in seq]
        only_g = scorecard_findings(slides, course, label)
        built = csm.built_script(os.path.dirname(os.path.dirname(deck)), script) if script else None
        found = script_findings(course, script, built, build)
        no = gate(course, label)
        if no:                           # slides and visuals are scored only on a passed, reviewed build
            looks = [item("slides", None, "not scored: " + no, "not scored: " + no)]
        else:
            looks = items_of(("slides",), slides, script, csm.deck_findings(script, build.get("screens") or {}, seq), only_g)
        res.append({"module": label, "scored": not no,
                    "items": looks + items_of(("tasks", "class"), slides, script, found, only_g, course)})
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
