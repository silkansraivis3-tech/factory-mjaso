#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""fit_gate - the deck walked as the instructor walks it, and every step measured: Start, then Next to the end, through
every figure step and every question's answer. A word the trainee cannot see, or a picture shown only in part, fails it.

    python fit_gate.py <deck index.html | module folder> [--viewport 1280x800 ...] [--min-shown 0.8] [--json out.json]

run_audits.py measures each slide as it first opens; a slide whose last Next shows more (the answer to the room's
question, the last line of a list) was never measured there - GAS BASIC's 37 answers were cut at the tablet's size and
every audit passed. This gate presses Next.

Fails on, at each step of each slide:
  cut     words cut off by the box that holds them, or by the screen (more than 8 px)
  spill   a card, a line or a picture past the edge of the slide
  picture shown in part - less than --min-shown of it (0.8) - or stretched, or its box cut; a picture inside
          data-fit="cover" is a backdrop and may be cropped; a full-bleed photograph (photo-full) is held to FULL_BLEED,
          because its box takes the screen's shape; a picture that does not load
Sizes: 1280x800 (the tablets), 1024x768 and 1280x720 unless --viewport is given.
Motion is off while measuring (the page asks for reduced motion; each step is measured once it is quiet): the same final
state of every step, in well under half the time. --motion measures with the deck's own motion and waits for it.
--cache FILE: a slide walked clean at a size, and unchanged since in everything it loads (check_cache.py's fingerprint: its
own HTML, the module's shared files, this checker), is passed over with Next and not measured again; a slide that had a
finding is always walked again, and --full walks every slide.

It drives the Chrome or Edge already on the computer through Playwright (python -m pip install playwright - no browser
download). Exit 0 every step fits, 1 something does not (each slide, step and size named), 2 nothing could be measured.
The deck is never changed.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from test_audit_drawing import browser  # noqa: E402  - the one place that finds Chrome or Edge
sys.path.insert(0, str(HERE.parents[2] / "course-factory" / "scripts"))
import browser_slots  # noqa: E402  - one pool of hidden browsers for the whole computer
import check_cache  # noqa: E402  - a slide walked clean is not walked again until something it loads changes

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
SIZES = ("1280x800", "1024x768", "1280x720")
MAX_STEPS = 3000
# a photo-full photograph fills a box of the screen's own shape, 4:3 to 16:9, so no one crop shows 80 % of itself on every
# screen; any photograph from 4:3 to 16:9 shows at least 3/4 of itself on each of them, and that is what it must show
FULL_BLEED = 0.74
# a photograph beside the words fills its column's full height round its focus point, the column as wide as the photo's
# shape and the words allow (deck.css .fit): the crop keeps the subject, so it is held only to this share of itself - a
# 16:9 photo in a half column at 1024 x 768 shows 42 %; a panorama in a third column fails
FOCUS_SHOWN = 0.4
PROBE =(HERE / "fit_probe.js").read_text(encoding="utf-8")
SETTLE = """() => { for (const a of document.getAnimations()) { try { const t = a.effect && a.effect.getComputedTiming();
  if (t && t.endTime !== Infinity) a.finish(); } catch (e) {} } }"""


def floor(f, min_shown):
    """the least of itself a picture must show: a focused side photo FOCUS_SHOWN, a full-bleed one FULL_BLEED"""
    if f.get("focused"):
        return min(min_shown, FOCUS_SHOWN)
    return min(min_shown, FULL_BLEED) if f.get("full") else min_shown


def find_deck(arg):
    p = Path(arg)
    for d in (p, p / "presentation" / "index.html", p / "index.html"):
        if d.is_file():
            return d.resolve()
    return None


# the 2D kit's own check (kit2d.js KIT2D.audit) on the figures of the slide in front: words over words, words or shapes cut
# at the edge, a label on a line - measured once the figure has stopped moving
# 2.137.7 - only a figure on screen: a drawing put away at its slide's answer stop (the band, IT course M05 s08) has no box
KIT2D = """(id) => { const s = document.getElementById(id); if (!s) { return null; }
  const on = f => s.contains(f.host) && f.host.getClientRects().length && f.host.getBoundingClientRect().height > 2;
  const fs = (window.KIT2D ? KIT2D.figures.filter(on) : []).map(f => [f, KIT2D]).concat(window.N2D ? N2D.figures.filter(on).map(f => [f, N2D]) : []);
  if (!fs.length) { return null; }
  return { idle: fs.every(p => p[0].idle()), found: [].concat.apply([], fs.map(p => p[1].audit(p[0]))) }; }"""


# 2.116.1 - a figure on the slide in front still drawing a step (kit: a frame loop or a line being laid; 2D kit: not idle)
BUSY = """(id) => { const s = document.getElementById(id); if (!s) { return false; }
  const kit = [].slice.call(s.querySelectorAll('[data-kit]')).some(h => { const f = h.__kit; return f && f !== 'bad' && (f.raf || f.laying); });
  const k2 = !!(window.KIT2D && KIT2D.figures.some(f => s.contains(f.host) && !f.idle())) || !!(window.N2D && N2D.figures.some(f => s.contains(f.host) && !f.idle()));
  return kit || k2; }"""


# 2.115.0 - a figure with steps that does not change on any Next is a dead drawing (PM M02 s12, s13: the chart stayed an empty
# axis on every Next). Its state at a stop: a hash of what it drew.
KITSTATE = """(id) => { const s = document.getElementById(id); if (!s) { return null; }
  const hs = [].slice.call(s.querySelectorAll('[data-kit], [data-kit2d], [data-n2d], [data-custom-fig]')); if (!hs.length) { return null; }
  let steps = 0, sig = '';
  hs.forEach(h => { const f = h.__kit || h.__k2 || h.__n2; if (f && f !== 'bad') { steps += (f.spec && f.spec.steps || f.steps || []).length; }
    const cs = h.querySelector && h.querySelector('script[data-custom-steps]');       /* 2.116.0: a custom figure's declared steps */
    if (cs) { try { const d = JSON.parse(cs.textContent); steps += (Array.isArray(d) ? d : (d.steps || [])).length; } catch (e) {} }
    const t = h.innerHTML; let x = 0; for (let i = 0; i < t.length; i++) { x = (x * 31 + t.charCodeAt(i)) | 0; } sig += ':' + t.length + ':' + x; });
  return { steps: steps, sig: sig }; }"""


# the lines lit now on the slide (.cur): one stop's signature; a signature that comes back after another one is a second pass
CURSIG = """(id) => { const s = document.getElementById(id); if (!s) { return ''; }
  const a = s.hasAttribute('data-stops') || s.querySelector('[data-k]') ? 'data-k' : 'data-i';    /* the slide's own stops, else its lines */
  return [].slice.call(s.querySelectorAll('.cur')).filter(x => !x.hasAttribute('data-ks')).map(x => x.getAttribute(a) != null ? a + x.getAttribute(a) : '')
    .filter(Boolean).sort().join(','); }"""


# motion off (the page asks for reduced motion, which the deck, the kit and the 2D kit honour: no fade, no step transition, a
# figure step drawn at once): a step is measured as soon as nothing finite is running and no figure is drawing, not after a
# fixed wait for a fade that no longer happens
QUIET = """(id) => new Promise(res => { let n = 0; const t0 = performance.now(); const busy = (%s);
  const tick = () => { const run = document.getAnimations().some(a => { try { const t = a.effect && a.effect.getComputedTiming();
      return a.playState === 'running' && t && t.endTime !== Infinity; } catch (e) { return false; } });
    n = (run || busy(id)) ? 0 : n + 1;
    if (n >= 3 || performance.now() - t0 > 2500) { res(n >= 3); } else { requestAnimationFrame(tick); } };
  tick(); })""" % BUSY
MIN_WAIT = 150


def stop_state(page, r, cur, ks):
    """one stop's measured state for the --states record: what the probe found, the lit lines, the figure's signature"""
    return {"slide": r["id"], "probe": r, "cur": cur, "kit": ks, "walk": page.evaluate(WALKINFO, r["id"])}


def walked_twice(seqs):
    """[(slide id, message)] for each slide where a line lit at one stop is lit again after the walk moved on"""
    out = []
    for sid, seq in seqs.items():
        done, last = set(), None
        for sig in seq:
            if sig and sig != last:
                # a line still lit from the stop before never left: a figure's last line kept lit beside the question
                # (SCMA M01 s19) is no second pass; a line lit, left and lit again is
                again = sorted(set(sig.split(",")) & done - set((last or "").split(",")))
                if again:
                    out.append((sid, "Next walks its lines twice on %s - %s lit again after the walk moved on; each line "
                                     "should light once (then the question, then the answer)" % (sid, ", ".join(again))))
                    break
                done |= set(sig.split(","))
            last = sig or last
    return out


def dead_figures(states):
    """[(slide id, message)] for each slide whose figure has steps and drew the same at every stop of the walk"""
    out = []
    for sid, seen in states.items():
        if seen["steps"] and len(seen["sigs"]) == 1 and seen["stops"] > 1:
            out.append((sid, "the drawing on %s does not change on any Next (%d stops walked, its figure has %d step(s)) - "
                             "point its steps' \"line\" at lines the slide lights, or mark the step \"reveal\": true "
                             "to play it with the answer" % (sid, seen["stops"], seen["steps"])))
    return out


# 2.116.0 - the walk review's stop record: the lit lines' text, whether the room's question / its answer is on screen, and
# the figure's signature - saved beside a full-size screenshot of the slide, at 1280x800 only (walk_review.py reads them;
# the reviewer judges every hard gate on it - on 480 px pictures reviewers missed real faults and flagged false ones)
WALKINFO = """(id) => { const s = document.getElementById(id); if (!s) { return null; }
  const vis = e => { for (let x = e; x && x !== document.body; x = x.parentElement) { const c = getComputedStyle(x);
    if (c.display === 'none' || c.visibility === 'hidden' || parseFloat(c.opacity) < 0.05) { return false; } } return true; };
  const t = e => (e.textContent || '').replace(/\\s+/g, ' ').trim().slice(0, 160);
  const a = s.hasAttribute('data-stops') || s.querySelector('[data-k]') ? 'data-k' : 'data-i';
  const lit = [].slice.call(s.querySelectorAll('.cur')).filter(x => !x.hasAttribute('data-ks')).map(t).filter(Boolean);
  const ask = [].slice.call(s.querySelectorAll('.ask')).filter(vis).map(t);
  const rev = [].slice.call(s.querySelectorAll('.lt-ans-under, .lt-ans-over, .reveal, [data-reveal]')).filter(vis).map(t).filter(Boolean);
  let sig = ''; [].slice.call(s.querySelectorAll('[data-kit], [data-kit2d], svg, canvas')).forEach(h => { const q = h.innerHTML || '';
    let x = 0; for (let i = 0; i < q.length; i++) { x = (x * 31 + q.charCodeAt(i)) | 0; } sig += ':' + q.length + ':' + x; });
  /* the biggest figure on screen as shares of the slide (x, y, w, h): the walk review's blank-figure check reads its pixels */
  const sr = s.getBoundingClientRect(); let fb = null;
  [].slice.call(s.querySelectorAll('[data-kit], [data-kit2d], [data-n2d], [data-custom-fig]')).filter(vis).forEach(h => {
    const r = h.getBoundingClientRect();
    if (r.width > 40 && r.height > 40 && sr.width && sr.height && (!fb || r.width * r.height > fb[2] * fb[3] * sr.width * sr.height)) {
      const x0 = Math.max(r.left, sr.left), y0 = Math.max(r.top, sr.top), x1 = Math.min(r.right, sr.right), y1 = Math.min(r.bottom, sr.bottom);
      if (x1 > x0 && y1 > y0) { fb = [(x0 - sr.left) / sr.width, (y0 - sr.top) / sr.height, (x1 - x0) / sr.width, (y1 - y0) / sr.height]; } } });
  return { lit: lit, ask: ask, reveal: rev, fig: sig, figbox: fb ? fb.map(v => Math.round(v * 1000) / 1000) : null,
           title: t(s.querySelector('h1, h2, .title') || s).slice(0, 80) }; }"""
WALK_WIDTH = 1280


def save_shot(page, sid, path):
    """the slide in front, clipped, as a PNG about WALK_WIDTH px wide (Pillow shrinks it when it is there)"""
    path.parent.mkdir(parents=True, exist_ok=True)
    page.locator("#" + sid).screenshot(path=str(path))
    try:
        from PIL import Image
        im = Image.open(path)
        if im.width > WALK_WIDTH:
            im.convert("RGB").resize((WALK_WIDTH, round(im.height * WALK_WIDTH / im.width)), Image.LANCZOS).save(path)
    except ImportError:
        pass


ACTIVE = "() => { const s = document.querySelector('.slide.active'); return s ? s.id : ''; }"
SLIDE_IDS = "() => [...document.querySelectorAll('.slide')].map(s => s.id)"


def plan_skips(ids, units, store, carry=None):
    """the slide ids this walk leaves out: each was walked clean at this size and is unchanged in everything it loads
    (check_cache's fingerprint, shared files and this checker included). units: [(cache key, fingerprint)] of the deck's
    slides in order. carry: with a walk folder, the slides whose earlier pictures are still there (only those can be left out).
    A deck the fingerprints cannot follow slide for slide, or with a missing or repeated id, leaves nothing out"""
    if not units or len(ids) != len(units) or "" in ids or len(set(ids)) != len(ids):
        return set()
    return {sid for sid, (key, fp) in zip(ids, units) if store.clean(key, fp) and (carry is None or sid in carry)}


def walk(page, deck, min_shown, shots=None, record=None, still=False, states_out=None, skip_for=None, ran=None):
    """[(slide id, step on that slide, kind, what)] for one deck at the page's size. shots: a folder - each stop is saved as
    <slide>_k<step>.png there (the walk review), record: a list that gets one dict per stop. still: the page runs with motion
    off (reduced motion is already asked of it) and each stop is measured once it is quiet. states_out: a list that gets each
    stop's measured state (--states). skip_for(ids): the ids of slides to pass over with Next, unmeasured (still only); ran: a
    dict that gets "ids", "skipped" and "walked" (the slides measured)"""
    found, at, states, seqs = [], {}, {}, {}
    page.goto(deck.as_uri())
    page.wait_for_timeout(300 if still else 600)
    ids = page.evaluate(SLIDE_IDS) or []
    skip = set(skip_for(ids)) if (skip_for and still) else set()
    if ran is not None:
        ran.update(ids=ids, skipped=skip, walked=at)
    if shots is not None:
        # a slide's stop pictures from an earlier walk go first: a slide that now has fewer stops kept its old last ones,
        # and the reviewers judged them (IGF M01 s06_k5 showed a photo the slide no longer had)
        for sid in page.evaluate("() => [...document.querySelectorAll('section.slide[id]')].map(s => s.id)") or []:
            if sid in skip:
                continue
            for old in Path(shots).glob("%s_k*.png" % sid):
                try:
                    old.unlink()
                except OSError:
                    pass
    if page.locator("#startBtn").count():
        page.click("#startBtn")
    for _ in range(MAX_STEPS):
        if skip and page.evaluate(ACTIVE) in skip:
            nxt = page.locator("#btnNext")
            if not nxt.count() or nxt.is_disabled():
                break
            nxt.click()
            continue
        if still:
            page.wait_for_timeout(MIN_WAIT)
            page.evaluate(QUIET, (page.evaluate("() => { const s = document.querySelector('.slide.active'); return s ? s.id : ''; }")))
            page.evaluate(SETTLE)
        else:
            page.wait_for_timeout(450)
            page.evaluate(SETTLE)
            page.wait_for_timeout(120)
        r = page.evaluate("() => window.FitProbe()")
        if r and any(r[k] for k in ("cut", "spill")):
            # a step still moving (a card opening after its delay) is measured again once it has settled
            page.wait_for_timeout(1500)
            page.evaluate(SETTLE)
            r = page.evaluate("() => window.FitProbe()")
        if r:
            step = at[r["id"]] = at.get(r["id"], 0) + 1
            cur = page.evaluate(CURSIG, r["id"])
            seqs.setdefault(r["id"], []).append(cur)
            if shots is not None:
                # 2.116.1 - the walk shot waits for the figure to stop moving (PM M02 s07-s12 were shot half-drawn)
                for _ in range(20):
                    if not page.evaluate(BUSY, r["id"]):
                        break
                    page.wait_for_timeout(250)
                page.evaluate(SETTLE)
                try:
                    name = "%s_k%d.png" % (r["id"], step)
                    save_shot(page, r["id"], Path(shots) / name)
                    info = page.evaluate(WALKINFO, r["id"]) or {}
                    if record is not None:
                        record.append(dict(info, slide=r["id"], k=step, file=name))
                except Exception as err:   # a shot that could not be taken never fails the fit walk: the stop is recorded
                    if record is not None:  # with no picture (2.125.0), and the walk review refuses its slide
                        record.append({"slide": r["id"], "k": step, "file": "", "lost": str(err)[:160]})
            ks = page.evaluate(KITSTATE, r["id"])
            if states_out is not None:
                states_out.append(dict(stop_state(page, r, cur, ks), step=step))
            if ks:
                seen = states.setdefault(r["id"], {"steps": ks["steps"], "sigs": set(), "stops": 0})
                seen["sigs"].add(ks["sig"])
                seen["stops"] += 1
            for k in ("cut", "spill"):
                for f in r[k]:
                    found.append((r["id"], step, k, "%s px %s: \"%s\"%s" % (f["px"], f["el"], f["words"],
                                                                         " (cut by %s)" % f["by"] if f.get("by") else "")))
            for f in r["pic"]:
                if f.get("broken"):
                    found.append((r["id"], step, "picture", "%s does not load" % f["src"]))
                elif not f["backdrop"] and f["part"] < floor(f, min_shown):
                    found.append((r["id"], step, "picture", "%s shows %d %% of itself (%s picture in a %s box, %s)%s"
                                  % (f["src"], round(f["part"] * 100), f["natural"], f["box"], f["fit"],
                                     " - a full-bleed photograph is 4:3 to 16:9" if f.get("full") else
                                     " - a photograph beside the words: give it a wider share, or a photo of the column's shape"
                                     if f.get("focused") else "")))
                elif f["stretch"] > 1.1:
                    found.append((r["id"], step, "picture", "%s stretched x%.2f" % (f["src"], f["stretch"])))
                elif f["seen"] < 0.9 and not f.get("zoomed"):   # 2.137.4: a photo zoomed in on a part is cropped on purpose
                    found.append((r["id"], step, "picture", "%s: only %d %% of its box is seen (cut by %s)"
                                  % (f["src"], round(f["seen"] * 100), f["by"])))
            k2 = page.evaluate(KIT2D, r["id"])
            for _ in range(12):                       # a 2D-kit figure still moving is measured once it has settled
                if not k2 or k2["idle"]:
                    break
                page.wait_for_timeout(250)
                k2 = page.evaluate(KIT2D, r["id"])
            for what in (k2 or {}).get("found", []):
                found.append((r["id"], step, "figure", what))
        nxt = page.locator("#btnNext")
        if not nxt.count() or nxt.is_disabled():
            break
        nxt.click()
    for sid, what in dead_figures(states):
        found.append((sid, 1, "dead", what))
    for sid, what in walked_twice(seqs):
        found.append((sid, 1, "twice", what))
    return found


def walked_deck(deck):
    """what the walk is made of: each slide's fingerprint and the whole deck's, taken BEFORE the first picture and kept
    beside the pictures - so the walk review tells a picture of an older slide from a picture of this one, and a deck that
    changed while it was walked is not passed off as walked (walk_review.py). A walk with none cannot be reviewed"""
    try:
        import walk_review
        return walk_review.walk_stamp(deck)
    except Exception:                                       # noqa: BLE001 - the fit result stands; prepare asks for a new walk
        return {}


def earlier_stops(walk_dir):
    """{slide id: its stops in the walk folder's walk.json} for the slides whose every picture is still there"""
    try:
        stops = json.loads((Path(walk_dir) / "walk.json").read_text(encoding="utf-8")).get("stops") or []
    except (OSError, ValueError):
        return {}
    out = {}
    for s in stops:
        out.setdefault(s.get("slide"), []).append(s)
    return {sid: v for sid, v in out.items() if sid and all(x.get("file") and not x.get("lost") and (Path(walk_dir) / x["file"]).is_file()
                                                         for x in v)}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("deck")
    ap.add_argument("--viewport", action="append", default=[])
    ap.add_argument("--min-shown", type=float, default=0.8)
    ap.add_argument("--json")
    ap.add_argument("--walk-dir", help="2.116.0: save each stop at 1280x800 here (sNN_kK.png) with walk.json - the walk review's input")
    ap.add_argument("--motion", action="store_true", help="leave the deck's motion on and wait for it (the page is measured with "
                                                          "reduced motion otherwise: the same final state of every step, sooner)")
    ap.add_argument("--states", help="write every stop's measured state here (to compare two runs)")
    ap.add_argument("--cache", metavar="FILE", help="the slides last walked clean: a slide unchanged in everything it loads since "
                                                    "(and walked with this checker, at this size) is passed over, not measured "
                                                    "again; a slide with a finding is always walked again (outside the course)")
    ap.add_argument("--full", action="store_true", help="with --cache: walk every slide again (and record the clean ones)")
    o = ap.parse_args(argv)
    deck = find_deck(o.deck)
    if not deck:
        print("fit_gate: no deck at %s (give the deck's index.html, or the module folder)" % o.deck)
        return 2
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("fit_gate: Playwright is not installed - python -m pip install playwright (it drives the Chrome or Edge "
              "already here, nothing else to download)")
        return 2
    exe = browser()
    if not exe:
        print("fit_gate: no Chrome or Edge found - nothing measured")
        return 2
    sizes = []
    for v in o.viewport or SIZES:
        try:
            w, h = (int(x) for x in v.lower().split("x"))
        except ValueError:
            print("fit_gate: --viewport wants WxH, like 1280x800 - not %r" % v)
            return 2
        sizes.append((w, h))
    res, states_all, notes = {}, {}, []
    store = check_cache.Cache(o.cache if not o.motion else None, use=not o.full)
    try:
        with browser_slots.slot(), sync_playwright() as pw:
            b = pw.chromium.launch(executable_path=exe, headless=True, args=["--allow-file-access-from-files"])
            for w, h in sizes:
                label = "%dx%d" % (w, h)
                page = b.new_page(viewport={"width": w, "height": h}, reduced_motion=None if o.motion else "reduce")
                page.add_init_script(PROBE)
                rec = [] if (o.walk_dir and (w, h) == (1280, 800)) else None
                made_of = walked_deck(deck) if rec is not None else {}
                states_all[label] = [] if o.states else None
                units, old = None, {}
                if store.path:
                    salt = check_cache.salt(__file__, str(HERE / "fit_probe.js"),
                                            extra="fit|%s|%s|%s" % (check_cache.browser_id(exe), label, o.min_shown))
                    fps = check_cache.fingerprints(str(deck), True, salt)
                    units = [("fit %s#%d" % (label, k), check_cache.sha(fp, label)) for k, (_, fp) in enumerate(fps)] if fps else None
                if rec is not None and units:
                    old = earlier_stops(o.walk_dir)
                ran = {}
                found = walk(page, deck, o.min_shown, o.walk_dir if rec is not None else None, rec, not o.motion, states_all[label],
                             (lambda ids: plan_skips(ids, units, store, old if rec is not None else None)) if units else None, ran)
                res[label] = found
                if units and len(ran.get("ids") or []) == len(units):
                    bad_ids = {x[0] for x in found}
                    for k, sid in enumerate(ran["ids"]):
                        if sid in ran["skipped"] or sid not in ran["walked"]:
                            continue
                        if sid in bad_ids:
                            store.bad(units[k][0])
                        else:
                            store.ok(*units[k])
                    if ran["skipped"]:
                        notes.append("%s  %d of %d slides unchanged since their last clean walk - passed over, not measured again"
                                     % (label, len(ran["skipped"]), len(units)))
                if rec is not None:
                    if ran.get("skipped"):                  # a passed-over slide keeps the stops (and pictures) of its last walk
                        rec[:] = [s for sid in ran["ids"] for s in (old.get(sid, []) if sid in ran["skipped"]
                                                                    else [x for x in rec if x["slide"] == sid])]
                    Path(o.walk_dir).mkdir(parents=True, exist_ok=True)
                    (Path(o.walk_dir) / "walk.json").write_text(
                        json.dumps(dict({"viewport": "1280x800", "stops": rec}, **made_of), indent=1, ensure_ascii=False),
                        encoding="utf-8")
                page.close()
            b.close()
    except Exception as err:                                # the browser did not start or the page did not answer
        print("fit_gate: could not measure %s - %s" % (deck, str(err).splitlines()[0] if str(err) else type(err).__name__))
        return 2
    store.save()
    for x in notes:
        print(x)
    if o.states:
        Path(o.states).write_text(json.dumps(states_all, indent=0, sort_keys=True, ensure_ascii=False, default=str), encoding="utf-8")
    if o.json:
        Path(o.json).write_text(json.dumps({k: [list(x) for x in v] for k, v in res.items()}, indent=1), encoding="utf-8")
    bad = 0
    for size, found in res.items():
        slides = {}
        for sid, step, kind, what in found:
            slides.setdefault(sid, {}).setdefault((kind, what), []).append(step)
        bad += len(slides)
        print("%-9s fit  %s" % (size, "PASS" if not slides else "FAIL %d slide(s)" % len(slides)))
        for sid, kinds in slides.items():
            for (kind, what), steps in list(kinds.items())[:4]:
                print("  %s step %s  %-7s %s" % (sid, ",".join(str(x) for x in sorted(set(steps))[:4]), kind, what))
            if len(kinds) > 4:
                print("  %s  ... and %d more" % (sid, len(kinds) - 4))
    print("fit_gate: %s" % ("every step fits" if not bad else "words or pictures the trainee cannot fully see - fix the "
                                                             "slides named above"))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
