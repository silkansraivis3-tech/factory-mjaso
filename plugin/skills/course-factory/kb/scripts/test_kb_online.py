# -*- coding: utf-8 -*-
"""test_kb_online - the online Knowledge Base is searched first, and the course's own sources after it (kb_online.py).

    python test_kb_online.py

Pinned:
  * what the agent saves keeps its source: document, edition, node id, page, text, the query and the date; a hit of a
    document that is not retrievalReady, a heading with no text and a query not in English are left out or refused;
  * the order: a saved passage that answers the query ends the search (the course's own knowledge base is not
    searched); nothing found, coverage limited, the service offline or never searched -> step 2, with the reason;
  * `cites` and the fact-check record accept "KB: <document> (<edition>) p.<page> node <id>" for a saved passage, and
    refuse one the course never saved, a wrong page and a wrong node;
  * fact_check proves a claim an online passage says word for word, puts online passages first and accepts their quotes;
  * an online book beside an edition of it in the course's sources is an edition question, and the operator's answer
    leaves the superseded one out of the search;
  * kb_coverage counts an online passage that covers a sub-topic.
"""
from __future__ import annotations

import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from collections import Counter

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(os.path.dirname(os.path.dirname(HERE)), "scripts")
TOOL = os.path.join(HERE, "kb_tool.py")
sys.path.insert(0, HERE)
sys.path.insert(0, SCRIPTS)
import kb_online  # noqa: E402
import kb_tool  # noqa: E402

os.environ["NOVIKONTAS_AGENT_ROLE"] = "fact-checker"
PASS, FAIL = [], []
TODAY = "2026-12-17"
LOCAL = {"ICS Tanker Safety Guide Liquefied Gas 2018.pdf":
         "Reliquefaction plant returns boil-off vapour to the cargo tanks as liquid, so the cargo pressure stays down.",
         "Fire notes.pdf": "An airlock is a space between two gastight doors that keeps gas out of the accommodation."}
HIT = {"document": "SOLAS Consolidated Edition", "document_id": "d-solas", "version": "2020", "node_id": "4711", "page": 212,
       "heading": "Chapter II-2 > Regulation 4", "retrievalReady": True,
       "text": "Fixed gas detection systems shall be fitted in cargo pump rooms and shall give an alarm when the "
               "concentration of hydrocarbon gas reaches a pre-set level."}


def check(name, ok, detail=""):
    (PASS if ok else FAIL).append(name)
    print(("  ok    " if ok else "  FAIL  ") + name + (("  -> " + str(detail)[:600]) if detail and not ok else ""))


def w(p, s):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with io.open(p, "w", encoding="utf-8", newline="\n") as f:
        f.write(s)


def make_kb(root):
    """a Course Source Processor knowledge base: manifest, sources/ and its BM25 index"""
    kb = os.path.join(root, "KNOWLEDGE_BASE")
    os.makedirs(os.path.join(kb, "sources"))
    w(os.path.join(kb, "SOURCE_MANIFEST.json"), json.dumps({"sources": [
        {"source_path": "source_files/" + f, "original_filename": f, "unit_count": 300, "sha256": str(i)}
        for i, f in enumerate(LOCAL)]}))
    chunks, lines, off, df, post = [], [], 0, Counter(), {}
    for i, (f, t) in enumerate(LOCAL.items()):
        rec = {"source_filename": f, "source_path": "source_files/" + f, "page_start": 40 + i, "page_end": 40 + i, "text": t}
        line = (json.dumps(rec) + "\n").encode("utf-8")
        toks = kb_tool.toks_for({})(t)
        chunks.append({"sp": rec["source_path"], "n": len(toks), "nav": 0, "off": off, "bytes": len(line)})
        for x, n in Counter(toks).items():
            df[x] += 1
            post.setdefault(x, []).append([i, n])
        lines.append(line)
        off += len(line)
    w(os.path.join(kb, "search_index", "index.json"), json.dumps({
        "index_version": 5, "chunk_count": len(chunks), "bm25": {"k1": 1.2, "b": 0.75}, "min_token_length": 2,
        "avg_tokens_per_chunk": sum(c["n"] for c in chunks) / float(len(chunks)), "chunks": chunks, "df": dict(df),
        "postings": post}))
    with open(os.path.join(kb, "search_index", "chunks.jsonl"), "wb") as f:
        f.write(b"".join(lines))
    return kb


def run(*a):
    p = subprocess.run([sys.executable, TOOL] + list(a), capture_output=True, text=True, encoding="utf-8", errors="replace")
    return p.returncode, p.stdout + p.stderr


def save(course, tmp, data):
    p = os.path.join(tmp, "save.json")
    w(p, json.dumps(data))
    return run("online", "save", "--course", course, "--file", p)


def pack(course, q, kb, *extra):
    code, out = run("search", kb, q, "--course", course, *extra)
    path = out.strip().splitlines()[-1].strip()
    return code, out, io.open(path, encoding="utf-8").read() if os.path.isfile(path) else ""


def main():
    tmp = tempfile.mkdtemp(prefix="kb_online_")
    try:
        kb = make_kb(os.path.join(tmp, "material"))
        course = os.path.join(tmp, "material", "course")
        os.makedirs(os.path.join(course, "working_claude", "script"))
        code, out = run("sources", kb, "--course", course)
        check("the course's own knowledge base is recorded", code == 0, out)

        print("-- never searched online: steps 2-4, said in one line")
        code, out, txt = pack(course, "reliquefaction plant boil-off", kb)
        check("the search says step 1 was not searched and goes to step 2",
              "Step 1 - the online Knowledge Base was not searched for this course" in out and "Step 2" in out, out)
        check("... and step 2 finds the course's own passage", "ICS Tanker Safety Guide Liquefied Gas 2018.pdf" in txt, txt[:400])

        print("-- saving what the agent read")
        code, out = save(course, tmp, [
            {"query": "gas detection pump room alarm", "coverage": "adequate", "seconds": 2.5, "hits": [
                HIT,
                dict(HIT, node_id="9", document_id="d-test", document="SOLAS test upload", retrievalReady=False),
                dict(HIT, node_id="1616", text="Hierarchy: SOLAS > II-2\nNode title: 1616"),
                dict(HIT, node_id="77", page=None)]},
            {"query": "airlock between gastight doors", "coverage": "limited", "seconds": 3.5, "hits": [
                dict(HIT, node_id="5000", page=230, text="Fire doors in main vertical zones shall be self-closing and "
                                                          "able to close against an inclination of 3.5 degrees.")]},
            {"query": "membrane tank secondary barrier", "outcome": "offline"},
            {"query": "mazgāšanas sistēma", "hits": [HIT]}])
        st = kb_online.load(kb_online.store_path(course))
        p = next((x for x in st["passages"] if x["node_id"] == "4711"), {})
        check("a kept passage records document, edition, node, page, text, query and date",
              (p.get("document"), p.get("version"), p.get("page"), p.get("query"), bool(p.get("text"))) ==
              ("SOLAS Consolidated Edition", "2020", 212, "gas detection pump room alarm", True) and p.get("searched"), p)
        check("not retrievalReady, a heading with no text and a hit with no page are left out, each with why",
              {x["node_id"] for x in st["passages"]} == {"4711", "5000"} and "retrievalReady" in out
              and "heading with no text" in out and "no page" in out, out)
        check("a query not in English is refused", code == 1 and "in English" in out, out)
        outcomes = {s["query"]: s["outcome"] for s in st["searches"]}
        check("each search keeps its outcome: found, limited, offline",
              outcomes == {"gas detection pump room alarm": "found", "airlock between gastight doors": "limited",
                           "membrane tank secondary barrier": "offline"}, outcomes)

        print("-- the order")
        code, out, txt = pack(course, "gas detection pump room alarm", kb)
        check("found online: the pack holds the online passage with its citation",
              "Step 1 - the online Knowledge Base answers this: no further search" in out
              and "KB: SOLAS Consolidated Edition (2020) p.212 node 4711" in txt, out + txt[:500])
        check("... and the course's own knowledge base is not searched", "Fire notes.pdf" not in txt and "Step 2" not in txt, txt)
        code, out, txt = pack(course, "airlock between gastight doors", kb)
        check("coverage limited: step 2 is searched, and says why", "coverage: limited" in out and "Fire notes.pdf" in txt, out)
        code, out, txt = pack(course, "membrane tank secondary barrier", kb)
        check("offline: step 2, and says so", "could not be reached" in out and "Step 2" in out, out)
        code, out, txt = pack(course, "reliquefaction plant boil-off", kb)
        check("nothing saved says it: step 2", "no saved passage" in out and "Tanker Safety Guide" in txt, out)
        code, out, txt = pack(course, "gas detection pump room alarm", kb, "--local")
        check("--local leaves step 1 out", "Step 2" in out and "node 4711" not in txt, out)
        code, out = run("online", "check", "gas detection pump room alarm", "--course", course)
        check("online check: found exits 0 with the citation", code == 0 and "node 4711" in out, out)
        code, out = run("online", "check", "reliquefaction plant", "--course", course)
        check("online check: not found exits 1 and names step 2", code == 1 and "step 2" in out, out)
        code, out = run("online", "status", "--course", course)
        check("status counts passages, outcomes and seconds a search",
              "2 passage(s)" in out and "1 found" in out and "1 limited" in out and "3.0 s a search" in out, out)

        print("-- citations")
        script = {"module": 1, "title": "Gas", "operator_language": "en", "status": "draft", "screens": [
            {"id": "s01", "kind": "slide", "title": "Detection", "minutes": 2,
             "text": "Fixed gas detection systems shall be fitted in cargo pump rooms.",
             "src": ["KB: SOLAS Consolidated Edition (2020) p.212 node 4711", "ICS Tanker Safety Guide Liquefied Gas 2018.pdf p.40"]},
            {"id": "s02", "kind": "slide", "title": "Wrong", "text": "x", "minutes": 1,
             "src": ["KB: SOLAS Consolidated Edition (2020) p.213 node 4711", "KB: SOLAS Consolidated Edition (2020) p.212 node 1",
                     "KB: IGC Code p.5 node 3", "KB: SOLAS"]}]}
        sp = os.path.join(course, "working_claude", "script", "M01.json")
        w(sp, json.dumps(script))
        bad = kb_tool.cite_problems(kb, script, kb_online.passages(course))
        check("a saved online passage and a local page pass; a wrong page, a wrong node, an unsaved book and a bare name do not",
              [s for s, _src, _why in bad] == ["s02"] * 4 and not any(s == "s01" for s, _x, _y in bad), bad)
        code, out = run("cites", kb, "--script", sp)
        check("cites reads the course's saved passages beside the script", code == 1 and "4 cited passage(s)" in out, out)

        print("-- the fact check")
        import content_script as cs
        import fact_check as fc
        script["screens"] = script["screens"][:1]
        cs.save(cs.paths(course, 1)["script"], script)
        st, new, auto = fc.prepare(course, 1)
        row = next(iter(st["claims"].values()))
        check("a claim an online passage says word for word is proved, citing it",
              row.get("verdict") == "found" and row.get("source") == "KB: SOLAS Consolidated Edition (2020) p.212 node 4711", row)
        ix = fc.Index(fc.course_kbs(course), course)
        first = (ix.search("gas detection pump room alarm", 3) or [{}])[0]
        check("the online passage comes first", first.get("src", "").startswith("KB: "), first)
        check("an online quote is held word for word", ix.holds("give an alarm when the concentration of hydrocarbon gas")
              and ix.says("give an alarm when the concentration of hydrocarbon gas", "KB: SOLAS Consolidated Edition (2020) p.212 node 4711"))

        print("-- editions")
        code, out = save(course, tmp, {"query": "tanker safety cargo handling", "coverage": "adequate", "hits": [
            dict(HIT, document="Tanker Safety Guide.pdf", document_id="d-tsg", version="1995", node_id="12", page=30,
                 text="The cargo handling plan shall be agreed between ship and terminal before any transfer starts.")]})
        groups = kb_online.load(kb_online.store_path(course)).get("edition_groups") or []
        g = next((x for x in groups if any(m.startswith("online:Tanker Safety Guide") for m in x["members"])), None)
        check("an online book beside its other edition in the course's sources is an edition question",
              g is not None and "edition question" in out and any("2018" in m for m in g["members"]), (out, groups))
        if g:
            local = next(m for m in g["members"] if not m.startswith("online:"))
            code, out = run("decide", course, "--keep", local)
            check("the operator's answer is recorded", code == 0, out)
            state, _hits, _why = kb_online.answer(course, "cargo handling plan agreed ship terminal", kb_tool.superseded(course))
            check("... and the superseded online edition no longer answers", state == "next", state)

        print("-- kb_coverage")
        import kb_coverage
        s = kb_coverage._OnlineSearcher(kb_online.passages(course))
        share, words, where, missing = kb_coverage.score(s, "Gas detection in cargo pump rooms", set())
        check("an online passage covers a sub-topic, named by its citation", share >= kb_coverage.COVERED
              and (where or "").startswith("KB: SOLAS"), (share, where, missing))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("\n%d passed, %d failed" % (len(PASS), len(FAIL)))
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
