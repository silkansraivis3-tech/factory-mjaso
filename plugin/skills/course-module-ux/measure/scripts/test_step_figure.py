"""A slide of stops (data-k lines) with a stepping figure: each Next moves the figure to the step whose line is now lit.
Run: python test_step_figure.py. Before the fix, a points slide kept the figure at step 0 through every line and played
its steps only after the last one (IGF M01 s10: the lit line changed, the picture never did)."""
import os, sys, tempfile
from playwright.sync_api import sync_playwright

ASSETS = os.environ.get("GB_ASSETS") or os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "assets"))
PAGE = """<!doctype html><meta charset=utf-8><body>
<section class="slide" id="s1"><ul>%s</ul><div data-kit id="host"></div></section>
<script>
var steps = %s, log = [];
document.getElementById('host').__kit = { spec: { steps: steps }, n: 0, go: function (n) { this.n = n; log.push(n); }, steps: function () { return steps.length; } };
</script><script src="file:///%s/gb_steps.js"></script>"""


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


fails = 0
for name, args in {
    "points slide, one step per line": (4, '[{"line":1},{"line":2},{"line":3},{"line":4}]', [1, 2, 3, 4]),
    "two steps on one line": (3, '[{"line":1},{"line":2},{"line":2},{"line":3}]', [1, 3, 4]),
    "steps name no line: figure keeps its own Next": (3, '[{},{}]', [0, 0, 0]),
}.items():
    ok, got = run(*args)
    print("ok  " if ok else "FAIL", name, got)
    fails += not ok
print("%d failed" % fails)
sys.exit(1 if fails else 0)
