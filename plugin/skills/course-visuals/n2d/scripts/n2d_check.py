#!/usr/bin/env python3
"""n2d_check.py - the check of a 2D figure spec (SPEC.md): within its form's capacity, every thing has a picture, every
name short enough to read from the back of the room, every step names what is drawn. A spec that asks for more is
refused with the reason; nothing is shrunk to fit. The same rules as check() in n2d.js.

    python n2d_check.py figures/M03/s14.n2d.json [--worlds figures/M03/worlds.n2d.json] [--lines 4]
"""
from __future__ import annotations

import datetime
import io
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
THINGS = json.load(io.open(os.path.join(HERE, "..", "things.json"), encoding="utf-8"))
LIMIT = {"name": 3, "chars": 24, "tag": 4, "act": 4, "read": 14, "words": 2}
FORMS = ("path", "zones", "steps", "options", "amounts", "layers", "timeline", "cycle", "tree", "matrix", "gantt", "chart", "screen",
         "map")
MAPS = {"lng_ferry": ("bunker", "tank", "tcs", "prep", "gvu", "pipe", "engine", "vent"),
        "motor_ship": ("bridge", "emergency", "ecr", "steering", "engine", "purifier", "boiler", "gensets")}
SCENES = {"pump_line": ("filter", "pump", "gauge", "valve"), "crossing": (),
          "fuel_gas": ("bunker", "tank", "tcs", "gvu", "engine", "vent", "detector")}
WORLDS_FILE = "worlds.n2d.json"


def known(thing):
    k = str(thing or "").lower().strip()
    return k in THINGS["names"] or k in THINGS["alias"]


def nwords(s):
    return len(str(s or "").split())


def _name(P, where, s, most=LIMIT["name"]):
    if not s:
        return
    if nwords(s) > most:
        P.append('%s: "%s" is %d words; at most %d - the picture says the rest' % (where, s, nwords(s), most))
    elif len(str(s)) > LIMIT["chars"] + (most - LIMIT["name"]) * 6:
        P.append('%s: "%s" is too long for the back of the room' % (where, s))


def _thing(P, where, thing):
    if not known(thing):
        P.append('%s: no picture for "%s" - pick a thing from the library (n2d/things.json), or add this one to it' % (where, thing))


def _tags(P, steps):
    for i, x in enumerate(steps, 1):
        tag = x.get("tag")
        for t in (tag.values() if isinstance(tag, dict) else [tag] if tag else []):
            _name(P, "step %d tag" % i, t, LIMIT["tag"])


def _chain(s):
    return [x.strip() for x in str(s).split(">")]


def go_chains(spec):
    """the links of a path written without "links": the chains its steps send something along, each link once"""
    out = []
    for x in spec.get("steps") or []:
        for c in ([x["go"]] if isinstance(x.get("go"), str) else x.get("go") or []):
            ids = _chain(c)
            out += ["%s>%s" % (a, b) for a, b in zip(ids, ids[1:]) if "%s>%s" % (a, b) not in out]
    return out


def links(spec):
    out = []
    for s in spec.get("links") or go_chains(spec):
        s = str(s).split(":")[0]
        ids = _chain(s)
        out += [(a, b) for a, b in zip(ids, ids[1:])]
    return out


def check_path(spec):
    P, th = [], spec.get("things") or []
    if len(th) < 2:
        P.append("a path needs at least two things")
    if len(th) > 7:
        P.append("%d things; a path holds at most 7 - show the part this slide teaches" % len(th))
    ids = {t.get("id") for t in th}
    for t in th:
        _name(P, "thing %s" % t.get("id"), t.get("name"))
        if t.get("is") != "decision":
            _thing(P, "thing %s" % t.get("id"), t.get("is"))
    L = links(spec)
    for a, b in L:
        if a not in ids or b not in ids:
            P.append("link %s>%s names a thing that is not drawn" % (a, b))
    # a long single chain folds into two rows; a longer path with branches would shrink its pictures past reading
    rank = {i: 0 for i in ids}
    for _ in ids:
        for a, b in L:
            if a in rank and b in rank and rank[b] < rank[a] + 1:
                rank[b] = rank[a] + 1
    cols = max(rank.values() or [0]) + 1
    chain = all(sum(1 for a, _ in L if a == i) <= 1 and sum(1 for _, b in L if b == i) <= 1 for i in ids) and cols == len(ids)
    if cols > 5 and not chain:
        P.append("%d things in a row with branches; a path with branches is at most 5 long - show the part this slide teaches" % cols)
    for i, x in enumerate(spec.get("steps") or [], 1):
        for c in ([x["go"]] if isinstance(x.get("go"), str) else x.get("go") or []) if spec.get("links") else []:
            ids_c = _chain(c)
            P += ['step %d go "%s>%s": no such link - add it to "links"' % (i, a, b) for a, b in zip(ids_c, ids_c[1:]) if (a, b) not in L]
        for key in ("go", "bug", "add", "fail", "mark"):
            for c in ([x[key]] if isinstance(x.get(key), str) else x.get(key) or []):
                for tid in _chain(c):
                    if tid not in ids:
                        P.append('step %d %s names "%s", not drawn' % (i, key, tid))
        tag = x.get("tag")
        if isinstance(tag, dict):
            P += ['step %d tag names "%s", not drawn' % (i, k) for k in tag if k not in ids]
    return P


def check_zones(spec):
    P, Z = [], spec.get("zones") or []
    if not 2 <= len(Z) <= 4:
        P.append("%d zones; zones hold 2 to 4" % len(Z))
    for z in Z:
        _name(P, "zone %s" % z.get("id"), z.get("name"))
        if len(z.get("things") or []) > 3:
            P.append("zone %s has %d things; at most 3" % (z.get("id"), len(z["things"])))
        for t in z.get("things") or []:
            _name(P, "zone %s" % z.get("id"), t.get("name"))
            _thing(P, "zone %s" % z.get("id"), t.get("is"))
    return P


def check_steps(spec):
    P, S = [], spec.get("steps") or []
    if not 2 <= len(S) <= 7:
        P.append("%d steps; a procedure shows 2 to 7 - group the rest" % len(S))
    for i, x in enumerate(S, 1):
        _thing(P, "step %d" % i, x.get("is"))
        if not x.get("do"):
            P.append('step %d: "do", the action in 4 words or less' % i)
        _name(P, "step %d" % i, x.get("do"), LIMIT["act"])
        if x.get("read") and len(str(x["read"])) > LIMIT["read"]:
            P.append('step %d reading "%s" is too long' % (i, x["read"]))
    return P


def check_options(spec):
    P, O, Q = [], spec.get("options") or [], spec.get("qualities") or []
    if not 2 <= len(O) <= 3:
        P.append("%d options; 2 or 3" % len(O))
    if not 1 <= len(Q) <= 3:
        P.append("%d qualities; 1 to 3" % len(Q))
    for i, o in enumerate(O, 1):
        _name(P, "option %d" % i, o.get("name"))
        _thing(P, "option %d" % i, o.get("is"))
    for q in Q:
        _name(P, "quality %s" % q.get("name"), q.get("name"), 2)
        vals = q.get("values") or []
        if len(vals) != len(O) or any(not isinstance(v, (int, float)) or not 0 <= v <= 3 for v in vals):
            P.append("quality %s: one value 0 to 3 for each option" % q.get("name"))
        for w in q.get("words") or []:
            _name(P, "quality %s" % q.get("name"), w, LIMIT["words"])
    return P


def check_amounts(spec):
    P, S = [], spec.get("series") or []
    if not 1 <= len(S) <= 3:
        P.append("%d series; 1 to 3" % len(S))
    for q in S:
        _name(P, "series", q.get("name"))
        pts = q.get("pts") or []
        if not 2 <= len(pts) <= 24:
            P.append("series %s: 2 to 24 points" % q.get("name"))
        if any(not isinstance(p, (list, tuple)) or len(p) != 2 for p in pts):
            P.append("series %s: each point is [x, y], measured values from the source" % q.get("name"))
    bands = (spec.get("scale") or {}).get("bands") or []
    if len(bands) > 5:
        P.append("a scale has at most 5 bands")
    return P


def _refs(x):
    return [] if x is None else list(x) if isinstance(x, list) else [x]


def _ids(P, steps, keys, ok):
    for i, x in enumerate(steps or [], 1):
        for k in keys:
            for r in _refs(x.get(k)):
                if r not in ok:
                    P.append('step %d %s names "%s", not drawn' % (i, k, r))


def _tag_ids(P, steps, ok):
    for i, x in enumerate(steps or [], 1):
        if isinstance(x.get("tag"), dict):
            P += ['step %d tag names "%s", not drawn' % (i, k) for k in x["tag"] if k not in ok]


def check_layers(spec):
    P, L = [], spec.get("layers") or []
    if not 2 <= len(L) <= 6:
        P.append("%d layers; a stack holds 2 to 6 - show the layers this slide teaches" % len(L))
    for i, q in enumerate(L, 1):
        _name(P, "layer %s" % q.get("id", i), q.get("name"))
        note = []
        _name(note, "layer %s note" % q.get("id", i), q.get("note"), LIMIT["tag"])
        P += [x + " (the note shares its band with the layer's name: two short lines in under half its width; say the "
              "rest in the slide's line or a step's tag)" for x in note]
        if q.get("is"):
            _thing(P, "layer %s" % q.get("id", i), q.get("is"))
    ok = {q.get("id") for q in L}
    _ids(P, spec.get("steps"), ("fail", "mark"), ok)
    _tag_ids(P, spec.get("steps"), ok)
    for i, x in enumerate(spec.get("steps") or [], 1):
        if x.get("go") not in (None, "up", "down"):
            P.append('step %d go: "up" or "down"' % i)
    return P


def when(a):
    """a time as written - 14:20, 2026-03-02, Day 3, Week 2 or a number - as (kind, value) on one scale; None for words"""
    if isinstance(a, (int, float)) and not isinstance(a, bool):
        return ("n", a)
    s = str(a if a is not None else "").strip()
    m = re.match(r"^(\d{1,2}):(\d{2})$", s)
    if m:
        return ("min", int(m.group(1)) * 60 + int(m.group(2)))
    m = re.match(r"^(\d{4})-(\d{2})-(\d{2})$", s)
    if m:
        try:
            return ("day", (datetime.date(int(m.group(1)), int(m.group(2)), int(m.group(3))) - datetime.date(1970, 1, 1)).days)
        except ValueError:
            return None
    m = re.match(r"^(day|week|month|year)\s+(\d+)$", s, re.I)
    if m:
        return (m.group(1).lower(), int(m.group(2)))
    if re.match(r"^-?\d+(\.\d+)?$", s):
        return ("n", float(s))
    return None


def check_timeline(spec):
    P, Ev = [], spec.get("events") or []
    if not 2 <= len(Ev) <= 8:
        P.append("%d events; a timeline holds 2 to 8 - show the ones this slide teaches" % len(Ev))
    for i, e in enumerate(Ev, 1):
        _name(P, "event %s" % e.get("id", i), e.get("name"))
        if e.get("is"):
            _thing(P, "event %s" % e.get("id", i), e.get("is"))
        if e.get("at") is None or len(str(e.get("at"))) > 12:
            P.append('event %s: "at", when it happened, in 12 characters or less' % e.get("id", i))
    ws = [when(e.get("at")) for e in Ev]
    same = bool(ws) and all(w and w[0] == ws[0][0] for w in ws)
    if same and any(b[1] < a[1] for a, b in zip(ws, ws[1:])):
        P.append("the events are written in the order they happened")
    ok = {e.get("id") for e in Ev}
    _ids(P, spec.get("steps"), ("mark", "gap"), ok)
    _tag_ids(P, spec.get("steps"), ok)
    for i, x in enumerate(spec.get("steps") or [], 1):
        if x.get("gap") is not None and (len(_refs(x["gap"])) != 2 or not same):
            P.append("step %d gap: two events, with times code can read (14:20, 2026-03-02, Day 3, a number)" % i)
    return P


def check_cycle(spec):
    P, S = [], spec.get("stages") or []
    if not 3 <= len(S) <= 6:
        P.append("%d stages; a cycle holds 3 to 6 - group the rest" % len(S))
    for i, q in enumerate(S, 1):
        _name(P, "stage %s" % q.get("id", i), q.get("name"))
        _thing(P, "stage %s" % q.get("id", i), q.get("is"))
    _name(P, "centre", spec.get("centre"))
    ok = {q.get("id") for q in S}
    _ids(P, spec.get("steps"), ("at", "mark"), ok)
    _tag_ids(P, spec.get("steps"), ok)
    return P


def tree_nodes(spec):
    out = []

    def walk(nd, lv, par):
        o = {"nd": nd, "id": nd.get("id") or nd.get("name"), "lv": lv, "kids": []}
        out.append(o)
        if par:
            par["kids"].append(o)
        for c in nd.get("parts") or []:
            walk(c if isinstance(c, dict) else {"name": str(c)}, lv + 1, o)
    walk(spec.get("root") or {}, 0, None)
    return out


def check_tree(spec):
    P, N = [], tree_nodes(spec)
    if not (spec.get("root") or {}).get("name"):
        P.append('"root": the whole, with its name and its "parts"')
    top = [o for o in N if o["lv"] == 1]
    if not 2 <= len(top) <= 5:
        P.append("%d parts under the whole; a tree shows 2 to 5 - group the rest" % len(top))
    for o in top:
        if len(o["kids"]) > 4:
            P.append('"%s" has %d parts; at most 4 under one part' % (o["nd"].get("name"), len(o["kids"])))
    if any(o["lv"] > 2 for o in N):
        P.append("a tree is 3 levels at most: the whole, its parts and theirs")
    seen = set()
    for o in N:
        if o["id"] in seen:
            P.append('two parts are called "%s" - give one an "id"' % o["id"])
        seen.add(o["id"])
        _name(P, "part %s" % o["id"], o["nd"].get("name"))
        if o["nd"].get("is"):
            _thing(P, "part %s" % o["id"], o["nd"]["is"])
        v = o["nd"].get("value")
        if v is not None and (isinstance(v, bool) or not isinstance(v, (int, float)) or v < 0):
            P.append("part %s: a value is a number from the source" % o["id"])
    _name(P, "unit", spec.get("unit"), 1)
    _ids(P, spec.get("steps"), ("mark",), seen)
    _tag_ids(P, spec.get("steps"), seen)
    return P


def cell_of(at, rows, cols):
    if not isinstance(at, (list, tuple)) or len(at) != 2:
        return None

    def one(v, names):
        if isinstance(v, (int, float)) and not isinstance(v, bool):
            return int(v) - 1 if 1 <= v <= len(names) else None
        low = [str(n).lower() for n in names]
        return low.index(str(v).lower()) if str(v).lower() in low else None
    c, r = one(at[0], cols), one(at[1], rows)
    return None if c is None or r is None else (c, r)


def check_matrix(spec):
    P, R, Cc, I, cells = [], spec.get("rows") or [], spec.get("cols") or [], spec.get("items") or [], spec.get("cells") or []
    if not 2 <= len(R) <= 5:
        P.append("%d rows; a matrix has 2 to 5" % len(R))
    if not 2 <= len(Cc) <= 5:
        P.append("%d columns; a matrix has 2 to 5" % len(Cc))
    for q in R:
        _name(P, "row", q)
    for q in Cc:
        _name(P, "column", q)
    _name(P, "x", spec.get("x"))
    _name(P, "y", spec.get("y"))
    if cells and len(cells) != len(R):
        P.append('"cells": one list for each row')
    for r, row in enumerate(cells, 1):
        if len(row or []) != len(Cc):
            P.append("cells row %d: one entry for each column" % r)
        for w in row or []:
            if w and (nwords(w) > 2 or len(str(w)) > 12):
                P.append('cell "%s": at most 2 short words' % w)
    if len(I) > 8:
        P.append("%d items; a matrix holds at most 8 - show the ones this slide teaches" % len(I))
    pos, ok = {}, set()
    for i, it in enumerate(I, 1):
        ok.add(it.get("id"))
        _name(P, "item %s" % it.get("id", i), it.get("name"))
        c = cell_of(it.get("at"), R, Cc)
        if c is None:
            P.append('item %s: "at" is [column, row], by name or by number from 1' % it.get("id", i))
        else:
            pos[it.get("id")] = c
            if c[1] < len(cells) and c[0] < len(cells[c[1]] or []) and cells[c[1]][c[0]]:
                P.append("item %s sits on the words of a cell" % it.get("id"))
    for i, x in enumerate(spec.get("steps") or [], 1):
        for k, at in (x.get("move") or {}).items():
            c = cell_of(at, R, Cc)
            if k not in ok:
                P.append('step %d move names "%s", not drawn' % (i, k))
            elif c is None:
                P.append("step %d move: [column, row] in the grid" % i)
            else:
                pos[k] = c
        per = {}
        for c in pos.values():
            per[c] = per.get(c, 0) + 1
        if any(n > 2 for n in per.values()):
            P.append("step %d: three items in one cell; at most 2" % i)
        if x.get("row") is not None and not (isinstance(x["row"], int) and 1 <= x["row"] <= len(R)):
            P.append("step %d row: a number from 1 to %d" % (i, len(R)))
        if x.get("col") is not None and not (isinstance(x["col"], int) and 1 <= x["col"] <= len(Cc)):
            P.append("step %d col: a number from 1 to %d" % (i, len(Cc)))
        if x.get("cell") is not None and cell_of(x["cell"], R, Cc) is None:
            P.append("step %d cell: [column, row] in the grid" % i)
    _ids(P, spec.get("steps"), ("show", "mark"), ok)
    _tag_ids(P, spec.get("steps"), ok)
    return P


def schedule(spec, delay=None):
    """each task's start and length, and the end, worked out from the durations and the order (as n2d.js does)"""
    T = spec.get("tasks") or []
    by = {t.get("id"): t for t in T}
    dur = {k: (0 if t.get("milestone") else (t.get("days") or 0) + (delay or {}).get(k, 0)) for k, t in by.items()}
    es, busy = {}, set()

    def ES(k):
        if k in es:
            return es[k]
        if k in busy:
            raise ValueError("loop")
        busy.add(k)
        v = by[k].get("from") or 0
        for p in _refs(by[k].get("after")):
            if p in by:
                v = max(v, ES(p) + dur[p])
        es[k] = v
        return v
    for k in by:
        ES(k)
    return {k: (es[k], dur[k]) for k in by}, max([es[k] + dur[k] for k in by] or [0])


def check_gantt(spec):
    P, T = [], spec.get("tasks") or []
    if not 2 <= len(T) <= 8:
        P.append("%d tasks; a gantt shows 2 to 8 - group the rest" % len(T))
    ok = {t.get("id") for t in T}
    for i, t in enumerate(T, 1):
        _name(P, "task %s" % t.get("id", i), t.get("name"))
        d = t.get("days")
        if not t.get("milestone") and not (isinstance(d, (int, float)) and not isinstance(d, bool) and d > 0):
            P.append('task %s: "days", how long it takes' % t.get("id", i))
        for p in _refs(t.get("after")):
            if p not in ok:
                P.append('task %s comes after "%s", not drawn' % (t.get("id"), p))
    if spec.get("start") is not None and (when(spec["start"]) or ("",))[0] != "day":
        P.append('"start": the first day as 2026-03-02')
    if spec.get("unit") not in (None, "day", "week"):
        P.append('"unit": day or week')
    if P:
        return P
    delay = {}
    try:
        _, end = schedule(spec)
        for i, x in enumerate(spec.get("steps") or [], 1):
            for k, v in (x.get("delay") or {}).items():
                if k not in ok or not isinstance(v, (int, float)) or v <= 0:
                    P.append("step %d delay: a task drawn, and how much longer it takes" % i)
                else:
                    delay[k] = delay.get(k, 0) + v
            end = max(end, schedule(spec, delay)[1])
    except ValueError:
        return P + ["the tasks' order runs in a circle - a task cannot come after itself"]
    if end > 42:
        P.append("the plan runs %g %ss; a gantt shows at most 42 - show weeks, or the part this slide teaches" % (end, spec.get("unit") or "day"))
    _ids(P, spec.get("steps"), ("mark",), ok)
    _tag_ids(P, spec.get("steps"), ok)
    return P


def check_chart(spec):
    P, S = [], spec.get("series") or []
    if len(S) == 1:
        P.append("1 series: one measured line is the amounts form")
    elif not 2 <= len(S) <= 4:
        P.append("%d series; a chart shows 2 to 4" % len(S))
    ok = {q.get("id") for q in S}
    for q in S:
        _name(P, "series %s" % q.get("id"), q.get("name"))
        _name(P, "series %s short" % q.get("id"), q.get("short"), 1)
        pts = q.get("pts") or []
        if not 2 <= len(pts) <= 24:
            P.append("series %s: 2 to 24 points" % q.get("name"))
        if any(not isinstance(p, (list, tuple)) or len(p) != 2 for p in pts):
            P.append("series %s: each point is [x, y], measured values from the source" % q.get("name"))
    if spec.get("limit"):
        _name(P, "limit", spec["limit"].get("name"), LIMIT["tag"])
    for i, x in enumerate(spec.get("steps") or [], 1):
        g = x.get("gap")
        if g is not None and (not isinstance(g, list) or len(g) != 3 or g[0] not in ok or g[1] not in ok):
            P.append("step %d gap: [series, series, x]" % i)
        if x.get("show") is not None and not (isinstance(x["show"], int) and 0 <= x["show"] <= len(S)):
            P.append("step %d show: how many series, 0 to %d" % (i, len(S)))
    return P


IMAGE = re.compile(r"\.(jpe?g|png|webp)$", re.I)


def check_screen(spec):
    P, K = [], spec.get("callouts") or []
    if not spec.get("img") or not IMAGE.search(str(spec["img"])):
        P.append('"img": the real screenshot or screen photo, a .jpg, .png or .webp in the module\'s assets')
    if not 1 <= len(K) <= 6:
        P.append("%d callouts; a screen has 1 to 6 - one for each thing the slide names" % len(K))
    for i, k in enumerate(K, 1):
        _name(P, "callout %d" % i, k.get("name"))
        _name(P, "callout %d note" % i, k.get("note"), LIMIT["tag"])
        at = k.get("at")
        if not (isinstance(at, list) and len(at) == 2 and all(isinstance(v, (int, float)) and 0 <= v <= 1 for v in at)):
            P.append('callout %d: "at" is [across, down] on the picture, each 0 to 1' % i)
            continue
        for j, o in enumerate(K[:i - 1], 1):
            oa = o.get("at")
            if isinstance(oa, list) and len(oa) == 2 and abs(at[0] - oa[0]) < 0.1 and abs(at[1] - oa[1]) < 0.1:
                P.append("callouts %d and %d are on one spot; one callout a place" % (j, i))
    if spec.get("credit") and len(str(spec["credit"])) > 70:
        P.append('"credit": the photo\'s credit line in 70 characters or less')
    for i, x in enumerate(spec.get("steps") or [], 1):
        for k in ("show", "mark"):
            if x.get(k) is not None and not (isinstance(x[k], int) and 0 <= x[k] <= len(K)):
                P.append("step %d %s: a callout number, 1 to %d" % (i, k, len(K)))
    return P


def check_map(spec):
    P, K, seen = [], spec.get("spots") or [], set()
    slots = MAPS.get(spec.get("map"))
    if not slots:
        return ['"map": one of %s - a ship the kit lacks is drawn once in n2d.js' % ", ".join(MAPS)]
    if not 2 <= len(K) <= 8:
        P.append("%d spots; a map has 2 to 8" % len(K))
    for i, k in enumerate(K, 1):
        w = "spot %d" % i
        if k.get("at") not in slots:
            P.append('%s: "at" is a part of the map - %s' % (w, ", ".join(slots)))
        elif k["at"] in seen:
            P.append('%s: "%s" has a number already; one number a place' % (w, k["at"]))
        else:
            seen.add(k["at"])
        if not k.get("name"):
            P.append('%s: "name" - what the trainee calls it' % w)
        _name(P, w, k.get("name"))
        _name(P, w + " note", k.get("note"), LIMIT["tag"])
        if bool(k.get("img")) == bool(k.get("take")):
            P.append('%s: a real photo ("img" with its "credit" and "box") or the photo still to take ("take"), one of them' % w)
        if k.get("img"):
            if not IMAGE.search(str(k["img"])):
                P.append('%s: "img" is a real photograph, a .jpg, .png or .webp in the module\'s assets' % w)
            if not k.get("credit") or len(str(k["credit"])) > 70:
                P.append('%s: "credit": the photo\'s credit line in 70 characters or less' % w)
            b = k.get("box")
            if not (isinstance(b, list) and len(b) == 4 and all(isinstance(v, (int, float)) and 0 <= v <= 1 for v in b)
                    and b[0] < b[2] and b[1] < b[3]):
                P.append('%s: "box" is [left, top, right, bottom] round the part on the photo, each 0 to 1' % w)
        if k.get("take") and nwords(k["take"]) > LIMIT["read"]:
            P.append('%s: "take" is %d words; at most %d - what the photo shows' % (w, nwords(k["take"]), LIMIT["read"]))
    for i, x in enumerate(spec.get("steps") or [], 1):
        m = x.get("mark")
        if m is not None and not (isinstance(m, int) and 1 <= m <= len(K)):
            P.append("step %d mark: a spot number, 1 to %d" % (i, len(K)))
        if x.get("tag"):
            P.append('step %d "tag": a map says it in the spot\'s "note"' % i)
    return P


def map_photos(spec):
    """-> [(spot name, img)] the real photographs a map shows"""
    if not isinstance(spec, dict) or spec.get("form") != "map":
        return []
    return [(k.get("name") or "", k["img"]) for k in spec.get("spots") or [] if isinstance(k, dict) and k.get("img")]


def map_to_take(spec):
    """-> [(spot name, what the photo shows)] the photographs a map still waits for (PHOTOS_TO_TAKE.md)"""
    if not isinstance(spec, dict) or spec.get("form") != "map":
        return []
    return [(k.get("name") or "", k["take"]) for k in spec.get("spots") or [] if isinstance(k, dict) and k.get("take")]


def check_scene(spec):
    P, name = [], spec.get("scene")
    if name not in SCENES:
        return ['no scene "%s" (%s)' % (name, ", ".join(SCENES))]
    if name == "pump_line":
        for k in ("from", "to"):
            _name(P, k, (spec.get(k) or {}).get("name"))
            if not (spec.get(k) or {}).get("name"):
                P.append('"%s": the tank\'s name and level' % k)
        P += ['pump_line has no part "%s" (%s)' % (p, ", ".join(SCENES[name])) for p in spec.get("parts") or [] if p not in SCENES[name]]
    if name == "crossing":
        for k in ("own", "other"):
            _name(P, k, (spec.get(k) or {}).get("name"))
        P += ["step %d: crossing shows start, bearing, lights or alter" % i for i, x in enumerate(spec.get("steps") or [], 1)
              if (x.get("show") or "start") not in ("start", "bearing", "lights", "alter")]
    if name == "fuel_gas":
        parts = SCENES[name]
        for k, v in (spec.get("names") or {}).items():
            if k not in parts:
                P.append('fuel_gas has no part "%s" (%s)' % (k, ", ".join(parts)))
            _name(P, "name " + k, v)
        P += ["fuel_gas adds only bunker, vent or detector (the tank, its space, the gas valve unit and the engine are always drawn)"
              for p in spec.get("parts") or [] if p not in ("bunker", "vent", "detector")]
        for i, x in enumerate(spec.get("steps") or [], 1):
            if x.get("flow") not in (None, "engine", "bunker", "none"):
                P.append("step %d: flow is engine, bunker or none" % i)
            if x.get("valve") not in (None, "open", "shut"):
                P.append("step %d: valve is open or shut" % i)
            if x.get("leak") not in (None, False, "tcs", "engine"):
                P.append("step %d: a leak is in the tcs or the engine room (or false)" % i)
            P += ['step %d tag names "%s", not drawn' % (i, k) for k in (x.get("tag") or {}) if k not in parts]
    return P


LINE_IS = "a step's line is the slide's own line number, counted from 1 over all its lines in script order - never per block"
SHUFFLED = ("; a slide whose lines are shuffled on purpose (the trainees put them in order) says so: \"order\": \"shuffled\"")


def shuffled(spec):
    """the slide's task is to put things in order: its lines are shuffled on purpose and the steps reveal the right order,
    so neither the line order nor the figure's reading order is checked"""
    return isinstance(spec, dict) and spec.get("order") == "shuffled"


def _line_nums(x):
    ln = x.get("line")
    return [v for v in (ln if isinstance(ln, list) else [ln]) if isinstance(v, int) and not isinstance(v, bool)]


def check_lines(steps, first=True):
    """the slide's lines are lit step by step in their order: line 1 first (an n2d figure arrives with the slide), then
    onward, never back. A custom figure may start on a later line, never going back either (first=False)."""
    P, top = [], None
    for i, x in enumerate(steps or [], 1):
        L = _line_nums(x)
        if not L:
            continue
        if top is None and first and min(L) != 1:
            P.append("step %d lights line %d first: the first step lights line 1 (%s)%s" % (i, min(L), LINE_IS, SHUFFLED))
        elif top is not None and min(L) < top:
            P.append("step %d lights line %d after line %d: the slide's lines are lit in their order, never back - "
                     "the narration follows the slide (%s)%s" % (i, min(L), top, LINE_IS, SHUFFLED))
        top = max(L) if top is None else max(top, max(L))
    return P


ORDER_WORDS = {"path": "from the start of the path to its end", "zones": "left to right", "layers": "from the bottom up",
               "timeline": "in time order", "cycle": "stage by stage round the loop", "tree": "the whole, then each part left to right",
               "matrix": "row by row, top to bottom, left to right", "gantt": "task by task, top to bottom",
               "screen": "callout by callout", "map": "spot by spot, in number order", "chart": "left to right along time", "amounts": "left to right along time",
               "options": "quality by quality", "scene": "in the scene's order"}


def _focus(spec):
    """-> (step -> [(position, what)], counts that only grow) for the form: where in the figure's reading order each step
    looks. A step's furthest place must not come before the furthest place of the step before it."""
    form, steps = spec.get("form"), spec.get("steps") or []

    def keys(x, names):
        out = []
        for k in names:
            v = x.get(k)
            out += list(v.keys()) if isinstance(v, dict) else _refs(v)
        return out
    tags = lambda x: list(x["tag"].keys()) if isinstance(x.get("tag"), dict) else []  # noqa: E731
    if form == "path":
        th, L = spec.get("things") or [], links(spec)
        rank = {t.get("id"): 0 for t in th}
        for _ in th:
            for a, b in L:
                if a in rank and b in rank and rank[b] < rank[a] + 1:
                    rank[b] = rank[a] + 1
        def f(x):
            ids = []
            for k in ("go", "bug", "fail", "cut", "wrong", "mark", "add"):
                for c in _refs(x.get(k)):
                    ids += _chain(c)
            return [((rank[i],), i) for i in ids + tags(x) if i in rank]
        return f, ()
    if form in ("zones", "layers", "timeline", "cycle", "gantt"):
        lst = spec.get({"zones": "zones", "layers": "layers", "timeline": "events", "cycle": "stages", "gantt": "tasks"}[form]) or []
        idx = {q.get("id"): i for i, q in enumerate(lst)}
        names = {"zones": ("bug", "mark"), "layers": ("fail", "mark"), "timeline": ("mark", "gap"), "cycle": ("at", "mark"),
                 "gantt": ("mark", "delay")}[form]
        return (lambda x: [((idx[i],), i) for i in keys(x, names) + tags(x) if i in idx]), \
            {"layers": ("show",), "timeline": ("upto",), "gantt": ("upto",)}.get(form, ())
    if form == "tree":
        pos = {}
        root = spec.get("root") or {}
        pos[root.get("id") or root.get("name")] = (-1,)
        for i, p in enumerate(root.get("parts") or []):
            if isinstance(p, dict):
                pos[p.get("id") or p.get("name")] = (i, 0, 0)
                for j, k in enumerate(p.get("parts") or []):
                    if isinstance(k, dict):
                        pos[k.get("id") or k.get("name")] = (i, 1, j)
        return (lambda x: [(pos[i], i) for i in keys(x, ("mark",)) + tags(x) if i in pos]), ("show",)
    if form == "matrix":
        R, Cc = spec.get("rows") or [], spec.get("cols") or []
        at = {it.get("id"): cell_of(it.get("at"), R, Cc) for it in spec.get("items") or []}

        def f(x):
            out = []
            for k, v in (x.get("move") or {}).items():
                at[k] = cell_of(v, R, Cc)
            for i in keys(x, ("show", "mark", "move")) + tags(x):
                if at.get(i):
                    out.append(((at[i][1], at[i][0]), i))
            if isinstance(x.get("row"), int):
                out.append(((x["row"] - 1, 0), "row %d" % x["row"]))
            if isinstance(x.get("col"), int):
                out.append(((0, x["col"] - 1), "column %d" % x["col"]))
            c = cell_of(x.get("cell"), R, Cc)
            if c:
                out.append(((c[1], c[0]), "that cell"))
            return out
        return f, ()
    if form == "screen":
        return (lambda x: [((x["mark"],), "callout %d" % x["mark"])] if isinstance(x.get("mark"), int) else []), ("show",)
    if form == "map":
        return (lambda x: [((x["mark"],), "spot %d" % x["mark"])] if isinstance(x.get("mark"), int) else []), ()
    if form == "chart":
        return (lambda x: [((x["gap"][2],), "the gap at %s" % x["gap"][2])] if isinstance(x.get("gap"), list) and len(x["gap"]) == 3 else []), ("show", "upto")
    if form == "amounts":
        return (lambda x: [((x["span"][0],), "the change from %s" % x["span"][0])] if isinstance(x.get("span"), list) else []), ("upto",)
    if form == "options":
        return (lambda x: []), ("show",)
    if form == "scene" and spec.get("scene") == "crossing":
        ph = {"start": 0, "bearing": 1, "lights": 2, "alter": 3}
        return (lambda x: [((ph.get(x.get("show") or "start", 0),), x.get("show") or "start")]), ()
    return (lambda x: []), ()


def check_order(spec):
    """a figure's steps walk it in its reading order; a step that goes back says why in "back" """
    P, steps, form = [], spec.get("steps") or [], spec.get("form")
    focus, counts = _focus(spec)
    far, far_what, cnt = None, None, {}
    n = len(spec.get("stages") or [])
    for i, x in enumerate(steps, 1):
        back = isinstance(x.get("back"), str) and x["back"].strip()
        if x.get("back") is not None and not back:
            P.append('step %d "back": why this step goes back, in a few words' % i)
        if back:
            _name(P, "step %d back" % i, x["back"], 10)
        for k in counts:
            v = x.get(k)
            if isinstance(v, (int, float)) and not isinstance(v, bool):
                if k in cnt and v < cnt[k] and not back:
                    P.append('step %d: "%s" %g after %g goes back - a figure is walked %s; put this step in order, or say '
                             'why in "back"%s' % (i, k, v, cnt[k], ORDER_WORDS.get(form, "in order"), SHUFFLED))
                cnt[k] = v
        here = focus(x)
        if not here:
            continue
        pos, what = max(here)
        wrap = form == "cycle" and x.get("at") is not None and far is not None and pos == (0,) and far == (n - 1,)
        if far is not None and min(p for p, _ in here) < far and pos < far and not back and not wrap:
            P.append('step %d goes back to "%s" after "%s" - a figure is walked %s; put this step in order, or say why '
                     'in "back"%s' % (i, what, far_what, ORDER_WORDS.get(form, "in order"), SHUFFLED))
        if back or wrap or far is None or pos >= far:
            far, far_what = pos, what
    return P


def resolve(spec, worlds=None):
    """a slide that draws one of the module's systems ("world": "bridge") gets that system's things and links, then its own"""
    if not isinstance(spec, dict) or not spec.get("world"):
        return spec, []
    w = (worlds or {}).get(spec["world"])
    if not w:
        return spec, ['"world": "%s" is not in the module\'s %s' % (spec["world"], WORLDS_FILE)]
    out = dict(spec)
    out["things"] = list(w.get("things") or []) + list(spec.get("things") or [])
    out["links"] = list(w.get("links") or []) + list(spec.get("links") or [])
    out.pop("world", None)
    return out, []


def check(spec, worlds=None, n_lines=None):
    """-> [problem, ...]; empty when the figure can be drawn as it is"""
    if not isinstance(spec, dict):
        return ["the figure is not a JSON object"]
    spec, P = resolve(spec, worlds)
    form = spec.get("form")
    if form not in FORMS and form != "scene":
        return P + ['no form "%s" (%s, scene)' % (form, ", ".join(FORMS))]
    if not spec.get("say"):
        P.append('"say": the one point this figure makes, in one sentence')
    steps = spec.get("steps") or []
    if not steps:
        P.append("a figure needs at least its arrival step")
    if len(steps) > 7:
        P.append("%d steps; at most 7" % len(steps))
    for i, x in enumerate(steps, 1):
        for ln in ([x.get("line")] if not isinstance(x.get("line"), list) else x["line"]):
            if ln is not None and (not isinstance(ln, int) or ln < 1 or (n_lines and ln > n_lines)):
                P.append("step %d: line %s is not one of the slide's %s lines (%s)" % (i, ln, n_lines or "", LINE_IS))
    _tags(P, steps)
    P += {"path": check_path, "zones": check_zones, "steps": check_steps, "options": check_options,
          "amounts": check_amounts, "layers": check_layers, "timeline": check_timeline, "cycle": check_cycle,
          "tree": check_tree, "matrix": check_matrix, "gantt": check_gantt, "chart": check_chart,
          "screen": check_screen, "map": check_map, "scene": check_scene}[form](spec)
    if spec.get("order") is not None and not shuffled(spec):
        return P + ['"order": "shuffled" is the one order a figure declares - for a slide whose lines the trainees put in order']
    if shuffled(spec):
        return P
    return P + check_lines(steps) + check_order(spec)


STOP_WORDS = set("a an and are as at be by for from has have in into is it its of on or that the then this to was were which with "
                 "you your can may such than so not no one two three".split())
# what a step says about the figure that is not a thing it marks
NOT_THINGS = {"line", "back", "say", "round", "critical", "walls", "sum", "race", "pick", "show", "upto", "span", "row", "col", "cell"}


def stems(text):
    """the words of a text as stems, small words left out: 'Monitors' and 'monitored' meet at 'monitor'"""
    out = set()
    for w in re.findall(r"[a-z0-9]+", str(text or "").lower()):
        if w in STOP_WORDS or len(w) < 2:
            continue
        for end in ("ing", "ed", "es", "s", "ly", "al", "er"):
            if len(w) - len(end) >= 4 and w.endswith(end):
                w = w[:-len(end)]
                break
        out.add(w)
    return out


def _bag(node):
    """every word a figure node shows: its name, its picture's word, what it does, and the same of everything inside it"""
    out = []
    if isinstance(node, dict):
        for k in ("name", "is", "do", "read", "label", "text"):
            if isinstance(node.get(k), str):
                out.append(node[k])
        for v in node.values():
            if isinstance(v, (dict, list)):
                out += _bag(v)
    elif isinstance(node, list):
        for v in node:
            out += _bag(v)
    return out


def _nodes(spec):
    """id (or name) -> the words that node shows, for every node a step can name"""
    found = {}

    def walk(x):
        if isinstance(x, dict):
            for key in ("id", "name"):
                if isinstance(x.get(key), (str, int)) and (key == "id" or "id" not in x):
                    found.setdefault(str(x[key]), []).extend(_bag(x))
            for v in x.values():
                walk(v)
        elif isinstance(x, list):
            for v in x:
                walk(v)
    for k, v in spec.items():
        if k != "steps":
            walk(v)
    return found


def marked_words(spec, step, nodes=None):
    """-> (the things this step marks or tags, as words) - [] when it marks nothing (an arrival, or a figure that only grows).
    A step names a thing by its id in go / mark / at / bug / fail ...; a tag is the amber note on a thing (its words count)."""
    nodes = nodes if nodes is not None else _nodes(spec)
    names, words = [], []
    for key, val in step.items():
        if (key in NOT_THINGS and not (key == "show" and spec.get("form") == "matrix")) or key == "tag":
            continue
        refs = list(val.keys()) if isinstance(val, dict) else _refs(val)
        for r in refs:
            for tid in _chain(r) if isinstance(r, str) else [r]:
                if str(tid) in nodes:
                    names.append(str(tid))
                    words += nodes[str(tid)]
    tag = step.get("tag")
    if isinstance(tag, dict):
        for k, v in tag.items():
            names.append(str(k))
            words += nodes.get(str(k), []) + [str(v)]
    elif isinstance(tag, str):
        words.append(tag)
    K = spec.get("spots") or []
    if spec.get("form") == "map" and isinstance(step.get("mark"), int) and 1 <= step["mark"] <= len(K):
        names.append(str(K[step["mark"] - 1].get("name") or step["mark"]))    # a spot is named by its number
        words += [str(K[step["mark"] - 1].get(k) or "") for k in ("name", "note")]
    if spec.get("form") == "steps":                      # a procedure step is a picture and its action
        words += [str(step.get(k) or "") for k in ("is", "do", "read")]
    return names, words


def agree(spec, built, stops=None):
    """the figure's steps against the slide AS BUILT: built is {line number: its words}, the slide's own [data-i] lines after
    its template put them in parts, a table or a list. -> [problem, ...]. A problem is answered by fixing the line or the
    step; the check has no way to be told the mismatch is meant.
      - a step's line is not one of the built slide's lines
      - the steps light fewer lines than the slide has stops (a line no step names is a stop where the figure stands still),
        or, when the template walks its own stops (data-stops), another number of steps than stops
      - the thing a step marks or tags shares no word (stem) with the line it lights - on a slide of one line only the first
        step is held to it"""
    P = []
    if not isinstance(spec, dict):
        return P
    built = built or {}
    steps, n = spec.get("steps") or [], len(built)
    nodes = _nodes(spec)
    lit, off = set(), []
    for i, x in enumerate(steps, 1):
        L = _line_nums(x)
        off += [(i, ln) for ln in L if ln not in built]
        lit |= {ln for ln in L if ln in built}
        names, words = marked_words(spec, x, nodes)
        if n == 1 and i > 1:                 # a one-line slide: its later steps walk the figure while the one line stays lit, so they name what the line does not
            continue
        if L and all(ln in built for ln in L) and words:
            line_words = set()
            for ln in L:
                line_words |= stems(built[ln])
            if not (line_words & stems(" ".join(words))):
                P.append('step %d marks %s, which shares no word with the line it lights (line %s: "%s") - change the line so '
                         "it names the thing, or the step so it marks the thing the line names"
                         % (i, ", ".join('"%s"' % x for x in dict.fromkeys(names)) or "its tag", "/".join(str(v) for v in L),
                            " ".join(str(built[L[0]]).split())[:60]))
    if off:
        P.append("step%s %s light%s a line the slide as built does not have (it has %s; %s) - after a template change the "
                 "numbers move: point each step at the line it means"
                 % ("" if len(off) == 1 else "s", ", ".join("%d (line %d)" % x for x in off), "s" if len(off) == 1 else "",
                    "%d line%s" % (n, "" if n == 1 else "s") if n else "no numbered lines", LINE_IS))
    unlit = sorted(set(built) - lit)
    if steps and unlit:
        P.append("the slide as built has %d lines to walk, the figure's steps light %d: line%s %s %s lit by no step, so Next stops "
                 "there with the figure standing still - give each line a step (or the step its line)"
                 % (n, len(lit), "" if len(unlit) == 1 else "s", ", ".join(str(v) for v in unlit), "is" if len(unlit) == 1 else "are"))
    if stops and steps and len(steps) != stops:
        P.append("the slide's template walks %d stops, the figure has %d steps - after a template change the counts must "
                 "agree: one step a stop" % (stops, len(steps)))
    return P


def load_worlds(figdir):
    p = os.path.join(figdir, WORLDS_FILE)
    if not os.path.isfile(p):
        return {}
    return json.load(io.open(p, encoding="utf-8"))


def main(argv):
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 2
    path, worlds, n_lines = argv[0], None, None
    if "--worlds" in argv:
        worlds = json.load(io.open(argv[argv.index("--worlds") + 1], encoding="utf-8"))
    else:
        worlds = load_worlds(os.path.dirname(os.path.abspath(path)))
    if "--lines" in argv:
        n_lines = int(argv[argv.index("--lines") + 1])
    P = check(json.load(io.open(path, encoding="utf-8")), worlds, n_lines)
    for p in P:
        print("  - " + p)
    print("PASS" if not P else "REFUSED: %d" % len(P))
    return 0 if not P else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
