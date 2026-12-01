# -*- coding: utf-8 -*-
"""test_design_system - the style files are copied, never read, and nothing is lost by it.

    python test_design_system.py

Step 11b of Phase 5 replaced "read 82 KB of style files" with "run a script that copies them,
and read a one-page vocabulary instead". That trade is only safe if three things hold, and all
three are pinned below:

  * the copies really are the factory's files, byte for byte - and the check can tell a copy
    that fell behind the factory from one somebody edited by hand;
  * the script never overwrites a module that already exists (it may be a delivered one) and
    never writes into the Android project;
  * the vocabulary is COMPLETE: every class and every token the style files define is named in
    references/vocabulary.md, and nothing named there is invented. Otherwise the model would
    stop using the parts of the design system nobody listed.
"""
from __future__ import annotations

import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)
SKILLS = os.path.dirname(SKILL)
TOOL = os.path.join(HERE, "design_system.py")
VOCAB = os.path.join(SKILL, "references", "vocabulary.md")
SPEC = json.load(io.open(os.path.join(SKILL, "knowledge", "design-system.json"), encoding="utf-8"))
STYLE_FILES = [
    os.path.join(SKILL, "templates", "gb_compose.css"),
    os.path.join(SKILL, "templates", "gb_layouts.css"),          # L61: the brandbook templates and their bodies
    os.path.join(SKILL, "templates", "gb_shell.css"),
    os.path.join(SKILL, "templates", "gb_page.css"),
    os.path.join(SKILLS, "course-task-ux", "assets", "gb_task.css"),]
TOKENS = os.path.join(SKILL, "templates", "gb_tokens.css")

# the deck's cascade (gb_tokens.css): every rule in a layer, a later layer always wins
DECK_STYLES = ("gb_tokens.css", "gb_shell.css", "gb_compose.css", "gb_layouts.css")
LAYER_ORDER = "@layer tokens, base, components, templates, state, motion;"
STATE_CLASS = re.compile(r"\.(?:cur|lit|on|open|picked|hot|low|done|active)(?![\w-])"
                         r"|\[(?:data-(?:last|reveal|running|at)|aria-pressed)\b")
POSITION = re.compile(r":(?:first|last|only)-(?:child|of-type)|:nth-(?:last-)?(?:child|of-type)\(")
PAINT = re.compile(r"^(?:color|background(?:-color|-image)?|border(?:-(?:top|right|bottom|left))?(?:-color)?|box-shadow"
                   r"|outline(?:-color)?|text-shadow|fill|stroke)$")
# a heading line marked by its place, until the compiler gives it a class of its own: the only position looks allowed
HEADING_BY_POSITION = {
    '.slide[data-template][data-variant="text-only"] .copy .lead:first-child',
    '.slide[data-template^="three-content-blocks."] .copy .lt-block > p:first-child',
    '.slide[data-template^="three-content-blocks."].dark .copy .lt-block > p:first-child',
    '.slide[data-template] .lt-card-copy > .lead:first-child',
    '.slide[data-template].dark .lt-card-copy > .lead:first-child'}

PASS: list[str] = []
FAIL: list[str] = []


def check(name, ok, detail=""):
    (PASS if ok else FAIL).append(name)
    print(("  ok    " if ok else "  FAIL  ") + name +
          (("  -> " + str(detail)) if detail and not ok else ""))


def tool(*args):
    p = subprocess.run([sys.executable, TOOL] + list(args),
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    return p.returncode, p.stdout + p.stderr


def states(module):
    code, out = tool("check", module, "--json")
    try:
        return code, {r["file"]: r["state"] for r in json.loads(out)["files"]}
    except (ValueError, KeyError):
        return code, {"_raw": out}


def css_classes(path):
    s = io.open(path, encoding="utf-8").read()
    s = re.sub(r"/\*.*?\*/", "", s, flags=re.S)
    for _ in range(3):                      # strip declaration blocks, nested once for @media
        s = re.sub(r"\{[^{}]*\}", "{}", s)
    return set(re.findall(r"\.([a-zA-Z][\w-]*)", s))


TOUCH = re.compile(r"seq li|kit-tap|legend li|\.cbtn|\.fbtn|mediabar|button")


def css_px(expr, w, h):
    """a CSS length - px, vmin, vh, vw inside min() / max() / clamp() - in px at a w x h viewport, or None"""
    vm = min(w, h)
    x = re.sub(r"(-?\d+(?:\.\d+)?)(vmin|vh|vw|px)\b",
               lambda m: repr(float(m.group(1)) * {"vmin": vm, "vh": h, "vw": w, "px": 100}[m.group(2)] / 100), expr)
    x = x.replace("clamp(", "_clamp(")
    if not re.fullmatch(r"[\d\s.,()+*/-]*", re.sub(r"_clamp|min|max", "", x)):
        return None
    try:
        return eval(x, {"__builtins__": {}}, {"min": min, "max": max, "_clamp": lambda a, b, c: max(a, min(b, c))})
    except Exception:
        return None


def contrast(fg, bg):
    """WCAG contrast of two #rrggbb colours"""
    def lum(h):
        c = [int(h.lstrip("#")[i:i + 2], 16) / 255 for i in (0, 2, 4)]
        c = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
        return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]
    a, b = sorted((lum(fg), lum(bg)), reverse=True)
    return (a + 0.05) / (b + 0.05)


def rule_colours(selector):
    """(color, background) of the rule written for `selector` in the style files, var() followed to its #rrggbb"""
    text = "".join(re.sub(r"/\*.*?\*/", "", io.open(p, encoding="utf-8").read(), flags=re.S) for p in STYLE_FILES + [TOKENS])
    toks = dict(re.findall(r"(--[\w-]+)\s*:\s*(#[0-9a-fA-F]{6})\b", text))
    body = next((b for s, b in re.findall(r"([^{}]+)\{([^{}]*)\}", text) if s.strip() == selector), "")
    def val(prop):
        m = re.search(r"(?<![\w-])%s\s*:\s*([^;]+)" % prop, body)
        v = m.group(1).strip() if m else ""
        return toks.get(re.sub(r"^var\((--[\w-]+)\)$", r"\1", v), v)
    return val("color"), val("background")


def split_selectors(sel):
    """the selectors of a list, split at its top-level commas only (never inside :is() / :has())"""
    out, depth, cur = [], 0, ""
    for ch in sel:
        depth += (ch == "(") - (ch == ")")
        if ch == "," and depth == 0:
            out.append(" ".join(cur.split()))
            cur = ""
        else:
            cur += ch
    return out + [" ".join(cur.split())]


def layered_rules(path):
    """[(layer or None, selector, declarations)] - every style rule of a stylesheet, with the @layer block it is in"""
    text = re.sub(r"/\*.*?\*/", "", io.open(path, encoding="utf-8").read(), flags=re.S)
    out, stack, buf = [], [], ""
    for ch in text:
        if ch == "{":
            stack.append(" ".join(buf.split()))
            buf = ""
        elif ch == "}":
            if stack:
                sel = stack.pop()
                if buf.strip() and not sel.startswith("@") and not any(
                        s.startswith(("@keyframes", "@font-face", "@property")) for s in stack):
                    out.append((next((s.split()[1] for s in reversed(stack) if s.startswith("@layer ")), None), sel, buf.strip()))
            buf = ""
        elif ch == ";" and not stack:
            buf = ""
        else:
            buf += ch
    return out


def state_outside_its_layer():
    """[(file, layer, selector)] - a rule outside the state and motion layers that names a state class: a template
    selector could out-rank it, and the line the room is on would not show (IT M01 s08)"""
    return [(name, layer, s) for name in DECK_STYLES
            for layer, sel, _ in layered_rules(os.path.join(SKILL, "templates", name))
            for s in split_selectors(sel) if STATE_CLASS.search(s) and layer not in ("state", "motion")]


def position_paints():
    """[(file, selector)] - a position selector (first-child, nth-child ...) that paints a line, card or block: a
    background, a border colour, a shadow or a text colour. A table's head row, row labels and banding are its structure;
    a none / 0 value paints nothing; a selector that names a state class marks where we are now - all allowed"""
    bad = []
    for name in DECK_STYLES:
        for layer, sel, body in layered_rules(os.path.join(SKILL, "templates", name)):
            if not any(PAINT.match(d.split(":")[0].strip()) and not re.match(r"(none|0|transparent)\b", d.split(":", 1)[1].strip())
                       for d in body.split(";") if ":" in d):
                continue
            for s in split_selectors(sel):
                bare = re.sub(r":(?:has|not|is|where)\((?:[^()]|\([^()]*\))*\)", "", s)
                if not POSITION.search(bare) or STATE_CLASS.search(s) or s in HEADING_BY_POSITION:
                    continue
                if re.match(r"(td|th|tr)\b", re.split(r"[\s>+~]+", bare.strip())[-1]):
                    continue
                bad.append((name, s))
    return bad


def side_stripes(paths):
    """[(file, selector, declaration)] - a rule that gives an element a left edge unlike its other sides: a left border
    (or its colour) or an inset shadow with a sideways offset. A coloured stripe down one side of a card, callout or line
    reads as generated design (owner): a meaning or a state marks the whole element - its fill, outline, weight or words.
    A drawn arrow (a CSS triangle's coloured side) is allowed"""
    bad = []
    for path in paths:
        for layer, sel, body in layered_rules(path):
            if sel in (".lt-ba .bar i::after",):            # the slider's arrow head, a CSS triangle
                continue
            for d in body.split(";"):
                if ":" not in d:
                    continue
                prop, val = (x.strip().lower() for x in d.split(":", 1))
                if re.match(r"border-(left|inline-start)(-width|-color|-style)?$", prop) and \
                        not re.match(r"(0|none|transparent|inherit)\b", val):
                    bad.append((os.path.basename(path), sel, d.strip()))
                elif prop == "box-shadow" and re.search(r"\binset\s+(?!0[\s,]|0$)-?[\d.]+|inset\s+(min|max|calc)\(", val):
                    bad.append((os.path.basename(path), sel, d.strip()))
    return bad


# the plugin-wide stripe scan: every file that writes a style, wherever it writes it (a .css, a page, a script that emits
# CSS), task pages included
STRIPE_SKIP = ()
STRIPE_EXT = (".css", ".html", ".htm", ".py", ".js", ".mjs")


def _length_px(v):
    """a CSS length in px at 1280 x 800 (vmin = 8 px, em = 16 px), the largest one inside min()/max()/calc(); None if none"""
    found = [float(n) * {"px": 1, "em": 16, "rem": 16, "vmin": 8, "vh": 8, "vw": 12.8}[u]
             for n, u in re.findall(r"(-?\d*\.?\d+)(px|r?em|vmin|vh|vw)\b", v)]
    return max(found, key=abs) if found else None


def plugin_side_stripes():
    """[(file, line, text)] - anywhere in the plugin: a left border over 1 px, an inset shadow with a sideways offset, or
    a ::before / ::after bar pinned to the left edge (absolutely placed at left 0, top to bottom, under 9 px wide)"""
    bad, here = [], os.path.abspath(__file__)
    for root, dirs, files in os.walk(SKILLS):
        dirs[:] = [d for d in dirs if d not in STRIPE_SKIP and not d.startswith((".", "__"))]
        for name in files:
            path = os.path.join(root, name)
            if not name.endswith(STRIPE_EXT) or name.startswith("test_") or os.path.abspath(path) == here:
                continue
            text = io.open(path, encoding="utf-8", errors="replace").read()
            rel = os.path.relpath(path, SKILLS)
            for m in re.finditer(r"border-(?:left|inline-start)(?:-width)?\s*:\s*([^;}\"'\n]+)", text):
                px = _length_px(m.group(1))
                if px is not None and px > 1 and "transparent" not in m.group(1):
                    bad.append((rel, text.count("\n", 0, m.start()) + 1, m.group(0)[:80]))
            for m in re.finditer(r"box-shadow\s*:\s*([^;}\"'\n]+)", text):
                for part in m.group(1).split(","):
                    s = re.match(r"\s*inset\s+(\S+)", part)
                    if s and (_length_px(s.group(1)) or 0) != 0:
                        bad.append((rel, text.count("\n", 0, m.start()) + 1, m.group(0)[:80]))
            for m in re.finditer(r"::?(?:before|after)\s*\{([^}]*)\}", text):
                b = re.sub(r"\s+", "", m.group(1))
                w = re.search(r"(?<![-\w])width:([^;]+)", b)
                if ("position:absolute" in b and re.search(r"(?<![-\w])left:0(px)?[;}]?", b + ";")
                        and (("top:" in b and "bottom:" in b) or "height:100%" in b)
                        and w and (_length_px(w.group(1)) or 99) < 9):
                    bad.append((rel, text.count("\n", 0, m.start()) + 1, m.group(0)[:80]))
    return bad


def touch_floor_misses():
    """[(file, selector, value, px)] for every touch rule's min-height under 44 px at 1280x800 or 1024x768"""
    out = []
    for path in STYLE_FILES:
        text = re.sub(r"/\*.*?\*/", "", io.open(path, encoding="utf-8").read(), flags=re.S)
        for sel, body in re.findall(r"([^{}]+)\{([^{}]*)\}", text):
            if not TOUCH.search(sel):
                continue
            for val in re.findall(r"(?<![\w-])min-height\s*:\s*([^;]+)", body):
                for w, h in ((1280, 800), (1024, 768)):
                    px = css_px(val.strip(), w, h)
                    if px is not None and px < 44 - 0.01 and px > 0:
                        out.append((os.path.basename(path), sel.strip()[-60:], val.strip(), round(px, 1)))
    return out


def history_part(tmp):
    """2.150.3 - a file that is an earlier version of the factory's own is the factory's, not a hand edit (the IT test rebuild:
    n2d.js flagged as edited in the module until `install --update` was run by hand); a real hand edit is still CHANGED"""
    import contextlib
    import hashlib
    print("\n-- an earlier factory version is OUTDATED, a hand edit is CHANGED")
    sys.path.insert(0, HERE)
    sys.path.insert(0, os.path.join(SKILLS, "course-factory", "compile", "scripts"))
    import design_system as ds
    hist = ds.read_history()
    now = {i["name"]: ds.sha(i["src"]) for i in ds.load_list()["files"]}
    behind = [n for n, h in now.items() if h not in hist.get(n, ())]
    check("design-system-history.json holds the current version of every design file (after changing one: "
          "python design_system.py history)", not behind, behind)
    check("... and for the files that changed in the past, earlier versions too",
          sum(len(v) for v in hist.values()) > len(now), sum(len(v) for v in hist.values()))
    old_hist = ds.HISTORY
    try:
        mod = os.path.join(tmp, "h", "modules", "m1")
        os.makedirs(mod)
        with contextlib.redirect_stdout(io.StringIO()):
            ds.install(mod)
        rp = ds.record_path(mod, ds.load_list())
        os.remove(rp)                                           # no record: a copied course, or a file the record never knew
        old = b"/* an older n2d, as the factory shipped it */\nvar N2D = 1;\n"
        hp = os.path.join(tmp, "h", "history.json")
        io.open(hp, "w", encoding="utf-8").write(json.dumps({"files": {"n2d.js": [hashlib.sha256(old).hexdigest()]}}))
        ds.HISTORY = hp
        n2d = os.path.join(mod, "assets", "n2d.js")
        open(n2d, "wb").write(old)
        row = {r["file"]: r["state"] for r in ds.states(mod)}
        check("n2d.js that is an earlier factory version, with no record: OUTDATED", row["n2d.js"] == "OUTDATED", row)
        open(n2d, "wb").write(old.replace(b"\n", b"\r\n"))
        check("... also with Windows line ends", {r["file"]: r["state"] for r in ds.states(mod)}["n2d.js"] == "OUTDATED")
        open(n2d, "wb").write(old + b"var mine = 2;\n")
        check("a hand edit of it (no factory version matches) is still CHANGED",
              {r["file"]: r["state"] for r in ds.states(mod)}["n2d.js"] == "CHANGED")
        open(n2d, "wb").write(old)
        import compile_module as cm
        code, said = cm.ensure_design(mod)
        check("ensure_design (every build) updates it by itself and says so in one line",
              code == 0 and "n2d.js (older version)" in said and "\n" not in said.strip()
              and ds.sha(n2d) == ds.sha(ds.load_list()["files"][[i["name"] for i in ds.load_list()["files"]].index("n2d.js")]["src"]), said)
        open(n2d, "wb").write(old + b"var mine = 2;\n")
        code, said = cm.ensure_design(mod)
        check("... and still stops on the hand edit, naming it, changing nothing",
              code == 2 and "n2d.js" in said and open(n2d, "rb").read().endswith(b"var mine = 2;\n"), said)
    finally:
        ds.HISTORY = old_hist


def main():
    tmp = tempfile.mkdtemp(prefix="ds_")
    try:
        print("-- install puts every file in place, identical")
        m = os.path.join(tmp, "course", "modules", "m1")
        os.makedirs(m)
        code, out = tool("install", m, "--start-deck")
        check("install exits 0 on a new module", code == 0, out)
        code, st = states(m)
        check("check says every file is identical", code == 0 and set(st.values()) == {"OK"}, st)
        check("all %d listed files were copied" % len(SPEC["files"]), len(st) == len(SPEC["files"]), st)
        check("the starter deck was written", os.path.exists(os.path.join(m, "module.html")))
        rec = json.load(io.open(os.path.join(tmp, "course", "working_claude", "modules", "m1", "design_system.json"), encoding="utf-8"))
        check("the record holds a fingerprint for every file", len(rec["files"]) == len(SPEC["files"]), rec)
        check("the record is kept with the factory's own files, not inside the module folder (L44)",
              not os.path.exists(os.path.join(m, "_factory")))

        history_part(tmp)

        print("\n-- the check catches every way a copy stops being the factory's")
        css = os.path.join(m, "assets", "gb_compose.css")
        with open(css, "ab") as f:
            f.write(b"\n.my-own{color:red}\n")
        code, st = states(m)
        check("one added line is reported as CHANGED", code == 1 and st["gb_compose.css"] == "CHANGED", st)
        os.remove(os.path.join(m, "assets", "gb_deck.js"))
        code, st = states(m)
        check("a deleted engine is reported as MISSING", st.get("gb_deck.js") == "MISSING", st)
        sys.path.insert(0, os.path.join(SKILLS, "course-factory", "scripts"))
        import design_choices
        shutil.copyfile(os.path.join(SKILLS, "course-module-ux", "assets", "gb_deck.js"), os.path.join(m, "assets", "gb_deck.js"))
        stp = os.path.join(tmp, "course", "working_claude", "STANDARDS.md")
        design_choices.add(os.path.join(tmp, "course"), "shared-design", "Module 1 keeps its own red accent", "I want red here", "it will not match the others")
        code, st = states(m)
        check("L26: a shared file the operator chose to change, after hearing the risk, is CHOSEN - and the check passes",
              code == 0 and st["gb_compose.css"] == "CHOSEN", st)
        os.remove(stp)
        os.remove(os.path.join(m, "assets", "gb_deck.js"))

        print("\n-- an existing module is never overwritten without being asked")
        code, out = tool("install", m)
        check("install refuses to replace a differing file", code == 1 and "--update" in out, out)
        check("... and the edited file was left exactly as it was",
              b".my-own" in open(css, "rb").read())
        check("... while the missing file was still put back",
              os.path.exists(os.path.join(m, "assets", "gb_deck.js")))
        deck = os.path.join(m, "module.html")
        with open(deck, "ab") as f:
            f.write(b"<!-- my work -->")
        code, out = tool("install", m, "--update", "--start-deck")
        check("--update restores the factory's file", states(m)[1]["gb_compose.css"] == "OK", out)
        check("--start-deck never overwrites a module's own deck",
              b"<!-- my work -->" in open(deck, "rb").read())

        print("\n-- a copy the factory has since improved is OUTDATED, not CHANGED")
        recp = os.path.join(tmp, "course", "working_claude", "modules", "m1", "design_system.json")
        rec = json.load(io.open(recp, encoding="utf-8"))
        old = b"/* an older factory version */\n"
        tok = os.path.join(m, "assets", "gb_tokens.css")
        open(tok, "wb").write(old)
        import hashlib
        rec["files"]["gb_tokens.css"] = hashlib.sha256(old).hexdigest()
        io.open(recp, "w", encoding="utf-8").write(json.dumps(rec))
        check("an untouched older copy reads OUTDATED", states(m)[1]["gb_tokens.css"] == "OUTDATED")

        print("\n-- the Android project is a publish target, never a workspace (L21)")
        a = os.path.join(tmp, "AndroidStudioProjects", "NOVIKONTASTraining", "m1")
        os.makedirs(a)
        code, out = tool("install", a)
        check("install refuses a folder inside the Android project",
              code == 2 and not os.path.exists(os.path.join(a, "assets")), out)

        a2 = os.path.join(tmp, "AndroidStudioProjects", "NOVIKONTASTraining", "new_module")
        code, out = tool("install", a2)
        check("... and a folder that does not exist yet inside it is not made either",
              code == 2 and not os.path.exists(a2), out)

        print("\n-- a new module has no folder yet: install makes it (finding 8)")
        newm = os.path.join(tmp, "course", "modules", "m9")
        code, out = tool("install", newm)
        code2, st = states(newm)
        check("install makes a module folder that does not exist yet, and sets it up",
              code == 0 and "Made the module folder" in out and code2 == 0 and set(st.values()) == {"OK"}, out)
        afile = os.path.join(tmp, "course", "modules", "afile")
        io.open(afile, "w").write("x")
        code, out = tool("install", afile)
        check("a path that is a file is refused, not replaced", code == 2 and os.path.isfile(afile), out)

        print("\n-- the factory's own files pass its own strict look check (2.11.2)")
        fresh = os.path.join(tmp, "course", "modules", "m2")
        os.makedirs(fresh)
        tool("install", fresh)
        p = subprocess.run([sys.executable, os.path.join(HERE, "audit_ui.py"), "--strict", fresh],
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        check("audit_ui.py --strict finds no defect in a freshly set-up module",
              p.returncode == 0 and "0 defects" in p.stdout, p.stdout[-600:])

        print("\n-- a class the page's own scripts query is a hook, not an unstyled class (C15: .dial-val)")
        hk = os.path.join(tmp, "hooks")
        os.makedirs(hk)
        io.open(os.path.join(hk, "s.css"), "w", encoding="utf-8").write(".dial-read{margin:0}")
        io.open(os.path.join(hk, "engine.js"), "w", encoding="utf-8").write(
            "var out = $('.dial-val', el); var t = el.querySelector('.dial-track .x'); fetch('data.json');\n"
            "// el.querySelector('.in-a-comment')\nif (el.classList.contains('was-seen')) {}")

        def page_for(script, name, extra=""):
            body = ('<div class="dial-read"><b class="dial-val">-</b><i class="dial-track"></i><u class="x"></u>'
                    '<s class="was-seen"></s>%s</div>' % extra)
            io.open(os.path.join(hk, name), "w", encoding="utf-8").write(
                '<!DOCTYPE html><html><head><link rel="stylesheet" href="s.css">%s</head><body>%s</body></html>' % (script, body))
            return subprocess.run([sys.executable, os.path.join(HERE, "audit_ui.py"), os.path.join(hk, name)],
                                  capture_output=True, text=True, encoding="utf-8", errors="replace")
        p = page_for('<script src="engine.js"></script>', "with_engine.html")
        check("classes a linked engine queries are hooks: no DEFECT on .dial-val .dial-track .x .was-seen",
              p.returncode == 0 and "DEFECT" not in p.stdout and ".dial-val" in p.stdout and "script" in p.stdout, p.stdout[-500:])
        p = page_for("", "no_engine.html")
        check("the same page without the engine is still a DEFECT naming those classes",
              p.returncode == 1 and "DEFECT" in p.stdout and ".dial-val" in p.stdout, p.stdout[-500:])
        p = page_for('<script src="engine.js"></script>', "with_engine2.html", '<s class="in-a-comment"></s>')
        check("a selector in a comment is not a query, and a file name ('data.json') is not a class: only .in-a-comment is a DEFECT",
              p.returncode == 1 and "DEFECT" in p.stdout and ".in-a-comment" in p.stdout.split("DEFECT")[1].split("note")[0]
              and ".dial-val" not in p.stdout.split("DEFECT")[1].split("note")[0] and "json" not in p.stdout, p.stdout[-500:])
        p = page_for("<script>document.querySelector('.in-a-comment'); $('.dial-val'); $('.dial-track'); $('.x'); el.classList.contains('was-seen')</script>",
                     "inline.html", '<s class="in-a-comment"></s>')
        check("an inline script counts too", p.returncode == 0 and "DEFECT" not in p.stdout, p.stdout[-500:])

        print("\n-- the install record never ships to a tablet")
        sys.path.insert(0, os.path.join(SKILLS, "course-tablet-publisher", "scripts"))
        import gates
        plat = gates.load_platform()
        repo = os.path.join(tmp, "repo")
        trainee = plat["asset_roots"]["trainee"]
        rec_path = os.path.join(repo, trainee, "courses", "x", "modules", "m1", "_factory", "design_system.json")
        css_path = os.path.join(repo, trainee, "courses", "x", "modules", "m1", "assets", "gb_tokens.css")
        check("the publisher sorts _factory/design_system.json as INTERNAL",
              gates.classify(repo, plat, rec_path) == "INTERNAL", gates.classify(repo, plat, rec_path))
        check("... while the copied style files still ship to the trainee",
              gates.classify(repo, plat, css_path) == "TRAINEE", gates.classify(repo, plat, css_path))

        print("\n-- the vocabulary is complete, and invents nothing")
        vocab = io.open(VOCAB, encoding="utf-8").read()
        ticked = " ".join(re.findall(r"`([^`]+)`", vocab))
        named = set(re.findall(r"[A-Za-z][\w-]*", ticked))
        for path in STYLE_FILES:
            missing = sorted(c for c in css_classes(path) if c not in named)
            check("every class in %s is in the vocabulary" % os.path.basename(path), not missing, missing)
        defined = set().union(*[css_classes(p) for p in STYLE_FILES])
        api = re.sub(r"\b[A-Z]\w*\.\w+", "", ticked)   # GBDeck.init is an engine call, not a class
        dotted = set(re.findall(r"\.([a-z][\w-]*)", api)) - {"css", "js", "html", "json", "md", "svg", "py", "ttf", "txt", "png"}
        invented = sorted(dotted - defined)
        check("no class in the vocabulary is invented", not invented, invented)
        toks = set(re.findall(r"(--[a-z][\w-]*)\s*:", io.open(TOKENS, encoding="utf-8").read()))
        vt = set(re.findall(r"--[a-z][\w-]*", ticked)) - {"--start-deck", "--update", "--json"}
        check("every token is in the vocabulary", not (toks - vt), sorted(toks - vt))
        check("no token in the vocabulary is invented", not (vt - toks), sorted(vt - toks))
        for item in SPEC["files"]:
            check("the vocabulary names %s" % item["name"], item["name"] in vocab)

        print("\n-- a touch target is 44 px at every delivery size (2.60.0)")
        low = touch_floor_misses()
        check("every min-height on a tap line, a step or a button in the style files is >= 44 px at 1280x800 and 1024x768 "
              "(min(5.4vmin,44px) was 41 px at 768 px)", not low, low)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    print("\n-- the brandbook's grounds and the template bodies")
    lay = io.open(os.path.join(SKILL, "templates", "gb_layouts.css"), encoding="utf-8").read()
    tok = io.open(TOKENS, encoding="utf-8").read()
    bodies = lay.split("THE BODIES")[1]
    steps = io.open(os.path.join(SKILLS, "course-module-ux", "assets", "gb_steps.js"), encoding="utf-8").read()
    check("a dark slide and a photograph stand on Navy, never Pitch Black",
          "--lt-deep:#0A2463" in tok and ".slide[data-template].photo{background:#0A2463}" in lay and "background:#011111" not in lay)
    check("the NA pattern only behind opening, task, check and summary slides and the start screen",
          lay.count('url("na_pattern_on_') == 3 and "na_pattern" not in bodies)
    check("no template body is tied to one slide's stop number (data-at=\"N\"): a stop is named by the slide's own marks",
          'data-at="' not in lay and "#p" not in re.sub(r"#[0-9a-fA-F]{3,8}\b", "", bodies))
    check("no flat-drawing motion left in the template bodies - a picture box is a live scene, a render or a photograph",
          not re.search(r"\.lt-show\s*>\s*svg|\.lt-show \.(gas|wave|fan|air|flow|wheel)\b", lay))
    fg, bg = rule_colours(".lt-why .stamp"), "#FFFFFF"
    fg = fg[0]
    check("the True / False verdict is plain words, not a pill: no background, its red on white at least 4.5:1",
          fg.startswith("#") and contrast(fg, bg) >= 4.5 and not rule_colours(".lt-why .stamp")[1],
          (fg, round(contrast(fg, bg), 2) if fg.startswith("#") else None))
    check("gb_steps.js finds a slide by its marks, not by its id",
          "getElementById" not in steps and "[data-stop]" in steps and "data-stops" in steps)
    body = json.load(io.open(os.path.join(SKILLS, "course-module-ux", "measure", "knowledge", "floor.json"),
                             encoding="utf-8"))["body_text"]
    fs = {k: re.search(r"--%s:([^;]+);" % k, tok).group(1) for k in ("lt-fs", "lt-fs-lead")}
    at = {(k, v): css_px(fs[k], *map(int, v.split("x"))) for k in fs for v in body["at"]}
    check("a slide's body text is at least floor.json body_text (%g px) at %s" % (body["min_px"], ", ".join(body["at"])),
          all(px is not None and px >= body["min_px"] for px in at.values()), at)
    node = shutil.which("node")
    if node:
        r = subprocess.run([node, "-e", "new Function(require('fs').readFileSync(process.argv[1],'utf8'))",
                            os.path.join(SKILLS, "course-module-ux", "assets", "gb_steps.js")], capture_output=True, text=True)
        check("gb_steps.js is valid JavaScript", r.returncode == 0, r.stderr[-300:])

    print("\n-- the cascade: every rule in a layer, where we are now always on top, nothing marked by its place")
    for name in DECK_STYLES:
        raw = re.sub(r"/\*.*?\*/", "", io.open(os.path.join(SKILL, "templates", name), encoding="utf-8").read(), flags=re.S)
        check("%s declares the layer order before any rule, and has no !important" % name,
              raw.lstrip().startswith(LAYER_ORDER) and "!important" not in raw, raw.lstrip()[:120])
        loose = [s for layer, s, _ in layered_rules(os.path.join(SKILL, "templates", name)) if layer is None]
        check("%s: every rule is in a layer" % name, not loose, loose[:5])
    out = state_outside_its_layer()
    check("no rule outside the state layer names a state class (.cur .lit .on .open .picked .hot .low .done .active, "
          "[data-last] [data-reveal] [data-running] [data-at], aria-pressed): no template can out-rank where we are now",
          not out, out[:8])
    pos = position_paints()
    check("no position selector paints a line, card or block - only a table's rows and cells (the heading lines named in "
          "HEADING_BY_POSITION wait for a class from the compiler)", not pos, pos[:8])
    stripes = side_stripes(sorted(os.path.join(SKILL, "templates", n) for n in os.listdir(os.path.join(SKILL, "templates"))
                                  if n.endswith(".css")))
    check("no stripe down one side: no rule in the style files gives an element a left border or a sideways inset "
          "shadow - a state or a meaning marks the whole element", not stripes, stripes[:8])
    wide = plugin_side_stripes()
    check("no stripe down one side anywhere in the plugin - css, pages and the styles scripts write (left border over "
          "1 px, sideways inset shadow, a thin bar at the left edge)",
          not wide, wide[:10])
    rows = [(s, d) for layer, sel, d in layered_rules(os.path.join(SKILL, "templates", "gb_compose.css")) if layer == "state"
            for s in split_selectors(sel) if "ol.lt-work li" in s]
    flat = lambda d: all(re.search(p, d) for p in (r"background:\s*none", r"border:\s*0", r"box-shadow:\s*none", r"border-bottom:\s*1px"))
    plain = [s for s, d in rows if flat(d) and ".cur" not in s and ".you" not in s]
    lit = [s for s, d in rows if ".cur" in s and re.search(r"border-bottom:\s*2px", d)]
    check("step rows beside a figure are a flat list: no fill, no frame, no shadow, one hairline under each row - at every stop, "
          "light and dark - and the row now is shown by a heavier rule and weight (its letter stays)",
          len(plain) >= 2 and len(lit) >= 2 and any(".dark" in s for s in plain) and any(":not(.dark)" in s for s in plain)
          and not any("display:none" in d for s, d in rows), (plain, lit))
    check("the patch file is gone: the design system ships the four layered deck stylesheets",
          not any(f["name"] == "gb_upgrade.css" for f in SPEC["files"])
          and all(any(f["name"] == n for f in SPEC["files"]) for n in DECK_STYLES))

    print("\n" + "=" * 72)
    print("%d passed, %d failed" % (len(PASS), len(FAIL)))
    if FAIL:
        return 1
    print("\nThe style files are copied byte for byte, an edited or missing copy is caught, a\n"
          "module is never overwritten unasked, and the vocabulary names everything they hold.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
