# -*- coding: utf-8 -*-
"""rules - the one rule registry (knowledge/rules.json), read by every judge: the script check (content_script.py), the
built-deck check (course-module-ux check_slide_mix.py) and the gold-standard scorecard (gold_standard.py).

    import rules
    rules.level("t_shape_cap")                    -> "FAIL" | "NOTE" (the rule's severity as the checks print it)
    rules.level("t_level_below", "self-check")    -> a rule whose severity depends on where it is found
    rules.level("t_shape_cap", kept="...")        -> "EXPERT" when the rule's exception is the expert's and a reason is given
    rules.limit("t_shape_cap", "max_share")       -> 0.5, read from the one file that holds the number
    rules.says("t_shape_cap")                     -> the rule in one plain sentence
    rules.escape_text(script, "t_shape_cap")      -> the writer's old reason field, now an item for the expert's list

A number lives in one file only. The registry names where (`"limits": {"max_share": "layout-templates.json:shapes.max_share"}`)
when other tools read it too (the skeleton, the compiler); a number only the judges read lives in the registry itself.
The words the writer sees live in knowledge/page-labels.json under the rule's id, in the operator's language.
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
RULES = {k: v for k, v in REGISTRY["rules"].items() if not k.startswith("_")}
FILES = {
    "theory-rules.json": os.path.join(SKILL, "knowledge", "theory-rules.json"),
    "media-and-tasks.json": os.path.join(SKILL, "knowledge", "media-and-tasks.json"),
    "gold-standard.json": os.path.join(SKILL, "knowledge", "gold-standard.json"),
    "layout-templates.json": os.path.join(SKILLS, "course-module-ui", "knowledge", "layout-templates.json"),
}
LEVEL = {"must-fix": "FAIL", "note": "NOTE", "scorecard-only": None}
EXPERT = "EXPERT"            # an exception the course expert signs off on the review page, never the writer alone
_cache = {}


def rule(rid):
    if rid not in RULES:
        raise KeyError("rule %r is not in knowledge/rules.json" % rid)
    return RULES[rid]


def severity(rid, where=None):
    """"must-fix", "note" or "scorecard-only"; `where` picks a severity that depends on the place (the screen's kind)"""
    r = rule(rid)
    by = r.get("severity_by") or {}
    return by.get(where) or r["severity"]


def level(rid, where=None, kept=""):
    """the level the checks print: FAIL (must-fix), NOTE, or EXPERT - a must-fix whose exception is the expert's, with the
    writer's reason given (`kept`): it waits on the expert's sign-off list instead of stopping the writer"""
    lv = LEVEL[severity(rid, where)]
    if str(kept or "").strip() and rule(rid).get("exception") == "expert":
        return EXPERT
    return lv


def _file(name):
    if name not in _cache:
        _cache[name] = json.load(io.open(FILES[name], encoding="utf-8"))
    return _cache[name]


def limit(rid, name):
    """one number of a rule: the registry's own, or the one its "limits" names ("file.json:path.to.key")"""
    ref = (rule(rid).get("limits") or {})[name]
    if not isinstance(ref, str) or ":" not in ref:
        return ref
    f, path = ref.split(":", 1)
    v = _file(f)
    for k in path.split("."):
        v = v[k]
    return v


def says(rid):
    return rule(rid)["says"]


def escape_text(script, rid):
    """the writer's reason in the old escape field of this rule (shape_why, visuals_why ...), or "". It no longer clears the
    rule: it goes on the expert's list with the finding"""
    f = rule(rid).get("escape")
    return str((script or {}).get(f) or "").strip() if f else ""


def family(name):
    """[rule id] of one family ("variety": what keeps a module from looking and feeling the same)"""
    return [k for k, r in RULES.items() if r.get("family") == name]


def gold_items():
    """[(item id, its entry)] of the gold standard in the order the scorecard prints them"""
    g = _file("gold-standard.json")["items"]
    return [(k, v) for k, v in g.items() if not k.startswith("_")]
