# -*- coding: utf-8 -*-
"""test_bench_sheets - a hands-on activity becomes a bench sheet on the trainee's tablet (the real instrument, the rig, the
safety line, the steps, the trainee's own readings with their limit, the instructor's observation), a printable instructor
sheet and a printable trainee sheet; the two course books are built; an activity of an older script still gets a sheet.

    python test_bench_sheets.py

Pinned:
  * the spec: record fields as written, a number's limit made into words, the verdict follow-ups, a legacy activity's fields
    read from its report (list, sentence, or the plain two-field sheet) with a note, a declared activity's problems;
  * the trainee page: instrument, rig, safety before the steps, a limit on the number as data-lo / data-hi and no answer key,
    the instructor's observation as its own screen with the critical criteria marked;
  * the instructor sheet: every fact from the script, what it lacks as an empty line and a gap, the critical criteria boxed;
  * the trainee print: blanks for the readings; no limit-less invention;
  * the books: both written, the instructor's and the trainee's, one page a task;
  * in a hidden browser (skipped when no Chrome or Edge): a reading outside its limit is flagged and needs a verdict and a
    reason before the sign-off, the hand-in says kind "bench", the flagged field, and pass false when a critical criterion
    was not observed.
"""
from __future__ import annotations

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
import bench_print as bp  # noqa: E402
import bench_sheets as bs  # noqa: E402
import sim_tasks as st  # noqa: E402

SKILLS = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
PASS, FAIL = [], []


def check(name, ok, detail=""):
    (PASS if ok else FAIL).append(name)
    print(("  ok    " if ok else "  FAIL  ") + name + (("  -> " + str(detail)[:600]) if detail and not ok else ""))


ACT = {"id": "a02", "kind": "activity", "title": "Measure the insulation resistance of the pump motor", "sub_ilo": "1.3.O",
       "format": "demonstration", "minutes": 45, "layer": "operational",
       "text": "At the motor trainer.\n1 Isolate, lock off, prove dead.\n2 Test at 500 V DC for 60 seconds.\n3 Discharge, then take the leads off.",
       "roles": "Pairs: one operates, the other holds the checklist.", "safety": "Motor proved dead before any lead goes on.",
       "instrument": "500 V insulation tester", "equipment": ["Pump motor on the trainer", "Proving unit"],
       "setup": "A motor with a terminal box that can be isolated.",
       "steps": [{"do": "Isolate, lock off, prove dead.", "watch": "The own lock is on."}, {"do": "Test at 500 V DC for 60 seconds."},
                 {"do": "Discharge, then take the leads off."}],
       "record": [{"id": "ir", "ask": "Insulation resistance at 60 s", "kind": "number", "unit": "MOhm", "min": 1},
                  {"id": "v", "ask": "Test voltage", "kind": "number", "unit": "V"},
                  {"id": "note", "ask": "What I noticed", "kind": "text"},
                  {"id": "call", "ask": "Verdict on the motor", "kind": "choice", "options": ["Accept", "Reject"]}],
       "criteria": [{"item": "Motor proved dead before the tester is connected", "critical": True},
                    {"item": "Value written with its unit", "critical": False}],
       "debrief": {"questions": ["Which step would you have skipped?"], "minutes": 5}, "visual_kind": "photo_to_take"}
SCRIPT = {"module": 1, "course_language": "English", "screens": [{"id": "s01", "kind": "slide"}, ACT]}
LEGACY = {"id": "a03", "kind": "activity", "title": "Test the detector", "sub_ilo": "1.1", "format": "planted-defect", "minutes": 20,
          "text": "1 Find the planted fault.\n2 Correct it.", "roles": "", "safety": "Low voltage only.", "observe": "Done when the fault is corrected.",
          "report": "The record: motor, value in megohm, test voltage, time, temperature."}


def spec_part():
    print("\n-- the spec")
    sp, probs, notes = bs.spec(ACT, {"1.3.O": "Measure insulation resistance"})
    check("a declared activity is clean", probs == [] and notes == [], (probs, notes))
    check("the instrument, the rig, the steps with what to watch", (sp["instrument"], len(sp["equipment"]), sp["steps"][0]["watch"])
          == ("500 V insulation tester", 2, "The own lock is on."), sp)
    check("a limit made into words", bs.limit_text(sp["record"][0]) == ">= 1 MOhm", bs.limit_text(sp["record"][0]))
    check("the group is read from the roles", sp["group"] == "Pairs", sp["group"])
    check("the set-up, the lead line", sp["setup"].startswith("A motor") and sp["lead"] == "At the motor trainer.", (sp["setup"], sp["lead"]))
    bad = dict(ACT, record=[{"id": "ir", "ask": "x", "kind": "number", "min": 5, "max": 1}], instrument="", equipment=[])
    probs = bs.spec(bad)[1]
    text = " | ".join(probs)
    check("no instrument, a reading with no unit, a limit upside down", "names the real instrument" in text and "carries its \"unit\"" in text
          and "\"min\" is above \"max\"" in text, text)
    check("equipment named and no record is a problem", any("no \"record\"" in p for p in bs.spec(dict(ACT, record=None))[1]))
    lg, probs, notes = bs.spec(LEGACY)
    check("a legacy activity is a bench activity, with a note and no problem", bs.is_bench(LEGACY) and probs == [] and len(notes) == 1, (probs, notes))
    check("its fields come from its report sentence, a unit read from \"in megohm\"",
          [(f["ask"], f["kind"], f["unit"]) for f in lg["record"]] ==
          [("Motor", "text", ""), ("Value", "number", "megohm"), ("Test voltage", "number", ""), ("Time", "text", ""), ("Temperature", "number", "")],
          lg["record"])
    plain = bs.spec(dict(LEGACY, report="Signed checklist."))[0]
    check("no list in the report: what I measured, what I decided", [f["id"] for f in plain["record"]] == ["measured", "decided"], plain["record"])
    lst = bs.spec(dict(LEGACY, report=[{"id": "x", "ask": "A", "kind": "number", "unit": "V"}]))[0]
    check("a list report is the record", [f["id"] for f in lst["record"]] == ["x"])
    check("a simulator activity and a room activity are not bench sheets",
          not bs.is_bench(dict(ACT, simulator="LNG")) and not bs.is_bench({"kind": "activity", "format": "case-dilemma", "title": "Discuss", "text": "Talk."}))


def build(tmp):
    md = os.path.join(tmp, "module01")
    os.makedirs(os.path.join(md, "assets"))
    for x in st.ENGINE:
        shutil.copyfile(os.path.join(SKILLS, "course-task-ux", "assets", x), os.path.join(md, "assets", x))
    probs = []
    pages = bs.module_pages(SCRIPT, md, None, "test", False, probs)
    for p, t in pages.items():
        os.makedirs(os.path.dirname(p), exist_ok=True)
        io.open(p, "w", encoding="utf-8").write(t)
    return md, pages, probs


def pages_part(tmp):
    print("\n-- the pages")
    md, pages, probs = build(tmp)
    rel = sorted(os.path.relpath(p, md).replace("\\", "/") for p in pages)
    check("three pages: the bench sheet in tasks/, the instructor's in instructor/, the trainee's print in handout/",
          rel == ["handout/M01_A02_practical.html", "instructor/M01_A02_bench.html", "tasks/bench1_measure_the_insulation_resistance_of_the_pump_moto.html"], rel)
    check("the module's engine copies are current", probs == [], probs)
    t = io.open(os.path.join(md, "tasks", os.path.basename([r for r in rel if r.startswith("tasks/")][0])), encoding="utf-8").read()
    check("the real instrument and the rig on the briefing", "500 V insulation tester" in t and "Pump motor on the trainer" in t)
    check("the safety line comes before the steps", t.index("Motor proved dead") < t.index('id="simRun"'))
    check("the number carries its limit, never an expected value or a key", 'data-f="ir"' in t and 'data-lo="1"' in t
          and "data-keys" not in t and 'data-kind="number"' in t)
    check("a verdict and a reason that open on a flagged reading", 'data-when="ir"' in t and 'data-f="ir_verdict"' in t and 'data-f="ir_why"' in t)
    check("the instructor's observation is its own screen, the critical criterion marked",
          'id="simSign"' in t and t.count('data-role="criterion"') == 2 and t.count('data-crit="1"') == 1)
    check("a photo still to take says so", "still to be taken" in t)
    check("body tells the engine it is a bench sheet", 'data-kind="bench"' in t)
    i = io.open(os.path.join(md, "instructor", "M01_A02_bench.html"), encoding="utf-8").read()
    check("the instructor's sheet: set-up, steps with what to watch, the limit, the critical box, the debrief",
          all(x in i for x in ("A motor with a terminal box", "Watch: The own lock is on.", "&gt;= 1 MOhm", "Critical criteria - a miss fails the task",
                               "Which step would you have skipped?", "Instructor only")))
    check("what the script lacks is an empty line", "To be written in the script - &quot;mistakes&quot;" in i.replace("\"", "&quot;") or "\"mistakes\"" in i, "")
    check("never a link to an answer or to the tablet engine", "gb_task" not in i)
    pr = io.open(os.path.join(md, "handout", "M01_A02_practical.html"), encoding="utf-8").read()
    check("the trainee's print: blanks for the readings, the limit, the fail box, three signature lines",
          "Insulation resistance at 60 s" in pr and "Limit: &gt;= 1 MOhm" in pr and "You fail the task if you miss" in pr and pr.count("<div>") >= 3)
    check("the printable pages use the course's own font and logo files, the logo not as a picture (no viewer needed), a Back link",
          "../assets/raleway-variable.ttf" in pr and "../assets/novikontas_logo.svg" in pr and "<img" not in pr and "gbt-topback" in pr and "gbt-topback" in i)
    sp = bs.spec(LEGACY)[0]
    sec, gaps = bp.instructor_section(sp, "M01", "A03")
    check("a legacy activity's instructor sheet names what is missing", len(gaps) >= 4 and "\"setup\"" in " ".join(gaps), gaps)
    return md


def books_part(tmp):
    print("\n-- the books")
    course = os.path.join(tmp, "course")
    sd = os.path.join(course, "working_claude", "script")
    os.makedirs(sd)
    io.open(os.path.join(sd, "M01.json"), "w", encoding="utf-8").write(json.dumps(dict(SCRIPT, screens=SCRIPT["screens"] + [LEGACY])))
    io.open(os.path.join(course, "working_claude", "architecture.json"), "w", encoding="utf-8").write(json.dumps({"course": {"title": "Test course"}}))
    modules = os.path.join(course, "modules")
    os.makedirs(modules)
    written, probs = bp.course_books(course, modules, pdf=False)
    names = sorted(os.path.basename(p) for p in written)
    check("both books as pages, the trainee's also under the trainee documents folder",
          names == ["practical_tasks_instructor.html", "practical_tasks_trainee.html", "practical_tasks_trainee.html"] and probs == [], (names, probs))
    shipped = os.path.join(modules, "_course_shell", "documents", "practical_book", "practical_tasks_trainee.html")
    check("the trainee book is where the importer takes documents/", os.path.isfile(shipped))
    ib = io.open(os.path.join(course, "additional-materials", "practical-books", "practical_tasks_instructor.html"), encoding="utf-8").read()
    tb = io.open(shipped, encoding="utf-8").read()
    check("one A4 page a task, two tasks, a cover and a contents", ib.count('class="task"') == 2 and tb.count('class="task"') == 2 and 'class="cover"' in ib)
    check("the instructor book holds the critical box; the trainee book none of the instructor's words",
          "Critical criteria - a miss fails the task" in ib and "Critical criteria" not in tb and "Set-up before the session" not in tb)
    check("a book is one file: logo and font inside it", "data:font/ttf;base64," in tb and "data:image/svg+xml;base64," in tb)


DRIVER = r"""
(function () {
  var out = {errors: [], go: []};
  window.addEventListener('error', function (e) { out.errors.push(String(e.message)); });
  function $(s) { return document.querySelector(s); }
  function opt(f, t) {
    var l = document.querySelectorAll('[data-f="' + f + '"] .sim-opt'), i;
    for (i = 0; i < l.length; i++) { if (l[i].textContent.replace(/\s+/g, ' ').trim().indexOf(t) >= 0) { return l[i]; } }
    throw new Error('no option ' + t);
  }
  function setIn(f, sel, v) { var i = $('[data-f="' + f + '"] ' + sel); i.value = v; i.dispatchEvent(new Event('input', {bubbles: true})); }
  function hidden(f) { return $('[data-f="' + f + '"]').hasAttribute('hidden'); }
  window.addEventListener('load', function () {
    try {
      out.go.push($('#simGo').textContent); $('#simGo').click();
      document.querySelectorAll('.sim-step .sim-yes').forEach(function (b) { b.click(); });
      out.go.push($('#simGo').textContent); $('#simGo').click();
      out.followHidden = hidden('ir_verdict');
      setIn('ir', 'input', '0,4'); setIn('v', 'input', '500');
      out.flagShown = !$('[data-f="ir"] .bench-flag').hasAttribute('hidden');
      out.followShown = !hidden('ir_verdict') && !hidden('ir_why');
      opt('call', 'Reject').click(); setIn('note', 'textarea', 'wet windings');
      out.blockedNoVerdict = $('#simGo').disabled;
      opt('ir_verdict', 'Reject').click(); setIn('ir_why', 'textarea', 'below the limit');
      out.openAfter = !$('#simGo').disabled;
      out.go.push($('#simGo').textContent); $('#simGo').click();
      out.onSign = $('#simSign').className;
      out.blockedSign = $('#simGo').disabled;
      opt('crit1', 'Not observed').click(); opt('crit2', 'Observed').click();
      out.go.push($('#simGo').textContent); $('#simGo').click();
      out.report = window.GB_SIM_LAST;
    } catch (err) { out.errors.push(String(err && err.stack || err)); }
    setTimeout(function () { var p = document.createElement('pre'); p.id = 'gbtest'; p.textContent = JSON.stringify(out); document.body.appendChild(p); }, 200);
  });
}());
"""


def browser_part(md, tmp):
    print("\n-- the bench sheet in a hidden browser")
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), "scripts"))
    from measure_slides import find_browser
    import browser_slots
    exe = find_browser()
    if not exe:
        print("  skip  no Chrome or Edge found")
        return
    page = os.path.join(md, "tasks", [f for f in os.listdir(os.path.join(md, "tasks"))][0])
    text = io.open(page, encoding="utf-8").read()
    text = text.replace("<head>", '<head><base href="%s/">' % Path(os.path.dirname(page)).as_uri(), 1)
    i = text.rfind("</body>")
    text = text[:i] + "<script>%s</script>" % DRIVER + text[i:]
    w = os.path.join(tmp, "drive.html")
    io.open(w, "w", encoding="utf-8").write(text)
    p = browser_slots.run([exe, "--headless=new", "--disable-gpu", "--no-first-run", "--mute-audio", "--user-data-dir=" + os.path.join(tmp, "prof"),
                           "--allow-file-access-from-files", "--window-size=1280,800", "--virtual-time-budget=8000", "--dump-dom",
                           Path(w).as_uri()], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=300)
    m = re.search(r'<pre id="gbtest">(.*?)</pre>', p.stdout, re.S)
    out = json.loads(html.unescape(m.group(1))) if m else {"errors": ["no result: " + p.stdout[-300:] + p.stderr[-300:]]}
    check("no error on the page", not out.get("errors"), out.get("errors"))
    check("the button leads: start, record, hand to the instructor, hand in",
          out.get("go") == ["Start the practical", "Record the readings", "Hand to the instructor", "Hand in"], out.get("go"))
    check("the follow-up fields are closed until a reading is outside its limit", out.get("followHidden") is True and out.get("followShown") is True, out)
    check("a reading outside the limit is flagged", out.get("flagShown") is True)
    check("the record waits for the verdict and the reason on the flagged reading", out.get("blockedNoVerdict") is True and out.get("openAfter") is True, out)
    check("the sign-off is a screen of its own and waits for every criterion", "on" in (out.get("onSign") or "") and out.get("blockedSign") is True, out)
    r = out.get("report") or {}
    check("handed in as a bench sheet", (r.get("type"), r.get("kind"), r.get("code")) == ("gb-task-done", "bench", "A02"), r)
    b = r.get("bench") or {}
    check("the flagged reading is named; a critical criterion not observed fails it", b.get("flags") == ["ir"] and b.get("pass") is False
          and b.get("missed") == ["crit1"], b)
    rep = (r.get("sim") or {}).get("report") or {}
    check("the readings are the trainee's own and are not graded against a key",
          rep.get("ir") == "0.4" and rep.get("v") == "500" and all(i["ok"] is None for i in r.get("items", []) if i["t"] in
                                                                       ("Insulation resistance at 60 s", "Test voltage")), (rep, r.get("items")))


def main():
    tmp = tempfile.mkdtemp(prefix="bench_")
    try:
        spec_part()
        md = pages_part(tmp)
        books_part(tmp)
        browser_part(md, tmp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("\n%d passed, %d failed" % (len(PASS), len(FAIL)))
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
