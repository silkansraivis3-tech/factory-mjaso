#!/usr/bin/env python3
"""test_old_kit.py - every new drawing is n2d, never the older figure kit (sNN.kit.json).

SCMA, 2026-12-09: module agents drew an engine's HT cooling loop and a curve chart with the older kit, because the
writer's and builder's guides still sent plant figures there and --init-build still wrote .kit.json starters. Here:
the pre-check stops the build on a .kit.json figure (a slide's or a question's) and names the n2d form to draw it in;
"legacy_kit": "<why>" (on the entry or at the sheet's top) keeps an older course's figure as a note; --init-build writes
n2d starters for plant too; n2d has the plant things a cooling loop needs; and no writer or builder guide sends a new
figure to the older kit.

    python test_old_kit.py
"""
from __future__ import annotations

import io
import json
import os
import re
import sys
import tempfile

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
SKILLS = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
PLUGIN = os.path.dirname(SKILLS)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(SKILLS, "course-factory", "scripts"))
sys.path.insert(0, os.path.join(SKILLS, "course-visuals", "n2d", "scripts"))
import compile_module as cm  # noqa: E402
import n2d_check  # noqa: E402
import precheck  # noqa: E402

FAILS = []


def check(what, ok, detail=""):
    print(("PASS  " if ok else "FAIL  ") + what + ("" if ok else "   -> %s" % (detail,)))
    if not ok:
        FAILS.append(what)


CURVES = {"id": "s19", "kind": "slide", "visual_kind": "chart", "title": "Worked example: the polarization index",
          "visual": "Two insulation-resistance curves over 10 minutes.", "text": "Motor A rises.\nMotor B falls."}
LOOP = {"id": "s07", "kind": "slide", "visual_kind": "schematic", "title": "The HT cooling water loop",
        "visual": "The engine's HT cooling circuit.",
        "text": "The pump sends the water through the engine.\nThe thermostatic valve feeds part of it to the cooler.\n"
                "The water returns to the pump."}
QUESTION = {"id": "q04", "kind": "self-check", "mechanic": "read_instrument"}
SCRIPT = {"module": 1, "screens": [LOOP, CURVES, QUESTION]}
SPECS = {"s19.kit.json": {"parts": [{"type": "curve_chart", "id": "c"}, {"type": "text", "id": "t"}], "steps": []},
         "s07.kit.json": {"parts": [{"type": "pump", "id": "p"}, {"type": "pipe", "id": "l"}, {"type": "valve", "id": "v"}],
                          "steps": []},
         "q04.kit.json": {"parts": [{"type": "gauge", "id": "g"}, {"type": "readout", "id": "r"}], "steps": []}}


def refusal():
    figdir = tempfile.mkdtemp(prefix="old_kit_")
    for name, spec in SPECS.items():
        io.open(os.path.join(figdir, name), "w", encoding="utf-8").write(json.dumps(spec))
    sheet = {"screens": {"s07": {"figure": "s07.kit.json"}, "s19": {"figure": "s19.kit.json"}, "q04": {"figure": "q04.kit.json"},
                         "s08": {"figure": "s08.n2d.json"}, "s09": {"figure": "assets/img/pump.jpg"}}}
    must, notes = precheck.old_kit(SCRIPT, sheet, figdir)
    line = {sid: next((m for m in must if "(%s.kit.json)" % sid in m), "") for sid in ("s07", "s19", "q04")}
    check("a new .kit.json figure stops the build: 'old 2D kit: draw it with n2d (form ...)' - each of the three",
          len(must) == 3 and all("old 2D kit: draw it with n2d (form " in x for x in line.values()), must)
    check("... a curve chart is told to be an n2d chart, and its file's n2d name", "(form chart" in line["s19"]
          and "s19.n2d.json" in line["s19"], line["s19"])
    check("... a plant loop is told to be an n2d cycle (the form figure_plan.py picks from the slide's words)",
          "(form cycle" in line["s07"], line["s07"])
    check("... a question's instrument is told to be a real photograph with areas", "real photograph" in line["q04"], line["q04"])
    check("... each says how an older course keeps one: \"legacy_kit\"", all('"legacy_kit"' in x for x in line.values()))
    check("... an n2d figure and a photograph are never refused", not any("s08" in x or "s09" in x for x in must), must)
    sheet["screens"]["s19"]["legacy_kit"] = "IGF Basic 2026-10: built and signed with the older kit"
    must, notes = precheck.old_kit(SCRIPT, sheet, figdir)
    check("\"legacy_kit\": \"<why>\" on an entry keeps that figure - a note, not a stop",
          not any("s19" in x for x in must) and len(must) == 2 and any("s19 s19.kit.json" in n for n in notes), (must, notes))
    sheet["legacy_kit"] = "an older course: its figures were drawn with the older kit"
    must, notes = precheck.old_kit(SCRIPT, sheet, figdir)
    check("... once at the sheet's top, every figure of that older module", must == [] and "3 drawing(s)" in notes[0], (must, notes))
    sheet = {"screens": {"s07": {"figure": "s07.kit.json", "legacy_kit": "  "}}}
    must, _ = precheck.old_kit(SCRIPT, sheet, figdir)
    check("... an empty reason keeps nothing", len(must) == 1, must)


def in_the_build():
    """the pre-check the build runs (precheck.check) carries the refusal, a rebuild too"""
    import test_compile_module as tc
    tmp = tempfile.mkdtemp(prefix="old_kit_c_")
    c, md = tc.new_course(tmp, tc.script(screens=tc.SCREENS))
    figdir = os.path.join(c, "working_claude", "figures", "M01")
    os.makedirs(figdir, exist_ok=True)
    io.open(os.path.join(figdir, "s02.kit.json"), "w", encoding="utf-8").write(json.dumps(SPECS["s07.kit.json"]))
    tc.build_of(c, lambda b: b["screens"].update({"s02": {"figure": "s02.kit.json"}}))
    for rebuild in (False, True):
        must, _ = precheck.check(c, 1, rebuild=rebuild)
        check("precheck.check stops a module on its .kit.json figure%s" % (" - a rebuild too" if rebuild else ""),
              any("old 2D kit: draw it with n2d" in x and "s02.kit.json" in x for x in must), must)


def starters():
    """--init-build's starters: n2d for plant, never a .kit.json"""
    screens, out = {"s07": {}, "s19": {}, "s20": {}}, {}
    script = {"module": 1, "screens": [LOOP, CURVES, dict(LOOP, id="s20")]}
    cm.starter_figures(script, screens, tempfile.mkdtemp(prefix="old_kit_s_"), out=out, fallback={"s20"})
    named = [str(e.get(k) or "") for e in screens.values() for k in ("figure", "_2d")]
    check("--init-build writes no .kit.json starter - the plant loop, the curve chart and a 3D slide's 2D fallback are n2d",
          not any(".kit.json" in n for n in named) and {sid: sp.get("form") for sid, sp in out.items()}
          == {"s07": "cycle", "s19": "chart", "s20": "cycle"}, (screens, {k: v.get("form") for k, v in out.items()}))


def plant_things():
    """what agents drew with the older kit has an n2d form and the things it needs"""
    for word in ("engine", "diesel engine", "cooler", "HT cooler", "heat exchanger", "three-way valve", "thermostatic valve",
                 "pump", "cooling pump", "valve", "tank", "expansion tank"):
        check("n2d draws a plant thing: %s" % word, n2d_check.known(word))
    loop = {"form": "cycle", "say": "The HT water goes round the engine and back.", "centre": "HT water",
            "stages": [{"id": "p", "is": "cooling pump", "name": "HT pump"}, {"id": "e", "is": "diesel engine", "name": "Engine"},
                       {"id": "v", "is": "thermostatic valve", "name": "Thermostatic valve"}, {"id": "c", "is": "ht cooler", "name": "HT cooler"}],
            "steps": [{"line": 1, "at": "e"}, {"line": 2, "at": "v"}, {"line": 3, "at": "c"}, {"line": 3, "round": True}]}
    line = {"form": "path", "say": "The water goes from the engine through the valve and the cooler to the pump.",
            "things": [{"id": "e", "is": "engine", "name": "Engine"}, {"id": "v", "is": "three-way valve", "name": "Three-way valve"},
                       {"id": "c", "is": "cooler", "name": "HT cooler"}, {"id": "p", "is": "pump", "name": "HT pump"}],
            "links": ["e>v>c>p", "v>p:Bypass"], "steps": [{"line": 1, "go": "e>v"}, {"line": 2, "go": "v>c>p"}, {"line": 3, "go": "v>p"}]}
    curves = {"form": "chart", "say": "Motor A's resistance rises; motor B's falls.", "x": {"name": "Time", "unit": "min"},
              "y": {"name": "Resistance", "unit": "MΩ"},
              "series": [{"id": "a", "name": "Motor A", "short": "A", "pts": [[0, 100], [1, 180], [10, 420]]},
                         {"id": "b", "name": "Motor B", "short": "B", "pts": [[0, 100], [1, 95], [10, 80]]}],
              "steps": [{"line": 1, "show": 1}, {"line": 2, "show": 2}]}
    for name, spec in (("a cooling loop as a cycle", loop), ("a cooling line with its bypass as a path", line),
                       ("two measured curves as a chart", curves)):
        probs = n2d_check.check(spec)
        check("n2d draws %s (n2d_check clean)" % name, not probs, probs)


# the guides a writer or a builder reads to draw a figure: none may send a NEW figure to the older kit
GUIDES = ["course-factory/script/GUIDE.md", "course-factory/compile/GUIDE.md", "course-factory/compile/BUILDER_CARD.md",
          "course-factory/SKILL.md", "course-visuals/SKILL.md", "course-visuals/decide/GUIDE.md", "course-visuals/n2d/SPEC.md"]
OLD_KIT = re.compile(r"\.kit\.json|kit[/\\]SPEC\.md|kit[/\\]CATALOGUE\.md|kit[/\\]PARTS\.md|figure[- ]kit\b", re.I)
LEGACY = re.compile(r"\bolder\b|\blegacy\b|\brefus", re.I)


def blocks(text):
    """a guide cut into what is read together: a list item, a table row, a paragraph"""
    out, cur = [], []
    for ln in text.splitlines():
        if not ln.strip() or re.match(r"\s*(?:[-*] |\d+\s|\|)", ln) or ln.startswith("#"):
            if cur:
                out.append("\n".join(cur))
            cur = [ln] if ln.strip() else []
        else:
            cur.append(ln)
    if cur:
        out.append("\n".join(cur))
    return out


def guides():
    agents = os.path.join(PLUGIN, "agents")
    files = [os.path.join(SKILLS, g) for g in GUIDES]
    files += [os.path.join(agents, f) for f in sorted(os.listdir(agents)) if f.endswith(".md")] if os.path.isdir(agents) else []
    bad = []
    for p in files:
        if not os.path.isfile(p):
            continue
        for b in blocks(io.open(p, encoding="utf-8").read()):
            if OLD_KIT.search(b) and not LEGACY.search(b):
                bad.append("%s: %s" % (os.path.relpath(p, PLUGIN), b.strip()[:160]))
    check("no writer or builder guide sends a new figure to the older kit: every passage naming .kit.json / kit/SPEC.md / "
          "the figure kit says it is for an older course, or refused", not bad, "\n      " + "\n      ".join(bad))
    route = {g: io.open(os.path.join(SKILLS, g), encoding="utf-8").read() for g in
             ("course-factory/script/GUIDE.md", "course-visuals/SKILL.md", "course-visuals/n2d/SPEC.md")}
    check("... and the writer's guide, the visuals skill and n2d's SPEC send a ship's plant to n2d",
          all(re.search(r"plant included|ship's plant included|, ship's plant included", t) for t in route.values()),
          [g for g, t in route.items() if "plant included" not in t])


def main():
    refusal()
    in_the_build()
    starters()
    plant_things()
    guides()
    print("\n" + ("ALL PASS" if not FAILS else "%d FAILED" % len(FAILS)))
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
