# -*- coding: utf-8 -*-
"""build_module.py - a module built and every check run, in ONE command; only what fails is printed (2.50.0).

    python compile/scripts/build_module.py <course> --module 1 [--viewport 1920x1080] [--no-course-pages]
                                           [--no-fix] [--no-review] [--draft] [--force]

WHY (IGF M01 benchmark, 2026-10-19): one module took 6 compiles and about 20 separate check runs, each one a turn of the
model re-reading a context of ~200k tokens. Every check still runs - nothing here is skipped or loosened - but in one
process, the independent ones at once, and the answer is short:

  1  figures      every kit figure on its real slide at once (course-visuals/kit/scripts/figure_fit.py): the spec checks,
                  every drawing audit at every step, grouped per figure; the fixes with one right answer made and proven
  2  compile      compile_module.py (deck, task pages, answer key, plan; its own drawing check, L54, on every page)
  3  the checks   at the same time: check_script_match.py --part instructor and --part trainee, check_navigation.py,
                  run_audits.py (1280 x 800, 1024 x 768 and any --viewport), then compile_course.py and
                  check_course_package.py (the course's own pages and the classroom's importer)
  4  task pages   at the same time as the checks: review_sheets.mjs answers every question of every task page by its own
                  keys and checks that it grades right and wrong answers as such (compile GUIDE 2f). When the module can
                  be reviewed it also photographs each question as a trainee meets it - asked (1280 x 800 and
                  1024 x 768), answered wrong with its feedback, answered right, and the set's last screen - into the
                  walk folder, beside the deck's stops. Picture spaces still to fill, --draft, --no-walk: graded only
  5  the walk     at module clean: walk_review.py verify - every slide of the deck AND every question and last screen of
                  every task page needs a reviewer's verdict for what it shows now (compile GUIDE 2i); the final
                  assessment's too. It is the one visual review: nothing is judged twice and nothing by nobody. A build by
                  itself is NOT DONE without it; a module of a parallel build (--no-course-pages) prints where the walk
                  review stands under MODULE CLEAN and the workflow's walk judge takes it from there

  0  (2.52.0) a build sheet that still has --init-build's blanks (a slide with no picture, a question on no picture, a
                  planned 3D scene not written) builds nothing: one line says what to fill (--draft builds anyway)

Printed: each failure with its file, slide or question, and what to do; a figure's problems once per part, not once per
step; then one line - PASS, or how many problems. Everything else is in the full log (its path is the last line), which
ends with each stage's seconds (2.52.0).
--no-course-pages: a module agent in a parallel build (orchestration Rule 3 - one process writes COURSE.html).
A figures-only round (2.56.0): when the last full build failed on nothing but the figures, and the script and the build
sheet are as they were then, a build whose figures still fail stops after them (~1 min, not ~3) - fix the figures in the
studio, run again; once they are clean the whole build runs. --full runs everything every time. PASS is only ever a full run.
2.57.0: the drawing check and the audits judge again only the slides and task pages changed in anything they load since
their last clean check (check_cache.py; the figures already did) - a failing one every time; --full judges everything.
Every hidden browser takes a slot of one pool for the whole computer (browser_slots.py, CF_BROWSER_SLOTS).
2.63.3 (the 2.63.2 full-course run, 4 h 34 min):
  - a module's FIRST build waits its turn behind another module's first build (browser_slots.cold_turn - a queue since
    2.71.0, at most 45 min; --long-pole goes first): wave 1's three first builds overlapped and M01's took 1,076 s;
  - a build that runs past ANSWER_WITHIN (9 min, CF_BUILD_ANSWER_WITHIN) is not lost to the shell's 10-minute limit: it
    goes on by itself and says "STILL BUILDING"; the same command with --wait waits for it and prints its answer (a builder
    whose shell call ended at 600 s waited blind). A second build of a module that is building waits for that one.
Fast to fail, narrow while iterating, whole for the verdict:
  - the figures or the compile failed: the audits, the fit walks, the task pages and the package do not run (only the words and
    the navigation, which read files) - they would measure a deck that is about to change. --full runs every stage anyway;
  - the audits and the fit walk run at 1280x800, 1024x768, 1280x720, 1920x1080 (and any --viewport) at once, and every
    size's findings are said even when another size failed - one build shows every fault. PASS and MODULE CLEAN need every size;
  - --quick: while fixing - the audits and the fit walk at 1280x800 only, and it says that 1024x768 and 1280x720 were not
    checked. It never prints PASS, gives no walk review and no package verdict (exit 5, QUICK CLEAN); a full build finishes the module;
  - --slides s05,s08: those slides only, in seconds (the iteration path: lay them out in memory, audit them at the sizes);
  - --draft (script not approved): its approval findings and what follows (the words check, the course pages, the package) are
    expected, never counted toward SAME FINDING 3 BUILDS; the deck and the task pages are walked, so walk_review.py prepare
    works on a draft. It is never packaged or uploaded;
  - the walk's pictures are checked by machine (walk_review.py faults): a Next that changes nothing, a figure panel with
    nothing drawn in it - printed as WALK FAULTS, must-fix, and left out of the reviewers' brief.
Exit 0 PASS, 1 problems to fix, 2 stopped (the compiler refused: not approved, changed by hand, design files edited),
3 still building (run the same command with --wait), 4 PHASE A CLEAN (2.73.0: every check passed, but picture slots still
hold --init-build's placeholders or a 3D starter - fill them from working_claude\\visuals\\MNN_VISUAL_NEEDS.md, Phase B),
5 QUICK CLEAN (--quick: 1280x800 only, never a finished module - build again without --quick for PASS).
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import contextlib
import hashlib
import io
import json
import os
import re
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
SKILLS = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
FACTORY = os.path.join(SKILLS, "course-factory", "scripts")
MEASURE = os.path.join(SKILLS, "course-module-ux", "measure", "scripts")
KIT = os.path.join(SKILLS, "course-visuals", "kit", "scripts")
# under MODULE CLEAN in a parallel build, when the walk review is still open: who takes it from here
WALK_NEXT = ("A builder stops here: in a whole-course workflow the walk judge reviews the slides and the task pages. In one "
             "session: walk_review.py "
             "prepare <course> --module %s --stale, a reviewer that did not build or fix the module on its brief, then "
             "walk_review.py sign <course> --module %s --review <reviewer.json> --built-by \"<who built it>\" (--built-by again "
             "for each one who fixed it; compile/GUIDE.md 2i)")
sys.path.insert(0, HERE)
sys.path.insert(0, FACTORY)
sys.path.insert(0, KIT)

PY = sys.executable
# the sizes every full build measures after 1280x800 (the tablets' own): the small tablet, a 720p screen, and the
# classroom projector - gate 9's half-empty slide shows at 1920x1080 first
ALWAYS_SIZES = ("1024x768", "1280x720", "1920x1080")
L54_TAIL =re.compile(r" \(L54: fix the drawing.*?\)$| \(try the figure in the studio:.*?\)$| \(see every step at once:.*?\)$")


def run(cmd, timeout=900, started=None):
    """(exit code, output) of one tool, run as its own process (as the person would run it)"""
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    try:
        import browser_slots              # 2.62.1: a tool that runs out of time is ended with every browser it started
        p = browser_slots.run_tree(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout, env=env,
                                   started=started)
        return p.returncode, (p.stdout or "") + (p.stderr or "")
    except subprocess.TimeoutExpired:
        return 2, "timed out after %d s: %s" % (timeout, " ".join(cmd))
    except OSError as err:
        return 2, "could not run %s: %s" % (cmd[0], err)


def stops_before_checks(real, full):
    """the figures or the compile failed (real: the fails that are the build's own): nothing is measured in a browser - the
    audits and the walks would judge a deck that is about to change. --full runs every stage"""
    return bool({"figures", "compile"} & set(real)) and not full


def quick_line(m, secs):
    """a --quick build that found nothing: one line that cannot be taken for a finished module"""
    return ("QUICK CLEAN %s - NOT FINISHED: figures, compile, words, navigation, audits and fit walk at 1280x800 only; 1024x768, "
            "1280x720 and 1920x1080 were NOT checked, and the walk review, the verdict PASS and the package are not given. The module is "
            "not finished until a full build (no --quick) passes (%.0f s)" % (m, secs))


def every_size(quick):
    """whether this build measures every size at once: always but in a quick build (1280x800 only). A size that fails
    never holds back the others - one build shows every fault (SCMA M06-M08: "1280x800 not clean, so 1024x768, 1280x720
    and 1920x1080 were never run", a build more for each size)"""
    return not quick


def gate_jobs(jobs):
    """the jobs that decide whether the other sizes are worth running: the audits and the fit walk"""
    return [k for k in jobs if k.startswith("audits") or k.startswith("fit ")]


def run_checks(jobs, pkg_cmd, retry=None, then=None):
    """the checks at the same time, then the course package once the files it reads are still (it waits for every job but
    the task pages' job). -> (results, seconds, retry's answer). retry(key, result), asked as each check ends, says whether
    the round will be built again (2.63.0): then every check still running is ended - the task pages first, a third of
    a round - and the package is not checked; the next round runs them all (IGF M01 / M02 v262: retried rounds of
    22-824 s waited for sheets and a package check nobody read).
    then(): the jobs of the other sizes, asked once the audits and the fit walk of the first size have ended and every one
    passed - never when one failed (a build with a fault at 1280x800 was spending its minutes on two more sizes of the
    same fault); the package waits for them too. Without then, every job starts at once"""
    import browser_slots
    results, took, live, again = {}, {}, {}, [None]

    def run_timed(k, c):
        s = time.time()
        r = run(c, started=lambda p: live.__setitem__(k, p))
        live.pop(k, None)
        took[k] = time.time() - s
        return r
    gate = gate_jobs(jobs) if then else []
    with cf.ThreadPoolExecutor(max_workers=12) as ex:
        futs = {ex.submit(run_timed, k, c): k for k, c in jobs.items()}
        names, more, pkg = list(jobs), [None if then else {}], None
        while futs:
            done, _ = cf.wait(list(futs), return_when=cf.FIRST_COMPLETED)
            for f in done:
                k = futs.pop(f)
                results[k] = f.result()
                if retry and again[0] is None and k != "task pages":
                    again[0] = retry(k, results[k]) or None
                    if again[0]:
                        for p in list(live.values()):
                            browser_slots.kill_tree(p.pid)
                            try:
                                p.kill()
                            except OSError:
                                pass
            if more[0] is None and again[0] is None and all(x in results for x in gate):
                more[0] = (then() if all(results[x][0] == 0 for x in gate) else None) or {}
                for k, c in more[0].items():
                    futs[ex.submit(run_timed, k, c)] = k
                    names.append(k)
            # the importer reads every file of the module folder: it waits for the audits, whose probe pages come and go
            # in presentation\, and for the course pages; it then runs beside the task pages' job
            if pkg_cmd and again[0] is None and pkg is None and more[0] is not None \
                    and all(x in results for x in names if x != "task pages"):
                pkg = ex.submit(run_timed, "course package", pkg_cmd)
        if again[0] is None and pkg_cmd:
            if pkg is None:
                pkg = ex.submit(run_timed, "course package", pkg_cmd)
            results["course package"] = pkg.result()
    return results, took, again[0]


def compile_problems(out):
    """the compiler's 'To fix before it is shown' list, and its L60 recommendation"""
    probs, rec = [], ""
    if "To fix before it is shown:" in out:
        tail = out.split("To fix before it is shown:", 1)[1]
        probs = [L54_TAIL.sub("", x[4:].rstrip()) for x in tail.splitlines() if x.startswith("  - ")]
    m = re.search(r"RECOMMENDED \(L60\) - (.*?)\n=+", out, re.S)
    if m:
        rec = " ".join(m.group(1).split())
    return probs, rec


def lines_of(out, n=12):
    keep = [x.rstrip() for x in out.splitlines() if x.strip() and not x.startswith("  note:") and not set(x.strip()) <= set("=-")]
    return keep[-n:]


# the course's own pages - and (2.58.0) what follows from them not existing yet: the importer reads the course's ID and
# title from COURSE.html, so before assembly it says "The course ID must be ..." / "Give the course title." / no
# descriptor; and a sync tool's leftovers beside the modules. None of them is one module's to fix in a parallel build
COURSE_PAGES = re.compile(r"START_HERE|START_COURSE|COURSE\.html|course_map|_course_shell|The course ID must be|"
                          r"Give the course title|course descriptor is missing|\.tmp\.drive|desktop\.ini")


def own_package_findings(code, out, folder):
    """--no-course-pages (a module agent in a parallel build, 2.51.0): the course package is judged on this module alone.
    The course's own pages (COURSE.html, course_map.js, every START_HERE*) are written by compile_course.py once every
    module is in, and another module is another agent's - so a finding about either is left to the orchestrator's check
    after assembly, and only this module's own findings fail it. Before, no module in a parallel build could PASS (the
    start pages are missing until assembly), so none reached its review sheets. Returns (code, out, how many left out)."""
    if code != 1 or "thing(s) to fix" not in out:
        return code, out, 0
    head, rest = out.split("thing(s) to fix", 1)
    body, sep, tail = rest.partition("\nWorth a look")
    items = [x for x in body.splitlines() if x.startswith("  - ")]
    other = re.compile(r"module(?!%s\b)\d\d\b" % re.escape(folder[-2:]))
    keep = [x for x in items if not COURSE_PAGES.search(x) and not (other.search(x) and folder not in x)]
    left = len(items) - len(keep)
    if keep:
        return 1, out, left
    return 0, head.rsplit("\n", 1)[0] + "\nThis module's own package findings: none (%d left to the check after assembly)\n" % left \
        + (sep + tail if sep else ""), left


def starter_blanks(course, module):
    """2.52.0 - what --init-build left for the builder to fill and is still empty: [(screen ids, what to fill)]. Each is a
    problem the compile reports anyway (no picture file, a question on no picture, a planned 3D scene not written); said
    before anything runs, the build that would only have found them is not spent (M01 workflow benchmark run 1: 68 s,
    eight compile problems, all of them blanks)."""
    import content_script as cs
    import compile_module as cm
    bp = cm.build_path(course, module)
    p = cs.paths(course, module)
    if not (os.path.isfile(bp) and os.path.isfile(p["script"])):
        return []
    try:
        build, script = cs.load(bp), cs.load(p["script"])
    except (OSError, ValueError):
        return []                                   # the compile says what is wrong with the file
    screens = build.get("screens") or {}
    mdir, _ = cm.module_folder(course, module)
    figdir = workspace_figdir(course, module)
    pics, ons, scenes = [], [], []
    for s in script.get("screens") or []:
        e = screens.get(s["id"])
        if e is None:
            continue
        # its picture as the compile takes it: "figure", "custom_figure", "tiles" or "items" (compare), or another slide's
        # picture by "picture_from" (the build sheet's, else the script's)
        fig = (e.get("figure") or "").strip() or ("tiles" if e.get("tiles") or e.get("items") else "") \
            or ("custom" if e.get("custom_figure") else "") or ("borrowed" if e.get("picture_from") or s.get("picture_from") else "")
        # 2.116.1 (PM M03) - a slide whose words read on their own drops its planned picture with "no_figure": "<reason>" in the
        # build sheet; the approved script's visual_kind is the plan, not a quota
        if s["kind"] == "slide" and not s.get("recap") and not fig and (s.get("visual_kind") or "none") != "none" \
                and not str(e.get("no_figure") or "").strip():
            pics.append(s["id"])
        elif s["kind"] in cs.TASKS and cs.mech(s) in cm.STARTER_ON_PICTURE and not fig:
            ons.append(s["id"])
        elif s["kind"] == "slide" and re.fullmatch(r"m\w+_%s_3d\.html" % re.escape(s["id"]), fig) \
                and not (build.get("declined_3d") or e.get("declined_3d")) \
                and not any(os.path.isfile(os.path.join(d, fig)) for d in (figdir, mdir) if d):
            scenes.append(s["id"] + " (" + fig + ")")
        elif s["kind"] == "slide" and fig.lower().endswith(".kit3d.json") and not (build.get("declined_3d") or e.get("declined_3d")):
            # 2.71.0 - a 3D-kit scene: missing, or still --init-build's starter ("_todo": parts guessed, not placed)
            p = os.path.join(figdir, fig)
            try:
                # 2.73.0 - in a Phase A sheet the starter is built as it is (no agent yet): the module stays PHASE A CLEAN, never
                # PASS, until its parts are placed (phase_a_slots); only a missing scene stops the build
                todo = bool(json.load(io.open(p, encoding="utf-8")).get("_todo")) and not build.get("phase_a")
            except (OSError, ValueError):
                todo = not os.path.isfile(p)
            if todo:
                scenes.append(s["id"] + " (" + fig + ")")
    out = []
    if pics:
        out.append((pics, "its picture: \"figure\" - a photo in assets\\img, a drawing, or a kit spec"))
    if ons:
        out.append((ons, "the drawing or photo the question is answered on: \"figure\" (and its places, \"areas\" / \"labels\")"))
    if scenes:
        out.append((scenes, "the planned 3D scene is not written (a .kit3d.json still the starter: place its parts as on board, "
                            "delete \"_todo\") - build it, or keep the 2D starter (\"_2d\") with the operator's reason in \"declined_3d\""))
    return out


def phase_a_slots(course, module):
    """2.73.0 - the picture slots that still hold Phase A's stand-ins: [(screen id, what)] - a placeholder the build sheet
    names (compile_module.fill_slots), a 3D starter scene whose parts are not placed yet ("_todo" in its spec). While any is
    left the module is never PASS: it is PHASE A CLEAN at best, and the needs file says what to fill"""
    import content_script as cs
    import compile_module as cm
    bp = cm.build_path(course, module)
    try:
        build = cs.load(bp)
    except (OSError, ValueError):
        return []
    figdir = workspace_figdir(course, module)
    out = []
    for sid, e in sorted((build.get("screens") or {}).items()):
        fig = (e.get("figure") or "").strip() if isinstance(e, dict) else ""
        if e.get("placeholder") or cm.PLACEHOLDER_IMG.search(fig):
            out.append((sid, "placeholder picture (%s slot)" % (e.get("placeholder") if isinstance(e.get("placeholder"), str) else "photo")))
        elif fig.endswith(cm.KIT3D_SPEC) and figdir and os.path.isfile(os.path.join(figdir, fig)):
            try:
                if cs.load(os.path.join(figdir, fig)).get("_todo"):
                    out.append((sid, "3D starter scene - parts not placed yet"))
            except (OSError, ValueError):
                pass
    return out


def without_placeholders(code, out):
    """2.73.0 - Phase A: the package check's "is a Phase A placeholder" lines are the state this build is in, not a finding -
    they are taken out of its answer (and its count) before anything else judges it; every other finding still fails it"""
    if code != 1 or "Phase A placeholder" not in out:
        return code, out
    lines = out.splitlines()
    gone = [x for x in lines if x.startswith("  - ") and "Phase A placeholder" in x]
    lines = [x for x in lines if x not in gone]
    out = "\n".join(lines) + "\n"
    out = re.sub(r"(\d+) thing\(s\) to fix", lambda m: "%d thing(s) to fix" % (int(m.group(1)) - len(gone)), out, 1)
    head = out.split("Worth a look", 1)[0]
    return (1 if [x for x in head.splitlines() if x.startswith("  - ")] else 0), out


def write_stages(log, stages, t0, timing=None):
    """2.52.0 - each stage's seconds at the end of the build log: which stage a slow build spent its time in (M01/M02
    workflow benchmark: build runs of 100-400 s, and no way to tell the figures from the audits from the review sheets).
    2.62.1 - and every hidden browser's real seconds (CF_TIMING, on by default): the browser runs per tool and the slowest
    ones - a round of 824 s or 1333 s could not be explained afterwards (IGF M01 / M02 v262). -> the slowest (s, what)"""
    log.write("\n===== stage seconds\n%s\n%-52s %6.0f s\n" % ("\n".join("%-52s %6.0f s" % (k, v) for k, v in stages),
                                                            "total", time.time() - t0))
    if not timing or not os.path.isfile(timing):
        return None
    try:
        import cf_timing
        rows = [json.loads(x) for x in io.open(timing, encoding="utf-8") if x.strip()]
        log.write("\n===== hidden browsers (%s)\n%s\n" % (os.path.basename(timing), cf_timing.summary(timing)))
        slow = sorted(rows, key=lambda r: -(r.get("wall") or 0))[:5]
        log.write("slowest:\n%s\n" % "\n".join("  %6.1f s  %s  %s" % (r.get("wall") or 0, r.get("tool"), r.get("what")) for r in slow))
        return (slow[0].get("wall") or 0, "%s %s" % (slow[0].get("tool"), slow[0].get("what"))) if slow else None
    except (OSError, ValueError, ImportError):
        return None


def stage_line(stages):
    """2.63.2 - each stage's seconds on the build's own answer, PASS or FAIL, not only in the log: the M01 benchmark's
    METRICS had per-stage seconds for a PASS and only the total for a FAIL - the run that most needs explaining"""
    return "Stages: " + " · ".join("%s %.0f s" % (k.split(" (")[0], v) for k, v in stages) if stages else ""


def workspace_figdir(course, module):
    import workspace
    import content_script as cs
    return workspace.claude_path(course, "figures", cs.mid(module))


def inputs_key(course, module):
    """the words and the build sheet as they are now - what everything after the figures is built from"""
    import content_script as cs
    import compile_module as cm
    h = hashlib.sha256()
    for p in (cs.paths(course, module)["script"], cm.build_path(course, module)):
        try:
            h.update(io.open(p, "rb").read())
        except OSError:
            h.update(b"-")
    return h.hexdigest()[:16]


def last_full(logdir, m):
    try:
        return json.load(io.open(os.path.join(logdir, "%s_last.json" % m), encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def figures_only_round(fails, full, last, key):
    """stop after the figures? Only when they are all that fails so far, the last full build failed on nothing but
    figures (or drawing findings of the compile), and it was built from these same words and build sheet"""
    return fails == ["figures"] and not full and bool(last.get("only_figures")) and last.get("inputs") == key


def slide_keys(course, module, mdir=None):
    """{screen id: the hash of what it is built from} - its script screen, its build-sheet entry, and the pictures and
    figure files that entry names (in the module's folder or the course's figures folder); "": the rest of both files"""
    import content_script as cs
    import compile_module as cm
    import workspace
    try:
        script = cs.load(cs.paths(course, module)["script"])
    except (OSError, ValueError):
        return {}
    try:
        sheet = cs.load(cm.build_path(course, module))
    except (OSError, ValueError):
        sheet = {}
    entries = sheet.get("screens") or {}
    figdir = workspace.claude_path(course, "figures", cs.mid(module)) if str(module).isdigit() else ""
    dump = lambda x: json.dumps(x, sort_keys=True, ensure_ascii=False).encode("utf-8")   # noqa: E731
    out = {"": hashlib.sha256(dump({k: v for k, v in script.items() if k != "screens"}) +
                              dump({k: v for k, v in sheet.items() if k != "screens"})).hexdigest()[:16]}
    for s in script.get("screens") or []:
        b = entries.get(s.get("id")) or {}
        h = hashlib.sha256(dump(s) + dump(b))
        names = [b.get("figure"), b.get("custom_figure")] + list(b.get("tiles") or [])
        for rel in [str(x).replace("\\", "/") for x in names if x]:
            for root in (mdir or "", figdir):
                p = os.path.join(root, rel) if root else ""
                if p and os.path.isfile(p):
                    h.update(io.open(p, "rb").read())
                    break
        out[s.get("id")] = h.hexdigest()[:16]
    return out


def changed_since_pass(last, keys):
    """[the screens changed since the last whole PASS] - a changed-slides build; None - a whole build: no whole PASS on
    record, a screen added, removed or moved, or the module's own fields changed; [] - nothing changed"""
    was = last.get("slides") or {}
    if not last.get("whole_inputs") or not was or list(was) != list(keys) or was.get("") != keys.get(""):
        return None
    return [k for k in keys if k and keys[k] != was.get(k)]


def whole_record(last, key, keys, whole_pass, files):
    """what _last.json keeps of the last whole PASS: its inputs, each screen's key and the two files they are read from -
    written at a whole PASS, carried over by any other build (a changed-slides build is measured against it, and
    walk_review.py signs only a deck a whole build passed from these same files)"""
    if whole_pass:
        return {"whole_inputs": key, "slides": keys, "files": files}
    return {k: last[k] for k in ("whole_inputs", "slides", "files") if k in last}


def changed_line(m, changed, sizes, secs, module):
    """the verdict of a changed-slides build that passed: never a PASS - the walk review is signed on a whole build"""
    return ("CHANGED CLEAN %s - %s rebuilt and checked (compile, words, navigation, audits and fit walk 1280x800 %s on what "
            "changed) (%.0f s). NOT SIGNABLE YET: one whole build first - build_module.py <course> --module %s --whole - then "
            "walk_review.py sheet (only the changed slides are judged again)" % (m, ", ".join(changed), " ".join(sizes), secs, module))


def walks_tasks(no_review, full, real, fast):
    """does this build photograph the task pages? --full runs every stage, a failed figure or compile included - the review
    would otherwise refuse the stale task pictures; a plain build waits until nothing it would measure is about to change"""
    return not no_review and (full or (not real and not fast))


def figure_slides(text):
    """the slide ids the figure pre-check already reported (their compile drawing findings say the same thing again)"""
    return set(re.findall(r"^  (s\d+\w*) \(", text, re.M))


def browser_audit():
    """audit(deck path, size, [slide index]) -> (result, error): run_audits.measure at its own budget, the window's frame
    measured once - None when there is no Chrome or Edge"""
    if MEASURE not in sys.path:
        sys.path.insert(0, MEASURE)
    import run_audits as ra
    from pathlib import Path
    exe, offset = ra.browser(), []
    if not exe:
        return None

    def audit(deck, size, only):
        if not offset:
            offset.append(ra.frame_offset(exe))
        return ra.measure(exe, Path(deck), size, 240000, offset[0], only)     # run_audits.py's own budget
    return audit


def audit_in_memory(deck_html, mdir, sizes, only, audit):
    """the deck as laid out in memory, written beside the real one (its relative paths) for the audit and removed
    again: -> [(size, result, error)], every size at once"""
    import concurrent.futures as cf
    page = os.path.join(mdir, "presentation", "_layout_precheck_%d.html" % os.getpid())
    io.open(page, "w", encoding="utf-8", newline="\n").write(deck_html)
    try:
        with cf.ThreadPoolExecutor(max_workers=len(sizes)) as ex:
            return list(ex.map(lambda s: (s,) + tuple(audit(page, s, sorted(only))), sizes))
    finally:
        try:
            os.remove(page)
        except OSError:
            pass


def slide_order(deck_html):
    """[(slide index from 0, sid, its section)] - every slide of the deck, in order"""
    out = []
    for mt in re.finditer(r"<section [^>]*>.*?</section>", deck_html, re.S):
        tag = re.match(r"<section [^>]*>", mt.group(0)).group(0)
        if re.search(r'\bclass="[^"]*\bslide\b', tag):
            sid = re.search(r'\bdata-script="(\w+)"', tag)
            out.append((len(out), sid.group(1) if sid else "", mt.group(0)))
    return out


LAYOUT_OF = re.compile(r'\bdata-layout="([\w-]+)"')


def layout_of(section):
    m = LAYOUT_OF.search(section or "")
    return m.group(1) if m else ""


def l62_pairs(deck_html):
    """[(the slide before, the slide)] - two slides in a row in one layout, as compile_deck notes them"""
    secs = slide_order(deck_html)
    return [(a_, b_) for (_, a_, x), (_, b_, y) in zip(secs, secs[1:])
            if layout_of(x) and layout_of(x) == layout_of(y) and layout_of(y) not in ("task", "recap")]


FIT_WORDS = re.compile(r"\b(scrolls|spills|over-filled)\b")


def slide_audit(got, deck_html):
    """{sid: {"fit": [what], "other": [what]}} of the slides an audit measured: fit = its words scroll, spill or over-fill
    the slide (at any size), other = every other finding on it. got = [(size, result, error)]"""
    if MEASURE not in sys.path:
        sys.path.insert(0, MEASURE)
    import run_audits as ra
    ids = {k: sid for k, sid, _ in slide_order(deck_html)}
    out = {}
    for size, res, _ in got:
        tag = "%dx%d" % tuple(size)
        for name, _, _ in ra.PROBES:
            for x in ra.summarise(name, (res or {}).get(name) or {"ABORTED": "no result"})[2]:
                f = re.match(r"^slide (\d+) \((\w+)\): (.*)$", x) or re.match(r"^screen (\d+)() (.*)$", x)
                sid = f and (f.group(2) or ids.get(int(f.group(1)) - 1))
                if sid:
                    out.setdefault(sid, {"fit": [], "other": []})["fit" if FIT_WORDS.search(f.group(3)) else "other"].append(
                        "%s %s" % (tag, f.group(3)))
        for o in (((res or {}).get("deck") or {}).get("res") or {}).get("overfilledSlides") or []:
            sid = ids.get(int(o.get("slide") or 0) - 1)
            if sid:
                out.setdefault(sid, {"fit": [], "other": []})["fit"].append("%s over-filled %s %%" % (tag, o.get("fillPct")))
    return out


def drawing_findings(deck_html, mdir, only):
    """what the build's drawing check (drawing_check.py, 1280x800: scrolls, parts out of a box, cut off, contrast...) says
    about these slides (indexes from 0) of the deck laid out in memory - the audits of run_audits.py do not run it"""
    import drawing_check as dc
    page = os.path.abspath(os.path.join(mdir, "presentation", "_slides_drawing_%d.html" % os.getpid()))
    io.open(page, "w", encoding="utf-8", newline="\n").write(deck_html)
    dc.DECK_PAGES.add(page)
    try:
        probs, _ = dc.check([page], only={page: only})
    finally:
        dc.DECK_PAGES.discard(page)
        try:
            os.remove(page)
        except OSError:
            pass
    return probs


def sizes_for_slides(sizes, sections):
    """a 3D scene is framed to its panel and the panel changes with the size: when any of these slides holds one, the quick
    check judges every size of the build (the framing probe's four), not only the first two"""
    if not any("data-kit3d" in x for x in sections):
        return list(sizes)
    more = [tuple(int(n) for n in s.split("x")) for s in ALWAYS_SIZES]
    return list(sizes) + [s for s in more if s not in sizes]


def check_slides(course, module, sids, sizes, audit=None):
    """--slides s05,s10: the deck laid out in memory, those slides audited at both sizes, their neighbours compared, the
    compile's lines on them. Nothing is written: seconds, not a build. -> (exit code: 0 clean, 1 not, 2 not measured; [lines])"""
    import content_script as cs
    import compile_module as cm
    mid_ = cs.mid(module)
    p = cs.paths(course, module)
    script, build = cs.load(p["script"]), cs.load(os.path.join(p["dir"], mid_ + ".build.json"))
    mdir, _ = cm.module_folder(course, module)
    figdir = os.path.join(os.path.dirname(p["dir"]), "figures", mid_)
    t0 = time.time()
    deck, probs, _ = cm.compile_deck(script, build, mdir, figdir, "CACHE", True)
    order = slide_order(deck)
    idx = {sid: k for k, sid, _ in order}
    lines = ["  %s: not a slide of the deck (its slides: %s)" % (x, ", ".join(i for _, i, _ in order if i)) for x in sids if x not in idx]
    want = [x for x in sids if x in idx]
    if not want:
        return 1, lines
    if audit is None:
        audit = browser_audit()
        if audit is None:
            return 2, lines + ["  no Chrome or Edge - nothing measured"]
    sizes = sizes_for_slides(sizes, [x for _, sid, x in order if sid in want])
    got = audit_in_memory(deck, mdir, sizes, [idx[x] for x in want], audit)
    if any(res is None for _, res, _ in got):
        return 2, lines + ["  not measured: %s" % next(err for _, res, err in got if res is None)]
    found, pairs = slide_audit(got, deck), l62_pairs(deck)
    for x in drawing_findings(deck, mdir, [idx[x] for x in want]):          # the build's own drawing check, on these slides
        f = re.search(r", slide \d+ \((\w+)\): (.*)$", x)
        if f and f.group(1) in want:
            found.setdefault(f.group(1), {"fit": [], "other": []})["fit" if FIT_WORDS.search(f.group(2)) else "other"].append(
                "1280x800 " + f.group(2)[:240])
    secs = {sid: x for _, sid, x in order}
    bad = False
    for sid in want:
        f = found.get(sid) or {}
        mine = [x for x in probs if "(%s)" % sid in x]
        alike = ["the same layout as the slide before it, %s" % a_ for a_, b_ in pairs if b_ == sid] + \
                ["the slide after it, %s, has the same layout" % b_ for a_, b_ in pairs if a_ == sid]
        lines.append("  %s - %s: %s" % (sid, layout_of(secs[sid]) or "?",
                                        "fits at %s" % " and ".join("%dx%d" % s for s in sizes)
                                        if not f.get("fit") else "DOES NOT FIT - " + "; ".join(f["fit"][:3])))
        lines += ["    " + x for x in alike + (f.get("other") or [])[:6] + ["compile: " + x[:200] for x in mine[:4]]]
        bad = bad or bool(f.get("fit") or mine or f.get("other"))
    lines.append("  (%.0f s; nothing written)" % (time.time() - t0))
    return (1 if bad else 0), lines


# ------------------------------------------------------------------ 2.71.0: the short answer
# WHY (the 2.63.3 M01-M03 run): a failing build answered up to 16,863 characters - every figure finding once per part,
# four hint lines per figure, every audit line - and the builder carried each answer in every later turn (M02's builder:
# 98 M cache-read tokens). The answer now says each problem ONCE with its fix and its file; the full log keeps every line.
FIG_ITEM = re.compile(r"^    ([a-z][a-z ]*?) - (.*)$")
FIG_HEAD = re.compile(r"^  (\w+) \(([^)]+)\) on its slide - drawn \S+ px in a (\S+) px panel, scale ([\d.]+):")
FIG_HINT = {"empty": "crop what no step shows, spread the parts, or a column of the drawing's shape (\"composition\")",
            "text zone": "give the part room for its words (larger w/h, or move it clear)",
            "inside": "move the part into what it sits in, or make the room larger",
            "cut off": "smaller, or a larger frame (\"size\")",
            "small text": "fewer / shorter words in the drawing, or a wider column",
            "label": "more room around that part, or shorter words",
            "contrast": "kit colours for the dark panel",
            "aborted": "the audit did not run on that step - try it in the studio",
            "error": "the figure did not draw - check_kit.py spec, then the studio"}


def short_figures(lines, figrel):
    """figure_fit's report body -> one line per figure and kind of problem, each with its fix; the studio command once"""
    out, fig = [], None

    def flush():
        if not fig:
            return
        sid, name, panel, scale, kinds, extra, same = fig
        out.append("  FIGURE %s - %s (scale %s in a %s px panel): %s%s" % (
            sid, os.path.join(figrel, name), scale, panel, ", ".join("%s x%d" % (k, len(v)) for k, v in kinds.items()),
            " (unchanged since the last build - the same report)" if same else ""))
        for k, v in kinds.items():
            out.append("    %s - e.g. %s - fix: %s" % (k, v[0][:90], FIG_HINT.get(k, "see the full log")))
        out.extend(extra)
        out.append("    try it: course-visuals\\kit\\scripts\\studio.py %s --quick (then one --step all to look)" % os.path.join(figrel, name))
    for line in lines:
        m = FIG_HEAD.match(line)
        if m:
            flush()
            fig = [m.group(1), m.group(2), m.group(3), m.group(4), {}, [], False]
            continue
        if fig and line.startswith("    "):
            it = FIG_ITEM.match(line)
            if line.startswith("        "):                  # the saved candidate's own list: in the full log
                continue
            if line.startswith("    (unchanged since"):
                fig[6] = True
            elif line.startswith("    tried by itself:") and "APPLIED to " in line:      # 2.72.3: the build did it
                fig[5].append("    the closer fit was applied to the spec by the build (%s) - fix only what it lists"
                              % re.search(r"the spec as it was: (.+?\.kit\.json)", line).group(1))
            elif line.startswith("    tried by itself:") and re.search(r"saved as (.+?\.kit\.json)", line):
                fig[5].append("    a closer fit was saved: %s" % re.search(r"saved as (.+?\.kit\.json)", line).group(1)
                              + " - copy it over the spec, then fix what it lists")
            elif line.startswith(("    why EMPTY:", "    the parts named", "    fix (vent):")):
                fig[5].append("    " + line.strip()[:220])
            elif it and it.group(1) not in ("fix", "tried by itself", "try a fix in seconds"):
                fig[4].setdefault(it.group(1), []).append(re.sub(r"\s+\(step [^)]*\)$", "", it.group(2)))
            continue
        flush()
        fig = None
        if line.strip():
            out.append(line[:240])
    flush()
    return out


# ------------------------------------------------------------------ 2.72.7: the stop rule
# WHY (the 2.72.5 timed run, Desktop\IGF_course_2.66_figures\NEXT_ROUND.md): of its 53 builds only 2 passed - M02 and M03
# made 20 builds each re-failing the same few lines (M02 s05 over-filled in all 20, M03 s10 L62 in 12 running), and their
# retry agents (21 / 27 min) ended without PASS on findings the judges and the fix round got anyway. The build itself now
# counts how many builds running printed each finding, and says when the builder's edits have not moved one
STREAK = 3              # the same finding this many builds running: never built for again, listed in the report
STREAK_SKIP = re.compile(r"fixed by itself|waived by \"meaning_ok\"|^  \(a drawing problem|^\s*\(\d+ of the findings above|^  \d+x\d+\s+\w+\s+(FAIL|REVIEW)\b")


# what a --draft build always says: the script is not approved, and the packaging that leaves a draft out (the course pages
# and the package check say "draft - not packaged" of every draft module)
DRAFT_EXPECTED = re.compile(r"\bscript\b( of module \S+)? is not approved|\bdraft - not packaged\b|\bStopped - every module in\b|"
                            r"\bis a draft \(not packaged yet\)")
DRAFT_LINK = re.compile(r"(?:Link outside the package: \S+ \S+ |Missing module start page: )\S*?(module\d+)/")   # the importer
# a course whose every module is a draft has no module to package at all
NO_MODULES = re.compile(r"no module folders named module01|course_map\.js lists module01")


def draft_clean_line(m, expected, module):
    return ("DRAFT CLEAN %s - every check passed but the approval, and what follows from it (%s); the deck and the task pages are "
            "walked: walk_review.py prepare <course> --module %s. A draft is never packaged or uploaded - approve the script and "
            "build again for PASS" % (m, ", ".join(sorted(expected)), module))


def draft_only(out, drafts=(), every=False):
    """a check's answer whose every problem line is what a script that is not approved always says (and at least one is): a
    --draft build fails it and still goes on to walk the deck and the task pages. drafts: the module folders marked as drafts
    (the importer's link to a draft's start page is theirs); every: they are all the course's modules (nothing to package)"""
    def own(x):
        link = DRAFT_LINK.search(x)
        return bool(DRAFT_EXPECTED.search(x) or (link and link.group(1) in drafts) or (every and NO_MODULES.search(x)))
    probs = [x for x in out.splitlines() if re.match(r"^\s*[-*]\s", x) or DRAFT_EXPECTED.search(x) or DRAFT_LINK.search(x)]
    return bool(probs) and all(own(x) for x in probs)


def draft_modules(course):
    """(the module folders of the course marked DRAFT_NOT_PACKAGED.txt, whether they are all of its modules)"""
    import workspace
    mods = os.path.join(course, workspace.MODULES)
    try:
        names = [d for d in os.listdir(mods) if re.match(r"module\d+$", d)]
        drafts = {d for d in names if os.path.isfile(os.path.join(mods, d, "DRAFT_NOT_PACKAGED.txt"))}
    except OSError:
        return set(), False
    return drafts, bool(names) and len(drafts) == len(names)


def finding_keys(say, draft=False):
    """the answer's findings as keys that stay the same while the finding does: each top-level line (a figure: one per kind
    of problem), without its numbers (px, seconds, counts and sizes move as the builder edits). draft (--draft, 2.150.3): the
    "script is not approved" finding is what a draft expects, so it never counts toward the stop"""
    keys = []
    for x in say:
        if not re.match(r"^  \S", x) or STREAK_SKIP.search(x) or (draft and DRAFT_EXPECTED.search(x)):
            continue
        f = re.match(r"^  FIGURE (\S+) - .*?\): (.*?)(?: \(unchanged since.*)?$", x)
        if f:
            keys += ["FIGURE %s: %s" % (f.group(1), re.sub(r" x\d+$", "", k.strip())) for k in f.group(2).split(", ")]
            continue
        k = re.sub(r"\s\(?x\d+\)?|\s*\([\d.\- ]+px\)", "", x.strip())
        k = re.sub(r"(?<![A-Za-z\d])\d+(?:\.\d+)?|(?<=\dx)\d+", "#", k)          # never a slide id's (s05)
        keys.append(" ".join(k.split()))
    return list(dict.fromkeys(keys))


def streak(path, keys):
    """-> {finding: builds running} after this build. A finding counts on while every build prints it, and starts again
    when one does not; a clean build ([] keys) starts every count again"""
    try:
        old = json.load(io.open(path, encoding="utf-8"))
    except (OSError, ValueError):
        old = {}
    new = {k: int(old.get(k) or 0) + 1 for k in keys}
    try:
        io.open(path, "w", encoding="utf-8", newline="\n").write(json.dumps(new, indent=1, sort_keys=True))
    except OSError:
        pass
    return new


def stop_lines(counts, m):
    """the lines the builder stops by (BUILDER_CARD "Stop"): the findings STREAK builds running, and STOP when they are all
    that is left"""
    stuck = [k for k, n in counts.items() if n >= STREAK]
    if not stuck:
        return []
    out = ["SAME FINDING %d BUILDS RUNNING (BUILDER_CARD \"Stop\") - your changes have not moved it: never build for it again, "
           "list it in your report: %s" % (STREAK, "; ".join(stuck[:8]) + (" ..." if len(stuck) > 8 else ""))]
    if len(stuck) == len(counts):
        out.append("STOP - everything this build prints has failed %d builds running: stop building %s and report it (the "
                   "judges and the one fix round take it from here)" % (STREAK, m))
    return out


def short_list(items, width=220):
    """the same line once, with how many times it came ("cut off - circle 43.6 px" twice on one slide is one line)"""
    seen = {}
    for x in items:
        seen[x] = seen.get(x, 0) + 1
    return [(x[:width] + ("..." if len(x) > width else "")) + (" (x%d)" % n if n > 1 else "") for x, n in seen.items()]


AUDIT_LINE = re.compile(r"^\s*(slide \d+ \(\w+\)): (.*)$")


def short_audits(out):
    """run_audits.py's answer -> per viewport and slide, each kind of finding once with its count and the range of px"""
    lines, size, groups, order = [], "", {}, []
    for raw in out.splitlines():
        if raw.startswith("Built "):
            continue
        m0 = re.match(r"^\s*(\d+x\d+)\s+(\w+)\s+(FAIL|PASS|REVIEW)\b(.*)$", raw)
        if m0:
            size = m0.group(1)
            if m0.group(3) != "PASS":
                key = (size, "", raw.strip())
                groups.setdefault(key, [])
                order.append(key)
            continue
        m = AUDIT_LINE.match(raw)
        if m:
            what = m.group(2)
            kind = re.sub(r'"[^"]*"|\d+(\.\d+)?', "", what)
            kind = " ".join(kind.replace("px on screen", "").replace(" by  px", "").split())
            key = (size, m.group(1), kind)
            if key not in groups:
                order.append(key)
            groups.setdefault(key, []).append(what)
            continue
        if raw.strip() and not order:
            lines.append(raw.rstrip())
        elif raw.strip():
            key = (size, "", raw.strip())
            if key not in groups:
                order.append(key)
                groups[key] = []
    for key in order:
        size_, slide, kind = key
        hits = groups[key]
        if not slide:
            lines.append("  " + kind[:200])
            continue
        px = sorted(float(v) for h in hits for v in re.findall(r"(\d+(?:\.\d+)?) px", h))
        rng = (" (%g-%g px)" % (px[0], px[-1]) if px and px[0] != px[-1] else " (%g px)" % px[0] if px else "")
        lines.append("  %s %s: %s%s%s" % (size_, slide, kind, " x%d" % len(hits) if len(hits) > 1 else "", rng)
                     if len(hits) > 1 else "  %s %s: %s" % (size_, slide, hits[0][:200]))
    return lines


def draft_stop(course, module):
    """a build without --draft of a script that is not approved, or changed since its approval -> the line that stops it in
    the first second (the compile refused it, or the words check failed on it, minutes later). None: approved, or no
    script yet (the compiler says what is missing)"""
    import content_script as cs
    try:
        path = cs.paths(course, module)["script"]
        script = cs.load(path) if os.path.isfile(path) else None
    except (ValueError, OSError):                # a module name the compiler judges, an unreadable script: it says why
        return None
    if script is None:
        return None
    if script.get("status") == "approved" and script.get("approved_hash") == cs.content_hash(script):
        return None
    why = "changed since its approval" if script.get("status") == "approved" else "not approved"
    return ("Stopped - script is draft - approve first (content_script.py approve <course> --module %s --by \"<name>\"): "
            "the content script of %s is %s, and the deck is built only from approved words (L29). For a preview build, "
            "add --draft." % (module, cs.mid(module), why))


def pull_first(course):
    """Every build pulls the experts' answers first, so what the script is checked against is what the editor holds now.
    A course with no portal.json has nothing to pull. -> 0 to go on, 2 when the pull asks which course in preparation it is
    (the list is printed and the build stops), the pull's own code is never a stop: no key or no connection is a note."""
    import workspace
    if os.environ.get("NOVIKONTAS_TRIAL") == "1" or not os.path.isfile(workspace.claude_path(course, "portal.json")) \
            or os.path.isfile(os.path.join(workspace.master_of(course), "FACTORY_TRIAL.json")):
        return 0
    try:
        import course_portal
        code = course_portal.cmd_pull(course)
    except Exception as err:                       # noqa: BLE001 - a pull that could not run never stops a build
        print("Not pulled from the training app before this build - %s" % err)
        return 0
    if code == 2:
        print("Nothing is built: choose the course in preparation first (above), pull again, then build.")
        return 2
    if code:
        print("Not pulled from the training app before this build (exit %d, said above) - the build goes on with the files as they are." % code)
    return 0


TEMP_PAGES = re.compile(r"^(?:_audit_\d+(?:_\d+x\d+)?|_layout_precheck_\d+|_slides_drawing_\d+)\.html?$", re.I)


def sweep_temp_pages(course, module):
    """the working pages the checks write beside the deck (_audit_<pid>_WxH.html, _layout_precheck_<pid>.html) and a stopped
    build left behind: removed, so they are never in the package. -> how many were removed"""
    try:
        import compile_module as cm
        import workspace
        mdir, _ = cm.module_folder(workspace.work_folder(course, create=False), module)   # the master folder's course\
        pres = os.path.join(mdir, "presentation")
        names = [n for n in os.listdir(pres) if TEMP_PAGES.match(n)]
    except Exception:                                    # noqa: BLE001 - no folder, nothing to sweep
        return 0
    gone = 0
    for n in names:
        try:
            os.remove(os.path.join(pres, n))
            gone += 1
        except OSError:
            pass
    return gone


def main(argv=None):
    """the build, and its own working files removed whatever happens"""
    args = list(sys.argv[1:] if argv is None else argv)
    ap = argparse.ArgumentParser(add_help=False)
    ap.add_argument("course")
    ap.add_argument("--module", required=True)
    try:
        known, _ = ap.parse_known_args(args)
    except SystemExit:
        return build(args)                               # the build's own parser says what is wrong
    sweep_temp_pages(known.course, known.module)
    try:
        return build(args)
    finally:
        sweep_temp_pages(known.course, known.module)


def build(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("course")
    ap.add_argument("--module", required=True)
    ap.add_argument("--viewport", action="append", default=[], help="another audit size, WxH (1280x800, 1024x768, 1280x720 and "
                                                                     "1920x1080 always run)")
    ap.add_argument("--no-course-pages", action="store_true", help="a module agent in a parallel build: no compile_course.py")
    ap.add_argument("--no-fix", action="store_true", help="the figure pre-check makes no fix of its own")
    ap.add_argument("--no-review", action="store_true", help="the task pages are not answered, graded or walked (factory "
                    "tests) - a real build's walk review is then incomplete")
    ap.add_argument("--no-walk", action="store_true", help="2.116.0: no walk review gate and no walk pictures (the task pages "
                    "are graded only) - factory tests, and "
                    "the workflow's QA check (the walk judge reads the builder's walk at the same time). A real build is not done "
                    "without the walk review (walk_review.py)")
    ap.add_argument("--draft", action="store_true", help="the script is not approved: a preview, never packaged or uploaded; "
                                                         "its approval findings are expected, and the deck and task pages "
                                                         "are walked so a review can be prepared")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--full", action="store_true", help="never stop early - every stage and every size at once, every run; the "
                                                        "drawing check and the audits judge every slide and page again")
    ap.add_argument("--quick", action="store_true", help="while fixing a module: the audits and the fit walk at 1280x800 only. "
                                                         "Never PASS - the module is not finished until a full build passes")
    ap.add_argument("--whole", action="store_true", help="the whole build even after a PASS (every stage, the course pages and the "
                                                         "package; the caches still skip what is unchanged) - the one a walk "
                                                         "review is signed on")
    ap.add_argument("--layout-round", type=int, default=0, help=argparse.SUPPRESS)
    ap.add_argument("--wait", action="store_true", help="wait for this module's build that said STILL BUILDING and print its "
                                                        "answer (2.63.3)")
    ap.add_argument("--long-pole", action="store_true", help="the course's biggest module (build_order.py, 2.71.0): its first "
                                                             "build never waits for another module's first build")
    ap.add_argument("--full-output", action="store_true", help="print every finding in full, as the log has it (2.71.0: the "
                                                               "answer is one line per problem, with its fix)")
    ap.add_argument("--slides", metavar="s05,s10", help="the iteration path: check only these slides in seconds - the deck laid "
                                                         "out in memory, the slides audited at 1280x800 and 1024x768, their "
                                                         "neighbours compared (L62) - nothing written, nothing built. A "
                                                         "module is done only by a whole build (every size, every slide)")
    ap.add_argument("--inner", action="store_true", help=argparse.SUPPRESS)
    ap.add_argument("--auto", action="store_true", help="2.73.0 Phase B with no agent: at PHASE A CLEAN, each slide's photo slot "
                                                       "whose course-catalogue pick is good enough takes it, and the module is "
                                                       "built again once (visual_needs.py fill --auto)")
    ap.add_argument("--auto-round", action="store_true", help=argparse.SUPPRESS)
    ap.add_argument("--no-pull", action="store_true", help="no pull of the experts' answers from the training app before the "
                                                           "build (offline work, tests)")
    ap.add_argument("--factory-change", metavar="WHY", default="", help="build although the factory is not the commit the course "
                    "is pinned to, or has edits not committed (factory_freeze.py); the reason is written into the log")
    ap.add_argument("--no-precheck", action="store_true", help="skip the pre-check (precheck.py: missing pictures, photographs "
                                                               "under 800 px, dense text with no picture ...) - 2.65.0")
    o = ap.parse_args(argv)
    if o.quick and (o.full or o.slides):
        ap.error("--quick cannot be combined with --full or --slides")
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    t0 = time.time()
    import workspace
    import content_script as cs
    course = workspace.work_folder(o.course, create=False)
    if not (o.draft or o.slides or o.layout_round or o.auto_round):
        stop = draft_stop(course, o.module)
        if stop:
            print(stop)
            return 2
    if not (o.no_pull or o.slides or o.layout_round or o.auto_round):      # a round of a build already pulled
        stop = pull_first(course)
        if stop:
            return stop
    import compile_module as cm
    mdir, why = cm.module_folder(course, o.module)
    if not mdir:
        print("Stopped - " + why)
        return 2
    m = cs.mid(o.module) if str(o.module).isdigit() else str(o.module)
    logdir = workspace.claude_path(course, "_build")
    os.makedirs(logdir, exist_ok=True)
    import factory_freeze
    fz_ok, fz_msg, fz_record = factory_freeze.gate(course, o.factory_change) if not o.slides else (True, "", {})
    if not fz_ok:
        print(fz_msg)
        return 2
    import cf_timing                 # 2.65.0 - the module's clock (gold standard 30-40 min), if --init-build did not start it
    if o.layout_round == 0:
        cf_timing.clock_start(course, m, since="its first build run")
    if o.slides:                    # 2.72.7: a slide check in seconds - nothing built, nothing written
        sizes = [(1280, 800), (1024, 768)] + [tuple(int(x) for x in v.split("x")) for v in o.viewport
                                              if v not in ("1280x800", "1024x768")]
        code, lines = check_slides(course, o.module, [x.strip() for x in o.slides.split(",") if x.strip()], sizes)
        print("SLIDES %s - %s (laid out in memory as the next build lays it out):" % (m, "clean" if code == 0 else "NOT CLEAN"
                                                                                       if code == 1 else "not measured"))
        print("\n".join(lines))
        return code
    if not o.draft and os.path.isfile(cs.paths(course, o.module)["script"]):
        script = cs.load(cs.paths(course, o.module)["script"])
        changed = cs.basis_changes(course, script) \
            if script.get("status") == "approved" and script.get("approved_hash") == cs.content_hash(script) else []
        if changed:                  # the expert changed a Sub-ILO or the outcome review after the script was approved
            print(cs.course_gate.basis_message(o.module, changed, "built"))
            return 2
    blanks = [] if o.draft else starter_blanks(course, o.module)
    if blanks:                       # 2.52.0: nothing is built on a sheet with the starter's blanks in it
        print("FAIL %s - nothing built: the build sheet %s still has the starter's blanks - fill %s (or let Phase A hold "
              "them: compile_module.py <course> --module %s --fill-slots, 2.73.0)"
              % (m, os.path.basename(cm.build_path(course, o.module)),
                 "; ".join("%s: %s" % (", ".join(ids), what) for ids, what in blanks), o.module))
        return 1
    # 2.65.0 - the pre-check: what would fail the build or make it look poor, found in a second from the files alone
    # (precheck.py) - a missing picture, a photograph under 800 px, dense text with no picture - before the figures stage,
    # the slowest one, is spent on a build that could not pass (owner, 2026-10-26: "cut time and usage, quality the same")
    pre_notes = []
    if str(o.module).isdigit() and o.layout_round == 0 and not o.draft:
        # 2.73.2 (owner, 2026-10-28) - the course's small pictures are reused, made sharp on THIS computer first (Real-ESRGAN,
        # once per picture, nothing sent anywhere; a picture with words keeps the plain enlargement); not installed: as before
        up = os.path.join(SKILLS, "course-visuals", "scripts", "upscale_photos.py")
        if os.path.isfile(up) and os.environ.get("CF_UPSCALE", "").lower() != "off":     # off: a test, the same on every PC
            ucode, uout = run([PY, up, course, "--modules", str(int(o.module))], timeout=1800)
            if ucode == 0 and re.search(r"\benlarged\b|made sharp", uout, re.I):
                print("Photographs made sharp on this computer first (upscale_photos.py, Real-ESRGAN)")
    if not o.no_precheck and str(o.module).isdigit() and o.layout_round == 0:
        import precheck
        # a module built before is a rebuild: the small pictures it already has are notes (fix/GUIDE.md 3b)
        # 2.73.0: a deck Phase A built is no rebuild until the module has PASSED - else Phase B's new pictures under 800 px
        # would pass as "pictures it already had" (bench M11: three went in that way)
        try:
            was_passed = bool(json.load(io.open(os.path.join(logdir, "%s_clock.json" % m), encoding="utf-8")).get("passed"))
        except (OSError, ValueError):
            was_passed = False
        try:
            phase_a = bool(cs.load(cm.build_path(course, o.module)).get("phase_a"))
        except (OSError, ValueError):
            phase_a = False
        built = os.path.isfile(os.path.join(mdir, "presentation", "index.html"))
        must, pre_notes = precheck.check(course, o.module, rebuild=built and (was_passed or not phase_a))
    elif not o.no_precheck and str(o.module).lower() == "final" and o.layout_round == 0:
        import precheck                  # the final assessment: L58 across the course (its questions' photographs)
        must, pre_notes = precheck.course_twins(course, o.module)
    else:
        must = []
    if must:
        print("FAIL %s - nothing built: the pre-check found %d thing(s) to fix first (precheck.py; --no-precheck skips it)"
              % (cs.mid(o.module), len(must)))
        print("\n".join("  - " + x for x in must))
        print("\n".join("  note: " + x for x in pre_notes or []))
        return 1
    slots_left = [] if o.draft else phase_a_slots(course, o.module)      # 2.73.0 - Phase A: placeholders still in
    # 2.62.1 - every hidden browser of this build writes its real seconds (cf_timing.py); a round the layout retry
    # replaces keeps its own log (_build\M01_build.round1.log) - both were lost when a round was slow (IGF M02 v262)
    timing = os.environ.get("CF_TIMING") or os.path.join(logdir, "%s_timing.jsonl" % m)
    if not os.environ.get("CF_TIMING") or o.layout_round == 0:
        os.environ["CF_TIMING"] = timing
        if o.layout_round == 0:
            for old in [timing] + [os.path.join(logdir, "%s_build.round%d.log" % (m, k)) for k in (1, 2)]:
                try:
                    os.remove(old)
                except OSError:
                    pass
    log = io.open(os.path.join(logdir, "%s_build.log" % m), "w", encoding="utf-8")
    log.write("===== %s\n" % factory_freeze.stamp(fz_record.get("commit"), fz_record.get("dirty"), o.factory_change))
    say, fails, notes = [], [], ["Pre-check: " + x for x in pre_notes or []]
    stages = []                      # 2.52.0: (stage, seconds) - written into the log, so a slow stage is seen

    def logged(title, out):
        log.write("\n===== %s\n%s\n" % (title, out))

    def timed(title, since):
        stages.append((title, time.time() - since))
        return time.time()

    t_fig = t0
    # 2.63.3 - a module's first build (never built here: no _last.json) measures every figure and tries every fix: one at a
    # time on the computer, the others wait their turn (a queue, 2.71.0) - held through the figures and the compile
    cold = contextlib.ExitStack()
    if o.layout_round == 0 and not os.path.isfile(os.path.join(logdir, "%s_last.json" % m)):
        import browser_slots
        waited = cold.enter_context(browser_slots.cold_turn(first=o.long_pole))
        log.write("\n===== first build: waited %.0f s for another module's first build (browser_slots.cold_turn)\n" % waited)
        if waited >= 5:
            notes.append("First build: waited %.0f s for another module's first build to finish its figures (one at a time)" % waited)
    # 1 - every figure at once, before the compile. 2.54.0 (built as 2.52.0 on its own branch): the module's design files are made the factory's first (the
    # compile does it too) - the figures are measured on their real slide with the module's own gb_compose.css, and a deck
    # built by a newer compiler (the figure first in the markup, .dom-fig) measured with the older style file puts the
    # figure in the wrong column. A file edited inside the module is left alone here; the compile stops on it
    if os.path.isdir(mdir):
        try:
            d_code, d_said = cm.ensure_design(mdir)
            if d_code == 0 and not d_said.startswith("Design files: all "):
                notes.append(d_said)                 # 2.150.3: the factory's own newer files, put in by itself - one line
        except Exception:                          # noqa: BLE001 - the compile checks the design files again and says why
            pass
    fig_text = ""
    if str(o.module).isdigit():
        try:
            import figure_fit
            fcode, fig_text, _ = figure_fit.run_all(course, o.module, fix=not o.no_fix, full=o.full)
        except Exception as err:                     # noqa: BLE001 - the compile's own drawing check still runs
            fcode, fig_text = 1, "Figures: the pre-check could not run (%s) - the compile's drawing check still judges them" % err
        logged("figures (figure_fit.py)", fig_text)
        body = [x for x in fig_text.splitlines()[1:-1]]
        if body:
            say.append("FIGURES")
            say += body if o.full_output else short_figures(body, workspace_figdir(course, o.module))
        if fcode:
            fails.append("figures")
    t = timed("figures (figure_fit.py)", t_fig)
    key = inputs_key(course, o.module)
    last = last_full(logdir, m)
    # after a whole PASS, a fix to a few slides is a changed-slides build: the deck is compiled again, every size is measured
    # in one wave (the caches judge only the slides that changed), and the course pages, the package and the walk wait for
    # the one whole build (--whole) the walk review is signed on
    keys = slide_keys(course, o.module, mdir)
    changed = None if (o.full or o.quick or o.draft or o.whole or o.layout_round or o.auto_round) \
        else changed_since_pass(last, keys)
    if figures_only_round(fails, o.full, last, key):
        # 2.56.0 - a figures-only round: everything else passed on the last full build, from these same words and build
        # sheet; the compile and the checks are run again once the figures are clean (a fix in a spec moves only its figure)
        write_stages(log, stages, t0)
        log.close()
        print("\n".join(say))
        print("FAIL %s - figures (%.0f s; a figures-only round: the rest passed on the last full build and the script and build "
              "sheet are unchanged - fix these in the studio, run again; the full build runs once they are clean, --full now)"
              % (m, time.time() - t0))
        print(stage_line(stages))
        if not o.no_fix:                         # 2.72.7: a check (QA's --no-fix) is no build of the builder's
            for x in stop_lines(streak(os.path.join(logdir, "%s_streak.json" % m), finding_keys(say, o.draft)), m):
                print(x)
        print("Full log: %s" % log.name)
        return 1
    # 2 - the compile (with its own drawing check)
    cmd = [PY, os.path.join(HERE, "compile_module.py"), course, "--module", str(o.module)]
    cmd += ["--draft"] if o.draft else []
    cmd += ["--force"] if o.force else []
    cmd += ["--full"] if o.full else []          # 2.57.0: the drawing check judges every slide and page, not only the changed
    ccode, cout = run(cmd, timeout=int(os.environ.get("CF_COMPILE_TIMEOUT") or 900))   # a module of 120 screens needs longer
    logged("compile_module.py", cout)
    t = timed("compile (compile_module.py, its drawing check)", t)
    cold.close()                                 # the next module's first build may start
    if ccode == 2:
        write_stages(log, stages, t0)
        print("\n".join(say + ["", "COMPILE - stopped:"] + ["  " + x for x in lines_of(cout, 25)]))
        print("Full log: %s" % log.name)
        log.close()
        return 2
    probs, rec = compile_problems(cout)
    # every compile problem a drawing finding - the figures above again, or a task page's figure judged here: still a
    # figures-only build (2.56.0). Judged on the whole list, before the figures' repeats are taken out of it
    drawing_only = ccode == 1 and bool(probs) and all(re.search(r"\b(empty|text zone|inside|cut off|small text|label|contrast|"
                                                                r"photo over drawing|scrolls)\b|: inset - ", x) for x in probs)
    shown = figure_slides(fig_text)
    probs = [x for x in probs if not any(re.search(r"\(%s\)[ :]" % re.escape(s), x) and re.search(r"\b(empty|text zone|inside|"
                                                                                                    r"cut off|small text|label|contrast)\b", x)
                                         for s in shown)]
    # 2.66.0 - drawings still to fix: no layout round this build (the timed gas M02 build's first run spent 447 s building
    # again the slides of four drawings its builder was about to redraw - a drawing that changes moves its slide anyway)
    drawings_open = "figures" in fails or any(re.search(r"\b(empty|text zone|inside|cut off|small text|label|contrast|"
                                                        r"photo over drawing|scrolls)\b", x) for x in probs)
    expected = set()                 # fails a --draft build always has: the script is not approved, and what follows from it
    if ccode != 0 or probs:
        fails.append("compile")
        if o.draft and draft_only("\n".join("  - " + x for x in probs)):
            expected.add("compile")
        say.append("COMPILE - %d problem(s) to fix%s:" % (len(probs), " (the figures above not repeated)" if shown else ""))
        say += ["  - " + x for x in (probs if o.full_output else short_list(probs))]
        if any("L54" in x or "drawing" in x for x in probs):
            say.append("  (a drawing problem: fix the drawing, or mark a crossing that is meant data-may-cross / data-no-contain / "
                       "data-may-overlap; a kit figure: studio.py <figure>.kit.json --step all)")
    if "Not checked:" in cout:
        fails.append("drawing check not run")
        say.append("DRAWING CHECK did not run: " + cout.split("Not checked:", 1)[1].strip().splitlines()[0])
    if rec:
        notes.append("RECOMMENDED (L60): " + rec)
    mm = re.search(r"Real photographs still missing.*?listed in\s*\n\s*(\S.*?)\n((?:  - .*\n?)*)", cout)
    if mm:
        notes.append("Pictures still missing (found or generated - never taken, 2.73.2): %d thing(s), listed in %s" % (len(mm.group(2).strip().splitlines()), mm.group(1).strip()))
    # 2.52.0 - the compile's notes on pictures: left out of the package, and real photos a task question could stand on
    ml = re.search(r"Pictures no page shows - left out of the package.*?\n((?:  - .*\n?)*)", cout)
    if ml:
        notes.append("Left out of the package (no page shows them; kept in assets\\img\\_unused\\): " +
                     ", ".join(x.strip()[2:] for x in ml.group(1).strip().splitlines()))
    mt = re.search(r"Real photographs a task question could be answered on.*?\n((?:  - .*\n?)*)", cout)
    if mt:
        rows = [re.search(r"\((\w+), [\w_]+\): the real photograph (\S+)", x) for x in mt.group(1).strip().splitlines()]
        notes.append("NOTE - a real photograph could carry: " + ", ".join("%s (%s)" % (r.group(1), r.group(2)) for r in rows if r)
                     + " - the build-sheet lines are in the full log (compile_module.py)")
    # 2.63.0 - the compiler's own notes: words past their layout's measured budget, an inset moved under the words
    notes += list(dict.fromkeys(x.strip()[6:] for x in cout.splitlines() if x.startswith("Note: ")))
    # 3 - the checks, at the same time
    deck = os.path.join(mdir, "presentation", "index.html")
    jobs = {
        # --module-dir (2.58.0): the folder this build resolved - for "final" check_script_match looked in modules\mfinal
        "words (instructor)": [PY, os.path.join(FACTORY, "check_script_match.py"), course, "--module", str(o.module), "--part", "instructor",
                               "--module-dir", mdir],
        "words (trainee)": [PY, os.path.join(FACTORY, "check_script_match.py"), course, "--module", str(o.module), "--part", "trainee",
                            "--module-dir", mdir],
        "navigation": [PY, os.path.join(MEASURE, "check_navigation.py"), mdir],
    }
    # 2.69.0 - 1280x720 too: a 16:9 laptop at 150 % (1920x1080) or a 720p projector - the gas course's M01 s15 table cut
    # its own headings and step names there, and 1280x800 / 1024x768 both passed it (owner's screenshots, 2026-10-27)
    # 1920x1080 too (gate 9): the projector, where a words-only slide left half empty was never measured - SCMA's slides
    # passed at the three tablet sizes and the owner saw half of every screen blank on the projector (2026-12-08)
    sizes = list(ALWAYS_SIZES) + [v for v in o.viewport if v not in ("1280x800",) + ALWAYS_SIZES]
    # the compile or the figures failed: the audits and the walks would only measure a deck that is about to change - only
    # the checks that read files run (the words, the navigation); --full runs every stage anyway
    real = [f for f in fails if f not in expected]
    fast = stops_before_checks(real, o.full)
    ak1, ak2 = None, None
    if os.path.isfile(deck) and not fast:
        # 2.57.0 - a slide audited clean and unchanged in everything it loads is not measured again (--full: every slide)
        a = [PY, os.path.join(MEASURE, "run_audits.py"), deck, "--quiet", "--cache", os.path.join(logdir, "%s_audits_clean.json" % m)]
        a += ["--full"] if o.full else []
        a += ["--slots", os.path.join(logdir, "%s_slots.json" % m)]          # 2.73.0: each picture slot's real px size
        ak2 = "audits 1280x800 %s" % " ".join(sizes)
        # the deck walked with Next to every slide's last step (fit_gate.py, Playwright): the audits measure each slide as
        # it opens, and an answer or a last line that arrives later was never measured - one job a size, side by side
        # every size at once, each size's findings said, whether or not another size failed: one build shows every fault.
        # --quick measures 1280x800 (the tablets' own size) only
        every = {ak2: a + sum((["--viewport", v] for v in sizes), [])}
        fit = lambda v: fit_job(course, o.module, deck, v, o.no_walk, os.path.join(logdir, "%s_fit_%s_clean.json" % (m, v)), o.full)  # noqa: E731
        every.update({"fit %s (every Next)" % v: fit(v) for v in sizes})
        if every_size(o.quick):
            jobs.update(every)
            jobs["fit 1280x800 (every Next)"] = fit("1280x800")
        else:
            ak1 = "audits 1280x800"
            jobs[ak1] = a
            jobs["fit 1280x800 (every Next)"] = fit("1280x800")

    if not o.no_course_pages and not fast and not changed:
        jobs["course pages (compile_course.py)"] = [PY, os.path.join(HERE, "compile_course.py"), course]
    # 4 - the task pages are answered at the same time (2.50.1: a third of a passing build): every question graded right and
    # wrong by its own keys and, when the module can be reviewed, photographed as a trainee meets it into the walk folder,
    # beside the deck's stops - the walk review judges both. Each page's fingerprint is stamped first: a page changed
    # after this walk is stale to the review. A page walked clean and unchanged since keeps its pictures. A draft is walked
    # too (its only fails the approval and what follows from it): its task pages are what walk_review.py prepare needs
    want_review = walks_tasks(o.no_review, o.full, real, fast)
    if want_review:
        walking = not (slots_left or o.no_walk)
        jobs["task pages"] = task_job(mdir, walk_review_py().stamp_tasks(course, o.module) if walking else "", logdir)
    pkg_cmd = None if fast or changed else [PY, os.path.join(FACTORY, "check_course_package.py"),
                                            os.path.join(course, workspace.MODULES)]
    if fast:
        notes.append("NOT RUN: the audits, the fit walk, the task pages, the course pages and the package - the %s failed; fix "
                     "that first (--slides s05,s08 checks single slides in seconds; --full runs every stage regardless)"
                     % " and the ".join(f for f in ("figures", "compile") if f in real))

    results, took, early = run_checks(jobs, pkg_cmd)
    ak = ak2 if ak2 in results else ak1
    t = timed("the checks, at the same time (wall clock)", t)
    stages += [("  " + k, took[k]) for k in list(jobs) + ["course package"] if k in took]
    if early:
        # 2.63.0 - the round is built again: what the checks found on the slides is said; the task pages' job and the
        # package check that were ended (or never started) run in the next round
        code, out = results[ak]
        logged(ak, out)
        fails.append(ak)
        say.append("%s - FAIL:" % ak.upper())
        say += short_audits(out) if not o.full_output else \
            ["  " + x for x in lines_of("\n".join(y for y in out.splitlines() if not y.startswith("Built ")), 40)]
        stopped = sorted(k for k in jobs if k not in took or k == "task pages") + ["course package"]
        log.write("\n===== ended early - this round is built again: %s\n" % ", ".join(stopped))
    if early is None and slots_left and "course package" in results:
        results["course package"] = without_placeholders(*results["course package"])
    if early is None and o.no_course_pages and "course package" in results:
        pcode, pout, left = own_package_findings(*results["course package"], folder=os.path.basename(mdir))
        if left and pcode != 0:
            # the module's own findings fail it; the left-out ones are only listed in the log
            pout += "\n(%d of the findings above concern the course's own pages or another module - the check after assembly's)\n" % left
        results["course package"] = (pcode, pout)
        if left:
            notes.append("Course package: %d finding(s) about the course's own pages or other modules left to the check after "
                         "assembly (compile_course.py, then check_course_package.py)" % left)
    for k in [x for x in list(jobs) + ["course package"] if x != "task pages" and x in results] if early is None else []:
        code, out = results[k]
        logged(k, out)
        if code != 0:
            fails.append(k)
            if o.draft and draft_only(out, *draft_modules(course)):    # what a script that is not approved always says: not the build's
                expected.add(k)
            say.append("%s - FAIL:" % k.upper())
            # the audits name every element and its words (run_audits.summarise), so they keep more lines - no --json run to find them
            if k.startswith("audits") and not o.full_output:      # 2.71.0: per slide, each kind once with its count
                say += short_audits(out)
            else:
                say += ["  " + x for x in lines_of("\n".join(y for y in out.splitlines() if not y.startswith("Built ")),
                                                   40 if k.startswith("audits") else 12)]
    # a Next that changes nothing, a figure panel with nothing drawn in it: found on the walk's pictures by a machine, said here
    # as must-fix and listed in the reviewers' brief, so no reviewer spends a look on them (walk_review.py faults)
    fit1 = "fit 1280x800 (every Next)"
    if early is None and not o.no_walk and fit1 in results and results[fit1][0] in (0, 1):
        try:
            found_ = walk_review_py().faults(course, o.module)
        except Exception as why:                       # noqa: BLE001 - the reviewers still see the pictures
            found_ = []
            notes.append("The walk pictures were not checked by machine (%s) - the reviewers look at them" % why)
        if found_:
            fails.append("walk faults")
            say.append("WALK FAULTS - %d to fix (measured on the walk's pictures; the reviewers will not look at them):" % len(found_))
            say += ["  " + x for x in walk_review_py().fault_lines(found_)]
            logged("walk faults", "\n".join(walk_review_py().fault_lines(found_)))
    passed = not fails
    # 2.63.3 - MODULE CLEAN: in a parallel build (--no-course-pages) everything but the course package passed - the package is
    # judged after assembly
    real = [f for f in fails if f not in expected]
    draft_clean = o.draft and bool(fails) and not real and "task pages" in results and not slots_left
    clean = passed or (o.no_course_pages and fails == ["course package"]) or draft_clean
    module_clean = False                       # said under FAIL - course package: the task pages graded as they should
    if want_review and clean and "task pages" in results:
        rcode, rout = results["task pages"]
        logged("review_sheets.mjs", rout)
        if rcode == 1:
            passed = False
            fails.append("task pages")
            say.append("TASK PAGES - FAIL (review_sheets.mjs answered every question by its own keys and checked every leader "
                       "line as the engine placed it - fix the drawing or the build sheet's \"labels\"):")
            say += ["  " + x for x in rout.splitlines() if "FAIL" in x]
        elif rcode == 0:                         # Phase A (picture spaces still to fill) is graded only and not clean yet
            module_clean = not slots_left
        else:
            notes.append("Task pages not answered (%s) - no question was graded and the walk review has no task page to judge "
                         "until this runs (GUIDE 2f)" % (lines_of(rout, 1) or ["?"])[0])
    slowest = write_stages(log, stages, t0, timing)
    log.close()
    if slowest and slowest[0] > 60:      # 2.62.1: one hidden browser for over a minute - a stalled page or a loaded PC
        notes.append("SLOW: one hidden browser took %.0f s (%s) - a page that barely settles, or a busy computer; the "
                     "build log lists the slowest runs" % slowest)
    try:                                   # what the next run may skip (2.56.0 - a figures-only round)
        io.open(os.path.join(logdir, "%s_last.json" % m), "w", encoding="utf-8").write(json.dumps(dict(
            {"inputs": key, "fails": fails, "factory": fz_record,
             "only_figures": bool(fails) and set(fails) <= {"figures", "compile"} and ("compile" not in fails or drawing_only)},
            **whole_record(last, key, keys, (passed or (o.no_course_pages and fails == ["course package"]))
                           and not (changed or o.quick or o.draft or slots_left),
                           [cs.paths(course, o.module)["script"], cm.build_path(course, o.module)]))))
    except OSError:
        pass
    for x in say:
        print(x)
    for x in notes:
        print(x)
    # 2.116.0 - THE WALK REVIEW GATE: a module whose checks all pass is still not done until an AI reviewer has looked at every
    # stop of every slide as a trainee does (walk_review.py; compile/GUIDE.md says how the lead session runs it).
    # It is reached at MODULE CLEAN too: a module of a parallel build never passes by itself (the course package is judged
    # after assembly), so there the walk review's state is printed under MODULE CLEAN and neither `passed` nor `fails`
    # changes - the builder stops at module clean and the workflow's walk judge reviews the slides. A parallel build whose
    # course package passes too (the course was assembled before) is the same builder's: it prints PASS and the same line
    passed, fails, walk_open, walk_said = walk_step(course, o.module, deck, passed, fails, parallel=o.no_course_pages,
                                                    skip=bool(slots_left) or o.no_walk or o.draft or o.quick or bool(changed))
    if changed and passed:
        print(changed_line(m, changed, sizes, time.time() - t0, o.module))
        if stages:
            print(stage_line(stages))
        print("Full log: %s" % log.name)
        return 0
    secs = time.time() - t0
    needs = ""
    if slots_left or os.path.isfile(os.path.join(workspace.claude_path(course, "visuals"), "%s_VISUAL_NEEDS.json" % m)):
        try:                                             # 2.73.0 - what Phase B fills, with each slot's measured size
            import visual_needs
            needs = visual_needs.write(course, o.module)
        except Exception as why:                         # noqa: BLE001 - the needs file is a help, never a stop
            needs = "the needs file could not be written: %s" % why
    # the picks go in whether or not the other checks passed: a slide cut on the tablet does not need its picture any
    # less, and a builder who waited for PHASE A CLEAN lost a run and filled them by hand (the factory trial)
    if slots_left and o.auto and not o.auto_round:
        import visual_needs
        filled = visual_needs.fill(course, o.module)
        if filled:
            print("AUTO - %d photo slot(s) filled from the course photo catalogue with no agent (%s) - built again once (%.0f s so far)"
                  % (len(filled), ", ".join("%s <- %s" % x for x in filled), secs))
            sys.stdout.flush()
            return main(list(sys.argv[1:] if argv is None else argv) + ["--auto-round"])
    if o.quick and passed:
        print(quick_line(m, secs))
        if slots_left:
            print("  %d picture slot(s) still hold Phase A's stand-ins: %s" % (len(slots_left), ", ".join("%s (%s)" % x for x in slots_left)))
        if stages:
            print(stage_line(stages))
        print("Full log: %s" % log.name)
        return 5
    if o.quick and not passed:
        print("QUICK build: 1280x800 only - fix these, and the module still needs a full build (no --quick) before it is finished")
    if passed and slots_left:
        print("PHASE A CLEAN %s - every check that does not depend on the pictures passed: figures, compile + drawing check, words, "
              "navigation, every question graded right and wrong, audits 1280x800 %s, course package (%.0f s)"
              % (m, " ".join(sizes), secs))
        print("  %d picture slot(s) still hold Phase A's stand-ins: %s" % (len(slots_left), ", ".join("%s (%s)" % x for x in slots_left)))
        print("  Phase B: fill them from %s - then build again (only the changed slides are judged) for PASS and the walk review"
              % needs)
        if stages:
            print(stage_line(stages))
        print("Full log: %s" % log.name)
        return 4
    if passed:
        print("PASS %s - figures, compile + drawing check, words (instructor, trainee), navigation, audits 1280x800 %s, course package"
              " (%.0f s)" % (m, " ".join(sizes), secs))
        try:                                             # 2.67.0 - its drawings, for the next slide that draws the same
            import figure_library
            figure_library.save(course, o.module)
        except Exception:                                # noqa: BLE001 - the library is a help, never a stop
            pass
        gold = cf_timing.clock_pass(course, m)          # 2.65.0 - at the first PASS: its minutes against 30-40
        if gold:
            print(gold)
        if walk_said:
            print(walk_said)
    elif walk_open:
        print("NOT DONE: %s (%.0f s)" % (walk_open, secs))
        print("  Every other check passed. Run the reviewer on the brief (one Sonnet subagent per batch of up to 4 contact "
              "sheets, returning reviewer JSON - compile/GUIDE.md 2i; never the session that built or fixed the module), then: "
              "walk_review.py sign <course> --module %s --review <reviewer.json> --built-by \"<who built it>\" (and --built-by "
              "again for each one who fixed it). Fix every fail and build again: the "
              "brief then holds only the slides and task pages that changed. Two rounds at most - what still fails after the second is the "
              "operator's: walk_review.py accept, or reopen" % o.module)
    else:
        print("FAIL %s - %s (%.0f s)" % (m, ", ".join(fails), secs))
        if module_clean and fails == ["course package"]:
            print("MODULE CLEAN - only the course package is left, judged after assembly (compile_course.py, then "
                  "check_course_package.py); every question of the task pages graded as it should")
        if walk_said and fails == ["course package"]:
            print(walk_said)
    if stages:
        print(stage_line(stages))
    if o.draft and fails and all(f in expected for f in fails) and not slots_left and not passed:
        print(draft_clean_line(m, expected, o.module))
    if not o.no_fix:                             # 2.72.7: a check (QA's --no-fix) is no build of the builder's
        done = passed or (o.no_course_pages and fails == ["course package"])        # after the task pages' verdict
        counts = streak(os.path.join(logdir, "%s_streak.json" % m), [] if done else finding_keys(say, o.draft))
        for x in stop_lines(counts, m):
            print(x)
    print("Full log: %s" % log.name)
    return 0 if passed else 1


def walk_review_py():
    if MEASURE not in sys.path:
        sys.path.insert(0, MEASURE)
    import walk_review
    return walk_review


def task_job(mdir, walk_dir, logdir):
    """the task pages answered by their own keys -> the command. walk_dir: each question is also photographed as a trainee
    meets it (asked at both tablet sizes, answered wrong, answered right, the set's last screen) for the walk review,
    beside the deck's stops. No walk_dir (picture spaces still to fill, a draft, --no-walk): answered and graded only -
    nothing in the walk folder is touched, so the workflow's QA check never changes the walk its judge is reading"""
    return ["node", os.path.join(MEASURE, "review_sheets.mjs"), mdir, walk_dir or logdir, "--tasks-only",
            "--walk-dir=" + walk_dir if walk_dir else "--grade-only"]


def fit_job(course, module, deck, viewport, no_walk=False, cache=None, full=False):
    """the fit walk of one size -> its command. At 1280x800 it also saves every stop for the walk review, in the folder
    walk_review.py reads (the final assessment's is FINAL) - unless --no-walk. cache: the file of the slides last walked clean
    (one per size: the sizes run side by side); a slide unchanged since is passed over. full: every slide is walked again"""
    return [PY, os.path.join(MEASURE, "fit_gate.py"), deck, "--viewport", viewport] + (
        ["--cache", cache] + (["--full"] if full else []) if cache else []) + (
        ["--walk-dir", walk_review_py().walk_dir(course, module)] if viewport == "1280x800" and not no_walk else [])


def walk_step(course, module, deck, passed, fails, parallel, skip=False):
    """the walk review gate at module clean -> (passed, fails, open, said).
    A build by itself that passed every check is NOT DONE while the review is open: passed turns False, "walk review"
    joins the fails, `open` says why. A module of a parallel build (the course package is judged after assembly) keeps
    its verdict as it is - "FAIL MNN - course package" is what the workflow reads as its pass - and `said` is the line for
    under MODULE CLEAN. skip: picture spaces still to fill, a draft, --no-walk - nothing a reviewer should judge yet"""
    module_clean = passed or (parallel and fails == ["course package"])
    if not module_clean or skip or not os.path.isfile(deck):
        return passed, fails, "", ""
    walk_open, walk_said = walk_gate(course, module, alone=passed and not parallel)
    if walk_open:
        return False, fails + ["walk review"], walk_open, walk_said
    return passed, fails, walk_open, walk_said


def walk_gate(course, module, alone):
    """where the walk review of a module that is clean stands -> (open, said).
    alone (a build by itself that passed every check): `open` says why it is NOT DONE - with the contact sheets and the
    brief of the slides that still need a verdict - or is '' when the review stands.
    not alone (a module of a parallel build, at MODULE CLEAN): nothing is open for the build; `said` is the line printed
    under MODULE CLEAN - the workflow's walk judge takes it from there"""
    walk_review = walk_review_py()
    w_ok, w_kind, w_msg = walk_review.verify(course, module)
    if not alone:
        return "", "WALK REVIEW - %s" % (w_msg if w_ok else "%s: %s\n  %s" % (w_kind, w_msg, WALK_NEXT % (module, module)))
    if w_ok:
        return "", ""
    said = "walk review %s - %s" % (w_kind, w_msg)
    try:
        w_rc, w_lines = walk_review.prepare(course, module, stale_only=True)
        said += "\n  " + "\n  ".join(w_lines + ["still open: " + x for x in walk_review.open_fails(course, module)])
    except Exception as why:                            # noqa: BLE001 - the sheets are a help; the gate stands
        said += "\n  (the contact sheets could not be made: %s)" % why
    return said, ""


ANSWER_WITHIN = 540     # s: a build still running then goes on by itself - under the shell's 10-minute limit (2.63.3)


def running_files(course, module):
    """(the running build's record, its answer file) for this module"""
    import workspace
    import content_script as cs
    logdir = workspace.claude_path(workspace.work_folder(course, create=False), "_build")
    m = cs.mid(module) if str(module).isdigit() else str(module)
    return os.path.join(logdir, "%s_running.json" % m), os.path.join(logdir, "%s_answer.txt" % m), m


def course_key(course):
    """the course's own folder as one comparable string - what a build's running file says it belongs to"""
    import workspace
    return os.path.normcase(os.path.realpath(workspace.work_folder(course, create=False)))


def fact_store(course, module):
    """the fact-checker's verdicts for the module - a build reads them (L4), so a verdict recorded since is a change"""
    import workspace
    import content_script as cs
    return workspace.claude_path(course, "fact_check", "%s.json" % cs.mid(module))


def last_change(course, module):
    """when the module's script, build sheet, figure specs or fact-check verdicts were last written (0 when none is there)"""
    import workspace
    import content_script as cs
    import compile_module as cm
    course = workspace.work_folder(course, create=False)
    t = 0
    figdir = workspace_figdir(course, module) or ""
    figs = [os.path.join(r, f) for r, _, fs in os.walk(figdir) if os.sep + cm.FIT_DIR not in r + os.sep for f in fs] \
        if os.path.isdir(figdir) else []
    for f in [cs.paths(course, module)["script"], cm.build_path(course, module), fact_store(course, module)] + figs:
        try:
            t = max(t, os.stat(f).st_mtime)
        except OSError:
            pass
    return t


def current_record(rec, rec_path, course, module, check_age):
    """2.150.3 - the running file as far as it is a build of THIS course that still counts: (record or {}, the one-line note
    when it was dropped). Dropped and its file removed: a record that names another course folder (a course copied from
    another folder carries the source's _build\\MNN_running.json), and one whose process is gone with no exit written.
    With check_age (--wait) also a build the script or build sheet was changed after: waiting would print the answer to
    the old inputs as the fresh one (the IT test rebuild, twice). A running build is old when the change came after it
    started; an ended one when it came after it ended - what the build itself wrote while it ran is its own."""
    import browser_slots
    if not rec:
        return {}, None
    why = None
    if rec.get("course") and rec["course"] != course_key(course):
        why = "it belongs to another course folder (%s)" % rec["course"]
    elif rec.get("exit") is None and not browser_slots.alive(int(rec.get("pid") or 0)):
        why = "its process is gone and it never wrote an answer"
    elif check_age and rec.get("exit") is not None and last_change(course, module) > (rec.get("ended") or rec.get("started") or 0):
        why = "the script or build sheet changed after it ended"
    if not why:
        return rec, None
    try:
        os.remove(rec_path)
    except OSError:
        pass
    return {}, "Ignored the old build record %s - %s - and removed it." % (os.path.basename(rec_path), why)


def state_key(course, module, args):
    """2.72.3 - everything a build reads and writes, as it is now: the script and build sheet, the module's figures and
    folder (photos, kit_parts.js, what the last build wrote), its walk review, the factory's own files, the arguments
    and the CF_ settings - by name, size and time, so taking it costs a fraction of a second. Taken when a build ends; the
    same key at the next call means nothing changed since that answer (the 2.66 run's builders built again to re-read a
    report they already had)"""
    import workspace
    import content_script as cs
    import compile_module as cm
    h = hashlib.sha256()
    h.update(json.dumps([sorted(a for a in args if a not in ("--wait", "--inner")),
                         sorted((k, v) for k, v in os.environ.items() if k.startswith("CF_")
                                and k not in ("CF_BUILD_RUNNING", "CF_TIMING", "CF_BUILD_ANSWER_WITHIN", "CF_BUILD_TEST_SLEEP"))]).encode())
    course = workspace.work_folder(course, create=False)
    mdir, _ = cm.module_folder(course, module)
    p = cs.paths(course, module)
    files = [p["script"], cm.build_path(course, module), fact_store(course, module)] + [os.path.join(course, x) for x in sorted(os.listdir(course))
                                                              if os.path.isfile(os.path.join(course, x))]
    trees = [workspace_figdir(course, module), mdir or "", os.path.dirname(SKILLS)]
    try:                                                 # the answer says where the walk review stands: a review signed,
        files.append(walk_review_py().review_file(course, module))      # accepted or reopened since is a change
    except Exception:                                    # noqa: BLE001 - a module walk_review cannot name has no review
        pass
    for f in files:
        try:
            st = os.stat(f)
            h.update(("%s %d %d\n" % (f, st.st_size, st.st_mtime_ns)).encode("utf-8", "replace"))
        except OSError:
            h.update(("%s -\n" % f).encode("utf-8", "replace"))
    for top in trees:
        for root, dirs, names in os.walk(top) if top and os.path.isdir(top) else []:
            dirs[:] = sorted(d for d in dirs if d not in ("__pycache__", ".git", "node_modules"))
            for n in sorted(names):
                if n.endswith(".pyc"):
                    continue
                try:
                    st = os.stat(os.path.join(root, n))
                except OSError:
                    continue
                h.update(("%s %d %d\n" % (os.path.join(root, n), st.st_size, st.st_mtime_ns)).encode("utf-8", "replace"))
    return h.hexdigest()[:20]


def wait_answer(rec_path, ans_path, m, within):
    """wait for the build in rec_path up to `within` s: (exit code, its answer) when it ended, else None"""
    import browser_slots
    t0 = time.time()
    while True:
        try:
            rec = json.load(io.open(rec_path, encoding="utf-8"))
        except (OSError, ValueError):                    # being written this instant
            rec = None
        done = rec.get("exit") if rec else None
        if rec is not None and (done is not None or not browser_slots.alive(int(rec.get("pid") or 0))):
            try:
                text = io.open(ans_path, encoding="utf-8", errors="replace").read()
            except OSError:
                text = ""
            if done is None:
                return 1, text + "\nFAIL %s - the build ended without its last line (stopped from outside?) - run it again\n" % m
            return int(done), text
        if time.time() - t0 >= within:
            return None
        time.sleep(1)


def entry(argv=None):
    """2.63.3 - the build runs as its own process; this one answers within ANSWER_WITHIN s, with the build's own answer,
    or with STILL BUILDING (exit 3) while the build goes on - the shell call never ends blind. --wait: wait (again) for it.
    The IGF 2.63.2 run: M01's first build took 1,076 s and the builder's 600 s shell call ended without an answer"""
    argv = list(sys.argv[1:] if argv is None else argv)
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if "--inner" in argv or "-h" in argv or "--help" in argv:
        return main(argv)
    slides = any(a == "--slides" or a.startswith("--slides=") for a in argv)     # 2.72.7: seconds, in this process
    ap = argparse.ArgumentParser(add_help=False)
    ap.add_argument("course")
    ap.add_argument("--module", required=True)
    known, _ = ap.parse_known_args(argv)
    try:
        within = float(os.environ.get("CF_BUILD_ANSWER_WITHIN") or ANSWER_WITHIN)
    except ValueError:
        within = ANSWER_WITHIN
    try:
        rec_path, ans_path, m = running_files(known.course, known.module)
    except Exception:                                    # noqa: BLE001 - main says what is wrong with the course
        return main(argv)
    import browser_slots
    try:
        rec = json.load(io.open(rec_path, encoding="utf-8"))
    except (OSError, ValueError):
        rec = {}
    wait = "--wait" in argv
    try:
        rec, note = current_record(rec, rec_path, known.course, known.module, wait and not slides)
    except Exception:                            # noqa: BLE001 - not sure it is old: it stands, as before
        note = None
    if note:
        print(note)
    running = rec.get("exit") is None and browser_slots.alive(int(rec.get("pid") or 0))
    if slides:                                   # never beside a running build of the module: it reads the same folder
        if running:
            print("A build of %s is running - check the slides after it answers (the same build command with --wait)" % m)
            return 3
        return main(argv)
    args = [a for a in argv if a != "--wait"] + ["--inner"]
    try:
        old_run = wait and running and last_change(known.course, known.module) > (rec.get("started") or 0)
    except Exception:                            # noqa: BLE001
        old_run = False
    if old_run:                                  # a build of the old inputs is still going: let it end, never read its answer
        print("The running build of %s started before the script or build sheet changed - waiting for it to end, then building "
              "again." % m)
        if wait_answer(rec_path, ans_path, m, within) is None:
            print("STILL BUILDING %s - the old build has not ended yet. Run the same command with --wait." % m)
            return 3
        rec, running = {}, False
    if wait and not rec:                         # nothing current to wait for: build (never an answer from before)
        wait = False
    if not wait and not running and rec.get("exit") in (0, 1) and rec.get("key") and rec.get("args") == args \
            and not {"--full", "--force"} & set(argv) and os.path.isfile(ans_path):
        try:                                             # 2.72.3: nothing changed since the last answer - that answer
            same = state_key(known.course, known.module, args) == rec["key"]
        except Exception:                                # noqa: BLE001 - not sure: build
            same = False
        if same:
            print("(nothing changed since this build's last answer, %.0f min ago - the same report, nothing built; change a "
                  "file, or --full to build again)" % ((time.time() - rec.get("ended", time.time())) / 60))
            sys.stdout.write(io.open(ans_path, encoding="utf-8", errors="replace").read())
            return int(rec["exit"])
    if wait or running:
        if not rec:
            print("No build of %s to wait for - run build_module.py without --wait" % m)
            return 1
        if running and not wait:
            print("A build of %s is already running (started %.0f s ago) - waiting for it instead of starting another."
                  % (m, time.time() - rec.get("started", time.time())))
    else:
        os.makedirs(os.path.dirname(rec_path), exist_ok=True)
        fh = io.open(ans_path, "w", encoding="utf-8")
        flags = 0
        if os.name == "nt":                          # its own process group, no window; the shell call may end before it
            flags = subprocess.CREATE_NEW_PROCESS_GROUP | 0x08000000      # CREATE_NO_WINDOW
        env = dict(os.environ, PYTHONIOENCODING="utf-8", CF_BUILD_RUNNING=rec_path)
        io.open(rec_path, "w", encoding="utf-8").write(json.dumps({"pid": os.getpid(), "started": time.time(), "args": args,
                                                                    "course": course_key(known.course)}))
        p = subprocess.Popen([PY, os.path.abspath(__file__)] + args, stdout=fh, stderr=subprocess.STDOUT, env=env,
                             creationflags=flags, **({} if os.name == "nt" else {"start_new_session": True}))
        fh.close()
        try:                                         # its PID, keeping an "exit" a very short build may have written already
            rec = json.load(io.open(rec_path, encoding="utf-8"))
        except (OSError, ValueError):
            rec = {"started": time.time(), "args": args}
        rec["pid"] = p.pid
        io.open(rec_path, "w", encoding="utf-8").write(json.dumps(rec))
    got = wait_answer(rec_path, ans_path, m, within)
    if got is None:
        print("STILL BUILDING %s - it goes on by itself (a first build, or a busy computer). Run the same command with --wait: "
              "it waits up to %.0f s more and prints this build's answer. Do not edit the build sheet or the figures meanwhile."
              % (m, within))
        return 3
    code, text = got
    sys.stdout.write(text)
    return code


if __name__ == "__main__":
    if os.environ.get("CF_BUILD_RUNNING") and "--inner" in sys.argv:
        _rec = os.environ["CF_BUILD_RUNNING"]
        try:
            time.sleep(float(os.environ.get("CF_BUILD_TEST_SLEEP") or 0))       # test_build_module.py: a build that takes long
            _code = main()
        except SystemExit as _e:
            _code = _e.code if isinstance(_e.code, int) else 1
        except BaseException:                            # noqa: BLE001 - said in the answer file, then the record
            import traceback
            traceback.print_exc()
            _code = 2
        sys.stdout.flush()
        try:
            _r = json.load(io.open(_rec, encoding="utf-8"))
        except (OSError, ValueError):
            _r = {}
        _r["exit"], _r["ended"] = _code, time.time()
        try:                                             # 2.72.3: the state this answer belongs to (entry() reuses it)
            _a = argparse.ArgumentParser(add_help=False)
            _a.add_argument("course")
            _a.add_argument("--module", required=True)
            _k, _ = _a.parse_known_args(sys.argv[1:])
            _r["key"] = state_key(_k.course, _k.module, sys.argv[1:])
        except Exception:                                # noqa: BLE001 - no key: the next call builds
            pass
        io.open(_rec, "w", encoding="utf-8").write(json.dumps(_r))
        sys.exit(_code)
    sys.exit(entry())
