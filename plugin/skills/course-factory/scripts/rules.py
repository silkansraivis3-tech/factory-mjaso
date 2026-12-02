# -*- coding: utf-8 -*-
"""rules - the one rule registry (knowledge/rules.json), read by every judge: the script check (content_script.py), the
built-deck check (course-module-ux check_slide_mix.py) and the gold-standard scorecard (gold_standard.py).

Only the eight gates of docs/FACTORY_LAWS.md are must-fix. A rule that is one of a gate's checks carries "gate": N;
every other rule is a note (shown, never a stop) or scorecard-only (scored on the built course).

    import rules
    rules.level("t_not_taught")                -> "FAIL"  (a gate's check)
    rules.level("t_shape_cap")                 -> "NOTE"
    rules.level("g_active_share")              -> None    (scorecard-only)
    rules.gate("t_not_taught")                 -> 4; 0 for a rule that is no gate's, or a code the registry does not hold
    rules.limit("t_shape_cap", "max_share")    -> 0.5, read from the one file that holds the number
    rules.says("t_shape_cap")                  -> the rule in one plain sentence

A number lives in one file only: the registry names where (`"limits": {"max_share": "layout-templates.json:shapes.max_share"}`)
when other tools read it too; a number only the judges read lives in the registry itself. The words the writer sees live in
knowledge/page-labels.json under the rule's id. Standard library only.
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
FILES = {
    "theory-rules.json": os.path.join(SKILL, "knowledge", "theory-rules.json"),
    "media-and-tasks.json": os.path.join(SKILL, "knowledge", "media-and-tasks.json"),
    "gold-standard.json": os.path.join(SKILL, "knowledge", "gold-standard.json"),
    "layout-templates.json": os.path.join(SKILLS, "course-module-ui", "knowledge", "layout-templates.json"),
}
LEVEL = {"must-fix": "FAIL", "note": "NOTE", "scorecard-only": None}
EXPERT = "EXPERT"            # kept for callers that still name it; no rule produces it
_cache = {}


def rule(rid):
    if rid not in RULES:
        raise KeyError("rule %r is not in knowledge/rules.json" % rid)
    return RULES[rid]


def gate(rid):
    """the gate (1-8) a code is a check of, or 0"""
    return int((RULES.get(rid) or {}).get("gate") or 0)


def severity(rid, where=None):
    """"must-fix", "note" or "scorecard-only" (`where`, the screen's kind, is accepted and no longer changes it)"""
    return rule(rid)["severity"]


def level(rid, where=None, kept=""):
    """the level the checks print: FAIL (a gate's check), NOTE, or None (scorecard-only)"""
    return LEVEL[severity(rid, where)]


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
    """an old script's reason field for a rule (shape_why, visuals_why, active_why ...): read so the script still loads"""
    f = {"t_shape_cap": "shape_why", "t_shape_neighbours": "shape_why", "t_visual_mix": "visuals_why",
         "t_visual_neighbours": "visuals_why", "t_active_share": "active_why"}.get(rid)
    return str((script or {}).get(f) or "").strip() if f else ""


def family(name):
    """[rule id] of one family ("variety": what keeps a module from looking and feeling the same)"""
    return [k for k, r in RULES.items() if r.get("family") == name]


def gold_items():
    """[(item id, its entry)] of the gold standard in the order the scorecard prints them"""
    g = _file("gold-standard.json")["items"]
    return [(k, v) for k, v in g.items() if not k.startswith("_")]
