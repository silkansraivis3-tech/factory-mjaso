# -*- coding: utf-8 -*-
"""rules - the one rule registry (knowledge/rules.json), read by every judge: the script check (content_script.py), the
Stage 2 page (make_architecture_page.py), the built-deck check (course-module-ux check_slide_mix.py) and the
gold-standard scorecard (gold_standard.py).

About fifteen rules: the nine gates of docs/FACTORY_LAWS.md (must-fix) and a few notes. Each rule owns the finding
codes its checks print; a code no rule owns is refused (`code`). The writer never reads this file - only the findings.

    import rules
    rules.level("t_not_taught")                -> "FAIL"  (a code of a gate)
    rules.level("t_shape_cap")                 -> "NOTE"
    rules.level("g_active_share")              -> None    (scorecard-only)
    rules.gate("t_not_taught")                 -> 4; 0 for a code of a note, or a code the registry does not hold
    rules.rule_of("t_not_taught")              -> "taught_and_assessed"
    rules.limit("t_shape_cap", "max_share")    -> 0.5, read from the one file that holds the number
    rules.below(0.6667, 0.67)                  -> False: a share is compared with its limit in whole percent, as printed

Every number lives in one file: a code's "limits" name where ("theory-rules.json:split.target_active_share"); the
module plan reads the same file. The words the writer sees live in knowledge/page-labels.json under the code.
Standard library only.
"""
from __future__ import annotations

import io
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)
SKILLS = os.path.dirname(SKILL)
REGISTRY = json.load(io.open(os.path.join(SKILL, "knowledge", "rules.json"), encoding="utf-8"))
RULES = REGISTRY["rules"]
GATES = REGISTRY["gates"]
CODES = {}                   # code -> its entry, with its rule's id, severity, gate and family
for _rid, _r in RULES.items():
    for _c, _e in _r["codes"].items():
        CODES[_c] = dict(_e, rule=_rid, severity="scorecard-only" if _e.get("scorecard_only") else _r["severity"],
                         gate=_r.get("gate", 0), family=_e.get("family") or _r.get("family"), says=_e.get("says") or _r["says"],
                         judges=_e.get("judges") or ["script"])
FILES = {
    "theory-rules.json": os.path.join(SKILL, "knowledge", "theory-rules.json"),
    "media-and-tasks.json": os.path.join(SKILL, "knowledge", "media-and-tasks.json"),
    "gold-standard.json": os.path.join(SKILL, "knowledge", "gold-standard.json"),
    "layout-templates.json": os.path.join(SKILLS, "course-module-ui", "knowledge", "layout-templates.json"),
}
LEVEL = {"must-fix": "FAIL", "note": "NOTE", "scorecard-only": None}
EXPERT = "EXPERT"            # kept for callers that still name it; no rule produces it
_cache = {}


def code(c):
    """a finding code's entry; a code no rule owns is refused"""
    if c not in CODES:
        raise KeyError("finding code %r is owned by no rule in knowledge/rules.json - register it or delete it" % c)
    return CODES[c]


rule = code                  # the old name


def rule_of(c):
    return code(c)["rule"]


def gate(c):
    """the gate (1-8) a code is a check of, or 0"""
    return int((CODES.get(c) or {}).get("gate") or 0)


def severity(c, where=None):
    """"must-fix", "note" or "scorecard-only" (`where` is accepted and changes nothing)"""
    return code(c)["severity"]


def level(c, where=None, kept=""):
    """the level the checks print: FAIL (a code of a gate), NOTE, or None (scorecard-only)"""
    return LEVEL[severity(c, where)]


def below(value, lim):
    """a share under its limit, in whole percent as both are printed: 67 % never fails a 67 % limit"""
    return round(100 * value) < round(100 * lim)


def _file(name):
    if name not in _cache:
        _cache[name] = json.load(io.open(FILES[name], encoding="utf-8"))
    return _cache[name]


def limit(c, name):
    """one number of a code: the one its "limits" names ("file.json:path.to.key")"""
    ref = (code(c).get("limits") or {})[name]
    if not isinstance(ref, str) or ":" not in ref:
        return ref
    f, path = ref.split(":", 1)
    v = _file(f)
    for k in path.split("."):
        v = v[k]
    return v


def says(c):
    return code(c)["says"]


def escape_text(script, c):
    """an old script's reason field for a rule (shape_why, visuals_why, active_why ...): read so the script still loads"""
    f = {"t_shape_cap": "shape_why", "t_shape_neighbours": "shape_why", "t_visual_mix": "visuals_why",
         "t_visual_neighbours": "visuals_why", "t_active_share": "active_why"}.get(c)
    return str((script or {}).get(f) or "").strip() if f else ""


def family(name):
    """[code] of one family ("variety": what keeps a module from looking and feeling the same)"""
    return [k for k, e in CODES.items() if e.get("family") == name]


def gold_items():
    """[(item id, its entry)] of the gold standard in the order the scorecard prints them"""
    g = _file("gold-standard.json")["items"]
    return [(k, v) for k, v in g.items() if not k.startswith("_")]
