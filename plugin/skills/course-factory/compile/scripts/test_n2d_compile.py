#!/usr/bin/env python3
"""test_n2d_compile.py - the compiler and the 2D kit for new courses (course-visuals/n2d): a .n2d.json figure goes into
the page as it is, with the module's system ("world") joined in; a spec the check refuses, or a starter not yet written
("_todo"), fails the build with the reason; --init-build lets code choose each drawing slide's figure and writes the
starter, or says why the slide gets a photo, the task screen or no figure.

    python -I test_n2d_compile.py
"""
from __future__ import annotations

import io
import json
import os
import sys
import tempfile

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import compile_module as cm  # noqa: E402

FAILS = []


def check(what, ok, detail=""):
    print("  %s  %s%s" % ("ok  " if ok else "FAIL", what, "" if ok else "  -> %s" % str(detail)[:500]))
    if not ok:
        FAILS.append(what)


SLIDE = {"id": "s14", "kind": "slide", "title": "Engine data: from sensor to shore", "visual_kind": "flow_animation",
         "text": "Sensors send readings to controllers.\nThe alarm system gathers them.\nRemote monitoring sends them ashore."}
SPEC = {"form": "path", "world": "engine", "say": "A reading travels from the sensor to the office ashore.",
        "steps": [{"line": 1, "go": "s>a"}, {"line": 3, "go": "a>o", "tag": {"o": "Maker or company"}}]}
WORLDS = {"engine": {"things": [{"id": "s", "is": "sensor", "name": "Sensor"}, {"id": "a", "is": "screen", "name": "Alarm system"},
                                {"id": "o", "is": "office", "name": "Office ashore"}], "links": ["s>a>o"]}}


MAP_SLIDE = {"id": "s04", "kind": "slide", "title": "Where the fuel system sits", "visual_kind": "schematic",
             "text": "The bunkering station: LNG comes on board.\nThe gas valve unit: the last valves before the engine."}


def test_map():
    """a map figure: its photos are real ones from the module's assets with their records, and the photos it
    still waits for go on PHOTOS_TO_TAKE.md"""
    mdir = tempfile.mkdtemp(prefix="map_")
    os.makedirs(os.path.join(mdir, "assets", "img"))
    for f in ("bunker.jpg", "gvu_ai.jpg"):
        io.open(os.path.join(mdir, "assets", "img", f), "wb").write(b"jpg")
    io.open(os.path.join(mdir, "assets", "img", "_photo_meta.json"), "w", encoding="utf-8").write(json.dumps(
        {"bunker.jpg": {"credit": "Tholme, CC BY-SA 4.0", "license": "CC BY-SA 4.0"},
         "gvu_ai.jpg": {"credit": "generated", "generated_by": "nano-banana"}}))
    photo = {"at": "bunker", "name": "Bunkering station", "img": "assets/img/bunker.jpg", "credit": "Tholme, CC BY-SA 4.0",
             "box": [0.5, 0.5, 0.8, 0.8]}
    take = {"at": "gvu", "name": "Gas valve unit", "take": "The enclosure door and its signs"}
    spec = {"form": "map", "map": "lng_ferry", "say": "Where the fuel system sits.", "spots": [photo, take],
            "steps": [{"line": 1, "mark": 1}, {"line": 2, "mark": 2}]}
    probs = []
    page = cm.n2d_figure(json.dumps(spec), MAP_SLIDE, probs, "M01 s04", None, mdir)
    check("a map with a real photo and a photo to take builds", not probs and 'data-n2d="#n2-s04"' in page, probs)
    check("... and its photo to take is listed for PHOTOS_TO_TAKE.md",
          cm.map_takes(page) == [("Gas valve unit", "The enclosure door and its signs")], cm.map_takes(page))
    probs = []
    ai = dict(take, img="assets/img/gvu_ai.jpg", credit="generated", box=[0, 0, 1, 1])
    ai.pop("take")
    cm.n2d_figure(json.dumps(dict(spec, spots=[photo, ai])), MAP_SLIDE, probs, "M01 s04", None, mdir)
    check("a generated picture of a part is allowed - the build notes it for the human check, never a refusal",
          not probs and "gvu_ai.jpg" in cm.ai_picture_note(mdir), (probs, cm.ai_picture_note(mdir)))
    probs = []
    gone = dict(photo, img="assets/img/nowhere.jpg")
    cm.n2d_figure(json.dumps(dict(spec, spots=[gone, take])), MAP_SLIDE, probs, "M01 s04", None, mdir)
    check("a photo that is not in the module is refused", any("not in the module" in p for p in probs), probs)


def main():
    figdir = tempfile.mkdtemp(prefix="n2d_")
    io.open(os.path.join(figdir, "worlds.n2d.json"), "w", encoding="utf-8").write(json.dumps(WORLDS))
    probs = []
    page = cm.n2d_figure(json.dumps(SPEC), SLIDE, probs, "M03 s14", figdir)
    check("a written figure builds", not probs and 'data-n2d="#n2-s14"' in page, probs)
    data = json.loads(page.split('id="n2-s14">')[1].split("</script>")[0].replace("<\\/", "</"))
    check("the module's system is joined in", len(data["things"]) == 3 and "world" not in data, data)
    probs = []
    bad = dict(SPEC, steps=[{"line": 1, "tag": {"o": "The maker or the company ashore reads every reading"}}])
    got = cm.n2d_figure(json.dumps(bad), SLIDE, probs, "M03 s14", figdir)
    check("a refused figure fails the build with the reason",
          any("tag" in p and "SPEC.md" in p and "build stops" in p for p in probs), probs)
    check("... and never vanishes: its slot shows the refusal (IT M06 s05, s11 lost their figures)",
          "n2d-refused" in got and "2D figure refused" in got and "data-n2d" not in got, got)
    probs = []
    shuffled = dict(SPEC, steps=[{"line": 2}, {"line": 1}])
    cm.n2d_figure(json.dumps(shuffled), SLIDE, probs, "M03 s14", figdir)
    check("lines lit out of order are refused, naming \"order\": \"shuffled\"", any('"order": "shuffled"' in p for p in probs), probs)
    probs = []
    page = cm.n2d_figure(json.dumps(dict(shuffled, order="shuffled")), SLIDE, probs, "M03 s14", figdir)
    check("... declared shuffled (a put-in-order slide), the figure builds", not probs and 'data-n2d="#n2-s14"' in page, probs)
    probs = []
    cm.n2d_figure(json.dumps(dict(SPEC, steps=[{"line": 7}])), SLIDE, probs, "M03 s14", figdir)
    check("a step naming a line the slide has not fails", any("line 7" in p for p in probs), probs)
    probs = []
    walked = dict(SLIDE, text="One sentence the template shows above the points.", points="First\nSecond\nThird")
    cm.n2d_figure(json.dumps(dict(SPEC, steps=[{"line": 1}, {"line": 2}, {"line": 3}])), walked, probs, "M03 s14", figdir)
    check("a slide that walks its points is not held to its text's one line (Gas Basic M01 s07: the compile wanted 4 steps, "
          "the spec check allowed 1)", not any("not one of the slide's" in p for p in probs), probs)
    probs = []
    cm.n2d_figure(json.dumps(dict(SPEC, _todo="things")), SLIDE, probs, "M03 s14", figdir)
    check("a starter not yet written fails", any("still the starter" in p for p in probs), probs)
    test_map()

    out, entry = {}, {}
    cm.n2d_starter(SLIDE, entry, figdir, out)
    check("--init-build: code chose a path and named its starter", entry.get("figure") == "s14.n2d.json" and out["s14"]["form"] == "path"
          and len(out["s14"]["steps"]) == 3 and out["s14"].get("_todo") and entry.get("_brief", "").startswith("path"), (entry, out))
    out, entry = {}, {}
    cm.n2d_starter({"id": "s17", "kind": "slide", "title": "True or false: a VPN makes the link faster", "text": "A VPN encrypts."}, entry, figdir, out)
    check("--init-build: a question slide gets no figure, and says why", not out and entry.get("no_figure") and "figure" not in entry, entry)
    out, entry = {}, {"figure": "s14.svg"}
    cm.n2d_starter(SLIDE, entry, figdir, out)
    check("--init-build never replaces a figure the sheet names", entry == {"figure": "s14.svg"} and not out, entry)

    # the figure against the slide AS BUILT (IT M01 s05, s11, s14): the template put the lines in parts, a list, a table
    def built(spec, body, attrs=""):
        return ('<section class="slide" id="s14"%s>%s<div data-n2d="#n2-s14"></div><script type="application/json" id="n2-s14">%s</script></section>'
                % (attrs, body, json.dumps(spec)))
    zone = {"form": "zones", "say": "Two systems.", "zones": [{"id": "gp", "name": "General-purpose OS", "things": [{"is": "pc", "name": "Office PC"}]},
                                                             {"id": "ded", "name": "Dedicated OS", "things": [{"is": "controller", "name": "Controller"}]}],
            "steps": [{"line": 1}, {"line": 2, "mark": "gp"}, {"line": 3, "mark": "ded"}]}
    parts = ('<div class="lt-part on"><p data-i="1">An operating system runs the computer.</p><ul><li data-i="2">General-purpose OS | an office PC</li></ul></div>'
             '<div class="lt-part"><p data-i="3">Dedicated OS | built into one machine</p></div>')
    probs = []
    cm.n2d_built(built(zone, parts), SLIDE, probs, "M01 s14")
    check("a figure whose steps meet the built lines, parts included, builds clean", not probs, probs)
    probs = []
    cm.n2d_built(built(dict(zone, steps=zone["steps"] + [{"line": 4, "mark": ["gp", "ded"]}]),
                       parts + '<div class="lt-part"><p data-i="4">Updates | patches and other changes</p></div>'), SLIDE, probs, "M01 s14")
    check("a step marking things its line shares no word with fails the build, naming the slide", len(probs) == 1 and "M01 s14" in probs[0]
          and "shares no word" in probs[0], probs)
    probs = []
    cm.n2d_built(built(zone, '<ul class="lt-points"><li data-k="0">On board</li><li data-k="1">Shore</li></ul>'), SLIDE, probs, "M01 s14")
    check("a template that draws its own stops and no numbered lines fails: the lines are not there and the stops differ from the steps",
          any("does not have" in p for p in probs) and any("2 stops" in p and "3 steps" in p for p in probs), probs)
    probs = []
    cm.n2d_built(built(dict(zone, steps=[{"line": 1}, {"line": 2, "mark": "gp"}]), parts), SLIDE, probs, "M01 s14")
    check("a line no step lights fails (Next would stop on it with the figure standing still)",
          len(probs) == 1 and "lit by no step" in probs[0], probs)

    claim = ('<p data-k="0">A claim.</p><div class="answer" data-k="1"><p data-i="1">Zero is 4 mA.</p><p data-i="2">A cut drops it.</p>'
             '<p data-i="3">0 mA means failed.</p></div>')
    probs = []
    cm.n2d_built(built(dict(zone, steps=[{"line": 1}, {"line": 2}, {"line": 3}]), claim), SLIDE, probs, "M05 s07")
    check("a template's own marks (a claim, then its answer) are not counted against steps when the slide has numbered lines",
          not probs, probs)
    one = {"form": "path", "say": "A CPU.", "things": [{"id": "cpu", "is": "controller", "name": "CPU"}, {"id": "io", "is": "controller", "name": "I/O card"}],
           "links": ["cpu>io"], "steps": [{"line": 1, "mark": "cpu"}, {"line": 1, "fail": "io", "tag": {"io": "Not configured"}}]}
    probs = []
    cm.n2d_built(built(one, '<p data-i="1">The new CPU is in RUN.</p>'), SLIDE, probs, "M05 s25")
    check("on a one-line slide the later steps may mark what the line does not name", not probs, probs)
    probs = []
    cm.n2d_built(built(dict(one, steps=[{"line": 1, "fail": "io", "tag": {"io": "Not configured"}}, {"line": 1, "mark": "cpu"}]),
                       '<p data-i="1">The new CPU is in RUN.</p>'), SLIDE, probs, "M05 s25")
    check("... but the first step is still held to its line", len(probs) == 1 and "shares no word" in probs[0], probs)

    for f in cm.N2D_FILES:
        check("ships %s" % f, os.path.isfile(os.path.join(cm.SKILLS, "course-visuals", "n2d", f)))
    print("\n%s" % ("ALL PASS" if not FAILS else "FAILED: %d - %s" % (len(FAILS), "; ".join(FAILS))))
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
