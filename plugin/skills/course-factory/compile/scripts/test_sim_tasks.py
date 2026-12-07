# -*- coding: utf-8 -*-
"""test_sim_tasks - a simulator activity becomes a trainee page (briefing, checklist with a clock, report) and an instructor
grading sheet, and a course that maps an outcome to a simulator gets a simulator task in that module.

    python test_sim_tasks.py

Pinned:
  * the spec: a whole "simulator" block is read as written; a bare "simulator": "LNG" falls back to the screen's own words
    (numbered lines -> steps, "safety" -> limits, "observe" -> criteria) and says what is missing (the report);
  * the problems: an unknown simulator, a choice whose answer is not an option, a criterion naming no field or step, an
    outcome with no criterion;
  * the trainee page: nothing to answer on the briefing, every step marked by a button, the report as fields and choices,
    no answer and no expected value in the page (only keys), no link to an instructor page;
  * the grading sheet: under instructor/, each outcome with its Bloom level, pass and fail per criterion, the critical one
    marked, the expected report, the debrief questions, the injects;
  * the coverage check: simulators listed + an outcome mapped + no simulator task = one problem; with the task, none;
  * in a hidden browser (skipped when no Chrome or Edge): the run answered right reports 4 of 4 with kind 'simulator', every
    step's state and time, the report's values; a reading off the tolerance gives 3 of 4.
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
import sim_tasks as st  # noqa: E402

SKILLS = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
PASS, FAIL = [], []


def check(name, ok, detail=""):
    (PASS if ok else FAIL).append(name)
    print(("  ok    " if ok else "  FAIL  ") + name + (("  -> " + str(detail)[:600]) if detail and not ok else ""))


SIM = {"sim": "LNG", "scenario": "Gas is detected in the engine room.", "start": "Both engines on gas.",
       "goal": "Read what the gas detection does and report it.", "run_minutes": 6, "pages": "LNGBunk p62",
       "steps": [{"do": "Find the fuel tank on the simulator's pages.", "who": "Operator"},
                 {"do": "Gas rises at one detector: read its % LEL.", "who": "Recorder"},
                 {"do": "Gas rises at a second detector: see what is shut off."}],
       "report": [{"id": "lel1", "ask": "Gas at the alarm", "kind": "number", "unit": "% LEL", "expect": 20, "tol": 2},
                  {"id": "t1", "ask": "Time of the alarm", "kind": "time"},
                  {"id": "shut", "ask": "What was shut off", "kind": "multi", "options": ["Gas supply", "Electrical equipment not certified safe", "Ventilation"],
                   "answer": ["Gas supply", "Electrical equipment not certified safe"]},
                  {"id": "mode", "ask": "The engines after the shutdown", "kind": "choice", "options": ["On fuel oil", "On gas", "Stopped"],
                   "answer": "On fuel oil"},
                  {"id": "lel2", "ask": "Gas at the shutdown", "kind": "number", "unit": "% LEL", "expect": 40, "tol": 2}],
       "criteria": [{"text": "Finds the tank before the alarm", "ilo": "1.b", "evidence": ["s1"]},
                    {"text": "Names what is shut off", "ilo": "1.c", "critical": True, "evidence": ["shut", "lel2"]}]}
ACT = {"id": "a01", "kind": "activity", "title": "Simulator run - a gas alarm", "sub_ilo": ["1.b", "1.c"], "minutes": 12,
       "text": "Pairs at the simulator.\n1. Find the tank.\n2. Read the alarm.", "roles": "Operator works the controls; Recorder writes",
       "safety": "No real gas in the simulator room.", "events": "Gas at one detector rises to its alarm level.\nGas at a second detector rises to its shutdown level.",
       "observe": "Does the pair read the value before they act? Does the report say what the system did?",
       "debrief": {"questions": ["What did the system do at the second detector?"], "minutes": 4}, "simulator": SIM}
SCRIPT = {"module": 1, "course_language": "English", "screens": [{"id": "s01", "kind": "slide", "sub_ilo": "1.b"}, ACT]}
SUBS = {"1.b": "Identify the main IGF design features of a gas-fuelled ship", "1.c": "Distinguish a gas safe machinery space from an ESD-protected one"}


def spec_part():
    print("\n-- the spec")
    sp, probs = st.spec(ACT, SUBS)
    check("a whole block is clean", probs == [], probs)
    check("the steps, the report and the criteria as written", (len(sp["steps"]), len(sp["report"]), len(sp["criteria"])) == (3, 5, 2))
    check("the briefing's limits come from the screen's safety", sp["limits"] == ["No real gas in the simulator room."], sp["limits"])
    check("the roles are read from the screen's words", sp["roles"] == [("Operator", "works the controls"), ("Recorder", "writes")], sp["roles"])
    check("the injects are the screen's events", len(sp["injects"]) == 2)
    check("each outcome carries its Bloom level from its verb", [o["level"] for o in sp["outcomes"]] == [1, 4], sp["outcomes"])
    check("the simulator's name from simulators.json", "LNG Bunkering" in sp["sim_name"], sp["sim_name"])
    bare = dict(ACT, simulator="LNG")
    sp, probs = st.spec(bare, SUBS)
    check("a bare code: the steps from the numbered lines", [x["do"] for x in sp["steps"]] == ["Find the tank.", "Read the alarm."], sp["steps"])
    check("a bare code: the scenario is the lead line", sp["scenario"] == "Pairs at the simulator.", sp["scenario"])
    check("a bare code: the criteria from observe", [c["text"] for c in sp["criteria"]] == [
        "Does the pair read the value before they act?", "Does the report say what the system did?"], sp["criteria"])
    check("a bare code: the missing report is said", any("no report" in p for p in probs), probs)
    block = {k: v for k, v in ACT["simulator"].items() if k != "sim"}
    flat = dict(ACT, simulator=ACT["simulator"]["sim"], **block)
    sp, probs = st.spec(flat, SUBS)
    check("the code with the block's fields on the screen (as the writer card writes it) reads them like the block",
          probs == [] and (len(sp["steps"]), len(sp["report"]), len(sp["criteria"])) == (3, 5, 2), probs)
    sp, probs = st.spec(dict(flat, report="Step size, dead time and time constant, in one sentence."), SUBS)
    check("a report written as a sentence is refused - it is fields the trainee fills in",
          any("the report is a sentence" in p for p in probs), probs)


def problems_part():
    print("\n-- the problems")
    bad = json.loads(json.dumps(ACT))
    bad["simulator"]["sim"] = "XYZ"
    bad["simulator"]["report"][3]["answer"] = "On steam"
    bad["simulator"]["criteria"][0]["evidence"] = ["nope"]
    bad["simulator"]["criteria"] = bad["simulator"]["criteria"][1:] + [{"text": "Something", "ilo": "1.c", "evidence": ["nope"]}]
    _, probs = st.spec(bad, SUBS)
    text = "\n".join(probs)
    check("an unknown simulator", "'XYZ' is not in coverage/knowledge/simulators.json" in text, text)
    check("a choice whose answer is not an option", "mode - its answer is not one of its options" in text, text)
    check("a criterion naming no field or step", "names evidence 'nope'" in text, text)
    check("an outcome with no criterion", "outcome 1.b has no criterion" in text, text)


def build(tmp):
    md = os.path.join(tmp, "module01")
    os.makedirs(os.path.join(md, "assets"))
    for x in st.ENGINE:
        shutil.copyfile(os.path.join(SKILLS, "course-task-ux", "assets", x), os.path.join(md, "assets", x))
    shutil.copyfile(os.path.join(SKILLS, "course-module-ui", "templates", "tokens.css"), os.path.join(md, "assets", "tokens.css"))
    course = os.path.join(tmp, "with_map")                   # the outcomes' words come from the course's ILO map
    os.makedirs(os.path.join(course, "working_claude"))
    io.open(os.path.join(course, "working_claude", "ilo_map.json"), "w", encoding="utf-8").write(json.dumps({"rows": [
        {"module": "M01", "sub_ilo_id": k, "sub_ilo": v, "sub_ilo_en": v} for k, v in SUBS.items()]}))
    probs = []
    pages = st.module_pages(SCRIPT, md, course, "test", False, probs)
    for p, t in pages.items():
        os.makedirs(os.path.dirname(p), exist_ok=True)
        io.open(p, "w", encoding="utf-8").write(t)
    return md, pages, probs


def pages_part(tmp):
    print("\n-- the trainee page and the grading sheet")
    md, pages, probs = build(tmp)
    rel = sorted(os.path.relpath(p, md).replace("\\", "/") for p in pages)
    check("two pages: the trainee's in tasks/, the sheet in instructor/", rel == ["instructor/M01_SIM1_grading.html",
                                                                             "tasks/sim1_simulator_run_a_gas_alarm.html"], rel)
    check("the module's engine copies are current", probs == [], probs)
    page = pages[os.path.join(md, "tasks", "sim1_simulator_run_a_gas_alarm.html")]
    brief = re.search(r'<section class="sim-scr on" id="simBrief">(.*?)</section>', page, re.S).group(1)
    check("the briefing asks nothing", not re.search(r"<input|<button|sim-opt", brief))
    for w in ("Gas is detected in the engine room.", "Both engines on gas.", "Read what the gas detection does", "No real gas",
              "works the controls"):
        check("the briefing shows %r" % w[:30], w in brief)
    check("the injects are not on the trainee's page", "rises to its alarm level" not in page)
    check("every step has its Done and Could not buttons", page.count('class="sim-btn sim-yes"') == 3 and page.count('class="sim-btn sim-no"') == 3)
    check("the clock and its run time", 'id="simTime"' in page and "of 06:00" in page and 'data-run="360"' in page)
    check("the report is fields: 2 numbers, 1 time, 1 multi, 1 choice",
          [page.count('data-kind="%s"' % k) for k in ("number", "time", "multi", "choice")] == [2, 1, 1, 1])
    check("a number field types with the decimal pad and the keyboard's way out",
          'inputmode="decimal"' in page and 'enterkeyhint="done"' in page and "gb_task.js" in page)
    check("no expected value or answer flag in the page", not re.search(r'expect|data-answer|data-right|"answer"', page))
    keys = re.search(r'data-f="lel1" data-kind="number" data-keys="([^"]+)"', page).group(1).split(",")
    check("the number's accepted values are keys, 18 to 22", len(keys) == 5 and st.cs.gb_key("lel1", "", "20") in keys, keys)
    check("a choice's buttons carry keys", 'data-key="%s"' % st.cs.gb_key("mode", "On fuel oil", 1) in page)
    check("the trainee page never links to an instructor page", "instructor/" not in page and "START_HERE" not in page)
    # the course package holds a task page to the deck slide's activity code (A01) and forbids a Back button after the result
    pkg_dir = os.path.join(os.path.dirname(HERE), "..", "scripts")
    sys.path.insert(0, os.path.normpath(pkg_dir))
    import check_course_package as ccp
    check("the page's title starts with the activity code the deck slide carries, not SIM1",
          re.search(r"<title>A01 — ", page) and 'data-code="A01"' in page and "<title>SIM1" not in page, re.search(r"<title>[^<]*", page))
    check("no Back button on the page - the package's rule; only the hidden link the Android Back button clicks",
          not ccp.AFTER_BUTTON.search(page) and 'class="gbt-topback"' in page, ccp.AFTER_BUTTON.search(page))
    sheet = pages[os.path.join(md, "instructor", "M01_SIM1_grading.html")]
    check("the sheet says it is the instructor's only", "Instructor only" in sheet)
    check("each outcome with its Bloom level", "Bloom 1 · Remember" in sheet and "Bloom 4 · Analyse" in sheet, re.findall(r"Bloom \d[^<]*", sheet))
    check("pass and fail per criterion", sheet.count('class="box">&#9744;</td>') == 4)
    check("the critical criterion is marked and named in the debrief", sheet.count("critical") >= 1 and
          sheet.count("Names what is shut off") == 2)
    check("the expected report: the tolerance and the right choices", "20 % LEL (± 2)" in sheet and "Gas supply; Electrical" in sheet
          and "On fuel oil" in sheet)
    check("a time with no limit is recorded, not graded", "recorded, not graded" in sheet)
    check("the debrief questions, the injects and the manual pages", "What did the system do at the second detector?" in sheet
          and "rises to its shutdown level" in sheet and "LNGBunk p62" in sheet)
    check("evidence named in words", "step 1" in sheet and "Gas at the shutdown" in sheet)
    # the navigation check passes both pages: the trainee page is not trapped, the sheet has its way back
    import subprocess
    nav = os.path.join(SKILLS, "course-module-ux", "measure", "scripts", "check_navigation.py")
    r = subprocess.run([sys.executable, nav, os.path.join(md, "tasks"), os.path.join(md, "instructor"), "--strict"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    check("the navigation check passes the trainee page and the grading sheet (strict: no warning either)",
          r.returncode == 0 and "no link out" not in r.stdout and "no a.gbt-topback" not in r.stdout, r.stdout[-900:])
    check("the sheet's back link is the other instructor pages' one", '<a class="gbt-topback" href="../START_HERE_EXTENDED.html">' in sheet)
    check("the engine's Back steps out of the page from the first screen", "history.back" in page and "gb_task.js" in page
          or "history.back" in io.open(os.path.join(md, "assets", "gb_task.js"), encoding="utf-8").read())
    return md


def coverage_part(tmp):
    print("\n-- a course that lists a simulator")
    course = os.path.join(tmp, "course")
    os.makedirs(os.path.join(course, "working_claude", "script"))
    intake = os.path.join(course, "working_claude", "intake.json")
    plain = {"module": 1, "screens": [{"id": "s01", "kind": "slide", "sub_ilo": "1.c"}]}
    check("a course that lists no simulator: nothing asked", st.coverage_problems(course, plain) == [])
    io.open(intake, "w", encoding="utf-8").write(json.dumps({"simulators": ["LNG"]}))
    p = st.coverage_problems(course, plain)
    check("simulators listed with no outcome map: asked for the map", len(p) == 1 and "sim_outcomes" in p[0], p)
    io.open(intake, "w", encoding="utf-8").write(json.dumps({"simulators": ["LNG"], "sim_outcomes": {"1.c": ["LNG"]}}))
    p = st.coverage_problems(course, plain)
    check("a mapped outcome and no simulator task: one problem", len(p) == 1 and "1.c" in p[0] and "LNG" in p[0], p)
    check("with the simulator task: none", st.coverage_problems(course, SCRIPT) == [])
    other = {"module": 2, "screens": [{"id": "s01", "kind": "slide", "sub_ilo": "2.a"}]}
    check("a module with no mapped outcome: none", st.coverage_problems(course, other) == [])
    wrong_sim = json.loads(json.dumps(SCRIPT))
    wrong_sim["screens"][1]["simulator"]["sim"] = "ERS"
    check("a simulator task on another simulator does not count", len(st.coverage_problems(course, wrong_sim)) == 1)
    io.open(os.path.join(course, "working_claude", "script", "M01.json"), "w", encoding="utf-8").write(json.dumps(plain))
    check("check walks every module script (exit 2 when one lacks its task)", st.main(["check", course]) == 2)


DRIVER = r"""
(function () {
  var PLAN = %s, out = {errors: [], go: []};
  window.addEventListener('error', function (e) { out.errors.push(String(e.message)); });
  function $(s) { return document.querySelector(s); }
  function opt(f, t) {
    var l = document.querySelectorAll('[data-f="' + f + '"] .sim-opt'), i;
    for (i = 0; i < l.length; i++) { if (l[i].textContent.replace(/\s+/g, ' ').trim().indexOf(t) >= 0) { return l[i]; } }
    throw new Error('no option ' + t);
  }
  function setNum(f, v) { var i = $('[data-f="' + f + '"] input'); i.value = v; i.dispatchEvent(new Event('input', {bubbles: true})); }
  window.addEventListener('load', function () {
    try {
      out.go.push($('#simGo').textContent); $('#simGo').click();
      var steps = document.querySelectorAll('.sim-step');
      steps[0].querySelector('.sim-yes').click();
      steps[1].querySelector('.sim-yes').click();
      steps[2].querySelector('.sim-no').click();
      out.step0 = steps[0].className + '|' + steps[0].querySelector('.sim-state').textContent.replace(/\s+/g, ' ').trim();
      out.step2 = steps[2].className + '|' + steps[2].querySelector('.sim-state').textContent.replace(/\s+/g, ' ').trim();
      out.clockOn = $('#simClock').className;
      out.go.push($('#simGo').textContent); $('#simGo').click();
      out.disabledEmpty = $('#simGo').disabled;
      setNum('lel1', PLAN.lel1); setNum('lel2', '40');
      $('[data-f="t1"] .sim-stamp').click();
      out.scrollW = document.documentElement.scrollWidth;
      var sb = $('[data-f="t1"] .sim-stamp').getBoundingClientRect(); out.stamp = [Math.round(sb.width), Math.round(sb.height)];
      opt('shut', 'Gas supply').click(); opt('shut', 'Electrical').click();
      opt('mode', 'On gas').click(); opt('mode', 'On fuel oil').click();
      out.modeSel = document.querySelectorAll('[data-f="mode"] .sim-opt.sel').length;
      out.disabledFull = $('#simGo').disabled;
      out.go.push($('#simGo').textContent); $('#simGo').click();
      out.done = $('#simDone').className + '|' + $('#simDoneLine').textContent;
      out.report = window.GB_SIM_LAST;
    } catch (err) { out.errors.push(String(err && err.stack || err)); }
    setTimeout(function () { var p = document.createElement('pre'); p.id = 'gbtest'; p.textContent = JSON.stringify(out); document.body.appendChild(p); }, 200);
  });
}());
"""


def drive(exe, page, plan, tmp):
    import browser_slots
    text = io.open(page, encoding="utf-8").read()
    text = text.replace("<head>", '<head><base href="%s/">' % Path(os.path.dirname(page)).as_uri(), 1)
    i = text.rfind("</body>")
    text = text[:i] + "<script>%s</script>" % (DRIVER % json.dumps(plan)) + text[i:]
    w = os.path.join(tmp, "drive.html")
    io.open(w, "w", encoding="utf-8").write(text)
    p = browser_slots.run([exe, "--headless=new", "--disable-gpu", "--no-first-run", "--mute-audio", "--user-data-dir=" + os.path.join(tmp, "prof"),
                           "--allow-file-access-from-files", "--window-size=1280,800", "--virtual-time-budget=8000", "--dump-dom",
                           Path(w).as_uri()], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=300)
    m = re.search(r'<pre id="gbtest">(.*?)</pre>', p.stdout, re.S)
    return json.loads(html.unescape(m.group(1))) if m else {"errors": ["no result: " + p.stdout[-300:] + p.stderr[-300:]]}


def browser_part(md, tmp):
    print("\n-- the page in a hidden browser")
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), "scripts"))
    from measure_slides import find_browser
    exe = find_browser()
    if not exe:
        print("  skip  no Chrome or Edge found")
        return
    page = os.path.join(md, "tasks", "sim1_simulator_run_a_gas_alarm.html")
    out = drive(exe, page, {"lel1": "20,0"}, tmp)
    check("no error on the page", not out.get("errors"), out.get("errors"))
    check("the big button: checklist, report, hand in", out.get("go") == ["Go to the checklist", "Write the report", "Hand in the report"], out.get("go"))
    check("a step marked Done says so on the whole row", (out.get("step0") or "").startswith("sim-step is-done|✓ Done at"), out.get("step0"))
    check("a step marked Could not says so", (out.get("step2") or "") == "sim-step is-not|✕ Not done", out.get("step2"))
    check("the first mark starts the clock", "is-on" in (out.get("clockOn") or ""), out.get("clockOn"))
    check("Hand in waits for every field, then opens", out.get("disabledEmpty") is True and out.get("disabledFull") is False)
    check("a choice keeps one answer", out.get("modeSel") == 1)
    check("the report fits the tablet's width - the time button on one line, no sideways scroll",
          (out.get("scrollW") or 9999) <= 1280 and (out.get("stamp") or [0, 999])[1] <= 60, (out.get("scrollW"), out.get("stamp")))
    check("handed in, with what was done", (out.get("done") or "").startswith("sim-scr on|Steps done: 2 of 3"), out.get("done"))
    r = out.get("report") or {}
    check("reported as a simulator task, 4 of 4 graded right", (r.get("type"), r.get("kind"), r.get("code"), r.get("ok"), r.get("total"))
          == ("gb-task-done", "simulator", "A01", 4, 4), {k: r.get(k) for k in ("type", "kind", "code", "ok", "total")})
    sim = r.get("sim") or {}
    check("each step's state and time", [x["state"] for x in sim.get("steps", [])] == ["done", "done", "not"]
          and all(isinstance(x["t"], int) for x in sim.get("steps", [])), sim.get("steps"))
    check("the report's values", (sim.get("report") or {}).get("lel1") == "20" and (sim.get("report") or {}).get("mode") == ["On fuel oil"],
          sim.get("report"))
    check("the time field is recorded, not graded", any(i["t"] == "Time of the alarm" and i["ok"] is None for i in r.get("items", [])),
          r.get("items"))
    out = drive(exe, page, {"lel1": "25"}, tmp)
    r = out.get("report") or {}
    check("a reading off the tolerance: 3 of 4", (r.get("ok"), r.get("total")) == (3, 4), (r.get("ok"), r.get("total"), out.get("errors")))


def main():
    tmp = tempfile.mkdtemp(prefix="simtasks_")
    try:
        spec_part()
        problems_part()
        md = pages_part(tmp)
        coverage_part(tmp)
        browser_part(md, tmp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("\n%d passed, %d failed" % (len(PASS), len(FAIL)))
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
