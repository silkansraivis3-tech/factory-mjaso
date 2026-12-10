# -*- coding: utf-8 -*-
"""test_photo_search - the fast web-photo tool, with no network.

    python test_photo_search.py

The Commons answer is a recorded one (fixtures/commons_search_main_switchboard.json: a jpeg landscape and a jpeg
portrait at 1600 px+, a tiff, a png and three photos too small). Pinned:

  * only jpeg/png at min-px on the long side, in the shape asked, in search order; the artist without HTML;
  * the same Commons file is one key however its URL is written, and a photo used in another module is refused;
  * take writes the course's WEB_CREDITED record (one the deck's credit check accepts), the credit line and one
    library entry per photo, the second use added to it;
  * a 429 is waited out, a 404 is not retried; the User-Agent names no person;
  * library ranks aboard before neutral before ashore, cleared before credited, and drops a photo the subject check
    failed; take files a photo in the subject's library with its context, tags, rights status and hash; harvest adds a
    finished course's real photos once each (same page, bytes or near-identical picture) and leaves AI pictures out;
  * needs groups the same subject across modules once and leaves figures and borrowed pictures out.
"""
from __future__ import annotations

import io
import json
import os
import shutil
import sys
import tempfile
import urllib.error

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import photo_search as P  # noqa: E402

FIXTURE = os.path.join(HERE, "fixtures", "commons_search_main_switchboard.json")
PASS: list[str] = []
FAIL: list[str] = []


def check(name, ok, detail=""):
    (PASS if ok else FAIL).append(name)
    print(("  ok    " if ok else "  FAIL  ") + name + ("" if ok else "  " + str(detail)))


def jpeg(w, h):
    from PIL import Image
    b = io.BytesIO()
    Image.new("RGB", (w, h), (90, 120, 150)).save(b, "JPEG")
    return b.getvalue()


def write(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f)


def test_parse():
    api = json.load(open(FIXTURE, encoding="utf-8"))
    every = P.parse(api, 1600, "any")
    titles = [c["title"] for c in every]
    check("parse: only jpeg/png at 1600 px+ (tiff, png 491 px and small jpegs out)", len(every) == 2, titles)
    check("parse: search order kept", titles and titles[0].startswith("File:Main switchboard in large"), titles)
    c = every[0] if every else {}
    check("parse: artist without HTML", c.get("artist") == "Kgbo", c.get("artist"))
    check("parse: licence, size, page and original URL",
          c.get("licence") == "CC BY-SA 4.0" and c.get("size") == "4032x3024"
          and c.get("page_url", "").startswith("https://commons.wikimedia.org/wiki/File:")
          and c.get("original_url", "").startswith("https://upload.wikimedia.org/"), c)
    check("parse: a CC BY-SA photo needs its credit", c.get("attribution_required") is True)
    check("parse: thumbnail URL kept", "/thumb/" in c.get("thumb_url", ""), c.get("thumb_url"))
    por = [x["title"] for x in P.parse(api, 1600, "portrait")]
    lan = [x["title"] for x in P.parse(api, 1600, "landscape")]
    check("parse: portrait keeps the tall one only", len(por) == 1 and "Residential" in por[0], por)
    check("parse: landscape keeps the wide one only", len(lan) == 1 and "Brisbane" in lan[0], lan)
    small = P.parse(api, 400, "any")
    check("parse: min-px 400 lets the small jpegs and the png in, never the tiff",
          len(small) == 6 and not any(x["mime"] == "image/tiff" for x in small), len(small))
    check("parse: no pages = no candidates", P.parse({"batchcomplete": True}) == [])
    check("parse: public domain needs no credit", P._free_of_credit("Public domain") and not P._free_of_credit("CC BY 4.0"))


def test_helpers():
    check("strip_html", P.strip_html('<a href="x">Tambo</a> &amp; <b>co</b>') == "Tambo & co")
    check("shape_of", (P.shape_of(4000, 3000), P.shape_of(3000, 4000), P.shape_of(1000, 1050)) ==
          ("landscape", "portrait", "square"))
    keys = {P.url_key("https://commons.wikimedia.org/wiki/File:DIP_current_transformer.jpg"),
            P.url_key("https://upload.wikimedia.org/wikipedia/commons/3/3b/DIP_current_transformer.jpg?utm_source=x"),
            P.url_key("https://upload.wikimedia.org/wikipedia/commons/thumb/3/3b/DIP_current_transformer.jpg/960px-DIP_current_transformer.jpg"),
            P.url_key("https://commons.wikimedia.org/wiki/File:DIP%20current%20transformer.jpg")}
    check("url_key: page, original, thumb and encoded URL are one file", len(keys) == 1, keys)
    orig = "https://upload.wikimedia.org/wikipedia/commons/a/ab/Big_photo.jpg"
    check("thumb_for: a huge landscape -> a 3840 px standard thumbnail",
          P.thumb_for(orig, 9000, 6000) == "https://upload.wikimedia.org/wikipedia/commons/thumb/a/ab/Big_photo.jpg/3840px-Big_photo.jpg",
          P.thumb_for(orig, 9000, 6000))
    check("thumb_for: a huge portrait -> 1920 px wide", "/1920px-" in (P.thumb_for(orig, 6000, 9000) or ""))
    check("thumb_for: not larger than the original -> the original", P.thumb_for(orig, 2000, 1500) is None)
    w = P.widened("ship main switchboard busbars")
    check("widened: the words first, then one left out, then pairs from the end without filler",
          w[0] == "ship main switchboard busbars" and "main switchboard busbars" in w
          and w.index("switchboard busbars") < w.index("main switchboard") and "ship main" not in w, w)
    check("widened: two words stay two", P.widened("cable gland") == ["cable gland"])
    u = P.api_url("main switchboard", 48)
    check("api_url: files namespace, bitmaps, size and licence asked",
          "gsrnamespace=6" in u and "filetype%3Abitmap" in u and "extmetadata" in u and "iiurlwidth=500" in u, u)
    check("User-Agent names no person", "@" not in P.USER_AGENT and "Novikontas" in P.USER_AGENT)
    check("a web call gives up well within 60 s", P.REQUEST_TIMEOUT <= 30)


class _Resp:
    def __init__(self, data):
        self.data = data

    def read(self):
        return self.data

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def test_fetch_retry():
    calls = []
    real_open, real_sleep, real_pace = P.urllib.request.urlopen, P.time.sleep, P._pace

    def fake(req, timeout=None):
        calls.append(req.get_header("User-agent"))
        if len(calls) == 1:
            raise urllib.error.HTTPError(req.full_url, 429, "Too Many Requests", {"Retry-After": "1"}, None)
        return _Resp(b"ok")

    held = []
    real_hold = P._hold_off
    P.urllib.request.urlopen, P.time.sleep, P._pace = fake, (lambda s: None), (lambda *a, **k: True)
    P._hold_off = held.append
    try:
        got = P.fetch("https://example.invalid/x")
        check("fetch: a 429 is waited out and asked again", got == b"ok" and len(calls) == 2, calls)
        check("fetch: a 429's Retry-After holds back every process (the shared hold-off)", held == [1.0], held)
        check("fetch: sends the factory's User-Agent", calls[0] == P.USER_AGENT, calls)
        calls.clear()

        def notfound(req, timeout=None):
            calls.append(1)
            raise urllib.error.HTTPError(req.full_url, 404, "Not Found", {}, None)
        P.urllib.request.urlopen = notfound
        try:
            P.fetch("https://example.invalid/y")
            check("fetch: a 404 is not retried", False, "no error")
        except urllib.error.HTTPError:
            check("fetch: a 404 is not retried", len(calls) == 1, calls)
    finally:
        P.urllib.request.urlopen, P.time.sleep, P._pace = real_open, real_sleep, real_pace
        P._hold_off = real_hold


class _Clock:
    """a fake clock shared by simulated processes: sleeping records the wait (each process sleeps on its own) and never
    moves the clock; the test moves it"""
    def __init__(self, t):
        self.t, self.slept = t, []

    def time(self):
        return self.t

    def sleep(self, s):
        self.slept.append(round(s, 3))


def test_pace(tmp):
    """three agents searched at once and Commons answered 429: every process books its turn in one shared file, and a
    Retry-After told to one holds back all of them"""
    import subprocess
    import time as real_time
    real_file, real_time_mod = P.PACE_FILE, P.time
    P.PACE_FILE = os.path.join(tmp, "pace.json")
    clock = _Clock(1000.0)
    P.time = clock
    try:
        a1 = P._pace()                     # process A asks
        a2 = P._pace()                     # process B at the same moment: the next second is its
        clock.t = 1000.2
        a3 = P._pace()                     # A again, 0.2 s later: after B's turn
        check("pace: two processes at once get turns a second apart, the third ask after both",
              a1 and a2 and a3 and clock.slept == [1.0, 1.8], clock.slept)
        clock.slept.clear()
        clock.t = 1000.5
        P._hold_off(30.0)                  # A was told Retry-After: 30
        clock.t = 1000.6
        check("pace: a turn that would come after the deadline is not booked",
              P._pace(deadline=1010.0) is False and clock.slept == [], clock.slept)
        P._pace()                          # B, which was never told
        check("pace: a Retry-After one process was given holds back the other too", clock.slept == [29.9], clock.slept)
    finally:
        P.PACE_FILE, P.time = real_file, real_time_mod
    check("Retry-After in seconds or as an HTTP date; anything else is no answer",
          P.retry_after("120") == 120.0 and P.retry_after(None) is None and P.retry_after("soon") is None
          and P.retry_after("Wed, 21 Oct 2015 07:28:00 GMT") == 0.0, "")
    # two real processes, three requests each, side by side: together never more than one a second
    pace = os.path.join(tmp, "pace2.json")
    code = ("import sys,time; sys.path.insert(0, %r); import photo_search as P\n"
            "for _ in range(3):\n    P._pace(); print(repr(time.time()))\n" % HERE)
    env = dict(os.environ, CF_PHOTO_PACE_FILE=pace)
    procs = [subprocess.Popen([sys.executable, "-c", code], stdout=subprocess.PIPE, text=True, env=env) for _ in range(2)]
    t0 = real_time.time()
    stamps = sorted(float(x) for p in procs for x in p.communicate(timeout=60)[0].split())
    gaps = [round(b - a, 2) for a, b in zip(stamps, stamps[1:])]
    check("pace: two real processes together ask at most once a second (6 asks, every gap >= 0.95 s)",
          len(stamps) == 6 and min(gaps) >= 0.95 and real_time.time() - t0 < 30, gaps)


def test_search(tmp):
    api = open(FIXTURE, "rb").read()
    real = P.fetch
    P.fetch = lambda url, deadline=None: api if "api.php" in url else jpeg(500, 375)
    try:
        out = os.path.join(tmp, "search")
        r = P.search("main switchboard", n=12, out=out)
    finally:
        P.fetch = real
    cands = r["candidates"]
    check("search: numbered from 1, deduplicated over the widened queries",
          [c["n"] for c in cands] == [1, 2] and len({c["title"] for c in cands}) == 2, [c.get("n") for c in cands])
    check("search: candidates.json and ONE contact sheet",
          os.path.isfile(os.path.join(out, "candidates.json")) and os.path.isfile(os.path.join(out, "contact_sheet.png")))
    saved = json.load(open(os.path.join(out, "candidates.json"), encoding="utf-8"))
    need = {"n", "title", "size", "licence", "artist", "page_url", "original_url"}
    check("search: each candidate has n, title, size, licence, artist, page and original URL",
          all(need <= set(c) for c in saved["candidates"]), saved["candidates"][:1])
    return os.path.join(out, "candidates.json")


def test_take(tmp, cands_path):
    course = os.path.join(tmp, "Course X", "course")
    lib = os.path.join(tmp, "lib", "assets")
    cands = json.load(open(cands_path, encoding="utf-8"))["candidates"]
    used = cands[1]
    write(os.path.join(course, "modules", "module01", "assets", "img", "_photo_meta.json"),
          {"m01_s03_old.jpg": {"source": used["page_url"].replace("_", " "), "rights_state": "WEB_CREDITED"}})
    try:
        P.take(cands_path, 2, course, 2, "s05", raw=jpeg(100, 100), library=lib)
        check("take: a photo used in another module is refused", False, "taken")
    except SystemExit as e:
        check("take: a photo used in another module is refused", "module01/m01_s03_old.jpg" in str(e), e)
    r = P.take(cands_path, 1, course, 2, "s05", name="switchboard", shows="a main switchboard front",
               raw=jpeg(3000, 2000), library=lib)
    dest = os.path.join(course, "modules", "module02", "assets", "img", "m02_s05_switchboard.jpg")
    check("take: saved as mNN_<slide>_<word>.jpg", os.path.isfile(dest) and r["file"] == dest, r["file"])
    from PIL import Image
    check("take: long side kept at 2400", Image.open(dest).size == (2400, 1600), Image.open(dest).size)
    meta = json.load(open(os.path.join(os.path.dirname(dest), "_photo_meta.json"), encoding="utf-8"))
    m = meta.get("m02_s05_switchboard.jpg", {})
    check("take: the course's WEB_CREDITED record",
          m.get("rights_state") == "WEB_CREDITED" and m.get("owner") == "Kgbo" and m.get("licence") == "CC BY-SA 4.0"
          and m.get("source") == cands[0]["page_url"] and m.get("shows") == "a main switchboard front"
          and m.get("url_or_origin") == cands[0]["original_url"] and m.get("real_photo") is True, m)
    check("take: resized and the original size recorded",
          m.get("modification") == "resized" and m.get("orig_size") == "4032x3024" and m.get("px") == "2400x1600", m)
    check("take: used_in names the module and slide", m.get("used_in") == "M02 presentation, slide s05", m.get("used_in"))
    comp = os.path.join(HERE, "..", "..", "course-factory", "compile", "scripts")
    sys.path.insert(0, os.path.abspath(comp))
    try:
        import compile_module as CM
        check("take: the deck's credit check accepts the record", CM.rights_usable(m) and "Kgbo" in CM.credit_line(m),
              CM.credit_line(m))
    except ImportError as e:
        check("take: the deck's credit check accepts the record", False, e)
    cr = open(os.path.join(course, "found_sources", "photos", "web", "WEB_PHOTO_CREDITS.md"), encoding="utf-8").read()
    check("take: credits file made with its table head and one row",
          cr.startswith("# Web photo credits") and cr.count("| m02_s05_switchboard.jpg |") == 1
          and "| 2400x1600 |" in cr, cr[-300:])
    idx = json.load(open(os.path.join(lib, "ASSETS.json"), encoding="utf-8"))
    a = idx["assets"][0] if idx.get("assets") else {}
    check("take: one library entry in the Gas Library's shape",
          len(idx["assets"]) == 1 and a.get("file") == "assets/photos/%s.jpg" % a.get("id")
          and os.path.isfile(os.path.join(lib, "photos", a.get("id", "") + ".jpg")) and a.get("kind") == "photo"
          and a.get("ai_generated") is False and len(a.get("sha256", "")) == 64 and a.get("page_url") == m["source"]
          and a.get("courses") == ["Course X"] and a.get("_full_meta", {}).get("rights_state") == "WEB_CREDITED", a)
    P.take(cands_path, 1, course, 2, "s09", name="board", raw=jpeg(1800, 1200), library=lib)
    idx = json.load(open(os.path.join(lib, "ASSETS.json"), encoding="utf-8"))
    check("take: the same photo again adds a use, not a second entry",
          len(idx["assets"]) == 1 and len(idx["assets"][0]["used_in"]) == 2, len(idx["assets"]))
    m2 = json.load(open(os.path.join(os.path.dirname(dest), "_photo_meta.json"), encoding="utf-8"))["m02_s09_board.jpg"]
    check("take: the stored size is the file's own", m2["px"] == "1800x1200" and m2["width"] == 1800, m2)
    check("default_library: the course's photo_library when the Drive is missing",
          P.default_library(course) in (P.SHARED_LIBRARY, os.path.join(os.path.dirname(course), "photo_library")))


def test_library(tmp):
    root = os.path.join(tmp, "Lib A")
    write(os.path.join(root, "assets", "ASSETS.json"), {"assets": [
        {"id": "msb_front", "file": "assets/photos/msb_front.jpg", "kind": "photo", "ai_generated": False,
         "description": "A ship's main switchboard front with breakers", "shows": ["main switchboard"], "px": "2400x1600"},
        {"id": "msb_ai", "file": "assets/photos/msb_ai.jpg", "kind": "photo", "ai_generated": True,
         "description": "main switchboard, generated", "shows": ["main switchboard"]},
        {"id": "pump", "file": "assets/photos/pump.jpg", "kind": "photo", "description": "sea water pump",
         "shows": "cooling pumps"}]})
    idx = [os.path.join(root, "assets", "ASSETS.json")]
    hits = P.library_find("main switchboards", idx)
    check("library: words found, plural or not; the AI picture left out",
          [h["id"] for h in hits] == ["msb_front"], hits)
    check("library: the path is the file on disk",
          hits and hits[0]["path"] == os.path.normpath(os.path.join(root, "assets", "photos", "msb_front.jpg")))
    check("library: one shared word of two is no match", P.library_find("switchboard pump", idx) == [])
    check("library: a shows string is read too", [h["id"] for h in P.library_find("cooling pump", idx)] == ["pump"])


def picture(w, h, seed):
    """a JPEG with real structure (a flat one has no difference hash)"""
    import random
    from PIL import Image
    rnd = random.Random(seed)
    base = Image.new("L", (8, 8))
    base.putdata([rnd.randrange(256) for _ in range(64)])
    b = io.BytesIO()
    base.resize((w, h), Image.BICUBIC).convert("RGB").save(b, "JPEG")
    return b.getvalue()


def test_library_ranking(tmp):
    root = os.path.join(tmp, "Lib R")
    mk = lambda i, ctx, rs, **kw: dict({"id": i, "file": "assets/photos/%s.jpg" % i, "kind": "photo",
                                        "ai_generated": False, "description": "steering gear hydraulic ram",
                                        "shows": ["steering gear"], "ship_context": ctx, "rights_status": rs}, **kw)
    write(os.path.join(root, "assets", "ASSETS.json"), {"assets": [
        mk("a_shore_cleared", "ashore", "cleared"), mk("b_ship_credited", "aboard", "credited"),
        mk("c_ship_cleared", "aboard", "cleared"), mk("d_neutral", "neutral", "cleared"),
        mk("e_wrong", "aboard", "cleared", subject_verdict={"verdict": "fail", "note": "a car"}),
        {"id": "f_old", "file": "assets/photos/f_old.jpg", "kind": "photo", "ai_generated": False,
         "shows": ["steering gear on the vessel's deck"], "licence": "CC BY-SA 4.0", "rights_state": "WEB_CREDITED"}]})
    hits = P.library_find("steering gear", [os.path.join(root, "assets", "ASSETS.json")])
    ids = [h["id"] for h in hits]
    check("ranking: aboard, then neutral, then ashore; cleared before credited",
          ids == ["c_ship_cleared", "f_old", "b_ship_credited", "d_neutral", "a_shore_cleared"], ids)
    check("ranking: a photo the subject check failed is left out", "e_wrong" not in ids)
    check("ranking: an old record gets its context and rights read from its words",
          hits[1]["ship_context"] == "aboard" and hits[1]["rights_status"] == "cleared", hits[1])
    check("context: a shore word beats a ship word",
          P.ship_context_of("ship's pump, shore product photo") == "ashore" and P.ship_context_of("a valve") == "neutral")
    check("rights: free licence cleared, a maker photo credited only",
          P.rights_status_of({"licence": "CC BY 4.0"}) == "cleared" and P.rights_status_of({"licence": ""}) == "credited"
          and P.rights_status_of({"licence": "Maker's own", "rights_state": "WEB_CREDITED"}) == "credited")


def test_subject_and_fields(tmp):
    parent = os.path.join(tmp, "Course Libraries")
    write(os.path.join(parent, "LIBRARIES.json"), {"libraries": [
        {"id": "marine-electrical", "name": "Marine Electrical Library", "path": "Marine Electrical Library"}]})
    old = P.LIBRARIES
    P.LIBRARIES = parent
    try:
        want = os.path.join(parent, "Marine Electrical Library", "assets")
        check("subject: found by id or by name", P.subject_assets("marine-electrical") == want
              and P.subject_assets("Marine Electrical Library") == want and P.subject_assets("gas") is None)
        try:
            P.library_for("c", "gas")
            check("subject: an unknown subject is refused", False)
        except SystemExit as e:
            check("subject: an unknown subject is refused", "subject_library.py create" in str(e), e)
        course = os.path.join(tmp, "Course S", "course")
        img = os.path.join(course, "modules", "module01", "assets", "img")
        os.makedirs(img)
        open(os.path.join(img, "m01_s01_a.jpg"), "wb").write(picture(1600, 1000, 1))
        cands = os.path.join(tmp, "cands_s.json")
        write(cands, {"candidates": [{"n": 1, "title": "File:Steering gear.jpg", "page_url": "https://commons.wikimedia.org/wiki/File:Steering_gear.jpg",
                                      "original_url": "https://upload.wikimedia.org/x/Steering_gear.jpg", "width": 1600,
                                      "height": 1000, "size": "1600x1000", "bytes": 1000, "licence": "CC BY 4.0",
                                      "artist": "Someone", "description": "Steering gear on a ship"}]})
        r = P.take(cands, 1, course, 1, "s02", raw=picture(1600, 1000, 1), subject="marine-electrical",
                   tags=["steering gear"])
        a = json.load(open(os.path.join(want, "ASSETS.json"), encoding="utf-8"))["assets"][0]
        check("take: filed in the subject's library with the new fields",
              r["library"] == want and a["ship_context"] == "aboard" and a["equipment_tags"] == ["steering gear"]
              and a["rights_status"] == "cleared" and a["subject_verdict"] is None and len(a["dhash"]) == 16
              and a["courses"] == ["Course S"], a)
    finally:
        P.LIBRARIES = old
    return course


def test_harvest(tmp):
    course = os.path.join(tmp, "Course H", "course")
    lib = os.path.join(tmp, "Lib H", "assets")
    page = lambda n: "https://commons.wikimedia.org/wiki/File:%s.jpg" % n
    for mod, files in (("module01", {"m01_s01_a.jpg": (1, "Alpha"), "m01_s02_b.jpg": (2, "Beta")}),
                       ("module02", {"m02_s05_a2.jpg": (1, "Alpha again"), "m02_s06_ai.jpg": (3, "Gen")})):
        img = os.path.join(course, "modules", mod, "assets", "img")
        meta = {}
        for f, (seed, title) in files.items():
            open(os.path.join(img, f) if os.path.isdir(img) else (os.makedirs(img) or os.path.join(img, f)), "wb").write(
                picture(1200 if "a2" not in f else 600, 800 if "a2" not in f else 400, seed))
            meta[f] = {"title": title, "source": "Wikimedia Commons", "url_or_origin": page(title.split()[0]),
                       "author": "Maker " + title, "licence": "CC BY-SA 4.0", "rights_state": "CLEARED_FREE_LICENCE",
                       "shows": "a ship's steering gear " + title, "width": 1200, "height": 800,
                       "used_in": "M0%s presentation" % mod[-1]}
        if mod == "module02":
            meta["m02_s06_ai.jpg"]["ai_generated"] = True
            meta["m02_s07_gone.jpg"] = dict(meta["m02_s06_ai.jpg"], ai_generated=False)
        write(os.path.join(img, "_photo_meta.json"), meta)
    cr = os.path.join(course, "found_sources", "photos", "web")
    os.makedirs(cr)
    open(os.path.join(cr, "WEB_PHOTO_CREDITS.md"), "w", encoding="utf-8").write(
        P.CREDITS_HEAD + "| m01_s01_a.jpg | the credits line | O | %s | i | CC BY-SA 4.0 | 1200x800 |\n" % page("Alpha"))
    check("credits_rows: the table read by file name", P.credits_rows(course).get("m01_s01_a.jpg", {}).get("owner") == "O")
    before = os.path.exists(os.path.join(lib, "ASSETS.json"))
    dry = P.harvest(course, library=lib, dry_run=True)
    check("harvest: a dry run writes nothing", not before and not os.path.exists(os.path.join(lib, "ASSETS.json"))
          and dry["added"] == 3, dry)
    r = P.harvest(course, library=lib)
    idx = json.load(open(os.path.join(lib, "ASSETS.json"), encoding="utf-8"))["assets"]
    check("harvest: three photographs, the second use of Alpha is a use and not an entry",
          len(idx) == 2 and r["added"] == 2 and r["known"] == 1, (len(idx), r["added"], r["known"]))
    alpha = next(a for a in idx if "alpha" in a["id"])
    check("harvest: both uses kept, course named, hash and rights set",
          len(alpha["used_in"]) == 2 and alpha["courses"] == ["Course H"] and len(alpha["sha256"]) == 64
          and alpha["rights_status"] == "cleared" and alpha["ship_context"] == "aboard"
          and alpha["page_url"] == page("Alpha") and os.path.isfile(os.path.join(lib, "photos", alpha["id"] + ".jpg")), alpha)
    check("harvest: the AI picture and the missing file are skipped with a reason",
          sorted(x.split(": ")[1] for x in r["skipped"]) == ["AI picture", "file missing"], r["skipped"])
    again = P.harvest(course, library=lib)
    idx2 = json.load(open(os.path.join(lib, "ASSETS.json"), encoding="utf-8"))["assets"]
    check("harvest: run twice, nothing doubles", len(idx2) == 2 and again["added"] == 0
          and sum(len(a["used_in"]) for a in idx2) == 3, again)
    check("harvest: the course folder is not written to",
          not os.path.exists(os.path.join(course, "photo_library")))


def test_needs(tmp):
    course = os.path.join(tmp, "needs_course")
    sd = os.path.join(course, "working_claude", "script")
    write(os.path.join(sd, "M02.json"), {"screens": [
        {"id": "s01", "kind": "slide", "picture": {"kind": "photo", "shows": "a ship's main switchboard front with breakers (Hordafor III, Wikimedia Commons)"}},
        {"id": "s02", "kind": "slide", "picture": {"kind": "figure", "shows": "a drawn busbar path"}},
        {"id": "s03", "kind": "slide", "picture_from": "s01", "picture": {"kind": "photo", "shows": "main switchboard"}},
        {"id": "s04", "kind": "slide", "picture": {"kind": "photo", "shows": "two tiles"},
         "tiles": [{"shows": "a two-pole voltage tester"}, {"shows": "a digital multimeter with its leads"}]},
        {"id": "a01", "kind": "activity", "picture": {"kind": "photo_to_take", "shows": "the cable gland sample rig on its bench"}}]})
    write(os.path.join(sd, "M03.json"), {"screens": [
        {"id": "s07", "kind": "slide", "picture": {"kind": "photo", "shows": "the main switchboard front with its breakers"}},
        {"id": "s08", "kind": "slide", "visual_kind": "photo", "visual": "a digital multimeter with test leads"}]})
    write(os.path.join(sd, "M05.json"), {"screens": [
        {"id": "s01", "kind": "slide", "picture": {"kind": "photo", "shows": "an emergency generator"}}]})
    write(os.path.join(sd, "M03.build.json"), {"screens": [{"id": "zz", "picture": {"kind": "photo", "shows": "x"}}]})
    gs = P.needs(course, P.parse_modules("2-3"))
    by = {g["subject"]: g["slides"] for g in gs}
    msb = next((g for g in gs if "switchboard" in g["subject"]), {})
    check("needs: the same subject in two modules is one line", msb.get("slides") == ["M02 s01", "M03 s07"], by)
    check("needs: the source note in brackets is not the subject", "Hordafor" not in msb.get("subject", "x"), msb)
    check("needs: the search words name the thing", "switchboard" in msb.get("search", "").split(), msb)
    dmm = next((g for g in gs if "multimeter" in g["subject"]), {})
    check("needs: a tile and a photo visual of the same thing group", dmm.get("slides") == ["M02 s04", "M03 s08"], by)
    flat = [s for g in gs for s in g["slides"]]
    check("needs: figures and borrowed pictures left out", "M02 s02" not in flat and "M02 s03" not in flat, flat)
    check("needs: a task's rig photo is in", "M02 a01" in flat, flat)
    rig = next((g for g in gs if "M02 a01" in g["slides"]), {})
    check("needs: a photo to take is marked, not searched", rig.get("to_take") is True and not msb.get("to_take"), rig)
    check("needs: the module range is kept and build sheets are not scripts",
          "M05 s01" not in flat and "M03 zz" not in flat, flat)
    check("parse_modules", P.parse_modules("2-4,7") == {2, 3, 4, 7} and P.parse_modules(None) is None)


def main():
    tmp = tempfile.mkdtemp(prefix="photo_search_test_")
    try:
        test_parse()
        test_helpers()
        test_fetch_retry()
        test_pace(tmp)
        cands = test_search(tmp)
        test_take(tmp, cands)
        test_library(tmp)
        test_library_ranking(tmp)
        test_subject_and_fields(tmp)
        test_harvest(tmp)
        test_needs(tmp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("\n%d passed, %d failed" % (len(PASS), len(FAIL)))
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
