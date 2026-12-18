# -*- coding: utf-8 -*-
"""test_deck_alignment - the deck's columns, answer rows, number and task band line up the same on every slide
(gas basic M02 s02/s05/s09, M07 s05, M08 s09/s18).

    python test_deck_alignment.py

Draws real slides with deck_render.py in the real tokens.css and deck.css, in headless Chrome or Edge at 1024x768, 1280x720,
1280x800 and 1920x1080, light and dark, and measures them:
  compare  2, 3 and 4 columns with unequal words: every .col .lab starts at one height (within 1 px), right under the photo
           (no empty band), the photos share their tops and feet, nothing spills past the columns or the slide
  answer   labelled, unlabelled, long-labelled and mixed rows (and the check-mark row): every .rt starts at one x (1 px)
  case     the revealed answer is set larger than the body and sits in the middle of the room under the question
  number   the title, the value and its lines stack from the top with one small gap - no blank band above the value
  task     the "fails if missed" band and the safety line are near the steps' size, their labels 16 px or more, with
           room round them, and the words column still does not scroll
Skips, and says so, when no Chrome or Edge is installed.
"""
from __future__ import annotations

import base64
import json
import os
import re
import shutil
import sys
import tempfile
from html import unescape
from pathlib import Path

HERE = Path(__file__).resolve().parent
SKILLS = HERE.parents[2]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(SKILLS / "course-factory" / "compile" / "scripts"))
from test_audit_drawing import browser, browser_slots  # noqa: E402
import deck_render as dr  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
PASS, FAIL = [], []
UI = Path(os.environ.get("DECK_UI") or SKILLS / "course-module-ui" / "templates")      # DECK_UI: another copy of the two css files, for a before / after
SIZES = ((1024, 768), (1280, 720), (1280, 800), (1920, 1080))


def check(name, ok, detail=""):
    (PASS if ok else FAIL).append(name)
    print(("  ok    " if ok else "  FAIL  ") + name + (("  -> " + str(detail)[:700]) if detail and not ok else ""))


def photo(w, h, hue):
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d"><rect width="%d" height="%d" fill="hsl(%d,40%%,55%%)"/>'
           '<circle cx="%d" cy="%d" r="%d" fill="hsl(%d,40%%,35%%)"/></svg>' % (w, h, w, h, hue, w // 2, h // 2, h // 4, hue))
    return '<img src="data:image/svg+xml;base64,%s" alt="">' % base64.b64encode(svg.encode()).decode()


def lines(*xs):
    return list(enumerate(xs, 1))


def slide(sid, **kw):
    c = {"attrs": {"id": sid, "data-title": "T", "data-cue": "Say: the cue.", "data-kind": "Theory"},
         "title": "Two portable sets on every gas ship", "label": "Theory", "place": "M02 · 5 / 19", "n": 5, "kind": "slide",
         "lines": [], "field": "text", "words": 0}
    c.update(kw)
    if "lines" in kw and "words" not in kw:
        c["words"] = sum(dr.wc(x) for _, x in kw["lines"]) + dr.wc(kw.get("ask") or "") + sum(dr.wc(x) for x in (kw.get("reveal_lines") or []) + (kw.get("options") or []) + (kw.get("why_lines") or [])[:1])
    return c


def tiles(n, unequal=True):
    spec = [("Gas detector", "Reads one gas, in percent of the lower flammable limit, at the sensor head."),
            ("Oxygen meter", ""),
            ("Explosimeter with a long name that wraps onto a second line", "Short."),
            ("Tank", "A fixed instrument in the cargo control room reading all the tanks.")]
    return [{"img": photo(800, 600, 200 + 40 * i), "caption": c if unequal else "Name %d" % i,
             "line": l if unequal else "One line", "aspect": 1.33} for i, (c, l) in enumerate(spec[:n])]


REVEAL = ["Ethylene oxide: toxic and flammable.",
          "Acetaldehyde: tank inerted.",
          "Cargo information sheet: kept in the office.",
          "The technical name, with its components."]


def slides():
    out = []
    for n in (2, 3, 4):
        out.append(("compare", dr.render(slide("cmp%d" % n, layout="compare", tiles=tiles(n), lines=[], title="Four instruments"))[0]))
    out.append(("compare", dr.render(slide("cmpq", layout="compare", tiles=tiles(3), lines=[], ask="Which one reads oxygen?",
                                           reveal_lines=["Oxygen meter - it reads percent of oxygen by volume."]))[0]))
    case = dict(layout="case", fig=photo(800, 600, 30), is_photo=True, aspect=1.33, dark=False,
                lines=lines("Carried in bulk", "At minus 104 degrees"), ask="What must the plan start from?")
    for key, rev in (("mixed", REVEAL), ("labelled", REVEAL[:3]), ("plain", ["The technical name, with its components.",
                                                                           "The cargo's temperature and pressure."]),
                     ("one", REVEAL[3:])):
        out.append(("case", dr.render(slide("case_" + key, reveal_lines=rev, reveal=" ".join(rev), **case))[0]))
    out.append(("case", dr.render(slide("case_opts", layout="case", fig=photo(800, 600, 30), is_photo=True, aspect=1.33,
                                        lines=lines("Carried in bulk"), ask="Which applies?",
                                        options=["The first", "The second", "The third"], correct=1,
                                        why_lines=["No.", "Yes - the second one is right.", "No."],
                                        reveal_lines=REVEAL[:1], reveal=REVEAL[0]))[0]))
    out.append(("case", dr.render(slide("case_solo", layout="case", lines=lines("Carried in bulk"), ask="What first?",
                                        reveal_lines=REVEAL[:3], reveal=" ".join(REVEAL[:3])))[0]))
    out.append(("case", dr.render(slide("case_claim", layout="case", fig=photo(800, 600, 30), is_photo=True, aspect=1.33,
                                        claim="A gas tanker carries only true liquefied gases.", claim_is=False,
                                        lines=lines(*REVEAL[:2])))[0]))
    for key, ls, fig in (("pic", lines("2 portable sets", "One for oxygen, one for flammable gas."), True),
                         ("three", lines("2 portable sets", "One for oxygen, one for flammable gas.", "Checked before every cargo."), True),
                         ("solo", lines("2 portable sets", "One for oxygen, one for flammable gas."), False)):
        extra = dict(fig=photo(800, 600, 90), is_photo=True, aspect=1.33) if fig else {}
        out.append(("number", dr.render(slide("num_" + key, layout="number", lines=ls, **extra))[0]))
    fails = [(0, "Oxygen is tested first, before any flammable gas reading is taken", "Oxygen first"),
             (1, "The whole needle movement is observed", "Whole needle movement"), (2, "The pump is leak-tested", "Pump leak-tested")]
    task = {"code": "A04", "code_shown": True, "meta": [("time", "20 min"), ("group", "Pairs"), ("where", "Cargo control room")],
            "pic": photo(800, 600, 150), "aspect": 1.33, "fails": fails, "report": "Readings in the log",
            "safety": "Only the instructor's certified test gas and fresh air"}
    steps = lines("Test two drums with the real instruments.", "Switch on the explosimeter and wait for its self-test to finish.",
                  "Check the oxygen meter in fresh air and write the reading down.",
                  "Draw a sample from drum one and read both instruments.", "Repeat on drum two and compare the two sets of readings.")
    out.append(("task", dr.render(slide("task_a", layout="task", kind="task-slide", task=task, lines=steps, label="Task",
                                        side="right", share="half"))[0]))
    task2 = dict(task, pic=None, fails=None, done="Both drums are read and the readings agree.")
    out.append(("task", dr.render(slide("task_b", layout="task", kind="task-slide", task=task2, lines=steps, label="Task"))[0]))
    # a full activity sheet: long link steps, a done line of two sentences' length, roles, safety and a hand-in, beside a narrow picture
    full = dict(task, code_shown=False, meta=[("time", "40 min"), ("group", "Pairs")], fails=None,
                done="Each link names a property, a hazard and a control from the slides, and each pair's own link points to a figure on the ship's unit.",
                report="The pair's own link, with the figure or part of the ship's unit that it rests on.",
                roles="Pairs: one draws the link on the wall map, one reads the source line that backs it.",
                safety="Paper and wall map only: no powder is discharged and no valve or lever is moved.")
    full_steps = lines("Draw three columns on the wall map: property, hazard, control.",
                       "Link: powder cools very little - hot metal can re-ignite the fire - stay on guard and eliminate the source of spillage.",
                       "Link for the hose: strong recoil - the operator can lose balance or the hose - run the hose out in full and put a second person on it.",
                       "Link for the pool: a jet into the spilled pool spreads the liquid and its vapours - sweep the whole fire area and keep the jet off the pool.",
                       "Link for a released unit: not ready - purge and recharge before it goes back in service.",
                       "Add one link from this ship's own powder unit and defend it to the room.")
    out.append(("task", dr.render(slide("task_full", layout="task", kind="task-slide", task=full, lines=full_steps, label="Activity",
                                        side="right", share="third"))[0]))
    return out


PROBE = r"""<script>
function box(e) { return e.getBoundingClientRect(); }
function spread(xs) { return xs.length ? Math.round((Math.max.apply(null, xs) - Math.min.apply(null, xs)) * 10) / 10 : 0; }
function fs(e) { return parseFloat(getComputedStyle(e).fontSize); }
function ink(e) { var g = document.createRange(); g.selectNodeContents(e); return g.getBoundingClientRect(); }
function measure(s, kind) {
  var r = {slide: s.scrollHeight - s.clientHeight, slideW: s.scrollWidth - s.clientWidth}, q = function (x) { return [].slice.call(s.querySelectorAll(x)); };
  if (kind === "compare") {
    var labs = q(".col .lab"), pics = q(".col .pic"), cols = s.querySelector(".cols"), cb = box(cols), n = labs.length;
    r.n = n; r.labTop = spread(labs.map(function (x) { return box(x).top; }));
    r.picTop = spread(pics.map(function (x) { return box(x).top; })); r.picBot = spread(pics.map(function (x) { return box(x).bottom; }));
    r.band = Math.round(Math.max.apply(null, labs.map(function (x, i) { return box(x).top - box(pics[i]).bottom; })) * 10) / 10;
    r.spill = Math.round(Math.max.apply(null, labs.map(function (x) { return box(x).bottom - cb.bottom; })) * 10) / 10;
    r.picH = Math.round(box(pics[0]).height); r.labH = Math.round(Math.max.apply(null, labs.map(function (x) { return box(x).height; })));
    var w = s.querySelector(".words"); if (w) r.words = Math.round((box(w).top - Math.max.apply(null, labs.map(function (x) { return box(x).bottom; }))) * 10) / 10;
  } else if (kind === "case") {
    var rts = q(".answer .rt"), rls = q(".answer .rl"), a = s.querySelector(".answer"), w2 = s.querySelector(".words"), rvs = q(".answer .rv");
    r.rows = rts.length; r.rtLeft = spread(rts.map(function (x) { return box(x).left; }));
    r.rlLeft = spread(rls.map(function (x) { return box(x).left; }));
    r.words = w2.scrollHeight - w2.clientHeight; r.rtFs = rts.length ? fs(rts[0]) : 0; r.bodyFs = fs(w2);
    if (a && rvs.length) {
      var ab = box(a), top = ab.top, bot = box(w2).bottom, first = box(rvs[0]).top, last = box(rvs[rvs.length - 1]).bottom;
      r.fill = s.classList.contains("solo") ? 0 : Math.round(((first + last) / 2 - (top + bot) / 2) * 10) / 10;
      r.room = Math.round(bot - top);
    }
    r.solo = s.classList.contains("solo"); r.why = !!s.querySelector(".answer.why");
  } else if (kind === "number") {
    var h = s.querySelector("h2"), big = s.querySelector(".big"), ws = s.querySelector(".words"), kids = [].slice.call(ws.children).filter(function (x) { return box(x).height > 0; });
    r.top = Math.round((box(big).top - box(h).bottom) * 10) / 10;
    r.gaps = kids.slice(1).map(function (x, i) { return Math.round((box(x).top - box(kids[i]).bottom) * 10) / 10; });
    r.foot = Math.round((box(ws).bottom - box(kids[kids.length - 1]).bottom) * 10) / 10; r.words = ws.scrollHeight - ws.clientHeight;
  } else if (kind === "task") {
    var ws2 = s.querySelector(".words"), st = s.querySelector("ol.steps li"), tb = s.querySelector(".tband"), sf = s.querySelector(".safety");
    r.words = ws2.scrollHeight - ws2.clientHeight; r.stepFs = fs(st);
    if (tb) { r.bandFs = fs(tb); r.bandLab = fs(tb.querySelector("b")); r.bandPad = parseFloat(getComputedStyle(tb).paddingTop) / fs(tb);
      r.bandLines = Math.round(ink(tb.querySelector("p")).height / (fs(tb) * 1.3)); }
    if (sf) { r.safeFs = fs(sf); r.safeLab = fs(sf.querySelector("b")); r.safePad = parseFloat(getComputedStyle(sf).paddingTop) / fs(sf);
      var prev = tb || sf.previousElementSibling; r.safeGap = Math.round((box(sf).top - box(prev).bottom) * 10) / 10; }
    r.foot = Math.round((box(ws2).bottom - box(sf || tb).bottom) * 10) / 10;
    r.cut = Math.max.apply(null, [0].concat(q(".words .steps li, .words .tband p, .words .safety, .words .roles").map(function (x) { return x.scrollHeight - x.clientHeight; })));
  }
  return r;
}
window.addEventListener("load", function () {
  (document.fonts ? document.fonts.ready : Promise.resolve()).then(function () { setTimeout(function () {
    var out = [], all = [].slice.call(document.querySelectorAll(".slide")), only = location.hash.slice(1);
    all.forEach(function (s) { s.classList.remove("active"); });
    if (only) { document.getElementById(only).classList.add("active"); return; }
    all.forEach(function (s) {
      var was = s.classList.contains("dark");
      ["light", "dark"].forEach(function (scheme) {
        s.classList.toggle("dark", scheme === "dark"); s.classList.add("active");
        var m = measure(s, s.getAttribute("data-probe")); m.id = s.id; m.kind = s.getAttribute("data-probe"); m.scheme = scheme;
        m.vw = innerWidth; m.vh = innerHeight; out.push(m); s.classList.remove("active");
      });
      s.classList.toggle("dark", was);
    });
    document.getElementById("out").textContent = JSON.stringify(out);
  }, 500); });
});
</script>"""


def page(items):
    css = "".join('<link rel="stylesheet" href="%s">' % (UI / f).as_uri() for f in ("tokens.css", "deck.css"))
    css += "<style>.slide [data-k]{opacity:1!important}</style>"       # the answer drawn, as on the last Next
    body = "".join(html.replace("<section ", '<section data-probe="%s" ' % kind, 1) for kind, html in items)
    return '<!DOCTYPE html><html><head><meta charset="utf-8">%s</head><body><main id="stage">%s</main><pre id="out"></pre>%s</body></html>' % (
        css, body, PROBE)


def measure(exe, prof, f, w, h):
    p = browser_slots.run([exe, "--headless=new", "--disable-gpu", "--user-data-dir=" + prof, "--allow-file-access-from-files",
                           "--window-size=%d,%d" % (w + 16, h + 95), "--virtual-time-budget=6000", "--dump-dom", f.as_uri()],
                          capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=180)
    m = re.search(r'<pre id="out">(.*?)</pre>', p.stdout, re.S)
    return json.loads(unescape(m.group(1))) if m and m.group(1).strip() else None


def judge(w, h, rows):
    by = {}
    for r in rows:
        by.setdefault(r["kind"], []).append(r)
    tag = lambda r: "%s %s at %dx%d" % (r["id"], r["scheme"], w, h)
    every = lambda kind, test: [r for r in by.get(kind, []) if not test(r)]
    check("the page measured the size asked at %dx%d" % (w, h), all(abs(r["vw"] - w) <= 1 and abs(r["vh"] - h) <= 1 for r in rows),
          [(r["vw"], r["vh"]) for r in rows[:1]])
    check("nothing scrolls in any drawn slide at %dx%d" % (w, h), not [tag(r) for r in rows if r["slide"] > 1 or r["slideW"] > 1],
          [(tag(r), r["slide"], r["slideW"]) for r in rows if r["slide"] > 1 or r["slideW"] > 1][:4])
    bad = every("compare", lambda r: r["labTop"] <= 1)
    check("compare: every .col .lab starts at one height (within 1 px) at %dx%d" % (w, h), not bad, [(tag(r), r["labTop"]) for r in bad][:4])
    bad = every("compare", lambda r: r["picTop"] <= 1 and r["picBot"] <= 1)
    check("compare: the photographs share their tops and feet at %dx%d" % (w, h), not bad, [(tag(r), r["picTop"], r["picBot"]) for r in bad][:4])
    bad = every("compare", lambda r: r["band"] <= 1)
    check("compare: the rule sits right under the photograph - no empty band at %dx%d" % (w, h), not bad,
          [(tag(r), r["band"]) for r in bad][:4])
    bad = every("compare", lambda r: r["spill"] <= 1 and (r.get("words") is None or r["words"] >= -1))
    check("compare: the words stay inside the columns at %dx%d" % (w, h), not bad, [(tag(r), r["spill"], r.get("words")) for r in bad][:4])
    bad = every("case", lambda r: r["rtLeft"] <= 1 and r["rlLeft"] <= 1)
    check("answer rows: every .rt (and every .rl) starts at one x (within 1 px) at %dx%d" % (w, h), not bad,
          [(tag(r), r["rtLeft"], r["rlLeft"]) for r in bad][:4])
    bad = every("case", lambda r: r["words"] <= 1)
    check("case: the words column does not scroll at %dx%d" % (w, h), not bad, [(tag(r), r["words"]) for r in bad][:4])
    bad = every("case", lambda r: r["solo"] or abs(r["fill"]) <= 6)
    check("case: the answer sits in the middle of the room under the question at %dx%d" % (w, h), not bad,
          [(tag(r), r["fill"], r["room"]) for r in bad][:4])
    bad = every("case", lambda r: r["solo"] or r["why"] or r["rtFs"] >= r["bodyFs"] * 1.15)
    check("case: the answer is set larger than the body text at %dx%d" % (w, h), not bad, [(tag(r), r["rtFs"], r["bodyFs"]) for r in bad][:4])
    bad = every("number", lambda r: -1 <= r["top"] <= 48 and all(-1 <= g <= 30 for g in r["gaps"]) and r["words"] <= 1)
    check("number: title, value and lines stack from the top with a small fixed gap at %dx%d" % (w, h), not bad,
          [(tag(r), r["top"], r["gaps"]) for r in bad][:4])
    bad = every("task", lambda r: r["words"] <= 1)
    check("task: the words column does not scroll at %dx%d" % (w, h), not bad, [(tag(r), r["words"], r["foot"]) for r in bad][:4])
    bad = every("task", lambda r: ("bandFs" not in r or (r["bandFs"] >= r["stepFs"] * .85 and r["bandLab"] >= 16 and r["bandPad"] >= .5))
                and ("safeFs" not in r or (r["safeFs"] >= r["stepFs"] * .85 and r["safeLab"] >= 16 and r["safePad"] >= .39 and r["safeGap"] >= 6)))
    bad = every("task", lambda r: r["cut"] <= 1)
    check("task: no step, band, safety or roles line is cut short by its line count at %dx%d" % (w, h), not bad,
          [(tag(r), r["cut"]) for r in bad][:4])
    check("task: the band and the safety line are near the steps' size, labels 16 px or more, with room round them at %dx%d" % (w, h),
          not bad, [(tag(r), {k: r.get(k) for k in ("stepFs", "bandFs", "bandLab", "bandPad", "safeFs", "safeLab", "safePad", "safeGap")})
                    for r in bad][:3])
    check("every kind of slide was drawn at %dx%d" % (w, h), set(by) == {"compare", "case", "number", "task"}, sorted(by))


def main():
    exe = browser()
    if not exe:
        print("  skip  no Chrome or Edge found - the deck's alignment was not measured")
        return 0
    tmp = Path(tempfile.mkdtemp(prefix="deck_align_"))
    try:
        f = tmp / "deck.html"
        f.write_text(page(slides()), encoding="utf-8")
        if "--shot" in sys.argv:      # a look at one slide: --shot <id> <w> <h> <out.png>
            i = sys.argv.index("--shot")
            sid, w, h, png = sys.argv[i + 1], int(sys.argv[i + 2]), int(sys.argv[i + 3]), sys.argv[i + 4]
            browser_slots.run([exe, "--headless=new", "--disable-gpu", "--user-data-dir=" + str(tmp / "prof"), "--allow-file-access-from-files",
                               "--window-size=%d,%d" % (w + 16, h + 95), "--virtual-time-budget=6000", "--screenshot=" + png,
                               f.as_uri() + "#" + sid], capture_output=True, timeout=180)
            return 0
        for w, h in SIZES:
            rows = measure(exe, str(tmp / "prof"), f, w, h)
            if not rows:
                check("the page measured at %dx%d" % (w, h), False, "no output")
                continue
            if "--dump" in sys.argv:
                print(json.dumps(rows, indent=0))
            judge(w, h, rows)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("\n%d passed, %d failed" % (len(PASS), len(FAIL)))
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
