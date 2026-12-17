#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Read a course knowledge base - either kind - without ever writing into it.

    kb_tool.py find    <course folder> [--json]
    kb_tool.py detect  <kb folder>
    kb_tool.py sources <kb folder> --course <course folder> [--json]
    kb_tool.py decide  <course folder> --keep "<source path>" [--keep ...] [--different "<group id>" ...]
    kb_tool.py decision <course folder> --yes <kb> | --built <kb> | --declined "<reason>"
    kb_tool.py search  <kb folder> "<what you are looking for>" --course <course folder> [--top 12] [--all] [--stdout] [--local]
                       step 1 first: a saved passage of the online Knowledge Base that answers it ends the search there
    kb_tool.py online  save|documents --course <course folder> --file <what the connector returned, as JSON>
    kb_tool.py online  check "<words>" --course <course folder>   step 1 for one query: found (exit 0) or go on (exit 1)
    kb_tool.py online  status --course <course folder>
    kb_tool.py build   <source folder> [--course <course folder>] [--engine auto|factory|exe] [--builder <folder>]
    kb_tool.py cites   <kb folder> --script <working_claude/script/MNN.json>
                       every slide's "src" names a real passage (file + page / section / slide / sheet); exit 1 if not

WHY THIS EXISTS
Until 2.13.0 the factory assumed every knowledge base was a docling extraction, and the owner's
own tool - the Course Source Processor - was unknown to it. Both are read here, by their files:

  COURSE SOURCE PROCESSOR   SOURCE_MANIFEST.json + COURSE_INDEX.md at the top, sources/<name>/
                            {document.md, metadata.json, tables/, images/}, search_index/
                            {index.json, chunks.jsonl}. The index already holds BM25 postings and
                            the byte offset of every piece, so a search reads a few pieces, not books.
  DOCLING                   00_INDEX/SOURCE_MANIFEST.json, and one folder per source with
                            content.md, chunks.jsonl, source_metadata.json. content.md can be over a
                            megabyte and is never read whole.

WHAT IT DOES
  find      every knowledge base in the course folder, its sub-folders and one level up - by its
            files, never by its name. Writes nothing. One found: used. Several: a ready question. (2.13.1)
            None: the factory SUGGESTS making one, unasked - what it is, which of the folder's files it would
            be built from, how (`build`, or by hand where the builder is not on this computer), and what the
            course loses without it - with a ready pop-up question in --json. (2.42.0)
  build     makes the knowledge base itself: finds the Course KB Builder on this computer (the owner's
            program, BUILD_KNOWLEDGE_BASE.exe - the Course Source Processor), runs it with no window on the
            course's source files, waits, says how many sources it holds and records the decision with --course.
            A second run reads only what changed. No builder found: exit 3, and `find` says what to tell the
            operator.
  decision  records the operator's answer in intake.json - yes / built / declined with their reason - so
            it is asked once. Every module waits for it (scripts/course_gate.py). (2.42.0)
  sources   lists every source; groups EXACT duplicates (same file content - cited once, no
            question needed) and LIKELY EDITIONS of one publication (MARPOL 2022 beside an older
            MARPOL; "SIGGTO LGHP (4th)" beside "SIGTTO liquified gas handling principles"). For
            each edition group it writes a ready pop-up question - "which edition is current?" -
            into <course>/working_claude/kb_sources.json. The operator answers; `decide` records it.
            The file is rewritten only when what it holds changes (a re-run never touches it), and it
            keeps one entry per knowledge base - a run on one never drops another's.
  decide    records the operator's answer in <course>/_factory/intake.json: which one is current,
            or that the group is really different publications.
  search    ranks pieces with the knowledge base's own index (BM25) and writes a retrieval pack -
            the matching extracts with file and page - into course/working_claude/retrieval/. Sources the
            operator marked as not current, and exact duplicates, are left out (--all keeps them).
            It writes nothing else - never kb_sources.json or intake.json - and nothing at all with --stdout,
            so an agent that only reads can search without touching the course.
  online    step 1, the online Knowledge Base (the "Knowledge Base" connector, kb_online.py): the agent searches it and
            saves the passages it opened; `search`, `cites`, fact_check.py and kb_coverage.py read them as a source.

WHAT IT NEVER DOES
Write inside the knowledge base (L14). Every write goes to the course folder, and a course folder
inside the knowledge base is refused. `build` starts the builder, and the builder writes its own
KNOWLEDGE_BASE folder beside the files it read - no source file is changed. The SEARCH program writes its packs into the knowledge
base's own retrieval/ folder; this one does not.
Make up a course folder (2.48.1). --course must be an existing master folder or its course/ folder,
outside the factory and every knowledge base; anything else stops with the folder it should have been.
"""
from __future__ import annotations

import argparse
import difflib
import hashlib
import importlib.util
import io
import json
import math
import os
import re
import subprocess
import sys
import threading
import time
from collections import Counter, defaultdict
from datetime import date

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kb_online  # noqa: E402

TOKEN = re.compile(r"[^\W\d_]{2,}", re.U)
STOP = set("""a an and are as at be by for from has have in is it its of on or that the this to was
were will with which into than then there these those not no but can may shall should such""".split())


# ------------------------------------------------------------------ format detection
def detect(kb):
    if os.path.isfile(os.path.join(kb, "SOURCE_MANIFEST.json")) and os.path.isdir(os.path.join(kb, "sources")):
        return "course_source_processor"
    if os.path.isfile(os.path.join(kb, "00_INDEX", "SOURCE_MANIFEST.json")):
        return "docling"
    return None


def load_json(p):
    with io.open(p, encoding="utf-8") as f:
        return json.load(f)


def inside(child, parent):
    c = os.path.normcase(os.path.abspath(child))
    p = os.path.normcase(os.path.abspath(parent))
    return c == p or c.startswith(p.rstrip("\\/") + os.sep)


# ------------------------------------------------------------------ source inventory
def inventory(kb, fmt):
    """One row per source: path, file, title, sha256, the tool's own duplicate mark."""
    rows = []
    if fmt == "course_source_processor":
        for s in load_json(os.path.join(kb, "SOURCE_MANIFEST.json"))["sources"]:
            title = ""
            meta = os.path.join(kb, s.get("output_folder") or "", "metadata.json")
            if s.get("output_folder") and os.path.isfile(meta):
                try:
                    title = load_json(meta).get("title") or ""
                except (OSError, ValueError):
                    pass
            rows.append({"path": s["source_path"], "file": s["original_filename"], "title": title,
                         "sha256": s.get("sha256") or "", "duplicate_of": s.get("duplicate_of_path"),
                         "doc": s.get("doc_id"), "converted_from": s.get("converted_from")})
    else:
        for key, s in load_json(os.path.join(kb, "00_INDEX", "SOURCE_MANIFEST.json"))["sources"].items():
            sha = s.get("source_sha256") or ""
            out = s.get("output_directory")
            if out and not sha and os.path.isfile(os.path.join(kb, out, "source_metadata.json")):
                try:
                    sha = load_json(os.path.join(kb, out, "source_metadata.json")).get("source_sha256") or ""
                except (OSError, ValueError):
                    pass
            rows.append({"path": s.get("source_path") or key, "file": os.path.basename(s.get("source_path") or key),
                         "title": "", "sha256": sha, "duplicate_of": None, "doc": out, "converted_from": None})
    return rows


EDITION_WORDS = re.compile(r"\b(consolidated|edition|editions|ed|rev|revision|revised|version|ver|v\d+(\.\d+)*|"
                           r"\d+(st|nd|rd|th)|first|second|third|fourth|fifth|sixth|seventh|eighth|ninth|tenth|"
                           r"pdf|docx?|pptx?|final|draft|copy|new|old|updated|latest)\b")
YEAR = re.compile(r"\b(19|20)\d{2}\b")
SUPPLEMENT = re.compile(r"\b(amendment|amendments|supplement|circular|circ|corrigendum|errata|addendum|annex)\b", re.I)


def name_key(row):
    """The publication's name with its edition, year and file type taken out."""
    base = os.path.splitext(row["file"])[0]
    s = base.lower().replace("_", " ").replace("-", " ")
    s = re.sub(r"[\[\](){},]", " ", s)
    s = YEAR.sub(" ", s)
    s = re.sub(r"\bv\d+(\.\d+)*\b", " ", s)            # a version number is an edition marker
    s = EDITION_WORDS.sub(" ", s)
    # other numbers stay: "1.04" and "1.35" are two different IMO model courses
    s = re.sub(r"(?<!\d)\.|\.(?!\d)", " ", s)
    return " ".join(w for w in s.split() if w not in STOP)


def edition_hint(row):
    s = row["file"] + " " + (row["title"] or "")
    bits = YEAR.findall(s) and [m.group(0) for m in YEAR.finditer(s)] or []
    bits += re.findall(r"\b\d+(?:st|nd|rd|th)\b", s, re.I)
    return ", ".join(dict.fromkeys(bits)) or "no year or edition in the name"


def initials(words):
    return "".join(w[0] for w in words if w)


def same_publication(a, b):
    """Two name keys that are probably one publication in different editions."""
    if not a or not b:
        return False
    if a == b:
        return True
    wa, wb = a.split(), b.split()
    # different numbers are different documents: exercise 14.2.4 is not 14.2.5, model course 1.04 is not 1.35
    if {w for w in wa if any(ch.isdigit() for ch in w)} != {w for w in wb if any(ch.isdigit() for ch in w)}:
        return False
    # an acronym on one side spelling out the other: LGHP = liquified gas handling principles
    for x, y in ((wa, wb), (wb, wa)):
        for tok in x:
            if len(tok) >= 3 and len(y) >= 3:
                for i in range(len(y) - len(tok) + 1):
                    if initials(y[i:i + len(tok)]) == tok:
                        rest_x = [t for t in x if t != tok]
                        # the rest of the short name must agree with the long one (typo-tolerant)
                        if all(any(difflib.SequenceMatcher(None, r, t).ratio() >= 0.8 for t in y) for r in rest_x):
                            return True
    # word by word: identical, or a real typo (SIGTTO / SIGGTO). A short word that differs is a
    # different thing, not a typo: LNG / LPG, membrane / spherical.
    if len(wa) == len(wb):
        pairs = [(x, y) for x, y in zip(wa, wb) if x != y]
        if pairs and all(min(len(x), len(y)) >= 5 and difflib.SequenceMatcher(None, x, y).ratio() >= 0.8
                         for x, y in pairs):
            return True
    sa, sb = set(wa), set(wb)
    small, big = (sa, sb) if len(sa) <= len(sb) else (sb, sa)
    return len(small) >= 2 and small <= big and len(small) / len(big) >= 0.5


def group_sources(rows):
    exact = defaultdict(list)
    for r in rows:
        if r["sha256"]:
            exact[r["sha256"]].append(r)
    exact_groups = [g for g in exact.values() if len(g) > 1]
    # tool-marked duplicates whose sha was not given still form a group
    by_path = {r["path"]: r for r in rows}
    for r in rows:
        if r["duplicate_of"] and r["duplicate_of"] in by_path:
            pair = [by_path[r["duplicate_of"]], r]
            if not any(r in g for g in exact_groups):
                exact_groups.append(pair)
    in_exact = {id(r) for g in exact_groups for r in g[1:]}     # the extra copies

    # one representative per distinct content
    reps = [r for r in rows if id(r) not in in_exact]
    keys = {id(r): name_key(r) for r in reps}
    parent = {id(r): id(r) for r in reps}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    for i, a in enumerate(reps):
        for b in reps[i + 1:]:
            if same_publication(keys[id(a)], keys[id(b)]):
                parent[find(id(a))] = find(id(b))
    buckets = defaultdict(list)
    for r in reps:
        buckets[find(id(r))].append(r)
    edition_groups, format_copies = [], []
    for g in buckets.values():
        if len(g) < 2:
            continue
        stems = {os.path.splitext(r["file"])[0].lower() for r in g}
        exts = {os.path.splitext(r["file"])[1].lower().lstrip(".").rstrip("x") for r in g}
        if len(stems) == 1 and len(exts) == 1:      # plan.doc + plan.docx: one document, two formats
            format_copies.append(sorted(g, key=lambda r: r["file"], reverse=True))
        else:
            edition_groups.append(g)
    return exact_groups, edition_groups, format_copies


def group_id(g):
    return "ed-" + hashlib.sha1("|".join(sorted(r["path"] for r in g)).encode("utf-8")).hexdigest()[:8]


def question_for(g):
    """A ready pop-up question (the ask-question tool: 2-4 options, header <= 12 characters)."""
    opts = []
    for r in sorted(g, key=lambda r: r["file"])[:3]:
        label = r["file"] if len(r["file"]) <= 60 else r["file"][:57] + "..."
        opts.append({"label": label, "description": "Current: cite this one. %s. %s"
                     % (edition_hint(r), r["path"])})
    supp = any(SUPPLEMENT.search(r["file"]) for r in g)
    opts.append({"label": "Different publications — keep all",
                 "description": ("One of them looks like an amendment or supplement, not an edition. "
                                 if supp else "") + "They only look alike; the factory cites each where it applies."})
    names = " · ".join(r["file"] for r in g)
    return {"id": group_id(g), "header": "Edition",
            "question": "The knowledge base has what looks like the same publication more than once: %s. "
                        "Which edition is current?" % names,
            "multiSelect": False, "options": opts, "members": [r["path"] for r in g]}


SOURCES_WHAT = "Written by course-factory/kb/scripts/kb_tool.py sources. Internal - never shipped."


def _same_kb(a, b):
    return os.path.normcase(os.path.abspath(a or "")) == os.path.normcase(os.path.abspath(b or ""))


def _sans_dates(report):
    """a report without its 'written' dates - a re-run on the same day, or on another, that finds the same
    thing is not a change"""
    r = {k: v for k, v in report.items() if k not in ("written", "_what")}
    if "knowledge_bases" in r:
        r["knowledge_bases"] = [{k: v for k, v in e.items() if k != "written"} for e in r["knowledge_bases"]]
    return r


def merge_sources(path, entry):
    """The report to keep in kb_sources.json: this knowledge base's entry added to - or, when it is already
    there, replaced in - the ones the file already holds. A course can have several knowledge bases; a run on one
    never drops another's entry. The top level of the file keeps the flat shape older tools read (`decide`
    reads edition_groups), holding the union of every knowledge base. Returns (report, changed): `changed`
    is False when nothing but the date would differ, so a read tool never touches the file for nothing."""
    old = None
    if os.path.isfile(path):
        try:
            old = load_json(path)
        except (OSError, ValueError):
            old = None
    held = []
    if isinstance(old, dict):
        held = [dict(e) for e in old.get("knowledge_bases") or []
                if isinstance(e, dict) and e.get("knowledge_base")]
        if not held and old.get("knowledge_base"):        # an older file: one flat entry
            held = [{k: old[k] for k in ("knowledge_base", "format", "written", "source_count", "exact_duplicates",
                                         "format_copies", "edition_groups") if k in old}]
    prior = next((e for e in held if _same_kb(e["knowledge_base"], entry["knowledge_base"])), None)
    if prior is not None and _sans_dates(prior) == _sans_dates(entry):
        entry = dict(entry, written=prior.get("written", entry["written"]))
    held = [entry if e is prior else e for e in held] if prior is not None else held + [entry]
    seen, groups = set(), []
    for e in held:
        for g in e.get("edition_groups") or []:
            if g["id"] not in seen:
                seen.add(g["id"])
                groups.append(g)
    report = {
        "_what": SOURCES_WHAT,
        "knowledge_base": held[0]["knowledge_base"], "format": held[0].get("format"),     # the first one; all are in knowledge_bases
        "written": max(e.get("written", "") for e in held),
        "source_count": sum(e.get("source_count", 0) for e in held),
        "exact_duplicates": [g for e in held for g in e.get("exact_duplicates") or []],
        "format_copies": [g for e in held for g in e.get("format_copies") or []],
        "edition_groups": groups,
        "knowledge_bases": held,
    }
    if isinstance(old, dict):
        new = _sans_dates(report)
        if "knowledge_bases" not in old:                   # a flat file stays flat until there is a second knowledge base
            new.pop("knowledge_bases", None)
        if _sans_dates(old) == new:
            return old, False
    return report, True


def cmd_sources(kb, course, as_json):
    fmt = detect(kb)
    if not fmt:
        return no_kb(kb)
    if inside(course, kb):
        return refuse_inside(course, kb)
    rows = inventory(kb, fmt)
    exact, editions, fmt_copies = group_sources(rows)
    entry = {
        "knowledge_base": os.path.abspath(kb), "format": fmt, "written": date.today().isoformat(),
        "source_count": len(rows),
        "exact_duplicates": [[r["path"] for r in g] for g in exact],
        "format_copies": [[r["path"] for r in g] for g in fmt_copies],
        "edition_groups": [question_for(g) for g in editions],
    }
    out = _claude(course, "kb_sources.json")
    report, changed = merge_sources(out, entry)
    if changed:
        os.makedirs(os.path.dirname(out), exist_ok=True)
        with io.open(out, "w", encoding="utf-8", newline="\n") as f:
            json.dump(report, f, ensure_ascii=False, indent=2)
            f.write("\n")
    if as_json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 0
    print("The knowledge base is readable.\n\n  Folder:  %s\n  Kind:    %s\n  Sources: %d"
          % (os.path.abspath(kb), {"course_source_processor": "Course Source Processor",
                                   "docling": "docling (older)"}[fmt], len(rows)))
    if exact:
        print("\n  %d file(s) are exact copies of another file. Each is cited once; nothing to decide:" % sum(len(g) - 1 for g in exact))
        for g in exact[:12]:
            names = sorted({r["file"] for r in g})
            print("    - %s  -  %d copies%s" % (names[0], len(g),
                  (" (also named %s)" % ", ".join(names[1:])) if len(names) > 1 else ""))
        if len(exact) > 12:
            print("    ... and %d more - every path is listed in %s" % (len(exact) - 12, out))
    if fmt_copies:
        print("\n  %d document(s) exist in two file formats (for example .doc and .docx). The newer format\n"
              "  is cited; nothing to decide:" % len(fmt_copies))
        for g in fmt_copies:
            print("    - %s  (also %s)" % (g[0]["file"], ", ".join(r["file"] for r in g[1:])))
    if editions:
        print("\n  %d publication(s) appear in more than one edition. These go into the intake pop-up\n"
              "  as \"which edition is current?\":" % len(editions))
        for g in editions:
            print("    - " + "  |  ".join("%s (%s)" % (r["file"], edition_hint(r)) for r in g))
    else:
        print("\n  No publication appears in more than one edition.")
    print("\n  %s %s" % ("Written to" if changed else "Already up to date, not rewritten:", out))
    return 0


# ------------------------------------------------------------------ decisions
def cmd_decide(course, keep, different):
    rep_p = _claude(course, "kb_sources.json")
    online = kb_online.load(kb_online.store_path(course)).get("edition_groups") or []
    if not os.path.isfile(rep_p) and not online:
        print("Stopped - run `kb_tool.py sources <kb> --course %s` first; there is nothing to decide yet." % course)
        return 2
    rep = load_json(rep_p) if os.path.isfile(rep_p) else {"edition_groups": []}
    rep["edition_groups"] = list(rep.get("edition_groups") or []) + [g for g in online if g["id"] not in
                                                                    {x["id"] for x in rep.get("edition_groups") or []}]
    ip = _claude(course, "intake.json")
    intake = load_json(ip) if os.path.isfile(ip) else {}
    ed = intake.setdefault("editions", {})
    done = []
    every = [m for g in rep["edition_groups"] for m in g["members"]]
    name = lambda m: os.path.basename(m.replace("\\", "/")).lower()
    keep, unmatched = set(keep), []
    for k in list(keep):                 # a bare file name is enough when it names one member
        if k not in every:
            hits = [m for m in every if name(m) == name(k)]
            keep.discard(k)
            if len(hits) == 1:
                keep.add(hits[0])
            else:
                unmatched.append("%s (%s)" % (k, "%d members have that name: %s" % (len(hits), ", ".join(hits)) if hits
                                              else "no member of any edition group"))
    for g in rep["edition_groups"]:
        members = g["members"]
        if g["id"] in different:
            ed[g["id"]] = {"decision": "different publications", "current": members, "superseded": []}
            done.append(g["id"])
            continue
        chosen = [m for m in members if m in keep]
        if chosen:
            ed[g["id"]] = {"decision": "current edition chosen by the operator", "current": chosen,
                           "superseded": [m for m in members if m not in chosen], "decided": date.today().isoformat()}
            done.append(g["id"])
    open_ = [g["id"] for g in rep["edition_groups"] if g["id"] not in ed]
    with io.open(ip, "w", encoding="utf-8", newline="\n") as f:
        json.dump(intake, f, ensure_ascii=False, indent=2)
        f.write("\n")
    print("Recorded %d decision(s) in %s.%s" % (len(done), ip,
          ("\n  Still open: %s" % ", ".join(open_)) if open_ else "\n  Every edition question is answered."))
    if unmatched:
        print("  Not matched - give the member's path as kb_sources.json lists it:\n" + "\n".join("    - " + x for x in unmatched))
        return 2
    return 0


def superseded(course):
    ip = _claude(course, "intake.json")
    if not os.path.isfile(ip):
        return set()
    return {p for d in load_json(ip).get("editions", {}).values() for p in d.get("superseded", [])}


# ------------------------------------------------------------------ search
def toks(s):
    return [t for t in TOKEN.findall(s.lower()) if t not in STOP]


# The Course Source Processor's own tokenizer (its indexer.py): letters AND digits, so "H2S", "CO2" and "162" are terms.
CSP_TOKEN = re.compile(r"[^\W_]+", re.U)
CSP_STOP = set("""a an and are as at be been but by can for from had has have if in into is it its may must not of on or
shall should such than that the their them then there these those to was were when which will with would you your""".split())


def toks_for(idx):
    """The query tokenizer that matches how this index was built: the Course Source Processor's rule for its indexes
    (index_version 5 or lower, or no tokenizer named), the letters-only rule for any other."""
    try:
        old = int(idx.get("index_version") or 0) <= 5
    except (TypeError, ValueError):
        old = True
    if not (old or not idx.get("tokenizer")):
        return toks
    try:
        shortest = int(idx.get("min_token_length") or 2)
    except (TypeError, ValueError):
        shortest = 2

    def csp_toks(s):
        out = []
        for t in CSP_TOKEN.findall((s or "").lower()):
            if len(t) < shortest or t in CSP_STOP or (t.isdigit() and len(t) > 4):
                continue
            out.append(t)
        return out
    return csp_toks


def search_csp(kb, q, top, skip_paths):
    idx = load_json(os.path.join(kb, "search_index", "index.json"))
    k1, b = idx["bm25"]["k1"], idx["bm25"]["b"]
    N, avg = idx["chunk_count"], idx["avg_tokens_per_chunk"]
    chunks, df, post = idx["chunks"], idx["df"], idx["postings"]
    score = Counter()
    for t in dict.fromkeys(toks_for(idx)(q)):
        if t not in post:
            continue
        idf = math.log(1 + (N - df[t] + 0.5) / (df[t] + 0.5))
        for ci, tf in post[t]:
            n = chunks[ci].get("n") or avg
            score[ci] += idf * tf * (k1 + 1) / (tf + k1 * (1 - b + b * n / avg))
    hits = []
    with open(os.path.join(kb, "search_index", "chunks.jsonl"), "rb") as f:
        for ci, s in score.most_common():
            c = chunks[ci]
            if c.get("sp") in skip_paths or c.get("nav"):
                continue
            f.seek(c["off"])
            rec = json.loads(f.read(c["bytes"]).decode("utf-8"))
            hits.append({"score": s, "file": rec["source_filename"], "path": rec["source_path"],
                         "p1": rec.get("page_start"), "p2": rec.get("page_end"), "unit": rec.get("unit_kind") or "page",
                         "heading": " › ".join(rec.get("heading_path") or []), "text": rec["text"],
                         "asset": rec.get("asset_path") or ""})
            if len(hits) >= top:
                break
    return hits


def search_docling(kb, q, top, skip_paths):
    man = load_json(os.path.join(kb, "00_INDEX", "SOURCE_MANIFEST.json"))["sources"]
    docs = []
    for key, s in man.items():
        path = s.get("source_path") or key
        out = s.get("output_directory")
        cj = os.path.join(kb, out or "", "chunks.jsonl")
        if path in skip_paths or not out or not os.path.isfile(cj):
            continue
        with io.open(cj, encoding="utf-8", errors="replace") as f:
            for line in f:
                try:
                    c = json.loads(line)
                except ValueError:
                    continue
                t = toks(c.get("text") or "")
                docs.append((path, c, Counter(t), len(t)))
    if not docs:
        return []
    N = len(docs)
    avg = sum(d[3] for d in docs) / N or 1
    qt = list(dict.fromkeys(toks(q)))
    dfc = {t: sum(1 for d in docs if t in d[2]) for t in qt}
    k1, b = 1.2, 0.75
    scored = []
    for path, c, tf, n in docs:
        s = 0.0
        for t in qt:
            if tf.get(t):
                idf = math.log(1 + (N - dfc[t] + 0.5) / (dfc[t] + 0.5))
                s += idf * tf[t] * (k1 + 1) / (tf[t] + k1 * (1 - b + b * n / avg))
        if s > 0:
            pages = c.get("page_numbers") or []
            scored.append({"score": s, "file": os.path.basename(path), "path": path,
                           "p1": min(pages) if pages else None, "p2": max(pages) if pages else None, "unit": "page",
                           "heading": " › ".join(c.get("headings") or []), "text": c.get("text") or "", "asset": ""})
    scored.sort(key=lambda h: -h["score"])
    return scored[:top]


def slug(s):
    return re.sub(r"[^a-z0-9]+", "_", s.lower()).strip("_")[:60] or "search"


STEPS_AFTER = ("step 3, the course libraries on G:\\ (course-visuals/scripts/subject_library.py find), then step 4, the "
               "web under the rules for found sources")


def cmd_search(kb, q, course, top, keep_all, to_stdout=False, local_only=False):
    """Step 1 first: the online Knowledge Base's passages the course saved (kb_online.py). One that answers the query
    ends the search there; else step 2, the knowledge base. Reads the knowledge base and the course's decisions; the
    only thing it writes is its own retrieval pack (retrieval/<date>_<query>.md) - never kb_sources.json, never
    intake.json. With to_stdout it writes nothing."""
    fmt = detect(kb)
    if not fmt:
        return no_kb(kb)
    if inside(course, kb):
        return refuse_inside(course, kb)
    old = set() if keep_all else superseded(course)
    state, online, why = ("next", [], "left out (--local)") if local_only else kb_online.answer(course, q, old)
    hits, skip = [], set()
    if state == "found":
        hits = online[:top]
        step = "Step 1 - the online Knowledge Base answers this: no further search (--local searches the course's own)."
    else:
        rows = inventory(kb, fmt)
        exact, _, fmt_copies = group_sources(rows)
        skip = old | {r["path"] for g in exact + fmt_copies for r in g[1:]}
        hits = (search_csp if fmt == "course_source_processor" else search_docling)(kb, q, top, skip)
        step = "Step 1 - %s. Step 2 - the course's own knowledge base:" % why
    outdir = _claude(course, "retrieval")
    out = os.path.join(outdir, "%s_%s.md" % (date.today().isoformat(), slug(q)))
    L = ["# Retrieval pack — %s" % q, "",
         "*Written %s by course-factory/kb/scripts/kb_tool.py from `%s` (%s). Extracts are the source's own "
         "text, never summarised. Cite the file and page shown, not this pack.*" % (date.today().isoformat(),
                                                                                   os.path.abspath(kb), fmt), "",
         step, ""]
    if skip:
        n_old = len(old & skip)
        L += ["Left out: %d exact copy / other-format copy of a file that is searched, and %d edition(s) the "
              "operator marked as not current." % (len(skip) - n_old, n_old), ""]
    if not hits:
        L += ["**Nothing in the knowledge base matched.** Try the equipment's other names, the abbreviation, "
              "or the older term; then %s. A stated gap is a good answer (L4)." % STEPS_AFTER]
    for i, h in enumerate(hits, 1):
        where = "%s %s" % (h["unit"], h["p1"]) if h["p1"] == h["p2"] or h["p2"] is None else "%ss %s–%s" % (h["unit"], h["p1"], h["p2"])
        L += ["---", "", "## %d · %s — %s" % (i, h["file"], where)]
        if h["heading"]:
            L.append("*%s*" % h["heading"])
        L += ["", "Cite: `%s`" % h["src"] if h.get("online") else "`%s`" % h["path"], ""]
        if h["asset"]:
            L += ["Picture: `%s`" % h["asset"], ""]
        L += [h["text"].strip(), ""]
    text = "\n".join(L) + "\n"
    if to_stdout:
        sys.stdout.buffer.write(text.encode("utf-8"))
        return 0
    os.makedirs(outdir, exist_ok=True)
    same = os.path.isfile(out) and io.open(out, encoding="utf-8", newline="").read() == text
    if not same:
        with io.open(out, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
    print("%s\n%d extract(s) for \"%s\" %s\n  %s" % (step, len(hits), q, "already in" if same else "written to", out))
    return 0


# ------------------------------------------------------------------ cites: every "src" of a script is a passage of the KB
CITE = re.compile(r"^\s*(?P<file>.+?)\s*(?:[-—–,]\s*)?(?:p\.|pp\.|page|pages|section|slide|sheet)\s*(?P<n>\d+)", re.I)


def cite_problems(kb, script, online=()):
    """[(screen id, src, why)] for every "src" of the script that names no passage of the knowledge base: the file is not a
    source of it, or it has no such page / section / slide / sheet. A src is written as the search printed it
    ("IGF_Code_2016.pdf p.112", "notes.md - section 3"); an online one as kb_online.cite writes it
    ("KB: SOLAS (2020) p.212 node 4711"), and it names a passage the course saved (`online`)."""
    m = load_json(os.path.join(kb, "SOURCE_MANIFEST.json")) or {}
    units = {}
    for s in m.get("sources") or []:
        units[str(s.get("original_filename") or "").lower()] = int(s.get("unit_count") or 0)
    out = []
    for sc in script.get("screens") or []:
        for src in sc.get("src") or []:
            if kb_online.is_cite(src):
                why = kb_online.cite_problem(src, online)
                if why:
                    out.append((sc.get("id"), src, why))
                continue
            got = CITE.match(str(src))
            if not got:
                out.append((sc.get("id"), src, "not written as \"<file> p.<page>\" (or section / slide / sheet)"))
                continue
            name, n = got.group("file").strip().lower(), int(got.group("n"))
            if name not in units:
                out.append((sc.get("id"), src, "no source of the knowledge base is named %s" % got.group("file").strip()))
            elif units[name] and not 1 <= n <= units[name]:
                out.append((sc.get("id"), src, "%s has %d, not %d" % (got.group("file").strip(), units[name], n)))
    return out


def cmd_cites(kb, script_path):
    if detect(kb) != "course_source_processor":
        print("Stopped - cites reads a knowledge base the factory built (SOURCE_MANIFEST.json and sources/): %s" % kb)
        return 2
    script = load_json(script_path)
    bad = cite_problems(kb, script or {}, kb_online.passages(path=kb_online.store_beside_script(script_path)))
    slides = [s for s in (script or {}).get("screens") or [] if s.get("kind") == "slide" and not s.get("recap")]
    bare = [s.get("id") for s in slides if not s.get("src")]
    for sid, src, why in bad:
        print("  %s: \"%s\" - %s" % (sid, src, why))
    print("%d cited passage(s) not in the knowledge base; %d of %d slides cite nothing%s." % (
        len(bad), len(bare), len(slides), (" (%s)" % ", ".join(bare[:12])) if bare else ""))
    return 1 if bad else 0


# ------------------------------------------------------------------ online: step 1, the Knowledge Base connector
def local_rows(course):
    """every source of the course's knowledge bases (kb_sources.json names them), for the online edition questions"""
    rows = []
    try:
        rep = load_json(_claude(course, "kb_sources.json"))
    except (OSError, ValueError):
        return rows
    for e in rep.get("knowledge_bases") or [rep]:
        kb = (e or {}).get("knowledge_base")
        fmt = detect(kb) if kb else None
        if fmt:
            try:
                rows += inventory(kb, fmt)
            except (OSError, ValueError, KeyError):
                pass
    return rows


def online_editions(course):
    """the edition questions that hold an online document, kept in the online store for `decide`; -> the open ones"""
    path = kb_online.store_path(course)
    st = kb_online.load(path)
    groups = kb_online.edition_groups(course, local_rows(course), path)
    if groups != (st.get("edition_groups") or []):
        st["edition_groups"] = groups
        kb_online.save_store(path, st)
    ip = _claude(course, "intake.json")
    decided = (load_json(ip).get("editions") or {}) if os.path.isfile(ip) else {}
    return [g for g in groups if g["id"] not in decided]


def cmd_online(action, course, file=None, query=None):
    if action in ("save", "documents"):
        try:
            data = json.load(io.open(file or "", encoding="utf-8-sig"))
        except (OSError, ValueError, TypeError) as err:
            print("Stopped - --file is the JSON of what the Knowledge Base returned (see kb/GUIDE.md): %s" % err)
            return 2
        if action == "documents":
            docs, left = kb_online.record_documents(course, data if isinstance(data, list) else data.get("documents"))
            print("%d retrievalReady document(s) recorded, %d left out (not retrievalReady)." % (len(docs), left))
        else:
            lines, probs = kb_online.save(course, data)
            print("\n".join(lines + ["  refused: " + p for p in probs]))
            if probs:
                return 1
        for g in online_editions(course):
            print("  edition question (put it in the pop-up, record with decide): %s" % g["question"])
        return 0
    if action == "check":
        if not (query or "").strip():
            print("Stopped - check needs the words to look for")
            return 2
        state, hits, why = kb_online.answer(course, query, superseded(course))
        if state == "found":
            print("Step 1 - found in the online Knowledge Base, no further search:")
            for h in hits:
                print("  %s  (%d %% of the words)" % (h["src"], round(h["share"] * 100)))
            return 0
        print("Step 1 - %s: go on to step 2, kb_tool.py search <kb> \"%s\" --course <course>." % (why, query))
        return 1
    s = kb_online.status(course)
    print("Online Knowledge Base (%s): %d passage(s) saved from %d document(s); %d search(es) - %s%s." % (
        kb_online.URL, s["passages"], len(s["documents"]), s["searches"],
        ", ".join("%d %s" % (n, o) for o, n in s["by_outcome"].items() if n) or "none yet",
        ", %.1f s a search" % s["seconds_per_search"] if s["seconds_per_search"] is not None else ""))
    for d in s["documents"]:
        print("  - " + d)
    for g in online_editions(course):
        print("  open edition question: %s" % g["question"])
    return 0


# ------------------------------------------------------------------ find
SKIP_DIRS ={".git", "node_modules", "__pycache__", "_factory", "working_claude", "to_review", ".venv", "venv", "$recycle.bin"}


def kb_summary(path, fmt):
    try:
        if fmt == "course_source_processor":
            m = load_json(os.path.join(path, "SOURCE_MANIFEST.json"))
            n = m.get("source_count") or len(m.get("sources") or [])
        else:
            n = len(load_json(os.path.join(path, "00_INDEX", "SOURCE_MANIFEST.json")).get("sources") or {})
    except (OSError, ValueError):
        n = None
    return {"path": os.path.abspath(path), "format": fmt, "sources": n}


def _ws():
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "scripts"))
    import workspace
    return workspace


def _claude(course, *parts):
    """working_claude/<parts> in the work folder - an older course's _factory/ copy is found too (L44)."""
    return _ws().claude_path(course, *parts)


def find_kbs(folder, max_depth=5, up=1):
    """Every knowledge base in the folder, its sub-folders, and `up` levels above. Read-only."""
    found, seen = [], set()

    def walk(top, depth_limit, exclude=None):
        top_depth = os.path.abspath(top).rstrip("\\/").count(os.sep)
        for dirpath, dirnames, _ in os.walk(top):
            here = os.path.abspath(dirpath)
            if exclude and os.path.normcase(here) == os.path.normcase(exclude):
                dirnames[:] = []
                continue
            fmt = detect(here)
            if fmt:
                key = os.path.normcase(here)
                if key not in seen:
                    seen.add(key)
                    found.append(kb_summary(here, fmt))
                dirnames[:] = []                      # never walk inside a knowledge base
                continue
            depth = here.rstrip("\\/").count(os.sep) - top_depth
            dirnames[:] = [d for d in dirnames if d.lower() not in SKIP_DIRS and not d.startswith(".")] \
                if depth < depth_limit else []

    walk(folder, max_depth)
    above, prev = os.path.abspath(folder), None
    for _ in range(up):
        prev, above = above, os.path.dirname(above)
        if not above or above == prev:
            break
        walk(above, 1, exclude=prev)                  # the folder above and its direct sub-folders only
        # 2.73.0 - the Course Source Processor writes KNOWLEDGE_BASE inside source_files\ (chem advanced, 2026-10-27): from the
        # work folder course\ that is two levels below the master folder
        if os.path.isdir(os.path.join(above, "source_files")):
            walk(os.path.join(above, "source_files"), 1)
    return found


def cmd_find(folder, as_json):
    if not os.path.isdir(folder):
        print("Stopped - that folder does not exist:\n    %s" % folder)
        return 2
    kbs = find_kbs(folder)
    result = {"looked_in": os.path.abspath(folder), "found": kbs}
    if len(kbs) > 1:
        result["question"] = {
            "header": "Sources", "multiSelect": False,
            "question": "More than one knowledge base was found. Which one is this course's?",
            "options": [{"label": os.path.basename(k["path"]) or k["path"],
                         "description": "%s - %s sources - %s" % (
                             {"course_source_processor": "Course Source Processor", "docling": "docling"}[k["format"]],
                             k["sources"] if k["sources"] is not None else "?", k["path"])} for k in kbs[:4]]}
    if not kbs:
        result["suggestion"] = suggestion(folder)
    if as_json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0 if kbs else 1
    if not kbs:
        print("No knowledge base was found in\n    %s\n  or its sub-folders, or one level up. Nothing was written.\n\n%s"
              % (os.path.abspath(folder), result["suggestion"]["text"]))
        return 1
    print("Found %d knowledge base(s) - nothing was written anywhere:\n" % len(kbs))
    for k in kbs:
        print("  - %s\n      %s · %s sources" % (k["path"], {"course_source_processor": "Course Source Processor",
                                                             "docling": "docling (older)"}[k["format"]],
                                               k["sources"] if k["sources"] is not None else "?"))
    print("\n  %s" % ("One found - it is used, no question needed." if len(kbs) == 1 else
                      "More than one - the intake pop-up asks which is this course's (the question is ready with --json)."))
    return 0


# ------------------------------------------------------------------ no knowledge base: suggest one, unasked (2.42.0)
CSP_FORMATS = (".pdf", ".doc", ".docx", ".ppt", ".pptx", ".xlsx", ".md", ".txt", ".jpg", ".jpeg", ".png", ".webp")
GROUPS = [
    ("programme", "the approved programme", re.compile(r"program|programm|програм|mācību|macibu", re.I)),
    ("model_course", "the IMO model course", re.compile(r"model[ _-]?course|\bimo\b.*\d+\.\d+|\bmc[ _-]?\d+\.\d+", re.I)),
    ("codes", "codes, conventions and IMO circulars", re.compile(
        r"\bcode\b|kodeks|solas|marpol|stcw|\bigf\b|\bigc\b|\bibc\b|\bisgott\b|\bmsc[ ._]|resolution|circ", re.I)),
    ("old_course", "the old course", re.compile(r"\bold\b|old[ _-]course|previous|vecais|iepriek|стар|existing", re.I)),
]
WORK_DIRS = {"course", "to_review", "working_claude", "_factory", "modules", "_course_shell"}
BUILT_DIR = re.compile(r"^(module\d+|assets|presentation|tasks|assessment)$", re.I)   # a built course is not a source


def source_files_of(folder, limit=4000):
    """What a knowledge base would be built from: every file the Course Source Processor reads, sorted into
    the groups an operator recognises. Read-only; never walks into a knowledge base or the factory's own folders."""
    groups = {g[0]: [] for g in GROUPS}
    groups["other"] = []
    total, src_dir, tops = 0, None, []
    for name in sorted(os.listdir(folder)) if os.path.isdir(folder) else []:
        if not os.path.isdir(os.path.join(folder, name)):
            continue
        if name.lower() in ("source_files", "source files", "sources"):
            src_dir = os.path.join(folder, name)
        elif GROUPS[3][2].search(name):
            tops.append(os.path.join(folder, name))
    roots = [src_dir] + tops if src_dir else [folder]          # a master folder: its source_files and the old course (L40)
    for root in roots:
        for dirpath, dirnames, files in os.walk(root):
            if detect(dirpath):
                dirnames[:] = []
                continue
            dirnames[:] = [d for d in dirnames if d.lower() not in SKIP_DIRS | WORK_DIRS and not d.startswith(".")
                           and not BUILT_DIR.match(d)]
            rel = os.path.relpath(dirpath, folder)
            for f in files:
                if not f.lower().endswith(CSP_FORMATS) or total >= limit:
                    continue
                total += 1
                where = os.path.join(rel, f) if rel != "." else f
                g = next((k for k, _, rx in GROUPS if rx.search(where)), "other")
                groups[g].append(where)
    return total, groups, src_dir


def suggestion(folder):
    """The factory's own suggestion when no knowledge base exists - said unasked, in plain words (L25)."""
    folder = os.path.abspath(folder)
    total, groups, src_dir = source_files_of(folder)
    root = src_dir or folder
    lines = ["THE FACTORY SUGGESTS MAKING A KNOWLEDGE BASE FIRST - before the modules are planned.", "",
             "What it is: a searchable copy of this course's source files - the programme, the IMO model course, the",
             "codes, the old course - cut into pieces that keep their page numbers. Nothing is summarised or changed,",
             "and the original files stay where they are. With it, every fact on a slide is found by a search and",
             "quoted with its document and page.", ""]
    if total:
        lines.append("It would be built from %d file(s) in %s:" % (total, root))
        for k, label, _ in GROUPS + [("other", "other source files", None)]:
            if groups[k]:
                lines.append("  - %s (%d): %s%s" % (label, len(groups[k]), "; ".join(groups[k][:3]), " ..." if len(groups[k]) > 3 else ""))
    else:
        lines.append("No source files were found in %s - put the programme, the model course, the codes and the old" % folder)
        lines.append("course into a source_files folder there first.")
    kind, program = choose_engine(folder)
    if program and total:
        lines += ["",
                  ("How: the factory makes it itself, with its own builder (PyMuPDF is installed here):"
                   if kind == "factory" else
                   "How: the factory makes it itself, with the Course KB Builder found on this computer:"),
                  "    %s" % program,
                  "    kb_tool.py build \"%s\" --course <course>" % folder,
                  "No window opens and no source file is changed; it writes a KNOWLEDGE_BASE folder in",
                  "    %s" % root,
                  "Scanned pages are read by OCR, a few seconds each - a big scanned book takes a while.",
                  ""]
    else:
        lines += ["",
                  "How: the Course KB Builder makes one (the folder COURSE_KB_BUILDER with BUILD_KNOWLEDGE_BASE.exe - Raivis",
                  "Silkans's tool; ask him for it if you do not have it). It was not found on this computer. Put the folder",
                  "on the Desktop, or name it: kb_tool.py build <folder> --builder <its folder>. Or install PyMuPDF",
                  "(python -m pip install pymupdf) and the factory makes it with its own builder. Or run the program by hand on:",
                  "    %s" % root,
                  "It writes a KNOWLEDGE_BASE folder there; scanned pages are read by OCR. Then tell me, and I will find it.",
                  ""]
    lines += [
              "Without it: facts are checked by opening whole PDFs instead of searching them, so a slide's facts are",
              "harder to trace to their page; two editions of one book (an old and a new MARPOL) cannot be sorted out",
              "for you; scanned pages with no text cannot be read; and the content scripts rest on fewer sources.",
              "",
              "Record the operator's answer once (it is never asked again):",
              "    kb_tool.py decision <course> --built <the new KNOWLEDGE_BASE folder>",
              "    kb_tool.py decision <course> --yes <an existing knowledge base they point to>",
              "    kb_tool.py decision <course> --declined \"<their reason>\"   (allowed; the Stage 2 page keeps showing it)"]
    question = {"header": "Sources", "multiSelect": False,
                "question": "There is no knowledge base for this course yet. Shall we make one before the modules are planned?",
                "options": [
                    ({"label": "Yes - make it now (Recommended)",
                      "description": "The factory makes it from %s itself; no source file is changed." % root}
                     if program and total else
                     {"label": "Yes - I will make it (Recommended)",
                      "description": "Run the Course KB Builder on %s; tell me when it is done." % root}),
                    {"label": "There is one - I will point to it", "description": "A knowledge base made earlier, in another folder."},
                    {"label": "No - use the source files", "description": "Allowed. Facts are harder to trace to their page; "
                                                                          "the Stage 2 page will show this decision."}]}
    return {"source_root": root, "files": total, "groups": groups, "builder": program, "engine": kind, "text": "\n".join(lines),
            "question": question}


# ------------------------------------------------------------------ making one: the Course KB Builder, with no window
BUILDER_EXE = "BUILD_KNOWLEDGE_BASE.exe"
BUILDER_DIR = "COURSE_KB_BUILDER"


def find_builder(folder, given=None):
    """The Course KB Builder on this computer - the program that makes a knowledge base - or None. A place that is
    named (--builder, NOVIKONTAS_KB_BUILDER) is the only one looked in; else beside the folder and up to four
    folders above it, then the Desktop, Documents and the home folder, one folder deep."""
    def program(p):
        p = os.path.abspath(os.path.expanduser(p))
        if os.path.isdir(p):
            p = os.path.join(p, BUILDER_EXE)
        return p if os.path.isfile(p) else None

    named = given or os.environ.get("NOVIKONTAS_KB_BUILDER")
    if named:
        return program(named)
    places = []
    for i, a in enumerate(ancestors(folder)):
        if i > 4:
            break
        places.append(os.path.join(a, BUILDER_DIR))
    home = os.path.expanduser("~")
    for base in (os.path.join(home, "Desktop"), os.path.join(home, "Documents"), home):
        places.append(os.path.join(base, BUILDER_DIR))
        if base != home and os.path.isdir(base):
            try:
                places += [os.path.join(base, n, BUILDER_DIR) for n in sorted(os.listdir(base))]
            except OSError:
                pass
    for p in places:
        if os.path.isdir(p) and program(p):
            return program(p)
    return None


def builder_progress(program, since):
    """The last line of the progress file the builder is writing beside itself, or ''."""
    d = os.path.join(os.path.dirname(program), "_runtime", "data", "logs")
    try:
        logs = [os.path.join(d, f) for f in os.listdir(d) if f.lower().endswith(".log")]
        logs = [p for p in logs if os.path.getmtime(p) >= since - 2]
        if not logs:
            return ""
        with io.open(max(logs, key=os.path.getmtime), "r", encoding="utf-8", errors="replace") as f:
            lines = [x.strip() for x in f.read()[-4000:].splitlines() if x.strip()]
        return lines[-1].split(" | ", 1)[-1][:160] if lines else ""
    except OSError:
        return ""


# Which builder makes a knowledge base. "exe" is the Course KB Builder program; "factory" is the factory's own builder
# (kb/builder/kb_build.py, needs PyMuPDF). With --engine auto the first one in this order that is available runs: the
# factory's builder first, because it reads every format a course brings (.md, .txt, .xlsx too) and lists what it skips.
ENGINE_ORDER = ("factory", "exe")
FACTORY_BUILD = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "builder", "kb_build.py")
PYMUPDF_MIN = (1, 24)


def factory_builder():
    """The factory's own builder script when this computer can run it, else None. NOVIKONTAS_KB_BUILD_SCRIPT names another
    script (a stand-in in the tests) and is then the only one used, with no PyMuPDF check."""
    named = os.environ.get("NOVIKONTAS_KB_BUILD_SCRIPT")
    path = os.path.abspath(os.path.expanduser(named)) if named else FACTORY_BUILD
    if not os.path.isfile(path):
        return None
    if named:
        return path
    return path if pymupdf_ok() else None


def pymupdf_ok():
    """True when this Python can import PyMuPDF 1.24 or newer."""
    importlib.invalidate_caches()
    if importlib.util.find_spec("pymupdf") is None:
        return False
    try:
        from importlib.metadata import version
        return tuple(int(x) for x in re.findall(r"\d+", version("PyMuPDF"))[:2]) >= PYMUPDF_MIN
    except Exception:                                   # noqa: BLE001 - no readable version, so not usable
        return False


def ensure_pymupdf(runner=None, ok=None):
    """PyMuPDF for this Python, installed with pip when it is missing or too old - once, nothing asked. False when that
    could not be done: no network, pip missing, or NOVIKONTAS_OFFLINE=1."""
    if (ok or pymupdf_ok)():
        return True
    if os.environ.get("NOVIKONTAS_OFFLINE") == "1":
        return False
    run = runner or (lambda c: subprocess.run(c, stdin=subprocess.DEVNULL, timeout=900).returncode)
    cmd = [sys.executable, "-m", "pip", "install", "--quiet", "--disable-pip-version-check", "pymupdf>=1.24,<2"]
    if sys.prefix == getattr(sys, "base_prefix", sys.prefix):       # no virtual environment: this user's own packages
        cmd.insert(4, "--user")
    print("Installing PyMuPDF, which the factory's own builder reads the source files with (once, about 20 MB) ...")
    sys.stdout.flush()
    try:
        if run(cmd) != 0:
            return False
        # a new interpreter sees it; this one may not, so the check runs in one
        return run([sys.executable, "-c", "import pymupdf"]) == 0
    except (OSError, subprocess.SubprocessError):
        return False


def choose_engine(folder, engine=None, builder=None):
    """(engine name, its program) that `build` would use, or (None, None). engine: auto / factory / exe."""
    engine = engine or os.environ.get("NOVIKONTAS_KB_ENGINE") or "auto"
    order = ENGINE_ORDER if engine == "auto" else (engine,)
    for name in order:
        program = find_builder(folder, builder) if name == "exe" else factory_builder()
        if program:
            return name, program
    return None, None


def read_report(kb):
    """How the builder's own manifest says each source went: (read whole, read with gaps, not read, copies of another
    file). Statuses: ok and ocr_applied are read whole; ok_with_gaps is read with gaps; duplicate is a copy, counted on its
    own; failed, empty, needs_ocr, anything with an error and anything unknown are not read."""
    try:
        rows = load_json(os.path.join(kb, "SOURCE_MANIFEST.json")).get("sources") or []
    except (OSError, ValueError):
        return None
    if not isinstance(rows, list) or not all(isinstance(r, dict) for r in rows):
        return None
    whole = gaps = bad = copies = 0
    for r in rows:
        status = str(r.get("status") or "ok")
        if status == "duplicate":
            copies += 1
        elif r.get("error"):
            bad += 1
        elif status == "ok_with_gaps":
            gaps += 1
        elif status == "ocr_applied" or status.startswith("ok"):
            whole += 1
        else:
            bad += 1
    return whole, gaps, bad, copies


FOUND_SOURCES = "found_sources"


def found_sources(course):
    """<course>\\found_sources when it holds a file: public sources the factory researched itself, each with its
    provenance line. They live in the factory's own folder because source_files is the operator's and read only (L40);
    the knowledge base reads them beside source_files, named found_sources/..."""
    if not course:
        return None
    d = os.path.join(os.path.abspath(course), FOUND_SOURCES)
    return d if os.path.isdir(d) and any(files for _, _, files in os.walk(d)) else None


def cmd_build(folder, course, builder, timeout_min, engine=None):
    """Make (or refresh) the knowledge base of a course folder with a builder (see choose_engine) - no window, nothing asked.
    The builder writes KNOWLEDGE_BASE into the folder it reads; this tool writes only the decision, into the course."""
    folder = os.path.abspath(folder)
    if not os.path.isdir(folder):
        print("Stopped - that folder does not exist:\n    %s" % folder)
        return 2
    total, _groups, src_dir = source_files_of(folder)
    root = src_dir or folder
    if not total:
        print("Stopped - there is nothing to make a knowledge base from in\n    %s\n  Put the programme, the model course, "
              "the codes and the old course into a source_files folder there first." % folder)
        return 2
    wanted = engine or os.environ.get("NOVIKONTAS_KB_ENGINE") or "auto"
    if wanted not in ("auto", "factory", "exe"):
        print("Stopped - the engine is auto, factory or exe, not %r." % wanted)
        return 2
    kind, program = choose_engine(folder, wanted, builder)
    if (not program and wanted in ("auto", "factory") and not os.environ.get("NOVIKONTAS_KB_BUILD_SCRIPT")
            and os.path.isfile(FACTORY_BUILD) and ensure_pymupdf()):
        kind, program = "factory", FACTORY_BUILD        # the factory's builder, PyMuPDF installed for it just now
    if not program:
        named = builder or os.environ.get("NOVIKONTAS_KB_BUILDER")
        exe_text = ("the Course KB Builder was not found%s.\n  It is the folder %s with %s in it (Raivis Silkans's tool). "
                    "Put that folder on the Desktop,\n  or name where it is: kb_tool.py build <folder> --builder <its folder>."
                    % ((" at\n    %s" % named) if named else " on this computer", BUILDER_DIR, BUILDER_EXE))
        factory_text = ("the factory's own builder cannot run here: it needs PyMuPDF 1.24 or newer, and installing it "
                        "did not work (no network?).\n  Install it with: python -m pip install pymupdf")
        text = {"exe": exe_text, "factory": factory_text,
                "auto": "no builder is available. Either\n  - %s\n  or\n  - %s" % (factory_text, exe_text)}[wanted]
        print("Stopped - %s\n  Nothing was made; `kb_tool.py find` prints what to tell the operator." % text)
        return 3
    own = kind == "factory"
    kb = os.path.join(root, "KNOWLEDGE_BASE")
    manifest = os.path.join(kb, "SOURCE_MANIFEST.json")
    had = detect(kb)
    print("%s the knowledge base from %d file(s) in\n    %s\n  with %s%s\n  No window opens. Scanned pages take a few "
          "seconds each; files read before are not read again."
          % ("Refreshing" if had else "Making", total, root, "the factory's own builder, " if own else "", program))
    sys.stdout.flush()
    started = time.time()
    found = found_sources(course)
    if own:
        cmd = [sys.executable, program, root] + (["--also", found] if found else [])
        if found:
            print("  Also reads the sources the factory found itself:\n    %s" % found)
    else:
        if found:
            print("  Note: the Course KB Builder reads only %s - the factory's found sources in\n    %s\n  need "
                  "--engine factory." % (root, found))
        cmd = ([sys.executable, program] if program.lower().endswith(".py") else [program]) + ["--cli", root]
    lines = []                                                   # the factory's builder says what it is doing on stdout

    def drain(pipe):
        for raw in pipe:
            if raw.strip():
                lines.append(raw.strip())

    try:
        if own:
            p = subprocess.Popen(cmd, cwd=os.path.dirname(program), stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                 stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace")
        else:
            p = subprocess.Popen(cmd, cwd=os.path.dirname(program), stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                 stderr=subprocess.DEVNULL)
    except OSError as e:
        print("Stopped - the builder could not be started: %s%s" % (e, "" if own else
              "\n  Double-click CHECK_THIS_COMPUTER beside it to see why."))
        return 3
    reader = None
    if own:
        reader = threading.Thread(target=drain, args=(p.stdout,), daemon=True)
        reader.start()

    def latest():
        return (lines[-1][:160] if lines else "") if own else builder_progress(program, started)

    said, said_at = "", started
    while p.poll() is None:
        if time.time() - started > timeout_min * 60:
            p.kill()
            print("Stopped after %d min - the builder was still working%s.\n  Run the same command again: files already "
                  "read are not read again." % (timeout_min, (" (%s)" % said) if said else ""))
            return 4
        time.sleep(1)
        line = latest()
        if line and line != said and time.time() - said_at >= (3 if own else 30):
            print("  ... " + line)
            sys.stdout.flush()
            said, said_at = line, time.time()
    if reader:
        reader.join(5)
        if latest() and latest() != said:
            print("  ... " + latest())
    fmt = detect(kb)
    fresh = fmt and os.path.isfile(manifest) and os.path.getmtime(manifest) >= started - 2
    if not fmt or (not fresh and p.returncode):
        last = latest()
        print("Stopped - the builder ended (code %s) and %s in\n    %s%s%s"
              % (p.returncode, "left the earlier knowledge base untouched" if fmt else "left no knowledge base", root,
                 ("\n  Its last line: " + last) if last else "",
                 "" if own else "\n  Its own record of the run is in _runtime\\data\\logs beside the builder."))
        return 5
    s = kb_summary(kb, fmt)
    rep = read_report(kb)
    detail = ""
    if rep and sum(rep):
        detail = (": %d read whole, %d with gaps (a scanned page with no words, a table to check by eye), %d not read%s.%s"
                  % (rep[0], rep[1], rep[2], (", and %d copies of another file (read once)" % rep[3]) if rep[3] else "",
                     "\n  What to look at is in NEEDS_ATTENTION.md there - tell the operator the numbers." if rep[1] or rep[2] else ""))
    print("\nKnowledge base %s in %d s:\n    %s\n  %s sources%s"
          % ("made" if not had else ("refreshed" if fresh else "already up to date"), round(time.time() - started), kb,
             s["sources"] if s["sources"] is not None else "?", detail or "."))
    if course:
        return cmd_decision(course, None, kb, None)
    print("  Record it for the course: kb_tool.py decision <course> --built \"%s\"" % kb)
    return 0


def cmd_decision(course, yes, built, declined):
    """Record the operator's answer about the knowledge base in intake.json - asked once (L31)."""
    ip = _claude(course, "intake.json")
    intake = load_json(ip) if os.path.isfile(ip) else {}
    chosen = [x for x in (("yes", yes), ("built", built), ("declined", declined)) if x[1] is not None]
    if not chosen:
        d = intake.get("knowledge_base_decision")
        print("Knowledge base decision: %s" % (json.dumps(d, ensure_ascii=False) if d else "none recorded yet"))
        return 0 if d else 1
    if len(chosen) > 1:
        print("Stopped - give one answer: --yes, --built or --declined.")
        return 2
    answer, value = chosen[0]
    rec = {"answer": answer, "decided": date.today().isoformat()}
    if answer == "declined":
        if not value.strip():
            print("Stopped - a declined knowledge base needs the operator's reason, in their words: --declined \"<reason>\".")
            return 2
        master = os.path.dirname(os.path.abspath(course)) if os.path.basename(os.path.abspath(course)).lower() == "course" \
            else os.path.abspath(course)
        if source_files_of(master, limit=1)[0]:
            print("Stopped - there are source files to build it from, so the knowledge base is built, not declined: no "
                  "knowledge base, no script.\n  kb_tool.py build \"%s\" --course \"%s\"" % (master, course))
            return 2
        rec["reason"] = value.strip()
    else:
        fmt = detect(value)
        if not fmt:
            return no_kb(value)
        rec.update(path=os.path.abspath(value), format=fmt)
        intake.setdefault("knowledge_base", {"path": os.path.abspath(value), "format": fmt})
    intake["knowledge_base_decision"] = rec
    asked = intake.setdefault("asked", [])
    if isinstance(asked, list):
        asked.append({"question": "knowledge base", "answer": answer + ((": " + rec["reason"]) if rec.get("reason") else ""),
                      "date": rec["decided"]})
    os.makedirs(os.path.dirname(ip), exist_ok=True)
    with io.open(ip, "w", encoding="utf-8", newline="\n") as f:
        json.dump(intake, f, ensure_ascii=False, indent=2)
        f.write("\n")
    print("Recorded in %s: knowledge base %s.%s" % (ip, {"yes": "used - " + rec.get("path", ""), "built": "made for this course - "
                                                         + rec.get("path", ""), "declined": "declined - " + rec.get("reason", "")}[answer],
                                                   "\n  The Stage 2 page will show it as a finding." if answer == "declined" else ""))
    return 0


# ------------------------------------------------------------------ plain messages
def no_kb(kb):
    print("Stopped - this folder is not a knowledge base the factory can read:\n    %s\n"
          "  A Course Source Processor knowledge base has SOURCE_MANIFEST.json and a sources folder at\n"
          "  the top; an older docling one has 00_INDEX\\SOURCE_MANIFEST.json. Point at the folder that\n"
          "  holds one of those (often called KNOWLEDGE_BASE or knowledge_base)." % kb)
    return 2


def refuse_inside(course, kb):
    print("Stopped - nothing was written.\n\n  The course folder is inside the knowledge base:\n    %s\n"
          "  The knowledge base is read-only; the factory never writes into it. Give the course's own\n"
          "  folder instead, outside the knowledge base." % course)
    return 2


# ------------------------------------------------------------------ the course folder, never a made-up one (2.48.1)
def ancestors(p):
    p = os.path.abspath(p)
    while True:
        yield p
        up = os.path.dirname(p)
        if up == p:
            return
        p = up


def factory_root():
    """The factory's own folder - the checkout it runs from, or the installed plugin. Course work never goes here."""
    plugin = os.path.abspath(__file__)
    for _ in range(5):                             # scripts, kb, course-factory, skills, plugin
        plugin = os.path.dirname(plugin)
    up = os.path.dirname(plugin)
    return up if any(os.path.exists(os.path.join(up, m)) for m in (".git", ".claude-plugin")) else plugin


def not_here(work):
    """Why course work may not be written into this folder, or None: it is inside the factory, or inside a
    knowledge base or the knowledge_base* folder that holds them (L14)."""
    if inside(work, factory_root()):
        return "it is inside the factory itself (%s) - the factory never keeps course work in its own folder" % factory_root()
    for a in ancestors(work):
        if os.path.basename(a).lower().startswith("knowledge_base") or detect(a):
            return "it is inside a knowledge base (%s) - that is read-only, and so is every folder in it" % a
    return None


def course_folder(given):
    """(work folder, None) for --course, or (None, why not). Before 2.48.1 any folder was taken as it was, and made
    if it did not exist - so a wrong --course put retrieval packs into the factory repo and beside a knowledge base.
    Now it must exist and be the course's own folder or its master folder, outside the factory and every knowledge base."""
    ws = _ws()
    p = os.path.abspath(given)
    if not os.path.isdir(p):
        return None, "that folder does not exist"
    if not (ws.is_work(p) or ws.is_master(p)):
        return None, ("it is not a course folder - it has no working_claude\\ or to_review\\, and no source_files\\ "
                      "or knowledge base in it")
    w = ws.work_folder(p, create=False)
    why = not_here(w)
    if why:
        return None, why
    return ws.work_folder(p), None


def likely_course(kb):
    """The course folder a knowledge base belongs to: course\\ in the first master folder above it."""
    ws = _ws()
    for a in ancestors(os.path.dirname(os.path.abspath(kb))):
        if ws.is_master(a) and not not_here(a):
            return os.path.join(a, ws.WORK)
    return None


def refuse_course(given, why, kb=None):
    guess = likely_course(kb) if kb and detect(kb) else None
    print("Stopped - nothing was written.\n\n  --course does not name this course's folder:\n    %s\n  %s.\n\n"
          "  Everything the factory writes goes into the course's own folder (course\\working_claude\\, course\\to_review\\)\n"
          "  - never into a knowledge base, the source files or the factory. Give the master folder that holds\n"
          "  source_files\\ and the knowledge base, or its course\\ folder.%s"
          % (os.path.abspath(given), why, ("\n\n  For this knowledge base that is:\n    --course \"%s\"" % guess) if guess else ""))
    return 2


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    fi = sub.add_parser("find"); fi.add_argument("folder"); fi.add_argument("--json", action="store_true")
    d = sub.add_parser("detect"); d.add_argument("kb")
    s = sub.add_parser("sources"); s.add_argument("kb"); s.add_argument("--course", required=True); s.add_argument("--json", action="store_true")
    c = sub.add_parser("decide"); c.add_argument("course"); c.add_argument("--keep", action="append", default=[])
    c.add_argument("--different", action="append", default=[])
    k = sub.add_parser("decision"); k.add_argument("course")
    k.add_argument("--yes", metavar="KB"); k.add_argument("--built", metavar="KB"); k.add_argument("--declined", metavar="REASON")
    q = sub.add_parser("search"); q.add_argument("kb"); q.add_argument("query"); q.add_argument("--course", required=True)
    q.add_argument("--top", type=int, default=12); q.add_argument("--all", action="store_true")
    q.add_argument("--stdout", action="store_true", help="print the pack, write nothing at all")
    q.add_argument("--local", action="store_true", help="leave out step 1, the online Knowledge Base's saved passages")
    o = sub.add_parser("online"); o.add_argument("action", choices=("save", "documents", "check", "status"))
    o.add_argument("query", nargs="?"); o.add_argument("--course", required=True); o.add_argument("--file")
    ct = sub.add_parser("cites"); ct.add_argument("kb"); ct.add_argument("--script", required=True)
    b = sub.add_parser("build"); b.add_argument("folder"); b.add_argument("--course")
    b.add_argument("--builder", metavar="FOLDER", help="where the Course KB Builder is, when it is not found by itself")
    b.add_argument("--engine", choices=("auto", "factory", "exe"), default=None,
                   help="which builder makes it: the factory's own (needs PyMuPDF), the Course KB Builder program, or auto "
                        "(env NOVIKONTAS_KB_ENGINE, else auto)")
    b.add_argument("--timeout-min", type=int, default=180)
    a = ap.parse_args(argv)
    if getattr(a, "course", None):                 # what the factory writes goes to course\ (L40)
        given = a.course
        a.course, why = course_folder(given)
        if why:
            return refuse_course(given, why, getattr(a, "kb", None))
    if a.cmd == "find":
        return cmd_find(a.folder, a.json)
    if a.cmd == "detect":
        fmt = detect(a.kb)
        print(fmt or "not a knowledge base")
        return 0 if fmt else 2
    if a.cmd == "sources":
        return cmd_sources(a.kb, a.course, a.json)
    if a.cmd == "decide":
        return cmd_decide(a.course, set(a.keep), set(a.different))
    if a.cmd == "decision":
        return cmd_decision(a.course, a.yes, a.built, a.declined)
    if a.cmd == "build":
        return cmd_build(a.folder, a.course, a.builder, a.timeout_min, a.engine)
    if a.cmd == "cites":
        return cmd_cites(a.kb, a.script)
    if a.cmd == "online":
        return cmd_online(a.action, a.course, a.file, a.query)
    return cmd_search(a.kb, a.query, a.course, a.top, a.all, a.stdout, a.local)


if __name__ == "__main__":
    sys.exit(main())
