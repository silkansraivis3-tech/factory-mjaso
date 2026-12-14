"""A task slide drawn in a browser at four screens: the lead lines (what the set is, how it works) are plain, not numbered;
only the list of what the set covers is numbered; the gaps inside a list are equal; the gap between the lead and the list is
one fixed, larger gap; no list is stretched to fill the slide.
Run: python -I test_task_slide_rhythm.py. Before the fix both lists were numbered from 01 and the lead's two lines were
pushed to the top and the foot of a stretched list (Gas Basic M01 t01)."""
import os
import re
import sys
import tempfile

from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import deck_render as dr  # noqa: E402

UI = os.path.join(HERE, "..", "..", "..", "course-module-ui", "templates")
SIZES = [(1024, 768), (1280, 720), (1280, 800), (1920, 1080)]
LEAD = ["Three short tasks on the ships you have just seen.", "Work alone on your tablet; the answers show when you tap Check."]
BEFORE = ["Name a ship's type from how it keeps the cargo liquid", "Tell what belongs on an LPG ship and what does not",
          "Name the features that say an LEG ship"]
MEASURE = """() => {
  const R = e => e.getBoundingClientRect();
  const w = document.querySelector('.L-task .words');
  const lead = [...w.querySelectorAll(':scope>.intro')], ol = [...w.querySelectorAll(':scope>ol.steps')];
  const gaps = els => els.slice(1).map((e, i) => R(e).top - R(els[i]).bottom);
  const li = ol[0] ? [...ol[0].children] : [];
  return {leadN: lead.length, ols: ol.length, leadMarks: lead.map(e => getComputedStyle(e, '::before').content),
          leadGaps: gaps(lead), listGaps: gaps(li), between: lead.length && ol[0] ? R(ol[0]).top - R(lead[lead.length - 1]).bottom : 0,
          liH: li.map(e => R(e).height), olH: ol[0] ? R(ol[0]).height : 0, slideH: R(document.querySelector('.slide')).height,
          liTops: li.map(e => R(e).top), olBottom: ol[0] ? R(ol[0]).bottom : 0, liBottom: li.length ? R(li[li.length - 1]).bottom : 0};
}"""


def page():
    c = {"attrs": {"id": "t01", "data-title": "SC1", "data-cue": "Say: x.", "data-kind": "Task"}, "title": "Self-check 1",
         "label": "Task", "place": "M01 · SC1", "n": 1, "kind": "task-slide", "layout": "task",
         "lines": list(enumerate(LEAD, 1)), "field": "text", "words": 20,
         "task": {"code": "SC1", "code_shown": False, "meta": ["4 min"], "before": BEFORE, "pic": "", "tablet": True}}
    out = dr.render(c)[0]
    out = out.replace('class="slide ', 'class="slide active ', 1)
    css = "".join(open(os.path.join(UI, f), encoding="utf-8").read() for f in ("tokens.css", "deck.css"))
    path = os.path.join(tempfile.mkdtemp(), "t.html")
    open(path, "w", encoding="utf-8").write('<!doctype html><meta charset="utf-8"><style>%s</style><main id="stage">%s</main>' % (css, out))
    return path


def main():
    bad = []
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page()
        for w, h in SIZES:
            pg.set_viewport_size({"width": w, "height": h})
            pg.goto("file:///" + page().replace("\\", "/"))
            m = pg.evaluate(MEASURE)
            tag = "%dx%d" % (w, h)
            if m["leadN"] != 2 or m["ols"] != 1:
                bad.append("%s: want two plain lead lines and one list, got %s lead, %s lists" % (tag, m["leadN"], m["ols"]))
                continue
            if any(x not in ("none", "normal") for x in m["leadMarks"]):
                bad.append("%s: the lead is numbered %s" % (tag, m["leadMarks"]))
            gl = m["leadGaps"] + m["listGaps"]
            if max(gl) - min(gl) > 4:
                bad.append("%s: gaps inside a list differ: lead %s list %s" % (tag, m["leadGaps"], m["listGaps"]))
            if m["between"] < max(gl) + 6:
                bad.append("%s: the gap lead-to-list %.1f is not clearly larger than %s" % (tag, m["between"], gl))
            if m["olBottom"] - m["liBottom"] > 4 or m["olH"] > sum(m["liH"]) + sum(m["listGaps"]) + 4:
                bad.append("%s: the list is stretched (list %.0f px, its items %.0f)" % (tag, m["olH"], sum(m["liH"])))
        b.close()
    for x in bad:
        print("  FAIL  " + x)
    print("\n%s" % ("%d failed" % len(bad) if bad else "all four screens ok"))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
