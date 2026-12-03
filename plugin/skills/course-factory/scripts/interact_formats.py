# -*- coding: utf-8 -*-
"""interact_formats - the answer formats of the GB_MECH mechanics, read once for everyone.

content_script.py checks them (read_answer), lists their pieces (answer_items) and compile/scripts/interact_pages.py
builds their screens - all from parse() below, so a format is written down in one place. The runtime is
course-task-ux/assets/gb_task.js part 1 (GB_MECH).

Every format is the operator's plain text in the Word review file, one line per item, '*' marks what is right.

    true_false       statement => why                     a true statement marked *; at least 4, both kinds
    critique         claim => right correction* | wrong correction        a wrong claim
                     claim => * | decoy correction                        a right claim ("*" alone = keep it as written)
    calculate        value unit ± tolerance               the first line - what the trainee must work out; the
                                                          tolerance's and the value's decimals are the rounding asked for
                     ! what the device shows              one line each (a display, a gauge, a label)
                     # cell | cell | cell                 the data sheet, the first # line its header
    where_it_sits    part name                            one line: a spot's "name" on the map figure the build sheet
                                                          names ("figure": a map .n2d.json); the trainee taps where it sits
"""
from __future__ import annotations

import base64
import json
import re

TYPES = ("true_false", "critique", "calculate", "where_it_sits")
FRAMED = ()                                             # no mechanic is a page of its own any more
USES = {"true_false": {"answer"}, "critique": {"answer"}, "calculate": {"answer"}, "where_it_sits": {"answer"}}
NUM = r"-?\d+(?:[.,]\d+)?"


def lines_of(text):
    return [x.strip() for x in (text or "").split("\n") if x.strip()]


def starred(line):
    return line.rstrip().endswith("*") or line.lstrip().startswith("*")


def unstar(line):
    return line.strip().strip("*").strip()


def num(s):
    return float(str(s).replace(",", ".").replace("−", "-").strip())


def decimals(s):
    s = str(s).replace(",", ".").strip()
    return len(s.split(".", 1)[1]) if "." in s else 0


def b64(obj):
    """data a page draws from, not readable off the page as words"""
    return base64.b64encode(json.dumps(obj, ensure_ascii=False, separators=(",", ":")).encode("utf-8")).decode("ascii")


def steps(lo, hi, step):
    """every value from lo to hi on the step's grid, as the page rounds them"""
    dec = max(0, decimals(("%.10f" % step).rstrip("0")))
    n0, n1 = int(round(lo / step)), int(round(hi / step))
    return [(round(k * step, dec), dec) for k in range(n0, n1 + 1)]


def parse(m, q):
    """(problems, data, right words, wrong words, items) for a question of a GB_MECH mechanic. data is what the page is
    built from; right / wrong feed the 'taught before it is asked' check; items are the pieces the built page must show
    with data-script-field="answer" (check_script_match.py)."""
    sid, ls, probs = q.get("id"), lines_of(q.get("answer")), []
    f = globals().get("_" + m) if m in TYPES else None
    if not f:
        return ["%s: unknown way of answering %r" % (sid, m)], {}, [], [], []
    return f(sid, ls, q, probs)


def _true_false(sid, ls, q, probs):
    cards = []
    for ln in ls:
        st, _, why = ln.partition("=>")
        cards.append({"text": unstar(st), "true": starred(st), "why": why.strip()})
    if len(cards) < 4 or not any(c["true"] for c in cards) or all(c["true"] for c in cards):
        probs.append("%s: 'true or false' needs at least four statements, one per line - the true ones marked *, and at least one "
                     "of each (statement => why)" % sid)
    items = [c["text"] for c in cards] + [c["why"] for c in cards if c["why"]]
    return probs, {"cards": cards}, [c["text"] for c in cards], [], items


def _critique(sid, ls, q, probs):
    claims = []
    for ln in ls:
        claim, sep, rest = ln.partition("=>")
        if not sep:
            probs.append("%s: each claim is written as: claim => right correction* | wrong correction - or, for a claim that is right, "
                         "claim => * | a decoy correction" % sid)
            continue
        opts = [o.strip() for o in rest.split("|") if o.strip()]
        good = [o for o in opts if starred(o)]
        if len(good) != 1 or len(opts) < 2:
            probs.append("%s: \"%s\" needs two or more choices after =>, exactly one marked *" % (sid, claim.strip()))
            continue
        claims.append({"text": claim.strip(), "opts": [unstar(o) for o in opts], "right": opts.index(good[0])})
    keep = [c for c in claims if not c["opts"][c["right"]]]
    if len(claims) < 3 or not keep or len(keep) == len(claims):
        probs.append("%s: 'check a colleague' needs at least three claims - at least one right as written (=> * | ...) and at least "
                     "one wrong" % sid)
    # the tablet adds "keep it as written" to every claim; a claim with fewer choices than the others would say which claims
    # are right, so every claim shows the same number: a wrong one "fix* | wrong", a right one "* | decoy | decoy"
    shown = sorted({len([o for o in c["opts"] if o]) + 1 for c in claims})
    if len(shown) > 1:
        probs.append("%s: every claim must offer the same number of choices, or the number gives the answer away - write a wrong "
                     "claim as 'claim => right correction* | wrong correction' and a right one as 'claim => * | decoy | decoy' "
                     "(now %s choices)" % (sid, " / ".join(str(n) for n in shown)))
    right = [c["opts"][c["right"]] for c in claims if c["opts"][c["right"]]] + [c["text"] for c in keep]
    wrong = [c["text"] for c in claims if c not in keep]
    items = [c["text"] for c in claims] + [o for c in claims for o in c["opts"] if o]
    return probs, {"claims": claims}, right, wrong, items


VALUE = re.compile(r"^\s*(%s)\s*(.*?)\s*(?:±|\+/-)\s*(%s)\s*$" % (NUM, NUM))


def _calculate(sid, ls, q, probs):
    m = VALUE.match(ls[0]) if ls else None
    if not m:
        probs.append("%s: 'work it out' starts with the answer as one line: value unit ± tolerance (e.g. 0.84 %% vol ± 0.02)" % sid)
        return probs, {}, [], [], []
    v, unit, tol = num(m.group(1)), m.group(2).strip(), num(m.group(3))
    reads = [x.lstrip("!").strip() for x in ls[1:] if x.startswith("!")]
    rows = [[c.strip() for c in x.lstrip("#").split("|")] for x in ls[1:] if x.startswith("#")]
    if not reads and not rows:
        probs.append("%s: 'work it out' needs what the trainee works from - lines starting ! (what a device shows) or # (the data sheet)" % sid)
    if rows and len({len(r) for r in rows}) > 1:
        probs.append("%s: every data sheet line (#) needs the same number of cells" % sid)
    dec = max(decimals(m.group(1)), decimals(m.group(3)))
    items = reads + [c for r in rows for c in r]
    return probs, {"value": v, "unit": unit, "tol": tol, "dec": dec, "reads": reads, "rows": rows}, ["%s %s" % (m.group(1), unit)], [], items


def _where_it_sits(sid, ls, q, probs):
    if len(ls) != 1:
        probs.append("%s: 'tap where it sits' names one part, as its map figure names it (a spot's \"name\"), on one line" % sid)
        return probs, {}, [], [], []
    part = unstar(ls[0])
    return probs, {"part": part}, [part], [], [part]
