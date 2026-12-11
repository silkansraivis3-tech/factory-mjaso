#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""The Bloom map - what level the course asks for, what level its tasks reach, and how to lift them (L48).

    bloom_map.py --course <course>                the whole course, from the architecture (Stage 2)
    bloom_map.py --course <course> --module 1     one module, from its content script (Stage 3)

WHY THIS EXISTS (owner, 2026-10-15)
"My main task is to level up pedagogy - bloom taxonomy needs to be on higher level. That's why we
have tablets." On paper and in Google Classroom almost every task was Remember. The tablet lets a
trainee operate a panel, find a hazard, decide and justify. Until 2.25.0 nothing in the factory
measured it. This reads:
  * each ILO's level from its verb (knowledge/bloom.json - en whole words, lv and ru stems; the
    highest verb that leads a clause), or the level written on it ("bloom": 3);
  * each task's level from how the trainee answers it (its mechanic), or the level its author
    stated ("bloom": 4, "bloom_why": "...");
and says, in the operator's language: where the course is now, every task below its ILO, and which
tablet task types would lift it. Every finding is a SUGGESTION in 2.25.0 - it never blocks.

WHAT IS LIFTED (2.140.0, knowledge/bloom.json "rules" - the Instructor-Led Course Design Framework's seven rules)
The TASK, up to the level its outcome asks for - never the outcome. The job sets the level; a higher level is not a
better outcome; what must be known by heart stays at Remember; there is no target share of higher-level outcomes. The
module map also says when no practice moment reaches a Sub-ILO's level before it is checked (rule B5).

THE VERB OF AN OUTCOME WE WRITE (2.141.0, knowledge/bloom.json "verb_guide" - the Bloom Verb Guide for Course Developers)
The course map says three more things about a Sub-ILO written in English, where the operator approves it: it opens
with a verb to avoid or replace (b_verb_avoid: discuss, demonstrate knowledge of, assess ...), with what to write
instead; its verb sits at two levels and the list leaves it out (b_depends: select, check - with the guide's question
that tells them apart); or it is an action of the hands or the team and needs no Bloom level at all (b_action: dons,
orders, challenges - Bloom covers thinking only). A Main ILO is never asked to change.

The same results are drawn on the Stage 2 architecture page (make_architecture_page.py) and on each
Stage 3 review page (content_script.py render). The judgement a list cannot make is in bloom/GUIDE.md.
Standard library only.
"""
from __future__ import annotations

import argparse
import html
import io
import json
import os
import re
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)
_k = lambda n: json.load(io.open(os.path.join(SKILL, "knowledge", n), encoding="utf-8"))
B, LABELS, MEDIA = _k("bloom.json"), _k("page-labels.json"), _k("media-and-tasks.json")
LEVELS = {int(k): v for k, v in B["levels"].items()}
VG = B["verb_guide"]
# the verbs that sit at two levels and are left out of the English list on purpose: select, check, prepare
_TWO_LEVEL = [k for k in VG["depends"] if not k.startswith("_") and not any(k in v for n, v in B["verbs"]["en"].items() if not n.startswith("_"))]
APPLY = B["apply_level"]
TASK_KINDS = ("self-check", "module-check", "final")


# ------------------------------------------------------------------ words
def T(lang, key, **kw):
    s = LABELS.get(lang, {}).get(key) or LABELS["en"].get(key) or key
    return s.format(**kw) if kw else s


def lang_code(language, default="en"):
    """'Latvian' -> 'lv'; a code passes through."""
    if language in B["verbs"]:
        return language
    return LABELS["course_language_codes"].get(language or "", default)


def level_name(n, lang="en"):
    return (LEVELS.get(n) or {}).get(lang) or (LEVELS.get(n) or {}).get("en") or "?"


def mech_label(m, lang="en"):
    x = MEDIA["mechanics"].get(m) or {}
    return x.get(lang) or x.get("en") or str(m)


# ------------------------------------------------------------------ the level of an ILO
def _en_forms(w):
    """identify -> identifies, identified, identifying; plan -> planned, planning; describe -> describing."""
    head, _, tail = w.partition(" ")
    f = {head, head + "s", head + "es", head + "d", head + "ed", head + "ing"}
    if head.endswith("y") and len(head) > 2 and head[-2] not in "aeiou":
        f |= {head[:-1] + "ies", head[:-1] + "ied"}
    if head.endswith("e"):
        f.add(head[:-1] + "ing")
    if len(head) <= 4 and head[-1] not in "aeiouwy" and head[-2] in "aeiou":
        f |= {head + head[-1] + "ed", head + head[-1] + "ing"}
    return [x + ((" " + tail) if tail else "") for x in f]


_PAT = {}


def _patterns(lang):
    """[(compiled regex, level, weak, the word as written in the list)], longest first."""
    if lang in _PAT:
        return _PAT[lang]
    out = []
    for src, weak in ((B["verbs"].get(lang, {}), False), (B["weak"].get(lang, {}), True)):
        for lvl, words in src.items():
            if lvl.startswith("_"):
                continue
            for w in words:
                w = w.strip().lower()
                if w.endswith("$"):                       # a whole word only: lv 'veic$' is not 'veicināt'
                    w = w[:-1]
                    rx = r"(?<!\w)%s(?!\w)" % re.escape(w).replace(r"\ ", r"\s+")
                elif lang == "en":
                    rx = r"(?<!\w)(?:%s)(?!\w)" % "|".join(re.escape(x).replace(r"\ ", r"\s+") for x in _en_forms(w))
                else:
                    rx = r"(?<!\w)%s\w*" % re.escape(w).replace(r"\ ", r"\s+")
                out.append((re.compile(rx), int(lvl), weak, w))
    out.sort(key=lambda p: -len(p[3]))
    _PAT[lang] = out
    return out


def ilo_level(text, lang="en"):
    """{"level": 1-6 or None, "verb", "weak", "verbs": [(verb, level, weak), ...]} - the highest verb that leads a clause."""
    lang = lang_code(lang)
    if lang not in B["verbs"]:
        lang = "en"
    low = (text or "").lower()
    if lang == "en" and opens_with(text, _TWO_LEVEL):
        # 2.142.0 - "Selects the PPE for a named cargo" was read as Remember, from 'named': an outcome that OPENS with a
        # verb left out of the list on purpose (select, check, prepare) is not read from a later word - it is asked
        return {"level": None, "verb": "", "weak": False, "verbs": []}
    hits, taken = [], set()
    for rx, lvl, weak, w in _patterns(lang):
        for m in rx.finditer(low):
            span = set(range(m.start(), m.end()))
            if span & taken:
                continue
            taken |= span
            hits.append((m.start(), lvl, weak, m.group(0)))
    if not hits:
        return {"level": None, "verb": "", "weak": False, "verbs": []}
    hits.sort()
    leads = set(B["lead_words"].get(lang, [])) | set(B["lead_words"]["en"][:2])

    def leading(pos):
        if pos > 1 and low[pos - 1] in "-–—" and low[pos - 2].isalnum():
            return False                      # "pre-planned", "well-designed": part of a word, not a clause of its own
        before = low[:pos].rstrip()
        if not before or before[-1] in ",;:(•-–—" or re.search(r"(?:^|\s)\d+(?:\.\d+)*[.)]?$", before):
            return True
        last = re.split(r"\s+", before)[-1]
        return last in leads

    # A topic list ("CT circuits - voltages and currents produced, ...") has no verb of its own: an '-ed' word deep in
    # it describes a noun, so the first word found leads only when it opens a clause or is not such a participle
    first = [hits[0]] if leading(hits[0][0]) or not (lang == "en" and hits[0][3].endswith("ed")) else []
    lead = first + [h for h in hits[1:] if leading(h[0])]
    if not lead:
        return {"level": None, "verb": "", "weak": False, "verbs": []}
    strong = [h for h in lead if not h[2]]
    top = max(strong or lead, key=lambda h: h[1])
    return {"level": top[1], "verb": top[3], "weak": not strong, "verbs": [(h[3], h[1], h[2]) for h in lead]}


# ------------------------------------------------------------------ the verb of an outcome we write (the Bloom Verb Guide)
def opens_with(text, words):
    """The entry of `words` an English outcome OPENS with, the longest first - "2.1 Dons ...", "To call out ...",
    "Is familiar with ..." for the entry "be familiar with" - or "". Only the opening is read: a word deeper in the
    sentence may be a noun, and nothing is guessed."""
    low = (text or "").lower()
    for w in sorted({x.strip().lower() for x in words if x and x.strip()}, key=lambda x: -len(x)):
        if w.startswith("be "):
            body = r"(?:is|are|be)\s+" + re.escape(w[3:]).replace(r"\ ", r"\s+")
        else:
            body = "(?:%s)" % "|".join(re.escape(x).replace(r"\ ", r"\s+") for x in _en_forms(w))
        if re.match(r"[\W\d]*(?:to\s+)?" + body + r"(?!\w)", low):
            return w
    return ""


def avoided(text):
    """{"verb", "problem", "instead", "observable"} when an English outcome opens with a verb the guide says to avoid or to
    replace (verb_guide "avoid"), else None. 'demonstrate knowledge of' wins over 'demonstrate'. observable False: no
    assessor can see it happen (the guideline's C2); True: it can be watched and is only better written otherwise."""
    rows = list(VG["avoid"]["rows"]) + list(VG["avoid"]["replace"])
    v = opens_with(text, [w for r in rows for w in r["verbs"]])
    for r in rows:
        if v and v in r["verbs"]:
            return {"verb": v, "problem": r["problem"], "instead": r["instead"], "observable": r.get("observable", True)}
    return None


def unread(n, s, lang):
    """The finding for a Sub-ILO whose level the verb list does not give. In English: a verb that sits at two levels gets
    the guide's question (b_depends); an action of the hands or the team needs no Bloom level (b_action - Bloom covers
    thinking only). Otherwise, as before, it is judged and shown (b_unknown)."""
    if s.get("lang") == "en":
        d = opens_with(s["text"], [k for k in VG["depends"] if not k.startswith("_")])
        if d:
            x = VG["depends"][d]
            return ("b_depends", {"m": n, "s": s["id"], "verb": d, "low": level_name(x["low"], lang),
                                  "high": level_name(x["high"], lang), "how": x["how"]})
        import activity_formats as af                  # here, not at the top: activity_formats reads this file
        for x in VG["actions"]["sessions"].values():
            a = opens_with(s["text"], af.action_verbs(x["task_type"]))
            if a:
                return ("b_action", {"m": n, "s": s["id"], "verb": a, "kind": x["outcome"]})
    return ("b_unknown", {"m": n, "s": s["id"]})


# ------------------------------------------------------------------ the level of a task
def task_level(mechanic, stated=None):
    m = B["mechanics"].get(mechanic) or B["mechanics"]["single_choice"]
    out = {"typical": m["typical"], "ceiling": m["ceiling"], "stated": False, "over": False, "level": m["typical"]}
    try:
        s = int(stated) if stated not in (None, "") else None
    except (TypeError, ValueError):
        s = None
    if s and 1 <= s <= 6:
        out.update(level=s, stated=True, over=s > m["ceiling"])
    return out


PART_LABEL = re.compile(r"^\s*part\s+[ab]\b[.:]?\s*", re.I)


def _kind_id(text):
    t = str(text or "").strip().lower()
    for k, v in MEDIA["visual_kinds"].items():
        if not k.startswith("_") and (t == k or t in [str(v.get(lg) or "").lower() for lg in ("en", "lv", "ru")]):
            return k
    return t


def reach(q, mechanic=None):
    """(level, how) - the highest level the question CAN reach, read from how its fields are filled (bloom.json mechanics
    "_reach"): "plain" a bare ask, "situation" a case to work from, "situation_scene" that case on a real scene"""
    M = B["mechanics"]
    m = M.get(mechanic or q.get("mechanic") or "single_choice") or M["single_choice"]
    own = m.get("reach") or {}
    words = len(PART_LABEL.sub("", str(q.get("question") or "")).split())
    situation = words >= B["reach_case"]["situation_words"]
    scene = situation and _kind_id(q.get("visual_kind")) in B["reach_case"]["scene_kinds"]
    how = "situation_scene" if scene else "situation" if situation else "plain"
    lv = {"plain": own.get("plain", m["typical"]), "situation": own.get("situation", m["ceiling"]),
          "situation_scene": own.get("situation_scene", m["ceiling"])}
    best = max(lv["plain"], lv["situation"] if situation else 0, lv["situation_scene"] if scene else 0)
    return min(best, m["ceiling"]), how


def lift_options(target, n=3):
    """Task types that usually reach the target level - closest first, hands-on first. Then those that can, written for it."""
    hands = lambda k: (MEDIA["mechanics"].get(k) or {}).get("hands_on", False)
    mk = {k: v for k, v in B["mechanics"].items() if not k.startswith("_")}
    usual = sorted((k for k, v in mk.items() if v["typical"] >= target), key=lambda k: (mk[k]["typical"] - target, not hands(k)))
    can = sorted((k for k, v in mk.items() if v["typical"] < target <= v["ceiling"] and v.get("higher")),
                 key=lambda k: (not hands(k), -mk[k]["typical"]))
    return usual[:n], can[:max(0, n - len(usual[:n]))] if len(usual) < n else []


def lift_text(target, lang):
    if target >= 6:      # Create: only a task type written for it comes near (2.28.0); real creation is the practical exercise
        can = [k for k, v in B["mechanics"].items() if not k.startswith("_") and v["ceiling"] >= 6]
        return "; ".join(["%s (%s)" % (mech_label(k, lang), B["mechanics"][k]["higher"]) for k in can] + [T(lang, "b_lift_create")])
    usual, can = lift_options(target)
    parts = [mech_label(k, lang) for k in usual]
    parts += ["%s (%s)" % (mech_label(k, lang), B["mechanics"][k]["higher"]) for k in can]
    return ", ".join(parts) or "—"


def dist(counts, lang):
    return " · ".join("%s %d" % (level_name(n, lang), counts[n]) for n in sorted(counts) if counts[n]) or "—"


# ------------------------------------------------------------------ the ILOs of the course
def parent_ids(am):
    """The module's programme-result rows: a plain-numbered row ("4") whose Sub-ILOs follow it ("4.1", "4.a") - it is the
    heading of those Sub-ILOs, not a Sub-ILO (IGF M04, 2026-10-16: it was counted as one and asked for an Apply question).
    A row can also say "parent": true. A dotted id with children ("1.1" beside "1.1.c") keeps its own level."""
    rows = [s for s in (am.get("sub_ilos") or []) if isinstance(s, dict)]
    ids = [str(s.get("id", "")) for s in rows]
    return {i for s, i in zip(rows, ids)
            if i and ((s.get("parent") is True and any(o.startswith(i + ".") for o in ids))
                      or ("." not in i and any(o.startswith(i + ".") for o in ids)))}


def _sub_ilos(prog, arch, am):
    """[(id, text, lang, level-info)] - the Sub-ILO as it will be taught (re-expressed / added in the course language)."""
    codes = LABELS["course_language_codes"]
    cl = codes.get((arch.get("course") or {}).get("course_language", ""), "en")
    pl = codes.get((prog or {}).get("language", ""), cl)
    outcomes = {str(k): v for k, v in ((prog or {}).get("outcomes") or {}).items()}
    out = []
    parents = parent_ids(am)
    for s in am.get("sub_ilos", []) or []:
        if str(s.get("id", "?")) in parents:
            continue
        st = s.get("status", "original")
        own = st in ("re-expressed", "added") and s.get("text")
        given = s.get("programme_text") or outcomes.get(str(s.get("id"))) or ("" if own else s.get("text")) or ""
        text = s["text"] if own else given
        lg = cl if own else pl
        info = ilo_level(text, lg)
        if s.get("bloom"):
            info = dict(info, level=int(s["bloom"]), stated=True)
        out.append({"id": str(s.get("id", "?")), "text": text, "lang": lg, "status": st, "programme_text": given,
                    "programme_lang": pl, **info})
    return out


def course_map(prog, arch, lang=None):
    """Stage 2: the level of every Main ILO and Sub-ILO, what the planned task types reach, the suggestions."""
    prog = prog or {}
    lang = lang or (arch.get("course") or {}).get("operator_language", "en")
    codes = LABELS["course_language_codes"]
    pl = codes.get(prog.get("language", ""), codes.get((arch.get("course") or {}).get("course_language", ""), "en"))
    found = []
    main = []
    for i in arch.get("main_ilos", []):
        info = ilo_level(i.get("text", ""), pl)
        main.append({"id": str(i.get("id")), "text": i.get("text", ""), **info})
        if info["weak"]:
            found.append(("b_weak_main", {"i": i.get("id"), "verb": info["verb"]}))
    fa_topic = str((arch.get("final_assessment") or {}).get("topic") or "")
    mods, asks, reach = [], {n: 0 for n in LEVELS}, {n: 0 for n in LEVELS}
    for am in sorted(arch.get("modules", []), key=lambda m: int(m.get("module", 0))):
        n = am.get("module")
        if str(n) == fa_topic:
            continue
        subs = _sub_ilos(prog, arch, am)
        if not subs:
            ids = [str(x) for x in am.get("main_ilos", [])]
            subs = [dict(x, status="main") for x in main if x["id"] in ids]
        planned = []
        sc = am.get("self_checks") or []
        for x in (sc if isinstance(sc, list) else []):
            planned += list(x.get("mechanics") or [])
        planned += list((am.get("module_check") or {}).get("mechanics") or [])
        planned = [p for p in planned if p in B["mechanics"]]
        lv = [s["level"] for s in subs if s["level"]]
        top = max(lv) if lv else None
        got = max((B["mechanics"][p]["typical"] for p in planned), default=None)
        for s in subs:
            if s["level"]:
                asks[s["level"]] += 1
            if s["status"] == "main":
                continue
            av = avoided(s["text"]) if s.get("lang") == "en" and not s["weak"] else None      # a weak verb has its own note
            if av:
                found.append(("b_verb_avoid", {"m": n, "s": s["id"], "verb": av["verb"], "problem": av["problem"], "instead": av["instead"]}))
            if s["level"] is None:
                found.append(unread(n, s, lang))
            elif s["weak"] and not s.get("stated"):
                found.append(("b_weak_sub", {"m": n, "s": s["id"], "verb": s["verb"],
                                             "ex": "; ".join("%s (%s)" % ((LEVELS[k].get("examples") or {}).get(s["lang"]) or LEVELS[k]["examples"]["en"],
                                                                           level_name(k, lang)) for k in sorted({s["level"], max(s["level"], APPLY)}))}))
            if s["level"] == 6:
                found.append(("b_create", {"m": n, "s": s["id"]}))
        for p in planned:
            reach[B["mechanics"][p]["typical"]] += 1
        if top and got is not None and got < top:
            want = min(top, 5)
            found.append(("b_plan_below", {"m": n, "want": level_name(top, lang), "got": level_name(got, lang),
                                            "how": lift_text(want, lang), "wantn": level_name(want, lang)}))
        mods.append({"n": n, "title": am.get("title", ""), "subs": subs, "top": top, "planned": planned, "got": got})
    return {"main": main, "modules": mods, "asks": asks, "reach": reach, "findings": found, "lang": lang}


# ------------------------------------------------------------------ the tasks of one module
def practice_levels(script, rows):
    """{Sub-ILO id: the highest level a practice moment tagged to it reaches} (rule B5). A practice moment is a self-check
    question (its task level), or an activity screen or active slide whose format's TLA carries a Bloom tag
    (instructor-led.json tla_pool, through activity_formats). The module check and the final are the assessment, not practice."""
    import activity_formats as af                  # here, not at the top: activity_formats reads this file
    out = {}

    def put(tags, lvl):
        for t in tags:
            out[t] = max(out.get(t, 0), lvl)

    for r in rows:
        if r["kind"] == "self-check" and r["sub_ilo"]:
            put([r["sub_ilo"]], r["level"])
    for s in script.get("screens", []):
        if s.get("kind") not in ("activity", "slide"):
            continue
        lvl = (af.get(af.format_of(s)) or {}).get("level")
        v = s.get("sub_ilo")
        if lvl:
            put([str(x).strip() for x in (v if isinstance(v, list) else [v]) if x not in (None, "") and str(x).strip()], lvl)
    return out


def module_map(script, arch_module=None, prog=None, arch=None, mech=None, where=None):
    """Stage 3: every question's level, the module's share at Apply or higher, every gap and how to lift it.
    mech(q) -> the question's mechanic; where(id) -> where it is, in words (content_script passes both)."""
    lang = script.get("operator_language", "en")
    mech = mech or (lambda q: q.get("mechanic") or "single_choice")
    where = where or (lambda sid: sid)
    qs = [q for q in script.get("screens", []) if q.get("kind") in TASK_KINDS]
    rows, counts, found = [], {n: 0 for n in LEVELS}, []
    for q in qs:
        m = mech(q)
        tl = task_level(m, q.get("bloom"))
        rows.append({"id": q["id"], "kind": q.get("kind"), "mechanic": m, "sub_ilo": str(q["sub_ilo"]) if q.get("sub_ilo") else "",
                     "why": q.get("bloom_why", ""), "reach": tl["level"] if tl["stated"] else reach(q, m)[0], **tl})
        counts[tl["level"]] += 1
        if tl["over"]:
            found.append(("b_q_over", {"w": where(q["id"]), "lvl": level_name(tl["level"], lang), "how": mech_label(m, lang),
                                       "ceil": level_name(tl["ceiling"], lang)}))
    n = len(rows)
    share = sum(1 for r in rows if r["level"] >= APPLY) / float(n) if n else 0.0
    floor = B["floors"]["apply_plus_min_share"]
    if n and share < floor:
        low = [r for r in rows if r["level"] < APPLY]
        found.append(("b_share_low", {"pct": "%.0f" % (100 * share), "min": "%.0f" % (100 * floor),
                                      "ids": ", ".join(where(r["id"]) for r in low[:4]) + (" …" if len(low) > 4 else ""),
                                      "how": lift_text(APPLY, lang)}))
    subs = _sub_ilos(prog, arch or {}, arch_module or {}) if arch_module else []
    by_id = {s["id"]: s for s in subs}
    parents = parent_ids(arch_module or {})
    for r in rows:
        s = by_id.get(r["sub_ilo"])
        if s and s["level"] and max(r["level"], r["reach"]) < min(s["level"], 5):      # written to reach it: no gap
            found.append(("b_q_below", {"w": where(r["id"]), "s": s["id"], "want": level_name(s["level"], lang),
                                        "got": level_name(r["level"], lang), "now": mech_label(r["mechanic"], lang),
                                        "how": lift_text(min(s["level"], 5), lang)}))
    linked = any(r["sub_ilo"] for r in rows)
    checks = [r for r in rows if r["kind"] == "module-check"]
    sub_rows = []
    for s in subs:
        # a question linked to a programme-result row ("4") serves every Sub-ILO under it ("4.1", "4.2")
        mine = [r for r in checks if r["sub_ilo"] == s["id"] or r["sub_ilo"] in parents and s["id"].startswith(r["sub_ilo"] + ".")] if linked else checks
        best = max((r["level"] for r in mine), default=None)
        ok = bool(s["level"]) and best is not None and best >= min(s["level"], 5)
        sub_rows.append({"id": s["id"], "level": s["level"], "best": best, "ok": ok, "text": s["text"]})
        if s["level"] and checks and not ok and B["floors"]["module_check_reaches_ilo"]:
            found.append(("b_sub_unchecked", {"s": s["id"], "want": level_name(s["level"], lang),
                                              "how": lift_text(min(s["level"], 5), lang)}))
    # rule B5 (2.140.0): the trainee practises at the tagged level at least once - a suggestion, like the rest
    prac = practice_levels(script, rows) if B["floors"].get("practice_reaches_ilo") else {}
    if any(prac):                                  # only when a practice moment names a Sub-ILO
        for s in subs:
            got = max([lv for t, lv in prac.items() if t == s["id"] or (t in parents and s["id"].startswith(t + "."))], default=0)
            if s["level"] and got < min(s["level"], 5):
                found.append(("b_sub_unpractised", {"s": s["id"], "want": level_name(s["level"], lang),
                                                    "got": level_name(got, lang) if got else "-",
                                                    "how": lift_text(min(s["level"], 5), lang)}))
    return {"rows": rows, "counts": counts, "share": share, "floor": floor, "subs": sub_rows,
            "linked": linked, "findings": found, "lang": lang}


# ------------------------------------------------------------------ drawn on the review pages
CSS = """
.bl{display:inline-block;padding:.12em .55em;border-radius:var(--r-s);font-size:12.5px;font-weight:700;white-space:nowrap}
.bl1,.bl2{background:var(--grey);color:var(--ink)} .bl3,.bl4{background:var(--blue-wash-l);color:var(--navy)}
.bl5,.bl6{background:var(--good-wash-l);color:var(--good)} .bl0{background:var(--warn-wash-l);color:var(--warn)}
.bbar{display:inline-block;height:10px;background:var(--navy);border-radius:3px;vertical-align:middle}
.blegend li{margin:2px 0}
"""


def _esc(s):
    return html.escape(str(s if s is not None else ""))


def badge(n, lang):
    return '<span class="bl bl%d">%s</span>' % (n or 0, html.escape(level_name(n, lang) if n else "?"))


def legend_html(lang):
    e = _esc
    return '<ul class="blegend note">%s</ul>' % "".join(
        "<li>%s %s</li>" % (badge(n, lang), e(LEVELS[n]["means"].get(lang) or LEVELS[n]["means"]["en"])) for n in sorted(LEVELS))


def course_html(cm, V=None):
    """The Bloom section of the Stage 2 architecture page."""
    lang, e = cm["lang"], _esc
    V = V or (lambda s: e(s))
    o = ["<h2>%s</h2><p>%s</p>%s" % (e(T(lang, "b_title")), e(T(lang, "b_intro")), legend_html(lang))]
    o.append("<p>%s<br>%s</p>" % (e(T(lang, "b_course_asks", d=dist(cm["asks"], lang))), e(T(lang, "b_course_reach", d=dist(cm["reach"], lang)))))
    if cm["main"]:
        o.append("<h3>%s</h3><table>%s</table>" % (e(T(lang, "b_main_title")), "".join(
            "<tr><td>%s</td><td>%s</td><td>%s</td></tr>" % (e(x["id"]), V(x["text"]), badge(x["level"], lang)) for x in cm["main"])))
    o.append("<table><tr><th>%s</th><th>%s</th><th>%s</th><th>%s</th></tr>" % (
        e(T(lang, "module")), e(T(lang, "b_col_subs")), e(T(lang, "b_col_asks")), e(T(lang, "b_col_reach"))))
    for m in cm["modules"]:
        subs = " ".join("%s %s" % (e(s["id"]), badge(s["level"], lang)) for s in m["subs"]) or "—"
        gap = m["top"] and m["got"] is not None and m["got"] < m["top"]
        reach = (badge(m["got"], lang) + (' <span class="badge b-bad">%s</span>' % e(T(lang, "b_below")) if gap else
                                          ' <span class="badge b-ok">%s</span>' % e(T(lang, "b_fits")) if m["top"] else "")) if m["got"] else "—"
        o.append('<tr><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>' % (e(m["n"]), subs, badge(m["top"], lang) if m["top"] else "—", reach))
    o.append("</table>")
    o.append(findings_html(cm["findings"], lang))
    return "\n".join(o)


def module_html(mm, V=None):
    """The Bloom card of a Stage 3 review page."""
    lang, e = mm["lang"], _esc
    if not mm["rows"]:
        return ""
    tot = len(mm["rows"])
    o = ['<div class="card"><h3>%s</h3><p class="note">%s</p>' % (e(T(lang, "b_title_module")), e(T(lang, "b_intro")))]
    o.append("<p><b>%s</b></p>" % e(T(lang, "b_now", pct="%.0f" % (100 * mm["share"]), min="%.0f" % (100 * mm["floor"]))))
    o.append("<table class=\"nums\">%s</table>" % "".join(
        '<tr><td>%s</td><td class="n">%d</td><td><span class="bbar" style="width:%dpx"></span></td></tr>' % (
            badge(n, lang), mm["counts"][n], int(160 * mm["counts"][n] / tot)) for n in sorted(LEVELS) if n < 6 or mm["counts"][n]))
    if mm["subs"]:
        o.append("<h4>%s</h4><table><tr><th>%s</th><th>%s</th><th>%s</th></tr>%s</table>" % (
            e(T(lang, "b_sub_title")), e(T(lang, "b_col_sub")), e(T(lang, "b_col_asks1")), e(T(lang, "b_col_check")), "".join(
                "<tr><td>%s</td><td>%s</td><td>%s %s</td></tr>" % (
                    e(s["id"]), badge(s["level"], lang), badge(s["best"], lang) if s["best"] else "—",
                    '<span class="badge %s">%s</span>' % (("b-ok", e(T(lang, "b_fits"))) if s["ok"] else ("b-bad", e(T(lang, "b_below")))))
                for s in mm["subs"])))
        if not mm["linked"]:
            o.append('<p class="note">%s</p>' % e(T(lang, "b_link_hint")))
    o.append(findings_html(mm["findings"], lang))
    o.append("</div>")
    return "\n".join(o)


def findings_html(found, lang):
    e = _esc
    if not found:
        return '<p class="note">%s</p>' % e(T(lang, "b_clean"))
    return '<div class="card"><h4>%s</h4><p class="note">%s</p><ul>%s</ul></div>' % (
        e(T(lang, "b_suggest_title")), e(T(lang, "suggestions_intro")), "".join("<li>%s</li>" % e(T(lang, k, **kw)) for k, kw in found))


def question_line(row, lang):
    """One line under a question on the review page: its level, and whether it was stated or estimated."""
    how = T(lang, "b_stated", why=row["why"]) if row["stated"] and row["why"] else (
        T(lang, "b_stated_plain") if row["stated"] else T(lang, "b_estimated"))
    return "%s — %s" % (level_name(row["level"], lang), how)


# ------------------------------------------------------------------ the command
def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--course", required=True)
    ap.add_argument("--module", help="one module, from its content script; leave out for the whole course")
    x = ap.parse_args(argv)
    sys.path.insert(0, HERE)
    import workspace
    course = workspace.work_folder(x.course)
    rd = lambda n: json.load(io.open(workspace.claude_path(course, n), encoding="utf-8")) if os.path.isfile(workspace.claude_path(course, n)) else None
    prog, arch = rd("programme.json") or {}, rd("architecture.json")
    if x.module is None:
        if not arch:
            print("Stopped - there is no architecture yet (working_claude/architecture.json). The Bloom map of the course is made from it.")
            return 2
        cm = course_map(prog, arch)
        L = cm["lang"]
        print(T(L, "b_title"))
        print("  " + T(L, "b_course_asks", d=dist(cm["asks"], L)))
        print("  " + T(L, "b_course_reach", d=dist(cm["reach"], L)))
        for m in cm["modules"]:
            print("  %s %s: %s -> %s" % (T(L, "module"), m["n"], level_name(m["top"], L) if m["top"] else "?",
                                         level_name(m["got"], L) if m["got"] else "—"))
        found = cm["findings"]
    else:
        import content_script as cs
        p = cs.paths(course, x.module)["script"]
        if not os.path.isfile(p):
            print("Stopped - there is no content script for module %s yet:\n    %s" % (x.module, p))
            return 2
        script = json.load(io.open(p, encoding="utf-8"))
        am = next((m for m in (arch or {}).get("modules", []) if str(m.get("module")) == str(script.get("module"))), None)
        mm = module_map(script, am, prog, arch, mech=cs.mech, where=lambda sid: cs.place(script, sid))
        L = mm["lang"]
        print(T(L, "b_title_module"))
        print("  " + T(L, "b_now", pct="%.0f" % (100 * mm["share"]), min="%.0f" % (100 * mm["floor"])))
        print("  " + dist(mm["counts"], L))
        found = mm["findings"]
    if found:
        print("\n" + T(L, "b_suggest_title") + ":")
        for k, kw in found:
            print("  - " + T(L, k, **kw))
    else:
        print("\n" + T(L, "b_clean"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
