# -*- coding: utf-8 -*-
"""test_factory_freeze - the pin, the dirty-tree stop, the stamp in every build record, the queue, the stale list.

    python test_factory_freeze.py
"""
from __future__ import annotations

import io
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "..", "scripts"))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
import factory_freeze as f  # noqa: E402

FAILS = []


def check(name, ok, detail=""):
    if not ok:
        FAILS.append(name)
    print(("  ok    " if ok else "  FAIL  ") + name + (("  -> " + str(detail)[:600]) if detail and not ok else ""))


def git(cwd, *a):
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false"] + list(a), cwd=cwd,
                   capture_output=True, check=True)


with tempfile.TemporaryDirectory() as tmp:
    repo = os.path.join(tmp, "factory")
    os.makedirs(os.path.join(repo, "plugin"))
    git(repo, "init", "-q")
    io.open(os.path.join(repo, "plugin", "a.py"), "w").write("x = 1\n")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "one")
    c1, d1 = f.factory_state(repo)
    check("clean tree: a commit, not dirty", bool(c1) and not d1, (c1, d1))
    io.open(os.path.join(repo, "plugin", "a.py"), "w").write("x = 2\n")
    check("an edited file is dirty", f.factory_state(repo)[1])
    git(repo, "commit", "-q", "-am", "two")
    io.open(os.path.join(repo, "plugin", "new.py"), "w").write("y = 1\n")
    check("a new file is dirty", f.factory_state(repo)[1])
    os.remove(os.path.join(repo, "plugin", "new.py"))
    c2, d2 = f.factory_state(repo)

    course = os.path.join(tmp, "course")
    os.makedirs(os.path.join(course, "working_claude", "_build"))
    ok, msg, rec = f.gate(course, state=(c1, False))
    check("first build on a clean tree pins and runs", ok and f.read_pin(course)["commit"] == c1)
    ok, msg, rec = f.gate(course, state=(c1, False))
    check("same commit, clean: runs", ok and not rec["dirty"])
    ok, msg, rec = f.gate(course, state=(c1, True))
    check("a dirty tree stops the build", not ok and "not committed" in msg, msg)
    check("the stop names the way out", "--factory-change" in msg)
    ok, msg, rec = f.gate(course, "band layout threshold", state=(c1, True))
    check("--factory-change lets a dirty build run", ok)
    check("the record says dirty and why", rec["dirty"] is True and rec["change"] == "band layout threshold", rec)
    check("the stamp says DIRTY", "DIRTY" in f.stamp(rec["commit"], rec["dirty"], rec["change"]) and "band layout" in
          f.stamp(rec["commit"], rec["dirty"], rec["change"]))
    check("a clean stamp does not say DIRTY", "DIRTY" not in f.stamp(c1, False))
    ok, msg, rec = f.gate(course, state=(c2, False))
    check("another commit than the pin stops the build", not ok and "pinned" in msg, msg)
    ok, msg, rec = f.gate(course, "why", state=(c2, False))
    check("another commit runs with --factory-change", ok)
    ok, msg, rec = f.gate(course, state=(None, False))
    check("no git tree: nothing to compare", ok)
    ok, msg, rec = f.gate(os.path.join(tmp, "fresh"), state=(c1, True))
    check("a course with no pin on a dirty tree is stopped too, and not pinned", not ok and f.read_pin(os.path.join(tmp, "fresh")) is None)

    for m, commit in (("M01", c1), ("M02", c2), ("M03", None)):
        rec = {"inputs": "k"} if commit is None else {"inputs": "k", "factory": {"commit": commit, "dirty": False}}
        io.open(os.path.join(course, "working_claude", "_build", m + "_last.json"), "w").write(json.dumps(rec))
    check("stale: modules not on the pin", f.stale_modules(course, c2) == [("M01", c1), ("M03", None)], f.stale_modules(course, c2))
    f.write_pin(course, c2, "fix batch")
    pin = f.read_pin(course)
    check("moving the pin keeps the history", pin["commit"] == c2 and pin["moves"][-1]["from"] == c1, pin)
    check("stale uses the pin by default", [m for m, _ in f.stale_modules(course)] == ["M01", "M03"])

    check("the queue starts empty", f.queue_rows(course) == [])
    f.queue_add(course, "band layout cuts | the title", "deck_render.py", "M05", "s12")
    f.queue_add(course, "step numbers repeat", "task_pages.py")
    rows = f.queue_rows(course)
    check("the queue keeps finding, file, module and slide", len(rows) == 2 and "deck_render.py" in rows[0] and "M05 s12" in rows[0], rows)

    # pin writes only <course>\working_claude\FACTORY_PIN.json, whatever it is given
    pcourse = os.path.join(tmp, "pcourse")
    os.makedirs(os.path.join(pcourse, "working_claude"))
    real_state, here = f.factory_state, os.getcwd()
    f.factory_state = lambda cwd=None: ("c0ffee" * 6 + "abcd", False)
    try:
        os.chdir(tmp)
        before = sorted(os.listdir(tmp)) + sorted(os.listdir(HERE))
        for bad in ("cda6a1e", os.path.join(tmp, "no", "such", "folder")):
            code = f.main(["pin", bad])
            check("pin %s: refused, exit code is an error" % os.path.basename(bad), code not in (0, None), code)
        check("... and nothing was created beside the tmp folder or in the factory tree",
              before == sorted(os.listdir(tmp)) + sorted(os.listdir(HERE)), before)
        check("... the bad commit argument made no folder of its own", not os.path.exists(os.path.join(HERE, "cda6a1e")))
        code = f.main(["pin", os.path.join(pcourse, "working_claude")])
        check("pin <course>\\working_claude pins the course above it", code == 0 and os.path.isfile(
            os.path.join(pcourse, "working_claude", f.PIN_FILE)) and not os.path.exists(os.path.join(pcourse, "working_claude",
                                                                                                   "working_claude")))
        code = f.main(["pin", pcourse])
        check("pin <course> writes the same file", code == 0 and f.read_pin(pcourse)["commit"].startswith("c0ffee"))
        code = f.main(["queue", "add", "cda6a1e", "x"])
        check("queue add on a bad course argument is refused too", code not in (0, None) and not os.path.exists("cda6a1e"), code)
    finally:
        f.factory_state = real_state
        os.chdir(here)

src = io.open(os.path.join(HERE, "build_module.py"), encoding="utf-8").read()
check("build_module.py gates on the factory", "factory_freeze.gate(" in src and "--factory-change" in src)
check("build_module.py writes the factory into _last.json", '"factory": fz_record' in src)
check("build_module.py stamps the log", "factory_freeze.stamp(" in src)

print("\n%d failed" % len(FAILS) if FAILS else "\nall passed")
sys.exit(1 if FAILS else 0)
