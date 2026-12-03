"""The slide-layout preview for the owners' approval: every layout with its settings side by side.

    python design/layout-preview/build_preview.py

writes slides.html (every sample slide; slides.html#<id> shows one at full size) and index.html (the gallery), and
copies the deck's style files into assets/ so the page opens on its own. The slides use the deck's own tokens.css and
deck.css - what is approved here is what the compiler will draw. Sample words are maritime and in the course style; the
photographs are real (Gas Library, credited at the foot of index.html).
"""
import html
import io
import json
import os
import re
import shutil

HERE = os.path.dirname(os.path.abspath(__file__))
UI = os.path.join(HERE, "..", "..", "plugin", "skills", "course-module-ui", "templates")
e = lambda s: html.escape(str(s), quote=True)


def img(name, alt, pos=""):
    return '<img src="img/%s" alt="%s"%s>' % (name, e(alt), ' style="object-position:%s"' % pos if pos else "")


def svg(name):
    body = io.open(os.path.join(HERE, "img", name), encoding="utf-8").read()
    key = name.split(".")[0]
    return '<div id="%s" class="fill">%s</div>' % (key, body) if ("#%s " % key) in body else body


def lines(xs, cls="pts"):
    tag = "ol" if cls in ("steps", "legend") else "ul"
    return "<%s class=\"%s\">%s</%s>" % (tag, cls, "".join("<li>%s</li>" % x for x in xs), tag)


def head(kind, place, title):
    return '<p class="slide-kind"><b>%s</b> · %s</p><h2>%s</h2>' % (kind, place, title)


SIDE_LAYOUTS = ("section", "pins", "steps", "table", "task")     # as deck_render.py: a picture column beside the words
WORDS_MAX = 35                                                   # a slide carries about 35 words on screen


def frame(layout, body):
    """the markup deck_render.py writes around the parts: number's block over its photo, case's band, compare's labels"""
    if layout in ("number", "case"):
        pic_end = body.index("</div>") + len("</div>")
        return body[:pic_end] + '<div class="%s">' % ("cap" if layout == "number" else "band") + body[pic_end:] + "</div>"
    if layout == "compare":
        return re.sub(r"(<h3>.*?</h3><p>.*?</p>)", r'<div class="lab">\1</div>', body)
    return body


def section(sid, layout, body, side=None, share=None, dark=False, items=None, extra_cls="", style="", extra_attr=""):
    body = frame(layout, body)
    words = len(re.sub(r"<[^>]+>", " ", re.sub(r'<p class="slide-kind">.*?</p>|<svg.*?</svg>|<style.*?</style>', " ", body, flags=re.S)).split())
    if words > WORDS_MAX:
        print("NOTE %s: %d words on screen (about %d is the most)" % (sid, words, WORDS_MAX))
    cls = ["slide", "L-" + layout] + (["side"] if side and layout in SIDE_LAYOUTS else []) + (["dark"] if dark else []) + \
        ([extra_cls] if extra_cls else [])
    at = "".join(' data-%s="%s"' % (k, v) for k, v in (("side", side), ("share", share), ("items", items)) if v)
    return '<section id="%s" class="%s" data-layout="%s"%s%s%s>\n%s\n</section>' % (
        sid, " ".join(cls), layout, at, ' style="%s"' % style if style else "", extra_attr, body)


# ------------------------------------------------------------------ the samples: (layout, [variants])
# each variant: id, its settings as shown in the gallery, the section
def samples():
    S = []

    S.append(("photo-full", "The photograph is the slide. The title and one line sit on a solid block in a bottom corner.",
              "a strong wide photograph (1.3 wide or more), at most ~25 words",
              [("pf-a", "side right · dark", section("pf-a", "photo-full", '<div class="pic photo">%s</div><div class="cap">%s<div class="words"><p class="lead">Boil-off gas from the cargo has driven gas carriers for decades: the oldest IGF idea at sea.</p></div></div>'
                                                    % (img("lng_moss_fjord.jpg", "A Moss-type LNG carrier in a Norwegian fjord"), head("Theory", "M01 · 3", "Ships that run on their own cargo")), side="right", dark=True)),
               ("pf-b", "side left · light", section("pf-b", "photo-full", '<div class="pic photo">%s</div><div class="cap">%s<div class="words"><p class="lead">The ro-ro ferry LANDEGODE: LNG in her tanks, gas in her engines.</p></div></div>'
                                                      % (img("landegode_lng_ferry.jpg", "The LNG-fuelled ferry LANDEGODE at sea"), head("Theory", "M01 · 1", "A ship subject to the IGF Code")), side="left"))]))

    S.append(("section", "Opens the module or a part of it: its photograph on half the slide, or as the whole ground.",
              "the first slide of a module or a part",
              [("se-a", "side left · half · dark", section("se-a", "section", '<div class="pic photo">%s</div><p class="slide-kind"><b>Module 2</b> · IGF Basic</p><h2>Bunkering LNG safely</h2><div class="words"><p class="lead">From the bunker vessel to the ship\'s tank: who does what, and what can go wrong.</p></div>'
                                                         % img("bergensfjord_lng_truck_bunkering.jpg", "Truck-to-ship LNG bunkering of the ferry BERGENSFJORD", "35% 50%"), side="left", share="half", dark=True)),
               ("se-b", "side right · most (photo as ground) · dark", section("se-b", "section", '<div class="pic photo">%s</div><div class="cap"><p class="slide-kind"><b>Module 3</b> · IGF Basic</p><h2>The fuel on board</h2><div class="words"><p class="lead">Tanks, pipes and the spaces around them.</p></div></div>'
                                                                       % img("viking_grace_deck_tanks_at_sea.jpg", "Two LNG fuel tanks on the deck of a ferry at sunset"), side="right", share="most", dark=True)),
               ("se-c", "side right · half · light", section("se-c", "section", '<div class="pic photo">%s</div><p class="slide-kind"><b>Module 4</b> · IGF Basic</p><h2>When gas escapes</h2><div class="words"><p class="lead">Detection, shutdown and the first minutes after an alarm.</p></div>'
                                                           % img("gas_leak_drill_cutter.jpg", "A fire team in breathing apparatus during a gas leak drill"), side="right", share="half"))]))

    # percent of the photograph itself (the pin box follows the photo, not the slot)
    pins3 = [("1", 69, 64), ("2", 57, 61), ("3", 84, 50)]
    pins5 = pins3 + [("4", 55, 84), ("5", 93, 79)]

    def pinned(ps, photo):
        inside = lambda v: max(3, min(97, v))          # as deck_render.py: a pin stays 3 % inside the photo's edge
        return '<div class="pinbox" style="--ar:1.3333">' + photo + "".join('<span class="pin" style="left:%s%%;top:%s%%">%s</span>' % (inside(x), inside(y), n) for n, x, y in ps) + "</div>"
    S.append(("pins", "Numbered points on a real photograph, their names beside it - one pin lights per Next.",
              "a photograph where the trainee must find the parts (\"spots\" in the build sheet), 2-5 pins",
              [("pi-a", "side left · most · light · 3 items", section("pi-a", "pins", '<div class="pic photo">%s</div>%s<div class="words">%s</div>'
                                                                       % (pinned(pins3, img("bergensfjord_lng_truck_bunkering.jpg", "Truck-to-ship LNG bunkering of the ferry BERGENSFJORD")),
                                                                          head("Theory", "M02 · 4", "Truck-to-ship bunkering"),
                                                                          lines(["<b>LNG road tanker</b> - the fuel arrives by road", "<b>Bunker hose</b> - truck to ship, earthed", "<b>Bunkering station</b> - the ship's connection"], "legend")),
                                                                       side="left", share="most", items=3)),
               ("pi-b", "side right · half · dark · 5 items", section("pi-b", "pins", '<div class="pic photo">%s</div>%s<div class="words">%s</div>'
                                                                       % (pinned(pins5, img("bergensfjord_lng_truck_bunkering.jpg", "Truck-to-ship LNG bunkering of the ferry BERGENSFJORD")),
                                                                          head("Practice", "M02 · 5", "Name what you see"),
                                                                          lines(["LNG road tanker", "Bunker hose", "Bunkering station", "Safety zone barrier", "Fenders between ship and quay"], "legend")),
                                                                       side="right", share="half", dark=True, items=5))]))

    S.append(("figure-stage", "One drawing or 3D scene fills the slide; its numbered names in a row underneath.",
              "a drawing that is the point of the slide, 2-5 names under it",
              [("fs-a", "light · 3 items", section("fs-a", "figure-stage", '%s<div class="pic sheet">%s</div><div class="words">%s</div>'
                                                  % (head("Theory", "M01 · 15", "Stored cold - the pressure rises"), svg("s11.svg"),
                                                     lines(["<b>Heat leaks in</b> every hour", "<b>Boil-off gas</b> builds the pressure", "<b>Burn, re-liquefy</b> or let it build"], "legend")),
                                                  items=3, style="--n:3")),
               ("fs-b", "dark · 5 items", section("fs-b", "figure-stage", '%s<div class="pic sheet">%s</div><div class="words">%s</div>'
                                                % (head("Theory", "M01 · 5", "The fuel's path through the ship"), svg("s07.svg"),
                                                   lines(["Bunkering station", "Fuel tank", "Tank connection space", "Fuel preparation room", "Double-walled pipe"], "legend")),
                                                dark=True, items=5, style="--n:5"))]))

    S.append(("steps", "A photograph or drawing beside its numbered steps - the picture on either side, half or most of the slide.",
              "a procedure or the parts of one picture, 2-5 steps",
              [("st-a", "side right · half · light · 4 items", section("st-a", "steps", '<div class="pic photo">%s</div>%s<div class="words">%s</div>'
                                                                      % (img("esd_push_button.jpg", "An emergency shutdown push button on a bulkhead"),
                                                                         head("Theory", "M04 · 3", "When the gas alarm sounds"),
                                                                         lines(["Raise the alarm", "Stop hot work: no sparks", "Shut down the gas supply", "Muster at your station"], "steps")),
                                                                      side="right", share="half", items=4)),
               ("st-b", "side left · most · light · 3 items", section("st-b", "steps", '<div class="pic sheet">%s</div>%s<div class="words">%s</div>'
                                                                     % (svg("s04.svg"), head("Theory", "M01 · 7", "Reading the ship's plan"),
                                                                        lines(["Find the fuel tank", "Follow the pipe to the engine room", "Find the vent mast"], "steps")),
                                                                     side="left", share="most", items=3)),
               ("st-c", "side right · third · dark · 5 items", section("st-c", "steps", '<div class="pic photo">%s</div>%s<div class="words">%s</div>'
                                                                      % (img("eebd_donning_training.jpg", "Training in putting on an emergency escape breathing device", "50% 30%"),
                                                                         head("Practice", "M04 · 6", "Putting on an escape set"),
                                                                         lines(["Open the bag, pull out the hood", "Hood over your head", "The seal round your neck", "Check that the air flows", "Leave by the escape route"], "steps")),
                                                                      side="right", share="third", dark=True, items=5))]))

    S.append(("compare", "The slide split into two or three photographs, edge to edge; each one's name and line on a block at its foot.",
              "two or three kinds of one thing, \"tiles\" in the build sheet",
              [("co-a", "light · 2 items", section("co-a", "compare", '%s<div class="cols" style="--n:2"><div class="col"><div class="pic photo">%s</div><h3>Membrane</h3><p>A thin metal skin on insulation, inside the hull.</p></div><div class="col"><div class="pic photo">%s</div><h3>Moss</h3><p>Spheres that stand above the deck.</p></div></div>'
                                                % (head("Theory", "M03 · 2", "Two ways to carry LNG as cargo"), img("lng_membrane_schneeweisschen.jpg", "A membrane-type LNG carrier"),
                                                   img("lng_moss_fjord.jpg", "A Moss-type LNG carrier")), items=2)),
               ("co-b", "dark · 3 items", section("co-b", "compare", '%s<div class="cols" style="--n:3"><div class="col"><div class="pic photo">%s</div><h3>Membrane</h3><p>Inside the hull.</p></div><div class="col"><div class="pic photo">%s</div><h3>Moss</h3><p>Spheres above deck.</p></div><div class="col"><div class="pic photo">%s</div><h3>Type C</h3><p>Pressure vessels: the usual fuel tank.</p></div></div>'
                                                % (head("Theory", "M03 · 3", "Three kinds of tank"), img("lng_membrane_schneeweisschen.jpg", "A membrane-type LNG carrier"),
                                                   img("lng_moss_fjord.jpg", "A Moss-type LNG carrier"), img("typec_tanks_shipyard.jpg", "Type C LNG tanks at the shipyard")),
                                                dark=True, items=3))]))

    S.append(("number", "The photograph is the ground; one value to remember, very large, on a solid block over it.",
              "a limit, a reading or a figure the room must remember, 1-2 lines",
              [("nu-a", "side right · half · light", section("nu-a", "number", '<div class="pic photo">%s</div>%s<div class="words"><p class="big">98<small>%%</small></p><p class="lead">The most a fuel tank may be filled, at the reference temperature.</p></div>'
                                                         % (img("viking_grace_deck_tanks_at_sea.jpg", "Two LNG fuel tanks on the deck of a ferry"), head("Theory", "M01 · 6", "Never filled to the top")),
                                                         side="right", share="half", items=1)),
               ("nu-b", "side left · most · dark", section("nu-b", "number", '<div class="pic photo">%s</div>%s<div class="words"><p class="big">0.28<small>MPa</small></p><p class="lead">A gas: vapour pressure above this, absolute, at 37.8 °C.</p></div>'
                                                       % (img("typec_tanks_shipyard.jpg", "Type C LNG tanks at the shipyard"), head("Theory", "M01 · 2", "What counts as a gas")),
                                                       side="left", share="most", dark=True, items=1))]))

    S.append(("table", "A short table beside its picture - the picture a third or half of the slide.",
              "values side by side (\"a | b | c\" lines), 2-5 rows",
              [("ta-a", "side right · half · light · 3 rows", section("ta-a", "table", '<div class="pic photo">%s</div>%s<div class="words"><table class="tbl"><tr><th>Reading</th><th>What happens</th></tr><tr><td>20 %% LEL</td><td>Alarm on the bridge and in the control room</td></tr><tr><td>40 %% LEL</td><td>Gas supply to the space shut off</td></tr></table></div>'
                                                                       % (img("fixed_gas_detector.jpg", "A fixed gas detector on a bulkhead"), head("Theory", "M01 · 12", "What the gas detectors do")),
                                                                       side="right", share="half", items=3)),
               ("ta-b", "side left · half · dark · 4 rows", section("ta-b", "table", '<div class="pic photo">%s</div>%s<div class="words"><table class="tbl"><tr><th></th><th>Gas safe</th><th>ESD-protected</th></tr><tr><td>One failure</td><td>no gas inside</td><td>gas may enter</td></tr><tr><td>Fuel pipes</td><td>double-walled</td><td>single, watched</td></tr><tr><td>On a leak</td><td>no action</td><td>ignition sources off</td></tr></table></div>'
                                                                   % (img("esd_push_button.jpg", "An emergency shutdown push button"), head("Theory", "M01 · 10", "Two ways to make an engine room safe")),
                                                                   side="left", share="half", dark=True, items=4))]))

    S.append(("case", "The headline band: the photograph is the ground; a band across the full width carries the claim or the question, the room's answers beside it; on the last Next the right one fills green and the answer shows.",
              "the room decides before it is told: true or false, or 2-4 choices",
              [("ca-a", "half · dark · claim, answer shown", section("ca-a", "case", '<div class="pic photo">%s</div><div class="words">%s<p class="claim">A methanol-fuelled ship cannot meet the IGF Code.</p><div class="answer"><p><b>False</b> - an alternative design shows it meets the same goals.</p></div></div><div class="vote"><button type="button">True</button><button type="button" class="ok">False</button></div>'
                                                                 % (img("landegode_lng_ferry.jpg", "An LNG-fuelled ferry at sea", "64% 50%"), head("True or false?", "M01 · 3", "How the Code is built")),
                                                                 share="half", dark=True, items=2, extra_attr=" data-last")),
               ("ca-b", "half · light · 3 choices, B picked", section("ca-b", "case", '<div class="pic photo">%s</div><div class="words">%s<p class="ask">Gas alarm in the fuel preparation room. What first?</p></div><div class="opts"><button type="button" class="opt">Open the door to see</button><button type="button" class="opt picked">Stay out, raise the alarm, report</button><button type="button" class="opt">Reset the alarm and watch it</button></div>'
                                                                     % (img("gas_leak_drill_cutter.jpg", "A fire team in breathing apparatus during a gas leak drill", "50% 38%"), head("What would you do?", "M04 · 2", "Alarm in the fuel preparation room")),
                                                                     share="half", items=3))]))

    band4 = ["Safety zone set, checklist signed", "Hose connected and earthed", "Transfer, watched at both ends", "Hose purged and disconnected"]
    S.append(("band", "A panoramic photograph across the slide; the stages of a sequence in a row under it.",
              "a process in stages that one wide photograph shows, 3-5 stages",
              [("ba-a", "light · 4 items", section("ba-a", "band", '%s<div class="pic photo">%s</div><div class="words">%s</div>'
                                                % (head("Theory", "M02 · 6", "Truck-to-ship bunkering, in four stages"),
                                                   img("lng_truck_to_ship_bunkering.jpg", "Three LNG road tankers on a quayside in Stockholm"), lines(band4, "steps")),
                                                items=4, style="--n:4")),
               ("ba-b", "dark · 5 items", section("ba-b", "band", '%s<div class="pic photo">%s</div><div class="words">%s</div>'
                                                % (head("Theory", "M02 · 7", "The bunkering sequence"),
                                                   img("lng_truck_to_ship_bunkering.jpg", "Three LNG road tankers on a quayside in Stockholm"),
                                                   lines(["Safety zone and checklist", "Hose connected, earthed", "Hose cooled down", "Transfer, watched", "Purged, disconnected"], "steps")),
                                                dark=True, items=5, style="--n:5"))]))

    S.append(("task", "A task the trainees open on the tablet, or do in the room: its code, what to do, how long.",
              "every task slide and room activity; the photo of the place, or the tablet",
              [("tk-a", "side right · third · light · tablet", section("tk-a", "task", '<div class="pic tablet">%s</div><p class="slide-kind"><b>Task</b> · M01 · SC1</p><p class="code">SC1</p><h2>Self-check: the Code and the ship\'s design</h2><div class="words"><p class="meta"><span>10 min</span><span>6 questions</span><span>On your own</span></p><p class="lead">Open the tablet: Module 1, task SC1.</p></div>'
                                                                      % img("task_tablet.png", ""), side="right", share="third", items=1)),
               ("tk-b", "side left · half · dark · photo", section("tk-b", "task", '<div class="pic photo">%s</div><p class="slide-kind"><b>Task</b> · M04 · A04</p><p class="code">A04</p><h2>Gas leak drill on deck</h2><div class="words"><p class="meta"><span>15 min</span><span>Teams of four</span></p>%s</div>'
                                                                  % (img("gas_leak_drill_cutter.jpg", "A fire team in breathing apparatus during a gas leak drill"),
                                                                     lines(["Leader, two in breathing sets, one at the boundary", "Find the leak with the portable detector", "Report: where, how much, what you shut"], "steps")),
                                                                  side="left", share="half", dark=True, items=3))]))

    take = ["<b>IGF Code</b>: gas-fuel rules", "<b>Goals</b> first, then rules",
            "<b>The tank</b> away from side and bottom", "<b>Gas safe</b> or ESD-protected",
            "<b>Detect</b> and shut down", "<b>98 %</b>, never full"]
    S.append(("recap", "What to take away, numbered, across the whole slide.",
              "the module's closing slide, before the module check, 3-6 points",
              [("re-a", "light · 3 items", section("re-a", "recap", '%s<div class="words">%s</div>' % (head("Summary", "M01 · 18", "What to take away"), lines(take[:3], "steps")), items=3)),
               ("re-b", "light · 4 items", section("re-b", "recap", '%s<div class="words">%s</div>' % (head("Summary", "M02 · 16", "What to take away"), lines(take[:4], "steps")), items=4)),
               ("re-c", "dark · 6 items", section("re-c", "recap", '%s<div class="words">%s</div>' % (head("Summary", "M01 · 18", "What to take away"), lines(take, "steps")), dark=True, items=6))]))
    return S


SLIDES_HEAD = """<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Slide layouts - one slide</title><link rel="stylesheet" href="assets/tokens.css"><link rel="stylesheet" href="assets/deck.css">
<style>body{background:var(--grey)}</style></head><body><main id="stage">"""
SLIDES_TAIL = """</main><script>
function show(){var id=(location.hash||"").slice(1),s=document.getElementById(id)||document.querySelector(".slide");
document.querySelectorAll(".slide").forEach(function(x){x.classList.toggle("active",x===s)});}
addEventListener("hashchange",show);show();
</script></body></html>"""

INDEX_CSS = """
body{margin:0;background:var(--paper);color:var(--ink);font-family:var(--font);font-size:17px;line-height:1.45}
header{background:var(--navy);color:var(--white);padding:40px 48px 32px}
header h1{margin:0 0 .3em;font-size:44px;font-weight:800;letter-spacing:-.01em}
header p{margin:0;max-width:1100px;color:var(--on-navy)}
.bar{position:sticky;top:0;z-index:5;display:flex;gap:12px;align-items:center;flex-wrap:wrap;padding:12px 48px;background:var(--white);border-bottom:1px solid var(--line-l)}
.bar button{min-height:44px;padding:0 18px;border:2px solid var(--navy);border-radius:var(--r-s);background:var(--white);color:var(--navy);font:700 15px var(--font);cursor:pointer}
.bar button.on{background:var(--navy);color:var(--white)}
.bar a{color:var(--steel);font-weight:600;text-decoration:none;margin-right:6px}
.layout{padding:40px 48px 8px;border-bottom:1px solid var(--line-l)}
.layout h2{margin:0;font-size:30px;font-weight:800;color:var(--navy)}
.layout h2 span{color:var(--blue);margin-right:.4em}
.layout .what{margin:.3em 0 0;max-width:1000px}
.layout .when{margin:.2em 0 18px;color:var(--dim-l)}
.row{display:flex;gap:28px;flex-wrap:wrap;padding-bottom:32px}
figure{margin:0}
.frame{position:relative;overflow:hidden;border:1px solid var(--line-l);background:var(--white)}
.frame iframe{position:absolute;left:0;top:0;border:0;transform-origin:0 0}
figcaption{margin-top:8px;font-weight:700;color:var(--navy)}
figcaption a{margin-left:10px;font-weight:600;color:var(--steel)}
.settings{margin:10px 48px 0;border-collapse:collapse;font-size:15px}
.settings td,.settings th{padding:6px 18px 6px 0;border-bottom:1px solid var(--line-l);text-align:left;vertical-align:top}
footer{padding:32px 48px 60px;color:var(--dim-l);font-size:14px}
footer li{margin:.2em 0}
"""

INDEX_JS = """
var SIZES={desk:[1920,1080],tab:[1280,800]},W=600,cur="desk";
function size(k){cur=k;var s=SIZES[k],sc=W/s[0];document.querySelectorAll(".frame").forEach(function(f){
f.style.width=W+"px";f.style.height=Math.round(s[1]*sc)+"px";var i=f.querySelector("iframe");i.style.width=s[0]+"px";i.style.height=s[1]+"px";i.style.transform="scale("+sc+")";});
document.querySelectorAll(".bar button[data-s]").forEach(function(b){b.classList.toggle("on",b.dataset.s===k)});}
function wide(n){W=n;size(cur);}
size("desk");
"""


def main():
    os.makedirs(os.path.join(HERE, "assets"), exist_ok=True)
    for src, name in ((os.path.join(UI, "tokens.css"), "tokens.css"), (os.path.join(UI, "deck.css"), "deck.css"),
                      (os.path.join(UI, "fonts", "raleway-variable.ttf"), "raleway-variable.ttf")):
        shutil.copyfile(src, os.path.join(HERE, "assets", name))
    S = samples()
    slides = [v[2] for _, _, _, vs in S for v in vs]
    io.open(os.path.join(HERE, "slides.html"), "w", encoding="utf-8", newline="\n").write(
        SLIDES_HEAD + "\n" + "\n\n".join(slides) + "\n" + SLIDES_TAIL)
    page = "\n".join(slides)
    credits = [c for c in json.load(io.open(os.path.join(HERE, "img", "credits.json"), encoding="utf-8")) if c["file"] in page]
    out = ['<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">',
           '<title>Slide layouts</title><link rel="stylesheet" href="assets/tokens.css"><style>%s</style></head><body>' % INDEX_CSS,
           '<header><h1>Slide layouts - for approval</h1><p>Twelve layouts, each a different shape. The writer picks one per '
           'slide and sets it: <b>side</b> (where the picture goes), <b>share</b> (third, half or most of the slide), '
           '<b>light or dark</b>, and <b>items</b> (how many lines, pins, pictures or steps). The code fills exactly that '
           'layout and never invents one. Each frame is a real slide at 1920 x 1080 (or the tablet, 1280 x 800), drawn by the '
           'deck\'s own stylesheet; "open" shows it full size. Rules kept by the checks: never the same layout on two '
           'neighbouring slides, none on more than about a third of a module, text at least 22 px on the tablet.</p></header>',
           '<div class="bar"><button data-s="desk" onclick="size(\'desk\')">1920 x 1080</button>'
           '<button data-s="tab" onclick="size(\'tab\')">Tablet 1280 x 800</button>'
           '<button onclick="wide(600)">Small</button><button onclick="wide(900)">Large</button><span style="width:16px"></span>'
           + "".join('<a href="#%s">%s</a>' % (n, n) for n, _, _, _ in S) + "</div>"]
    for k, (name, what, when, vs) in enumerate(S, 1):
        out.append('<section class="layout" id="%s"><h2><span>%d</span>%s</h2><p class="what">%s</p><p class="when">Used for: %s</p><div class="row">'
                   % (name, k, name, e(what), e(when)))
        for vid, settings, _ in vs:
            out.append('<figure><div class="frame"><iframe src="slides.html#%s" title="%s %s" loading="lazy"></iframe></div>'
                       '<figcaption>%s<a href="slides.html#%s" target="_blank">open</a></figcaption></figure>' % (vid, name, e(settings), e(settings), vid))
        out.append("</div></section>")
    out.append("<footer><b>Photographs</b> (Gas Library; each opens full screen in a real deck with this record):<ul>%s</ul>"
               "Drawings: IGF Basic, Module 1 (NOVIKONTAS).</footer>" % "".join(
                   "<li>%s - %s, %s%s</li>" % (e(c["file"]), e(c["credit"] or "author on source page"), e(c["licence"]),
                                                (' - <a href="%s">source</a>' % e(c["source"])) if c["source"] else "") for c in credits))
    out.append("<script>%s</script></body></html>" % INDEX_JS)
    io.open(os.path.join(HERE, "index.html"), "w", encoding="utf-8", newline="\n").write("\n".join(out))
    print("wrote index.html and slides.html: %d layouts, %d slides" % (len(S), len(slides)))


if __name__ == "__main__":
    main()
