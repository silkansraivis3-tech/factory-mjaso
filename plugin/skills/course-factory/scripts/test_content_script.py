# -*- coding: utf-8 -*-
"""test_content_script - Stage 3: the words are approved before the HTML, the lesson is shown on the
two tablets it runs on, there is enough theory before every task, and nothing changes unasked.

    python test_content_script.py

The example module is invented but written to the floors of knowledge/theory-rules.json. The
operator's Word edits are simulated by editing the file's XML the way Word writes it (a real Word
round trip is run separately when Word is installed - see MANIFEST 4h). Pinned:
  * TWO TABLETS (L35): part 1 of the review is the instructor tablet - every slide, and a "task
    starts" slide with the OPEN TASK button where a task begins; part 2 is the trainee tablet - the
    tasks only, each opened by its task slide, one question per screen, ending on the trainee's own
    score. No question is ever on a slide;
  * ENOUGH THEORY (L36): a clean module passes; a thin slide, thin notes, a module whose words do
    not fill its minutes, a self-check after too little theory, a question whose answer was not
    taught before it, a task written onto its slide and a self-check with too few questions are all
    found, shown at the top of the page and in the Word file, and block approval unless the operator
    approves despite them - which is recorded. Every question shows the slide that teaches its answer;
  * structure: a task no task slide opens, questions not straight after their task slide, a missing
    module check, a slide after the module check and minutes that do not add up are caught;
  * the Word file and the pending list: an untouched file reads back as nothing; typed text, tracked
    changes, comments, a deleted box and text outside the boxes are found and NOT applied; apply needs
    --confirmed, logs each change, keeps the old file; approval is undone by any later change;
  * the slide-text check (2.16.1) still runs on every screen;
  * check_script_match passes a module that says exactly the approved words, and fails a changed
    word, an extra sentence, a missing screen, a wrong correct answer and an unapproved script;
  * THE GATE (2.42.0): render and approve stop without the architecture, the ILO map, the operator's
    recorded approval of it (or after a Sub-ILO changed since), or the knowledge-base decision - each
    named; the ILO map and sources check finds a Sub-ILO taught or checked nowhere, a question without
    "sub_ilo", a "sub_ilo" the module does not own and empty "sources", blocking approval unless
    --despite-findings; a script approved before the gate stays approved, its gaps only reported.
"""
from __future__ import annotations

import contextlib
import copy
import html
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
TOOL = os.path.join(HERE, "content_script.py")
MATCH = os.path.join(HERE, "check_script_match.py")
sys.path.insert(0, HERE)
import content_script as cs  # noqa: E402
import gate_fixture  # noqa: E402
LV, EN = cs.LABELS["lv"], cs.LABELS["en"]
PASS, FAIL = [], []

S01_TEXT = ("Liquefied gases are carried as liquids only because the ship keeps them cold, under pressure, or both.\n"
            "LNG is mostly methane and boils at about -162 °C at atmospheric pressure, so it is carried fully refrigerated.\n"
            "Propane boils at -42 °C and butane at -0.5 °C; small ships carry them fully pressurised at ambient temperature.\n"
            "If the containment fails, the liquid boils off at once and forms a heavy, cold vapour cloud that can burn, explode or displace oxygen.\n"
            "Tanks, pipes, valves, gas detection and emergency shutdown all exist to keep the cargo liquid and inside its containment.")
S01_NOTES = ("- Ask who has sailed on a gas tanker, and with which cargo.\n"
             "- Ask: what happens to liquid at -162 °C on a warm steel deck?\n"
             "- Stress: boil-off never stops; it is managed.")
S02_TEXT = ("Fully pressurised ships carry LPG and ammonia at ambient temperature in pressure vessels designed for about 18 bar; most are under 5,000 m³.\n"
            "Semi-pressurised, semi-refrigerated ships cool the cargo and hold it at about 5 to 7 bar, down to about -48 °C, or -104 °C for ethylene.\n"
            "Fully refrigerated ships carry large LPG cargoes at about -50 °C and LNG at about -162 °C, just above atmospheric pressure.\n"
            "The colder the cargo, the less pressure the tank must hold - and the more insulation and boil-off handling the ship needs.")
S02_NOTES = ("- Draw the propane pressure-temperature line; mark the three ship types on it.\n"
             "- Ask which type suits a short coastal trade, and which an ocean voyage.\n"
             "- Point out the ethylene carrier.")
S03_TEXT = ("The IGC Code names four cargo containment systems.\n"
            "Independent type A tanks are prismatic, built for less than 0.7 bar, and need a full secondary barrier.\n"
            "Independent type B tanks - spherical Moss tanks or prismatic SPB tanks - are designed in such detail that a partial secondary barrier is enough.\n"
            "Independent type C tanks are pressure vessels, cylindrical or bilobe, and need no secondary barrier at all.\n"
            "Membrane tanks are thin metal barriers that rely on the hull, through the insulation, for their strength, and need a full secondary barrier.")
S03_NOTES = ("- Let the room name each tank type on the model first.\n"
             "- Ask: why does a pressure vessel need no secondary barrier?\n"
             "- Stress: how likely a leak is decides the barrier.")

RECAP_TEXT = ("Kept liquid - cold, under pressure, or both\n"
              "Three ship types - fully pressurised, semi-refrigerated, fully refrigerated\n"
              "Tank types - independent A, B, C and membrane\n"
              "The barrier follows the risk - the more likely a leak, the fuller the secondary barrier")
RECAP_NOTES = ("- Read each point aloud and ask the room for one example from their own ships.\n"
               "- Point back to the 3D model of the tank types before the module check.\n"
               "- Then press Next: the module check opens on the trainee tablets.")

SCRIPT = {
    "module": 1, "title": "Gas tankers", "course_language": "English", "operator_language": "lv", "status": "draft",
    "minutes_allocated": 23,
    "active_why": "a 23-minute example module: its plain slides set the scene for the checks",
    "operator_facts": [{"fact": "On our simulator the ESD button is on the left console.", "where": "s03"}],
    "sources": ["IGC Code 2016: 1.2, 4.21-4.24 (containment systems)", "SIGTTO Liquefied Gas Handling Principles, 4th ed.: ch. 1-2"],
    "screens": [
        {"id": "s01", "sub_ilo": "1.1", "kind": "slide", "title": "Why gas tankers are different", "text": S01_TEXT, "visual_kind": "photo", "layout": "section",
         "visual": "Photograph of a membrane LNG carrier alongside", "picture": {"kind": "photo", "aspect": "4:3", "shows": "A membrane LNG carrier alongside"}, "notes": S01_NOTES, "minutes": 5},
        {"id": "s02", "sub_ilo": "1.1", "kind": "slide", "title": "Three ways to keep the cargo liquid", "text": S02_TEXT, "visual_kind": "model_3d",
         "visual": "3D model of a semi-refrigerated tank - turn it and cut it open to see its insulation and its cooling coil",
         "picture": {"kind": "3d", "aspect": "4:3", "shows": "A semi-refrigerated tank, cut open"}, "notes": S02_NOTES, "minutes": 4},
        {"id": "s06", "sub_ilo": "1.1", "kind": "slide", "active": "worked-example", "title": "Setting the carriage temperature, worked",
         "text": "Cargo: propane on a fully refrigerated ship | look up its boiling point\n"
                 "Propane boils at -42 °C at atmospheric pressure | the tank is held just above it\n"
                 "Set the cargo temperature | about -42 °C",
         "ask": "Your turn: at what temperature is butane carried on a fully refrigerated ship?",
         "reveal": "Just above its boiling point: about -0.5 °C.", "visual_kind": "schematic",
         "visual": "A thermometer scale with the boiling points of propane and butane marked",
         "picture": {"kind": "figure", "aspect": "4:3", "shows": "A thermometer scale with the boiling points of propane and butane"},
         "notes": "- Work the propane line with the room, step by step, on the scale.\n- Then the room's turn: butane, alone, "
                  "before the answer opens.\n- Ask why the tank is held just above the boiling point, not below it.",
         "minutes": 1},
        {"id": "t01", "kind": "task-slide", "opens": "SC1", "title": "Self-check 1 - keeping the cargo liquid",
         "text": "A short self-check opens on your tablet now: three questions on why gas is carried cold or under pressure.",
         "notes": "Press OPEN TASK. Give three minutes and watch who hesitates.", "minutes": 3},
        {"id": "q01", "sub_ilo": "1.1", "kind": "self-check", "set": "SC1", "question": "At what temperature is LNG carried near atmospheric pressure?",
         "options": ["About -162 °C", "At room temperature, under pressure", "About -42 °C"], "correct": "A",
         "wrong": {"B": {"why": "mixes LNG up with pressurised LPG", "feedback": "Methane cannot be held liquid by pressure at room temperature."},
                   "C": {"why": "takes propane's boiling point for LNG's", "feedback": "That is propane's boiling point; methane boils much colder."}},
         "feedback": "LNG is fully refrigerated: about -162 °C, just above atmospheric pressure.", "mechanic": "tap to choose"},
        {"id": "q02", "sub_ilo": "1.1", "kind": "self-check", "set": "SC1", "question": "Sort the cargoes by the ship that usually carries them.",
         "mechanic": "categorise", "answer": "Fully pressurised: LPG in small ships; ammonia\nFully refrigerated: LNG; large LPG cargoes",
         "brief": "Ask how big the cargo is and how cold it has to be kept.",
         "feedback": "Small LPG ships and ammonia carriers hold the cargo under pressure; LNG and large LPG cargoes are carried cold."},
        {"id": "q03", "sub_ilo": "1.1", "kind": "self-check", "set": "SC1", "question": "Set the temperature at which ethylene is carried.",
         "mechanic": "set_value", "visual_kind": "schematic", "visual": "A thermometer scale from -170 °C to +20 °C with a slider",
         "brief": "Ethylene boils between LNG and propane.",
         "answer": "-104 °C ± 4, range -170 to 20", "feedback": "Ethylene is carried on semi-refrigerated ships, at about -104 °C."},
        {"id": "s03", "sub_ilo": "1.2", "kind": "slide", "title": "Four containment systems", "text": S03_TEXT, "visual_kind": "model_3d", "layout": "visual_wide",
         "visual": "3D model of the four tank types in a hull section - turn it, and cut each one open; a real photo of a membrane tank's insulation beside it (L57)",
         "picture": {"kind": "3d", "aspect": "16:9", "shows": "The four tank types in a hull section"}, "notes": S03_NOTES, "minutes": 3},
        {"id": "s04", "kind": "slide", "recap": True, "title": "What to take away", "text": RECAP_TEXT, "visual_kind": "none",
         "visual": "", "notes": RECAP_NOTES, "minutes": 2},
        {"id": "t02", "kind": "task-slide", "opens": "MC", "title": "Module check - gas tankers",
         "text": "The module check opens on your tablet now: five questions on the whole module. Your score is for you.",
         "notes": "Press OPEN TASK when the room is ready.", "minutes": 5},
        {"id": "m01", "sub_ilo": "1.2", "kind": "module-check", "set": "MC", "question": "Tap the tank that relies on the hull for its strength.",
         "mechanic": "hotspot", "visual_kind": "model_3d", "visual": "The same 3D hull section with the four tank types",
         "bloom": 2, "bloom_why": "the trainee tells the tank types apart by what holds them up",
         "answer": "Type A prismatic tank\nType B Moss sphere\nMembrane tank *\nType C cylinder",
         "wrong": {"Type A prismatic tank": {"why": "thinks a prismatic shape means hull support", "feedback": "A type A tank stands on its own supports."},
                   "Type B Moss sphere": {"why": "thinks the sphere's skirt is the hull", "feedback": "A Moss sphere carries its own load on a skirt."},
                   "Type C cylinder": {"why": "mixes up a pressure vessel with hull support", "feedback": "A pressure vessel is self-supporting."}},
         "feedback": "Membrane tanks are supported by the hull."},
        {"id": "m02", "sub_ilo": "1.1", "kind": "module-check", "set": "MC", "question": "What is LNG mostly?", "mechanic": "single_choice",
         "options": ["Propane", "Methane", "Ammonia"], "correct": "B", "feedback": "LNG is mostly methane.",
         "wrong": {"A": {"why": "mixes LNG up with LPG", "feedback": "Propane is the main part of LPG, not of natural gas."},
                   "C": {"why": "mixes LNG up with a chemical gas", "feedback": "Ammonia is a chemical gas carried on LPG ships."}}},
        {"id": "m03", "sub_ilo": "1.2", "kind": "module-check", "set": "MC", "question": "Match each tank type with the secondary barrier it needs.",
         "mechanic": "match", "answer": "Type A = full secondary barrier\nType B = partial secondary barrier\nType C = no secondary barrier",
         "brief": "Ask how well each tank's way of failing is known.",
         "feedback": "The more is known about how a tank would fail, the less secondary barrier it needs."},
        {"id": "m04", "sub_ilo": "1.1", "kind": "module-check", "set": "MC", "question": "Roughly what pressure are fully pressurised LPG tanks designed for?",
         "mechanic": "single_choice", "options": ["About 18 bar", "About 0.25 bar", "About 1 bar"], "correct": "A", "feedback": "About 18 bar.",
         "visual_kind": "photo", "visual": "Photograph of the pressure gauge on a fully pressurised LPG tank",
         "wrong": {"B": {"why": "takes a refrigerated tank's pressure", "feedback": "That is a refrigerated tank, kept just above atmospheric."},
                   "C": {"why": "thinks pressurised means near atmospheric", "feedback": "At 1 bar propane would boil away at ambient temperature."}}},
        {"id": "m05", "sub_ilo": "1.1", "kind": "module-check", "set": "MC", "question": "Put these cargoes in order, coldest first, as they are carried.",
         "mechanic": "order", "answer": "LNG at about -162 °C\nEthylene at about -104 °C\nPropane at about -42 °C",
         "brief": "Compare the boiling points taught on the ship types.",
         "feedback": "LNG is the coldest; propane on a fully refrigerated ship is carried at about -42 °C."}]}

W = cs.W


def check(name, ok, detail=""):
    (PASS if ok else FAIL).append(name)
    print(("  ok    " if ok else "  FAIL  ") + name + (("  -> " + str(detail)[:500]) if detail and not ok else ""))


def run(*a):
    p = subprocess.run([sys.executable] + list(a), capture_output=True, text=True, encoding="utf-8", errors="replace")
    return p.returncode, p.stdout + p.stderr


def cs_run(*a):
    return run(TOOL, *a)


def new_course(tmp, name, script=SCRIPT, gate=True):
    c = os.path.join(tmp, name)
    os.makedirs(os.path.join(c, "working_claude", "script"))       # L44: the factory's own files
    io.open(os.path.join(c, "working_claude", "script", "M01.json"), "w", encoding="utf-8").write(json.dumps(script, ensure_ascii=False))
    io.open(os.path.join(c, "working_claude", "FEEDBACK_LOG.md"), "w", encoding="utf-8").write(
        "# log\n\n| # | Date | Stage · module · where | What the operator said | What changed | Operator-stated fact? |\n|---|---|---|---|---|---|\n"
        "| 1 | 2026-10-01 | 3 · M01 · s02 | type C tanks here are tested to 7 bar | used it | yes |\n")
    if gate:                                                         # 2.42.0: approved ILO map + KB decision first
        gate_fixture.open_gate(c)
    return c


def edit_docx(path, fn):
    with zipfile.ZipFile(path) as z:
        parts = {n: z.read(n) for n in z.namelist()}
    doc = parts["word/document.xml"].decode("utf-8")
    doc, extra = fn(doc)
    parts["word/document.xml"] = doc.encode("utf-8")
    parts.update(extra)
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for n, b in parts.items():
            z.writestr(n, b)


def box(doc, tag):
    return re.search(r'<w:sdt><w:sdtPr><w:alias[^>]*/><w:tag w:val="%s"/>.*?</w:sdt>' % re.escape(tag), doc, re.S)


def screen(script, sid):
    return [x for x in script["screens"] if x["id"] == sid][0]


def rules_of(script):
    return [f["rule"] for f in cs.theory_findings(script)[0]]


def lv(key, **kw):
    return html.escape(LV[key].format(**kw) if kw else LV[key])


def groups_part():
    """groups of trainees: slides the same for all, a question with "group" for that group only; the task rules per group"""
    print("\n-- groups of trainees")
    g = json.loads(json.dumps(SCRIPT))
    g["groups"] = {"T": "Ship technicians", "N": "Ship navigators"}
    check("a script with groups and no grouped question is valid, and its findings are those of the same script without groups",
          not cs.group_problems(g) and sorted(f["detail"] for f in cs.all_findings(g)) == sorted(f["detail"] for f in cs.all_findings(SCRIPT)))
    for sid in ("m01", "m03", "m05"):
        screen(g, sid)["group"] = "N"
    probs = cs.validate(g)
    check("questions for one group: valid when each group is declared and has a question in every set", not cs.group_problems(g), probs)
    found = cs.all_findings(g)
    tech = [f for f in found if "Ship technicians" in f["detail"]]
    check("the module check is counted per group: the technicians' path (two single-choice questions) has too few questions, "
          "too few ways of answering and too much single choice - the navigators' path none of that",
          {"t_mc_small", "m_too_much_choice"} <= {f["rule"] for f in tech}
          and not [f for f in found if "Ship navigators" in f["detail"] and f["rule"] in ("t_mc_small", "m_mix")], [(f["rule"], f["detail"]) for f in found])
    check("... which the whole set, the mix no trainee sees, would never have shown",
          not {"t_mc_small", "m_too_much_choice"} & {f["rule"] for f in cs.theory_check(g)[0] + cs.media_check(g)}, found)
    bad = json.loads(json.dumps(g))
    screen(bad, "q01")["group"] = "X"
    screen(bad, "s01")["group"] = "T"
    probs = cs.group_problems(bad)
    check("a group not declared, and a slide with a group, are problems", any("'X'" in p for p in probs) and any(p.startswith("s01:") for p in probs), probs)
    one = json.loads(json.dumps(g))
    one["groups"] = {"T": "Ship technicians"}
    check("one group is not groups", any("two or more" in p for p in cs.group_problems(one)), cs.group_problems(one))
    alone = json.loads(json.dumps(g))
    for sid in ("q01", "q02", "q03"):
        screen(alone, sid)["group"] = "T"
    check("a set with no question for a group is a problem - every group answers every set",
          any("Ship navigators" in p and "no question" in p for p in cs.group_problems(alone)), cs.group_problems(alone))
    g["operator_language"] = "en"
    tmp = tempfile.mkdtemp()
    try:
        page = cs.render_html(tmp, g)
        doc, labels = cs.build_docx(tmp, g)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    check("the review page says who the groups are and marks each question's group",
          "Ship technicians (T)" in page and page.count("Only for: Ship navigators") == 3, page[-2000:])
    check("the Word file marks each question's group too", sum("Only for: Ship navigators" in x for x in labels) == 3, labels[-12:])


def photo_task_part():
    """IGF Basic M01 (2026-12-02): photographs on three slides, none on any of its five question screens or two room
    activities; 65 % of its minutes active. t_task_photo, v_room_bare and t_active_share catch each"""
    print("\n-- real photographs in the tasks, and the active share")
    sl = lambda i, vk="schematic", mins=2, **kw: dict({"id": i, "kind": "slide", "title": "Slide " + i, "text": "The fuel tank and the vent mast.",
                                                       "visual_kind": vk, "visual": "the fuel tank", "minutes": mins}, **kw)
    q = lambda i, st, vk="none": {"id": i, "kind": "self-check", "set": st, "mechanic": "hotspot", "question": "Tap the vent mast.",
                                  "answer": "Vent mast", "visual_kind": vk, "minutes": 1}
    act = {"id": "a01", "kind": "activity", "title": "Read the tank log", "text": "Pairs read the tank pressure log.",
           "visual_kind": "none", "visual": "", "minutes": 3}
    base = {"module": 1, "operator_language": "en", "screens": [
        sl("s01", "photo"), sl("s02"), {"id": "t01", "kind": "task-slide", "opens": "SC1", "minutes": 2}, q("q01", "SC1"),
        q("q02", "SC1"), act, sl("s03", active=True, mins=10)]}
    rules = lambda s: [f["rule"] for f in cs.photo_task_findings(s)]
    check("a set naming things a camera shows, with no question on a photograph, in a module with photographs: t_task_photo; "
          "a room activity about them with nothing on its screen: v_room_bare", rules(base) == ["t_task_photo", "v_room_bare"], rules(base))
    ok = json.loads(json.dumps(base))
    screen(ok, "q02")["visual_kind"] = "photo_to_take"
    screen(ok, "a01")["visual_kind"] = "chart"
    check("one question on a photograph to take, and a chart on the activity, clear both", rules(ok) == [], rules(ok))
    office = json.loads(json.dumps(base))
    screen(office, "s01")["visual_kind"] = "schematic"
    check("a module whose slides show no photograph is not asked (an office course's \"panel\" is a screen's)", rules(office) == [], rules(office))
    check("both are notes", all(f["level"] == cs.NOTE for f in cs.photo_task_findings(base)))
    low = cs.active_findings(base)
    check("4 of 19 minutes plain (79 % active): no finding", low == [], low)
    lazy = json.loads(json.dumps(base))
    screen(lazy, "s02")["minutes"] = 6
    low = cs.active_findings(lazy)
    check("8 of 23 minutes plain (65 % active, IGF M01's share) is under two-thirds - a note", [f["level"] for f in low] == [cs.NOTE], low)


def theory_before_task_part():
    """a task that works something out comes after a worked example of it on its Sub-ILO; a calculation's own words are
    judged when its answer brings only new numbers; a slide of short points teaches its full words, its points show the term"""
    print("\n-- theory before the task: a worked example before a sum (PM M03 q16: the rule stated, the sum never worked)")
    rule = "Cash balance is the money in at the start, plus the receipts, minus the payments of the month."

    def sl(sid, text, sub="3.1", **kw):
        return dict({"id": sid, "kind": "slide", "sub_ilo": sub, "title": "Cash balance", "text": text, "notes": "- n", "minutes": 3}, **kw)

    def mod(*screens):
        return {"module": 3, "course_language": "English", "operator_language": "en", "screens": list(screens) + [
            {"id": "t09", "kind": "task-slide", "opens": "MC", "title": "Module check", "text": "It opens now.", "notes": "- Go.", "minutes": 5}]}

    def q(sid, **kw):
        return dict({"id": sid, "kind": "module-check", "set": "MC", "sub_ilo": "3.1", "feedback": "See the slide."}, **kw)
    q16 = q("q16", mechanic="calculate", bloom=3, answer="-3000 EUR ± 0",
            question="The project starts the month with EUR 2,000, receives EUR 5,000 and pays EUR 10,000. What is the cash balance at the end of the month?")
    found = lambda m: [(f["rule"], f["screen"]) for f in cs.theory_check(m)[0] if f["rule"] in ("t_no_worked_example", "t_not_taught", "t_term_not_shown")]
    check("a calculation after the rule alone, never worked, is a must-fix: no worked example before it",
          found(mod(sl("s15", rule), q16)) == [("t_no_worked_example", "q16")], found(mod(sl("s15", rule), q16)))
    worked = sl("s14", "Start: EUR 1,000 | plus receipts EUR 4,000 | minus payments EUR 6,000\nEnd of the month | EUR -1,000",
                active="worked-example", ask="Your turn: start EUR 500, receipts EUR 700, payments EUR 2,000?", reveal="EUR -800.")
    check("... a worked example of it on the same Sub-ILO before the task: nothing to say", found(mod(sl("s15", rule), worked, q16)) == [],
          found(mod(sl("s15", rule), worked, q16)))
    check("... a worked example on another Sub-ILO does not count",
          ("t_no_worked_example", "q16") in found(mod(sl("s15", rule), dict(worked, sub_ilo="3.2"), q16)))
    act = {"id": "a14", "kind": "activity", "sub_ilo": "3.1", "title": "Work the month's cash balance",
           "text": "Start EUR 1,000, receipts EUR 4,000, payments EUR 6,000: the cash balance at the end of the month.",
           "notes": "- Pairs.\n- Debrief: start plus receipts minus payments.", "minutes": 15}
    check("an activity screen on the Sub-ILO has worked it: no ask/reveal slide needed as well (IT M01/M02)",
          found(mod(sl("s15", rule), act, q16)) == [], found(mod(sl("s15", rule), act, q16)))
    ev = q("q17", mechanic="calculate", bloom=3, answer="1200 EUR ± 0",
           question="Earned value: the work package is 40 % complete against a planned budget of EUR 3,000. What is its earned value?")
    check("a calculation whose answer is only new numbers is judged on the question's own words - untaught words are found",
          ("t_not_taught", "q17") in found(mod(sl("s15", rule), worked, ev)), found(mod(sl("s15", rule), worked, ev)))
    pick = q("q18", mechanic="single_choice", question="What does the cash balance add to the money at the start?",
             options=["The receipts", "The invoices", "The budget"], correct="A")
    pts = sl("s15", rule, points="Money at the start\nPlus what comes in\nMinus what goes out")
    check("a slide of short points: its full words count as taught - the instructor says them",
          found(mod(pts, pick)) == [], found(mod(pts, pick)))
    said = q("q19", mechanic="single_choice", question="Which document fixes the dock hire rate?",
             options=["The charter party", "The invoice", "The budget"], correct="A")
    bare = sl("s15", "Dock hire is paid by the day.", notes="Say: The charter party fixes the dock hire rate.")
    check("an answer taught only in a slide's instructor notes is taught (the notes count)",
          found(mod(bare, said)) == [], found(mod(bare, said)))
    check("... and an answer taught nowhere is a gate must-fix",
          [f["level"] for f in cs.theory_check(mod(sl("s15", "Dock hire is paid by the day."), said))[0]
           if f["rule"] == "t_not_taught"] == [cs.FAIL])


def readiness_part():
    """the cold trainee (agents/task-readiness.md): its packets hold the slides before each question and never the answer;
    what it records is a must-fix until cleared"""
    print("\n-- the cold trainee: only the slides before the task, never the answer; its findings block until cleared")
    tmp = tempfile.mkdtemp(prefix="cs_cold_")
    try:
        c = new_course(tmp, "c")
        code, out = cs_run("readiness", c, "--module", "1")
        packets = json.loads(out)
        q01 = next(x for x in packets if x["id"] == "q01")
        m02 = next(x for x in packets if x["id"] == "m02")
        check("a packet per question: the slides before its task only, the question, the options unmarked",
              code == 0 and len(packets) == 8 and len(q01["slides"]) == 3 and len(m02["slides"]) == 5
              and q01["items"] == screen(SCRIPT, "q01")["options"], (code, out[:300]))
        q02 = next(x for x in packets if x["id"] == "q02")
        check("... never the answer: no feedback, no '*', a sort's groups and cargoes in no telling order, a value to set offers nothing",
              "feedback" not in out and "*" not in json.dumps(q02) and "Fully pressurised" in q02["items"]
              and next(x for x in packets if x["id"] == "q03")["items"] == [], q02)
        f = os.path.join(tmp, "cold.json")
        cs.save(f, [{"id": "m04", "kind": "unclear", "what": "the unit is not said", "fix": "say: in bar"}])
        code, out = cs_run("readiness", c, "--module", "1", "--record", f)
        found = [x for x in cs.all_findings(cs.load(cs.paths(c, 1)["script"]), c) if x["rule"] == "r_cold"]
        check("its findings are recorded and each is a must-fix on that question", code == 0 and len(found) == 1
              and found[0]["level"] == cs.FAIL and found[0]["screen"] == "m04" and found[0]["fix"] == "say: in bar", (out, found))
        code, out = cs_run("approve", c, "--module", "1", "--by", "Aleksis")
        check("... approval waits for it", code == 1 and "the unit is not said" in out, out)
        rec = cs.load(cs.readiness_path(c, 1))
        rec["findings"][0]["cleared"] = "m04 now asks for the pressure in bar"
        cs.save(cs.readiness_path(c, 1), rec)
        check("... cleared, it is gone", not [x for x in cs.all_findings(cs.load(cs.paths(c, 1)["script"]), c) if x["rule"] == "r_cold"])
        cs.save(f, [{"id": "zz", "kind": "missing", "what": "x", "fix": "y"}])
        check("a finding on no question, or without its fix, is not recorded", cs_run("readiness", c, "--module", "1", "--record", f)[0] == 1)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def hours_part():
    """the programme's split: a module's activity minutes are the programme's practical time, to the minute"""
    print("\n-- practical minutes against the programme (3 h practical of 45 min = 135 min)")
    tmp = tempfile.mkdtemp(prefix="cs_hours_")
    try:
        c = new_course(tmp, "c", gate=False)
        io.open(os.path.join(c, "working_claude", "programme.json"), "w", encoding="utf-8").write(json.dumps(
            {"academic_hour_min": 45, "topics": {"1": {"title": "M1", "theory": 2, "practical": 3}}}))
        make = lambda *mins: {"module": 1, "screens": [
            {"id": "a%d" % i, "kind": "activity", "title": "Run %d" % i, "minutes": m} for i, m in enumerate(mins, 1)]
            + [{"id": "s01", "kind": "slide", "minutes": 30}]}
        over = cs.hours_findings(c, make(100, 80, 79))                     # M06: 259 against 135
        check("activities over the programme's practical time: a must-fix with both numbers, the difference and the activities",
              len(over) == 1 and over[0]["level"] == cs.FAIL and over[0]["rule"] == "t_practical_over"
              and "259 min" in over[0]["detail"] and "135 min of practical" in over[0]["detail"]
              and "Move or shorten 124 min" in over[0]["detail"] and "(100 min)" in over[0]["detail"]
              and "worked example" in over[0]["detail"], over)
        short = cs.hours_findings(c, make(60, 60))
        check("activities short of it: a must-fix naming the minutes to add",
              len(short) == 1 and short[0]["level"] == cs.FAIL and short[0]["rule"] == "t_practical_short"
              and "Add 15 min" in short[0]["detail"], short)
        check("activities exactly the programme's practical time: nothing", not cs.hours_findings(c, make(75, 60)))
        check("a module the programme has no hours for is not judged", not cs.hours_findings(c, dict(make(10), module=9)))
        check("the check is part of all_findings, so render and approve stop on it",
              any(f["rule"] == "t_practical_over" for f in cs.all_findings(make(200), c)))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def check_matches_approve_part():
    """check and render count every must-fix approve stops on - a fact-check verdict included (a course's check said
    "No must-fix open" for nine modules that approve then refused on unjudged claims and numbers in no source)"""
    print("\n-- check counts what approve counts")
    fail = {"where": "s02", "screen": "s02", "field": "text", "level": cs.FAIL, "rule": "f_not_judged", "fix": "",
            "detail": "1 of 148 claims not judged yet"}
    keep = cs.fact_findings
    cs.fact_findings = lambda course, script: [fail]
    try:
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            must = cs.print_findings(None, SCRIPT, [])
        approve_must = len(cs.blocking(cs.all_findings(SCRIPT, None)))
        check("a fact-check must-fix is printed by check and counted, the same number approve stops on",
              must == approve_must and must >= 1 and "1 of 148 claims not judged yet" in out.getvalue(), (must, approve_must))
    finally:
        cs.fact_findings = keep
    groups = [h for h, _ in cs.finding_groups(SCRIPT, None)]
    check("every check approve reads has its heading in check's output (one list, finding_groups)",
          len(groups) == len(set(groups)) and any("facts check" in h for h in groups) and any("activities check" in h for h in groups), groups)


def skeleton_part():
    """a skeleton's empty word fields (module_skeleton.py): one must-fix that lists them, the checks that read them wait"""
    print("\n-- a skeleton's words to write: one must-fix, the checks that read the words wait for them")
    check("a written script has nothing to write - its empty fields are not a skeleton's (no \"to_write\")",
          cs.to_write(SCRIPT) == {} and not [x for x in cs.validate(SCRIPT) if x.startswith("words still to write")])
    sk = copy.deepcopy(SCRIPT)
    s1 = screen(sk, "s01")
    s1.update(text="", notes="", to_write="Teach 1.1 ...")
    sk.update(skeleton={"made": "2026-11-27"}, sources=[])
    tw = cs.to_write(sk)
    check("a screen with \"to_write\" lists its empty word fields; a skeleton's empty sources are the script's own",
          tw.get("s01") == ["text", "notes"] and tw.get("") == ["sources"], tw)
    probs = cs.validate(sk)
    check("validate says it once, the screens grouped by what they miss", probs and probs[0].startswith("words still to write")
          and "s01: text, notes" in probs[0], probs[:2])
    plain = copy.deepcopy(sk)
    del screen(plain, "s01")["to_write"]
    check("the content hash leaves the hint out (render drops it once the screen is written, the approval holds)",
          cs.content_hash(sk) == cs.content_hash(plain))
    tmp = tempfile.mkdtemp(prefix="cs_skeleton_")
    try:
        sk2 = copy.deepcopy(SCRIPT)
        sk2["minutes_allocated"] = float(sk2.get("minutes_allocated") or 0) + 7
        for sid in ("s01", "s02"):
            screen(sk2, sid)["to_write"] = "Teach ..."
        screen(sk2, "s02").update(text="", notes="")
        c = new_course(tmp, "c", sk2)
        held = [f for f in cs.theory_findings(sk2)[0] if f["rule"] == "t_not_taught"]
        code, out = cs_run("check", c, "--module", "1")
        check("check: the words to write and a structural problem (the minutes) are must-fixes; 'not taught before' (the "
              "empty slide's words) waits for the words", held and code == 1 and "words still to write" in out
              and "must be equal (L1)" in out and held[0]["detail"] not in out, out[-1500:])
        cs_run("render", c, "--module", "1")
        got = cs.load(cs.paths(c, 1)["script"])
        check("render drops the hint of a written screen and keeps the one still to write",
              "to_write" not in screen(got, "s01") and "to_write" in screen(got, "s02"), [screen(got, x).get("to_write") for x in ("s01", "s02")])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def expert_change_part():
    """the expert's change after the ILO review reaches the work: an approved script stops status, render and the build"""
    print("\n-- the expert changed an outcome after the script was approved: status, render and the build stop")
    tmp = tempfile.mkdtemp(prefix="cs_basis_")
    try:
        c = new_course(tmp, "c")
        rp = os.path.join(c, "working_claude", "pedagogy_review.json")
        cs.save(rp, {"modules": {"1": {"rows": {"1.1": {"proposed": {"level": 2}}, "1.2": {"proposed": {"level": 2}}}}}})
        code, out = cs_run("approve", c, "--module", "1", "--by", "Aleksis")
        script = cs.load(cs.paths(c, 1)["script"])
        check("approve records what the script is written against (based_on: the Sub-ILOs and the review's rows)",
              code == 0 and set(script["based_on"]["sub_ilos"]) == {"1.1", "1.2"} and set(script["based_on"]["review"]) == {"1.1", "1.2"}, out)
        code, out = cs_run("status", c, "--module", "1")
        check("... nothing changed: approved", code == 0 and "approved by Aleksis" in out, out)
        rev = cs.load(rp)
        rev["modules"]["1"]["rows"]["1.1"]["proposed"]["level"] = 4
        cs.save(rp, rev)
        code, out = cs_run("status", c, "--module", "1")
        check("the level the review settled on changed after approval: status stops, naming the Sub-ILO and the review row",
              code == 1 and "Sub-ILO 1.1" in out and "row 1.1" in out and "Sub-ILO 1.2" not in out, out)
        code, out = cs_run("render", c, "--module", "1")
        check("... render stops too", code == 2 and "Sub-ILO 1.1" in out, out)
        code, out = run(os.path.join(HERE, "..", "compile", "scripts", "compile_module.py"), c, "--module", "1")
        check("... and the build stops before anything is built", code == 2 and "Sub-ILO 1.1" in out, out)
        os.makedirs(os.path.join(c, "modules", "module01"), exist_ok=True)
        code, out = run(os.path.join(HERE, "..", "compile", "scripts", "build_module.py"), c, "--module", "1")
        check("... build_module too, before its first stage", code == 2 and "Sub-ILO 1.1" in out, out)
        rev["modules"]["1"]["rows"]["1.1"]["proposed"]["level"] = 2
        cs.save(rp, rev)
        ap = os.path.join(c, "working_claude", "architecture.json")
        arch = cs.load(ap)
        arch["modules"][0]["sub_ilos"][1]["text"] = "Identify the cargo containment systems and explain the secondary barrier each needs."
        cs.save(ap, arch)
        code, out = cs_run("status", c, "--module", "1")
        check("a Sub-ILO re-worded after approval: status stops, naming it", code == 1 and "Sub-ILO 1.2" in out and "1.1" not in out, out)
        arch["modules"][0]["sub_ilos"][1]["text"] = gate_fixture.DEFAULT_SUBS[1]["text"]
        cs.save(ap, arch)
        rev["modules"]["1"]["rows"]["1.2"]["expert_notes"] = [{"said": "Say which tank.", "on": "2026-11-20", "done": "done"}]
        cs.save(rp, rev)
        check("the expert's note on a row is a change too", cs_run("status", c, "--module", "1")[0] == 1)
        rev["modules"]["1"]["rows"]["1.2"]["expert_notes"][0]["done"] = "the task names the tank - working_claude/script/M01.json"
        cs.save(rp, rev)
        check("... the factory's own 'done' on it is not", cs.basis_changes(c, cs.load(cs.paths(c, 1)["script"])) == ["the outcome review's row 1.2 "
              "(pedagogy_review.json): the proposal or the experts' answer changed"], cs.basis_changes(c, cs.load(cs.paths(c, 1)["script"])))
        script = cs.load(cs.paths(c, 1)["script"])
        script.pop("based_on")
        cs.save(cs.paths(c, 1)["script"], script)
        code, out = cs_run("status", c, "--module", "1")
        check("a script approved before based_on was recorded gets a note, not a stop", code == 0 and "note:" in out, out)
        lv = cs.bloom_of(c, dict(SCRIPT, operator_language="en"))
        check("the Bloom map takes the level the review settled on, not the verb's",
              {s["id"]: s["level"] for s in lv["subs"]} == {"1.1": 2, "1.2": 2}, lv["subs"])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main():
    tmp = tempfile.mkdtemp(prefix="cs_")
    try:
        print("-- render: the lesson on its two tablets")
        c = new_course(tmp, "c1")
        code, out = cs_run("render", c, "--module", "1")
        p = cs.paths(c, 1)
        page = io.open(p["review"], encoding="utf-8").read()
        check("render writes the review page and the Word file, with no problems", code == 0 and os.path.isfile(p["docx"]) and "problems" not in out, out)
        check("the page is in the operator's language, the course text marked English",
              '<html lang="lv">' in page and '<span class="verb" lang="en">Four containment systems</span>' in page)
        ck = new_course(tmp, "check")
        pk = cs.paths(ck, 1)
        before = io.open(pk["script"], encoding="utf-8", newline="").read()
        code, out = cs_run("check", ck, "--module", "1")
        check("check prints the findings and writes nothing - no review page, no Word file, the script's text untouched",
              not os.path.exists(pk["review"]) and not os.path.exists(pk["docx"]) and
              io.open(pk["script"], encoding="utf-8", newline="").read() == before and "must-fix" in out, out[-300:])
        check("... and exits 1 only while a must-fix is open", code == (0 if "No must-fix open" in out else 1), code)
        import preflight
        bad = copy.deepcopy(SCRIPT)
        s1 = bad["screens"][0]
        s1["points"] = "Cold\nPressure\nBoth"                      # the points say as much as the text
        s1["text"] = "Kept liquid."
        cp = new_course(tmp, "preflight", bad)
        seen = []
        lines, red = preflight.run(cp, 1, fit_fn=lambda c_, m_, sids: seen.append(sids) or (1, "  s01 - section: DOES NOT FIT - x"))
        txt = "\n".join(lines)
        check("preflight lists the shape rule check hides, the words on screen and the fit, red, in one list",
              red >= 3 and "the points say as much as the text" in txt and "words on screen" in txt and "DOES NOT FIT" in txt
              and "s01" in seen[0], txt[-600:])
        code, out = cs_run("preflight", cp, "--module", "1", "--no-fit")
        check("... exit 1 while red; --no-fit leaves the fit check out", code == 1 and "RED" in out and "quick fit" not in out, out[-300:])
        slide = lambda n, **kw: {"screens": [dict({"id": "s01", "kind": "slide", "title": "T", "text": " ".join("tank" for _ in range(n))}, **kw)]}
        check("the words limit: 35 hard, a layout's own limit where the slide names one",
              not preflight.word_problems(slide(34)) and preflight.word_problems(slide(36))
              and preflight.word_problems(slide(30, layout="photo-full")) and not preflight.word_problems(slide(55, layout="steps")),
              (preflight.word_problems(slide(36)), cs.LAYOUTS["photo-full"]["words"]))
        tbl = {"screens": [{"id": "s08", "kind": "slide", "title": "Tank limits",
                            "text": "\n".join("Item %s here | value goes here" % n for n in ("one", "two", "three", "four")),
                            "ask": "Which limit applies when loading starts today?",
                            "reveal": "The lower limit applies; the higher one is for stripping only."}]}
        check("the words limit counts a table's both columns, the question and the reveal, not the title (31 by lines and question, 42 body)",
              cs.wc(tbl["screens"][0]["text"], tbl["screens"][0]["ask"]) == 31 and preflight.screen_words(tbl["screens"][0]) == 42
              and preflight.word_problems(tbl), preflight.word_problems(tbl))
        check("a title of 11 words is a problem, 10 is not, and the title does not count toward the 35",
              preflight.word_problems(slide(5, title=" ".join("w" * 3 for _ in range(11))))
              and not preflight.word_problems(slide(5, title=" ".join("w" * 3 for _ in range(10))))
              and not preflight.word_problems(slide(35, title="One two three four five")), "")
        # P2: render keeps the file's own indent and rewrites it only when something changed
        ci = new_course(tmp, "indent4")
        pi = cs.paths(ci, 1)["script"]
        io.open(pi, "w", encoding="utf-8", newline="\n").write(json.dumps(SCRIPT, ensure_ascii=False, indent=4) + "\n")
        cs_run("render", ci, "--module", "1")
        raw1 = io.open(pi, encoding="utf-8", newline="").read()
        check("P2: render keeps a 4-space file at 4 spaces, and adds only the docx_hash",
              raw1.startswith('{\n    "module"') and json.loads(raw1).get("docx_hash") and
              {k: v for k, v in json.loads(raw1).items() if k != "docx_hash"} == SCRIPT, raw1[:60])
        os.utime(pi, (1, 1))
        cs_run("render", ci, "--module", "1")
        check("P2: a second render with nothing changed does not write the script file at all",
              io.open(pi, encoding="utf-8", newline="").read() == raw1 and os.path.getmtime(pi) == 1)
        part2 = page.find(lv("s_part2"))
        part1 = page.find(lv("s_part1"))
        check("part 1 is the instructor tablet, part 2 the trainee tablet", 0 < part1 < part2, (part1, part2))
        slides_at = [page.find('<span class="sid">%s</span>' % x) for x in ("s01", "s02", "t01", "s03", "t02")]
        tasks_at = [page.find('<span class="sid">%s</span>' % x) for x in ("q01", "q02", "q03", "m01", "m05")]
        check("every slide is in part 1, in teaching order", slides_at == sorted(slides_at) and part1 < slides_at[0] and slides_at[-1] < part2, slides_at)
        check("every task is in part 2 - never among the slides", all(x > part2 for x in tasks_at), tasks_at)
        check("no question text appears on the instructor tablet part",
              all(html.escape(screen(SCRIPT, q)["question"]) not in page[:part2] for q in ("q01", "m01")))
        check("a task slide carries the OPEN TASK button and says what it opens",
              page[:part2].count('<span class="openbtn">') == 2 and lv("s_opens", set=LV["s_sc_name"].format(k=1), q=3) in page)
        check("the self-check says the trainee sees their own score, not counted",
              lv("s_self_check") in page and page.count(lv("s_result_own")) == 2 and lv("s_result", q=3) in page)
        check("one question per screen, numbered within its task", lv("s_question_n", q=2, of=3) in page and lv("s_question_n", q=5, of=5) in page)
        check("each question shows the slide that teaches its answer",
              re.search(r"q01</span>.*?%s</dt><dd>%s" % (re.escape(lv("s_taught_on")), re.escape(lv("s_slide_n", n=1))), page, re.S) is not None
              and re.search(r"m01</span>.*?%s</dt><dd>%s" % (re.escape(lv("s_taught_on")), re.escape(lv("s_slide_n", n=5))), page, re.S) is not None)
        check("the module in numbers: minutes against the programme's, words per theory minute",
              lv("s_sum_alloc", a="23") in page and lv("s_sum_title") in page)
        th_card = page.split(lv("s_theory_title"), 1)[-1].split("</div>", 1)[0] if lv("s_theory_title") in page else ""
        check("a clean module: the theory check found no must-fix - only its long slides' notes and no challenge task's",
              lv("s_textcheck_clean") in page and th_card.count(lv("s_textcheck_note")) == 5 and lv("s_textcheck_must") not in th_card,
              th_card[:600])
        check("... and the pictures-and-tasks check finds nothing", not cs.media_findings(SCRIPT))
        # the layout for the information: a named layout is one of the approved set; a slide with none whose words fit
        # one is told so
        def sl(i, text, **kw):
            return dict({"id": "p%02d" % i, "kind": "slide", "title": "Slide %d" % i, "visual_kind": "schematic",
                         "visual": "A drawing.", "text": text, "notes": "- n", "minutes": 2}, **kw)

        def mod(slides, **kw):
            return dict({"module": 1, "course_language": "English", "operator_language": "en", "screens": slides}, **kw)
        dull = "The tank holds the fuel.\nThe pump moves it to the engine.\nThe valve stops it."
        fits = [("A leak is found in the tank room.\nWhat would you do first?", "case"),
                ("The valve closes.\nWhy does the pressure rise?", "case"),
                ("Many people think LNG burns as a liquid.\nOnly the vapour burns.", "case"),
                ("Cost is quantity times rate.\nDock hire: 10 days x EUR 4,000 = EUR 40,000.", "case"),
                ("First isolate the line.\nThen vent it.\nNext purge it.\nFinally test it.", "steps"),
                ("Methanol tank:\n• kept inerted\n• breathes through valves\nGas cylinders:\n• relief valves\n• on open deck", "compare"),
                ("Detection: the gas is found.\nShutdown: the valve closes.\nVentilation: the gas is cleared.", "table"),
                ("The phases in order.\nInitiating: why.\nPlanning: how.\nExecuting: the work.\nClosing: the handover.", "table"),
                ("The tank is filled to 98 % at most.\nThe relief valve opens at 10 bar.\nThe LNG is at -162 °C.", "table")]
        got = [(cs.layout_fit(mod([]), sl(1, t)) or ("",))[0] for t, _ in fits]
        check("a plain slide's words say which layout they fit - a situation, a question, a wrong belief, a calculation, "
              "steps, two groups, named parts, named rows, numbers", got == [w for _, w in fits], got)
        check("... ordinary lines fit none, and a course in another language is read by the lines' shape only",
              cs.layout_fit(mod([]), sl(1, dull)) is None
              and cs.layout_fit(mod([], course_language="Latvian"), sl(1, fits[2][0])) is None
              and cs.layout_fit(mod([], course_language="Latvian"), sl(1, fits[6][0]))[0] == "table")
        check("a slide with a layout named, or written in a layout's own fields or lines, is not plain",
              cs.plain_slide(sl(1, dull)) and not cs.plain_slide(sl(1, dull, layout="steps"))
              and not cs.plain_slide(sl(1, "1 Isolate.\n2 Vent.\n3 Purge."))
              and not cs.plain_slide(sl(1, "LNG | -162 °C\nLPG | -42 °C"))
              and not cs.plain_slide(sl(1, dull, claim="LNG burns as a liquid.", claim_is="false")))
        lp = lambda **kw: [k for k, _ in cs.layout_problems(sl(1, dull, **kw))]
        check("a layout outside the approved twelve, a setting the layout does not take or a value it does not know are "
              "found; an approved layout with its settings is not",
              lp(layout="reading-with-figure") == ["t_layout_unknown"] and lp(layout="figure-stage", side="left") == ["t_layout_setting"]
              and lp(layout="steps", side="middle") == ["t_layout_setting"]
              and lp(layout="steps", side="left", share="most", tone="dark") == [] and lp() == [])
        six = [sl(i, dull) for i in range(1, 5)] + [sl(5, fits[4][0]), sl(6, fits[6][0])]
        tf = cs.layout_findings(mod(six))
        check("six plain slides, two of which fit a layout - each is told the layout, as a suggestion; the mix of the module "
              "is the layout cap's",
              [f["rule"] for f in tf] == ["t_fits_layout", "t_fits_layout"] and all(f["level"] == cs.NOTE for f in tf)
              and "\"table\"" in tf[1]["detail"]
              and ("t_shape_cap", cs.NOTE) in [(f["rule"], f["level"]) for f in cs.mix_findings(mod(six))], tf)
        mixed = six[:3] + [sl(7, dull, claim="LNG burns as a liquid.", claim_is="false"), sl(8, "1 Isolate.\n2 Vent.\n3 Purge."),
                           sl(9, "LNG | -162 °C\nLPG | -42 °C\nMethanol | 20 °C")]
        check("... and nothing when no slide's words fit a layout", not cs.layout_findings(mod(mixed)), cs.layout_findings(mod(mixed)))
        photo = dict(visual_kind="photo", visual="A photograph.")
        none = dict(visual_kind="none", visual="")
        pc = cs.planned_class
        check("a slide's planned layout - the writer's, else its own fields, its lines, its picture",
              [pc(sl(1, dull)), pc(sl(1, dull, **none)), pc(sl(1, "1 Isolate.\n2 Vent.\n3 Purge.", **none)),
               pc(sl(1, "LNG | -162 °C\nLPG | -42 °C")), pc(sl(1, dull, claim="LNG burns.", claim_is="false")),
               pc(sl(1, dull, **photo)), pc(sl(1, dull, layout="pins", **photo)), pc(sl(1, dull, recap=True)),
               pc(sl(1, dull, points=["Tank", "Pump"], **photo)), pc(sl(1, dull, layout="nope"))]
              == ["figure-stage", "text", "text", "table", "case", "photo-full", "pins", "recap", "steps", "figure-stage"])
        parts = sl(1, "Detection: the gas is found.\nShutdown: the valve closes.\nVentilation: the gas is cleared.", **photo)
        nums = sl(2, "First fill to 98 %.\nThen open at 10 bar.\nNext cool to -162 °C.\nFinally test 5 times.")
        states = sl(3, "We used to log the readings by hand.\nNowadays the AMS logs them.")
        check("every layout a slide's words fit, the best first - named parts on a photograph fit pins, two states of one "
              "thing compare",
              [f[0] for f in cs.layout_fits(mod([]), parts)] == ["pins", "table"]
              and [f[0] for f in cs.layout_fits(mod([]), nums)] == ["steps", "table"]
              and [f[0] for f in cs.layout_fits(mod([]), states)] == ["compare"])
        check("... over the cap the best fit of another layout is named; under it the best fit",
              cs.promoted_fit(mod([]), nums, "steps")[0] == "table" and cs.promoted_fit(mod([]), nums, "")[0] == "steps")
        rule = lambda fs: [(f["rule"], f["level"]) for f in fs]
        same = [sl(i, dull) for i in range(1, 7)]
        check("six slides of one layout - over the cap and neighbours of one layout: notes naming it; the module's first "
              "slide is told about the section layout",
              rule(cs.mix_findings(mod(same))) == [("t_shape_cap", cs.NOTE), ("t_shape_neighbours", cs.NOTE),
                                                  ("t_visual_neighbours", cs.NOTE), ("t_opening", cs.FAIL)]
              and "figure-stage" in cs.mix_findings(mod(same))[0]["detail"], cs.mix_findings(mod(same)))
        kept = cs.mix_findings(mod(same, shape_why="Old course.", visuals_why="One drawing kind."))
        check("... an old script's reason fields (\"shape_why\", \"visuals_why\") change nothing",
              rule(kept) == rule(cs.mix_findings(mod(same))), rule(kept))
        over = [sl(1, dull)] + [sl(i, nums["text"] if i == 3 else dull) for i in range(2, 7)]
        check("... the cap names a slide whose words fit another layout, with that layout",
              "fits steps" in cs.mix_findings(mod(over))[0]["detail"], cs.mix_findings(mod(over))[0]["detail"])
        varied = [sl(1, dull, layout="section", **photo), sl(2, dull, layout="steps"),
                  sl(3, "LNG | -162 °C\nLPG | -42 °C", layout="table"), sl(4, dull, layout="figure-stage"),
                  sl(5, dull, claim="LNG burns.", claim_is="false", layout="case", **none), sl(6, dull, layout="pins", **photo),
                  sl(7, dull, visual_kind="chart", visual="A chart.", layout="figure-stage"), sl(8, dull, layout="compare", **photo)]
        vb = None
        check("eight slides in seven layouts and five kinds, opened by a section slide - nothing to say",
              cs.mix_findings(mod(varied), vb) == [] and cs.layout_findings(mod(varied)) == [], cs.mix_findings(mod(varied), vb))
        bare = [sl(i, dull, **(none if i in (2, 3, 5) else photo)) for i in range(1, 9)]
        got = rule(cs.mix_findings(mod(bare, shape_why="kept", visuals_why="kept")))
        check("three of eight teaching slides with no picture (over 20 %) and two of them in a row - both found, the share a "
              "must-fix (gate 9; the IT test bought variety by deleting pictures)",
              ("t_text_only_share", cs.FAIL) in got and ("t_text_only_pair", cs.NOTE) in got, got)
        look = [sl(1, "Look at the photograph of the ship's office PC.\nName every port.", **none)]
        check("words that point at a picture on a slide with none are found (IT M01 s04 \"Look at the photograph\")",
              ("t_refers_to_picture", cs.NOTE) in rule(cs.mix_findings(mod(look)))
              and ("t_refers_to_picture", cs.NOTE) not in rule(cs.mix_findings(mod([sl(1, look[0]["text"], **photo)]))))
        before = mod([sl(1, dull, **photo), sl(2, dull)])
        after = mod([sl(1, dull, **none), sl(2, dull)])
        check("2.150.2: a change that takes a slide's picture away is refused; kept only with \"picture_removed_why\"",
              cs.pictures_lost(before, after, [{"field": "p01.visual_kind", "new": "none"}]) == ["p01"]
              and cs.pictures_lost(before, after, [{"field": "p01.visual_kind", "new": "none",
                                                     "picture_removed_why": "It showed the wrong ship."}]) == [])
        two = [sl(i, dull) if i % 2 else sl(i, dull, **none) for i in range(1, 9)]
        check("eight slides showing two kinds of visual - a note (four kinds from eight teaching slides)",
              ("t_visual_mix", cs.NOTE) in rule(cs.mix_findings(mod(two))))
        rc = dict(sl(9, "The tank.\nThe pump.\nThe valve.", recap=True), asks="What holds it?\nWhat moves it?\nWhat stops it?")
        chk = {"id": "m01", "kind": "module-check", "title": "Module check", "text": "q", "minutes": 5}
        drill = sl(10, "Tank? | Holds it.", drill="quick-fire")
        check("2.148.0: a module check, no drill and a recap of three questions - a drill is suggested; not with a drill",
              ("t_drill", cs.NOTE) in rule(cs.mix_findings(mod(varied + [rc, chk]), vb))
              and ("t_drill", cs.NOTE) not in rule(cs.mix_findings(mod(varied + [drill, rc, chk]), vb)))
        # 2.128.0 - varied practical-activity formats (Aigars Kluga: "the factory ... cannot vary"): one direction is a must-fix
        def act(i, title, text="Work in pairs on the task.", **kw):
            return dict({"id": "a%02d" % i, "kind": "activity", "title": title, "text": text, "notes": "- n", "minutes": 40}, **kw)
        two = [act(1, "Project work: the charter", "Your own project, in the template."),
               act(2, "Project work: the schedule", "Your own project, in the template.")]
        rules = lambda f: [(x["rule"], x["level"]) for x in f]
        af_ = cs.activity_findings(None, mod(two))
        check("two activities that are both project work are one direction - a note that names the format and "
              "what else to write", rules(af_) == [("a_one_direction", cs.NOTE)] and "Write the plan or brief" in af_[0]["detail"]
              and "[" in af_[0]["detail"], af_)
        unnamed = [act(1, "Exercise 1"), act(2, "Exercise 2")]
        check("... two activities of no named format are one direction too ('exercise')",
              rules(cs.activity_findings(None, mod(unnamed))) == [("a_one_direction", cs.NOTE)])
        check("... \"formats_why\" at the top of the script keeps it a note",
              rules(cs.activity_findings(None, mod(two, formats_why="One project carried through the course."))) == [("a_one_direction", cs.NOTE)])
        varied = [two[0], act(3, "Change board", "Role-play: the board pushes back.", format="challenge-response")]
        check("... a project block beside a role-play is varied - nothing to say",
              cs.activity_findings(None, mod(varied)) == [], cs.activity_findings(None, mod(varied)))
        same_slides = [sl(i, dull, active="scenario", ask="What do you do?", choices=["a", "b"], right="a") for i in range(1, 4)]
        check("... three practice moments that are all the same slide technique (case dilemma) are one direction as well",
              rules(cs.activity_findings(None, mod(same_slides))) == [("a_one_direction", cs.NOTE)]
              and "practice moments" in cs.activity_findings(None, mod(same_slides))[0]["detail"])
        check("... one activity alone, or a final assessment, is never one direction",
              cs.activity_findings(None, mod(two[:1])) == [] and cs.activity_findings(None, dict(mod(two), module="final")) == [])
        check("2.128.0: an activity naming a format the catalogue does not hold is a script problem",
              any("unknown activity format" in x for x in cs.validate(mod([act(1, "X", format="lecture")]))),
              cs.validate(mod([act(1, "X", format="lecture")])))
        tmp_af = tempfile.mkdtemp(prefix="cs_formats_")
        try:
            c_af = os.path.join(tmp_af, "course")
            os.makedirs(os.path.join(c_af, "working_claude"))
            cs.save(os.path.join(c_af, "working_claude", "ilo_map.json"), {"rows": [
                {"module": "M01", "main_ilo_ids": ["1"], "sub_ilo_id": "1.1", "sub_ilo": "Prepares the voyage plan"},
                {"module": "M01", "main_ilo_ids": ["1"], "sub_ilo_id": "1.2", "sub_ilo": "Communicates helm orders with closed-loop readback"}]})
            solo = [dict(two[0], sub_ilo="1.1"), act(4, "Read the plan", "Each trainee checks a plan.", format="walkthrough", sub_ilo="1.2")]
            got = cs.activity_findings(c_af, mod(solo))
            check("a team Sub-ILO (read from its verb 'communicates') trained only by solo work is a note naming "
                  "the team formats", rules(got) == [("a_type_unserved", cs.NOTE)] and "1.2" in got[0]["detail"]
                  and "Closed-loop communication drill" in got[0]["detail"], got)
            team = solo[:1] + [act(5, "Helm orders", "Groups of three at the console.", format="closed-loop", sub_ilo="1.2", minutes=45)]
            check("... and served once an activity for it is a closed-loop drill", cs.activity_findings(c_af, mod(team)) == [],
                  cs.activity_findings(c_af, mod(team)))
            cs.save(os.path.join(c_af, "working_claude", "instructor_led.json"), {"register": {"1.2": {"task_type": "decision"}}})
            check("... the register's task type comes first: set to a decision, it asks nothing more",
                  cs.activity_findings(c_af, mod(solo)) == [], cs.activity_findings(c_af, mod(solo)))
        finally:
            shutil.rmtree(tmp_af, ignore_errors=True)
        check("operator-stated facts listed once - from the script and from FEEDBACK_LOG.md",
              "left console" in page and "tested to 7 bar" in page and page.count(lv("s_facts_title")) == 1)
        doc = zipfile.ZipFile(p["docx"]).read("word/document.xml").decode("utf-8")
        n_boxes = doc.count("<w:sdt>")
        want = sum(len(cs.fields_of(s)) for s in SCRIPT["screens"])
        check("every editable text is its own locked Word box", n_boxes == want and doc.count('w:lock w:val="sdtLocked"') == n_boxes, (n_boxes, want))
        check("the Word file has the same two parts", doc.find(html.escape(LV["s_part1"], quote=False)) < doc.find(html.escape(LV["s_part2"], quote=False)) and 'w:val="s01.text"' in doc)
        check("the boxes carry the course language", 'w:lang w:val="en"' in doc)
        code, out = cs_run("read", c, "--module", "1")
        check("an untouched Word file reads back as nothing changed", code == 0 and "nothing" in out and not os.path.exists(p["pending"]), out)
        # 2.133.1: `read` with no Word/PDF file used to say "nothing is waiting" and delete a proposal made by `propose`
        chg_path = os.path.join(os.path.dirname(p["script"]), "read_keeps.changes.json")
        io.open(chg_path, "w", encoding="utf-8").write(json.dumps([{"screen": "s01", "field": "title", "new": "A title proposed in chat"}]))
        code, out = cs_run("propose", c, "--module", "1", "--changes", chg_path)
        waiting = io.open(p["pending"], encoding="utf-8").read() if os.path.isfile(p["pending"]) else None
        moved = p["docx"] + ".hidden"
        if os.path.isfile(p["docx"]):
            os.replace(p["docx"], moved)
        try:
            code, out = cs_run("read", c, "--module", "1")
        finally:
            if os.path.isfile(moved):
                os.replace(moved, p["docx"])
        check("read with no file shows the waiting proposal and leaves it in place (it used to delete it)",
              code == 0 and waiting and "A title proposed in chat" in out and os.path.isfile(p["pending"])
              and io.open(p["pending"], encoding="utf-8").read() == waiting, out)
        cs_run("discard", c, "--module", "1")
        check("... only discard removes it", not os.path.isfile(p["pending"]))

        print("\n-- enough theory before every task (L36)")
        TR = cs.RULES
        check("the example module is clean but for its four long slides (over 35 words) and no challenge task - notes",
              rules_of(SCRIPT) == ["t_long_slide"] * 4 + ["t_no_challenge_task"]
              and all(f["level"] == cs.NOTE for f in cs.theory_findings(SCRIPT)[0]), rules_of(SCRIPT))
        thin = copy.deepcopy(SCRIPT)
        screen(thin, "s03")["text"] = "Type A, B, C and membrane."
        screen(thin, "s03")["notes"] = "Show the cutaway."
        check("a short slide is no finding - there is no slide minimum any more",
              not [f for f in cs.theory_findings(thin)[0] if f["screen"] == "s03" and f["field"] == "text"], cs.theory_findings(thin)[0])
        check("instructor notes too thin to explain from are a NOTE",
              [f["level"] for f in cs.theory_findings(thin)[0] if f["rule"] == "t_thin_notes"] == [cs.NOTE], rules_of(thin))
        pair = copy.deepcopy(SCRIPT)
        screen(pair, "s01")["text"] = " ".join(["gas"] * 15) + "."
        screen(pair, "s02")["text"] = " ".join(["gas"] * 15) + "."
        mf = [f for f in cs.theory_findings(pair)[0] if f["rule"] == "t_merge_neighbours"]
        check("two plain slides on one Sub-ILO that fit one slide together are a must-fix to merge them (gate 9)",
              len(mf) == 1 and mf[0]["level"] == cs.FAIL and mf[0]["screen"] == "s02" and "s01" in mf[0]["detail"], mf)
        screen(pair, "s02")["text"] = " ".join(["gas"] * 60) + "."
        check("... not when together they are over the budget, nor when the second is another Sub-ILO or active",
              "t_merge_neighbours" not in rules_of(pair), rules_of(pair))
        screen(pair, "s02")["text"] = " ".join(["gas"] * 15) + "."
        screen(pair, "s02")["sub_ilo"] = "1.2"
        check("... another Sub-ILO is no neighbour", "t_merge_neighbours" not in rules_of(pair), rules_of(pair))
        screen(pair, "s02")["sub_ilo"] = "1.1"
        screen(pair, "s02")["active"] = True
        check("... an active slide is no neighbour", "t_merge_neighbours" not in rules_of(pair), rules_of(pair))
        long_ = copy.deepcopy(SCRIPT)
        screen(long_, "s03")["text"] = S03_TEXT + "\n" + S01_TEXT
        f = [x for x in cs.theory_findings(long_)[0] if x["rule"] == "t_long_slide" and x["screen"] == "s03"]
        check("a slide over the on-screen target is a note, not a must-fix, and it proposes short points",
              f and f[0]["level"] == cs.NOTE and "points" in f[0]["detail"], f)
        words = lambda n: " ".join("word%d" % i for i in range(n))
        one = lambda **s: {"module": 1, "screens": [dict({"id": "s01", "kind": "slide", "title": "T", "minutes": 2,
                                                         "notes": words(40)}, **s)]}
        on_screen = lambda sc: [f["rule"] for f in cs.theory_findings(sc)[0] if f["field"] == "text"]
        at = TR["slide"]["target_words"]
        check("the target counts the title and the lines: %d words is no note, %d is" % (at, at + 1),
              on_screen(one(text=words(at - 1))) == [] and on_screen(one(text=words(at))) == ["t_long_slide"],
              (on_screen(one(text=words(at - 1))), on_screen(one(text=words(at)))))
        check("a slide of short points counts its points, not its text - the text goes to the instructor",
              on_screen(one(text=words(120), points="Cold\nUnder pressure\nOr both")) == []
              and on_screen(one(text=words(120), points="\n".join(words(12) for _ in range(4)))) == ["t_long_slide"],   # one rule, its points wording
              on_screen(one(text=words(120), points="\n".join(words(12) for _ in range(4)))))
        check("an active slide's question, choices and whys are counted on their own, not in the target",
              on_screen(one(text=words(20), active="scenario", ask=words(15), choices="\n".join(words(10) for _ in range(3)),
                            why="\n".join(words(10) for _ in range(3)), right="A")) == [])
        nr = TR["notes"]
        notes_rules = lambda n: [(f["rule"], f["level"]) for f in cs.theory_findings(one(text="Short.", notes=words(n)))[0]
                                 if f["field"] == "notes"]
        check("notes of %d words or more are no finding, however long; under is a NOTE" % nr["min_words"],
              notes_rules(nr["min_words"]) == [] and notes_rules(600) == []
              and notes_rules(nr["min_words"] - 1) == [("t_thin_notes", cs.NOTE)], notes_rules(nr["min_words"] - 1))
        slow = copy.deepcopy(SCRIPT)
        screen(slow, "s03")["minutes"] = 25
        check("a module's words per minute are not judged (the instructor talks)", rules_of(slow) == rules_of(SCRIPT),
              rules_of(slow))
        early = copy.deepcopy(SCRIPT)
        order = ["s01", "t01", "q01", "q02", "q03", "s02", "s03", "t02", "m01", "m02", "m03", "m04", "m05"]
        early["screens"] = [copy.deepcopy(screen(SCRIPT, x)) for x in order]
        check("L49: one 5-minute slide of theory is enough before a self-check - short cycles", "t_before_sc" not in rules_of(early), rules_of(early))
        screen(early, "s01")["minutes"] = 3
        screen(early, "s02")["minutes"] = 7       # the module's minutes still add up
        rs = rules_of(early)
        check("a self-check after too little theory (3 min) is found", "t_before_sc" in rs, rs)
        nt = [x["screen"] for x in cs.theory_findings(early)[0] if x["rule"] == "t_not_taught"]
        check("... and the question whose answer only comes later is found - the ones already taught are not", nt == ["q03"], nt)
        untaught = copy.deepcopy(SCRIPT)
        screen(untaught, "q01")["options"][0] = "About -273 °C in a vacuum flask"
        f = [x for x in cs.theory_findings(untaught)[0] if x["rule"] == "t_not_taught"]
        check("a question whose answer was never taught is found, on that question", f and f[0]["screen"] == "q01"
              and f[0]["where"] == LV["s_question_in"].format(set=LV["s_sc_name"].format(k=1), q=1), f)
        # P1 (M06 q01): an Apply-level question brings its own numbers - they are not taught on any slide
        applied = copy.deepcopy(SCRIPT)
        screen(applied, "q02")["answer"] = "Fully refrigerated: 3 %; 10 %; 25 %; 40 %; 55 %; 60 %"
        nt0 = [x["screen"] for x in cs.theory_findings(applied)[0] if x["rule"] == "t_not_taught"]
        screen(applied, "q02")["bloom"] = 3
        screen(applied, "q02")["bloom_why"] = "the trainee applies the carriage rule to cargoes it is not given on a slide"
        nt3 = [x["screen"] for x in cs.theory_findings(applied)[0] if x["rule"] == "t_not_taught"]
        check("P1: new numbers in a Bloom-3 question are not 'untaught' - without bloom they are", nt0 == ["q02"] and nt3 == [], (nt0, nt3))
        screen(applied, "q02")["answer"] = "Gas-free: ballast 3 %; 10 %\nPurged: ullage 25 %; 40 %"
        nt3 = [x["screen"] for x in cs.theory_findings(applied)[0] if x["rule"] == "t_not_taught"]
        check("P1: ... but words that were never taught are still found at Bloom 3", nt3 == ["q02"], nt3)
        onslide = copy.deepcopy(SCRIPT)
        screen(onslide, "t01")["text"] = "At what temperature is LNG carried near atmospheric pressure? A, B or C."
        check("a task written onto its slide is found", "t_task_on_slide" in rules_of(onslide), rules_of(onslide))
        small = copy.deepcopy(SCRIPT)
        small["screens"] = [s for s in small["screens"] if s["id"] not in ("q03", "m05")]
        rs = rules_of(small)
        check("a self-check or module check with too few questions is found", "t_sc_small" in rs and "t_mc_small" in rs, rs)
        check("the example self-check, two basic and one rich, meets the mix", "t_sc_mix" not in rules_of(SCRIPT), rules_of(SCRIPT))
        plain = copy.deepcopy(SCRIPT)
        screen(plain, "q03").update(mechanic="single_choice", options=["About -104 °C", "About -42 °C"], correct="A")
        check("three basic questions in one self-check are found - a note (the first trial: mostly choose and match)",
              any(f["rule"] == "t_sc_mix" and f["level"] == cs.NOTE for f in cs.theory_findings(plain)[0]), rules_of(plain))
        opener = next(x for x in plain["screens"] if x.get("opens") and
                      any(f["rule"] == "t_sc_mix" and f["screen"] == x["id"] for f in cs.theory_findings(plain)[0]))
        opener["basic_why"] = "maritime law: nothing to tap or operate"
        check("... and is still found when its task slide says the subject has nothing to tap (basic_why waives nothing)",
              any(f["rule"] == "t_sc_mix" and f["level"] == cs.NOTE for f in cs.theory_findings(plain)[0]), rules_of(plain))
        five = copy.deepcopy(SCRIPT)
        at = next(i for i, x in enumerate(five["screens"]) if x["id"] == "q03") + 1
        five["screens"][at:at] = [dict(screen(SCRIPT, "q03"), id=i, mechanic=m) for i, m in (("q06", "choose_and_justify"), ("q07", "panel_operate"))]
        check("... of five, two basic, two rich and a choice with no consequence must be fixed - three rich", "t_sc_mix" in rules_of(five), rules_of(five))
        screen(five, "q06")["mechanic"] = "critique"
        check("... a critique is rich (investigate): a subject with no equipment has rich tasks", "t_sc_mix" not in rules_of(five), rules_of(five))
        for m in ("spot_the_error", "build_the_plan", "fill_matrix", "find_the_fault", "scenario", "compare"):
            screen(five, "q06")["mechanic"] = m
            check("... %s is a rich task" % m, "t_sc_mix" not in rules_of(five), rules_of(five))
        screen(five, "q06").update(mechanic="single_choice", visual_kind="model_3d")
        check("... and so is any question on a 3D model", "t_sc_mix" not in rules_of(five), rules_of(five))

        print("\n-- the tasks vary by family in every set; a team task; every task clear")
        fam = lambda sc, rule: [(f["screen"], f["level"]) for f in cs.theory_findings(sc)[0] if f["rule"] == rule]
        check("the example's sets vary: no neighbours of one family, no family over 40 %, three families",
              not [f for f in cs.theory_findings(SCRIPT)[0] if f["rule"].startswith("t_family") or f["rule"] == "t_few_families"],
              rules_of(SCRIPT))
        drag = copy.deepcopy(SCRIPT)
        screen(drag, "q01").update(mechanic="match", answer="LNG = about -162 °C\nPropane = about -42 °C")
        fix = lambda sc, rule: [f["fix"] for f in cs.theory_findings(sc)[0] if f["rule"] == rule]
        fix_or_detail = lambda sc, rule: " ".join(f["fix"] + f["detail"] for f in cs.theory_findings(sc)[0] if f["rule"] == rule)
        check("match then sort in a self-check - two drag tasks side by side - is found, though the names differ",
              fam(drag, "t_family_run") == [("t01", cs.NOTE)], fam(drag, "t_family_run"))
        check("... that names the order that keeps them apart", fix(drag, "t_family_run")[:1] and
              fix(drag, "t_family_run")[0].startswith("the questions in this order:"), fix(drag, "t_family_run"))
        check("... and says which family each pair is", "(drag cards)" in next(f["detail"] for f in cs.theory_findings(drag)[0]
                                                                              if f["rule"] == "t_family_run"))
        mc = copy.deepcopy(SCRIPT)
        screen(mc, "m02").update(mechanic="order", answer="LNG\nEthylene\nPropane")
        screen(mc, "m04").update(mechanic="categorise", answer="Cold: LNG\nPressure: LPG")
        f_run, f_share = fam(mc, "t_family_run"), fam(mc, "t_family_share")
        check("... in a module check too: drag, drag, drag (match, order, sort) in a row",
              f_run == [("t02", cs.NOTE)], f_run)
        check("... where four drags in five cannot be kept apart: make one another kind",
              fix(mc, "t_family_run") == [cs.T(mc, "t_family_none")], fix(mc, "t_family_run"))
        check("... and four of five questions dragging cards is over 40 % - a note", f_share == [("t02", cs.NOTE)], f_share)
        check("... and a set of five with two kinds of task uses too few families - a note",
              fam(mc, "t_few_families") == [("t02", cs.NOTE)], fam(mc, "t_few_families"))
        fin = dict(mc, module="final", screens=[dict(s, kind="final") if s.get("kind") == "module-check" else s for s in mc["screens"]])
        check("... in the final, which keeps the programme's own format, both are notes",
              {lv for _, lv in fam(fin, "t_family_run") + fam(fin, "t_few_families")} == {cs.NOTE},
              fam(fin, "t_family_run") + fam(fin, "t_few_families"))
        big = copy.deepcopy(SCRIPT)
        big["minutes_allocated"] = 90
        check("a module of 90 minutes with no team task gets a note", fam(big, "t_no_team") == [("", cs.NOTE)], fam(big, "t_no_team"))
        screen(big, "t01")["team"] = {"size": "3", "roles": ["Leader", "Recorder", "Checker"], "scope": "team"}
        check("... and none once a task slide plans one", fam(big, "t_no_team") == [], fam(big, "t_no_team"))
        check("a short module needs none", fam(SCRIPT, "t_no_team") == [], fam(SCRIPT, "t_no_team"))
        tt = copy.deepcopy(SCRIPT)
        at = next(i for i, x in enumerate(tt["screens"]) if x["id"] == "q03") + 1
        tt["screens"][at:at] = [
            {"id": "tt1", "kind": "task-slide", "opens": "TT1", "title": "Team task - plan the cool-down", "text": "Teams of three.",
             "notes": "- Go.", "minutes": 5, "team": {"size": "3", "roles": ["Leader", "Recorder", "Checker"], "scope": "team"}},
            dict(screen(SCRIPT, "q03"), id="w01", set="TT1", mechanic="build_the_plan", answer="Cool the lines*\nOpen the hatch")]
        on_tt = lambda sc: sorted({f["rule"] for f in cs.theory_findings(sc)[0] if f["screen"] == "tt1"})
        check("a team task right after its self-check, one big task, is held to no self-check size or theory-first rule",
              not {"t_before_sc", "t_sc_small"} & set(on_tt(tt)), on_tt(tt))
        screen(tt, "tt1").pop("team")
        check("... which an ordinary self-check there still is", {"t_before_sc", "t_sc_small"} <= set(on_tt(tt)), on_tt(tt))
        ch = copy.deepcopy(SCRIPT)
        for q in ch["screens"]:
            if q.get("kind") in ("self-check", "module-check"):
                q.update(mechanic="single_choice", bloom=None)
        check("a module asking only Remember-Understand needs no challenge task", fam(ch, "t_no_challenge_task") == [],
              fam(ch, "t_no_challenge_task"))
        screen(ch, "q03").update(mechanic="scenario")
        check("one asking Apply or higher with no challenge task gets a note naming some",
              fam(ch, "t_no_challenge_task") == [("", cs.NOTE)] and "Check a colleague" in fix_or_detail(ch, "t_no_challenge_task"),
              fam(ch, "t_no_challenge_task"))
        screen(ch, "m01").update(mechanic="critique")
        check("... and none once a question is one (a critique)", fam(ch, "t_no_challenge_task") == [], fam(ch, "t_no_challenge_task"))
        clear = copy.deepcopy(SCRIPT)
        screen(clear, "q01")["question"] = "Which cargo is carried coldest? And why?"
        check("a question that asks two things is a note", fam(clear, "t_two_asks") == [("q01", cs.NOTE)], fam(clear, "t_two_asks"))
        screen(clear, "m02")["question"] = "Which of these is not mostly methane?"
        check("a negative question with 'not' unstressed is a note", fam(clear, "t_not_stressed") == [("m02", cs.NOTE)], fam(clear, "t_not_stressed"))
        screen(clear, "m02")["question"] = "Which of these is NOT mostly methane?"
        check("... NOT in capitals is stressed", fam(clear, "t_not_stressed") == [], fam(clear, "t_not_stressed"))
        calc = {"id": "q03", "sub_ilo": "1.1", "kind": "self-check", "set": "SC1", "mechanic": "calculate", "bloom": 3,
                "question": "How much boil-off does the tank lose a day?", "answer": "0.15 % vol ± 0.01\n! Boil-off meter: 0.006 % vol per hour",
                "feedback": "0.006 x 24 = 0.144, about 0.15 % a day."}
        q3 = screen(clear, "q03")
        q3.clear()
        q3.update(calc)
        check("a calculation that does not say its unit or rounding must be fixed", fam(clear, "t_calc_unit") == [("q03", cs.FAIL)], fam(clear, "t_calc_unit"))
        screen(clear, "q03")["question"] = "How much boil-off does the tank lose a day, in % vol to 2 decimal places?"
        check("... and passes when the question says both", fam(clear, "t_calc_unit") == [], fam(clear, "t_calc_unit"))
        screen(clear, "q03").update(question="How much boil-off does the tank lose a day?", unit="% vol", rounding="2 decimal places")
        check("... or gives them as \"unit\" and \"rounding\"", fam(clear, "t_calc_unit") == [], fam(clear, "t_calc_unit"))
        thin = copy.deepcopy(thin)
        q3 = screen(thin, "q03")
        q3.clear()
        q3.update(calc)                                                 # a calculation with no unit or rounding: gate 6
        cb = new_course(tmp, "thin", thin)
        code, out = cs_run("render", cb, "--module", "1")
        tpage = io.open(cs.paths(cb, 1)["review"], encoding="utf-8").read()
        check("the findings are at the top of the review page, before the slides",
              0 < tpage.find(lv("s_theory_title")) < tpage.find(lv("s_part1")) and lv("s_textcheck_must") in tpage)
        check("render reports them, naming the slide", "The theory check found" in out and "[must fix] Slide 5" not in out and LV["s_slide_n"].format(n=5) in out, out)
        tdoc = zipfile.ZipFile(cs.paths(cb, 1)["docx"]).read("word/document.xml").decode("utf-8")
        check("... and they are in the Word file too", html.escape(LV["s_theory_title"], quote=False) in tdoc)
        code, out = cs_run("read", cb, "--module", "1")
        check("the findings in the Word file are not mistaken for the operator's own text", "outside the boxes" not in out and code == 0, out)
        code, out = cs_run("approve", cb, "--module", "1", "--by", "Anna")
        check("approval is refused while the theory check has must-fix findings", code == 1 and "must be fixed first" in out, out)
        code, out = cs_run("approve", cb, "--module", "1", "--by", "Anna", "--despite-findings")
        rec = cs.load(cs.paths(cb, 1)["script"])
        check("the operator may approve despite them (L26) - and that is recorded",
              code == 0 and {"t_calc_unit"} <= {f["rule"] for f in rec.get("approved_despite_findings", [])}
              and not {"t_thin_notes", "t_long_slide"} & {f["rule"] for f in rec.get("approved_despite_findings", [])}, out)     # notes are notes

        print("\n-- 2.18.0: every slide leaves room for a named picture, and the tasks are varied (L37, L38)")
        mrules = lambda sc: [f["rule"] for f in cs.media_findings(sc)]
        check("the example module passes the pictures-and-tasks check", mrules(SCRIPT) == [], mrules(SCRIPT))
        check("the review page draws the picture's place on every slide, with its kind and who makes it",
              page.count('<div class="vbox') >= 3 and lv("s_layout") in page and html.escape(cs.MEDIA["visual_kinds"]["model_3d"]["lv"]) in page
              and html.escape(cs.MEDIA["made_by"]["factory"]["lv"]) in page)
        check("each task says how the trainee answers, and is drawn that way",
              html.escape(cs.MEDIA["mechanics"]["categorise"]["lv"]) in page and '<div class="grps">' in page and '<div class="slider">' in page
              and '<ol class="steps">' in page and '<table class="pairs">' in page and '<span class="chip ok">' in page)
        check("the module lists its kinds of picture and ways of answering", lv("s_msum_title") in page and lv("s_msum_mechs") in page)
        nok = copy.deepcopy(SCRIPT)
        screen(nok, "s02")["visual_kind"] = ""
        screen(nok, "s01")["visual"] = ""
        screen(nok, "s03")["visual_kind"] = "sparkles"
        lv_ = {f["rule"]: f["level"] for f in cs.media_findings(nok)}
        # rule registry: v_none merged into t_text_only_share, which names the slides with no picture once, for the module
        check("2.18.1: a slide with no picture planned stops nothing by itself (no quota)", "v_none" not in lv_, lv_)
        check("... but a picture named without what it shows, or of an unknown kind, is found",
              lv_.get("v_no_what") == cs.NOTE and lv_.get("v_no_kind") == cs.NOTE, lv_)
        still = copy.deepcopy(SCRIPT)
        for x in ("s01", "s02", "s03"):
            screen(still, x)["visual_kind"] = "photo"
            screen(still, x)["minutes"] = 14
        f = [x for x in cs.media_findings(still) if x["rule"] == "v_no_motion"]
        # rule registry: v_no_motion deleted - motion is asked slide by slide, where the change is what is learned (v_why)
        check("40 min of theory with nothing that moves is no finding by itself", not f, f)
        many = copy.deepcopy(SCRIPT)
        extra = [dict(screen(SCRIPT, "s03"), id="s1%d" % i, visual_kind="photo", picture={"kind": "photo", "aspect": "4:3"})
                 for i in range(4)]
        many["screens"][7:7] = extra
        for x in ("s01", "s02", "s06", "s03"):
            screen(many, x)["visual_kind"] = "photo" if x != "s03" else "step_animation"
            screen(many, x)["picture"] = {"kind": "photo" if x != "s03" else "figure", "aspect": "4:3"}   # 2.73.0: the slot follows
        f = [x for x in cs.media_findings(many) if x["rule"] == "v_few_kinds"]
        # rule registry: v_few_kinds merged into t_visual_mix (the one count of kinds, mix_findings: 4 kinds from 8 slides)
        check("the kinds of picture are counted once, by the mix rule, not again here", not f, f)
        two_kinds = [x for x in cs.blocking(cs.media_findings(many))]    # 2.116.0: the L67 3D share is gone - nothing blocks here
        check("... so the kinds of picture alone never block approval", not two_kinds, two_kinds)

        print("\n-- 2.23.0: team tasks, planned with the words (classroom rulebook 4b)")
        tm = copy.deepcopy(SCRIPT)
        screen(tm, "t01")["team"] = {"size": "3", "roles": ["Leader", "Recorder", "Checker"], "scope": "team"}
        check("a team self-check with a size, roles and a scope is valid", not [x for x in cs.validate(tm) if "team" in x], cs.validate(tm))
        page = cs.render_html(c, tm)
        check("the review page says it is a team task, its size, roles and how it hands in",
              html.escape(LV["s_team"].format(size="3", roles=LV["s_team_roles"].format(roles="Leader, Recorder, Checker"), scope=LV["s_scope_team"])) in page)
        bad = copy.deepcopy(SCRIPT)
        screen(bad, "t01")["team"] = {"size": "three", "scope": "together"}
        screen(bad, "t02")["team"] = {"size": "3", "scope": "member"}
        pb = cs.validate(bad)
        check("caught: a team size that is not a number", any("team size is 'three'" in x for x in pb), pb)
        check("caught: no team or member scope", any("\"scope\": \"team\"" in x for x in pb), pb)
        check("caught: the module check as a team task - each trainee answers it alone", any("t02" in x and "answered by each trainee alone" in x for x in pb), pb)

        print("\n-- 2.116.0: the L67 3D share (60-80 %) is gone - 3D only where its why is spatial")
        # L67 asserted that 60-80 % of the teaching slides step through 3D (a must-fix); the operator, 2026-11-09 (after the Project
        # Management review): "draw the drawings 2d kit and 3d with a reason, dont just put it in just because" - the share removed
        share = lambda sc: [x for x in cs.media_findings(sc) if x["rule"] == "v_3d_share"]
        check("the test module: no share rule any more", not share(SCRIPT), share(SCRIPT))
        one = copy.deepcopy(SCRIPT)
        screen(one, "s02")["visual_kind"] = "chart"
        check("... one 3D slide of three is fine (was 'too few - must be fixed')", not share(one) and not cs.blocking(
            [x for x in cs.media_findings(one) if x["rule"] in ("v_3d_share", "v_3d_flat")]), share(one))
        d3 = copy.deepcopy(SCRIPT)
        for x in ("s01", "s02", "s03"):
            screen(d3, x)["visual_kind"] = "model_3d"
        screen(d3, "s02")["visual"] = "A 3D vapour-pressure chart of the three cargoes"
        f3 = {x["rule"]: x for x in cs.media_findings(d3)}
        check("... three slides of three in 3D is fine as a share (was 'over 80 % - must be fixed')", "v_3d_share" not in f3, f3.get("v_3d_share"))
        check("... three in a row is not flagged", "v_3d_in_a_row" not in f3, f3.get("v_3d_in_a_row"))
        check("... a 3D model of a chart is found: it is flat", f3.get("v_3d_flat", {}).get("level") == cs.NOTE
              and f3["v_3d_flat"]["screen"] == "s02", f3.get("v_3d_flat"))
        import figure_why as fw
        check("v_why (script level): a declared why that is not one of the seven is refused; \"spatial\" on a flat idea too",
              [x for x in cs.media_findings(dict(copy.deepcopy(SCRIPT), screens=[dict(x, why="because") if x["id"] == "s01" else x
                                                                                 for x in SCRIPT["screens"]])) if x["rule"] == "v_why"
               and x["level"] == cs.NOTE and x["screen"] == "s01"]
              and [x for x in cs.media_findings(d3 if screen(d3, "s02").update(why="spatial") is None else d3)
                   if x["rule"] == "v_why" and x["screen"] == "s02"], None)
        check("2.125.1: a scenario slide's \"why\" (the reasons of its choices) is not read as the figure's why",
              not [x for x in cs.media_findings(dict(copy.deepcopy(SCRIPT), screens=[
                  dict(x, choices="A\nB", why="Right: A.\nB is wrong.") if x["id"] == "s01" else x for x in SCRIPT["screens"]]))
                   if x["rule"] == "v_why" and x["screen"] == "s01"], None)
        short = copy.deepcopy(SCRIPT)
        short["screens"] = [x for x in short["screens"] if x.get("id") not in ("s02", "s03")]
        check("a module under 3 teaching slides is not counted", not share(short), share(short))
        print("\n-- 2.116.0: figure_why - every figure has a teaching reason")
        good = {"why": "sequence", "why_text": "The trainee sees the valve close, then the pump stop.",
                "steps": [{"title": "a", "set": {"v": 0}, "line": 1}, {"title": "b", "set": {"p": 0}, "line": 2}]}
        ck = lambda spec, kind="kit2d", flat="": fw.check(spec.get("why"), spec.get("why_text"), spec.get("steps"), kind, spec.get("state"), flat)
        check("a sequence with two steps tied to lit lines is fine", ck(good) == [], ck(good))
        check("no why is refused, naming the seven", "no \"why\"" in " ".join(ck({"steps": good["steps"]})) and "quantity-change" in " ".join(ck({})))
        check("an unknown why is refused", "not one of" in " ".join(ck(dict(good, why="decoration"))))
        check("a why with no why_text is refused", "no \"why_text\"" in " ".join(ck(dict(good, why_text=" "))))
        check("sequence / mechanism with one step, or steps tied to no line, are refused",
              ck(dict(good, steps=good["steps"][:1])) and ck(dict(good, why="mechanism", steps=[{"set": {"a": 1}}, {"set": {"a": 0}}])))
        check("... a reveal step counts as tied", ck(dict(good, steps=[{"set": {"a": 1}, "line": 1}, {"set": {"a": 0}, "reveal": True}])) == [])
        q = {"why": "quantity-change", "why_text": "The bar grows as the pressure rises.", "state": {"p": 0},
             "steps": [{"set": {"p": 0}}, {"set": {"p": 0}}]}
        check("quantity-change needs a value that differs between stops", ck(q) and ck(dict(q, steps=[{"set": {"p": 5}}])) == [], ck(q))
        c1 = {"why": "comparison", "why_text": "The trainee sees safe against faulty.", "steps": []}
        check("comparison needs two states (a step that changes the figure, or a second picture)",
              ck(c1) and ck(dict(c1, steps=[{"set": {"x": 1}}])) == [] and not fw.check("comparison", "x", [], "kit2d", None, "", True))
        check("still needs no steps", ck({"why": "still", "why_text": "The trainee sees the real valve."}) == [])
        check("spatial / a 3D model on a flat idea is refused",
              ck({"why": "spatial", "why_text": "x"}, "kit3d", "chart") and "flat idea" in " ".join(ck({"why": "still", "why_text": "x"}, "kit3d", "chart")))
        check("... and not on a real space", ck({"why": "spatial", "why_text": "The trainee turns the tank."}, "kit3d", "") == [])
        ct = '<div><script type="application/json" data-custom-steps>[{"line": 2}, {"line": 3, "reveal": true}]</script></div>'
        check("a custom figure declares its steps and works offline",
              fw.custom_steps(ct) == [{"line": 2}, {"line": 3, "reveal": True}] and fw.custom_problems(ct, "s09") == [])
        check("... one that loads from the network, pulls a script by src, or declares no steps and no hook is refused",
              fw.custom_problems(ct + '<img src="https://x.org/a.png">', "s09")
              and fw.custom_problems(ct + '<script src="a.js"></script>', "s09") and fw.custom_problems("<svg></svg>", "s09")
              and fw.custom_problems('<svg xmlns="http://www.w3.org/2000/svg"></svg><script>GB_HOOKS.s09={}</script>', "s09") == [])

        print("\n-- 2.49.0: 3D and AI pictures proposed unasked, slide by slide - kept or struck")
        prop = lambda sc, r: [x for x in cs.media_findings(sc) if x["rule"] == r]
        MEDIA_TD = cs.MEDIA["three_d"]
        check("a module that has a 3D model gets no 3D proposal", not prop(SCRIPT, "v_3d_propose"), prop(SCRIPT, "v_3d_propose"))
        no3 = copy.deepcopy(SCRIPT)
        for x in no3["screens"]:
            if x.get("kind") == "slide":
                x["visual_kind"], x["visual"] = "schematic", "A drawing of the idea"
        screen(no3, "s01").update(visual_kind="step_animation", visual="Kit figure: the tank and its relief valve, the pipe leaving it")
        screen(no3, "s02").update(visual_kind="cutaway", visual="A cut-open tank: the membrane, the insulation and the hull behind it")
        screen(no3, "s03").update(visual_kind="photo", visual="A real photograph of the tank connection space")
        p3 = prop(no3, "v_3d_propose")
        check("no 3D: the drawn tank comes first, the animated one second", [x["screen"] for x in p3] == ["s02", "s01"], p3)
        check("... never the slide with a real photograph (L52)", "s03" not in [x["screen"] for x in p3], p3)
        check("... a proposal, not a must-fix (owner 2.18.1: a picture is never a block)",
              p3 and all(x["level"] == cs.NOTE for x in p3) and not [f for f in cs.blocking(cs.media_findings(no3)) if f["rule"] == "v_3d_propose"], p3)
        check("... it names the words that made it", "membrane" in p3[0]["detail"] and "insulation" in p3[0]["detail"], p3[0]["detail"] if p3 else "")
        rt = copy.deepcopy(no3)
        screen(rt, "s01").update(visual="Kit figure: a liquid warming at room temperature")
        check("'room temperature' is not a room", cs.said_words(screen(rt, "s01"), ["room"], MEDIA_TD["not_fit_phrases"]) == []
              and cs.said_words(screen(rt, "s01"), ["room"]) == ["room"])
        st = copy.deepcopy(no3)
        st["declined"] = {"3d": {"s02": "operator: the cutaway is enough"}}
        check("a struck proposal is not made again", [x["screen"] for x in prop(st, "v_3d_propose")] == ["s01"], prop(st, "v_3d_propose"))
        check("... and striking it does not touch the approved words", cs.content_hash(st) == cs.content_hash(no3))
        print("   2.49.2: a procedure, a document or an idea is not proposed as 3D")
        ids3 = lambda sc: [x["screen"] for x in prop(sc, "v_3d_propose")]
        pr = copy.deepcopy(no3)
        screen(pr, "s01").update(visual_kind="step_animation", visual="Kit figure: the six steps as a track; the tank, the valve and the pipe light in turn")
        check("the planned picture says steps / in turn: a sequence, not a shape - not proposed", "s01" not in ids3(pr), ids3(pr))
        pr = copy.deepcopy(no3)
        screen(pr, "s01").update(visual_kind="schematic", visual="A drawing of the idea", title="Before anyone enters",
                                 text="Check the tank, the valve and the pipe space before entry.")
        check("fit words only in the slide's text (not the title or picture): not proposed", "s01" not in ids3(pr), ids3(pr))
        pr = copy.deepcopy(no3)
        screen(pr, "s01").update(visual_kind="schematic", visual="A drawing of a tank")
        check("one fit word in the picture is not enough (pic_min_words)", "s01" not in ids3(pr), ids3(pr))
        pr = copy.deepcopy(no3)
        screen(pr, "s01").update(visual_kind="process_animation", visual="Kit figure: the tank and its relief valve, the pipe leaving it")
        check("a process or flow animation is the author saying the lesson is a flow - not proposed", "s01" not in ids3(pr), ids3(pr))
        pr = copy.deepcopy(no3)
        screen(pr, "s01").update(title="The barrier model - layers of protection", visual="Kit figure: the tank, the valve and the pipe, four walls")
        check("an idea (barrier model, layers of protection) is not proposed even if its picture names a tank and a valve",
              "s01" not in ids3(pr), ids3(pr))
        pr = copy.deepcopy(no3)
        screen(pr, "s01").update(visual_kind="cutaway", active="worked-example", title="A cut-open tank and its valve",
                                 text="1 Close the valve\n2 Vent the tank\n3 Open the manifold")
        check("a worked example whose text is a list is not proposed", "s01" not in ids3(pr), ids3(pr))
        screen(pr, "s01")["text"] = "A cut-open tank with its valve; the vapour above the liquid."
        check("... but one whose text is prose still is", "s01" in ids3(pr), ids3(pr))
        pr = copy.deepcopy(no3)
        screen(pr, "s01").update(visual_kind="cutaway", visual="3D model of a cut-open tank and its valve")
        check("'3D model' in a picture note is the kind's name, not an idea word", "s01" in ids3(pr), ids3(pr))
        pr = copy.deepcopy(no3)
        screen(pr, "s01").update(visual_kind="ai_illustration", visual="A picture of the tank and the valve in the room")
        check("a generated (AI) picture is a scene, not a shape - not proposed", "s01" not in ids3(pr), ids3(pr))

        ai = copy.deepcopy(no3)
        screen(ai, "s03").update(visual_kind="none", visual="", title="The crew at a bunkering operation in port")
        pa = prop(ai, "v_ai_propose")
        check("a scene with no picture gets an AI picture proposed", [x["screen"] for x in pa] == ["s03"] and pa[0]["level"] == cs.NOTE, pa)
        check("... context only, priced, asked first", "L33" in pa[0]["detail"] and "EUR" in pa[0]["detail"], pa[0]["detail"] if pa else "")
        screen(ai, "s01")["visual_kind"] = "ai_illustration"
        check("... not when the module already has an AI picture", not prop(ai, "v_ai_propose"), prop(ai, "v_ai_propose"))

        print("\n-- L51 (2.30.0): every module closes with one recap slide, straight before the module check")
        rules = lambda sc: {x["rule"]: x for x in cs.recap_findings(sc)}
        check("the example module's recap passes", not rules(SCRIPT), cs.recap_findings(SCRIPT))
        none = copy.deepcopy(SCRIPT)
        none["screens"] = [x for x in none["screens"] if x["id"] != "s04"]
        check("no recap slide is found - a note", rules(none).get("r_no_recap", {}).get("level") == cs.NOTE, cs.recap_findings(none))
        check("... and it does not block approval", "r_no_recap" not in [x["rule"] for x in cs.blocking(cs.all_findings(none))])
        early = copy.deepcopy(SCRIPT)
        rc = screen(early, "s04")
        early["screens"].remove(rc)
        early["screens"].insert(0, rc)
        check("a recap anywhere but straight before the module check is found", rules(early).get("r_recap_place", {}).get("level") == cs.NOTE)
        few = copy.deepcopy(SCRIPT)
        screen(few, "s04")["text"] = "Kept liquid\nThree ship types"
        check("two points are too few", rules(few).get("r_recap_points", {}).get("level") == cs.NOTE)
        wordy = copy.deepcopy(SCRIPT)
        screen(wordy, "s04")["text"] += "\n" + " ".join(["word"] * 30)
        check("... a long point is a suggestion only", rules(wordy).get("r_recap_long", {}).get("level") == cs.NOTE)
        check("the recap is not held to the slide word floor, nor asked for a picture",
              not [x for x in cs.theory_findings(SCRIPT)[0] + cs.media_findings(SCRIPT) if x["screen"] == "s04"])
        check("the final assessment needs no recap", not cs.recap_findings(dict(none, module="final")))
        none["minutes_allocated"] = 21
        nc = new_course(tmp, "own_way", none)
        code, out = cs_run("approve", nc, "--module", "1", "--by", "Raivis")
        check("without a recap the script is still approved - a missing recap is a note", code == 0, out)
        for kind in ("explain-then-reveal", "predict-then-reveal"):
            sl = {"id": "s09", "kind": "slide", "active": kind, "text": "x", "ask": "What happens next?", "reveal": "It boils."}
            check("%s with ask and reveal is the worked example's look, as the compiler builds it (L62)" % kind,
                  cs.shape_of(sl) == "worked-example", cs.shape_of(sl))
            lone = dict(sl, reveal="")
            check("... and an ask with no reveal is a problem there too - a lone one is never built",
                  any("needs both its question" in x for x in cs.shape_problems({"screens": [lone]})))
        check("a points slide with an ask needs its reveal as well",
              any("needs both its question" in x for x in cs.shape_problems({"screens": [{"id": "s10", "kind": "slide", "text": "x",
                                                                                           "points": "a\nb\nc", "ask": "Why?"}]})))
        os.environ["NOVIKONTAS_AUTO_BUILD"] = "1"
        try:
            code, out = cs_run("approve", nc, "--module", "1", "--by", "Raivis")
            check("an unattended run never approves on a name it was given (script/GUIDE.md §4)",
                  code == 1 and "nobody pressed Ready" in out, out)
            rp = os.path.join(nc, "working_claude", "pedagogy_review.json")
            rev = json.load(io.open(rp, encoding="utf-8")) if os.path.isfile(rp) else {}
            rev["ready"] = {"by": "Anna Liepa", "on": "2026-11-04"}
            rev["modules"] = {"1": {"rows": {"1.1": {"proposed": {"level": 2}}, "1.2": {"proposed": {"level": 2}}}}}
            io.open(rp, "w", encoding="utf-8").write(json.dumps(rev))
            code, out = cs_run("approve", nc, "--module", "1", "--by", "Anna Liepa (Ready in editor)")
            check("a Ready over topic rows the expert never answered is not a review: no approval (GAS BASIC: 0 of 124 answered)",
                  code == 1 and "2 of 2 topic rows unanswered (1/1.1, 1/1.2)" in out, out)
            rev["modules"]["1"]["rows"]["1.1"]["expert_review"] = {"verdict": "ok", "by": "Anna Liepa"}
            io.open(rp, "w", encoding="utf-8").write(json.dumps(rev))
            code, out = cs_run("approve", nc, "--module", "1", "--by", "Anna Liepa (Ready in editor)")
            check("... nor over some of them", code == 1 and "1 of 2 topic rows unanswered (1/1.2)" in out, out)
            rev["modules"]["1"]["rows"]["1.2"]["expert_notes"] = [{"said": "Lift it to Apply.", "done": ""}]
            io.open(rp, "w", encoding="utf-8").write(json.dumps(rev))
            code, out = cs_run("approve", nc, "--module", "1", "--by", "Raivis (Ready in editor)")
            check("... only with the expert's own Ready from the editor (L70), by the name they signed it with",
                  code == 1 and "Anna Liepa (Ready in editor)" in out, out)
            code, out = cs_run("approve", nc, "--module", "1", "--by", "Anna Liepa (Ready in editor)")
            check("... which it records", code == 0 and "approved by Anna Liepa (Ready in editor)" in out, out)
        finally:
            del os.environ["NOVIKONTAS_AUTO_BUILD"]

        print("\n-- 2.18.1: the instructor notes live in their own .md file for the instructor's panel")
        code, out = cs_run("render", c, "--module", "1")
        md = io.open(p["notes_md"], encoding="utf-8").read()
        check("render writes the module's INSTRUCTOR_NOTES.md", p["notes_md"].endswith(os.path.join("to_review", "M01_INSTRUCTOR_NOTES.md")) and "INSTRUCTOR_NOTES.md" in out, out)
        check("... one short section per slide, its notes as points", "## Slide 1 · Why gas tankers are different · 5 min" in md
              and "- Ask who has sailed on a gas tanker, and with which cargo." in md and md.count("## Slide ") == 7)
        check("... and the OPEN TASK prompt where each task opens", "**OPEN TASK** → Self-check 1, 3 questions, on every trainee tablet." in md
              and "**OPEN TASK** → Module check, 5 questions" in md)
        check("... in the course language, whatever the operator's", "instructor notes" in md and "slaids" not in md)
        longn = copy.deepcopy(SCRIPT)
        screen(longn, "s02")["notes"] = "\n".join((S01_TEXT, S02_TEXT, S03_TEXT))
        check("long notes - the full talk - are never a finding", rules_of(longn) == rules_of(SCRIPT), rules_of(longn))
        shortn = copy.deepcopy(SCRIPT)
        screen(shortn, "s02")["notes"] = "- Draw it."
        check("notes with nothing to go on are found too", "t_thin_notes" in rules_of(shortn), rules_of(shortn))
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), "course-tablet-publisher", "scripts"))
        import gates
        pats = gates.load_platform()["role_rules"]["instructor_only_filename_patterns"]
        check("the tablet publisher treats an INSTRUCTOR_NOTES.md as instructor-only - it can never reach a trainee tablet",
              any(re.search(pt, "M01_INSTRUCTOR_NOTES.md", re.I) for pt, _ in pats))
        gen = copy.deepcopy(SCRIPT)
        screen(gen, "s01")["visual_kind"] = "ai_illustration"
        f = [x for x in cs.media_findings(gen) if x["rule"] == "v_generated"]
        check("an AI picture is allowed, with a note that it is for context only", f and f[0]["level"] == cs.NOTE, f)
        boring = copy.deepcopy(SCRIPT)
        for q in [x for x in boring["screens"] if x["kind"] in cs.TASKS]:
            q.update(mechanic="single_choice", options=["About -162 °C", "Methane", "Membrane tank"], correct="A")
            q.pop("answer", None)
        rs = mrules(boring)
        check("a module of nothing but 'choose one answer' is found - too much choosing, one way per task, nothing hands-on",
              {"m_too_much_choice", "m_mix", "m_no_hands_on", "m_same_in_a_row", "m_module_mechanics"} <= set(rs)
              and "t_family_run" in [f["rule"] for f in cs.theory_findings(boring)[0]], rs)    # the variety family: module-wide runs and ways
        bad_ans = copy.deepcopy(SCRIPT)
        screen(bad_ans, "m03")["answer"] = "Type A full\nType B = partial"
        screen(bad_ans, "m05")["answer"] = "LNG\nPropane"
        screen(bad_ans, "q03")["answer"] = "-250 °C ± 4, range -170 to 20"
        screen(bad_ans, "m01")["answer"] = "Type A\nType B\nMembrane\nType C"
        probs = cs.validate(bad_ans)
        for what, needle in (("a pair not written as left = right", "m03: 'match the pairs'"),
                             ("fewer than three steps to order", "m05:"), ("a value outside its own range", "q03: the value -250"),
                             ("no place marked right", "m01:")):
            check("caught in the answer: " + what, any(needle in x for x in probs), probs)
        cb3 = new_course(tmp, "kind", copy.deepcopy(SCRIPT))
        io.open(os.path.join(tmp, "k.json"), "w", encoding="utf-8").write(json.dumps(
            [{"field": "s02.visual_kind", "new": cs.MEDIA["visual_kinds"]["flow_animation"]["lv"]}], ensure_ascii=False))
        cs_run("render", cb3, "--module", "1")
        code, out = cs_run("propose", cb3, "--module", "1", "--changes", os.path.join(tmp, "k.json"))
        check("the kind of picture is changed in the operator's own words", "the kind of picture" in out and "Plūsmas animācija" in out, out)
        cs_run("apply", cb3, "--module", "1", "--confirmed")
        check("... and stored as the kind the factory builds", screen(cs.load(cs.paths(cb3, 1)["script"]), "s02")["visual_kind"] == "flow_animation")
        kd = zipfile.ZipFile(cs.paths(cb3, 1)["docx"]).read("word/document.xml").decode("utf-8")
        check("the Word file has a box for the kind of picture, in the operator's words, and says how to write each answer",
              'w:val="s02.visual_kind"' in kd and html.escape(LV["fmt_match"], quote=False) in kd and html.escape(LV["s_docx_kinds"], quote=False) in kd)
        code, out = cs_run("read", cb3, "--module", "1")
        check("an untouched Word file with the new boxes still reads back as nothing changed", code == 0 and "nothing" in out, out)
        scan = copy.deepcopy(SCRIPT)
        screen(scan, "s03")["visual_kind"] = "model_3d_scan"
        cb4 = new_course(tmp, "scan", scan)
        cs_run("render", cb4, "--module", "1")
        spage = io.open(cs.paths(cb4, 1)["review"], encoding="utf-8").read()
        check("a picture only Novikontas can make is listed, with how to make it",
              html.escape(cs.MEDIA["made_by"]["novikontas"]["lv"]) in spage and "Polycam" in spage)

        print("\n-- the lesson's structure is checked before it is shown")
        bad = copy.deepcopy(SCRIPT)
        bad["screens"] = [s for s in bad["screens"] if s["id"] != "t01"]
        probs = cs.validate(bad)
        check("a task that no task slide opens is caught (it could never open on the tablet)", any("no task slide opens it" in x for x in probs), probs)
        bad = copy.deepcopy(SCRIPT)
        bad["screens"] = [screen(SCRIPT, x) for x in ["s01", "s02", "t01", "q01", "s03", "q02", "q03", "t02", "m01", "m02", "m03", "m04", "m05"]]
        check("questions not straight after their task slide are caught", any("straight after the task slide" in x for x in cs.validate(bad)), cs.validate(bad))
        bad = copy.deepcopy(SCRIPT)
        bad["screens"] = [s for s in bad["screens"] if s.get("kind") != "module-check" and s["id"] != "t02"]
        check("a module with no module check is caught", any("no module check" in x for x in cs.validate(bad)), cs.validate(bad))
        bad = copy.deepcopy(SCRIPT)
        bad["screens"].append({"id": "s09", "kind": "slide", "title": "After the check", "text": "x", "notes": "", "minutes": 0})
        screen(bad, "m01")["graded"] = True
        screen(bad, "q01")["correct"] = "D"
        bad["minutes_allocated"] = 40
        cb2 = new_course(tmp, "bad", bad)
        code, out = cs_run("render", cb2, "--module", "1")
        check("a slide after the module check is caught", "slide comes after the module check" in out, out)
        check("minutes that do not add up to the programme's are caught", "the minutes add up to 23, the programme gives this module 40" in out, out)
        check("a graded module check is caught", "module check is not graded" in out, out)
        check("a correct answer that is not an option is caught", "the correct answer 'D'" in out, out)
        check("... and approval is refused", cs_run("approve", cb2, "--module", "1", "--by", "x")[0] == 1)

        print("\n-- the words a slide's own template needs - drafted by the factory, approved like the text")
        good = copy.deepcopy(SCRIPT)
        screen(good, "s04")["asks"] = "\n".join("Question %d?" % (i + 1) for i in range(len(cs.lines_of(RECAP_TEXT))))
        screen(good, "t01")["before"] = "Why gas is carried cold\nWhich ship carries what"
        screen(good, "s03")["points"] = "Four ways to hold the cargo\nMembrane tanks lean on the hull"
        check("the summary's questions, the self-check list and short points are valid where they belong", cs.shape_problems(good) == [],
              cs.shape_problems(good))
        bare_pts = copy.deepcopy(good)
        screen(bare_pts, "s03").update(visual_kind="none", picture={"kind": "none"})
        check("short points need no picture - a plain slide may be short points alone", cs.shape_problems(bare_pts) == [],
              cs.shape_problems(bare_pts))
        many = copy.deepcopy(good)
        screen(many, "s03")["points"] = "\n".join("Point %d" % i for i in range(cs.RULES["points"]["max"] + 1))
        check("... their number comes from theory-rules.json \"points\"",
              any("\"points\" are %d-%d" % (cs.RULES["points"]["min"], cs.RULES["points"]["max"]) in p for p in cs.shape_problems(many)),
              cs.shape_problems(many))
        check("... and only the fields a slide has are its boxes", ("asks", screen(good, "s04")["asks"]) in cs.fields_of(screen(good, "s04"))
              and not [f for f, _ in cs.fields_of(screen(good, "s01")) if f in cs.SLIDE_EXTRA])
        cb5 = new_course(tmp, "shapes", good)
        cs_run("render", cb5, "--module", "1")
        rpage = io.open(cs.paths(cb5, 1)["review"], encoding="utf-8").read()
        check("the review page shows them for approval, in the operator's language",
              html.escape(LV["s_asks"]) in rpage and "Question 2?" in rpage and html.escape(LV["s_before"]) in rpage
              and html.escape(LV["s_points"]) in rpage and "Membrane tanks lean on the hull" in rpage)
        bad = copy.deepcopy(good)
        screen(bad, "s04")["asks"] = "Only one?"
        screen(bad, "s01").update(asks="Not a summary?", claim="Gas tankers are like oil tankers.", claim_is="false")
        screen(bad, "t02")["before"] = "Everything"
        screen(bad, "s02").update(claim="Propane is carried warm.", claim_is="maybe")
        screen(bad, "s03").update(choices="Go in\nStop", why="No", right="C", claim="Cold is safe.", claim_is="false")
        pb = cs.shape_problems(bad)
        for what, word in (("a summary question for each line", "one question for each line"), ("questions only on the summary", "this is not the summary"),
                           ("the self-check list only for a self-check", "is the list for a self-check"), ("true or false said", "\"claim_is\""),
                           ("a scenario marked active", "\"active\": \"scenario\""), ("a why for each choice", "one line for each choice"),
                           ("the right letter one of the choices", "\"right\" is the letter"), ("never the same look twice in a row", "(L62)")):
            check("... caught: %s" % what, any(word in x for x in pb), pb)
        lst = copy.deepcopy(good)
        screen(lst, "s03").update(active="scenario", ask="What now?", choices=["Go in", "Stop"], why=["No", "Yes"], right="B")
        try:
            pb = cs.shape_problems(lst)
            check("choices and why written as lists are a must-fix that says how, never a crash",
                  any("\"choices\" is text" in x for x in pb) and any("\"why\" is text" in x for x in pb), pb)
        except (AttributeError, TypeError) as e:
            check("choices and why written as lists are a must-fix that says how, never a crash", False, repr(e))
        dr = copy.deepcopy(SCRIPT)
        dr["screens"].insert(5, {"id": "s05", "kind": "slide", "title": "Quick fire", "drill": "quick-fire", "text": "No answer here",
                                 "notes": "", "minutes": 0, "seconds": 500})
        pb = cs.shape_problems(dr)
        check("a drill: its lines \"prompt | answer\", its seconds 5-120, and after the module's last teaching slide",
              any("prompt | answer" in x for x in pb) and any("5 to 120" in x for x in pb) and any("last teaching slide" in x for x in pb), pb)

        print("\n-- the operator edits the Word file - read, and do NOT apply")
        def edits(doc):
            m = box(doc, "s03.text")
            new = m.group(0).replace("rely on the hull, through the insulation, for their strength", "are supported by the hull, through the insulation")
            doc = doc.replace(m.group(0), new)
            m = box(doc, "q01.opt.B")     # a tracked change: 'room' deleted, 'ambient' inserted
            new = m.group(0).replace('<w:t xml:space="preserve">At room temperature, under pressure</w:t></w:r>',
                                     '<w:t xml:space="preserve">At </w:t></w:r><w:del w:id="91" w:author="Anna"><w:r><w:delText>room</w:delText></w:r></w:del>'
                                     '<w:ins w:id="92" w:author="Anna"><w:r><w:t>ambient</w:t></w:r></w:ins><w:r><w:t xml:space="preserve"> temperature, under pressure</w:t></w:r>')
            doc = doc.replace(m.group(0), new)
            m = box(doc, "s01.title")     # a comment on the title
            new = m.group(0).replace("<w:sdtContent><w:p>", '<w:sdtContent><w:p><w:commentRangeStart w:id="5"/>', 1)
            doc = doc.replace(m.group(0), new)
            m = box(doc, "s02.visual")    # a box deleted outright
            doc = doc.replace(m.group(0), "")
            doc = doc.replace("</w:body>", '<w:p><w:r><w:t>Please add a slide on BOG.</w:t></w:r></w:p></w:body>')   # typed outside the boxes
            comments = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:comments xmlns:w="%s">'
                        '<w:comment w:id="5" w:author="Anna"><w:p><w:r><w:t>Say LNG and LPG carriers.</w:t></w:r></w:p></w:comment></w:comments>' % W)
            return doc, {"word/comments.xml": comments.encode("utf-8")}
        edit_docx(p["docx"], edits)
        before = io.open(p["script"], encoding="utf-8").read()
        code, out = cs_run("read", c, "--module", "1")
        check("typed text is found - named by its slide, and only the changed words",
              LV["s_slide_n"].format(n=5) + " (s03), the slide text" in out and '"rely on" becomes "are supported by"' in out, out)
        check("a tracked change is read as if accepted, and said to be tracked, by whom",
              'answer B becomes "At ambient temperature, under pressure"' in out and "tracked changes in q01.opt.B" in out and "Anna" in out, out)
        check("a question is named by its task and number", LV["s_question_in"].format(set=LV["s_sc_name"].format(k=1), q=1) + " (q01)" in out, out)
        check("a comment is placed on its screen and field", "comment on s01.title from Anna" in out, out)
        check("a deleted box is reported, not guessed", "box for s02.visual was deleted" in out, out)
        check("text typed outside the boxes is reported, not guessed", "Please add a slide on BOG." in out and "will not guess" in out, out)
        check("NOTHING was applied - the script is unchanged, a pending list waits",
              io.open(p["script"], encoding="utf-8").read() == before and os.path.isfile(p["pending"]))
        code, out = cs_run("approve", c, "--module", "1", "--by", "Anna")
        check("approval is refused while understood changes wait", code == 1 and "waiting" in out, out)
        code, out = cs_run("apply", c, "--module", "1")
        check("apply refuses without --confirmed", code == 2 and "--confirmed" in out, out)

        print("\n-- the operator confirmed: apply")
        code, out = cs_run("apply", c, "--module", "1", "--confirmed")
        s = cs.load(p["script"])
        check("the edits are applied", code == 0 and "are supported by the hull" in screen(s, "s03")["text"]
              and screen(s, "q01")["options"][1] == "At ambient temperature, under pressure", out)
        check("comments and notes are NOT applied - they come back as proposals", "were NOT applied" in out and screen(s, "s01")["title"] == "Why gas tankers are different", out)
        fb = io.open(os.path.join(c, "working_claude", "FEEDBACK_LOG.md"), encoding="utf-8").read()
        check("each applied change is logged in FEEDBACK_LOG.md", fb.count("| 3 · M01 ·") == 1 + 2 and fb.count("(Word file)") == 2, fb[-400:])
        check("the old Word file is kept, and a fresh one written",
              any(f.endswith(".docx") for f in os.listdir(p["old"])) and os.path.isfile(p["docx"]))

        print("\n-- a chat correction, then 'no'")
        ch = os.path.join(tmp, "changes.json")
        io.open(ch, "w", encoding="utf-8").write(json.dumps([{"field": "m02.correct", "new": "C"}]))
        code, out = cs_run("propose", c, "--module", "1", "--changes", ch)
        check("a chat correction is shown as understood, not applied", "the correct answer becomes C (was B)" in out and os.path.isfile(p["pending"]), out)
        code, out = cs_run("discard", c, "--module", "1")
        check("'no' discards it and the script is unchanged",
              not os.path.isfile(p["pending"]) and screen(cs.load(p["script"]), "m02")["correct"] == "B", out)

        print("\n-- approval, and what undoes it")
        code, out = cs_run("approve", c, "--module", "1", "--by", "Anna")
        check("the operator's 'next' approves it", code == 0 and cs_run("status", c, "--module", "1")[0] == 0, out)
        io.open(ch, "w", encoding="utf-8").write(json.dumps([{"field": "s01.visual", "new": "Photograph of an LPG carrier"}]))
        cs_run("propose", c, "--module", "1", "--changes", ch)
        cs_run("apply", c, "--module", "1", "--confirmed")
        check("any change after approval makes it a draft again", cs_run("status", c, "--module", "1")[0] == 1)
        for v in ("Photograph A", "Photograph of a membrane LNG carrier alongside"):   # two corrections in the same second
            io.open(ch, "w", encoding="utf-8").write(json.dumps([{"field": "s01.visual", "new": v}]))
            cs_run("propose", c, "--module", "1", "--changes", ch)
            code, out = cs_run("apply", c, "--module", "1", "--confirmed")
        check("two corrections applied in the same second both succeed, and nothing is left waiting",
              code == 0 and not os.path.isfile(p["pending"]) and screen(cs.load(p["script"]), "s01")["visual"].endswith("alongside"), out)
        code, out = cs_run("approve", c, "--module", "1", "--by", "Anna")
        check("... and it can be approved again", code == 0, out)
        # 2.44.1 (IGF M03, 2026-10-16): a change whose value is a list, a number or true crashed the log after the
        # script was already written - the pending list stayed behind and nothing reached FEEDBACK_LOG.md
        ct = new_course(tmp, "types")
        cht = os.path.join(tmp, "types_changes.json")
        io.open(cht, "w", encoding="utf-8").write(json.dumps([{"field": "s01.recap", "new": True}, {"field": "q01.bloom", "new": 3},
                                                               {"field": "q01.options", "new": ["Fully refrigerated", "Pressurised"]}]))
        code, out = cs_run("propose", ct, "--module", "1", "--changes", cht)
        code2, out2 = cs_run("apply", ct, "--module", "1", "--confirmed")
        fb = io.open(os.path.join(ct, "working_claude", "FEEDBACK_LOG.md"), encoding="utf-8").read()
        st = {x["id"]: x for x in cs.load(cs.paths(ct, 1)["script"])["screens"]}
        check("a change to true, a number or a list is proposed, applied and logged, and kept as true / a number / a list",
              code == 0 and code2 == 0 and not os.path.isfile(cs.paths(ct, 1)["pending"]) and "Fully refrigerated / Pressurised" in fb
              and st["s01"]["recap"] is True and st["q01"]["bloom"] == 3 and st["q01"]["options"] == ["Fully refrigerated", "Pressurised"],
              out + out2)

        # 2.46.0: a chat correction may also add a screen, remove one, or change a top-level field of the script
        print("\n-- 2.46.0: a new screen, a removed screen, a screen edited after it was added")
        ca = new_course(tmp, "addrm")
        pa, cha = cs.paths(ca, 1), os.path.join(tmp, "addrm_changes.json")
        q_new = "Which tank type needs no secondary barrier at all?"
        io.open(cha, "w", encoding="utf-8").write(json.dumps([
            {"add_screen": {"id": "q04", "kind": "self-check", "set": "SC1", "mechanic": "single_choice", "question": q_new,
                            "options": ["Type A", "Type B", "Type C"], "correct": "C", "feedback": "Type C."}, "after": "q03"},
            {"field": "q04.feedback", "new": "Type C tanks are pressure vessels and need no secondary barrier."},
            {"remove_screen": "m05"},
            {"add_screen": {"id": "s05", "kind": "slide", "title": "A closer look at Moss tanks", "text": "Moss tanks are spheres.", "minutes": 2},
             "before": "s04"}], ensure_ascii=False))
        code, out = cs_run("propose", ca, "--module", "1", "--changes", cha)
        ids0 = [x["id"] for x in cs.load(pa["script"])["screens"]]
        check("an added and a removed screen are proposed - listed in words, nothing changed yet, the pending list written",
              code == 0 and "nothing has been changed yet" in out and 'a new screen q04 (self-check question, "%s")' % q_new in out
              and "is added after" in out and "(q03)" in out and "is removed" in out and "(m05)" in out and "A closer look at Moss tanks" in out
              and os.path.isfile(pa["pending"]) and "q04" not in ids0 and "m05" in ids0, out)
        check("... the edit of the screen added in the same list reads its old value from the working copy",
              "the new screen q04, the feedback: \"C.\" becomes \"C tanks are pressure vessels" in out, out)
        check("... and the problems the result would have are listed as notes (the minutes no longer add up)",
              "after these changes the script would have: " in out and "minutes add up" in out, out)
        code, out = cs_run("apply", ca, "--module", "1", "--confirmed")
        sa = cs.load(pa["script"])
        ids1 = [x["id"] for x in sa["screens"]]
        fb = io.open(os.path.join(ca, "working_claude", "FEEDBACK_LOG.md"), encoding="utf-8").read()
        check("applied after the yes: the new screen sits after q03, the other before s04, m05 is gone, the later edit landed, the script is a draft",
              code == 0 and ids1.index("q04") == ids1.index("q03") + 1 and ids1.index("s05") == ids1.index("s04") - 1 and "m05" not in ids1
              and screen(sa, "q04")["feedback"].startswith("Type C tanks are pressure vessels") and sa["status"] == "draft"
              and not os.path.isfile(pa["pending"]), out)
        check("... and each is logged with its question or title in words - never a raw screen",
              fb.count("| 3 · M01 · q04 |") == 2 and fb.count("| 3 · M01 · s05 |") == 1 and fb.count("| 3 · M01 · m05 |") == 1
              and q_new in fb and "A closer look at Moss tanks" in fb and "Put these cargoes in order" in fb and "'id'" not in fb and "{" not in fb, fb[-900:])

        print("\n-- 2.46.0: a top-level field of the script")
        cf = new_course(tmp, "sfield")
        pf, chf = cs.paths(cf, 1), os.path.join(tmp, "sfield_changes.json")
        src_new = ["IGC Code 2016: 4.21-4.24", "IMO Model Course 1.04, section 2"]
        io.open(chf, "w", encoding="utf-8").write(json.dumps([{"script_field": "sources", "new": src_new}, {"script_field": "pass_mark", "new": 80},
                                                              {"script_field": "title", "new": "Gas tanker basics"}], ensure_ascii=False))
        code, out = cs_run("propose", cf, "--module", "1", "--changes", chf)
        s0 = cs.load(pf["script"])
        check("script fields are proposed in words, nothing changed yet",
              code == 0 and "nothing has been changed yet" in out and "the script's sources" in out and "the script's pass mark becomes \"80\"" in out
              and "Gas tanker basics" in out and os.path.isfile(pf["pending"]) and "pass_mark" not in s0 and s0["title"] == "Gas tankers", out)
        code, out = cs_run("apply", cf, "--module", "1", "--confirmed")
        s1 = cs.load(pf["script"])
        fb = io.open(os.path.join(cf, "working_claude", "FEEDBACK_LOG.md"), encoding="utf-8").read()
        check("sources, pass_mark and title are applied (a whole number, a list), logged as '3 · M01 · script', the screens untouched",
              code == 0 and s1["sources"] == src_new and s1["pass_mark"] == 80 and s1["title"] == "Gas tanker basics"
              and s1["screens"] == s0["screens"] and fb.count("| 3 · M01 · script |") == 3 and "IMO Model Course 1.04, section 2" in fb, out + fb[-600:])

        print("\n-- 2.46.0: what is refused stops with exit 2 and writes no list")
        base = {"id": "q07", "kind": "self-check", "question": "x?", "mechanic": "single_choice", "options": ["a", "b"], "correct": "A", "feedback": "f"}
        refused = {
            "a field the script keeps for itself (status)": [{"script_field": "status", "new": "approved"}],
            "the screens as a field": [{"script_field": "screens", "new": []}],
            "a screen id that is already used": [{"add_screen": dict(base, id="s01")}],
            "a new screen with no id": [{"add_screen": {k: v for k, v in base.items() if k != "id"}}],
            "a new screen of an unknown kind": [{"add_screen": dict(base, kind="video")}],
            "an 'after' that names no screen": [{"add_screen": base, "after": "zz9"}],
            "a 'before' that names no screen": [{"add_screen": base, "before": "zz9"}],
            "a remove that names no screen": [{"remove_screen": "zz9"}],
            "a remove of a screen added nowhere (it is removed twice)": [{"remove_screen": "m05"}, {"remove_screen": "m05"}],
            "a pass mark that is not a whole number": [{"script_field": "pass_mark", "new": 82.5}],
            "a pass mark over 100": [{"script_field": "pass_mark", "new": 101}],
            "sources that are not a list": [{"script_field": "sources", "new": "IGC Code"}],
            "minutes that are not a number": [{"script_field": "minutes_allocated", "new": "lots"}]}
        for k, (what, entries) in enumerate(refused.items()):
            cr = new_course(tmp, "refuse%d" % k)
            io.open(chf, "w", encoding="utf-8").write(json.dumps(entries))
            code, out = cs_run("propose", cr, "--module", "1", "--changes", chf)
            check("refused: %s" % what, code == 2 and out.startswith("Stopped - ") and not os.path.isfile(cs.paths(cr, 1)["pending"]), out)

        print("\n-- 2.46.0: a script field changed after the list was made")
        cm = new_course(tmp, "stale")
        pm = cs.paths(cm, 1)
        io.open(chf, "w", encoding="utf-8").write(json.dumps([{"script_field": "sources", "new": ["IGC Code"]}]))
        cs_run("propose", cm, "--module", "1", "--changes", chf)
        sm = cs.load(pm["script"])
        sm["sources"] = ["somebody else's edit"]
        cs.save(pm["script"], sm)
        code, out = cs_run("apply", cm, "--module", "1", "--confirmed")
        check("apply stops when a script field is no longer what the list saw, and changes nothing",
              code == 1 and "Stopped - the script changed after the list was made" in out
              and cs.load(pm["script"])["sources"] == ["somebody else's edit"] and os.path.isfile(pm["pending"]), out)

        print("\n-- 2.16.1: the slide-text check still runs on every screen")
        dirty = copy.deepcopy(SCRIPT)
        screen(dirty, "s01")["title"] = "Why gas tankers are different - Revision 3"
        screen(dirty, "s01")["text"] = S01_TEXT + "\nSource: IMO Model Course 1.04"
        screen(dirty, "s01")["notes"] = "- The IMO Model Course 1.04 covers this in section 2.\n- Ask who has sailed on one."
        screen(dirty, "q01")["question"] = "What does OCFAM require here?"
        screen(dirty, "q01")["feedback"] = "LNG is fully refrigerated. [VERIFY: the exact temperature]"
        cd = new_course(tmp, "dirty", dirty)
        code, out = cs_run("render", cd, "--module", "1")
        pd = cs.paths(cd, 1)
        dpage = io.open(pd["review"], encoding="utf-8").read()
        s1, q1 = LV["s_slide_n"].format(n=1), LV["s_question_in"].format(set=LV["s_sc_name"].format(k=1), q=1)
        for what, needle in (("a model course cited as a source on a slide", s1 + " · text"),
                             ("version control on the opening slide", s1 + " · title"),
                             ("an internal abbreviation in a question", q1 + " · question"),
                             ("a factory marker in the feedback", q1 + " · feedback")):
            check("found and shown on the review page: " + what, html.escape(needle) in dpage and lv("s_textcheck_title") in dpage, needle)
        notes_li = re.search(r"<li><b>%s · notes</b>.*?</li>" % re.escape(html.escape(s1)), dpage)
        check("a model course in the INSTRUCTOR notes is only a note, never a must-fix",
              notes_li is not None and lv("s_textcheck_note") in notes_li.group(0) and lv("s_textcheck_must") not in notes_li.group(0),
              notes_li and notes_li.group(0))
        code, out = cs_run("approve", cd, "--module", "1", "--by", "Anna")
        check("approval is refused while a must-fix text finding stands", code == 1 and "must be fixed first" in out, out)

        print("\n-- the built module says exactly the approved words")
        s = cs.load(p["script"])
        mdir = os.path.join(c, "modules", "m1")
        os.makedirs(os.path.join(mdir, "tasks"))
        def slide(x, extra=""):
            lines = "".join('<p data-script-field="text">%s</p>' % l for l in x["text"].split("\n"))
            lines += "".join('<p data-script-field="%s">%s</p>' % (f, x[f]) for f in ("ask", "reveal") if x.get(f))
            return ('<section class="slide" data-script="%s" data-cue="instructor only"><div class="slide-kind">Theory · A1</div>'
                    '<h2 data-script-field="title">%s</h2>%s<svg><text>label</text></svg><p class="src">Source: SIGTTO</p>%s</section>'
                    % (x["id"], x["title"], lines, extra))
        def task(x, correct=None, drop_item=False, flip=False, keys=False):
            mk = (lambda t, r: ' data-key="%s"' % cs.gb_key(x["id"], t, 1 if r else 0)) if keys else (lambda t, r: ' data-correct="true"' if r else "")
            opts = "".join('<button data-script-field="opt.%s"%s>%s</button>' % (L, mk(o, L in (correct or cs.correct_letters(x))), o)
                           for L, o in zip(cs.letters(len(x.get("options", []))), x.get("options", []))) if cs.uses(x, "options") else ""
            if cs.uses(x, "answer") and cs.mech(x) != "set_value":
                items, right = cs.answer_items(x)
                items = list(reversed(items))                    # the tablet shuffles them
                if drop_item:
                    items = items[1:]
                mark = (lambda t: t not in right) if flip else (lambda t: t in right)
                opts += "".join('<span data-script-field="answer"%s>%s</span>' % (mk(t, bool(right and mark(t))), t) for t in items)
            return ('<div data-script="%s"><p data-script-field="question">%s</p>%s<p data-script-field="feedback">%s</p></div>'
                    % (x["id"], x["question"], opts, x["feedback"]))
        def build(slides_extra="", drop=None, correct=None, word=None, drop_item=False, flip=False, keys=False):
            sl = [x for x in s["screens"] if x["kind"] in cs.INSTRUCTOR and x["id"] != drop]
            deck = "<html><body>%s</body></html>" % "".join(slide(x, slides_extra if x["id"] == "s01" else "") for x in sl)
            if word:
                deck = deck.replace(word[0], word[1], 1)
            io.open(os.path.join(mdir, "module.html"), "w", encoding="utf-8").write(deck)
            tk = [x for x in s["screens"] if x["kind"] in cs.TASKS]
            io.open(os.path.join(mdir, "tasks", "t1.html"), "w", encoding="utf-8").write(
                "<html><body>%s</body></html>" % "".join(task(x, correct if x["id"] == "m02" else None, drop_item and x["id"] == "m03", flip and x["id"] == "m01", keys) for x in tk))
            return run(MATCH, c, "--module", "1")
        code, out = build()
        check("a module that says exactly the approved words passes", code == 0, out)
        code, out = build(word=("supported by the hull", "supported by the ship's hull"))
        check("one changed word fails", code == 1 and "s03" in out, out)
        code, out = build(slides_extra="<p>An extra sentence nobody approved.</p>")
        check("an extra sentence on a slide fails", code == 1 and "not in the approved script" in out, out)
        code, out = build(slides_extra="<p>%s</p>" % cs.note_lines(S01_NOTES)[0][2:])
        check("the instructor notes put onto a slide fail - they belong on the instructor's panel", code == 1 and "not in the approved script" in out, out)
        code, out = build(drop="s02")
        check("a screen that was not built fails", code == 1 and "s02) is not built" in out, out)
        code, out = build(correct="A")
        check("a wrong correct answer fails", code == 1 and "marked correct is A - approved: B" in out, out)
        code, out = build(drop_item=True)
        check("a matching task missing one of its approved items fails", code == 1 and "m03" in out and "items are not the approved ones" in out, out)
        code, out = build(flip=True)
        check("a tap-the-place task with the wrong place marked right fails", code == 1 and "marked right are" in out, out)
        code, out = build(keys=True)
        check("2.23.0: answers marked by key (data-key = gbKey), not readable in the page, pass the same check", code == 0, out)
        code, out = build(keys=True, correct="A")
        check("... and a key on the wrong answer is caught", code == 1 and "marked correct is A - approved: B" in out, out)
        code, out = build(keys=True, flip=True)
        check("... for tap-the-place tasks too", code == 1 and "marked right are" in out, out)
        check("gbKey is FNV-1a over id|text|value - the same as the page's own", cs.gb_key("q01", "  About  -162 °C ", 1) == cs.gb_key("q01", "About -162 °C", 1)
              and len(cs.gb_key("q01", "x", 1)) == 8 and cs.gb_key("q01", "x", 1) != cs.gb_key("q01", "x", 0), cs.gb_key("q01", "x", 1))
        code, out = build(slides_extra='<p data-script-ignore="decor">Deck furniture</p>')
        check("data-script-ignore is allowed but counted for QA", code == 0 and "data-script-ignore" in out, out)
        io.open(ch, "w", encoding="utf-8").write(json.dumps([{"field": "s01.visual", "new": "Another photograph"}]))
        cs_run("propose", c, "--module", "1", "--changes", ch)
        cs_run("apply", c, "--module", "1", "--confirmed")
        code, out = build()
        check("a script changed after approval fails the match", code == 1 and "not approved" in out, out)

        print("\n-- 2.42.0: no module starts before the approved ILO map and the knowledge-base decision")
        import course_gate
        import ilo_map
        ng = new_course(tmp, "nogate", gate=False)
        code, out = cs_run("render", ng, "--module", "1")
        check("no architecture, no ILO map, no KB decision: render stops (exit 2), writes nothing, and says each",
              code == 2 and "cannot be started yet" in out and "architecture is not written" in out
              and "knowledge base" in out and not os.path.isdir(os.path.join(ng, "to_review")), out)
        code, out = cs_run("approve", ng, "--module", "1", "--by", "Anna")
        check("approve stops the same way", code == 2 and "cannot be approved yet" in out
              and cs.load(cs.paths(ng, 1)["script"]).get("status") == "draft", out)
        gate_fixture.open_gate(ng, approve=False, kb=False)
        code, out = cs_run("render", ng, "--module", "1")
        check("an ILO map nobody approved, and no KB decision: still stopped - both named",
              code == 2 and "has not approved the Stage 2 page" in out and "--approve --by" in out
              and "There is no knowledge base for this course yet" in out and "ILO map yet" not in out, out)
        gate_fixture.open_gate(ng, kb=False)
        code, out = cs_run("render", ng, "--module", "1")
        check("approved, but no KB decision: still stopped", code == 2 and "knowledge base" in out and "Stage 2 page yet" not in out, out)
        gate_fixture.open_gate(ng)
        code, out = cs_run("render", ng, "--module", "1")
        check("approved ILO map + KB decided (declined is allowed): the script is started", code == 0, out)
        os.remove(ilo_map.path(ng))
        code, out = cs_run("render", ng, "--module", "1")
        check("the ILO map file missing: stopped, and told how it is written", code == 2 and "no ILO map yet" in out
              and "make_architecture_page.py" in out, out)
        ilo_map.build(ng, quiet=True)
        ap = os.path.join(ng, "working_claude", "architecture.json")
        arch = cs.load(ap)
        arch["modules"][0]["sub_ilos"].append({"id": "1.3", "status": "added", "text": "Name the ESD triggers.", "why": "x"})
        cs.save(ap, arch)
        code, out = cs_run("render", ng, "--module", "1")
        check("a Sub-ILO added after approval: stopped - the map is stale and the approval old", code == 2
              and "out of date" in out and "changed after the operator approved" in out, out)
        code, out = run(os.path.join(HERE, "course_gate.py"), ng, "--module", "1")
        check("course_gate.py says the same, exit 2", code == 2 and "changed after the operator approved" in out, out)
        arch["modules"][0]["sub_ilos"].pop()
        cs.save(ap, arch)
        code, out = run(os.path.join(HERE, "course_gate.py"), ng, "--module", "1")
        check("... put back, the gate is open again and names who approved", code == 0 and "approved by Test" in out, out)
        code, out = run(os.path.join(HERE, "course_gate.py"), ng, "--module", "7")
        check("a module with no rows in the ILO map is stopped on its own", code == 2 and "Module 7 has no Sub-ILO" in out, out)
        nos = os.path.join(tmp, "noscript")
        os.makedirs(os.path.join(nos, "working_claude"))
        code, out = cs_run("render", nos, "--module", "1")
        check("no script yet, gate shut: it says what comes first, before anyone writes one",
              code == 2 and "no content script" in out and "cannot be started yet" in out, out)

        print("\n-- 2.42.0: the ILO map and sources check")
        cl = new_course(tmp, "iloclean")
        check("the example module teaches and checks both Sub-ILOs and lists its sources: nothing found",
              cs.ilo_findings(cl, SCRIPT) == [], cs.ilo_findings(cl, SCRIPT))
        bad = copy.deepcopy(SCRIPT)
        bad["sources"] = []
        screen(bad, "s03")["sub_ilo"] = "1.1"                    # 1.2 now taught nowhere
        del screen(bad, "q02")["sub_ilo"]
        screen(bad, "m01")["sub_ilo"] = "9.9"
        screen(bad, "m03")["sub_ilo"] = "1.1"                    # 1.2 now checked nowhere
        fr = cs.ilo_findings(cl, bad)
        rules = sorted(f["rule"] for f in fr)
        check("empty sources, a question without sub_ilo, a Sub-ILO the module does not own, one taught nowhere and checked nowhere",
              rules == ["i_no_sources", "i_not_checked", "i_not_taught", "i_q_no_sub", "i_unknown_sub"], rules)
        check("... every one a must-fix, in the operator's language",
              all(f["level"] == cs.FAIL for f in fr) and any(LV["i_not_taught"].split("{s}")[0] in f["detail"] for f in fr), fr)
        check("... the unknown one names where it is, and what the module has",
              any(f["rule"] == "i_unknown_sub" and f["screen"] == "m01" and "1.1, 1.2" in f["detail"] for f in fr), fr)
        tags = copy.deepcopy(SCRIPT)
        screen(tags, "s01")["sub_ilo"] = ["1.1", "1.2"]
        screen(tags, "s03")["sub_ilo"] = "1.1"
        check("a slide may teach two Sub-ILOs (a list)", cs.ilo_findings(cl, tags) == [], cs.ilo_findings(cl, tags))

        print("\n-- 2.132.0: a Sub-ILO that asks the trainee to DO something is practised, not only shown on slides")
        cd = new_course(tmp, "ilodoing")
        mp = ilo_map.path(cd)
        imap = cs.load(mp)
        for r in imap["rows"]:
            if str(r.get("sub_ilo_id")) == "1.2":
                r["sub_ilo"] = "Build a Gantt schedule with dependencies and find the critical path."
        cs.save(mp, imap)
        fd = cs.ilo_findings(cd, SCRIPT)
        check("slides and questions only: a note naming the verb and its level",
              [f["rule"] for f in fd] == ["i_not_practised"] and fd[0]["level"] == cs.NOTE
              and '"build"' in fd[0]["detail"] and "Create" in fd[0]["detail"] and "1.2" in fd[0]["detail"], fd)
        check("'build' and 'make' are read as doing verbs (they were missing from the list)",
              cs.bloom_map.ilo_level("Build a Gantt schedule", "en")["level"] == 6
              and cs.bloom_map.ilo_level("Make a resource plan", "en")["level"] == 3)
        withact = copy.deepcopy(SCRIPT)
        withact["screens"].append({"id": "a01", "kind": "activity", "title": "Build the dry-dock Gantt", "text": "x",
                                   "notes": "- n", "minutes": 40, "sub_ilo": "1.2"})
        check("an activity screen tagged to it clears it", cs.ilo_findings(cd, withact) == [], cs.ilo_findings(cd, withact))
        cs.save(os.path.join(cd, "working_claude", "assessment_map.json"),
                {"exercises": [{"id": "EX1", "module": "M01", "title": "Gantt exercise", "sub_ilos": ["1.2"]}]})
        check("... and so does an exercise assessment_map.json gives this module", cs.ilo_findings(cd, SCRIPT) == [],
              cs.ilo_findings(cd, SCRIPT))
        cs.save(os.path.join(cd, "working_claude", "assessment_map.json"),
                {"exercises": [{"id": "EX1", "module": 2, "title": "Gantt exercise", "sub_ilos": ["1.2"]}]})
        check("... but not one another module owns", [f["rule"] for f in cs.ilo_findings(cd, SCRIPT)] == ["i_not_practised"])
        for r in imap["rows"]:
            if str(r.get("sub_ilo_id")) == "1.2":
                r["bloom"] = 2
        cs.save(mp, imap)
        check("a level written on the row ('bloom': 2) wins over the verb", cs.ilo_findings(cd, SCRIPT) == [],
              cs.ilo_findings(cd, SCRIPT))
        check("the example's own Explain / Identify Sub-ILOs owe no practice (nothing found above)",
              cs.ilo_findings(cl, SCRIPT) == [])
        # 2.52.0 (IGF M01 1.b: "explain the operating modes and who on board is involved" - 'who' taught, never asked)
        check("a Sub-ILO is cut into its parts only before a verb or who/what/where - a list of objects stays one part",
              cs.clauses("Explain the main operating modes of an IGF ship - gas mode, fuel-oil mode, bunkering - and who on board "
                         "is involved.") == ["Explain the main operating modes of an IGF ship", "who on board is involved"]
              and cs.clauses("Identify the hazards of LNG, CNG and methanol (and hydrogen).") == ["Identify the hazards of LNG, CNG and methanol"]
              and cs.clauses("On a fire control plan, identify the A-60 boundaries and state why") ==
              ["On a fire control plan, identify the A-60 boundaries", "state why"],
              cs.clauses("Explain the main operating modes of an IGF ship - gas mode, fuel-oil mode, bunkering - and who on board is involved."))
        cc = new_course(tmp, "iloclause")
        mp = ilo_map.path(cc)
        imap = cs.load(mp)
        for r in imap["rows"]:
            if str(r.get("sub_ilo_id")) == "1.2":
                r["sub_ilo"] = "Identify the cargo containment systems and the secondary barrier each needs, and who on board inspects them."
        cs.save(mp, imap)
        fc = [f for f in cs.ilo_findings(cc, SCRIPT) if f["rule"] == "i_clause_not_checked"]
        check("a part of a Sub-ILO no question tagged to it asks about is a finding on the review page - a NOTE, never a block",
              len(fc) == 1 and "who on board inspects them" in fc[0]["detail"] and "1.2" in fc[0]["detail"]
              and fc[0]["level"] == cs.NOTE and not cs.blocking(fc), cs.ilo_findings(cc, SCRIPT))
        check("... the parts its questions do ask about are not ('the secondary barrier' - m03)",
              not any("secondary barrier" in f["detail"] for f in fc), fc)
        nomap = new_course(tmp, "nomapfind", gate=False)
        check("without an ILO map the check adds nothing (the gate stops the module instead)", cs.ilo_findings(nomap, bad) == [])
        cb2 = new_course(tmp, "ilobad", script=bad)
        code, out = cs_run("render", cb2, "--module", "1")
        page = io.open(cs.paths(cb2, 1)["review"], encoding="utf-8").read()
        check("the findings are on the review page under their own heading, and in the chat output",
              html.escape(LV["s_ilo_title"]) in page and "The ILO map and sources check found 5" in out, out)
        code, out = cs_run("approve", cb2, "--module", "1", "--by", "Anna")
        check("they block approval like the theory check", code == 1 and LV["i_not_checked"].format(s="1.2") in out, out)
        code, out = cs_run("approve", cb2, "--module", "1", "--by", "Anna", "--despite-findings")
        rec = cs.load(cs.paths(cb2, 1)["script"])
        check("... unless the operator approves despite them - recorded", code == 0
              and {"i_no_sources", "i_not_taught"} <= {f["rule"] for f in rec.get("approved_despite_findings", [])}, out)
        fin = copy.deepcopy(SCRIPT)
        fin["module"] = "final"
        screen(fin, "m02")["sub_ilo"] = "4.a"
        check("the final assessment: every question names a Sub-ILO the course owns; no per-module coverage",
              [f["rule"] for f in cs.ilo_findings(cl, fin)] == ["i_unknown_sub"], cs.ilo_findings(cl, fin))

        print("\n-- 2.42.0: a script approved before the gate is reported, never invalidated")
        old = copy.deepcopy(SCRIPT)
        old.pop("sources")
        for x in old["screens"]:
            x.pop("sub_ilo", None)
        old.update(status="approved", approved_by="Aleksis", approved_on="2026-10-14")
        old["approved_hash"] = cs.content_hash(old)
        po = new_course(tmp, "pilot", script=old, gate=False)
        code, out = cs_run("render", po, "--module", "1")
        check("an approved script re-renders with no gate at all (nothing to start)", code == 0, out)
        gate_fixture.open_gate(po)
        code, out = cs_run("render", po, "--module", "1")
        after = cs.load(cs.paths(po, 1)["script"])
        check("with the ILO map, its gaps are reported on the page and in the chat ...",
              "The ILO map and sources check found" in out and "i_no_sources" in {f["rule"] for f in cs.ilo_findings(po, after)}, out)
        code, out = cs_run("status", po, "--module", "1")
        check("... and it stays approved - same hash, same approver", code == 0 and "approved by Aleksis on 2026-10-14" in out
              and after["approved_hash"] == cs.content_hash(after), out)

        print("\n-- 2.49.2 (F9): a picture-only change re-approves an old script cleanly; (F10) who proposed and who confirmed is kept")
        pc = os.path.join(tmp, "pic.json")
        io.open(pc, "w", encoding="utf-8").write(json.dumps([{"field": "s01.visual", "new": "Another photograph of a tank"}]))
        code, out = cs_run("propose", po, "--module", "1", "--changes", pc, "--proposed-by", "Claude (agent)")
        pend = cs.load(cs.paths(po, 1)["pending"])
        check("propose says which new rules apply: none of the ILO map rules, for a picture", code == 0
              and "approved before the ILO map and sources rules" in out and "will not hold the script to those rules" in out, out)
        check("... and keeps who proposed it", pend.get("proposed_by") == "Claude (agent)", pend)
        code, out = cs_run("apply", po, "--module", "1", "--confirmed", "--confirmed-by", "Aleksis")
        rec = cs.load(cs.paths(po, 1)["script"])
        fbt = io.open(os.path.join(po, "working_claude", "FEEDBACK_LOG.md"), encoding="utf-8").read()
        check("apply logs the proposer and the confirmer, not the operator's words by default",
              "[proposed by Claude (agent); confirmed by Aleksis]" in fbt and "(chat)" in fbt, fbt[-300:])
        arch_applied = [f for f in os.listdir(cs.paths(po, 1)["old"]) if ".applied" in f]
        check("... the archived list names who confirmed it", arch_applied and cs.load(os.path.join(cs.paths(po, 1)["old"], arch_applied[-1])).get("confirmed_by") == "Aleksis", arch_applied)
        check("... and the script remembers what changed since its approval",
              rec.get("since_approval") == [{"op": "edit", "screen": "s01", "field": "visual"}] and rec["status"] == "draft", rec.get("since_approval"))
        code, out = cs_run("approve", po, "--module", "1", "--by", "Aleksis")
        rec = cs.load(cs.paths(po, 1)["script"])
        check("approve: the picture-only change re-approves cleanly - the new rules stay suggestions, said so",
              code == 0 and "stay suggestions" in out and rec["status"] == "approved" and "since_approval" not in rec
              and "ilo_map" not in (rec.get("approved_checks") or []), out)
        # (2.116.0: "chart" on a 3D slide is a must-fix now - the edit keeps to a picture that is not a flat idea)
        io.open(pc, "w", encoding="utf-8").write(json.dumps([{"field": "s02.visual", "new": "A different view of the three cargoes' tanks"}]))
        cs_run("propose", po, "--module", "1", "--changes", pc)
        code, out = cs_run("apply", po, "--module", "1", "--confirmed")
        fbt = io.open(os.path.join(po, "working_claude", "FEEDBACK_LOG.md"), encoding="utf-8").read()
        check("without names, they are 'not stated' - never assumed to be the operator's", "[proposed by not stated; confirmed by not stated]" in fbt, fbt[-300:])
        io.open(pc, "w", encoding="utf-8").write(json.dumps([{"field": "s03.sub_ilo", "new": "1.1"}]))
        code, out = cs_run("propose", po, "--module", "1", "--changes", pc)
        check("a change to a Sub-ILO tag: the rules apply in full, and propose says so", "check those rules in full" in out, out)
        cs_run("apply", po, "--module", "1", "--confirmed", "--confirmed-by", "Aleksis")
        code, out = cs_run("approve", po, "--module", "1", "--by", "Aleksis")
        check("... and approve holds the script to them: sources, untagged questions, a Sub-ILO taught nowhere", code == 1
              and "must be fixed" in out and LV["i_no_sources"] in out, out)
        fixed = cs.load(cs.paths(po, 1)["script"])
        for x in fixed["screens"]:                               # the tags the example module has
            x["sub_ilo"] = screen(SCRIPT, x["id"])["sub_ilo"] if "sub_ilo" in screen(SCRIPT, x["id"]) else x.get("sub_ilo")
        fixed["sources"] = list(SCRIPT["sources"])
        cs.save(cs.paths(po, 1)["script"], fixed)
        code, out = cs_run("approve", po, "--module", "1", "--by", "Aleksis")
        rec = cs.load(cs.paths(po, 1)["script"])
        check("once the script meets them, it is approved and remembers the rules were checked in full",
              code == 0 and "ilo_map" in (rec.get("approved_checks") or []), out)
        io.open(pc, "w", encoding="utf-8").write(json.dumps([{"field": "s01.visual", "new": "A third photograph"}]))
        cs_run("propose", po, "--module", "1", "--changes", pc)
        code, out = cs_run("propose", po, "--module", "1", "--changes", pc)
        check("... after that no old-script note is shown (a new approval is checked in full)", "approved before the ILO map" not in out, out)
        cs_run("apply", po, "--module", "1", "--confirmed")
        tagless = cs.load(cs.paths(po, 1)["script"])
        screen(tagless, "q01").pop("sub_ilo", None)
        cs.save(cs.paths(po, 1)["script"], tagless)
        code, out = cs_run("approve", po, "--module", "1", "--by", "Aleksis")
        check("... and a fully-checked script is held to the rules on every re-approval", code == 1 and LV["i_q_no_sub"].split("{")[0] in out, out)
        fresh = new_course(tmp, "ilofresh", script=bad)
        code, out = cs_run("approve", fresh, "--module", "1", "--by", "Anna")
        check("a new approval (never approved) is checked in full", code == 1 and "stay suggestions" not in out and LV["i_not_checked"].format(s="1.2") in out, out)

        print("\n-- the review files never ship to a tablet")
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), "course-tablet-publisher", "scripts"))
        import gates
        plat = gates.load_platform()
        repo = os.path.join(tmp, "repo")
        base = os.path.join(repo, plat["asset_roots"]["trainee"], "courses", "x", "review", "")
        for n in ("M01_SCRIPT_REVIEW.html", "M01_SCRIPT.docx", "../to_review/M01_SCRIPT_REVIEW.html", "../to_review/M01_INSTRUCTOR_NOTES.md",
                  "../working_claude/script/M01.json", "../working_claude/COURSE_STATE.md"):
            check("the publisher sorts %s as INTERNAL" % n, gates.classify(repo, plat, base + n) == "INTERNAL", gates.classify(repo, plat, base + n))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    # 2.52.0 - the space between a numbered step's marker and its bold term is part of the words (M02 s04: "3Gas detection")
    import check_script_match as csm
    col = csm.Collect()
    col.feed('<section data-script="s04"><ol><li data-script-field="text" data-i="3"><span class="n">3</span> <b>Gas detection</b>'
             ' - 40 % LEL on two detectors.</li><li data-script-field="text" data-i="4"><b>Fuel</b>\n  <i>tank</i></li></ol></section>')
    got = [csm.norm(x) for x in col.screens["s04"]["fields"]["text"]]
    check("check_script_match: the space between </span> and <b> (and between two tags on two lines) is read as a space - "
          "\"3 Gas detection\", never \"3Gas detection\"", got == ["3 Gas detection - 40 % LEL on two detectors.", "Fuel tank"], got)
    check("check_script_match: a field the script writes as a list (a recap's asks) is matched item by item, never as "
          "the list's Python text", csm.approved_lines(["Which IP code?", "Why  does it hold?"]) == ["Which IP code?", "Why does it hold?"]
          and csm.approved_lines("One\nTwo") == ["One", "Two"], csm.approved_lines(["Which IP code?"]))
    col2 = csm.Collect()
    col2.feed('<section data-script="s05"><p data-script-field="text"><b>Fuel</b><i>tank</i></p></section>')
    check("... and only a space the page has: words glued in the page still read glued (the check is not loosened)",
          [csm.norm(x) for x in col2.screens["s05"]["fields"]["text"]] == ["Fueltank"], col2.screens["s05"])
    groups_part()
    photo_task_part()
    theory_before_task_part()
    readiness_part()
    expert_change_part()
    skeleton_part()
    hours_part()
    check_matches_approve_part()
    slide_quality_part()
    print("\n" + "=" * 72)
    print("%d passed, %d failed" % (len(PASS), len(FAIL)))
    if FAIL:
        return 1
    print("\nThe lesson is shown on the two tablets it runs on, there is enough theory before every task, every\n"
          "correction is shown before it is applied, and the built module says exactly what was approved.")
    return 0


# SCMA M02 as built on 2026-12-08: the slides the owner's walk and the slide-quality audit named
SCMA_S15 = {"id": "s15", "kind": "slide", "sub_ilo": "2.4.M", "title": "The VFD motor cable screen", "layout": "figure-stage",
            "text": "Both ends: screen 360° in an EMC gland\nMakers: a PE pigtail is weaker\nOne whitepaper: no earth point between",
            "visual_kind": "schematic", "visual": "A drive, its screened motor cable and the motor",
            "picture": {"kind": "figure", "aspect": "16:9", "shows": "A drive, a screened cable and a motor"},
            "notes": "Say: the screen is ended at the drive and at the motor in a 360-degree EMC gland.", "minutes": 6}
SCMA_S16 = {"id": "s16", "kind": "slide", "sub_ilo": "2.4.M", "title": "Decide: the noisy pump drive", "active": "scenario",
            "text": "70 m screened motor cable\nScreen ends in a pigtail at the drive, open at the motor\n"
                    "Speed-dependent noise on a 4-20 mA signal\nOccasional over-current trips",
            "ask": "What is the first corrective work?",
            "choices": "End the screen 360° in EMC glands at both ends; check cable length\nAlso earth the screen halfway\n"
                       "Replace the 4-20 mA transmitter",
            "why": "Makers: a 360-degree termination gives high-frequency current a low-impedance path; a long cable can cause trips.\n"
                   "One whitepaper warns against intermediate earthing.\nThe transmitter is the victim, not the source.",
            "right": "A", "layout": "case", "visual_kind": "none", "visual": "", "picture": {"kind": "none"},
            "notes": "Say: in pairs, three minutes: name the source, the victim and the work.", "minutes": 8}
SCMA_S02 = {"id": "s02", "kind": "slide", "sub_ilo": "2.1.M", "title": "Go or no-go: a cheap panel", "active": "scenario",
            "text": "A starter panel with shore certification only\nIt sits beside a fixed fire-fighting spray\nIP20 enclosure",
            "ask": "Do you accept it?",
            "choices": "Go - shore panels use the same parts inside\n"
                       "No-go - ask for marine test evidence: tilt, heat, flame and enclosure\n"
                       "Go - cover it with a plastic sheet against the spray",
            "why": "Shore parts are not tested for the sea.\nType approval and IP for the location decide.\nA sheet is no enclosure.",
            "right": "B", "layout": "case", "visual_kind": "none", "visual": "", "picture": {"kind": "none"},
            "notes": "Say: in pairs, two minutes: write go or no-go and one reason, then we vote.", "minutes": 4}


def slide_quality_part():
    """gate 9 (FACTORY_LAWS.md, 2026-12-08): the checks that would have stopped SCMA M02 as it was built"""
    print("\n-- gate 9: every slide teaches (SCMA M02, 2026-12-08)")
    mod = lambda screens: {"module": 2, "title": "SCMA M02", "status": "draft", "screens": copy.deepcopy(screens)}
    th = lambda screens: cs.theory_findings(mod(screens))[0]
    got = [f for f in th([SCMA_S15, SCMA_S16]) if f["screen"] == "s16"]
    lk = [f for f in got if f["rule"] == "t_long_key"]
    check("M02 s16: the right choice is the longest by far (13 words beside 5 and 5) - a must-fix on the slide's choices",
          len(lk) == 1 and lk[0]["level"] == cs.FAIL and lk[0]["field"] == "choices" and "13" in lk[0]["detail"], got)
    rp = [f for f in got if f["rule"] == "t_merge_neighbours"]
    check("M02 s15 -> s16: the case says again most of the slide before's key words (360, gland, pigtail ...) - a "
          "must-fix: the same point twice",
          len(rp) == 1 and rp[0]["level"] == cs.FAIL and "s15" in rp[0]["detail"] and "%" in rp[0]["detail"], rp)
    other = dict(SCMA_S16, sub_ilo="2.3.M")
    check("... never across two Sub-ILOs",
          not [f for f in th([SCMA_S15, other]) if f["rule"] == "t_merge_neighbours"], th([SCMA_S15, other]))
    fair = dict(SCMA_S16, choices="End the screen 360 degrees in EMC glands at both ends\nEarth the screen halfway as well, "
                                  "at the junction box\nReplace the 4-20 mA transmitter with a shielded one")
    check("... and the long key is gone once the wrong choices are as full",
          not [f for f in th([fair]) if f["rule"] == "t_long_key"], th([fair]))
    ga = [f for f in th([SCMA_S02]) if f["rule"] == "t_giveaway"]
    check("M02 s02: \"cover it with a plastic sheet\" is a joke distractor - a must-fix, the option named",
          len(ga) == 1 and ga[0]["level"] == cs.FAIL and "plastic sheet" in ga[0]["detail"], ga)
    short_ = dict(SCMA_S02, choices="No\nNo-go - ask for marine test evidence: tilt, heat, flame and enclosure\nYes", right="B")
    check("... and so is a one-word wrong option beside a full right one",
          len([f for f in th([short_]) if f["rule"] == "t_giveaway"]) == 2, th([short_]))
    q = {"id": "q09", "kind": "self-check", "set": "SC1", "sub_ilo": "2.1.M", "question": "What do you do?",
         "options": ["Isolate, find the cause, then fit a 16 A link", "Fit a 16 A link at once, live, to save time",
                     "Fit a 25 A link so the pump runs"], "correct": "A"}
    qa = [f for f in cs.choice_check(mod([q])) if f["rule"] == "t_giveaway"]
    check("a tablet question's plainly unsafe option (\"to save time\") is found too (M11 s29)",
          len(qa) == 1 and "to save time" in qa[0]["detail"], qa)

    nine = [dict(SCMA_S16, id="x%02d" % i, sub_ilo="2.%d.M" % i) for i in range(9)]
    pics = [dict(SCMA_S15, id="p%02d" % i, sub_ilo="2.%d.M" % (i + 20)) for i in range(11)]
    m02 = mod([s for pair in zip(pics, nine) for s in pair] + pics[9:])
    share = [f for f in cs.mix_findings(m02) if f["rule"] == "t_text_only_share"]
    check("M02: 9 of 20 teaching slides with no picture (45 %, at most 20 %) - a must-fix",
          len(share) == 1 and share[0]["level"] == cs.FAIL and "45 %" in share[0]["detail"], share)
    check("... which check and approve hold too (the slides check, gate 9)",
          "t_text_only_share" in [f["rule"] for f in cs.blocking(cs.all_findings(m02))], [f["rule"] for f in cs.blocking(cs.all_findings(m02))])

    bare = {"id": "s30", "kind": "slide", "sub_ilo": "2.4.M", "title": "Earthing", "text": "Earth the screen at both ends",
            "visual_kind": "none", "visual": "", "picture": {"kind": "none"}, "notes": "Say: both ends.", "minutes": 3}
    em = [f for f in cs.empty_findings(mod([bare])) if f["rule"] == "t_empty"]
    check("a words-only slide whose one line leaves it half empty even at the largest type is a must-fix (t_empty), "
          "no longer skipped for having no picture", len(em) == 1 and em[0]["level"] == cs.FAIL and "1920 x 1080" in em[0]["detail"], em)
    why = {"screens": {"s30": {"text_only_why": "A one-line rule the instructor writes on the board while the room watches."}}}
    check("... not when the build sheet says why it stays words only (text_only_why, for the reviewer)",
          not cs.empty_findings(mod([bare]), why), cs.empty_findings(mod([bare]), why))
    check("... nor when the build sheet gives it a picture",
          not cs.empty_findings(mod([bare]), {"screens": {"s30": {"figure": "assets/img/m02_s30.jpg"}}}))
    check("... and a slide kept words only still counts in the module's words-only share (the cap holds)",
          cs.text_only(bare, why["screens"]["s30"]))
    wall = dict(bare, text="\n".join(["Screen ended 360 degrees in an EMC gland at the drive and at the motor end, "
                                      "never a pigtail, never an earth point between, every run checked"] * 9))
    ov = [f for f in cs.theory_findings(mod([wall]))[0] if f["rule"] == "t_overfull"]
    check("a words-only slide that does not fit the tablet is found too (overfull no longer skips no-picture slides)",
          len(ov) == 1 and ov[0]["level"] == cs.FAIL, ov)

    # a picture beside the words: the photo half fills nothing of the words half (SCMA M01 s24, "still empty")
    s24 = {"id": "s24", "kind": "slide", "sub_ilo": "1.1.O", "layout": "photo-full", "side": "left", "tone": "dark",
           "title": "At the busbars an arc can burn before you touch",
           "text": "An arc is current through air; the fault current, its duration and your distance set the harm.",
           "points": "Fault current, time, distance\nPPE is the last line", "visual_kind": "photo",
           "picture": {"kind": "photo", "aspect": "16:9", "shows": "a ship's main switchboard front"},
           "notes": "Say: the arc needs no touch.", "minutes": 3}
    side = {"figure": "assets/img/m01_s24_busbars.jpg", "layout": "steps", "visual_kind": "photo", "share": "half"}
    col = [f for f in cs.empty_findings(mod([s24]), {"screens": {"s24": side}}) if f["rule"] == "t_empty"]
    check("SCMA M01 s24 drawn as steps beside its photo (a title and two 4-word points): its words column is mostly empty "
          "- a must-fix (t_empty), how empty and the fix said", len(col) == 1 and col[0]["level"] == cs.FAIL
          and "words column" in col[0]["detail"] and "1920 x 1080" in col[0]["detail"]
          and "label | meaning" in col[0]["detail"], col)
    why = {"screens": {"s24": dict(side, text_only_why="The photo says it.")}}
    check("... and no written reason keeps it so: a side slide always has words, the fix is more of them",
          [f["rule"] for f in cs.empty_findings(mod([s24]), why)] == ["t_empty"], cs.empty_findings(mod([s24]), why))
    tbl = dict(s24, points="Fault current | what the source can feed into the arc\nTime | how long before the protection "
               "clears it\nDistance | how far you stand from it\nFirst | work dead, operate and rack out remotely\n"
               "Last | PPE, never the first line")
    check("... not once it says more: the same slide as a table of label | meaning rows",
          not cs.empty_findings(mod([tbl]), {"screens": {"s24": dict(side, layout="table")}}))
    check("... nor drawn as a full photograph with its caption (photo-full: no words column)",
          not cs.empty_findings(mod([s24]), {"screens": {"s24": {"figure": "assets/img/m01_s24_busbars.jpg"}}}))
    worked = dict(s24, id="s06", points=None, layout="steps", title="Worked example: isolating the cooling-water pump feeder",
                  text="1 Feeder found on the drawing\n2 Open, lock, tag | gap secured\n3 Detector on the proving unit | it "
                       "works\n4 Detector proved again | reading trusted",
                  ask="Dead at the board; the motor is a compartment away. What is missing?",
                  reveal="Missing - prove dead at the motor, the point of work.")
    check("... nor a full side slide (M01 s06, a worked example beside its photo: 78 % of its column measured)",
          not cs.empty_findings(mod([worked]), {"screens": {"s06": {"figure": "assets/img/m01_s06.jpg"}}}))
    check("flat_word: an activity whose picture shows a table as furniture is not a flat idea; a slide of a table still is",
          cs.flat_word({"kind": "activity", "visual": "The unit with a maker's instruction on the table.", "title": "Walk"}) == ""
          and cs.flat_word({"kind": "slide", "visual": "A table of rates.", "title": "Rates"}) == "table")


if __name__ == "__main__":
    sys.exit(main())
