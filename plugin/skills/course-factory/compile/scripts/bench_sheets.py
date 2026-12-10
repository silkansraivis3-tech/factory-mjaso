# -*- coding: utf-8 -*-
"""Hands-on practicals: an activity done at REAL equipment becomes a bench sheet on the trainee's tablet, where the trainee
records what the real instrument showed, and a printable instructor sheet, both built from the approved script.

    python bench_sheets.py show <course> <module>     what each hands-on activity would build, in words

HOW A SCRIPT DECLARES ONE
  An activity screen with "instrument", "equipment" and "record" (the format, minutes, steps, roles, safety, criteria and
  debrief are the activity's own, as always):

    {"id": "a02", "kind": "activity", "minutes": 45, "title": "Measure the insulation resistance of the pump motor",
     "instrument": "500 V insulation tester",                       the real instrument the trainee works with
     "equipment": ["Pump motor on the trainer", "Proving unit"],    the rig (a string or a list)
     "setup": "...",                                                 what the instructor prepares (else the notes' "Set-up" line)
     "steps": [{"do": "...", "watch": "what the instructor watches"}],   else the numbered lines of "text"
     "record": [                                                     what the trainee writes down from the real readings
       {"id": "ir", "ask": "Insulation resistance at 60 s", "kind": "number", "unit": "MOhm", "min": 1, "limit": ">= 1 MOhm"},
       {"id": "v", "ask": "Test voltage", "kind": "number", "unit": "V"},
       {"id": "note", "ask": "What I noticed", "kind": "text"},
       {"id": "call", "ask": "Verdict", "kind": "choice", "options": ["Accept", "Reject"]}],
     "criteria": [{"item": "...", "critical": true, "short": "..."}], "mistakes": ["..."]}

  A number may carry "min" and / or "max" (its limit or expected range) and "limit" (how it is worded; else made from them).
  A reading outside it is flagged on the tablet and its verdict and reason must be written. Readings are the trainee's own:
  nothing in the page is a key or an expected value, and the tablet grades none of them. The critical criteria, observed by the
  instructor on the tablet at the end, decide pass or fail.

  An activity with no "record" still gets a sheet: a list "report" of fields is the record; a sentence "report" ("The record:
  motor, value in megohm, ...") is cut into fields; otherwise "What I measured" and "What I decided and why". The build says so.

WHAT IT BUILDS (compile_module.py, with the task pages)
  tasks/bench<N>_<title>.html           the trainee's bench sheet: briefing (instrument, rig, its photo, safety) -> the steps as
                                        a checklist at the equipment -> the record -> the instructor's observation -> handed in.
                                        Saved like the other task pages (gb_task.js, gb-task-done, kind "bench").
  instructor/MNN_<CODE>_bench.html      the instructor's sheet, printable, one A4 page (bench_print.py): time and group, rig and
                                        set-up, safety, the steps with what to watch, expected readings and limits, critical
                                        criteria, debrief, common mistakes, the record handed in. A field the script lacks is an
                                        empty line, and a build note.
  handout/MNN_<CODE>_practical.html     the trainee's printable sheet: the steps and blanks for the real readings.
  Both books of a whole course (every activity, trainee and instructor, to PDF): python bench_print.py book <course> --pdf
"""
from __future__ import annotations

import io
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
import sim_tasks as st  # noqa: E402
import workspace  # noqa: E402

KINDS = ("number", "choice", "multi", "time", "text")
MARKERS = ("record", "instrument", "equipment", "hands_on")
EQUIPMENT_FORMATS = ("demonstration", "planted-defect", "fault-finding")
STEP_NUM = re.compile(r"^\s*(\d+)[.)]?\s+(.*)$")
NUMBERY = re.compile(r"\b(value|reading|voltage|resistance|temperature|current|pressure|frequency|speed|flow|ratio|index|level)\b", re.I)
UNIT_IN = re.compile(r"\bin ([A-Za-z%°Ωµ/]+)\s*$")
e, a = st.e, st.a

WORDS = {"en": {
    "kicker": "Hands-on practical", "brief": "Briefing", "run": "At the equipment", "report": "Record", "sign": "Instructor sign-off",
    "done_h": "Handed in", "instrument": "Instrument", "equipment": "Rig and equipment", "task": "What you do", "time": "Time",
    "time_v": "{m} min at the equipment", "safety": "Safety - read it before you touch anything", "roles": "Roles",
    "nothing": "Nothing to write yet. Read it, then go to the equipment and work with the real instrument.",
    "prev": "Previous", "go_run": "Start the practical", "go_report": "Record the readings", "go_sign": "Hand to the instructor",
    "hand_in": "Hand in", "back": "Back", "clock_start": "Start the clock", "clock_pause": "Pause", "clock_go_on": "Go on",
    "of": "of {t}", "over": "Over time", "step_done": "Done", "step_not": "Could not do it", "state_open": "Not yet",
    "state_done": "Done at {t}", "state_not": "Not done", "steps_left": "{n} of {of} steps marked",
    "fields_left": "{n} of {of} answered", "no_time": "--:--", "pick_one": "Choose one", "pick_all": "Choose all that apply",
    "type_num": "Type what the instrument showed", "type_text": "Write it in your own words", "stamp": "Take the time from the clock",
    "limit": "Limit", "flagged": "outside the limit", "flag_msg": "Outside the limit ({l}). Check the reading, then say what you decide.",
    "verdict": "Your verdict on this reading", "accept": "Accept it", "reject": "Reject it - repeat or report",
    "why": "Why - the reason for your verdict", "own": "These are your own readings from the real equipment. Nobody marks them against a key.",
    "sign_note": "Hand the tablet to your instructor. The instructor marks what was observed at the equipment.",
    "observed": "Observed", "not_observed": "Not observed", "critical": "critical - fails the practical if missed",
    "done_line": "Steps done: {d} of {of} · time on the clock {t}", "done_next": "Your instructor debriefs the practical with you.",
    "who": "Who", "photo_to_take": "The photograph of this equipment is still to be taken.",
    "plain_measured": "What I measured (each value with its unit)", "plain_decided": "What I decided, and why",
    "crit_ask": "Instructor: {t}",
}}


# ------------------------------------------------------------------ which activities
def is_bench(s):
    """a hands-on activity: one that names a real instrument, equipment or record, or runs at the equipment by its format or
    its own words - and is not a simulator task (sim_tasks.py)"""
    if s.get("kind") != "activity" or s.get("simulator"):
        return False
    if any(s.get(k) for k in MARKERS) or s.get("format") in EQUIPMENT_FORMATS:
        return True
    try:
        import additional_materials as am
        return am.classify(" ".join(str(s.get(f) or "") for f in ("title", "text"))) == "equipment"
    except Exception:
        return False


def declared(s):
    """the writer named the real equipment or the record fields (not a legacy activity read by its words)"""
    return bool(s.get("record") or s.get("instrument") or s.get("equipment") or s.get("hands_on"))


def bench_screens(script):
    return [s for s in script.get("screens", []) if is_bench(s)]


def code_of(script, s):
    return "BENCH%d" % ([x["id"] for x in bench_screens(script)].index(s["id"]) + 1)


def href(script, s, mdir):
    import compile_module as cm
    return cm.task_href(code_of(script, s), s.get("title") or "", mdir, script)


def sheet_name(script, s):
    return "%s_%s_bench.html" % (cs.mid(script.get("module")), st.activity_code(s))


# ------------------------------------------------------------------ the spec
def _list(x):
    if isinstance(x, list):
        return [str(y).strip() for y in x if str(y).strip()]
    return [y.strip() for y in re.split(r"[;\n]", x) if y.strip()] if isinstance(x, str) else []


def _num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def limit_text(f):
    if f.get("limit"):
        return str(f["limit"]).strip()
    lo, hi, u = f.get("min"), f.get("max"), (f.get("unit") or "").strip()
    if lo not in (None, "") and hi not in (None, ""):
        return ("%s - %s %s" % (lo, hi, u)).strip()
    if lo not in (None, ""):
        return (">= %s %s" % (lo, u)).strip()
    if hi not in (None, ""):
        return ("<= %s %s" % (hi, u)).strip()
    return ""


def _sentence(text, rx):
    """the first sentence of the notes that matches rx (the script's own words, none added)"""
    for part in re.split(r"(?<=[.!?])\s+", str(text or "")):
        if re.search(rx, part, re.I):
            return part.strip()
    return ""


def derive_record(s):
    """([fields], how) for an activity with no "record": a list "report" is the fields; a sentence is cut at its colon into
    one field per item; otherwise a plain two-field sheet"""
    rep = s.get("report")
    if isinstance(rep, list) and rep:
        return [dict(x) if isinstance(x, dict) else {"ask": str(x)} for x in rep], "report list"
    if isinstance(rep, str) and ":" in rep:
        items = [x.strip(" .") for x in re.split(r",\s*|\s+and\s+", rep.split(":", 1)[1]) if x.strip(" .")]
        if len(items) >= 2:
            out = []
            for i, it in enumerate(items, 1):
                num = bool(NUMBERY.search(it))
                u = UNIT_IN.search(it)
                ask = it[:1].upper() + (UNIT_IN.sub("", it).strip() if u else it)[1:]
                out.append({"id": "r%d" % i, "ask": ask, "kind": "number" if num else "text",
                            "unit": u.group(1) if num and u else ""})
            return out, "report sentence"
    return [{"id": "measured", "ask": WORDS["en"]["plain_measured"], "kind": "text"},
            {"id": "decided", "ask": WORDS["en"]["plain_decided"], "kind": "text"}], "plain"


def spec(s, sub_texts=None, levels=None, build=None):
    """(spec, [problems], [notes]) of one hands-on activity. Problems only for what the writer declared; a legacy activity is
    read by its words and only noted."""
    sub_texts, levels = sub_texts or {}, levels or {}
    where = s.get("id", "?")
    probs, notes = [], []
    decl = declared(s)
    subs = cs.sub_ilos_of(s)
    inst = s.get("instrument")
    inst = str(inst.get("name") if isinstance(inst, dict) else inst or "").strip()
    rig = _list(s.get("equipment"))
    if decl and not inst and not rig:
        probs.append("%s: a hands-on activity names the real instrument or equipment - \"instrument\": \"<the tool the trainee "
                     "uses>\" and \"equipment\": [\"<the rig>\"]" % where)
    raw = s.get("record")
    how = "record"
    if raw in (None, "", []):
        raw, how = derive_record(s)
        if decl:
            probs.append("%s: names real equipment but no \"record\" - \"record\": [{\"id\", \"ask\", \"kind\": %s, \"unit\", "
                         "\"min\" / \"max\" or \"limit\"}] the readings the trainee writes from the real instrument"
                         % (where, " | ".join(KINDS)))
        else:
            notes.append("%s: a hands-on activity with no \"instrument\", \"equipment\" or \"record\" - its bench sheet is made "
                         "from its %s; name the real instrument and the record fields in the script" % (where, how))
    fields, seen = [], set()
    for i, f in enumerate(raw if isinstance(raw, list) else [], 1):
        f = dict(f) if isinstance(f, dict) else {}
        fid, kind = str(f.get("id") or "r%d" % i), f.get("kind") or "number"
        bad = []
        if fid in seen:
            bad.append("its id is used twice")
        seen.add(fid)
        if kind not in KINDS:
            bad.append("kind %r is not one of %s" % (kind, ", ".join(KINDS)))
        if not str(f.get("ask") or "").strip():
            bad.append("no \"ask\"")
        opts = [str(x) for x in f.get("options") or []]
        if kind in ("choice", "multi") and len(opts) < 2:
            bad.append("a %s needs two options or more" % kind)
        if kind == "number":
            for k in ("min", "max"):
                if f.get(k) not in (None, "") and _num(f.get(k)) is None:
                    bad.append("\"%s\" is a number" % k)
            lo, hi = _num(f.get("min")), _num(f.get("max"))
            if lo is not None and hi is not None and lo > hi:
                bad.append("\"min\" is above \"max\"")
            if decl and not str(f.get("unit") or "").strip():
                bad.append("a reading carries its \"unit\"")
        if bad and decl:
            probs.append("%s: record field %s - %s" % (where, fid, "; ".join(bad)))
        f.update(id=fid, kind=kind if kind in KINDS else "text", options=opts, ask=str(f.get("ask") or "").strip(),
                 unit=str(f.get("unit") or "").strip())
        fields.append(f)
    if decl and not fields:
        probs.append("%s: \"record\" holds no fields" % where)
    steps = []
    for x in s.get("steps") or []:
        d = x if isinstance(x, dict) else {"do": str(x)}
        if str(d.get("do") or "").strip():
            steps.append({"do": str(d["do"]).strip(), "watch": str(d.get("watch") or "").strip()})
    leads, numbered = [], []
    for ln in cs.lines_of(s.get("text")):
        m = STEP_NUM.match(ln)
        if m:
            numbered.append({"do": m.group(2).strip(), "watch": ""})
        else:
            leads.append(ln)
    steps = steps or numbered
    if not steps:
        probs.append("%s: no steps to do at the equipment - numbered lines in \"text\" or \"steps\"" % where) if decl else \
            notes.append("%s: no numbered steps for the checklist" % where)
    crit = []
    for x in s.get("criteria") or []:
        d = x if isinstance(x, dict) else {"item": str(x)}
        t = str(d.get("item") or d.get("text") or "").strip()
        if t:
            crit.append({"text": t, "short": str(d.get("short") or "").strip(), "critical": bool(d.get("critical")),
                         "ilo": str(d.get("ilo") or "").strip()})
    if not crit:
        for q in re.split(r"(?<=[?.])\s+|\n", str(s.get("observe") or "")):
            if q.strip():
                crit.append({"text": q.strip(), "short": "", "critical": False, "ilo": ""})
    if not crit:
        notes.append("%s: no criteria for the instructor to observe - \"criteria\": [{\"item\", \"critical\"}]" % where)
    roles = st._roles({}, s)
    group = ""
    if roles and not roles[0][0] and ":" in roles[0][1]:
        g, _, rest = roles[0][1].partition(":")
        if 1 <= len(g.split()) <= 4:
            group, roles = g.strip(), [("", rest.strip())] + roles[1:]
    outcomes = []
    for sid in subs:
        txt = sub_texts.get(sid, "")
        lv = levels.get(sid) or ((bloom_map.ilo_level(txt) or {}).get("level") if txt else None)
        outcomes.append({"id": sid, "text": txt, "level": lv})
    b = (build or {}).get(s.get("id")) or {}
    notes_text = str(s.get("notes") or "")
    sp = {"id": where, "title": str(s.get("title") or "").strip(), "instrument": inst, "equipment": rig, "photo": str(b.get("photo") or ""),
          "photo_wanted": s.get("visual_kind") == "photo_to_take" or b.get("visual_kind") == "photo_to_take",
          "lead": leads[0] if leads else "", "safety": st.lines(s.get("safety")), "roles": roles, "group": group, "steps": steps,
          "record": fields, "criteria": crit, "minutes": s.get("minutes"), "format": str(s.get("format") or ""),
          "outcomes": outcomes, "how": how, "declared": decl,
          "setup": str(s.get("setup") or "").strip() or _sentence(notes_text, r"^set-?up"),
          "start": str(s.get("start") or "").strip(), "injects": st.lines(s.get("events")), "goal": str(s.get("goal") or "").strip(),
          "scenario": str(s.get("scenario") or "").strip(),
          "supervision": _list(s.get("supervision")) or [x for x in [_sentence(notes_text, r"\b(stops?|in charge|checks every)\b")] if x],
          "mistakes": _list(s.get("mistakes")), "case": [c for c in (s.get("case_data") or []) if isinstance(c, dict)],
          "report": s.get("report") if isinstance(s.get("report"), str) else "",
          "debrief": s.get("debrief") if isinstance(s.get("debrief"), dict) else {}}
    return sp, probs, notes


# ------------------------------------------------------------------ the trainee's bench sheet
def _clock(m):
    n = int(round(m * 60))
    return "%02d:%02d" % (n // 60, n % 60)


def _field(o, n, f, w, follow=False):
    fid = f["id"]
    lo, hi = f.get("min"), f.get("max")
    attrs = ""
    if f["kind"] == "number":
        attrs = "".join(' data-%s="%s"' % (k, a(str(v))) for k, v in (("lo", lo), ("hi", hi)) if v not in (None, ""))
    when = ' data-when="%s" hidden' % a(f["when"]) if f.get("when") else ""
    role = ' data-role="criterion"' + (' data-crit="1"' if f.get("critical") else "") if f.get("criterion") else ""
    o.append('  <fieldset class="sim-f" data-f="%s" data-kind="%s"%s%s%s>' % (a(fid), f["kind"], attrs, when, role))
    o.append('    <legend><span class="n">%s</span> %s</legend>' % (n if n else "", e(f["ask"])))
    if f["kind"] == "number":
        lim = limit_text(f)
        o.append('    <p class="sim-how">%s%s</p>' % (e(w["type_num"]), (" · %s: %s" % (e(w["limit"]), e(lim))) if lim else ""))
        o.append('    <label class="sim-num"><input type="text" inputmode="decimal" enterkeyhint="done" autocomplete="off" '
                 'aria-label="%s"><span class="u">%s</span></label>' % (a(f["ask"]), e(f["unit"])))
        if lim and (lo not in (None, "") or hi not in (None, "")):
            o.append('    <p class="bench-flag" hidden><span aria-hidden="true">&#9888;</span> %s</p>' % e(w["flag_msg"].format(l=lim)))
    elif f["kind"] == "text":
        o.append('    <p class="sim-how">%s</p>' % e(w["type_text"]))
        o.append('    <textarea class="bench-text" rows="3" aria-label="%s"></textarea>' % a(f["ask"]))
    elif f["kind"] == "time":
        o.append('    <div class="sim-stampbox"><button type="button" class="sim-btn sim-stamp"><span aria-hidden="true">&#9201;</span> %s'
                 '</button><output class="sim-tv">%s</output></div>' % (e(w["stamp"]), e(w["no_time"])))
    else:
        o.append('    <p class="sim-how">%s</p>' % e(w["pick_all"] if f["kind"] == "multi" else w["pick_one"]))
        o.append('    <div class="sim-opts%s">' % (" multi" if f["kind"] == "multi" else ""))
        right = f.get("answer_right") or []
        for x in f["options"]:
            o.append('      <button type="button" class="sim-opt" data-key="%s"><span class="g" aria-hidden="true"></span>'
                     '<span class="t">%s</span></button>' % (cs.gb_key(fid, x, 1 if x in right else 0), e(x)))
        o.append("    </div>")
    o.append("  </fieldset>")


def trainee_page(script, sp, code, version, approved, mdir=None, probs=None, w=None):
    import compile_module as cm
    w = w or WORDS["en"]
    m = cs.mid(script.get("module"))
    stamp = ("GENERATED by course-factory %s bench_sheets.py from working_claude/script/%s.json (%s), screen %s. Do not edit: "
             "change the script and compile again." % (version, m, ("approved " + script.get("approved_hash", "")) if approved
                                                        else "DRAFT - NOT APPROVED", sp["id"]))
    run_min = float(sp["minutes"] or 0)
    o = ["<!DOCTYPE html>", '<html lang="%s">' % a(st.cs_lang(script)), "<head>", "<!-- %s -->" % stamp, '<meta charset="utf-8">',
         '<meta name="viewport" content="width=device-width, initial-scale=1, maximum-scale=1">',
         "<title>%s — %s</title>" % (e(code), e(sp["title"])),
         '<link rel="stylesheet" href="../assets/tokens.css">', '<link rel="stylesheet" href="../assets/gb_task.css">', "</head>",
         '<body class="sim bench" data-kind="bench" data-code="%s" data-title="%s" data-sim="%s" data-run="%d">' % (
             a(code), a(sp["title"]), a(sp["instrument"] or "bench"), int(round(run_min * 60))),
         '<a class="gbt-topback" href="#"><span aria-hidden="true">&#9664;</span> %s</a>' % e(w["back"]),
         '<header class="sim-top"><p class="sim-id"><b>%s</b> %s</p>' % (e(code), e(sp["instrument"] or w["kicker"])),
         '  <ol class="sim-path" aria-label="Parts">']
    for i, (k, sid) in enumerate((("brief", "simBrief"), ("run", "simRun"), ("report", "simRep"), ("sign", "simSign")), 1):
        o.append('    <li data-for="%s"><span class="n">%d</span> %s</li>' % (sid, i, e(w[k])))
    o += ["  </ol>", "</header>", '<main class="sim-wrap">', ""]
    # 1 - the briefing: the instrument, the rig, its photograph, the safety line
    o += ['<section class="sim-scr on" id="simBrief">', '  <p class="sim-kick">%s · %s</p>' % (e(w["kicker"]), e(w["brief"])),
          '  <h1>%s</h1>' % e(sp["title"])]
    photo = ""
    if sp["photo"] and mdir:
        if os.path.isfile(os.path.join(mdir, sp["photo"])):
            meta = cm.photo_meta(mdir, sp["photo"])
            credit = cm.credit_line(meta)
            photo = '<figure class="bench-photo"><img src="../%s" alt="%s"%s>%s</figure>' % (
                a(sp["photo"].replace("\\", "/")), a(sp["instrument"] or sp["title"]),
                (' data-about="%s"' % a(meta.get("description") or "")) + ((' data-credit="%s"' % a(credit)) if credit else ""),
                ('<figcaption>%s</figcaption>' % e(credit)) if credit else "")
        elif probs is not None:
            probs.append("%s: its \"photo\" %s is not in the module folder" % (sp["id"], sp["photo"]))
    elif sp["photo_wanted"]:
        photo = '<p class="sim-note">%s</p>' % e(w["photo_to_take"])
    if photo:
        o.append("  " + photo)
    o.append('  <dl class="sim-facts">')
    for k, v in (("instrument", sp["instrument"]), ("equipment", "; ".join(sp["equipment"])), ("task", sp["lead"] or sp["goal"]),
                 ("time", w["time_v"].format(m="%g" % run_min) if run_min else "")):
        if v:
            o.append('    <div><dt>%s</dt><dd>%s</dd></div>' % (e(w[k]), e(v)))
    o.append("  </dl>")
    if sp["safety"]:
        o += ['  <h2>%s</h2>' % e(w["safety"]), '  <ol class="sim-limits">'] + \
             ['    <li><span class="g" aria-hidden="true">&#9888;</span> %s</li>' % e(x) for x in sp["safety"]] + ["  </ol>"]
    if sp["roles"]:
        o += ['  <h2>%s</h2>' % e(w["roles"]), '  <table class="sim-roles">'] + \
             ['    <tr><th>%s</th><td>%s</td></tr>' % (e(n), e(d)) for n, d in sp["roles"]] + ["  </table>"]
    o += ['  <p class="sim-note">%s</p>' % e(w["nothing"]), "</section>", ""]
    # 2 - the steps at the real equipment
    o += ['<section class="sim-scr" id="simRun">', '  <p class="sim-kick">%s · %s</p>' % (e(w["kicker"]), e(w["run"])),
          '  <div class="sim-clock" id="simClock">', '    <span class="sim-time" id="simTime" aria-live="off">00:00</span>',
          '    <span class="sim-of">%s</span>' % e(w["of"].format(t=_clock(run_min)) if run_min else ""),
          '    <span class="sim-over" id="simOver" hidden><span aria-hidden="true">&#9201;</span> %s</span>' % e(w["over"]),
          '    <button type="button" class="sim-btn" id="simStart"><span aria-hidden="true">&#9654;</span> <span>%s</span></button>'
          % e(w["clock_start"]), "  </div>", '  <ol class="sim-steps">']
    for n, step in enumerate(sp["steps"], 1):
        o += ['    <li class="sim-step" data-n="%d">' % n, '      <span class="sim-sn">%d</span>' % n,
              '      <div class="sim-sbody"><p class="sim-do">%s</p>' % e(step["do"]),
              '        <p class="sim-state"><span class="g" aria-hidden="true">&#9675;</span> <span class="t">%s</span></p></div>'
              % e(w["state_open"]),
              '      <div class="sim-mark"><button type="button" class="sim-btn sim-yes"><span aria-hidden="true">&#10003;</span> %s</button>'
              '<button type="button" class="sim-btn sim-no"><span aria-hidden="true">&#10005;</span> %s</button></div>'
              % (e(w["step_done"]), e(w["step_not"])), "    </li>"]
    o += ["  </ol>", '  <p class="sim-count" id="simSteps"></p>', "</section>", ""]
    # 3 - the record: the trainee's own readings, a limit flagged
    o += ['<section class="sim-scr" id="simRep">', '  <p class="sim-kick">%s · %s</p>' % (e(w["kicker"]), e(w["report"])),
          '  <h1>%s</h1>' % e(w["report"]), '  <p class="sim-note">%s</p>' % e(w["own"])]
    n = 0
    for f in sp["record"]:
        n += 1
        _field(o, n, f, w)
        if f["kind"] == "number" and (f.get("min") not in (None, "") or f.get("max") not in (None, "")):
            _field(o, "", {"id": f["id"] + "_verdict", "ask": w["verdict"], "kind": "choice", "options": [w["accept"], w["reject"]],
                           "when": f["id"]}, w)
            _field(o, "", {"id": f["id"] + "_why", "ask": w["why"], "kind": "text", "when": f["id"]}, w)
    o += ['  <p class="sim-count" id="simFields"></p>', "</section>", ""]
    # 4 - the instructor's observation of the criteria
    o += ['<section class="sim-scr" id="simSign">', '  <p class="sim-kick">%s · %s</p>' % (e(w["kicker"]), e(w["sign"])),
          '  <h1>%s</h1>' % e(w["sign"]), '  <p class="sim-note">%s</p>' % e(w["sign_note"])]
    for i, c in enumerate(sp["criteria"], 1):
        t = c["text"] + (" (%s)" % w["critical"] if c["critical"] else "")
        _field(o, i, {"id": "crit%d" % i, "ask": t, "kind": "choice", "options": [w["observed"], w["not_observed"]],
                      "answer_right": [w["observed"]], "criterion": True, "critical": c["critical"]}, w)
    o += ['  <p class="sim-count" id="simSignCount"></p>', "</section>", ""]
    o += ['<section class="sim-scr" id="simDone">', '  <p class="sim-kick">%s · %s</p>' % (e(w["kicker"]), e(w["done_h"])),
          '  <h1><span aria-hidden="true">&#10003;</span> %s</h1>' % e(w["done_h"]), '  <p class="sim-line" id="simDoneLine"></p>',
          '  <p>%s</p>' % e(w["done_next"]), "</section>", "", "</main>",
          '<div class="sim-dock"><button type="button" class="sim-btn sim-back" id="simBack" hidden>%s</button>'
          '<button type="button" class="sim-go" id="simGo">%s</button></div>' % (e(w["prev"]), e(w["go_run"]))]
    import json
    words = {k: w[k] for k in ("go_run", "go_report", "go_sign", "hand_in", "clock_start", "clock_pause", "clock_go_on", "state_open",
                               "state_done", "state_not", "steps_left", "fields_left", "done_line", "no_time", "flagged")}
    o += ["<script>window.GB_SIM_TEXT=%s;</script>" % json.dumps(words, ensure_ascii=False).replace("</", "<\\/"),
          '<script src="../assets/gb_task.js"></script>', "</body>", "</html>", ""]
    return "\n".join(o)


# ------------------------------------------------------------------ the instructor's sheet
def instructor_sheet(script, sp, code, version, approved, w=None):
    """returns (page, [fields the script lacks]) - every fact is the script's; a missing one is an empty line"""
    import bench_print
    return bench_print.instructor_page(script, sp, code, version, approved, w or WORDS["en"])


def trainee_print(script, sp, code, version, approved, w=None):
    """the trainee's bench sheet on paper (A4): the same facts, blanks for the readings, signature lines"""
    import bench_print
    return bench_print.trainee_page(script, sp, code, version, approved, w or WORDS["en"])


# ------------------------------------------------------------------ the module's pages
def module_pages(script, mdir, course, version, approved, probs, build=None):
    """{path: page} for every hands-on activity of the module - the trainee's bench sheet and the instructor's sheet; the
    problems of declared ones appended to probs; the build notes printed"""
    import compile_module as cm
    out = {}
    screens = bench_screens(script)
    if not screens:
        return out
    texts, levels = st.outcomes_of(course, script)
    for s in screens:
        sp, p, notes = spec(s, texts, levels, build)
        probs += p
        code = code_of(script, s)
        out[os.path.normpath(os.path.join(mdir, "presentation", href(script, s, mdir)))] = trainee_page(
            script, sp, st.activity_code(s), version, approved, mdir, probs)
        page, gaps = instructor_sheet(script, sp, st.activity_code(s), version, approved)
        out[os.path.join(mdir, "instructor", sheet_name(script, s))] = page
        out[os.path.join(mdir, "handout", sheet_name(script, s).replace("_bench.html", "_practical.html"))] = trainee_print(
            script, sp, st.activity_code(s), version, approved)
        for x in notes:
            cm.note_once("Note: " + x)
        if gaps:
            cm.note_once("Note: %s instructor sheet - the script lacks %s; the sheet shows an empty line for each" % (
                st.activity_code(s), "; ".join(gaps)))
    for x in st.ENGINE:
        canon, mine = os.path.join(cm.SKILLS, "course-task-ux", "assets", x), os.path.join(mdir, "assets", x)
        if not os.path.isfile(mine) or io.open(mine, "rb").read() != io.open(canon, "rb").read():
            probs.append("the module's copy of %s is not the factory's current one - run course-module-ui\\scripts\\"
                         "design_system.py install --update on the module folder" % x)
    return out


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if len(argv) >= 3 and argv[0] == "show":
        script = st.load(workspace.claude_path(argv[1], "script", "%s.json" % cs.mid(argv[2]))) or {}
        texts, levels = st.outcomes_of(argv[1], script)
        for s in bench_screens(script):
            sp, p, notes = spec(s, texts, levels)
            print("%s %s: instrument %r, %d equipment, %d steps, %d record fields (%s), %d criteria" % (
                code_of(script, s), s["id"], sp["instrument"], len(sp["equipment"]), len(sp["steps"]), len(sp["record"]), sp["how"],
                len(sp["criteria"])))
            print("\n".join("  - " + x for x in p + notes))
        return 0
    print(__doc__)
    return 1


if __name__ == "__main__":
    sys.exit(main())
