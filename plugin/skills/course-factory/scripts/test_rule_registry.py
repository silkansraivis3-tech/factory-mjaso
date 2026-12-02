#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Tests for the rule registry (knowledge/rules.json, rules.py): every rule is written once and every judge reads it from
there, and the script check, the deck check and the gold-standard scorecard give the same verdict on the same slides for
every rule they share."""
import io
import json
import os
import re
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import rules  # noqa: E402
import gold_standard as gs  # noqa: E402
cs, csm = gs.cs, gs.csm

FAILS = []


def check(name, ok, detail=""):
    print("  %-5s %s%s" % ("ok" if ok else "FAIL", name, "" if ok else "  -> %s" % (detail,)))
    if not ok:
        FAILS.append(name)


SRC = {n: io.open(os.path.join(HERE, n), encoding="utf-8").read() for n in ("content_script.py", "gold_standard.py")}
SRC["check_slide_mix.py"] = io.open(csm.__file__, encoding="utf-8").read()
SRC["slide_mix.py"] = io.open(cs.slide_mix.__file__, encoding="utf-8").read()
LABELS = json.load(io.open(os.path.join(rules.SKILL, "knowledge", "page-labels.json"), encoding="utf-8"))["en"]


def test_registry():
    print("about fifteen rules, each owning its finding codes; only the eight gates are must-fix")
    R, reg, C = rules.RULES, rules.REGISTRY, rules.CODES
    check("about fifteen rules (%d), owning %d codes" % (len(R), len(C)), 12 <= len(R) <= 18 and len(C) > len(R) * 3)
    bad = [k for k, r in R.items() if not (r.get("says") and r.get("severity") in ("must-fix", "note") and r.get("codes"))]
    check("every rule has its statement, its severity and its codes", not bad, bad)
    check("the registry holds the eight gates", sorted(reg["gates"]) == [str(i) for i in range(1, 9)], sorted(reg["gates"]))
    must = sorted(k for k, r in R.items() if r["severity"] == "must-fix")
    check("a rule is must-fix exactly when it is a gate - one rule a gate, gates 1-7 (8 is the package check)",
          must == sorted(k for k, r in R.items() if r.get("gate"))
          and sorted(r["gate"] for r in R.values() if r.get("gate")) == list(range(1, 8)), must)
    nums = [(k, n, ref) for k, e in C.items() for n, ref in (e.get("limits") or {}).items()
            if not (isinstance(ref, str) and ref.split(":")[0] in ("theory-rules.json", "layout-templates.json"))]
    check("every number a code names lives in the one numbers file (theory-rules.json; the layouts' own in "
          "layout-templates.json)", not nums, nums)
    lim = [(k, n) for k, e in C.items() for n in (e.get("limits") or {}) if not isinstance(rules.limit(k, n), (int, float, list))]
    check("every number a code names is found where it says", not lim, lim)
    check("67 % never fails a 67 % limit: shares are compared in whole percent, as printed",
          not rules.below(2 / 3, rules.limit("g_active_share", "min")) and rules.below(0.65, rules.limit("g_active_share", "min")))
    shown = [k for k, e in C.items() if e["severity"] != "scorecard-only" and k[:2] in ("t_", "v_", "m_", "a_", "i_")
             and k not in LABELS and not any(x.startswith(k + "_") for x in LABELS)]
    check("every code the script check shows has its words (page-labels.json, en)", not shown, shown)
    allsrc = "".join(io.open(os.path.join(d, f), encoding="utf-8").read() for d, _, fs in os.walk(os.path.dirname(rules.SKILL))
                     for f in fs if f.endswith(".py") and not f.startswith("test_"))
    dead = [k for k in C if not re.search(r'["\']%s["\']' % re.escape(k), allsrc)]
    check("no code in the registry that no judge prints", not dead, dead)
    printed = set(re.findall(r'\.append\(\(\s*"([a-z]+_[a-z0-9_]+)"', io.open(os.path.join(HERE, "make_architecture_page.py"),
                                                                                encoding="utf-8").read()))
    printed |= set(re.findall(r'append\(\("(b_[a-z_]+)"', io.open(os.path.join(HERE, "bloom_map.py"), encoding="utf-8").read()))
    check("every code the Stage 2 page and the Bloom map print is owned by a rule",
          not [k for k in printed if k not in C], sorted(k for k in printed if k not in C))
    try:
        cs.media_findings({"module": 1, "screens": []}) and None
        cs.gated(lambda: [{"rule": "x_not_a_code", "level": "NOTE"}])()
        refused = False
    except KeyError:
        refused = True
    check("a finding whose code no rule owns is refused, not printed", refused)
    emitted = set(re.findall(r'RULED, (?:rule|"([a-z]_[a-z_0-9]+)")', SRC["content_script.py"])) | \
        set(re.findall(r'"([a-z]_[a-z_0-9]+)"', " ".join(re.findall(r"(?:module|expert_finding)\([^)]*", SRC["content_script.py"]))))
    emitted |= {"v_3d_propose", "v_ai_propose", "t_family_run", "t_family_share", "t_few_families", "t_shape_cap",
                "t_shape_neighbours", "t_visual_mix", "t_visual_neighbours", "t_text_only_share", "t_text_only_pair"}
    emitted.discard("")
    unknown = sorted(k for k in emitted if k not in C)
    check("every rule the script check levels by the registry is in it", not unknown, unknown)
    for f in ("check_slide_mix.py", "gold_standard.py"):
        lit = re.findall(r'(?:FAIL|NOTE), "((?:t|v|m|a)_[a-z_0-9]+)"', SRC[f])
        check("%s gives no registered code a level of its own" % f, not [k for k in lit if k in C], lit)
    try:
        cs.finding({}, None, "", cs.FAIL, "t_shape_cap")
        second = False
    except ValueError:
        second = True
    check("a registered rule handed a level of its own is refused - its level has one source", second)
    g = [(k, r) for k, it in rules.gold_items() for r in it["rules"] if r not in C]
    check("every gold-standard item is made of registered codes", not g, g)
    own = [(k, f) for k, it in rules.gold_items() for f in it if f not in ("part", "rules", "says")]
    check("a gold-standard item holds no number or rule of its own - only which registered rules make it", not own, own)


def test_levels():
    print("a rule's level is the registry's: a gate's check is a must-fix, everything else a note")
    check("a gate's check, a note and scorecard-only map to FAIL, NOTE and nothing",
          rules.level("t_not_taught") == "FAIL" and rules.level("t_shape_cap") == "NOTE" and rules.level("g_active_share") is None
          and rules.gate("t_not_taught") == 4 and rules.gate("t_shape_cap") == 0 and rules.gate("p_kind") == 0)
    check("a writer's reason changes no level", rules.level("t_shape_cap", kept="Old course.") == "NOTE")
    q = {"id": "q1", "kind": "module-check", "sub_ilo": "1.1", "mechanic": "single_choice", "question": "Which one?",
         "options": ["A", "B", "C"], "correct": "B"}
    got = cs.level_findings(None, {"module": 1, "screens": [q]}, {"1.1": 4})
    check("a module-check question below its Sub-ILO's level is a note",
          [(f["rule"], f["level"]) for f in got] == [("t_level_below", "NOTE")], got)
    old = {"module": 1, "shape_why": "Old.", "pictures_removed": [{"screen": "s01", "why": "It showed the wrong ship."}],
           "screens": [{"id": "s01", "kind": "slide", "title": "T", "text": "x", "visual_kind": "none", "notes": "n", "minutes": 2}]}
    check("a script carrying the old reason fields still loads",
          not [p for p in cs.validate(old) if "shape_why" in p or "pictures_removed" in p])
    gen = lambda visual: cs.media_findings({"module": 1, "screens": [
        {"id": "s01", "kind": "slide", "title": "T", "text": "x", "visual_kind": "ai_illustration", "visual": visual,
         "notes": "n", "minutes": 2}]})
    eq = [(f["rule"], f["level"]) for f in gen("The relief valve on the manifold") if f["rule"].startswith("v_generated")]
    scene = [(f["rule"], f["level"]) for f in gen("The crew at work on deck at night") if f["rule"].startswith("v_generated")]
    check("gate 7: a generated picture of equipment is a must-fix; a generated scene is a note",
          eq == [("v_generated_equipment", "FAIL")] and scene == [("v_generated", "NOTE")], (eq, scene))
    nogate = cs.picture_findings({"module": 1, "screens": [
        {"id": "s01", "kind": "slide", "title": "T", "text": "x", "notes": "n", "minutes": 2, "visual_kind": "photo",
         "visual": "a pump", "picture": {"kind": "poster", "aspect": "4:3", "shows": "a pump"}}]})
    check("a check outside the gates that once said FAIL is a note (a picture slot of no known kind)",
          nogate and all(f["level"] == "NOTE" for f in nogate), nogate)


# ------------------------------------------------------------------ the same slides, three judges
def section(s):
    pic = '<div class="fill fig"><img src="../assets/img/%s.jpg"></div>' % s["id"] if s["pic"] else ""
    return ('<section class="slide" id="%s" data-script="%s" data-title="%s" data-template="%s.v1" data-variant="%s" '
            'data-visual="%s" data-mins="2" data-active="1"><p data-script-field="text">%s</p>%s</section>') % (
        s["id"], s["id"], s["title"], s["tid"], s["variant"], s["visual"] if s["pic"] else "none", s["text"], pic)


def built(root, slides, **top):
    """a course with one built module: its script, build sheet and deck from the same slides"""
    c = os.path.join(root, "course")
    md = os.path.join(c, "modules", "module02", "presentation")
    sd = os.path.join(c, "working_claude", "script")
    bd = os.path.join(c, "working_claude", "_build")
    for d in (md, sd, bd, os.path.join(c, "modules", "module02", "assets", "img")):
        os.makedirs(d)
    screens = [dict({"id": s["id"], "kind": "slide", "title": s["title"], "text": s["text"], "minutes": 2, "notes": "- Say it.",
                     "visual_kind": s["visual"] if s["pic"] else "none", "visual": "A picture." if s["pic"] else ""})
               for s in slides]
    sheet = {s["id"]: dict({"template": s["tid"], "variant": s["variant"], "visual_kind": s["visual"] if s["pic"] else "none"},
                           **({"figure": "assets/img/%s.jpg" % s["id"]} if s["pic"] else {})) for s in slides}
    json.dump(dict({"module": 2, "screens": screens}, **top), io.open(os.path.join(sd, "M02.json"), "w", encoding="utf-8"))
    json.dump({"module": 2, "screens": sheet}, io.open(os.path.join(sd, "M02.build.json"), "w", encoding="utf-8"))
    json.dump({"fails": []}, io.open(os.path.join(bd, "M02_last.json"), "w", encoding="utf-8"))
    io.open(os.path.join(md, "index.html"), "w", encoding="utf-8").write("".join(section(s) for s in slides))
    json.dump({"%s.jpg" % s["id"]: {"shows": s["title"]} for s in slides},
              io.open(os.path.join(c, "modules", "module02", "assets", "img", "_photo_meta.json"), "w", encoding="utf-8"))
    return c, dict({"module": 2, "screens": screens}, **top), {"screens": sheet}


def sl(i, tid, variant, visual="schematic", pic=True, text="The pump moves the fuel to the engine.", title=None):
    return {"id": "s%02d" % i, "tid": tid, "variant": variant, "visual": visual, "pic": pic, "text": text,
            "title": title or "Fuel line part %d" % i}


SHARED = [k for k, r in rules.CODES.items() if "script" in r["judges"] and "deck" in r["judges"]]
CASES = {
    "nine slides of one shape": [sl(i, "reading-with-figure", "figure-right") for i in range(1, 10)],
    "a varied module": [sl(1, "opening", "photo", "photo", title="Fuel"), sl(2, "reading-with-figure", "figure-right"),
                        sl(3, "key-numbers", "cards", pic=False, text="98 % | fill limit\n10 bar | pressure"),
                        sl(4, "figure-stage", "figure-top", "chart"), sl(5, "photo-explain", "full", "photo", title="Valve"),
                        sl(6, "procedure", "with-figure"), sl(7, "compare-two", "two-visuals", "photo", title="Two tanks"),
                        sl(8, "reading-with-figure", "figure-left", "annotated_photo")],
    "pictures traded for variety": [sl(i, "procedure" if i % 2 else "reference-table", "text-only", pic=False,
                                       text="1 Open.\n2 Close." if i % 2 else "a | b\nc | d") for i in range(1, 8)]
                                   + [sl(8, "reading-with-figure", "figure-right", pic=False, text="Look at the photograph of the pump.")],
    "one kind, two shapes, in turn": [sl(i, "reading-with-figure" if i % 2 else "figure-stage", "figure-right" if i % 2 else "figure-top")
                                      for i in range(1, 9)],
}


def verdicts(fs):
    return {(f["rule"], f["level"]) for f in fs if f["rule"] in SHARED}


def test_parity():
    print("the script check, the deck check and the scorecard agree on the same slides, rule by rule (%s)" % ", ".join(SHARED))
    gs.walk_review.verify = lambda course, module, slides=None: (True, "", "")
    for name, slides in CASES.items():
        for top in ({}, {"shape_why": "An old course kept as it was.", "visuals_why": "The subject is all drawings."}):
            root = tempfile.mkdtemp()
            try:
                c, script, build = built(root, slides, **top)
                plan = verdicts(cs.mix_findings(script, build))
                deck = verdicts(csm.check_deck(csm.Path(os.path.join(c, "modules", "module02", "presentation", "index.html")))["findings"])
                tag = name + (" (with the writer's reasons)" if top else "")
                check("%s: the script and the deck check find the same rules at the same level %s" % (tag, sorted(deck) or "(none)"),
                      plan == deck, (sorted(plan), sorted(deck)))
                items = {it["item"]: it for it in gs.score(c)[0]["items"]}
                hit = {r for r, _ in deck}
                off = [k for k, g in rules.gold_items() if g["part"] == "slides" and k in items and items[k]["met"] is not None
                       and set(g["rules"]) <= set(SHARED) and items[k]["met"] == bool(hit & set(g["rules"]))]
                check("%s: the scorecard misses exactly the items whose rules the checks found" % tag, not off,
                      (off, sorted(hit)))
            finally:
                shutil.rmtree(root, ignore_errors=True)
    pairs = [k for k, r in rules.CODES.items() if "script" in r["judges"] and "scorecard" in r["judges"] and k not in SHARED]
    check("a question or activity rule the scorecard shows is the script check's own finding (%s)" % ", ".join(pairs),
          all(any(r in it["rules"] for _, it in rules.gold_items()) for r in pairs)
          and "content_script" in SRC["gold_standard.py"] and "def per_option_feedback" not in SRC["gold_standard.py"])


def task_course(root, qs, built_mechs=None, sim=False, acts=()):
    """a course with one built module: its script's question sets and the task pages built from them (built_mechs: the
    way of answering each page builds, where the build differs from the script)"""
    c = os.path.join(root, "course")
    md = os.path.join(c, "modules", "module02")
    for d in ("tasks", "assessment", "presentation"):
        os.makedirs(os.path.join(md, d))
    sd = os.path.join(c, "working_claude", "script")
    os.makedirs(sd)
    screens = [{"id": "s01", "kind": "slide", "title": "T", "text": "The pump moves the fuel.", "minutes": 2, "notes": "- Say it."},
               {"id": "t01", "kind": "task-slide", "opens": "SC1", "title": "Self-check", "text": "Your turn.", "minutes": 1},
               {"id": "t02", "kind": "task-slide", "opens": "MC", "title": "Module check", "text": "Your turn.", "minutes": 1}]
    screens += [{"id": a, "kind": "activity", "title": t, "text": t, "minutes": 20,
                 "debrief": {"questions": ["What went well?", "What next?"], "minutes": 5}} for a, t in acts]
    screens += [{"id": i, "kind": k, "set": st, "mechanic": m, "question": "Which one?"} for i, k, st, m in qs]
    script = {"module": 2, "screens": screens}
    json.dump(script, io.open(os.path.join(sd, "M02.json"), "w", encoding="utf-8"))
    io.open(os.path.join(md, "presentation", "index.html"), "w", encoding="utf-8").write("")
    for code, path in (("SC1", os.path.join(md, "tasks", "sc1_check.html")), ("MC", os.path.join(md, "assessment", "check.html"))):
        io.open(path, "w", encoding="utf-8").write('<main data-code="%s">%s</main>' % (code, "".join(
            '<section class="scr" data-script="%s" data-mech="%s"></section>' % (i, (built_mechs or {}).get(i, m))
            for i, k, st, m in qs if st == code)))
    if sim:
        os.makedirs(os.path.join(c, "working_claude"), exist_ok=True)
        json.dump({"simulators": ["LNG"]}, io.open(os.path.join(c, "working_claude", "intake.json"), "w", encoding="utf-8"))
    return c, script


VARIETY = rules.family("variety")


def test_task_variety():
    print("the ways of answering are one family of rules, judged the same on the script, the built task pages and the scorecard")
    sc = lambda ms: [("q%02d" % i, "self-check", "SC1", m) for i, m in enumerate(ms, 1)]
    mc = lambda ms: [("m%02d" % i, "module-check", "MC", m) for i, m in enumerate(ms, 1)]
    cases = {
        "all tap-to-choose": (sc(["single_choice"] * 4) + mc(["single_choice"] * 5), None),
        "varied": (sc(["hotspot", "single_choice", "order", "scenario"]) + mc(["calculate", "match", "spot_the_error", "single_choice", "categorise"]), None),
        "varied in the script, built as tap-to-choose": (
            sc(["hotspot", "single_choice", "order", "scenario"]) + mc(["calculate", "match", "spot_the_error", "single_choice", "categorise"]),
            {"q01": "single_choice", "q03": "single_choice", "q04": "single_choice", "m01": "single_choice"}),
    }
    rule_of = lambda fs: sorted({(f["rule"], f["level"]) for f in fs if f["rule"] in VARIETY})
    for name, (qs, built) in cases.items():
        root = tempfile.mkdtemp()
        try:
            c, script = task_course(root, qs, built)
            deck = os.path.join(c, "modules", "module02", "presentation", "index.html")
            plan = rule_of(csm.task_checks(script))
            got = rule_of(csm.check_deck(csm.Path(deck))["findings"])
            want = rule_of(csm.task_checks(dict(script, screens=[dict(s, mechanic=(built or {}).get(s["id"], s.get("mechanic")))
                                                                for s in script["screens"]])))
            check("%s: the built pages are judged by the script check's own rules %s" % (name, [r for r, _ in got] or "(none)"),
                  got == want and (built or got == plan), (plan, got, want))
            items = {it["item"]: it for it in gs.score(c)[0]["items"]}
            hit = {r for r, _ in got}
            off = [k for k in ("ways_of_answering", "task_runs") if items[k]["met"] == bool(hit & set(dict(rules.gold_items())[k]["rules"]))]
            check("%s: the scorecard misses exactly the task items whose rules the built pages break" % name, not off, (off, hit))
        finally:
            shutil.rmtree(root, ignore_errors=True)
    grouped = {"module": 2, "groups": {"N": "Navigators", "T": "Technicians"}, "screens": [
        {"id": "t01", "kind": "task-slide", "opens": "SC1", "title": "Self-check", "text": "Your turn.", "minutes": 1}] + [
        dict({"id": "q%d%s" % (i, g), "kind": "self-check", "set": "SC1", "mechanic": m, "group": g})
        for i, m in enumerate(["match", "order", "hotspot", "scenario"], 1) for g in "NT"]}
    run = [f for f in csm.task_checks(grouped) if f["rule"] == "t_family_run"]
    check("a run in a script with group versions still names the order that clears it",
          run and run[0]["level"] == "NOTE" and run[0]["fix"].startswith("the questions in this order:"), run)
    print("simulator tasks where the course has a simulator")
    qs = sc(["hotspot", "order", "scenario"]) + mc(["calculate", "match", "spot_the_error"])
    for sim, acts, want in ((True, [("a01", "Discuss the bunkering case in teams")], True),
                            (True, [("a01", "Bunkering on the LNG simulator: line up and cool down")], False),
                            (False, [("a01", "Discuss the bunkering case in teams")], False)):
        root = tempfile.mkdtemp()
        try:
            c, script = task_course(root, qs, sim=sim, acts=acts)
            got = [f["rule"] for f in cs.sim_findings(c, script)]
            item = {it["item"]: it for it in gs.score(c)[0]["items"]}["simulator_tasks"]
            check("%s, %r: %s" % ("a simulator course" if sim else "no simulator", acts[0][1], "t_no_sim_task" if want else "nothing"),
                  (got == ["t_no_sim_task"]) == want and item["met"] is ({True: False, False: True}[want] if sim else None), (got, item))
        finally:
            shutil.rmtree(root, ignore_errors=True)
    check("the variety family holds the slide, picture, task and simulator rules",
          {"t_shape_cap", "t_visual_mix", "t_text_only_share", "t_picture_removed", "m_same_in_a_row", "m_module_mechanics",
           "t_few_families", "t_no_sim_task"} <= set(VARIETY), VARIETY)


def main():
    test_registry()
    test_levels()
    test_parity()
    test_task_variety()
    print("\n%s" % ("ALL PASS" if not FAILS else "FAILED: %d - %s" % (len(FAILS), "; ".join(FAILS))))
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
