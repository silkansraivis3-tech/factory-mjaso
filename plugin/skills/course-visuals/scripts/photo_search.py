#!/usr/bin/env python3
"""Find a real photo on Wikimedia Commons in a couple of minutes, and file it with its credit.

  python photo_search.py library "<words>" [--course <course>]
      the shared libraries first (Marine Electrical, Gas and every other library's ASSETS.json): matches with paths
  python photo_search.py search "<words>" [--n 12] [--min-px 1600] [--shape portrait|landscape|square|any] [--out <dir>]
      bitmaps at least min-px on the long side, in the shape asked (the words as given, then widened by leaving words
      out until --n are found, at most 8 queries); their thumbnails on ONE numbered contact sheet
      (contact_sheet.png) and candidates.json in --out
  python photo_search.py take <candidates.json> <n> --course <course> --module N --slide sNN [--name <word>]
        [--shows "<what it shows>"] [--library <assets folder>]
      the photo into modules/moduleNN/assets/img/mNN_<slide>_<word>.jpg with its _photo_meta.json record
      (WEB_CREDITED), its line in found_sources/photos/web/WEB_PHOTO_CREDITS.md and a copy in the shared library;
      refused when another module of the course already uses the same photo
  python photo_search.py needs <course> [--modules 2-12] [--json]
      every photo the scripts ask for (working_claude/script/MNN.json), one line per subject with the slides it serves

The way to use it: library first, then search -> one look at the contact sheet -> take; about 2 minutes a picture.
Nothing waits on the web: every request gives up after REQUEST_TIMEOUT seconds and a search stops at --budget.
Requests go one at a time, at most one a second across every process on this computer (each books its turn in one shared
file), and back off on 429 / 503: a Retry-After holds every process back, not only the one that was told.
"""
from __future__ import annotations

import argparse
import glob
import hashlib
import html
import json
import os
import re
import shutil
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import date

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

API = "https://commons.wikimedia.org/w/api.php"
USER_AGENT = "NovikontasCourseFactory/1.0 (course photo search)"
REQUEST_TIMEOUT = 30            # seconds one request may take; the agents' rule is to drop a web call past 60 s
INTERVAL = 1.0                  # seconds between two requests, across processes
RETRIES = 4
THUMB_W = 500                   # contact-sheet thumbnails (a standard Commons thumbnail width), shown at TILE px
TILE = 400
STORE_PX = 2400                 # the long side a stored photo is kept at
HUGE_BYTES = 12_000_000         # above this, or HUGE_PX, a Commons thumbnail is fetched instead of the original
HUGE_PX = 6000
STANDARD_WIDTHS = (960, 1280, 1920, 3840)
LIBRARIES = r"G:\My Drive\Course Libraries"
SHARED_LIBRARY = os.path.join(LIBRARIES, "Marine Electrical Library", "assets")
CREDITS_HEAD = ("# Web photo credits\n\n| file | shows | maker / owner | source page URL | image URL | licence | px |\n"
                "|---|---|---|---|---|---|---|\n")
STOP = set("a an and the of in on at to for with from by its it is are be as or into onto its this that one two three "
           "four five ship ship's ships photo photograph picture clean original no marks mark painted numbers number "
           "tiles tile view seen shown showing shows such where which who when beside not any some their his her "
           "web commons wikimedia ppp module".split())


# ---------------------------------------------------------------- the web, politely

def _lock(name: str, stale: float = 20.0):
    """a lock file in the temp folder (or beside `name` when it is a full path); another process waits for it (a lock older
    than `stale` s is broken)"""
    path = os.path.join(tempfile.gettempdir(), name + ".lock")
    t0 = time.time()
    while True:
        try:
            os.close(os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY))
            return path
        except FileExistsError:
            try:
                if time.time() - os.path.getmtime(path) > stale:
                    os.remove(path)
                    continue
            except OSError:
                pass
            if time.time() - t0 > 60:
                return None
            time.sleep(0.05)


def _unlock(path):
    if path:
        try:
            os.remove(path)
        except OSError:
            pass


PACE_FILE = os.environ.get("CF_PHOTO_PACE_FILE") or os.path.join(tempfile.gettempdir(), "novikontas_photo_search.pace.json")
RETRY_AFTER_MAX = 300.0         # the longest Retry-After waited out; a search's own --budget still ends it sooner


def _pace_state() -> dict:
    try:
        with open(PACE_FILE) as f:
            st = json.load(f)
        return {"next": float(st.get("next") or 0), "until": float(st.get("until") or 0)}
    except (OSError, ValueError, AttributeError, TypeError):
        return {"next": 0.0, "until": 0.0}


def _pace_write(st: dict) -> None:
    with open(PACE_FILE, "w") as f:
        json.dump(st, f)


def _pace(deadline: float | None = None) -> bool:
    """wait for this request's turn: every process on this computer books the next free second in one shared file (under a
    lock held only to book, never while waiting), so all of them together ask Commons at most once every INTERVAL s, and
    none before a Retry-After another process was given has passed. False: the turn comes after `deadline` (nothing booked)"""
    lk = _lock(PACE_FILE)
    try:
        st = _pace_state()
        now = time.time()
        turn = max(now, st["next"], st["until"])
        if deadline and turn > deadline:
            return False
        st["next"] = turn + INTERVAL
        _pace_write(st)
    finally:
        _unlock(lk)
    if turn > now:
        time.sleep(turn - now)
    return True


def _hold_off(seconds: float) -> None:
    """a 429 / 503: no process on this computer asks again for `seconds` (the server's Retry-After, or our backoff)"""
    lk = _lock(PACE_FILE)
    try:
        st = _pace_state()
        st["until"] = max(st["until"], time.time() + seconds)
        _pace_write(st)
    finally:
        _unlock(lk)


def retry_after(value) -> float | None:
    """a Retry-After header in seconds: a number, or an HTTP date; None when it is neither"""
    if not value:
        return None
    value = str(value).strip()
    try:
        return max(0.0, float(value))
    except ValueError:
        pass
    try:
        from email.utils import parsedate_to_datetime
        return max(0.0, parsedate_to_datetime(value).timestamp() - time.time())
    except (TypeError, ValueError, IndexError, OverflowError):
        return None


def fetch(url: str, deadline: float | None = None) -> bytes:
    """GET with the factory's User-Agent, paced across processes, retried with backoff on 429 / 503 / a dropped line; a
    429's Retry-After is waited out in full by every process on this computer"""
    err = None
    for i in range(RETRIES):
        if deadline and time.time() > deadline:
            break
        if not _pace(deadline):
            break
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        try:
            with urllib.request.urlopen(req, timeout=REQUEST_TIMEOUT) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            err = e
            if e.code not in (429, 500, 502, 503, 504):
                raise
            ra = retry_after(e.headers.get("Retry-After") if e.headers else None)
            wait = min(ra, RETRY_AFTER_MAX) if ra is not None else min(2.0 * 2 ** i, 20.0)
            if e.code in (429, 503):
                _hold_off(wait)
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            err = e
            wait = min(2.0 * 2 ** i, 20.0)
        if deadline and time.time() + wait > deadline:
            break
        time.sleep(wait)
    raise RuntimeError("gave up on %s: %s" % (url, err))


def api_url(words: str, limit: int, thumb_w: int = THUMB_W) -> str:
    q = {"action": "query", "format": "json", "formatversion": "2", "generator": "search",
         "gsrsearch": words + " filetype:bitmap", "gsrnamespace": "6", "gsrlimit": str(min(50, max(limit, 10))),
         "prop": "imageinfo", "iiprop": "url|size|extmetadata|mime", "iiurlwidth": str(thumb_w),
         "iiextmetadatafilter": "Artist|LicenseShortName|LicenseUrl|ImageDescription|Credit|AttributionRequired"}
    return API + "?" + urllib.parse.urlencode(q)


# ---------------------------------------------------------------- reading the answer

def strip_html(s) -> str:
    s = re.sub(r"<[^>]+>", " ", str(s or ""))
    return re.sub(r"\s+", " ", html.unescape(s)).strip()


def shape_of(w: int, h: int) -> str:
    r = w / h if h else 1
    return "landscape" if r > 1.1 else "portrait" if r < 0.9 else "square"


def parse(api: dict, min_px: int = 1600, shape: str = "any") -> list[dict]:
    """the API answer -> candidates in search order: jpeg/png only, min_px on the long side, the shape asked"""
    pages = (api.get("query") or {}).get("pages") or []
    if isinstance(pages, dict):                       # formatversion 1
        pages = list(pages.values())
    out = []
    for p in sorted(pages, key=lambda p: p.get("index", 0)):
        ii = (p.get("imageinfo") or [None])[0]
        if not ii:
            continue
        if ii.get("mime") not in ("image/jpeg", "image/png"):
            continue
        w, h = int(ii.get("width") or 0), int(ii.get("height") or 0)
        if max(w, h) < min_px:
            continue
        if shape != "any" and shape_of(w, h) != shape:
            continue
        em = ii.get("extmetadata") or {}
        val = lambda k: strip_html((em.get(k) or {}).get("value"))
        licence = val("LicenseShortName")
        out.append({
            "title": p.get("title", ""), "width": w, "height": h, "size": "%dx%d" % (w, h),
            "bytes": int(ii.get("size") or 0), "mime": ii.get("mime"),
            "licence": licence, "licence_url": val("LicenseUrl"),
            "artist": val("Artist") or val("Credit") or "not stated on Commons",
            "attribution_required": val("AttributionRequired").lower() != "false" and not _free_of_credit(licence),
            "description": val("ImageDescription")[:400],
            "page_url": ii.get("descriptionurl") or "", "original_url": ii.get("url") or "",
            "thumb_url": ii.get("thumburl") or ""})
    return out


def _free_of_credit(licence: str) -> bool:
    low = (licence or "").lower()
    return "public domain" in low or low.startswith("pd") or "cc0" in low


def url_key(u: str) -> str:
    """one key for the same Commons file however its URL was written"""
    u = urllib.parse.unquote(str(u or "")).split("?")[0].split("#")[0].strip().replace(" ", "_")
    m = re.search(r"/(?:wiki/)?File:(.+)$", u)
    if m:
        return "file:" + m.group(1).lower()
    m = re.search(r"upload\.wikimedia\.org/wikipedia/commons/(?:thumb/)?[0-9a-f]/[0-9a-f]{2}/([^/]+)", u)
    if m:
        return "file:" + m.group(1).lower()
    return u.lower().replace("http://", "https://")


def thumb_for(original_url: str, w: int, h: int) -> str | None:
    """a Commons thumbnail URL whose long side is at least STORE_PX, at a standard width; None = the original"""
    need = -(-STORE_PX * w // max(w, h))
    width = next((s for s in STANDARD_WIDTHS if s >= need), None)
    m = re.match(r"(https://upload\.wikimedia\.org/wikipedia/commons)/([0-9a-f]/[0-9a-f]{2})/([^/?]+)", original_url)
    if not m or not width or width >= w:
        return None
    return "%s/thumb/%s/%s/%dpx-%s" % (m.group(1), m.group(2), m.group(3), width, m.group(3))


# ---------------------------------------------------------------- search

def slug(s: str, n: int = 40) -> str:
    s = re.sub(r"^File:", "", s or "")
    s = re.sub(r"\.(jpe?g|png|tiff?|webp)$", "", s, flags=re.I)
    return re.sub(r"[^a-z0-9]+", "_", s.lower()).strip("_")[:n].strip("_") or "photo"


def contact_sheet(cands: list[dict], thumbs: dict, path: str) -> None:
    from PIL import Image, ImageDraw, ImageFont
    cols = 4 if len(cands) > 6 else max(1, min(3, len(cands)))
    rows = -(-len(cands) // cols)
    lab = 46
    sheet = Image.new("RGB", (cols * (TILE + 8) + 8, rows * (TILE + lab + 8) + 8), (32, 32, 32))
    draw = ImageDraw.Draw(sheet)
    try:
        big, small = ImageFont.truetype("arial.ttf", 34), ImageFont.truetype("arial.ttf", 15)
    except OSError:
        big = small = ImageFont.load_default()
    for i, c in enumerate(cands):
        x, y = 8 + (i % cols) * (TILE + 8), 8 + (i // cols) * (TILE + lab + 8)
        tp = thumbs.get(c["n"])
        if tp:
            try:
                im = Image.open(tp).convert("RGB")
                im.thumbnail((TILE, TILE))
                sheet.paste(im, (x + (TILE - im.width) // 2, y + (TILE - im.height) // 2))
            except OSError:
                draw.text((x + 10, y + TILE // 2), "no thumbnail", fill=(200, 200, 200), font=small)
        else:
            draw.text((x + 10, y + TILE // 2), "no thumbnail", fill=(200, 200, 200), font=small)
        draw.rectangle((x, y, x + 54, y + 44), fill=(255, 200, 0))
        draw.text((x + 8, y + 4), str(c["n"]), fill=(0, 0, 0), font=big)
        draw.text((x + 2, y + TILE + 4), ("%s  %s" % (c["size"], c["licence"]))[:52], fill=(255, 255, 255), font=small)
        draw.text((x + 2, y + TILE + 24), slug(c["title"], 60).replace("_", " ")[:52], fill=(180, 180, 180), font=small)
    sheet.save(path)


def widened(words: str) -> list[str]:
    """the words as given, then with one word left out at a time, then pairs: Commons needs every word to match,
    so a narrow query finds nothing while its parts find the photo"""
    ws = words.split()
    out = [" ".join(ws)]
    if len(ws) > 2:
        out += [" ".join(ws[:i] + ws[i + 1:]) for i in range(len(ws))]
    if len(ws) > 3:                                    # the last words name the thing; a pair with a filler word is noise
        out += [" ".join(ws[i:i + 2]) for i in range(len(ws) - 2, -1, -1) if not STOP & {ws[i].lower(), ws[i + 1].lower()}]
    return list(dict.fromkeys(out))


def search(words: str, n: int = 12, min_px: int = 1600, shape: str = "any", out: str | None = None,
           budget: float = 120.0, max_queries: int = 8) -> dict:
    t0 = time.time()
    deadline = t0 + budget
    out = out or os.path.join(tempfile.gettempdir(), "photo_search", slug(words))
    os.makedirs(os.path.join(out, "thumbs"), exist_ok=True)
    cands, seen = [], set()
    for q in widened(words)[:max_queries]:
        if len(cands) >= n or time.time() > deadline - 20:
            break
        api = json.loads(fetch(api_url(q, n * 4), deadline).decode("utf-8"))
        for c in parse(api, min_px, shape):
            if c["title"] not in seen:
                seen.add(c["title"])
                cands.append(dict(c, query=q))
    cands = cands[:n]
    for i, c in enumerate(cands, 1):
        c["n"] = i
    thumbs = {}
    for c in cands:
        if time.time() > deadline:
            break                                      # the budget is spent: the sheet shows what came
        if not c["thumb_url"]:
            continue
        p = os.path.join(out, "thumbs", "%02d.jpg" % c["n"])
        try:
            with open(p, "wb") as f:
                f.write(fetch(c["thumb_url"], deadline))
            thumbs[c["n"]] = p
        except (RuntimeError, urllib.error.HTTPError, OSError):
            pass
    sheet = os.path.join(out, "contact_sheet.png")
    if cands:
        contact_sheet(cands, thumbs, sheet)
    res = {"query": words, "min_px": min_px, "shape": shape, "made": date.today().isoformat(),
           "seconds": round(time.time() - t0, 1), "contact_sheet": sheet if cands else None, "candidates": cands}
    with open(os.path.join(out, "candidates.json"), "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=1)
    return res


# ---------------------------------------------------------------- take

def _write_json(path: str, data) -> None:
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    os.replace(tmp, path)


def _read_json(path: str, default):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def used_elsewhere(course: str, module: int, cand: dict) -> list[str]:
    """'moduleNN/file' for every other module of the course whose _photo_meta.json holds the same photo"""
    keys = {url_key(cand.get("page_url")), url_key(cand.get("original_url"))} - {""}
    hits = []
    for mp in sorted(glob.glob(os.path.join(course, "modules", "module*", "assets", "img", "_photo_meta.json"))):
        mod = os.path.basename(os.path.dirname(os.path.dirname(os.path.dirname(mp))))
        if mod == "module%02d" % module:
            continue
        for fname, rec in (_read_json(mp, {}) or {}).items():
            if isinstance(rec, dict) and keys & {url_key(rec.get("source")), url_key(rec.get("url_or_origin"))}:
                hits.append("%s/%s" % (mod, fname))
    return hits


def meta_record(cand: dict, shows: str, stored: tuple[int, int], module: int, slide: str) -> dict:
    owner = cand.get("artist") or "not stated on Commons"
    w, h = stored
    return {"title": cand["title"], "description": cand.get("description") or shows, "shows": shows,
            "source": cand["page_url"], "author": owner, "owner": owner,
            "licence": cand.get("licence") or "", "licence_url": cand.get("licence_url") or "",
            "attribution_required": bool(cand.get("attribution_required", True)),
            "rights_state": "WEB_CREDITED", "real_photo": True, "url_or_origin": cand["original_url"],
            "modification": "none" if (w, h) == (cand["width"], cand["height"]) else "resized",
            "orig_size": cand["size"], "width": w, "height": h, "px": "%dx%d" % (w, h),
            "used_in": "M%02d presentation, slide %s" % (module, slide)}


def credit_row(fname: str, meta: dict) -> str:
    cell = lambda s: str(s or "").replace("|", "/").replace("\n", " ").strip()
    return "| %s |\n" % " | ".join(cell(x) for x in (fname, meta["shows"], meta["owner"], meta["source"],
                                                       meta["url_or_origin"], meta["licence"] or "not stated",
                                                       meta["px"]))


def store(raw: bytes, dest: str) -> tuple[int, int]:
    """the downloaded bytes as a JPEG, upright, the long side at most STORE_PX; returns the stored size"""
    from io import BytesIO
    from PIL import Image, ImageOps
    im = ImageOps.exif_transpose(Image.open(BytesIO(raw)))
    if im.mode in ("RGBA", "LA", "P"):
        im = im.convert("RGBA")
        bg = Image.new("RGB", im.size, (255, 255, 255))
        bg.paste(im, mask=im.split()[-1])
        im = bg
    im = im.convert("RGB")
    if max(im.size) > STORE_PX:
        im.thumbnail((STORE_PX, STORE_PX), Image.LANCZOS)
    im.save(dest, "JPEG", quality=88, optimize=True)
    return im.size


def default_library(course: str) -> str:
    if os.path.isdir(os.path.dirname(os.path.dirname(SHARED_LIBRARY))):
        return SHARED_LIBRARY
    return os.path.join(os.path.dirname(os.path.abspath(course)), "photo_library")


def course_name(course: str) -> str:
    c = os.path.abspath(course)
    return os.path.basename(os.path.dirname(c)) if os.path.basename(c).lower() == "course" else os.path.basename(c)


def add_to_library(lib: str, src: str, fname: str, meta: dict, course: str, module: int, dest: str) -> str:
    """a copy of the photo and its record in the library's ASSETS.json (the Gas Library's shape); returns the id"""
    os.makedirs(os.path.join(lib, "photos"), exist_ok=True)
    idx_path = os.path.join(lib, "ASSETS.json")
    lk = _lock("novikontas_lib_" + hashlib.sha1(idx_path.lower().encode()).hexdigest()[:12])
    try:
        idx = _read_json(idx_path, None) or {"built": date.today().isoformat(), "assets": []}
        key = url_key(meta["source"])
        use = {"course": course_name(course), "module": "module%02d" % module, "name_in_course": fname,
               "used_in": meta["used_in"], "path": os.path.abspath(dest)}
        for a in idx["assets"]:
            if url_key(a.get("page_url")) == key:
                a.setdefault("used_in", []).append(use)
                if use["course"] not in a.setdefault("courses", []):
                    a["courses"].append(use["course"])
                _write_json(idx_path, idx)
                return a["id"]
        ids = {a.get("id") for a in idx["assets"]}
        aid, k = slug(meta["title"], 60), 2
        while aid in ids:
            aid, k = "%s_%d" % (slug(meta["title"], 57), k), k + 1
        target = os.path.join(lib, "photos", aid + ".jpg")
        shutil.copyfile(src, target)
        with open(target, "rb") as f:
            data = f.read()
        idx["assets"].append({
            "id": aid, "file": "assets/photos/%s.jpg" % aid, "kind": "photo", "ai_generated": False,
            "sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data), "topics": [],
            "description": meta["description"], "teaching_purpose": "", "shows": [meta["shows"]],
            "rights_state": "WEB_CREDITED", "licence": meta["licence"], "licence_url": meta["licence_url"],
            "credit": meta["owner"], "author": meta["author"], "source": "Wikimedia Commons",
            "page_url": meta["source"], "attribution_required": meta["attribution_required"],
            "visually_verified": None, "caption_caveat": None, "generated_by": None, "folder_note": None,
            "used_in": [use], "courses": [use["course"]], "_full_meta": dict(meta, downloaded=date.today().isoformat()),
            "px": meta["px"]})
        _write_json(idx_path, idx)
        return aid
    finally:
        _unlock(lk)


def take(cands_path: str, n: int, course: str, module: int, slide: str, name: str | None = None,
         shows: str | None = None, library: str | None = None, raw: bytes | None = None) -> dict:
    res = _read_json(cands_path, {})
    cand = next((c for c in res.get("candidates", []) if c.get("n") == n), None)
    if not cand:
        raise SystemExit("no candidate %d in %s" % (n, cands_path))
    other = used_elsewhere(course, module, cand)
    if other:
        raise SystemExit("REFUSED: %s is already used in %s - pick another photo" % (cand["title"], ", ".join(other)))
    slide = slide if slide.startswith("s") else "s" + slide
    word = name or slug(cand["title"], 20)
    fname = word if re.search(r"\.jpe?g$", word, re.I) else "m%02d_%s_%s.jpg" % (module, slide, slug(word, 24))
    img = os.path.join(course, "modules", "module%02d" % module, "assets", "img")
    os.makedirs(img, exist_ok=True)
    dest = os.path.join(img, fname)
    if raw is None:
        big = cand["bytes"] > HUGE_BYTES or max(cand["width"], cand["height"]) > HUGE_PX
        url = (big and thumb_for(cand["original_url"], cand["width"], cand["height"])) or cand["original_url"]
        raw = fetch(url, time.time() + 60)
    stored = store(raw, dest)
    meta = meta_record(cand, shows or cand.get("description") or slug(cand["title"], 80).replace("_", " "),
                       stored, module, slide)
    mp = os.path.join(img, "_photo_meta.json")
    pm = _read_json(mp, {})
    pm[fname] = meta
    _write_json(mp, pm)
    cr = os.path.join(course, "found_sources", "photos", "web", "WEB_PHOTO_CREDITS.md")
    os.makedirs(os.path.dirname(cr), exist_ok=True)
    head = not os.path.exists(cr)
    with open(cr, "a", encoding="utf-8") as f:
        f.write((CREDITS_HEAD if head else "") + credit_row(fname, meta))
    lib = library or default_library(course)
    aid = add_to_library(lib, dest, fname, meta, course, module, dest) if lib != "-" else None
    return {"file": dest, "meta": meta, "library": lib if aid else None, "library_id": aid}


# ---------------------------------------------------------------- library

def words_of(text: str) -> list[str]:
    out = []
    for w in re.findall(r"[a-z0-9][a-z0-9'-]*", str(text or "").lower()):
        w = w.strip("'-")
        if len(w) > 2 and w not in STOP:
            w = w[:-1] if len(w) > 4 and w.endswith("s") and not w.endswith("ss") else w
            if w not in out:
                out.append(w)
    return out


def library_indexes(extra: list[str] | None = None) -> list[str]:
    paths = [os.path.join(SHARED_LIBRARY, "ASSETS.json")] + glob.glob(os.path.join(LIBRARIES, "*", "assets", "ASSETS.json"))
    paths += [os.path.join(e, "ASSETS.json") for e in extra or []]
    seen, out = set(), []
    for p in paths:
        k = os.path.normcase(os.path.abspath(p))
        if k not in seen and os.path.isfile(p):
            seen.add(k)
            out.append(p)
    return out


def library_find(words: str, indexes: list[str]) -> list[dict]:
    """library photos matching the words: every word when one or two are given, else at least half and two"""
    want = words_of(words)
    need = len(want) if len(want) <= 2 else max(2, -(-len(want) // 2))
    hits = []
    for ip in indexes:
        idx = _read_json(ip, {}) or {}
        root = os.path.dirname(os.path.dirname(ip))
        for a in idx.get("assets", []):
            if a.get("kind") not in (None, "photo") or a.get("ai_generated"):
                continue
            text = " ".join(str(a.get(k) or "") for k in ("id", "description", "teaching_purpose", "file"))
            text += " " + " ".join(a.get("shows") or [] if isinstance(a.get("shows"), list) else [str(a.get("shows"))])
            have = set(words_of(text))
            got = [w for w in want if w in have or any(h.startswith(w) for h in have)]
            if len(got) >= need and want:
                hits.append({"score": len(got), "path": os.path.normpath(os.path.join(root, a.get("file", ""))),
                             "library": os.path.basename(root), "id": a.get("id"), "px": a.get("px", ""),
                             "licence": a.get("licence", ""), "rights_state": a.get("rights_state", ""),
                             "description": strip_html(a.get("description"))[:140]})
    return sorted(hits, key=lambda h: -h["score"])


# ---------------------------------------------------------------- needs

def parse_modules(spec: str | None) -> set[int] | None:
    if not spec:
        return None
    out = set()
    for part in spec.split(","):
        a, _, b = part.strip().partition("-")
        out |= set(range(int(a), int(b or a) + 1))
    return out


def plain_shows(text: str) -> str:
    """the subject without its source notes in brackets"""
    return re.sub(r"\s+", " ", re.sub(r"\([^)]*\)", "", str(text or ""))).strip(" ;:,.")


def needs(course: str, modules: set[int] | None = None) -> list[dict]:
    """photo slots of the scripts grouped by subject: [{subject, search, slides:[...], texts:[...]}]"""
    items = []
    for sp in sorted(glob.glob(os.path.join(course, "working_claude", "script", "M[0-9][0-9].json"))):
        m = int(os.path.basename(sp)[1:3])
        if modules and m not in modules:
            continue
        for s in (_read_json(sp, {}) or {}).get("screens", []):
            if s.get("picture_from"):
                continue
            pic, where = s.get("picture"), "M%02d %s" % (m, s.get("id", "?"))
            tiles = [t.get("shows") for t in s.get("tiles") or [] if isinstance(t, dict) and t.get("shows")]
            if isinstance(pic, dict) and pic.get("kind") not in ("photo", "photo_to_take"):
                continue
            if not isinstance(pic, dict) and s.get("visual_kind") != "photo":
                continue
            texts = tiles or [(pic or {}).get("shows") or s.get("visual")]
            mark = " (photo to take)" if (pic or {}).get("kind") == "photo_to_take" else ""
            items += [(where, t + mark) for t in texts if t]
    groups = []
    for where, text in items:
        ws = set(words_of(plain_shows(text)))
        best, score = None, 0.0
        for g in groups:
            j = len(ws & g["_w"]) / (len(ws | g["_w"]) or 1)
            if j > score:
                best, score = g, j
        if best is not None and score >= 0.5:
            best["slides"].append(where)
            best["texts"].append(text)
        else:
            groups.append({"_w": ws, "slides": [where], "texts": [text]})
    out = []
    for g in groups:
        counts = {}
        for t in g["texts"]:
            for i, w in enumerate(words_of(plain_shows(t))):
                counts.setdefault(w, [0, i])[0] += 1
        common = sorted(counts, key=lambda w: (-counts[w][0], counts[w][1]))
        subject = min((plain_shows(t) for t in g["texts"]), key=len) or g["texts"][0]
        out.append({"subject": subject[:160], "search": " ".join(common[:4]), "slides": sorted(set(g["slides"])),
                    "texts": g["texts"], "to_take": any(re.search(r"photo to take", t, re.I) for t in g["texts"])})
    return sorted(out, key=lambda g: (-len(g["slides"]), g["slides"][0]))


# ---------------------------------------------------------------- command line

def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("search")
    s.add_argument("words")
    s.add_argument("--n", type=int, default=12)
    s.add_argument("--min-px", type=int, default=1600)
    s.add_argument("--shape", choices=("portrait", "landscape", "square", "any"), default="any")
    s.add_argument("--out")
    s.add_argument("--budget", type=float, default=120.0, help="seconds the whole search may take")
    t = sub.add_parser("take")
    t.add_argument("candidates")
    t.add_argument("n", type=int)
    t.add_argument("--course", required=True)
    t.add_argument("--module", type=int, required=True)
    t.add_argument("--slide", required=True)
    t.add_argument("--name")
    t.add_argument("--shows")
    t.add_argument("--library", help="the shared library's assets folder; - for none")
    lb = sub.add_parser("library")
    lb.add_argument("words")
    lb.add_argument("--course", help="also the course's own photo_library beside it")
    lb.add_argument("--json", action="store_true")
    nd = sub.add_parser("needs")
    nd.add_argument("course")
    nd.add_argument("--modules")
    nd.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)

    if a.cmd == "search":
        try:
            r = search(a.words, a.n, a.min_px, a.shape, a.out, a.budget)
        except RuntimeError as e:
            print("NO ANSWER from Commons (%s): place the best stand-in with photo_to_take and move on" % e)
            return 1
        for c in r["candidates"]:
            print("%2d  %-10s %-16s %s" % (c["n"], c["size"], c["licence"][:16], c["title"][5:90]))
        if not r["candidates"]:
            print("nothing at %d px+ (%s) for %r - fewer or other words, or --shape any" % (a.min_px, a.shape, a.words))
            return 1
        print("%d candidates in %.1f s\ncontact sheet: %s\ncandidates:    %s" % (
            len(r["candidates"]), r["seconds"], r["contact_sheet"],
            os.path.join(os.path.dirname(r["contact_sheet"]), "candidates.json")))
        return 0
    if a.cmd == "take":
        r = take(a.candidates, a.n, a.course, a.module, a.slide, a.name, a.shows, a.library)
        print("saved %s (%s, %s)" % (r["file"], r["meta"]["px"], r["meta"]["licence"]))
        if r["library"]:
            print("library: %s  id %s" % (r["library"], r["library_id"]))
        return 0
    if a.cmd == "library":
        extra = [os.path.join(os.path.dirname(os.path.abspath(a.course)), "photo_library")] if a.course else []
        hits = library_find(a.words, library_indexes(extra))
        if a.json:
            print(json.dumps(hits, ensure_ascii=False, indent=1))
        for h in [] if a.json else hits[:20]:
            print("%d  %s  [%s %s %s]\n   %s" % (h["score"], h["path"], h["px"], h["licence"], h["rights_state"],
                                                 h["description"]))
        if not hits and not a.json:
            print("nothing in the libraries for %r - search the web" % a.words)
        return 0 if hits else 1
    if a.cmd == "needs":
        gs = needs(a.course, parse_modules(a.modules))
        if a.json:
            print(json.dumps([{k: v for k, v in g.items()} for g in gs], ensure_ascii=False, indent=1))
            return 0
        print("%d photo subjects for %d slides" % (len(gs), sum(len(g["slides"]) for g in gs)))
        for i, g in enumerate(gs, 1):
            print("%3d. %s\n     slides: %s\n     %s" % (i, g["subject"], ", ".join(g["slides"]),
                                                     "a photo to take at Novikontas - no web search" if g["to_take"]
                                                     else 'search: "%s"' % g["search"]))
        return 0
    return 2


if __name__ == "__main__":
    sys.exit(main())
