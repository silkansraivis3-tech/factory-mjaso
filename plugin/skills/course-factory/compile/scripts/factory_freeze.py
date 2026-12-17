# -*- coding: utf-8 -*-
"""factory_freeze - a course is built with one factory commit; a factory fix found mid-run waits in a queue.

    python -I factory_freeze.py pin <course>                  record the factory now in use as the course's pin (clean tree only)
    python -I factory_freeze.py status <course>               the pin, the factory now, and whether a build may run
    python -I factory_freeze.py stale <course>                the modules whose last build used another factory commit
    python -I factory_freeze.py queue add <course> "<finding>" --file F [--module N] [--slide sNN]
    python -I factory_freeze.py queue show <course>

The pin is working_claude/FACTORY_PIN.json. build_module.py refuses to build when the factory's commit is not the pin or the
factory tree has edits not committed, unless it was started with --factory-change "<why>" (or CF_FACTORY_CHANGE set); the
reason is recorded.
Every build log and _last.json says the commit and whether the tree was dirty. The queue is working_claude/FACTORY_FIXES.md.
"""
from __future__ import annotations

import datetime
import io
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PIN_FILE = "FACTORY_PIN.json"
QUEUE_FILE = "FACTORY_FIXES.md"
QUEUE_HEAD = "# Factory fixes waiting\n\n| date | finding | file | module / slide |\n|---|---|---|---|\n"


def _git(args, cwd=HERE):
    try:
        r = subprocess.run(["git"] + args, cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    except OSError:
        return None
    return r.stdout if r.returncode == 0 else None


def factory_state(cwd=HERE):
    """(commit, dirty) of the factory tree this script sits in; (None, False) when it is not a git tree"""
    top = _git(["rev-parse", "--show-toplevel"], cwd)
    if not top:
        return None, False
    root = top.strip()
    commit = (_git(["rev-parse", "HEAD"], root) or "").strip() or None
    changes = _git(["status", "--porcelain", "--", "plugin"], root)
    return commit, bool((changes or "").strip())


def stamp(commit, dirty, why=""):
    """the line a build log opens with"""
    return "factory %s%s%s" % ((commit or "unknown")[:12], " DIRTY (edits not committed)" if dirty else "",
                               ' - factory change: "%s"' % why if why else "")


def _claude(course):
    import workspace
    return workspace.claude_path(course)


def pin_path(course):
    return os.path.join(_claude(course), PIN_FILE)


def read_pin(course):
    try:
        return json.load(io.open(pin_path(course), encoding="utf-8"))
    except (OSError, ValueError):
        return None


def write_pin(course, commit, why=""):
    old = read_pin(course) or {}
    data = {"commit": commit, "pinned": datetime.date.today().isoformat(),
            "moves": list(old.get("moves", [])) + ([{"from": old.get("commit"), "to": commit, "why": why}] if old else [])}
    os.makedirs(os.path.dirname(pin_path(course)), exist_ok=True)
    io.open(pin_path(course), "w", encoding="utf-8").write(json.dumps(data, indent=1))
    return data


def gate(course, why="", state=None):
    """(ok, message, record): may a build run? record goes into the build log and _last.json.
    A course with no pin is pinned by its first build when the tree is clean."""
    commit, dirty = state if state is not None else factory_state()
    why = why or os.environ.get("CF_FACTORY_CHANGE", "")
    record = {"commit": commit, "dirty": dirty, "change": why or None}
    if commit is None:
        return True, "", record                         # no git: nothing to compare
    pin = read_pin(course)
    problems = []
    if dirty:
        problems.append("the factory tree has edits that are not committed")
    if pin and pin.get("commit") != commit:
        problems.append("the factory is at %s, the course is pinned to %s" % (commit[:12], str(pin.get("commit"))[:12]))
    if not pin and not dirty:
        write_pin(course, commit, "first build")
    if problems and not why:
        return False, ("Stopped - " + "; ".join(problems) + ". A factory fix found mid-run goes in the queue (factory_freeze.py "
                       "queue add) and is applied between rounds, then the pin moves once (factory_freeze.py pin). To build "
                       'anyway: --factory-change "<why>".'), record
    return True, "", record


def stale_modules(course, commit=None):
    """modules whose last build (_build/MNN_last.json) is not on the pinned commit (or says none)"""
    pin = (read_pin(course) or {}).get("commit") if commit is None else commit
    out = []
    logdir = os.path.join(_claude(course), "_build")
    names = sorted(os.listdir(logdir)) if os.path.isdir(logdir) else []
    for n in names:
        if not n.endswith("_last.json"):
            continue
        try:
            f = (json.load(io.open(os.path.join(logdir, n), encoding="utf-8")).get("factory") or {})
        except (OSError, ValueError):
            f = {}
        if pin and (f.get("commit") != pin or f.get("dirty")):
            out.append((n[:-len("_last.json")], f.get("commit")))
    return out


def queue_add(course, finding, file="", module="", slide=""):
    path = os.path.join(_claude(course), QUEUE_FILE)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if not os.path.isfile(path):
        io.open(path, "w", encoding="utf-8").write(QUEUE_HEAD)
    where = " ".join(x for x in (module, slide) if x) or "-"
    row = "| %s | %s | %s | %s |\n" % (datetime.date.today().isoformat(), finding.replace("|", "/").replace("\n", " "),
                                       file or "-", where)
    io.open(path, "a", encoding="utf-8").write(row)
    return path


def queue_rows(course):
    try:
        lines = io.open(os.path.join(_claude(course), QUEUE_FILE), encoding="utf-8").read().splitlines()
    except OSError:
        return []
    return [l for l in lines if l.startswith("| 2")]


def course_folder(arg):
    """(the course's work folder, "") for a course argument, or (None, why not). A folder that does not exist (a commit
    typed in its place) is refused; the course's working_claude folder means the course folder above it."""
    import workspace
    path = os.path.abspath(arg)
    if not os.path.isdir(path):
        return None, "%s is not an existing folder - give the course folder (the one that holds working_claude)" % arg
    if os.path.basename(path.rstrip("\\/")).lower() == workspace.CLAUDE:
        path = os.path.dirname(path)
    return workspace.work_folder(path, create=False), ""


def main(argv=None):
    import argparse
    import workspace
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    for n in ("pin", "status", "stale"):
        sub.add_parser(n).add_argument("course")
    q = sub.add_parser("queue")
    q.add_argument("action", choices=["add", "show"])
    q.add_argument("course")
    q.add_argument("finding", nargs="?", default="")
    q.add_argument("--file", default="")
    q.add_argument("--module", default="")
    q.add_argument("--slide", default="")
    o = ap.parse_args(argv)
    course, why = course_folder(o.course)
    if not course:
        print("Not done - " + why)
        return 2
    commit, dirty = factory_state()
    if o.cmd == "pin":
        if dirty or not commit:
            print("Not pinned - commit the factory change first (the pin names a commit, and the tree must be clean).")
            return 1
        write_pin(course, commit, "moved by hand")
        print("Pinned to " + commit[:12])
        return 0
    if o.cmd == "status":
        pin = read_pin(course)
        ok, msg, _ = gate(course, state=(commit, dirty))
        print("pin: %s | now: %s | queued fixes: %d" % ((pin or {}).get("commit", "none")[:12], stamp(commit, dirty),
                                                          len(queue_rows(course))))
        print("a build may run" if ok else msg)
        return 0 if ok else 1
    if o.cmd == "stale":
        rows = stale_modules(course)
        print("\n".join("%s  built on %s" % (m, (c or "no factory stamp")[:12]) for m, c in rows) or "no module is behind the pin")
        return 0
    if o.action == "add":
        if not o.finding:
            ap.error("queue add needs the finding")
        print("Queued in " + queue_add(course, o.finding, o.file, o.module, o.slide))
        return 0
    print("\n".join(queue_rows(course)) or "the queue is empty")
    return 0


if __name__ == "__main__":
    sys.path.insert(0, os.path.join(HERE, "..", "..", "scripts"))
    sys.exit(main())
