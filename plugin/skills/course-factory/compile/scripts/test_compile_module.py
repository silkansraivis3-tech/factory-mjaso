# -*- coding: utf-8 -*-
"""test_compile_module - the deck is built from the approved script, the same way for every module.

    python test_compile_module.py

Pinned:
  * the built deck says exactly the approved words - check_script_match.py --part instructor passes on it;
  * every layout comes from the factory's own vocabulary: split -> two-col, visual_full + photo -> .slide.photo,
    visual_wide -> stage or two-col wide-right, a task slide -> activity with data-task-href to the set's page;
  * the frame (landing, chrome) is the factory's gb_shell.html, the style files and engine the factory's own;
  * a photograph's credit line comes from _photo_meta.json; an .svg / .html figure is placed in the slide as it is;
  * the same script and build sheet always give the same bytes;
  * an unapproved script builds nothing (only a --draft preview, which exits 1);
  * a deck changed by hand, or built by hand before the compiler, is never overwritten without --force;
  * a missing picture file is reported, never invented;
  * no link inside a slide (L35: the deck never navigates away);
  * L61 (2.52.0): every slide is one of the owner's layout templates (twenty of them), chosen from the slide or asked for by name;
    the owner's rules - 55 / 45, dense text has a picture, never three teaching slides in a row without one, long words
    in parts - are problems with the slide's id;
  * L62 (2.53.0): two slides in a row never look the same (shape and ground); a drawing made for a white page keeps
    the light ground; a photograph smaller than 1600 px is enlarged once, its original kept.
"""
from __future__ import annotations

import html
import io
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(os.path.dirname(HERE))
SKILLS = os.path.dirname(SKILL)
sys.path.insert(0, os.path.join(SKILL, "scripts"))
import content_script as cs  # noqa: E402
import gate_fixture  # noqa: E402

COMPILE = os.path.join(HERE, "compile_module.py")
MATCH = os.path.join(SKILL, "scripts", "check_script_match.py")
DESIGN = os.path.join(SKILLS, "course-module-ui", "scripts", "design_system.py")
PASS, FAIL = [], []

SCREENS = [
    {"id": "s01", "kind": "slide", "title": "Module 1 · Gas as fuel", "layout": "visual_full", "visual_kind": "photo",
     "text": "Some ships burn gas as fuel.\nIn this module:\n• the fuels\n• the spaces\nAfter 40 minutes you can name each space.",
     "visual": "A gas-fuelled ship bunkering - a real photograph.", "notes": "- Ask who has sailed on one.", "minutes": 3},
    {"id": "s02", "kind": "slide", "title": "The Code", "layout": "split", "visual_kind": "comparison",
     "text": "The Code sets the rules for gas-fuelled ships.\nMandatory since 2017.\nFlashpoint below 60 °C.",
     "visual": "Thermometer scale.", "notes": "- Stress the 60 °C line.", "minutes": 4},
    {"id": "s03", "kind": "slide", "title": "Five new spaces", "layout": "visual_wide", "visual_kind": "interactive_diagram",
     "text": "Fuel tank.\nTank connection space.\nFuel preparation room.", "visual": "General arrangement.", "notes": "- Tap each space.", "minutes": 5},
    {"id": "s04", "kind": "slide", "title": "Two barriers", "layout": "visual_wide", "visual_kind": "model_3d",
     "text": "Two ways to protect the engine room:\nGas safe machinery space - a single failure cannot release gas into the space, "
             "because the gas pipe runs inside an outer pipe or duct where a leak is held, ventilated and detected.\n"
             "ESD-protected machinery space - a single failure may release gas; if gas is detected, ignition sources are shut down.",
     "visual": "3D hull section.", "notes": "- ESD in module 14.", "minutes": 4},
    {"id": "t01", "kind": "task-slide", "opens": "SC1", "title": "Self-check 1 - the new spaces",
     "text": "Self-check on your tablet now.\nYour score is for you only.", "notes": "- Press OPEN TASK.", "minutes": 4},
    {"id": "q01", "kind": "self-check", "set": "SC1", "question": "Where is the fuel prepared?", "options": ["Fuel preparation room", "Bridge"],
     "correct": "A", "feedback": "Pumps and vaporizers are there.", "mechanic": "single_choice"},
    {"id": "t02", "kind": "task-slide", "opens": "MC", "title": "Module check - Module 1",
     "text": "Module check on your tablet now.", "notes": "- Press OPEN TASK.", "minutes": 5},
    {"id": "m01", "kind": "module-check", "set": "MC", "question": "Which space surrounds the tank valves?", "options": ["Tank connection space", "Galley"],
     "correct": "A", "feedback": "It holds every tank connection.", "mechanic": "single_choice"},
]
SVG = '<?xml version="1.0"?>\n<svg viewBox="0 0 100 50" role="img" aria-label="Scale"><rect width="100" height="50" fill="#E7EBF0"/><text x="5" y="20">60 °C</text></svg>\n'
FRAGMENT = '<div class="fig-ga" data-stage><svg viewBox="0 0 10 10"><circle r="4" cx="5" cy="5"/></svg></div>'
PHOTO_META = {"ship.jpg": {"source": "Wikimedia Commons", "author": "Jane Doe (Wikimedia Commons user), own work",
                           "licence": "CC BY-SA 4.0", "attribution_required": True, "description": "A ship taking gas.",
                           # 2.148.0: what it shows, in the fixture slides' own words (a photograph off its slide's topic
                           # is a build problem)
                           "shows": "ship, LNG, gas, fuel, tank, truck, valve, pump, engine, deck, bunkering"}}


def check(name, ok, detail=""):
    (PASS if ok else FAIL).append(name)
    print(("  ok    " if ok else "  FAIL  ") + name + (("  -> " + str(detail)[:600]) if detail and not ok else ""))


def run(*args):
    """the fixtures' drawings are bare shapes, not L54-clean drawings: the drawing check runs only where a test asks
    for it (--drawing-check), so every other test sees the build alone"""
    args = list(args)
    if args and args[0] == COMPILE:
        args = [x for x in args if x != "--drawing-check"] if "--drawing-check" in args else args + ["--no-drawing-check"]
    p = subprocess.run([sys.executable] + args, capture_output=True, text=True, encoding="utf-8", errors="replace")
    return p.returncode, p.stdout + p.stderr


def script(approved=True, screens=SCREENS):
    # 2.47.0 - the module plan states allocated against built minutes and a mismatch is a build problem (exit 1): a fixture
    # allocates what its screens add up to (SCREENS: 25), as an approved script does
    built = sum(x.get("minutes") or 0 for x in screens if x["kind"] in cs.INSTRUCTOR)
    s = {"module": 1, "title": "IGF ships", "course_language": "English", "operator_language": "en",
         "minutes_allocated": built or 25, "status": "draft", "screens": json.loads(json.dumps(screens))}
    if approved:
        s.update(status="approved", approved_hash=cs.content_hash(s), approved_by="Test")
    return s


def new_course(tmp, sc, build=True):
    c = os.path.join(tmp, "course")
    sdir = os.path.join(c, "working_claude", "script")
    os.makedirs(sdir)
    cs.save(os.path.join(sdir, "M01.json"), sc)
    md = os.path.join(c, "modules", "module01")
    os.makedirs(md)
    code, out = run(DESIGN, "install", md)
    assert code == 0, out
    os.makedirs(os.path.join(md, "assets", "img"))
    os.makedirs(os.path.join(md, "assets", "fig"))
    io.open(os.path.join(md, "assets", "img", "ship.jpg"), "wb").write(b"\xff\xd8\xff\xd9")
    cs.save(os.path.join(md, "assets", "img", "_photo_meta.json"), PHOTO_META)
    io.open(os.path.join(md, "assets", "fig", "scale.svg"), "w", encoding="utf-8").write(SVG)
    figs = os.path.join(c, "working_claude", "figures", "M01")         # drawing source - never shipped
    os.makedirs(figs)
    io.open(os.path.join(figs, "ga.html"), "w", encoding="utf-8").write(FRAGMENT)
    io.open(os.path.join(figs, "hull.svg"), "w", encoding="utf-8").write(SVG.replace("Scale", "Hull"))
    if build:
        cs.save(os.path.join(sdir, "M01.build.json"), {
            "module": 1, "landing_rule": "Basic training · IGF Code",
            "screens": {"s01": {"figure": "assets/img/ship.jpg"}, "s02": {"figure": "assets/fig/scale.svg"},
                        "s03": {"figure": "ga.html"},
                        # 2.116.0: the L57 photo row under a drawing is no longer unasked - the sheet asks for it ("photo_row")
                        "s04": {"figure": "hull.svg", "dark": True, "photo_row": True,
                                "declined_3d": "the fixture's hull section stays a flat drawing"}}})
    pass_pictures(c)
    return c, md


def pass_pictures(course, mid="M01"):
    """a passing subject verdict (picture_check.py) for every picture file in the course's modules that has none yet - the
    fixtures are not about the check; the tests of the check itself write their own"""
    import glob
    import picture_check as pc
    data = pc.load(course, mid)
    sheet = os.path.join(course, "working_claude", "script", mid + ".build.json")
    every = sorted(json.load(io.open(sheet, encoding="utf-8")).get("screens", {})) if os.path.isfile(sheet) else []
    for p in glob.glob(os.path.join(course, "modules", "module*", "assets", "img", "**", "*.*"), recursive=True):
        rel = ("assets/img/" + p.replace("\\", "/").split("assets/img/", 1)[1]).replace("/_unused/", "/")
        if os.path.basename(p).startswith("_") or p.endswith(".json") or pc.key(rel) in data:
            continue
        data[pc.key(rel)] = {"sha256": pc.sha(p), "slots": every, "sees": PHOTO_META["ship.jpg"]["shows"], "subject_match": "yes", "subject_kind": "component",
                             "ship_context": "aboard", "wrong_subject": [], "picked_by": "fixture picker", "checked_by": "fixture checker"}
    pc.save(course, mid, data)


def final_script(variants=("FA", "FB")):
    """a final assessment's script: a slide, one task slide per variant, two graded questions per variant"""
    screens = [{"id": "s01", "kind": "slide", "title": "The final assessment", "layout": "split", "visual_kind": "comparison",
                "text": "Two variants, 60 minutes.\nYou need 70 %.", "visual": "A table.", "notes": "- Hand out one variant.", "minutes": 5}]
    for i, v in enumerate(variants, 1):
        screens.append({"id": "t%02d" % i, "kind": "task-slide", "opens": v, "title": "Final assessment %s - the whole course" % v[1],
                        "text": "Final assessment on your tablet.", "notes": "- Press OPEN TASK.", "minutes": 10})
    for v in variants:
        for k in (1, 2):
            screens.append({"id": "%s%02d" % (v.lower(), k), "kind": "final", "set": v, "question": "Which space surrounds the tank valves? (%s%d)" % (v, k),
                            "options": ["Tank connection space", "Galley"], "correct": "A", "feedback": "It holds every tank connection.",
                            "mechanic": "single_choice"})
    s = script(approved=False, screens=screens)
    s.update(module="final", title="Final assessment")
    s.update(status="approved", approved_hash=cs.content_hash(s), approved_by="Test")
    return s


def final_course(tmp, name, sc, architecture=True):
    c = os.path.join(tmp, name, "course")
    os.makedirs(os.path.join(c, "working_claude", "script"))
    cs.save(os.path.join(c, "working_claude", "script", "FINAL.json"), sc)
    if architecture:
        cs.save(os.path.join(c, "working_claude", "architecture.json"), {
            "course": {"title": "IGF", "course_language": "English"},
            "modules": [{"module": 1, "title": "One"}, {"module": 2, "title": "Two"}], "final_assessment": {"topic": "3"}})
    return c


def deck(md):
    return io.open(os.path.join(md, "presentation", "index.html"), encoding="utf-8").read()


def section(page, sid):
    m = re.search(r'<section [^>]*id="%s".*?</section>' % sid, page, re.S)
    return m.group(0) if m else ""


GA = ('<svg viewBox="0 0 400 200" role="img"><path id="hull" d="M10 60 H390 V190 H10 Z" fill="#fff" stroke="#000"/>'
      '<g fill="#eee" stroke="#000"><rect x="20" y="70" width="110" height="110"/><rect x="40" y="90" width="60" height="50"/>'
      '<rect x="290" y="70" width="40" height="110"/><rect x="340" y="70" width="40" height="110"/>'
      '<rect x="295" y="20" width="80" height="38"/><rect x="40" y="10" width="70" height="48"/>'
      '<rect x="150" y="150" width="130" height="30"/><rect x="200" y="70" width="80" height="22"/></g>'
      '<g id="sp-tank" data-name="Fuel tank"><rect class="hit" x="200" y="100" width="80" height="50"/></g>'
      '<g id="sp-tcs" data-name="Tank connection space"><rect class="hit" x="150" y="100" width="40" height="40"/></g>'
      '<g id="sp-vent" data-name="Vent mast"><rect class="hit" x="230" y="5" width="10" height="55"/></g>'
      '<g id="labels"><text x="200" y="195">Fuel tank</text></g></svg>')
TASKS = [
    {"id": "t01", "kind": "task-slide", "opens": "SC1", "title": "Self-check 1 - the spaces", "text": "Self-check on your tablet now.", "minutes": 4},
    {"id": "q01", "kind": "self-check", "set": "SC1", "mechanic": "hotspot", "question": "Tap the tank connection space.",
     "visual": "the GA", "answer": "Tank connection space*\nFuel tank\nFunnel", "feedback": "It holds the tank valves."},
    {"id": "q02", "kind": "self-check", "set": "SC1", "mechanic": "match", "question": "Match each space to what it holds.",
     "answer": "Fuel preparation room = pumps and vaporizers\nTank connection space = the tank valves\nVent mast = the vapour outlet",
     "feedback": "Each space has one job."},
    {"id": "q03", "kind": "self-check", "set": "SC1", "mechanic": "multi_select", "question": "Which are fuels under the IGF Code?",
     "options": ["LNG", "Coal", "CNG"], "correct": "A, C", "feedback": "Natural gas."},
    {"id": "q04", "kind": "self-check", "set": "SC1", "mechanic": "order", "question": "Put the bunkering steps in order.",
     "answer": "Safety meeting\nConnect the hose\nTransfer\nDisconnect", "feedback": "Meeting first."},
    {"id": "t02", "kind": "task-slide", "opens": "SC2", "title": "Self-check 2 - gaps", "text": "Self-check on your tablet now.", "minutes": 3},
    {"id": "q05", "kind": "self-check", "set": "SC2", "mechanic": "cloze", "question": "Complete the sentence.",
     "answer": "LNG is stored at [-162* | 0 | 20] °C.", "feedback": "Very cold."},
    {"id": "t03", "kind": "task-slide", "opens": "MC", "title": "Module check - Module 1",
     "text": "Module check on your tablet now.\nThree questions on the whole module.\nYou see PASSED or NOT PASSED.", "minutes": 5},
    {"id": "m01", "kind": "module-check", "set": "MC", "mechanic": "label_diagram", "question": "Drag each label to its place.",
     "visual": "the GA", "answer": "Fuel tank\nTank connection space\nVent mast", "feedback": "These are the new spaces."},
    {"id": "m02", "kind": "module-check", "set": "MC", "mechanic": "categorise", "question": "Sort the fuels.",
     "answer": "Detailed rules: LNG; CNG\nAlternative design: methanol; ammonia", "feedback": "Natural gas has detailed rules."},
    {"id": "m03", "kind": "module-check", "set": "MC", "mechanic": "single_choice", "question": "Is venting acceptable?",
     "options": ["Yes", "No, only in an emergency"], "correct": "B", "feedback": "Only in an emergency."},
]


def keys_of(page):
    """[(words, data-key)] of every answer element"""
    return [(html_unescape(t), k) for k, t in re.findall(r'data-key="([0-9a-f]{8})">(?:<span class="vh">)?([^<]+)<', page)]


def html_unescape(s):
    import html
    return html.unescape(s).strip()


SHAPED_SCREENS = [
    {"id": "s30", "kind": "slide", "title": "True or false?", "visual_kind": "photo", "visual": "The ship at sea.",
     "claim": "If you cannot see the cloud, there is no gas.", "claim_is": "false",
     "text": "The white cloud is water in the air.\nThe gas spreads past it, invisible.", "notes": "- Hands up first.", "minutes": 2},
    {"id": "s31", "kind": "slide", "title": "Numbers to remember", "visual_kind": "none",
     "text": "-162 °C | LNG is stored as a liquid\n5-15 % | methane burns in air\n20 % LEL | the gas alarm", "notes": "- Let the room say it.", "minutes": 2},
    {"id": "s32", "kind": "slide", "title": "What would you do?", "visual_kind": "none", "active": "scenario",
     "text": "Bunkering is under way. The detector alarms.", "ask": "What do you do first?",
     "choices": "Go in and find the leak.\nStop the bunkering and tell the bridge.\nWait for the valve to close.",
     "why": "No - not without a permit and a second person.\nYes - stop, report, keep everyone out.\nNo - the alarm is your warning.",
     "right": "B", "notes": "- Pairs agree on one letter.", "minutes": 2},
    {"id": "s33", "kind": "slide", "title": "From % in air to % LEL", "visual_kind": "none", "active": "worked-example",
     "text": "Methane burns from 5 % in air. | That is 100 % LEL.\nThe detector reads 1 % in air. | 1 ÷ 5 = 0.2",
     "ask": "Your turn: it reads 2 %.", "reveal": "2 ÷ 5 = 0.4 - 40 % LEL: the gas valve closes.", "notes": "- 30 seconds for the room.", "minutes": 3},
    {"id": "s34", "kind": "slide", "title": "The tank connection space", "visual_kind": "photo", "visual": "A ship taking gas.",
     "text": "The tank connection space surrounds every pipe, valve and instrument that joins the fuel tank, and it is gas-tight to the "
             "ship around it.\nIts ventilation runs all the time and changes the air at least 30 times an hour.",
     "points": "Gas-tight round the tank's pipes\nVentilated all the time", "notes": "- Point at the space.", "minutes": 3},
    {"id": "s35", "kind": "slide", "title": "Name the parts", "visual_kind": "photo", "visual": "The ship at sea.",
     "ask": "Name each number.", "text": "Vent mast\nEngine room", "notes": "- Pairs write the names first.", "minutes": 2},
    {"id": "s36", "kind": "slide", "title": "Spot the difference", "visual_kind": "photo", "visual": "A ship taking gas.",
     "text": "Gas safe | ESD-protected\nThe gas pipe | inside an outer pipe | a single wall\nA leak | is held in the outer pipe | reaches the room",
     "notes": "- Drag the line.", "minutes": 2},
    {"id": "s44", "kind": "slide", "title": "True or false, then why?", "visual_kind": "none",
     "claim": "A closed valve is always gas-tight.", "claim_is": "false", "text": "A valve can leak past its seat.",
     "ask": "In pairs: how would you prove it?", "reveal": "Pressure-test it.\nWatch the gauge for a drop.",
     "notes": "- Pairs first.", "minutes": 2},
    {"id": "s41", "kind": "slide", "title": "Before the entry", "visual_kind": "photo", "visual": "A gas detector.",
     "active": "scenario", "text": "Tank 2 is gas-freed. Two crew will enter it.", "ask": "Which instrument first?",
     "choices": "The oxygen analyser.\nThe personal monitor.", "why": "Yes - oxygen first.\nNo - it is for the people inside.",
     "right": "A", "notes": "- Pairs agree first.", "minutes": 2},
    {"id": "s40", "kind": "slide", "title": "Put the bunkering in order", "visual_kind": "none", "active": "predict-then-reveal",
     "text": "The ship takes LNG from a truck tomorrow morning.", "ask": "Put the four steps in order.",
     "reveal": "1 Safety meeting\n2 Connect the hose\n3 Transfer\n4 Disconnect", "notes": "- Pairs agree first.", "minutes": 2},
    {"id": "t01", "kind": "task-slide", "opens": "SC1", "title": "Self-check 1 - the new spaces", "before": "The two barriers\nThe gas alarm",
     "text": "Self-check on your tablet now.", "notes": "- Press OPEN TASK.", "minutes": 4},
    {"id": "q01", "kind": "self-check", "set": "SC1", "question": "Where is the fuel prepared?", "options": ["Fuel preparation room", "Bridge"],
     "correct": "A", "feedback": "Pumps and vaporizers are there.", "mechanic": "single_choice"},
    {"id": "s37", "kind": "slide", "title": "Quick fire", "visual_kind": "none", "drill": "quick-fire", "seconds": 6,
     "text": "LNG is stored at | -162 °C\nThe gas alarm sounds at | 20 % LEL", "notes": "- Keep the pace high.", "minutes": 1},
    {"id": "s38", "kind": "slide", "title": "Gas alarm - 30 seconds", "visual_kind": "none", "drill": "say-it",
     "text": "The detector alarms. You are at the bunkering station.", "ask": "Say your first three actions - out loud, now.",
     "reveal": "Stop the transfer\nTell the bridge\nKeep everyone out", "notes": "- Next starts the clock.", "minutes": 1},
    {"id": "s39", "kind": "slide", "recap": True, "title": "What to take away", "visual_kind": "none",
     "text": "Kept liquid - cold, under pressure, or both.\nTwo barriers - between the gas and people.",
     "asks": "How is the gas kept liquid?\nWhat stands between the gas and people?", "notes": "- Ask the room first.", "minutes": 2},
    {"id": "t02", "kind": "task-slide", "opens": "MC", "title": "Module check - Module 1",
     "text": "Module check on your tablet now.", "notes": "- Press OPEN TASK.", "minutes": 5},
    {"id": "m01", "kind": "module-check", "set": "MC", "question": "Which space surrounds the tank valves?", "options": ["Tank connection space", "Galley"],
     "correct": "A", "feedback": "It holds every tank connection.", "mechanic": "single_choice"}]


REVEAL_SCREENS = [
    {"id": "s40", "kind": "slide", "title": "Why no secondary barrier?", "visual_kind": "none", "active": "explain-then-reveal",
     "text": "A type C tank is a pressure vessel.\nIt is built to the pressure vessel rules.", "ask": "In pairs: why does it need no secondary barrier?",
     "reveal": "It is designed so that a crack does not grow into a leak.", "notes": "- Two minutes in pairs.", "minutes": 3},
    {"id": "s41", "kind": "slide", "title": "The fuel tank", "visual_kind": "none",
     "text": "The fuel tank holds LNG at -162 °C.\nIts valves sit in the tank connection space.", "notes": "- Point at the valves.", "minutes": 2},
    {"id": "s42", "kind": "slide", "title": "Into the tropics", "visual_kind": "none", "active": "predict-then-reveal",
     "text": "The tank is cooled to -162 °C.\nThe ship sails into the tropics.", "ask": "Write it: what happens to the tank pressure?",
     "reveal": "It rises: the heat boils off more gas.\nThe plant keeps it down.", "notes": "- Every trainee writes first.", "minutes": 3},
    {"id": "s43", "kind": "slide", "title": "Tank pressure is rising - may we vent?", "visual_kind": "photo", "visual": "A ship taking gas.",
     "active": "predict-then-reveal",
     "text": "A loaded ship at anchor. The tank pressure is rising towards the alarm.\nThe vent mast could release the vapour to the air "
             "in seconds.\nVenting the cargo to keep the tank pressure is not acceptable except in an emergency.",
     "points": "The pressure is rising\nThe vent mast is there", "ask": "Vote: may the ship vent the vapour to the air?",
     "reveal": "No - the reliquefaction plant keeps the pressure down.", "notes": "- Every trainee votes first.", "minutes": 3},
] + [x for x in SCREENS if x["id"] in ("t01", "q01", "t02", "m01")]
REVEAL_SCREENS.insert(1, {"id": "s44", "kind": "slide", "title": "Boil-off", "visual_kind": "none",
                          "text": "Heat leaks into the tank through its insulation all the time, so some of the cargo always boils "
                                  "off.\nThe boil-off gas is burnt in the engines or reliquefied and returned to the tank.",
                          "points": "Heat always leaks in\nBoil-off is burnt or reliquefied",
                          "notes": "Say: the heat comes through the insulation.\nAsk: where does the gas go?", "minutes": 2})


# IGF M01 s01 and M02 s16, as approved: the words that spilled in every 2026-10-20 benchmark build
M01_S01 = ("Some ships burn gases or low-flashpoint liquids as fuel: LNG, methanol, ammonia, hydrogen.\nThese ships follow the IGF "
           "Code.\nIn this module:\n• the rules and the ships they cover\n• what is new on board\n• how the ship runs and "
           "takes on fuel\nAfter 40 minutes you can point out what is new on a general arrangement plan, and say how the ship runs "
           "and takes on fuel.")
M02_S16 = ("Fuels - LNG, CNG, LPG, methanol, ethanol, ammonia and hydrogen are kept cold, under pressure or as normal liquids.\n"
           "The LNG path - tank, tank connection space, vaporizer, gas valve unit, double-walled pipe, engine.\n"
           "Tanks - independent A, B and C, membrane and integral; the secondary barrier needed depends on the type.\n"
           "Zones - 0, 1 and 2 show where gas may be, and decide which equipment and work are allowed.\n"
           "Fire plan - the fuel preparation room is category A; A-60 boundaries shield spaces facing the fuel.\n"
           "Watching - level, pressure, temperature and gas are read locally and remotely; at 40 % LEL on two detectors the "
           "safety system acts.")


def task_link_part(tmp):
    """a task page no slide opens fails the compile; an activity with its own figure keeps its simulator link"""
    print("\n-- every task page is opened by a slide")
    import compile_module as cm
    bl = cm._BuiltLines()
    bl.feed('<ol><li data-script-field="text" data-i="1">Set the gap</li><li data-script-field="text" data-i="2">Read it</li></ol>'
            '<p class="fails"><span data-script-field="criteria" data-i="0">Supply within limits</span></p>')
    check("a task slide's 'Fails if missed' names are not lines a figure step must light (College M03 a01: 'line 0 lit by no step')",
          sorted(bl.lines) == [1, 2], bl.lines)
    cue = cm.cue_with_text({"notes": "Ask first.", "choices": "Stands\nWithdraw\nPatch", "right": "B",
                             "why": "Faults stay.\nCancel, never patch.\nOne fault answered."})
    check("a case's reasons for the wrong choices go to the instructor's notes, lettered; the right one stays on the slide",
          "Why not: A: Faults stay. / C: One fault answered." in cue and "Cancel, never patch" not in cue, cue)
    two = {"screens": [{"id": "s01"}, {"id": "s02"}, {"id": "s03"}]}
    check("the start page takes the first slide's photograph, or the build sheet's landing_photo, never a drawing",
          cm.landing_photo(two, {"screens": {"s01": {"figure": "figures/a.html"}, "s02": {"figure": "assets\\img\\b.jpg"}}}) == "assets/img/b.jpg"
          and cm.landing_photo(two, {"landing_photo": "assets/img/c.png", "screens": {"s02": {"figure": "assets/img/b.jpg"}}}) == "assets/img/c.png"
          and cm.landing_photo(two, {"screens": {"s01": {"figure": "figures/a.html"}}}) == "")
    check("the module's code on the start page and the kicker is its programme number (the title's), not the build folder's",
          cm.programme_code({"title": "M4. Sensors, transmitters"}, "M03") == "M04"
          and cm.programme_code({"title": "M11. Generation"}, "M09") == "M11"
          and cm.programme_code({"title": "Gas as fuel"}, "M03") == "M03" and cm.programme_code({"title": "M4 sensors"}, "M03") == "M03")
    sc = {"module": 1, "title": "T", "screens": [{"id": "a01", "kind": "activity", "title": "Simulator run", "simulator": {"simulator": "LNG"},
                                                 "text": "Run it.\nReport.", "minutes": 10}]}
    import task_pages as tp
    dq = tp.team_questions({"debrief": {"questions": ["Who argued?", "What settled it?"], "minutes": 3}})
    check("a team debrief written activity-style ({questions, minutes}) shows its questions, never the dict's keys",
          dq == ["Who argued?", "What settled it?"] and tp.team_questions({"debrief": ["A?", "B?"]}) == ["A?", "B?"], dq)
    turns = [bool(cm.CUE_TURN.search(x)) for x in ("Groups of three or four rotate between stations.", "Rotate the model to the stern.",
                                                    "Turn it to show the tank.", "Zoom in on the valve.", "The pump starts in rotation.")]
    check("a cue asks the picture to turn only when it names the picture - groups that rotate between stations do not",
          turns == [False, True, True, True, False], turns)
    drags = [bool(cm.CUE_DRAG.search(x)) for x in ("Drag the slider to 60 %.", "Have them drag each label onto the pump.",
                                                    "Dragging the handle opens the valve.", "If the brake drags, the drum heats.",
                                                    "Ask what drag force acts on the hull.", "A dragging brake wears the lining.")]
    check("a cue asks the picture to be dragged only for 'drag the ...' - a brake that drags does not (SCMA M02)",
          drags == [True, True, True, False, False, False], drags)
    h = cm.slide_html(sc, sc["screens"][0], 1, 1, {"figure": "assets/fig/x.svg"}, tmp, tmp, "f", [])
    check("an activity laid out with its figure still opens its simulator task page (data-task-href)",
          'data-task-href="../tasks/sim1_simulator_run.html"' in h, h[:300])
    deck_html = '<section data-task-href="../tasks/sim1_run.html"></section>'
    check("a task page that a slide opens is no problem",
          not cm.unopened_task_problems({"tasks/sim1_run.html", "instructor/g.html"}, deck_html))
    got = cm.unopened_task_problems({"tasks/sim1_run.html", "tasks/sc2_gaps.html"}, deck_html)
    check("a task page no slide opens is a compile problem naming the page",
          len(got) == 1 and "tasks/sc2_gaps.html" in got[0], got)


# ---- 2.43.0: real photographs and figure-kit drawings on a task page
PLANT_KIT = {"size": [400, 200], "label": "The fuel plant", "why": "mechanism",
             "why_text": "The trainee sees the tank fill and the pump start, step by step.", "parts": [
    {"id": "tk", "type": "tank", "x": 20, "y": 50, "w": 150, "h": 110, "label": "Fuel tank", "value": 0.2},
    {"id": "mv", "type": "valve", "x": 210, "y": 100, "size": 16, "label": "Master valve", "value": 1},
    {"id": "pp", "type": "pump", "x": 300, "y": 100, "r": 26, "label": "Pump", "value": 0},
    {"id": "cap", "type": "text", "x": 200, "y": 20, "text": "Fuel plant", "style": "h"}],
    "steps": [{"title": "1 · Fill the tank", "play": [["tk", 0.8, 400]]}, {"title": "2 · Pump runs", "set": {"pp": 1}}]}
FIGURE_TASKS = [
    {"id": "t01", "kind": "task-slide", "opens": "SC1", "title": "Self-check 1 - look at the plant", "text": "Self-check on your tablet now.", "minutes": 4},
    {"id": "q01", "kind": "self-check", "set": "SC1", "mechanic": "read_instrument", "question": "What does the gauge read?", "visual": "a gauge",
     "options": ["2.0 bar", "4.0 bar", "6.0 bar", "8.0 bar"], "correct": "B", "feedback": "The needle is on 4."},
    {"id": "q02", "kind": "self-check", "set": "SC1", "mechanic": "hotspot", "question": "Tap the relief valve.", "visual": "the pump room",
     "answer": "Relief valve*\nPump\nStrainer", "feedback": "It is the small red valve."},
    {"id": "q03", "kind": "self-check", "set": "SC1", "mechanic": "single_choice", "question": "What is this?", "visual": "the pump room",
     "options": ["A pump", "A boiler", "A tank", "A cooler"], "correct": "A", "feedback": "A pump."},
    {"id": "q04", "kind": "self-check", "set": "SC1", "mechanic": "hotspot", "question": "Tap the master valve.", "visual": "the plant",
     "answer": "Master valve*\nFuel tank\nPump", "feedback": "It is between the tank and the pump."},
    {"id": "q05", "kind": "self-check", "set": "SC1", "mechanic": "compare", "question": "Which pump room do you accept?", "options": ["Room A", "Room B"],
     "correct": "B", "answer": "Valves labelled: no | yes\nFloor clear: yes | yes", "feedback": "Room B is labelled."},
    {"id": "t02", "kind": "task-slide", "opens": "MC", "title": "Module check - Module 1", "text": "Module check on your tablet now.", "minutes": 5},
    {"id": "m01", "kind": "module-check", "set": "MC", "mechanic": "label_diagram", "question": "Drag each label to its place.", "visual": "the pump room",
     "answer": "Relief valve\nPump", "feedback": "These are the valve and the pump."},
    {"id": "m02", "kind": "module-check", "set": "MC", "mechanic": "label_diagram", "question": "Drag each label to its place.", "visual": "the plant",
     "answer": "Fuel tank\nMaster valve\nPump", "feedback": "Tank, valve, pump."},
]
FIGURE_BUILD = {"module": 1, "screens": {
    "t01": {"try_tablet": False},
    "q01": {"figure": "assets/img/gauge.png"},
    "q02": {"figure": "assets/img/pump.png", "areas": {"Relief valve": [62.5, 31, 12, 18], "Pump": [20, 40, 30, 35], "Strainer": [5, 5, 15, 20]}},
    "q03": {"figure": "assets/img/pump.png"},
    "q04": {"figure": "plant.kit.json", "unlabel": "all"},
    "q05": {"figures": {"Room A": "assets/img/pump.png", "Room B": "assets/img/gauge.png"}},
    "m01": {"figure": "assets/img/pump.png", "areas": {"Relief valve": [62.5, 31, 12, 18], "Pump": [20, 40, 30, 35]}},
    "m02": {"figure": "plant.kit.json", "unlabel": "all", "kit_step": "Pump runs"}}}


EVERY_WAY = [
    {"id": "t01", "kind": "task-slide", "opens": "SC1", "title": "Self-check 1 - every way", "text": "Self-check on your tablet now.", "minutes": 4},
    {"id": "q01", "kind": "self-check", "set": "SC1", "mechanic": "cloze", "question": "Complete the sentence.",
     "answer": "LNG is stored at [-162 °C* | 0 °C | 20 °C], so the tank is [insulated* | painted | heated].", "feedback": "Very cold."},
    {"id": "q02", "kind": "self-check", "set": "SC1", "mechanic": "choose_and_justify", "question": "The tank pressure rises. What do you do, and why?",
     "options": ["Vent to the mast", "Send the gas to the gas combustion unit", "Isolate a relief valve"], "correct": "B",
     "answer": "It burns the gas safely without venting*\nIt makes room for more liquid\nVenting is the normal way", "feedback": "Venting is for emergencies."},
    {"id": "q03", "kind": "self-check", "set": "SC1", "mechanic": "scenario", "question": "You are on watch. Choose at each step.",
     "answer": "Gas alarm at 20 % LEL => find the leak* | silence it and carry on\nGas at 40 % LEL at two detectors => the gas is shut off* | carry on | bypass the detectors",
     "feedback": "40 % LEL shuts the gas."},
    {"id": "q04", "kind": "self-check", "set": "SC1", "mechanic": "set_value", "question": "Set the tank temperature alarm.", "visual": "a dial",
     "answer": "-42 °C ± 2, range -60 to 20", "feedback": "-42 °C."},
    {"id": "q05", "kind": "self-check", "set": "SC1", "mechanic": "find_the_fault", "question": "Tank 2 pressure keeps rising. Check the parts, then name the fault.",
     "visual": "the reliquefaction plant",
     "answer": "! Tank 2 pressure rises about 0.05 bar an hour\n! The compressor is running\nCompressor: running at 1,450 rpm\n"
               "Condenser: sea-water outlet 32 °C, 10 °C above normal *\nPressure gauge: reads the same as the second gauge",
     "feedback": "A fouled condenser cannot take the heat away."},
    {"id": "q06", "kind": "self-check", "set": "SC1", "mechanic": "spot_the_error", "question": "Tap every wrong line of the permit.",
     "answer": "Space: cargo tank 2\nOxygen: 18.5 % * => below 20.9 % - nobody enters\nHydrocarbon: 0 % LFL\n"
               "Rescue team: not assigned * => a rescue team stands by before anyone enters\nSigned: Chief Officer",
     "feedback": "Oxygen 20.9 % and a rescue team."},
    {"id": "q07", "kind": "self-check", "set": "SC1", "mechanic": "build_the_plan", "question": "Build the plan for tank entry. Not every card belongs.",
     "answer": "Ventilate the tank *\nMeasure the atmosphere *\nIssue the entry permit *\nStart loading cargo\nOpen the manifold valve",
     "feedback": "Ventilate, measure, permit."},
    {"id": "q08", "kind": "self-check", "set": "SC1", "mechanic": "timeline", "question": "Rebuild the night, then tap where it should have stopped.",
     "answer": "The compressor tripped at 02:10\nTank pressure rose past the alarm set point *\nThe alarm was silenced and not reported\nThe relief valve lifted at 04:30",
     "feedback": "The alarm was the barrier."},
    {"id": "q09", "kind": "self-check", "set": "SC1", "mechanic": "compare", "question": "Which loading plan do you sign?",
     "options": ["Plan A", "Plan B"], "correct": "B", "answer": "Trim at the end: 1.2 m | 0.3 m\nHighest shear force: 92 % | 71 %",
     "feedback": "Plan B keeps the shear force inside the limit."},
    {"id": "q10", "kind": "self-check", "set": "SC1", "mechanic": "panel_operate", "question": "Line up the bunkering valves.", "visual": "the bunker panel",
     "answer": "Master gas valve = closed\nVent fan = running\nBunker valve = open\nPurge mode = Auto", "feedback": "Gas closed, fan running."},
]


def build_of(c, mutate):
    """change the course's build sheet with `mutate(sheet)` and save it"""
    bp = os.path.join(c, "working_claude", "script", "M01.build.json")
    sheet = cs.load(bp)
    mutate(sheet)
    cs.save(bp, sheet)
    return sheet


def png(w, h, rgb=(205, 214, 228)):
    """a real .png of w x h pixels, one colour - a photograph stand-in the compiler can read the size of"""
    import struct
    import zlib
    raw = b"".join(b"\x00" + bytes(rgb) * w for _ in range(h))

    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b"")


def figures_course(tmp, build=None, screens=FIGURE_TASKS):
    """a course whose tasks stand on real photographs (with their records) and a figure-kit drawing"""
    c, md = new_course(tmp, script(screens=screens), build=False)
    img = os.path.join(md, "assets", "img")
    for name, size in (("pump.png", (600, 400)), ("gauge.png", (1200, 1200)), ("gen.png", (600, 400))):
        io.open(os.path.join(img, name), "wb").write(png(*size))
    io.open(os.path.join(img, "nometa.png"), "wb").write(png(600, 400))
    cs.save(os.path.join(img, "_photo_meta.json"), dict(PHOTO_META, **{
        "pump.png": {"source": "Own photograph, Novikontas", "licence": "own work", "attribution_required": False,
                     "description": "The pump room: the relief valve is the small red one.", "shows": "pump room"},
        "gauge.png": {"source": "Wikimedia Commons", "author": "Jane Doe (Wikimedia Commons user), own work", "licence": "CC BY-SA 4.0",
                      "attribution_required": True, "description": "A pressure gauge reading 4 bar.", "title": "Pressure gauge"},
        "gen.png": {"source": "GENERATED", "generated": True, "description": "A made-up pump room."}}))
    figs = os.path.join(c, "working_claude", "figures", "M01")
    io.open(os.path.join(figs, "plant.kit.json"), "w", encoding="utf-8").write(json.dumps(PLANT_KIT))
    cs.save(os.path.join(c, "working_claude", "script", "M01.build.json"), build or FIGURE_BUILD)
    return c, md


def every_way_part(tmp):
    """the ten ways of answering added in 2.38.0 - built by the compiler, graded by the one shared engine"""
    print("\n-- every way of answering an approved script can hold")
    os.makedirs(os.path.join(tmp, "w"))
    sc = script(screens=EVERY_WAY)
    wrong = [x for q in sc["screens"] if q["kind"] in cs.TASKS for x in cs.read_answer(q)[0]]
    check("every task of the fixture is written as an approved script may write it", wrong == [], wrong)
    c, md = new_course(os.path.join(tmp, "w"), sc, build=False)
    cs.save(os.path.join(c, "working_claude", "script", "M01.build.json"), {"module": 1, "screens": {
        "t01": {"try_tablet": False}, "q05": {"figure": "assets/fig/scale.svg"}}})
    code, out = run(COMPILE, c, "--module", "1", "--only", "tasks")
    page = os.path.join(md, "tasks", "sc1_every_way.html")
    check("the set is compiled, nothing left as it is", code == 0 and os.path.isfile(page) and "left as it is" not in out, out)
    if not os.path.isfile(page):
        return
    code, out = run(MATCH, c, "--module", "1", "--part", "trainee")
    check("check_script_match --part trainee passes: every word and every right answer as approved", code == 0, out)
    p = io.open(page, encoding="utf-8").read()
    ks = dict(keys_of(p))
    check("no answer readable in the page", "data-correct" not in p and "data-answer" not in p)
    check("complete the sentence: the sentence's words stay, each gap has its choices, the right one keyed 1",
          '<span data-script-field="answer">LNG is stored at</span> <button type="button" class="gap" data-g="1"' in p
          and '</button><span data-script-field="answer">, so the tank is</span>' in p
          and ks.get("-162 °C") == cs.gb_key("q01", "-162 °C", 1) and ks.get("painted") == cs.gb_key("q01", "painted", 0)
          and p.count('class="cg opts" data-g=') == 2)
    check("choose the action, then the reason: the actions as options, the reasons keyed 1 / 0, one Check",
          'class="cj"' in p and ks.get("Send the gas to the gas combustion unit") == cs.gb_key("q02", "Send the gas to the gas combustion unit", 1)
          and ks.get("It burns the gas safely without venting") == cs.gb_key("q02", "It burns the gas safely without venting", 1))
    sec3 = re.search(r'<section class="scr[^"]*" data-script="q03".*?</section>', p, re.S).group(0)
    check("scenario: one part per step, each with its situation and its actions",
          sec3.count('<div class="part step">') == 2 and '<p class="sit" data-script-field="answer">Gas alarm at 20 % LEL</p>' in sec3
          and ks.get("the gas is shut off") == cs.gb_key("q03", "the gas is shut off", 1))
    dial = re.search(r'<div class="dial"[^>]*>', p).group(0)
    check("set the value: a dial from -60 to 20 in steps of 2, one key per accepted step (-44, -42, -40) and no value in the page",
          'data-lo="-60" data-hi="20" data-step="2" data-dec="0"' in dial
          and re.search(r'data-key="([0-9a-f ]+)"', dial).group(1).split() == [cs.gb_key("q04", "°C", v) for v in ("-44", "-42", "-40")]
          and "-42" not in dial, dial)
    check("find the fault: the symptoms, a card per part to turn over, the faulty part keyed 1; its picture from the build sheet",
          '<p data-script-field="answer">Tank 2 pressure rises about 0.05 bar an hour</p>' in p and p.count('class="ffc"') == 3
          and ks.get("Condenser") == cs.gb_key("q05", "Condenser", 1) and ks.get("Compressor") == cs.gb_key("q05", "Compressor", 0)
          and re.search(r'data-script="q05".*?<div class="ffhead">\s*<div class="instrument">', p, re.S) and 'src="../assets/gb_deck.js"' in p)
    check("spot the errors: the document in its order, each line keyed, each why shown after the Check",
          ks.get("Oxygen: 18.5 %") == cs.gb_key("q06", "Oxygen: 18.5 %", 1) and ks.get("Space: cargo tank 2") == cs.gb_key("q06", "Space: cargo tank 2", 0)
          and p.index("Space: cargo tank 2") < p.index("Oxygen: 18.5 %") < p.index("Signed: Chief Officer")
          and '<p class="ewhy" data-script-field="answer">below 20.9 % - nobody enters</p>' in p)
    plan = re.findall(r'data-key="([0-9a-f]{8})" data-place="([0-9a-f]{8})">([^<]+)<', p)
    pl = {t: (k, pk) for k, pk, t in plan}
    check("build the plan: a slot per card that belongs; a card says if it belongs (data-key) and where (data-place, 0 = out)",
          'data-script="q07" data-mech="build_the_plan" data-need="slots"' in p
          and pl.get("Measure the atmosphere") == (cs.gb_key("q07", "Measure the atmosphere", 1), cs.gb_key("q07", "Measure the atmosphere", 2))
          and pl.get("Start loading cargo") == (cs.gb_key("q07", "Start loading cargo", 0), cs.gb_key("q07", "Start loading cargo", 0)), pl)
    check("rebuild the incident: part 1 the order (data-place), part 2 the stop point (data-key 1)",
          pl.get("Tank pressure rose past the alarm set point") == (cs.gb_key("q08", "Tank pressure rose past the alarm set point", 1),
                                                                     cs.gb_key("q08", "Tank pressure rose past the alarm set point", 2))
          and '<div class="part" data-kind="stop">' in p)
    check("compare: the options as columns, chosen by name or by any figure of the column",
          re.search(r'<button type="button" class="opt" id="q09-B"[^>]* data-script-field="opt\.B" data-key="%s">Plan B</button>'
                    % cs.gb_key("q09", "Plan B", 1), p)
          and '<td data-for="q09-A" data-script-field="answer">92 %</td>' in p)
    gas = re.search(r'data-val="Master gas valve".*?</div></div>', p, re.S).group(0)
    check("operate the panel: each control with every position; the one it must end in keyed with the control's name",
          'data-key="%s">closed<' % cs.gb_key("q10", "closed", "Master gas valve") in gas
          and 'data-key="%s">open<' % cs.gb_key("q10", "open", "-") in gas
          and ks.get("stopped") == cs.gb_key("q10", "stopped", "-") and ">Manual</button>" in p, gas)
    check("operate the panel: a valve and a pump drawn by the figure kit, shipped with the module",
          '"type":"valve"' in p and '"type":"pump"' in p and 'src="../assets/kit.js"' in p and 'href="../assets/kit.css"' in p
          and p.index("kit.js") < p.index("gb_task.js"))
    tp = os.path.join(SKILLS, "course-task-ux", "scripts", "check_task_pages.py")
    code, out = run(tp, page, "--only", "deadmarkup")
    check("check_task_pages finds no dead markup on it", code == 0, out[-800:])
    # the checker's own rule for the panel: another position is the panel's word - any other extra word is not
    io.open(page, "w", encoding="utf-8").write(p.replace('data-state data-script-field="answer" data-key="%s">Manual' % ks["Manual"],
                                                         'data-script-field="answer" data-key="%s">Manual' % ks["Manual"]))
    code, out = run(MATCH, c, "--module", "1", "--part", "trainee")
    check("a word on the panel that is not a control's position is still caught", code == 1 and "q10" in out, out)
    sb = os.path.join(c, "working_claude", "script", "M01.build.json")
    sc["screens"][-1]["answer"] = sc["screens"][-1]["answer"].replace("Purge mode = Auto", "Purge mode = Sweep")
    sc.update(approved_hash=cs.content_hash(sc))
    cs.save(os.path.join(c, "working_claude", "script", "M01.json"), sc)
    code, out = run(COMPILE, c, "--module", "1", "--only", "tasks", "--force")
    check("a control whose positions are not known is reported, never guessed", code == 1 and 'positions of "Purge mode" are not known' in out, out)
    cs.save(sb, {"module": 1, "screens": {"t01": {"try_tablet": False}, "q10": {"states": {"Purge mode": ["Off", "Sweep", "Hold"]}}}})
    code, out = run(COMPILE, c, "--module", "1", "--only", "tasks", "--force")
    p = io.open(page, encoding="utf-8").read()
    check("... and taken from the build sheet when it lists them", code == 0 and ">Hold</button>" in p, out)
    # found on the IGF pilot's drawings: a place outlined by a path, inside a group moved by translate()
    sys.path.insert(0, HERE)
    import task_pages
    g = '<g id="t-b" transform="translate(300 0)"><path class="hit" d="M84 104 H216 L236 124 V262 L216 282 H84 L64 262 V124 Z"/></g>'
    check("a place outlined by a straight-line path, in a group moved by translate(), is found where it is drawn",
          task_pages.shape_box(g) == (364.0, 104.0, 172.0, 178.0), task_pages.shape_box(g))
    check("a curved path is left to a rect or circle of class hit", task_pages.shape_box('<path class="hit" d="M0 0 C 1 2 3 4 5 6"/>') is None)


TEAMWORK = SCREENS[:6] + [
    {"id": "t03", "kind": "task-slide", "opens": "TT1", "title": "Team task 1 - plan the bunkering",
     "text": "Team task on your tablets now.\nOne answer for the team.", "minutes": 5,
     "team": {"size": "3-4", "roles": ["Leader: keeps the time and hands in", "Recorder: writes the answer",
                                        "Checker: checks it against the procedure"], "scope": "team",
              "debrief": ["Which step did your team argue about?", "What would you do first next time?"]}},
    {"id": "p01", "kind": "self-check", "set": "TT1", "mechanic": "order", "question": "Put the bunkering steps in order.",
     "answer": "Safety meeting\nConnect the hose\nTransfer\nDisconnect", "feedback": "Meeting first."},
    {"id": "p02", "kind": "self-check", "set": "TT1", "question": "Who stops the transfer when contact is lost?",
     "options": ["Either side, at once", "Only the bunker vessel"], "correct": "A", "feedback": "Either side.", "mechanic": "single_choice"},
    {"id": "t04", "kind": "task-slide", "opens": "TT2", "title": "Team task 2 - check each other",
     "text": "Each of you answers on your own tablet.", "minutes": 3, "team": {"size": "2", "scope": "member",
                                                                            "debrief": ["Where did you two differ?", "Who was right, and why?"]}},
    {"id": "p03", "kind": "self-check", "set": "TT2", "question": "Where is the fuel prepared?", "options": ["Fuel preparation room", "Bridge"],
     "correct": "A", "feedback": "Pumps and vaporizers are there.", "mechanic": "single_choice"},
] + SCREENS[6:]


def team_part(tmp):
    """a team task (classroom-system.json team_task): marked on the slide and the page, the team shown by the engine"""
    print("\n-- a team task")
    os.makedirs(os.path.join(tmp, "team"))
    c, md = new_course(os.path.join(tmp, "team"), script(screens=TEAMWORK))
    code, out = run(COMPILE, c, "--module", "1")
    tt1, tt2 = os.path.join(md, "tasks", "tt1_plan_the_bunkering.html"), os.path.join(md, "tasks", "tt2_check_each_other.html")
    check("a team task's page is compiled, not left as it is", code == 0 and os.path.isfile(tt1) and os.path.isfile(tt2)
          and "left as it is" not in out, out)
    if not os.path.isfile(tt1):
        return
    p1, p2, d = io.open(tt1, encoding="utf-8").read(), io.open(tt2, encoding="utf-8").read(), deck(md)
    check("the page says it is a team task, its roles and how it hands in (task-mode, task-roles, task-scope)",
          '<meta name="task-mode" content="team">' in p1 and '<meta name="task-roles" content="Leader|Recorder|Checker">' in p1
          and '<meta name="task-scope" content="team">' in p1 and '<meta name="task-scope" content="member">' in p2)
    check("the slide says it too: data-mode, data-team-size, data-roles",
          re.search(r'<section [^>]*data-activity="TT1"[^>]*data-mode="team" data-team-size="3-4" data-roles="Leader\|Recorder\|Checker"', d)
          and re.search(r'<section [^>]*data-activity="TT2"[^>]*data-mode="team" data-team-size="2"', d), d[:300])
    check("the team's name and the trainee's role have their place at the top, hidden until the classroom sends them",
          '<div class="teambar" id="teamBar" hidden>' in p1 and p1.index('id="teamBar"') < p1.index('<header class="state">'))
    check("an individual task carries none of it", "task-mode" not in io.open(os.path.join(md, "tasks", "sc1_the_new_spaces.html"),
                                                                          encoding="utf-8").read())
    code, out = run(MATCH, c, "--module", "1", "--part", "trainee")
    check("check_script_match --part trainee passes on the team pages", code == 0, out)


GROUPED = SCREENS[:6] + [
    {"id": "q02", "kind": "self-check", "set": "SC1", "group": "T", "question": "Where is the main engine?",
     "options": ["Engine room", "Bridge"], "correct": "A", "feedback": "Below, aft.", "mechanic": "single_choice"},
    {"id": "q03", "kind": "self-check", "set": "SC1", "group": "N", "question": "Where is the ECDIS?",
     "options": ["Bridge", "Engine room"], "correct": "A", "feedback": "On the bridge.", "mechanic": "single_choice"},
] + SCREENS[6:] + [
    {"id": "m02", "kind": "module-check", "set": "MC", "group": "N", "question": "Who keeps the navigational watch?",
     "options": ["The officer of the watch", "The engineer"], "correct": "A", "feedback": "The OOW.", "mechanic": "single_choice"},
]


def groups_part(tmp):
    """groups of trainees: one page per set, the group asked first, each question marked for its group"""
    print("\n-- groups of trainees")
    os.makedirs(os.path.join(tmp, "grp"))
    sc = script(approved=False, screens=GROUPED)
    sc["groups"] = {"T": "Ship technicians", "N": "Ship navigators"}
    sc.update(status="approved", approved_hash=cs.content_hash(sc), approved_by="Test")
    c, md = new_course(os.path.join(tmp, "grp"), sc)
    code, out = run(COMPILE, c, "--module", "1", "--only", "tasks")
    p = os.path.join(md, "tasks", "sc1_the_new_spaces.html")
    page = io.open(p, encoding="utf-8").read() if os.path.isfile(p) else ""
    check("a set with grouped questions opens on the group screen, a big button per group in the script's order",
          code == 0 and re.findall(r'data-pick="(\w)"[^>]*>.*?<span class="grp-name">([^<]*)<', page) == [("T", "Ship technicians"), ("N", "Ship navigators")]
          and page.index('id="grpScr"') < page.index('id="tryScr"'), out + page[:400])
    check("each question for one group says so (data-group), one for everyone does not; the top bar has the group label",
          'data-script="q02" data-group="T"' in page and 'data-script="q03" data-group="N"' in page
          and not re.search(r'data-script="q01"[^>]*data-group', page) and 'id="grpLbl" hidden' in page, page[:1500])
    mc = io.open(os.path.join(md, "assessment", "check.html"), encoding="utf-8").read()
    check("the module check asks the group too, its navigators' question marked",
          'id="grpScr"' in mc and 'data-script="m02" data-group="N"' in mc, mc[:300])
    key = io.open(os.path.join(md, "assessment", "check_answer_key.html"), encoding="utf-8").read()
    check("the answer key marks each question's group and each group's count", key.count("Only for: Ship navigators") == 2
          and "Ship technicians: 1; Ship navigators: 2" in key and "Ship technicians: 2; Ship navigators: 2" in key,
          re.sub(r"\s+", " ", key)[-1500:])
    code, out = run(MATCH, c, "--module", "1", "--part", "trainee")
    check("check_script_match --part trainee passes on the grouped pages", code == 0, out)
    io.open(p, "w", encoding="utf-8").write(page.replace('data-script="q02" data-group="T"', 'data-script="q02" data-group="N"'))
    code, out = run(MATCH, c, "--module", "1", "--part", "trainee")
    check("... and fails a question built for the wrong group", code == 1 and 'built for the group "N" - approved: "T"' in out, out)
    io.open(p, "w", encoding="utf-8").write(page.replace(">Ship navigators<", ">Deck cadets<", 1))
    code, out = run(MATCH, c, "--module", "1", "--part", "trainee")
    check("... and a group button that is not the script's", code == 1 and "group buttons" in out, out)
    sys.path.insert(0, HERE)
    import task_pages as tp
    intro = tp.intro_screen({"text": "Final\nAnswer every question."}, "Final", 5, 70, tp.WORDS["en"], {"T": 4, "N": 5})
    check("a graded final with groups: one blind page, the pass line of each group's own count (the chosen one is shown)",
          '<p data-grp="T"><span class="pass">Pass mark 70 % – 3 of 4 right' in intro
          and '<p data-grp="N"><span class="pass">Pass mark 70 % – 4 of 5 right' in intro, intro)
    check("a language with no word for the group screen shows the English one (new words are English only)",
          tp.WORDS["lv"]["grp_ask"] == tp.WORDS["en"]["grp_ask"] and tp.WORDS["lv"]["back"] != tp.WORDS["en"]["back"])


IN_LANGUAGE = {
    "Latvian": [
        {"id": "t01", "kind": "task-slide", "opens": "SC1", "title": "Paškontrole 1 - vārsti", "text": "Paškontrole planšetē tagad.", "minutes": 4},
        {"id": "q01", "kind": "self-check", "set": "SC1", "mechanic": "cloze", "question": "Pabeidz teikumu.",
         "answer": "SDG glabā [-162 °C* | 0 °C | 20 °C] temperatūrā.", "feedback": "Ļoti auksts."},
        {"id": "q02", "kind": "self-check", "set": "SC1", "mechanic": "set_value", "question": "Iestati trauksmes temperatūru.",
         "visual": "skala", "answer": "-42,5 °C ± 0,5, range -60 to 20", "feedback": "-42,5 °C."},
        {"id": "q03", "kind": "self-check", "set": "SC1", "mechanic": "panel_operate", "question": "Sagatavo vārstu līniju.",
         "visual": "panelis", "answer": "Galvenais gāzes vārsts = aizvērts\nVentilators = darbojas", "feedback": "Gāze ciet, ventilators strādā."},
        {"id": "t02", "kind": "task-slide", "opens": "MC", "title": "Moduļa pārbaude - 1. modulis", "text": "Moduļa pārbaude planšetē tagad.", "minutes": 4},
        {"id": "m01", "kind": "module-check", "set": "MC", "mechanic": "single_choice", "question": "Kur sagatavo degvielu?",
         "options": ["Degvielas sagatavošanas telpā", "Uz tiltiņa"], "correct": "A", "feedback": "Tur ir sūkņi un iztvaicētāji."}],
    "Russian": [
        {"id": "t01", "kind": "task-slide", "opens": "SC1", "title": "Самопроверка 1 - клапаны", "text": "Самопроверка на планшете.", "minutes": 4},
        {"id": "q01", "kind": "self-check", "set": "SC1", "mechanic": "cloze", "question": "Дополни предложение.",
         "answer": "СПГ хранится при [-162 °C* | 0 °C | 20 °C].", "feedback": "Очень холодно."},
        {"id": "q02", "kind": "self-check", "set": "SC1", "mechanic": "set_value", "question": "Установи температуру тревоги.",
         "visual": "шкала", "answer": "-42,5 °C ± 0,5, range -60 to 20", "feedback": "-42,5 °C."},
        {"id": "q03", "kind": "self-check", "set": "SC1", "mechanic": "panel_operate", "question": "Выставь клапаны.",
         "visual": "панель", "answer": "Главный газовый клапан = закрыт\nВентилятор = работает", "feedback": "Газ закрыт, вентилятор работает."},
        {"id": "t02", "kind": "task-slide", "opens": "MC", "title": "Проверка по модулю - модуль 1", "text": "Проверка на планшете.", "minutes": 4},
        {"id": "m01", "kind": "module-check", "set": "MC", "mechanic": "single_choice", "question": "Где готовят топливо?",
         "options": ["В помещении подготовки топлива", "На мостике"], "correct": "A", "feedback": "Там насосы и испарители."}],
}


def language_part(tmp):
    """L19 COURSE_LANGUAGE: the task screen's own words in the course language - lv and ru, flagged PROVISIONAL"""
    print("\n-- the task screens in Latvian and Russian")
    sys.path.insert(0, HERE)
    import task_pages
    words = {"Latvian": ("lv", "Sākt paškontroli", "1. moduļa pārbaude", "Ieskaites slieksnis 70 % – 1 no 1 pareizi", "atvērts", "Pieskaries tukšajai vietai"),
             "Russian": ("ru", "Начать самопроверку", "Проверка по модулю 1", "Проходной балл 70 % – 1 из 1 правильно", "открыт", "Коснись пропуска")}
    for lang, (code_l, start, mc_title, pass_line, other, cloze_say) in words.items():
        os.makedirs(os.path.join(tmp, code_l))
        sc = script(screens=IN_LANGUAGE[lang])
        sc["course_language"] = lang
        sc.update(approved_hash=cs.content_hash(sc))
        c, md = new_course(os.path.join(tmp, code_l), sc, build=False)
        cs.save(os.path.join(c, "working_claude", "script", "M01.build.json"), {"module": 1, "screens": {"t01": {"try_tablet": False}}})
        code, out = run(COMPILE, c, "--module", "1", "--only", "tasks")
        sc1 = [f for f in os.listdir(os.path.join(md, "tasks")) if f.startswith("sc1_")]
        p = io.open(os.path.join(md, "tasks", sc1[0]), encoding="utf-8").read() if sc1 else ""
        m = io.open(os.path.join(md, "assessment", "check.html"), encoding="utf-8").read() if code == 0 else ""
        check("%s: compiled with no language problem, the page marked lang=\"%s\"" % (lang, code_l),
              code == 0 and '<html lang="%s">' % code_l in p and "not in the factory in that language" not in out, out)
        # 2.63.0: the module check has no pass mark - its line is the final's alone (task_pages WORDS "pass" is kept for it)
        check("%s: the page's own words are %s - start, the gap's prompt, the module check's title, and no pass mark on it" % (lang, lang),
              start in p and cloze_say in p and "<title>MC — %s</title>" % mc_title in m and pass_line not in m
              and pass_line.split(" 70")[0] in task_pages.WORDS[code_l]["pass"], (p[-600:], m[:900]))
        check("%s: no English word of the factory's left on the page" % lang,
              not re.search(r">(Start the self-check|Back|Your score|Start again|Tap a gap|Less|More)<", p + m))
        check("%s: the dial's scale reads −60 °C to 20 °C; its keys stay the same in every language (-43.0 / -42.5 / -42.0)" % lang,
              "<span>−60 °C</span><span>20 °C</span>" in p and re.search(r'data-key="([0-9a-f ]+)"', p.split('class="dial"')[1]).group(1).split()
              == [cs.gb_key("q02", "°C", v) for v in ("-43.0", "-42.5", "-42.0")], p.split('class="dial"')[1][:300])
        check("%s: the panel offers the other position in the course language, and draws the valve" % lang,
              ">%s</button>" % other in p and '"type":"valve"' in p and '"type":"pump"' in p)
        code, out = run(MATCH, c, "--module", "1", "--part", "trainee")
        check("%s: check_script_match passes" % lang, code == 0, out)
    eng = io.open(os.path.join(SKILLS, "course-task-ux", "assets", "gb_task.js"), encoding="utf-8").read()
    check("the engine has its words in lv and ru, chosen by <html lang>, marked PROVISIONAL",
          "Pārbaudīt" in eng and "Проверить" in eng and "PROVISIONAL" in eng and "documentElement.getAttribute('lang')" in eng)
    check("the compiler's words are PROVISIONAL too, and listed for review",
          "PROVISIONAL" in io.open(os.path.join(HERE, "task_pages.py"), encoding="utf-8").read()
          and os.path.isfile(os.path.join(SKILL, "compile", "TRANSLATIONS_REVIEW.md")) and set(task_pages.WORDS) == {"en", "lv", "ru"})
    # a language the factory has no words for is reported - the page is built, its own words English, never silently
    os.makedirs(os.path.join(tmp, "no"))
    sc = script(screens=IN_LANGUAGE["Latvian"])
    sc["course_language"] = "Norwegian"
    sc.update(approved_hash=cs.content_hash(sc))
    c, md = new_course(os.path.join(tmp, "no"), sc, build=False)
    code, out = run(COMPILE, c, "--module", "1", "--only", "tasks")
    check("Norwegian: reported (the course is in Norwegian - the words are not in the factory in that language), page lang=\"no\"",
          code == 1 and "the course is in Norwegian" in out and "not in the factory in that language" in out, out)
    check("'Latvian' is lv everywhere, never 'la'", task_pages.cm.lang_code("Latvian") == "lv" and task_pages.cm.lang_code("Latviešu") == "lv"
          and task_pages.cm.lang_code("ru") == "ru" and task_pages.cm.lang_code("Klingon") is None)


def foot_part(tmp):
    """a build sheet's "foot" overrides the deck footer: Latvian letters in it, or in the title, stop a course not taught in Latvian"""
    print("\n-- the deck footer and title in a course not taught in Latvian")
    lv_title, lv_foot = "Sašķidrinātās gāzes", "SAŠĶIDRINĀTĀS GĀZES"
    cases = (("English course, Latvian foot", "English", "IGF ships", lv_foot, True),
             ("English course, Latvian title", "English", lv_title, "", True),
             ("English course, English foot", "English", "IGF ships", "IGF SHIPS", False),
             ("Latvian course, Latvian title and foot", "Latvian", lv_title, lv_foot, False))
    for n, (tag, lang, title, foot, stop) in enumerate(cases):
        d = os.path.join(tmp, "foot%d" % n)
        os.makedirs(d)
        sc = script()
        sc.update(title=title, course_language=lang)
        sc["approved_hash"] = cs.content_hash(sc)
        c, md = new_course(d, sc)
        if foot:
            build_of(c, lambda sheet: sheet.update(foot=foot))
        code, out = run(COMPILE, c, "--module", "1", "--only", "deck")
        check("%s: %s" % (tag, "the build stops and names the fix" if stop else "no Latvian-letters problem"),
              ("has Latvian letters" in out and "english_titles.py" in out and code == 1) if stop else "has Latvian letters" not in out, out)
        if foot and not stop:
            check("... the footer is the sheet's own", foot in deck(md), deck(md)[:300])


LAYOUTS = cs.load(os.path.join(SKILLS, "course-module-ui", "knowledge", "layout-templates.json"))
LONG_LINES = ["The tank connection space surrounds every pipe, valve and instrument that joins the fuel tank, and it is gas-tight "
              "to the ship around it, so a leak at a flange or a valve gland stays inside the space.",
              "• Its ventilation runs all the time and changes the air at least 30 times an hour.",
              "• Gas detectors at the top and the bottom of the space raise the alarm at 20 % LEL.",
              "• At 40 % LEL the master gas valve closes and the bunkering stops at once.",
              "The space is entered only with a permit: the atmosphere is measured, the ventilation proved and a second person "
              "stands at the entrance; inside, the escape route is kept clear and the lighting is certified for a gas atmosphere.",
              "After work every opened flange is tested for tightness before gas is let back into the pipes, and the test is "
              "written in the log with the pressure, the time and the name of the person who did it."]


STEP_KIT = {"size": [400, 200], "parts": [{"id": "T", "type": "tank", "x": 40, "y": 40, "w": 200, "h": 100, "label": "Fuel tank"}],
            "why": "still", "why_text": "The trainee sees the fuel tank the slide names.",
            "steps": [{"title": "The tank", "show": ["T"], "line": 1}]}


KIT3D_SPEC = {"label": "A fuel tank, cut open.", "units": "m", "why": "spatial",
              "why_text": "The trainee turns the cut-open tank and sees where the vent mast stands.",
              "parts": [{"id": "tank", "type": "tank_c", "at": [0, 2, 0], "r": 1.6, "len": 7, "cut": True, "fill": 0.6},
                        {"id": "vm", "type": "vent_mast", "at": [6, 0, 0]}],
              "labels": [{"part": "tank", "text": "Fuel tank </script>"}, {"part": "vm", "text": "Vent mast"}]}


KIT2D_SPEC = {"label": "Fuel against speed.", "size": [960, 540], "state": {"d": 0}, "why": "quantity-change",
              "why_text": "The trainee watches the fuel curve climb as the speed rises.",
              "parts": [{"id": "C", "type": "chart", "x": 120, "y": 70, "w": 740, "h": 380,
                         "xaxis": {"min": 0, "max": 20, "step": 2}, "yaxis": {"min": 0, "max": 60, "step": 10}},
                        {"id": "F", "type": "curve", "on": "C", "fn": {"kind": "power", "a": 0.0075, "n": 3}, "draw": "@d", "label": "a </script> b"}],
              "steps": [{"title": "Draw it", "set": {"d": 1}}]}


CUSTOM_FIG = ('<svg viewBox="0 0 400 200" role="img" aria-label="A pump and its relief valve"><rect x="20" y="40" width="120" height="100"/>'
              '<text x="30" y="30">Pump</text></svg>'
              '<script type="application/json" data-custom-steps>[{"line": 2}, {"line": 3, "reveal": true}]</script>'
              '<script>window.GB_HOOKS = window.GB_HOOKS || {}; GB_HOOKS.s04 = {enter: function () {}, leave: function () {}, step: function () { return false; }};</script>')


def idea_starter_part(tmp):
    """a drawing slide about an idea, a sequence or numbers starts from an n2d figure (n2d_starter); a 3D slide's 2D
    fallback on such a slide is an n2d starter too; equipment and plant start from n2d as well"""
    print("\n-- idea slides start from n2d")
    sys.path.insert(0, HERE)
    import compile_module as cm
    proc = {"id": "s05", "kind": "slide", "visual_kind": "process_animation", "title": "Handling a change",
            "visual": "The steps of a change request.", "text": "Request - the change is written down.\nAssess - cost, time and risk.\nDecide - approve or escalate.\nPlan - the plan is updated."}
    fb = cm.n2d_fallback(dict(proc, text="Plan - set the goal.\nDo - try it.\nCheck - measure it.\nAct - keep what works, and round again."))
    check("an idea slide is drawn by n2d: kit2d_slide says so, and its 2D fallback is an n2d starter (a form, one step a line, a brief)",
          cm.kit2d_slide({"module": 1}, proc) and fb and fb.get("form") and fb.get("steps") and fb.get("_brief"), fb)
    lay = dict(proc, id="s08", visual_kind="interactive_diagram", text="Fuel tank.\nTank connection space.\nFuel preparation room.")
    loop = dict(proc, id="s09", visual_kind="schematic", title="The HT cooling water loop",
                text="The pump sends the water through the engine.\nThe thermostatic valve feeds part of it to the cooler.\nThe water returns to the pump.")
    script = {"module": 1, "screens": [lay, loop, dict(loop, id="s10")]}
    screens, out = {"s08": {}, "s09": {}, "s10": {}}, {}
    cm.starter_figures(script, screens, tempfile.mkdtemp(prefix="n2d_st_"), out=out, fallback={"s10"})
    names = [str(e.get(k) or "") for e in screens.values() for k in ("figure", "_2d")]
    check("... equipment and plant (a layout, a cooling loop, a 3D slide's 2D fallback) start from n2d too: --init-build "
          "writes no older figure-kit starter (.kit.json); the loop is a cycle",
          not any(".kit.json" in n for n in names) and out.get("s09", {}).get("form") == "cycle"
          and all(sp.get("form") for sp in out.values()), (screens, out))
    check("... no 2D kit is left to ship", not hasattr(cm, "KIT2D_FILES") and not hasattr(cm, "starter_kit2d"))


def case_n2d_part(tmp):
    """a case slide with choices and an n2d figure: its lines are its facts only, so steps that light the facts pass
    (SCMA M04: the choices carried data-i 0..3 - a line 0 no step may light, choice 1 lit with fact 1)"""
    print("\n-- a case with choices and an n2d figure")
    sys.path.insert(0, HERE)
    import compile_module as cm
    import deck_render as dr
    spec = {"form": "steps", "steps": [{"line": 1, "is": "LVDT core", "do": "Stem at mid-travel"},
                                       {"line": 2, "is": "LVDT output", "do": "Stroke the valve up or down"}]}
    fig = ('<div class="fill fig n2d-fig lt-light" data-script-ignore><div class="n2d-stage" data-n2d="#n2-s10"></div>'
           '<script type="application/json" id="n2-s10">%s</script></div>' % json.dumps(spec))
    c = {"attrs": {"id": "s10", "data-title": "T", "data-cue": "Say: the cue.", "data-kind": "Theory"}, "title": "The LVDT",
         "label": "Theory", "place": "M04 · 10 / 40", "n": 10, "kind": "slide", "field": "text", "layout": "case",
         "fig": fig, "panel": "sheet", "aspect": 1.4, "words": 14, "ask": "What do you do with the LVDT?",
         "lines": [(1, "Stem at mid-travel: LVDT output almost zero"), (2, "Stroked up or down, the output rises")],
         "options": ["Replace it", "Leave it", "Re-zero it", "Check the supply"], "correct": 1,
         "why_lines": ["A", "At the centre the secondaries cancel", "C", "D"]}
    out, _, _ = dr.render(c)
    check("a case's choices carry no line number (data-i): only the slide's own lines do",
          out.count('data-script-field="choices"') == 4 and not re.search(r'data-script-field="choices"[^>]*data-i=', out), out[-900:])
    probs = []
    cm.n2d_built(out, {"id": "s10"}, probs, "M04 s10")
    check("a case with choices and an n2d figure whose steps light its two facts passes the figure-words check", probs == [], probs)


def v2520_part(tmp):
    """2.52.0 (IGF M01 + M02 benchmark, 2026-10-20) - six things a trainee or an instructor saw"""
    print("\n-- 2.52.0: what the deck says is what was built; only what is shown ships")
    sys.path.insert(0, HERE)
    sp = lambda c: os.path.join(c, "working_claude", "script", "M01.build.json")
    os.makedirs(os.path.join(tmp, "v52"))
    sc = json.loads(json.dumps(SCREENS))
    sc[1]["active"] = "predict-then-reveal"                 # s02, 4 min, active
    sc[2]["notes"] = "- Tap each space.\n- Before you tap, ask."
    sc[3]["notes"] = "- ESD in module 14.\n- Rotate the model and cut the pipe open."
    c, md = new_course(os.path.join(tmp, "v52"), script(screens=sc))
    code, out = run(COMPILE, c, "--module", "1", "--only", "deck")
    page = deck(md)
    s01, s02, s03, s04 = (section(page, x) for x in ("s01", "s02", "s03", "s04"))

    # 1 - 3D wording after the 3D was declined
    check("1: a 3D slide kept as a 2D drawing (\"declined_3d\") says the kind it was built with - data-visual is no model_3d",
          'data-visual="schematic"' in s04 and "model_3d" not in s04, s04[:400])
    check("1: ... a slide whose figure holds a scene keeps its planned kind", 'data-visual="interactive_diagram"' in s03, s03[:300])
    check("1: a cue that asks the built picture for what it cannot do is in \"To fix\" - the approved words unchanged in the deck",
          code == 1 and "To fix before it is shown" in out and "(s04): the instructor's cue says \"Rotate the model and cut the pipe open.\""
          in out and "not a 3D scene" in out and 'data-cue="- ESD in module 14.\n- Rotate the model and cut the pipe open."' in s04, out)
    check("1: ... a cue the picture can do (tap the parts of a 3D scene) is not reported", "(s03): the instructor" not in out, out)
    fixes_p = os.path.join(c, "working_claude", "script", "M01.cue_fixes.json")
    fixes = cs.load(fixes_p) if os.path.isfile(fixes_p) else None
    check("1: ... with a drafted line in its place, written as a changes file beside the script, and the exact propose command",
          "Drafted in its place: \"Point to each part on the drawing in turn.\"" in out and "propose" in out and "M01.cue_fixes.json" in out
          and fixes == [{"field": "s04.notes", "new": "- ESD in module 14.\n- Point to each part on the drawing in turn."}], (out, fixes))
    code_pr, out_pr = run(os.path.join(SKILL, "scripts", "content_script.py"), "propose", c, "--module", "1", "--changes", fixes_p)
    check("1: ... content_script.py propose takes the file as it is (pending - the script itself is unchanged)",
          code_pr == 0 and cs.load(os.path.join(c, "working_claude", "script", "M01.json"))["screens"][3]["notes"] == sc[3]["notes"], out_pr)
    sheet = cs.load(sp(c))
    sheet["screens"]["s04"]["cue_kept"] = "the operator: the instructor turns the printed model in the room"
    cs.save(sp(c), sheet)
    code_k, out_k = run(COMPILE, c, "--module", "1", "--only", "deck")
    check("1: ... kept with the operator's reason (\"cue_kept\") it is not reported again - and no drafted file is left", code_k == 0
          and "the instructor's cue says" not in out_k and not os.path.isfile(fixes_p), out_k)
    import compile_module as cm
    kit = '<div class="fill fig kit-fig"><script type="application/json" id="kit-s09">%s</script></div>' % json.dumps(STEP_KIT)
    s9 = {"id": "s09", "notes": "- Tap each part in order, tank to engine.\n- Tap the next step when the room answers."}
    found = cm.cue_problems(s9, kit, "interactive_diagram", False, {}, md, "s09")
    check("1: on a kit drawing \"tap each part\" is reported (its parts do not answer a tap), \"tap\" alone is not (its step "
          "buttons and lit lines do)", len(found) == 1 and "Tap each part in order" in found[0] and "tap on its parts" in found[0], found)
    sheet = cs.load(sp(c))
    sheet["screens"]["s04"]["figure"] = "s04.kit.json"
    cs.save(sp(c), sheet)
    io.open(os.path.join(c, "working_claude", "figures", "M01", "s04.kit.json"), "w", encoding="utf-8").write(json.dumps(STEP_KIT))
    code_p, out_p = run(COMPILE, c, "--module", "1", "--only", "plan")
    plan = io.open(os.path.join(md, "instructor", "M01_PLAN.html"), encoding="utf-8").read()
    row = re.search(r"<tr><td class=\"n\">4</td>.*?</tr>", plan, re.S)
    check("1: the instructor's plan labels the slide by the picture built (a step animation), not the script's 3D model",
          row and "Step-by-step animation" in row.group(0) and "3D model" not in row.group(0), row.group(0) if row else plan[-600:])

    # 4 - data-active
    check("4: every block carries data-active - a plain theory slide 0, an active slide its minutes, a task slide its minutes",
          'data-mins="3" data-active="0"' in s01 and 'data-mins="4" data-active="4"' in s02
          and 'data-mins="4" data-active="4"' in section(page, "t01"), (s01[:300], s02[:300]))
    bal = os.path.join(SKILL, "hours", "scripts", "check_balance.py")
    code_b, out_b = run(bal, os.path.join(md, "presentation", "index.html"))
    check("4: check_balance.py reads every compiled block (no 'data-active missing')", "data-active missing" not in out_b
          and "learner-active" in out_b, out_b)

    # 5 - the writer's layout and settings are drawn exactly; an older sheet's "figure_first" is the picture on the left
    ff = cm.slide_html(script(), {"id": "s07", "kind": "slide", "title": "T", "text": "One.\nTwo.", "minutes": 2},
                       2, 2, {"figure": "assets/fig/scale.svg", "figure_first": True, "layout": "steps", "share": "most"},
                       md, None, "F", [])
    check("5: the writer's layout (steps) and share are drawn as given; \"figure_first\" puts the picture on the left",
          'data-layout="steps"' in ff and 'data-side="left"' in ff and 'data-share="most"' in ff, ff)
    pr = []
    un = cm.slide_html(script(), {"id": "s07", "kind": "slide", "title": "T", "text": "One.\nTwo.", "minutes": 2},
                       2, 2, {"figure": "assets/fig/scale.svg", "layout": "hexagon-grid"}, md, None, "F", pr)
    check("5: a layout that is not approved is refused, and the slide is drawn in an approved one",
          any("hexagon-grid" in x and "not an approved layout" in x for x in pr) and 'data-layout="hexagon-grid"' not in un
          and re.search(r'data-layout="(%s)"' % "|".join(cm.deck_render.LAYOUTS), un), (pr, un[:200]))
    pt = cm.slide_html(script(), {"id": "s07", "kind": "slide", "title": "T", "text": "The whole sentence for the instructor.",
                                  "points": "Short\nPoints", "notes": "Ask: why?", "minutes": 2},
                       2, 2, {"figure": "assets/fig/scale.svg", "layout": "steps"}, md, None, "F", [])
    check("5: a slide that shows points gives its full text to the instructor's cue (the words check reads it there)",
          'data-cue="Say: The whole sentence for the instructor.' in pt and "Ask: why?" in pt, pt[:400])
    # the words on screen are everything the trainee sees at the last stop: a table slide of 31 words by its lines and its
    # question (the old count) is 44 with its title and the reveal, and says so
    said = []
    keep, cm.note_once = cm.note_once, said.append
    try:
        tb = {"id": "s08", "kind": "slide", "title": "Tank limits", "minutes": 2,
              "text": "Item one here | value goes here\nItem two here | value goes here\nItem three here | value goes here\n"
                      "Item four here | value goes here",
              "ask": "Which limit applies when loading starts today?", "reveal": "The lower limit applies; the higher one is for stripping only."}
        cm.slide_html(script(), tb, 3, 3, {"layout": "table"}, md, None, "F", [])
        said_body = list(said)
        del said[:]
        lt = dict(tb, id="s09", title="One two three four five six seven eight nine ten eleven")
        cm.slide_html(script(), lt, 3, 3, {"layout": "table"}, md, None, "F", [])
    finally:
        cm.note_once = keep
    check("5: a table slide counts both columns, the question and the reveal against the 35 words on screen, not its title",
          any("42 words on screen" in x for x in said_body) and cm.cs.screen_words(tb) == 42
          and cm.cs.wc(tb["text"]) + cm.cs.wc(tb["ask"]) == 31, said_body)
    check("5: a title of more than 10 words is a note",
          any("the title is 11 words" in x for x in said) and not any("the title is" in x for x in said_body), (said, said_body))
    pr = []
    mg = cm.slide_html(script(), {"id": "s07", "kind": "slide", "title": "T", "text": "One.\nTwo.", "minutes": 2,
                                  "layer": "management"}, 2, 2, {"figure": "assets/fig/scale.svg", "layout": "steps"}, md, None, "F", pr)
    op = cm.slide_html(script(), {"id": "s07", "kind": "slide", "title": "T", "text": "One.\nTwo.", "minutes": 2,
                                  "layer": "operational"}, 2, 2, {"figure": "assets/fig/scale.svg", "layout": "steps"}, md, None, "F", pr)
    bad = cm.slide_html(script(), {"id": "s07", "kind": "slide", "title": "T", "text": "One.\nTwo.", "minutes": 2,
                                   "layer": "advanced"}, 2, 2, {"figure": "assets/fig/scale.svg", "layout": "steps"}, md, None, "F", pr)
    check("5: a slide's layer is on its section (data-layer); a management slide's kicker says so; another layer name is refused",
          'data-layer="management"' in mg and "Theory · Management</b>" in mg and 'data-layer="operational"' in op
          and "Management" not in op and "data-layer" not in bad and any('"layer": "advanced"' in x for x in pr), (pr, mg[:400]))

    # 2 - only what is shown ships, "used_in" from the real references
    img = os.path.join(md, "assets", "img")
    io.open(os.path.join(img, "spare_ai.webp"), "wb").write(b"RIFF")
    meta = cs.load(os.path.join(img, "_photo_meta.json"))
    meta["spare_ai.webp"] = {"generated": True, "description": "An AI tank.", "used_in": "M01 presentation, slide s02"}
    meta["ship.jpg"]["used_in"] = "M07 presentation, slide s09"
    cs.save(os.path.join(img, "_photo_meta.json"), meta)
    code, out = run(COMPILE, c, "--module", "1", "--only", "deck")
    meta = cs.load(os.path.join(img, "_photo_meta.json"))
    left = cs.load(os.path.join(img, "_unused", "_photo_meta.json"))
    check("2: a picture no page shows is left out of the package - moved, with its record, to assets/img/_unused/ - and said",
          not os.path.isfile(os.path.join(img, "spare_ai.webp")) and os.path.isfile(os.path.join(img, "_unused", "spare_ai.webp"))
          and "spare_ai.webp" not in meta and "spare_ai.webp" in left and "left out of the package" in out
          and "- spare_ai.webp" in out, out)
    check("2: ... \"used_in\" is rewritten from where the pages really show the picture", meta["ship.jpg"]["used_in"] == "M01 presentation, slide s01",
          meta["ship.jpg"])
    sheet = cs.load(sp(c))
    sheet["screens"]["s02"]["inset"] = {"photo": "assets/img/spare_ai.webp", "caption": "An AI tank"}
    cs.save(sp(c), sheet)
    code, out = run(COMPILE, c, "--module", "1", "--only", "deck")
    meta = cs.load(os.path.join(img, "_photo_meta.json"))
    check("2: ... named again in the build sheet, it comes back with its record and is shown", os.path.isfile(os.path.join(img, "spare_ai.webp"))
          and meta.get("spare_ai.webp", {}).get("used_in") == "M01 presentation, slide s02" and "Back in the package" in out
          and "spare_ai.webp" in section(deck(md), "s02"), out)

    # 3 - a real photograph proposed for a task question answered on a picture
    tq = json.loads(json.dumps(SCREENS))
    tq.insert(5, {"id": "q02", "kind": "self-check", "set": "SC1", "mechanic": "hotspot", "visual": "the plan",
                  "question": "On the fire control plan, tap the fuel preparation room.", "answer": "Fuel preparation room*\nGalley",
                  "feedback": "It is a category A machinery space."})
    os.makedirs(os.path.join(tmp, "v52t"))
    c3, md3 = new_course(os.path.join(tmp, "v52t"), script(screens=tq))
    sheet = cs.load(sp(c3))
    sheet["screens"]["q02"] = {"figure": "assets/fig/scale.svg", "areas": {"Fuel preparation room": [10, 10, 20, 20], "Galley": [50, 10, 20, 20]}}
    cs.save(sp(c3), sheet)
    io.open(os.path.join(md3, "assets", "img", "plan.jpg"), "wb").write(b"\xff\xd8\xff\xd9")
    pm = cs.load(os.path.join(md3, "assets", "img", "_photo_meta.json"))
    pm["plan.jpg"] = {"source": "Wikimedia Commons", "author": "A", "licence": "CC BY 4.0", "description": "A fire control plan.",
                      "shows": ["fire control plan"]}
    cs.save(os.path.join(md3, "assets", "img", "_photo_meta.json"), pm)
    code, out = run(COMPILE, c3, "--module", "1", "--only", "tasks")
    fix_list = out.split("To fix before it is shown")[1] if "To fix before it is shown" in out else ""
    check("3 (2.63.3): a tap-the-place question about what a real photograph of the module shows is answered on it - in \"To "
          "fix\", with the photo and the build-sheet line, or a reason why not (photo_declined)",
          '(q02, hotspot): the real photograph plan.jpg shows "fire control plan" - build-sheet line: "q02": {"figure": '
          '"assets/img/plan.jpg", "areas": {"Fuel preparation room":' in fix_list and '"photo_declined"' in fix_list, out)
    sheet = cs.load(sp(c3))
    sheet["screens"]["q02"]["photo_declined"] = "the plan photo is too small to tap the rooms on a tablet"
    cs.save(sp(c3), sheet)
    code, out = run(COMPILE, c3, "--module", "1", "--only", "tasks")
    check("... and a question whose build sheet says why not is left on its drawing", "plan.jpg" not in out and code == 0, out[-600:])


def docx(path, paras):
    """a minimal Word file holding these paragraphs - the shape of the novikontas-practical-exercises forms"""
    import zipfile
    body = "".join('<w:p><w:r><w:t xml:space="preserve">%s</w:t></w:r></w:p>' % html.escape(p) for p in paras)
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("[Content_Types].xml", '<?xml version="1.0"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"/>')
        z.writestr("word/document.xml", '<?xml version="1.0"?><w:document xmlns:w="http://schemas.openxmlformats.org/'
                   'wordprocessingml/2006/main"><w:body>%s</w:body></w:document>' % body)


EX_HEAD = ["Course", "IGF ships", "Exercise No.", "1.1", "Title", "Walk the fuel line", "Duration", "15 min",
           "Objective of Exercise", "To let you trace the fuel line from the tank to the engine on the real ship model, and to show "
           "you where each valve is.", "WHAT YOU NEED AND WHAT YOU HAND IN",
           "What you need: the ship model in room 12; the GA drawing; your tablet."]
EX_SECRET = "Reference answer: the master valve is the third one from the tank."


def practical_part(tmp):
    """2.63.2 (the 2.63.2 full-course run, 8 of 12 blocking QA findings) - a slide with "track": "practical" (the reviewed
    IGF scripts' practical slide, placed after the module check) is built as practice - kicker PRACTICAL, data-track
    practice, data-mins 0, data-practical-mins its minutes - before the recap that leads into the module check (L51), and
    check_balance counts its minutes as practice"""
    print("\n-- 2.63.2: a practical-track slide is built as practice, before the recap")
    sv = json.loads(json.dumps(SCREENS))
    mci = next(i for i, x in enumerate(sv) if x.get("opens") == "MC")
    sv.insert(mci, {"id": "s09", "kind": "slide", "recap": True, "title": "What to take away", "visual_kind": "none",
                    "text": "Five spaces.\nTwo barriers.", "minutes": 1})
    sv.append({"id": "s10", "kind": "slide", "title": "Practical 1.1 - walk the fuel line", "layout": "text", "visual_kind": "none",
               "text": "After this deck: 30 minutes on the ship model, in pairs.\nOne traces the line, one checks each valve.",
               "track": "practical", "practical_minutes": 30, "minutes": 0})
    os.makedirs(os.path.join(tmp, "prac"))
    c, md = new_course(os.path.join(tmp, "prac"), script(screens=sv))
    code, out = run(COMPILE, c, "--module", "1", "--only", "deck")
    page = deck(md)
    s10 = section(page, "s10")
    check("built as practice: kicker Practical, data-track practice, 0 deck minutes, its 30 practical minutes",
          'data-track="practice"' in s10 and 'data-mins="0"' in s10 and 'data-practical-mins="30"' in s10
          and "<b>Practical</b>" in s10, s10[:500])
    order = re.findall(r'<section [^>]*id="([^"]+)"', page)
    mc = next(x["id"] for x in sv if x.get("opens") == "MC")
    check("... shown before the recap that leads into the module check, not after the check (L51)",
          order.index("s10") + 1 == order.index("s09") and order.index("s09") + 1 == order.index(mc), order)
    p = subprocess.run([sys.executable, "-I", os.path.join(SKILL, "hours", "scripts", "check_balance.py"),
                        os.path.join(md, "presentation", "index.html")], capture_output=True, text=True, encoding="utf-8", errors="replace")
    m = re.search(r"practice\s+(\d+) min", p.stdout)
    check("... check_balance counts its 30 minutes as practice", m and int(m.group(1)) >= 30, p.stdout[-600:])


def exercise_part(tmp):
    """2.63.2 (owner rule 2026-10-21; IGF 2.63.0 cross-check: the 16 exercises had no slide) - a module with a practical
    exercise form and no slide for it is a build problem, with the slide proposed from the TRAINEE form; with the slide it
    passes, its minutes are practice; the instructor form's words reach no screen"""
    print("\n-- 2.63.2: every module with a practical exercise gets a slide about it")
    sys.path.insert(0, HERE)
    import compile_module as cm
    import exercises
    os.makedirs(os.path.join(tmp, "ex"))
    c, md = new_course(os.path.join(tmp, "ex"), script())
    d = os.path.join(c, "to_review", "exercises", "M01")
    os.makedirs(d)
    docx(os.path.join(d, "IGF_Exercise_1.1_Trainee_v01.docx"), EX_HEAD + ["Exercise Description", "1. Find the tank valve."])
    docx(os.path.join(d, "IGF_Exercise_1.1_Instructor_v01.docx"),
         EX_HEAD + ["INSTRUCTOR COPY - contains reference answers.", EX_SECRET, "Teaching aids: the ship model; the valve key."])
    code, out = run(COMPILE, c, "--module", "1", "--only", "deck")
    prop = os.path.join(c, "working_claude", "script", "M01.exercise_slides.json")
    check("an exercise form and no slide: a build problem naming it, and its slide proposed (a changes file to propose)",
          code == 1 and "has a practical exercise and no slide for it: Exercise 1.1 - Walk the fuel line (15 min)" in out
          and os.path.isfile(prop), out[-900:])
    ch = cs.load(prop) if os.path.isfile(prop) else []
    new = (ch[0] if ch else {}).get("add_screen") or {}
    check("... the proposal: an activity screen from the TRAINEE form - what they do, what they need, the time - before the module check",
          new.get("kind") == "activity" and new.get("exercise") == "1.1" and new.get("minutes") == 0 and new.get("practice_minutes") == 15
          and new.get("title") == "Exercise 1.1 - Walk the fuel line" and "Trace the fuel line from the tank to the engine" in new.get("text", "")
          and "You need: the ship model in room 12." in new.get("text", "") and "Time: 15 min" in new.get("text", "")
          and ch[0].get("before") == next(s["id"] for s in SCREENS if s.get("opens") == "MC"), ch)
    check("... the instructor form only named in the cue - none of its words in the proposal",
          EX_SECRET not in json.dumps(ch) and "valve key" not in json.dumps(ch) and "IGF_Exercise_1.1_Instructor_v01.docx" in new.get("notes", ""), ch)
    changes, work = cs.build_changes(script(), ch)
    sc = script(screens=work["screens"])
    cs.save(os.path.join(c, "working_claude", "script", "M01.json"), sc)
    code, out = run(COMPILE, c, "--module", "1", "--only", "deck")
    page = deck(md)
    x = section(page, new.get("id", "x11"))
    check("with the slide: no exercise problem; the slide is a room task, its minutes practice",
          "has a practical exercise" not in out and 'data-track="practice"' in x and "Walk the fuel line" in x
          and exercises.missing(c, sc) == [], out[-600:])
    check("... no word of the instructor form on any page of the module", EX_SECRET not in page and not any(
        EX_SECRET in io.open(os.path.join(r, f), encoding="utf-8", errors="replace").read()
        for r, _d, fs in os.walk(md) for f in fs if f.endswith(".html")))
    check("... the script's minutes already fill its allocation (IGF: the deck is the theory part): 0 deck minutes, its 15 "
          "the practical part - the module's hours stay equal (L1)", not [p for p in cs.validate(sc) if "(L1)" in p], cs.validate(sc))
    one = {"no": "9.2"}
    prac = lambda t, **k: {"screens": [dict({"id": "s08", "kind": "slide", "track": "practical", "title": t}, **k)]}
    check("2.63.3 - a practical-track slide that names the exercise is its slide (IGF reviewed scripts: 'Practical 8.1 - SDS "
          "hunt', 'Practicals 9.1-9.3 - in the gas lab'); a plain slide or another range is not",
          exercises.slide_of(prac("Practical 9.2 - measure"), one) and exercises.slide_of(prac("Practicals 9.1-9.3 - gas lab"), one)
          and exercises.slide_of(prac("In the lab", practical_minutes=60, exercise="9.2"), one)
          and not exercises.slide_of(prac("Practicals 9.3-9.5"), one) and not exercises.slide_of(prac("Practicals 10.1-10.5"), one)
          and not exercises.slide_of({"screens": [{"id": "s02", "kind": "slide", "title": "Practical 9.2 - measure"}]}, one))
    roomy = script()
    roomy["minutes_allocated"] += 15
    ex = exercises.found(c, 1)
    p2 = exercises.proposal(roomy, ex)[0]["add_screen"]
    _ch, w2 = cs.build_changes(roomy, exercises.proposal(roomy, ex))
    check("... with room in the allocation the slide takes the form's 15 minutes as practice, and the hours add up",
          p2.get("minutes") == 15 and "practice_minutes" not in p2 and cs.summary(w2)["practice_min"] - cs.summary(roomy)["practice_min"] == 15
          and not [p for p in cs.validate(w2) if "(L1)" in p] and cm is not None, (p2, cs.validate(w2)))
    rc = json.loads(json.dumps(SCREENS))
    mci = next(i for i, x in enumerate(rc) if x.get("opens") == "MC")
    rc.insert(mci, {"id": "s09", "kind": "slide", "recap": True, "title": "What to take away", "visual_kind": "none",
                    "text": "Five spaces.\nTwo barriers.", "minutes": 1})
    ch3 = exercises.proposal(script(screens=rc), ex)
    _ch, w3 = cs.build_changes(script(screens=rc), ch3)
    check("... placed before the recap that leads into the module check, never between them (L51; IGF M08 rebuild)",
          ch3[0].get("before") == "s09" and not [p for p in cs.validate(w3) if "L51" in p], (ch3[0].get("before"), cs.validate(w3)))


def seed_part(tmp):
    """2.63.3 (item 5 - the 2.63.2 full-course run: the quality gap to the hand-fixed original was its hand-fixed drawings,
    and a rebuild started from starter specs) - --init-build --seed-from <predecessor>: a slide whose words are unchanged
    starts from the drawing the predecessor's DECK shows (hand fixes included), not from a generic starter"""
    os.makedirs(os.path.join(tmp, "seedp"))
    pc, pmd = new_course(os.path.join(tmp, "seedp"), script())
    spec = {"size": [300, 200], "label": "A valve closes on a pipe.",
            "parts": [{"id": "F", "type": "pipe", "d": "M10 100 H290", "value": 1},
                      {"id": "V", "type": "valve", "x": 150, "y": 100, "value": 1, "label": "valve"}],
            "steps": [{"title": "The valve closes", "line": 2, "play": [["V", 0, 800]]}]}
    cs.save(os.path.join(pc, "working_claude", "figures", "M01", "valve.kit.json"), spec)
    bp = os.path.join(pc, "working_claude", "script", "M01.build.json")
    sheet = cs.load(bp)
    sheet["screens"]["s04"] = {"figure": "valve.kit.json", "dark": True, "declined_3d": "a flat drawing"}
    cs.save(bp, sheet)
    code, out = run(COMPILE, pc, "--module", "1")
    deck_p = os.path.join(pmd, "presentation", "index.html")
    page = io.open(deck_p, encoding="utf-8").read()
    io.open(deck_p, "w", encoding="utf-8").write(page.replace('"label":"valve"', '"label":"HAND FIXED valve"'))   # the hand fix
    os.makedirs(os.path.join(tmp, "seedn"))
    nc, nmd = new_course(os.path.join(tmp, "seedn"), script(), build=False)
    gate_fixture.open_gate(nc)
    code, out = run(COMPILE, nc, "--module", "1", "--init-build", "--seed-from", pc)
    new = cs.load(os.path.join(nc, "working_claude", "script", "M01.build.json"))["screens"].get("s04") or {}
    drawn = os.path.join(nc, "working_claude", "figures", "M01", "s04.kit.json")
    text = io.open(drawn, encoding="utf-8").read() if os.path.isfile(drawn) else ""
    check("2.63.3 --init-build --seed-from: an unchanged slide starts from the predecessor deck's hand-fixed drawing",
          code == 0 and "seeded from the predecessor" in out and new.get("figure") == "s04.kit.json" and "HAND FIXED valve" in text
          and new.get("_seeded") and new.get("dark") is True, (code, out[-500:], new, text[:200]))
    # 2.71.0 - a hand-made drawing (an .html scene, IGF M01 s05's 3D hull) is drawn by the predecessor module's own files:
    # they come with it - its sheet's styles / scripts / inline, copied and named - and the slide's class
    sys.path.insert(0, HERE)
    import compile_module as cm
    pfig = os.path.join(pc, "working_claude", "figures", "M01")
    io.open(os.path.join(pfig, "m01_s04_3d.html"), "w", encoding="utf-8").write('<div class="fill m01-3d" data-stage id="hull3d"></div>')
    io.open(os.path.join(pfig, "m01_defs.svg"), "w", encoding="utf-8").write("<svg><defs></defs></svg>")
    os.makedirs(os.path.join(pmd, "assets", "js"), exist_ok=True)
    io.open(os.path.join(pmd, "assets", "js", "m01_hull3d.js"), "w", encoding="utf-8").write("/* the scene */")
    io.open(os.path.join(pmd, "assets", "m01_figures.css"), "w", encoding="utf-8").write(".m01-3d{height:100%}")
    psheet = cs.load(bp)
    psheet.update(styles=["assets/m01_figures.css"], scripts=["assets/js/m01_hull3d.js", "assets/js/gone.js"], inline=["m01_defs.svg"])
    psheet["screens"]["s04"] = {"figure": "m01_s04_3d.html", "class": "m01-s04", "visual_kind": "model_3d"}
    # a module drawing (assets/fig, with its record) on a slide whose layout was fixed by hand with it
    os.makedirs(os.path.join(pmd, "assets", "fig"), exist_ok=True)
    io.open(os.path.join(pmd, "assets", "fig", "m01_ga.svg"), "w", encoding="utf-8").write("<svg viewBox='0 0 10 10'></svg>")
    cs.save(os.path.join(pmd, "assets", "fig", "_figure_meta.json"), {"m01_ga.svg": {"origin": "authored diagram", "shows": "the ship"}})
    io.open(os.path.join(pmd, "assets", "fig", "norecord.svg"), "w", encoding="utf-8").write("<svg></svg>")
    psheet["screens"]["s02"] = {"figure": "assets/fig/m01_ga.svg", "figure_first": True, "boxes": [1], "_note": "private"}
    cs.save(bp, psheet)
    io.open(deck_p, "w", encoding="utf-8").write(page.replace('id="kit-s04"', 'id="kit-gone"'))    # the deck holds no spec for it
    sheet2 = {"screens": {"s04": {"figure": "", "_2d": "x"}, "s02": {"figure": ""}}}
    script_ = cs.load(os.path.join(nc, "working_claude", "script", "M01.json"))
    figdir2, mdir2 = os.path.join(tmp, "seedn2", "figures"), os.path.join(tmp, "seedn2", "module01")
    os.makedirs(mdir2)
    got = cm.seed_figures(script_, sheet2, figdir2, pc, 1, mdir2)
    e = sheet2["screens"]["s04"]
    check("2.71.0 a seeded hand-made drawing brings the predecessor module's own files (styles, scripts, inline) and its slide's "
          "class; a file the predecessor does not have is not named",
          got.get("s04", "").endswith("m01_s04_3d.html") and e.get("figure") == "m01_s04_3d.html" and e.get("class") == "m01-s04"
          and "_2d" not in e
          and sheet2.get("scripts") == ["assets/js/m01_hull3d.js"] and sheet2.get("styles") == ["assets/m01_figures.css"]
          and sheet2.get("inline") == ["m01_defs.svg"]
          and os.path.isfile(os.path.join(mdir2, "assets", "js", "m01_hull3d.js"))
          and os.path.isfile(os.path.join(mdir2, "assets", "m01_figures.css")) and os.path.isfile(os.path.join(figdir2, "m01_defs.svg")),
          (got, sheet2))
    e2 = sheet2["screens"]["s02"]
    meta2 = os.path.join(mdir2, "assets", "fig", "_figure_meta.json")
    check("2.71.0 a picture the predecessor keeps in its module folder (assets/fig) comes with its record, and the slide keeps "
          "its whole hand-fixed entry (figure_first, boxes), never the private notes",
          "s02" in got and e2.get("figure") == "assets/fig/m01_ga.svg" and e2.get("figure_first") is True and e2.get("boxes") == [1]
          and "_note" not in e2 and os.path.isfile(os.path.join(mdir2, "assets", "fig", "m01_ga.svg"))
          and os.path.isfile(meta2) and "m01_ga.svg" in cs.load(meta2), (got, e2))
    check("... a picture with no record of where it came from is never carried (L58)",
          cm.carry_picture(pc, 1, mdir2, "assets/fig/norecord.svg") is False
          and not os.path.isfile(os.path.join(mdir2, "assets", "fig", "norecord.svg")))


def sme_figures_part(tmp):
    """2.63.2 (item 22): a drawing fixed by hand inside the deck (its section marked data-sme) is never silently undone by a
    rebuild - the IGF original's fixes lived only in its decks, its source specs in working_claude\\figures were not updated"""
    os.makedirs(os.path.join(tmp, "sme"))
    c, md = new_course(os.path.join(tmp, "sme"), script())
    spec = {"size": [300, 200], "label": "A valve closes on a pipe.",
            "parts": [{"id": "F", "type": "pipe", "d": "M10 100 H290", "value": 1},
                      {"id": "V", "type": "valve", "x": 150, "y": 100, "value": 1, "label": "valve </script>"}],
            "steps": [{"title": "The valve closes", "line": 2, "play": [["V", 0, 800], ["F", 0, 400]]}]}
    src = os.path.join(c, "working_claude", "figures", "M01", "valve.kit.json")
    cs.save(src, spec)
    bp = os.path.join(c, "working_claude", "script", "M01.build.json")
    sheet = cs.load(bp)
    sheet["screens"]["s04"] = {"figure": "valve.kit.json", "dark": True, "declined_3d": "the fixture's kit figure stands in for the scene"}
    cs.save(bp, sheet)
    code, out = run(COMPILE, c, "--module", "1")
    built = deck(md)
    tag = lambda page: (re.search(r'<script type="application/json" id="kit-s04">.*?</script>', section(page, "s04"), re.S) or [""])[0]
    check("item 22 setup: the fixture deck holds s04's kit spec inline", code in (0, 1) and tag(built), out)
    original = tag(built)
    fixed = dict(spec, label="Fixed by the instructor.", parts=spec["parts"] + [{"id": "W", "type": "text", "text": "Closed", "x": 20, "y": 20}])
    hand = '<script type="application/json" id="kit-s04">%s</script>' % json.dumps(
        fixed, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    dp = os.path.join(md, "presentation", "index.html")

    def write(page):
        io.open(dp, "w", encoding="utf-8", newline="\n").write(page)

    # without data-sme: as before - refused without --force, overwritten with it, and no import is offered
    write(built.replace(original, hand))
    code, out = run(COMPILE, c, "--module", "1")
    check("item 22: a hand-changed spec WITHOUT data-sme is refused as before (changed by hand) and offers no import",
          code == 2 and "changed by hand" in out and "--import-sme-figures" not in out and tag(deck(md)) == hand, out)
    code, out = run(COMPILE, c, "--module", "1", "--force")
    check("... and --force rebuilds it as before (the spec back to the source's)",
          code in (0, 1) and "--import-sme-figures" not in out and tag(deck(md)) == original, out)

    # with data-sme: the compile stops, names the slide and the command, and --force does not skip it
    marked = built.replace(original, hand)
    sec = section(marked, "s04")
    marked = marked.replace(sec, sec.replace("<section ", '<section data-sme="IGF review: the valve drawing" ', 1))
    check("item 22 setup: s04's section carries the mark", 'data-sme="IGF review: the valve drawing"' in section(marked, "s04"))
    write(marked)
    code, out = run(COMPILE, c, "--module", "1")
    check("item 22: a hand-changed spec with data-sme stops the compile (exit 2) and names the slide and the command",
          code == 2 and "s04" in out and "--import-sme-figures" in out and deck(md) == marked and cs.load(src) == spec, out)
    code, out = run(COMPILE, c, "--module", "1", "--force")
    check("... --force does not skip it: exit 2, the same slide and command named, the deck and the source spec untouched",
          code == 2 and "--force does not skip this" in out and "s04" in out and "--import-sme-figures" in out
          and deck(md) == marked and cs.load(src) == spec, out)
    code, out = run(COMPILE, c, "--module", "1", "--only", "tasks", "--force")
    check("... a compile that does not write the deck (--only tasks) is not stopped by it", code in (0, 1) and deck(md) == marked, out)

    # the import writes the deck's spec into the source (a person's decision), never the deck; then a compile builds it byte-identical
    code, out = run(COMPILE, c, "--module", "1", "--import-sme-figures")
    check("item 22: --import-sme-figures writes the deck's spec into the source spec file and leaves the deck as it is",
          code == 0 and "Imported s04" in out and cs.load(src) == fixed and deck(md) == marked, out)
    code, out = run(COMPILE, c, "--module", "1", "--import-sme-figures")
    check("... run again it has nothing to import", code == 0 and "Nothing to import" in out, out)
    code, out = run(COMPILE, c, "--module", "1", "--force")
    check("... and the compile then builds s04's inline spec byte-identical to the hand-fixed one (a label with </script> included)",
          code in (0, 1) and tag(deck(md)) == hand and "data-sme" not in section(deck(md), "s04"), out)


def layouts_part(tmp):
    """the task, case, number and compare slides draw what the script holds, and a picture where the slide is about a thing
    (SCMA M01/M02 owner walk, 2026-12-08)"""
    print("\n-- the task, case, number and compare slides")
    import compile_module as cm
    from PIL import Image
    md = os.path.join(tmp, "layouts", "module01")
    img = os.path.join(md, "assets", "img")
    os.makedirs(img)
    for name, size in (("board.jpg", (800, 600)), ("drive.jpg", (900, 600)), ("tester.jpg", (600, 800))):
        Image.new("RGB", size, (90, 110, 130)).save(os.path.join(img, name))
    cs.save(os.path.join(img, "_photo_meta.json"), {k: {"description": "A test photograph.", "source": "Novikontas"}
                                                    for k in ("board.jpg", "drive.jpg", "tester.jpg")})
    act = {"id": "a01", "kind": "activity", "title": "Isolate a feeder", "minutes": 46, "visual_kind": "photo_to_take",
           "visual": "The workshop LV isolation board with the lock-out kit.",
           "text": "1 Identify the feeder.\n2 Isolate, lock off and tag.\n3 Prove dead.",
           "roles": "Pairs: A isolates and issues, B checks and signs; swap halfway.",
           "safety": "Isolation board and proving unit only.", "report": "The checklist, signed by the instructor.",
           "observe": "Critical items: isolation and proving dead.",
           "criteria": [{"item": "Feeder identified", "critical": False}, {"item": "Own lock on the isolator", "critical": True},
                        {"item": "Detector proved before and after", "critical": True}]}
    sc = {"module": 1, "title": "T", "screens": [act]}
    pr = []
    h = cm.slide_html(sc, act, 3, 9, {"figure": "assets/img/board.jpg", "focus": [30, 70]}, md, None, "f", pr)
    check("task (M01 a01): the roles, the critical items that fail it, what to hand in and the safety line reach the slide",
          'data-layout="task"' in h and 'data-script-field="roles">A isolates and issues' in h
          and h.count('data-script-field="criteria"') == 2 and "Feeder identified" not in h
          and 'data-script-field="report"' in h and 'data-script-field="safety"' in h, h[:1500])
    check("task: the meta row has the time and the group; the photo still to take shows as a stand-in, and says so",
          "<dt>Time</dt>" in h and "<dt>Group</dt><dd>Pairs</dd>" in h
          and "<b>Stand-in.</b> Photo to take: The workshop LV isolation board" in h and 'class="pic photo keep"' in h, h[:1500])
    check("a build sheet's \"focus\": [x, y] places the photograph in its box on every screen", "object-position:30% 70%" in h, h[:1500])
    h = cm.slide_html(sc, dict(act, criteria=[]), 3, 9, {}, md, None, "f", [])
    check("task: no critical item - \"Done when\" from the observe field; no picture - the words take the slide",
          ">Done when:</b>" in h and 'data-script-field="observe"' in h and " solo" in h.split(">", 1)[0], h[:1200])
    crit = [{"item": "Own lock on the isolator, fitted by the worker himself", "critical": True, "short": "Own lock on"},
            {"item": "Detector proved before and after the test", "critical": True}]
    h = cm.slide_html(sc, dict(act, criteria=crit), 3, 9, {}, md, None, "f", [])
    check("task: a critical item shows by its \"short\" name when the writer gave one, else by its first words (SCMA M01 a01)",
          '<span data-script-field="criteria" data-i="0">Own lock on</span>' in h
          and '<span data-script-field="criteria" data-i="1">Detector proved</span>' in h and "fitted by the worker" not in h, h[:1800])

    # a case: the picture of the thing - its own, the one "picture_from" names (script or build sheet), or the slide it follows
    case = {"id": "s16", "kind": "slide", "title": "Decide: the noisy pump drive", "layout": "case", "minutes": 4,
            "text": "70 m screened motor cable\nOccasional over-current trips", "ask": "What is the first work?",
            "choices": "End the screen 360°\nEarth it halfway\nReplace the transmitter", "right": "A",
            "why": "Makers say so.\nOne whitepaper warns.\nThe victim."}
    build = {"screens": {"s15": {"figure": "assets/img/drive.jpg"}, "s10": {"figure": "assets/img/board.jpg"}, "s16": {}}}
    sc = {"module": 2, "title": "T", "screens": [case]}
    pr = []
    h = cm.slide_html(sc, case, 16, 27, {}, md, None, "f", pr, build=build, follows="s15")
    check("case with no picture of its own (M02 s16): the photograph of the slide it follows, beside the facts",
          'src="../assets/img/drive.jpg"' in h and 'data-layout="case"' in h and " side" in h.split(">", 1)[0]
          and not [x for x in pr if "case slide with no picture" in x], (pr, h[:800]))
    h = cm.slide_html(sc, dict(case, picture_from="s10"), 16, 27, {}, md, None, "f", [], build=build, follows="s15")
    check("case: the script's \"picture_from\" names the slide whose picture it shows", 'src="../assets/img/board.jpg"' in h, h[:600])
    h = cm.slide_html(sc, dict(case, picture_from="s15"), 16, 27, {"picture_from": "s10"}, md, None, "f", [], build=build)
    check("... and the build sheet's \"picture_from\" wins over the script's", 'src="../assets/img/board.jpg"' in h, h[:600])
    pr = []
    h = cm.slide_html(sc, case, 16, 27, {}, md, None, "f", pr, build=build, follows="t01")
    check("case with no picture and none to show: a problem, never a quiet text-only slide",
          any("case slide with no picture" in x for x in pr) and " solo" in h.split(">", 1)[0], pr)
    pr = []
    cm.slide_html(sc, case, 16, 27, {"picture_from": "s99"}, md, None, "f", pr, build=build)
    check("\"picture_from\" naming a slide with no picture is a problem", any('"picture_from": "s99"' in x for x in pr), pr)

    # M01 s14: the build sheet's "steps" drew the writer's number as two bullets
    num = {"id": "s14", "kind": "slide", "title": "The floor to remember", "layout": "number", "minutes": 3,
           "text": "1 MΩ at 500 V DC\nthe least a circuit above 50 V should show", "visual_kind": "photo"}
    h = cm.slide_html({"module": 1, "title": "T", "screens": [num]}, num, 12, 31,
                      {"figure": "assets/img/tester.jpg", "layout": "steps"}, md, None, "f", [])
    check("number (M01 s14): the writer's number is drawn, not the build sheet's steps - 1 MΩ big, the tester beside it",
          'data-layout="number"' in h and "1<small>MΩ</small>" in h and 'src="../assets/img/tester.jpg"' in h, h[:900])

    # M01 s02: a phone photo stored 800 x 600 with the camera's turn (EXIF 6) is shown 600 x 800 - its spots are in that width
    turned = Image.new("RGB", (800, 600), (90, 110, 130))
    ex = turned.getexif()
    ex[0x0112] = 6
    turned.save(os.path.join(img, "turned.jpg"), exif=ex)
    check("pins: the spots' width is the photo's as shown (the camera's turn applied), so the pins sit on their parts",
          cm.spot_width(md, "M01", "assets/img/turned.jpg") == 600, cm.spot_width(md, "M01", "assets/img/turned.jpg"))

    # a words-only slide is deliberate only with its reason, on the section for audit_compose.js
    plain = {"id": "s07", "kind": "slide", "title": "The rule", "minutes": 2, "text": "One.\nTwo."}
    h = cm.slide_html({"module": 1, "title": "T", "screens": [plain]}, plain, 7, 9,
                      {"text_only_why": "a definition read aloud"}, md, None, "f", [])
    check("the build sheet's \"text_only_why\" is on the slide's section (data-text-only-why)",
          'data-text-only-why="a definition read aloud"' in h.split(">", 1)[0], h[:400])
    h = cm.slide_html({"module": 1, "title": "T", "screens": [plain]}, plain, 7, 9, {}, md, None, "f", [])
    check("... and absent without one", "data-text-only-why" not in h, h[:400])

    # compare: 2-4 real things side by side
    cmp_ ={"id": "s05", "kind": "slide", "title": "Four level sensors", "layout": "compare", "minutes": 3, "text": ""}
    items = [{"figure": "assets/img/%s" % f, "name": n, "line": "One line."} for f, n in
             (("board.jpg", "Float"), ("drive.jpg", "Radar"), ("tester.jpg", "Capacitive"))]
    h = cm.slide_html({"module": 1, "title": "T", "screens": [cmp_]}, cmp_, 5, 9, {"items": items}, md, None, "f", [])
    check("compare: the build sheet's \"items\" - each a photo in its own shape, its name and one line",
          'data-layout="compare"' in h and h.count('class="col"') == 3 and "<h3 data-script-ignore>Radar</h3>" in h
          and h.count('class="pic photo keep') == 3 and h.count('class="pic photo keep fit"') == 1, h[:1200])      # the tall one (600 x 800) is fitted whole


def credit_part(tmp):
    """a web photo always yields its credit for the full-screen view; a generated picture has none"""
    print("\n-- the credit of a web photo, free or not")
    import compile_module as cm
    free = {"title": "Bunkering", "author": "Jane Doe (Wikimedia)", "source": "Wikimedia Commons", "licence": "CC BY-SA 4.0"}
    check("a freely licensed photo keeps its credit line as before",
          cm.credit_line(free) == "Photo: Bunkering · Jane Doe · Wikimedia Commons · CC BY-SA 4.0", cm.credit_line(free))
    web = {"title": "Gas valve unit", "author": "Acme Marine Ltd", "source": "acme.example/gvu"}
    check("a web photo with no free licence is credited to its owner",
          cm.credit_line(web) == "Photo: Gas valve unit · Acme Marine Ltd · acme.example/gvu · © Acme Marine Ltd", cm.credit_line(web))
    check("... an explicit owner wins", cm.credit_line({"owner": "Acme", "source": "acme.example"}) == "Photo: acme.example · © Acme",
          cm.credit_line({"owner": "Acme", "source": "acme.example"}))
    check("a record with nothing to credit gives none", cm.credit_line({"description": "a pump"}) == "")
    gen = {"generated": True, "source": "GENERATED", "author": "nano-banana"}
    check("a generated picture shows no credit", cm.credit_line(gen) == "")
    wc = {"rights_state": "WEB_CREDITED", "owner": "Acme Marine Ltd", "source": "acme.example/gvu", "title": "Gas valve unit"}
    check("a WEB_CREDITED photo with owner and source is placed, and its credit shows",
          cm.rights_usable(wc) and cm.credit_line(wc).endswith("© Acme Marine Ltd"), cm.credit_line(wc))
    check("a WEB_CREDITED photo with no owner or no source is refused",
          not cm.rights_usable({**wc, "owner": ""}) and not cm.rights_usable({**wc, "source": ""}))
    check("RIGHTS_REVIEW_REQUIRED is still refused", not cm.rights_usable({**wc, "rights_state": "RIGHTS_REVIEW_REQUIRED"}))
    mdir = os.path.join(tmp, "ai_note")
    os.makedirs(os.path.join(mdir, "assets", "img"))
    check("no generated picture, no note", cm.ai_picture_note(mdir) == "")
    io.open(os.path.join(mdir, "assets", "img", "_photo_meta.json"), "w", encoding="utf-8").write(json.dumps(
        {"a.jpg": free, "b.jpg": gen}))
    check("the build notes a generated picture for the human check, and only that one",
          "b.jpg" in cm.ai_picture_note(mdir) and "a.jpg" not in cm.ai_picture_note(mdir) and "ai-check" in cm.ai_picture_note(mdir),
          cm.ai_picture_note(mdir))


def main():
    tmp = tempfile.mkdtemp(prefix="compile_")
    try:
        credit_part(tmp)
        layouts_part(tmp)
        # ---- a clean build
        os.makedirs(os.path.join(tmp, "a"))
        c, md = new_course(os.path.join(tmp, "a"), script())
        code, out = run(COMPILE, c, "--module", "1")
        check("an approved script with every picture builds clean (exit 0)", code == 0, out)
        page = deck(md)
        code, out = run(MATCH, c, "--module", "1", "--part", "instructor")
        check("check_script_match --part instructor passes on the built deck", code == 0, out)
        check("the deck is marked as generated, from which script", "GENERATED by course-factory" in page and "M01.json" in page)
        check("one brand file, one deck stylesheet, one engine",
              '<link rel="stylesheet" href="../assets/tokens.css">' in page and '<link rel="stylesheet" href="../assets/deck.css">' in page
              and page.count("<script src=\"../assets/gb_") == 1 and '<script src="../assets/gb_deck.js"></script>' in page
              and not re.search(r"gb_(shell|compose|layouts|tokens|zoom|steps|fit|run)\.", page), page[:1500])
        check("design_system.py ships them with the module",
              all(os.path.isfile(os.path.join(md, "assets", x)) for x in ("tokens.css", "deck.css", "gb_deck.js", "inter-variable.ttf")))
        check("the deck's controls are there: next, back, overview, cue, fullscreen",
              all('id="%s"' % x in page for x in ("btnNext", "btnPrev", "btnGrid", "btnCue", "btnFull", "ovGrid", "cue", "startBtn")))
        check("the landing shows no keyboard-hint line (the owner: no \"→ / Space next · ← back ...\" under Start)",
              "landing-hint" not in page and "Space next" not in page)
        check("the Android Back hook is there", '<a class="gbt-topback" href="../START_HERE_EXTENDED.html" hidden>Back</a>' in page)
        tags = re.findall(r'<section class="slide[^"]*"[^>]*>', page)
        check("every slide names its layout (data-layout) and carries its cue",
              tags and all(re.search(r'data-layout="[\w-]+"', t) and "data-cue=" in t for t in tags), tags[:3])
        s01 = section(page, "s01")
        check("the photo's credit and what it shows go into the full-screen viewer, never as text on the slide",
              'data-about="A ship taking gas." data-credit="Photo: Jane Doe · Wikimedia Commons · CC BY-SA 4.0"' in s01
              and "Photo: Jane Doe" not in re.sub(r'data-credit="[^"]*"', "", s01), s01)
        check("figure hooks come from window.GB_HOOKS", "hooks: window.GB_HOOKS || {}" in page)
        check("the compile says which layouts the deck is built in", re.search(r"Layouts in M01: .*\(\d+ of 14\)", out) or
              re.search(r"Layouts in M01", run(COMPILE, c, "--module", "1", "--force")[1]))

        # ---- the same in, the same out
        code, out = run(COMPILE, c, "--module", "1")
        check("compiling again gives the same bytes", code == 0 and deck(md) == page, out)

        # ---- a hand edit is never overwritten
        io.open(os.path.join(md, "presentation", "index.html"), "a", encoding="utf-8").write("<!-- hand -->")
        code, out = run(COMPILE, c, "--module", "1")
        check("a deck changed by hand is not overwritten (exit 2)", code == 2 and deck(md).endswith("<!-- hand -->"), out)
        code, out = run(COMPILE, c, "--module", "1", "--force")
        check("--force overwrites it", code == 0 and deck(md) == page, out)

        # ---- a hand-built deck from before the compiler is protected too
        os.makedirs(os.path.join(tmp, "b"))
        c2, md2 = new_course(os.path.join(tmp, "b"), script())
        os.makedirs(os.path.join(md2, "presentation"))
        io.open(os.path.join(md2, "presentation", "index.html"), "w", encoding="utf-8").write("<html>hand-built</html>")
        code, out = run(COMPILE, c2, "--module", "1")
        check("a hand-built deck with no compile record is not overwritten", code == 2 and deck(md2) == "<html>hand-built</html>", out)

        # ---- not approved
        os.makedirs(os.path.join(tmp, "c"))
        c3, md3 = new_course(os.path.join(tmp, "c"), script(approved=False))
        code, out = run(COMPILE, c3, "--module", "1")
        check("an unapproved script builds nothing (exit 2)", code == 2 and not os.path.exists(os.path.join(md3, "presentation", "index.html")), out)
        code, out = run(COMPILE, c3, "--module", "1", "--draft")
        check("--draft builds a preview, marked, exit 1", code == 1 and "DRAFT - NOT APPROVED" in deck(md3), out)

        # ---- a changed word is still caught on a compiled deck
        p = os.path.join(md, "presentation", "index.html")
        io.open(p, "w", encoding="utf-8").write(page.replace("Mandatory since 2017.", "Mandatory since 2016."))
        code, out = run(MATCH, c, "--module", "1", "--part", "instructor")
        check("check_script_match still fails a changed word", code == 1 and "2016" in out, out)

        task_link_part(tmp)
        every_way_part(tmp)
        team_part(tmp)
        groups_part(tmp)
        language_part(tmp)
        foot_part(tmp)
        v2520_part(tmp)
        idea_starter_part(tmp)
        case_n2d_part(tmp)
        exercise_part(tmp)
        practical_part(tmp)
        sme_figures_part(tmp)
        seed_part(tmp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("\n%d passed, %d failed" % (len(PASS), len(FAIL)))
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
