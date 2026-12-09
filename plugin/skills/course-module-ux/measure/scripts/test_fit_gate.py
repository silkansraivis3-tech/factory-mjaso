# -*- coding: utf-8 -*-
"""test_fit_gate - fit_gate.py walks a deck with Next and fails on what the trainee cannot fully see.

    python test_fit_gate.py

Pinned, on fixtures/deck_fit.html:
  * a slide that fits as it opens and cuts its answer at its last step fails, at that step (f2, step 2) - the GAS BASIC
    reveal that every audit passed because none pressed Next;
  * a slide that fits at every step is not named (f1);
  * a wide picture cropped into a square box fails; the same picture as a backdrop (data-fit="cover") does not (f3);
  * at 1280x720 a 4:3 photograph in a 16:9 box fails (f4) but passes full-bleed (f5); a panorama full-bleed does not (f6);
  * no deck -> exit 2; the exit is 1 when something does not fit.
Skips, and says so, when Playwright or Chrome/Edge is not installed.
"""
from __future__ import annotations

import contextlib
import io
import json
import shutil
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import fit_gate  # noqa: E402
from test_audit_drawing import browser  # noqa: E402

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
DECK = HERE / "fixtures" / "deck_fit.html"
PASS, FAIL = [], []


def check(name, ok, detail=""):
    (PASS if ok else FAIL).append(name)
    print(("  ok    " if ok else "  FAIL  ") + name + (("  -> " + str(detail)[:900]) if detail and not ok else ""))


def cli(*args):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = fit_gate.main(list(args))
    return code, buf.getvalue()


@contextlib.contextmanager
def browser_slot_page(deck, init=None):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path=browser(), headless=True, args=["--allow-file-access-from-files"])
        page = b.new_page(viewport={"width": 1280, "height": 800})
        if init:
            page.add_init_script(init)
        page.goto(deck.as_uri())
        page.wait_for_timeout(500)
        try:
            yield page
        finally:
            b.close()


LUM = """c => { const f = v => { v /= 255; return v <= .03928 ? v / 12.92 : Math.pow((v + .055) / 1.055, 2.4); };
  const m = c.match(/[\\d.]+/g).map(Number); return .2126 * f(m[0]) + .7152 * f(m[1]) + .0722 * f(m[2]); }"""


def collide_verdict(deck, slide_index):
    """audit_collide.js on one slide of a deck whose ResizeObserver is gone (the headless run's frames never reach it): the
    audit opens the slide itself, without the deck's hooks"""
    with browser_slot_page(deck, "delete window.ResizeObserver") as page:
        for js in ("audit_drive.js", "audit_collide.js"):
            page.add_script_tag(path=str(HERE / js))
        return page.evaluate("async n => (await window.AuditCollide.all([n])).verdict", slide_index)


def layouts_state(deck):
    """the three slides of fixtures/deck_layouts_real.html walked with Next: where the s06 numbers sit, the s03 vote button
    that was not picked at its last step, and the s07 step words against the current step's ground"""
    out = {}
    with browser_slot_page(deck) as page:
        page.click("#startBtn")

        def go(sid, until):
            for _ in range(40):
                page.wait_for_timeout(350)
                got = page.evaluate("[(document.querySelector('.slide.active') || {}).id, document.querySelector('.slide.active') && document.querySelector('.slide.active').getAttribute('data-at'), document.querySelector('.slide.active') && document.querySelector('.slide.active').hasAttribute('data-last')]")
                if got[0] == sid and until(got):
                    break
                page.keyboard.press("ArrowRight")
            page.evaluate("() => { for (const a of document.getAnimations()) { try { a.finish(); } catch (e) {} } }")
            page.wait_for_timeout(300)
        go("s03", lambda g: g[2])
        out["vote_opacity"] = page.evaluate("getComputedStyle(document.querySelector('#s03 .vote button:not(.ok)')).opacity")
        out["vote_ok_filled"] = page.evaluate("getComputedStyle(document.querySelector('#s03 .vote button.ok')).backgroundColor !== getComputedStyle(document.querySelector('#s03 .vote button:not(.ok)')).backgroundColor")
        go("s06", lambda g: g[2])
        out["lit_unseen"] = page.evaluate("[...document.querySelectorAll('#s06 .pin.lit')].filter(i => getComputedStyle(i).color === getComputedStyle(i).backgroundColor).length")
        out["spots"] = page.evaluate("[...document.querySelectorAll('#s06 .pin')].map(s => [parseFloat(s.style.left) || 0, parseFloat(s.style.top) || 0])")
        go("s07", lambda g: g[2])
        out["step_opacity"] = page.evaluate("getComputedStyle(document.querySelector('#s07 .pts li.lit')).opacity")
        out["step_ratio"] = page.evaluate("""(lum => { const s = document.querySelector('#s07 .pts li.lit'), li = s;
          const L = c => { const f = %s; return f(c); }; const a = L(getComputedStyle(s).color), b = L((() => { for (let e = li; e; e = e.parentElement) { const c = getComputedStyle(e).backgroundColor; if (!/rgba\(.*, 0\)$|transparent/.test(c)) return c; } return 'rgb(255, 255, 255)'; })());
          return (Math.max(a, b) + .05) / (Math.min(a, b) + .05); })()""" % LUM)
    return out


def main():
    print("-- the least of itself a picture must show")
    check("a photo beside the words that fills its column round its focus point is held to FOCUS_SHOWN, a full-bleed one to "
          "FULL_BLEED, any other to --min-shown (SCMA M01: side photos were cropped by hand to pass 0.8)",
          fit_gate.floor({"focused": True}, 0.8) == fit_gate.FOCUS_SHOWN == 0.4 and fit_gate.floor({"full": True}, 0.8) == 0.74
          and fit_gate.floor({}, 0.8) == 0.8)
    probe = fit_gate.PROBE
    check("fit_probe.js marks a .keep photo and a pin box's photo focused, and a pin box's crop counts as what it shows",
          "focused: focused" in probe and 'im.closest(".pic.keep")' in probe and "part = part * boxSeen" in probe)
    print("-- no deck")
    code, out = cli(str(HERE / "fixtures" / "no_such_deck.html"))
    check("no deck: exit 2, never a pass", code == 2, out)
    try:
        import playwright  # noqa: F401
    except ImportError:
        print("SKIP the walk - Playwright is not installed (python -m pip install playwright)")
        return 0 if not FAIL else 1
    if not browser():
        print("SKIP the walk - no Chrome or Edge")
        return 0 if not FAIL else 1
    print("-- the walk, at 1280x800")
    before = DECK.read_bytes()
    code, out = cli(str(DECK), "--viewport", "1280x800")
    lines = out.splitlines()
    check("something does not fit: exit 1", code == 1, out)
    f2 = [x for x in lines if x.strip().startswith("f2 ")]
    check("the answer cut at the slide's last step is found, at that step (f2 step 2)",
          any("step 2 " in x and "cut" in x and "Pressure alone" in x for x in f2), out)
    check("... and not at its first step, where it fits", not any("step 1 " in x for x in f2), out)
    check("a slide that fits is not named (f1)", not any(x.strip().startswith("f1 ") for x in lines), out)
    f3 = [x for x in lines if x.strip().startswith("f3 ")]
    check("a wide picture cropped into a square box fails (f3)", any("picture" in x and "wide.png shows" in x for x in f3), out)
    check("... the same picture as a backdrop (data-fit=\"cover\") is allowed", len([x for x in f3 if "wide.png shows" in x]) == 1, out)
    check("the deck is not changed", DECK.read_bytes() == before)
    print("-- a full-bleed photograph, at 1280x720")
    code, out = cli(str(DECK), "--viewport", "1280x720")
    at = lambda sid: [x for x in out.splitlines() if x.strip().startswith(sid + " ")]
    check("a 4:3 photograph in a 16:9 box fails: it shows 75 % of itself (f4)", any("four3.png shows 75 %" in x for x in at("f4")), out)
    check("... full-bleed (its box is the whole slide, of the screen's shape: PPP M04 s09, M07 s03 and s09) it is allowed (f5)",
          not at("f5"), out)
    check("... but a panorama full-bleed is not, and the gate says what shape a full-bleed photograph is (f6)",
          any("wide.png shows" in x and "4:3 to 16:9" in x for x in at("f6")), out)
    print("-- a drawing that never changes, and lines walked twice (2.115.0)")
    check("dead_figures: a figure with steps that drew the same at every stop is named",
          [x[0] for x in fit_gate.dead_figures({"a": {"steps": 3, "sigs": {"x"}, "stops": 5}})] == ["a"])
    check("... one that changed is not, nor a figure with no steps (a still picture)",
          not fit_gate.dead_figures({"a": {"steps": 3, "sigs": {"x", "y"}, "stops": 5}, "b": {"steps": 0, "sigs": {"x"}, "stops": 5}}))
    check("walked_twice: a line lit again after the walk moved on is named",
          [x[0] for x in fit_gate.walked_twice({"a": ["data-k0", "data-k1", "data-k0"]})] == ["a"])
    check("... lit stops in order, or one stop repeated, are not",
          not fit_gate.walked_twice({"a": ["data-k0", "data-k0", "data-k1", ""], "b": ["data-k0,data-k1", "data-k2"]}))
    check("... nor a figure's last line kept lit beside the question (SCMA M01 s19: data-k3, then data-k3 with data-k4); "
          "lit, left and lit again still is",
          not fit_gate.walked_twice({"s19": ["data-k0", "data-k1", "data-k2", "data-k3", "data-k3,data-k4", "data-k5"]})
          and fit_gate.walked_twice({"x": ["data-k0", "data-k1", "data-k1,data-k2", "data-k0,data-k3"]}))
    KDECK = HERE / "fixtures" / "deck_kit_steps.html"
    code, out = cli(str(KDECK), "--viewport", "1280x800")
    check("a worked example's figure that never changes is named (k2), the one that moves is not (k1)",
          any(x.strip().startswith("k2 ") and "does not change on any Next" in x for x in out.splitlines())
          and not any(x.strip().startswith("k1 ") for x in out.splitlines()), out)
    wdir = Path(tempfile.mkdtemp(prefix="walkdir_"))
    try:
        (wdir / "k1_k9.png").write_bytes(b"old")          # a stop the slide no longer has
        (wdir / "q01_keep.png").write_bytes(b"task")     # not a slide's stop picture: left alone
        cli(str(KDECK), "--viewport", "1280x800", "--walk-dir", str(wdir))
        check("the walk clears a slide's old stop pictures before it shoots (IGF M01 s06_k5 was judged from an old build)",
              not (wdir / "k1_k9.png").exists() and (wdir / "q01_keep.png").exists() and (wdir / "k1_k1.png").exists(),
              sorted(p.name for p in wdir.iterdir()))
    finally:
        shutil.rmtree(wdir, ignore_errors=True)
    print("-- three slides of IGF Basic M01 on the shipped CSS and gb_deck.js (fixtures/deck_layouts_real.html)")
    LDECK = HERE / "fixtures" / "deck_layouts_real.html"
    code, out = cli(str(LDECK))
    check("a true-false slide with an ask and a reveal fits at its last step at 1280x800, 1024x768 and 1280x720 (s03)",
          not any(x.strip().startswith("s03 ") for x in out.splitlines()), out)
    state = layouts_state(LDECK)
    xy = state["spots"]
    check("the four numbers of a name-parts photograph sit on four different points, none at 0,0 (s06)",
          len(xy) == 4 and len(set(map(tuple, xy))) == 4 and all(x > 0 and y > 0 for x, y in xy), xy)
    check("a number already named is still readable: not navy on navy (s06: 1 : 1)", state["lit_unseen"] == 0, state)
    check("audit_collide.js opens the name-parts slide without the deck's hooks and the numbers still sit apart (s06: 10 collisions)",
          collide_verdict(LDECK, 1) == "VERDICT: PASS", collide_verdict(LDECK, 1))
    check("the vote's button that was not picked keeps its text at full strength at the reveal; the right one is filled, not faded (s03)",
          state["vote_opacity"] == "1" and state["vote_ok_filled"], state)
    check("a step already read keeps its words at full strength, not faded to .85 (steel over the pale ground was 4.33:1), and 4.5:1 on its card (s07)",
          state["step_opacity"] == "1" and state["step_ratio"] >= 4.5, state)
    print("-- two number-unit spans on two lines of a tight title (SCMA M02 s14)")
    nb_dir = Path(tempfile.mkdtemp(prefix="nb_"))
    try:
        t = 'Gap <span class="nb">0.55 mm</span> <span class="nb"%s>0.4 mm</span> limit'
        (nb_dir / "deck.html").write_text(
            "<!doctype html><meta charset=utf-8><style>.slide{display:none;width:1200px;height:700px}.slide.active{display:block}"
            "h2{font:800 54px Arial;line-height:1;width:260px}.nb{white-space:nowrap}</style><body>"
            '<section class="slide active" id="a"><h2>%s</h2></section><section class="slide" id="b"><h2>%s</h2></section>'
            % (t % "", t % ' style="position:relative;top:-50px"'), encoding="utf-8")
        nb = nb_dir / "deck.html"
        check("two number-unit spans on stacked lines of one title are not a collision; one moved onto the other still is",
              [collide_verdict(nb, 0), collide_verdict(nb, 1)[:12]] == ["VERDICT: PASS", "VERDICT: FAI"],
              [collide_verdict(nb, 0), collide_verdict(nb, 1)])
    finally:
        shutil.rmtree(nb_dir, ignore_errors=True)
    print("-- the walk review's input (2.116.0): every stop saved at 1280x800 only")
    import json
    wd = tempfile.mkdtemp(prefix="walk_")
    code, out = cli(str(KDECK), "--viewport", "1280x800", "--viewport", "1024x768", "--walk-dir", wd)
    wj = json.loads(Path(wd, "walk.json").read_text(encoding="utf-8")) if Path(wd, "walk.json").is_file() else {}
    stops = wj.get("stops", [])
    k1s = [s for s in stops if s["slide"] == "k1"]
    check("--walk-dir: walk.json has a record for every stop, at 1280x800 only", wj.get("viewport") == "1280x800" and len(k1s) >= 4
          and [s["k"] for s in k1s] == list(range(1, len(k1s) + 1)), wj)
    check("... a screenshot of each stop at full size (1280 px wide, the size a reviewer judges a hard gate on)",
          all(Path(wd, s["file"]).is_file() for s in stops) and k1s
          and (lambda im: 1200 <= im.width <= 1280)(__import__("PIL.Image", fromlist=["Image"]).open(Path(wd, k1s[0]["file"]))), k1s[:1])
    check("... with the lit line's text and the figure's signature at each stop",
          all("lit" in s and "fig" in s for s in k1s) and len({s["fig"] for s in k1s}) > 1, k1s[:2])
    import walk_review
    stamp = walk_review.walk_stamp(str(KDECK))
    check("... and which deck the pictures are of: each slide's fingerprint (the audits' own) and the deck's",
          wj.get("fingerprints") == stamp["fingerprints"] and set(wj["fingerprints"]) == {s["slide"] for s in stops}
          and wj.get("deck") == stamp["deck"] and len(wj["deck"]) == 64, {k: v for k, v in wj.items() if k != "stops"})
    real_stamp, real_walk, order = fit_gate.walked_deck, fit_gate.walk, []
    try:
        fit_gate.walked_deck = lambda deck: order.append("stamp") or {"fingerprints": {"k1": "as the walk began"}, "deck": "then"}
        fit_gate.walk = lambda *a: order.append("walk") or real_walk(*a)
        cli(str(KDECK), "--viewport", "1280x800", "--walk-dir", wd)
    finally:
        fit_gate.walked_deck, fit_gate.walk = real_stamp, real_walk
    wj = json.loads(Path(wd, "walk.json").read_text(encoding="utf-8"))
    check("... taken before the walk starts: a deck built again while it is walked is not signed for under its new fingerprint",
          order == ["stamp", "walk"] and wj.get("fingerprints") == {"k1": "as the walk began"} and wj.get("deck") == "then", (order, wj.get("deck")))
    real_shot, shot_n = fit_gate.save_shot, []

    def no_second(page, sid, path):
        shot_n.append(sid)
        if len(shot_n) == 2:
            raise RuntimeError("the browser gave no picture")
        return real_shot(page, sid, path)
    try:
        fit_gate.save_shot = no_second
        cli(str(KDECK), "--viewport", "1280x800", "--walk-dir", wd)
    finally:
        fit_gate.save_shot = real_shot
    wj = json.loads(Path(wd, "walk.json").read_text(encoding="utf-8"))
    lost = [s for s in wj["stops"] if not s.get("file")]
    check("... a stop whose picture could not be taken is recorded with no picture (2.125.0): the walk review refuses "
          "its slide, the fit walk goes on", len(lost) == 1 and "no picture" in lost[0].get("lost", "")
          and len(wj["stops"]) == len(stops) and lost[0]["k"] == 2, (lost, len(wj["stops"]), len(stops)))
    with browser_slot_page(KDECK) as page:
        seen = []
        page.click("#startBtn")
        for _ in range(7):
            page.wait_for_timeout(120)
            seen.append((page.evaluate("() => document.querySelector('.slide.active').id"),
                         page.evaluate("() => document.querySelector('.slide.active svg').getAttribute('data-n')")))
            page.click("#btnNext")
        k1 = [n for sid, n in seen if sid == "k1"]
        check("the figure plays the step of each lit line (1, 2, 3), the question keeps it, the answer plays the reveal (4), "
              "and Next then leaves the slide - no second pass", k1 == ["1", "2", "3", "3", "4"] and seen[5][0] == "k2", seen)
    print("-- the figure's box in each stop's record (the walk review's blank-figure check reads its pixels)")
    with browser_slot_page(KDECK) as page:
        page.set_content('<section id="z" style="position:relative;width:600px;height:400px"><div data-kit style="position:absolute;'
                         'left:300px;top:100px;width:240px;height:200px"></div><div data-kit style="position:absolute;left:10px;top:10px;'
                         'width:50px;height:50px"></div></section><section id="y" style="width:600px;height:400px">no figure</section>')
        info = page.evaluate(fit_gate.WALKINFO, "z")
        check("a slide's record gives its biggest figure as shares of the slide (x, y, w, h)", info["figbox"] == [0.5, 0.25, 0.4, 0.5], info)
        check("... and none for a slide with no figure", page.evaluate(fit_gate.WALKINFO, "y")["figbox"] is None)
    print("-- motion off: the same final state of every step, the same findings")
    tmp = Path(tempfile.mkdtemp(prefix="fit_motion_"))
    try:
        got = {}
        for mode, extra in (("still", []), ("motion", ["--motion"])):
            code, out = cli(str(DECK), "--viewport", "1280x800", "--states", str(tmp / (mode + ".json")), *extra)
            got[mode] = (code, out, json.loads((tmp / (mode + ".json")).read_text(encoding="utf-8"))["1280x800"])
        drop = lambda stop: dict(stop, kit=dict(stop["kit"], sig=0) if stop["kit"] else None,
                                 walk=dict(stop["walk"], fig=0) if stop["walk"] else None)
        check("measured with motion off, every stop has the state it has with the deck's motion on (%d stops)" % len(got["still"][2]),
              len(got["still"][2]) > 5 and [drop(x) for x in got["still"][2]] == [drop(x) for x in got["motion"][2]],
              [(a["slide"], a["step"]) for a, b in zip(got["still"][2], got["motion"][2]) if drop(a) != drop(b)])
        check("... and the same words and the same exit", got["still"][0] == got["motion"][0] and got["still"][1] == got["motion"][1],
              (got["still"][1], got["motion"][1]))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    with browser_slot_page(KDECK) as page:
        quiet = page.evaluate(fit_gate.QUIET, "k1")
        check("QUIET answers once nothing finite is running and no figure is drawing", quiet is True, quiet)
    cache_part()
    print("\n%d passed, %d failed" % (len(PASS), len(FAIL)))
    return 1 if FAIL else 0


class _Store:
    def __init__(self, clean):
        self.clean_keys = clean

    def clean(self, key, fp):
        return key in self.clean_keys


def cache_part():
    """a slide walked clean and unchanged is passed over; one with a finding, one whose shared files changed, never"""
    print("-- the cache: only what changed is walked again")
    units = [("k%d" % i, "fp%d" % i) for i in range(3)]
    store = _Store({"k0", "k1"})
    check("plan_skips leaves out the slides the cache calls clean", fit_gate.plan_skips(["a", "b", "c"], units, store) == {"a", "b"})
    check("... not when the deck's slides cannot be followed one for one (a count that differs, an empty or repeated id)",
          fit_gate.plan_skips(["a", "b"], units, store) == set() and fit_gate.plan_skips(["a", "", "c"], units, store) == set()
          and fit_gate.plan_skips(["a", "a", "c"], units, store) == set() and fit_gate.plan_skips(["a"], None, store) == set())
    check("... with a walk folder, only the slides whose pictures are still there",
          fit_gate.plan_skips(["a", "b", "c"], units, store, {"b": []}) == {"b"})
    tmp = Path(tempfile.mkdtemp(prefix="fit_cache_"))
    try:
        mod = tmp / "mod"
        (mod / "presentation").mkdir(parents=True)
        (mod / "assets").mkdir()
        (mod / "assets" / "shared.css").write_text("/* shared */", encoding="utf-8")
        root = HERE.parents[2]
        text = DECK.read_text(encoding="utf-8")
        text = text.replace("../../../../course-module-ui/templates/", (root / "course-module-ui" / "templates").as_uri() + "/")
        text = text.replace("../../../assets/gb_deck.js", (root / "course-module-ux" / "assets" / "gb_deck.js").as_uri())
        text = text.replace("</head>", '<link rel="stylesheet" href="../assets/shared.css"></head>', 1)
        page = mod / "presentation" / "index.html"
        page.write_text(text, encoding="utf-8")
        for png in ("four3.png", "wide.png"):
            shutil.copy(DECK.parent / png, mod / "presentation" / png)
        cache = tmp / "fit.json"
        args = [str(page), "--viewport", "1280x720", "--cache", str(cache)]
        code1, out1 = cli(*args)
        keys = json.loads(cache.read_text(encoding="utf-8"))
        failing = {x.split()[0] for x in out1.splitlines() if x.startswith("  f")}
        check("the first walk records the clean slides only: not one that has a finding (%s fail)" % ",".join(sorted(failing)),
              len(failing) >= 1 and len(keys) == 6 - len(failing) and not any(("#%d" % (int(s[1:]) - 1)) in k for s in failing for k in keys),
              (out1, sorted(keys)))
        code2, out2 = cli(*args)
        check("the second walk passes the clean slides over (said) and says the same about the failing ones, same exit",
              "unchanged since their last clean walk" in out2 and code2 == code1
              and [x for x in out1.splitlines() if x.startswith("  f")] == [x for x in out2.splitlines() if x.startswith("  f")],
              (out1, out2))
        code3, out3 = cli(*args, "--full")
        check("--full walks every slide again", "unchanged since" not in out3 and code3 == code1, out3)
        (mod / "assets" / "shared.css").write_text("/* shared, changed */", encoding="utf-8")
        code4, out4 = cli(*args)
        check("a shared file of the module changed: every slide is walked again", "unchanged since" not in out4, out4)
        page.write_text(page.read_text(encoding="utf-8").replace("One short line.", "One other short line."), encoding="utf-8")
        code5, out5 = cli(*args)
        check("one slide's own words changed: that slide alone is walked again (the others passed over)",
              "%d of 6 slides unchanged" % (5 - len(failing)) in out5, out5)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
