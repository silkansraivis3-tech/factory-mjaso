# -*- coding: utf-8 -*-
"""interact_pages - the trainee screens of the GB_MECH mechanics (true or false, check a colleague, work it out), for
task_pages.py.

The formats are scripts/interact_formats.py; the runtime is course-task-ux/assets/gb_task.js part 1 (GB_MECH), which
reads what is built here. As every task page: the words are the approved script's, each with
data-script-field="answer"; the right answers are keys, never words the page shows as right.
"""
from __future__ import annotations

import os
import sys

import compile_module as cm
import content_script as cs

sys.path.insert(0, os.path.join(os.path.dirname(cs.__file__)))
import interact_formats as fm  # noqa: E402

TYPES = fm.TYPES
e, a = cm.e, cm.a
k = cs.gb_key


def needs_3d(q, b):
    """no GB_MECH mechanic draws a 3D scene"""
    return False


def question_html(n, q, b, mdir, figdir, probs, w, shuffle, opt_buttons):
    """the markup of one question of a GB_MECH mechanic: (lines, extra attributes of the section)"""
    sid, m = q["id"], cs.mech(q)
    where = "%s (%s)" % (q.get("set") or "", sid)
    p2, d, _, _, words = fm.parse(m, q)
    if p2:
        probs += ["%s: %s" % (where, x) for x in p2]
        return [], ""
    out, extra = [], ' data-lab-type="%s"' % m
    if m == "true_false":
        import task_pages as tp
        pics = tp.answer_pictures(q, b, [c["text"] for c in d["cards"]], mdir, probs, where)   # a picture behind each card's claim
        out.append('    <div class="lab gi-swipe" data-lab="swipe">')
        for c in shuffle(sid, d["cards"], key=lambda x: x["text"]):
            out.append('      <div class="sw-card%s" data-key="%s">%s<p class="sw-st" data-script-field="answer">%s</p>%s</div>'
                       % (" pic" if pics else "", k(sid, c["text"], "true" if c["true"] else "false"),
                          pics.get(c["text"], "").replace('class="tl-img"', 'class="sw-img"'), e(c["text"]),
                          '<p class="sw-why" data-script-field="answer">%s</p>' % e(c["why"]) if c["why"] else ""))
        out.append("    </div>")
    elif m == "critique":
        out.append('    <div class="lab gi-crit" data-lab="critique">')
        for c in d["claims"]:
            # every claim offers "keep it as written", last, whether or not it is right: a sheet without it would tell the
            # trainee the claim was wrong
            fixes = [(i, o) for i, o in enumerate(c["opts"]) if o]
            opts = shuffle(sid + c["text"], fixes, key=lambda x: x[1]) + [(c["opts"].index("") if "" in c["opts"] else -1, "")]
            btns = "".join('<button type="button" class="cr-o" data-o="%s" data-key="%s"%s>%s</button>'
                           % (a(o or "*"), k(sid, c["text"] + " => " + (o or "*"), 1 if i == c["right"] else 0),
                              ' data-script-field="answer"' if o else "", e(o)) for i, o in opts)
            out.append('      <div class="cr-claim"><p class="cr-text" data-script-field="answer">%s</p>%s</div>' % (e(c["text"]), btns))
        out.append("    </div>")
    elif m == "calculate":
        step = 10 ** -d["dec"]
        ks = sorted({k(sid, d["unit"], "%.*f" % (dd, v)) for v, dd in fm.steps(d["value"] - d["tol"], d["value"] + d["tol"], step)})
        out.append('    <div class="lab gi-calc" data-lab="calc" data-unit="%s" data-dec="%d" data-keys="%s">' % (a(d["unit"]), d["dec"], " ".join(ks)))
        if d["reads"]:
            out.append('      <div class="cl-dev">%s</div>' % "".join('<p class="cl-read" data-script-field="answer">%s</p>' % e(r) for r in d["reads"]))
        if d["rows"]:
            out.append('      <table class="cl-sheet">%s</table>' % "".join(
                "<tr>%s</tr>" % "".join('<%s data-script-field="answer">%s</%s>' % (t, e(c), t) for c in r)
                for r, t in ((r, "th" if i == 0 else "td") for i, r in enumerate(d["rows"]))))
        out.append("    </div>")
    return out, extra


def key_lines(q, b, w):
    """the instructor's answer key (answer_key.py) for a GB_MECH mechanic - what is right, in the script's words"""
    m = cs.mech(q)
    p2, d, _, _, _ = fm.parse(m, q)
    if p2:
        return []
    if m == "true_false":
        return ["%s – <b>%s</b>" % (e(c["text"]), "true" if c["true"] else "false") for c in d["cards"]]
    if m == "critique":
        return ["%s → <b>%s</b>" % (e(c["text"]), e(c["opts"][c["right"]]) or "right as written") for c in d["claims"]]
    if m == "calculate":
        return ["<b>%g %s</b> ± %g, given %s" % (d["value"], e(d["unit"]), d["tol"], e(round_words(d["dec"])))]
    return []


def round_words(dec):
    return "as a whole number" if dec == 0 else "to 1 decimal place" if dec == 1 else "to %d decimal places" % dec
