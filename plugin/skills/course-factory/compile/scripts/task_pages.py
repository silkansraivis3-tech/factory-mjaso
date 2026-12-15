# -*- coding: utf-8 -*-
"""The trainee task pages of a module, built from its approved script - the words are typed once (L29).

Used by compile_module.py: every task slide that opens a set of questions (SC1, SC2 ..., MC, FA) gets its one page -
tasks\\sc1_<title>.html, assessment\\check.html, assessment\\final.html - with the factory's shared task engine
(course-task-ux/assets/gb_task.js + gb_task.css, installed by design_system.py like gb_deck.js). A page is only its
questions as markup; how a trainee answers, grading, the result ring and the classroom messages are the engine's.

THE BUILD SHEET, PER QUESTION (working_claude\\script\\M01.build.json "screens", keyed by the question's id)
  A question answered ON a picture names it, like a slide:
    "q01": {"figure": "assets/fig/m01_ga.svg"}                    tap the picture (hotspot, spot_the_hazard)
    "q03": {"figure": "assets/fig/m01_ga.svg", "areas": {"Funnel": [15.7, 0.9, 6.7, 15.0]}}
    "m01": {"figure": "assets/fig/m01_ga.svg", "labels": {"Fuel tank": {"at": "sp-tank", "box": [41.7, 85.8, 16.7]}}}
  An answer's place on the drawing is found by itself: the drawing's element whose data-name is the answer's words
  (or "at": its id), and in it the shape with class "hit" - a rect or circle. Anything the drawing does not name
  gets its box in the build sheet: [left, top, width, height] in % of the drawing. A label box ("box": [left, top,
  width]) is placed by the compiler when not given: above the drawing's middle line in the top row, else the bottom.
  The drawing's own labels (#labels, or anything marked data-task-hide) are hidden on the task - they give the answer.
  An element of the drawing can also be named by its id: "areas": {"Accommodation": "hs-acc"}; its shape may be a rect,
  a circle or a path of straight lines, and a group's translate() is followed.
  Beside a picture (set_value, find_the_fault, panel_operate) the "figure" is optional and shown above the task.

  WHAT A "figure" CAN BE (2.43.0)
    a drawing  "assets/fig/m01_ga.svg"           places found by data-name + class "hit", as above
    a REAL PHOTOGRAPH  "assets/img/pump_room.jpg"   a .jpg / .png / .webp in the module's assets/img with its record in
        assets/img/_photo_meta.json - for tap the place, spot the hazard, read the instrument, label the drawing, a
        picture beside any other question and over a compare column ("figures": {"Plan A": "assets/img/a.jpg"}).
        Its places are boxes in % of the photograph - there is no drawing to find them on:
        "q01": {"figure": "assets/img/pump_room.jpg", "areas": {"Relief valve": [62.5, 31, 12, 18]}}
        A photograph that is not there, has no record, or was made by an image model is reported, never invented.
        It opens full screen only by its corner button (a tap stays the answer); the viewer shows its credit.
    a figure-kit drawing  "m04_chart.kit.json"  the very spec the deck plays, drawn still at its last step
        ("kit_step": 2 or a word of a step's title for another), places = the spec's part ids or the words a part is
        drawn with ("areas": {"Funnel": "ga1"}), "unlabel": "answers" | "all" | ["P1", "V2"] takes the words off the
        drawing so it does not give the answer away - "answers" (2.49.1) only the parts the answers name and their callouts,
        "all" every part's words and every free `text` part; "answers" and a list are laid out and then hidden by the kit
        (spec "ghost", 2.50.4), so the words left stay where the deck has them. The engine lays each area on the drawn part.
    "q04": {"step": 0.5}                                          the dial's step (default: worked out from the tolerance)
    "q10": {"states": {"Purge mode": ["Off", "Sweep", "Hold"]}, "start": {"Vent fan": "stopped"}}   a panel's positions
  ANSWERS THAT ARE PICTURES: "q02": {"figures": {"LNG": "assets/img/lng.jpg", "CNG": "assets/img/cng.jpg", "Coal": ...}}
  makes each answer of a choose one / choose all a tile to tap - its picture and its words; on a true-or-false question
  the claims' pictures go behind the cards. Every answer has one or the sheet is reported; the grading is unchanged.
  THE LOOK: every question's screen is white (gb_task.css), one surface to a page; "q04": {"theme": "navy"} asks
  for the dark one where a photograph needs it. A screen with no picture, or with a flat
  drawing as its picture, is said at build: a task screen shows the thing it asks about (blueprints.json "tasks", L67).
  The page sets: "pass_mark": 70 at the top of the build sheet (checks; default 70), "try_tablet": true|false on the
  task slide's entry (default: the course's first self-check opens with "try your tablet first").

THE KEYS (classroom-system.json task_page.answer_keys) - data-key = gb_key(question id, the item's words, value):
  choose / tap the picture / a gap's words / a reason / a step's action / a line of the document / the faulty part /
  a card that belongs in the plan / the moment to stop 1 right, 0 wrong; put in order the place 1, 2, 3; match the left
  side's words; sort into groups the group's name; label the drawing the place's id; operate the panel the control's
  name for the position it must end in ("-" for the others); set the value one key per accepted step, over the unit
  and the value. A card that is right or wrong AND has a place (build the plan, rebuild the incident) carries its place
  in data-place (0 = it stays out of the plan).

A TEAM TASK (2.39.0) - a task slide with "team" in the script - gets the task-mode / task-roles / task-scope metas
(classroom-system.json team_task) and a bar at the top the engine fills from the classroom's gb-team: the team's name
and the trainee's role. No team arrives: it runs as an individual task.

EVERY WAY OF ANSWERING IS COMPILED (2.38.0) - the nineteen of media-and-tasks.json, exactly what content_script.py
accepts; a question is one or more parts (a scenario's steps, the incident's order and then its stop point), each
with its own Check.
"""
from __future__ import annotations

import io
import json
import os
import re
import struct
import sys

import compile_module as cm
import kit3d_still
import content_script as cs
import interact_pages as ip       # the GB_MECH mechanics of gb_task.js

ENGINE = ("gb_task.css", "gb_task.js")                 # the one task engine (course-task-ux/assets)
PAGE_CSS = ("tokens.css", "gb_page.css", "gb_task.css")
# the two looks of a task screen (gb_task.css): white, the page's one surface, and Navy for a screen whose photograph
# needs the dark; a question's build sheet asks for it ("theme": "white" | "navy")
THEMES = {"white": "th-w", "navy": "th-n"}
BUILT = {"single_choice", "read_instrument", "multi_select", "hotspot", "spot_the_hazard",
         "match", "categorise", "label_diagram", "order",
         "cloze", "choose_and_justify", "scenario", "set_value", "find_the_fault", "spot_the_error",     # 2.38.0
         "build_the_plan", "timeline", "compare", "panel_operate", "fill_matrix"} | set(ip.TYPES)    # 2.74.0 - the interactive types
assert BUILT == set(cs.USES), "every way of answering an approved script can hold is compiled"
ON_PICTURE = {"hotspot", "spot_the_hazard", "label_diagram"}
# the ways of answering that are not answered ON a picture but may show one above their controls ("figure" in the build sheet)
ABOVE = {"match", "categorise", "order", "cloze", "choose_and_justify", "scenario", "spot_the_error", "build_the_plan", "timeline"}
IP_ABOVE = {"critique", "calculate", "true_false"}   # of the GB_MECH ways, those that may show the build sheet's "figure": inside the lab (first column, beside the claims, left of the card), never over it - gb_task.css
BESIDE_ABOVE = ("categorise", "order", "match")      # of those, the ways of answering that lay their picture beside on landscape
DEFAULT_PASS = 70
# 2.46.0 (IGF M01-M03): a drawing to tap that is narrower than this (width / height) takes the screen's height with the
# explanation beside it (gb_task.css data-pic="side"); a list of MANY rows or more to order, build or match has its
# numbered places beside the cards (data-many) - eight rows needed a scroll to reach the cards at 1280 x 800
SIDE_AR, MANY = 1.8, 6
# 2.138.0 - five steps to put in order already ran the bank under the Check bar at 1024 x 768 (IT course M04 check m07: the
# tray of actions was cut, two visible, and nothing showed it scrolled): an order of ORDER_MANY steps has its bank beside
ORDER_MANY = 5
# five pairs to match are as tall as five steps to order: the names stacked over the cards ran 1088 px at 1024 x 768 and the
# cards went down behind the Check bar (PPP M04 sc3 q1), so a match of MATCH_MANY pairs has its cards beside the names
MATCH_MANY = 5
# 2.138.0 - a labelled drawing (with its label rows) narrower than this puts its cards in a column beside it (gb_task.css
# data-pic="lab"): stacked above the cards it was only (100vh - 400px) tall - small, with tiny labels and long leaders
LAB_SIDE_AR = 1.9


def many(n, how="1", at=MANY):
    return ' data-many="%s"' % how if n >= at else ""


def ga_class(fig):
    """the picture's frame; a figure-kit drawing is a dark screen there too (gb_task.css .kitfig)"""
    return "ga kitfig" if fig and fig.kind == "kit" else "ga"
# the task screen's own words - the engine's are in gb_task.js, overridden per language by GB_ANSWER_TEXT
WORDS = {"en": {
    "back": "Back", "try_title": "Try your tablet first", "try_tap": "Tap here",
    "try_1": "Tap the big blue circle.", "try_drag": "Drag me",
    "try_2": "Drag the box into the frame. Or tap the box, then tap the frame.",
    "try_hello": "Well done. You are ready for the self-check.",
    "pass": "Pass mark {pass} % – {need} of {total} right",
    "score": "Your score", "score_note": "Your score is for you only. Look at the questions below and ask your instructor about any you missed.",
    "again": "Start again", "start_self": "Start the self-check", "start_check": "Start the check",
    "module_n_check": "Module {n} check",
    "gap_n": "Gap {n}", "cloze_say": "Tap a gap, then choose the words that fit it.",
    "your_action": "What you do", "your_reason": "Why",
    "step_n": "Step {n} of {of}",
    "less": "Less", "more": "More", "decimal": ".",
    "symptoms": "What you notice", "fault_say": "Tap a part to check it. Then tap “This is the fault” on the part that is faulty.",
    "tap_to_check": "Tap to check", "is_fault": "This is the fault",
    "errors_say": "Tap every line that is wrong. Tap it again to take the mark off.",
    "errors_n_say": "{n} lines of this document are wrong. Tap each of them. Tap a line again to take the mark off.",
    "errors_1_say": "One line of this document is wrong. Tap it. Tap it again to take the mark off.",
    "order_n_say": "Put the {n} cards in order: drag each card to its number, or tap a card, then tap its number.",
    "team_roles": "Your team's roles", "team_debrief": "Talk it over as a team",
    "team_debrief_note": "Before you hand in, agree on an answer to each question. Your instructor will ask your team.",
    # 2.138.0 - the line that says what to do on a drag task (IT course M02 q04 / check m02: nothing on screen said to drag)
    "order_say": "Drag each card to its number. Or tap a card, then tap its number.",
    "sort_say": "Drag each card into the box it belongs to. Or tap a card, then tap the box.",
    "match_say": "Drag each card to its match. Or tap a card, then tap its place.",
    "plan_say": "Put the cards that belong into the plan, in order. Not every card belongs – leave those where they are.",
    "timeline_order": "1. Put the events in the order they happened.",
    "timeline_stop": "2. Now tap the event where it should have been stopped.",
    "panel_say": "Put every control in the position it must end in.",
    "matrix_say": "Tap a value, then tap the cells that take it. Tap a filled cell again to clear it.", "matrix_values": "Values",
    "plan_unused": "Not used - the cards that do not belong stay here",
    "compare_what": "What is compared", "choose": "Choose",
    "then_wait": "What happens after your choice shows here.",
    "team_tap": "Tap your own role.",
    # the line under the question that says what to do, for every way of answering (what_to_do)
    "one_say": "Tap the one answer that is right.",
    "choose_n": "Tap the {n} answers that are right.",
    "instrument_say": "Read the display, then tap the answer that matches it.",
    "hot_say": "Tap the right place on the picture.",
    "hot_n_say": "Tap the {n} right places on the picture.",
    "hazard_say": "Find the {n} hazards in the picture. Tap each one.",
    "hazard_1_say": "Find the hazard in the picture and tap it.",
    "label_say": "Drag each label to its place on the drawing. Or tap a label, then tap its place.",
    "justify_say": "Tap what you would do. Then tap the reason why.",
    "scenario_say": "Read each step and tap what you would do. The next step follows.",
    "dial_say": "Drag the slider, or tap − and +, until it shows the value.",
    "compare_say": "Compare the columns. Then tap the option you choose at the top of its column.",
    "tf_say": "Is each card true or false? Flick it right for true, left for false – or tap a side.",
    "critique_say": "Read each sentence. Keep it if it is right, or tap the correction that makes it right.",
    "map_say": "Tap the part on the drawing. Your first tap is your answer.",
    "calc_say": "Work it out from what is on the screen. Give your answer in {unit}, {round}.",
    "calc_say_plain": "Work it out from what is on the screen. Give your answer {round}.",
    "round_0": "as a whole number", "round_1": "to 1 decimal place", "round_n": "to {n} decimal places",
    "sure_ask": "How sure are you?", "sure0": "Guessing", "sure1": "Fairly sure", "sure2": "Certain",
    "grp_ask": "Which group are you in?", "grp_note": "Tap your group. You get the questions for your group.",
    "grp_change": "Change"},
    # PROVISIONAL (2.40.0) - written by Claude, to be checked by a native speaker: compile/TRANSLATIONS_REVIEW.md
    "lv": {
    "back": "Atpakaļ", "try_title": "Vispirms izmēģini planšeti", "try_tap": "Pieskaries šeit",
    "try_1": "Pieskaries lielajam zilajam aplim.", "try_drag": "Velc mani",
    "try_2": "Ievelc kartīti rāmī. Vai pieskaries kartītei, tad rāmim.",
    "try_hello": "Labi! Vari sākt paškontroli.",
    "pass": "Ieskaites slieksnis {pass} % – {need} no {total} pareizi",
    "score": "Tavs rezultāts", "score_note": "Rezultāts ir tikai tev. Apskati jautājumus zemāk un pajautā instruktoram par tiem, kas neizdevās.",
    "again": "Sākt no jauna", "start_self": "Sākt paškontroli", "start_check": "Sākt pārbaudi",
    "module_n_check": "{n}. moduļa pārbaude",
    "gap_n": "{n}. tukšā vieta", "cloze_say": "Pieskaries tukšajai vietai, tad izvēlies vārdus, kas tur der.",
    "your_action": "Ko tu dari", "your_reason": "Kāpēc",
    "step_n": "{n}. solis no {of}",
    "less": "Mazāk", "more": "Vairāk", "decimal": ",",
    "symptoms": "Ko tu pamani", "fault_say": "Pieskaries daļai, lai to pārbaudītu. Tad bojātajai daļai pieskaries “Šī ir kļūme”.",
    "tap_to_check": "Pieskaries, lai pārbaudītu", "is_fault": "Šī ir kļūme",
    "errors_say": "Pieskaries katrai kļūdainajai rindai. Pieskaries vēlreiz, lai atzīmi noņemtu.",
    "plan_say": "Saliec plānā vajadzīgās kartītes pareizā secībā. Ne visas kartītes der – tās atstāj, kur ir.",
    "timeline_order": "1. Sakārto notikumus secībā, kādā tie notika.",
    "timeline_stop": "2. Tagad pieskaries notikumam, kurā tas bija jāaptur.",
    "panel_say": "Iestati katru vadības elementu stāvoklī, kurā tam jābūt beigās.",
    "sure_ask": "Cik pārliecināts tu esi?", "sure0": "Minu", "sure1": "Diezgan pārliecināts", "sure2": "Pilnīgi pārliecināts"},
    "ru": {
    "back": "Назад", "try_title": "Сначала попробуй планшет", "try_tap": "Коснись здесь",
    "try_1": "Коснись большого синего круга.", "try_drag": "Перетащи меня",
    "try_2": "Перетащи карточку в рамку. Или коснись карточки, затем рамки.",
    "try_hello": "Отлично! Можно начинать самопроверку.",
    "pass": "Проходной балл {pass} % – {need} из {total} правильно",
    "score": "Твой результат", "score_note": "Результат — только для тебя. Посмотри вопросы ниже и спроси инструктора о тех, где была ошибка.",
    "again": "Начать заново", "start_self": "Начать самопроверку", "start_check": "Начать проверку",
    "module_n_check": "Проверка по модулю {n}",
    "gap_n": "Пропуск {n}", "cloze_say": "Коснись пропуска, затем выбери подходящие слова.",
    "your_action": "Что ты делаешь", "your_reason": "Почему",
    "step_n": "Шаг {n} из {of}",
    "less": "Меньше", "more": "Больше", "decimal": ",",
    "symptoms": "Что ты замечаешь", "fault_say": "Коснись узла, чтобы проверить его. Затем на неисправном узле нажми «Это неисправность».",
    "tap_to_check": "Коснись, чтобы проверить", "is_fault": "Это неисправность",
    "errors_say": "Коснись каждой строки с ошибкой. Коснись ещё раз, чтобы снять отметку.",
    "plan_say": "Разложи нужные карточки в план по порядку. Не все карточки подходят – их оставь на месте.",
    "timeline_order": "1. Расставь события в том порядке, в котором они произошли.",
    "timeline_stop": "2. Теперь коснись события, на котором его надо было остановить.",
    "panel_say": "Установи каждый орган управления в положение, в котором он должен остаться.",
    "sure_ask": "Насколько ты уверен?", "sure0": "Угадываю", "sure1": "Довольно уверен", "sure2": "Уверен"}}
# new words are written in English only: a language without one shows the English word
assert all(set(WORDS[k]) <= set(WORDS["en"]) for k in WORDS), "a language has only words English has"
WORDS = {k: dict(WORDS["en"], **v) for k, v in WORDS.items()}
e, a = cm.e, cm.a


# ------------------------------------------------------------------ the sets
def sets(script):
    """[(task slide, code, [questions])] in the script's order - a set's questions follow its task slide"""
    out, by = [], {}
    for s in script["screens"]:
        if s["kind"] == "task-slide" and (s.get("opens") or "").strip():
            by[s["opens"].strip()] = (s, [])
            out.append(s["opens"].strip())
    for s in script["screens"]:
        if s["kind"] in cs.TASKS:
            code = (s.get("set") or "").strip() or {"self-check": "SC1", "module-check": "MC", "final": "FA"}[s["kind"]]
            if code in by:
                by[code][1].append(s)
    return [(by[c][0], c, by[c][1]) for c in out if by[c][1]]


def short_title(t):
    t = t or ""
    s = t.split(" - ", 1)[1] if " - " in t else t
    return s[:1].upper() + s[1:]


def shuffle(sid, items, key=lambda x: x):
    """the tablet shows items out of order - always the same order for the same script (one script, one file)"""
    if len(items) < 2:
        return list(items)
    out = sorted(items, key=lambda x: cs.gb_key(sid, key(x), "order"))
    if [key(x) for x in out] == [key(x) for x in items]:
        out = out[1:] + out[:1]
    return out


# ------------------------------------------------------------------ the drawing
NUM = r"-?\d+(?:\.\d+)?"


def attr(tag, name):
    m = re.search(r'\b%s\s*=\s*"([^"]*)"' % re.escape(name), tag)
    return m.group(1) if m else None


def viewbox(svg):
    m = re.search(r"<svg\b[^>]*>", svg)
    vb = attr(m.group(0), "viewBox") if m else None
    if not vb:
        return None
    try:
        x, y, w, h = (float(v) for v in re.split(r"[\s,]+", vb.strip()))
        return x, y, w, h
    except ValueError:
        return None


def element(svg, eid, key="id"):
    """the markup of the element with this id - a whole <g> with what is in it (key: the attribute that names it)"""
    m = re.search(r'<(\w+)\b[^>]*(?<![\w-])%s="%s"[^>]*?(/?)>' % (key, re.escape(eid)), svg)
    if not m:
        return None
    if m.group(2) == "/" or m.group(1) != "g":
        return m.group(0)
    depth, i = 1, m.end()
    for t in re.finditer(r"<(/?)g\b[^>]*?(/?)>", svg[m.end():]):
        if t.group(2) == "/":
            continue
        depth += -1 if t.group(1) else 1
        if not depth:
            return svg[m.start():m.end() + t.end()]
    return svg[m.start():]


def named(svg, name):
    """the id of the drawing's element named this (data-name), case and spaces ignored"""
    want = re.sub(r"\s+", " ", name).strip().lower()
    for m in re.finditer(r"<\w+\b[^>]*>", svg):
        dn, i = attr(m.group(0), "data-name"), attr(m.group(0), "id")
        if dn and i and re.sub(r"\s+", " ", dn).strip().lower() == want:
            return i
    return None


def path_box(d):
    """(x, y, w, h) of a path written in absolute M / L / H / V / Z (a room's outline, a pipe) - None for curves or
    relative moves, which are left to a rect or circle of class "hit" """
    if not d or re.search(r"[^MLHVZ\d\s,.\-eE]", d):
        return None
    xs, ys, x, y = [], [], 0.0, 0.0
    for cmd, args in re.findall(r"([MLHVZ])([^MLHVZ]*)", d):
        n = [float(v) for v in re.findall(NUM, args)]
        if cmd in "ML":
            for i in range(0, len(n) - 1, 2):
                x, y = n[i], n[i + 1]
                xs.append(x), ys.append(y)
        elif cmd == "H":
            for v in n:
                x = v
                xs.append(x), ys.append(y)
        elif cmd == "V":
            for v in n:
                y = v
                xs.append(x), ys.append(y)
    return (min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys)) if xs else None


def shift(tag):
    """the translate(x y) a tag moves what is in it by"""
    m = re.search(r"translate\(\s*(%s)(?:[\s,]+(%s))?\s*\)" % (NUM, NUM), attr(tag, "transform") or "")
    return (float(m.group(1)), float(m.group(2) or 0)) if m else (0.0, 0.0)


def shape_box(el):
    """(x, y, w, h) of the element's tappable shape: class "hit" first, else the element itself (rect / circle /
    path) - moved by the element's own translate() and the shape's"""
    tags = re.findall(r"<(?:rect|circle|ellipse|path)\b[^>]*>", el)
    hit = [t for t in tags if "hit" in (attr(t, "class") or "").split()] or tags[:1]
    if not hit:
        return None
    t = hit[0]
    try:
        if t.startswith("<rect"):
            box = tuple(float(attr(t, k) or 0) for k in ("x", "y", "width", "height"))
        elif t.startswith("<path"):
            box = path_box(attr(t, "d"))
            if box is None:
                return None
        else:
            r = float(attr(t, "r") or 0)
            rx, ry = float(attr(t, "rx") or r), float(attr(t, "ry") or r)
            cx, cy = float(attr(t, "cx") or 0), float(attr(t, "cy") or 0)
            box = cx - rx, cy - ry, 2 * rx, 2 * ry
    except ValueError:
        return None
    (ax, ay), (bx, by) = shift(re.match(r"<[^>]*>", el).group(0)) if el != t else (0.0, 0.0), shift(t)
    return box[0] + ax + bx, box[1] + ay + by, box[2], box[3]


def pct_box(box, vb, pad=8.0, min_px=56.0, width_px=1240.0):
    """a shape in the drawing's units as [left, top, width, height] in %, grown to a 56 px tap target (L42)"""
    x, y, w, h = box
    vx, vy, vw, vh = vb
    px = width_px / vw                                  # pixels per drawing unit at the tablet's width
    grow_w = max(pad, (min_px / px - w) / 2.0)
    grow_h = max(pad, (min_px / px - h) / 2.0)
    x, w = max(vx, x - grow_w), w + 2 * grow_w
    y, h = max(vy, y - grow_h), h + 2 * grow_h
    w, h = min(w, vx + vw - x), min(h, vy + vh - y)
    return [round(100.0 * (x - vx) / vw, 2), round(100.0 * (y - vy) / vh, 2), round(100.0 * w / vw, 2), round(100.0 * h / vh, 2)]


BAND_PX, BOX_PX, WIDTH_PX = 64.0, 56.0, 1240.0     # a label row above and below the drawing; the box; the drawing's widest
LAB_PX = 400.0                                       # the labelled drawing's height at 1280 x 800: 100vh - 400px (gb_task.css .ga.lab)


def ppu(vb):
    """px per drawing unit at 1280 x 800 - the drawing is as wide as the screen allows, or as tall as .ga.lab allows"""
    return min(WIDTH_PX / vb[2], LAB_PX / vb[3])


def band_vb(vb, side=0.0):
    """the drawing's view box with a band above and below it for the empty label boxes, so none covers what is drawn -
    and `side` drawing units either side when the label rows reach past the drawing (label_side, 2.50.6)"""
    x, y, w, h = vb
    w += 2 * side
    band = BAND_PX * h / (LAB_PX - 2 * BAND_PX)          # when the height decides the size
    if LAB_PX / (h + 2 * band) > WIDTH_PX / w:            # the width decides it
        band = BAND_PX * w / WIDTH_PX
    return (x - side, y - band, w, h + 2 * band)


def with_bands(body, vb, side=0.0):
    """label the drawing: a band above and below it for the empty label boxes, so no box covers what is drawn"""
    nvb = band_vb(vb, side)
    body = re.sub(r'(<svg\b[^>]*\bviewBox=")[^"]*(")', lambda m: m.group(1) + "%g %g %g %g" % nvb + m.group(2), body, count=1)
    return body, nvb


# ------------------------------------------------------------------ the picture of a task (2.43.0)
class Fig(object):
    """what a question's "figure" is, however it is made: a drawing (.svg), a REAL PHOTOGRAPH (.jpg .png .webp), or a
    figure-kit drawing (*.kit.json - the very spec the deck plays, drawn still)
      kind   "svg" | "img" | "kit"          name  what makes two questions share it     vb  (x, y, w, h) - the units the
      areas are worked out in (a photograph: its pixels)      svg  the drawing's markup, for finding places on it
      parts  {answer words: part id}, a kit drawing's parts   make(shared, uid) -> the markup as the page carries it"""

    def __init__(self, kind, name, vb, make, svg=None, parts=None, ids=()):
        self.kind, self.name, self.vb, self.make, self.svg, self.parts, self.ids = kind, name, vb, make, svg, parts or {}, set(ids)
        self.spec_parts = []
        self.credit = ""                                # a photograph's credit line, shown under it (2.49.2)
        self.raw_vb = None                              # the view box before its label bands (2.50.6, label_side)

    def html(self, shared=False, uid=""):
        return self.make(shared, uid or self.name)

    def ar(self):
        """' style="--ar:1.6"' - the shape of the picture, so the frame is as large as the screen allows"""
        return ' style="--ar:%.3f"' % (self.vb[2] / self.vb[3]) if self.vb else ""


def image_size(path):
    """(width, height) of a .png .jpg .webp .gif from its header, no imaging library - None when it cannot be read"""
    try:
        f = io.open(path, "rb")
    except OSError:
        return None
    with f:
        head = f.read(32)
        if head[:8] == b"\x89PNG\r\n\x1a\n":
            return struct.unpack(">II", head[16:24])
        if head[:6] in (b"GIF87a", b"GIF89a"):
            return struct.unpack("<HH", head[6:10])
        if head[:4] == b"RIFF" and head[8:12] == b"WEBP":
            kind = head[12:16]
            if kind == b"VP8X":
                return 1 + int.from_bytes(head[24:27], "little"), 1 + int.from_bytes(head[27:30], "little")
            if kind == b"VP8L":
                bits = int.from_bytes(head[21:25], "little")
                return (bits & 0x3FFF) + 1, ((bits >> 14) & 0x3FFF) + 1
            if kind == b"VP8 ":
                w, h = struct.unpack("<HH", head[26:30])
                return w & 0x3FFF, h & 0x3FFF
            return None
        if head[:2] == b"\xff\xd8":                       # walk the segments to the frame header
            f.seek(2)
            while True:
                b = f.read(1)
                if not b:
                    return None
                if b != b"\xff":
                    continue
                m = f.read(1)
                while m == b"\xff":
                    m = f.read(1)
                if not m:
                    return None
                if m in (b"\xd8", b"\x01") or b"\xd0" <= m <= b"\xd7":
                    continue
                n = f.read(2)
                if len(n) < 2:
                    return None
                if b"\xc0" <= m <= b"\xcf" and m not in (b"\xc4", b"\xc8", b"\xcc"):
                    d = f.read(5)
                    return (struct.unpack(">HH", d[1:5])[1], struct.unpack(">HH", d[1:5])[0]) if len(d) == 5 else None
                f.seek(struct.unpack(">H", n)[0] - 2, 1)
    return None


def photo_alt(meta):
    """2.49.1 - a task photograph's alt text when the build sheet gives none: what the photo's own record says it shows
    (its description's first sentence, else its name / about / shows)"""
    meta = meta or {}
    alt = cm.first_sentence(meta.get("description"))
    if not alt:
        for k in ("name", "about", "shows"):
            v = meta.get(k)
            v = ", ".join(str(x) for x in v) if isinstance(v, (list, tuple)) else v
            if isinstance(v, str) and v.strip():
                alt = v.strip()
                break
    return alt


def photo_fig(q, b, rel, mdir, probs, where, bands=False, wrap=False, side=0.0, still=False):
    """a REAL photograph of real equipment as the picture of a task: the file is in the module (read_figure reported it
    when it is not), its record is assets\\img\\_photo_meta.json - a missing record is reported, never invented. Its
    credit goes into the full-screen viewer (gb_deck.js viewer); what it shows (the record's "description") does not - on a task
    it could give the answer away. (2.73.2) A generated picture is used like a photograph - the owner fixes it after."""
    meta = cm.photo_meta(mdir, rel)
    if not meta and not still:                         # a still of a 3D scene is drawn by the build: no record to keep
        probs.append("%s: the photograph %s has no record in %s - add its source, licence and what it shows; a photograph is "
                     "never shown on a task without its record" % (where, rel, os.path.join(os.path.dirname(rel), "_photo_meta.json").replace("/", "\\")))
    # 2.73.2 (owner, 2026-10-28: "about equipment, first generate, then we will fix them") - a photorealistic generated
    # picture may carry a task too; the operator's picture review (MNN_VISUAL_NEEDS.md, "generated") is where it is fixed
    credit = b.get("credit") or cm.credit_line(meta)
    if meta and meta.get("attribution_required") and not credit:
        probs.append("%s: the photograph %s needs a credit line, and _photo_meta.json does not give one" % (where, rel))
    size = image_size(os.path.join(mdir, rel))
    if not size:
        probs.append("%s: the size of the photograph %s cannot be read (is it a .jpg, .png or .webp?) - the places on it cannot be worked out" % (where, rel))
        size = (4, 3)
    name = cm.slug(rel)
    alt = b.get("alt") or q.get("visual") or photo_alt(meta) or (b.get("reuse_why") or b.get("why_text") if still else "")
    if not alt:
        probs.append("%s: the photograph %s has no alt text - put \"alt\" in the build sheet's entry (or a \"description\" in its "
                     "record in _photo_meta.json): a screen reader reads nothing there otherwise" % (where, rel))
    cred =' data-credit="%s"' % a(credit) if credit else ""
    if wrap:                                           # labels need a band round the picture: the photo inside a drawing
        w, h = 1000.0, round(1000.0 * size[1] / size[0], 2)
        body = ('<svg viewBox="0 0 %g %g" role="img" aria-label="%s" data-audit-ignore%s><image href="../%s" x="0" y="0" width="%g" height="%g" '
                'preserveAspectRatio="none"/></svg>' % (w, h, a(alt), cred, a(rel), w, h))
        return svg_fig(body, name, (0.0, 0.0, w, h), where, rel, probs, bands, side)
    fig = Fig("img", name, (0.0, 0.0, float(size[0]), float(size[1])),
              lambda shared, uid: '<img class="taskfig" src="../%s" alt="%s"%s%s>' % (
                  a(rel), a(alt), ' data-fig="%s"' % a(name) if shared else "", cred))
    fig.credit = credit if not (meta and cm.is_generated(meta)) else ""
    return fig


# a word on a drawing with the box drawn right behind it (a numbered tag, a name plate): both go, or the box is left as a
# bare shape. The box is a <rect> or <circle> just before the word, marked data-label or classed tag/label/badge/plate.
LABEL_BOX = r'(?:<(?:rect|circle|ellipse)\b(?=[^>]*(?:data-label=|class="[^"]*(?:tag|label|lbl|badge|plate)))[^>]*/>\s*)?'
SVG_TEXT = re.compile(LABEL_BOX + r"<text\b[^>]*?(?:/>|>.*?</text>)", re.S)


def svg_unlabel(body, b, probs, where, rel):
    """an authored drawing without the words of the parts "unlabel" names: "all" - every <text>; a list of part ids, or
    "answers" (the parts "areas" / "labels" name) - the <text> inside the part (found by its id or its data-k) and any
    <text data-label="the part's id"> elsewhere"""
    hide = b.get("unlabel")
    if hide in (None, False):
        return body
    if hide == "all":
        return SVG_TEXT.sub("", body)
    if hide == "answers":
        hide = [g for v in list((b.get("areas") or {}).items()) + [(k, (x or {}).get("at") if isinstance(x, dict) else x)
                                                                 for k, x in (b.get("labels") or {}).items()]
                for g in [v[1] if isinstance(v[1], str) else named(body, str(v[0]))] if g]
    elif not isinstance(hide, list):
        probs.append("%s: \"unlabel\" is \"answers\", \"all\" or a list of part ids" % where)
        return body
    gone = 0
    for pid in hide:
        part = element(body, pid) or element(body, pid, "data-k")
        if part:
            bare = SVG_TEXT.sub("", part)
            gone += part != bare
            body = body.replace(part, bare, 1)
        marked = re.compile(LABEL_BOX + r'<text\b[^>]*(?<![\w-])data-label="%s"[^>]*?(?:/>|>.*?</text>)' % re.escape(pid), re.S)
        gone += len(marked.findall(body))
        body = marked.sub("", body)
        shapes = re.compile(r'<(?:rect|circle|ellipse)\b[^>]*(?<![\w-])data-label="%s"[^>]*/>\s*' % re.escape(pid))
        gone += len(shapes.findall(body))
        body = shapes.sub("", body)
    if not gone:
        probs.append("%s: \"unlabel\" takes no words off %s - no <text> in the parts %s, and no <text data-label=\"...\"> for them"
                     % (where, rel, ", ".join(hide) or "(none named)"))
    return body


def task_svg(body, shared=None):
    """the drawing's <svg> as a task figure: class taskfig (joined to a class the drawing has - one attribute, not two) and,
    for a figure shared with the deck, its data-fig"""
    def tag(m):
        t, extra = m.group(0), ' data-fig="%s"' % a(shared) if shared else ""
        if re.search(r'(?<![\w-])class="', t):
            t = re.sub(r'(?<![\w-])class="([^"]*)"', lambda c: 'class="taskfig %s"' % c.group(1).strip(), t, count=1)
            return t[:4] + extra + t[4:]
        return '<svg class="taskfig"' + extra + t[4:]
    return re.sub(r"<svg\b[^>]*>", tag, body, count=1)


def svg_fig(body, name, vb, where, rel, probs, bands, side=0.0):
    raw = None
    if not vb:
        probs.append("%s: the drawing %s has no viewBox - the places on it cannot be worked out" % (where, rel))
    elif bands:
        raw = vb
        body, vb = with_bands(body, vb, side)
        if side:                                       # rows past the drawing: another drawing than the one shared
            name += "-w%d" % round(side)
    fig = Fig("svg", name, vb, lambda shared, uid: task_svg(body, name if shared else None), svg=body)
    fig.raw_vb = raw
    return fig


# a kit part's words on the drawing - what "unlabel" takes off, so the drawing does not give the answer away
KIT_WORDS = ("label", "caption", "title", "tag", "labels", "cofferdamLabel", "hullLabel", "liquidLabel", "vapourLabel", "heatLabel")
# the words the kit draws as plain text in a part's body, not as a label it lays out - the only ones a ghost still loses
PLAIN_WORDS = ("title", "tag")


def kit_box(p):
    """a kit part's rough box in the drawing's units - only where the engine places the tappable area before the drawn
    part is measured (gb_task.js placeParts replaces it with the part's own box)"""
    x, y = p.get("x") or 0, p.get("y") or 0
    try:
        if p.get("w") and p.get("h"):
            return (x, y, float(p["w"]), float(p["h"]))
        r = p.get("r") or p.get("size")
        return (x - float(r), y - float(r), 2.0 * float(r), 2.0 * float(r)) if r else None
    except (TypeError, ValueError):
        return None


def kit_places(parts):
    """2.52.0 - the named places drawn inside a part, that a question may ask for by "<part id>.<place>": a side-view ga's
    house and funnel ({"G.funnel": (x, y, w, h)} in the spec's units, as kit.js draws them: the house on the deck at y, the
    funnel on the house). M01 workflow benchmark: 5 of 5 builds hand-built a % box for "Funnel" on q03."""
    out = {}
    for p in parts:
        hs = p.get("house")
        if p.get("type") != "ga" or not p.get("id") or p.get("view") == "plan" or not isinstance(hs, dict):
            continue
        try:
            gx, gy, hh = float(p.get("x") or 0), float(p.get("y") or 0), float(hs.get("h") or 0)
            out[p["id"] + ".house"] = (gx + float(hs.get("x") or 0), gy - hh, float(hs.get("w") or 0), hh)
            f = p.get("funnel")
            if isinstance(f, dict):
                fh = float(f.get("h") or 22)
                out[p["id"] + ".funnel"] = (gx + float(f.get("x") or 0), gy - hh - fh, float(f.get("w") or 18), fh)
        except (TypeError, ValueError):
            continue
    return out


def part_extent(p, grow=0.0):
    """a kit part's box (x0, y0, x1, y1): its own w x h or radius, else the corners of its path "d" (M, L, H, V, absolute)"""
    box = kit_box(p)
    if box:
        x, y, w, h = box
        return (x - grow, y - grow, x + w + grow, y + h + grow)
    d = p.get("d")
    if not isinstance(d, str):
        return None
    xs, ys, x, y = [], [], 0.0, 0.0
    for cmd, args in re.findall(r"([MLHVmlhv])([^MLHVmlhv]*)", d):
        nums = [float(n) for n in re.findall(r"-?\d+(?:\.\d+)?", args)]
        if cmd in "ML" and len(nums) >= 2:
            x, y = nums[0], nums[1]
        elif cmd == "H" and nums:
            x = nums[0]
        elif cmd == "V" and nums:
            y = nums[0]
        elif cmd.islower() and nums:                    # a relative move: the corner is unknown, so no box
            return None
        xs.append(x)
        ys.append(y)
    return (min(xs) - grow, min(ys) - grow, max(xs) + grow, max(ys) + grow) if xs else None


def answer_part_ids(b, names, ids):
    """the kit parts the answers name: the build sheet's "areas" (a part id, or the words a part is drawn with) and "labels"
    ("at": a part id) - what "unlabel": "answers" takes the words off"""
    out = set()
    for name, given in list((b.get("areas") or {}).items()) + [(k, (v or {}).get("at") if isinstance(v, dict) else v)
                                                              for k, v in (b.get("labels") or {}).items()]:
        pid = given if isinstance(given, str) else None
        pid = pid or names.get(re.sub(r"\s+", " ", str(name)).strip().lower())
        if pid in ids:
            out.add(pid)
    return out


def callouts_of(parts, answer_ids, reach=24.0):
    """the bare words (a `text` part, as id() of the part) that are an answer's callout: it points ("to": [x, y]) at the
    answer's part, it says so ("for": the part's id), or its id is T_<the part's id>"""
    boxes = [part_extent(p, reach) for p in parts if p.get("id") in answer_ids]
    gone = set()
    for p in parts:
        if p.get("type") != "text":
            continue
        to = p.get("to")
        hit = any(bx and isinstance(to, (list, tuple)) and len(to) == 2 and bx[0] <= to[0] <= bx[2] and bx[1] <= to[1] <= bx[3]
                  for bx in boxes)
        tid = p.get("id") or ""
        if hit or (p.get("for") and p["for"] in answer_ids) or (tid.startswith("T_") and tid[2:] in answer_ids):
            gone.add(id(p))
    return gone


def kit_fig(q, b, text, rel, probs, where, bands, side=0.0, fit=False):
    """a figure-kit drawing in a task: the same *.kit.json the deck plays (course-visuals/kit/SPEC.md), drawn STILL at
    the end of its last step - or of the step the build sheet names ("kit_step": 2, or a word of a step's title). The
    parts the answers are about are found by their ids; "unlabel": "all" or ["P1", "V2"] takes the words off the parts,
    so the drawing does not give the answer away. One spec, so a chart is drawn once and can never drift."""
    try:
        spec = json.loads(text)
    except ValueError as err:
        probs.append("%s: its kit figure %s is not valid JSON - %s" % (where, rel, err))
        return None
    parts = spec.get("parts") if isinstance(spec, dict) else None
    if not parts:
        probs.append("%s: its kit figure %s has no parts" % (where, rel))
        return None
    ids = [p.get("id") for p in parts if p.get("id")]
    names = {}                                          # the words of a part (before "unlabel") -> its id
    for p in parts:
        for k in ("id", "label", "tag", "title"):
            if p.get("id") and isinstance(p.get(k), str):
                names.setdefault(re.sub(r"\s+", " ", p[k]).strip().lower(), p["id"])
    places = kit_places(parts)                          # a ga's funnel and house: "G.funnel", and the word "funnel" finds it
    for pid in places:
        names.setdefault(pid.lower(), pid)
        names.setdefault(pid.split(".", 1)[1], pid)
    hide = b.get("unlabel")
    if hide not in (None, False, "all", "answers") and not isinstance(hide, list):
        probs.append("%s: \"unlabel\" is \"answers\", \"all\" or a list of part ids" % where)
        hide = None
    if isinstance(hide, list):
        for x in hide:
            if x not in ids:
                probs.append("%s: \"unlabel\" names %s, which is not a part of %s (parts: %s)" % (where, x, rel, ", ".join(ids)))
    if hide == "answers":                               # 2.49.1 - only what the answers name, and their callouts
        mine_ids = answer_part_ids(b, names, ids)
        gone = callouts_of(parts, mine_ids)
        if not mine_ids:
            probs.append("%s: \"unlabel\": \"answers\" - the build sheet's \"areas\" / \"labels\" name no part of %s, so nothing is "
                         "taken off" % (where, rel))
    if hide == "all":
        keep = []
        for p in parts:
            if p.get("type") == "text":                 # a bare caption is nothing but words: it goes
                continue
            keep.append(dict((k, v) for k, v in p.items() if k not in KIT_WORDS))
        spec = dict(spec, parts=keep)
    elif hide:
        # "answers" or a list (2.50.4): the parts keep their words and the kit lays them out with every other label, then
        # hides them (spec "ghost") - so the words left stand where the deck has them. Taking them out of the spec re-laid
        # the rest, and a label could land beside the wrong space (M01 benchmark run 4, q01 / q03). A part's title and tag
        # are plain text, not labels: they still go from the spec
        keep, ghost = [], []
        for n, p in enumerate(parts):
            mine = (id(p) in gone or p.get("id") in mine_ids) if hide == "answers" else p.get("id") in hide
            if not mine:
                keep.append(p)
                continue
            gid = p.get("id") or "_ghost%d" % n             # a callout with no id of its own
            ghost.append(gid)
            keep.append(dict([(k, v) for k, v in p.items() if k not in PLAIN_WORDS], id=gid))
        spec = dict(spec, parts=keep, ghost=ghost)
    if cs.mech(q) == "label_diagram":                   # 2.67.0 - a labelling question asks what a part is, never whether
        spec = dict(spec, parts=[dict(p, state=False) if isinstance(p, dict) and p.get("type") == "valve" and "state" not in p
                                 else p for p in spec.get("parts") or []])   # a valve is open: its OPEN / CLOSED word is in
        # the way of the leaders (gas M15 m01: two of its three failed runs); "state" in the build sheet's spec keeps it
    steps = spec.get("steps") or []
    want = b.get("kit_step", "final")
    n = len(steps)
    if isinstance(want, int) and not isinstance(want, bool):
        n = want
    elif isinstance(want, str) and want.strip() and want != "final":
        hit = [i for i, s in enumerate(steps, 1) if want.strip().lower() in str(s.get("title") or "").lower()]
        if not hit:
            probs.append("%s: \"kit_step\" %r is no step of %s - its steps: %s" % (where, want, rel, "; ".join(str(s.get("title")) for s in steps) or "none"))
        else:
            n = hit[0]
    if not 0 <= n <= len(steps):
        probs.append("%s: \"kit_step\" %s is outside the %d step(s) of %s" % (where, n, len(steps), rel))
        n = len(steps)
    try:
        size = [float(x) for x in spec.get("size") or (600, 440)]
        vb = (0.0, 0.0, size[0], size[1])
    except (TypeError, ValueError):
        probs.append("%s: the kit figure %s has no usable \"size\"" % (where, rel))
        return None
    raw = vb
    if bands:
        vb = band_vb(vb, side)
        spec = dict(spec, view=[round(v, 3) for v in vb])
    if not spec.get("label"):
        spec["label"] = cm.first_sentence(q.get("visual")) or ""
    # 2.49.7 (IGF M01 q01/q03) - "answers" takes off each question's own answers: two questions with other answers are two
    # drawings, never one shared - q03 was given q01's, which still named the vent mast it asked for
    key = json.dumps([n, sorted(mine_ids) if hide == "answers" else hide, bool(bands)] + ([round(side, 2)] if side else [])
                     + ([q["id"]] if fit else []), sort_keys=True)          # a question's own fit is its own drawing
    name = cm.slug(rel) + ("" if key == json.dumps([len(steps), None, False]) else "-" + cm.sha(key)[:6])
    data = json.dumps(spec, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")

    def make(shared, uid):
        sid = "kit-task-" + uid
        return ('<svg class="taskfig" data-kit="#%s" data-kit-step="%d"%s%s></svg><script type="application/json" id="%s">%s</script>'
                % (sid, n, ' data-fig="%s"' % a(name) if shared else "", cm.kit_svg_attrs(spec), sid, data))
    fig = Fig("kit", name, vb, make, parts=names, ids=ids + list(places))
    fig.spec_parts = parts
    fig.places = places
    fig.raw_vb = raw if bands else None
    return fig


TRY = {}            # {spec file name: spec} - drawn instead of the file and its fits: figure_fit.py measuring a candidate


def n2d_still(q, body, rel, figdir, mdir, probs, where):
    """a Fig of kind "n2d": a figure written as words and data (course-visuals/n2d), drawn by n2d.js at its last step, as the
    deck's last Next shows it - for a picture shown WITH a question, not tapped on. None, with the reason in probs"""
    spec_probs = []
    fig_html = cm.n2d_figure(body, {"id": q["id"]}, spec_probs, where, figdir, mdir)
    if spec_probs:
        probs += spec_probs
        return None
    m = re.search(r'<div class="n2d-stage" data-n2d="#([^"]+)"></div><script type="application/json" id="[^"]+">(.*?)</script>', fig_html, re.S)
    if not m:
        probs.append("%s: its 2D figure %s could not be drawn on the task page" % (where, rel))
        return None
    sid, data = m.group(1), m.group(2)
    markup = ('<div class="n2d-still" data-n2d="#%s" data-n2d-end></div><script type="application/json" id="%s">%s</script>'
              % (sid, sid, data))
    return Fig("n2d", cm.slug(rel), (0.0, 0.0, 16.0, 10.0), lambda shared, uid: markup)


def figure_for(q, b, mdir, figdir, probs, where, bands=False, wrap=False, side=0.0, show_only=False):
    """a Fig: a drawing, a real photograph or a figure-kit drawing - or None, with the reason in probs. `side`: the label
    rows reach that many drawing units past it on either side (label_side, 2.50.6). `show_only`: the picture is shown with the
    question and not tapped on or labelled, so a 2D figure (.n2d.json) can be drawn there"""
    rel = (b.get("figure") or "").strip().replace("\\", "/")
    if not rel:
        probs.append("%s: '%s' is answered on a picture - put its drawing or photograph in the build sheet (\"figure\")" % (where, q.get("mechanic")))
        return None
    body, err = cm.read_figure(mdir, rel, figdir)
    if err:
        probs.append("%s: its %s %s %s" % (where, "photograph" if rel.lower().endswith(cm.IMAGES) else "drawing", rel, err))
        return None
    if rel.lower().endswith(cm.KIT3D_SPEC):            # a task screen shows a picture: the scene drawn still, by the kit's own renderer
        png, why = kit3d_still.still_png(body, mdir, os.path.join(mdir, cm.KIT3D_PARTS.replace("/", os.sep)))
        if why:
            probs.append("%s: its 3D scene %s - %s" % (where, rel, why))
            return None
        return photo_fig(q, b, png, mdir, probs, where, bands, wrap, side, still=True)
    if rel.lower().endswith(cm.KIT_SPEC):
        # 2.52.0 - a fit figure_fit.py made for this question (INSIDE), drawn while the spec is the one it was made from;
        # TRY: a candidate figure_fit.py is measuring on the real page
        name = os.path.basename(rel)
        fit = json.dumps(TRY[name], ensure_ascii=False) if name in TRY else (
            cm.fitted(figdir, name, body, "task", q["id"]) if figdir else None)
        return kit_fig(q, b, fit or body, rel, probs, where, bands, side, fit=bool(fit))
    if rel.lower().endswith(cm.N2D_SPEC):
        if show_only:
            return n2d_still(q, body, rel, figdir, mdir, probs, where)
        probs.append("%s: '%s' is answered on a drawing with places on it, and the 2D figure %s has none to tap or label - use a "
                     "photograph or an .svg drawing there (a 2D figure can be shown beside a question)" % (where, q.get("mechanic"), rel))
        return None
    if body is None:                                   # a photograph: shipped in the module folder
        return photo_fig(q, b, rel, mdir, probs, where, bands, wrap, side)
    bare = svg_unlabel(body, b, probs, where, rel)
    return svg_fig(bare, cm.slug(rel) + ("-nolabel" if bare != body else ""), viewbox(bare), where, rel, probs, bands, side)


def area(fig, name, b, where, probs):
    """([left, top, width, height] in %, the answer's id) for one answer on the picture"""
    given = (b.get("areas") or {}).get(name)
    if isinstance(given, list) and len(given) == 4:
        return given, (b.get("ids") or {}).get(name) or cm.slug(name)
    if fig.kind == "kit":                              # a part of the spec: by id, or by the words it is drawn with
        pid = given if isinstance(given, str) else fig.parts.get(re.sub(r"\s+", " ", name).strip().lower())
        if pid not in fig.ids:
            probs.append("%s: \"%s\" is not a part of the kit figure - name its part id in the build sheet: \"areas\": {\"%s\": \"<part id>\"} "
                         "(parts: %s)" % (where, name, name, ", ".join(sorted(fig.ids))))
            return None, pid or cm.slug(name)
        part = next((p for p in (fig.spec_parts or []) if p.get("id") == pid), None)
        box = kit_box(part) if part else (getattr(fig, "places", {}) or {}).get(pid)
        return (pct_box(box, fig.vb) if box else [40.0, 40.0, 20.0, 20.0]), pid
    if fig.kind == "img":
        probs.append("%s: \"%s\" has no place on the photograph - give its box in %% of the photograph in the build sheet: "
                     "\"areas\": {\"%s\": [left, top, width, height]}" % (where, name, name))
        return None, cm.slug(name)
    svg = fig.svg or ""
    eid = given if isinstance(given, str) else named(svg, name)
    el = element(svg, eid) if eid else None
    box = shape_box(el) if el else None
    if not (box and fig.vb):
        probs.append("%s: \"%s\" is not on the drawing - give the drawing an element with data-name=\"%s\" and a "
                     "shape of class \"hit\" in it, or its box in the build sheet: \"areas\": {\"%s\": [left, top, width, height]}"
                     % (where, name, name, name))
        return None, eid or cm.slug(name)
    return pct_box(box, fig.vb), eid


# ------------------------------------------------------------------ one question
def q_head(n, q):
    return ('    <h1 class="q"><span class="num">%d</span><span class="stem" data-script-field="question">%s</span></h1>'
            % (n, e(q.get("question"))))


SAY = {"single_choice": "one_say", "read_instrument": "instrument_say", "label_diagram": "label_say",
       "choose_and_justify": "justify_say", "scenario": "scenario_say", "set_value": "dial_say", "compare": "compare_say",
       "true_false": "tf_say", "critique": "critique_say", "where_it_sits": "map_say"}
# the ways of answering whose controls carry their own what-to-do line (opts-say) in question_html
SAYS_ITSELF = {"order", "match", "categorise", "cloze", "find_the_fault", "spot_the_error", "build_the_plan", "fill_matrix",
               "panel_operate", "timeline"}


def what_to_do(q, w):
    """the line under the question that says what the trainee does, for a way of answering whose controls do not say it
    themselves - '' for those that have their own (order, sort, match, cloze, fault, errors, plan, matrix, panel,
    timeline) and for a framed task, whose own page says it"""
    m = cs.mech(q)
    if m == "multi_select":
        return w["choose_n"].format(n=len(cs.correct_letters(q)))
    if m in ("hotspot", "spot_the_hazard"):
        n = len(cs.answer_items(q)[1])
        if m == "spot_the_hazard":
            return w["hazard_1_say" if n == 1 else "hazard_say"].format(n=n)
        return w["hot_n_say" if n > 1 else "hot_say"].format(n=n)
    if m == "calculate":
        d = ip.fm.parse(m, q)[1] or {}
        dec = int(d.get("dec") or 0)
        rnd = w["round_%d" % dec] if dec < 2 else w["round_n"].format(n=dec)
        unit = str(d.get("unit") or "").strip()
        return w["calc_say"].format(unit=unit, round=rnd) if unit else w["calc_say_plain"].format(round=rnd)
    return w[SAY[m]] if m in SAY else ""


def q_why(q):
    # 2.74.0 - "brief": the one short reason a wrong answer is given (never the right answer); the why is for a right one
    brief = (q.get("brief") or "").strip()
    # elaborated feedback (theory-rules.json wrong_feedback): each wrong choice's own reason, shown under the answer after
    # Check for the wrong choices the trainee made (gb_task.js), found by the words the choice shows
    each = [(w, cs.wrong_part(cs.wrong_entry(q, k, w), "feedback")) for k, w in cs.wrong_choices(q)] \
        if q.get("kind") in ("self-check", "module-check") else []
    each = [(w, f) for w, f in each if f]
    wfb = ('<ul class="wfb">%s</ul>' % "".join('<li data-for="%s">%s</li>' % (a(w), e(f)) for w, f in each)) if each else ""
    return ('    <div class="why"><b class="vd"></b><p data-script-field="feedback">%s</p>%s%s</div>'
            % (e(q.get("feedback")), '<p class="brief" data-script-field="brief">%s</p>' % e(brief) if brief else "", wfb))


def q_sure(q, w):
    """2.74.0 - "confidence": true - how sure the trainee is, asked with the answer; the result counts certain-but-wrong"""
    if not q.get("confidence") or cs.mech(q) == "true_false":
        return []
    bars = lambda n: "<i>%s</i>" % "".join('<b class="%s" style="height:%dpx"></b>' % ("f" if j <= n else "", 8 + 6 * j) for j in range(3))
    return ['    <div class="sure"><p>%s</p>%s</div>' % (e(w["sure_ask"]), "".join(
        '<button type="button" data-v="%d">%s%s</button>' % (n, bars(n), e(w["sure%d" % n])) for n in range(3)))]


def answer_pictures(q, b, words, mdir, probs, where):
    """the build sheet's "figures": {answer's words: picture} - each answer a picture to recognise (a static 3D render or a
    photograph in assets/img, with its record); all or none: {} when the sheet names none, a problem for a wrong one"""
    figs = b.get("figures") or {}
    if not figs or cs.mech(q) == "compare":
        return {}
    out = {}
    for t in words:
        rel = (figs.get(t) or "").replace("\\", "/")
        if not rel:
            probs.append("%s: \"figures\" gives a picture for some answers - every answer needs one, \"%s\" has none" % (where, t))
        elif not os.path.isfile(os.path.join(mdir, rel)) or not rel.lower().endswith((".jpg", ".jpeg", ".png", ".webp")):
            probs.append("%s: the picture %s for \"%s\" is not a .jpg / .png / .webp in the module folder" % (where, rel, t))
        elif not cm.photo_meta(mdir, rel):
            probs.append("%s: the picture %s has no record in assets/img/_photo_meta.json" % (where, rel))
        else:
            out[t] = '<img class="tl-img" src="../%s" alt="" data-no-zoom>' % a(rel)
    for t in set(figs) - set(words):
        probs.append("%s: \"figures\" names \"%s\", which is not one of its answers" % (where, t))
    return out if len(out) == len(words) else {}


def opt_buttons(sid, q, multi=False, cls="opts", pics=None):
    opts, right = q.get("options", []), cs.correct_letters(q)
    pics = pics or {}
    out = ['    <div class="%s%s%s"%s>' % (cls, " multi" if multi else "", " tiles" if pics else "",
                                     ' style="--n:%d"' % len(opts) if pics else "")]
    # out of the script's order, like every other answer: a script writes the right one first (IGF M05: A was right in
    # every choose-one question, so always tapping the first option passed) - the same order on every build
    for L, o in shuffle(sid, list(zip(cs.letters(len(opts)), opts)), key=lambda x: x[1]):
        out.append('      <button type="button" class="opt%s" data-script-field="opt.%s" data-key="%s">%s</button>'
                   % (" tile" if pics else "", L, cs.gb_key(sid, o, 1 if L in right else 0),
                      '%s<span class="tl">%s</span>' % (pics[o], e(o)) if pics else e(o)))
    out.append("    </div>")
    return out


NUMBERED = re.compile(r"^(\d+)[.)]?\s+(\S.*)$")


def unnumbered(words):
    """{answer words: the words to show on its card} - 2.138.0. Answers written "1 Firewall", "2 Router" ... name the
    drawing's numbered markers, which the task hides (data-task-hide): a card that said "5 Server" gave the order away
    and its number was nowhere on the drawing (IT course M03 q02 / q09 / check m01). When EVERY answer starts with its own
    number, the card says the words alone (its key is made from what it says, as the engine checks it; the place is
    still found by the full answer)"""
    found = [NUMBERED.match(t) for t in words]
    if len(words) < 2 or not all(found) or len({m.group(1) for m in found}) != len(words):
        return {}
    return {t: m.group(2) for t, m in zip(words, found)}


def chips(sid, items, places=None):
    """items: [(words, value)] - shuffled; places: {words: place} - a card that is right or wrong AND has a place
    (build the plan, the incident) carries the place in data-place (0 = it stays out)"""
    out = []
    for t, v in shuffle(sid, items, key=lambda x: x[0]):
        place = ' data-place="%s"' % cs.gb_key(sid, t, places.get(t, 0)) if places is not None else ""
        out.append('      <button type="button" class="chip" data-script-field="answer" data-key="%s"%s>%s</button>'
                   % (cs.gb_key(sid, t, v), place, e(t)))
    return out


def answer_buttons(sid, items, seed=None, cls="opt", order=True):
    """items: [(words, 1 right / 0 wrong)] as answer buttons - shuffled (a script writes the right one first)"""
    items = shuffle(seed or sid, items, key=lambda x: x[0]) if order else items
    return ['<button type="button" class="%s" data-script-field="answer" data-key="%s">%s</button>'
            % (cls, cs.gb_key(sid, t, v), e(t)) for t, v in items]


def picks(text):
    """'right* | wrong | wrong' -> [(words, 1 / 0)]"""
    return [(cs.unstar(p), 1 if cs.starred(p) else 0) for p in text.split("|") if p.strip()]


def slots(n):
    out = ['    <div class="rows order">']
    out += ['      <div class="row"><div class="name">%d</div><div class="zone slot" data-cap="1" data-val="%d"></div></div>' % (i, i)
            for i in range(1, n + 1)]
    return out + ["    </div>"]


def picture(q, b, mdir, figdir, figs, probs, where):
    """a picture beside a task that is not answered on it (set the value, find the fault, the panel): optional"""
    if not (b.get("figure") or "").strip():
        return []
    fig = figure_for(q, b, mdir, figdir, probs, where, show_only=True)
    if not fig:
        return []
    figs["_n2d"] = figs.get("_n2d") or fig.kind == "n2d"
    figs["_pic"] = True
    figs["_kit"] = figs.get("_kit") or fig.kind == "kit"
    return [instrument_box(fig, q["id"])]


def instrument_box(fig, uid):
    """the picture shown with a question that is not answered on it. 2.49.2 (IGF M07-M15, F20): a real photograph there
    carries its credit as a line under it and the round corner button (gb_deck.js viewer's data-zoom="button") that opens it full
    screen - as on a slide; before, the credit was only inside the viewer and the picture showed no sign it could open"""
    zoom = ' data-zoom="button"' if fig.kind == "img" else ""
    # 2.63.0 (owner, 2026-10-21): no credit line on the page - the full-screen view shows it (data-credit on the <img>)
    return '    <div class="instrument"><div class="ga"%s%s>%s</div></div>' % (zoom, fig.ar(), fig.html(False, uid))


# ------------------------------------------------------------------ set the value: the dial
def decimals(x):
    s = ("%.10f" % x).rstrip("0").rstrip(".")
    return len(s.split(".")[1]) if "." in s else 0


def dial_step(v, tol, lo, hi, given=None):
    """(step, decimals) of the dial: the tolerance when the value and the range fall on it, else the largest round
    step under it that they do - 4 to 400 steps along the track; the build sheet's "step" when it gives one"""
    if given:
        cands = [float(given)]
    else:
        cands = ([tol] if tol > 0 else []) + [m * 10 ** p for p in range(3, -4, -1) for m in (5, 2, 1)]
        cands = [c for c in cands if tol <= 0 or c <= tol + 1e-12]
    for st in cands:
        n, k = (hi - lo) / st, (v - lo) / st
        if 4 <= round(n) <= 400 and abs(n - round(n)) < 1e-6 and abs(k - round(k)) < 1e-6:
            return st, max(decimals(st), decimals(lo))
    return None, 0


def dial(sid, q, b, w, where, probs):
    mm = cs.SET_VALUE.match(q.get("answer") or "")
    if not mm:
        probs.append("%s: 'set the value' is not written as: value unit ± tolerance, range low to high" % where)
        return []
    num = lambda s: float(s.replace(",", "."))
    v, unit, tol, lo, hi = num(mm.group(1)), mm.group(2), num(mm.group(3)), num(mm.group(4)), num(mm.group(5))
    step, dec = dial_step(v, tol, lo, hi, b.get("step"))
    if step is None:
        probs.append("%s: the dial's steps cannot be worked out from %s - give them in the build sheet: \"step\": 0.5"
                     % (where, q.get("answer")))
        return []
    S = 10 ** dec
    LO, ST, n = round(lo * S), round(step * S), round((hi - lo) / step)
    keys = [cs.gb_key(sid, unit, "%.*f" % (dec, (LO + k * ST) / S)) for k in range(n + 1)
            if abs((LO + k * ST) / S - v) <= tol + step * 1e-6]          # one key per accepted step
    shown = lambda x: ("%.*f" % (decimals(x), x)).replace("-", "−").replace(".", w["decimal"])
    return ['    <div class="dial" data-lo="%g" data-hi="%g" data-step="%g" data-dec="%d" data-unit="%s" data-key="%s">'
            % (lo, hi, step, dec, a(unit), " ".join(keys)),
            '      <div class="dial-read"><span class="dial-knob" aria-hidden="true"><i></i></span><b class="dial-val">&#8211;</b> '
            '<span class="dial-unit">%s</span></div>' % e(unit),
            '      <div class="dial-row"><button type="button" class="dial-minus" aria-label="%s">&#8722;</button>'
            '<div class="dial-track"><i class="dial-band"></i><i class="dial-fill"></i><span class="dial-thumb"></span></div>'
            '<button type="button" class="dial-plus" aria-label="%s">+</button></div>' % (a(w["less"]), a(w["more"])),
            '      <div class="dial-scale"><span>%s %s</span><span>%s %s</span></div>' % (shown(lo), e(unit), shown(hi), e(unit)),
            "    </div>"]


# ------------------------------------------------------------------ operate the panel
# a control's other positions, when the build sheet does not list them ("states": {"control": ["open", "closed"]})
PAIRS = [("open", "closed"), ("open", "shut"), ("on", "off"), ("running", "stopped"), ("start", "stop"),
         ("started", "stopped"), ("auto", "manual"), ("automatic", "manual"), ("local", "remote"), ("locked", "unlocked"),
         ("in service", "out of service"), ("enabled", "disabled"), ("energised", "de-energised"),
         ("energized", "de-energized"), ("connected", "disconnected"), ("engaged", "disengaged"), ("reset", "tripped"),
         ("atvērts", "aizvērts"), ("ieslēgts", "izslēgts"), ("darbojas", "apturēts"), ("automātisks", "manuāls"),
         ("открыт", "закрыт"), ("открыто", "закрыто"), ("включен", "выключен"), ("включён", "выключен"),
         ("работает", "остановлен"), ("автомат", "ручной")]
# a control the figure kit draws: its part and the value of each position (course-visuals/kit/SPEC.md)
KIT_STATE = {"open": ("valve", 1), "closed": ("valve", 0), "shut": ("valve", 0), "atvērts": ("valve", 1),
             "aizvērts": ("valve", 0), "открыт": ("valve", 1), "закрыт": ("valve", 0), "открыто": ("valve", 1),
             "закрыто": ("valve", 0), "running": ("pump", 1), "stopped": ("pump", 0), "darbojas": ("pump", 1),
             "apturēts": ("pump", 0), "работает": ("pump", 1), "остановлен": ("pump", 0),
             # 2.49.2 (F25) - a push button (the kit's push_button: 0 ready, 1 pressed): the ESD button of IGF M14
             "ready": ("button", 0), "pressed": ("button", 1), "released": ("button", 0), "not pressed": ("button", 0),
             "pushed": ("button", 1), "gatavs": ("button", 0), "nospiests": ("button", 1), "nospiesta": ("button", 1),
             "atlaists": ("button", 0), "готов": ("button", 0), "нажата": ("button", 1), "нажат": ("button", 1),
             "отпущена": ("button", 0)}


def cased(word, like):
    return word.upper() if like.isupper() and len(like) > 1 else word[:1].upper() + word[1:] if like[:1].isupper() else word


def positions(control, target, b):
    """the positions a control can be put in, the one it must end in among them - or None"""
    given = (b.get("states") or {}).get(control)
    if given:
        return [str(x).strip() for x in given] if target.lower() in [str(x).strip().lower() for x in given] else None
    for p in PAIRS:
        if target.lower() in p:
            return [target if x == target.lower() else cased(x, target) for x in p]
    return None


def button_tag(control):
    """the short code a push button's tag plate carries: 'ESD push button' -> 'ESD', 'ESD 2 bridge' -> 'ESD 2', else ''
    (the kit then writes its own 'ESD')"""
    m = re.match(r"^\s*([A-Za-z]{2,5}(?:\s*\d{1,2})?)\b", control or "")
    return m.group(1).upper() if m and (m.group(1).isupper() or re.search(r"\d", m.group(1))) else ""


def kit_symbol(sid, n, states, start, control=""):
    """a little figure-kit drawing of the control (a valve, a pump, a push button) when every position is one the kit draws"""
    kinds = {KIT_STATE.get(s.lower(), (None,))[0] for s in states}
    if len(kinds) != 1 or None in kinds:
        return ""
    kind = kinds.pop()
    v = KIT_STATE[start.lower()][1] if start and start.lower() in KIT_STATE else (0.5 if kind == "valve" else 0)
    if kind == "valve":
        part = {"id": "c", "type": "valve", "x": 100, "y": 58, "size": 22, "state": False, "trip": False, "value": v}
        size = [200, 100]
    elif kind == "button":                              # the kit's push_button: plate 120 x 182 round (0, 0); no words under it - the card says them
        part = {"id": "c", "type": "push_button", "x": 70, "y": 110, "state": False, "value": v}
        if button_tag(control):
            part["tag"] = button_tag(control)
        size = [140, 200]
    else:
        part = {"id": "c", "type": "pump", "x": 92, "y": 50, "r": 26, "value": v}
        size = [200, 100]
    spec = {"size": size, "parts": [part]}
    sid_ = "kit-%s-%d" % (sid, n)
    return ('<svg class="csym%s" data-kit="#%s" viewBox="0 0 %d %d" data-no-zoom aria-hidden="true"></svg>'
            '<script type="application/json" id="%s">%s</script>'
            % (" tall" if kind == "button" else "", sid_, size[0], size[1], sid_, json.dumps(spec, separators=(",", ":"))))


# 2.46.0 - a label box is as wide as its words need. The 17 % box cut off "Tank connection space" once the tick
# appeared, and IGF M01 and M03 placed their boxes by hand. A card can be dropped in any box, so every box of a drawing
# is as wide as its longest label needs, in at most two lines of 16 px (gb_task.css .lbox .chip).
NARROW, WIDE = set("ijlt.,:;'!|()[]f ·-"), set("mwMW@%")
CORNER_PX = 60.0                                     # the ⤢ button: 48 px, 8 px from the drawing's top right (gb_deck.js viewer.css)


def text_px(s, size=16.0):
    """the width of words at 16 px semibold - measured for Inter, the widest of the course fonts (Segoe UI, Roboto are
    narrower), so a box sized by it is never too small"""
    w = 0.0
    for ch in s:
        w += (0.30 if ch in NARROW else 0.86 if ch in WIDE else 0.70 if ch.isupper() else 0.62 if ch.isdigit() else 0.57) * size
    return w


def label_px(t):
    """px a label's box needs: the words in one or two lines, the box's and the card's borders and padding, and the
    tick (or the arrow of a card moved to its place) the engine adds after Check"""
    words = t.split()
    lines = [text_px(t)] + [max(text_px(" ".join(words[:k])), text_px(" ".join(words[k:]))) for k in range(1, len(words))]
    return min(lines) * 1.06 + 46.0


def label_boxes(places, vb, probs=None, where=""):
    """where the empty label boxes go when the build sheet does not say: in the band above the drawing for what is in
    its upper half, in the band below for the rest, in order across - the same order as what they point at. Every box
    is as wide as the longest label needs (label_px); label_layout.py places them (2.48.0): each as near its place as
    the others allow, the order kept, never off the edge, onto another or under the ⤢; a row that cannot hold its boxes
    passes the one nearest the middle to the other row, and what still does not fit is reported, never cut off"""
    if not places:
        return places
    w = rows_fit(places, vb)
    if w is not True and probs is not None:
        probs.append("%s: %d label boxes as wide as their words need (%.0f %% of the drawing) do not fit in its two label rows, "
                     "even reaching past the drawing to the screen's width - shorten the longest labels in the script, or place "
                     "the boxes in the build sheet (\"labels\": {\"...\": {\"box\": [left, top, width]}})" % (where, len(places), w))
    return places


def hand_box_overlaps(places, vb, where=""):
    """the boxes the compiler placed that land on one the build sheet placed by hand - the layout does not know the hand
    boxes (IGF Advanced M06 q06: "insulation" laid over "hold space"); said, so the builder places both or neither"""
    h = 100.0 * BOX_PX / (vb[3] * ppu(vb))
    box = lambda p: (p["at"][0], p["at"][1], p["at"][0] + p["at"][2], p["at"][1] + h)
    hand = [p for p in places if p.get("hand") and p.get("at")]
    out = []
    for p in places:
        if p.get("hand") or not p.get("at"):
            continue
        a = box(p)
        for q in hand:
            b = box(q)
            if a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]:
                out.append("%s: the label box the compiler placed for \"%s\" lands on the box the build sheet placed for \"%s\" - "
                           "place \"%s\" by hand too (\"labels\": {\"%s\": {\"box\": [left, top, width]}}), or leave out "
                           "\"box\" on both" % (where, p["t"], q["t"], p["t"], p["t"]))
    return out


def rows_fit(places, vb):
    """lay the boxes out (label_layout) in the drawing's two label rows: True when every one fits, else the boxes' width in %"""
    import label_layout
    wp = vb[2] * ppu(vb)                                   # the drawing's width in px at 1280 x 800
    w = min(max(max(label_px(p["t"]) for p in places), BOX_PX * 2) * 100.0 / wp, 96.0)
    corner = CORNER_PX * 100.0 / wp                        # the top row keeps clear of the ⤢ button (gb_deck.js viewer, top right)
    return True if label_layout.label_boxes(places, vb, ppu(vb), w, BAND_PX, BOX_PX, corner) else w


def label_side(places, raw):
    """2.50.6 (M01 benchmark run 5, m01) - how far, in drawing units either side, the two label rows reach past a drawing
    that is shown narrower than the screen, so the boxes fit three to a row where two did. A 2:1 drawing under its bands is
    as tall as the screen allows and 560 of the row's 1240 px wide: five two-line labels 185 px wide fitted two to a row,
    four in all, and the build sheet placed all five by hand. The rows grow only as far as the drawing keeps its size; 0
    when the two rows already hold the boxes, or when even the screen's width does not (reported by label_boxes)."""
    vb = band_vb(raw)
    if rows_fit([dict(p) for p in places], vb) is True:
        return 0.0
    p0, step = ppu(vb), raw[2] * 0.02
    s = step
    while True:
        nvb = band_vb(raw, s)
        if ppu(nvb) < p0 - 1e-9:                          # the drawing would get smaller: the screen is full
            return 0.0
        moved = [dict(p, box=rebox(p["box"], vb, nvb)) for p in places]
        if rows_fit(moved, nvb) is True:
            return round(s, 2)
        s += step


def rebox(box, vb, nvb):
    """a [left, top, width, height] % of view box vb as % of view box nvb"""
    x, y = vb[0] + box[0] * vb[2] / 100.0, vb[1] + box[1] * vb[3] / 100.0
    return [round(100.0 * (x - nvb[0]) / nvb[2], 2), round(100.0 * (y - nvb[1]) / nvb[3], 2),
            round(box[2] * vb[2] / nvb[2], 2), round(box[3] * vb[3] / nvb[3], 2)]


def label_width_problems(places, vb, where):
    """a box placed by hand in the build sheet that is narrower than the longest label needs - a card would be cut off.
    label_px is measured for the widest font, so a hand box within 5 % of it still fits (IGF M01-M03, measured)"""
    if not vb or not places:
        return []
    need = max(label_px(p["t"]) for p in places) * 100.0 / (vb[2] * ppu(vb))
    return ["%s: the label box of \"%s\" in the build sheet is %.1f %% wide - the longest label needs %.1f %%; leave \"box\" out "
            "and the compiler places and sizes it" % (where, p["t"], p["at"][2], need)
            for p in places if p.get("hand") and p["at"][2] < 0.95 * need]


def question_html(n, q, b, mdir, figdir, figs, probs, w=None):
    w = w or WORDS["en"]
    en = WORDS["en"]
    sid, m = q["id"], cs.mech(q)
    where ="%s (%s)" % (q.get("set") or "", sid)
    out = ['  <section class="scr" data-script="%s" data-mech="%s"%s>' % (sid, m, "%s"), q_head(n, q)]
    todo = what_to_do(q, w)
    if todo:
        out.append('    <p class="opts-say">%s</p>' % e(todo))
    extra = ""
    if m in ip.TYPES:                                   # 2.74.0 - true or false, a colleague, work it out, predict, explore, investigate, 3D
        lines, extra = ip.question_html(n, q, b, mdir, figdir, probs, w, shuffle, opt_buttons)
        if m in IP_ABOVE and lines:                     # the thing the claims or the sum are about, inside the lab's first column (gb_task.css), never over it
            lines = lines[:1] + picture(q, b, mdir, figdir, figs, probs, where) + lines[1:]
        figs["_3d"] = figs.get("_3d") or ip.needs_3d(q, b)
        figs["_n2d"] = figs.get("_n2d") or ip.needs_n2d(q)
        out += lines + q_sure(q, w) + [q_why(q), "  </section>"]
        out[0] = out[0] % extra
        return "\n".join(out)
    if m in ABOVE:                                      # a picture above the question's own controls, when the build sheet names one
        out += picture(q, b, mdir, figdir, figs, probs, where)
    if m in ("single_choice", "multi_select"):
        if m == "multi_select":
            extra = ' data-multi="1"'          # gb_task.js keeps every tapped option only on data-multi="1"
        pic = picture(q, b, mdir, figdir, figs, probs, where)    # "what is this?" - a real photograph beside the choices
        if pic:
            out += pic
            extra += ' data-pic="beside"'
        tiles = answer_pictures(q, b, q.get("options", []), mdir, probs, where)    # the answers ARE pictures: tap the right ones
        if tiles:
            extra += ' data-tiles="1"'
        out += opt_buttons(sid, q, multi=m == "multi_select", pics=tiles)
    elif m == "read_instrument":
        # 2.68.0 - no label bands: only a labelling question has labels to put in them; on a question that reads or taps
        # the drawing they were blank (gas M15 m05: 54 % blank because a labelling question shared its drawing)
        fig = figure_for(q, b, mdir, figdir, probs, where, show_only=True)
        if fig:
            figs["_pic"] = True
            figs["_kit"] = figs.get("_kit") or fig.kind == "kit"
            figs["_n2d"] = figs.get("_n2d") or fig.kind == "n2d"
            out.append(instrument_box(fig, sid))
            extra = ' data-pic="beside"'       # the picture beside the choices, never over four stacked ones (gb_task.css)
        out += opt_buttons(sid, q)
    elif m in ("hotspot", "spot_the_hazard"):
        items, right = cs.answer_items(q)
        fig = figure_for(q, b, mdir, figdir, probs, where)               # 2.68.0 - no label bands (read_instrument, above)
        if len(right) > 1:
            extra = ' data-multi="1"'
        holder = []
        if fig and (fig.kind == "img" or fig.name not in figs):         # a drawing is in the page once; a photo is cached
            figs[fig.name] = True
            holder.append(fig.html(True))
        if fig:
            figs["_kit"] = figs.get("_kit") or fig.kind == "kit"
            if fig.vb and fig.vb[2] / fig.vb[3] < SIDE_AR:      # not a wide drawing: the screen's height, the explanation beside it
                extra += ' data-pic="side"'
        for t in items:
            box, pid = area(fig, t, b, where, probs) if fig else (None, None)
            if box is None:
                continue
            holder.append('      <button type="button" class="hot" style="left:%s%%;top:%s%%;width:%s%%;height:%s%%"%s '
                          'data-script-field="answer" data-key="%s"><span class="vh">%s</span></button>'
                          % (box[0], box[1], box[2], box[3], ' data-part="%s"' % a(pid) if fig.kind == "kit" else "",
                             cs.gb_key(sid, t, 1 if t in right else 0), e(t)))
        out.append('    <div class="stage"><div class="%s" data-fig="%s" data-zoom="button"%s>'
                   % (ga_class(fig), a(fig.name if fig else ""), fig.ar() if fig else ""))
        out += holder                                  # its credit: in the full-screen view only (2.63.0)
        out.append("    </div></div>")
    elif m == "label_diagram":
        items, _ = cs.answer_items(q)
        banded = (b.get("figure") or "").strip() in figs["_bands"]

        def placed(fig, probs):
            out_ = []
            for t in items:
                given = (b.get("labels") or {}).get(t) or {}
                box, eid = area(fig, t, dict(b, areas={t: given["at"]} if given.get("at") else b.get("areas") or {}),
                                where, probs) if fig else (None, None)
                if box is not None:
                    out_.append({"t": t, "id": eid, "box": box, "at": given.get("box"), "hand": bool(given.get("box"))})
            return out_
        fig = figure_for(q, b, mdir, figdir, probs, where, banded, wrap=True)
        places = placed(fig, probs)
        # 2.50.6 - boxes that do not fit two to a row beside a narrow drawing: the rows reach past it (label_side). Not
        # with a box the build sheet placed - it was placed on the drawing as it was
        side = label_side(places, fig.raw_vb) if fig and fig.raw_vb and places and not any(p["hand"] for p in places) else 0.0
        if side:
            wide = figure_for(q, b, mdir, figdir, [], where, banded, wrap=True, side=side)     # its problems are said above
            if wide:
                fig, places = wide, placed(wide, [])
        vb = fig.vb if fig else None
        if vb and vb[2] / vb[3] < LAB_SIDE_AR:                 # 2.138.0 - a drawing that is not wide: the cards beside it, so it can be bigger
            extra += ' data-pic="lab"'
        auto = [p for p in places if not p["at"]]
        if auto and vb:
            label_boxes(auto, vb, probs, where)
            probs += hand_box_overlaps(places, vb, where)
        probs += label_width_problems(places, vb, where)
        out.append('    <div class="stage"><div class="%s lab" data-fig="%s" data-zoom="button"%s>'
                   % (ga_class(fig), a(fig.name if fig else ""), fig.ar() if fig else ""))
        if fig and fig.name not in figs:
            figs[fig.name] = True
            out.append(fig.html(True))
        if fig:
            figs["_kit"] = figs.get("_kit") or fig.kind == "kit"
        if places:
            out.append('      <svg class="leaders" viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true" data-audit-ignore data-no-zoom>')
            for p in places:
                bx, by, bw = p["at"]
                bh = 100.0 * BOX_PX / (vb[3] * ppu(vb)) if vb else 0.0
                x1, y1 = bx + bw / 2, by + (bh if by < 50 else 0)
                x2, y2 = p["box"][0] + p["box"][2] / 2, p["box"][1] + p["box"][3] / 2
                if p["hand"] and bx <= x2 <= bx + bw and by <= y2 <= by + bh:
                    continue                           # 2.138.0 - a box laid on its own part needs no leader (build sheet "label_bands": false)
                out.append('        <line x1="%.2f" y1="%.2f" x2="%.2f" y2="%.2f" vector-effect="non-scaling-stroke"%s/>'
                           % (x1, y1, x2, y2, ' data-part="%s"' % a(p["id"]) if fig.kind == "kit" else ""))
            out.append("      </svg>")
        for p in places:
            out.append('      <div class="lbox zone" data-cap="1" data-zone data-val="%s" style="left:%s%%;top:%s%%;width:%s%%;height:%.2f%%"></div>'
                       % (a(p["id"]), p["at"][0], p["at"][1], p["at"][2], 100.0 * BOX_PX / (vb[3] * ppu(vb)) if vb else 12))
        out.append("    </div></div>")
        out.append('    <div class="tray">')
        shown = unnumbered([p["t"] for p in places])        # the card's words (and so its key) without the hidden marker's number
        out += chips(sid, [(shown.get(p["t"], p["t"]), p["id"]) for p in places])
        out.append("    </div>")
    elif m == "match":
        pairs = [[x.strip() for x in ln.split("=", 1)] for ln in cs.lines_of(q.get("answer")) if "=" in ln]
        extra = many(len(pairs), at=MATCH_MANY)
        out.append('    <p class="opts-say do">%s</p>' % e(w.get("match_say") or en["match_say"]))
        out.append('    <div class="rows">')
        for left, _ in pairs:
            out.append('      <div class="row"><div class="name" data-script-field="answer">%s</div>'
                       '<div class="zone slot" data-cap="1" data-val="%s"></div></div>' % (e(left), a(left)))
        out.append("    </div>")
        out.append('    <div class="tray">')
        out += chips(sid, [(right, left) for left, right in pairs])
        out.append("    </div>")
    elif m == "categorise":
        groups = []
        for ln in cs.lines_of(q.get("answer")):
            g, _, rest = ln.partition(":")
            groups.append((g.strip(), [i.strip() for i in rest.split(";") if i.strip()]))
        out.append('    <p class="opts-say do">%s</p>' % e(w.get("sort_say") or en["sort_say"]))
        out.append('    <div class="tray">')
        out += chips(sid, [(i, g) for g, its in groups for i in its])
        out.append("    </div>")
        out.append('    <div class="grps">')
        for g, _ in groups:
            out.append('      <div class="grp"><div class="gname" data-script-field="answer">%s</div><div class="zone" data-val="%s"></div></div>'
                       % (e(g), a(g)))
        out.append("    </div>")
    elif m == "order":
        items, _ = cs.answer_items(q)
        extra = many(len(items), at=ORDER_MANY)
        out.append('    <p class="opts-say do">%s</p>' % e((w.get("order_n_say") or en["order_n_say"]).format(n=len(items))))
        out.append('    <div class="rows order">')
        for i in range(1, len(items) + 1):
            out.append('      <div class="row"><div class="name">%d</div><div class="zone slot" data-cap="1" data-val="%d"></div></div>' % (i, i))
        out.append("    </div>")
        out.append('    <div class="tray">')
        out += chips(sid, [(t, i) for i, t in enumerate(items, 1)])
        out.append("    </div>")
    elif m == "cloze":                                  # the sentence with its gaps; each gap's choices under it
        sent, groups = [], []
        for bit in re.split(r"(\[[^\]]+\])", q.get("answer", "")):
            if bit.startswith("[") and bit.endswith("]"):
                groups.append(picks(bit[1:-1]))
                sent.append('<button type="button" class="gap" data-g="%d" aria-label="%s"></button>'
                            % (len(groups), a(w["gap_n"].format(n=len(groups)))))
            elif bit.strip():
                sent.append('%s<span data-script-field="answer">%s</span>%s'
                            % (" " if bit[0].isspace() else "", e(bit.strip()), " " if bit[-1].isspace() else ""))
            elif bit:
                sent.append(" ")
        out.append('    <p class="cloze">%s</p>' % "".join(sent))
        out.append('    <p class="opts-say">%s</p>' % e(w["cloze_say"]))
        out.append('    <div class="cgs">')
        for n_, g in enumerate(groups, 1):
            out.append('      <div class="cg opts" data-g="%d">' % n_)
            out += ["        " + x for x in answer_buttons(sid, g, "%s.g%d" % (sid, n_))]
            out.append("      </div>")
        out.append("    </div>")
    elif m == "choose_and_justify":                     # the actions and the reasons side by side, one Check
        out.append('    <div class="cj">')
        out.append('      <div><p class="phead">%s</p>' % e(w["your_action"]))
        out += ["  " + x for x in opt_buttons(sid, q, cls="cg opts")]
        out.append("      </div>")
        out.append('      <div><p class="phead">%s</p>' % e(w["your_reason"]))
        out.append('      <div class="cg opts">')
        out += ["        " + x for x in answer_buttons(sid, [(cs.unstar(x), 1 if cs.starred(x) else 0) for x in cs.lines_of(q.get("answer"))])]
        out.append("      </div></div>")
        out.append("    </div>")
    elif m == "scenario":                               # one part per step: decide, see what happens, decide again
        steps = cs.lines_of(q.get("answer"))
        for n_, ln in enumerate(steps, 1):
            sit, _, acts = ln.partition("=>")
            pairs = [p.partition("->") for p in acts.split("|") if p.strip()]       # "action* -> what happens"
            then = [(cs.unstar(x), t.strip()) for x, _, t in pairs if t.strip()]
            out.append('    <div class="part step">')
            out.append('      <p class="phead">%s</p>' % e(w["step_n"].format(n=n_, of=len(steps))))
            out.append('      <p class="sit" data-script-field="answer">%s</p>' % e(sit.strip()))
            out.append('      <div class="cg opts">')
            out += ["        " + x for x in answer_buttons(sid, picks("|".join(x for x, _, _ in pairs)), "%s.s%d" % (sid, n_))]
            out.append("      </div>")
            if then:                                    # the engine shows the one for the action chosen, after its Check
                out.append('      <ul class="csq"><li class="wait">%s</li>%s</ul>' % (e(w.get("then_wait") or en["then_wait"]), "".join(
                    '<li data-for="%s" data-script-field="answer">%s</li>' % (a(x), e(t)) for x, t in then)))
            out.append("    </div>")
    elif m == "set_value":
        out += picture(q, b, mdir, figdir, figs, probs, where)
        out += dial(sid, q, b, w, where, probs)
    elif m == "find_the_fault":                         # the symptoms; each part a card - tap to check, then name it
        ls = cs.lines_of(q.get("answer"))
        pic = picture(q, b, mdir, figdir, figs, probs, where)
        if pic:                                         # the picture beside the symptoms, so the cards fit the screen
            out.append('    <div class="ffhead">')
            out += ["  " + x for x in pic]
        out.append('    <div class="sym"><p class="phead">%s</p>' % e(w["symptoms"]))
        out += ['      <p data-script-field="answer">%s</p>' % e(x.strip().lstrip("!").strip()) for x in ls if x.lstrip().startswith("!")]
        out.append("    </div>")
        if pic:
            out.append("    </div>")
        out.append('    <p class="opts-say">%s</p>' % e(w["fault_say"]))
        out.append('    <div class="cg ffs">')
        parts = [(cs.unstar(x).partition(":")[0].strip(), cs.unstar(x).partition(":")[2].strip(), 1 if cs.starred(x) else 0)
                 for x in ls if not x.lstrip().startswith("!")]
        for part, seen, bad in shuffle(sid, parts, key=lambda x: x[0]):
            out.append('      <div class="ffc"><button type="button" class="ff-look"><span class="ff-part" data-script-field="answer" '
                       'data-key="%s">%s</span><span class="ff-tap">%s</span><span class="ff-seen" data-script-field="answer">%s</span>'
                       '</button><button type="button" class="opt ff-pick">%s</button></div>'
                       % (cs.gb_key(sid, part, bad), e(part), e(w["tap_to_check"]), e(seen), e(w["is_fault"])))
        out.append("    </div>")
    elif m == "spot_the_error":                         # the document as written; tap a line to flag it
        ls = cs.lines_of(q.get("answer"))
        n_bad = sum(1 for ln in ls if cs.starred(ln.partition("=>")[0]))
        out.append('    <p class="opts-say">%s</p>' % e((w.get("errors_n_say") or en["errors_n_say"]).format(n=n_bad)
                                                         if n_bad > 1 else w.get("errors_1_say") or en["errors_1_say"]))
        out.append('    <div class="cg opts multi doc" data-multi="1">')
        doc = b.get("document") or {}                   # the build sheet names the real paper: its title and reference
        if doc.get("title"):
            out.append('      <div class="doc-head"><b>%s</b>%s</div>' % (
                e(doc["title"]), '<span>%s</span>' % e(doc["ref"]) if doc.get("ref") else ""))
        for ln in ls:
            line, _, why = ln.partition("=>")
            out.append('      <div class="dl">%s%s</div>' % (
                answer_buttons(sid, [(cs.unstar(line), 1 if cs.starred(line) else 0)], order=False)[0],
                '<p class="ewhy" data-script-field="answer">%s</p>' % e(why.strip()) if why.strip() else ""))
        out.append("    </div>")
    elif m == "build_the_plan":                         # numbered slots for the cards that belong; the rest stay out
        ls = cs.lines_of(q.get("answer"))
        good = [cs.unstar(x) for x in ls if cs.starred(x)]
        extra = ' data-need="slots"' + many(max(len(good), MANY if len(ls) >= 9 or len(good) + len(ls) >= 10 else 0))   # slots + cards too tall stacked: side by side (walk M03 q11/q13: 5 slots + 7 cards ran under Check)
        if b.get("look") == "chain":                    # 2.74.0 - cause and effect: the slots joined by arrows (gb_task.css)
            extra += ' data-look="chain"'
        out.append('    <p class="opts-say">%s</p>' % e(w["plan_say"]))
        out += slots(len(good))
        out.append('    <p class="phead unused">%s</p>' % e(w.get("plan_unused") or en["plan_unused"]))     # the decoys' own place
        out.append('    <div class="tray unused">')
        out += chips(sid, [(cs.unstar(x), 1 if cs.starred(x) else 0) for x in ls], {t: i for i, t in enumerate(good, 1)})
        out.append("    </div>")
    elif m == "fill_matrix":                            # 2.109.0 - the palette, then the table with every cell empty (gb_task.js mkMatrix)
        vals, head, rows = cs.matrix_of(q)
        en = WORDS["en"]                                # English only for now: another language falls back to it
        out.append('    <p class="opts-say">%s</p>' % e(w.get("matrix_say") or en["matrix_say"]))
        out.append('    <div class="mxpal" role="group" aria-label="%s">' % a(w.get("matrix_values") or en["matrix_values"]))
        out += ['      <button type="button" class="mxv" data-script-field="answer">%s</button>' % e(v) for v in vals]
        out.append("    </div>")
        legend = b.get("legend") or {}                  # the build sheet's "legend": {"R": "Responsible - does it", ...}
        if legend:
            out.append('    <dl class="mxleg">%s</dl>' % "".join("<div><dt>%s</dt><dd>%s</dd></div>" % (e(k), e(v)) for k, v in legend.items()))
        out.append('    <table class="mx" data-cols="%d" data-rows="%d">' % (len(head) - 1, len(rows)))
        out.append("      <thead><tr>%s</tr></thead>" % "".join('<th scope="col" data-script-field="answer">%s</th>' % e(h) for h in head))
        out.append("      <tbody>")
        for label, cells in rows:
            out.append('        <tr><th scope="row" data-script-field="answer">%s</th>%s</tr>' % (e(label), "".join(
                '<td><button type="button" class="mxc" data-at="%s" data-key="%s"><span class="mxt"></span></button></td>'
                % (a("%s | %s" % (label, head[i + 1])), cs.gb_key(sid, "%s | %s" % (label, head[i + 1]), c)) for i, c in enumerate(cells))))
        out.append("      </tbody>")
        out.append("    </table>")
    elif m == "timeline":                               # part 1 the order, part 2 the moment it should have stopped
        ls = cs.lines_of(q.get("answer"))
        extra = many(len(ls), "part")
        out.append('    <div class="part%s">' % (" lay" if extra else ""))
        out.append('      <p class="phead">%s</p>' % e(w["timeline_order"]))
        out += ["  " + x for x in slots(len(ls))]
        out.append('      <div class="tray">')
        out += ["  " + x for x in chips(sid, [(cs.unstar(x), 1 if cs.starred(x) else 0) for x in ls],
                                        {cs.unstar(x): i for i, x in enumerate(ls, 1)})]
        out.append("      </div>")
        out.append("    </div>")
        out.append('    <div class="part" data-kind="stop"><p class="phead">%s</p></div>' % e(w["timeline_stop"]))
    elif m == "compare":                                # the options as columns, one row per figure
        opts, right = q.get("options", []), cs.correct_letters(q)
        shown = b.get("figures") or {}                  # "figures": {"Plan A": "assets/img/plan_a.jpg"} - a picture over its column

        def head_fig(L, o):
            rel = shown.get(L) or shown.get(o)
            if not rel:
                return ""
            fig = figure_for(q, dict(b, figure=rel), mdir, figdir, probs, where)
            if not fig:
                return ""
            figs["_pic"] = True
            figs["_kit"] = figs.get("_kit") or fig.kind == "kit"
            return '<div class="cmpfig"><div class="ga"%s>%s</div></div>' % (fig.ar(), fig.html(False, "%s-%s" % (sid, L)))
        out.append('    <table class="cmp cg">')
        out.append('      <thead><tr><th class="what">%s</th>%s</tr></thead>' % (e(w.get("compare_what") or en["compare_what"]), "".join(
            '<th>%s<button type="button" class="opt" id="%s-%s" data-go="%s" data-script-field="opt.%s" data-key="%s">%s</button></th>'
            % (head_fig(L, o), a(sid), L, a(w.get("choose") or en["choose"]), L, cs.gb_key(sid, o, 1 if L in right else 0), e(o))
            for L, o in zip(cs.letters(len(opts)), opts))))
        out.append("      <tbody>")
        for ln in cs.lines_of(q.get("answer")):
            what, _, vals = ln.partition(":")
            out.append('        <tr><th class="what" data-script-field="answer">%s</th>%s</tr>' % (e(what.strip()), "".join(
                '<td data-for="%s-%s" data-script-field="answer">%s</td>' % (a(sid), L, e(v.strip()))
                for L, v in zip(cs.letters(len(opts)), vals.split("|")))))
        out.append("      </tbody>")
        out.append("    </table>")
    elif m == "panel_operate":                          # each control and its positions; the kit draws what it can
        out += picture(q, b, mdir, figdir, figs, probs, where)
        out.append('    <p class="opts-say">%s</p>' % e(w["panel_say"]))
        out.append('    <div class="panel">')
        for n_, ln in enumerate(cs.lines_of(q.get("answer")), 1):
            control, _, target = (x.strip() for x in ln.partition("="))
            states = positions(control, target, b)
            if not states:
                probs.append("%s: the positions of \"%s\" are not known - give them in the build sheet: \"states\": {\"%s\": [\"%s\", ...]}"
                             % (where, control, control, target))
                continue
            start = ((b.get("start") or {}).get(control) or "").strip()
            sym = kit_symbol(sid, n_, states, start, control)
            figs["_kit"] = figs.get("_kit") or bool(sym)
            out.append('      <div class="ctl cg%s" data-val="%s"><p class="cname" data-script-field="answer">%s</p>%s'
                       % ("" if start else " unset", a(control), e(control), sym))
            out.append('        <div class="opts">%s</div></div>' % "".join(
                '<button type="button" class="opt seg%s" data-state%s data-script-field="answer" data-key="%s">%s</button>'
                % (" sel" if start and s.lower() == start.lower() else "",
                   ' data-kv="%g"' % KIT_STATE[s.lower()][1] if sym else "",
                   cs.gb_key(sid, s, control if s.lower() == target.lower() else "-"), e(s)) for s in states))
        out.append("    </div>")
    out += q_sure(q, w)
    out.append(q_why(q))
    out.append("  </section>")
    # 2.49.1 (IGF M06 q09): a picture over a categorise / order / match pushed the drop zones under the Check bar at
    # 1280 x 800 - on a landscape tablet the picture sits beside the cards and places, as it does by single choice
    if m in BESIDE_ABOVE and any('class="instrument"' in x for x in out) and "data-many" not in extra and "data-pic" not in extra:
        extra += ' data-pic="beside"'
    out[0] = out[0] % extra
    return "\n".join(out)


# ------------------------------------------------------------------ the page
def try_screen(w):
    return "\n".join([
        '  <!-- first screen of the course\'s first task: try the tablet (not scored, never repeated) -->',
        '  <section class="scr th-w" id="tryScr">',
        '    <h1 class="q"><span class="stem">%s</span></h1>' % e(w["try_title"]),
        '    <div class="try">',
        '      <div class="try-step" id="try1">',
        '        <button type="button" class="try-tap" id="tryTap"><span class="vh">%s</span></button>' % e(w["try_tap"]),
        '        <p class="txt"><b>1.</b> %s</p>' % e(w["try_1"]),
        '        <span class="tick">&#10003;</span>',
        "      </div>",
        '      <div class="try-step" id="try2">',
        '        <div class="try-drop">',
        '          <div class="tray" id="tryTray"><button type="button" class="chip" id="tryChip">%s</button></div>' % e(w["try_drag"]),
        '          <span class="try-arrow">&#10140;</span>',
        '          <div class="zone slot" id="tryZone" data-cap="1"></div>',
        "        </div>",
        '        <p class="txt"><b>2.</b> %s</p>' % e(w["try_2"]),
        '        <span class="tick">&#10003;</span>',
        "      </div>",
        "    </div>",
        '    <p class="try-hello" id="tryHello">%s</p>' % e(w["try_hello"]),
        "  </section>"])


def group_screen(groups, w):
    """before a set whose questions differ per group: one big button per group (gb_task.js keeps the choice)"""
    return "\n".join([
        '  <!-- which group: the trainee sees the questions for everyone and those of their group -->',
        '  <section class="scr th-w" id="grpScr">',
        '    <h1 class="q"><span class="stem">%s</span></h1>' % e(w["grp_ask"]),
        '    <div class="grp-picks">'] + [
        '      <button type="button" class="grp-pick" data-pick="%s"><span class="grp-dot"></span><span class="grp-name">%s</span></button>'
        % (a(g), e(name)) for g, name in groups.items()] + [
        "    </div>",
        '    <p class="grp-note">%s</p>' % e(w["grp_note"]),
        "  </section>"])


def counts_by_group(qs, groups):
    """{group id: how many questions that group's trainee answers} - the questions for everyone and the group's own"""
    return {g: sum(1 for q in qs if cs.group_of(q) in ("", g)) for g in groups}


def intro_screen(slide, title, n, pass_mark, w, per_group=None):
    lines = cs.lines_of(slide.get("text"))[1:] or [""]
    body = ['    <p>%s</p>' % e(lines[0])]
    if pass_mark:                                       # the final assessment's only (2.63.0)
        for g, k in (per_group or {"": n}).items():     # each group's own count: the line of the chosen group is shown
            body.append('    <p%s><span class="pass">%s</span></p>' % (' data-grp="%s"' % a(g) if g else "", e(w["pass"].format(
                **{"pass": pass_mark, "need": -(-k * pass_mark // 100), "total": k}))))
    body += ['    <p>%s</p>' % e(x) for x in lines[1:]]
    return "\n".join(['  <!-- before the first question: what this is%s -->' % (" and the pass mark" if pass_mark else ""),
                      '  <section class="scr th-w" id="introScr">',
                      '    <h1 class="q"><span class="stem">%s</span></h1>' % e(title),
                      '    <div class="intro">'] + ["  " + x for x in body] + ["    </div>", "  </section>"])


def team_jobs(team):
    """[(role name, what the role does)] from the slide's "team" roles, each written "Name: what this role does" """
    return [(r.partition(":")[0].strip(), r.partition(":")[2].strip()) for r in cs.team_roles(team)]


def team_questions(team):
    """the team's debrief questions: a list, or an activity-style {"questions": [...], "minutes": n} written in its place"""
    d = (team or {}).get("debrief") or []
    if isinstance(d, dict):
        d = d.get("questions") or []
    return [str(x).strip() for x in d if str(x).strip()]


def team_screen(slide, title, team, w):
    """before a team task's first question: what the task is, and every role with what it does - the member's own one
    is marked by the engine when the classroom says who has which role"""
    lines = cs.lines_of(slide.get("text"))[1:]
    roles = ['      <li data-role="%s" role="button" tabindex="0" aria-pressed="false"><b>%s</b>%s</li>' % (a(n), e(n), e(d))
             for n, d in team_jobs(team)]
    return "\n".join(['  <!-- a team task: what it is, and who does what -->',
                      '  <section class="scr th-w" id="introScr" data-part="%s" data-go="%s">' % (a(w["team_roles"]), a(w["start_self"])),
                      '    <h1 class="q"><span class="stem">%s</span></h1>' % e(title),
                      '    <div class="intro">'] + ['    <p>%s</p>' % e(x) for x in lines] +
                     ['    <p class="phead">%s</p>' % e(w["team_roles"]), '    <p class="opts-say">%s</p>' % e(w.get("team_tap") or WORDS["en"]["team_tap"]),
                      '    <ul class="roles">'] + roles + ["    </ul>"] +
                     (['    <p class="phead">%s</p>' % e(w["team_debrief"]), '    <ol class="debrief-ahead">'] +
                      ['      <li data-script-field="debrief">%s</li>' % e(x) for x in team_questions(team)] + ["    </ol>"]
                      if team_questions(team) else []) + ["    </div>", "  </section>"])


def team_debrief(team, w):
    """the team's debrief questions under the result: 2-4 questions the team agrees an answer to before the class debrief"""
    qs = team_questions(team)
    if not qs:
        return ""
    return "\n".join(['      <div class="debrief">', '        <h2>%s</h2>' % e(w["team_debrief"]),
                      '        <p>%s</p>' % e(w["team_debrief_note"]), "        <ol>"] +
                     ['          <li data-script-field="debrief">%s</li>' % e(x) for x in qs] + ["        </ol>", "      </div>"])


def result_screen(w, again=True, debrief=""):
    """the result screen; again=False (2.74.2, owner 2026-10-28: "you do it once and if you fail you will get the
    explanation in the debrief") - no Start again: a set under the debrief rule, or a blind final, is answered once"""
    return "\n".join([
        '  <!-- result : the trainee\'s own score, for them only -->',
        '  <section class="scr th-w" id="resScr">',
        '    <div class="res">',
        '      <div class="res-top">',
        '        <div class="ring" id="resRing">',
        '          <svg viewBox="0 0 190 190" aria-hidden="true" data-no-zoom><circle class="trk" cx="95" cy="95" r="80"/>'
        '<circle class="arc" id="resArc" cx="95" cy="95" r="80" stroke-dasharray="502.65" stroke-dashoffset="502.65"/></svg>',
        '          <div class="num" id="resNum"></div>',
        "        </div>",
        "        <div>",
        '          <h1>%s</h1>' % e(w["score"]),
        '          <span class="badge" id="resBadge" style="display:none"></span>',
        '          <p id="resLine"></p>',
        '          <p id="resNote">%s</p>' % e(w["score_note"]),
        "        </div>",
        "      </div>",
        '      <ol id="resList"></ol>',
    ] + ([debrief] if debrief else []) + (['      <button type="button" class="sub" id="again">%s</button>' % e(w["again"])] if again else []) + [
        "    </div>",
        "  </section>"])


def pass_mark_for(script, build, code, probs=None):
    """the pass mark a set's page applies: the final assessment's (FA, FB) only. 2.63.0 (owner Raivis, 2026-10-21, the
    instructors' review of IGF Basic): a module check shows no pass mark and no PASSED / NOT PASSED - its score tells the
    trainee and the instructor what was understood; 70 % is the course's final assessment's alone (L27 / L45)"""
    return pass_mark_of(script, build, probs) if cm.FINAL_SET.match(code or "") else 0


def pass_mark_of(script, build, probs=None):
    """the check's pass mark in %: the approved script's "pass_mark" (2.46.0 - the operator corrects it like any
    other word of the script: content_script.py propose {"script_field": "pass_mark"}), else the build sheet's, else 70"""
    raw = [(w, x) for w, x in (("script", script.get("pass_mark")), ("build sheet", build.get("pass_mark"))) if x not in (None, "")]
    for w, x in raw:                                   # "70 %" as the script guide writes it, 70, "70%": all 70
        if cs.percent(x) is None and probs is not None and not any("pass mark" in y and repr(x) in y for y in probs):
            probs.append("the %s's pass mark %r is not a whole number from 1 to 100 (70, or \"70 %%\") - 70 %% was used" % (w, x))
    s, b = (cs.percent(dict(raw).get(w)) for w in ("script", "build sheet"))
    if s and b and s != b and probs is not None and not any("pass mark" in x and "build sheet" in x for x in probs):
        probs.append("the script's pass mark is %s %%, the build sheet still says %s %% - the script's is used; take "
                     "\"pass_mark\" out of the build sheet" % (s, b))
    return s or b or DEFAULT_PASS


def theme_of(q, b, last, probs):
    """the look of a question's screen: the build sheet's "theme", else white - one surface to a page, the dark one only where
    a photograph needs it"""
    want = (b.get("theme") or "").strip().lower()
    if want and want not in THEMES:
        probs.append("%s: \"theme\": %r - a task screen is \"white\" or \"navy\"" % (q["id"], b.get("theme")))
        want = ""
    return THEMES[want] if want else "th-w"


def picture_notes(q, html_q):
    """every task screen shows the thing it asks about - a static 3D render, a photograph or a live 3D scene (blueprints.json
    "tasks", L67): a screen with no picture, or with a flat drawing as its picture, is said at build"""
    # tap where it sits: the map shows where, and the right tap opens the part's real photo
    if cs.mech(q) in ("panel_operate", "set_value", "compare", "where_it_sits") or "<canvas" in html_q or "data-3d" in html_q or "gi-frame" in html_q:
        return
    if not re.search(r'class="(ga|instrument)\b|<img\b', html_q):
        cm.note_once("Note: %s (%s) has no picture - a task screen shows the thing it asks about: a static 3D render or a "
                     "photograph in the build sheet's \"figure\" (blueprints.json \"tasks\")" % (q["id"], cs.mech(q)))
    elif re.search(r'<svg[^>]*class="taskfig', html_q):
        cm.note_once("Note: %s (%s) shows a flat drawing - a task screen's picture is a static 3D render, a photograph or a "
                     "live 3D scene, never a flat line drawing (L67)" % (q["id"], cs.mech(q)))


def page_html(script, slide, code, qs, build, mdir, figdir, version, approved, first_set, probs):
    m = cs.mid(script.get("module"))
    lang = (script.get("course_language") or "English")
    code_l = cm.lang_code(lang)                         # L19: the whole page in the course language
    w = WORDS.get(code_l) or WORDS["en"]
    short = short_title(slide.get("title"))
    if code == "MC":                                    # "Module check - Module 1" -> "Module 1 check"
        short = w["module_n_check"].format(n=script.get("module"))
    is_check = cm.is_check(code)                        # the module check, a final assessment variant (FA, FB): graded
    pass_mark = pass_mark_for(script, build, code, probs)
    sheet = build.get("screens") or {}
    try_tablet = (sheet.get(slide["id"]) or {}).get("try_tablet")
    if try_tablet is None:
        try_tablet = first_set and not is_check
    # a drawing labelled on this page gets its label bands on every question of the page - it is in the page once
    figs, sections = {"_bands": {((sheet.get(q["id"]) or {}).get("figure") or "").strip() for q in qs
                                 if cs.mech(q) == "label_diagram" and (sheet.get(q["id"]) or {}).get("label_bands") is not False}}, []
    last = "th-w"                                       # the opening screen is white
    for n, q in enumerate(qs, 1):
        last = theme_of(q, sheet.get(q["id"]) or {}, last, probs)
        # a framed task's page takes its screen's theme and the course's language
        html_q = question_html(n, q, dict(sheet.get(q["id"]) or {}, _theme=last, _lang=lang), mdir, figdir, figs, probs, w)
        html_q = html_q.replace('<section class="scr"', '<section class="scr %s"' % last, 1)
        if cs.group_of(q):                              # for one group only: the engine shows it to that group's trainees
            html_q = html_q.replace(' data-script="%s"' % q["id"], ' data-script="%s" data-group="%s"' % (q["id"], a(cs.group_of(q))), 1)
        picture_notes(q, html_q)
        sections.append(("  <!-- %s : %s -->\n" % (q["id"], cs.mech(q))) + html_q)
    pictures = any(not k.startswith("_") for k in figs) or figs.get("_pic") or any(cs.mech(q) == "read_instrument" for q in qs)
    kit = figs.get("_kit")
    if kit:                                             # the panel's controls are drawn by the figure kit, shipped like the engine
        for x in cm.KIT_FILES:
            canon, mine = os.path.join(cm.SKILLS, "course-visuals", "kit", x), os.path.join(mdir, "assets", x)
            sys.path.insert(0, os.path.join(cm.SKILLS, "course-module-ui", "scripts"))
            import design_system
            canon = design_system.shipped_src(canon)            # 2.70.0 - kit.js: its minified copy
            if not os.path.isfile(mine) or io.open(mine, "rb").read() != io.open(canon, "rb").read():
                probs.append("the module's copy of %s is not the factory's current one - run course-module-ui\\scripts\\"
                             "design_system.py install --update on the module folder" % x)
    stamp = ("GENERATED by course-factory %s compile_module.py from working_claude/script/%s.json (%s) and %s.build.json.\n"
             "     Do not edit this file: change the script (content_script.py propose) or the build sheet, and compile again."
             % (version, m, ("approved " + script.get("approved_hash", "")) if approved else "DRAFT - NOT APPROVED", m))
    head = ["<!DOCTYPE html>", '<html lang="%s">' % a(code_l or lang[:2].lower()), "<head>", "<!-- %s -->" % stamp,
            '<meta charset="utf-8">', '<meta name="viewport" content="width=device-width, initial-scale=1, maximum-scale=1">',
            "<title>%s — %s</title>" % (e(code), e(short))]
    team = slide.get("team") or {}
    if team:                                            # classroom-system.json team_task: marked on the slide AND the page
        head += ['<meta name="task-mode" content="team">',
                 '<meta name="task-roles" content="%s">' % a("|".join(n for n, _ in team_jobs(team))),
                 '<meta name="task-scope" content="%s">' % a(team.get("scope") if team.get("scope") in cs.TEAM_SCOPES else "team")]
    three = figs.get("_3d")                             # 2.74.0 - a 3D task: the factory's three.js and the 3D kit, as a 3D slide
    n2d = figs.get("_n2d")                              # tap where it sits: its map drawn by n2d.js, as on the slide
    for x in cm.N2D_FILES if n2d else ():
        canon, mine = os.path.join(cm.SKILLS, "course-visuals", "n2d", x), os.path.join(mdir, "assets", x)
        if not os.path.isfile(mine) or io.open(mine, "rb").read() != io.open(canon, "rb").read():
            probs.append("the module's copy of %s is not the factory's current one - run course-module-ui\\scripts\\"
                         "design_system.py install --update on the module folder" % x)
    head += ['<link rel="stylesheet" href="../assets/%s">' % x for x in PAGE_CSS[:-1] + (("kit.css",) if kit else ())
             + (("kit3d.css",) if three else ()) + (("n2d.css",) if n2d else ()) + PAGE_CSS[-1:]]         # the task's own sheet last
    head.append("</head>")
    groups = cs.groups_of(script) if any(cs.group_of(q) for q in qs) else {}
    first = try_screen(w) if try_tablet else intro_screen(slide, short, len(qs), pass_mark, w,
                                                          counts_by_group(qs, groups) if groups else None) if is_check else ""
    if team and cs.team_roles(team):                    # a team task opens on its roles (in place of trying the tablet)
        first = team_screen(slide, short, team, w)
    if team and not 2 <= len(team_questions(team)) <= 4:      # notes: a team task still builds
        cm.note_once("Note: %s - a team task ends with the team's debrief: \"team\": {\"debrief\": [2 to 4 questions]}" % code)
    if team and any(not d for _, d in team_jobs(team)):
        cm.note_once("Note: %s - every team role says what it does: \"roles\": [\"Leader: keeps the time and hands in\", ...]" % code)
    if groups:                                          # asked before anything else, once per course on the tablet
        first = group_screen(groups, w) + ("\n\n" + first if first else "")
    # 2.60.0 - a final assessment variant (FA, FB) is blind: the engine records each answer and moves on, and shows only
    # the score at the end - no right answer, no why, no verdict between questions (L27/L45; the module check is unchanged)
    blind = ' data-blind="1"' if cm.FINAL_SET.match(code or "") else ""
    # 2.74.0 (owner, 2026-10-28) - a wrong answer is told "not right" and its brief reason; the right answer is shown in the
    # debrief, where the class checks it together. "feedback": "now" at the top of the build sheet keeps the old reveal.
    reveal = "" if blind or (build.get("feedback") or "").lower() == "now" else ' data-reveal="debrief"'
    body = ['<body data-code="%s" data-title="%s" data-pass="%d"%s%s>' % (a(code), a(short), pass_mark, blind, reveal),
            '<a class="gbt-topback" href="#"><span class="gbt-ico">&#9664;</span> %s</a>' % e(w["back"]), ""]
    if team:                                            # filled by the engine from the classroom's gb-team
        body += ['<div class="teambar" id="teamBar" hidden><span class="tname" id="teamName"></span><span class="trole" id="teamRole">'
                 '</span><span class="tnote" id="teamNote"></span><span class="tdone" id="teamDone"></span></div>', ""]
    body += ['<header class="state">', '  <span class="part" id="partLbl"></span>'] + ([
            '  <button type="button" class="grp-lbl" id="grpLbl" hidden><span id="grpName"></span><span class="grp-chg">%s</span></button>'
            % e(w["grp_change"])] if groups else []) + ['  <span class="got" id="gotLbl"></span>',
            '  <div class="bar"><i id="barFill"></i></div>', "</header>", "", '<main class="wrap">', ""]
    if first:
        body += [first, ""]
    body += ["\n\n".join(sections), "", result_screen(w, again=not (blind or reveal), debrief=team_debrief(team, w) if team else ""),
             "", "</main>", "",
             '<div class="dock" id="dock"><button type="button" class="sub" id="go" disabled>%s</button></div>'
             % e(w["start_check"] if is_check else w["start_self"]), ""]
    if kit:
        body.append('<script src="../assets/kit.js"></script>')
        if os.path.isfile(os.path.join(mdir, cm.KIT_PARTS)):   # the course's own parts, as the deck loads them
            body.append('<script src="../%s"></script>' % cm.KIT_PARTS)
    if three:
        body += ['<script src="../%s"></script>' % cm.THREE_JS, '<script src="../assets/kit3d.js"></script>']
    if n2d:
        body += ['<script src="../assets/n2d-things.js"></script>', '<script src="../assets/n2d.js"></script>']
    body.append('<script src="../assets/gb_task.js"></script>')
    if pictures:                                        # the full-screen picture viewer (it brings its own look)
        body.append('<script src="../assets/gb_deck.js"></script>')
    body += ["</body>", "</html>", ""]
    if code_l not in WORDS:                             # reported, never a silent fall-back
        probs.append("%s: the course is in %s - the task screen's own words (Check, Next, Your score ...) are not in the factory in "
                     "that language, so they were written in English (task_pages.py WORDS, gb_task.js)" % (code, lang))
    return "\n".join(head + body)


def page_path(mdir, slide, code, script=None):
    """the page the deck's task slide opens - the same name compile_module.py gives data-task-href"""
    href = cm.task_href(code, short_title(slide.get("title")), mdir, script)
    return os.path.normpath(os.path.join(mdir, "presentation", href))


def compile_tasks(script, build, mdir, figdir, version, approved):
    """{path: page} for every set the engine can build, the problems, and the sets left as they are"""
    probs, pages, left = [], {}, []
    for x in ENGINE:
        canon, mine = os.path.join(cm.SKILLS, "course-task-ux", "assets", x), os.path.join(mdir, "assets", x)
        if not os.path.isfile(mine) or io.open(mine, "rb").read() != io.open(canon, "rb").read():
            probs.append("the module's copy of %s is not the factory's current one - run course-module-ui\\scripts\\"
                         "design_system.py install --update on the module folder" % x)
    first_module = str(script.get("module")) in ("1", "01")
    seen_sc = False
    for slide, code, qs in sets(script):
        not_yet = sorted({cs.mech(q) for q in qs} - BUILT)
        first_set = first_module and not seen_sc and code.startswith("SC")
        seen_sc = seen_sc or code.startswith("SC")
        if not_yet:                                     # only a script the factory would not accept has one
            probs.append("%s: unknown way(s) of answering %s - a script uses those of knowledge/media-and-tasks.json"
                         % (code, ", ".join(str(x) for x in not_yet)))
            continue
        pages[page_path(mdir, slide, code, script)] = page_html(script, slide, code, qs, build, mdir, figdir, version, approved,
                                                       first_set, probs)
    if any("assets/kit3d.js" in x for x in pages.values()):    # 2.74.0 - a 3D task: the 3D kit and three.js in the module
        for x in cm.KIT3D_FILES:
            mine = os.path.join(mdir, "assets", x)
            if not os.path.isfile(mine):
                probs.append("a 3D task needs %s in the module - run course-module-ui\\scripts\\design_system.py install --update" % x)
        mine = os.path.join(mdir, *cm.THREE_JS.split("/"))
        if os.path.isfile(cm.THREE_SRC) and (not os.path.isfile(mine) or io.open(mine, "rb").read() != io.open(cm.THREE_SRC, "rb").read()):
            import shutil
            os.makedirs(os.path.dirname(mine), exist_ok=True)
            shutil.copyfile(cm.THREE_SRC, mine)
    import answer_key                                   # 2.46.0 - the instructor's key, from the same approved script
    key = answer_key.key_page(script, build, mdir, version, approved, probs)
    if key:
        pages[key[0]] = key[1]
    return pages, probs, left
