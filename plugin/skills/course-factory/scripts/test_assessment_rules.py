# -*- coding: utf-8 -*-
"""test_assessment_rules - the questions asked again later, at the outcome's level, written as the item-writing evidence
asks, every wrong choice explained, and a debrief after every practical (theory-rules.json look_back, level_match,
choices, wrong_feedback, debrief).

    python test_assessment_rules.py

Pinned:
  * SPACED RE-ASKING: task_plan.look_back plans one question on an earlier module per set from Module 2 on, the module
    before and the older ones in turn; module_skeleton.py writes it into every self-check and the module check, tagged
    "from_module"; content_script.py says a set without one (must-fix), a "from_module" that is not earlier, a final that
    leaves a module out - and holds a look-back question to its own module's teaching, not this one's slides;
  * THE LEVEL: bloom_map.reach reads the level from how the question is written (a plain hotspot recalls, a hotspot on a
    case analyses on a real scene); below its Sub-ILO's level a must-fix in the module check, a note in a self-check,
    nothing when "bloom" + "bloom_why" state it;
  * CHOICES: "all / none of the above" and a keyed option that stands out by its length are must-fixes; 2 or 5 options,
    and a wrong option no "why" or debrief tag names, are notes; the skeleton writes three options;
  * ELABORATED FEEDBACK: every wrong option or wrong choice of a self-check or module check has its own feedback, which
    never names the right answer; a placement task has its brief; the trainee page shows the feedback of the wrong choice
    the trainee made, under the answer, after Check (headless Chrome or Edge; skipped when there is none);
  * DEBRIEF: every activity screen has 2-4 questions and its minutes inside its own; the skeleton writes the empty slot.
"""
from __future__ import annotations

import glob
import html
import io
import json
import os
import re
import shutil
import sys
import tempfile
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bloom_map  # noqa: E402
import content_script as cs  # noqa: E402
import module_skeleton as ms  # noqa: E402
import task_plan  # noqa: E402

PASS, FAIL = [], []


def check(name, ok, detail=""):
    (PASS if ok else FAIL).append(name)
    print(("  ok    " if ok else "  FAIL  ") + name + (("  -> " + str(detail)[:700]) if detail and not ok else ""))


def rules(found, level=None):
    return sorted({f["rule"] for f in found if level is None or f["level"] == level})


def script(module, screens):
    return {"module": module, "title": "T", "course_language": "English", "operator_language": "en", "screens": screens}


def q(qid, kind="self-check", set_="SC1", **kw):
    out = {"id": qid, "kind": kind, "set": set_, "sub_ilo": "2.1", "mechanic": "single_choice", "question": "Which one?",
           "options": ["Alpha", "Beta", "Gamma"], "correct": "A", "feedback": "Alpha is right because it is.",
           "brief": "Think of the first one.",
           "wrong": {"B": {"why": "mixes up B", "feedback": "B is the second."}, "C": {"why": "mixes up C", "feedback": "C is the third."}}}
    out.update(kw)
    return out


def ts(tid, opens, **kw):
    return dict({"id": tid, "kind": "task-slide", "opens": opens, "title": "Task", "text": "A task starts now.", "notes": "-",
                 "minutes": 3}, **kw)


# ------------------------------------------------------------------ 1 spaced re-asking
def look_back_part(tmp):
    print("\n-- spaced re-asking: from Module 2 on, every set asks an earlier module")
    earlier = [{"sid": "1.%d" % i, "module": 1, "level": 2, "task_type": "decision"} for i in (1, 2)] + \
              [{"sid": "2.%d" % i, "module": 2, "level": 3, "task_type": "decision"} for i in (1, 2)]
    check("Module 1 plans none (nothing before it)", task_plan.look_back(1, [], 3) == [])
    lb = task_plan.look_back(3, earlier, 4)
    check("Module 3, four sets: one look-back each, the module before and an older one in turn, each with a mechanic",
          [x["from_module"] for x in lb] == [2, 1, 2, 1] and all(x["mechanic"] for x in lb) and len({x["sid"] for x in lb}) == 4, lb)
    check("... each mechanic reaches its earlier Sub-ILO's level",
          all(bloom_map.B["mechanics"][x["mechanic"]]["ceiling"] >= x["level"] for x in lb), lb)

    sc_mc = [ts("t1", "SC1"), q("q1"), q("q2"), ts("t2", "MC"), q("m1", "module-check", "MC"), q("m2", "module-check", "MC")]
    found = cs.look_back_check(script(2, sc_mc))
    check("a self-check and a module check with nothing from Module 1: two must-fixes",
          [f["rule"] for f in found] == ["t_no_look_back", "t_no_look_back"] and all(f["level"] == cs.FAIL for f in found), found)
    back = [dict(x, sub_ilo="1.1", from_module=1) if x["id"] in ("q2", "m2") else x for x in sc_mc]
    check("... one look-back in each (\"from_module\": 1): none", cs.look_back_check(script(2, back)) == [])
    check("... Module 1 is held to nothing", cs.look_back_check(script(1, sc_mc)) == [])
    check("... nor a module the ILO map has nothing before", cs.look_back_check(script(2, sc_mc), earlier=set()) == [])
    team = [ts("t1", "SC1"), q("q1"), q("q2", sub_ilo="1.1", from_module=1), ts("t3", "TT1", team={"size": "3", "roles": ["Leader"],
            "scope": "team"}), q("q3", set_="TT1"), ts("t2", "MC"), q("m1", "module-check", "MC", sub_ilo="1.2", from_module="M01")]
    check("a team task needs none, and \"from_module\" may be written M01", cs.look_back_check(script(2, team)) == [])
    ahead = [ts("t1", "SC1"), q("q1", sub_ilo="3.1", from_module=3)]
    check("a \"from_module\" that is not before this module: must-fix", "t_look_back_not_earlier" in rules(cs.look_back_check(script(2, ahead))))

    # a look-back is not held to this module's slides having taught it
    s = {"id": "s1", "kind": "slide", "title": "Ballast", "sub_ilo": "2.1", "text": "Ballast water is pumped in at the port.\n" * 8,
         "notes": "- Ask about ballast.", "minutes": 12}
    lone = q("q2", question="Which gas is heaviest?", options=["Propane vapour", "Methane", "Hydrogen"], sub_ilo="1.1",
             wrong={"B": {"why": "x", "feedback": "It rises."}, "C": {"why": "x", "feedback": "It rises fast."}})
    th = cs.theory_check(script(2, [s, ts("t1", "SC1"), q("q1", question="Where is ballast pumped in?", options=[
        "At the port", "At sea", "In dry dock"]), lone, q("q3", options=["At the port", "At sea", "In dock"])]))[0]
    check("a question on an earlier module's matter, not tagged: 'not taught first' (as before)",
          any(f["rule"] == "t_not_taught" and f["screen"] == "q2" for f in th), rules(th))
    th = cs.theory_check(script(2, [s, ts("t1", "SC1"), q("q1", question="Where is ballast pumped in?", options=[
        "At the port", "At sea", "In dry dock"]), dict(lone, from_module=1), q("q3", options=["At the port", "At sea", "In dock"])]))[0]
    check("... tagged \"from_module\": it was taught in Module 1, not held to this module's slides",
          not any(f["rule"] == "t_not_taught" and f["screen"] == "q2" for f in th), rules(th))

    # the skeleton of Module 2 of a two-module course
    c = two_modules(tmp)
    sk1, sk2 = ms.build(c, 1), ms.build(c, 2)
    sets = {}
    for x in sk2["screens"]:
        if x["kind"] in ("self-check", "module-check") and x.get("set", "").startswith(("SC", "MC")):
            sets.setdefault(x["set"], []).append(x)
    back = {k: [x for x in v if x.get("from_module")] for k, v in sets.items()}
    check("the skeleton of Module 2: every self-check and the module check has a question on a Module 1 Sub-ILO",
          sets and all(back[k] for k in sets) and all(x["from_module"] == 1 and x["sub_ilo"].startswith("1.")
                                                      for v in back.values() for x in v), {k: [(x["sub_ilo"], x.get("from_module")) for x in v] for k, v in sets.items()})
    check("... its \"to_write\" says to ask it as Module 1 taught it", all("look-back on Module 1" in x["to_write"] for v in back.values() for x in v))
    check("... no look-back must-fix on the skeleton, and the Module 1 skeleton has none to ask",
          not [f for f in cs.assessment_findings(c, sk2) if f["rule"] == "t_no_look_back"]
          and not any(x.get("from_module") for x in sk1["screens"]), rules(cs.assessment_findings(c, sk2)))
    check("... and the ILO map check takes the earlier Sub-ILO (no 'not a Sub-ILO of this module')",
          "i_unknown_sub" not in rules(cs.ilo_findings(c, sk2)), [f["detail"] for f in cs.ilo_findings(c, sk2) if f["rule"] == "i_unknown_sub"])

    # the final covers every module
    fin = script("final", [q("f1", "final", "FA", sub_ilo="1.1"), q("f2", "final", "FA", sub_ilo="1.2")])
    found = cs.final_cover_findings(c, fin)
    check("a final that asks nothing on Module 2: must-fix naming M02", rules(found) == ["t_final_uncovered"] and "M02" in found[0]["detail"], found)
    fin["screens"].append(q("f3", "final", "FA", sub_ilo="2.1"))
    check("... one question on Module 2 as well: none", cs.final_cover_findings(c, fin) == [])
    check("... a final of practicals only is not a written one: none", cs.final_cover_findings(c, script("final", [
        {"id": "a1", "kind": "activity", "title": "Oral defence", "minutes": 30}])) == [])


def two_modules(tmp):
    c = os.path.join(tmp, "two")
    wc = os.path.join(c, "working_claude")
    os.makedirs(os.path.join(wc, "script"))
    cs.save(os.path.join(wc, "architecture.json"), {"course": {"title": "Two", "course_language": "English"},
                                                   "modules": [{"module": 1}, {"module": 2}]})
    cs.save(os.path.join(wc, "programme.json"), {"academic_hour_min": 45, "topics": {
        "1": {"title": "One", "theory": 2, "practical": 0}, "2": {"title": "Two", "theory": 2, "practical": 0}}})
    subs = [("M01", "1.1", "Explain why a tank is ventilated before entry"), ("M01", "1.2", "Decide whether to allow entry from a permit"),
            ("M02", "2.1", "Explain how a gas detector reads oxygen"), ("M02", "2.2", "Decide whether a detector may be used")]
    cs.save(os.path.join(wc, "ilo_map.json"), {"rows": [{"module": m, "main_ilo_ids": [m[-1]], "sub_ilo_id": i, "sub_ilo": t}
                                                        for m, i, t in subs]})
    return c


# ------------------------------------------------------------------ 2 the level
def level_part():
    print("\n-- the question reaches its outcome's level")
    R = bloom_map.reach
    plain = {"mechanic": "hotspot", "question": "Tap the fuel tank."}
    case = {"mechanic": "hotspot", "question": "After bunkering the tank connection space alarm sounds at 20 % LEL. Tap where the leak most likely is.",
            "visual_kind": "schematic"}
    check("a plain hotspot recalls (Remember)", R(plain) == (1, "plain"), R(plain))
    check("... on a case, on a drawing, it applies (Apply)", R(case) == (3, "situation"), R(case))
    check("... on a case on a real photograph, it analyses (Analyse)", R(dict(case, visual_kind="photo")) == (4, "situation_scene"),
          R(dict(case, visual_kind="photo")))
    check("a 'Part B.' label is not counted as the case's words", R(dict(plain, question="Part B. Tap the fuel tank."))[1] == "plain")
    check("a plain choose-one can ask Understand; with a case, Analyse",
          R({"mechanic": "single_choice", "question": "Why?"})[0] == 2 and R(dict(case, mechanic="single_choice"))[0] == 4)
    check("every mechanic of bloom.json has a reach no higher than its ceiling",
          all(R({"mechanic": m, "question": case["question"], "visual_kind": "photo"})[0] <= v["ceiling"]
              for m, v in bloom_map.B["mechanics"].items() if not m.startswith("_")))
    lv = {"2.1": 4, "2.2": 2}
    sc = script(2, [q("q1", mechanic="hotspot", question="Tap the fuel tank.", answer="Tank *\nPump\nValve", options=None, correct=None,
                      visual="A tank", wrong={}), q("m1", "module-check", "MC", mechanic="hotspot", question="Tap the fuel tank.",
                                                    answer="Tank *\nPump\nValve", options=None, correct=None, visual="A tank", wrong={})])
    found = cs.level_findings(None, sc, lv)
    check("a plain hotspot on an Analyse Sub-ILO: a note in the self-check, a must-fix in the module check",
          [(f["screen"], f["rule"], f["level"]) for f in found] == [("q1", "t_level_below", cs.NOTE), ("m1", "t_level_below", cs.FAIL)], found)
    check("... the finding says what it reaches as written, and how to lift it", "reaches only Remember" in found[1]["detail"]
          and "a bare ask" in found[1]["detail"] and "tap where you would act" in found[1]["detail"], found[1]["detail"])
    up = json.loads(json.dumps(sc))
    up["screens"][1].update(question=case["question"], visual_kind="photo")
    check("... written on a case on a real photograph: none on it", [f["screen"] for f in cs.level_findings(None, up, lv)] == ["q1"])
    st = json.loads(json.dumps(sc))
    st["screens"][1].update(bloom=4)
    check("... \"bloom\" alone does not say otherwise", "m1" in [f["screen"] for f in cs.level_findings(None, st, lv)])
    st["screens"][1].update(bloom_why="the trainee finds where the leak must be from the alarm")
    got = [(f["screen"], f["rule"], f["level"]) for f in cs.level_findings(None, st, lv) if f["screen"] == "m1"]
    # rule registry: a stated level is the writer's exception to t_level_below - it waits on the expert's sign-off
    check("... \"bloom\" with its \"bloom_why\" does not clear the must-fix by itself: it goes on the expert's sign-off list "
          "as \"level stated, not shown\" (IT M04 m04s: the writer's own words were a free pass)",
          got == [("m1", "t_level_below", cs.EXPERT)], got)
    note = [f["detail"] for f in cs.level_findings(None, st, lv) if f["level"] == cs.EXPERT]
    check("... the note names the level reached as written, the level stated and the writer's reason",
          note and "not shown" in note[0] and "Remember" in note[0] and "Analyse" in note[0] and "from the alarm" in note[0], note)
    sit = json.loads(json.dumps(sc))
    sit["screens"][1].update(mechanic="single_choice", question=case["question"], options=["The tank", "The pump", "The valve"],
                             correct="A", visual_kind="schematic")
    check("a single_choice on a real situation reaches Analyse with no stated \"bloom\" (IT 2.150 bug 9)",
          "m1" not in [f["screen"] for f in cs.level_findings(None, sit, lv)], cs.level_findings(None, sit, lv))
    sit["screens"][1].update(bloom=3, bloom_why="the trainee applies the alarm rule")
    check("... a lower stated \"bloom\" never pulls it below what it reaches as written",
          "m1" not in [f["screen"] for f in cs.level_findings(None, sit, lv)], cs.level_findings(None, sit, lv))
    low = json.loads(json.dumps(sc))
    for x in low["screens"]:
        x["sub_ilo"] = "2.2"
    check("a Sub-ILO at Understand: a plain hotspot is still below it, a plain choose-one is not",
          len(cs.level_findings(None, low, lv)) == 2 and not cs.level_findings(None, script(2, [q("m1", "module-check", "MC", sub_ilo="2.2")]), lv))


# ------------------------------------------------------------------ 3 choices
def choices_part():
    print("\n-- choice questions")
    ok = q("q1")
    check("a clean choose-one: nothing", cs.choice_check(script(2, [ok])) == [] and not cs.wrong_findings(None, script(2, [ok])))
    above = q("q1", options=["Alpha", "Beta", "All of the above"])
    check("'All of the above': must-fix", rules(cs.choice_check(script(2, [above])), cs.FAIL) == ["t_above"])
    none_ = q("q1", mechanic="scenario", options=None, correct=None,
              answer="Smoke in the hold => Close the vents* | Open the hatch | None of the above\nSmoke grows => Release CO2* | Wait | Open hatch")
    check("... 'none of the above' as a scenario choice too", "t_above" in rules(cs.choice_check(script(2, [none_])), cs.FAIL))
    long_ = q("q1", options=["Close the fuel valve at the tank and report to the bridge before anything else", "Wait", "Call"])
    check("the right option 15 words, the wrong ones one: must-fix (it stands out)",
          rules(cs.choice_check(script(2, [long_])), cs.FAIL) == ["t_long_key"])
    check("... a long wrong option is not this rule's", cs.choice_check(script(2, [dict(long_, correct="B")])) == [])
    check("two options, five options: a note each", rules(cs.choice_check(script(2, [q("q1", options=["Alpha", "Beta"])])), cs.NOTE)
          == ["t_option_count"] and rules(cs.choice_check(script(2, [q("q1", options=list("ABCDE"))])), cs.NOTE) == ["t_option_count"])
    check("... choose all that are right may have six", cs.choice_check(script(2, [q("q1", mechanic="multi_select", correct="A, B",
                                                                                     options=list("ABCDEF"))])) == [])
    two = q("q1", correct="A, B")
    check("two keyed answers in a choose-one: refused (validate)", any("exactly one correct answer" in p for p in cs.read_answer(two)[0]))
    nowhy = q("q1", wrong={"B": {"feedback": "B is the second."}, "C": {"feedback": "C is the third."}})
    found = cs.wrong_findings(None, script(2, [nowhy]))
    check("wrong options with no \"why\": a note", [(f["rule"], f["level"]) for f in found] == [("t_no_wrong_why", cs.NOTE)], found)
    sk = ms._mechanic_q("single_choice", "2.1", "SC1", "self-check", "Part A", "q1")
    check("the skeleton writes three options, A right, B and C each with its why and feedback slot",
          sk["options"] == ["", "", ""] and sk["correct"] == "A" and set(sk["wrong"]) == {"B", "C"}
          and "\"why\" the mistake" in sk["to_write"], sk)
    check("... and lists them as words to write", set(cs.to_write(script(2, [sk]))["q1"]) >= {"options", "wrong"}, cs.to_write(script(2, [sk])))


def tags_part(tmp):
    c = os.path.join(tmp, "tags")
    os.makedirs(os.path.join(c, "working_claude", "script"))
    cs.save(os.path.join(c, "working_claude", "script", "M02.debrief.json"), {"module": 2, "misconceptions": {"b": "B is A"},
                                                                              "questions": {"q1": {"choices": {"Beta": "b", "Gamma": ""}}}})
    nowhy = q("q1", wrong={"B": {"feedback": "B is the second."}, "C": {"feedback": "C is the third."}})
    found = cs.wrong_findings(c, script(2, [nowhy]))
    check("... a wrong option tagged in the module's debrief map has its mistake named: only the untagged one is counted",
          len(found) == 1 and "1 of 2" in found[0]["detail"], found)


# ------------------------------------------------------------------ 4 elaborated feedback
def feedback_part():
    print("\n-- every wrong choice explained")
    bare = q("q1", wrong=None)
    found = cs.wrong_findings(None, script(2, [bare]))
    check("a choose-one with no feedback per wrong option: must-fix, both counted", ("t_no_wrong_feedback", cs.FAIL) in
          [(f["rule"], f["level"]) for f in found] and "2 of 2" in next(f["detail"] for f in found if f["rule"] == "t_no_wrong_feedback"), found)
    by_words = q("q1", wrong={"Beta": {"why": "x", "feedback": "B is the second."}, "gamma": "C is the third."})
    check("... keyed by the option's words (any case), or a plain string (its feedback, no why: a note only)",
          [(f["rule"], f["level"]) for f in cs.wrong_findings(None, script(2, [by_words]))] == [("t_no_wrong_why", cs.NOTE)],
          cs.wrong_findings(None, script(2, [by_words])))
    scen = q("q1", mechanic="scenario", options=None, correct=None, wrong={"Open the hatch": {"why": "x", "feedback": "Air feeds the fire."}},
             answer="Smoke in the hold => Close the vents* | Open the hatch\nSmoke grows => Release CO2* | Open the hatch | Wait")
    found = cs.wrong_findings(None, script(2, [scen]))
    check("a scenario: every wrong action, once each - 'Wait' has no feedback", "1 of 2" in "".join(f["detail"] for f in found)
          and "Wait" in "".join(f["detail"] for f in found), found)
    gives = q("q1", wrong={"B": {"why": "x", "feedback": "No - Alpha is right."}, "C": {"why": "x", "feedback": "C is the third."}})
    check("feedback on a wrong option that names the right one: must-fix", "t_wrong_gives_away" in rules(cs.wrong_findings(None, script(2, [gives])), cs.FAIL))
    place = q("q1", mechanic="order", options=None, correct=None, wrong=None, answer="One\nTwo\nThree", brief="")
    check("a placement task with no brief: must-fix", rules(cs.wrong_findings(None, script(2, [place])), cs.FAIL) == ["t_no_brief"])
    check("... with its brief: none", cs.wrong_findings(None, script(2, [dict(place, brief="Ask what comes first.")])) == [])
    check("the final is answered blind: no feedback asked of it", rules(cs.wrong_findings(None, script("final", [q("f1", "final", "FA", wrong=None)])),
                                                                       cs.FAIL) == [])


# ------------------------------------------------------------------ 5 debrief
def debrief_part():
    print("\n-- a debrief after every practical")
    act = {"id": "a1", "kind": "activity", "format": "case-dilemma", "title": "Case", "text": "Decide.", "notes": "-", "minutes": 30}
    check("an activity with no debrief: must-fix", rules(cs.debrief_check(script(2, [act])), cs.FAIL) == ["a_no_debrief"])
    good = dict(act, debrief={"questions": ["What did you decide?", "What told you so?"], "minutes": 8})
    check("... two questions, 8 of its 30 minutes: none", cs.debrief_check(script(2, [good])) == [])
    check("... five questions, or minutes as many as the activity's: must-fix",
          cs.debrief_check(script(2, [dict(act, debrief={"questions": list("abcde"), "minutes": 8})]))
          and cs.debrief_check(script(2, [dict(act, debrief={"questions": ["a", "b"], "minutes": 30})])))


def skeleton_debrief(tmp):
    c = os.path.join(tmp, "prac")
    wc = os.path.join(c, "working_claude")
    os.makedirs(os.path.join(wc, "script"))
    cs.save(os.path.join(wc, "architecture.json"), {"course": {"title": "P", "course_language": "English"}, "modules": [{"module": 1}]})
    cs.save(os.path.join(wc, "programme.json"), {"academic_hour_min": 45, "topics": {"1": {"title": "One", "theory": 2, "practical": 2}}})
    cs.save(os.path.join(wc, "ilo_map.json"), {"rows": [{"module": "M01", "main_ilo_ids": ["1"], "sub_ilo_id": i, "sub_ilo": t} for i, t in
                                                        [("1.1", "Rigs a fire hose and tests the nozzle"),
                                                         ("1.2", "Decides whether the hot work permit may be signed")]]})
    sk = ms.build(c, 1)
    acts = [s for s in sk["screens"] if s["kind"] == "activity"]
    check("the skeleton writes every activity's empty debrief, its minutes the cycle's debrief row, inside the activity's",
          acts and all(s["debrief"]["questions"] == [] and 0 < s["debrief"]["minutes"] < s["minutes"] for s in acts),
          [(s["id"], s.get("debrief"), s["minutes"]) for s in acts])
    check("... listed as words to write, the debrief rule waiting for them", all("debrief.questions" in cs.to_write(sk).get(s["id"], [])
                                                                                 for s in acts) and "a_no_debrief" in cs.WAIT_FOR_WORDS)


# ------------------------------------------------------------------ the trainee page shows it
DRIVER = r"""
(async function () {
  var out = {errors: []};
  window.addEventListener('error', function (e) { out.errors.push(String(e.message)); });
  var S = function (ms) { return new Promise(function (r) { setTimeout(r, ms); }); };
  var q = function (s, r) { return (r || document).querySelector(s); }, qa = function (s, r) { return [].slice.call((r || document).querySelectorAll(s)); };
  try {
    await S(800);
    for (var k = 0; k < 4 && !q('.scr.on[data-script="q01"]'); k++) { q('#go').click(); await S(300); }
    var s = q('.scr.on[data-script="q01"]');
    qa('.opt', s).filter(function (b) { return b.textContent.trim() === 'Bridge'; })[0].click();
    q('#go').click(); await S(400);
    var box = q('.why .wfb', s), on = qa('.why .wfb li.on', s);
    out.shown = box ? getComputedStyle(box).display : 'none';
    out.on = on.map(function (li) { return li.textContent; });
    out.all = qa('.why .wfb li', s).length;
  } catch (e) { out.errors.push('driver: ' + e.message); }
  var pre = document.createElement('pre'); pre.id = 'gbtest'; pre.textContent = JSON.stringify(out); document.body.appendChild(pre);
}());
"""


def page_part(tmp):
    print("\n-- the trainee page shows why the wrong choice is wrong")
    sys.path.insert(0, os.path.join(os.path.dirname(HERE), "compile", "scripts"))
    import browser_slots
    import drawing_check
    import test_compile_module as tcm
    screens = json.loads(json.dumps(tcm.SCREENS))
    for x in screens:
        if x["id"] == "q01":
            x.update(options=["Fuel preparation room", "Bridge", "Galley"], brief="Think where the pumps are.",
                     wrong={"B": {"why": "thinks fuel is handled from the bridge", "feedback": "The bridge watches the fuel system; nothing is prepared there."},
                            "C": {"why": "mixes fuel with food", "feedback": "The galley cooks food, not fuel."}})
    c, md = tcm.new_course(tmp, tcm.script(screens=screens), build=False)
    cs.save(os.path.join(c, "working_claude", "script", "M01.build.json"), {"module": 1, "screens": {"t01": {"try_tablet": False}}})
    code, out = tcm.run(tcm.COMPILE, c, "--module", "1", "--only", "tasks")
    pages = glob.glob(os.path.join(md, "tasks", "sc1_*.html"))
    check("the set compiles", code == 0 and pages, out[-600:])
    if not pages:
        return
    p = io.open(pages[0], encoding="utf-8").read()
    check("the page carries each wrong option's feedback, found by its words - never the right option's",
          'data-for="Bridge"' in p and 'data-for="Galley"' in p and 'data-for="Fuel preparation room"' not in p)
    exe = drawing_check.find_browser()
    if not exe:
        print("  skip  no Chrome or Edge found - the page was not driven")
        return
    text = re.sub(r"<head>", '<head><base href="%s/">' % Path(os.path.dirname(pages[0])).as_uri(), p, count=1)
    i = text.rfind("</body>")
    w = os.path.join(os.path.dirname(pages[0]), "drive_wfb.html")
    io.open(w, "w", encoding="utf-8").write(text[:i] + "<script>%s</script>" % DRIVER + text[i:])
    r = browser_slots.run([exe, "--headless=new", "--no-first-run", "--mute-audio", "--user-data-dir=" + os.path.join(tmp, "prof"),
                           "--allow-file-access-from-files", "--window-size=1280,800", "--virtual-time-budget=20000", "--dump-dom",
                           Path(w).as_uri()], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=300)
    m = re.search(r'<pre id="gbtest">(.*?)</pre>', r.stdout, re.S)
    got = json.loads(html.unescape(m.group(1))) if m else {"errors": ["no result"]}
    check("no script error", not got.get("errors"), got)
    check("'Bridge' picked and checked: its feedback is shown under the answer, the other wrong one's is not",
          got.get("shown") == "block" and got.get("on") == ["The bridge watches the fuel system; nothing is prepared there."]
          and got.get("all") == 2, got)


def main():
    tmp = tempfile.mkdtemp(prefix="assess_")
    try:
        look_back_part(tmp)
        level_part()
        choices_part()
        tags_part(tmp)
        feedback_part()
        debrief_part()
        skeleton_debrief(tmp)
        page_part(os.path.join(tmp, "page"))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("\n%d passed, %d failed" % (len(PASS), len(FAIL)))
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
