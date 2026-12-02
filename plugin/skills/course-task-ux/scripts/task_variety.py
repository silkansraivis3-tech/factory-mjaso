# -*- coding: utf-8 -*-
"""task_variety - how varied a module's tasks are, counted by how the trainee answers (knowledge/media-and-tasks.json
"answer_kinds") and by family, never by mechanic name. For the scorecard and the visual reviewer: a note, never a block.

    python task_variety.py <module script .json | built module folder | course folder> [--json]

A script is read from its questions' "mechanic"; built pages from their screens' data-mech (and a simulator run page
counts as operate). Prints the share of each way of answering, the families, the longest run of one way in a row,
and the team and simulator tasks.
"""
from __future__ import annotations

import argparse
import io
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SKILLS = os.path.dirname(os.path.dirname(HERE))
MEDIA = json.load(io.open(os.path.join(SKILLS, "course-factory", "knowledge", "media-and-tasks.json"), encoding="utf-8"))
KINDS = {k: v for k, v in MEDIA["answer_kinds"].items() if not k.startswith("_")}
KIND_OF = {m: k for k, v in KINDS.items() for m in v["mechanics"]}
FAMILY_OF = {k: v.get("family", "") for k, v in MEDIA["mechanics"].items() if not k.startswith("_")}
SIM = "simulator"


def kind_of(mech):
    return "operate" if mech == SIM else KIND_OF.get(mech, "unknown")


def mix(mechs, teams=0):
    """the measure of one module: mechs in the order the trainee meets them"""
    n = len(mechs)
    kinds = [kind_of(m) for m in mechs]
    count = {k: kinds.count(k) for k in KINDS if kinds.count(k)}
    run, best, last = 0, (0, ""), None
    for k in kinds:
        run = run + 1 if k == last else 1
        last = k
        if run > best[0]:
            best = (run, k)
    return {"questions": n, "ways": count, "share": {k: round(100.0 * v / n) for k, v in count.items()} if n else {},
            "families": sorted({FAMILY_OF.get(m, SIM if m == SIM else "") for m in mechs} - {""}),
            "longest_run": {"n": best[0], "way": best[1]}, "team_tasks": teams, "simulator_tasks": mechs.count(SIM),
            "unused_ways": [k for k in KINDS if k not in count]}


def from_script(script):
    qs = [s for s in script.get("screens", []) if s.get("kind") in ("self-check", "module-check")]
    mechs = [str(q.get("mechanic") or "single_choice") for q in qs]
    mechs += [SIM for s in script.get("screens", []) if s.get("kind") == "activity" and s.get("simulator")]
    return mix(mechs, sum(1 for s in script.get("screens", []) if s.get("team")))


def from_pages(folder):
    mechs, teams = [], 0
    for root, _, files in os.walk(folder):
        if "instructor" in root.replace("\\", "/").split("/"):
            continue
        for f in sorted(files):
            if not f.endswith(".html") or f.startswith("_shot"):
                continue
            h = io.open(os.path.join(root, f), encoding="utf-8", errors="replace").read()
            if 'data-sim="' in h:
                mechs.append(SIM)
                continue
            got = re.findall(r'<section class="scr[^"]*" data-script="[^"]+" data-mech="(\w+)"', h)
            mechs += got
            teams += 1 if got and 'name="task-mode" content="team"' in h else 0
    return mix(mechs, teams)


def show(m):
    out = ["%d questions; ways of answering:" % m["questions"]]
    for k, v in sorted(m["ways"].items(), key=lambda x: -x[1]):
        out.append("  %-12s %3d  %3d %%  %s" % (k, v, m["share"][k], KINDS[k]["en"]) if k in KINDS else "  %s %d" % (k, v))
    out.append("families: %s" % ", ".join(m["families"]))
    out.append("longest run of one way: %d (%s)" % (m["longest_run"]["n"], m["longest_run"]["way"]))
    out.append("team tasks: %d · simulator tasks: %d" % (m["team_tasks"], m["simulator_tasks"]))
    if m["unused_ways"]:
        out.append("not used: %s" % ", ".join(m["unused_ways"]))
    return "\n".join(out)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("path")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    if os.path.isfile(a.path):
        m = from_script(json.load(io.open(a.path, encoding="utf-8")))
    else:
        m = from_pages(a.path)
    print(json.dumps(m, ensure_ascii=False, indent=1) if a.json else show(m))
    return 0


if __name__ == "__main__":
    sys.exit(main())
