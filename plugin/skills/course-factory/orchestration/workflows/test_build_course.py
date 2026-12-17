#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""build_course.js and orchestration/GUIDE.md: the six stages, each agent reading only its own card.

    python test_build_course.py

Checks: the script parses (node --check), its phases are the meta's, every factory file a prompt names exists, no
prompt sends an agent to a rule file, the writer reads only the writer card and the builder only the builder card, the
reviewer is never the builder, and the AI's decisions are signed as the AI's. Standard library and node only.
"""
from __future__ import annotations

import io
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
CF = os.path.dirname(os.path.dirname(HERE))
SKILLS = os.path.dirname(CF)
JS = io.open(os.path.join(HERE, "build_course.js"), encoding="utf-8").read()
GUIDE = io.open(os.path.join(os.path.dirname(HERE), "GUIDE.md"), encoding="utf-8").read()
PASS, FAIL = [], []


def check(name, ok, detail=""):
    (PASS if ok else FAIL).append(name)
    print(("  ok    " if ok else "  FAIL  ") + name + (("  -> " + str(detail)[:400]) if detail and not ok else ""))


def prompt_of(name):
    """the text of one prompt-making const (write, build, look ...) up to the next const"""
    m = re.search(r"\nconst %s = .*?(?=\nconst |\nasync function |\n/\* -)" % re.escape(name), JS, re.S)
    return m.group(0) if m else ""


def main():
    node = shutil.which("node")
    if node:
        body = re.sub(r"export const meta = \{.*?\n\}\n", "", JS, count=1, flags=re.S)
        d = tempfile.mkdtemp()
        try:
            p = os.path.join(d, "wf.mjs")
            io.open(p, "w", encoding="utf-8").write("async function wf(args, agent, parallel, phase) {\n%s\n}\n" % body)
            r = subprocess.run([node, "--check", p], capture_output=True, text=True)
            check("the workflow script parses", r.returncode == 0, r.stderr)
        finally:
            shutil.rmtree(d, ignore_errors=True)
    else:
        print("  skip  node is not installed - the parse check did not run")
    titles = re.findall(r"\{ title: '([^']+)'", JS)
    used = set(re.findall(r"phase\('([^']+)'\)", JS)) | set(re.findall(r"phase: '([^']+)'", JS))
    check("the six stages are the meta's phases, and every phase used is one of them",
          titles == ["Intake", "Outcomes", "Script", "Build", "Review", "Package"] and used <= set(titles), (titles, used))

    names = set(re.findall(r"\$\{F\}/([\w./-]+\.(?:py|md))", JS))
    missing = [n for n in names if not os.path.isfile(os.path.join(CF, *n.split("/")))]
    check("every factory file a prompt names exists", names and not missing, missing)
    for n in ("walk_review.py",):
        check("the review script it names exists (%s)" % n, os.path.isfile(os.path.join(SKILLS, "course-module-ux", "measure", "scripts", n)))
    card = io.open(os.path.join(os.path.dirname(SKILLS), "agents", "scene-composer.md"), encoding="utf-8").read() \
        if os.path.isfile(os.path.join(os.path.dirname(SKILLS), "agents", "scene-composer.md")) else ""
    builder_card = io.open(os.path.join(CF, "compile", "BUILDER_CARD.md"), encoding="utf-8").read()
    check("3D: the camera is an Opus agent's job (card scene-composer, model opus, looks at the pictures, never touches a part); "
          "the workflow runs it on opus after the build; the builder card says the builder only places parts",
          "model: opus" in card and "never moves, adds or removes a part" in card and "Never report a scene you did not look at" in card
          and "scene-composer" in builder_card and "only place the parts" in builder_card
          and re.search(r"compose3d\(n\).*model: 'opus'", JS) and JS.index("compose3d(n)") > JS.index("build(n),"),
          (card[:120], "compose3d(n)" in JS))
    for a in ("fact-checker", "task-readiness"):
        check("the reviewer agent %s exists" % a, os.path.isfile(os.path.join(os.path.dirname(SKILLS), "agents", a + ".md")))

    rules = re.compile(r"rules\.json|theory-rules|FACTORY_LAWS|LAWS\.md|knowledge/\w+\.json|SKILL\.md")
    check("no prompt sends an agent to a rule file (the checks read the rules)", not rules.search(JS), rules.findall(JS))
    w, b = prompt_of("write"), prompt_of("build")
    check("the writer reads the writer card and nothing else of the factory",
          "script/GUIDE.md" in w and "NOTHING else" in w and "BUILDER_CARD" not in w, w[:200])
    check("the builder reads the builder card and nothing else, and never signs a review",
          "BUILDER_CARD.md" in b and "nothing else" in b and "Never run walk_review.py" in b, b[:200])
    rules_page = io.open(os.path.join(os.path.dirname(HERE), "RUN_RULES.md"), encoding="utf-8").read()
    check("RUN_RULES.md: tracked background jobs, never a turn ended waiting, pin read and retried, the watcher on "
          "_build + figures + COURSE_STATE.md, builds through the gate and never beside factory tests; the guide points to it",
          all(x in rules_page for x in ("run_in_background", "never ends a turn \"waiting\"", "FACTORY_PIN.json", "`working_claude/figures`",
                                        "`working_claude/_build`", "COURSE_STATE.md", "build_gate.py", "never alongside factory tests"))
          and "RUN_RULES.md" in GUIDE, rules_page[-600:])
    check("the builder card says the same to every queue session",
          all(x in builder_card for x in ("run_in_background", "end your turn \"waiting\"", "FACTORY_PIN.json", "build_gate.py",
                                          "never while factory tests run")), builder_card[3000:4200])
    look = prompt_of("look")
    check("the visual review reads the contact sheet for the whole and judges every slide at full size, by someone who did "
          "not build it, signed with the builders named", "did NOT build" in look and "contact sheet" in look
          and "FULL SIZE" in look and "last-stop tile" in look and "sign-visual" in look and "--built-by" in look, look[:200])
    pics = prompt_of("pictures")
    check("a picture pass finds every picture before the build, libraries first, never a hand crop",
          "photo_search.py library" in pics and "visual-sourcer" in pics and "Never crop by hand" in pics
          and pics.index("subject libraries first") < pics.index("then the web")
          and JS.index("agent(pictures(n)") < JS.index("agent(pictureCheck(n)") < JS.index("agent(build(n)"), pics[:200])
    one = re.search(r"async function oneModule.*?\n\}\n", JS, re.S)
    one = one.group(0) if one else ""
    check("each module's own turn builds, then looks, then fixes, before it returns - the look is never left to the whole course",
          one.index("agent(build(n)") < one.index("agent(look(n") < one.index("agent(build(n, v.fails") < one.index("return { module: n, stage: 5")
          and "done: !!(v && v.signed" in one, one[:200])
    check("the look leads with gate 9 and demands the full-size check of every unit in question",
          look.index("gate 9 first") < look.index("sheet") and "for EVERY unit the sheet raises any question on" in look, look[:200])
    check("the writer, picture and builder briefs carry the list of faults seen in earlier modules",
          all("${SEEN}" in prompt_of(k) for k in ("write", "pictures", "build")) and "SEEN_IN_EARLIER_MODULES.md" in JS)
    check("the package step runs the order check", 'walk_review.py" order' in JS)
    check("the first module is built alone and the run stops for the owner's look, unless first_ok",
          "A.first_ok" in JS and "the owner looks at the first module" in JS)
    check("two looks at most: one fix round, one more look", JS.count("agent(look(") == 2 and "never a third" in JS)
    check("the AI's decisions are signed as the AI's, only when ai is given",
          "AI (${A.ai.session}) for ${A.ai.for}" in JS and "accept-all" in JS and JS.count("A.ai ?") >= 2)
    check("no KB, no script: the run stops when the intake built none", "no knowledge base - no script" in JS)

    stages = re.findall(r"^\| (\d)b? \| ([^|]+) \|", GUIDE, re.M)
    check("the guide's table has the six stages, each with what it reads and writes",
          stages[:1] and stages[0][0] == "1" and {s for s, _ in stages} == {"1", "2", "3", "4", "5", "6"}
          and "| Reads |" in GUIDE and "| Writes |" in GUIDE, stages)
    check("the guide is short (one page)", len(GUIDE) < 9000, len(GUIDE))
    print("\n%d passed, %d failed" % (len(PASS), len(FAIL)))
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
