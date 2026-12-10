#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""The independent subject check of a module's pictures - made in the picture pass, before the build.

    picture_check.py queue  <course> --module 1                     the pictures that need a look, with what each slot names
    picture_check.py record <course> --module 1 --file assets/img/x.jpg --checker "<name>" --sees "<what it shows>"
                            --subject-match yes|partly|no --subject-kind component|place|drawing|screen|other
                            [--ship-context aboard|ashore|neutral: not for a drawing or a screen] [--wrong classroom,studio,...] [--part "<pin or tap area>"]
                            [--picker "<name>"] [--note "<words>"]
    picture_check.py accept <course> --module 1 --file assets/img/x.jpg --by "<a named person>" --reason "<why it stays>"
    picture_check.py status <course> --module 1                     one line a picture: pass, accepted, stand-in, or what is missing

WHY THIS EXISTS
The agent that picks a photograph also wrote its "shows" in _photo_meta.json, and the off-topic gate read that
description - so a wrong photograph passed its own check (a recording studio on an unmanned-machinery-space slide, a
classroom on a purifier panel, a shore plant room on a ship slide). A SEPARATE agent now looks at each picture and writes
what it sees, whether that is what the slide, question or task names, and whether it is a ship. The checker is never the
picker; both names are recorded. The verdict is kept per picture with the file's hash, so a changed file needs a new look.

THE VERDICT passes when
  * the subject match is "yes" - the picture is the thing the slide names (and the part a pin or tap area names)
  * no wrong-subject flag is raised (classroom, studio, trade_fair, warehouse, hobby_kit, shore_plant, other)
  * the ship context is "aboard"; "neutral" only for a component that looks the same at sea and ashore (a key switch, a
    relay) - a room, a panel or a place must be aboard
  * the checker is not the picker
A verdict is current while the file's hash (or that of the original kept when the build enlarged it) is the one it was made for and every slot the picture is on was judged. A
named person may `accept` a picture with a reason; that is the only escape. Phase A placeholders and "photo_to_take"
stand-ins are not looked at - the pre-check flags them.

The verdicts are in working_claude/picture_checks/M01.json, keyed by the picture's path in the module folder.
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), "course-factory", "compile", "scripts"))

WRONG = ("classroom", "studio", "trade_fair", "warehouse", "hobby_kit", "shore_plant", "other")
MATCH = ("yes", "partly", "no")
CONTEXT = ("aboard", "ashore", "neutral")
KIND = ("component", "place", "drawing", "screen", "other")
NO_SHIP = ("drawing", "screen")        # kinds that need no ship-context call
UNRECORDED = "unrecorded"              # the picker of a picture from a course built before the check existed
FOLDER = "picture_checks"
UNKNOWN = "unknown"


def sha(path):
    h = hashlib.sha256()
    with io.open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def hashes(course, mid, path):
    """the hashes a verdict may have been made for: the file, and the original the compile kept when it enlarged the file
    (working_claude/photo_originals/M01/<name>) - the look was at the picture as it was found"""
    out = {sha(path)} if os.path.isfile(path) else set()
    keep = os.path.join(course, "working_claude", "photo_originals", mid, os.path.basename(path))
    if os.path.isfile(keep):
        out.add(sha(keep))
    return out


def key(rel):
    return str(rel or "").replace("\\", "/")


def store_path(course, mid):
    return os.path.join(course, "working_claude", FOLDER, "%s.json" % mid)


def load(course, mid):
    try:
        return json.load(io.open(store_path(course, mid), encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def save(course, mid, data):
    p = store_path(course, mid)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with io.open(p, "w", encoding="utf-8", newline="\n") as f:
        json.dump(data, f, ensure_ascii=False, indent=2, sort_keys=True)
        f.write("\n")


def course_of(mdir):
    """the course (work) folder above a module folder: the first one up that holds working_claude"""
    d = os.path.abspath(mdir)
    for _ in range(4):
        d = os.path.dirname(d)
        if os.path.isdir(os.path.join(d, "working_claude")):
            return d
    return ""


def failing(rec):
    """why a verdict does not pass - a line the person reads - or '' when it passes"""
    if not isinstance(rec, dict):
        return "no verdict"
    why = []
    if rec.get("subject_match") != "yes":
        why.append("it is %s the thing the slide names (checker sees: %s)"
                   % ("not" if rec.get("subject_match") == "no" else "only partly", str(rec.get("sees") or "")[:120]))
    flags = [f for f in rec.get("wrong_subject") or [] if f]
    if flags:
        why.append("wrong-subject flag: " + ", ".join(flags))
    ctx = rec.get("ship_context")
    if rec.get("subject_kind") in NO_SHIP:
        pass                                    # a drawing or a screenshot is no place: aboard or ashore does not apply
    elif ctx == "ashore":
        why.append("it is ashore, not aboard")
    elif ctx == "neutral" and rec.get("subject_kind") != "component":
        why.append("a room, a panel or a place must be aboard, not neutral")
    elif ctx not in CONTEXT:
        why.append("no ship context recorded")
    checker, picker = str(rec.get("checked_by") or "").strip(), str(rec.get("picked_by") or "").strip()
    if not checker:
        why.append("no checker named")
    elif picker and checker.lower() == picker.lower():
        why.append("the checker is the picker (%s) - a different agent looks" % checker)
    return "; ".join(why)


def state(course, mid, rel, path, slots=(), picker=""):
    """(name, record): 'accepted' (a named person's accept for this very file), 'pass', 'fail' (the verdict is current and does
    not pass), 'stale' (the file or a slot changed since the look), or 'none'"""
    rec = load(course, mid).get(key(rel))
    if not rec:
        return "none", None
    if rec.get("sha256") not in hashes(course, mid, path):
        return "stale", rec
    acc = rec.get("accepted") if isinstance(rec.get("accepted"), dict) else None
    if acc and str(acc.get("by") or "").strip() and str(acc.get("reason") or "").strip():
        return "accepted", rec
    if not set(slots) <= set(rec.get("slots") or []):
        return "stale", rec
    if picker and str(rec.get("checked_by") or "").strip().lower() == picker.strip().lower():
        return "fail", dict(rec, picked_by=picker)
    return ("fail" if failing(rec) else "pass"), rec


def checker_sees(mdir, rel):
    """what the independent checker saw in a picture, for the off-topic gate: its words when a current verdict exists, else
    None. The picker's own "shows" is never what a verdict is read from"""
    course = course_of(mdir)
    if not course:
        return None
    path = os.path.join(mdir, rel)
    for mid, rec in _all(course):
        r = rec.get(key(rel))
        if r and os.path.isfile(path) and r.get("sha256") in hashes(course, mid, path):
            if isinstance(r.get("accepted"), dict):
                return None
            return " ".join(x for x in (str(r.get("sees") or ""), str(r.get("part") or "")) if x)
    return None


def checker_verdict(mdir, rel):
    """the current verdict of the independent checker on this very file ({"subject_match", "wrong_subject", "sees", ...}),
    else None - not for an accepted picture (a named person's call) or a file nobody looked at"""
    course = course_of(mdir)
    if not course:
        return None
    path = os.path.join(mdir, rel)
    for mid, rec in _all(course):
        r = rec.get(key(rel))
        if r and os.path.isfile(path) and r.get("sha256") in hashes(course, mid, path):
            return None if isinstance(r.get("accepted"), dict) else r
    return None


def _all(course):
    d = os.path.join(course, "working_claude", FOLDER)
    try:
        names = sorted(n for n in os.listdir(d) if re.match(r"^(?:M\d+|FINAL)\.json$", n))
    except OSError:
        return
    for n in names:
        yield n[:-5], load(course, n[:-5])


def stand_in(rel):
    return os.path.basename(rel).startswith("_placeholder_")


def slot_text(script, sid):
    """what the script says a slot names: its title, words, question, the picture's own words, any pins or areas"""
    import content_script as cs
    s = next((x for x in script.get("screens", []) if x.get("id") == sid), {})
    out = {"id": sid, "title": s.get("title") or "", "text": " ".join(cs.lines_of(s.get("text"))) if s.get("text") else "",
           "question": s.get("question") or "", "options": s.get("options") or []}
    try:
        out["picture_shows"] = cs.picture_of(s)["shows"]
    except Exception:
        out["picture_shows"] = ""
    return out


def needs(course, module):
    """[{file, sha256, state, slots, picker, stand_in, slides}] - every shipped picture of the module with its state"""
    import content_script as cs
    import compile_module as cm
    import precheck
    mid = cs.mid(module)
    mdir, _ = cm.module_folder(course, module)
    bp = cm.build_path(course, module)
    build = json.load(io.open(bp, encoding="utf-8")) if os.path.isfile(bp) else {}
    sp = cs.paths(course, module)["script"]
    script = cs.load(sp) if os.path.isfile(sp) else {}
    slots = {}
    for sid, rel, _ in precheck.sheet_photos(build):
        slots.setdefault(rel, []).append(sid)
    out = []
    for rel, ids in sorted(slots.items()):
        path = os.path.join(mdir, rel)
        if not os.path.isfile(path):
            continue
        meta = cm.photo_meta(mdir, rel)
        picker = str(meta.get("picked_by") or meta.get("found_by") or "")
        st, _ = state(course, mid, rel, path, ids, picker)
        sheet = (build.get("screens") or {})
        pins = {sid: {k: sheet[sid][k] for k in ("areas", "pins", "hotspots") if sheet.get(sid, {}).get(k)} for sid in ids if sid in sheet}
        out.append({"file": rel, "sha256": sha(path), "state": st, "slots": sorted(set(ids)), "picker": picker,
                    "slides": [dict(slot_text(script, sid), pins=pins.get(sid, {})) for sid in sorted(set(ids))]})
    return out


def cmd_queue(a):
    import content_script as cs
    course, mid = _course(a)
    todo = [n for n in needs(course, a.module) if n["state"] != "pass" and n["state"] != "accepted"]
    out = os.path.join(course, "working_claude", FOLDER, "%s.queue.json" % mid)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with io.open(out, "w", encoding="utf-8", newline="\n") as f:
        json.dump(todo, f, ensure_ascii=False, indent=2)
    print("%d picture(s) of %s need a subject look (written to %s)" % (len(todo), mid, out))
    for n in todo:
        print("  %-5s %s  on %s  (picked by %s)" % (n["state"], n["file"], ", ".join(n["slots"]), n["picker"] or "not recorded"))
    return 0


def cmd_record(a):
    import content_script as cs
    import compile_module as cm
    course, mid = _course(a)
    mdir, _ = cm.module_folder(course, a.module)
    rel = key(a.file)
    path = os.path.join(mdir, rel)
    if not os.path.isfile(path):
        print("Stopped - %s is not in the module folder" % rel)
        return 2
    wrong = [w.strip() for w in (a.wrong or "").split(",") if w.strip()]
    bad = [w for w in wrong if w not in WRONG]
    if bad:
        print("Stopped - wrong-subject flags are %s, not %s" % (", ".join(WRONG), ", ".join(bad)))
        return 2
    meta = cm.photo_meta(mdir, rel)
    picker = a.picker or str(meta.get("picked_by") or meta.get("found_by") or "")
    note = (a.note or "").strip()
    if not picker:
        # a course built before the check existed: its pictures carry no picker. Record the look and say so
        picker = UNRECORDED
        note = (note + " " if note else "") + "the picture's record names no picker (picked_by), so the checker cannot be shown to differ from it"
    if a.subject_kind not in NO_SHIP and not a.ship_context:
        print("Stopped - give --ship-context aboard|ashore|neutral (a drawing or a screen needs none: --subject-kind drawing|screen)")
        return 2
    if picker.strip().lower() == a.checker.strip().lower():
        print("Stopped - the checker %s is the picker: another agent looks" % a.checker)
        return 2
    slots = sorted({sid for n in needs(course, a.module) if n["file"] == rel for sid in n["slots"]})
    data = load(course, mid)
    data[rel] = {"sha256": sha(path), "slots": slots, "sees": a.sees.strip(), "part": (a.part or "").strip(),
                 "subject_match": a.subject_match, "subject_kind": a.subject_kind, "ship_context": a.ship_context or "",
                 "wrong_subject": wrong, "picked_by": picker, "checked_by": a.checker.strip(), "note": note}
    save(course, mid, data)
    why = failing(data[rel])
    print("%s: %s" % (rel, ("does not pass - " + why) if why else "passes"))
    return 0


def cmd_accept(a):
    import compile_module as cm
    course, mid = _course(a)
    mdir, _ = cm.module_folder(course, a.module)
    rel = key(a.file)
    path = os.path.join(mdir, rel)
    if not os.path.isfile(path):
        print("Stopped - %s is not in the module folder" % rel)
        return 2
    if not a.by.strip() or not a.reason.strip():
        print("Stopped - an accept names a person and gives a reason")
        return 2
    data = load(course, mid)
    rec = data.get(rel) or {"slots": [], "picked_by": "", "checked_by": ""}
    rec.update(sha256=sha(path), accepted={"by": a.by.strip(), "reason": a.reason.strip()})
    data[rel] = rec
    save(course, mid, data)
    print("%s: accepted by %s" % (rel, a.by.strip()))
    return 0


def cmd_status(a):
    course, mid = _course(a)
    bad = 0
    for n in needs(course, a.module):
        st = n["state"]
        bad += st not in ("pass", "accepted")
        print("  %-8s %s  on %s" % (st, n["file"], ", ".join(n["slots"])))
    return 1 if bad else 0


def _course(a):
    import content_script as cs
    import workspace
    return workspace.work_folder(a.course, create=False), cs.mid(a.module)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("queue", "record", "accept", "status"):
        p = sub.add_parser(name)
        p.add_argument("course")
        p.add_argument("--module", required=True)
        if name in ("record", "accept"):
            p.add_argument("--file", required=True)
    r = sub.choices["record"]
    r.add_argument("--checker", required=True)
    r.add_argument("--sees", required=True)
    r.add_argument("--subject-match", required=True, choices=MATCH)
    r.add_argument("--subject-kind", required=True, choices=KIND)
    r.add_argument("--ship-context", default="", choices=CONTEXT + ("",))
    r.add_argument("--wrong", default="")
    r.add_argument("--part", default="")
    r.add_argument("--picker", default="")
    r.add_argument("--note", default="")
    c = sub.choices["accept"]
    c.add_argument("--by", required=True)
    c.add_argument("--reason", required=True)
    a = ap.parse_args(argv)
    return {"queue": cmd_queue, "record": cmd_record, "accept": cmd_accept, "status": cmd_status}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
