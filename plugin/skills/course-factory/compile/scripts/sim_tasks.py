# -*- coding: utf-8 -*-
"""Simulator tasks: an activity screen that runs on one of the school's simulators becomes a tablet page for the trainee and
a grading sheet for the instructor, built from the approved script like every other page.

    python sim_tasks.py check <course>          every module where an outcome maps to a simulator has a simulator task (exit 2)
    python sim_tasks.py show  <course> <module> what the module's simulator tasks would build, in words

HOW A SCRIPT DECLARES ONE
  An activity screen with "simulator" - the code of a simulator in coverage/knowledge/simulators.json, or the whole block:

    {"id": "a01", "kind": "activity", "sub_ilo": ["1.b", "1.c"], "minutes": 12, "text": "...", "roles": "...", "safety": "...",
     "events": "...", "observe": "...", "debrief": {...},
     "simulator": {
       "sim": "LNG",                                   the simulator (simulators.json "code")
       "scenario": "...", "start": "...", "goal": "...",   the briefing; each falls back to the screen's own words
       "pages": "LNGBunk p62",                         the manual pages the run is set up from (instructor sheet only)
       "run_minutes": 6,                               the timer on the checklist; else the screen's minutes
       "steps": [{"do": "...", "who": "Operator"}],    the actions on the simulator; else the numbered lines of "text"
       "report": [                                     the report, as fields - never an essay
         {"id": "lel1", "ask": "...", "kind": "number", "unit": "% LEL", "expect": 20, "tol": 2},
         {"id": "alarm", "ask": "...", "kind": "choice", "options": ["...", "..."], "answer": "..."},
         {"id": "shut", "ask": "...", "kind": "multi", "options": [...], "answer": ["...", "..."]},
         {"id": "t1", "ask": "...", "kind": "time", "within_s": 120}],
       "criteria": [{"text": "...", "ilo": "1.c", "critical": true, "evidence": ["s2", "lel1"]}]}}

  The briefing is the scenario, the start state, the goal, the safety limits ("limits", else the screen's "safety") and the
  roles ("roles"). The instructor's injects are the screen's "events" - on the grading sheet, never on the trainee's page.
  Report options and expected values are course facts: the script's, approved with it. This file never writes one.

WHAT IT BUILDS (compile_module.py, with the task pages)
  tasks/sim<N>_<title>.html             the trainee's page: briefing -> checklist with a timer -> report -> handed in.
                                        One white surface; gb_task.js reports {type: 'gb-task-done', kind: 'simulator', ...}.
                                        Choices and numbers carry answer keys (content_script.gb_key), never the answer.
  instructor/MNN_SIM<N>_grading.html    the instructor's grading sheet: outcomes with their Bloom level, set-up and injects,
                                        criteria pass / fail, the expected report, the debrief. Instructor-only by its folder.

WHICH OUTCOMES MAP TO A SIMULATOR
  intake.json "simulators": ["LNG", ...] says the course trains on simulators; "sim_outcomes": {"1.b": ["LNG"], ...} says which
  Sub-ILO maps to which. The proposed tasks of SIM_COVERAGE.json (module, sub_ilo, simulator) count too. A module with a mapped
  outcome and no activity whose "simulator" is one of its codes is a problem at compile and in `check`.
"""
from __future__ import annotations

import io
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(os.path.dirname(os.path.dirname(HERE)), "scripts")
for p in (HERE, SCRIPTS):
    if p not in sys.path:
        sys.path.insert(0, p)

import bloom_map  # noqa: E402
import content_script as cs  # noqa: E402
import workspace  # noqa: E402

CATALOGUE = os.path.join(os.path.dirname(os.path.dirname(HERE)), "coverage", "knowledge", "simulators.json")
KINDS = ("number", "choice", "multi", "time")
SCREEN_FIELDS = ("scenario", "start", "goal", "pages", "run_minutes", "steps", "report", "criteria", "limits", "injects")
STEP_NUM = re.compile(r"^\s*(\d+)[.)]\s+(.*)$")
MAX_KEYS = 400                                          # a number field's accepted values, each a key
ENGINE = ("gb_task.css", "gb_task.js")                 # the one task engine (course-task-ux/assets)

e = lambda s: (str(s if s is not None else "")).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
a = lambda s: e(s).replace('"', "&quot;")

WORDS = {"en": {
    "kicker": "Simulator exercise", "brief": "Briefing", "run": "On the simulator", "report": "Report", "done_h": "Handed in",
    "scenario": "Scenario", "start": "Start state", "goal": "Your goal", "time": "Time", "sim": "Simulator",
    "time_v": "{m} min on the simulator", "limits": "Safety limits", "roles": "Roles", "nothing": "Nothing to answer here. "
    "Read it with your partner, then go to the simulator.",
    "prev": "Previous", "go_run": "Go to the checklist", "go_report": "Write the report", "hand_in": "Hand in the report", "back": "Back",
    "clock_start": "Start the clock", "clock_pause": "Pause", "clock_go_on": "Go on", "of": "of {t}", "over": "Over time",
    "step_done": "Done", "step_not": "Could not do it", "state_open": "Not yet", "state_done": "Done at {t}",
    "state_not": "Not done", "steps_left": "{n} of {of} steps marked",
    "fields_left": "{n} of {of} answered", "stamp": "Take the time from the clock", "no_time": "--:--",
    "pick_one": "Choose one", "pick_all": "Choose all that apply", "type_num": "Type the number you read",
    "done_line": "Steps done: {d} of {of} · time on the clock {t}",
    "done_next": "Your instructor grades the run with you at the debrief. Nothing more to do on this page.",
    "who": "Who",
    # the grading sheet
    "g_title": "{code} grading sheet", "g_only": "Instructor only - never on a trainee tablet",
    "g_made": "Built by course-factory {v} from the approved script of {m}.", "g_draft": "DRAFT - the script is not approved yet.",
    "g_outcomes": "Outcomes assessed", "g_level": "Bloom {n} · {name}", "g_setup": "Set-up", "g_pages": "Manual pages",
    "g_injects": "Injects - the instructor's, in this order", "g_criteria": "Criteria",
    "g_cols": ["#", "Criterion", "Outcome · level", "Evidence", "Pass", "Fail"], "g_critical": "critical",
    "g_rule": "The run passes when every criterion passes. A failed critical criterion fails the run whatever else passed.",
    "g_expect": "Expected report", "g_ecols": ["Report field", "Expected", "Graded on the tablet"],
    "g_auto": "yes", "g_manual": "no - check it here", "g_steps": "Checklist on the trainee's tablet",
    "g_debrief": "Debrief", "g_cover": "Cover", "g_ask": "Ask", "g_min": "{m} min",
    "g_cover_fail": "every criterion a pair failed, critical first", "g_sign": "Instructor", "g_date": "Date",
    "g_trainees": "Trainee(s)", "g_result": "Result", "g_passed": "Passed", "g_failed": "Failed",
    "g_tol": "{v} {u} (± {t})", "g_within": "within {s} s", "g_any": "recorded, not graded", "g_step": "step {n}",
}}


# ------------------------------------------------------------------ the catalogue and the course's map
def catalogue():
    try:
        with io.open(CATALOGUE, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {"simulators": []}


def sim_names():
    return {s["code"]: s.get("name", s["code"]) for s in catalogue().get("simulators", []) if s.get("code")}


def lines(x):
    if isinstance(x, list):
        return [str(y).strip() for y in x if str(y).strip()]
    return cs.lines_of(x if isinstance(x, str) else "")


def is_sim(s):
    return s.get("kind") == "activity" and bool(s.get("simulator"))


def sim_screens(script):
    return [s for s in script.get("screens", []) if is_sim(s)]


def activity_code(s):
    """the code the trainee sees and the classroom files the page under: the deck slide's own data-activity (A01, or the
    screen's "opens"), never SIM1 - the package check holds the page's <title> to it"""
    return (s.get("opens") or "").strip() or s["id"].upper()


def code_of(script, s):
    """SIM1, SIM2 ... in the order of the module's simulator activities"""
    return "SIM%d" % ([x["id"] for x in sim_screens(script)].index(s["id"]) + 1)


# ------------------------------------------------------------------ the spec of one task
def _steps(raw, s):
    out = []
    for x in raw.get("steps") or []:
        d = x if isinstance(x, dict) else {"do": str(x)}
        if str(d.get("do") or "").strip():
            out.append({"do": str(d["do"]).strip(), "who": str(d.get("who") or "").strip()})
    if out:
        return out
    for ln in lines(s.get("text")):
        m = STEP_NUM.match(ln)
        if m:
            out.append({"do": m.group(2).strip(), "who": ""})
    return out


def _roles(raw, s):
    r = raw.get("roles")
    if isinstance(r, list):
        return [(str(x.get("name") or "").strip(), str(x.get("does") or "").strip()) if isinstance(x, dict) else ("", str(x))
                for x in r if x]
    out = []
    for part in re.split(r";\s*|\n", str(s.get("roles") or "")):
        part = part.strip().rstrip(".")
        if not part:
            continue
        m = re.match(r"^([A-Z][\w-]*(?: [A-Z][\w-]*)?)\s+(.*)$", part)
        out.append((m.group(1), m.group(2)) if m else ("", part))
    return out


def _criteria(raw, s, subs):
    out = []
    for x in raw.get("criteria") or []:
        d = x if isinstance(x, dict) else {"text": str(x)}
        if str(d.get("text") or "").strip():
            ev = d.get("evidence") or []
            out.append({"text": str(d["text"]).strip(), "ilo": str(d.get("ilo") or "").strip(), "critical": bool(d.get("critical")),
                        "evidence": [str(y) for y in (ev if isinstance(ev, list) else [ev])]})
    if out:
        return out
    # no criteria of its own: the screen's "observe" questions, each a criterion of every outcome the screen names
    for q in re.split(r"(?<=[?.])\s+|\n", str(s.get("observe") or "")):
        q = q.strip()
        if q:
            out.append({"text": q, "ilo": subs[0] if len(subs) == 1 else "", "critical": False, "evidence": []})
    return out


def spec(s, sub_texts=None, levels=None):
    """(spec, [problems]) of one simulator activity. sub_texts {sub_ilo id: its words}, levels {id: Bloom 1-6} where known."""
    raw = s.get("simulator")
    if isinstance(raw, str):        # the code alone: the writer card puts the block's fields on the screen itself
        raw = dict({k: s[k] for k in SCREEN_FIELDS if k in s}, sim=raw)
    else:
        raw = dict(raw or {})
    sub_texts, levels = sub_texts or {}, levels or {}
    subs = cs.sub_ilos_of(s)
    where = s.get("id", "?")
    probs = []
    code = str(raw.get("sim") or "").strip()
    names = sim_names()
    if not code:
        probs.append("%s: \"simulator\" names no simulator - \"sim\": one of %s" % (where, ", ".join(sorted(names))))
    elif code not in names:
        probs.append("%s: simulator %r is not in coverage/knowledge/simulators.json - add it there (a factory change) or use one "
                     "of %s" % (where, code, ", ".join(sorted(names))))
    leads = [x for x in lines(s.get("text")) if not STEP_NUM.match(x)]
    outcomes = []
    for sid in subs:
        txt = sub_texts.get(sid, "")
        lv = levels.get(sid) or ((bloom_map.ilo_level(txt) or {}).get("level") if txt else None)
        outcomes.append({"id": sid, "text": txt, "level": lv})
    goal = str(raw.get("goal") or s.get("objective") or "").strip()
    if not goal and any(o["text"] for o in outcomes):
        goal = "; ".join(o["text"].rstrip(".") for o in outcomes if o["text"]) + "."
    try:
        run_min = float(raw.get("run_minutes") or s.get("minutes") or 0)
    except (TypeError, ValueError):
        run_min = 0.0
    sp = {"id": where, "title": str(s.get("title") or "").strip(), "sim": code, "sim_name": names.get(code, code),
          "scenario": str(raw.get("scenario") or (leads[0] if leads else "")).strip(),
          "start": str(raw.get("start") or "").strip(), "goal": goal, "limits": lines(raw.get("limits")) or lines(s.get("safety")),
          "roles": _roles(raw, s), "steps": _steps(raw, s), "report": [], "criteria": _criteria(raw, s, subs),
          "injects": lines(raw.get("injects")) or lines(s.get("events")), "pages": str(raw.get("pages") or "").strip(),
          "minutes": s.get("minutes"), "run_minutes": run_min, "outcomes": outcomes,
          "debrief": (s.get("debrief") or {}) if isinstance(s.get("debrief"), dict) else {}}
    for f, why in (("scenario", "the briefing's scenario"), ("goal", "the trainee's goal")):
        if not sp[f]:
            probs.append("%s: no %s - write \"simulator\": {\"%s\": \"...\"}" % (where, why, f))
    if not sp["limits"]:
        probs.append("%s: no safety limits - the screen's \"safety\", from the simulator's own material" % where)
    if not sp["steps"]:
        probs.append("%s: no actions to do on the simulator - \"simulator\": {\"steps\": [...]} or numbered lines in \"text\"" % where)
    seen = set()
    if isinstance(raw.get("report"), str):
        probs.append("%s: the report is a sentence - write it as fields the trainee fills in: [{\"id\", \"ask\", \"kind\": %s, "
                     "...}] (a number needs no \"expect\" when the instructor judges it)" % (where, " | ".join(KINDS)))
        raw["report"] = []
    for i, f in enumerate(raw.get("report") or [], 1):
        f = dict(f) if isinstance(f, dict) else {}
        fid = str(f.get("id") or "r%d" % i)
        kind = f.get("kind") or "choice"
        bad = []
        if fid in seen:
            bad.append("its id is used twice")
        seen.add(fid)
        if kind not in KINDS:
            bad.append("kind %r is not one of %s" % (kind, ", ".join(KINDS)))
        if not str(f.get("ask") or "").strip():
            bad.append("no \"ask\"")
        opts = [str(x) for x in f.get("options") or []]
        if kind in ("choice", "multi"):
            ans = f.get("answer")
            ans = [str(x) for x in (ans if isinstance(ans, list) else [ans] if ans not in (None, "") else [])]
            if len(opts) < 2:
                bad.append("a %s needs two options or more" % kind)
            if any(x not in opts for x in ans):
                bad.append("its answer is not one of its options")
            if kind == "choice" and len(ans) > 1:
                bad.append("a choice has one answer - a multi has several")
            f["answer"] = ans
        if kind == "number" and f.get("expect") not in (None, ""):
            try:
                float(f["expect"]), float(f.get("tol") or 0), float(f.get("step") or 1)
            except (TypeError, ValueError):
                bad.append("\"expect\", \"tol\" and \"step\" are numbers")
        if bad:
            probs.append("%s: report field %s - %s" % (where, fid, "; ".join(bad)))
        f.update(id=fid, kind=kind, options=opts, ask=str(f.get("ask") or "").strip())
        sp["report"].append(f)
    if not sp["report"]:
        probs.append("%s: no report - \"simulator\": {\"report\": [...]}: the readings, times and decisions as fields, never "
                     "an essay" % where)
    ids = {f["id"] for f in sp["report"]} | {"s%d" % n for n in range(1, len(sp["steps"]) + 1)}
    if not sp["criteria"]:
        probs.append("%s: no criteria to grade the run by - \"simulator\": {\"criteria\": [...]} or the screen's \"observe\"" % where)
    for c in sp["criteria"]:
        if c["ilo"] and c["ilo"] not in subs:
            probs.append("%s: criterion \"%s\" is for outcome %s, which the screen does not name (\"sub_ilo\")" % (where, c["text"][:50], c["ilo"]))
        for ev in c["evidence"]:
            if ev not in ids:
                probs.append("%s: criterion \"%s\" names evidence %r - a report field id or a step (s1, s2 ...)" % (where, c["text"][:50], ev))
    for o in outcomes:
        if sp["criteria"] and not any(c["ilo"] in ("", o["id"]) for c in sp["criteria"]):
            probs.append("%s: outcome %s has no criterion on the grading sheet" % (where, o["id"]))
    return sp, probs


# ------------------------------------------------------------------ answer keys
def num_keys(fid, f):
    """the keys of every value a number field accepts: expect ± tol in steps of step (2 decimals at most)"""
    if f.get("expect") in (None, ""):
        return []
    v, tol, step = float(f["expect"]), float(f.get("tol") or 0), float(f.get("step") or 1) or 1.0
    n = min(int(round(tol / step)), MAX_KEYS // 2)
    return [cs.gb_key(fid, "", fmt(v + k * step)) for k in range(-n, n + 1)]


def fmt(x):
    """a value as the page writes it before its key is made: 20 -> "20", 20.5 -> "20.5" (gb_task.js num())"""
    s = ("%.2f" % x).rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


# ------------------------------------------------------------------ the trainee's page
def _clock(m):
    s = int(round(m * 60))
    return "%02d:%02d" % (s // 60, s % 60)


def trainee_page(script, sp, code, version, approved, w=None):
    w = w or WORDS["en"]
    m = cs.mid(script.get("module"))
    lang = cs_lang(script)
    stamp = ("GENERATED by course-factory %s sim_tasks.py from working_claude/script/%s.json (%s), screen %s. Do not edit: "
             "change the script and compile again." % (version, m, ("approved " + script.get("approved_hash", "")) if approved
                                                        else "DRAFT - NOT APPROVED", sp["id"]))
    o = ["<!DOCTYPE html>", '<html lang="%s">' % a(lang), "<head>", "<!-- %s -->" % stamp, '<meta charset="utf-8">',
         '<meta name="viewport" content="width=device-width, initial-scale=1, maximum-scale=1">',
         "<title>%s — %s</title>" % (e(code), e(sp["title"])),
         '<link rel="stylesheet" href="../assets/tokens.css">', '<link rel="stylesheet" href="../assets/gb_task.css">', "</head>",
         '<body class="sim" data-code="%s" data-title="%s" data-sim="%s" data-run="%d">' % (
             a(code), a(sp["title"]), a(sp["sim"]), int(round(sp["run_minutes"] * 60))),
         '<a class="gbt-topback" href="#"><span aria-hidden="true">&#9664;</span> %s</a>' % e(w["back"]),
         '<header class="sim-top"><p class="sim-id"><b>%s</b> %s</p>' % (e(code), e(sp["sim_name"])),
         '  <ol class="sim-path" aria-label="Parts">']
    for i, (k, sid) in enumerate((("brief", "simBrief"), ("run", "simRun"), ("report", "simRep")), 1):
        o.append('    <li data-for="%s"><span class="n">%d</span> %s</li>' % (sid, i, e(w[k])))
    o += ["  </ol>", "</header>", '<main class="sim-wrap">', ""]
    # 1 - the briefing: read, nothing to answer
    o += ['<section class="sim-scr on" id="simBrief">', '  <p class="sim-kick">%s · %s</p>' % (e(w["kicker"]), e(w["brief"])),
          '  <h1>%s</h1>' % e(sp["title"]), '  <dl class="sim-facts">']
    for k, v in (("sim", sp["sim_name"]), ("scenario", sp["scenario"]), ("start", sp["start"]), ("goal", sp["goal"]),
                 ("time", w["time_v"].format(m="%g" % sp["run_minutes"]) if sp["run_minutes"] else "")):
        if v:
            o.append('    <div><dt>%s</dt><dd>%s</dd></div>' % (e(w[k]), e(v)))
    o.append("  </dl>")
    if sp["limits"]:
        o += ['  <h2>%s</h2>' % e(w["limits"]), '  <ol class="sim-limits">'] + \
             ['    <li><span class="g" aria-hidden="true">&#9888;</span> %s</li>' % e(x) for x in sp["limits"]] + ["  </ol>"]
    if sp["roles"]:
        o += ['  <h2>%s</h2>' % e(w["roles"]), '  <table class="sim-roles">'] + \
             ['    <tr><th>%s</th><td>%s</td></tr>' % (e(n), e(d)) for n, d in sp["roles"]] + ["  </table>"]
    o += ['  <p class="sim-note">%s</p>' % e(w["nothing"]), "</section>", ""]
    # 2 - the checklist with the clock
    o += ['<section class="sim-scr" id="simRun">', '  <p class="sim-kick">%s · %s</p>' % (e(w["kicker"]), e(w["run"])),
          '  <div class="sim-clock" id="simClock">', '    <span class="sim-time" id="simTime" aria-live="off">00:00</span>',
          '    <span class="sim-of">%s</span>' % e(w["of"].format(t=_clock(sp["run_minutes"])) if sp["run_minutes"] else ""),
          '    <span class="sim-over" id="simOver" hidden><span aria-hidden="true">&#9201;</span> %s</span>' % e(w["over"]),
          '    <button type="button" class="sim-btn" id="simStart"><span aria-hidden="true">&#9654;</span> <span>%s</span></button>'
          % e(w["clock_start"]), "  </div>", '  <ol class="sim-steps">']
    for n, st in enumerate(sp["steps"], 1):
        o += ['    <li class="sim-step" data-n="%d">' % n, '      <span class="sim-sn">%d</span>' % n,
              '      <div class="sim-sbody"><p class="sim-do">%s</p>%s' % (
                  e(st["do"]), '<p class="sim-who">%s: %s</p>' % (e(w["who"]), e(st["who"])) if st["who"] else ""),
              '        <p class="sim-state"><span class="g" aria-hidden="true">&#9675;</span> <span class="t">%s</span></p></div>'
              % e(w["state_open"]),
              '      <div class="sim-mark"><button type="button" class="sim-btn sim-yes"><span aria-hidden="true">&#10003;</span> %s</button>'
              '<button type="button" class="sim-btn sim-no"><span aria-hidden="true">&#10005;</span> %s</button></div>'
              % (e(w["step_done"]), e(w["step_not"])), "    </li>"]
    o += ["  </ol>", '  <p class="sim-count" id="simSteps"></p>', "</section>", ""]
    # 3 - the report: fields and choices
    o += ['<section class="sim-scr" id="simRep">', '  <p class="sim-kick">%s · %s</p>' % (e(w["kicker"]), e(w["report"])),
          '  <h1>%s</h1>' % e(w["report"])]
    for n, f in enumerate(sp["report"], 1):
        fid = f["id"]
        o.append('  <fieldset class="sim-f" data-f="%s" data-kind="%s"%s%s>' % (
            a(fid), f["kind"], (' data-keys="%s"' % ",".join(num_keys(fid, f))) if f["kind"] == "number" and num_keys(fid, f) else "",
            (' data-within="%d"' % int(f["within_s"])) if f["kind"] == "time" and f.get("within_s") else ""))
        o.append('    <legend><span class="n">%d</span> %s</legend>' % (n, e(f["ask"])))
        if f["kind"] == "number":
            o += ['    <p class="sim-how">%s</p>' % e(w["type_num"]),
                  '    <label class="sim-num"><input type="text" inputmode="decimal" enterkeyhint="done" autocomplete="off" '
                  'aria-label="%s"><span class="u">%s</span></label>' % (a(f["ask"]), e(f.get("unit") or ""))]
        elif f["kind"] == "time":
            o.append('    <div class="sim-stampbox"><button type="button" class="sim-btn sim-stamp"><span aria-hidden="true">&#9201;</span> %s'
                     '</button><output class="sim-tv">%s</output></div>' % (e(w["stamp"]), e(w["no_time"])))
        else:
            o.append('    <p class="sim-how">%s</p>' % e(w["pick_all"] if f["kind"] == "multi" else w["pick_one"]))
            o.append('    <div class="sim-opts%s">' % (" multi" if f["kind"] == "multi" else ""))
            for x in f["options"]:
                o.append('      <button type="button" class="sim-opt" data-key="%s"><span class="g" aria-hidden="true"></span>'
                         '<span class="t">%s</span></button>' % (cs.gb_key(fid, x, 1 if x in f["answer"] else 0), e(x)))
            o.append("    </div>")
        o.append("  </fieldset>")
    o += ['  <p class="sim-count" id="simFields"></p>', "</section>", ""]
    o += ['<section class="sim-scr" id="simDone">', '  <p class="sim-kick">%s · %s</p>' % (e(w["kicker"]), e(w["done_h"])),
          '  <h1><span aria-hidden="true">&#10003;</span> %s</h1>' % e(w["done_h"]), '  <p class="sim-line" id="simDoneLine"></p>',
          '  <p>%s</p>' % e(w["done_next"]), "</section>", "", "</main>",
          '<div class="sim-dock"><button type="button" class="sim-btn sim-back" id="simBack" hidden>%s</button>'
          '<button type="button" class="sim-go" id="simGo">%s</button></div>' % (e(w["prev"]), e(w["go_run"]))]
    words = {k: w[k] for k in ("go_run", "go_report", "hand_in", "clock_start", "clock_pause", "clock_go_on", "state_open",
                               "state_done", "state_not", "steps_left", "fields_left", "done_line", "no_time")}
    o += ["<script>window.GB_SIM_TEXT=%s;</script>" % json.dumps(words, ensure_ascii=False).replace("</", "<\\/"),
          '<script src="../assets/gb_task.js"></script>', "</body>", "</html>", ""]
    return "\n".join(o)


def cs_lang(script):
    import compile_module as cm
    return cm.lang_code(script.get("course_language") or "English") or "en"


# ------------------------------------------------------------------ the instructor's grading sheet
def expected(f, w):
    if f["kind"] in ("choice", "multi"):
        return "; ".join(f["answer"]) if f["answer"] else w["g_any"]
    if f["kind"] == "number":
        if f.get("expect") in (None, ""):
            return w["g_any"]
        return w["g_tol"].format(v=f["expect"], u=f.get("unit") or "", t=f.get("tol") or 0).replace(" (± 0)", "")
    return w["g_within"].format(s=f["within_s"]) if f.get("within_s") else w["g_any"]


def graded_on_tablet(f):
    return bool(f["answer"]) if f["kind"] in ("choice", "multi") else bool(num_keys(f["id"], f)) if f["kind"] == "number" \
        else bool(f.get("within_s"))


def grading_sheet(script, sp, code, version, approved, w=None):
    w = w or WORDS["en"]
    m = cs.mid(script.get("module"))
    lv = {o["id"]: o["level"] for o in sp["outcomes"]}
    lvl = lambda sid: w["g_level"].format(n=lv[sid], name=bloom_map.level_name(lv[sid])) if lv.get(sid) else ""
    fields = {f["id"]: f for f in sp["report"]}
    ev_name = lambda x: (w["g_step"].format(n=x[1:]) if re.match(r"^s\d+$", x) else (fields.get(x) or {}).get("ask", x))
    o = ["<!DOCTYPE html>", '<html lang="%s">' % a(cs_lang(script)), "<head>",
         "<!-- GENERATED by course-factory %s sim_tasks.py from working_claude/script/%s.json, screen %s. Instructor only - never "
         "on a trainee tablet. Do not edit: correct the script and compile again. -->" % (version, m, sp["id"]),
         '<meta charset="utf-8">', '<meta name="viewport" content="width=device-width, initial-scale=1">',
         "<title>%s</title>" % e(w["g_title"].format(code="%s %s" % (m, code))),
         '<link rel="stylesheet" href="../assets/tokens.css">', '<link rel="stylesheet" href="../assets/gb_task.css">',
         "</head>", '<body class="sim-sheet">',
         '<a class="gbt-topback" href="../START_HERE_EXTENDED.html"><span aria-hidden="true">&#9664;</span> %s</a>' % e(w["back"]),
         '<main class="sg">',
         '<p class="sg-only">%s</p>' % e(w["g_only"]),
         '<header class="sg-head"><p class="sim-kick">%s · %s · %s</p><h1>%s</h1><p>%s</p></header>' % (
             e(m), e(code), e(sp["sim_name"]), e(sp["title"]), e(w["g_made"].format(v=version, m=m) if approved else w["g_draft"])),
         '<table class="sg-who"><tr><th>%s</th><td></td><th>%s</th><td></td></tr><tr><th>%s</th><td></td><th>%s</th>'
         '<td>&#9744; %s &#160; &#9744; %s</td></tr></table>' % (e(w["g_trainees"]), e(w["g_date"]), e(w["g_sign"]),
                                                                  e(w["g_result"]), e(w["g_passed"]), e(w["g_failed"]))]
    o += ['<h2><span class="n">1</span> %s</h2>' % e(w["g_outcomes"]), '<table class="sg-t">']
    for oc in sp["outcomes"]:
        o.append('<tr><th>%s</th><td>%s</td><td class="sg-lv">%s</td></tr>' % (e(oc["id"]), e(oc["text"]), e(lvl(oc["id"]))))
    o.append("</table>")
    o += ['<h2><span class="n">2</span> %s</h2>' % e(w["g_setup"]), '<dl class="sim-facts">']
    for k, v in ((w["sim"], sp["sim_name"]), (w["g_pages"], sp["pages"]), (w["scenario"], sp["scenario"]), (w["start"], sp["start"]),
                 (w["goal"], sp["goal"]), (w["time"], w["time_v"].format(m="%g" % sp["run_minutes"]) if sp["run_minutes"] else ""),
                 (w["roles"], "; ".join(("%s: %s" % (n, d)) if n else d for n, d in sp["roles"])),
                 (w["limits"], "; ".join(sp["limits"]))):
        if v:
            o.append('<div><dt>%s</dt><dd>%s</dd></div>' % (e(k), e(v)))
    o.append("</dl>")
    if sp["injects"]:
        o += ['<h3>%s</h3>' % e(w["g_injects"]), '<ol class="sg-list">'] + ['<li>%s</li>' % e(x) for x in sp["injects"]] + ["</ol>"]
    o += ['<h3>%s</h3>' % e(w["g_steps"]), '<ol class="sg-list">'] + ['<li>%s</li>' % e(st["do"]) for st in sp["steps"]] + ["</ol>"]
    o += ['<h2><span class="n">3</span> %s</h2>' % e(w["g_criteria"]), '<p>%s</p>' % e(w["g_rule"]),
          '<table class="sg-t sg-crit"><thead><tr>%s</tr></thead><tbody>' % "".join("<th>%s</th>" % e(x) for x in w["g_cols"])]
    for n, c in enumerate(sp["criteria"], 1):
        ilos = [c["ilo"]] if c["ilo"] else [oc["id"] for oc in sp["outcomes"]]
        o.append('<tr%s><td class="n">%d</td><td>%s%s</td><td>%s</td><td>%s</td><td class="box">&#9744;</td><td class="box">&#9744;</td></tr>' % (
            ' class="crit"' if c["critical"] else "", n, e(c["text"]),
            ' <span class="sg-crit-w"><span aria-hidden="true">&#9888;</span> %s</span>' % e(w["g_critical"]) if c["critical"] else "",
            "<br>".join(e("%s · %s" % (x, lvl(x)) if lvl(x) else x) for x in ilos), e("; ".join(ev_name(x) for x in c["evidence"]))))
    o.append("</tbody></table>")
    o += ['<h2><span class="n">4</span> %s</h2>' % e(w["g_expect"]),
          '<table class="sg-t"><thead><tr>%s</tr></thead><tbody>' % "".join("<th>%s</th>" % e(x) for x in w["g_ecols"])]
    for f in sp["report"]:
        o.append("<tr><td>%s</td><td>%s</td><td>%s</td></tr>" % (e(f["ask"]), e(expected(f, w)),
                                                                 e(w["g_auto"] if graded_on_tablet(f) else w["g_manual"])))
    o.append("</tbody></table>")
    d = sp["debrief"]
    o += ['<h2><span class="n">5</span> %s%s</h2>' % (e(w["g_debrief"]), (" · " + e(w["g_min"].format(m=d["minutes"]))) if d.get("minutes") else ""),
          '<h3>%s</h3>' % e(w["g_cover"]), '<ul class="sg-list">', '<li>%s</li>' % e(w["g_cover_fail"])]
    o += ['<li>%s</li>' % e(c["text"]) for c in sp["criteria"] if c["critical"]]
    o.append("</ul>")
    qs = lines(d.get("questions"))
    if qs:
        o += ['<h3>%s</h3>' % e(w["g_ask"]), '<ol class="sg-list">'] + ['<li>%s</li>' % e(x) for x in qs] + ["</ol>"]
    o += ["</main>", "</body>", "</html>", ""]
    return "\n".join(o)


# ------------------------------------------------------------------ the module's pages
def outcomes_of(course, script):
    """({sub_ilo id: English words}, {id: Bloom level}) from the ILO map and the architecture, where the course has them"""
    texts, levels = {}, {}
    try:
        import ilo_map
        m = ilo_map.read(course) if course else None
        for r in (ilo_map.with_english(course, ilo_map.module_rows(m, script.get("module"))) if m else []):
            texts[str(r.get("sub_ilo_id"))] = r.get("sub_ilo_en") or r.get("sub_ilo") or ""
    except Exception:                                   # a course without its map yet: the ids alone
        pass
    arch = load(workspace.claude_path(course, "architecture.json")) if course else None
    for am in (arch or {}).get("modules", []) or []:
        if str(am.get("module")).lstrip("M0") == str(script.get("module")).lstrip("M0"):
            for s in am.get("sub_ilos") or []:
                if isinstance(s, dict) and s.get("id") and isinstance(s.get("bloom"), int):
                    levels[str(s["id"])] = s["bloom"]
    return texts, levels


def load(p):
    try:
        with io.open(p, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError, TypeError):
        return None


def module_pages(script, mdir, course, version, approved, probs):
    """{path: page} for every simulator activity of the module - its trainee page and its grading sheet; problems appended"""
    import compile_module as cm
    out = {}
    screens = sim_screens(script)
    if not screens:
        probs += coverage_problems(course, script)
        return out
    texts, levels = outcomes_of(course, script)
    m = cs.mid(script.get("module"))
    for s in screens:
        sp, p = spec(s, texts, levels)
        probs += p
        code = code_of(script, s)
        href = cm.task_href(code, sp["title"], mdir, script)
        out[os.path.normpath(os.path.join(mdir, "presentation", href))] = trainee_page(script, sp, activity_code(s), version, approved)
        out[os.path.join(mdir, "instructor", "%s_%s_grading.html" % (m, code))] = grading_sheet(script, sp, code, version, approved)
    for x in ENGINE:
        canon, mine = os.path.join(cm.SKILLS, "course-task-ux", "assets", x), os.path.join(mdir, "assets", x)
        if not os.path.isfile(mine) or io.open(mine, "rb").read() != io.open(canon, "rb").read():
            probs.append("the module's copy of %s is not the factory's current one - run course-module-ui\\scripts\\"
                         "design_system.py install --update on the module folder" % x)
    probs += coverage_problems(course, script)
    return out


# ------------------------------------------------------------------ which outcomes map to a simulator
def outcome_map(course):
    """({sub_ilo id: [simulator codes]}, [codes the course lists]) - intake.json "sim_outcomes" and "simulators", and the
    proposed tasks of SIM_COVERAGE.json"""
    intake = load(workspace.claude_path(course, "intake.json")) or {} if course else {}
    listed = [str(x) for x in intake.get("simulators") or []]
    mp = {}
    raw = intake.get("sim_outcomes") or {}
    pairs = raw.items() if isinstance(raw, dict) else [(r.get("sub_ilo"), r.get("sim")) for r in raw if isinstance(r, dict)]
    for sid, codes in pairs:
        for c in (codes if isinstance(codes, list) else [codes]):
            if sid and c:
                mp.setdefault(str(sid), []).append(str(c))
    cov = load(workspace.claude_path(course, "SIM_COVERAGE.json")) if course else None
    for t in (cov or {}).get("proposed_tasks") or []:
        if t.get("sub_ilo") and t.get("simulator"):
            mp.setdefault(str(t["sub_ilo"]), []).append(str(t["simulator"]).split()[0])
    for c in sorted({c for v in mp.values() for c in v}):
        if c not in listed:
            listed.append(c)
    return {k: sorted(set(v)) for k, v in mp.items()}, listed


def coverage_problems(course, script):
    """a course listing a simulator gets at least one simulator task in every module where an outcome maps to one"""
    mp, listed = outcome_map(course)
    if not listed:
        return []
    m = cs.mid(script.get("module"))
    subs = sorted({x for s in script.get("screens", []) for x in cs.sub_ilos_of(s)})
    if not mp:
        return ["%s: the course lists the simulators %s and says no outcome they fit - intake.json \"sim_outcomes\": "
                "{\"<Sub-ILO>\": [\"<code>\"]}, so each module gets its simulator task" % (m, ", ".join(listed))]
    mapped = {sid: mp[sid] for sid in subs if sid in mp}
    if not mapped:
        return []
    have = {(str(x), (spec_code(s))) for s in sim_screens(script) for x in cs.sub_ilos_of(s)}
    if not any((sid, c) in have for sid, codes in mapped.items() for c in codes):
        return ["%s: outcome(s) %s map to the simulator(s) %s and the module has no simulator task - an activity screen with "
                "\"simulator\" (sim_tasks.py) tagged to one of them" % (
                    m, ", ".join(sorted(mapped)), ", ".join(sorted({c for v in mapped.values() for c in v})))]
    return []


def spec_code(s):
    raw = s.get("simulator")
    return str(raw if isinstance(raw, str) else (raw or {}).get("sim") or "").strip()


def check(course):
    """[problems] over every module script of the course"""
    sdir = workspace.claude_path(course, "script")
    out = []
    for f in sorted(os.listdir(sdir)) if os.path.isdir(sdir) else []:
        if re.match(r"^M\d+\.json$", f):
            script = load(os.path.join(sdir, f)) or {}
            out += coverage_problems(course, script)
            for s in sim_screens(script):
                out += spec(s)[1]
    return out


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if len(argv) >= 2 and argv[0] == "check":
        probs = check(argv[1])
        mp, listed = outcome_map(argv[1])
        print("Simulators listed: %s; outcomes mapped: %s" % (", ".join(listed) or "none",
                                                             ", ".join("%s -> %s" % (k, "/".join(v)) for k, v in sorted(mp.items())) or "none"))
        print("\n".join("  - " + p for p in probs) if probs else "Every module where an outcome maps to a simulator has a simulator task.")
        return 2 if probs else 0
    if len(argv) >= 3 and argv[0] == "show":
        script = load(workspace.claude_path(argv[1], "script", "%s.json" % cs.mid(argv[2]))) or {}
        texts, levels = outcomes_of(argv[1], script)
        for s in sim_screens(script):
            sp, p = spec(s, texts, levels)
            print("%s %s on %s: %d steps, %d report fields, %d criteria" % (code_of(script, s), s["id"], sp["sim"], len(sp["steps"]),
                                                                          len(sp["report"]), len(sp["criteria"])))
            print("\n".join("  - " + x for x in p))
        return 0
    print(__doc__)
    return 1


if __name__ == "__main__":
    sys.exit(main())
