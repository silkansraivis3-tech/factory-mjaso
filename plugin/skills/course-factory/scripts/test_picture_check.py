#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""The independent subject check of a module's pictures: the verdict rules, the command line, the hash, and that the
off-topic gate reads the checker's words, not the picker's.

    python test_picture_check.py
"""
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "compile", "scripts"))
import picture_check as pc  # noqa: E402
import test_compile_module as tc  # noqa: E402
import compile_module as cm  # noqa: E402

TOOL = os.path.join(HERE, "picture_check.py")
PASS, FAIL = [], []


def check(name, ok, detail=""):
    (PASS if ok else FAIL).append(name)
    print(("  ok    " if ok else "  FAIL  ") + name + ("" if ok else "  -> %s" % str(detail)[:600]))


def run(*a):
    p = subprocess.run([sys.executable, TOOL] + list(a), capture_output=True, text=True, encoding="utf-8", errors="replace")
    return p.returncode, p.stdout + p.stderr


GOOD = {"subject_match": "yes", "subject_kind": "place", "ship_context": "aboard", "wrong_subject": [], "sees": "an engine room",
        "picked_by": "agent A", "checked_by": "agent B"}


def main():
    print("-- the verdict rules")
    check("a clear verdict passes", pc.failing(GOOD) == "")
    check("no verdict does not pass", pc.failing(None) == "no verdict")
    check("'partly' is not a pass", "only partly" in pc.failing(dict(GOOD, subject_match="partly")))
    for flag in pc.WRONG:
        check("the flag %s fails it" % flag, flag in pc.failing(dict(GOOD, wrong_subject=[flag])))
    check("ashore fails", "ashore" in pc.failing(dict(GOOD, ship_context="ashore")))
    check("a place called neutral fails", "must be aboard" in pc.failing(dict(GOOD, ship_context="neutral")))
    check("a component may be neutral", pc.failing(dict(GOOD, ship_context="neutral", subject_kind="component")) == "")
    check("no ship context fails", "no ship context" in pc.failing(dict(GOOD, ship_context="")))
    check("a drawing or a screenshot needs no ship context and passes without one",
          all(pc.failing(dict(GOOD, subject_kind=k, ship_context="")) == "" for k in pc.NO_SHIP))
    check("... but a drawing flagged wrong, or not the subject, still fails",
          "wrong-subject" in pc.failing(dict(GOOD, subject_kind="drawing", ship_context="", wrong_subject=["other"]))
          and "not the thing" in pc.failing(dict(GOOD, subject_kind="screen", ship_context="", subject_match="no")))
    check("the checker is never the picker", "is the picker" in pc.failing(dict(GOOD, checked_by="AGENT a")))
    check("a verdict with no checker named fails", "no checker" in pc.failing(dict(GOOD, checked_by="")))

    tmp = tempfile.mkdtemp(prefix="pcheck_")
    try:
        c, md = tc.new_course(tmp, tc.script())
        shutil.rmtree(os.path.join(c, "working_claude", pc.FOLDER))            # the fixture's own verdict
        rel = "assets/img/ship.jpg"
        meta_p = os.path.join(md, "assets", "img", "_photo_meta.json")
        meta = tc.cs.load(meta_p)
        meta["ship.jpg"]["picked_by"] = "picker A"
        tc.cs.save(meta_p, meta)

        print("\n-- the command line")
        code, out = run("queue", c, "--module", "1")
        q = json.load(io.open(os.path.join(c, "working_claude", pc.FOLDER, "M01.queue.json"), encoding="utf-8"))
        check("queue lists the picture with its slot's words and who picked it",
              code == 0 and [x["file"] for x in q] == [rel] and q[0]["picker"] == "picker A" and q[0]["slots"] == ["s01"]
              and q[0]["slides"][0]["title"] == "Module 1 · Gas as fuel", out)
        base = ["record", c, "--module", "1", "--file", rel, "--sees", "a ship at a quay", "--subject-match", "yes",
                "--subject-kind", "place", "--ship-context", "aboard"]
        code, out = run(*base, "--checker", "Picker A")
        check("record refuses the picker as the checker", code == 2 and "is the picker" in out, out)
        code, out = run(*base, "--checker", "checker B", "--wrong", "casino")
        check("record refuses a flag the factory does not know", code == 2 and "wrong-subject flags are" in out, out)
        code, out = run(*base, "--checker", "checker B")
        check("record writes a passing verdict", code == 0 and "passes" in out, out)
        code, out = run("status", c, "--module", "1")
        check("status says pass", code == 0 and "pass" in out, out)
        rec = pc.load(c, "M01")[rel]
        check("both names and the hash are kept", rec["picked_by"] == "picker A" and rec["checked_by"] == "checker B"
              and rec["sha256"] == pc.sha(os.path.join(md, rel)) and rec["slots"] == ["s01"], rec)
        code, out = run(*base[:-2], "--ship-context", "ashore", "--checker", "checker B")
        check("an ashore verdict is recorded as not passing", code == 0 and "does not pass" in out, out)
        code, out = run("status", c, "--module", "1")
        check("... and status says fail, exit 1", code == 1 and "fail" in out, out)
        code, out = run("accept", c, "--module", "1", "--file", rel, "--by", "Aleksis", "--reason", "")
        check("accept needs a reason", code == 2, out)
        code, out = run("accept", c, "--module", "1", "--file", rel, "--by", "Aleksis", "--reason", "the only photograph of this ship")
        check("accept by a named person stands", code == 0 and pc.state(c, "M01", rel, os.path.join(md, rel), ["s01"])[0] == "accepted", out)

        print("\n-- a course built before the check existed, and drawings")
        meta["ship.jpg"].pop("picked_by")
        tc.cs.save(meta_p, meta)
        code, out = run(*base, "--checker", "checker B")
        rec = pc.load(c, "M01")[rel]
        check("record on a picture with no picker is not refused: picker 'unrecorded', with a note",
              code == 0 and rec["picked_by"] == pc.UNRECORDED and "no picker" in rec["note"] and "passes" in out, (out, rec))
        code, out = run("record", c, "--module", "1", "--file", rel, "--checker", "checker B", "--sees", "a wiring diagram",
                        "--subject-match", "yes", "--subject-kind", "drawing")
        check("a drawing is recorded with no ship context and passes", code == 0 and "passes" in out
              and pc.load(c, "M01")[rel]["ship_context"] == "", out)
        code, out = run(*base[:-2], "--checker", "checker B")
        check("a photograph still needs its ship context", code == 2 and "--ship-context" in out, out)
        meta["ship.jpg"]["picked_by"] = "picker A"
        tc.cs.save(meta_p, meta)

        print("\n-- a changed file needs a new look")
        run(*base, "--checker", "checker B")
        p = os.path.join(md, rel)
        check("the verdict is current", pc.state(c, "M01", rel, p, ["s01"])[0] == "pass")
        io.open(p, "ab").write(b"x")
        check("a changed file is stale", pc.state(c, "M01", rel, p, ["s01"])[0] == "stale")
        keep = os.path.join(c, "working_claude", "photo_originals", "M01")
        os.makedirs(keep)
        run(*base, "--checker", "checker B")
        shutil.copy(p, os.path.join(keep, "ship.jpg"))
        io.open(p, "ab").write(b"enlarged")
        check("an enlarged file is current while the kept original is the one that was looked at",
              pc.state(c, "M01", rel, p, ["s01"])[0] == "pass")
        check("a slot the look did not cover is stale", pc.state(c, "M01", rel, os.path.join(keep, "ship.jpg"), ["s01", "s07"])[0] == "stale")

        print("\n-- the off-topic gate reads the checker, not the picker")
        script = tc.cs.load(tc.cs.paths(c, 1)["script"])
        s = next(x for x in script["screens"] if x["id"] == "s01")
        b = {"figure": rel}
        # the picker's "shows" says what the slide says: the old gate passes it whatever the picture is
        check("the picker's own description passes the gate when nobody looked", cm.photo_topic_problems(script, s, b, md, "s01") == [])
        shutil.copy(os.path.join(keep, "ship.jpg"), p)
        run("record", c, "--module", "1", "--file", rel, "--checker", "checker B", "--sees", "a man at a microphone in a recording studio",
            "--subject-match", "no", "--subject-kind", "place", "--ship-context", "ashore", "--wrong", "studio")
        got = cm.photo_topic_problems(script, s, b, md, "s01")
        check("once the checker saw a recording studio, the gate flags the picture although the picker wrote ship words",
              len(got) == 1 and "recording studio" in got[0], got)
        s_abs = dict(s, title="Keeping the ship's power safe", text=[])
        run("record", c, "--module", "1", "--file", rel, "--checker", "checker B", "--sees", "a ship's main switchboard in a control room",
            "--subject-match", "yes", "--subject-kind", "place", "--ship-context", "aboard")
        check("a photograph the checker passed (the subject, aboard) is not sent back for sharing no word with an abstract title",
              cm.photo_topic_problems(script, s_abs, b, md, "s01") == [], cm.photo_topic_problems(script, s_abs, b, md, "s01"))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("\n" + "=" * 72 + "\n%d passed, %d failed" % (len(PASS), len(FAIL)))
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
