# -*- coding: utf-8 -*-
"""interact_pages - the trainee screens of the GB_MECH mechanics (true or false, check a colleague, work it out), for
task_pages.py.

The formats are scripts/interact_formats.py; the runtime is course-task-ux/assets/gb_task.js part 1 (GB_MECH), which
reads what is built here. As every task page: the words are the approved script's, each with
data-script-field="answer"; the right answers are keys, never words the page shows as right.
"""
from __future__ import annotations

import json
import os
import re
import sys

import compile_module as cm
import content_script as cs
import kit3d_still

sys.path.insert(0, os.path.join(os.path.dirname(cs.__file__)))
import interact_formats as fm  # noqa: E402

TYPES = fm.TYPES
e, a = cm.e, cm.a
k = cs.gb_key


def needs_3d(q, b):
    """no GB_MECH mechanic draws a 3D scene"""
    return False


def needs_n2d(q):
    """tap where it sits draws its map with n2d.js"""
    return cs.mech(q) == "where_it_sits"


def map_spec(b, mdir, figdir, probs, where):
    """the map figure the build sheet names, checked as the deck checks it (n2d_check.py, and gate 7 for its photos), or None"""
    sys.path.insert(0, os.path.join(cm.SKILLS, "course-visuals", "n2d", "scripts"))
    import n2d_check
    rel = (b.get("figure") or "").strip().replace("\\", "/")
    if not rel.lower().endswith(cm.N2D_SPEC):
        probs.append("%s: 'tap where it sits' is answered on a map figure - name its .n2d.json (form map) in the build sheet (\"figure\")" % where)
        return None
    body, err = cm.read_figure(mdir, rel, figdir)
    if err:
        probs.append("%s: its map %s %s" % (where, rel, err))
        return None
    try:
        spec = json.loads(body)
    except ValueError as x:
        probs.append("%s: its map %s is not valid JSON - %s" % (where, rel, x))
        return None
    if not isinstance(spec, dict) or spec.get("form") != "map":
        probs.append("%s: %s is not a map figure (\"form\": \"map\", course-visuals\\n2d\\SPEC.md)" % (where, rel))
        return None
    found = n2d_check.check(spec) + cm.map_photo_problems(spec, mdir)
    probs += ["%s: its map %s is refused - %s" % (where, rel, p) for p in found]
    return None if found else spec


def map_lab(sid, part, spec, where, probs):
    """the map drawn with no numbers, each spot keyed: tapping the part the question names is right"""
    def norm(s):
        return re.sub(r"\s+", " ", s).strip().lower()
    if norm(part) not in [norm(s["name"]) for s in spec["spots"]]:
        probs.append("%s: \"%s\" is not a spot of its map - the answer is one of: %s" % (where, part, ", ".join(s["name"] for s in spec["spots"])))
        return []
    # the page is one folder down from the module (tasks\, assessment\): its photos are ../assets/img/...
    spots = [dict(s, img="../" + s["img"]) if s.get("img") else dict(s) for s in spec["spots"]]
    data = json.dumps(dict(spec, spots=spots, steps=[{}], tap=True), ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    keys = "".join('<li data-spot="%d" data-key="%s"%s>%s</li>' % (
        i, k(sid, s["name"], 1 if norm(s["name"]) == norm(part) else 0),
        ' data-script-field="answer"' if norm(s["name"]) == norm(part) else "", e(s["name"])) for i, s in enumerate(spec["spots"], 1))
    return ['    <div class="lab gi-map" data-lab="map">',
            '      <div class="mp-stage" data-n2d="#n2-%s"></div>' % a(sid),
            '      <script type="application/json" id="n2-%s">%s</script>' % (a(sid), data),
            '      <ul class="mp-keys" hidden>%s</ul>' % keys,
            "    </div>"]


def scene_tap(q, b, sid, part, mdir, figdir, where, probs):
    """'tap where it sits' on a 3D-kit scene: the scene drawn still with no labels, every pickable part a tap area at the
    place it has on the still (the kit's own projection of the part's box); the part the question names is the right one"""
    import task_pages as tp
    rel = b["figure"].strip().replace("\\", "/")
    body, err = cm.read_figure(mdir, rel, figdir)
    if err:
        probs.append("%s: its 3D scene %s %s" % (where, rel, err))
        return []
    png, why = kit3d_still.still_png(body, mdir, os.path.join(mdir, cm.KIT3D_PARTS.replace("/", os.sep)), tap=True)
    if why:
        probs.append("%s: its 3D scene %s - %s" % (where, rel, why))
        return []
    spec = json.loads(body)
    boxes = kit3d_still.still_boxes(mdir, png)
    names = {}                                          # part id -> the words it is known by: its labels, its name, its id
    for p in spec.get("parts") or []:
        if p.get("id"):
            names[p["id"]] = [p.get("name") or ""]
    for lb in spec.get("labels") or []:
        if lb.get("part") in names and lb.get("text"):
            names[lb["part"]].insert(0, lb["text"])

    def norm(s):
        return re.sub(r"\s+", " ", str(s)).strip().lower()
    spots = [(pid, next((x for x in names.get(pid, []) + [pid] if x), pid)) for pid in boxes]
    hit = [pid for pid in boxes if norm(part) in [norm(x) for x in names.get(pid, []) + [pid]]]
    if len(hit) != 1:
        probs.append("%s: \"%s\" is %s of the 3D scene %s - the answer is the words of one part's label or name, or its id (parts that can be tapped: %s)"
                     % (where, part, "none" if not hit else "more than one", rel, ", ".join(sorted(x for _, x in spots))))
        return []
    fig = tp.photo_fig(q, b, png, mdir, probs, where, still=True)
    if not fig:
        return []
    lines = []
    for pid, label in sorted(spots, key=lambda s: -boxes[s[0]][2] * boxes[s[0]][3]):      # a small part is on top of a large one
        x = boxes[pid]
        lines.append('      <button type="button" class="hot" style="left:%s%%;top:%s%%;width:%s%%;height:%s%%" data-script-field="answer" '
                     'data-key="%s"><span class="vh">%s</span></button>' % (x[0], x[1], x[2], x[3], k(sid, label, 1 if pid == hit[0] else 0), e(label)))
    return ['    <div class="stage"><div class="ga" data-fig="%s" data-zoom="button"%s>' % (a(fig.name), fig.ar()), "      " + fig.html(True)] + lines + ["    </div></div>"]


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
    elif m == "where_it_sits":
        if (b.get("figure") or "").strip().lower().endswith(cm.KIT3D_SPEC):
            out += scene_tap(q, b, sid, d["part"], mdir, figdir, where, probs)
            return out, ""
        spec = map_spec(b, mdir, figdir, probs, where)
        out += map_lab(sid, d["part"], spec, where, probs) if spec else []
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
    if m == "where_it_sits":
        return ["<b>%s</b> - its place on the map %s" % (e(d["part"]), e(os.path.basename(b.get("figure") or "")))]
    return []


def round_words(dec):
    return "as a whole number" if dec == 0 else "to 1 decimal place" if dec == 1 else "to %d decimal places" % dec
