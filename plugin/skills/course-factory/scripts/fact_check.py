#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Every claim of a module's content script proved in the course's own sources - the fact-checker agent's tool (L4).

    fact_check.py prepare <course> --module 1 [--reuse <old store>] [--dry]
                                                      every claim, searched; what is already proved is proved here: an
                                                      earlier verdict on the same words, the writer's quote, a source's
                                                      own words (--dry: counts only, nothing written)
    fact_check.py next    <course> --module 1 [--n 20] the next claims to judge, each with its source passages (JSON)
    fact_check.py search  <course> --module 1 "<words>" [--top 5]   one more search of the knowledge base
    fact_check.py judge   <course> --module 1 --file <verdicts.json>  the agent's verdicts, each quote checked
    fact_check.py fixes   <course> --module 1 [--apply]  the cuts and corrections as a change list for content_script propose
                                                      (--apply: an unattended build applies them itself, each logged)
    fact_check.py status  <course> --module 1

WHY THIS EXISTS
A script is written by a model, and a model writes from memory: a slide can state a pressure, a rule or a reason that no
source of the course holds, and a ship's officer learns it as a fact. So once a module's script is written, every claim
is looked up in the course's own knowledge base (built from source_files). The mechanical part is here - finding the
claims, searching, proving what a passage says word for word, refusing a quote no source holds - so the agent's own
rules stay short: it reads a claim and its passages and says found, partly or not found.

WHAT A CLAIM IS
A line a slide shows (its text or its points, the answer it reveals), a line of the instructor's notes that holds a
number, and the right answer and feedback of a question. Lines of fewer than four words with no number, and questions,
are not claims. A claim is known by its words: an unchanged line keeps its verdict, a changed one is judged again.
A slide's figure (the build sheet's n2d or 2D kit spec) is held to the same: what it says, an action with its reading,
an option's rating, a tag, a chart's measured points. Its unproven lines are listed for the builder, who changes the
figure's spec; the compile reports a figure line not judged or not proved.

WHAT IS PROVED BEFORE THE AGENT READS IT
The agent judges only what is new. prepare carries over an earlier verdict - found or not a claim - on the same words in
the same kind of field (moved to another screen, a rebuilt script, the store's history of dropped lines, or an old
store named with --reuse) while the source it cites still holds its quote. It accepts the writer's quote, recorded on the
screen as "quotes": {"<the line>": "<the source's words>"}, when a passage holds it word for word and it holds the
line's numbers and half its words. What a source sentence says word for word is proved as before.

The verdicts are in working_claude/fact_check/MNN.json. content_script.py's check refuses the approval while a claim of
a course with a knowledge base is not judged, or one judged not found or partly is still in the script. Exit 0, 1
problems or claims left, 2 bad input.
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import math
import os
import re
import sys
from collections import Counter

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "kb", "scripts"))
import content_script as cs  # noqa: E402
import workspace  # noqa: E402

PROVED_SHARE = 0.8          # a passage sentence holding this share of a claim's words, and all its numbers, proves it
WRITER_SHARE = 0.5          # a writer's quote holds this share of its line's words and all its numbers: it is that line's
REUSED = ("found", "not_a_claim")
WRITER_BY = "writer quote"  # the verdict an earlier version gave a line on the writer's quote alone - judged again now
CHECKER = "fact-checker"    # the role of the independent agent: a verdict by anyone else is never carried over
CARRIED_BY = (CHECKER, "reuse", "the words match", "corrected from the source")   # judged by the checker, or by a source word for word
ROLE_ENV = "NOVIKONTAS_AGENT_ROLE"   # the agent card sets it; judge --by says it too
NEGATIONS = {"not", "never", "no", "none", "cannot", "without", "nor", "neither"}
SAME_KIND = {"points": "text"}   # a slide's points are its text's words
PASSAGE_CHARS = 450
VERDICTS = ("found", "partly", "not_found", "not_a_claim")
NUM = re.compile(r"\d{1,3}(?:[ ,]\d{3})+(?!\d)|\d+(?:[.,]\d+)?")
WORD = re.compile(r"[^\W\d_]{3,}", re.U)


def store_path(course, module):
    return workspace.claude_path(course, "fact_check", "%s.json" % cs.mid(module))


def load_store(course, module):
    try:
        return json.load(io.open(store_path(course, module), encoding="utf-8"))
    except (OSError, ValueError):
        return {"module": str(module), "claims": {}}


def save_store(course, module, st):
    p = store_path(course, module)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    io.open(p, "w", encoding="utf-8", newline="\n").write(json.dumps(st, ensure_ascii=False, indent=1))
    return p


def shared_paths(course):
    """the stores of proved claims every module (and, with NOVIKONTAS_PROVED_CLAIMS, every course) reads and adds to"""
    out = [workspace.claude_path(course, "fact_check", "proved.json")]
    env = os.environ.get("NOVIKONTAS_PROVED_CLAIMS")
    return out + ([env] if env else [])


def shared_rows(course):
    rows = []
    for p in shared_paths(course):
        try:
            rows += [r for r in json.load(io.open(p, encoding="utf-8")).get("claims", {}).values() if isinstance(r, dict)]
        except (OSError, ValueError, AttributeError):
            pass
    return rows


def save_shared(course, rows):
    """what the checker proved stays proved: one row for each normalised sentence, with who judged it"""
    for p in shared_paths(course):
        try:
            have = json.load(io.open(p, encoding="utf-8")).get("claims", {})
        except (OSError, ValueError, AttributeError):
            have = {}
        new = dict(have)
        for r in rows:
            new.setdefault(same_claim(r.get("field"), r["text"]), r)
        if new != have:
            os.makedirs(os.path.dirname(p) or ".", exist_ok=True)
            io.open(p, "w", encoding="utf-8", newline="\n").write(json.dumps({"claims": new}, ensure_ascii=False, indent=1))


def tokens(text):
    return set(re.findall(r"[^\W_]+", (text or "").lower(), re.U))


def only_moved(text, proved):
    """the line only moves, trims or reorders a proved claim's words: no new word, no new number, no negation dropped"""
    t, p = tokens(text), tokens(proved)
    return len(t) >= 4 and t <= p and numbers(text) <= numbers(proved) and (t & NEGATIONS) == (p & NEGATIONS)


def course_kbs(course):
    """the course's knowledge bases with a search index (kb_tool.py sources wrote where they are)"""
    try:
        src = json.load(io.open(workspace.claude_path(course, "kb_sources.json"), encoding="utf-8"))
    except (OSError, ValueError, TypeError):
        return []
    rows = src if isinstance(src, list) else src.get("entries") or [src]
    return [x["knowledge_base"] for x in rows if isinstance(x, dict) and x.get("knowledge_base")
            and os.path.isfile(os.path.join(x["knowledge_base"], "search_index", "index.json"))]


def has_sources(course):
    """a knowledge base with a search index, or passages of the online Knowledge Base the course saved"""
    import kb_online
    return bool(course_kbs(course) or kb_online.passages(course))


def stems(text):
    return [w[:5] for w in WORD.findall((text or "").lower()) if w not in cs.STOP]


def numbers(text):
    return {cs.plain_number(x) for x in NUM.findall(text or "")}


def norm(text):
    return re.sub(r"\s+", " ", re.sub(r"[^\w%.,-]+", " ", (text or "").lower())).strip()


def claim_id(sid, field, text):
    return hashlib.sha1(("%s|%s|%s" % (sid, field, norm(text))).encode("utf-8")).hexdigest()[:10]


def same_claim(field, text):
    """a claim's words and the kind of field it stands in, whatever its screen - an earlier verdict on it carries over"""
    return "%s|%s" % (SAME_KIND.get(field, field), norm(text))


def unbullet(line):
    return re.sub(r"^\s*[-*•]\s*", "", line or "").strip()


INSTRUCTION = re.compile(r"^(?:in pairs|in teams|pairs|write|tap|look|find|choose|mark|drag|match|sort|discuss|open|turn|"
                         r"compare|name|say|vote|read|watch|show|point|put|fill|draw|check)\b|\byour (?:card|screen|tablet|answers?)\b",
                         re.I)


def is_claim(line):
    """a line that states something: four words or a number - not a question, not an instruction to the room"""
    t = line.strip()
    return bool(t) and not t.endswith("?") and not INSTRUCTION.search(t) and (len(t.split()) >= 4 or bool(NUM.search(t)))


def field_lines(s, field):
    """a field's lines: a list as it is (a scenario's "why"), a text by its lines"""
    v = s.get(field)
    return [str(x) for x in v] if isinstance(v, list) else cs.lines_of(cs.as_text(v))


def record_claims(s):
    """the lines an activity's "record" states as fact: each reading's limit (its own wording, else made from "min" / "max"
    and the unit) and the value it expects ("expected", "expect", "value") - numbers a trainee is judged against"""
    out = []
    for f in s.get("record") or []:
        if not isinstance(f, dict):
            continue
        ask, unit = str(f.get("ask") or f.get("id") or "").strip(), str(f.get("unit") or "").strip()
        lo, hi = f.get("min"), f.get("max")
        limit = str(f.get("limit") or "").strip()
        if not limit and lo not in (None, "") and hi not in (None, ""):
            limit = "%s to %s %s" % (_num(lo), _num(hi), unit)
        elif not limit and lo not in (None, ""):
            limit = "at least %s %s" % (_num(lo), unit)
        elif not limit and hi not in (None, ""):
            limit = "at most %s %s" % (_num(hi), unit)
        if limit:
            out.append("%s: limit %s" % (ask, re.sub(r"\s+", " ", limit).strip()))
        for key in ("expected", "expect", "value"):
            if f.get(key) not in (None, ""):
                out.append("%s: expected %s %s" % (ask, _num(f[key]) if not isinstance(f[key], str) else f[key], unit if not isinstance(f[key], str) else ""))
                break
    return [re.sub(r"\s+", " ", x).strip() for x in out]


def claims_of(script):
    """[(id, screen, field, line number, words)] - every claim of the script"""
    out = []

    def add(sid, field, n, line):
        line = re.sub(r"^\s*[-*•]\s*", "", line).strip()
        if is_claim(line):
            out.append((claim_id(sid, field, line), sid, field, n, line))
    for s in script.get("screens", []):
        sid, k = s.get("id"), s.get("kind")
        if k == "slide":
            field = "points" if s.get("points") else "text"
            if s.get("choices"):              # a scenario: its lines set the situation, its "why" lines state the facts
                field = "why"
            for n, x in enumerate(field_lines(s, field), 1):
                add(sid, field, n, x)
            for n, x in enumerate(cs.lines_of(cs.as_text(s.get("reveal"))), 1):
                add(sid, "reveal", n, x)
            for n, x in enumerate(cs.lines_of(s.get("notes")), 1):
                if NUM.search(x):
                    add(sid, "notes", n, x)
        elif k == "activity":
            for n, x in enumerate(record_claims(s), 1):
                add(sid, "record", n, x)
        elif k in cs.TASKS:
            _, right, _ = cs.read_answer(s)
            for n, x in enumerate(right, 1):
                add(sid, "answer", n, x)
            for n, x in enumerate(cs.lines_of(cs.as_text(s.get("feedback"))), 1):
                add(sid, "feedback", n, x)
    return out


FIGURE_SPECS = (".n2d.json", ".kit2d.json", ".kit.json")
FIGURE_SKIP = {"id", "is", "type", "d", "fluid", "kind", "dir", "captionAt", "class", "from", "fromIn", "src", "look", "mat",
               "shade", "fill", "tone", "side", "anchor", "path", "ease", "mode", "why", "why_text", "_todo", "_brief", "form",
               "scene", "world", "links", "go", "fail", "cut", "wrong", "bug", "mark", "on", "at", "to", "for"}


def _num(x):
    return ("%g" % x) if isinstance(x, (int, float)) and not isinstance(x, bool) else str(x)


def n2d_lines(spec):
    """the lines an n2d figure states: its point, each action with its reading, each option's rating, each tag on the thing
    it names, a chart's measured points, its limit and its scale"""
    out, names = [spec.get("say")], {}
    for t in spec.get("things") or []:
        names[t.get("id")] = t.get("name")
    for z in spec.get("zones") or []:
        names[z.get("id")] = z.get("name")
    for key in ("layers", "events", "stages", "tasks", "items"):
        for t in spec.get(key) or []:
            names[t.get("id")] = t.get("name")
    for q in spec.get("layers") or []:
        if q.get("note"):
            out.append("%s: %s" % (q.get("name"), q["note"]))
    for e in spec.get("events") or []:
        out.append("%s: %s" % (e.get("at"), e.get("name")))
    unit = " %s" % spec["unit"] if spec.get("unit") and spec.get("form") == "tree" else ""

    def parts(nd):
        names[nd.get("id") or nd.get("name")] = nd.get("name")
        if nd.get("value") is not None:
            out.append("%s: %s%s" % (nd.get("name"), _num(nd["value"]), unit))
        for c in nd.get("parts") or []:
            if isinstance(c, dict):
                parts(c)
    if isinstance(spec.get("root"), dict):
        parts(spec["root"])
    rows, cols = spec.get("rows") or [], spec.get("cols") or []
    for r, row in enumerate(spec.get("cells") or []):
        for c, w in enumerate(row or []):
            if w and r < len(rows) and c < len(cols):
                out.append("%s - %s: %s" % (rows[r], cols[c], w))
    for it in spec.get("items") or []:
        if isinstance(it.get("at"), list):
            out.append("%s: %s" % (it.get("name"), ", ".join(str(a) for a in it["at"])))
    tname = {t.get("id"): t.get("name") for t in spec.get("tasks") or []}
    for t in spec.get("tasks") or []:
        after = [tname.get(a, a) for a in ([t["after"]] if isinstance(t.get("after"), str) else t.get("after") or [])]
        what = "a milestone" if t.get("milestone") else "%s %s" % (_num(t.get("days")), "weeks" if spec.get("unit") == "week" else "days")
        out.append("%s: %s%s" % (t.get("name"), what, ", after " + " and ".join(after) if after else ""))
    for k in spec.get("callouts") or []:
        if k.get("note"):
            out.append("%s: %s" % (k.get("name"), k["note"]))
    opts = [o.get("name") for o in spec.get("options") or []]
    for q in spec.get("qualities") or []:
        for i, w in enumerate(q.get("words") or []):
            if i < len(opts):
                out.append("%s - %s: %s" % (opts[i], q.get("name"), w))
    x, y = spec.get("x") or {}, spec.get("y") or {}
    for s in spec.get("series") or []:
        pts = ", ".join("%s %s %s %s" % (_num(p[0]), x.get("unit", ""), _num(p[1]), y.get("unit", ""))
                        for p in s.get("pts") or [] if isinstance(p, list) and len(p) == 2)
        out.append(re.sub(r"\s+", " ", "%s by %s: %s" % (s.get("name") or y.get("name"), x.get("name"), pts)))
    lim = spec.get("limit") or {}
    if lim.get("value") is not None:
        out.append("%s: %s %s" % (lim.get("name") or "Limit", _num(lim["value"]), y.get("unit", "")))
    sc = spec.get("scale") or {}
    if sc.get("bands"):
        out.append("%s: %s" % (sc.get("name"), ", ".join("%s up to %s %s" % (b.get("name"), _num(b.get("to")), y.get("unit", ""))
                                                        for b in sc["bands"] if (b.get("to") or 0) < 99)))
    for st in spec.get("steps") or []:
        if spec.get("form") == "steps":
            out.append("%s - %s" % (st.get("do"), st["read"]) if st.get("read") else st.get("do"))
        tag = st.get("tag")
        if isinstance(tag, dict):
            for k, v in tag.items():
                who = names.get(k) or (opts[int(k)] if str(k).isdigit() and int(k) < len(opts) else k)
                out.append("%s: %s" % (who, v))
        elif tag:
            out.append(tag)
    # the order a figure draws is a claim too: which thing feeds which (a path's links, else the chains its steps send
    # along), a cycle's stages round in order - a sequence in the wrong order, a result before its cause, is not proved
    if spec.get("form") == "path":
        chains = [str(c).split(":")[0] for c in spec.get("links") or []] or \
            [c for st in spec.get("steps") or [] for c in ([st["go"]] if isinstance(st.get("go"), str) else st.get("go") or [])]
        for c in chains:
            ids = [i.strip() for i in c.split(">")]
            if len(ids) > 1:
                out.append(" -> ".join(str(names.get(i) or i) for i in ids))
    if spec.get("form") == "cycle" and len(spec.get("stages") or []) > 1:
        st = [t.get("name") for t in spec["stages"]]
        out.append(" -> ".join(st + st[:1]))
    return [str(x).strip() for x in out if x]


def kit_lines(spec):
    """the words a 2D kit spec prints (not its ids, parts or path data)"""
    out = []

    def walk(x, key=None):
        if isinstance(x, dict):
            for k, v in x.items():
                if k not in FIGURE_SKIP:
                    walk(v, k)
        elif isinstance(x, list):
            for v in x:
                walk(v, key)
        elif isinstance(x, str) and key not in FIGURE_SKIP:
            out.append(x)
    walk(spec)
    return out


def figure_claims(course, module):
    """[(id, screen, "figure", line number, words)] - every claim the module's figures draw (the build sheet's specs)"""
    if not course:
        return []
    m = cs.mid(module)
    try:
        build = cs.load(os.path.join(cs.paths(course, module)["dir"], m + ".build.json"))
    except (OSError, ValueError):
        return []
    figdir, out = workspace.claude_path(course, "figures", m), []
    for sid, b in sorted((build.get("screens") or {}).items()):
        b = b or {}
        shown = b.get("figures") if isinstance(b.get("figures"), dict) else {}      # a compare's figures, one over each column
        refs = [b.get("figure")] + [v for _, v in sorted(shown.items())]
        n = 0
        for rel in dict.fromkeys(str(r or "").replace("\\", "/") for r in refs):
            if not rel.lower().endswith(FIGURE_SPECS):
                continue
            try:
                spec = json.load(io.open(os.path.join(figdir, rel), encoding="utf-8"))
            except (OSError, ValueError):
                continue
            lines = n2d_lines(spec) if rel.lower().endswith(".n2d.json") else kit_lines(spec)
            say = re.sub(r"\s+", " ", str(spec.get("say") or "")).strip() if isinstance(spec, dict) else ""
            for x in lines:
                n += 1
                x = re.sub(r"\s+", " ", x).strip()        # an action drawn is no instruction to the room: four words or a number
                # the figure's "say" is its point, a statement whatever its length - always judged
                if x and not x.endswith("?") and (len(x.split()) >= 4 or NUM.search(x) or x == say):
                    out.append((claim_id(sid, "figure", x), sid, "figure", n, x))
    return out


class Index:
    """the knowledge bases' BM25 indexes, loaded once, and the online Knowledge Base's passages the course saved (step 1:
    a saved passage that holds half the words comes first)"""
    online = ()

    def __init__(self, kbs, course=None):
        import kb_tool
        self.kb_tool, self.kbs = kb_tool, []
        for kb in kbs:
            idx = json.load(io.open(os.path.join(kb, "search_index", "index.json"), encoding="utf-8"))
            self.kbs.append((kb, idx))
        self.online = kb_tool.kb_online.passages(course) if course else []

    def online_hits(self, q, top=3):
        """(the saved online passages that answer the query - step 1 of the search order, the others that hold its words)"""
        ko = self.kb_tool.kb_online
        hits = [{"score": h["share"], "src": h["src"], "text": h["text"]}
                for h in ko.search(None, q, top, saved=self.online)] if self.online else []
        return [h for h in hits if h["score"] >= ko.FOUND_SHARE], [h for h in hits if h["score"] < ko.FOUND_SHARE]

    def search(self, q, top=3):
        first, rest = self.online_hits(q, top)
        hits = []
        for kb, idx in self.kbs:
            k1, b = idx["bm25"]["k1"], idx["bm25"]["b"]
            N, avg, chunks, df, post = idx["chunk_count"], idx["avg_tokens_per_chunk"], idx["chunks"], idx["df"], idx["postings"]
            score = Counter()
            for t in dict.fromkeys(self.kb_tool.toks_for(idx)(q)):
                if t in post:
                    idf = math.log(1 + (N - df[t] + 0.5) / (df[t] + 0.5))
                    for ci, tf in post[t]:
                        n = chunks[ci].get("n") or avg
                        score[ci] += idf * tf * (k1 + 1) / (tf + k1 * (1 - b + b * n / avg))
            with open(os.path.join(kb, "search_index", "chunks.jsonl"), "rb") as f:
                for ci, sc in score.most_common(top * 3):
                    c = chunks[ci]
                    if c.get("nav"):
                        continue
                    f.seek(c["off"])
                    rec = json.loads(f.read(c["bytes"]).decode("utf-8"))
                    pages = rec.get("page_start"), rec.get("page_end")
                    hits.append({"score": sc, "src": "%s p.%s" % (rec.get("source_filename"), pages[0] if pages[0] == pages[1] or not pages[1]
                                                                 else "%s-%s" % pages), "text": rec.get("text") or ""})
        hits.sort(key=lambda h: -h["score"])
        return self._top(first + hits + rest, top)

    def holds(self, quote):
        """is the quote word for word in any passage of the indexes - for a quote of mostly numbers (a table row) that the
        ranking never brings into the top hits"""
        if any(quote_in(quote, [p["text"]]) for p in self.online):
            return True
        for kb, _ in self.kbs:
            with io.open(os.path.join(kb, "search_index", "chunks.jsonl"), encoding="utf-8") as f:
                for line in f:
                    if line.strip() and quote_in(quote, [json.loads(line).get("text") or ""]):
                        return True
        return False

    def says(self, quote, src=""):
        """the passage that holds the quote word for word -> its src, or None. A src naming a source file of the index is
        searched in that file only; one the index does not name, in every passage"""
        q = norm(quote).replace(" ", "")
        if len(q) < 10:
            return None
        if getattr(self, "_texts", None) is None:
            ko = self.kb_tool.kb_online
            self._texts = [(re.split(r"\s+p{1,2}\.\s*\d", ko.cite(p))[0], ko.cite(p), norm(p["text"]).replace(" ", ""))
                           for p in self.online]
            for kb, _ in self.kbs:
                with io.open(os.path.join(kb, "search_index", "chunks.jsonl"), encoding="utf-8") as f:
                    for line in f:
                        if line.strip():
                            rec = json.loads(line)
                            a, b = rec.get("page_start"), rec.get("page_end")
                            self._texts.append((rec.get("source_filename") or "", "%s p.%s" % (
                                rec.get("source_filename"), a if a == b or not b else "%s-%s" % (a, b)),
                                norm(rec.get("text") or "").replace(" ", "")))
        name = re.split(r"\s+p{1,2}\.\s*\d", src or "")[0].strip().lower()
        rows = [t for t in self._texts if name and t[0].lower() == name] or self._texts
        return next((s for _, s, t in rows if q in t), None)

    @staticmethod
    def _top(hits, top):
        out, seen = [], set()
        for h in hits:
            if h["text"] not in seen:
                seen.add(h["text"])
                out.append(h)
            if len(out) >= top:
                break
        return out


def sentences(text):
    return [x.strip() for x in re.split(r"(?<=[.;:!?])\s+|\n+", text or "") if len(x.strip()) > 3]


def best_sentence(claim, text):
    """(share of the claim's words the best sentence holds, has all its numbers, the sentence)"""
    want, nums = set(stems(claim)), numbers(claim)
    best = (0.0, False, "")
    for x in sentences(text):
        got = set(stems(x))
        share = len(want & got) / float(len(want)) if want else 0.0
        has = nums <= numbers(x)
        if (share, has) > best[:2]:
            best = (share, has, x)
    return best


def passage(claim, text):
    """the part of a source piece around the sentence that best matches the claim, at most PASSAGE_CHARS"""
    _, _, s = best_sentence(claim, text)
    i = text.find(s) if s else 0
    lo = max(0, i - (PASSAGE_CHARS - len(s)) // 2)
    return re.sub(r"\s+", " ", text[lo:lo + PASSAGE_CHARS]).strip()


def old_rows(path, module):
    """the judged rows of an earlier store (a file, or a folder holding MNN.json) - its claims and its history"""
    if os.path.isdir(path):
        path = os.path.join(path, "%s.json" % cs.mid(module))
    try:
        st = json.load(io.open(path, encoding="utf-8"))
    except (OSError, ValueError, TypeError):
        return []
    if isinstance(st, list):
        return [r for r in st if isinstance(r, dict)]
    return [r for part in ("claims", "history") for r in (st.get(part) or {}).values() if isinstance(r, dict)]


def writer_quotes(script):
    """{(screen, line's words): quote} - the source's words the writer recorded beside a line"""
    out = {}
    for s in script.get("screens", []):
        for line, quote in (s.get("quotes") or {}).items() if isinstance(s.get("quotes"), dict) else []:
            if isinstance(quote, str) and quote.strip():
                out[(s.get("id"), norm(unbullet(line)))] = quote.strip()
    return out


def prepare(course, module, index=None, reuse=(), counts=None, save=True):
    """every claim searched; what is already proved is proved here: an earlier verdict on the same words whose source still
    holds its quote, the writer's quote a passage holds word for word, a source sentence saying it word for word.
    -> (store, new, proved here); `counts`, if given, gets how each was proved"""
    script = cs.load(cs.paths(course, module)["script"])
    st = load_store(course, module)
    kbs = course_kbs(course)
    if not has_sources(course):
        return st, 0, 0
    index = index or Index(kbs, course)
    old, hist = st.get("claims") or {}, st.get("history") or {}
    pool = {}
    for r in list(old.values()) + list(hist.values()) + [r for p in reuse for r in old_rows(p, module)] + shared_rows(course):
        if r.get("by") not in CARRIED_BY:
            continue                        # the writer's own judging proved nothing: only the checker's verdict is carried over
        if r.get("verdict") in REUSED and r.get("text") and (r["verdict"] == "not_a_claim" or r.get("quote")):
            pool.setdefault(same_claim(r.get("field"), r["text"]), r)
    quotes = writer_quotes(script)
    c = counts if counts is not None else {}
    for k in ("reused", "writer", "words", "stale", "writer_refused"):
        c.setdefault(k, 0)
    st["claims"], new, auto = {}, 0, 0
    for cid, sid, field, n, text in claims_of(script) + figure_claims(course, module):
        prev = old.get(cid)
        if prev and prev.get("verdict") and prev.get("by") in CARRIED_BY:
            st["claims"][cid] = dict(prev, line=n)
            continue
        if prev and prev.get("verdict"):       # judged by the writer's quote, or by anyone but the checker: judged now
            c["not_independent"] = c.get("not_independent", 0) + 1
            prev = {k: v for k, v in prev.items() if k not in ("verdict", "quote", "source", "by", "fix", "why")}
        new += 0 if prev else 1
        row = {"screen": sid, "field": field, "line": n, "text": text}
        was, wq = pool.get(same_claim(field, text)), quotes.get((sid, norm(text)))
        if was and was["verdict"] == "not_a_claim":
            row.update(verdict="not_a_claim", why=was.get("why") or "", by="reuse")
            c["reused"] += 1
        elif was and index.says(was["quote"], was.get("source")):
            row.update(verdict="found", quote=was["quote"], source=was.get("source") or "", by="reuse")
            c["reused"] += 1
        elif not was and (moved := next((r for r in pool.values() if r["verdict"] == "found"
                                         and SAME_KIND.get(r.get("field"), r.get("field")) == SAME_KIND.get(field, field)
                                         and only_moved(text, r["text"]) and index.says(r["quote"], r.get("source"))), None)):
            row.update(verdict="found", quote=moved["quote"], source=moved.get("source") or "", by="reuse")
            c["reused"] += 1
        elif wq:
            want, got = set(stems(text)), set(stems(wq))
            src = (numbers(text) <= numbers(wq) and want and len(want & got) >= WRITER_SHARE * len(want)) and index.says(wq)
            if src:
                # the quote is real, but whether it says what the line says is the fact-checker's judgement: it is put
                # first among the line's passages, never taken as the verdict (Gas Basic M01: two lines shipped unjudged)
                row["writer_quote"] = {"quote": wq, "source": src}
                c["writer"] += 1
            else:
                row["writer_quote"] = "refused - not in the sources word for word, or not this line's words and numbers"
                c["writer_refused"] += 1
        c["stale"] += 1 if was and not row.get("verdict") else 0
        if not row.get("verdict"):
            hits = None if prev and prev.get("passages") else index.search(text, 3)
            row["passages"] = prev["passages"] if hits is None else [{"src": h["src"], "text": passage(text, h["text"])} for h in hits]
            if hits is None:            # an online passage saved since the line was searched goes first (step 1)
                had = {p.get("src") for p in row["passages"]}
                hits = [h for h in index.online_hits(text)[0] if h["src"] not in had]
                row["passages"] = [{"src": h["src"], "text": passage(text, h["text"])} for h in hits] + row["passages"]
            if isinstance(row.get("writer_quote"), dict) and not any(p.get("text") == row["writer_quote"]["quote"] for p in row["passages"]):
                row["passages"] = [{"src": row["writer_quote"]["source"], "text": row["writer_quote"]["quote"],
                                    "from": "the writer's quote"}] + row["passages"]
            for h in hits or []:
                share, has, s = best_sentence(text, h["text"])
                if share >= PROVED_SHARE and has:
                    row.update(verdict="found", quote=s[:300], source=h["src"], by="the words match")
                    c["words"] += 1
                    break
        auto += 1 if row.get("verdict") else 0
        st["claims"][cid] = row
    for cid, r in old.items():              # a line gone from the script keeps its verdict for when its words come back
        if cid not in st["claims"] and r.get("verdict") in REUSED and r.get("text"):
            hist[same_claim(r.get("field"), r["text"])] = {k: r[k] for k in ("field", "text", "verdict", "quote", "source", "why", "by")
                                                           if k in r}
    if hist:
        st["history"] = hist
    if save:
        save_store(course, module, st)
        save_shared(course, [{k: r[k] for k in ("field", "text", "verdict", "quote", "source", "why", "by") if k in r}
                             for r in st["claims"].values()
                             if r.get("verdict") in REUSED and r.get("by") in (CHECKER, "the words match", "corrected from the source")
                             and (r["verdict"] == "not_a_claim" or r.get("quote"))])
    return st, new, auto


def quote_in(quote, texts):
    """the quote word for word in one of the texts - spaces, line breaks and case aside ("150m" is "150 m")"""
    q = norm(quote).replace(" ", "")
    return len(q) >= 10 and any(q in norm(t).replace(" ", "") for t in texts)


def judge(course, module, verdicts, index=None, notes=None, by=None):
    """-> (recorded, [problems]) - a verdict whose quote no source passage holds is refused, so nothing is proved from
    memory. A fix equal to the line's own words is no correction: the verdict stands (said in `notes`, if given).
    `by` is the role that judged (the agent card sets NOVIKONTAS_AGENT_ROLE): only "fact-checker" is the independent
    checker - any other role, or none, is recorded as it is and never carried over by prepare"""
    by = (by or os.environ.get(ROLE_ENV) or "unstated").strip()
    st = load_store(course, module)
    probs, done = [], 0
    for v in verdicts if isinstance(verdicts, list) else []:
        cid = str((v or {}).get("id") or "")
        row = st["claims"].get(cid)
        if not row:
            probs.append("%s: no such claim (run prepare, then next)" % cid)
            continue
        verdict, quote, fix = v.get("verdict"), (v.get("quote") or "").strip(), (v.get("fix") or "").strip()
        if verdict not in VERDICTS:
            probs.append("%s: verdict is one of %s" % (cid, ", ".join(VERDICTS)))
            continue
        if verdict == "not_a_claim":
            why = (v.get("why") or "").strip()
            if not why:
                probs.append("%s: not_a_claim needs its why - an instruction, a made-up example, a situation, a statement "
                             "meant to be wrong" % cid)
                continue
            row.update(verdict=verdict, why=why, by=by)
            done += 1
            continue
        if verdict != "found" and not fix:
            probs.append("%s: %s needs its fix - \"cut\", or the corrected words with the quote they come from" % (cid, verdict))
            continue
        needs_quote = verdict in ("found", "partly") or (fix and fix.lower() != "cut")
        if needs_quote:
            texts = [p["text"] for p in row.get("passages") or []]
            if not quote_in(quote, texts):
                index = index or Index(course_kbs(course), course)
                texts = [h["text"] for h in index.search(quote, 5)] if quote else []
                if not quote_in(quote, texts) and not (quote and index.holds(quote)):
                    probs.append("%s: the quote is not in the sources word for word - copy it from a passage (or search again)" % cid)
                    continue
        if verdict != "found" and same_words(fix, row.get("text")):
            if notes is not None:
                notes.append("%s: the fix is the script's own line, word for word - that is no correction; the verdict %s is kept, "
                             "the line is still unproven (cut it or give the source's different words)" % (cid, verdict))
        row.update(verdict=verdict, quote=quote, source=(v.get("source") or "").strip(), fix=fix, by=by)
        done += 1
    save_store(course, module, st)
    save_shared(course, [{k: r[k] for k in ("field", "text", "verdict", "quote", "source", "why", "by") if k in r}
                         for r in st["claims"].values()
                         if r.get("verdict") in REUSED and r.get("by") == CHECKER and (r["verdict"] == "not_a_claim" or r.get("quote"))])
    return done, probs


def same_words(fix, text):
    """a fix that only repeats the line it is meant to correct (spacing, case, a leading bullet aside)"""
    return bool(fix) and fix.lower() != "cut" and norm(re.sub(r"^\s*[-*•]\s*", "", fix)) == norm(re.sub(r"^\s*[-*•]\s*", "", text or ""))


def fixes(course, module):
    """the change list for content_script.py propose: a line judged not found is cut, one judged partly (or not found
    with sourced words) gets its corrected words. Questions are listed for the person - an answer is never changed here -
    and figure lines for the builder, who changes the figure's spec"""
    script = cs.load(cs.paths(course, module)["script"])
    st = load_store(course, module)
    by_field, asks = {}, []
    for row in st["claims"].values():
        if row.get("verdict") in ("partly", "not_found") and row.get("fix"):
            if row["field"] in ("answer", "feedback", "figure", "record"):
                asks.append(row)
            else:
                by_field.setdefault((row["screen"], row["field"]), []).append(row)
    changes = []
    for (sid, field), rows in sorted(by_field.items()):
        s = cs.screen_of(script, sid)
        if s is None:
            continue
        lines = field_lines(s, field)
        for r in rows:
            i = r["line"] - 1
            if same_words(r["fix"], r["text"]):
                continue               # not a correction: the row keeps the agent's verdict, never "corrected from the source"
            if 0 <= i < len(lines) and norm(re.sub(r"^\s*[-*•]\s*", "", lines[i])) == norm(r["text"]):
                lines[i] = None if r["fix"].lower() == "cut" else (("- " if lines[i].lstrip().startswith("-") else "") + r["fix"])
                if lines[i] is not None:          # the corrected words come from the source's quote: proved with it
                    st["claims"][claim_id(sid, field, r["fix"])] = {"screen": sid, "field": field, "line": r["line"], "text": r["fix"],
                                                                   "verdict": "found", "quote": r.get("quote", ""),
                                                                   "source": r.get("source", ""), "by": "corrected from the source"}
        kept = [x for x in lines if x is not None]
        new = kept if isinstance(s.get(field), list) else "\n".join(kept)
        if new != s.get(field) and new != cs.as_text(s.get(field)):
            changes.append({"screen": sid, "field": field, "new": new})
    save_store(course, module, st)
    return changes, asks


def status(course, module, script=None, which="all"):
    """{"claims", "judged", "unchecked": [claim texts], "unproven": [(screen, text, verdict)], "set_aside": [(screen, text,
    why)]} for the script ("script"), its figures ("figures") or both as they are now - a line set aside as no claim is
    listed for the person, never held"""
    script = script or cs.load(cs.paths(course, module)["script"])
    st = load_store(course, module)
    have = st.get("claims") or {}
    out = {"claims": 0, "judged": 0, "unchecked": [], "unproven": [], "set_aside": []}
    rows = (claims_of(script) if which != "figures" else []) + (figure_claims(course, module) if which != "script" else [])
    for cid, sid, field, n, text in rows:
        out["claims"] += 1
        row = have.get(cid)
        if not row or not row.get("verdict") or row.get("by") not in CARRIED_BY:   # a writer judging its own line is no check
            out["unchecked"].append(text)
            continue
        out["judged"] += 1
        if row["verdict"] == "not_a_claim":
            out["set_aside"].append((sid, text, row.get("why", "")))
        elif row["verdict"] != "found":
            out["unproven"].append((sid, text, row["verdict"]))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("cmd", choices=("prepare", "next", "search", "judge", "fixes", "status"))
    ap.add_argument("course")
    ap.add_argument("words", nargs="?")
    ap.add_argument("--module", required=True)
    ap.add_argument("--n", type=int, default=20)
    ap.add_argument("--top", type=int, default=5)
    ap.add_argument("--file")
    ap.add_argument("--apply", action="store_true", help="fixes: apply the change list - an unattended build only")
    ap.add_argument("--reuse", action="append", default=[], help="prepare: an earlier store (or its folder) whose verdicts carry over")
    ap.add_argument("--dry", action="store_true", help="prepare: count what would be proved, write nothing")
    ap.add_argument("--by", help="judge: the role that judged - \"fact-checker\" only when run as the fact-checker agent "
                                 "(or set %s); any other role is recorded and never carried over" % ROLE_ENV)
    a = ap.parse_args(argv)
    course = workspace.work_folder(a.course, create=False)
    if not os.path.isfile(cs.paths(course, a.module)["script"]):
        print("Stopped - module %s has no content script yet" % a.module)
        return 2
    if a.cmd in ("prepare", "next", "search", "judge") and not has_sources(course):
        print("Nothing to check against - the course has no knowledge base with a search index (kb_tool.py find / sources) "
              "and no saved passage of the online Knowledge Base (kb_tool.py online save).")
        return 2
    if a.cmd == "prepare":
        n = {}
        st, new, auto = prepare(course, a.module, reuse=a.reuse, counts=n, save=not a.dry)
        left = sum(1 for r in st["claims"].values() if not r.get("verdict"))
        print("Module %s: %d claim(s), %d new - %d proved here: %d by an earlier verdict on the same words, %d a source says "
              "word for word; %d for the fact-checker (next), %d of them with the writer's quote shown first.%s%s\n    %s"
              % (a.module, len(st["claims"]), new, auto, n["reused"], n["words"], left, n["writer"],
                 "\n    %d earlier verdict(s) whose quote the sources no longer hold: judged again" % n["stale"] if n["stale"] else "",
                 "\n    %d writer's quote(s) refused - not in the sources word for word, or not the line's words and numbers"
                 % n["writer_refused"] if n["writer_refused"] else "",
                 "dry run - nothing written" if a.dry else store_path(course, a.module)))
        return 1 if left else 0
    if a.cmd == "next":
        st, _, _ = prepare(course, a.module)            # a line changed since: judged again
        rows = [dict(id=cid, screen=r["screen"], field=r["field"], claim=r["text"], passages=r.get("passages") or [])
                for cid, r in st["claims"].items() if not r.get("verdict")][:a.n]
        # ASCII JSON (m + backslash-u00b3 + /h): a console that reads the output as cp1252 showed a figure's "m³/h" as "mÂ³/h", and the
        # quote copied from it was refused - escaped, the claim and its passages read the same through any console
        print(json.dumps(rows, ensure_ascii=True, indent=1) if rows else "[] - every claim is judged: run fixes")
        return 0
    if a.cmd == "search":
        if not (a.words or "").strip():
            print("Stopped - search needs the words to look for")
            return 2
        hits = Index(course_kbs(course), course).search(a.words, a.top)
        print(json.dumps([{"src": h["src"], "text": passage(a.words, h["text"])} for h in hits], ensure_ascii=True, indent=1))
        return 0
    if a.cmd == "judge":
        try:
            verdicts = json.load(io.open(a.file, encoding="utf-8-sig"))     # UTF-8, with or without the mark Windows tools write
        except (OSError, ValueError, TypeError) as err:
            print("Stopped - --file is a JSON list of {id, verdict, quote, source, fix} (not_a_claim: {id, verdict, why}): %s" % err)
            return 2
        notes = []
        done, probs = judge(course, a.module, verdicts, notes=notes, by=a.by)
        print("Recorded %d verdict(s).%s%s" % (done, "".join("\n  refused: " + p for p in probs), "".join("\n  note: " + n for n in notes)))
        return 1 if probs else 0
    if a.cmd == "fixes":
        changes, asks = fixes(course, a.module)
        p = os.path.join(os.path.dirname(store_path(course, a.module)), "%s.changes.json" % cs.mid(a.module))
        io.open(p, "w", encoding="utf-8", newline="\n").write(json.dumps(changes, ensure_ascii=False, indent=1))
        if a.apply and changes:
            # an unattended build has nobody to say yes: the cuts and the source's own words go in, each logged in
            # FEEDBACK_LOG.md for the expert to see in the editor
            if os.environ.get("NOVIKONTAS_AUTO_BUILD") != "1":
                print("Stopped - --apply is for an unattended build (NOVIKONTAS_AUTO_BUILD=1); attended, the operator sees the "
                      "changes first: content_script.py propose")
                return 2
            if os.path.isfile(cs.paths(course, a.module)["pending"]):
                print("Stopped - other changes wait to be applied or discarded first")
                return 1
            code = cs.cmd_propose(course, a.module, p, "fact-checker")
            code = code or cs.cmd_apply(course, a.module, True, "fact-checker, unattended - from the course's sources")
            return code
        print("%d slide field(s) to correct - shown to the operator first:\n    python %s propose %s --module %s --changes \"%s\" "
              "--proposed-by \"fact-checker\"" % (len(changes), os.path.join(HERE, "content_script.py"), a.course, a.module, p))
        for r in asks:
            if r["field"] == "figure":
                print("  figure %s - for the builder, in the figure's spec: \"%s\" -> %s" % (r["screen"], r["text"], r["fix"]))
            else:
                print("  question %s - for the person, never changed here: \"%s\" -> %s" % (r["screen"], r["text"], r["fix"]))
        return 0
    s = status(course, a.module)
    print("Module %s: %d claim(s), %d judged, %d not judged yet, %d not proved (found in no source, or only partly)."
          % (a.module, s["claims"], s["judged"], len(s["unchecked"]), len(s["unproven"])))
    for sid, text, v in s["unproven"][:20]:
        print("  %s  %-9s %s" % (sid, v, text[:110]))
    if s["set_aside"]:
        print("Set aside as no claim (%d) - for the person to glance at:" % len(s["set_aside"]))
        for sid, text, why in s["set_aside"][:20]:
            print("  %s  %s  (%s)" % (sid, text[:90], why[:60]))
    return 0 if not s["unchecked"] and not s["unproven"] else 1


if __name__ == "__main__":
    sys.exit(main())
