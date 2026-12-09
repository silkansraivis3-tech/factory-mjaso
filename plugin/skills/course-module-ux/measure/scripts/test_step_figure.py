"""A slide of stops (data-k lines) with a stepping figure: each Next moves the figure to the step whose line is now lit.
Run: python test_step_figure.py. Before the fix, a points slide kept the figure at step 0 through every line and played
its steps only after the last one (IGF M01 s10: the lit line changed, the picture never did)."""
import json, os, sys, tempfile
from playwright.sync_api import sync_playwright

ASSETS = os.environ.get("GB_ASSETS") or os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "assets"))
PAGE = """<!doctype html><meta charset=utf-8><body>
<section class="slide" id="s1"><ul>%s</ul><div data-kit id="host"></div></section>
<script>
var steps = %s, log = [];
document.getElementById('host').__kit = { spec: { steps: steps }, n: 0, go: function (n) { this.n = n; log.push(n); }, steps: function () { return steps.length; } };
</script><script src="file:///%s/gb_deck.js"></script>"""


def run(lines, steps, want):
    li = "".join('<li data-k="%d">line %d</li>' % (i, i + 1) for i in range(lines))
    path = os.path.join(tempfile.mkdtemp(), "t.html")
    open(path, "w", encoding="utf8").write(PAGE % (li, steps, ASSETS.replace("\\", "/")))
    with sync_playwright() as p:
        b = p.chromium.launch(); pg = b.new_page()
        pg.goto("file:///" + path.replace("\\", "/"))
        pg.evaluate("GB_HOOKS.s1.enter()")
        got = [pg.evaluate("document.getElementById('host').__kit.n")]
        for _ in range(lines - 1):
            pg.evaluate("GB_HOOKS.s1.step(1)")
            got.append(pg.evaluate("document.getElementById('host').__kit.n"))
        b.close()
    return got == want, got


# a custom figure: its own GB_HOOKS step, declared steps; the deck walks the lines (SCMA M02 s08 stood still)
CUSTOM = """<!doctype html><meta charset=utf-8><body>
<section class="slide" id="s1"><ul>%s</ul><div class="fill fig custom-fig" data-custom-fig>
<script type="application/json" data-custom-steps>%s</script>
<script>var n = 0, N = %d; window.GB_HOOKS = window.GB_HOOKS || {};
GB_HOOKS.s1 = { enter: function () { n = 0; }, leave: function () {},
  step: function (d) { if (d > 0 && n < N) { n++; return true; } if (d < 0 && n > 0) { n--; return true; } return false; } };</script>
</div></section><script src="file:///%s/gb_deck.js"></script>"""


def run_custom(lines, steps, want, back=0):
    li = "".join('<li data-k="%d">line %d</li>' % (i, i + 1) for i in range(lines))
    path = os.path.join(tempfile.mkdtemp(), "t.html")
    open(path, "w", encoding="utf8").write(CUSTOM % (li, steps, len(json.loads(steps)), ASSETS.replace("\\", "/")))
    with sync_playwright() as p:
        b = p.chromium.launch(); pg = b.new_page()
        pg.goto("file:///" + path.replace("\\", "/"))
        pg.evaluate("GB_HOOKS.s1.enter()")
        got = [pg.evaluate("n")]
        for d in [1] * (lines - 1) + [-1] * back:
            pg.evaluate("GB_HOOKS.s1.step(%d)" % d)
            got.append(pg.evaluate("n"))
        b.close()
    return got == want, got


def run_own_parts():
    """a custom figure lighting its own data-k groups (SCMA M02 s13): they are its steps, not the slide's stops - the
    deck neither counts them as stops nor dims them; before the fix groups 1 and 2 never showed at full ink"""
    li = "".join('<li data-k="%d">line %d</li>' % (i, i + 1) for i in range(3))
    path = os.path.join(tempfile.mkdtemp(), "t.html")
    css = os.path.abspath(os.path.join(ASSETS, "..", "..", "course-module-ui", "templates", "deck.css")).replace("\\", "/")
    page = CUSTOM.replace("<ul>", '<link rel="stylesheet" href="file:///%s"><ul>' % css.replace("%", "%%"), 1).replace(
        '<script type="application/json"', '<svg>%s</svg><script type="application/json"' % "".join(
            '<g data-k="%d"><text y="20">part %d</text></g>' % (k, k) for k in (1, 2, 3)), 1)
    open(path, "w", encoding="utf8").write(page % (li, '[{"line":1},{"line":2},{"line":3}]', 3, ASSETS.replace("\\", "/")))
    with sync_playwright() as p:
        b = p.chromium.launch(); pg = b.new_page()
        pg.goto("file:///" + path.replace("\\", "/"))
        pg.evaluate("GB_HOOKS.s1.enter()")
        seen, more = [], None
        for _ in range(3):
            seen.append(pg.evaluate("""[n, [].map.call(document.querySelectorAll('svg [data-k]'), function (g) {
                return (g.getAttribute('class') || '') + getComputedStyle(g).opacity; }).join(' ')]"""))
            more = pg.evaluate("GB_HOOKS.s1.step(1)")
        b.close()
    want = [[1, "1 1 1"], [2, "1 1 1"], [3, "1 1 1"]]
    return seen == want and more is False, [seen, more]


fails = 0
ok, got = run_own_parts()
print("ok  " if ok else "FAIL", "custom figure's own data-k parts are its steps, not the slide's stops", got)
fails += not ok
for name, args in {
    "points slide, one step per line": (4, '[{"line":1},{"line":2},{"line":3},{"line":4}]', [1, 2, 3, 4]),
    "two steps on one line": (3, '[{"line":1},{"line":2},{"line":2},{"line":3}]', [1, 3, 4]),
    "steps name no line: figure keeps its own Next": (3, '[{},{}]', [0, 0, 0]),
}.items():
    ok, got = run(*args)
    print("ok  " if ok else "FAIL", name, got)
    fails += not ok
for name, args in {
    "custom figure follows the lit line, reveal on the last stop":
        (5, '[{"line":1},{"line":2},{"line":3},{"line":4,"reveal":true}]', [1, 2, 3, 3, 4]),
    "custom figure steps back with the lines": (3, '[{"line":1},{"line":2},{"line":3}]', [1, 2, 3, 2, 1], 2),
    "custom figure naming no line: one step per stop, all on the last": (3, '[{},{},{},{}]', [0, 1, 4]),
}.items():
    ok, got = run_custom(*args)
    print("ok  " if ok else "FAIL", name, got)
    fails += not ok
print("%d failed" % fails)
sys.exit(1 if fails else 0)
