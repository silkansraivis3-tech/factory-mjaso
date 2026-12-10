#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""precheck.py - what would make a build fail or look poor, found in seconds BEFORE anything is built (2.65.0).

    precheck.py <course> --module 1            exit 0 nothing stops the build · 1 something must be fixed first · 2 bad input

WHY (owner, 2026-10-26: "how can we cut time and usage, but quality the same or better"): a failed build costs a whole
round - the figures, the compile, every check, a review - and what failed it was often already visible in the files.
The gas course's Module 1 came out with one layout on 29 of 33 slides because its build sheet forced it, and with
photographs of 350-770 px stretched across half a projector. This reads the approved script, the build sheet and the
picture files - no browser, no build - and says what to fix first.

MUST (the build stops before its figures; build_module.py runs this first):
  * a template or variant the factory does not have (L61), named in the build sheet
  * a picture the build sheet names that is not there (figure, figure_b, inset, aside, a photograph inside a drawing)
  * a photograph under 800 px on its long side - enlarging cannot make it sharp: find a larger original (1600 px or
    more), or record in its _photo_meta.json entry why this one stays: "low_resolution_ok": "<reason>"
  * a photograph (a slide's or a task question's) an EARLIER module of the course already places - the same web address
    or the same bytes (L58: each photograph once in the course), unless a build sheet gives "reuse_why"
  * a shipped picture with no current, passing subject verdict from the independent check (scripts/picture_check.py: a
    separate agent, never the picker, records what it sees, whether that is what the slide names, and aboard / ashore /
    neutral), unless a named person's `accept` gives a reason; placeholders and photo_to_take stand-ins are a note
  * a drawing in the older figure kit (sNN.kit.json) - every new drawing is n2d (course-visuals/n2d/SPEC.md); an older
    course's figure kept as it is says why on its build-sheet entry, or once at the sheet's top: "legacy_kit": "<why>"
    (a note then) - a rebuild too
NOTE (said, never stops it):
  * a photograph this module places that a LATER module places too - the later module changes it
  * a teaching slide with more than 60 words and no picture - fine when its words read on their own (L61)
  * a photograph of 800-1599 px - the compile enlarges it (L62), a larger original would be sharper
  * the same template forced on three slides in a row or more - the compiler chooses and varies the look (L62); a
    forced template only takes that away
The still picture inside a 3D scene (its poster) is not judged: the live scene is what the room sees. A still the module
renders from its own 3D model is a note (render it again larger), never a stop. A picture from the old course has no
larger original anywhere: the stop says so - find a larger photograph of the same thing, or write why it stays.
A REBUILD of a module already built (fix.py rebuild, check(..., rebuild=True)) is never stopped by the small pictures
it already had: they are notes - a factory update must not wait on replacing them (gas course: 100+ old-course
pictures under 800 px across 22 modules).
"""
from __future__ import annotations

import argparse
import io
import json
import os
import re
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
SKILLS = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(SKILLS, "course-factory", "scripts"))
sys.path.insert(0, os.path.join(SKILLS, "course-visuals", "scripts"))
from image_size import PHOTO_FLOOR, PHOTO_MIN_LONG, found_size, pixel_size  # noqa: E402

PHOTO_EXT = (".jpg", ".jpeg", ".png", ".webp", ".gif")
FORCED_RUN = 3


def parked(mdir, rel):
    """a picture the build sheet names that waits in assets/img/_unused/ - the compile brings it back with its record
    (compile_module.restore), so it is there (2.66.0: the timed gas M02 build's run 5 was stopped for one)"""
    rel = rel.replace("\\", "/")
    if not rel.startswith("assets/img/"):
        return None
    p = os.path.join(mdir, "assets", "img", "_unused", rel[len("assets/img/"):])
    return p if os.path.isfile(p) else None


def photo_size(course, mdir, m, rel):
    """the size the photograph was found at - its kept original's while the module's file is still the compile's
    enlargement of it (L62), the file's own once a new picture has been put in its place"""
    keep = os.path.join(course, "working_claude", "photo_originals", m, os.path.basename(rel))
    here = os.path.join(mdir, rel)
    return found_size(here if os.path.isfile(here) else (parked(mdir, rel) or here), keep if os.path.isfile(keep) else None)


def origin_of(meta):
    """'render' (a still of the module's own 3D model), 'old' (the old course's material - no larger original), or ''"""
    o = "%s %s %s" % (meta.get("url_or_origin") or "", meta.get("source") or "", " ".join(meta.get("shows") or []))
    if re.search(r"render of|3D model still", o, re.I):
        return "render"
    if re.search(r"old.course|\.pptx\b|course hand-out|knowledge base", o, re.I):
        return "old"
    return ""


def check(course, module, rebuild=False):
    """(must, notes) - each a line the person reads; rebuild: a module already built - its small pictures are notes"""
    import content_script as cs
    import compile_module as cm
    import deck_render
    m = cs.mid(module)
    p = cs.paths(course, module)["script"]
    if not os.path.isfile(p):
        return None, ["there is no content script for module %s: %s" % (module, p)]
    script = cs.load(p)
    bp = cm.build_path(course, module)
    build = json.load(io.open(bp, encoding="utf-8")) if os.path.isfile(bp) else {}
    mdir, _ = cm.module_folder(course, module)
    mdir = mdir or os.path.join(course, "modules", "module%02d" % int(module))
    figdir = os.path.join(course, "working_claude", "figures", m)
    sheets = build.get("screens") or {}
    must, notes = [], []
    photos = {}                     # rel -> [slide ids]
    take_ids = set()                # slides whose picture is a photo_to_take stand-in
    run_plain, forced, runs = [], None, []   # L61's run of slides with no picture; L62's runs of one forced template
    for s in script.get("screens", []):
        if s.get("kind") not in cs.INSTRUCTOR:
            continue
        sid, b = s["id"], sheets.get(s["id"]) or {}
        if "photo_to_take" in (s.get("visual_kind"), b.get("visual_kind")):
            take_ids.add(sid)
        where = "%s (%s)" % (cs.place(script, sid), sid)
        lines = cs.lines_of(s.get("text"))
        words = cs.wc(" ".join(lines))
        # the writer's layout (the approved library, deck_render.py); the old "template" is no longer read
        want = b.get("layout") or ""
        if want and want not in deck_render.LAYOUTS:
            must.append("%s: the build sheet asks for the layout \"%s\" - %s; the approved layouts are %s"
                        % (where, want, "a proposal still waiting for the owners' approval" if want in deck_render.CANDIDATES
                           else "not an approved layout", ", ".join(deck_render.LAYOUTS)))
        if b.get("template"):
            notes.append("%s: \"template\" in the build sheet is no longer read - write the slide's layout (\"layout\", "
                         "one of the approved library) in the script" % where)
        if s.get("kind") == "slide":
            if want and forced and forced[0] == want:
                forced[1].append(sid)
            else:
                if forced and len(forced[1]) >= FORCED_RUN:
                    runs.append(forced)
                forced = (want, [sid]) if want else None
        # every picture the slide names is there
        has_pic = False
        for key in ("figure", "figure_b", "aside", "custom_figure"):          # 2.116.0: a custom figure's file is there too
            rel = (b.get(key) or "").replace("\\", "/")
            if not rel:
                continue
            body, err = cm.read_figure(mdir, rel, figdir)
            if err and parked(mdir, rel):
                body, err = "", None
                notes.append("%s: its %s %s waits in assets/img/_unused/ - the build brings it back, with its record" % (where, key, rel))
            if err:
                must.append("%s: its %s %s %s" % (where, key, rel, err))
                continue
            has_pic = has_pic or key in ("figure", "custom_figure")
            if rel.lower().endswith(PHOTO_EXT):
                photos.setdefault(rel, []).append(sid)
            poster = bool(re.search(r"\bdata-(?:3d|model3d|model)\b", body or ""))   # a 3D scene's still: not judged
            for inner in ([] if poster else cm.IMG_SRC.findall(body or "")):
                if inner.lower().endswith(PHOTO_EXT):
                    photos.setdefault(inner, []).append(sid)
                    if not os.path.isfile(os.path.join(mdir, inner)):
                        must.append("%s: its drawing %s shows %s, which is not in the module folder" % (where, rel, inner))
        # 2.67.0 - photo tiles, and the compare layout's "items": each is there, and is a picture of the slide (the keys
        # the compile reads: "photo" or "figure")
        for t in b.get("tiles") or b.get("items") or []:
            rel = str((t.get("photo") or t.get("figure")) if isinstance(t, dict) else t or "").replace("\\", "/")
            if not rel:
                continue
            if not os.path.isfile(os.path.join(mdir, rel)) and not parked(mdir, rel):
                must.append("%s: its tile %s is not in the module folder" % (where, rel))
            else:
                photos.setdefault(rel, []).append(sid)
                has_pic = True
        ins = b.get("inset") or {}
        if ins.get("photo"):
            rel = ins["photo"].replace("\\", "/")
            if not os.path.isfile(os.path.join(mdir, rel)) and not parked(mdir, rel):
                must.append("%s: its inset photograph %s is not in the module folder" % (where, rel))
            else:
                photos.setdefault(rel, []).append(sid)
        # 2.116.0 (operator, 2026-11-09): no picture quota - a slide may have no picture when its words read on their own.
        # Dense words with no picture are a note only; the "three in a row" rule is gone.
        if s.get("kind") == "slide" and not s.get("recap"):
            if not has_pic and words > deck_render.BUDGET["steps"]:
                notes.append("%s: %d words and no picture beside them - fine when the words read on their own; a picture only "
                             "when it teaches something (note, L61 is no requirement any more)" % (where, words))
    if forced and len(forced[1]) >= FORCED_RUN:
        runs.append(forced)
    for tid, ids in runs:
        notes.append("the build sheet forces the layout %s on %d slides in a row (%s ... %s) - the compiler picks each slide's "
                     "layout from its picture; take \"layout\" out unless a slide really needs it"
                     % (tid, len(ids), ids[0], ids[-1]))
    soft, kept, renders, ai = [], [], [], []
    # the photographs: found large enough, or kept with a reason
    for rel, ids in sorted(photos.items()):
        size = photo_size(course, mdir, m, rel)
        if not size:
            continue
        long = max(size)
        meta = cm.photo_meta(mdir, rel)
        on = ", ".join(sorted(set(ids)))
        origin = origin_of(meta)
        # 2.68.0 - made sharp by the local enlarger (upscale_photos.py): judged at the size it was FOUND, said, never a stop
        keep = os.path.join(course, "working_claude", "photo_originals", m, os.path.basename(rel))
        if str(meta.get("enlarged") or "").startswith("Real-ESRGAN") and os.path.isfile(keep):
            was = pixel_size(keep)
            if was and max(was) < PHOTO_MIN_LONG:
                ai.append("%s from %dx%d" % (os.path.basename(rel), was[0], was[1]))
            continue
        if long < PHOTO_MIN_LONG and origin == "render":
            renders.append("%s %dx%d" % (os.path.basename(rel), size[0], size[1]))
        elif long < PHOTO_FLOOR and not (meta.get("low_resolution_ok") or "").strip() and (rebuild or origin == "old"):
            # 2.73.2 (owner, 2026-10-28: "if there is any pictures in old course it rescales upgrades quality for them and
            # reuses them") - the course's own picture is reused, enlarged on this computer by the build (upscale_photos.py)
            kept.append("%s %dx%d" % (os.path.basename(rel), size[0], size[1]))
        elif long < PHOTO_FLOOR and not (meta.get("low_resolution_ok") or "").strip():
            find = ("it comes from the old course (%s), which has no larger original: find a larger photograph of the same "
                    "thing (course-visuals, visual-sourcer)" % (meta.get("source") or "its own material")[:60]
                    if origin == "old" else "find a larger original")
            must.append("%s (on %s) is only %d x %d px - no enlargement makes it sharp: %s (%d px or more on its long side), "
                        "or write why this one stays in its _photo_meta.json entry: \"low_resolution_ok\": \"<reason>\""
                        % (rel, on, size[0], size[1], find, PHOTO_MIN_LONG))
        elif long < PHOTO_MIN_LONG:
            soft.append("%s %dx%d" % (os.path.basename(rel), size[0], size[1]))
    if kept:
        notes.append("%d picture(s) under %d px - the course's own (old course, knowledge base) or ones the module already "
                     "had - reused and enlarged (Real-ESRGAN when it is installed here: upscale_photos.py --check); a "
                     "photorealistic generated one would be sharper: %s" % (len(kept), PHOTO_FLOOR, ", ".join(kept)))
    if ai:
        notes.append("%d photograph(s) made sharp by the local enlarger (Real-ESRGAN) - it rebuilds detail, so a real larger "
                     "photograph would still be truer: %s" % (len(ai), ", ".join(ai)))
    else:
        tiny = [x for x in soft + kept + [m_.split(" (on ")[0] for m_ in must if "no enlargement makes it sharp" in m_]]
        if tiny:
            notes.append("course-visuals/scripts/upscale_photos.py <course> --modules N makes the photographs under 1000 px sharp "
                         "on this computer (Real-ESRGAN, nothing sent anywhere; never one with words or numbers in it)")
    if renders:
        notes.append("%d still(s) rendered from the module's own 3D model under %d px - render again at %d px or more: %s"
                     % (len(renders), PHOTO_MIN_LONG, PHOTO_MIN_LONG, ", ".join(renders)))
    if soft:
        notes.append("%d photograph(s) found under %d px (the size it was found at - the compile's enlargement is not judged; L62) "
                     "- a larger original would be sharper: %s"
                     % (len(soft), PHOTO_MIN_LONG, ", ".join(soft)))
    subj_must, subj_notes = subject_checks(course, mdir, m, photos, take_ids, build)
    twin_must, twin_notes = course_twins(course, module)
    kit_must, kit_notes = old_kit(script, build, figdir)
    return must + subj_must + twin_must + kit_must, notes + subj_notes + twin_notes + kit_notes


def subject_checks(course, mdir, m, photos, take_ids, build):
    """(must, notes) - every picture the module ships has a current, passing verdict of the independent subject check
    (picture_check.py), or a named person's accept. A Phase A placeholder and a "photo_to_take" stand-in are not looked at:
    a note says they are still to be replaced. The picker's own "shows" is not a verdict"""
    import picture_check as pc
    import compile_module as cm
    must, notes, standins = [], [], []
    direct = {}
    for sid, rel, _ in sheet_photos(build):
        direct.setdefault(rel, set()).add(sid)
    for rel, ids in sorted(photos.items()):
        if pc.stand_in(rel) or all(i in take_ids for i in ids):
            standins.append("%s (on %s)" % (rel, ", ".join(sorted(set(ids)))))
            continue
        path = os.path.join(mdir, rel)
        if not os.path.isfile(path):
            path = parked(mdir, rel) or path
        if not os.path.isfile(path):
            continue
        meta = cm.photo_meta(mdir, rel)
        picker = str(meta.get("picked_by") or meta.get("found_by") or "")
        st, rec = pc.state(course, m, rel, path, direct.get(rel, ()), picker)
        on = ", ".join(sorted(set(ids)))
        if st in ("pass", "accepted"):
            continue
        say = {"none": "has no subject verdict", "stale": "has a subject verdict that is out of date (the file or the slides it is on "
               "changed)", "fail": "does not pass the subject check: %s" % pc.failing(rec)}[st]
        must.append("%s (on %s) %s - a separate agent looks at every picture before the build: picture_check.py queue / record "
                    "(a named person may `accept` it with a reason)" % (rel, on, say))
    if standins:
        notes.append("%d picture(s) are Phase A placeholders or photo_to_take stand-ins, not looked at - replace them before the "
                     "module passes: %s" % (len(standins), ", ".join(standins)))
    return must, notes


# ------------------------------------------------------------------ every new drawing is n2d, never the older figure kit
N2D_FORMS = ("path", "zones", "steps", "options", "amounts", "layers", "timeline", "cycle", "tree", "matrix", "gantt", "chart",
             "screen", "map")
PLANT_PART = re.compile(r"pipe|pump|valve|tank|engine|cooler|exchanger|filter|gauge|compressor|boiler|fan|vessel", re.I)


def n2d_way(s, spec):
    """the n2d form a drawing in the older kit becomes: a curve is a chart, plant a path, cycle or scene, else what
    figure_plan.py picks from the slide's words"""
    types = " ".join(str(p.get("type") or "") for p in (spec or {}).get("parts") or [] if isinstance(p, dict))
    if re.search(r"chart|curve|graph|plot", types, re.I):
        return "chart - 2 to 4 measured lines (amounts for 1 to 3)"
    if s and s.get("kind") == "slide":
        sys.path.insert(0, os.path.join(SKILLS, "course-visuals", "n2d", "scripts"))
        import figure_plan
        form = figure_plan.choose(s)["form"]
        if form in N2D_FORMS or form.startswith("scene:"):
            return form.replace("scene:", "scene ")
    if s and s.get("kind") != "slide":
        return "map for 'tap where it sits'; else a real photograph with \"areas\" instead"
    if PLANT_PART.search(types):
        return "path for a line of plant parts, cycle for a loop, or the pump_line / fuel_gas scene"
    return "the one figure_plan.py picks from the slide's words"


def old_kit(script, build, figdir):
    """(must, notes): every drawing the build sheet names in the older figure kit (*.kit.json). New drawings are n2d; an
    older course keeps its figure only with "legacy_kit": "<why>" on the entry or at the sheet's top (a module built
    before is no exception: its kit figures were drawn before n2d drew plant, so the reason is written once)"""
    import compile_module as cm
    import content_script as cs
    screens = {s.get("id"): s for s in script.get("screens", [])}
    sheet_why = str(build.get("legacy_kit") or "").strip()
    must, kept = [], []
    for sid, b in sorted((build.get("screens") or {}).items()):
        if not isinstance(b, dict):
            continue
        rels = [b.get(k) for k in ("figure", "figure_b", "aside")]
        rels += [t.get("figure") for t in b.get("tiles") or b.get("items") or [] if isinstance(t, dict)]
        for rel in dict.fromkeys(str(r or "").replace("\\", "/") for r in rels):
            if not rel.lower().endswith(cm.KIT_SPEC):
                continue
            if str(b.get("legacy_kit") or "").strip() or sheet_why:
                kept.append("%s %s" % (sid, rel))
                continue
            try:
                spec = json.load(io.open(os.path.join(figdir, rel), encoding="utf-8"))
            except (OSError, ValueError):
                spec = None
            s = screens.get(sid)
            must.append("%s (%s): old 2D kit: draw it with n2d (form %s) - %s.n2d.json, course-visuals\\n2d\\SPEC.md. An "
                        "older course's figure kept as it is says why on its build-sheet entry: \"legacy_kit\": \"<why>\""
                        % (cs.place(script, sid), rel, n2d_way(s, spec), rel[:-len(cm.KIT_SPEC)]))
    notes = (["%d drawing(s) in the older figure kit kept as they are (legacy_kit): %s"
              % (len(kept), ", ".join(kept[:8]) + (" ..." if len(kept) > 8 else ""))] if kept else [])
    return must, notes


# ------------------------------------------------------------------ L58: each photograph once in the whole course
PLACEHOLDER = re.compile(r"(?:^|/)_placeholder_[^/]+\.png$")


def sheet_photos(build):
    """(screen id, picture, reuse_why given) of every photograph a build sheet places - a slide's or a question's picture,
    its inset, its tiles"""
    for sid, b in sorted((build.get("screens") or {}).items()):
        if not isinstance(b, dict):
            continue
        ins = b.get("inset") if isinstance(b.get("inset"), dict) else {}
        rels = [b.get(k) for k in ("figure", "figure_b", "aside")] + [ins.get("photo")]
        rels += [(t.get("photo") or t.get("figure")) if isinstance(t, dict) else t for t in b.get("tiles") or b.get("items") or []]
        why = bool(str(b.get("reuse_why") or "").strip())
        for rel in dict.fromkeys(str(r or "").replace("\\", "/") for r in rels):
            if rel.lower().endswith(PHOTO_EXT) and not PLACEHOLDER.search(rel):
                yield sid, rel, why


def photo_keys(mdir, rel):
    """what makes two files of two modules one photograph: the web address it came from (however it is written), or the
    same bytes - either is enough. Empty: the file is not there (the checks above say so)"""
    import hashlib
    import compile_module as cm
    from photo_search import url_key
    here = os.path.join(mdir, rel)
    path = here if os.path.isfile(here) else parked(mdir, rel)
    if not path:
        return set()
    meta = cm.photo_meta(mdir, os.path.relpath(path, mdir).replace("\\", "/"))
    u = str(meta.get("url_or_origin") or "").strip()
    keys = {"u:" + url_key(u)} if re.match(r"https?://", u, re.I) else set()
    try:
        keys.add("h:" + hashlib.sha256(io.open(path, "rb").read()).hexdigest())
    except OSError:
        pass
    return keys


def course_twins(course, module):
    """(must, notes): a photograph this module places that another module of the course places too - each named by its
    module and slide or question. The later module (the final assessment last) changes it: a must there, a note in the
    earlier one. Either place giving "reuse_why" in its build sheet lets it stand. SCMA 2026-12-09: M04 s01 = M05 q04, and
    M01 s07 = FINAL f01 - the compiler's L58 compares the decks only, never a task's picture"""
    import glob
    import content_script as cs
    import compile_module as cm
    me = cs.mid(module)
    uses = []                                   # (module id, screen id, picture, reuse_why given, its keys)
    for p in sorted(glob.glob(os.path.join(cs.paths(course, module)["dir"], "*.build.json"))):
        mid = os.path.basename(p)[:-len(".build.json")]
        if not re.match(r"^(M\d+|FINAL)$", mid):
            continue
        try:
            build = json.load(io.open(p, encoding="utf-8"))
            mdir, _ = cm.module_folder(course, "final" if mid == "FINAL" else int(mid[1:]))
        except (OSError, ValueError):
            continue
        for sid, rel, why in sheet_photos(build) if mdir else []:
            uses.append((mid, sid, rel, why, photo_keys(mdir, rel)))

    def rank(mid):
        return 10 ** 6 if mid == "FINAL" else int(mid[1:])
    must, notes = [], []
    for mine in [r for r in uses if r[0] == me]:
        for other in [r for r in uses if r[0] != me and r[4] & mine[4]]:
            if mine[3] or other[3]:
                continue
            if rank(other[0]) < rank(me):
                must.append("%s %s: its photograph %s is the one %s %s already shows (%s) - a photograph is shown once in "
                            "the course (L58): choose a different one, or say why it repeats in the build sheet's "
                            "\"reuse_why\"" % (me, mine[1], mine[2], other[0], other[1], other[2]))
            else:
                notes.append("%s %s: its photograph %s is shown again by %s %s (%s) - L58: the later module changes it, "
                             "or says why in its \"reuse_why\"" % (me, mine[1], mine[2], other[0], other[1], other[2]))
    return list(dict.fromkeys(must)), list(dict.fromkeys(notes))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("course")
    ap.add_argument("--module", required=True)
    ap.add_argument("--rebuild", action="store_true", help="a module already built: the small pictures it has are notes")
    a = ap.parse_args(argv)
    import workspace
    course = workspace.work_folder(a.course, create=False)
    must, notes = check(course, a.module, rebuild=a.rebuild)
    if must is None:
        print("Stopped - " + notes[0])
        return 2
    if must:
        print("PRE-CHECK - %d thing(s) to fix before building module %s:" % (len(must), a.module))
        print("\n".join("  - " + x for x in must))
    if notes:
        print("PRE-CHECK notes:")
        print("\n".join("  - " + x for x in notes))
    if not must:
        print("PRE-CHECK - nothing stops module %s from building." % a.module)
    return 1 if must else 0


if __name__ == "__main__":
    sys.exit(main())
