#!/usr/bin/env python3
"""figure_fit.py - every kit figure of a module checked at once on its real slide, and the deterministic fixes made by
themselves, each proven by the same check (2.50.0).

  figure_fit.py <course> --module 1 [--no-fix] [--json]

WHY (IGF M01 benchmark, 2026-10-19): a module build spent most of its turns on figures found one compile at a time -
37, then 2, then 1 drawing problems; s02 took 11 spec edits; one layout change (s05 two-col -> wide-left) cost 16 spec
edits and 3 failed compiles, where the hand-built copy needed one class change. This does in one run what those
turns did:

  1  CHECK   every kit figure the build sheet puts on a slide, all at once, each on its real slide at 1280 x 800, every
             step, every drawing audit (studio.py) - plus check_kit.py's spec checks. Findings are grouped per figure
             and part, never one line per step.
  2  FIX     only what has one right answer, never by loosening a limit, and each fix is drawn and audited again:
             EMPTY    the drawing cropped to what it shows at its busiest step, in the column's shape (a window on the
                      same canvas - the parts stay where they are)
             COLUMN   a figure drawn below 0.8:1 in its column (a layout changed and the column got narrower) re-fitted
                      to it: its positions and stretchable lengths (pipes, rooms, bars) squeezed to the column, then
                      repaired part by part - a part past its room's edge moved into free room or drawn narrower (never
                      under 70 %), a part on another moved beside it, a heading too wide broken onto two lines (the
                      same words). Nothing is wrapped downwards: a column is height-bound as often as width-bound
                      (IGF M01 s05: wrapping made the drawing taller and every word smaller). Tried at four widths at
                      once; one that audits clean at every step is kept.
             INSIDE   (2.52.0) a part past what it sits in - a room or a tank past a side-view ship's hull, a part past
                      its room - moved in (a room takes its parts along), else drawn smaller (never under 70 %); worked
                      out from the spec, so it serves the slide and every TASK PAGE drawing the same spec. The task
                      pages' figures are measured as their pages draw them (the step, the words taken off, the label
                      bands, the page's width) and get the same fix, as figures\\MNN\\_fit\\<question>.<spec>
             A fix is written to figures\\MNN\\_fit\\<slide>.<spec> with the spec's hash and the slide's layout: the
             compiler draws it only while both are unchanged. The spec itself is never rewritten. A figure no fix makes
             clean is reported as it is, with what to do - and the closest attempt (2.72.3) is written over the spec
             by the build when it adds no meaning BLOCK (the old spec kept as <slide>.<spec>.before.kit.json), else
             saved beside it (<slide>.<spec>.candidate.kit.json) for the builder.
  3  SAY     one block per figure that still has a problem: the slide, the part, the check, the steps, a concrete fix.

Exit 0 every figure clean (fixed ones included), 1 problems left, 2 could not run.
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import copy
import hashlib
import io
import json
import os
import re
import sys
import threading

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import studio  # noqa: E402
import check_kit  # noqa: E402
import kit_meaning  # noqa: E402
import kit_relate  # noqa: E402

sys.path.insert(0, studio.COMPILE)
sys.path.insert(0, studio.FACTORY_SCRIPTS)

GATE = "1280x800"
SMALL_AT = "1024x768"
CONTAINERS = ("space", "panel", "ga")
# widths that stretch with the drawing (a room, a pipe run, a bar); every other part keeps its size and only moves
STRETCH = {"space": ("w",), "panel": ("w",), "pipe_section": ("w", "branchAt"), "ga": ("w",), "tank": ("w",),
           "integral_tank": ("w",), "bands": ("w",), "log": ("w",), "tree": ("w",), "composition_bar": ("w",),
           "range_bar": ("w",), "spill": ("w",), "wind": ("w",), "tank_wall": ("w",), "boil_off": ("w",),
           "drip_tray": ("w",), "gas_cloud": ("w",), "zone": ("w", "rx"), "water_curtain": ("w",)}
PATHS = ("pipe", "wire", "hose")
# 2.71.0 - the COLUMN search measures a figure at most this many times (CF_FIT_MEASURES). Replayed on every real IGF fit
# on record (7 from the 2.63.2 / 2.63.3 runs, 3 from the 2.71.0 run's seeded figures): each was found within 11
# measurements; the searches that found nothing ran up to 53 (one 112 s). Cut at 16, every one of those fits is kept
MAX_MEASURES = int(os.environ.get("CF_FIT_MEASURES") or 16)
# 2.72.4 - a figure none of whose findings is about its words' size (only INSIDE, say) is re-fitted at most this many times:
# the 2.72.3 IGF run's M01 s03 / s04 (an engine past its room) spent two searches of 16 probes at 10-17 s each, every build,
# and found nothing - a width search answers words grown past their room, not a part placed outside it
INSIDE_MEASURES = 4
SIZE_KINDS = {"small text", "text zone", "label", "cut off", "empty"}
GAP = 14            # between a moved part and what it was moved under, in the drawing's units
PAD = 10            # a room's inside margin


def sha(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


# ------------------------------------------------------------------ what the module draws
def deck_figures(course, module):
    """[(screen id, spec path, build entry)] - every kit figure the build sheet puts on a slide"""
    import content_script as cs
    p = cs.paths(course, module)
    bp = os.path.join(p["dir"], cs.mid(module) + ".build.json")
    if not (os.path.isfile(bp) and os.path.isfile(p["script"])):
        return [], None
    build = cs.load(bp)
    script = cs.load(p["script"])
    slides = {s["id"] for s in script["screens"] if s["kind"] in cs.INSTRUCTOR}
    figdir = os.path.join(os.path.dirname(p["dir"]), "figures", cs.mid(module))
    out = []
    for sid, e in (build.get("screens") or {}).items():
        f = (e.get("figure") or "").replace("\\", "/")
        if sid in slides and f.endswith(".kit.json"):
            out.append((sid, os.path.join(figdir, f), e))
    return out, figdir


def all_specs(course, module):
    """every *.kit.json the build sheet names, slides and task questions (for the spec checks)"""
    import content_script as cs
    p = cs.paths(course, module)
    bp = os.path.join(p["dir"], cs.mid(module) + ".build.json")
    figdir = os.path.join(os.path.dirname(p["dir"]), "figures", cs.mid(module))
    names = set()
    if os.path.isfile(bp):
        for e in (cs.load(bp).get("screens") or {}).values():
            f = (e.get("figure") or "").replace("\\", "/")
            if f.endswith(".kit.json"):
                names.add(f)
    return [os.path.join(figdir, n) for n in sorted(names)]


# ------------------------------------------------------------------ measuring
def ctx_for(spec_path, sid):
    """the studio's slide context for THIS screen (a spec on two slides is judged on each)"""
    ctx = studio.course_context(spec_path)
    if ctx and ctx["screen"] != sid:
        e = (ctx["build"].get("screens") or {}).get(sid)
        if e:
            ctx = dict(ctx, screen=sid, entry=e)
    return ctx


def has_strip(spec_path, sid):
    """does the slide carry an L57 photo row under its drawing? - read from the slide as the compiler builds it"""
    ctx = ctx_for(spec_path, sid)
    if not ctx:
        return False
    real, _, _ = studio.real_slide(ctx)
    return bool(real) and 'class="photo-strip"' in real.get("slide", "")


def measure(spec_path, sid, spec=None, strip=True):
    """(problems at the gate, the gate's result) of a spec drawn on its slide; problems None when it could not run.
    strip=False: drawn without the slide's L57 photo row (a candidate that needs the row's height)"""
    ctx = ctx_for(spec_path, sid)
    if ctx and not strip:
        ctx = dict(ctx, entry=dict(ctx["entry"], _no_strip=True))
    # 2.72.5 - at 1024 x 768 only the words' size is kept (below): that probe runs the small-text check alone
    res, why = studio.run(spec_path, sizes=((1280, 800), (1024, 768)), shots=False, spec=spec, ctx=ctx, small_only=((1024, 768),))
    if not res:
        return None, {"error": why}
    r = res["sizes"].get(GATE) or {}
    if r.get("error"):
        return None, r
    # judged as the build judges: every drawing audit at 1280 x 800 (the drawing check, L54), and words under the floor at
    # 1024 x 768 too (run_audits.py's svgSmall - the kit grows words at most 2x, so a narrow column there fails the build)
    return [x for x in studio.problems(res) if x[0] == GATE or (x[0] == SMALL_AT and x[2] == "small text")], r


# ------------------------------------------------------------------ geometry
def shift_path(d, fx, fy=None):
    """an SVG path with every x coordinate mapped by fx and every y by fy (absolute commands; a relative one keeps its
    offsets)"""
    out, cmd = [], "M"
    fy = fy or (lambda v: v)
    toks = re.findall(r"[A-Za-z]|-?\d*\.?\d+(?:e-?\d+)?", d or "")
    nums = []

    def flush():
        if not nums:
            return
        c = cmd.upper()
        gx, gy = fx, fy
        if cmd.islower():                  # a relative step: scaled, never shifted
            gx, gy = (lambda v: fx(v) - fx(0)), (lambda v: fy(v) - fy(0))
        vals = list(nums)
        if c in "MLTCSQ":
            vals = [gx(v) if k % 2 == 0 else gy(v) for k, v in enumerate(vals)]
        elif c == "H":
            vals = [gx(v) for v in vals]
        elif c == "V":
            vals = [gy(v) for v in vals]
        elif c == "A":
            vals = [gx(v) if k % 7 == 5 else gy(v) if k % 7 == 6 else v for k, v in enumerate(vals)]
        out.append(" ".join(fmt(v) for v in vals))
        del nums[:]

    for t in toks:
        if re.match(r"[A-Za-z]", t):
            flush()
            cmd = t
            out.append(t)
        else:
            nums.append(float(t))
    flush()
    return re.sub(r"([A-Za-z]) ", r"\1", " ".join(out))


def fmt(v):
    return ("%.1f" % v).rstrip("0").rstrip(".")


GEOM = ("x", "y", "w", "h", "r", "x1", "y1", "x2", "y2", "at", "size", "d", "points", "from", "to")   # a pipe is its "d"


def parts_together(spec_path, block):
    """(2.56.0) the spec's own parts a figure's findings name ("[part TK1]", audit_drawing.js), each as the spec has it -
    so every number a fix may touch is on one screen, and a fix for one finding is made knowing what it moves for the
    others (one fix, two new problems: IGF M02 s02, 2026-10-20). Then the studio command that tries a fix in seconds"""
    ids = list(dict.fromkeys(re.findall(r"\[part ([^\]\s]+)\]", block)))
    out = []
    try:
        spec = json.load(io.open(spec_path, encoding="utf-8"))
        by = {str(p.get("id")): p for p in spec.get("parts", []) if isinstance(p, dict)}
        rows = []
        for i in ids:
            p = by.get(i)
            if p:
                rows.append("%s %s %s" % (i, p.get("type", "?"), " ".join("%s %s" % (k, p[k] if not isinstance(p[k], (int, float))
                                                                                 else fmt(p[k])) for k in GEOM if k in p)))
        if rows:
            out.append("    the parts named, as the spec has them - change them together: " + " · ".join(rows))
    except (OSError, ValueError):
        pass
    out.append("    try a fix in seconds, every step at once: course-visuals\\kit\\scripts\\studio.py %s --quick "
               "(one --step all to look when it is clean, then one build_module.py run)" % os.path.basename(spec_path))
    return out


def squeeze(spec, k, x0=0.0):
    """every x position mapped x0 + (x - x0) * k, stretchable widths times k; sizes of everything else kept"""
    s = copy.deepcopy(spec)
    fx = lambda v: x0 + (v - x0) * k   # noqa: E731
    for p in s.get("parts", []):
        t = p.get("type")
        if t in PATHS:
            if p.get("d"):
                p["d"] = shift_path(p["d"], fx)
            if "x" in p:
                p["x"] = round(fx(p["x"]), 1)
            continue
        if "x" in p:
            p["x"] = round(fx(p["x"]), 1)
        for key in STRETCH.get(t, ()):
            if isinstance(p.get(key), (int, float)):
                p[key] = round(p[key] * k, 1)
        if isinstance(p.get("to"), list) and len(p["to"]) == 2:
            p["to"] = [round(fx(p["to"][0]), 1), p["to"][1]]
        if t == "gas_cloud" and isinstance(p.get("from"), list) and p.get("fromIn") == "figure":
            p["from"] = [round(fx(p["from"][0]), 1), p["from"][1]]
    s["size"] = [round(spec["size"][0] * k), spec["size"][1]]
    return s


def overlap(a, b, m=4):
    return a[0] < b[2] + m and b[0] < a[2] + m and a[1] < b[3] + m and b[1] < a[3] + m


def inside(b, c):
    cx, cy = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
    return c[0] <= cx <= c[2] and c[1] <= cy <= c[3] and (b[2] - b[0]) * (b[3] - b[1]) < (c[2] - c[0]) * (c[3] - c[1])


def rows_of(ids, bx):
    """the parts as rows: a part joins a row when it shares at least a third of the smaller height with it"""
    rows = []
    for i in sorted(ids, key=lambda i: (bx[i][1], bx[i][0])):
        b = bx[i]
        for r in rows:
            top, bot = min(bx[j][1] for j in r), max(bx[j][3] for j in r)
            share = min(b[3], bot) - max(b[1], top)
            if share > 0.33 * min(b[3] - b[1], bot - top):
                r.append(i)
                break
        else:
            rows.append([i])
    return [sorted(r, key=lambda i: bx[i][0]) for r in rows]


def owners(parts, bx):
    """{part: the smallest room it sits in} - decided ONCE, on the spec as written, and kept through every round of a
    re-fit: a part that drifted out of its room in one round must not become a part of the room's neighbour in the next
    (IGF M01 s05: the engine and the lamp left the ESD-protected space and the audits could no longer see it)"""
    conts = [i for i in bx if parts[i].get("type") in CONTAINERS]
    owner = {}
    for i in bx:
        best = None
        for c in conts:
            if c != i and inside(bx[i], bx[c]) and (best is None or (bx[c][2] - bx[c][0]) < (bx[best][2] - bx[best][0])):
                best = c
        if best is not None:
            owner[i] = best
    return owner


def hosts(parts, bx, owner):
    """{small part: the part it is drawn ON} - a vent on its pipe section, a valve or a badge on a tank: it is not laid out
    by itself but keeps its place on its host. Decided once, on the spec as written, like owners()"""
    area = lambda b: max(1.0, (b[2] - b[0]) * (b[3] - b[1]))   # noqa: E731
    out = {}
    for i in bx:
        if parts[i].get("type") in CONTAINERS + PATHS:
            continue
        on = [j for j in bx if j != i and parts[j].get("type") not in CONTAINERS + PATHS and owner.get(j) == owner.get(i)
              and overlap(bx[i], bx[j], 2) and area(bx[i]) < 0.25 * area(bx[j])]      # on it, or touching it
        if on:
            out[i] = max(on, key=lambda j: area(bx[j]))
    return out


def pack(spec, boxes, width, margin=6, owner=None, host=None):
    """2.50.1 - a figure laid into a narrower width, row by row, room by room (lever 7, IGF M01 s05): in each row the parts
    keep their order; a part of fixed size (a readout, an engine, a lamp, a heading) keeps its width; the stretchable ones
    (STRETCH: a pipe section, a cloud, a tank ...) and the gaps give way, a stretchable part never under SHRINK_MIN; a room
    is as wide as the room it gets and lays out its own parts the same way. A pipe's x follows the parts of its row - its
    points are mapped piecewise between the parts' edges, so a pipe that ran into the engine still runs into it. Nothing
    moves up or down. Returns (spec, True) or (spec, False) when a row cannot fit even at the floor."""
    s = copy.deepcopy(spec)
    parts = s["parts"]
    bx = {int(k): list(v[:4]) for k, v in boxes.items() if int(k) < len(parts)}
    conts = [i for i in bx if parts[i].get("type") in CONTAINERS]
    owner = dict(owner) if owner is not None else owners(parts, bx)
    new = {}                                          # i -> new [x0, x1]
    ok = [True]
    host = {i: h for i, h in (hosts(parts, bx, owner) if host is None else host).items() if i in bx and h in bx}

    def lay(cid, left, right):
        kids = [i for i in bx if owner.get(i) == cid and parts[i].get("type") not in PATHS and i not in host]
        for row in rows_of(kids, bx):
            ws = [bx[i][2] - bx[i][0] for i in row]
            gaps = [max(0.0, bx[row[k + 1]][0] - bx[row[k]][2]) for k in range(len(row) - 1)]
            stretch = [parts[i].get("type") in STRETCH or parts[i].get("type") in CONTAINERS for i in row]
            avail = right - left
            if len(row) == 1 and parts[row[0]].get("type") in CONTAINERS and ws[0] > avail:
                ws[0] = avail          # a room alone in its row takes the width it gets: its own parts are laid out in it
            fixed = sum(w for w, st in zip(ws, stretch) if not st)
            flex = sum(w for w, st in zip(ws, stretch) if st)
            gap_min = [min(g, GAP) for g in gaps]
            room = avail - fixed - sum(gaps)
            if room >= flex:                           # it fits as it is: only shifted to start at the left edge
                k_s, k_g = 1.0, 1.0
            elif avail - fixed - sum(gap_min) >= flex * SHRINK_MIN:
                k_g = 1.0 if room >= flex * SHRINK_MIN else 0.0
                k_s = (avail - fixed - (sum(gaps) if k_g else sum(gap_min))) / flex if flex else 1.0
                k_s = min(1.0, k_s)
            else:
                ok[0] = False
                k_s, k_g = SHRINK_MIN, 0.0
            x = left + (bx[row[0]][0] - left if room >= flex and bx[row[0]][0] >= left else 0)
            x = max(left, min(x, right - (fixed + flex * k_s + sum(gaps if k_g else gap_min))))
            for k, i in enumerate(row):
                w = ws[k] * (k_s if stretch[k] else 1.0)
                new[i] = [x, x + w]
                x += w + (gaps[k] if k_g else gap_min[k]) if k < len(gaps) else w
        for i in kids:
            if parts[i].get("type") in CONTAINERS:
                lay(i, new[i][0] + PAD, new[i][1] - PAD)

    lay(None, margin, width - margin)
    for i, h in host.items():                        # on its host, at the same share of the host's width
        if h in new:
            hw0, hw1 = bx[h][2] - bx[h][0], new[h][1] - new[h][0]
            x0 = new[h][0] + (bx[i][0] - bx[h][0]) * (hw1 / hw0 if hw0 else 1.0)
            new[i] = [x0, x0 + bx[i][2] - bx[i][0]]

    def interp(pts, x):
        if x <= pts[0][0]:
            return pts[0][1] + (x - pts[0][0])
        if x >= pts[-1][0]:
            return pts[-1][1] + (x - pts[-1][0])
        for (a0, b0), (a1, b1) in zip(pts, pts[1:]):
            if a0 <= x <= a1:
                return b0 if a1 == a0 else b0 + (x - a0) * (b1 - b0) / (a1 - a0)
        return x

    def pipe_map(i, cid):
        """a pipe follows what it touches: the parts within 12 units of it, and its room's walls - never a part it only
        passes in another row (the gas pipe that ran into the engine still runs into it, and ends inside its room)"""
        if cid is not None and cid in new:
            pts = [(bx[cid][0] + PAD, new[cid][0] + PAD), (bx[cid][2] - PAD, new[cid][1] - PAD)]
        else:
            pts = [(0.0, float(margin)), (float(spec["size"][0]), float(width - margin))]
        pb = bx.get(i)
        for j in new:
            if pb and j != i and owner.get(j) == cid and overlap(pb, bx[j], 12):
                pts += [(bx[j][0], new[j][0]), (bx[j][2], new[j][1])]
        pts.sort()
        mono = []
        for a, b in pts:                              # increasing both ways, or the pipe would fold back on itself
            if not mono or (a > mono[-1][0] + 0.5 and b > mono[-1][1]):
                mono.append((a, b))
        return lambda x: interp(mono, x)

    for i, (x0, x1) in new.items():
        p = parts[i]
        dx = x0 - bx[i][0]
        p["x"] = round((p.get("x") or 0) + dx, 1)
        neww, oldw = x1 - x0, bx[i][2] - bx[i][0]
        if abs(neww - oldw) > 0.5:
            t = p.get("type")
            if isinstance(p.get("w"), (int, float)):
                p["w"] = round(max(p["w"] - (oldw - neww), 1), 1)
                if t == "pipe_section" and isinstance(p.get("branchAt"), (int, float)):
                    p["branchAt"] = round(p["branchAt"] * p["w"] / float(p["w"] + (oldw - neww)), 1)
        if isinstance(p.get("to"), list):
            p["to"] = [round(p["to"][0] + dx, 1), p["to"][1]]
    for i, p in enumerate(parts):                     # pipes, and what is placed in figure units, follow their row
        cid = owner.get(i)
        if p.get("type") in PATHS and p.get("d"):
            p["d"] = shift_path(p["d"], pipe_map(i, cid))
        if p.get("type") == "gas_cloud" and isinstance(p.get("from"), list) and p.get("fromIn") == "figure" and i in new:
            w0_, w1_ = bx[i][2] - bx[i][0], new[i][1] - new[i][0]   # the same point of the cloud
            p["from"] = [round(new[i][0] + (p["from"][0] - bx[i][0]) * (w1_ / w0_ if w0_ else 1.0), 1), p["from"][1]]
    s["size"] = [int(round(width)), spec["size"][1]]
    return s, ok[0]


def keep_in(spec, boxes, owner=None):
    """every part inside the room it sits in, after a pack: a part past the room's floor grows the room downwards (and the
    frame with it, when the room reaches the frame's edge); a part past a side or the ceiling is moved in. Returns (spec,
    repairs)"""
    s = copy.deepcopy(spec)
    parts = s["parts"]
    bx = {int(k): list(v[:4]) for k, v in boxes.items() if int(k) < len(parts)}
    conts = [i for i in bx if parts[i].get("type") in CONTAINERS]
    n = 0
    for i in bx:
        p = parts[i]
        if p.get("type") in CONTAINERS + PATHS:
            continue
        if owner is not None:
            c = owner.get(i)
            if c is None or c not in bx:
                continue
        else:
            cs_ = [c for c in conts if inside(bx[i], bx[c])]
            if not cs_:
                continue
            c = min(cs_, key=lambda c: (bx[c][2] - bx[c][0]) * (bx[c][3] - bx[c][1]))
        b, r = bx[i], bx[c]
        down = b[3] - (r[3] - PAD / 2.0)
        if down > 0.5 and isinstance(parts[c].get("h"), (int, float)):
            parts[c]["h"] = round(parts[c]["h"] + down, 1)
            r[3] += down
            s["size"][1] = max(s["size"][1], int(round(r[3] + 4)))
            n += 1
        dx = (r[0] + PAD / 2.0 - b[0]) if b[0] < r[0] + PAD / 2.0 else -(b[2] - (r[2] - PAD / 2.0)) if b[2] > r[2] - PAD / 2.0 else 0
        dy = (r[1] + PAD / 2.0 - b[1]) if b[1] < r[1] + PAD / 2.0 else 0
        if abs(dx) > 0.5 or abs(dy) > 0.5:
            p["x"] = round((p.get("x") or 0) + dx, 1)
            p["y"] = round((p.get("y") or 0) + dy, 1)
            if p.get("type") == "gas_cloud" and isinstance(p.get("from"), list) and p.get("fromIn") == "figure":
                p["from"] = [round(p["from"][0] + dx, 1), round(p["from"][1] + dy, 1)]
            n += 1
    return s, n


SHRINK = ("engine", "tank", "readout", "pump", "exchanger", "space", "integral_tank", "gas_cloud", "drip_tray")
SHRINK_MIN = 0.7          # a part is drawn at least this share of the size the spec gave it


# ------------------------------------------------------------------ INSIDE (2.52.0)
# M01 workflow benchmark, 2026-10-20: "inside" - a room or a tank past the ship's hull, a part past its room - failed the
# deck slide and both task questions drawn from the same spec (s04, q01, q03) in builds 1-3, and figure_fit only repaired
# it inside a COLUMN re-fit. It has one right answer: the part drawn inside what it sits in. Worked out from the spec, so
# the same fix serves the slide and every task page that draws the spec.
def hull_x(p, y):
    """(left, right) of a side-view ga hull at height y (the spec's units) - the outline kit.js draws: the deck line at y,
    the stern sloping to (0.03 w, d/2) and (0.1 w, d), the bow a curve from (w, 0) through (0.97 w, 0.62 d) to (0.87 w, d)"""
    gx, gy, w, d = float(p.get("x") or 0), float(p.get("y") or 0), float(p.get("w") or 600), float(p.get("h") or 80)
    t = min(1.0, max(0.0, (y - gy) / d))
    left = gx + (0.06 * w * t if t <= 0.5 else 0.03 * w + (t - 0.5) / 0.5 * 0.07 * w)
    s = (1.24 - (1.5376 - 0.96 * t) ** 0.5) / 0.48            # the curve's own parameter at this height
    right = gx + w * ((1 - s) ** 2 + 2 * (1 - s) * s * 0.97 + s * s * 0.87)
    return left, right


def inside_fix(spec):
    """(spec, repairs): every part drawn inside what it sits in - a room or a tank on a side-view ship inside the hull's
    outline, a part in a room inside the room - by moving it in (a room takes its parts with it), else by drawing it
    smaller (never under SHRINK_MIN of its size, only the parts SHRINK names). Decided on the spec as written."""
    s = copy.deepcopy(spec)
    parts = s.get("parts") or []
    m = PAD / 2.0
    ext = {i: extent(p) for i, p in enumerate(parts)}
    ext = {i: list(b) for i, b in ext.items() if b and b[2] > b[0] and b[3] > b[1]}
    for i, p in enumerate(parts):                         # an engine's cylinder heads stand 10 units above its block (kit.js)
        if p.get("type") == "engine" and i in ext:
            ext[i][1] -= 10
    mid = lambda b: ((b[0] + b[2]) / 2.0, (b[1] + b[3]) / 2.0)   # noqa: E731
    within = lambda b, c: c[0] <= mid(b)[0] <= c[2] and c[1] <= mid(b)[1] <= c[3]   # noqa: E731
    solid = lambda i: parts[i].get("type") not in PATHS + COVERS + ("ga", "panel")   # noqa: E731
    rooms = [i for i in ext if parts[i].get("type") == "space"]
    owner = {i: min((c for c in rooms if c != i and within(ext[i], ext[c]) and
                     (ext[i][2] - ext[i][0]) * (ext[i][3] - ext[i][1]) < (ext[c][2] - ext[c][0]) * (ext[c][3] - ext[c][1])),
                    key=lambda c: (ext[c][2] - ext[c][0]) * (ext[c][3] - ext[c][1]), default=None) for i in ext if solid(i)}
    n = [0]

    def move(i, dx, dy, kids=True):
        p = parts[i]
        p["x"] = round((p.get("x") or 0) + dx, 1)
        p["y"] = round((p.get("y") or 0) + dy, 1)
        ext[i] = [ext[i][0] + dx, ext[i][1] + dy, ext[i][2] + dx, ext[i][3] + dy]
        if kids:
            for j, c in owner.items():
                if c == i:
                    move(j, dx, dy)

    def size(i, key, new):
        p = parts[i]
        old = float(p[key])
        p[key] = round(new, 1)
        ext[i][2 if key == "w" else 3] += new - old

    def fit(i, top, bottom, side):
        """part i into [top, bottom] and, at its depth, between side(y) = (left, right)"""
        p, b = parts[i], ext[i]
        can = p.get("type") in SHRINK and isinstance(p.get("w"), (int, float)) and isinstance(p.get("h"), (int, float))
        if b[3] > bottom + 0.5:                           # past the floor: up if there is room, else shorter
            up = min(b[3] - bottom, max(0.0, b[1] - top))
            if up > 0.5:
                move(i, 0, -up)
                n[0] += 1
            if ext[i][3] > bottom + 0.5 and can and ext[i][3] - bottom <= (1 - SHRINK_MIN) * p["h"]:
                size(i, "h", p["h"] - (ext[i][3] - bottom))
                n[0] += 1
        if ext[i][1] < top - 0.5:                         # over the ceiling: down
            dn = min(top - ext[i][1], max(0.0, bottom - ext[i][3]))
            if dn > 0.5:
                move(i, 0, dn)
                n[0] += 1
        lo, hi = side(ext[i][1]), side(ext[i][3])
        left, right = max(lo[0], hi[0]) + m, min(lo[1], hi[1]) - m
        if ext[i][2] - ext[i][0] > right - left + 0.5 and can and ext[i][2] - ext[i][0] - (right - left) <= (1 - SHRINK_MIN) * p["w"]:
            size(i, "w", p["w"] - (ext[i][2] - ext[i][0] - (right - left)))
            n[0] += 1
        dx = (left - ext[i][0]) if ext[i][0] < left - 0.5 else (right - ext[i][2]) if ext[i][2] > right + 0.5 else 0
        if dx and ext[i][0] + dx >= left - 0.5 and ext[i][2] + dx <= right + 0.5:
            move(i, dx, 0)
            n[0] += 1

    # a room, a tank, an engine on a side-view ship: inside the hull's outline
    for g in [i for i, p in enumerate(parts) if p.get("type") == "ga" and p.get("view") != "plan" and i in ext]:
        gp = parts[g]
        hb = (float(gp.get("x") or 0), float(gp.get("y") or 0), float(gp.get("x") or 0) + float(gp.get("w") or 600),
              float(gp.get("y") or 0) + float(gp.get("h") or 80))
        for i in [i for i in ext if solid(i) and owner.get(i) is None and within(ext[i], hb)]:
            fit(i, hb[1] + m, hb[3] - m, lambda y, gp=gp: hull_x(gp, y))
    # a part in a room: inside the room
    for i, c in owner.items():
        if c is not None:
            r = ext[c]
            fit(i, r[1] + m, r[3] - m, lambda y, r=r: (r[0], r[2]))
    return s, n[0]


def task_figures(course, module):
    """[(question id, spec path, build entry, question, banded)] - every kit figure a task question is answered on or shows,
    and whether its page draws it with label bands (a label_diagram on the same figure, task_pages.py "_bands")"""
    import content_script as cs
    p = cs.paths(course, module)
    bp = os.path.join(p["dir"], cs.mid(module) + ".build.json")
    if not (os.path.isfile(bp) and os.path.isfile(p["script"])):
        return []
    build, script = cs.load(bp), cs.load(p["script"])
    qs = {s["id"]: s for s in script["screens"] if s["kind"] in cs.TASKS}
    figdir = os.path.join(os.path.dirname(p["dir"]), "figures", cs.mid(module))
    screens = build.get("screens") or {}
    banded = {(e.get("figure") or "").strip() for sid, e in screens.items() if sid in qs and cs.mech(qs[sid]) == "label_diagram"}
    out = []
    for sid, e in screens.items():
        f = (e.get("figure") or "").strip().replace("\\", "/")
        if sid in qs and f.endswith(".kit.json"):
            out.append((sid, os.path.join(figdir, f), e, qs[sid], f in banded))
    return out


def task_page_findings(exe, script, slide, code, qs, build, mdir, figdir, tries=None):
    """{question id: [(check, part, detail)]} - the drawing check on the task page exactly as the compile builds it (task_pages.
    page_html, drawing_check.run_page: the page's own width and layout, the step, the words taken off, the label bands), with
    `tries` ({spec name: spec}) drawn instead of those specs and their fits; None when it could not run"""
    import shutil
    import tempfile
    import task_pages
    import drawing_check
    with _TRY_LOCK:                # task_pages.TRY is one for the process: one page is built at a time (2.61.0)
        task_pages.TRY.clear()
        task_pages.TRY.update(tries or {})
        try:
            page = task_pages.page_html(script, slide, code, qs, build, mdir, figdir, "FIT", True, False, [])
        finally:
            task_pages.TRY.clear()
    where = os.path.dirname(task_pages.page_path(mdir, slide, code, script))
    os.makedirs(where, exist_ok=True)
    f = os.path.join(where, "__fit_%s.html" % re.sub(r"\W", "", code.lower()))
    tmp = tempfile.mkdtemp(prefix="ff_task_")
    try:
        io.open(f, "w", encoding="utf-8").write(page)
        r = drawing_check.run_page(exe, f, os.path.join(tmp, "p"), tmp)
    finally:
        if os.path.isfile(f):
            os.remove(f)
        shutil.rmtree(tmp, ignore_errors=True)
    if r.get("error") or r.get("aborted"):
        return None
    out = {q["id"]: [] for q in qs}
    for x in r.get("findings") or []:
        qid = (x.get("where") or "").split(",", 1)[0].strip()
        out.setdefault(qid, []).append((x.get("check"), x.get("part") or "", x.get("detail") or ""))
    return out


def fix_tasks(course, module, figdir, fix=True):
    """2.52.0 - the task pages' kit figures: each page with one measured by the drawing check as the compile builds it, and
    INSIDE fixed by itself - the same fix as a slide's, worked out from the spec, kept only when the page's drawing check
    finds no part out any more and nothing new. The fit is written to figures\\MNN\\_fit\\<question>.<spec>, which
    task_pages.py draws while the spec is unchanged. Returns ([lines fixed], [lines left])."""
    import compile_module as cm
    import content_script as cs
    import task_pages
    figs = {qid: (sp, q) for qid, sp, e, q, banded in task_figures(course, module) if os.path.isfile(sp)}
    exe = studio.find_browser()
    mdir, _ = cm.module_folder(course, module)
    if not figs or not exe or not mdir or not os.path.isdir(os.path.join(mdir, "assets")):
        return [], []
    p = cs.paths(course, module)
    script, build = cs.load(p["script"]), cs.load(os.path.join(p["dir"], cs.mid(module) + ".build.json"))
    # 2.61.0 - the pages are measured side by side, each in its own hidden browser (a slot of the computer's pool); a page's
    # fits are its own questions', so no page changes another's. Said in the pages' order, as one after the other
    sets = [(slide, code, qs) for slide, code, qs in task_pages.sets(script) if any(q["id"] in figs for q in qs)]
    with cf.ThreadPoolExecutor(max_workers=max(1, min(4, len(sets)))) as ex:
        done = list(ex.map(lambda st: task_set(exe, script, build, mdir, figdir, figs, fix, *st), sets))
    return [x for f, _ in done for x in f], [x for _, l in done for x in l]


_TRY_LOCK = threading.Lock()


def task_set(exe, script, build, mdir, figdir, figs, fix, slide, code, qs):
    """one task page's kit figures: measured, INSIDE fixed by itself where it can be -> ([lines fixed], [lines left])"""
    import compile_module as cm
    fixed, left = [], []
    mine = [q["id"] for q in qs if q["id"] in figs]
    base = task_page_findings(exe, script, slide, code, qs, build, mdir, figdir)
    if base is None:
        return fixed, left
    out = {qid: [x for x in base.get(qid, [])] for qid in mine}
    for name in sorted({os.path.basename(figs[q][0]) for q in mine}):
        users = [q for q in mine if os.path.basename(figs[q][0]) == name]
        bad = [q for q in users if any(x[0] == "inside" for x in out[q])]
        if not (fix and bad):
            continue
        text = io.open(figs[users[0]][0], encoding="utf-8").read().strip()
        try:
            spec = json.loads(text)
        except ValueError:
            continue                                  # check_kit.py says so above
        cand, k = inside_fix(spec)
        if not k or spoiled(spec, cand):
            continue
        after = task_page_findings(exe, script, slide, code, qs, build, mdir, figdir, {name: cand})
        if after is None:
            continue
        for q in bad:
            now = after.get(q, [])
            if any(x[0] == "inside" for x in now) or len(now) >= len(out[q]) or \
                    not {x[0] for x in now} <= {x[0] for x in out[q]}:
                continue                              # never kept when it leaves a part out, or brings a new problem
            how = "INSIDE: %d part(s) moved or drawn smaller to sit inside what they are on, measured on its task page" % k
            fp = cm.fit_path(figdir, name, q)
            os.makedirs(os.path.dirname(fp), exist_ok=True)
            io.open(fp, "w", encoding="utf-8").write(json.dumps(
                {"source": cm.sha(text), "column": TASK_COLUMN, "how": how, "made_by": "figure_fit.py", "spec": cand},
                ensure_ascii=False, indent=1))
            fixed.append("%s (%s, task page): fixed by itself - %s" % (q, name, how))
            out[q] = now
    # 2.71.0 - EMPTY on a task page, cropped as a slide's figure is: a window on the canvas around what the parts show, in
    # the page's own panel shape - kept only when the page's drawing check then finds nothing on those questions and nothing
    # new. (The 2.63.3 M02 build: q05 44 % and q11 53-74 % blank were fixed by hand over three builds; a slide's EMPTY has
    # been cropped by itself since 2.50.0.)
    for name in sorted({os.path.basename(figs[q][0]) for q in mine}):
        users = [q for q in mine if os.path.basename(figs[q][0]) == name]
        bad = [q for q in users if out[q] and {x[0] for x in out[q]} <= {"empty"}]
        if not (fix and bad) or any(cm.fitted(figdir, name, io.open(figs[q][0], encoding="utf-8").read().strip(), TASK_COLUMN, q)
                                    for q in users):
            continue
        sp = figs[users[0]][0]
        text = io.open(sp, encoding="utf-8").read().strip()
        try:
            spec = json.loads(text)
        except ValueError:
            continue
        rt, _ = studio.run(sp, sizes=((1280, 800),), shots=False, panel="task")
        rg, _ = studio.run(sp, sizes=((1280, 800),), shots=False, panel="two-col")
        panel = ((((rt or {}).get("sizes") or {}).get(GATE) or {}).get("states") or [{}])[-1].get("panel")
        boxes = (((rg or {}).get("sizes") or {}).get(GATE) or {}).get("parts") or {}
        cand = crop(spec, boxes, panel) if panel and boxes else None
        if not cand or spoiled(spec, cand):
            continue
        after = task_page_findings(exe, script, slide, code, qs, build, mdir, figdir, {name: cand})
        if after is None or any(after.get(q) for q in bad) or \
                any(not {x[0] for x in after.get(q, [])} <= {x[0] for x in out[q]} for q in users):
            continue
        how = ("EMPTY: cropped to what it shows (%s) in its task page's %d x %d panel, the parts not moved"
               % (" ".join(fmt(v) for v in cand["view"]), panel[0], panel[1]))
        for q in users:
            fp = cm.fit_path(figdir, name, q)
            os.makedirs(os.path.dirname(fp), exist_ok=True)
            io.open(fp, "w", encoding="utf-8").write(json.dumps(
                {"source": cm.sha(text), "column": TASK_COLUMN, "how": how, "made_by": "figure_fit.py", "spec": cand},
                ensure_ascii=False, indent=1))
            out[q] = after.get(q, [])
        fixed += ["%s (%s, task page): fixed by itself - %s" % (q, name, how) for q in bad]
    for q in mine:
        if out[q]:
            left.append("%s (%s, task page): %s" % (q, os.path.basename(figs[q][0]),
                                                    "; ".join(sorted({"%s - %s" % (c, short(pt)) for c, pt, _ in out[q]}))[:300]))
    return fixed, left


TASK_COLUMN = "task"          # the "column" a task page's fit is made for (compile_module.fitted)


def tidy(spec, boxes, width, w0=None, owner=None, skip=()):
    """one round of local repairs, after a squeeze - nothing is wrapped, so the drawing keeps its shape:
    a part past its room's right edge (or the frame's) moves left into free room, else is drawn narrower (never under
    SHRINK_MIN of its size); a part on top of the one before it moves beside it, or down inside its room; a free text
    wider than the frame breaks onto two lines at the space nearest its middle (the same words).
    Returns (new spec, number of repairs)"""
    s = copy.deepcopy(spec)
    parts = s["parts"]
    w0 = w0 or {}
    bx ={int(k): list(v[:4]) for k, v in boxes.items() if int(k) < len(parts)}
    conts = [i for i in bx if parts[i].get("type") in CONTAINERS]
    if owner is None:
        owner = {}
        for i in bx:
            if parts[i].get("type") not in CONTAINERS:
                for c in conts:
                    if inside(bx[i], bx[c]):
                        owner[i] = c
    else:
        owner = {i: c for i, c in owner.items() if c in bx and parts[i].get("type") not in CONTAINERS}
    fixes = 0
    order = sorted((i for i in bx if parts[i].get("type") not in CONTAINERS + PATHS), key=lambda i: (bx[i][0], bx[i][1]))

    def move(i, dx, dy):
        p = parts[i]
        p["x"] = round((p.get("x") or 0) + dx, 1)
        p["y"] = round((p.get("y") or 0) + dy, 1)
        if isinstance(p.get("to"), list):
            p["to"] = [round(p["to"][0] + dx, 1), round(p["to"][1] + dy, 1)]
        if p.get("type") == "gas_cloud" and isinstance(p.get("from"), list) and p.get("fromIn") == "figure":
            p["from"] = [round(p["from"][0] + dx, 1), round(p["from"][1] + dy, 1)]
        bx[i] = [bx[i][0] + dx, bx[i][1] + dy, bx[i][2] + dx, bx[i][3] + dy]

    for i in order:
        if i in skip:                                   # drawn on its host: it goes where the host goes
            continue
        p = parts[i]
        c = owner.get(i)
        left, right = (bx[c][0] + PAD, bx[c][2] - PAD) if c is not None else (4, width - 4)
        top, bottom = (bx[c][1] + PAD, bx[c][3] - PAD) if c is not None else (4, 1e9)
        mates = [j for j in order if j != i and owner.get(j) == c]
        b = bx[i]
        w = b[2] - b[0]
        if p.get("type") == "text" and not p.get("to") and w > right - left and " " in (p.get("text") or "") \
                and "\n" not in p.get("text"):
            t = p["text"]
            mid = len(t) / 2.0
            cut = min((k for k, ch in enumerate(t) if ch == " "), key=lambda k: abs(k - mid))
            p["text"] = t[:cut] + "\n" + t[cut + 1:]
            fixes += 1
            continue
        if b[2] > right + 0.5:                                   # past the right edge
            over = b[2] - right
            cand = [b[0] - over, b[1], b[2] - over, b[3]]
            if cand[0] >= left - 0.5 and not any(overlap(cand, bx[j]) for j in mates):
                move(i, -over, 0)
                fixes += 1
                continue
            if p.get("type") in SHRINK and isinstance(p.get("w"), (int, float)):
                nw = max(p["w"] - over, w0.get(i, p["w"]) * SHRINK_MIN)
                if nw < p["w"] - 0.5:
                    bx[i][2] -= p["w"] - nw
                    p["w"] = round(nw, 1)
                    fixes += 1
                    continue
        hit = [j for j in mates if overlap(bx[i], bx[j], 2) and bx[j][0] <= bx[i][0]]
        if hit and p.get("type") != "text":
            j = max(hit, key=lambda j: bx[j][2])
            for dx, dy in ((bx[j][2] + GAP - b[0], 0), (0, bx[j][3] + GAP - b[1])):
                cand = [b[0] + dx, b[1] + dy, b[2] + dx, b[3] + dy]
                if cand[2] <= right + 0.5 and cand[3] <= bottom + 0.5 and not any(overlap(cand, bx[k], 2) for k in mates if k != i):
                    move(i, dx, dy)
                    fixes += 1
                    break
    return s, fixes


def crop(spec, boxes, panel):
    """EMPTY: a window on the canvas around what the figure shows, in its panel's shape (the parts are not moved)"""
    bb = [v[:4] for v in boxes.values() if v[5] not in ("panel",)]
    if not bb:
        return None
    x0, y0 = min(b[0] for b in bb) - 8, min(b[1] for b in bb) - 8
    x1, y1 = max(b[2] for b in bb) + 8, max(b[3] for b in bb) + 8
    w, h = x1 - x0, y1 - y0
    a = panel[0] / float(panel[1]) if panel and panel[1] else w / h
    if w / h > a:
        nh = w / a
        y0 -= (nh - h) / 2
        h = nh
    else:
        nw = h * a
        x0 -= (nw - w) / 2
        w = nw
    full = spec["size"]
    if w >= full[0] - 1 and h >= full[1] - 1:
        return None                         # nothing to crop
    s = copy.deepcopy(spec)
    s["view"] = [round(x0, 1), round(y0, 1), round(w, 1), round(h, 1)]
    return s


# ------------------------------------------------------------------ fixing one figure
COVERS = ("gas_cloud", "flame", "fire", "spray", "spill", "wind", "text")   # drawn over other parts by their nature


def extent(p):
    """a part's box (x0, y0, x1, y1) from the spec alone: x y w h, a radius, the corners of an absolute path, else its point"""
    num = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool)  # noqa: E731
    x, y = p.get("x") or 0, p.get("y") or 0
    if num(p.get("w")) and num(p.get("h")):
        return (x, y, x + p["w"], y + p["h"])
    r = p.get("r") if num(p.get("r")) else p.get("size") if num(p.get("size")) else None
    if r:
        return (x - r, y - r, x + r, y + r)
    if isinstance(p.get("d"), str):
        xs, ys, cx, cy = [], [], 0.0, 0.0
        for cmd, args in re.findall(r"([MLHVmlhv])([^MLHVmlhv]*)", p["d"]):
            v = [float(n) for n in re.findall(r"-?\d+(?:\.\d+)?", args)]
            if cmd.islower() or not v:                   # a relative step: its corner is not known here
                continue
            if cmd in "ML" and len(v) >= 2:
                cx, cy = v[-2], v[-1]
            elif cmd == "H":
                cx = v[-1]
            elif cmd == "V":
                cy = v[-1]
            xs.append(cx)
            ys.append(cy)
        return (min(xs), min(ys), max(xs), max(ys)) if xs else None
    return (x, y, x, y) if num(p.get("x")) or num(p.get("y")) else None


def spoiled(spec, cand, tol=1.0):
    """why a re-fit is no drawing at all - [] when it is one. A part moved outside the frame, or onto a part it was clear of
    in the spec as written (M01 benchmark run 4, s05: a "candidate" with the lamp at x 635 in a 600-wide spec and the engine
    over the valve - the kit grows its frame to hold a stray part, so the audits passed it). Never kept, never saved."""
    def frame(s):
        v = s.get("view")
        return (v[0], v[1], v[0] + v[2], v[1] + v[3]) if isinstance(v, list) and len(v) == 4 else (0, 0, s["size"][0], s["size"][1])

    def out_of(b, f):
        return b and (b[0] < f[0] - tol or b[1] < f[1] - tol or b[2] > f[2] + tol or b[3] > f[3] + tol)

    def on(b, a):                                        # b's middle inside a, and a box, not a point
        return a and b and a[2] > a[0] and a[3] > a[1] and a[0] < (b[0] + b[2]) / 2 < a[2] and a[1] < (b[1] + b[3]) / 2 < a[3]

    why, f0, f1 = [], frame(spec), frame(cand)
    old, new = spec.get("parts") or [], cand.get("parts") or []
    if len(old) != len(new):
        return ["the re-fit has %d parts, the spec %d" % (len(new), len(old))]
    e0, e1 = [extent(p) for p in old], [extent(p) for p in new]
    name = lambda i: "%s (%s)" % (new[i].get("id") or i + 1, new[i].get("type"))  # noqa: E731
    for i in range(len(new)):
        if e1[i] != e0[i] and out_of(e1[i], f1) and not out_of(e0[i], f0):     # moved (a crop moves nothing)
            why.append("%s moved outside the %s x %s frame (to x %s, y %s)" % (name(i), fmt(f1[2] - f1[0]), fmt(f1[3] - f1[1]),
                                                                               fmt(e1[i][0]), fmt(e1[i][1])))
    solid = [i for i, p in enumerate(new) if p.get("type") not in CONTAINERS + PATHS + COVERS]
    for a in solid:
        for b in solid:
            if a != b and on(e1[b], e1[a]) and not on(e0[b], e0[a]):
                why.append("%s moved onto %s" % (name(b), name(a)))
    return why


def usable(spec, new, how, best):
    """(fix, how, closest attempt) with anything spoiled() taken out: never a fit, never a saved "candidate", with a part
    out of its frame or on another part - and the words say why nothing was saved"""
    bad = spoiled(spec, new) if new else []
    if new and not bad:                                  # 2.72.0 - a re-fit that breaks what the figure means is no fix
        was = set(x.split(": ", 1)[-1] for x in kit_meaning.check(spec, "fit"))
        bad = [x.split(": ", 1)[-1] for x in kit_meaning.check(new, "fit") if x.split(": ", 1)[-1] not in was][:2]
    if bad:
        new, how = None, "no fix: the re-fit %s" % "; ".join(bad)
    bad = spoiled(spec, best[0]) if best else []
    if bad:
        how, best = "%s - no candidate saved: it %s" % (how, "; ".join(bad)), None
    return new, how, best


def classify(probs):
    checks = {p[2] for p in probs}
    return checks


def try_fixes(spec_path, sid, spec, r0, probs0, log):
    """(fixed spec, how) or (None, why not) - the deterministic fixes, each measured again on the real slide"""
    checks = classify(probs0)
    panel = (r0.get("states") or [{}])[-1].get("panel") or [0, 0]
    boxes = r0.get("parts") or {}
    tried = []
    if "inside" in checks:                                # 2.52.0 INSIDE: every part drawn inside what it sits in
        c, k = inside_fix(spec)
        if k and not spoiled(spec, c):
            p, r = measure(spec_path, sid, c)
            tried.append("moved %d part(s) inside what they sit in" % k)
            if p == []:
                return c, "INSIDE: %d part(s) moved or drawn smaller to sit inside what they are on (the hull, their room)" % k, None
            if p is not None and {x[2] for x in p} <= {"empty"} and (r.get("parts") or {}):
                c2 = crop(c, r.get("parts") or {}, (r.get("states") or [{}])[-1].get("panel") or panel)
                if c2:
                    p2, _ = measure(spec_path, sid, c2)
                    if p2 == []:
                        return c2, ("INSIDE + EMPTY: %d part(s) moved inside what they sit in, then cropped to what it shows (%s)"
                                    % (k, " ".join(fmt(v) for v in c2["view"]))), None
    if checks <= {"empty"} and boxes:                     # only EMPTY: crop to what the steps show
        c = crop(spec, boxes, panel)
        if c:
            p, r = measure(spec_path, sid, c)
            tried.append("cropped to what it shows")
            if p == []:
                return c, "EMPTY: cropped to what it shows at its busiest step (%s), the parts not moved" % " ".join(fmt(v) for v in c["view"]), None
    # COLUMN: the spec is drawn below 0.8:1 in its column, so its words were grown past what the drawing holds - laid into
    # the column row by row (pack), kept inside its rooms, tidied; at a few widths, in parallel. When it does not fit with
    # the slide's L57 photo row under it, tried again without the row (its height goes to the drawing)
    scale = (r0.get("report") or {}).get("scale") or 1
    best = None
    if (scale < 0.8 or any(x[0] == SMALL_AT for x in probs0)) and panel[0]:
        bx0 = {int(k): list(v[:4]) for k, v in boxes.items() if int(k) < len(spec["parts"])}
        own = owners(spec["parts"], bx0)
        hst = hosts(spec["parts"], bx0, own)
        used = [0]                                        # 2.71.0: measurements spent by this search (MAX_MEASURES)
        cap = MAX_MEASURES if checks & SIZE_KINDS or any(x[0] == SMALL_AT for x in probs0) else min(MAX_MEASURES, INSIDE_MEASURES)

        def attempt(arg):
            wt, strip, boxes0 = arg
            if wt >= spec["size"][0] * 0.98:
                return None
            cand, boxes, out, n = spec, boxes0, None, 0
            w0 = {i: q["w"] for i, q in enumerate(spec["parts"]) if isinstance(q.get("w"), (int, float))}
            for _ in range(3):
                cand, _ok = pack(cand, boxes, wt, owner=own, host=hst)   # laid into the width, by the boxes the words need
                for step in ("pack", "keep_in", "tidy"):
                    if step != "pack":
                        nxt, k = (keep_in(cand, boxes, own) if step == "keep_in" else tidy(cand, boxes, cand["size"][0], w0, own, set(hst)))
                        if not k:
                            continue
                        cand = nxt
                    if used[0] >= cap:
                        return out
                    used[0] += 1
                    p, r = measure(spec_path, sid, cand, strip)
                    if p is None:
                        return out
                    n += 1
                    boxes = r.get("parts") or {}
                    if spoiled(spec, cand):              # a part sent out of the frame or onto another: never the answer
                        continue
                    if out is None or len(p) < len(out[1]):
                        out = (cand, p, n, strip, (r.get("states") or [{}])[-1].get("panel") or panel)
                    if not p:
                        return out
            return out

        # 2.71.0 - one width at a time, in the order the parallel search ranked them, stopping at the first clean fit: the
        # parallel search kept the FIRST clean attempt in this same order (a fit with the photo row before one without),
        # so the fit is the same one - without the probes of the attempts after it. The photo row's alternative is
        # measured only when no attempt with the row is clean. (IGF M02's cold build, 2.63.3: two COLUMN searches of
        # ~54 measurements each, ~23 min of the 24-min build, neither found a fit.)
        args = [(panel[0] * f, True, boxes) for f in (0.88, 1.0, 1.14)]
        outs = []
        for a in args:
            o = attempt(a)
            if o:
                outs.append(o)
                if not o[1]:
                    break
        if not any(not o[1] for o in outs) and used[0] < cap and has_strip(spec_path, sid):   # without its photo row
            used[0] += 1
            p_ns, r_ns = measure(spec_path, sid, None, False)
            pn = (r_ns.get("states") or [{}])[-1].get("panel") or panel
            if p_ns is not None:
                for a in [(pn[0] * f, False, r_ns.get("parts") or boxes) for f in (0.88, 1.0, 1.14)]:
                    o = attempt(a)
                    if o:
                        outs.append(o)
                        if not o[1]:
                            break
        for o in outs:
            if best is None or len(o[1]) < len(best[1]) or (len(o[1]) == len(best[1]) and o[3] and not best[3]):
                best = o
        if best and not best[1]:
            cand, _, n, strip, pn = best
            if not strip:
                cand = dict(cand, _strip=False)
            return cand, ("COLUMN: re-fitted to its %d x %d px column%s - drawn %d units wide (was %d), %d round(s); the spec is "
                          "unchanged; look at it in the review sheet" % (pn[0], pn[1], "" if strip else (
                              ", with the L57 photo row under it LEFT OFF this slide (the drawing needs its height; a "
                              "wider column brings the row back)"),
                              cand["size"][0], spec["size"][0], n)), None
        if best:
            tried.append("re-fitted to its %d px column: %d finding(s) left (was %d)" % (panel[0], len(best[1]), len(probs0)))
        if used[0] >= cap:
            tried.append("the re-fit search stopped after %d measurements (%s)" % (used[0], "every fit on record was found within 11"
                         if cap == MAX_MEASURES else "no finding is about the words' size: move the part, a width search will not"))
    return None, "; ".join(tried) or "no deterministic fix for %s" % ", ".join(sorted(checks)), best


# ------------------------------------------------------------------ the report
HINT = {
    "empty": "fill the frame: crop what the steps never show, spread the parts, or add the context the slide's lines name",
    "text zone": "give the part room for its words (a larger w/h, or move it clear) - the label layout places words, not parts",
    "inside": "the part pokes out of the room it sits in: make the room larger or move the part in",
    "cut off": "something reaches past the drawing's frame or the slide: make it smaller or the frame larger",
    "small text": "too many words for the room the figure has: give it a wider column or fewer words",
    "label": "a label found no clear place: give the figure more room around that part, or shorter words",
    "contrast": "colour the part for the dark panel (kit tokens only) or mark one meant to be quiet data-low-contrast",
}
# 2.50.7 (M01 benchmark run 5, s03) - the kit rises a vent's puffs only into free air; a puff still in the way means the outlet
# has almost none: it stood 8 units under the other ship's keel
PUFF_HINT = ("a vent's puffs need about 57 units of free air above its outlet (they start 12 above it, rise up to 34 and "
             "grow 10.5 across); the kit rises them only as far as the air is free, and here there is too little - lower the "
             "outlet (a shorter mast: the vent's y and the end of the pipe under it) or move what is drawn above it")


def puff_headroom(probs):
    """a puff finding the headroom causes: puffs clipped, or crossing the frame or another part - never their colour"""
    return any("kit-puffs" in (part or "") and check not in ("contrast", "empty", "small text", "label")
               for _, _, check, part, _ in probs)


def short(part):
    m = re.search(r'"([^"]+)"', part or "")
    return m.group(1) if m else (part or "")


def group(probs):
    """{(check, part words): [steps]} - one line per problem, not one per step"""
    g = {}
    for size, step, check, part, detail in probs:
        g.setdefault((check, short(part), re.sub(r"\s+\d+ px|\(\d+/\d+ points\)", "", detail or "")[:90]), []).append(str(step))
    return g


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("course")
    ap.add_argument("--module", required=True)
    ap.add_argument("--no-fix", action="store_true", help="only check; make no fix")
    ap.add_argument("--json", action="store_true")
    o = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    code, text, data = run_all(o.course, o.module, fix=not o.no_fix)
    print(json.dumps(data, ensure_ascii=False, indent=1) if o.json else text)
    return code


def run_all(course, module, fix=True, jobs=4, full=False):
    """(exit code, report text, data) - the spec checks, then every slide figure measured at once, then the fixes.
    full = measure every figure, also those clean at the last run (build_module.py --full, 2.57.0)"""
    import compile_module as cm
    lines, data = [], {"figures": {}}
    # the spec checks (check_kit.py): a spec that would not draw is said first, and not measured
    types = check_kit.kit_types()
    import content_script as cs
    mdir = os.path.join(course, "modules", "module%02d" % int(module)) if str(module).isdigit() else None
    if mdir and os.path.isfile(os.path.join(mdir, "assets", "kit_parts.js")):
        types |= check_kit.local_types(os.path.join(mdir, "assets", "kit_parts.js"))
    broken = set()
    spec_probs, spec_waived = [], []
    check_kit.prefetch([sp for sp in all_specs(course, module) if os.path.isfile(sp)])
    for sp in all_specs(course, module):
        name = os.path.basename(sp)
        if not os.path.isfile(sp):
            spec_probs.append("%s: the build sheet names it and it is not there" % name)
            broken.add(sp)
            continue
        spec, err = check_kit.load_spec(sp)
        if err:
            spec_probs.append("%s: %s" % (name, err))
            broken.add(sp)
            continue
        for x in check_kit.check_spec(spec, types, name):
            spec_probs.append(x)
            if " is not a kit part" in x or "not valid" in x:
                broken.add(sp)
        if isinstance(spec.get("meaning_ok"), dict) and spec["meaning_ok"]:      # 2.72.0: findings accepted on purpose, counted
            spec_waived += kit_meaning.analyse(spec, name)["waived"]
    figs, figdir = deck_figures(course, module)
    todo = [(sid, sp, e) for sid, sp, e in figs if sp not in broken and os.path.isfile(sp)]
    # 2.50.1 - a figure clean at the last run, whose slide (as the compiler builds it: words, layout, fit, photo row),
    # spec and kit files have not changed since, is not measured again: a review-driven build changes one or two
    keys, cache_path = {}, os.path.join(figdir or "", cm.FIT_DIR, "_clean.json")
    try:
        cache = json.load(io.open(cache_path, encoding="utf-8"))
    except (OSError, ValueError):
        cache = {}
    try:
        p = cs.paths(course, module)
        script, build = cs.load(p["script"]), cs.load(os.path.join(p["dir"], cs.mid(module) + ".build.json"))
        deck, _, _ = cm.compile_deck(script, build, mdir, figdir, "CACHE", True)
        files = "".join(io.open(f, "rb").read().decode("utf-8", "replace") for f in
                        (os.path.join(studio.KIT, "kit.js"), os.path.join(studio.KIT, "kit.css"), studio.AUDIT)
                        + tuple(os.path.join(studio.TOKENS, x) for x in cm.STYLES) if os.path.isfile(f))
        base = sha(files)
        for sid, sp, e in todo:
            m = re.search(r'<section [^>]*\bid="%s"[^>]*>.*?</section>' % re.escape(sid), deck, re.S)
            keys[sid] = sha(base + (m.group(0) if m else "") + io.open(sp, encoding="utf-8").read())
    except Exception:                                    # noqa: BLE001 - no cache: every figure is measured
        keys = {}
    skipped = [] if full else [x for x in todo if keys.get(x[0]) and cache.get(x[0]) == keys[x[0]]]
    todo = [x for x in todo if x not in skipped]
    # 2.59.0 - a figure that FAILED at the last run, whose slide, spec and kit files are byte for byte what they were (the
    # same key) in the same fix mode, fails the same way again: measuring it and trying every fix again only repeats the
    # last report (the audits are deterministic since 2.50.6). Its last report is said again, marked so, and nothing is
    # opened. Any change to it, --full, or another fix mode measures it again
    fail_path = os.path.join(figdir or "", cm.FIT_DIR, "_failing.json")
    try:
        failing = json.load(io.open(fail_path, encoding="utf-8"))
    except (OSError, ValueError):
        failing = {}
    reused = [] if full else [x for x in todo if keys.get(x[0]) and (failing.get(x[0]) or {}).get("key") == keys[x[0]]
                              and (failing.get(x[0]) or {}).get("fix") == bool(fix)]
    todo = [x for x in todo if x not in reused]
    results, entry = {}, {}
    with cf.ThreadPoolExecutor(max_workers=jobs) as ex:
        futs = {ex.submit(measure, sp, sid): (sid, sp) for sid, sp, e in todo}
        for sid, sp, e in todo:
            entry[(sid, sp)] = e
        for f in cf.as_completed(futs):
            results[futs[f]] = f.result()
    left, fixed = [], []

    # a fix is tried per failing figure, in parallel too
    def fix_one(key):
        sid, sp = key
        e = entry[key]
        item = (sid, sp, e)
        probs, r = results[key]
        text = io.open(sp, encoding="utf-8").read().strip()      # as the compiler reads it (read_figure)
        # 2.72.0 - a spec placed by relations ("on", "at", "from"/"to") is written out to plain x / y / d first: a fix moves
        # parts by their x, and a part kept on its relation would snap back to what it stands on
        spec = kit_relate.freeze(json.loads(text))
        fp = cm.fit_path(figdir, os.path.basename(sp), sid)
        cand_path = re.sub(r"\.kit\.json$", ".candidate.kit.json", fp)
        if probs == [] or probs is None:
            return item, probs, r, None, None
        sc = cs.load(cs.paths(course, module)["script"])
        s = next((x for x in sc["screens"] if x["id"] == sid), {})
        column = cm.composition_key(s, e)
        old = cm.fitted(figdir, os.path.basename(sp), text, column, sid)
        if old:                                       # a fit made before for this spec and this column: still clean?
            rec_old = json.load(io.open(fp, encoding="utf-8"))
            p, _ = measure(sp, sid, json.loads(old), rec_old.get("strip") is not False)
            if p == []:
                return item, probs, r, json.loads(old), rec_old.get("how", "re-fitted")
        # --no-fix makes no NEW fit, but the compiler draws a saved one that is still clean - judging the spec as written
        # instead failed a deck that was right (2.56.0: IGF M02 s09, the QA's re-run against the builder's PASS)
        if not fix:
            return item, probs, r, None, None
        new, how, best = try_fixes(sp, sid, spec, r, probs, None)
        if os.path.isfile(cand_path):
            os.remove(cand_path)
        new, how, best = usable(spec, new, how, best)
        if new:
            os.makedirs(os.path.dirname(fp), exist_ok=True)
            rec = {"source": cm.sha(text), "column": column, "how": how, "made_by": "figure_fit.py"}
            if new.get("_strip") is False:
                rec["strip"] = False
                new = {k: v for k, v in new.items() if k != "_strip"}
            rec["spec"] = new
            io.open(fp, "w", encoding="utf-8").write(json.dumps(rec, ensure_ascii=False, indent=1))
        elif best and len(best[1]) < len(probs):      # the closest attempt, to edit instead of redrawing
            # 2.72.3 - written over the spec by the build itself when it adds no meaning BLOCK and was measured with the
            # slide's photo row (the spec draws with the row): in the 2.66 run every "copy it over the spec" cost the builder
            # a turn and a build. The spec as it was is kept beside the fits; the report lists only what the fit leaves
            adds = [x.split(": ", 1)[-1] for x in kit_meaning.check(best[0], "fit")
                    if x.split(": ", 1)[-1] not in set(y.split(": ", 1)[-1] for y in kit_meaning.check(spec, "fit"))]
            if not adds and best[3] and sum(1 for x in figs if x[1] == sp) == 1:
                before = re.sub(r"\.kit\.json$", ".before.kit.json", fp)
                os.makedirs(os.path.dirname(before), exist_ok=True)
                io.open(before, "w", encoding="utf-8").write(text + "\n")
                io.open(sp, "w", encoding="utf-8").write(json.dumps(best[0], ensure_ascii=False, indent=1))
                applied[sid] = best[1]
                return item, probs, r, None, how + " - APPLIED to %s by the build (the spec as it was: %s); fix what it leaves" % (
                    os.path.basename(sp), os.path.normpath(before))
            os.makedirs(os.path.dirname(cand_path), exist_ok=True)
            io.open(cand_path, "w", encoding="utf-8").write(json.dumps(best[0], ensure_ascii=False, indent=1))
            how += (" - saved as %s%s: copy it over %s and fix what it leaves:\n%s"
                    % (os.path.normpath(cand_path), " (not applied: it adds %s)" % "; ".join(adds[:2]) if adds else "",
                       os.path.basename(sp),
                       "\n".join("        %s - %s: %s (step %s)" % (c, pt, dt, ",".join(sorted(set(st))))
                                 for (c, pt, dt), st in sorted(group(best[1]).items()))))
        return item, probs, r, new, how
    applied = {}                           # 2.72.3: slide -> the findings its applied closer fit leaves
    with cf.ThreadPoolExecutor(max_workers=jobs) as ex:
        outs = list(ex.map(fix_one, sorted(results, key=lambda t: t[0])))
    for (sid, sp, e), probs, r, new, how in outs:
        name = os.path.basename(sp)
        d = data["figures"].setdefault(sid, {"spec": name})
        if probs is None:
            left.append("%s (%s): the figure could not be measured - %s" % (sid, name, r.get("error")))
            d["error"] = r.get("error")
            continue
        rep = r.get("report") or {}
        st = (r.get("states") or [{}])[-1]
        d.update({"panel": st.get("panel"), "scale": rep.get("scale"), "problems": len(probs)})
        if new:
            fixed.append("%s (%s): fixed by itself - %s" % (sid, name, how))
            d["fixed"] = how
            continue
        if sid in applied:                 # the spec is now the closer fit: what IT leaves is the figure's list
            probs = applied[sid]
            d.update({"problems": len(probs), "applied": True})
        if probs:
            block = ["%s (%s) on its slide - drawn %s px in a %s px panel, scale %.2f:" % (
                sid, name, "x".join(map(str, st.get("svg") or [])), "x".join(map(str, st.get("panel") or [])), rep.get("scale") or 0)]
            seen = set()
            for (check, part, detail), steps in sorted(group(probs).items()):
                block.append("    %s - %s: %s (step %s)" % (check, part, detail, ",".join(sorted(set(steps)))))
            for check in sorted({c for c, _, _ in group(probs)}):
                if HINT.get(check) and check not in seen:
                    seen.add(check)
                    block.append("    fix (%s): %s" % (check, HINT[check]))
            if puff_headroom(probs):
                block.append("    fix (vent): %s" % PUFF_HINT)
            bb = [v[:4] for v in (r.get("parts") or {}).values() if v[5] not in CONTAINERS]
            if any(c == "empty" for c, _, _ in group(probs)) and bb:
                w_ = max(b[2] for b in bb) - min(b[0] for b in bb)
                h_ = max(b[3] for b in bb) - min(b[1] for b in bb)
                pa = (st.get("panel") or [1, 1])[0] / float((st.get("panel") or [1, 1])[1] or 1)
                if h_ and (w_ / h_) < 0.6 * pa:       # IGF M01 s02: a thin upright scale in a wide panel took 5 builds
                    block.append("    why EMPTY: what it draws is %d x %d units - %s - in a %s frame: draw it across the panel (a "
                                 "scale with \"orient\": \"h\", the parts side by side), or give the slide \"composition\": "
                                 "\"wide-left\" so its column has the drawing's shape; moving parts a few units will not fill it"
                                 % (w_, h_, "tall and narrow", "wide"))
                elif h_ and (w_ / h_) > 1.6 * pa:
                    block.append("    why EMPTY: what it draws is %d x %d units - wide and flat - in a taller frame: stack the "
                                 "parts, or give the spec a flatter \"size\" so the frame has the drawing's shape" % (w_, h_))
            if how:
                block.append("    tried by itself: %s" % how)
            block += parts_together(sp, "\n".join(block))
            left.append("\n".join(block))
            d["left"] = [list(x) for x in probs]
            if keys.get(sid) and sid not in applied:      # an applied fit changed the spec: measured again next time
                failing[sid] = {"key": keys[sid], "fix": bool(fix), "block": "\n".join(block), "left": d["left"]}
    for sid, sp, e in reused:              # unchanged and failing: the last report, not measured again (2.59.0)
        f0 = failing[sid]
        left.append(f0["block"] + "\n    (unchanged since the last build - its report is repeated, not measured again; "
                    "change the spec or the slide, or build_module.py --full)")
        data["figures"][sid] = {"spec": os.path.basename(sp), "problems": len(f0.get("left") or []), "left": f0.get("left"),
                                "reused": True}
    for sid, sp, e in figs:            # a figure clean as written needs no fit: an old one is removed
        fp = cm.fit_path(figdir, os.path.basename(sp), sid)
        dd = data["figures"].get(sid) or {}
        if os.path.isfile(fp) and dd.get("problems") == 0:
            os.remove(fp)
    # the cache: clean as written, or clean by a fit (its key taken again - the slide now carries the fit)
    for sid, sp, e in figs:
        dd = data["figures"].get(sid) or {}
        if dd.get("problems") == 0 and keys.get(sid):
            cache[sid] = keys[sid]
        elif not dd.get("fixed"):
            cache.pop(sid, None)
    if any(d.get("fixed") for d in data["figures"].values()):
        try:
            deck, _, _ = cm.compile_deck(script, build, mdir, figdir, "CACHE", True)
            for sid, sp, e in figs:
                if (data["figures"].get(sid) or {}).get("fixed"):
                    m = re.search(r'<section [^>]*\bid="%s"[^>]*>.*?</section>' % re.escape(sid), deck, re.S)
                    cache[sid] = sha(base + (m.group(0) if m else "") + io.open(sp, encoding="utf-8").read())
        except Exception:                                # noqa: BLE001
            pass
    for sid, sp, e in figs:                # clean or fixed now, or gone: no longer failing
        dd = data["figures"].get(sid)
        if dd is None or dd.get("problems") == 0 or dd.get("fixed"):
            failing.pop(sid, None)
    if figdir and keys:
        os.makedirs(os.path.dirname(cache_path), exist_ok=True)
        io.open(cache_path, "w", encoding="utf-8").write(json.dumps(cache, indent=1, sort_keys=True))
        io.open(fail_path, "w", encoding="utf-8").write(json.dumps(failing, indent=1, sort_keys=True))
    n = len(todo) + len(skipped) + len(reused)
    # 2.52.0 - the task pages' figures, as their pages draw them: INSIDE fixed by itself. What is left is said here and
    # judged by the compile's drawing check (which reads the same pages)
    try:
        t_fixed, t_left = fix_tasks(course, module, figdir, fix) if figdir else ([], [])
    except Exception as err:                             # noqa: BLE001 - the compile's drawing check still judges the pages
        t_fixed, t_left = [], ["the task pages' figures could not be measured here (%s) - the compile's drawing check judges them" % err]
    fixed += t_fixed
    data["tasks"] = {"fixed": t_fixed, "left": t_left}
    lines += ["Figures: %d on slides, %d spec(s) checked" % (n, len(all_specs(course, module)))]
    lines += ["  spec: " + x for x in spec_probs]
    if spec_waived:                                     # not a failure: the figure reviewer judges each reason
        lines.append("  %d meaning finding(s) waived by \"meaning_ok\" (the figure review sees the reasons):" % len(spec_waived))
        lines += ["    " + x for x in spec_waived]
    lines += ["  " + x for x in fixed]
    lines += ["  " + x for x in left]
    lines += ["  (the compile's drawing check judges) " + x for x in t_left]
    code = 1 if (left or spec_probs) else 0
    lines.append("Figures: %s" % ("every figure clean%s" % (" (%d fixed by itself)" % len(fixed) if fixed else "") if code == 0
                                  else "%d figure(s) to fix" % (len(left) + len(spec_probs))))
    data.update({"fixed": fixed, "left": left, "spec_problems": spec_probs, "meaning_waived": spec_waived})
    return code, "\n".join(lines), data


if __name__ == "__main__":
    sys.exit(main())
