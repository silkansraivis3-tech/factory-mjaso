"""Tests for module_skeleton.py - a module's structure made by code before its script is written, so the writer only
writes words. Run: python test_module_skeleton.py"""
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from contextlib import redirect_stdout

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bloom_map  # noqa: E402
import content_script as cs  # noqa: E402
import module_skeleton as ms  # noqa: E402

FAILS = []
STRUCTURE = ("t_sc_small", "t_sc_mix", "t_mc_small", "m_mix", "m_too_much_choice", "m_no_hands_on", "t_overfull",
             "a_one_direction", "a_type_unserved", "i_not_taught", "i_not_checked", "i_not_practised", "i_q_no_sub",
             "i_unknown_sub", "p_kind", "p_kind_differs", "p_aspect", "v_no_kind", "r_recap_place", "r_recap_missing")


def check(name, ok, detail=""):
    print("  %s  %s%s" % ("ok  " if ok else "FAIL", name, "" if ok else "  -> %s" % (detail,)))
    if not ok:
        FAILS.append(name)


def course(tmp, name, subs, theory, practical, hour=45, module=3):
    c = os.path.join(tmp, name)
    wc = os.path.join(c, "working_claude")
    os.makedirs(os.path.join(wc, "script"))
    cs.save(os.path.join(wc, "architecture.json"), {"course": {"title": name, "course_language": "English"},
                                                   "modules": [{"module": module}]})
    cs.save(os.path.join(wc, "programme.json"), {"academic_hour_min": hour, "topics": {
        str(module): {"title": "Module %d" % module, "theory": theory, "practical": practical}}})
    cs.save(os.path.join(wc, "ilo_map.json"), {"rows": [{"module": "M%02d" % module, "main_ilo_ids": [str(module)],
                                                        "sub_ilo_id": i, "sub_ilo": t} for i, t in subs]})
    return c


def words(n, seed):
    return " ".join("%s%d" % (seed, k) for k in range(n))


def fill(script):
    """every empty word field written to the skeleton's own targets, the way a writer would: the numbers in "to_write\""""
    out = json.loads(json.dumps(script))
    out["sources"] = ["A source, 2024 edition: 1-9"]
    for s in out["screens"]:
        hint = s.get("to_write", "")
        nums = [int(x) for x in re.findall(r"about (\d+) words", hint)]
        sid = s["id"]
        for f in ("title",):
            if f in s and not s[f]:
                s[f] = "Title of %s" % sid
        if s["kind"] == "slide" and s.get("recap"):
            s["text"] = "\n".join("Point %d - %s" % (i, words(8, "r%d_" % i)) for i in range(3))
            s["asks"] = "\n".join("Question %d?" % i for i in range(3))
            s["notes"] = "Say: " + words(30, "n")
        elif s["kind"] == "slide":
            text_n, notes_n = (nums + [40, 60])[:2] if not s.get("active") and "claim" not in s or len(nums) > 1 \
                else (40, nums[0] if nums else 60)
            s["text"] = "\n".join(words(10, "%s_%d_" % (sid, i)) for i in range(max(1, text_n // 10)))
            if "points" in s:
                s["points"] = "Point one\nPoint two"
            s["notes"] = "Say: " + words(notes_n - 1, sid + "n")
            if "visual" in s and s.get("visual_kind") != "none":
                s["visual"] = "A picture of %s" % sid
                s["picture"]["shows"] = "what %s teaches" % sid
            for f in ("ask", "reveal"):
                if f in s:
                    s[f] = "%s of %s" % (f, sid)
            if "choices" in s:
                s.update(choices="Go\nNo-go", why="Wrong\nRight", right="B")
            if "claim" in s:
                s["claim"] = "A wrong belief"
        elif s["kind"] in ("task-slide", "activity"):
            s["text"] = "A task starts now about " + sid
            s["notes"] = "Say: " + words(25, sid + "n")
            for f in ("before",):
                if f in s:
                    s[f] = "One thing\nAnother thing"
            for f in ("roles", "safety", "observe", "events"):
                if f in s:
                    s[f] = "%s of %s" % (f, sid)
            if "debrief" in s:
                s["debrief"]["questions"] = ["What happened in %s?" % sid, "What would you do next time?"]
        else:
            s.update(question="Question %s?" % sid, feedback="Feedback.", brief="Brief.")
            if "options" in s:
                s.update(options=["Alpha", "Beta", "Gamma"], correct="A")
            for v in (s.get("wrong") or {}).values():
                v.update(why="A mistake", feedback="Why it is wrong.")
            if "answer" in s:
                s["answer"] = "x*"
            if "values" in s:
                s["values"] = "R, A, C"
            if "visual" in s:
                s["visual"] = "A picture"
                s["picture"]["shows"] = "a thing"
    return out


def teach_then_ask(script):
    """the neighbour pairs where an active slide follows a plain slide on the very same, single Sub-ILO"""
    sl = [s for s in script["screens"] if s["kind"] == "slide" and not s.get("recap")]
    return [(a["id"], b["id"]) for a, b in zip(sl, sl[1:]) if not a.get("active") and b.get("active")
            and cs.sub_ilos_of(a) == cs.sub_ilos_of(b)]


def n_active(script):
    return sum(1 for s in script["screens"] if s["kind"] == "slide" and s.get("active"))


def quiet(fn, *a):
    buf = io.StringIO()
    with redirect_stdout(buf):
        r = fn(*a)
    return r, buf.getvalue()


def main():
    tmp = tempfile.mkdtemp(prefix="module_skeleton_")
    try:
        print("-- four task types in one module (theory 2 h, practical 2 h)")
        subs = [("3.1", "Decides whether the hot work permit may be signed"), ("3.2", "Responds to a fire alarm during bunkering"),
                ("3.3", "Communicates the fire-team orders with closed-loop readback"), ("3.4", "Rigs a fire hose and tests the nozzle")]
        c = course(tmp, "fire", subs, 2, 2)
        sk = ms.build(c, 3)
        sc = sk["screens"]
        kinds = [s["kind"] for s in sc]
        inst = [s for s in sc if s["kind"] in cs.INSTRUCTOR]
        check("the minutes add up exactly to the programme's (2 h + 2 h of 45 min)", sk["minutes_allocated"] == 180
              and sum(cs.minutes(s) for s in inst) == 180)
        doing = sum(cs.minutes(s) for s in sc if s["kind"] == "activity" or s.get("active"))
        plain = {}
        for s in sc:
            if s["kind"] == "slide" and not s.get("active") and not s.get("recap"):
                plain[s["sub_ilo"]] = plain.get(s["sub_ilo"], 0) + cs.minutes(s)
        check("the practical hours are on the activity screens, exactly 90 min, and the programme's split check finds nothing; "
              "the cases sit in the theory time; no plain slide over the most minutes a slide holds",
              sum(cs.minutes(s) for s in sc if s["kind"] == "activity") == 90 and doing > 90 and not cs.hours_findings(c, sk)
              and max(cs.minutes(s) for s in sc if s["kind"] == "slide" and not s.get("active") and not s.get("recap"))
              <= ms.SK["plain_slide_max_minutes"], (doing, plain))
        mc_t = next(i for i, s in enumerate(sc) if s.get("opens") == "MC")
        first = next(s for s in sc if s["kind"] == "slide")
        check("the module's first slide is the section layout (every module starts the same way), no other slide is",
              first.get("layout") == "section" and "opening slide" in first["to_write"]
              and all(s.get("layout") != "section" for s in sc if s is not first), first.get("layout"))
        check("the recap straight before the module check's task slide, the module check last",
              sc[mc_t - 1].get("recap") and all(k == "module-check" for k in kinds[mc_t + 1:]))
        taught = {t for s in sc if s["kind"] in ("slide", "activity") for t in cs.sub_ilos_of(s)}
        asked_sc = {t for s in sc if s["kind"] == "self-check" for t in cs.sub_ilos_of(s)}
        asked_mc = {t for s in sc if s["kind"] == "module-check" for t in cs.sub_ilos_of(s)}
        ids = {i for i, _ in subs}
        check("every Sub-ILO is taught on a slide, practised in a self-check and checked in the module check",
              taught == asked_sc == asked_mc == ids, (taught, asked_sc, asked_mc))
        fmts = {s["format"]: cs.sub_ilos_of(s) for s in sc if s["kind"] == "activity"}
        check("the real-time, team and hands-on Sub-ILOs each get an activity in a format of their kind",
              any("3.2" in v and k == "scenario-run" for k, v in fmts.items()) and
              any("3.3" in v and k == "closed-loop" for k, v in fmts.items()) and
              any("3.4" in v and k == "demonstration" for k, v in fmts.items()), fmts)
        ev = next(s for s in sc if s.get("format") == "scenario-run")
        check("a scenario run leaves its \"events\" to write", "events" in ev)
        tt = [i for i, s in enumerate(sc) if s["kind"] == "task-slide" and s.get("team")]
        check("a module of 90 minutes or more with a Sub-ILO at Apply or higher gets one team task, straight after a self-check",
              len(tt) == 1 and sc[tt[0] - 1]["kind"] == "self-check", tt)
        for st in cs.plan_of(sk)[1]:
            lv = [bloom_map.task_level(cs.mech(q))["level"] for q in st["questions"]]
            if st["kind"] == "self-check" and not sc[[s["id"] for s in sc].index(st["opened_by"])].get("team"):
                check("%s: Part A before Part B, %d questions" % (st["id"], len(lv)), lv == sorted(lv, key=lambda x: x >= 3)
                      and len(lv) >= 3, lv)

        print("\n-- the bare skeleton: the words are the only must-fix")
        probs = cs.validate(sk)
        check("validate says one thing: the words still to write", len(probs) == 1 and probs[0].startswith("words still to write"),
              probs[:3])
        found = cs.all_findings(sk, c)
        hard = [f for f in found if f["level"] == cs.FAIL and f["rule"] not in cs.WAIT_FOR_WORDS]
        check("no structural must-fix (only the ones that wait for the words)", not hard, [(f["rule"], f["detail"][:80]) for f in hard])
        p = cs.paths(c, 3)["script"]
        cs.save(p, sk)
        r = subprocess.run([sys.executable, os.path.join(HERE, "content_script.py"), "check", c, "--module", "3"],
                           capture_output=True, text=True, encoding="utf-8")
        check("content_script.py check: exit 1, one must-fix open, no [must fix] line",
              r.returncode == 1 and "1 must-fix(es) open." in r.stdout and "[must fix]" not in r.stdout, r.stdout[-1500:])
        check("... and the line names the fields to write, screens grouped", "picture.shows" in r.stdout and "s01" in r.stdout)

        print("\n-- written to its targets, the structure holds")
        full = fill(sk)
        check("nothing left to write", not cs.to_write(full), cs.to_write(full))
        th = cs.theory_check(full)[0]
        rules = {f["rule"] for f in th if f["level"] == cs.FAIL}
        check("enough theory before every self-check, words filling the minutes, a worked example before every task that "
              "works something out", not rules & {"t_before_sc", "t_density", "t_no_worked_example"},
              [(f["rule"], f["detail"][:90]) for f in th if f["rule"] in ("t_before_sc", "t_density", "t_no_worked_example")])
        allf = cs.all_findings(full, c)
        bad = [f for f in allf if f["rule"] in STRUCTURE and f["level"] == cs.FAIL]
        check("no structural finding on the written module", not bad, [(f["rule"], f["detail"][:90]) for f in bad])
        check("no two neighbouring slides built the same way (L62)", not [x for x in cs.shape_problems(full) if "same look" in x],
              cs.shape_problems(full))
        bm = cs.bloom_of(c, full)
        check("every Sub-ILO practised and checked at its level (bloom B5)",
              not [k for k, _ in bm["findings"] if k in ("b_sub_unchecked", "b_sub_unpractised")], bm["findings"])

        print("\n-- a module of seven decision Sub-ILOs, little theory (IT M05-like: 2 h + 2 h of 40 min)")
        subs7 = [("5.%d" % i, t) for i, t in enumerate([
            "Explain how a large language model produces an answer", "Identify fabricated statements and bias in an answer",
            "Write a clear instruction to an AI assistant", "Check AI output against the manual and correct it",
            "Decide what may be given to an AI assistant", "Match AI applications in shipping to their jobs",
            "Solve a professional question with the assistant and correct the planted error"], 1)]
        c7 = course(tmp, "it", subs7, 2, 2, hour=40, module=5)
        s7 = ms.build(c7, 5)
        blocks = s7["skeleton"]["blocks"]
        check("blocks of two, the odd one joins the last", [len(b) for b in blocks] == [2, 2, 3], blocks)
        acts = [s for s in s7["screens"] if s["kind"] == "activity"]
        check("the doing Sub-ILOs (decide 5.5, solve 5.7 - one block, split where it would pass 45 min) each in an activity, "
              "of more than one format", sorted(t for a in acts for t in cs.sub_ilos_of(a)) == ["5.5", "5.7"]
              and len({a["format"] for a in acts}) > 1, [(a["format"], a["sub_ilo"], a["minutes"]) for a in acts])
        check("the minutes add up (160)", sum(cs.minutes(s) for s in s7["screens"] if s["kind"] in cs.INSTRUCTOR) == 160)
        f7 = fill(s7)
        bad = [f for f in cs.all_findings(f7, c7) if f["level"] == cs.FAIL and f["rule"] in STRUCTURE + ("t_before_sc", "t_density",
                                                                                                         "t_no_worked_example")]
        check("written to its targets: no structural finding", not bad, [(f["rule"], f["detail"][:90]) for f in bad])

        print("\n-- groups of trainees: the course's other modules have them")
        cs.save(os.path.join(c7, "working_claude", "script", "M04.json"),
                {"module": 4, "groups": {"N": "Ship navigators", "T": "Ship engineers"}, "screens": []})
        g7 = ms.build(c7, 5)
        sets = cs.plan_of(g7)[1]
        check("the skeleton carries the groups, and every set's last question is written once for each group",
              g7.get("groups") == {"N": "Ship navigators", "T": "Ship engineers"}
              and all([q.get("group") for q in st["questions"][-2:]] == ["N", "T"] for st in sets),
              [[q.get("group") for q in st["questions"]] for st in sets])
        fg = fill(g7)
        gp = cs.group_problems(fg)
        bad = [f for f in cs.all_findings(fg, c7) if f["level"] == cs.FAIL and f["rule"] in STRUCTURE]
        check("... each group's path meets the set rules, written to its targets", not gp and not bad,
              (gp, [(f["rule"], f["detail"][:90]) for f in bad]))
        check("... --no-groups: none", "groups" not in ms.build(c7, 5, with_groups=False))

        print("\n-- much theory a Sub-ILO (PM M01-like: 5 h + 5 h of 40 min): one plain slide a point, the rest of the theory "
              "time on a few long cases")
        subs5 = [("1.%d" % i, t) for i, t in enumerate([
            "Distinguish a project from routine ship operation", "Create the project charter",
            "Evaluate the stakeholders' influence", "Evaluate the risks of the project", "Plan the project's communication"], 1)]
        c5 = course(tmp, "pm", subs5, 5, 5, hour=40, module=1)
        s5 = ms.build(c5, 1)
        check("blocks of two, the odd one joins the last", [len(b) for b in s5["skeleton"]["blocks"]] == [2, 3], s5["skeleton"]["blocks"])
        pl = [s for s in s5["screens"] if s["kind"] == "slide" and not s.get("active") and not s.get("recap")]
        act = [s for s in s5["screens"] if s["kind"] == "slide" and s.get("active")]
        check("no plain slide over the most minutes a slide holds; one plain slide a Sub-ILO (each names one idea); the cases "
              "each %d-%d min, fewer than the 10 active slides the minutes once made"
              % (ms.PL["case_min_minutes"], ms.PL["case_max_minutes"]),
              max(cs.minutes(s) for s in pl) <= ms.SK["plain_slide_max_minutes"] and len(pl) == 5 and len(act) < 10
              and all(ms.PL["case_min_minutes"] <= cs.minutes(s) <= ms.PL["case_max_minutes"] for s in act),
              (len(pl), [cs.minutes(s) for s in act]))
        sp = cs.split_of(s5)
        check("... so the class is mostly doing (the 20 / 80 aim met)", sp["share"] >= sp["target"], sp["share"])
        check("... and the activities are exactly the programme's 5 h x 40 min of practical, the rest theory (the programme's split)",
              sum(cs.minutes(s) for s in s5["screens"] if s["kind"] == "activity") == 200 and not cs.hours_findings(c5, s5)
              and sum(cs.minutes(s) for s in s5["screens"] if s["kind"] in cs.INSTRUCTOR and s["kind"] != "activity") == 200)
        f5 = fill(s5)
        bad = [f for f in cs.all_findings(f5, c5) if f["level"] == cs.FAIL and f["rule"] in STRUCTURE + ("t_before_sc", "t_density",
                                                                                                         "t_no_worked_example")]
        check("written to its targets: no structural finding", not bad, [(f["rule"], f["detail"][:90]) for f in bad])
        mc = [q for q in s5["screens"] if q["kind"] == "module-check"]
        fams = [cs.family_of(q) for q in mc]
        check("the module check: no family over 40 %, no two neighbours alike", max(fams.count(f) for f in fams) <= 2
              and all(a != b for a, b in zip(fams, fams[1:])), fams)

        print("\n-- the plan never fails its own check: a module of theory only still meets the active share")
        ct = course(tmp, "theoryheavy", subs, 4, 0)
        st = ms.build(ct, 3)
        spt = cs.split_of(st)
        check("theory only (4 h, no practical): the skeleton meets the active share the check reads (theory-rules.json)",
              not ms.rules.below(spt["share"], spt["target"]) and spt["total"] == st["minutes_allocated"]
              and not any(f["rule"] == "t_active_share" for f in cs.active_findings(st)), (spt["share"], spt["target"]))
        check("... met by the cases' minutes: no plain slide is turned into a question (no \"ask\" on a plain slide)",
              not [s["id"] for s in st["screens"] if s["kind"] == "slide" and not s.get("active") and "ask" in s])
        check("... hours law: the module's minutes exact (4 h of 45 min)",
              sum(cs.minutes(s) for s in st["screens"] if s["kind"] in cs.INSTRUCTOR) == 180)

        print("\n-- no \"teach X, then ask about X\" (SCMA 2026-12-08: an active slide after each plain one on its Sub-ILO, "
              "active slides with no picture)")
        built = {"fire": sk, "it": s7, "pm": s5, "theory only": st}
        pairs = {k: teach_then_ask(v) for k, v in built.items()}
        check("no active slide straight after a plain slide on the same Sub-ILO alone, in any of the modules above",
              not any(pairs.values()), pairs)
        lone = {k: [(s["id"], s.get("visual_kind")) for s in v["screens"] if s["kind"] == "slide" and s.get("active")
                    and (s.get("visual_kind") in (None, "", "none") or not s.get("picture_from"))] for k, v in built.items()}
        check("every case has a picture: its visual_kind (never \"none\") and \"picture_from\" the slide it applies",
              not any(lone.values()), lone)
        bad_from = []
        for v in built.values():
            seen = {}
            for s in v["screens"]:
                if s["kind"] == "slide" and not s.get("active") and not s.get("recap"):
                    seen[s["id"]] = s
                elif s.get("picture_from"):
                    src = seen.get(s["picture_from"])
                    if not src or src["sub_ilo"] not in cs.sub_ilos_of(s) and len(cs.sub_ilos_of(s)) > 1:
                        bad_from.append(s["id"])
                    elif s.get("visual_kind") != "photo" and s["visual_kind"] != src["visual_kind"]:
                        bad_from.append(s["id"])
        check("... the picture is that of an earlier plain slide of the case's own Sub-ILOs, its kind kept (a spot-it: a photo)",
              not bad_from, bad_from)
        multi = [s for s in sk["screens"] if s["kind"] == "slide" and s.get("active")]
        check("a case applies or combines a block: in blocks of two Sub-ILOs every case names both",
              multi and all(len(cs.sub_ilos_of(s)) == 2 for s in multi), [s.get("sub_ilo") for s in multi])
        check("fewer cases than plain slides where the Sub-ILOs name their points (fire: one a block, IT: one a block)",
              n_active(sk) <= len(sk["skeleton"]["blocks"]) + 1 and n_active(s7) <= len(s7["skeleton"]["blocks"]) + 1,
              (n_active(sk), n_active(s7)))
        writes = [s["to_write"] for v in built.values() for s in v["screens"] if s["kind"] == "slide" and s.get("active")]
        check("each case's \"to_write\" says it applies or combines, names its picture and keeps reveals short",
              all("applies or combines" in w and "picture_from" in w and "2-4 short labelled lines" in w for w in writes))

        print("\n-- the slide count comes from the content, not the minutes")
        scma = [("2.1.M", "Ship vs shore electrical equipment - requirements for marine equipment: flame retardancy, heel and "
                          "trim angles, design ambient temperatures, enclosure protection."),
                ("2.2.M", "Cables, insulation and penetrations - conductor and insulation materials, degradation by heat, oil, "
                          "seawater and solvents; sheathing, cable runs, bulkhead and deck penetrations; inspection and "
                          "repair specification."),
                ("2.3.M", "Deck machinery brakes - fail-safe and coil-operated brakes on winches, windlass and cranes; checks "
                          "and typical faults."),
                ("2.4.M", "Electrical interference - sources of EMI, susceptible equipment, screening and suppression; VFD "
                          "cable-screening case.")]
        got = [len(ms.points_of(t)) for _, t in scma]
        check("points: a list after the lead-in, the ';' groups, a verb outcome one idea, commas in brackets kept",
              got == [4, 3, 2, 2] and len(ms.points_of(subs[0][1])) == 1
              and ms.points_of("Temperature - thermometer vs pyrometer; filled systems (mercury-in-steel, gas-filled), "
                               "bimetallic")[1] == "filled systems (mercury-in-steel, gas-filled), bimetallic", got)
        cm = course(tmp, "scma_m02", scma, 3, 1, hour=45, module=2)
        m2 = ms.build(cm, 2)
        cm2 = course(tmp, "scma_m02_long", scma, 6, 1, hour=45, module=2)
        m2l = ms.build(cm2, 2)
        plain_n = lambda v: [s["sub_ilo"] for s in v["screens"] if s["kind"] == "slide" and not s.get("active")
                             and not s.get("recap")]
        check("SCMA M02-like (3 h + 1 h of 45): one plain slide a point (4 + 3 + 2 + 2), the same count with twice the "
              "theory - the minutes go to the cases", len(plain_n(m2)) == 11 and plain_n(m2) == plain_n(m2l)
              and n_active(m2l) > n_active(m2), (len(plain_n(m2)), len(plain_n(m2l)), n_active(m2), n_active(m2l)))
        check("... no teach-then-ask pair, every case with its picture, the minutes exact, the active share met",
              not teach_then_ask(m2) and all(s.get("picture_from") and s["visual_kind"] != "none" for s in m2["screens"]
                                             if s["kind"] == "slide" and s.get("active"))
              and sum(cs.minutes(s) for s in m2["screens"] if s["kind"] in cs.INSTRUCTOR) == 180
              and not ms.rules.below(cs.split_of(m2)["share"], cs.split_of(m2)["target"]), cs.split_of(m2)["share"])
        bad = [f for f in cs.all_findings(fill(m2), cm) if f["level"] == cs.FAIL and f["rule"] in STRUCTURE + (
            "t_before_sc", "t_no_worked_example")]
        check("... written to its targets: no structural finding", not bad, [(f["rule"], f["detail"][:90]) for f in bad])

        print("\n-- two levels in one deck: the management slides build on the operational ones")
        two = [("4.1.O", "Pumps - centrifugal pump priming; pump curves and the duty point"),
               ("4.1.M", "Pumps - pump curves and the duty point; selection of a pump for the duty; survey of pump records"),
               ("4.2.O", "Valves - globe and gate valves; valve actuators"),
               ("4.2.M", "Valves - valve actuators")]
        cl = course(tmp, "two_level", two, 3, 1, hour=45, module=4)
        tl = ms.build(cl, 4)
        sl = [s for s in tl["screens"] if s["kind"] == "slide" and not s.get("recap")]
        mgmt = [s for s in sl if s.get("sub_ilo") in ("4.1.M", "4.2.M")]
        check("every slide and activity names its layer; a case of both layers is management",
              all(s.get("layer") == ("management" if any(x.endswith(".M") for x in cs.sub_ilos_of(s)) else "operational")
                  for s in tl["screens"] if s["kind"] in ("slide", "activity") and not s.get("recap")),
              [(s["id"], s.get("sub_ilo"), s.get("layer")) for s in tl["screens"] if s["kind"] in ("slide", "activity")])
        check("a management point the operational slides teach is not taught again: 4.1.M keeps two points, 4.2.M teaches "
              "the decision on its topic", ms.points_by_sub([{"sid": a, "text": t} for a, t in two])["4.1.M"]
              == ["selection of a pump for the duty", "survey of pump records"]
              and len([s for s in mgmt if s["sub_ilo"] == "4.1.M"]) == 2
              and "decision" in next(s for s in mgmt if s["sub_ilo"] == "4.2.M")["to_write"], [s["to_write"][:90] for s in mgmt])
        ops = {s["id"] for s in sl if s.get("sub_ilo") == "4.1.O" and not s.get("active")}
        check("... and each management slide's \"to_write\" names the operational slides it builds on",
              all("builds on" in s["to_write"] for s in mgmt)
              and all(i in next(s for s in mgmt if s["sub_ilo"] == "4.1.M")["to_write"] for i in ops), ops)
        check("... a block of both layers has an operational case and a management one",
              sorted(s.get("layer") for s in sl if s.get("active") and "4.1.O" in cs.sub_ilos_of(s))
              == ["management", "operational"], [(s["id"], s.get("sub_ilo"), s.get("layer")) for s in sl if s.get("active")])

        print("\n-- theory only, one Sub-ILO (1 h)")
        c1 = course(tmp, "one", [("2.1", "State the purpose of the muster list")], 1, 0, hour=45, module=2)
        s1 = ms.build(c1, 2)
        check("one block, a self-check of three, no team task, 45 minutes", s1["minutes_allocated"] == 45
              and len([q for q in s1["screens"] if q["kind"] == "self-check"]) == 3
              and not any(s.get("team") for s in s1["screens"])
              and sum(cs.minutes(s) for s in s1["screens"] if s["kind"] in cs.INSTRUCTOR) == 45)
        check("no activity where nothing needs one and the programme gives no practical hours",
              not [s for s in s1["screens"] if s["kind"] == "activity"])
        try:
            ms.build(course(tmp, "tiny", subs7, 0.15, 0, hour=40, module=5), 5)
            check("too few minutes even for the module check and one slide: refused with the numbers", False)
        except ValueError as e:
            check("too few minutes even for the module check and one slide: refused with the numbers", "too few" in str(e), str(e))

        print("\n-- dense: 18 Sub-ILOs in 2 h of 40 min (IMO 1.04), and 7 in a quarter of an hour")
        subs18 = [("1.%d" % i, t) for i, t in enumerate([
            "States the five cargo categories of gas tanker", "Distinguishes fully pressurized from refrigerated ships",
            "Examines an LPG ship layout", "Examines an LNG ship layout", "Examines an ethylene ship layout",
            "Examines a chlorine ship layout", "Examines an LPG/chemical ship layout", "Identifies the IGC ship types",
            "Distinguishes the cargo area as gas-dangerous", "Relates a gas-safe space to a gas-dangerous space",
            "Evaluates an air lock arrangement", "Evaluates the accommodation openings", "Evaluates the cargo control room",
            "Evaluates the motor room bulkhead", "Examines the cargo tank types", "Examines the hold space",
            "Examines the secondary barrier", "Examines the interbarrier space"], 1)]
        for name, sb, th, mod in (("dense", subs18, 2, 1), ("dense-tiny", subs7, 0.25, 5)):
            dc = course(tmp, name, sb, th, 0, hour=40, module=mod)
            sk = ms.build(dc, mod)
            sc = sk["screens"]
            ids = {i for i, _ in sb}
            taught = {t for s in sc if s["kind"] == "slide" for t in cs.sub_ilos_of(s)}
            asked = {t for s in sc if s["kind"] in ("self-check", "module-check") for t in cs.sub_ilos_of(s)}
            shared = [s for s in sc if s["kind"] == "slide" and len(cs.sub_ilos_of(s)) > 1]
            check("%s: the dense steps are recorded, the minutes add up to the programme's, every Sub-ILO is taught on a "
                  "slide and checked by a question" % name, sk["skeleton"].get("dense") and
                  sum(cs.minutes(s) for s in sc if s["kind"] in cs.INSTRUCTOR) == sk["minutes_allocated"]
                  and taught == ids and asked == ids, (sk["skeleton"].get("dense"), taught ^ ids, asked ^ ids))
            check("%s: shared slides say what they teach, plain slides of at least %d min" % (name, ms.DN["plain_slide_min_minutes"]),
                  shared and all("on this one slide" in s["to_write"] for s in shared)
                  and all(cs.minutes(s) >= ms.DN["plain_slide_min_minutes"] for s in sc if s["kind"] == "slide"),
                  [(s["id"], cs.minutes(s)) for s in sc if s["kind"] == "slide"])
            check("%s: the module check is there (L27)" % name, any(s.get("opens") == "MC" for s in sc))
        sk = ms.build(c, 3)
        check("a module whose minutes hold it takes no dense step", "dense" not in sk["skeleton"])

        print("\n-- the module's title: English in an English course, the programme's own only in a Latvian one")
        lv_t, en_t, plan_t = "Sašķidrinātās gāzes fizikālās īpašības", "Physical properties of liquefied gases", "Liquefied gas properties"
        ct = course(tmp, "titles", [("2.1", "State the purpose of the muster list")], 1, 0, hour=45, module=2)
        wt = os.path.join(ct, "working_claude")
        arch_t = cs.load(os.path.join(wt, "architecture.json"))
        prog_t = cs.load(os.path.join(wt, "programme.json"))
        prog_t["topics"]["2"].update(title=lv_t, title_en=en_t)
        cs.save(os.path.join(wt, "programme.json"), prog_t)
        cs.save(os.path.join(wt, "architecture.json"), arch_t)
        check("English course, Latvian title and title_en: the skeleton's title is title_en", ms.build(ct, 2)["title"] == en_t,
              ms.build(ct, 2)["title"])
        arch_t["modules"][0]["title"] = plan_t
        cs.save(os.path.join(wt, "architecture.json"), arch_t)
        check("... the architecture's module title comes before title_en", ms.build(ct, 2)["title"] == plan_t)
        prog_t["topics"]["2"].pop("title_en")
        cs.save(os.path.join(wt, "programme.json"), prog_t)
        arch_t["modules"][0].pop("title")
        cs.save(os.path.join(wt, "architecture.json"), arch_t)
        check("... with neither, the programme's title", ms.build(ct, 2)["title"] == lv_t)
        prog_t["topics"]["2"]["title_en"] = en_t
        cs.save(os.path.join(wt, "programme.json"), prog_t)
        arch_t["course"]["course_language"] = "Latvian"
        arch_t["modules"][0]["title"] = plan_t
        cs.save(os.path.join(wt, "architecture.json"), arch_t)
        check("a Latvian course keeps the programme's own title", ms.build(ct, 2)["title"] == lv_t)

        print("\n-- the command")
        code, out = quiet(ms.main, ["make", c, "--module", "3"])
        check("make refuses a script that is there", code == 2 and "--force" in out, out)
        code, out = quiet(ms.main, ["make", c, "--module", "3", "--force"])
        old = os.listdir(cs.paths(c, 3)["old"])
        check("... --force keeps the old one in script/old and writes the skeleton", code == 0 and len(old) == 1
              and cs.load(cs.paths(c, 3)["script"])["skeleton"], (code, out, old))
        code, out = quiet(ms.main, ["show", c, "--module", "3"])
        check("show prints the outline, nothing written", code == 0 and "MC" in out and "recap" in out, out[:300])
        code, out = quiet(ms.main, ["make", c1, "--module", "9"])
        check("a module the ILO map does not have: exit 2, said", code == 2 and "no Sub-ILOs" in out, out)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("\n%s" % ("all passed" if not FAILS else "%d failed: %s" % (len(FAILS), ", ".join(FAILS))))
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
