#!/usr/bin/env python3
"""kit2d_to_n2d.py - turn an old 2D kit figure (`*.kit2d.json`, placed parts with x/y) into an n2d starter (`*.n2d.json`,
words and data only, SPEC.md). The 2D kit is gone; a course that still names a `.kit2d.json` figure converts it once.

The conversion keeps the words, the order and the slide lines, and picks the n2d form from the figure's main part:
matrix -> matrix, events -> timeline, cycle -> cycle, pyramid / nest -> layers, compartments -> zones, track -> steps,
compare / pairs -> options, chart / curve / bars -> amounts or chart, boxes and arrows -> path. What n2d draws
differently (a state a step moved, a picture for a box) is listed in "_todo"; the writer finishes it, then the build's
n2d check says what is still over a form's limits.

    python kit2d_to_n2d.py figures/M01/s05.kit2d.json        writes figures/M01/s05.n2d.json beside it (never over one)
    python kit2d_to_n2d.py --all course/working_claude/figures   every .kit2d.json under the folder
    python kit2d_to_n2d.py --dry ...                          prints the starters, writes nothing
"""
from __future__ import annotations

import io
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
THINGS = json.load(io.open(os.path.join(HERE, "..", "things.json"), encoding="utf-8"))
ORDER = ("matrix", "events", "cycle", "pyramid", "nest", "compartments", "track", "compare", "pairs",
         "chart", "bars", "curve", "node", "person", "email", "callout")


def words(x, most=3):
    """a name cut to what n2d reads from the back of the room; a {"pick": .., "of": [..]} keeps its first line"""
    if isinstance(x, dict):
        x = (x.get("of") or [""])[0]
    w = str(x or "").replace("\n", " ").split()
    return " ".join(w[:most])


def picture(*texts):
    """the library picture the words name, or None: an alias or a name found as a whole word"""
    t = " ".join(str(x or "") for x in texts).lower()
    for k in sorted(THINGS["alias"], key=len, reverse=True):
        if re.search(r"\b%s\b" % re.escape(k), t):
            return THINGS["alias"][k]
    for k in THINGS["names"]:
        if re.search(r"\b%ss?\b" % re.escape(k), t):
            return k
    return None


def ident(text, used):
    base = re.sub(r"[^a-z0-9]+", "", str(text).lower())[:6] or "t"
    k, n = base, 2
    while k in used:
        k, n = "%s%d" % (base, n), n + 1
    used.add(k)
    return k


def main_part(parts):
    types = [p.get("type") for p in parts]
    return next((t for t in ORDER if t in types), types[0] if types else None)


def lines_of(steps):
    out, last = [], 1
    for i, s in enumerate(steps, 1):
        ln = s.get("line", last)
        out.append(ln if isinstance(ln, (int, list)) else last)
        last = ln if isinstance(ln, int) else last
    return out


def clock(m):
    try:
        m = int(round(float(m)))
        return "%02d:%02d" % (m // 60 % 24, m % 60)
    except (TypeError, ValueError):
        return str(m)


def convert(k2):
    parts = [p for p in k2.get("parts") or [] if isinstance(p, dict)]
    steps = [s for s in k2.get("steps") or [] if isinstance(s, dict)]
    kind = main_part(parts)
    P = [p for p in parts if p.get("type") == kind]
    p = P[0] if P else {}
    ln = lines_of(steps) or [1]
    todo = ["converted from %s (%s); check each step does what the slide line says" % (k2.get("_src", "a kit2d figure"), kind)]
    out = {"form": None, "say": str(k2.get("label") or "").split(";")[0].strip()}
    n = len(ln)

    if kind == "matrix":
        rows, cols = p.get("rows") or [], p.get("cols") or []
        final = dict(k2.get("state") or {})
        for s in steps:
            final.update(s.get("set") or {})
        at = lambda v: final.get(v[1:], 0) if isinstance(v, str) and v.startswith("@") else v
        items = []
        for it in p.get("items") or []:
            c, r = int(round(float(at(it.get("c", 0)) or 0))), int(round(float(at(it.get("r", 0)) or 0)))
            items.append({"id": "i%d" % (len(items) + 1), "name": words(it.get("name") or (rows[r] if r < len(rows) else "")),
                          "at": [int(c) + 1, int(r) + 1]})
        out.update(form="matrix", x=words(p.get("xlabel") or ""), y=words(p.get("ylabel") or ""), heat=bool(p.get("heat")),
                   cols=[words(c, 2) for c in cols], rows=[words(r, 2) for r in rows])
        if items:
            out["items"] = items[:8]
        out["steps"] = [{"line": ln[i]} for i in range(n)]
        if items:
            todo.append("the old steps moved items between columns; here each item sits where it ends - add \"show\" / \"move\" per step")
    elif kind == "events":
        ev = p.get("events") or []
        ev = sorted(ev, key=lambda e: float(e["at"]) if re.match(r"^-?\d+(\.\d+)?$", str(e.get("at"))) else 0)
        out.update(form="timeline", events=[{"id": "e%d" % (i + 1), "at": clock(e.get("at")) if p.get("clock") else str(e.get("at")),
                                             "name": words(e.get("label"), 3)} for i, e in enumerate(ev)])
        out["steps"] = [{"line": ln[i], "upto": min(len(ev), i + 1 + max(0, len(ev) - n))} for i in range(n)]
    elif kind == "cycle":
        st = p.get("stages") or []
        used = set()
        out.update(form="cycle", stages=[dict({"id": ident(s.get("name"), used), "name": words(s.get("name"))},
                                              **({"is": picture(s.get("name"), s.get("sub"))} if picture(s.get("name"), s.get("sub")) else {}))
                                         for s in st])
        if (p.get("center") or {}).get("text"):
            out["centre"] = words(p["center"]["text"])
        ids = [s["id"] for s in out["stages"]]
        out["steps"] = [dict({"line": ln[i]}, **({"at": ids[i]} if i < len(ids) else {"round": True})) for i in range(n)]
    elif kind in ("pyramid", "nest"):
        lv = p.get("levels") or []
        lv = list(reversed(lv)) if kind == "pyramid" else lv          # n2d layers are written from the bottom up
        used = set()
        out.update(form="layers", layers=[dict({"id": ident(x.get("name") or x.get("text"), used),
                                                "name": words(x.get("name") or x.get("text"))},
                                               **({"note": words(x.get("sub"), 4)} if x.get("sub") else {})) for x in lv])
        out["steps"] = [{"line": ln[i], "show": min(len(lv), i + 1 + max(0, len(lv) - n))} for i in range(n)]
    elif kind == "compartments":
        used = set()
        zones = []
        for r in (p.get("rooms") or [])[:4]:
            z = {"id": ident(r.get("text"), used), "name": words(r.get("text")), "things": []}
            pic = picture(r.get("text"), r.get("sub"))
            if pic:
                z["things"].append({"is": pic, "name": words(r.get("sub") or r.get("text"))})
            zones.append(z)
        out.update(form="zones", hull=True, zones=zones)
        if p.get("wall"):
            out["wall"] = words(p["wall"], 2)
        out["steps"] = [{"line": ln[i]} for i in range(n)]
        todo.append("say which step raises the walls (\"walls\": true) and where malware starts (\"bug\": zone id)")
    elif kind == "track":
        st = p.get("steps") or []
        acts = []
        for i, s in enumerate(st):
            pic = picture(s.get("text"))
            acts.append(dict({"line": ln[min(i, n - 1)], "do": words(s.get("text"), 4)}, **({"is": pic} if pic else {})))
        out.update(form="steps", steps=acts)
        if any("is" not in a for a in acts):
            todo.append("each action needs \"is\", a picture from n2d/things.json")
    elif kind in ("compare", "pairs"):
        if kind == "compare":
            cols = p.get("cols") or []
            names = [words(c.get("title")) for c in cols]
            quals = []
            for r in (p.get("rows") or [])[:3]:
                cells = r.get("cells") or []
                marks = r.get("marks") or []
                vals = [3 if (marks[i] if i < len(marks) else None) == 1 else 0 if (marks[i] if i < len(marks) else None) == 0 else 1
                        for i in range(len(names))]
                quals.append({"name": words(cells[0] if cells else "", 3), "values": vals,
                              "words": [words(c, 2) for c in (cells[1:] if len(cells) > len(names) else cells)][:len(names)]})
        else:
            heads = p.get("heads") or ["Don't", "Do"]
            names = [words(h) for h in heads]
            quals = [{"name": "Rule %d" % (i + 1), "values": [0, 3], "words": [words(a, 2), words(b, 2)]}
                     for i, (a, b) in enumerate((p.get("rows") or [])[:3])]
        opts = []
        for nm in names[:3]:
            pic = picture(nm)
            opts.append(dict({"name": nm}, **({"is": pic} if pic else {})))
        out.update(form="options", options=opts, qualities=quals)
        out["steps"] = [{"line": ln[i], "show": min(len(quals), i + 1)} for i in range(n)]
        todo.append("options rate 0-3 per quality: check each value against the slide's words")
    elif kind in ("chart", "curve", "bars"):
        curves = [x for x in parts if x.get("type") == "curve" and x.get("pts")]
        chart = next((x for x in parts if x.get("type") == "chart"), {})
        xa, ya = chart.get("xaxis") or {}, chart.get("yaxis") or {}
        if curves:
            series = [{"id": "c%d" % (i + 1), "name": words(c.get("label") or "Series %d" % (i + 1)),
                       "pts": [[a, b] for a, b in c["pts"]]} for i, c in enumerate(curves[:4])]
        else:
            items = (next((x for x in parts if x.get("type") == "bars"), {}).get("items")) or []
            series = [{"id": "c1", "name": "Value", "pts": [[i + 1, it.get("value", 0)] for i, it in enumerate(items)]}]
            todo.append("bars: n2d has no bar form - the values became a line over their order; name the axis or choose options")
        out.update(form="chart" if len(series) > 1 else "amounts",
                   x={"name": words(xa.get("label") or "x"), **({"unit": xa["unit"]} if xa.get("unit") else {})},
                   y={"name": words(ya.get("label") or "y"), **({"unit": ya["unit"]} if ya.get("unit") else {})},
                   series=series)
        if len(series) > 1:
            out["steps"] = [{"line": ln[i], "show": min(len(series), i + 1)} for i in range(n)]
        else:
            xs = [q[0] for q in series[0]["pts"]] or [0]
            out["steps"] = [{"line": ln[i], "upto": xs[min(len(xs) - 1, (i + 1) * len(xs) // n - 1)]} for i in range(n)]
    else:                                                              # boxes and arrows, people, a mail: a path
        nodes = [x for x in parts if x.get("type") in ("node", "person", "email")]
        used, things, idmap = set(), [], {}
        for x in nodes[:7]:
            text = x.get("text") or x.get("name") or x.get("subject") or x.get("role") or x.get("type")
            tid = ident(x.get("id") or text, used)
            idmap[x.get("id")] = tid
            pic = "person" if x.get("type") == "person" else "document" if x.get("type") == "email" else \
                "decision" if x.get("kind") == "decision" else picture(text, x.get("sub"))
            things.append(dict({"id": tid, "name": words(text)}, **({"is": pic} if pic else {})))
        arrows = {a.get("id"): a for a in parts if a.get("type") == "arrow"}
        links = ["%s>%s" % (idmap[a["from"]], idmap[a["to"]]) + (":" + words(a["label"], 2) if a.get("label") else "")
                 for a in arrows.values() if a.get("from") in idmap and a.get("to") in idmap]
        out.update(form="path", things=things, links=links)
        tok = next((x for x in parts if x.get("type") == "token"), None)
        route = [arrows[r] for r in (tok or {}).get("route") or [] if r in arrows and arrows[r].get("from") in idmap and arrows[r].get("to") in idmap]
        out["steps"] = []
        for i in range(n):
            s = {"line": ln[i]}
            if route and i < len(route):
                s["go"] = "%s>%s" % (idmap[route[i]["from"]], idmap[route[i]["to"]])
            out["steps"].append(s)
        if any("is" not in t for t in things):
            todo.append("things with no \"is\": name a picture from n2d/things.json (or add one) - never a box")
        if not links:
            todo.append("no arrows joined these things: write \"links\" as chains a>b>c, or choose another form")
        if len(nodes) > 7:
            todo.append("%d boxes; a path holds 7 - keep the part this slide teaches" % len(nodes))
    out = {k: v for k, v in out.items() if v not in (None, "", [], {})}
    out["_todo"] = todo
    return out


def convert_file(path, dry=False):
    k2 = json.load(io.open(path, encoding="utf-8"))
    k2["_src"] = os.path.basename(path)
    spec = convert(k2)
    dst = path[: -len(".kit2d.json")] + ".n2d.json"
    if dry:
        print(json.dumps(spec, ensure_ascii=False, indent=1))
        return dst, spec, False
    if os.path.exists(dst):
        return dst, spec, False
    with io.open(dst, "w", encoding="utf-8") as f:
        json.dump(spec, f, ensure_ascii=False, indent=1)
        f.write("\n")
    return dst, spec, True


def main(argv):
    dry = "--dry" in argv
    args = [a for a in argv if a != "--dry"]
    files = []
    if args and args[0] == "--all":
        for d, _, fs in os.walk(args[1]):
            files += [os.path.join(d, f) for f in fs if f.endswith(".kit2d.json")]
    else:
        files = args
    if not files:
        print(__doc__)
        return 2
    for f in sorted(files):
        dst, spec, wrote = convert_file(f, dry)
        print("%s %s -> %s (%s)" % ("wrote" if wrote else "kept " if not dry else "dry  ", f, os.path.basename(dst), spec.get("form")))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
