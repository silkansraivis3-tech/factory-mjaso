#!/usr/bin/env python3
"""figure_plan.py - code chooses what a drawing slide gets, from the slide's own words, before the writer writes a figure:
one of the 2D forms (path, zones, steps, options, amounts, layers, timeline, cycle, tree, matrix, gantt, chart, screen, map),
a named scene, a custom figure (a planned drawing no form or scene fits: the factory draws it), a real photo, the task
screen, or no figure.
The writer then fills in only what the chosen form asks for (SPEC.md). --init-build writes the starter it returns.

    python figure_plan.py <module script.json>        prints each slide's choice and why
"""
from __future__ import annotations

import io
import json
import re
import sys

WRITES = {
    "path": "things (2-7, each a picture from the library, a name of 3 words or less), the links between them, and for "
            "each step what travels (go), stops (fail), breaks (cut) or is marked (mark, tag)",
    "zones": "the zones (2-4) and the things in each (up to 3), whether walls stand, and for each step where something "
             "starts (bug) and what is marked",
    "steps": "each action (2-7): a picture from the library, 4 words or less, and a reading when there is one",
    "options": "the options (2-3) with their pictures, and up to 3 qualities each rated 1-3 from the slide's own words",
    "amounts": "the measured points from the source and the axes' names and units; code works out every change",
    "layers": "the layers (2-6) from the bottom up, each a name, a short real example and a picture, and for each step "
              "what is built (show), what travels up or down (go) and what fails (fail)",
    "timeline": "the events (2-8) in order, each when it happened (14:20, 2026-03-02, Day 3) and a name of 3 words or less, "
                "and for each step how many are shown (upto) and which time between two to measure (gap)",
    "cycle": "the stages (3-6) in order, each a picture and a name, what repeats in the centre, and for each step the "
             "stage reached (at) or a whole round (round)",
    "tree": "the whole (root) and its parts (2-5), each with up to 4 parts of its own, a value from the source where "
            "the parts add up, and for each step how many levels show (show) and when code adds them up (sum)",
    "matrix": "the rows and columns (2-5 each) and either the words in each cell or the items placed in a cell (at), "
              "and for each step what appears (show), moves (move) or is lit (row, col, cell)",
    "gantt": "the tasks (2-8), each with its days and what it comes after; code works out the dates, the float and "
             "the critical path. For each step how many show (upto), the critical path (critical) and any delay",
    "chart": "2-4 measured series from the source, the axes' names and units and any limit, and for each step how "
             "many lines show (show) and which gap between two lines code measures (gap)",
    "screen": "the real screenshot or screen photo (img, credit) and its callouts (1-6), each where it is on the picture "
              "and a name, and for each step how many are lit (show)",
    "map": "the map (lng_ferry, or motor_ship for a motor ship's engine room and aft spaces) and its spots (2-8) in the order "
           "the slide names them: each a part of the map (lng_ferry: bunker, tank, tcs, prep, gvu, pipe, engine, vent; "
           "motor_ship: bridge, emergency, ecr, steering, engine, purifier, boiler, gensets), a name, and either a real photo from the module's assets (img, "
           "credit, box round the part) or what the photo still to take shows (take); for each step the spot it marks",
    "scene:pump_line": "the two tanks' names and levels, the parts on the line, and for each step whether the pump runs "
                       "and the valve is open",
    "scene:crossing": "the two ships' names and which step shows the bearing, the lights, the alteration",
    "scene:fuel_gas": "the parts to add (bunker, vent, detector), any names the course uses, the tank's level, and for each "
                      "step what flows (engine, bunker), a leak (tcs, engine), the shutdown (esd), the relief valve (vent)",
    "custom": "a custom figure for this slide (compile/GUIDE.md \"Custom figures\"): one self-contained offline file, "
              "working_claude\\figures\\MNN\\assets\\figures\\<slide>.html, named in the build sheet as \"custom_figure\" with "
              "\"why\" and \"why_text\"; its steps (data-custom-steps) light the slide's lines in their order and walk the "
              "drawing in its reading order; real things are pictures, never named boxes. A good one is offered to the kit "
              "as a new n2d form",
    "photo": "nothing: a real photograph shows it - the photo search takes it",
    "task": "nothing: the task screen is the activity",
    "none": "nothing: the slide's words carry it",
}


def lines_of(s):
    return [x.strip() for x in str(s.get("text") or "").split("\n") if x.strip()]


def _title_groups(title):
    parts = [p.strip() for p in re.split(r",| and | or ", str(title or "")) if p.strip()]
    return 2 <= len(parts) <= 4 and all(len(p.split()) <= 2 for p in parts)


def _choices(s, t):
    L = lines_of(s)
    yield (bool(re.search(r"\b(drag|sort|match) (each|the)\b", t)), "task",
           "The trainee drags and sorts on this slide: the task screen is the activity, and a drawing would give the answer away.")
    yield (bool(re.match(r"(true or false|who do you call|quiz|which one)", str(s.get("title") or ""), re.I)), "none",
           "A question slide: the vote and the reasons carry it. A drawing beside it would answer the question.")
    yield (bool(re.search(r"screenshot|screen ?shot|screen photo|photo of the screen", str(s.get("visual") or ""), re.I))
           or str(s.get("visual_kind") or "") in ("screenshot", "annotated_screen"), "screen",
           "A program's screen the trainee will use: the real screenshot, its parts numbered and lit one by one.")
    yield (bool(re.match(r"(a )?real photograph", str(s.get("visual") or ""), re.I))
           or str(s.get("visual_kind") or "") in ("photo", "annotated_photo", "photo_to_take"), "photo",
           "The trainee must recognise real equipment: a real photograph shows it, a drawing would not.")
    yield (bool(re.search(r"\b(lng|gas[- ]fuell?ed|fuel gas|gas valve unit|gvu|tank connection space|bunkering station|vent mast)\b", t)
                and re.search(r"\bwhere\b[^.\n]{0,40}\b(is|are|sits?|stands?|located)\b|general arrangement|side elevation|"
                              r"\blocation of\b", t)
                and not re.search(r"\b(flows?|leak\w*|shut ?down|esd|bleed\w*)\b", t)), "map",
           "Where each part sits on the ship, and how it looks: the ship drawn once as the map, each number opening the "
           "part's real photo, or the photo still to take.")
    yield (bool(re.search(r"\b(lng|fuel gas|gas valve unit|gvu|tank connection space|vaporiser|vaporizer|gas supply)\b", t)
                and re.search(r"\b(flow|flows|path|supply|feeds?|leak|shut ?down|esd|bleed|vent|bunker\w*)\b", t)), "scene:fuel_gas",
           "Gas fuel moving from the tank to the engine, and what stops it: the scene shows the flow and the valves, which a camera cannot.")
    yield (bool(re.search(r"\b(pump|discharge valve|suction)\b", t) and re.search(r"\b(start|flow|pressure)\b", t)), "scene:pump_line",
           "A machine and what flows through it: the scene shows the insides moving, which a camera cannot.")
    yield (bool(re.search(r"\b(crossing|give way|give-way|stand-on|risk of collision)\b", t)), "scene:crossing",
           "Two ships moving and the rule between them: geometry only a drawing can show.")
    yield (str(s.get("visual_kind") or "").startswith("chart")
           and bool(re.search(r"\b(curves?|graphs?|trends?|plotted|lines? over)\b", str(s.get("visual") or ""), re.I)), "chart",
           "Measured lines over time compared: drawn to scale with a legend, and code measures the gap between two.")
    yield (bool(re.search(r"worked example|procedure|entry steps", str(s.get("title") or ""), re.I))
           or sum(1 for x in L if " | " in x) >= 3, "steps",
           "An order of actions: one action at a time, each a picture, the done ones ticked.")
    yield (bool(re.search(r"\bgantt|critical path|\bfloat\b|\bmilestones?\b", t)
                or re.search(r"\bschedule\b", t) and re.search(r"\btasks?\b", t)), "gantt",
           "Tasks over time and what waits for what: bars on a calendar; code works out the dates, the float and the critical path.")
    yield (bool(re.search(r"earned value|s-curve|planned value|actual cost|planned (?:vs|versus|and) actual|\bbaseline\b", t)), "chart",
           "Several measured lines over time compared: drawn to scale with a legend, and code measures the gap between two.")
    yield (bool(re.search(r"timeline|chronolog|hour by hour|day by day|what happened when|history of", str(s.get("title") or ""), re.I))
           or sum(1 for x in L if re.match(r"^(\d{1,2}:\d{2}|\d{4}-\d{2}-\d{2}|(day|week|month) \d+|\d{1,2} (jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)|(19|20)\d\d)\b", x, re.I)) >= 3,
           "timeline", "Events in time: marks on a time axis, shown one by one, and code measures the time between two.")
    m = re.findall(r"\b\d+(?:[.,]\d+)?\s?(?:hpa|bar|%|°c|kn|nm|m|t|h|kw|kv|v|a)\b", t)
    yield (len(m) >= 4, "amounts", "Numbers that change: drawn to scale, and code measures the change.")
    yield (bool(re.search(r"\bmatrix|\braci\b|likelihood|heat ?map|access rights|who can (?:read|see|change|open)", t)), "matrix",
           "Two scales crossed: a grid whose cells say where each thing stands, or who does what.")
    yield (bool(re.search(r"\bcycle\b|life ?cycle|\bloop\b|\brepeats\b|plan[ ,-]+do[ ,-]+check|\bpdca\b|round again", t)), "cycle",
           "Stages that come round again: a loop, walked one stage at a time.")
    yield (bool(re.search(r"breakdown|\bwbs\b|hierarch|organi[sz]ation chart|\borg chart|\bfolders?\b|made up of|consists of|divided into|split into", t)),
           "tree", "A whole and its parts: a tree of up to three levels, and code adds the parts up.")
    yield (bool(re.search(r"\blayers?\b|\bstack\b|\bosi\b|tcp/ip|rests on|built on|on top of", t)), "layers",
           "Things that rest on each other: a stack, where a fault below stops everything above.")
    yield (bool(re.search(r"apart|segregat|segment|separat|isolat", str(s.get("title") or ""), re.I)), "zones",
           "Things kept apart: the zones, the walls between them, and what a wall stops.")
    yield (_title_groups(s.get("title")), "zones",
           "Two to four named groups: each a zone with real examples in it, so the difference is seen, not read.")
    yield (bool(re.search(r"\bfault|stops sending|\bdown\b|\bdark\b|broken", t)
                and re.search(r"\b(switch|link|network|cable|gyro|sensor|firewall|pipe|line|circuit|breaker)\b", t)), "path",
           "Something fails in a system: code works out who is cut off from where it fails or breaks.")
    yield (sum(1 for x in L if re.match(r"^[^:]{2,40}(\([^)]*\))?:\s", x)) >= 2
           and bool(re.search(r"long|short|quick|slow|cheap|wide|near|far|more|less", str(s.get("text") or ""), re.I)), "options",
           "Two or three choices weighed: rated side by side, and raced on the quality that decides.")
    yield (len(re.findall(r"\b(send|sends|feed|feeds|gather|gathers|travel|travels|route|link|cable|passes|go|goes|join|joins|"
                          r"flows?|supplies|from [a-z]+ to)\b", t)) >= 1, "path",
           "Something travels between real things: the path shows each thing and what moves along.")


# the planned visuals that ask for a drawing: when no form or scene fits one, the factory draws it as a custom figure
DRAWN = {"technical_drawing": "mechanism", "schematic": "mechanism", "cutaway": "mechanism", "interactive_diagram": "mechanism",
         "chart": "quantity-change", "comparison": "comparison", "step_animation": "sequence", "flow_animation": "sequence",
         "process_animation": "sequence"}


def kind_of(s):
    m = re.match(r"\s*([a-z0-9_]+)", str(s.get("visual_kind") or "").lower())
    return m.group(1) if m else ""


def choose(s):
    """-> {"form", "why", "writes"} for one script screen"""
    t = " ".join(str(s.get(k) or "") for k in ("title", "text", "visual")).lower()
    for hit, form, why in _choices(s, t):
        if hit:
            return {"form": form, "why": why, "writes": WRITES[form]}
    k = kind_of(s)
    if k in DRAWN:
        what = str(s.get("visual") or "").split(". ")[0].strip().rstrip(".")
        return {"form": "custom", "writes": WRITES["custom"],
                "why": "The slide plans a %s%s and no n2d form or scene fits it, so the factory draws it: a custom figure "
                       "whose reason is likely \"%s\"." % (k.replace("_", " "), (" (" + what + ")") if what else "", DRAWN[k])}
    return {"form": "none", "why": "The slide's words carry it: no figure teaches more here.", "writes": WRITES["none"]}


def kit_candidates(screens):
    """-> {visual kind: [slide ids]} where two or more slides need a custom figure of one kind: drawn the same way twice,
    it should be made once as a new n2d form (SPEC.md) and every course can use it"""
    out = {}
    for s in screens:
        if s.get("kind", "slide") == "slide" and choose(s)["form"] == "custom":
            out.setdefault(kind_of(s), []).append(s.get("id"))
    return {k: v for k, v in out.items() if len(v) >= 2}


def starter(s, choice=None):
    """the spec the writer starts from: the form and one step per line of the slide; what only the writer can give is
    named in "_todo" (the compile refuses the figure until it is gone). None for a photo, a task or no figure."""
    c = choice or choose(s)
    form = c["form"]
    if form in ("photo", "task", "none", "custom"):
        return None
    say = str(s.get("visual") or s.get("title") or "").split(". ")[0].strip().rstrip(".") + "."
    steps = [{"line": i} for i in range(1, len(lines_of(s)) + 1)] or [{"line": 1}]
    spec = {"form": form, "say": say}
    if form.startswith("scene:"):
        spec = {"form": "scene", "scene": form.split(":")[1], "say": say}
    if form == "path":
        spec.update(things=[], links=[])
    elif form == "zones":
        spec.update(zones=[])
    elif form == "steps":
        steps = [dict(x, **{"is": "", "do": ""}) for x in steps]
    elif form == "options":
        spec.update(options=[], qualities=[])
    elif form == "amounts":
        spec.update(x={"name": "", "unit": ""}, y={"name": "", "unit": ""}, series=[])
    elif form == "chart":
        spec.update(x={"name": "", "unit": ""}, y={"name": "", "unit": ""}, series=[])
    elif form == "layers":
        spec.update(layers=[])
    elif form == "timeline":
        spec.update(events=[])
    elif form == "cycle":
        spec.update(stages=[])
    elif form == "tree":
        spec.update(root={"name": "", "parts": []})
    elif form == "matrix":
        spec.update(rows=[], cols=[])
    elif form == "gantt":
        spec.update(tasks=[])
    elif form == "screen":
        spec.update(img="", credit="", callouts=[])
    elif form == "map":
        spec.update(map="lng_ferry", spots=[])
    elif form == "scene:pump_line":
        spec.update({"from": {"name": "", "level": 0.8}, "to": {"name": "", "level": 0.2}, "parts": ["pump", "gauge", "valve"]})
    elif form == "scene:fuel_gas":
        spec.update(parts=["vent", "detector"], level=0.6)
    elif form == "scene:crossing":
        spec.update(own={"name": "Own ship"}, other={"name": "Other ship"})
    spec["steps"] = steps
    # one step a line, in the slide's order: the figure is walked in its reading order as the lines are read
    spec["_todo"] = (c["writes"] + ". The steps walk the figure in its reading order (start to end, left to right, top to "
                     "bottom) as the slide's lines are read; a step that goes back says why in \"back\" - SPEC.md, then "
                     "delete \"_todo\"")
    return spec


def main(argv):
    if not argv:
        print(__doc__)
        return 2
    script = json.load(io.open(argv[0], encoding="utf-8"))
    for s in script.get("screens", []):
        if s.get("kind") == "slide" and (s.get("visual_kind") or "none") != "none":
            c = choose(s)
            print("%-5s %-16s %s" % (s.get("id"), c["form"], c["why"]))
    for k, ids in kit_candidates(script.get("screens", [])).items():
        print("NEW FORM? %d slides need a custom %s figure (%s): if they draw the same kind of thing, make it once as a new "
              "n2d form (SPEC.md) instead of %d custom figures" % (len(ids), k.replace("_", " "), ", ".join(ids), len(ids)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
