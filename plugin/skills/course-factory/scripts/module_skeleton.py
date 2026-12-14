#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""A module's skeleton, made by code before its script is written: the structure the structural checks ask for, with
every word field empty, so the writer only writes words.

    module_skeleton.py make  <course> --module 4 [--minutes 160] [--force] [--out F]   write working_claude/script/M04.json
    module_skeleton.py show  <course> --module 4 [--minutes 160]                       print the skeleton's outline, nothing written

WHAT IT HOLDS (theory-rules.json "skeleton" and "split" "plan" - every number is there)
From the approved ILO map (the module's Sub-ILOs, in order), the programme's hours (programme.json: theory and practical
hours x academic_hour_min) and the planners instructor_led.py plan uses (activity_formats.py: each Sub-ILO's task type and
formats; task_plan.py: each Sub-ILO's question mechanics and the module check's order):
  * the blocks in teaching order, block_size Sub-ILOs each, each closed by a self-check;
  * in a block, per Sub-ILO: one plain slide for each point its wording names (the content sets the count, never the
    minutes), with its minutes, words (on screen and in the notes) and picture slot; in a course of two layers the
    management slides build on their topic's operational ones and never teach an operational point again; then the
    block's cases - a few, each applying or combining its Sub-ILOs' points (a worked example where a task works out a sum
    or a value), with the picture of the slide it applies ("picture_from") - which take the theory time the plain slides
    leave; then the activity screens of the block in their planned formats, tagged with their Sub-ILOs, with the timing
    of their cycle; then the self-check's task slide and its questions - Part A, then Part B - in the planned mechanics,
    one on an earlier block from the second block on;
  * the team task after the self-check of the block with the highest Bloom level, where the module qualifies;
  * the recap, then the module check's task slide and its questions in the planned order;
  * minutes adding up exactly to the programme's: the practical hours on the activity screens, the theory hours on the
    slides and task slides.
Each screen carries "to_write": what its words are to say and how many. content_script.py check lists the empty word
fields as words to write (one must-fix) and holds back the checks that need those words until they are written; render
drops "to_write" from a written screen. Standard library only.
"""
from __future__ import annotations

import argparse
import io
import json
import math
import os
import re
import sys
from collections import Counter
from datetime import date

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import activity_formats as af  # noqa: E402
import bloom_map  # noqa: E402
import content_script as cs  # noqa: E402
import course_gate  # noqa: E402
import ilo_map  # noqa: E402
import instructor_led as il  # noqa: E402
import rules  # noqa: E402
import task_plan  # noqa: E402
import workspace  # noqa: E402

SK = cs.RULES["skeleton"]
PL = cs.RULES["split"]["plan"]
NOTES = cs.RULES["notes"]
SC_RULES = cs.RULES["self_check"]
MEDIA = cs.MEDIA["mechanics"]

# the slide formats a skeleton writes, and the fields each one's words go in (activity_formats "slide_active")
SLIDE_FORMATS = {
    "worked-example": {"active": "worked-example", "fields": ("text", "ask", "reveal")},
    "case-dilemma": {"active": "scenario", "fields": ("text", "ask", "choices", "why", "right")},
    "predict-reveal": {"active": "predict-then-reveal", "fields": ("text", "ask", "reveal")},
    "explain-why": {"active": "explain-then-reveal", "fields": ("text", "ask", "reveal")},
    "refutation": {"claim_is": "false", "fields": ("claim", "text")},
    "contrast-pair": {"active": "explain-then-reveal", "fields": ("text", "ask", "reveal")},
    "spot-it": {"active": "explain-then-reveal", "fields": ("text", "ask", "reveal")},
}
# what a case's words are to say, where activity_formats has no card for it or says it for a single concept
CASE_WRITE = {
    "spot-it": ("Spot it on the photo", "\"ask\" one question on the photo of the real thing - what is wrong, missing or "
                                        "next here; \"reveal\" 2-4 short labelled lines"),
    "contrast-pair": ("Compare", "2-4 real things side by side (\"tiles\"), \"ask\" which one fits the situation and why, "
                                 "\"reveal\" 2-4 short labelled lines"),
    "case-dilemma": ("Case", "the situation on the module's running case as 2-4 lines, \"ask\" the decision, \"choices\" "
                             "3-4 plausible options of about equal length - the judgement an officer really makes, no joke "
                             "option - one \"why\" each, \"right\""),
}
HANDS = ("fixed_sequence", "real_time_judgement")
LAYER = re.compile(r"[._\-\s]([OM])$")
SKIP = set("a an the and or of on in at to for with by from its their vs versus into".split())


# ------------------------------------------------------------------ what a Sub-ILO teaches: its points, its layer
def layer_of(sid):
    """"operational" or "management" for a Sub-ILO of a two-level course (its id ends in .O or .M), else "" """
    m = LAYER.search(str(sid))
    return {"O": "operational", "M": "management"}.get(m.group(1), "") if m else ""


def _cut(text, seps):
    """text split at any of seps outside brackets"""
    out, cur, depth = [], "", 0
    for ch in text:
        depth += 1 if ch in "([" else -1 if ch in ")]" else 0
        if ch in seps and depth <= 0:
            out.append(cur)
            cur = ""
        else:
            cur += ch
    return [x.strip(" .") for x in out + [cur] if x.strip(" .")]


def topic_of(text):
    """the topic a Sub-ILO's wording names before its " - " (the same for the two layers of one topic), or "" """
    for d in (" - ", " – ", " — "):
        if d in text:
            return text.split(d, 1)[0].strip()
    return ""


def points_of(text, most=None):
    """the real ideas a Sub-ILO's wording names, one slide each: what follows its topic (" - ") and its lead-in (":"),
    split at ";" - or, with none, at the commas of its list; a one-word piece stays with the one before"""
    t = (text or "").strip()
    head = topic_of(t)
    if head:
        t = t[len(head):].lstrip(" -–—")
    if ":" in t:
        t = t.split(":", 1)[1]
    parts = _cut(t, ";")
    if len(parts) == 1:
        parts = []
        for x in _cut(t, ","):
            if parts and len(x.split()) < 2:
                parts[-1] += ", " + x
            else:
                parts.append(x)
    return _merge(parts or [t.strip(" .") or text], most or PL["points_max_per_sub_ilo"])


def _merge(parts, n):
    """parts joined, the shortest neighbouring pair first, until there are n at most"""
    parts = list(parts)
    while len(parts) > max(1, n):
        i = min(range(len(parts) - 1), key=lambda i: len(parts[i]) + len(parts[i + 1]))
        parts[i:i + 2] = [parts[i] + "; " + parts[i + 1]]
    return parts


def _keys(text, topic=""):
    """a text's key words, a plural as its singular, the words of its topic left out"""
    ks = {w[:-1] if w.endswith("s") and len(w) > 3 else w
          for w in re.findall(r"[a-z0-9][a-z0-9/\-]+", text.lower()) if len(w) > 2 and w not in SKIP}
    return ks - (_keys(topic) if topic else set())


def restates(point, others, topic=""):
    """the operational point a management point says again (restates_share of its key words beyond the topic's), or
    None"""
    k = _keys(point, topic)
    for o in others:
        if k and len(k & _keys(o, topic)) >= PL["restates_share"] * len(k):
            return o
    return None


def pair_key(p):
    """what joins the two layers of one topic: the topic its wording names, else its id without the layer letter"""
    return topic_of(p["text"] or "").lower() or LAYER.sub("", str(p["sid"]))


def points_by_sub(rows):
    """{Sub-ILO: [points]} - a management Sub-ILO's points that restate its topic's operational points are left out
    (it builds on them); one left with none teaches the decision on them"""
    out, ops = {}, {}
    for p in rows:
        if layer_of(p["sid"]) == "operational":
            ops.setdefault(pair_key(p), []).extend(points_of(p["text"]))
    for p in rows:
        pts = points_of(p["text"])
        base = ops.get(pair_key(p)) if layer_of(p["sid"]) == "management" else None
        if base:
            pts = [x for x in pts if not restates(x, base, topic_of(p["text"] or ""))] or [
                "the decision, responsibility and survey on %s" % (topic_of(p["text"]) or "it")]
        out[p["sid"]] = pts
    return out


# ------------------------------------------------------------------ inputs
def module_minutes(course, module):
    """(theory, practical) minutes of the module from programme.json, or None"""
    return cs.programme_minutes(course, module)


def _split(total, n, lo=0):
    """n whole numbers adding up to total, as even as can be"""
    if n <= 0:
        return []
    base, extra = divmod(int(total), n)
    return [max(lo, base + (1 if i < extra else 0)) for i in range(n)]


def _mechanic_q(m, sid, set_id, kind, part, n, from_module=None):
    """a question screen with its mechanic and empty words - three options where it has options (theory-rules.json
    choices), each wrong one with its slot for the mistake it stands for and its feedback (wrong_feedback); a look-back
    question names the earlier module its Sub-ILO is from (look_back)"""
    q = {"id": n, "kind": kind, "set": set_id, "sub_ilo": sid}
    if from_module:
        q["from_module"] = from_module
    q.update(mechanic=m, question="")
    opts = cs.uses({"mechanic": m}, "options")
    if opts:
        k = cs.RULES["choices"]["min_options"]
        q.update(options=[""] * k, correct="A", wrong={L: {"why": "", "feedback": ""} for L in cs.letters(k)[1:]})
    if cs.uses({"mechanic": m}, "values"):
        q["values"] = ""
    if cs.uses({"mechanic": m}, "answer"):
        q["answer"] = ""
    if cs.uses({"mechanic": m}, "visual"):
        q.update(visual_kind="photo", visual="", picture={"kind": "photo", "aspect": "4:3", "shows": ""})
    if not opts:
        q["wrong"] = {}
    q.update(feedback="", brief="")
    if kind == "module-check":
        q["graded"] = False
    how = (MEDIA.get(m) or {}).get("answer")
    wrong = ("; \"wrong\" for B and C (A is right; the page shuffles them): \"why\" the mistake the option stands for, "
             "\"feedback\" what the trainee reads when they pick it - why it is wrong, never which is right" if opts else
             "; \"wrong\": for each wrong choice the task has (a wrong action, tap area or card), keyed by its words, "
             "{\"why\": the mistake it stands for, \"feedback\": why it is wrong, never which is right} - none for a task "
             "that only places things")
    back = (" A look-back on Module %d's Sub-ILO %s: ask it as that module taught it, at its level." % (from_module, sid)
            if from_module else "")
    q["to_write"] = "%s on %s (%s): %s%s%s; \"feedback\" what the trainee sees after answering; \"brief\" one line on why a " \
                    "wrong answer is not right, never which is.%s" % (
                        task_plan.label(m), sid, part, "\"question\" one ask", ("; \"answer\": " + how) if how else "",
                        wrong, back)
    return q


# ------------------------------------------------------------------ the plan
def _plan(course, module, write=False):
    out = il.plan(course, module, write=write)
    if not out:
        return None
    mid, rows, mc = out[0]
    m = ilo_map.read(course)
    raw = {str(r.get("sub_ilo_id")): r for r in il.leaf_rows(m, mid)}
    return mid, rows, mc, raw


def _needs_practice(course, module, rows, raw, lang):
    """the Sub-ILOs an activity screen must be tagged with: doing ones (Apply or higher, the outcome review's level first -
    content_script i_not_practised) and those whose task type a slide does not train (a_type_unserved)"""
    settled = course_gate.settled_levels(course, module)
    stub = {"course_language": lang}
    need = []
    for p in rows:
        r = raw.get(p["sid"]) or {"sub_ilo": p["text"]}
        lv = cs.doing_level(dict(r, bloom=settled[p["sid"]]) if p["sid"] in settled else r, stub)
        if lv or p["task_type"] != "decision":
            need.append(p["sid"])
    return need


def _activity_format(p, used, experienced):
    """an activity format for the Sub-ILO: its own pick first, then its task type's, the least used in the module"""
    picks = [k for k in p["picks"] if af.FORMATS.get(k, {}).get("drafts") == "activity"]
    pool = [k for k in af.ORDER if af.FORMATS[k]["drafts"] == "activity" and af.FORMATS[k]["task_type"] == p["task_type"]
            and af._allowed(af.FORMATS[k], p["text"], experienced)]
    if p["task_type"] == "decision":
        pool += [k for k in af.ORDER if af.FORMATS[k]["drafts"] == "activity" and k not in pool
                 and af._allowed(af.FORMATS[k], p["text"], experienced) and not af.FORMATS[k].get("team")]
    cands = picks + [k for k in pool if k not in picks]
    return (min(cands, key=lambda k: (af.FORMATS[k]["task_type"] != p["task_type"], used[k], cands.index(k))) if cands
            else af.UNNAMED["key"])


def _shape(f):
    """the look a case format gives its slide (content_script.shape_of): never the same twice in a row"""
    return "scenario" if f == "case-dilemma" else "true-false" if f == "refutation" else "worked-example"


def _case_format(ps, used, sums, first, prev):
    """a case's format: a worked example where a task of its Sub-ILOs works out a sum or a value; else of case_formats
    (formats that apply several points - never a question on one concept), those the plan picked for its Sub-ILOs first,
    the least used in the module - the block's first case works an example with the room (no refutation), and never
    the look of the case just before it"""
    pool = [k for k in PL["case_formats"] if k in SLIDE_FORMATS]
    cands = list(dict.fromkeys([k for p in ps for k in p["picks"] if k in pool] + pool))
    if first:
        cands = [k for k in cands if k != "refutation"]
    cands = [k for k in cands if _shape(k) != prev] or cands
    return min(cands, key=lambda k: (sums and k != "worked-example", used[k], cands.index(k)))


def course_groups(course, module):
    """the course's groups of trainees ("groups" at the top of its other modules' scripts), or None"""
    d = os.path.dirname(cs.paths(course, module)["script"])
    for n in sorted(os.listdir(d)) if os.path.isdir(d) else []:
        if il.SCRIPT_FILE.match(n) and n != cs.mid(module) + ".json":
            try:
                g = cs.load(os.path.join(d, n)).get("groups")
            except (OSError, ValueError):
                continue
            if isinstance(g, dict) and len(g) >= 2:
                return g
    return None


DN = SK["dense"]
DENSE_STEPS = ["", "blocks of %d, self-checks of %d questions" % (DN["block_sizes"][0], DN["self_check_questions"]),
               "no team task", "the smallest module check", "blocks of %d" % DN["block_sizes"][1], "one self-check",
               "no self-check", "no look-back question, slides shared as the minutes allow"]


def _share(blocks, slots, most=None):
    """dense: the plain slides of a module whose minutes cannot give each Sub-ILO its own - [(block index, [rows])],
    consecutive Sub-ILOs of a block on one slide, at most `most` (sub_ilos_per_slide_max) a slide; None when slots are
    too few"""
    most = most or DN["sub_ilos_per_slide_max"]
    k = [max(1, -(-len(b) // most)) for b in blocks]
    left = slots - sum(k)
    if left < 0:
        return None
    while left:
        cand = [i for i, b in enumerate(blocks) if k[i] < len(b)]
        if not cand:
            break
        i = max(cand, key=lambda i: (len(blocks[i]) / float(k[i]), -i))
        k[i] += 1
        left -= 1
    out = []
    for bi, b in enumerate(blocks):
        sizes = _split(len(b), k[bi])
        at = 0
        for n in sizes:
            out.append((bi, b[at:at + n]))
            at += n
    return out


def build(course, module, minutes=None, write_register=False, with_groups=True, dense=0):
    """the skeleton script (dict), or raise ValueError with what is missing. write_register: the plan's task types and TLA
    names go into instructor_led.json's register where it has none, as instructor_led.py plan does. dense: how many of
    the dense steps (theory-rules.json skeleton "dense") are taken - build takes the next one itself while the module's
    minutes do not hold it"""
    got = _plan(course, module, write_register)
    if not got:
        raise ValueError("no Sub-ILOs for module %s in the ILO map (working_claude/ilo_map.json)" % module)
    mid, rows, mc_plan, raw = got
    arch, prog, _ = il.course_files(course)
    cinfo = arch.get("course") or {}
    lang_name = cinfo.get("course_language") or "English"
    lang = bloom_map.lang_code(lang_name)
    exp = il.experienced(arch)
    if minutes:
        theory, practical = int(minutes), 0
    else:
        mm = module_minutes(course, module)
        if not mm:
            raise ValueError("no hours for module %s in programme.json - give --minutes" % module)
        theory, practical = mm
    alloc = theory + practical
    by_sid = {p["sid"]: p for p in rows}
    n_sub = len(rows)

    # -- the questions: each Sub-ILO's planned self-check mechanic, blocks of block_size, filled to a self-check's size
    step = dense
    bs = max(1, int(SK["block_size"]))
    if theory / float(n_sub) >= SK["block_alone_from_minutes"]:      # much theory a Sub-ILO: a self-check after each one
        bs = 1
    if step:                                              # dense: bigger blocks, each closed by a short self-check
        bs = max(bs, DN["block_sizes"][0] if step < 4 else DN["block_sizes"][1] if step == 4 else n_sub)
    sc_cap = DN["self_check_questions"] if step else None
    with_sc = step < 6
    blocks = [rows[i:i + bs] for i in range(0, n_sub, bs)]
    if len(blocks) > 1 and len(blocks[-1]) < bs:          # a short last block joins the one before
        last = blocks.pop()
        blocks[-1] = blocks[-1] + last
    used_m = Counter(p["questions"]["self_check"] for p in rows if p["questions"]["self_check"])
    used_m.update(s["mechanic"] for s in mc_plan)
    used_f = Counter(task_plan.family(m) for m in used_m.elements())
    level = lambda m: bloom_map.task_level(m)["level"]

    def pick(p, lv, avoid=(), rich=False, avoid_fam=None):
        u = Counter(used_m)
        for m in avoid:
            u[m] += 99
        m = task_plan._pick(lv, p["task_type"], u, used_f, avoid_fam=avoid_fam, rich=rich)
        if m:
            used_m[m] += 1
            used_f[task_plan.family(m)] += 1
        return m

    # the level each Sub-ILO is checked and practised at (the outcome review's where it settled one - bloom_map B5)
    lv_of = {s["id"]: s["level"] for s in cs.bloom_of(course, {"module": ilo_map.mkey(module), "screens": []})["subs"]
             if s.get("level")}
    want = {p["sid"]: min(lv_of.get(p["sid"]) or p["level"], 5) for p in rows}

    def reach(p, avoid=(), avoid_fam=None, rich=False, fams=()):
        """a mechanic that reaches the Sub-ILO's level (its typical level), of the families its task type prefers - the
        family least in fams (the set's other questions) first"""
        prefer = task_plan.TP["by_task_type"].get(p["task_type"]) or task_plan.TP["by_task_type"]["decision"]
        cands = [m for m in task_plan._pool(p["task_type"]) if task_plan.LEVELS[m]["typical"] >= want[p["sid"]]
                 and m not in avoid and task_plan.family(m) != avoid_fam and (not rich or cs.rich_task({"mechanic": m}))]
        if not cands:
            return None
        fams = Counter(fams)
        rank = lambda m: prefer.index(task_plan.family(m)) if task_plan.family(m) in prefer else len(prefer)
        m = min(cands, key=lambda m: (fams[task_plan.family(m)], used_m[m] + used_f[task_plan.family(m)], rank(m),
                                      task_plan.LEVELS[m]["typical"] - want[p["sid"]], task_plan.ORDER.index(m)))
        used_m[m] += 1
        used_f[task_plan.family(m)] += 1
        return m

    mc = [(s["sid"], s["mechanic"]) for s in mc_plan]
    for i, (sid, m) in enumerate(mc):                        # the module check reaches each Sub-ILO's level (b_sub_unchecked)
        if level(m) < want[sid] and not any(x == sid and level(y) >= want[sid] for x, y in mc):
            sc = by_sid[sid]["questions"]["self_check"]
            m2 = reach(by_sid[sid], avoid=[y for _, y in mc], avoid_fam=task_plan.family(sc) if sc else None,
                       fams=[task_plan.family(y) for k, (_, y) in enumerate(mc) if k != i])
            if m2:
                mc[i] = (sid, m2)
    for p in rows:                                           # the self-check practises it at that level (b_sub_unpractised)
        sc = p["questions"]["self_check"]
        if not sc or level(sc) < want[p["sid"]]:
            m2 = reach(p, avoid_fam=task_plan.family(dict(mc).get(p["sid"], "")) or None)
            if m2:
                p["questions"]["self_check"] = m2
    order = task_plan.spread([task_plan.family(m) for _, m in mc])
    mc = [mc[i] for i in order] if order else mc

    def is_rich(m):
        return cs.rich_task({"mechanic": m})

    def is_basic(m):
        return not is_rich(m) and task_plan.family(m) in SC_RULES["basic_families"]

    sc_sets, earlier = [], []
    for b in blocks:
        if not with_sc:
            sc_sets.append([])
            earlier += b
            continue
        qs = [(p["sid"], p["questions"]["self_check"]) for p in b if p["questions"]["self_check"]]
        if earlier:                                          # a quick Part A on an earlier block (t_not_spaced)
            e = earlier[-1]
            quick = [m for m in task_plan._pool(e["task_type"]) if task_plan.LEVELS[m]["typical"] <= 2
                     and m not in [x for _, x in qs]]
            if quick:
                m = min(quick, key=lambda m: (used_m[m] + used_f[task_plan.family(m)], is_basic(m), task_plan.ORDER.index(m)))
                used_m[m] += 1
                used_f[task_plan.family(m)] += 1
                qs.append((e["sid"], m))
        if sc_cap and len(qs) > sc_cap:                      # dense: the block's highest Sub-ILOs, and the earlier one
            own = {p["sid"] for p in b}
            back_q = [x for x in qs if x[0] not in own][:1]
            qs = back_q + sorted([x for x in qs if x[0] in own], key=lambda x: -want[x[0]])[:sc_cap - len(back_q)]
        top = max(b, key=lambda p: p["level"])
        while len(qs) < SC_RULES["min_questions"]:
            m = (reach(top, avoid=[x for _, x in qs], rich=True, fams=[task_plan.family(x) for _, x in qs])
                 or pick(top, max(3, top["level"]), avoid=[x for _, x in qs], rich=True))
            if not m:
                break
            qs.append((top["sid"], m))
        n = len(qs)
        need = min(SC_RULES["rich_min"], max(0, n - SC_RULES["basic_max"]))
        for i in range(n):                                   # the mix: at most basic_max basic, enough rich (t_sc_mix)
            basic = sum(is_basic(m) for _, m in qs)
            rich = sum(is_rich(m) for _, m in qs)
            if basic <= SC_RULES["basic_max"] and rich >= need:
                break
            # a basic one first, then one below its Sub-ILO's level - never the question that reaches the level
            js = [k for k in range(n - 1, -1, -1) if not is_rich(qs[k][1])]
            js = sorted(js, key=lambda k: (not is_basic(qs[k][1]), level(qs[k][1]) >= want[qs[k][0]]))
            if not js:
                break
            j = js[0]
            sid = qs[j][0]
            m = pick(by_sid[sid], max(3, by_sid[sid]["level"]), avoid=[x for _, x in qs], rich=True)
            if m:
                qs[j] = (sid, m)
        fams = [task_plan.family(m) for _, m in qs]
        parts = [int(level(m) >= 3) for _, m in qs]
        order = task_plan.spread(fams, parts) or sorted(range(n), key=lambda i: parts[i])
        sc_sets.append([qs[i] for i in order])
        earlier += b

    team = None
    tops = [p for p in rows if p["level"] >= task_plan.TP["challenge_from_level"]]
    if alloc >= cs.RULES["team_task"]["from_module_minutes"] and tops and step < 2:
        top = max(tops, key=lambda p: p["level"])
        bi = next(i for i, b in enumerate(blocks) if top in b)
        others = [p for p in blocks[bi] if p is not top] or [top]
        tq = []
        for p in ([top] + others * SK["team_questions"])[:SK["team_questions"]]:
            af_ = task_plan.family(tq[-1][1]) if tq else None
            m = (reach(p, avoid=[x for _, x in sc_sets[bi]] + [x for _, x in tq], rich=True, avoid_fam=af_)
                 or reach(p, avoid=[x for _, x in tq], rich=True, avoid_fam=af_)
                 or reach(p, avoid=[x for _, x in tq], avoid_fam=af_)
                 or pick(p, max(3, p["level"]), avoid=[x for _, x in sc_sets[bi]] + [x for _, x in tq], rich=True,
                         avoid_fam=task_plan.family(tq[-1][1]) if tq else None))
            if m:
                tq.append((p["sid"], m))
        if tq:
            team = (bi, tq)
    min_mc = cs.RULES["module_check"]["min_questions"]
    if step >= 3 and len(mc) > min_mc:                       # dense: the smallest module check, its highest Sub-ILOs
        keep = sorted(range(len(mc)), key=lambda i: (-want[mc[i][0]], i))[:min_mc]
        mc = [mc[i] for i in sorted(keep)]
    allq = [m for st in sc_sets for _, m in st] + [m for _, m in (team[1] if team else [])] + [m for _, m in mc]
    if not any((MEDIA.get(m) or {}).get("hands_on") for m in allq) and mc:        # m_no_hands_on
        top = max((by_sid[sid] for sid, _ in mc), key=lambda p: p["level"])
        hands = [m for m in task_plan.ORDER if (MEDIA.get(m) or {}).get("hands_on") and m in task_plan._pool(top["task_type"])]
        k = next(i for i, (sid, _) in enumerate(mc) if sid == top["sid"])
        mc[k] = (top["sid"], min(hands, key=lambda m: (used_m[m], abs(level(m) - top["level"]))))

    # -- spaced re-asking (theory-rules.json look_back): every self-check and the module check ask one question on an
    # earlier module's Sub-ILO, from Module 2 on - in the set's order, Part A where it is quick
    back = {}
    full = {i for i, st in enumerate(sc_sets) if sum(is_basic(m) for _, m in st) >= SC_RULES["basic_max"]}
    n_sets = len(sc_sets) if with_sc else 0
    for i, x in enumerate(task_plan.look_back(ilo_map.mkey(module), il.earlier_rows(course, mid), n_sets + 1,
                                              used_m, used_f, avoid_basic=full) if step < 7 else []):
        if not x["mechanic"]:
            continue
        back[x["sid"]] = x["from_module"]
        used_m[x["mechanic"]] += 1
        used_f[task_plan.family(x["mechanic"])] += 1
        st = (sc_sets[i] if i < n_sets else mc) + [(x["sid"], x["mechanic"])]
        fams = [task_plan.family(m) for _, m in st]
        parts = [int(level(m) >= 3) for _, m in st] if i < n_sets else None
        order = task_plan.spread(fams, parts) or task_plan.spread(fams) or list(range(len(st)))
        st = [st[j] for j in order]
        if i < n_sets:
            sc_sets[i] = st
        else:
            mc = st

    # -- dense: a Sub-ILO no question is left on is checked by a question of its own block (else the module check's),
    # the question asking it beside its own (i_not_checked) - no minute more
    fold = {}                                                # (set id, the question's Sub-ILO) -> [Sub-ILOs it also checks]
    if step:
        have = {sid for st in sc_sets + [mc] for sid, _ in st}
        for bi, b in enumerate(blocks):
            own = {p["sid"] for p in b}
            for p in b:
                if p["sid"] in have:
                    continue
                pool = [("SC%d" % (bi + 1), sid) for sid, _ in sc_sets[bi] if sid in own] or [("MC", sid) for sid, _ in mc]
                key = min(pool, key=lambda k: (len(fold.get(k, [])), pool.index(k)))
                fold.setdefault(key, []).append(p["sid"])
                have.add(p["sid"])

    # -- which Sub-ILOs work something out (t_no_worked_example) and which need an activity (i_not_practised, a_type_unserved)
    works = {sid for st in sc_sets + [team[1] if team else [], mc] for sid, m in st
             if cs.works_it_out({"mechanic": m})}
    sums = {sid for st in sc_sets + [team[1] if team else [], mc] for sid, m in st if m in cs.WORK_OUT}
    need = _needs_practice(course, module, rows, raw, lang)
    # one activity a block, tagged with its Sub-ILOs that need one - one for each task type that is not a decision
    groups = []                                              # [block index, [rows]]
    for bi, b in enumerate(blocks):
        by_tt = {}
        for p in b:
            if p["sid"] in need:
                by_tt.setdefault(p["task_type"], []).append(p)
        groups += [[bi, ps] for ps in by_tt.values()]
    if practical and not groups:                             # practical hours and nothing that needs one: the highest
        top = max(rows, key=lambda p: p["level"])
        groups = [[next(i for i, b in enumerate(blocks) if top in b), [top]]]
    # the activities take exactly the programme's practical time; the active slides are paid from the theory time
    act_total = practical
    if not practical and minutes:                            # no programme to split: each activity takes minutes from theory
        act_total = SK["activity_minutes_from_theory"] * len(groups)
    elif not practical:
        groups = []
    while groups and act_total / float(len(groups)) > SK["activity_max_minutes"]:    # a long one is split by Sub-ILO
        g = max((g for g in groups if len(g[1]) > 1), key=lambda g: len(g[1]), default=None)
        if not g:
            break
        groups.insert(groups.index(g) + 1, [g[0], g[1][1:]])
        g[1] = g[1][:1]
    used_f2 = Counter()
    acts = []                                                # [block index, [sids], format]
    for bi, ps in groups:
        f = _activity_format(max(ps, key=lambda p: p["level"]), used_f2, exp)
        used_f2[f] += 1
        acts.append([bi, [p["sid"] for p in ps], f])
    act_min = _split(act_total, len(acts)) if acts else []
    theory_left = alloc - sum(act_min)

    # -- the slides: one plain slide a point of its Sub-ILO - the content sets the count, never the minutes; plain theory
    # takes at most the share the target leaves, the rest of the theory time goes to a few cases that apply or combine
    # the block's points (theory-rules.json split.plan)
    sc_min = [len(st) * SC_RULES["minutes_per_question"] + SK["task_slide_extra_minutes"] if st else 0 for st in sc_sets]
    mc_min = len(mc) * cs.RULES["module_check"]["minutes_per_question"] + SK["task_slide_extra_minutes"]
    fixed = sum(sc_min) + mc_min + SK["recap_minutes"] + (SK["team_minutes"] if team else 0)
    room = theory_left - fixed
    lo, hi = SK["plain_slide_min_minutes"], SK["plain_slide_max_minutes"]
    share = None                             # dense: the slides several Sub-ILOs share, [(block index, [rows])]
    if room < n_sub * lo:
        most = n_sub if step >= 7 else DN["sub_ilos_per_slide_max"]
        need = -(-n_sub // most)
        slots = room // lo if room // lo >= need else room // DN["plain_slide_min_minutes"]
        share = _share(blocks, min(slots, n_sub - 1), most) if step and slots >= need else None
        if share is None and step < len(DENSE_STEPS) - 1:
            return build(course, module, minutes, write_register, with_groups, dense=step + 1)
        if share is None:
            raise ValueError("module %s: %d minutes leave %d for the theory slides of %d Sub-ILOs - too few, even with every "
                             "dense step (theory %d, practical %d, tasks %d)" % (module, alloc, room, n_sub, theory, practical, fixed))
    mixed = [bi for bi, b in enumerate(blocks) if len({layer_of(p["sid"]) for p in b}) > 1]
    if share is not None:                    # dense: the room goes to the shared slides, no case
        pts, n_cases, per, case_min = {}, 0, [0] * len(blocks), []
        plain_min = _split(room, len(share))
    else:
        pts = points_by_sub(rows)
        want_cases = len(blocks) + len(mixed)
        while sum(map(len, pts.values())) * lo > room - want_cases * PL["case_min_minutes"]:
            k = max(pts, key=lambda s: len(pts[s]))            # short of time: the points of the fullest Sub-ILO share slides
            if len(pts[k]) <= 1:
                break
            pts[k] = _merge(pts[k], len(pts[k]) - 1)
        n_plain = sum(map(len, pts.values()))
        cap = int(math.floor(alloc * (1 - cs.RULES["split"]["target_active_share"]) + 1e-9)) - SK["recap_minutes"]
        plain_total = max(n_plain * lo, min(n_plain * hi, cap, room - want_cases * PL["case_min_minutes"]))
        plain_min = _split(plain_total, n_plain)
        case_total = room - plain_total
        n_cases = max(want_cases, -(-case_total // PL["case_max_minutes"])) if case_total > 0 else 0
        while n_cases > 1 and case_total < n_cases * SK["active_slide_minutes"]:
            n_cases -= 1
        per = [0] * len(blocks)              # the cases of each block: one a block (those whose tasks work something out
        left = n_cases                       # first), one more in a block of both layers, the rest where the points are
        for bi in sorted(range(len(blocks)), key=lambda bi: (not any(p["sid"] in works for p in blocks[bi]), bi)) + mixed:
            if left:
                per[bi] += 1
                left -= 1
        weight = lambda bi: sum(len(pts[p["sid"]]) for p in blocks[bi])
        while left:
            bi = max(range(len(blocks)), key=lambda bi: (weight(bi) / float(per[bi] + 1), -bi))
            per[bi] += 1
            left -= 1
        case_min = _split(case_total, n_cases)

    # -- the screens
    screens, ids = [], Counter()

    def nid(prefix):
        ids[prefix] += 1
        return "%s%02d" % (prefix, ids[prefix])

    two_level = any(layer_of(p["sid"]) for p in rows)
    made, src_used, op_ids, used_case = [], Counter(), {}, Counter()

    def layer_tag(s, sids):
        if two_level:
            s["layer"] = "management" if any(layer_of(x) == "management" for x in sids) else "operational"

    def plain_slide(p, i, k, mins, points, point):
        text = SK["text_words"]
        notes = max(NOTES["min_words"], int(math.ceil(SK["note_words_per_minute"] * mins / 5.0) * 5))
        photo = i % 2 == 0 or rows.index(p) % 2 == 0 or p["task_type"] in HANDS    # real photographs first (L52)
        fig = SK["figure_kinds"][sum(1 for x in screens if (x.get("picture") or {}).get("kind") == "figure") % len(SK["figure_kinds"])]
        s = {"id": nid("s"), "kind": "slide", "sub_ilo": p["sid"], "title": "", "text": ""}
        if points:
            s["points"] = ""
        s.update({"visual_kind": "photo" if photo else fig, "visual": "",
                  "picture": {"kind": "photo" if photo else "figure", "aspect": "4:3", "shows": ""}, "layout": "split",
                  "notes": "", "minutes": mins})
        layer_tag(s, [p["sid"]])
        base = op_ids.get(pair_key(p)) if layer_of(p["sid"]) == "management" else None
        s["to_write"] = ("Teach %s, point %d of %d: %s - one idea, about %d words in \"text\"%s; \"notes\" about %d words, "
                         "Say: / Ask: / Show: lines; the picture: %s (\"visual\", and \"shows\" in the slot).%s" % (
                             p["sid"], i + 1, k, point[:160], text,
                             ", the same in 2-6 short \"points\" for the screen" if points
                             else " - on screen as written, no \"points\" (the slide before has them)",
                             notes, "a real photograph" if photo else "a figure (schematic, chart, comparison or animation)",
                             (" Management layer: it builds on %s, the operational slides of this topic - the decision, the "
                              "responsibility or the survey on what they teach; never teach their point again."
                              % ", ".join(base)) if base else ""))
        if layer_of(p["sid"]) == "operational":
            op_ids.setdefault(pair_key(p), []).append(s["id"])
        made.append(s)
        return s

    def shared_slide(ps, mins, points):
        """dense: one plain slide that teaches several Sub-ILOs, a line or a pin for each"""
        s = plain_slide(ps[0], 0, 1, mins, points, ps[0]["text"])
        if len(ps) == 1:
            return s
        sids = [p["sid"] for p in ps]
        s["sub_ilo"] = sids
        layer_tag(s, sids)
        s["to_write"] = ("Teach %s on this one slide (the programme gives this module too few minutes for a slide each): "
                         "one short line for each, its own words - %s; \"text\" about %d words%s; \"notes\" about %d words, "
                         "Say: / Ask: / Show: lines, one Say: for each Sub-ILO; the picture: %s that shows all of them (\"visual\", "
                         "and \"shows\" in the slot - a pin or label for each)." % (
                             ", ".join(sids), " | ".join("%s: %s" % (p["sid"], p["text"][:120]) for p in ps), SK["text_words"],
                             ", the same in 2-6 short \"points\" for the screen" if points else "",
                             max(NOTES["min_words"], int(math.ceil(SK["note_words_per_minute"] * mins / 5.0) * 5)),
                             "a real photograph" if s["visual_kind"] == "photo" else "a figure"))
        return s

    def case_slide(ps, f, mins):
        """a case that applies or combines the points of ps: its picture from the slide whose thing it is about"""
        spec = SLIDE_FORMATS[f]
        sids = [p["sid"] for p in ps]
        own = [x for x in made if x["sub_ilo"] in sids] or made[-1:]
        src = min(own, key=lambda x: (f == "spot-it" and x["visual_kind"] != "photo", src_used[x["id"]], -made.index(x)))
        src_used[src["id"]] += 1
        s = {"id": nid("s"), "kind": "slide", "sub_ilo": sids if len(sids) > 1 else sids[0], "title": ""}
        if spec.get("active"):
            s["active"] = spec["active"]
        for fld in spec["fields"]:
            s[fld] = ""
        if spec.get("claim_is"):
            s["claim_is"] = spec["claim_is"]
        vk = "photo" if f == "spot-it" else src["visual_kind"]
        s.update(visual_kind=vk, visual="", picture={"kind": "photo" if vk == "photo" else src["picture"]["kind"],
                                                     "aspect": "4:3", "shows": ""},
                 picture_from=src["id"], layout="split", notes="", minutes=mins)
        layer_tag(s, sids)
        label, write = CASE_WRITE.get(f) or (af.label(f), af.FORMATS[f]["write"])
        taught = sorted({x["id"] for x in own})
        notes = max(SK["active_notes_words"], int(math.ceil(SK["note_words_per_minute"] * mins / 20.0) * 5))
        s["to_write"] = ("%s on %s (%s, %d min): %s. It applies or combines what %s taught to a new situation - it never "
                         "asks again what one slide just said. On screen about %d words in 2-4 short lines beside the "
                         "picture: %s (\"picture_from\": the thing the case is about) - write its \"visual\" and "
                         "\"shows\", or name the case's own. A reveal is 2-4 short labelled lines. \"notes\" about %d "
                         "words - what the trainees do first, alone or in pairs, then the debrief." % (
                             label, ", ".join(sids), f, mins, write, ", ".join(taught) or "the slides before",
                             PL["case_words"], ("the photo of the real thing on %s, the question on it" if f == "spot-it"
                                                else "the one on %s") % src["id"], notes))
        return s

    def task_slide(set_id, qs, mins, team_t=None):
        s = {"id": nid("t"), "kind": "task-slide", "opens": set_id, "title": "", "text": ""}
        if team_t:
            s["team"] = {"size": "3", "roles": list(cs.RULES["team_task"]["roles"]), "scope": "team"}
        elif set_id.startswith("SC"):
            s["before"] = ""
        s.update(notes="", minutes=mins)
        what = ("a team task on %s - one answer per team" % ", ".join(sorted({x for x, _ in qs})) if team_t else
                "the module check" if set_id == "MC" else "self-check %s on %s" % (set_id[2:], ", ".join(sorted({x for x, _ in qs}))))
        s["to_write"] = ("Opens %s (%s): \"text\" says only that a task starts now and what it is about%s; \"notes\" Say: how it "
                         "runs, Ask: the debrief question." % (set_id, what, "; \"before\" 2-4 things to check, one a line"
                                                               if "before" in s else ""))
        return s

    grp = course_groups(course, module) if with_groups else None

    def emit(set_id, kind, qs, part, prefix):
        """a set's questions; with groups of trainees its last one is written once for each group (every group has a
        question of its own in every set - script/GUIDE.md "Groups of trainees")"""
        for j, (sid, m) in enumerate(qs):
            if grp and j == len(qs) - 1:
                for g, name in grp.items():
                    q = _mechanic_q(m, sid, set_id, kind, part(m), nid(prefix), back.get(sid))
                    q["group"] = g
                    q["to_write"] = ("Only for %s: the same task, its case from their work (where the subject does not differ "
                                     "for the groups, keep one version for everyone - no \"group\" - and remove the other). "
                                     % name + q["to_write"])
                    screens.append(q)
            else:
                q = _mechanic_q(m, sid, set_id, kind, part(m), nid(prefix), back.get(sid))
                extra = fold.pop((set_id, sid), None)
                if extra:
                    q["sub_ilo"] = [sid] + extra
                    q["to_write"] = ("One question checks %s together (the programme gives this module too few minutes for a "
                                     "question each): its case or options touch each of them. " % ", ".join(q["sub_ilo"])
                                     + q["to_write"])
                screens.append(q)

    case_left = list(case_min)
    last_case = {}

    def add_case(ps, first):
        prev = _shape(last_case.get("f")) if screens and screens[-1] is last_case.get("s") else None
        f = _case_format(ps, used_case, any(p["sid"] in sums for p in ps), first, prev)
        used_case[f] += 1
        s = case_slide(ps, f, case_left.pop(0))
        screens.append(s)
        last_case.update(f=f, s=s)

    def case_rows(bi, b, c):
        """the Sub-ILOs a case at the block's end applies: the block's own (in a block of both layers the first case is
        the operational one); a block of one Sub-ILO combines it with the one before"""
        ps = list(b)
        if bi in mixed and c == 0 and per[bi] >= 2:
            ps = [p for p in b if layer_of(p["sid"]) == "operational"]
        elif len(ps) == 1 and bi > 0:
            ps = [blocks[bi - 1][-1]] + ps
        return ps[-PL["case_sub_ilos_max"]:]

    for bi, b in enumerate(blocks):
        k_b, first = per[bi], True
        for gb, ps in share or []:
            if gb == bi:
                prev = screens[-1] if screens else {}
                screens.append(shared_slide(ps, plain_min.pop(0), not (prev.get("kind") == "slide" and "points" in prev)))
        for j, p in enumerate([] if share is not None else b):
            ps_ = pts[p["sid"]]
            for i, point in enumerate(ps_):
                prev = screens[-1] if screens else {}
                show = not (prev.get("kind") == "slide" and "points" in prev)
                screens.append(plain_slide(p, i, len(ps_), plain_min.pop(0), show, point))
            if j == 1 and k_b >= 2 and len(b) >= 3 and bi not in mixed:     # a long block: a case halfway, on the first two
                add_case(b[:2], first)
                k_b, first = k_b - 1, False
        for c in range(k_b):
            add_case(case_rows(bi, b, c), first)
            first = False
        for (abi, sids, fmt), mins in zip(acts, act_min):
            if abi != bi:
                continue
            fd = af.get(fmt)
            rows_, _ = af.cycle(mins, team=bool(fd.get("team")), runs=bool(fd.get("runs")), diagnostic=exp)
            a = {"id": nid("a"), "kind": "activity", "title": "", "format": fmt, "sub_ilo": sids if len(sids) > 1 else sids[0],
                 "minutes": mins, "text": "", "roles": "", "safety": "", "observe": ""}
            if fmt == "scenario-run":
                a["events"] = ""
            layer_tag(a, sids)
            a.update(visual_kind="none", visual="", notes="",
                     debrief={"questions": [], "minutes": sum(r["min"] for r in rows_ if r["kind"] == "debrief")})
            a["to_write"] = ("%s on %s [%s]: %s. \"text\" what the trainees do, step by step, on the module's running case; "
                             "\"roles\", \"safety\", \"observe\" one line each; \"debrief\" \"questions\": %d-%d questions the "
                             "instructor asks after it (what happened, why, what next time); \"notes\" Say: the timing - %s." % (
                                 af.label(fmt), ", ".join(sids), fmt, fd.get("write") or "",
                                 cs.RULES["debrief"]["min_questions"], cs.RULES["debrief"]["max_questions"],
                                 ", ".join("%s %s" % (r["kind"], r["min"]) for r in rows_)))
            if fmt in ("demonstration", "planted-defect", "fault-finding"):      # done at the real equipment: the bench sheet's fields
                a.update(instrument="", equipment=[], record=[])
                a["to_write"] += (" At the real equipment: \"instrument\" the real tool the trainee uses, \"equipment\" the rig, "
                                  "\"setup\" what the instructor prepares, \"record\" the readings the trainee writes on the tablet "
                                  "([{\"id\", \"ask\", \"kind\": \"number\", \"unit\", \"min\" / \"max\" or \"limit\"}], a verdict "
                                  "a \"choice\") - limits from the sources; \"criteria\" with the critical items; \"mistakes\".")
            screens.append(a)
        set_id = "SC%d" % (bi + 1)
        if sc_sets[bi]:
            screens.append(task_slide(set_id, sc_sets[bi], sc_min[bi]))
            emit(set_id, "self-check", sc_sets[bi], lambda m: "Part B" if level(m) >= 3 else "Part A", "q")
        if team and team[0] == bi:
            screens.append(task_slide("TT1", team[1], SK["team_minutes"], team_t=True))
            emit("TT1", "self-check", team[1], lambda m: "team task", "q")
    opener = next((s for s in screens if s.get("kind") == "slide" and not s.get("recap")), None)
    if opener is not None:      # every module starts the same way: its first slide is the section layout
        opener["layout"] = "section"
        opener["to_write"] += " It is the module's opening slide (layout section): its title large beside the module's own photograph."
    screens.append({"id": nid("s"), "kind": "slide", "recap": True, "title": "What to take away", "text": "", "asks": "",
                    "visual_kind": "none", "visual": "", "notes": "", "minutes": SK["recap_minutes"],
                    "to_write": "The recap: 3-6 lines, one a line, \"Short title - one sentence\", 24 words or fewer, the "
                                "module's main points in the words its slides used; \"asks\" one question for each line."})
    screens.append(task_slide("MC", mc, mc_min))
    emit("MC", "module-check", mc, lambda m: "module check", "m")
    got_min = sum(cs.minutes(s) for s in screens if s.get("kind") in cs.INSTRUCTOR)
    assert got_min == alloc, (got_min, alloc)
    topic = ((prog or {}).get("topics") or {}).get(str(ilo_map.mkey(module))) or {}
    skel = {"module": ilo_map.mkey(module), "title": topic.get("title") or "", "course_language": lang_name,
            "operator_language": cinfo.get("operator_language") or "en", "status": "draft", "minutes_allocated": alloc,
            "operator_facts": [], "sources": [], **({"groups": grp} if grp else {}),
            "skeleton": {"made": date.today().isoformat(), "theory_minutes": theory, "practical_minutes": practical,
                         "blocks": [[p["sid"] for p in b] for b in blocks],
                         **({"dense": [DENSE_STEPS[i] for i in range(1, step + 1)] + (["shared slides"] if share else [])}
                            if step else {})},
            "screens": screens}
    return skel


def outline(script):
    """one line a screen: id, kind, Sub-ILO, minutes, format or mechanic"""
    out = []
    for s in script["screens"]:
        out.append("  %-4s %-12s %-14s %4s  %s" % (
            s["id"], s["kind"], ",".join(cs.sub_ilos_of(s)) or s.get("opens") or "", cs.minutes(s) if s["kind"] in cs.INSTRUCTOR else "",
            s.get("format") or s.get("active") or ("claim" if "claim" in s else "") or s.get("mechanic") or
            ("recap" if s.get("recap") else "") or ("team" if s.get("team") else "") or (s.get("picture") or {}).get("kind", "")))
    return "\n".join(out)


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("cmd", choices=("make", "show"))
    ap.add_argument("course")
    ap.add_argument("--module", required=True)
    ap.add_argument("--minutes", type=int, help="the module's minutes, where programme.json has no hours for it")
    ap.add_argument("--force", action="store_true", help="write over a script that is there (it is kept in script/old)")
    ap.add_argument("--out")
    ap.add_argument("--no-groups", action="store_true", help="no versions per group, though the course's other modules have groups")
    o = ap.parse_args(argv)
    course = workspace.work_folder(o.course, create=False)
    if not ilo_map.read(course):
        print("No ILO map yet (working_claude/ilo_map.json) - the skeleton is made from its Sub-ILOs")
        return 2
    try:
        script = build(course, o.module, o.minutes, write_register=o.cmd == "make", with_groups=not o.no_groups)
    except ValueError as e:
        print(str(e))
        return 2
    sk = script["skeleton"]
    head = ("%s - %d min (theory %d, practical %d), blocks %s" % (
        cs.mid(o.module), script["minutes_allocated"], sk["theory_minutes"], sk["practical_minutes"],
        " | ".join(", ".join(b) for b in sk["blocks"])))
    if o.cmd == "show":
        print(head + "\n" + outline(script))
        return 0
    p = o.out or cs.paths(course, o.module)["script"]
    if os.path.isfile(p) and not o.force and not o.out:
        print("%s is there already - the skeleton is for a module not yet written: --force keeps the old one in script/old "
              "and writes the skeleton, --out F writes it beside it" % p)
        return 2
    if os.path.isfile(p) and not o.out:
        old = cs.paths(course, o.module)["old"]
        os.makedirs(old, exist_ok=True)
        stem = os.path.splitext(os.path.basename(p))[0]
        io.open(cs.archive_name(old, stem, ".json"), "w", encoding="utf-8").write(
            io.open(p, encoding="utf-8").read())
    cs.save(p, script)
    print("Wrote %s\n%s\nWrite the words into its empty fields (\"to_write\" on each screen says what), then run "
          "content_script.py check." % (p, head))
    return 0


if __name__ == "__main__":
    sys.exit(main())
