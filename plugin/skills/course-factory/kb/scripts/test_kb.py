# -*- coding: utf-8 -*-
"""test_kb - both kinds of knowledge base are read, and neither is ever written to.

    python test_kb.py

Two small synthetic knowledge bases - one Course Source Processor, one docling - built in a temp
folder. Pinned below:

  * each kind is recognised by its own files, and a folder that is neither is refused plainly;
  * exact copies are grouped and need no question; the same document as .doc and .docx is a format
    copy, not an edition;
  * editions of one publication are grouped - by name with the year or edition taken out, by an
    acronym (LGHP = liquified gas handling principles), by a typo (SIGGTO / SIGTTO) - and each
    group becomes a ready pop-up question;
  * things that only look alike are NOT grouped: LNG / LPG, two numbered exercises, two model courses;
  * the operator's answer is recorded, and a search then leaves the old edition out;
  * search finds the right piece in both kinds, writes its pack into the COURSE folder, and a course
    folder inside the knowledge base is refused;
  * nothing inside either knowledge base changes.
"""
from __future__ import annotations

import hashlib
import io
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
from collections import Counter

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
TOOL = os.path.join(HERE, "kb_tool.py")
sys.path.insert(0, HERE)
import kb_tool  # noqa: E402

PASS, FAIL = [], []


def check(name, ok, detail=""):
    (PASS if ok else FAIL).append(name)
    print(("  ok    " if ok else "  FAIL  ") + name + (("  -> " + str(detail)) if detail and not ok else ""))


NO_BUILDER = os.path.join(tempfile.gettempdir(), "kb_no_builder_here")     # the tests never use this computer's own builder


NO_SCRIPT = os.path.join(tempfile.gettempdir(), "kb_no_build_script_here")  # ... nor this computer's own factory builder


def run(*a, cwd=None, builder=NO_BUILDER, script=NO_SCRIPT, engine=""):
    p = subprocess.run([sys.executable, TOOL] + list(a), capture_output=True, text=True, encoding="utf-8", errors="replace",
                       cwd=cwd, env=dict(os.environ, NOVIKONTAS_KB_BUILDER=builder, NOVIKONTAS_KB_BUILD_SCRIPT=script,
                                         NOVIKONTAS_KB_ENGINE=engine))
    return p.returncode, p.stdout + p.stderr


FAKE_BUILDER = '''import json, os, sys
root = sys.argv[sys.argv.index("--cli") + 1]
if os.path.exists(os.path.join(root, "BREAK")):
    sys.exit(1)
kb = os.path.join(root, "KNOWLEDGE_BASE")
os.makedirs(os.path.join(kb, "sources"), exist_ok=True)
names = [f for _d, _s, fs in os.walk(root) for f in fs if f.lower().endswith((".pdf", ".pptx"))]
json.dump({"source_count": len(names), "sources": []}, open(os.path.join(kb, "SOURCE_MANIFEST.json"), "w"))
logs = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_runtime", "data", "logs")
os.makedirs(logs, exist_ok=True)
open(os.path.join(logs, "run_1.log"), "w").write("read %d files\\n" % len(names))
'''


# a stand-in for the factory's own builder: kb_build.py <source root>, progress on stdout, a manifest with every status
FAKE_FACTORY = '''import json, os, sys
root = sys.argv[1]
if os.path.exists(os.path.join(root, "BREAK")):
    print("starting")
    sys.exit(5)
for i in (1, 2, 3):
    print("[%d/3] reading file %d" % (i, i))
    sys.stdout.flush()
kb = os.path.join(root, "KNOWLEDGE_BASE")
os.makedirs(os.path.join(kb, "sources"), exist_ok=True)
open(os.path.join(kb, "ARGS.txt"), "w").write(" ".join(sys.argv[2:]))
rows = [{"status": s} for s in ("ok", "ocr_applied", "ok_with_gaps", "duplicate", "duplicate", "needs_ocr", "failed")]
json.dump({"source_count": len(rows), "sources": rows}, open(os.path.join(kb, "SOURCE_MANIFEST.json"), "w"))
print("[3/3] done")
'''


def csp_tokens(text):
    """the Course Source Processor's own rule, written out again here so the test does not lean on the code it checks"""
    stop = {"a", "an", "and", "are", "as", "at", "be", "been", "but", "by", "can", "for", "from", "had", "has", "have", "if",
            "in", "into", "is", "it", "its", "may", "must", "not", "of", "on", "or", "shall", "should", "such", "than", "that",
            "the", "their", "them", "then", "there", "these", "they", "this", "those", "to", "was", "were", "when", "which",
            "will", "with", "would", "you", "your"}
    return [t for t in re.findall(r"[^\W_]+", text.lower()) if len(t) >= 2 and t not in stop and not (t.isdigit() and len(t) > 4)]


def build_csp_digits(root):
    """a Course Source Processor index whose terms keep their digits (h2s, 162), as its indexer writes them"""
    kb = os.path.join(root, "KNOWLEDGE_BASE")
    texts = {"gas.pdf": "Hydrogen sulphide H2S exposure limit is 10 ppm for a working shift.",
             "lng.pdf": "Methane boils at -162 degrees C at atmospheric pressure in an LNG tank.",
             "other.pdf": "Fire extinguishing with CO2 in the engine room needs a release alarm."}
    chunks, lines, off = [], [], 0
    for i, (f, t) in enumerate(texts.items()):
        rec = {"source_filename": f, "source_path": "source_files/" + f, "page_start": 1, "page_end": 1, "text": t}
        line = (json.dumps(rec) + "\n").encode("utf-8")
        chunks.append({"i": i, "sp": rec["source_path"], "n": len(csp_tokens(t)), "nav": 0, "off": off, "bytes": len(line),
                       "_t": csp_tokens(t)})
        lines.append(line)
        off += len(line)
    df, post = Counter(), {}
    for c in chunks:
        for t, n in Counter(c.pop("_t")).items():
            df[t] += 1
            post.setdefault(t, []).append([c["i"], n])
    idx = {"index_version": 5, "chunk_count": len(chunks), "bm25": {"k1": 1.2, "b": 0.75}, "min_token_length": 2,
           "avg_tokens_per_chunk": sum(c["n"] for c in chunks) / len(chunks), "chunks": chunks, "df": dict(df), "postings": post}
    w(os.path.join(kb, "search_index", "index.json"), json.dumps(idx))
    with open(os.path.join(kb, "search_index", "chunks.jsonl"), "wb") as fh:
        fh.write(b"".join(lines))
    return kb


def w(p, s, mode="w"):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with io.open(p, mode, encoding="utf-8", newline="\n") as f:
        f.write(s)


# (file, text, same-content-as) - the fixture library, used for both kinds
DOCS = [
    ("MARPOL-2022.pdf", "Annex VI limits sulphur content of fuel oil used on board to 0.50 percent.", None),
    ("marpol.pdf", "Annex VI older limits on sulphur content of fuel oil were higher.", None),
    ("SIGGTO LGHP (4th).pdf", "Inerting is finished when the dew point in the cargo tank is below minus twenty.", None),
    ("SIGTTO liquified gas handling principles.pdf", "", "SIGGTO LGHP (4th).pdf"),
    ("CDI LNG Chapter 5.pdf", "LNG cargo containment boil off and membrane tanks.", None),
    ("CDI LPG Chapter 5.pdf", "LPG cargo refrigeration plant and pressure tanks.", None),
    ("exercise 14.2.4 - cable termination.docx", "Cable termination defects and their repair.", None),
    ("exercise 14.2.5 - cable termination.docx", "Cable joint defects and their repair.", None),
    ("1.04 IMO Model Course.pdf", "Basic training for liquefied gas tanker cargo operations.", None),
    ("1.35 imo model.pdf", "Advanced training for liquefied gas tanker cargo operations.", None),
    ("ISGOTT 6th.pdf", "Tank cleaning and gas freeing on oil tankers, sixth edition text.", None),
    ("International Safety Guide for Oil Tankers and Terminals 5th.pdf", "Tank cleaning on oil tankers, fifth edition text.", None),
    ("SIGGTO Liquefied Gas Fire Hazard Management.pdf", "Fire hazard management, first printing.", None),
    ("SIGTTO Liquefied Gas Fire Hazard Management 2nd.pdf", "Fire hazard management, second edition.", None),
    ("Course Plan 2025.doc", "The course plan for the gas course.", None),
    ("Course Plan 2025.docx", "The course plan for the gas course, converted.", None),
]


def sha_of(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def text_of(name):
    for f, t, same in DOCS:
        if f == name:
            return text_of(same) if same else t


def build_csp(root):
    kb = os.path.join(root, "KNOWLEDGE_BASE")
    sources, chunks, lines = [], [], []
    off = 0
    first_of_sha = {}
    for i, (f, _, _) in enumerate(DOCS):
        t = text_of(f)
        sha = sha_of(t)
        dup = first_of_sha.get(sha)
        folder = "sources/%s__%02d" % (re.sub(r"\W+", "_", f), i)
        entry = {"doc_id": "d%02d" % i, "original_filename": f, "source_path": "source_files/%s" % f,
                 "output_folder": folder if not dup else "sources/", "sha256": sha,
                 "duplicate_of": dup and dup["doc_id"], "duplicate_of_path": dup and dup["source_path"],
                 "converted_from": None, "status": "duplicate" if dup else "ok"}
        sources.append(entry)
        if dup:
            continue
        first_of_sha[sha] = entry
        w(os.path.join(kb, folder, "metadata.json"), json.dumps({"doc_id": entry["doc_id"], "title": ""}))
        w(os.path.join(kb, folder, "document.md"), t)
        rec = {"chunk_id": "d%02d#c0001" % i, "doc_id": entry["doc_id"], "source_filename": f,
               "source_path": entry["source_path"], "page_start": 3, "page_end": 3, "unit_kind": "page",
               "heading_path": ["Chapter"], "text": t, "asset_path": "", "kind": "text"}
        line = (json.dumps(rec, ensure_ascii=False) + "\n").encode("utf-8")
        toks = kb_tool.toks(t)
        chunks.append({"i": len(chunks), "doc": entry["doc_id"], "sp": entry["source_path"], "n": len(toks),
                       "nav": 0, "off": off, "bytes": len(line), "_t": toks})
        lines.append(line)
        off += len(line)
    df, post = Counter(), {}
    for c in chunks:
        for t, n in Counter(c["_t"]).items():
            df[t] += 1
            post.setdefault(t, []).append([c["i"], n])
    for c in chunks:
        del c["_t"]
    idx = {"index_version": 5, "chunk_count": len(chunks), "bm25": {"k1": 1.2, "b": 0.75},
           "avg_tokens_per_chunk": sum(c["n"] for c in chunks) / len(chunks), "chunks": chunks,
           "df": dict(df), "postings": post, "documents": {}}
    w(os.path.join(kb, "search_index", "index.json"), json.dumps(idx))
    os.makedirs(os.path.join(kb, "search_index"), exist_ok=True)
    with open(os.path.join(kb, "search_index", "chunks.jsonl"), "wb") as fh:
        fh.write(b"".join(lines))
    w(os.path.join(kb, "SOURCE_MANIFEST.json"), json.dumps({"tool": "COURSE SOURCE PROCESSOR", "sources": sources}))
    w(os.path.join(kb, "COURSE_INDEX.md"), "# Course index\n")
    return kb


def build_docling(root):
    kb = os.path.join(root, "knowledge_base")
    man = {}
    for i, (f, _, _) in enumerate(DOCS):
        t = text_of(f)
        out = "%s__pdf__%02d" % (re.sub(r"\W+", "_", os.path.splitext(f)[0]), i)
        man[f] = {"source_path": f, "output_directory": out, "source_sha256": sha_of(t), "status": "SUCCESS"}
        w(os.path.join(kb, out, "chunks.jsonl"), json.dumps({"filename": f, "chunk_index": 0, "text": t,
                                                             "headings": ["Chapter"], "page_numbers": [7]}) + "\n")
        w(os.path.join(kb, out, "content.md"), t)
        w(os.path.join(kb, out, "source_metadata.json"), json.dumps({"source_sha256": sha_of(t)}))
    w(os.path.join(kb, "00_INDEX", "SOURCE_MANIFEST.json"), json.dumps({"sources": man}))
    return kb


def snapshot(folder):
    h = hashlib.sha256()
    for d, _, fs in sorted(os.walk(folder)):
        for f in sorted(fs):
            p = os.path.join(d, f)
            h.update(p.encode("utf-8"))
            h.update(open(p, "rb").read())
    return h.hexdigest()


def groups(course):
    r = json.load(io.open(os.path.join(course, "working_claude", "kb_sources.json"), encoding="utf-8"))
    names = lambda paths: sorted(os.path.basename(p) for p in paths)
    return r, [names(g["members"]) for g in r["edition_groups"]]


def main():
    tmp = tempfile.mkdtemp(prefix="kb_")
    try:
        for kind, build in (("course_source_processor", build_csp), ("docling", build_docling)):
            print("\n-- %s" % kind)
            kb = build(os.path.join(tmp, kind))
            before = snapshot(kb)
            course = os.path.join(tmp, kind + "_course", "course")
            os.makedirs(course)
            code, out = run("detect", kb)
            check("recognised as %s" % kind, code == 0 and out.strip() == kind, out)

            code, out = run("sources", kb, "--course", course)
            check("the inventory runs", code == 0, out)
            rep, eg = groups(course)
            check("exact copies are grouped, with no question",
                  any(sorted(os.path.basename(p) for p in g) == ["SIGGTO LGHP (4th).pdf",
                      "SIGTTO liquified gas handling principles.pdf"] for g in rep["exact_duplicates"]),
                  rep["exact_duplicates"])
            check("the same document as .doc and .docx is a format copy, not an edition",
                  any(sorted(os.path.basename(p) for p in g) == ["Course Plan 2025.doc", "Course Plan 2025.docx"]
                      for g in rep["format_copies"]) and not any("Course Plan 2025.doc" in g for g in eg),
                  (rep["format_copies"], eg))
            check("MARPOL 2022 and the older MARPOL are one publication in two editions",
                  ["MARPOL-2022.pdf", "marpol.pdf"] in eg, eg)
            check("an acronym is matched to its full name (ISGOTT)",
                  ["ISGOTT 6th.pdf", "International Safety Guide for Oil Tankers and Terminals 5th.pdf"] in eg, eg)
            check("a misspelt publisher is still the same publication (SIGGTO / SIGTTO)",
                  ["SIGGTO Liquefied Gas Fire Hazard Management.pdf", "SIGTTO Liquefied Gas Fire Hazard Management 2nd.pdf"] in eg, eg)
            for a, b in (("CDI LNG Chapter 5.pdf", "CDI LPG Chapter 5.pdf"),
                         ("exercise 14.2.4 - cable termination.docx", "exercise 14.2.5 - cable termination.docx"),
                         ("1.04 IMO Model Course.pdf", "1.35 imo model.pdf")):
                check("NOT grouped: %s / %s" % (a[:22], b[:22]), not any(a in g and b in g for g in eg), eg)
            q = next(g for g in rep["edition_groups"] if any(m.endswith("MARPOL-2022.pdf") for m in g["members"]))
            check("each edition group carries a ready pop-up question",
                  "Which edition is current?" in q["question"] and 2 <= len(q["options"]) <= 4
                  and len(q["header"]) <= 12, q)

            code, out = run("search", kb, "sulphur content fuel oil", "--course", course, "--top", "3")
            pack = [os.path.join(course, "working_claude", "retrieval", f) for f in os.listdir(os.path.join(course, "working_claude", "retrieval"))]
            txt = io.open(pack[0], encoding="utf-8").read() if pack else ""
            check("search writes its pack into the COURSE folder", code == 0 and len(pack) == 1, out)
            check("before any decision, both MARPOL editions are found", "MARPOL-2022.pdf" in txt and "marpol.pdf" in txt, txt[:400])
            check("an exact copy is never cited twice", txt.count("SIGTTO liquified gas handling principles.pdf") == 0, txt[:300])

            code, out = run("decide", course, "--keep", "nothing-like-it.pdf")
            check("a name that is no member is said, never recorded silently as 0 decisions",
                  code == 2 and "Not matched" in out and "nothing-like-it.pdf" in out, out)
            code, out = run("decide", course, "--keep", "MARPOL-2022.pdf")
            intake = json.load(io.open(os.path.join(course, "working_claude", "intake.json"), encoding="utf-8"))
            check("a bare file name is enough when it names one member",
                  code == 0 and "Recorded 1 decision(s)" in out and any(d.get("current") and d["current"][0].endswith("MARPOL-2022.pdf")
                                                                     for d in intake["editions"].values()), out)
            code, out = run("decide", course, "--keep", q["members"][[i for i, m in enumerate(q["members"]) if m.endswith("MARPOL-2022.pdf")][0]])
            intake = json.load(io.open(os.path.join(course, "working_claude", "intake.json"), encoding="utf-8"))
            check("the operator's answer is recorded in intake.json",
                  code == 0 and any(d["superseded"] and d["superseded"][0].endswith("marpol.pdf")
                                    for d in intake["editions"].values()), intake)
            os.remove(pack[0])
            run("search", kb, "sulphur content fuel oil", "--course", course, "--top", "3")
            pack = [os.path.join(course, "working_claude", "retrieval", f) for f in os.listdir(os.path.join(course, "working_claude", "retrieval"))]
            txt = io.open(pack[0], encoding="utf-8").read()
            check("after it, only the current edition is cited", "MARPOL-2022.pdf" in txt and "## 2 · marpol.pdf" not in txt and "· marpol.pdf" not in txt, txt[:500])
            code, out = run("search", kb, "inerting dew point", "--course", course, "--top", "1")
            check("the right piece ranks first", "SIGGTO LGHP (4th).pdf" in io.open(
                os.path.join(course, "working_claude", "retrieval", [f for f in os.listdir(os.path.join(course, "working_claude", "retrieval")) if "inerting" in f][0]),
                encoding="utf-8").read().split("## 1 ·")[1].split("\n")[0])

            inner = os.path.join(kb, "my_course")
            code, out = run("search", kb, "fuel oil", "--course", inner)
            check("a course folder inside the knowledge base is refused", code == 2 and not os.path.exists(inner), out)
            check("nothing inside the knowledge base changed", snapshot(kb) == before)

            # P3: a read tool never writes into the course
            ksp = os.path.join(course, "working_claude", "kb_sources.json")
            os.utime(ksp, (1, 1))
            raw_before = io.open(ksp, "rb").read()
            code, out = run("search", kb, "sulphur content fuel oil", "--course", course, "--top", "3")
            check("search does not touch kb_sources.json", code == 0 and os.path.getmtime(ksp) == 1 and io.open(ksp, "rb").read() == raw_before, out)
            snap_c = snapshot(course)
            code, out = run("search", kb, "inerting dew point", "--course", course, "--top", "2", "--stdout")
            check("search --stdout prints the pack and writes nothing at all",
                  code == 0 and "# Retrieval pack" in out and "## 1 ·" in out and snapshot(course) == snap_c, out[:200])
            code, out = run("sources", kb, "--course", course)
            check("sources on an unchanged knowledge base does not rewrite kb_sources.json",
                  code == 0 and os.path.getmtime(ksp) == 1 and io.open(ksp, "rb").read() == raw_before and "not rewritten" in out, out[-200:])

        print("\n-- sources with two knowledge bases: one entry each, never the last one only")
        kb_a, kb_b = build_csp(os.path.join(tmp, "multi_a")), build_docling(os.path.join(tmp, "multi_b"))
        mc = os.path.join(tmp, "multi_course", "course")
        os.makedirs(mc)
        run("sources", kb_a, "--course", mc)
        ksp = os.path.join(mc, "working_claude", "kb_sources.json")
        run("sources", kb_b, "--course", mc)
        rep = json.load(io.open(ksp, encoding="utf-8"))
        held = [os.path.normcase(e["knowledge_base"]) for e in rep.get("knowledge_bases", [])]
        check("a second knowledge base is added, the first is kept",
              held == [os.path.normcase(os.path.abspath(kb_a)), os.path.normcase(os.path.abspath(kb_b))], held)
        check("the flat top level holds both: the sources add up and the edition questions are not lost",
              rep["source_count"] == sum(e["source_count"] for e in rep["knowledge_bases"]) and
              len(rep["edition_groups"]) >= len(rep["knowledge_bases"][0]["edition_groups"]) > 0, rep["source_count"])
        os.utime(ksp, (1, 1))
        run("sources", kb_a, "--course", mc)
        check("re-running either one changes nothing", os.path.getmtime(ksp) == 1 and
              [e["knowledge_base"] for e in json.load(io.open(ksp, encoding="utf-8"))["knowledge_bases"]] == [os.path.abspath(kb_a), os.path.abspath(kb_b)])
        legacy = os.path.join(tmp, "legacy_course", "course", "working_claude")
        os.makedirs(legacy)
        flat = {k: v for k, v in rep["knowledge_bases"][0].items()}
        flat["_what"] = "old"
        io.open(os.path.join(legacy, "kb_sources.json"), "w", encoding="utf-8").write(json.dumps(flat, indent=2))
        os.utime(os.path.join(legacy, "kb_sources.json"), (1, 1))
        run("sources", kb_a, "--course", os.path.dirname(legacy))
        check("an older flat file, same knowledge base, same content: left as it is",
              os.path.getmtime(os.path.join(legacy, "kb_sources.json")) == 1)
        run("sources", kb_b, "--course", os.path.dirname(legacy))
        l2 = json.load(io.open(os.path.join(legacy, "kb_sources.json"), encoding="utf-8"))
        check("... and a second knowledge base keeps the older one's entry", len(l2.get("knowledge_bases", [])) == 2, list(l2))

        print("\n-- find (2.13.1): every knowledge base, by its files, writing nothing")
        course = os.path.join(tmp, "a_course")
        os.makedirs(os.path.join(course, "materials", "deep"))
        build_csp(os.path.join(course, "materials"))            # a_course/materials/KNOWLEDGE_BASE
        build_docling(tmp)                                       # knowledge_base right beside a_course
        before_all = snapshot(tmp)
        code, out = run("find", course, "--json")
        r = json.loads(out)
        paths = [os.path.normcase(k["path"]) for k in r["found"]]
        check("a knowledge base in a sub-folder is found", code == 0 and
              os.path.normcase(os.path.join(course, "materials", "KNOWLEDGE_BASE")) in paths, out)
        check("... and one beside the course folder (one level up), but nothing further away",
              len(r["found"]) == 2 and os.path.normcase(os.path.join(tmp, "knowledge_base")) in paths, [k["path"] for k in r["found"]])
        check("several found -> one ready question with an option each", r.get("question") and
              len(r["question"]["options"]) == 2 and len(r["question"]["header"]) <= 12, r.get("question"))
        check("it never walks inside a knowledge base",
              not any("sources" in os.path.normcase(p).split(os.sep) for p in paths), paths)
        code, out = run("find", os.path.join(course, "materials", "deep"), "--json")
        check("from a sub-folder, the knowledge base next to it is found (one level up)",
              any(p.endswith(os.path.normcase(os.path.join("materials", "KNOWLEDGE_BASE"))) for p in
                  [os.path.normcase(k["path"]) for k in json.loads(out)["found"]]), out)
        empty = os.path.join(tmp, "nothing", "here")
        os.makedirs(empty)
        code, out = run("find", empty)
        check("none found -> the factory suggests making one, unasked: what, how, and what is lost without it (2.42.0)",
              code == 1 and "SUGGESTS MAKING A KNOWLEDGE BASE" in out and "Course KB Builder" in out
              and "Without it:" in out and "kb_tool.py decision" in out, out)
        os.rmdir(empty); os.rmdir(os.path.dirname(empty))
        check("find wrote nothing anywhere", snapshot(tmp) == before_all)
        chem = os.path.join(tmp, "chem", "chem-advanced")
        build_csp(os.path.join(chem, "source_files"))                     # the KB builder writes it INSIDE source_files
        os.makedirs(os.path.join(chem, "course", "working_claude"))
        code, out = run("find", os.path.join(chem, "course"), "--json")
        check("2.73.0 from the work folder course\\, a knowledge base in the master's source_files\\KNOWLEDGE_BASE is found",
              code == 0 and any(os.path.normcase(k["path"]) == os.path.normcase(os.path.join(chem, "source_files", "KNOWLEDGE_BASE"))
                                for k in json.loads(out)["found"]), out)
        shutil.rmtree(os.path.join(tmp, "chem"))
        before_all = snapshot(tmp)

        print("\n-- no knowledge base: suggested unasked, and the operator's answer recorded once (2.42.0)")
        master = os.path.join(tmp, "m", "IGF basic")
        for rel in ("source_files/regulations/IGF CODE 2016.pdf", "source_files/model_course/IMO_Model_Course_7.13.pdf",
                    "source_files/Study programme 13-51-306.pdf", "source_files/equipment/gas detector.pdf",
                    "old course/ch1.pptx", "source_files/notes.csv", "course/to_review/M01_SCRIPT.docx"):
            w(os.path.join(master, rel), "x")
        before = snapshot(os.path.join(tmp, "m"))
        code, out = run("find", master, "--json")
        sg = json.loads(out).get("suggestion") or {}
        g = sg.get("groups") or {}
        check("the suggestion names the files it would be built from, sorted as the operator knows them",
              code == 1 and sg.get("files") == 5 and len(g.get("programme", [])) == 1 and len(g.get("model_course", [])) == 1
              and len(g.get("codes", [])) == 1 and len(g.get("old_course", [])) == 1 and len(g.get("other", [])) == 1, sg)
        check("... from source_files and the old course - never the factory's own course\\ folder or a .csv",
              not any("course" + os.sep + "to_review" in f or f.endswith(".csv") for v in g.values() for f in v)
              and os.path.normcase(sg.get("source_root", "")) == os.path.normcase(os.path.join(master, "source_files")), sg)
        q = sg.get("question") or {}
        check("--json carries the ready pop-up question, making one first and marked Recommended",
              q.get("header") == "Sources" and len(q.get("options", [])) == 3 and "(Recommended)" in q["options"][0]["label"], q)
        check("with no builder on this computer the suggestion says what it is, where to put it and what to run by hand",
              "Course KB Builder" in sg.get("text", "") and "was not found on this computer" in sg.get("text", "")
              and "I will make it" in q["options"][0]["label"] and not sg.get("builder")
              and os.path.join(master, "source_files") in sg.get("text", ""), sg.get("text"))
        check("finding and suggesting wrote nothing", snapshot(os.path.join(tmp, "m")) == before)

        print("\n-- the factory makes the knowledge base itself, with the Course KB Builder")
        tool = os.path.join(tmp, "tool", "COURSE_KB_BUILDER", "fake_builder.py")
        w(tool, FAKE_BUILDER)
        code, out = run("find", master, "--json", builder=tool)
        sg2 = json.loads(out).get("suggestion") or {}
        check("with the builder on this computer the suggestion says the factory makes it, and the first answer is 'make it now'",
              "the factory makes it itself" in sg2.get("text", "") and "kb_tool.py build" in sg2.get("text", "")
              and "make it now" in sg2["question"]["options"][0]["label"] and sg2.get("builder") == tool, sg2.get("text"))
        code, out = run("build", master, "--course", master)
        check("build with no builder stops (exit 3), says what the builder is, and makes nothing",
              code == 3 and "was not found" in out and snapshot(os.path.join(tmp, "m")) == before, out)
        bare = os.path.join(tmp, "bare")
        w(os.path.join(bare, "notes.csv"), "x")
        code, out = run("build", bare, builder=tool)
        check("build with nothing to read stops (exit 2)", code == 2 and "nothing to make a knowledge base from" in out, out)
        made = os.path.join(tmp, "made", "IGF basic")
        for rel in ("source_files/IGF CODE 2016.pdf", "source_files/Study programme.pdf", "old course/ch1.pptx"):
            w(os.path.join(made, rel), "x")
        w(os.path.join(made, "source_files", "BREAK"), "x")
        code, out = run("build", made, "--course", made, builder=tool)
        check("a builder that ends with no knowledge base is a stop (exit 5), and no decision is recorded",
              code == 5 and "left no knowledge base" in out
              and not os.path.exists(os.path.join(made, "course", "working_claude", "intake.json")), out)
        os.remove(os.path.join(made, "source_files", "BREAK"))
        code, out = run("build", made, "--course", made, builder=tool)
        kb_made = os.path.join(made, "source_files", "KNOWLEDGE_BASE")
        d = (json.load(io.open(os.path.join(made, "course", "working_claude", "intake.json"), encoding="utf-8"))
             if os.path.isfile(os.path.join(made, "course", "working_claude", "intake.json")) else {}).get("knowledge_base_decision") or {}
        check("build runs the builder with no window on source_files, and the knowledge base is there",
              code == 0 and os.path.isfile(os.path.join(kb_made, "SOURCE_MANIFEST.json")) and "Knowledge base made" in out, out)
        check("... the decision is recorded as built, with its kind - nothing is asked",
              d.get("answer") == "built" and d.get("format") == "course_source_processor"
              and os.path.normcase(d.get("path", "")) == os.path.normcase(kb_made), d)
        code, out = run("find", made)
        check("... and find now finds it", code == 0 and "KNOWLEDGE_BASE" in out, out)
        code, out = run("build", made, "--course", made, builder=tool)
        check("a second build refreshes it", code == 0 and "Refreshing" in out, out)
        shutil.rmtree(os.path.join(tmp, "tool")); shutil.rmtree(os.path.join(tmp, "bare")); shutil.rmtree(os.path.join(tmp, "made"))

        wc = os.path.join(master, "course")
        code, out = run("decision", master)
        check("no decision yet: decision with no answer says so (exit 1)", code == 1 and "none recorded" in out, out)
        code, out = run("decision", master, "--declined", "  ")
        check("declined needs the operator's reason", code == 2 and "reason" in out, out)
        code, out = run("decision", master, "--yes", os.path.join(master, "source_files"))
        check("--yes refuses a folder that is not a knowledge base", code == 2 and "not a knowledge base" in out, out)
        code, out = run("decision", master, "--declined", "the programme is two pages; we read it directly")
        check("declined is refused while source_files holds files to build from: no knowledge base, no script",
              code == 2 and "built, not declined" in out and "kb_tool.py build" in out
              and not os.path.exists(os.path.join(wc, "working_claude", "intake.json")), out)
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), "scripts"))
        import course_gate
        w(os.path.join(wc, "working_claude", "intake.json"), json.dumps({"knowledge_base_decision": {
            "answer": "declined", "reason": "written by hand", "decided": "2026-12-02"}}))
        check("... and course_gate does not take one written by hand either",
              course_gate.kb_decision(wc) is None and "source_files holds files" in course_gate.kb_problem(wc))
        bare = os.path.join(tmp, "nosources")
        os.makedirs(os.path.join(bare, "source_files"))
        code, out = run("decision", bare, "--declined", "the programme is two pages; we read it directly")
        ip = next((p for p in (os.path.join(bare, "course", "working_claude", "intake.json"),
                               os.path.join(bare, "working_claude", "intake.json")) if os.path.isfile(p)), None)
        check("... a folder with nothing to build from may decline", ip is not None, out)
        intake = json.load(io.open(ip, encoding="utf-8")) if ip else {}
        d = intake.get("knowledge_base_decision") or {}
        check("with nothing to build from, declined with the reason is recorded in course\\working_claude\\intake.json, and in 'asked'",
              code == 0 and d.get("answer") == "declined" and d.get("reason", "").startswith("the programme is two pages")
              and any(x.get("question") == "knowledge base" for x in intake.get("asked", [])), (out, intake))
        check("course_gate reads the decision", (course_gate.kb_decision(os.path.dirname(os.path.dirname(ip)) if ip else bare) or {}).get("answer") == "declined")
        code, out = run("decision", master, "--built", os.path.join(course, "materials", "KNOWLEDGE_BASE"))
        d = json.load(io.open(os.path.join(wc, "working_claude", "intake.json"), encoding="utf-8")).get("knowledge_base_decision")
        check("--built records the new knowledge base with its kind", code == 0 and d["answer"] == "built"
              and d["format"] == "course_source_processor" and "reason" not in d, d)
        check("... and the knowledge base itself was never written to",
              not os.path.exists(os.path.join(course, "materials", "KNOWLEDGE_BASE", "intake.json")))
        legacy = os.path.join(tmp, "legacy")
        w(os.path.join(legacy, "working_claude", "intake.json"), json.dumps(
            {"knowledge_base": [{"path": "C:\\a\\KNOWLEDGE_BASE", "format": "course_source_processor"}]}))
        check("2.73.0 an intake field naming a knowledge base is NOT a decision - only kb_tool.py decision's record is",
              course_gate.kb_decision(legacy) is None and "intake field" in course_gate.kb_problem(legacy))
        built_later = os.path.join(tmp, "not_yet", "KNOWLEDGE_BASE")
        w(os.path.join(legacy, "working_claude", "intake.json"), json.dumps(
            {"knowledge_base": {"path": built_later, "status": "being built"},
             "knowledge_base_decision": {"answer": "built", "path": built_later, "format": "course_source_processor",
                                         "decided": "2026-10-27"}}))
        check("... a decision naming a knowledge base not built yet is no decision (chem advanced, 2026-10-27)",
              course_gate.kb_decision(legacy) is None and "not a knowledge base" in course_gate.kb_problem(legacy))
        check("... and the gate says so", any("not a knowledge base" in p for p in course_gate.problems(legacy)))
        build_csp(os.path.dirname(built_later))
        check("... once it is built, the same record opens the gate", (course_gate.kb_decision(legacy) or {}).get("answer") == "built")
        w(os.path.join(legacy, "working_claude", "intake.json"), json.dumps(
            {"knowledge_base_decision": {"answer": "built", "path": built_later}}))
        check("... a record without its date (not written by kb_tool.py) is no decision", course_gate.kb_decision(legacy) is None)
        w(os.path.join(legacy, "working_claude", "intake.json"), json.dumps({"programme": "x.pdf"}))
        check("... an intake that never asked is no decision", course_gate.kb_decision(legacy) is None)

        print("\n-- a wrong --course is refused, never made up (2.48.1)")
        master = os.path.join(tmp, "Kursi", "Drošības pamatkurss")
        w(os.path.join(master, "source_files", "IGF CODE.pdf"), "x")
        build_csp(master)                                                    # master\KNOWLEDGE_BASE
        kb = build_docling(os.path.join(master, "knowledge_base_existing", "gas-basic"))
        before = snapshot(master)
        kbs_before = [snapshot(os.path.join(master, d)) for d in ("KNOWLEDGE_BASE", "knowledge_base_existing", "source_files")]
        stray =os.path.join(master, "knowledge_base_existing", "GAS")
        code, out = run("search", kb, "sulphur", "--course", stray)
        check("a --course that does not exist is refused and not made (it was made beside the knowledge base)",
              code == 2 and not os.path.exists(stray) and snapshot(master) == before, out)
        check("... and the refusal names the course folder it should have been",
              os.path.join(master, "course") in out, out)
        code, out = run("search", kb, "sulphur", "--course", "gas_advanced_x", cwd=os.path.dirname(HERE))
        check("a relative --course run from the factory's kb\\ folder is refused, nothing made in the factory",
              code == 2 and not os.path.exists(os.path.join(os.path.dirname(HERE), "gas_advanced_x")), out)
        check("a folder inside the factory is never a course folder, even one that looks like one",
              "inside the factory" in (kb_tool.not_here(os.path.join(os.path.dirname(HERE), "gas-advanced")) or ""))
        os.makedirs(os.path.join(stray, "working_claude"))                   # what the earlier run left
        code, out = run("search", kb, "sulphur", "--course", stray)
        check("a course-looking folder inside a knowledge_base* folder is refused",
              code == 2 and "inside a knowledge base" in out and os.listdir(os.path.join(stray, "working_claude")) == [], out)
        shutil.rmtree(stray)
        code, out = run("search", kb, "sulphur", "--course", os.path.join(master, "source_files"))
        check("source_files is not a course folder", code == 2 and snapshot(master) == before, out)
        code, out = run("search", kb, "sulphur", "--course", master)
        packs = os.path.join(master, "course", "working_claude", "retrieval")
        check("the master folder -> the pack goes to its course\\working_claude\\retrieval",
              code == 0 and os.path.isdir(packs) and len(os.listdir(packs)) == 1, out)
        check("... and neither knowledge base nor source_files changed", kbs_before == [
            snapshot(os.path.join(master, d)) for d in ("KNOWLEDGE_BASE", "knowledge_base_existing", "source_files")])

        print("\n-- the search reads a query the way the index was built (digits kept)")
        kd = build_csp_digits(os.path.join(tmp, "digits"))
        top = lambda q: (kb_tool.search_csp(kd, q, 1, set()) or [{}])[0].get("file")
        check("'H2S exposure limit' finds the chunk about H2S", top("H2S exposure limit") == "gas.pdf", top("H2S exposure limit"))
        check("'boiling point -162' finds the chunk with 162", top("boiling point -162") == "lng.pdf", top("boiling point -162"))
        check("'CO2 fire extinguishing' keeps co2 as one term", top("CO2 fire extinguishing") == "other.pdf")
        check("a Course Source Processor index is tokenized with digits, its stop words, and no number over 4 digits",
              kb_tool.toks_for({"index_version": 5})("The H2S in 162 and 123456") == ["h2s", "162"],
              kb_tool.toks_for({"index_version": 5})("The H2S in 162 and 123456"))
        check("an index with no version and no tokenizer is read the same way", kb_tool.toks_for({})("O2 content") == ["o2", "content"])
        check("any other tokenizer keeps the letters-only rule",
              kb_tool.toks_for({"index_version": 6, "tokenizer": "x-1"})("H2S limit 162") == ["limit"],
              kb_tool.toks_for({"index_version": 6, "tokenizer": "x-1"})("H2S limit 162"))

        print("\n-- read_report sorts every status")
        rr = os.path.join(tmp, "rr")
        w(os.path.join(rr, "SOURCE_MANIFEST.json"), json.dumps({"sources": [
            {"status": "ok"}, {"status": "ocr_applied"}, {"status": "ok_with_gaps"}, {"status": "duplicate"},
            {"status": "duplicate"}, {"status": "needs_ocr"}, {"status": "failed"}, {"status": "empty"},
            {"status": "ok", "error": "boom"}, {}]}))
        check("whole / gaps / not read / copies: ok + ocr_applied + no status, gaps, needs_ocr + failed + empty + error, duplicates",
              kb_tool.read_report(rr) == (3, 1, 4, 2), kb_tool.read_report(rr))

        print("\n-- the engine switch: --engine auto | factory | exe")
        eng = os.path.join(tmp, "eng", "IGF basic")
        for rel in ("source_files/IGF CODE 2016.pdf", "source_files/Study programme.pdf", "old course/ch1.pptx"):
            w(os.path.join(eng, rel), "x")
        exe = os.path.join(tmp, "engtool", "COURSE_KB_BUILDER", "fake_builder.py")
        fac = os.path.join(tmp, "engtool", "kb_build.py")
        w(exe, FAKE_BUILDER)
        w(fac, FAKE_FACTORY)
        kb_eng = os.path.join(eng, "source_files", "KNOWLEDGE_BASE")
        code, out = run("build", eng, "--engine", "factory", script=fac)
        check("--engine factory runs the stand-in kb_build.py on the source root and echoes its progress",
              code == 0 and os.path.isfile(os.path.join(kb_eng, "SOURCE_MANIFEST.json")) and "the factory's own builder" in out
              and "[3/3]" in out and "Knowledge base made" in out, out)
        check("... the summary sorts the manifest: 2 read whole, 1 with gaps, 2 not read, and 2 copies of another file as their own count",
              "2 read whole, 1 with gaps" in out and "2 not read" in out and "2 copies of another file" in out, out)
        shutil.rmtree(kb_eng)
        code, out = run("build", eng, "--engine", "factory", script=fac, builder=exe)
        check("--engine factory ignores the exe even when it is there", code == 0 and "the factory's own builder" in out, out)
        shutil.rmtree(kb_eng)
        code, out = run("build", eng, script=fac, builder=exe)
        check("auto tries the factory's builder first when both are there", code == 0 and "the factory's own builder" in out, out)
        shutil.rmtree(kb_eng)
        code, out = run("build", eng, script=fac)
        check("auto falls back to the factory's builder when there is no exe", code == 0 and "the factory's own builder" in out, out)
        args = lambda: io.open(os.path.join(kb_eng, "ARGS.txt"), encoding="utf-8").read()
        check("... with no found sources it reads source_files alone", "--also" not in args(), args())
        shutil.rmtree(kb_eng)
        found = os.path.join(eng, "course", "found_sources")
        w(os.path.join(found, "research.md"), "# Research\n\n## SAFE-1\n\nSource: x, accessed 2026-12-02.\n")
        code, out = run("build", eng, "--course", os.path.join(eng, "course"), script=fac)
        check("the sources the factory found itself (course\\found_sources, since source_files is read only) are read "
              "into the same knowledge base", code == 0 and args() == "--also " + found and "found itself" in out, args())
        shutil.rmtree(kb_eng)
        code, out = run("build", eng, script=fac, engine="factory", builder=exe)
        check("NOVIKONTAS_KB_ENGINE sets the engine when --engine is not given", code == 0 and "the factory's own builder" in out, out)
        shutil.rmtree(kb_eng)
        code, out = run("build", eng, "--engine", "exe", script=fac, builder=exe)
        check("--engine exe ignores the factory's builder", code == 0 and "the factory's own builder" not in out, out)
        shutil.rmtree(kb_eng)
        code, out = run("build", eng, "--engine", "exe", script=fac)
        check("--engine exe with no exe stops (exit 3) and does not fall back", code == 3 and "was not found" in out
              and not os.path.exists(kb_eng), out)
        code, out = run("build", eng, "--engine", "factory")
        check("--engine factory with no builder stops (exit 3) and says how to install PyMuPDF",
              code == 3 and "pip install pymupdf" in out and not os.path.exists(kb_eng), out)
        code, out = run("build", eng)
        check("auto with neither stops (exit 3) and gives both remedies",
              code == 3 and "pip install pymupdf" in out and "COURSE_KB_BUILDER" in out and not os.path.exists(kb_eng), out)
        calls = []
        got = kb_tool.ensure_pymupdf(runner=lambda c: calls.append(c) or 0, ok=lambda: False)
        check("PyMuPDF missing: it is installed with pip, nothing asked, and checked in a new interpreter",
              got is True and len(calls) == 2 and calls[0][1:4] == ["-m", "pip", "install"]
              and any(x.startswith("pymupdf") for x in calls[0]) and calls[1][1] == "-c", calls)
        calls = []
        check("... already there: nothing is installed",
              kb_tool.ensure_pymupdf(runner=lambda c: calls.append(c) or 0, ok=lambda: True) is True and not calls, calls)
        check("... pip fails (no network): said as not available, never an exception",
              kb_tool.ensure_pymupdf(runner=lambda c: 1, ok=lambda: False) is False)
        os.environ["NOVIKONTAS_OFFLINE"] = "1"
        calls = []
        check("... NOVIKONTAS_OFFLINE=1: nothing is fetched",
              kb_tool.ensure_pymupdf(runner=lambda c: calls.append(c) or 0, ok=lambda: False) is False and not calls, calls)
        del os.environ["NOVIKONTAS_OFFLINE"]
        w(os.path.join(eng, "source_files", "BREAK"), "x")
        code, out = run("build", eng, "--engine", "factory", script=fac)
        check("a factory builder that fails is a stop (exit 5)", code == 5 and "left no knowledge base" in out, out)
        os.remove(os.path.join(eng, "source_files", "BREAK"))
        code, out = run("find", eng, "--json", script=fac)
        sg3 = json.loads(out).get("suggestion") or {}
        check("the suggestion names the engine build would use (factory when only it is there)",
              sg3.get("engine") == "factory" and sg3.get("builder") == fac, sg3.get("text"))
        code, out = run("find", eng, "--json", script=fac, builder=exe)
        check("... and the factory's when both are there", (json.loads(out).get("suggestion") or {}).get("engine") == "factory", out)
        saved = (kb_tool.ENGINE_ORDER, dict(os.environ))
        try:
            os.environ.update(NOVIKONTAS_KB_BUILD_SCRIPT=fac, NOVIKONTAS_KB_BUILDER=exe)
            os.environ.pop("NOVIKONTAS_KB_ENGINE", None)
            kb_tool.ENGINE_ORDER = ("factory", "exe")
            check("ENGINE_ORDER decides which engine auto tries first", kb_tool.choose_engine(eng)[0] == "factory")
            kb_tool.ENGINE_ORDER = ("exe", "factory")
            check("... the other way round too", kb_tool.choose_engine(eng)[0] == "exe")
            kb_tool.ENGINE_ORDER = ("factory", "exe")
        finally:
            kb_tool.ENGINE_ORDER = saved[0]
            os.environ.clear()
            os.environ.update(saved[1])
        shutil.rmtree(os.path.join(tmp, "eng")); shutil.rmtree(os.path.join(tmp, "engtool"))

        print("\n-- cites: every slide's src is a passage of the knowledge base")
        ckb = os.path.join(tmp, "citekb")
        os.makedirs(os.path.join(ckb, "sources"))
        w(os.path.join(ckb, "SOURCE_MANIFEST.json"), json.dumps({"sources": [
            {"original_filename": "IGF_Code_2016.pdf", "unit_count": 200}, {"original_filename": "electrical.md", "unit_count": 4}]}))
        sp = os.path.join(tmp, "M01.json")
        w(sp, json.dumps({"screens": [
            {"id": "s01", "kind": "slide", "src": ["IGF_Code_2016.pdf p.112", "electrical.md — section 3"]},
            {"id": "s02", "kind": "slide", "src": ["IGF_Code_2016.pdf p.900", "SOLAS.pdf p.4", "the IGF Code"]},
            {"id": "s03", "kind": "slide"}]}))
        bad = kb_tool.cite_problems(ckb, json.load(io.open(sp, encoding="utf-8")))
        check("a src the search printed passes; a page past the end, a file not in the KB and an unreadable src are named",
              [(s, why.split(" ")[0]) for s, _src, why in bad] == [("s02", "IGF_Code_2016.pdf"), ("s02", "no"), ("s02", "not")], bad)
        code, out = run("cites", ckb, "--script", sp)
        check("cites exits 1 on them and counts the slides that cite nothing", code == 1 and "3 cited passage(s)" in out
              and "1 of 3 slides cite nothing (s03)" in out, out)

        print("\n-- not a knowledge base")
        code, out = run("detect", tmp)
        check("a plain folder is refused plainly", code == 2, out)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    print("\n" + "=" * 72)
    print("%d passed, %d failed" % (len(PASS), len(FAIL)))
    if FAIL:
        return 1
    print("\nBoth kinds of knowledge base are read, copies and editions are sorted out before anything is\n"
          "cited, the operator's choice of edition is obeyed, and the knowledge base is never written to.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
