#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Do the built slides and tasks say exactly what the operator approved? (L29)

    check_script_match.py <course folder> --module 1 [--module-dir <folder>]

WHY THIS EXISTS
The operator approves the words of a module before any HTML exists (Stage 3). That approval is
worth nothing if the deck builder then rewords a slide, drops a sentence or adds one. This check is
the QA role's proof that it did not.

HOW THE BUILT FILES ARE MARKED
Every screen built from the script carries its script id, and every piece of approved text carries
its field:

    <section class="slide" data-script="s02">
      <h2 data-script-field="title">Types of containment</h2>
      <p data-script-field="text">Independent tanks: type A, B and C.</p>
      <p data-script-field="text">Membrane tanks rely on the hull for strength.</p>

    <div data-script="q01"> <p data-script-field="question">…</p>
      <button data-script-field="opt.A" data-correct="true">…</button> <p data-script-field="feedback">…</p>

    a task answered by ordering, matching, locating, a scenario ... (2.18.0) carries each visible piece
    of its answer as <span data-script-field="answer">…</span> - in any order, since the tablet shuffles
    them - and the pieces marked right in the script carry data-correct="true" too.

    In a page that goes to the trainee tablets (2.23.0, the classroom rulebook: an answer is never readable in
    the page) the right answer is not data-correct but data-key="<gbKey(screen id, its text, 1)>" - wrong ones
    carry the key with 0 (content_script.gb_key; classroom-system.json task_page.answer_keys). Both are read.

    Operate the panel (2.38.0) shows each control with every position it can take, not only the one the script says
    it must end in: a position is marked data-state, and those extra words are the panel's own, not compared. Any
    other word the script does not have is still a finding.

WHAT IT CHECKS
  1  the script is approved, and has not changed since it was approved
  2  every screen in the script is built somewhere in the module folder, and nothing else claims a
     script id the script does not have
  3  every marked field says exactly the approved words (spacing aside); a slide's text lines match
     in order; the answer marked data-correct is the approved correct answer; a question is built for the
     group the script gives it (data-group, none = everyone), and its page's group buttons are the script's groups
  4  a slide carries no visible words outside its marked fields - except its header band, the
     source and credit lines, the text inside a drawing, controls, instructor cues, and anything
     marked data-script-ignore, which is counted in the report so QA can look at it
Exit 0 when everything matches, 1 when anything does not, 2 on bad input.
"""
from __future__ import annotations

import argparse
import glob
import hashlib
import html
import io
import json
import os
import re
import sys
from collections import Counter
from html.parser import HTMLParser

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import content_script as cs  # noqa: E402

EXEMPT_CLASSES = {"slide-kind", "src", "srcline", "credit", "mediabar", "fbtn", "dots", "gbt-topback", "photo-badge"}
EXEMPT_TAGS = {"svg", "script", "style", "button", "noscript", "template"}
VOID = {"br", "img", "hr", "input", "meta", "link", "source", "area", "base", "col", "embed", "param", "track", "wbr"}
norm = lambda s: re.sub(r"\s+", " ", s or "").strip()
unbullet = lambda s: re.sub(r"^•\s*", "", norm(s))


def approved_lines(v):
    """a field's approved lines: a list field item by item, a text field at its line breaks"""
    return [norm(x) for x in cs.lines_of(v if isinstance(v, (list, tuple)) else str(v))]


class Collect(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack = []          # (tag, attrs)
        self.screens = {}        # id -> {"fields": {field: [texts]}, "loose": [texts], "ignored": n, "correct": [fields]}
        self.buf = None

    def _ctx(self):
        sid = field = None
        exempt = False
        for tag, a in self.stack:
            if "data-script" in a:
                sid = a["data-script"]
            if "data-script-field" in a:
                field = a["data-script-field"]
            cls = set((a.get("class") or "").split())
            # data-cue is NOT here: it is an attribute that is never shown, and slides carry it on the
            # slide itself - exempting it would exempt every word on the slide.
            if tag in EXEMPT_TAGS or cls & EXEMPT_CLASSES or "data-script-ignore" in a:
                exempt = True
        return sid, field, exempt

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if "data-script" in a:
            self.screens.setdefault(a["data-script"], {"fields": {}, "flags": {}, "loose": [], "ignored": 0})
            if a.get("data-cue"):
                self.screens[a["data-script"]]["cue"] = a["data-cue"]
            if a.get("data-lines"):
                self.screens[a["data-script"]]["lines"] = a["data-lines"]
            if "data-group" in a:
                self.screens[a["data-script"]]["group"] = a["data-group"]
        if "data-script-ignore" in a:
            sid = self._ctx()[0] or a.get("data-script")
            if sid in self.screens:
                self.screens[sid]["ignored"] += 1
        if tag not in VOID:
            self.stack.append((tag, a))
            if "data-script-field" in a:
                sid = self._ctx()[0]
                if sid in self.screens:
                    self.screens[sid]["fields"].setdefault(a["data-script-field"], []).append("")
                    self.screens[sid]["flags"].setdefault(a["data-script-field"], []).append(
                        (a.get("data-correct"), a.get("data-key"), "data-state" in a))

    def handle_endtag(self, tag):
        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i][0] == tag:
                del self.stack[i:]
                break

    def handle_data(self, data):
        if not data.strip():
            # 2.52.0 - the space between two tags is part of the words: a numbered step's marker and its bold term,
            # <span class="n">3</span> <b>Gas detection</b>, read "3Gas detection" and failed the match (M02, both
            # benchmark runs). Kept as one space inside a field; norm() collapses and trims it
            sid, field, _ = self._ctx()
            if field and sid in self.screens and self.screens[sid]["fields"].get(field) and self.screens[sid]["fields"][field][-1]:
                self.screens[sid]["fields"][field][-1] += " "
            return
        sid, field, exempt = self._ctx()
        if sid not in self.screens:
            return
        s = self.screens[sid]
        if field:
            s["fields"][field][-1] += data
        elif not exempt:
            s["loose"].append(norm(data))


def without_other_taps(mech, items, built):
    """tap where it sits on a 3D scene: every other pickable part of the scene is a tap area too (a wrong tap the script
    does not list), so the built answer may hold more than the approved items; the approved ones must all be there"""
    if mech != "where_it_sits":
        return built
    extra = Counter(built) - Counter(items)
    if Counter(built) - extra != Counter(items):
        return built
    return list((Counter(built) - extra).elements())


def marked_right(sid, got, field):
    """which pieces of one field are marked right: data-key = gbKey(id, text, 1), or (the factory's own QA copy) data-correct"""
    out = []
    for text, (dc, dk, _) in zip(got["fields"].get(field, []), got["flags"].get(field, [])):
        out.append(dk.strip().lower() == cs.gb_key(sid, norm(text), 1) if dk else dc == "true")
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("course")
    ap.add_argument("--module", required=True)
    ap.add_argument("--module-dir", help="the built module's folder (default: <course>/modules/M01_<title>, or the older <course>/modules/m<N>)")
    ap.add_argument("--part", choices=("all", "instructor", "trainee"), default="all",
                    help="check only the instructor tablet's slides, or only the trainee tablet's tasks (while the other is not built yet)")
    a = ap.parse_args(argv)
    import workspace
    a.course = workspace.work_folder(a.course, create=False)   # course\ beside the material (L40)
    p = cs.paths(a.course, a.module)
    if not os.path.isfile(p["script"]):
        print("Stopped - there is no content script for module %s:\n    %s" % (a.module, p["script"]))
        return 2
    script = cs.load(p["script"])
    mdir = a.module_dir
    if not mdir:                                   # L43: modules\M01_<title>\ - the older modules\m1\ still found
        mods = os.path.join(a.course, "modules")
        new = (sorted(glob.glob(os.path.join(mods, "module%02d" % int(a.module)))) + sorted(glob.glob(os.path.join(mods, "%s_*" % cs.mid(a.module))))) \
            if str(a.module).lower() != "final" else sorted(glob.glob(os.path.join(mods, "M*_Final*")))     # L45: module01 first
        mdir = new[0] if new else os.path.join(mods, "m%s" % a.module)
    files = [f for f in glob.glob(os.path.join(mdir, "**", "*.html"), recursive=True)]
    if not files:
        print("Stopped - no built pages were found in\n    %s" % mdir)
        return 2
    found = {}
    for f in files:
        c = Collect()
        c.feed(io.open(f, encoding="utf-8", errors="replace").read())
        for sid, v in c.screens.items():
            found.setdefault(sid, dict(v, file=os.path.relpath(f, mdir)))
    probs, notes = [], []
    if not (script.get("status") == "approved" and script.get("approved_hash") == cs.content_hash(script)):
        probs.append("the content script of module %s is not approved (or changed after approval) - the slides "
                     "must be built from an approved script (L29)" % a.module)
    ids = {s["id"] for s in script["screens"]}
    for sid in sorted(set(found) - ids):
        probs.append("%s (%s) claims script id %s, which the approved script does not have" % (found[sid]["file"], sid, sid))
    part = {"all": cs.KINDS, "instructor": cs.INSTRUCTOR, "trainee": cs.TASKS}[a.part]
    screens = [s for s in script["screens"] if s["kind"] in part]
    for s in screens:
        sid = s["id"]
        where = "%s (%s)" % (cs.place(script, sid), sid)
        if sid not in found:
            probs.append("%s is not built - no page in the module carries data-script=\"%s\"" % (where, sid))
            continue
        got = found[sid]
        fields = {k: [norm(x) for x in v] for k, v in got["fields"].items()}
        if s["kind"] in cs.TASKS:
            if got.get("group", "") != cs.group_of(s):     # a question shown to the wrong trainees is not what was approved
                probs.append("%s in %s: built for the group \"%s\" - approved: \"%s\"" % (
                    where, got["file"], got.get("group", "") or "everyone", cs.group_of(s) or "everyone"))
            want = {"question": s.get("question", ""), "feedback": s.get("feedback", "")}
            if cs.uses(s, "options"):
                for L, o in zip(cs.letters(len(s.get("options", []))), s.get("options", [])):
                    want["opt." + L] = o
            for f, w in want.items():
                g = " ".join(fields.get(f, []))
                if norm(w) != g:
                    probs.append("%s in %s: %s says \"%s\" - approved: \"%s\"" % (where, got["file"], f, g or "(missing)", norm(w)))
            if cs.uses(s, "options"):
                marked = sorted(f[4:] for f in got["fields"] if f.startswith("opt.") and any(marked_right(sid, got, f)))
                if marked != sorted(cs.correct_letters(s)):
                    probs.append("%s in %s: the answer marked correct is %s - approved: %s" % (
                        where, got["file"], ", ".join(marked) or "none", s.get("correct")))
            if cs.uses(s, "answer") and cs.mech(s) != "set_value":
                items, right = cs.answer_items(s)
                built = fields.get("answer", [])
                if cs.mech(s) == "panel_operate":
                    # a control is shown with every position it can be put in (data-state), not only the one it must
                    # end in - those other positions are the panel's own words, so they are not compared
                    states = Counter(t for t, f in zip(built, got["flags"].get("answer", [])) if f[2])
                    extra = Counter(built) - Counter(norm(x) for x in items)
                    if not extra - states:
                        built = list((Counter(built) - extra).elements())
                # 2.137.4 - an order / label card no longer shows its marker number ("1 Firewall" is built "Firewall":
                # the number gave the order away, task_pages 2.137.2); compared without it on both sides
                built = without_other_taps(cs.mech(s), [norm(x) for x in items], built)
                nonum = lambda t: re.sub(r"^\d{1,2}[.)]?\s+", "", t) if cs.mech(s) in ("order", "label_diagram") else t
                if sorted(nonum(norm(x)) for x in items) != sorted(nonum(x) for x in built):
                    probs.append("%s in %s: the answer's items are not the approved ones - approved: \"%s\" / built: \"%s\"" % (
                        where, got["file"], " / ".join(norm(x) for x in items), " / ".join(built) or "(missing)"))
                elif right:
                    flagged = sorted(t for t, f in zip(built, marked_right(sid, got, "answer")) if f)
                    if flagged != sorted(norm(x) for x in right):
                        probs.append("%s in %s: the items marked right are %s - approved: %s" % (
                            where, got["file"], " / ".join(flagged) or "none", " / ".join(norm(x) for x in right)))
        else:
            if norm(s.get("title", "")) != " ".join(fields.get("title", [])):
                probs.append("%s in %s: the title says \"%s\" - approved: \"%s\"" % (
                    where, got["file"], " ".join(fields.get("title", [])) or "(missing)", norm(s.get("title", ""))))
            # a line starting with "•" is a list item; the bullet is drawn by the list, so the built line may omit it (2.25.0)
            want_lines = [unbullet(x) for x in (s.get("text") or "").split("\n") if unbullet(x)]
            got_lines = [unbullet(x) for x in fields.get("text", []) if unbullet(x)]
            if (s.get("points") or got.get("lines") == "figure") and not got_lines:
                # short points on the slide, or its drawing shown alone because it says every line (figure_said.py): the
                # full approved words are the instructor's, in the slide's notes
                cue = norm(got.get("cue"))
                if all(norm(x) in cue for x in want_lines):
                    got_lines = want_lines
            for f in cs.TASK_SLIDE_EXTRA if s["kind"] == "task-slide" else cs.SLIDE_EXTRA:
                if f in ("claim_is", "right", "drill", "seconds") or not s.get(f):
                    continue
                want_f, got_f = approved_lines(s[f]), [x for x in fields.get(f, []) if x]
                if f in ("ask", "claim", "reveal") and len(got_f) == 1:
                    want_f = [" ".join(want_f)]
                if f == "why" and len(got_f) == 1 and len(want_f) > 1 and s.get("choices"):
                    # the slide shows the right choice's reason; the other reasons are the instructor's, in the notes
                    j = ord(str(s.get("right") or "").strip().upper()[:1] or "@") - 65
                    cue = norm(got.get("cue"))
                    if 0 <= j < len(want_f) and got_f == [want_f[j]] and all(
                            norm(x) in cue for i, x in enumerate(want_f) if i != j):
                        want_f = got_f
                if want_f != got_f:
                    probs.append("%s in %s: %s says \"%s\" - approved: \"%s\"" % (where, got["file"], f, " / ".join(got_f) or "(missing)",
                                                                                   " / ".join(want_f)))
            if s.get("choices") and s.get("right"):
                marked = [L for L, fl in zip(cs.letters(len(got["flags"].get("choices", []))), got["flags"].get("choices", [])) if fl[0] == "true"]
                if marked != [s["right"].strip().upper()]:
                    probs.append("%s in %s: the choice marked right is %s - approved: %s" % (where, got["file"], ", ".join(marked) or "none", s["right"]))
            if want_lines != got_lines:
                probs.append("%s in %s: the slide text does not match the approved words - approved: \"%s\" / built: \"%s\"" % (
                    where, got["file"], " / ".join(want_lines), " / ".join(got_lines) or "(missing)"))
            if got["loose"]:
                probs.append("%s in %s: words on the slide that are not in the approved script: \"%s\"" % (
                    where, got["file"], " / ".join(got["loose"])[:300]))
        if got["ignored"]:
            notes.append("%s in %s: %d element(s) marked data-script-ignore - look at them" % (where, got["file"], got["ignored"]))
    # a page with questions for one group asks the trainee their group with the script's own names, every group once
    groups = cs.groups_of(script)
    for rel in sorted({v["file"] for v in found.values() if v.get("group")}):
        page = io.open(os.path.join(mdir, rel), encoding="utf-8", errors="replace").read()
        shown = [(g, norm(html.unescape(n))) for g, n in re.findall(
            r'data-pick="([^"]*)"[^>]*>.*?<span class="grp-name">(.*?)</span>', page, re.S)]
        if shown != [(g, norm(n)) for g, n in groups.items()]:
            probs.append("%s: its group buttons are %s - approved: %s" % (
                rel, ", ".join("%s %s" % x for x in shown) or "(none)", ", ".join("%s %s" % x for x in groups.items())))
    if probs:
        print("The built module does not say exactly what the operator approved:\n")
        for x in probs:
            print("  - " + x)
        print("\n  What to do: the slide or task changes back to the approved words - or, if the new wording is\n"
              "  better, it goes to the operator as a change to the script (content_script.py propose), and is\n"
              "  built only once they have approved it.")
    else:
        print("Every screen of module %s%s says exactly what the operator approved (%d screens)." % (
            a.module, "" if a.part == "all" else " on the %s tablet" % a.part, len(screens)))
    for x in notes:
        print("  note: " + x)
    return 1 if probs else 0


if __name__ == "__main__":
    sys.exit(main())
