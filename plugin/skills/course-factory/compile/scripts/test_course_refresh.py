# -*- coding: utf-8 -*-
"""test_course_refresh - the step list, the argument handling, two modules at a time, the findings by kind. Runs nothing real.

    python test_course_refresh.py
"""
from __future__ import annotations

import contextlib
import io
import os
import sys
import tempfile
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "..", "scripts"))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
import course_refresh as r  # noqa: E402

FAILS = []


def check(name, ok, detail=""):
    if not ok:
        FAILS.append(name)
    print(("  ok    " if ok else "  FAIL  ") + name + (("  -> " + str(detail)[:600]) if detail and not ok else ""))


def run_main(argv):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = r.main(argv)
    return code, out.getvalue()


PACKAGE = """Course folder: C:\\c
  3 module(s)

4 thing(s) to fix before it goes into the classroom:
  - module01/presentation/index.html shows pictures but does not load the picture viewer (gb_deck.js) - every picture opens
  - module02/presentation/index.html shows pictures but does not load the picture viewer (gb_deck.js) - every picture opens
  - module03/tasks/q07.html uses ../assets/x.png, which is not there
  - module03/tasks/q08.html uses ../assets/y.png, which is not there

Worth a look (does not stop it):
  - module01/assets/a.jpg has no photo-rights note (3 photos)
"""

with tempfile.TemporaryDirectory() as tmp:
    course = os.path.join(tmp, "course")
    for d in ("module01", "module02", "module10", "modulex", "notes"):
        os.makedirs(os.path.join(course, "modules", d))
    os.makedirs(os.path.join(course, "working_claude"))
    io.open(os.path.join(course, "modules", "module03"), "w").write("a file, not a folder")

    check("the modules are the moduleNN folders, in number order", r.module_numbers(course) == [1, 2, 10], r.module_numbers(course))

    steps = r.plan(course)
    check("one entry per module, then the package check", [n for n, _ in steps] == [1, 2, 10, None], [n for n, _ in steps])
    label1 = [(l, a) for l, a in steps[0][1]]
    check("a module: design install first, then the task pages", [l for l, _ in label1] == ["design install", "task pages"], label1)
    inst, comp = label1[0][1], label1[1][1]
    check("design_system.py install <module folder> --update", inst[2].endswith("design_system.py") and inst[3] == "install"
          and inst[4] == os.path.join(course, "modules", "module01") and inst[-1] == "--update", inst)
    check("compile_module.py <course> --module N --only tasks --force", comp[2].endswith("compile_module.py") and comp[3] == course
          and comp[4:] == ["--module", "1", "--only", "tasks", "--force"], comp)
    check("module 10 is --module 10 and folder module10", steps[2][1][1][1][4:6] == ["--module", "10"]
          and steps[2][1][0][1][4].endswith("module10"), steps[2])
    check("no deck, words, claims or pictures: only --only tasks, nothing else compiled",
          all("--only" in a and a[a.index("--only") + 1] == "tasks" for _, s in steps[:-1] for l, a in s if l == "task pages"))
    check("the last step is check_course_package.py <course>", steps[-1][1][0][1][2].endswith("check_course_package.py")
          and steps[-1][1][0][1][3] == course)
    check("the script files named are there", all(os.path.isfile(p) for p in (r.DESIGN_SYSTEM, r.COMPILE_MODULE, r.CHECK_PACKAGE)),
          (r.DESIGN_SYSTEM, r.COMPILE_MODULE, r.CHECK_PACKAGE))

    # arguments
    calls = []
    real_run = r._run
    r._run = lambda argv: calls.append(argv) or (0, "")
    try:
        code, out = run_main([os.path.join(tmp, "nope")])
        check("a course that is not a folder: refused, nothing run", code == 2 and not calls and "not an existing folder" in out, (code, out))
        code, out = run_main(["cda6a1e"])
        check("a commit given as the course: refused, nothing run", code == 2 and not calls, (code, out))
        os.makedirs(os.path.join(tmp, "empty"))
        code, out = run_main([os.path.join(tmp, "empty")])
        check("a folder with no module folders: refused, nothing run", code == 2 and not calls and "no module folder" in out, (code, out))
        code, out = run_main([course, "--dry-run"])
        check("--dry-run lists the steps and runs none", code == 0 and not calls and out.count("design install") == 3
              and out.count("task pages") == 3 and out.count("package check") == 1, (code, out))
        code, out = run_main([os.path.join(course, "working_claude"), "--dry-run"])
        check("the working_claude folder given: the course above it", code == 0 and "module 01" in out, (code, out))
    finally:
        r._run = real_run

    # a module stops at its first failing step
    seen = []
    r._run = lambda argv: seen.append(argv[2]) or ((1, "boom\nlast line") if argv[2].endswith("design_system.py") else (0, ""))
    try:
        n, bad = r.refresh_module(1, steps[0][1])
        check("a failed design install: the task pages are not built, the failure says what and why",
              n == 1 and "design install exit 1" in bad and "last line" in bad and len(seen) == 1, (bad, seen))
    finally:
        r._run = real_run

    # the whole run: every step once, at most two modules at a time, the package check last, the findings by kind
    log, live, peak, lock = [], [0], [0], threading.Lock()

    def fake(argv):
        script = os.path.basename(argv[2])
        if script == "check_course_package.py":
            log.append(("package", None))
            return 1, PACKAGE
        mod = argv[4] if script == "design_system.py" else argv[5]
        with lock:
            live[0] += 1
            peak[0] = max(peak[0], live[0])
        time.sleep(0.05)
        with lock:
            live[0] -= 1
        log.append((script, os.path.basename(mod) if script == "design_system.py" else mod))
        return 0, ""
    r._run = fake
    try:
        code, out = run_main([course])
    finally:
        r._run = real_run
    check("every step ran once", len(log) == 7 and log[-1] == ("package", None), log)
    check("a module's install ran before its task pages",
          all(log.index(("design_system.py", "module%02d" % n)) < log.index(("compile_module.py", str(n))) for n in (1, 2, 10)), log)
    check("two modules at a time, no more", peak[0] == 2, peak)
    check("the package findings are counted by kind", "package check: 4 finding(s) to fix, 1 note(s)" in out
          and "2  <file> shows pictures but does not load the picture viewer" in out and "2  <file> uses <file>, which is not there" in out, out)
    check("a package with findings left is exit 1", code == 1, code)

    check("kind_of: numbers and paths do not split a kind", r.kind_of("  - module03/tasks/q07.html uses ../assets/x.png, which is not there")
          == r.kind_of("  - module04/tasks/q99.html uses ../assets/z.png, which is not there"))
    p, n = r.findings(PACKAGE)
    check("findings(): the problems and the notes apart", len(p) == 4 and len(n) == 1, (p, n))
    check("a Ready answer has none", r.findings("Ready: the classroom takes this folder as it is.") == ([], []))

src = io.open(os.path.join(HERE, "course_refresh.py"), encoding="utf-8").read()
check("course_refresh.py rebuilds the task pages only", '"--only", "tasks"' in src and '"--only", "deck"' not in src)

print("\n%d failed" % len(FAILS) if FAILS else "\nall passed")
sys.exit(1 if FAILS else 0)
