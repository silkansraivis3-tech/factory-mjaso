# -*- coding: utf-8 -*-
"""The online Knowledge Base - the "Knowledge Base" Claude connector - as the course saved it.

Step 1 of every search for course material. The connector is reached only through Claude, with each person's own
sign-in, so no script here calls it: the agent searches it (`search_knowledge`, English words), opens each hit
(`read_document_node`) and saves what it read with `kb_tool.py online save`. From then on the saved passages are a source
like the course's own knowledge base: kb_tool.py search reads them first, fact_check.py proves claims in them word for
word, kb_coverage.py counts them, and a script cites them as

    KB: <document> (<edition>) p.<page> node <node id>

Saved in <course>/working_claude/kb_online/passages.json: every passage with its document, edition, node id, page, text,
the query that found it and the date, and every search with its outcome - found, none, limited or offline. Only a search
whose outcome is found ends the search; the others go on to step 2 (the course's own knowledge base), 3 (the course
libraries on G:\\) and 4 (the web).

Standard library only.
"""
from __future__ import annotations

import io
import json
import os
import re
import sys
from datetime import date

HERE = os.path.dirname(os.path.abspath(__file__))
CONNECTOR = "Knowledge Base"
URL = "https://knowledge-base.waveskillpro.com/mcp"
TOOLS = ("search_knowledge", "read_document_node", "list_documents", "get_document", "get_document_structure",
         "read_document_asset")
STORE = ("kb_online", "passages.json")
WHAT = "Written by course-factory/kb/scripts/kb_tool.py online. Internal - never shipped."
OUTCOMES = ("found", "none", "limited", "offline")
ONLINE = "online:"           # how an online document is named among the course's sources (editions)
MIN_WORDS = 8                # a hit with fewer words holds a heading, not a passage
FOUND_SHARE = 0.5            # a saved passage holding this share of a query's words answers it: no further search
HEADING_ONLY = re.compile(r"^\s*(?:hierarchy:.*?)?node title:\s*[^\n]*$", re.I | re.S)
CITE_TAIL = re.compile(r"\s+p{1,2}\.\s*(?P<page>\d+)(?:\s*[-\u2013]\s*\d+)?\s+node\s+(?P<node>\S+)\s*$", re.I)
GENERIC = set("""identify explain describe name list choose follow use apply compare state show give find make check
what which when where why how does do is are the a an of on in to for and or with from by""".split())


# ------------------------------------------------------------------ the store
def _ws():
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), "scripts"))
    import workspace
    return workspace


def store_path(course):
    return _ws().claude_path(course, *STORE)


def store_beside_script(script_path):
    """the store of the course whose working_claude/script/MNN.json this is"""
    return os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(script_path))), *STORE)


def load(path):
    try:
        with io.open(path, encoding="utf-8") as f:
            st = json.load(f)
        if isinstance(st, dict):
            st.setdefault("passages", [])
            st.setdefault("searches", [])
            return st
    except (OSError, ValueError):
        pass
    return {"passages": [], "searches": []}


def save_store(path, st):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    st["_what"] = WHAT
    with io.open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(st, f, ensure_ascii=False, indent=1)
        f.write("\n")


def passages(course=None, path=None):
    return load(path or store_path(course))["passages"]


# ------------------------------------------------------------------ citing
def doc_label(p):
    return "%s (%s)" % (p["document"], p["version"]) if p.get("version") else p["document"]


def cite(p):
    return "KB: %s p.%s node %s" % (doc_label(p), p["page"], p["node_id"])


def member(p):
    """the name an online document has among the course's sources, for the edition questions"""
    return ONLINE + doc_label(p)


def is_cite(src):
    return str(src or "").strip().upper().startswith("KB:")


def cite_problem(src, saved):
    """None when the src names a saved passage (document, edition, page and node), else why not"""
    s = str(src).strip()[3:].strip()
    m = CITE_TAIL.search(s)
    if not m:
        return "an online source is written \"KB: <document> (<edition>) p.<page> node <node id>\""
    head, page, node = s[:m.start()].strip().lower(), int(m.group("page")), m.group("node")
    same = [p for p in saved if str(p.get("node_id")) == node and head in (p["document"].lower(), doc_label(p).lower())]
    if not same:
        return "no saved passage of the online Knowledge Base is node %s of %s (kb_tool.py online save)" % (node, s[:m.start()].strip())
    if not any(str(p.get("page")) == str(page) for p in same):
        return "node %s of %s is on p.%s, not p.%d" % (node, s[:m.start()].strip(), same[0].get("page"), page)
    return None


# ------------------------------------------------------------------ saving what the agent read
def _english(query):
    return not any(ch.isalpha() and ord(ch) > 0x24f or ch in "āčēģīķļņšūžĀČĒĢĪĶĻŅŠŪŽ" for ch in query)


def _ready(hit):
    v = hit.get("retrievalReady", hit.get("retrieval_ready"))
    return v is True or str(v).lower() == "true"


def keep_or_why(hit):
    """None when the hit is a passage to keep, else why it is left out"""
    text = (hit.get("text") or "").strip()
    if not _ready(hit):
        return "its document is not retrievalReady (a test upload or a failed one)"
    if not hit.get("document") or not str(hit.get("node_id") or "").strip():
        return "no document or node id - it could not be opened again"
    if hit.get("page") in (None, ""):
        return "no page - it could not be cited"
    if HEADING_ONLY.match(text) or len(re.findall(r"[^\W\d_]+", text)) < MIN_WORDS:
        return "a heading with no text - open the node (read_document_node) and save what it says"
    return None


def save(course, data, today=None, path=None):
    """data: one search, or a list of them: {"query", "outcome" (offline / none, or left out), "coverage", "seconds",
    "hits": [{"document", "document_id", "version", "node_id", "page", "heading", "text", "retrievalReady"}]}.
    -> (report lines, problems). A search is found only when it keeps a passage and its coverage is not limited."""
    path = path or store_path(course)
    st = load(path)
    today = today or date.today().isoformat()
    lines, probs = [], []
    for s in data if isinstance(data, list) else [data]:
        q = str((s or {}).get("query") or "").strip()
        if not q:
            probs.append("a search without its query")
            continue
        if not _english(q):
            probs.append("\"%s\": the Knowledge Base is searched in English - search again with English words" % q)
            continue
        given = (s.get("outcome") or "").strip().lower()
        if given and given not in OUTCOMES:
            probs.append("\"%s\": outcome is one of %s" % (q, ", ".join(OUTCOMES)))
            continue
        kept, left = [], []
        if given not in ("offline", "none"):
            for h in s.get("hits") or []:
                why = keep_or_why(h or {})
                if why:
                    left.append("%s node %s: %s" % ((h or {}).get("document") or "?", (h or {}).get("node_id") or "?", why))
                    continue
                kept.append({"document": str(h["document"]).strip(), "document_id": str(h.get("document_id") or ""),
                             "version": str(h.get("version") or "").strip(), "node_id": str(h["node_id"]).strip(),
                             "page": h["page"], "heading": str(h.get("heading") or "").strip(),
                             "text": h["text"].strip(), "query": q, "searched": today,
                             "coverage": str(s.get("coverage") or "").strip().lower()})
        limited = str(s.get("coverage") or "").strip().lower() == "limited"
        outcome = given or ("none" if not kept else "limited" if limited else "found")
        for p in kept:
            key = (p["document_id"] or p["document"], p["node_id"])
            st["passages"] = [x for x in st["passages"] if (x.get("document_id") or x["document"], x["node_id"]) != key] + [p]
        st["searches"].append({k: v for k, v in (("query", q), ("outcome", outcome), ("kept", len(kept)), ("left_out", left),
                                                 ("coverage", s.get("coverage")), ("seconds", s.get("seconds")),
                                                 ("searched", today)) if v not in (None, "", [])})
        undated = sorted({p["document"] for p in kept if not p["version"]})
        lines.append("\"%s\": %s - %d passage(s) saved%s%s%s" % (
            q, outcome, len(kept), ", %d left out" % len(left) if left else "",
            "" if outcome == "found" else "; go on to step 2, the course's own knowledge base",
            ("\n    no edition given for %s - read it from the document's title page and save it again, so a superseded "
             "edition is never cited" % ", ".join(undated)) if undated else ""))
        lines += ["    left out: " + x for x in left]
    save_store(path, st)
    return lines, probs


def record_documents(course, docs, path=None, today=None):
    """the list_documents answer, kept: only retrievalReady documents, with their edition"""
    path = path or store_path(course)
    st = load(path)
    ready = [{"document": str(d.get("document") or d.get("title") or d.get("name") or "").strip(),
              "document_id": str(d.get("document_id") or d.get("id") or ""), "version": str(d.get("version") or "").strip()}
             for d in docs or [] if isinstance(d, dict) and _ready(d)]
    st["documents"] = [d for d in ready if d["document"]]
    st["documents_listed"] = today or date.today().isoformat()
    save_store(path, st)
    return st["documents"], len(docs or []) - len(st["documents"])


# ------------------------------------------------------------------ editions: an online book beside the course's own
def edition_groups(course, local_rows, path=None):
    """the edition questions that hold an online document: rows like kb_tool.inventory's, the online documents (the
    listed ones and those of saved passages) added. -> [question] as kb_tool.question_for writes them"""
    import kb_tool
    st = load(path or store_path(course))
    seen, rows = set(), []
    for d in list(st.get("documents") or []) + st["passages"]:
        m = member(d)
        if m not in seen:
            seen.add(m)
            rows.append({"path": m, "file": d["document"], "title": d.get("version") or "", "sha256": "",
                         "duplicate_of": None})
    if not rows:
        return []
    _, editions, _ = kb_tool.group_sources(rows + [dict(r, sha256="") for r in local_rows])
    out = []
    for g in editions:
        if any(r["path"].startswith(ONLINE) for r in g):
            q = kb_tool.question_for(g)
            q["question"] = ("The online Knowledge Base and the course's own sources hold what looks like the same "
                             "publication more than once: %s. Which edition is current?" % " · ".join(
                                 "%s (%s)" % (r["file"], r["title"] or kb_tool.edition_hint(r)) for r in g))
            out.append(q)
    return out


# ------------------------------------------------------------------ searching what was saved
def _tok():
    import kb_tool
    return kb_tool.toks_for({})


def words(q):
    return [t for t in dict.fromkeys(_tok()(q)) if t not in GENERIC]


def search(course, q, top=5, skip=(), path=None, saved=None):
    """the saved passages ranked for the query, as kb_tool's hits ({file, path, p1, p2, unit, heading, text, src}) - each
    with the share of the query's words it holds. A superseded edition (`skip`, members) is left out."""
    want = words(q)
    if not want:
        return []
    tok = _tok()
    out = []
    for p in saved if saved is not None else passages(course, path):
        if member(p) in skip:
            continue
        have = set(tok(p["text"] + " " + p.get("heading", "")))
        n = sum(1 for w in want if w in have)
        if n:
            out.append({"score": float(n), "share": n / float(len(want)), "file": "KB: " + doc_label(p),
                        "path": "%s%s node %s" % (ONLINE, doc_label(p), p["node_id"]), "p1": p["page"], "p2": p["page"],
                        "unit": "page", "heading": p.get("heading", ""), "text": p["text"], "asset": "",
                        "src": cite(p), "coverage": p.get("coverage", ""), "online": True})
    out.sort(key=lambda h: (-h["share"], h["coverage"] == "limited", -len(h["text"])))
    return out[:top]


def answer(course, q, skip=(), path=None):
    """step 1 for one query -> (state, hits, why): "found" - a saved passage (not limited) holds at least half its words,
    no further search; "next" - go on to step 2, `why` in plain words"""
    st = load(path or store_path(course))
    hits = search(course, q, 5, skip, saved=st["passages"])
    good = [h for h in hits if h["share"] >= FOUND_SHARE and h["coverage"] != "limited"]
    if good:
        return "found", good, "the online Knowledge Base answers it"
    norm = " ".join(words(q))
    last = next((s for s in reversed(st["searches"]) if " ".join(words(s.get("query", ""))) == norm), None)
    if last and last.get("outcome") == "offline":
        why = "the online Knowledge Base could not be reached"
    elif last and last.get("outcome") == "limited":
        why = "the online Knowledge Base marked its answer coverage: limited"
    elif last:
        why = "the online Knowledge Base has nothing that says it"
    elif not st["searches"]:
        why = "the online Knowledge Base was not searched for this course (no connector in this session, or offline)"
    else:
        why = "no saved passage of the online Knowledge Base says it"
    return "next", hits, why


def status(course, path=None):
    st = load(path or store_path(course))
    by = {o: sum(1 for s in st["searches"] if s.get("outcome") == o) for o in OUTCOMES}
    secs = [float(s["seconds"]) for s in st["searches"] if isinstance(s.get("seconds"), (int, float))]
    return {"passages": len(st["passages"]), "documents": sorted({doc_label(p) for p in st["passages"]}),
            "searches": len(st["searches"]), "by_outcome": by,
            "seconds_per_search": round(sum(secs) / len(secs), 1) if secs else None,
            "documents_listed": len(st.get("documents") or [])}
