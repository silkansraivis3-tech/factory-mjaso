# -*- coding: utf-8 -*-
"""The practical tasks on paper: one A4 page a task, in the NOVIKONTAS look (navy band with the official logo, a meta row, a
grey safety box, numbered steps, a "fail if you miss" box, checkboxes for the criteria, signature lines).

    python bench_print.py book <course> [--pdf]     both books of the whole course: every activity, trainee and instructor
                                                     -> <course>\\additional-materials\\practical-books\\

The module build writes one page per hands-on activity (bench_sheets.py): the instructor's beside MNN_PLAN.html and the
trainee's printable sheet in handout\\. This file is their one layout. The logo and Raleway are the factory's own files
(plugin/resources/brand, course-module-ui/templates/fonts), copied beside the books, never redrawn.
Every fact is the script's; what it lacks is an empty line for the writer, listed in a build note.
"""
from __future__ import annotations

import html
import io
import json
import os
import re
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SKILLS = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
for p in (HERE, os.path.normpath(os.path.join(HERE, "..", "..", "scripts"))):
    if p not in sys.path:
        sys.path.insert(0, p)

import bench_sheets as bs  # noqa: E402
import bloom_map  # noqa: E402
import content_script as cs  # noqa: E402
import sim_tasks as st  # noqa: E402
import workspace  # noqa: E402

BRAND = os.path.join(os.path.dirname(SKILLS), "resources", "brand")
LOGO = os.path.join(BRAND, "novikontas_logo.svg")
FONT = os.path.join(SKILLS, "course-module-ui", "templates", "fonts", "raleway-variable.ttf")
e = bs.e

CSS = """
@font-face{font-family:Raleway;src:url('%(font)s');font-weight:100 900}
@page{size:A4;margin:16mm 15mm 16mm 15mm}
*{box-sizing:border-box}
html{-webkit-print-color-adjust:exact;print-color-adjust:exact}
body{font-family:Raleway,Arial,sans-serif;font-weight:500;color:#011111;font-size:10.5pt;line-height:1.45;margin:0}
.cover{height:262mm;display:flex;flex-direction:column;justify-content:space-between;page-break-after:always}
.cover .logo{width:58mm;height:20mm;margin:14mm 0 0 0;background:url('%(logo)s') no-repeat left center/contain}
.cover h1{font-weight:700;font-size:30pt;line-height:1.15;color:#0a2463;margin:0 0 6mm}
.cover .sub{font-weight:600;font-size:15pt;color:#415c8f;margin:0}
.cover .band{background:#0a2463;color:#fff;padding:9mm 10mm}
.cover .band p{margin:0 0 2mm}.cover .band b{font-weight:700}
.toc{page-break-after:always}.toc h2{font-weight:700;color:#0a2463;font-size:18pt;margin:0 0 6mm}
.toc table{width:100%%;border-collapse:collapse}.toc td{padding:1.6mm 0;border-bottom:1px solid #e7ebf0;vertical-align:top}
.toc td.c{width:22mm;color:#415c8f;font-weight:600}.toc td.m{width:16mm;text-align:right;color:#415c8f}
.task{page-break-before:always}
.task:first-child{page-break-before:avoid}
.head{background:#0a2463;color:#fff;padding:6mm 7mm 5mm;margin:0 0 5mm;display:flex;justify-content:space-between;align-items:flex-start;gap:8mm}
.head .k{font-weight:600;font-size:9pt;letter-spacing:.08em;text-transform:uppercase;color:#53a7db;margin:0 0 1.5mm}
.head h2{font-weight:700;font-size:16pt;line-height:1.2;margin:0}
.head .logo{flex:0 0 auto;width:44mm;height:15mm;background:#fff url('%(logo)s') no-repeat center/contain;border:2mm solid #fff}
.meta{display:flex;flex-wrap:wrap;gap:0;margin:0 0 5mm;border:1px solid #e7ebf0}
.meta div{padding:2mm 4mm;border-right:1px solid #e7ebf0}.meta div:last-child{border-right:0}
.meta dt{font-weight:600;font-size:8pt;text-transform:uppercase;letter-spacing:.06em;color:#415c8f}
.meta dd{margin:0;font-weight:700;color:#0a2463}
h3{font-weight:700;color:#0a2463;font-size:11.5pt;margin:5mm 0 1.5mm}
p{margin:1mm 0}
ol.steps{margin:0;padding:0;list-style:none;counter-reset:s}
ol.steps li{counter-increment:s;position:relative;padding:1.6mm 0 1.6mm 11mm;border-bottom:1px solid #e7ebf0}
ol.steps li::before{content:counter(s);position:absolute;left:0;top:1.2mm;width:7mm;height:7mm;background:#53a7db;color:#fff;
  font-weight:700;text-align:center;line-height:7mm}
ol.steps .watch{display:block;color:#415c8f;font-size:9.5pt}
ul{margin:0;padding-left:5mm}li{margin:.8mm 0}
ul.box{list-style:none;padding:0}ul.box li{display:flex;gap:3mm;align-items:flex-start}
.sq{flex:0 0 auto;width:4mm;height:4mm;border:1.4px solid #0a2463;margin-top:.8mm}
.safe{background:#e7ebf0;padding:3mm 4mm;margin:4mm 0}.safe b{color:#0a2463}
.fail{border:1.5px solid #0a2463;padding:3mm 4mm;margin:4mm 0}.fail h3{margin-top:0}
table.rec{width:100%%;border-collapse:collapse;margin-top:1mm}table.rec th{font-size:8.5pt;text-align:left;color:#415c8f;padding:1.5mm 3mm}
table.rec td{border:1px solid #c9d2de;padding:2.4mm 3mm}table.rec td.fill{width:34%%;color:#415c8f}
table.rec td.lim{width:24%%;color:#415c8f;font-size:9.5pt}
.lines{border-bottom:1px solid #c9d2de;height:8mm}
.sign{display:grid;grid-template-columns:1fr 1fr 1fr;gap:6mm;margin-top:8mm}
.sign div{border-top:1px solid #011111;padding-top:1mm;font-size:8.5pt;color:#415c8f}
.none{color:#8a97aa;font-style:italic}
.gap{color:#8a97aa;margin:1.5mm 0}
"""


def _gapper(gaps):
    def gap(what):
        gaps.append(what)
        return '<p class="gap"><span class="sq" style="display:inline-block"></span> To be written in the script - %s: ' \
               '______________________________</p>' % e(what)
    return gap


def _ul(items, cls=""):
    return '<ul class="%s">%s</ul>' % (cls, "".join("<li>%s</li>" % e(i) for i in items))


def _boxes(items):
    return '<ul class="box">%s</ul>' % "".join("<li><span class='sq'></span><span>%s</span></li>" % e(i) for i in items)


def _head(sp, module_label, code, who, where):
    meta = [("Time", "%g min" % float(sp["minutes"]) if sp["minutes"] else ""), ("Group", sp["group"]),
            ("Format", sp["format"].replace("-", " ").capitalize()), ("Where", where),
            ("Sub-ILO", ", ".join(o["id"] for o in sp["outcomes"]))]
    return ('<div class="head"><div><p class="k">%s · Practical %s · %s</p><h2>%s</h2></div>'
            '<div class="logo" role="img" aria-label="NOVIKONTAS"></div></div><dl class="meta">%s</dl>' % (
                e(module_label), e(code), who, e(sp["title"]),
                                          "".join("<div><dt>%s</dt><dd>%s</dd></div>" % (k, e(v)) for k, v in meta if v)))


def _where(sp):
    return "At the real equipment" if (sp["instrument"] or sp["equipment"]) else "Workshop / rig"


def _situation(sp):
    return " ".join(x for x in (sp["scenario"], sp["lead"], sp["goal"]) if x)


def trainee_section(sp, module_label, code):
    """one A4 page for the trainee: what to do at the real equipment and the blanks to write the real readings in"""
    o = [_head(sp, module_label, code, "Trainee", _where(sp))]
    if _situation(sp):
        o.append("<h3>The situation</h3><p>%s</p>" % e(_situation(sp)))
    rig = ([sp["instrument"]] if sp["instrument"] else []) + sp["equipment"]
    if rig:
        o.append("<h3>The instrument and the rig</h3>" + _ul(rig))
    if sp["roles"]:
        o.append("<h3>Who does what</h3><p>%s</p>" % e("; ".join(("%s: %s" % (x, y)) if x else y for x, y in sp["roles"])))
    if sp["safety"]:
        o.append('<div class="safe"><b>Safety.</b> %s</div>' % e(" ".join(sp["safety"])))
    if sp["steps"]:
        o.append('<h3>Steps at the equipment</h3><ol class="steps">%s</ol>' % "".join("<li>%s</li>" % e(x["do"]) for x in sp["steps"]))
    o.append("<h3>Record what the instrument shows</h3>")
    rows = []
    for f in sp["record"]:
        lim = bs.limit_text(f) if f["kind"] == "number" else ("  /  ".join(f["options"]) if f["options"] else "")
        rows.append("<tr><td>%s</td><td class='fill'>%s</td><td class='lim'>%s</td></tr>" % (
            e(f["ask"]), ("&nbsp;" * 14 + e(f["unit"])) if f["kind"] == "number" else "", e(("Limit: " + lim) if lim and f["kind"] == "number" else lim)))
    o.append("<table class='rec'><tr><th>Reading</th><th>Your value</th><th></th></tr>%s</table>" % "".join(rows))
    if any(f["kind"] == "number" and (f.get("min") not in (None, "") or f.get("max") not in (None, "")) for f in sp["record"]):
        o.append("<p>A reading outside its limit: write your verdict (accept or reject) and the reason.</p>"
                 "<div class='lines'></div><div class='lines'></div>")
    elif not sp["record"] or sp["how"] == "plain":
        o.append("<div class='lines'></div><div class='lines'></div><div class='lines'></div>")
    fails = [c["text"] for c in sp["criteria"] if c["critical"]]
    if fails:
        o.append('<div class="fail"><h3>You fail the task if you miss</h3>%s</div>' % _ul(fails))
    o.append('<div class="sign"><div>Trainee</div><div>Date</div><div>Instructor</div></div>')
    return '<section class="task">%s</section>' % "".join(o)


def instructor_section(sp, module_label, code):
    """(one A4 page for the instructor, [what the script lacks]) - a missing field is an empty line, never an invented fact"""
    gaps = []
    gap = _gapper(gaps)
    lv = {x["id"]: x["level"] for x in sp["outcomes"]}
    o = [_head(sp, module_label, code, "Instructor", _where(sp))]
    if not sp["minutes"]:
        o.append(gap("the activity's minutes"))
    if sp["outcomes"]:
        o.append("<h3>Outcomes</h3>" + _ul("%s%s%s" % (x["id"], (" " + x["text"]) if x["text"] else "",
                                                       (" (Bloom %d, %s)" % (lv[x["id"]], bloom_map.level_name(lv[x["id"]]))) if lv.get(x["id"]) else "")
                                           for x in sp["outcomes"]))
    if sp["scenario"] or sp["start"] or sp["goal"]:
        o.append("<h3>Situation, start state and goal</h3><p>%s</p>" % e(" ".join(x for x in (sp["scenario"], sp["start"], sp["goal"]) if x)))
    o.append("<h3>Equipment and rig</h3>")
    rig = ([sp["instrument"]] if sp["instrument"] else []) + sp["equipment"]
    o.append(_ul(rig) if rig else gap("\"instrument\" and \"equipment\""))
    o.append("<h3>Set-up before the session</h3>")
    o.append("<p>%s</p>" % e(sp["setup"]) if sp["setup"] else gap("\"setup\""))
    if sp["injects"]:
        o.append("<h3>Faults to plant and events to inject</h3>" + _ul(sp["injects"]))
    if sp["roles"]:
        o.append("<h3>Groups and roles</h3><p>%s</p>" % e("; ".join(("%s: %s" % (x, y)) if x else y for x, y in sp["roles"])))
    o.append('<div class="safe"><b>Safety and supervision.</b> %s</div>' % (
        e(" ".join(sp["safety"] + sp["supervision"])) if sp["safety"] else gap("\"safety\"")))
    if sp["steps"]:
        o.append('<h3>The steps, and what to watch</h3><ol class="steps">%s</ol>' % "".join(
            "<li>%s%s</li>" % (e(x["do"]), '<span class="watch">Watch: %s</span>' % e(x["watch"]) if x["watch"] else "") for x in sp["steps"]))
    if not any(x["watch"] for x in sp["steps"]):
        o.append(gap("\"steps\" with \"watch\" (what to watch at each step)"))
    o.append("<h3>Expected readings, limits and verdicts</h3>")
    rows = [f for f in sp["record"] if f["kind"] in ("number", "choice", "multi")]
    if rows:
        o.append("<table class='rec'><tr><th>Field</th><th>Limit or expected</th><th>Unit</th></tr>%s</table>" % "".join(
            "<tr><td>%s</td><td>%s</td><td>%s</td></tr>" % (e(f["ask"]), e(bs.limit_text(f) if f["kind"] == "number" else " / ".join(f["options"])), e(f["unit"]))
            for f in rows))
        if not any(bs.limit_text(f) for f in rows if f["kind"] == "number"):
            o.append(gap("\"min\" / \"max\" or \"limit\" on the readings"))
    else:
        o.append(gap("\"record\" fields with their limits"))
    for c in sp["case"]:
        o.append("<p>%s</p>" % e(c.get("value") or c.get("what") or ""))
    crit = [c["text"] for c in sp["criteria"] if c["critical"]]
    others = [c["text"] for c in sp["criteria"] if not c["critical"]]
    o.append('<div class="fail"><h3>Critical criteria - a miss fails the task</h3>%s</div>' % (
        _boxes(crit) if crit else gap("a critical criterion (\"critical\": true)")))
    if others:
        o.append("<h3>Other criteria</h3>" + _boxes(others))
    if not sp["criteria"]:
        o.append(gap("\"criteria\""))
    d = sp["debrief"]
    qs = st.lines(d.get("questions"))
    o.append("<h3>Debrief%s</h3>" % (" (%s min)" % d["minutes"] if d.get("minutes") else ""))
    o.append(_ul(qs) if qs else gap("\"debrief\" questions"))
    o.append("<h3>Common mistakes</h3>")
    o.append(_ul(sp["mistakes"]) if sp["mistakes"] else gap("\"mistakes\""))
    o.append("<h3>The record the trainee hands in</h3>")
    if sp["report"]:
        o.append("<p>%s</p>" % e(sp["report"]))
    o.append(_ul("%s%s" % (f["ask"], (" (%s)" % f["unit"]) if f["unit"] else "") for f in sp["record"]) if sp["record"] else gap("\"record\""))
    o.append('<div class="sign"><div>Instructor</div><div>Date</div><div>Result: pass / fail</div></div>')
    return '<section class="task">%s</section>' % "".join(o), gaps


def _doc(title, body, font, logo, comment="", back=False):
    """a page of the module (back: the hidden link the Android Back button clicks) or a book (no link)"""
    top = ('<a class="gbt-topback" href="%s" hidden>Back</a><script>var b=document.querySelector(".gbt-topback");b.addEventListener("click",'
           'function(v){v.preventDefault();try{if(history.length>1)history.back();}catch(x){}});</script>' % back) if back else ""
    return ("<!DOCTYPE html><html lang='en'><head><meta charset='utf-8'><!-- %s --><title>%s</title><style>%s</style></head><body>%s%s</body></html>\n"
            % (comment, e(title), CSS % {"font": font, "logo": logo}, top, body))


def _stamp(version, m, sid, who, approved):
    return "GENERATED by course-factory %s bench_print.py from working_claude/script/%s.json, screen %s (%s). %s Do not edit: " \
           "correct the script and compile again." % (version, m, sid, "approved" if approved else "DRAFT - NOT APPROVED", who)


def instructor_page(script, sp, code, version, approved, w):
    m = cs.mid(script.get("module"))
    sec, gaps = instructor_section(sp, m, code)
    return _doc("%s %s instructor sheet" % (m, code), sec, "../assets/raleway-variable.ttf", "../assets/novikontas_logo.svg",
                _stamp(version, m, sp["id"], "Instructor only - never on a trainee tablet.", approved),
                back="../START_HERE_EXTENDED.html"), gaps


def trainee_page(script, sp, code, version, approved, w):
    m = cs.mid(script.get("module"))
    return _doc("%s %s practical task" % (m, code), trainee_section(sp, m, code), "../assets/raleway-variable.ttf",
                "../assets/novikontas_logo.svg", _stamp(version, m, sp["id"], "Trainee print.", approved), back="#")


# ------------------------------------------------------------------ the course's two books
def course_activities(course):
    """[(module label, short, script, activity)] over every module script of the course, activities in teaching order"""
    sdir = workspace.claude_path(course, "script")
    out = []
    names = sorted(f for f in os.listdir(sdir) if re.match(r"^(M\d+|FINAL)\.json$", f, re.I)) if os.path.isdir(sdir) else []
    names.sort(key=lambda f: (f.upper().startswith("FINAL"), f))
    for f in names:
        script = st.load(os.path.join(sdir, f)) or {}
        final = f.upper().startswith("FINAL")
        short = "FINAL" if final else cs.mid(script.get("module"))
        label = "Final" if final else "Module %d" % int(re.sub(r"\D", "", short) or 0)
        for s in script.get("screens", []):
            if s.get("kind") == "activity":
                out.append((label, short, script, s))
    return out


def _data_uri(path, mime):
    import base64
    with io.open(path, "rb") as f:
        return "data:%s;base64,%s" % (mime, base64.b64encode(f.read()).decode("ascii"))


BOOKS = "practical-books"
SHIPPED = "_course_shell/documents/practical_book"       # the importer copies documents/ to the trainees (like the day sheets)


def course_books(course, modules, pdf=True):
    """the compile's step: both books into additional-materials\\practical-books\\ (HTML and PDF), and the trainee book also into
    modules\\_course_shell\\documents\\practical_book\\ - where the importer takes it for the trainees. The instructor book never
    goes there: course_overview.material_rows lists it for the instructor (_course_shell/materials/, instructor-side).
    -> (written paths, [problems])"""
    out = os.path.join(course, workspace.ADDITIONAL, BOOKS)
    if not course_activities(course):
        return [], []
    paths = build_books(course, out, pdf=pdf)
    written, probs = list(paths), []
    dst = os.path.join(modules, *SHIPPED.split("/"))
    os.makedirs(dst, exist_ok=True)
    for p in paths:
        if os.path.basename(p).startswith("practical_tasks_trainee"):
            target = os.path.join(dst, os.path.basename(p))
            shutil.copyfile(p, target)
            written.append(target)
    if pdf and not any(p.endswith(".pdf") for p in paths):
        probs.append("the practical books were written as pages only - no browser was found to print the PDF")
    return written, probs


def build_books(course, outdir, pdf=False):
    """both books -> [paths]; the notes of what scripts lack are printed once per activity"""
    acts = course_activities(course)
    arch = st.load(workspace.claude_path(course, "architecture.json")) or {}
    title = (arch.get("course") or {}).get("title") or os.path.basename(os.path.abspath(course))
    os.makedirs(outdir, exist_ok=True)
    logo, font = _data_uri(LOGO, "image/svg+xml"), _data_uri(FONT, "font/ttf")      # a book is one file: it ships beside no assets
    mods = len({x[1] for x in acts})
    items = []
    for label, short, script, s in acts:
        texts, levels = st.outcomes_of(course, script)
        sp, _, _ = bs.spec(s, texts, levels)
        items.append((label, short, st.activity_code(s), sp))
    toc = "<section class='toc'><h2>Contents</h2><table>%s</table></section>" % "".join(
        "<tr><td class='c'>%s %s</td><td>%s</td><td class='m'>%s</td></tr>" % (e(sh), e(c), e(sp["title"]), ("%g min" % float(sp["minutes"])) if sp["minutes"] else "")
        for _, sh, c, sp in items)
    paths, missing = [], []
    for who, blurb in (("Trainee", "What you do at the real equipment, what you record and what fails the task."),
                       ("Instructor", "How to set up and run each task, what to watch, the criteria to sign and the debrief.")):
        pages = []
        for label, short, c, sp in items:
            if who == "Trainee":
                pages.append(trainee_section(sp, label, c))
            else:
                sec, gaps = instructor_section(sp, label, c)
                pages.append(sec)
                if gaps:
                    missing.append("%s %s: %s" % (short, c, "; ".join(gaps)))
        cover = ('<section class="cover"><div><div class="logo" role="img" aria-label="NOVIKONTAS"></div></div><div><h1>%s</h1>'
                 '<p class="sub">Practical tasks - %s book</p></div>'
                 '<div class="band"><p><b>%d practical tasks</b> across %d modules</p><p>%s</p></div></section>' % (
                     e(title), who.lower(), len(items), mods, e(blurb)))
        path = os.path.join(outdir, "practical_tasks_%s.html" % who.lower())
        with io.open(path, "w", encoding="utf-8") as f:
            f.write(_doc("%s - practical tasks - %s" % (title, who), cover + toc + "".join(pages), font, logo))
        paths.append(path)
    if missing:
        print("Note: the instructor book has empty lines where the scripts lack facts:\n  - " + "\n  - ".join(missing[:40]))
    if pdf:
        import additional_materials as am
        exe = am.browser()
        for p in list(paths):
            out = p[:-5] + ".pdf"
            if exe and am.print_pdf(exe, p, out):
                paths.append(out)
            else:
                print("Note: no PDF of %s - no browser found, or it did not print" % os.path.basename(p))
    return paths


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if len(argv) >= 2 and argv[0] == "book":
        out = os.path.join(argv[1], "additional-materials", "practical-books")
        for p in build_books(argv[1], out, pdf="--pdf" in argv):
            print(p)
        return 0
    print(__doc__)
    return 1


if __name__ == "__main__":
    sys.exit(main())
