#!/usr/bin/env python3
"""test_figure_said.py - a drawing that already says every line of its slide is shown alone; one that says only some
keeps all its lines. The script's words never change: the lines go to the instructor's notes and the words check
(check_script_match.py) finds them there.

    python -I test_figure_said.py
"""
from __future__ import annotations

import io
import json
import os
import subprocess
import sys
import tempfile

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import compile_module as cm  # noqa: E402
import figure_said as fs  # noqa: E402

cs = cm.cs
MATCH = os.path.join(HERE, "..", "..", "scripts", "check_script_match.py")
FAILS = []


def check(what, ok, detail=""):
    print("  %s  %s%s" % ("ok  " if ok else "FAIL", what, "" if ok else "  -> %s" % str(detail)[:600]))
    if not ok:
        FAILS.append(what)


# Gas Basic M02 s08: five terms with their meanings, as a tree and as lines
TEXT = ("State | solid, liquid or vapour\nBoiling point | cryogenic cargo: carried at or near it\nLiquid density | mass per volume\n"
        "Vapour density | relative to air\nFlashpoint | lowest temperature, flammable vapour")
SLIDE = {"id": "s08", "kind": "slide", "title": "Five terms for describing a cargo", "layout": "figure-stage", "visual_kind": "chart",
         "text": TEXT, "notes": "Say: five terms in plain words.", "minutes": 3}


def tree(leaves):
    names = [("st", "State", "tank"), ("bp", "Boiling point", "dial_gauge"), ("ld", "Liquid density", "pump"),
             ("vd", "Vapour density", "wind"), ("fp", "Flashpoint", "detector")]
    return {"form": "tree", "say": "A cargo is described by five terms.",
            "root": {"name": "Cargo terms", "is": "document", "parts": [
                {"id": i, "name": n, "is": t, "parts": [{"name": x} for x in leaves[k]]} for k, (i, n, t) in enumerate(names)]},
            "steps": [{"line": k, "show": 3, "mark": i} for k, (i, _, _) in enumerate(names, 1)]}


SAYS_ALL = tree([["Solid, liquid, vapour"], ["Cryogenic cargo", "Carried near it"], ["Mass per volume"], ["Relative to air"],
                 ["Lowest temperature", "Flammable vapour"]])
SAYS_SOME = tree([["Solid, liquid, vapour"], ["Carried near it"], ["Mass per volume"], ["Relative to air"], ["Lowest temperature"]])


def build(spec, b=None, s=SLIDE):
    figdir = tempfile.mkdtemp(prefix="said_")
    io.open(os.path.join(figdir, "s08.n2d.json"), "w", encoding="utf-8").write(json.dumps(spec))
    probs = []
    sc = {"module": 2, "title": "T", "screens": [s]}
    page = cm.slide_html(sc, s, 11, 21, dict({"figure": "s08.n2d.json"}, **(b or {})), figdir, figdir, "f", probs)
    return page, probs


def words_check(page, s=SLIDE):
    """check_script_match.py on a one-slide module whose deck is this slide"""
    tmp = tempfile.mkdtemp(prefix="said_match_")
    c = os.path.join(tmp, "course")
    sdir = os.path.join(c, "working_claude", "script")
    md = os.path.join(c, "modules", "module02")
    os.makedirs(sdir)
    os.makedirs(md)
    sc = {"module": 2, "title": "T", "course_language": "English", "operator_language": "en", "minutes_allocated": 3,
          "status": "draft", "screens": [s]}
    sc.update(status="approved", approved_hash=cs.content_hash(sc), approved_by="Test")
    cs.save(os.path.join(sdir, "M02.json"), sc)
    io.open(os.path.join(md, "index.html"), "w", encoding="utf-8").write("<html><body>%s</body></html>" % page)
    p = subprocess.run([sys.executable, MATCH, c, "--module", "2", "--module-dir", md, "--part", "instructor"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    return p.returncode, p.stdout + p.stderr


def main():
    lines = cs.lines_of(TEXT)
    print("-- when a line is carried")
    check("each line is carried by the one part that says it whole (term on the part, point in its leaves)",
          fs.carried(lines, SAYS_ALL) == ["State", "Boiling point", "Liquid density", "Vapour density", "Flashpoint"],
          fs.carried(lines, SAYS_ALL))
    check("a figure with shorter leaves says only some lines (M02 s08 as built: 'cryogenic cargo' and 'flammable vapour' missing)",
          fs.carried(lines, SAYS_SOME) == ["State", None, "Liquid density", "Vapour density", None], fs.carried(lines, SAYS_SOME))
    check("a line's point in another part's leaves is not carried", fs.carried(["Liquid density | relative to air"], SAYS_ALL) == [None])
    check("a part's leaves' own leaves, the root's grandchildren, are not the root's words",
          fs.carried(["Cargo terms | mass per volume"], SAYS_ALL) == [None])
    check("a line with no term is carried only by a part it names whole",
          fs.carried(["Vapour density is relative to air", "Mass relative to air"], SAYS_ALL) == ["Vapour density", None])
    num = {"form": "tree", "root": {"name": "LNG", "parts": [{"name": "Boils 162 °C"}]}}
    check("a number keeps its sign and a unit sign must be there too: -162 °C is not 162 °C, 162 % is not 162 °C",
          fs.carried(["LNG | boils at -162 °C", "LNG | boils at 162 %"], num) == [None, None]
          and fs.carried(["LNG | boils at 162 °C"], num) == ["LNG"])
    check("the picture's own word (\"is\") is not a label", fs.carried(["Source | tank"], {"form": "tree", "root": {
        "name": "Source", "is": "tank", "parts": [{"name": "Pipe"}]}}) == [None])
    check("a step's tag is not a label", fs.carried(["Pump | runs dry"], {"form": "path", "things": [{"id": "p", "name": "Pump"}],
                                                                       "steps": [{"line": 1, "tag": {"p": "Runs dry"}}]}) == [None])

    print("\n-- the slide as built")
    page, probs = build(SAYS_ALL)
    sec = page.split(">", 1)[0]
    check("a drawing that says every line: the slide is the drawing alone, large - no lines, no words column",
          'data-layout="figure-stage"' in sec and 'data-lines="figure"' in sec and 'data-script-field="text"' not in page
          and 'class="words"' not in page and 'data-n2d="#n2-s08"' in page and not probs, (probs, page[:1500]))
    check("... and every approved line is in the instructor's notes, word for word",
          all(cm.html.escape(x, quote=True) in sec for x in lines), sec[:1200])
    probs2 = []
    cm.n2d_built(page, SLIDE, probs2, "M02 s08")
    check("... its steps still name the approved lines (the figure-words check passes)", probs2 == [], probs2)
    code, out = words_check(page)
    check("... and check_script_match passes: the words are the approved ones, found in the notes", code == 0, out[-800:])

    page, probs = build(SAYS_SOME)
    check("a drawing that says only some lines: every line stays on the slide, as its legend",
          'data-lines=' not in page.split(">", 1)[0] and page.count('data-script-field="text"') == 5 and '<ol class="legend">' in page,
          page[:1500])
    code, out = words_check(page)
    check("... and check_script_match passes on it as before", code == 0, out[-800:])

    page, _ = build(SAYS_ALL, {"keep_lines": True})
    check("the build sheet's \"keep_lines\": true keeps the lines on screen", page.count('data-script-field="text"') == 5, page[:800])
    page, _ = build(SAYS_ALL, s=dict(SLIDE, layout="steps"))
    check("a drawing beside its lines (steps) that says every line is drawn alone too",
          'data-layout="figure-stage"' in page.split(">", 1)[0] and 'data-script-field="text"' not in page, page[:800])
    page, _ = build(SAYS_ALL, s=dict(SLIDE, ask="Which term tells you whether a leak sinks?", reveal="Vapour density."))
    check("a question and its answer stay on the slide beside the drawing alone",
          'data-script-field="ask"' in page and 'data-script-field="reveal"' in page and 'data-script-field="text"' not in page, page[:1500])
    code, out = words_check(page, dict(SLIDE, ask="Which term tells you whether a leak sinks?", reveal="Vapour density."))
    check("... and its words check passes", code == 0, out[-800:])
    page, _ = build(SAYS_ALL, s=dict(SLIDE, layout="table"))
    check("a table the writer chose keeps its rows", 'data-layout="table"' in page.split(">", 1)[0] and 'data-script-field="text"' in page,
          page[:800])

    print("\n%s" % ("all passed" if not FAILS else "%d failed" % len(FAILS)))
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
