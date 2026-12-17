# -*- coding: utf-8 -*-
"""course_refresh - after the factory pin moves: every module's design files and task pages brought up to the new factory.

    python -I course_refresh.py <course>             refresh every module, two at a time, then check the package
    python -I course_refresh.py <course> --dry-run   print the steps and run none

For each module (course\\modules\\moduleNN):
    design_system.py install <module folder> --update
    compile_module.py <course> --module N --only tasks --force      (it also rebuilds assessment\\check.html)
then check_course_package.py <course>, and the findings left are printed by kind.
No deck, word, claim or picture is touched: the task pages and the design copies are the only things rebuilt.
"""
from __future__ import annotations

import concurrent.futures
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SKILLS = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
DESIGN_SYSTEM = os.path.join(SKILLS, "course-module-ui", "scripts", "design_system.py")
COMPILE_MODULE = os.path.join(HERE, "compile_module.py")
CHECK_PACKAGE = os.path.join(SKILLS, "course-factory", "scripts", "check_course_package.py")
AT_A_TIME = 2
STEP_TIMEOUT = 3600             # seconds; a cold task-page build of a big module is minutes, never an hour


def module_numbers(course):
    """the numbers of the module folders (moduleNN) in course\\modules, in order"""
    import workspace
    root = os.path.join(course, workspace.MODULES)
    try:
        names = os.listdir(root)
    except OSError:
        return []
    return sorted(int(m.group(1)) for m in (re.match(r"module(\d+)$", n) for n in names)
                  if m and os.path.isdir(os.path.join(root, m.group(0))))


def module_steps(course, number):
    """the two commands for one module, in order: (label, argv)"""
    import workspace
    folder = os.path.join(course, workspace.MODULES, "module%02d" % number)
    py = [sys.executable, "-I"]
    return [("design install", py + [DESIGN_SYSTEM, "install", folder, "--update"]),
            ("task pages", py + [COMPILE_MODULE, course, "--module", str(number), "--only", "tasks", "--force"])]


def package_step(course):
    return ("package check", [sys.executable, "-I", CHECK_PACKAGE, course])


def plan(course, numbers=None):
    """every step the run makes: [(module number or None, [(label, argv)])] - the modules first, the package check last"""
    nums = module_numbers(course) if numbers is None else list(numbers)
    return [(n, module_steps(course, n)) for n in nums] + [(None, [package_step(course)])]


def _run(argv):
    try:
        r = subprocess.run(argv, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=STEP_TIMEOUT)
    except subprocess.TimeoutExpired:
        return 124, "timed out after %d s" % STEP_TIMEOUT
    except OSError as e:
        return 127, str(e)
    return r.returncode, (r.stdout or "") + (r.stderr or "")


def refresh_module(number, steps):
    """-> (number, "" or what went wrong); the second step runs only when the first passed"""
    for label, argv in steps:
        code, out = _run(argv)
        if code != 0:
            tail = " | ".join(x.strip() for x in out.strip().splitlines()[-4:])
            return number, "%s exit %d: %s" % (label, code, tail[:400])
    return number, ""


def kind_of(line):
    """a package finding with what is particular to the file taken out, so the same kind counts together"""
    k = re.sub(r"[\w.\-]*(?:/|\\)[\w./\\\-]+", "<file>", line.strip().lstrip("-* ").strip())
    k = re.sub(r"\bmodule\d+\b", "module#", k)
    k = re.sub(r"(?<![A-Za-z])\d+(?:\.\d+)?", "#", k)
    return " ".join(k.split())[:110]


def findings(out):
    """(the problems, the notes) of check_course_package's answer: its '  - ' lines under each heading"""
    probs, notes, into = [], [], None
    for line in out.splitlines():
        if "to fix before it goes into the classroom" in line:
            into = probs
        elif line.startswith("Worth a look"):
            into = notes
        elif line.startswith("Ready:"):
            into = None
        elif into is not None and re.match(r"^\s+- ", line):
            into.append(line)
    return probs, notes


def by_kind(lines):
    kinds = {}
    for x in lines:
        kinds[kind_of(x)] = kinds.get(kind_of(x), 0) + 1
    return sorted(kinds.items(), key=lambda kv: (-kv[1], kv[0]))


def main(argv=None):
    import argparse
    sys.path.insert(0, os.path.join(HERE, "..", "..", "scripts"))
    sys.path.insert(0, HERE)
    import factory_freeze
    ap =argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("course")
    ap.add_argument("--dry-run", action="store_true", help="print the steps, run none")
    o = ap.parse_args(argv)
    course, why = factory_freeze.course_folder(o.course)
    if not course:
        print("Not done - " + why)
        return 2
    steps = plan(course)
    modules = [(n, s) for n, s in steps if n is not None]
    if not modules:
        print("Not done - no module folder (moduleNN) in %s" % os.path.join(course, "modules"))
        return 2
    if o.dry_run:
        for n, s in steps:
            for label, argv_ in s:
                print("%s %-14s %s" % ("module %02d" % n if n is not None else "course   ", label, " ".join(argv_[2:])))
        return 0
    failed = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=AT_A_TIME) as pool:
        for number, bad in pool.map(lambda ns: refresh_module(*ns), modules):
            print("module %02d  %s" % (number, "refreshed" if not bad else "FAILED - " + bad))
            sys.stdout.flush()
            if bad:
                failed.append(number)
    code, out = _run(package_step(course)[1])
    probs, notes = findings(out)
    print("\npackage check: %d finding(s) to fix, %d note(s)" % (len(probs), len(notes)))
    for k, n in by_kind(probs):
        print("  %4d  %s" % (n, k))
    if notes:
        print("notes (do not stop the package):")
        for k, n in by_kind(notes):
            print("  %4d  %s" % (n, k))
    if failed:
        print("\nmodules that did not refresh: " + ", ".join("%02d" % n for n in failed))
    if code not in (0, 1):
        print("\nthe package check itself did not run (exit %d):\n%s" % (code, out.strip()[-600:]))
    return 1 if (failed or probs or code not in (0, 1)) else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
