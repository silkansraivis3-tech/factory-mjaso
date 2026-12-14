# -*- coding: utf-8 -*-
"""test_fact_check - every claim of a content script proved in the course's own knowledge base (fact_check.py).

    python test_fact_check.py

Pinned:
  * the claims: a slide's lines (or its points) and its revealed answer, a note's line with a number, a question's
    right answer and feedback - not a short line, not a question, not a note without a number;
  * prepare proves a claim a source sentence says word for word, with every number; a reworded one goes to the agent;
  * judge refuses a quote no source holds (nothing proved from memory), a not found or partly without its fix, and new
    words without the quote they come from; a quote a fresh search finds is accepted;
  * fixes cuts a line found nowhere and rewrites one found partly - a change list content_script propose accepts; a
    question's answer is never changed, only listed;
  * the approval: a course with a knowledge base is refused while a claim is not judged or one not proved is still in
    the script; a changed line is judged again; a course without a knowledge base is not checked;
  * prepare proves what is already proved: an earlier verdict on the same words (another screen, the store's history, an
    old store with --reuse) while its source still holds the quote, and the writer's quote a passage holds word for word
    with the line's numbers - a quote no passage holds is refused; --dry writes nothing.
"""
from __future__ import annotations

import io
import json
import os
import re
import shutil
import sys
import tempfile
from collections import Counter

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "kb", "scripts"))
import content_script as cs  # noqa: E402
import fact_check as fc  # noqa: E402
import kb_tool  # noqa: E402

os.environ["NOVIKONTAS_AGENT_ROLE"] = "fact-checker"       # what the fact-checker agent card sets; the tests judge as that agent
PASS, FAIL = [], []
PIECES = [("Handout.pdf", 5, "Type C tanks are pressure vessels designed for about 18 bar gauge. They need no secondary barrier."),
          ("Handout.pdf", 6, "A semi-refrigerated ship cools the cargo, so its tanks can be lighter, and it needs a reliquefaction plant."),
          ("Guide.pdf", 40, "Ammonia attacks copper and zinc, so brass fittings are never used in ammonia service.")]


def check(name, ok, detail=""):
    (PASS if ok else FAIL).append(name)
    print(("  ok    " if ok else "  FAIL  ") + name + (("  -> " + str(detail)[:700]) if detail and not ok else ""))


def make_kb(kb):
    """a Course Source Processor knowledge base with its BM25 index - the format kb_tool.py reads"""
    os.makedirs(os.path.join(kb, "search_index"))
    chunks, df, post, off = [], Counter(), {}, 0
    with open(os.path.join(kb, "search_index", "chunks.jsonl"), "wb") as f:
        for i, (name, page, text) in enumerate(PIECES):
            b = (json.dumps({"source_filename": name, "source_path": name, "page_start": page, "page_end": page, "text": text}) + "\n").encode("utf-8")
            f.write(b)
            toks = kb_tool.toks(text)
            chunks.append({"n": len(toks), "off": off, "bytes": len(b), "nav": 0})
            for t, tf in Counter(toks).items():
                df[t] += 1
                post.setdefault(t, []).append([i, tf])
            off += len(b)
    io.open(os.path.join(kb, "search_index", "index.json"), "w", encoding="utf-8").write(json.dumps({
        "bm25": {"k1": 1.5, "b": 0.75}, "chunk_count": len(chunks), "avg_tokens_per_chunk": sum(c["n"] for c in chunks) / float(len(chunks)),
        "chunks": chunks, "df": dict(df), "postings": post}))


SCRIPT = {"module": 1, "title": "Gas tankers", "operator_language": "en", "status": "draft", "screens": [
    {"id": "s01", "kind": "slide", "title": "Type C tanks",
     "text": "Type C tanks are pressure vessels designed for about 18 bar gauge.\nType C tanks are painted green on every ship.\nShort line",
     "notes": "- Ask the room first.\n- The gauge on deck reads 18 bar.", "minutes": 3},
    {"id": "s03", "kind": "slide", "title": "Alarm", "text": "Loading of propane is in progress alongside the terminal.",
     "choices": "Stop the loading\nCarry on", "right": "A",
     "why": "Right: the emergency shutdown stops the loading at once.\nWrong: the gas-safe space is no longer safe.",
     "notes": "- Vote first.", "minutes": 3},
    {"id": "s04", "kind": "slide", "title": "Your turn", "text": "Write your six answers on your card.\nTap every part that holds cargo.",
     "notes": "- Pairs.", "minutes": 2},
    {"id": "s02", "kind": "slide", "title": "Cold", "text": "A semi-refrigerated ship cools its cargo to make the tanks lighter.\nWhy does it cool?",
     "ask": "What does cooling cost?", "reveal": "It needs a reliquefaction plant.", "notes": "- Pairs.", "minutes": 3},
    {"id": "q01", "kind": "self-check", "set": "SC1", "mechanic": "single_choice", "question": "Which metal does ammonia attack?",
     "options": ["Copper and zinc", "Stainless steel"], "correct": "A", "feedback": "Ammonia attacks copper and zinc - no brass fittings."}]}


def main():
    tmp = tempfile.mkdtemp(prefix="factcheck_")
    try:
        c = os.path.join(tmp, "course")
        os.makedirs(os.path.join(c, "working_claude", "script"))
        cs.save(cs.paths(c, 1)["script"], json.loads(json.dumps(SCRIPT)))
        kb = os.path.join(tmp, "KB")
        make_kb(kb)

        print("-- the search tokenizes a query the way the index was built (digits kept)")
        kd = os.path.join(tmp, "KBD")
        os.makedirs(os.path.join(kd, "search_index"))
        digit_texts = [("Gas.pdf", 3, "Hydrogen sulphide H2S exposure limit is 10 ppm for a working shift."),
                       ("Lng.pdf", 9, "Methane boils at -162 degrees C at atmospheric pressure in an LNG tank."),
                       ("Fire.pdf", 2, "Fire extinguishing with CO2 in the engine room needs a release alarm.")]
        dchunks, ddf, dpost, doff = [], Counter(), {}, 0
        with open(os.path.join(kd, "search_index", "chunks.jsonl"), "wb") as f:
            for i, (name, page, text) in enumerate(digit_texts):
                b = (json.dumps({"source_filename": name, "source_path": name, "page_start": page, "page_end": page, "text": text}) + "\n").encode("utf-8")
                f.write(b)
                dt = [t for t in re.findall(r"[^\W_]+", text.lower()) if len(t) >= 2 and t not in kb_tool.CSP_STOP]
                dchunks.append({"n": len(dt), "off": doff, "bytes": len(b), "nav": 0})
                for t, tf in Counter(dt).items():
                    ddf[t] += 1
                    dpost.setdefault(t, []).append([i, tf])
                doff += len(b)
        io.open(os.path.join(kd, "search_index", "index.json"), "w", encoding="utf-8").write(json.dumps({
            "index_version": 5, "bm25": {"k1": 1.2, "b": 0.75}, "chunk_count": len(dchunks),
            "avg_tokens_per_chunk": sum(c["n"] for c in dchunks) / float(len(dchunks)), "chunks": dchunks, "df": dict(ddf), "postings": dpost}))
        di = fc.Index([kd])
        check("'H2S exposure limit' finds the H2S passage", (di.search("H2S exposure limit", 1) or [{}])[0].get("src") == "Gas.pdf p.3",
              di.search("H2S exposure limit", 1))
        check("'boiling point -162' finds the passage with 162", (di.search("boiling point -162", 1) or [{}])[0].get("src") == "Lng.pdf p.9",
              di.search("boiling point -162", 1))

        print("\n-- the claims")
        got = [(sid, field, text) for _, sid, field, _, text in fc.claims_of(SCRIPT)]
        texts = [x[2] for x in got]
        check("a slide's lines are claims; a short line and a question are not",
              "Type C tanks are painted green on every ship." in texts and "Short line" not in texts and "Why does it cool?" not in texts, got)
        check("... the revealed answer is one; a note with a number is one, a note without one is not",
              ("s02", "reveal", "It needs a reliquefaction plant.") in got and ("s01", "notes", "The gauge on deck reads 18 bar.") in got
              and not any("Ask the room" in t for t in texts), got)
        check("an instruction to the room is not a claim (GAS BASIC: \"Write your six answers on your card\" was judged a fact)",
              not any(sid == "s04" for sid, _, _ in got), got)
        check("a scenario's situation is not a claim; its why lines are",
              not any(t.startswith("Loading of propane") for t in texts) and ("s03", "why", "Right: the emergency shutdown stops the loading at once.") in got, got)
        check("... a question's right answer and its feedback are claims; its wrong answers are not",
              ("q01", "answer", "Copper and zinc") not in got and any(f == "feedback" for _, f, _ in got) and "Stainless steel" not in texts, got)

        print("\n-- prepare: nothing to check against without a knowledge base")
        code = fc.main(["prepare", c, "--module", "1"])
        check("no knowledge base: exit 2, nothing written", code == 2 and not os.path.isfile(fc.store_path(c, 1)))
        check("... and the approval is not held by it", cs.proof_findings(c, cs.load(cs.paths(c, 1)["script"])) == [])
        io.open(os.path.join(c, "working_claude", "kb_sources.json"), "w", encoding="utf-8").write(json.dumps({"knowledge_base": kb}))
        f = cs.proof_findings(c, cs.load(cs.paths(c, 1)["script"]))
        check("with a knowledge base, a script whose claims are not judged is refused", [x["rule"] for x in f] == ["c_unchecked"], f)

        st, new, auto = fc.prepare(c, 1)
        by = {r["text"]: r for r in st["claims"].values()}
        check("a claim a source sentence says word for word, with its number, is proved here",
              by["Type C tanks are pressure vessels designed for about 18 bar gauge."].get("verdict") == "found"
              and by["Type C tanks are pressure vessels designed for about 18 bar gauge."]["source"] == "Handout.pdf p.5", by)
        check("... a reworded or unsourced one goes to the agent, with its passages",
              not by["Type C tanks are painted green on every ship."].get("verdict")
              and any(p["src"] == "Handout.pdf p.5" for p in by["Type C tanks are painted green on every ship."]["passages"]), by)
        ids = {r["text"]: cid for cid, r in st["claims"].items()}

        print("\n-- judge")
        green, cold = ids["Type C tanks are painted green on every ship."], ids["A semi-refrigerated ship cools its cargo to make the tanks lighter."]
        done, probs = fc.judge(c, 1, [{"id": green, "verdict": "found", "quote": "Type C tanks are painted green", "source": "Handout.pdf p.5"}])
        check("a quote no source holds is refused - nothing is proved from memory", done == 0 and "not in the sources" in probs[0], probs)
        done, probs = fc.judge(c, 1, [{"id": green, "verdict": "not_found"}])
        check("... not found without its fix is refused", done == 0 and "needs its fix" in probs[0], probs)
        done, probs = fc.judge(c, 1, [{"id": cold, "verdict": "partly", "fix": "A semi-refrigerated ship cools the cargo, so its tanks can be lighter."}])
        check("... new words without the quote they come from are refused", done == 0 and "not in the sources" in probs[0], probs)
        verdicts = [{"id": green, "verdict": "not_found", "fix": "cut"},
                    {"id": cold, "verdict": "partly", "quote": "A semi-refrigerated ship cools the cargo, so its tanks can be lighter",
                     "source": "Handout.pdf p.6", "fix": "A semi-refrigerated ship cools the cargo, so its tanks can be lighter."}]
        for text, cid in ids.items():
            if cid not in (green, cold) and not st["claims"][cid].get("verdict"):
                verdicts.append({"id": cid, "verdict": "found", "quote": "brass fittings are never used in ammonia service" if "mmonia" in text
                                 else "needs a reliquefaction plant" if "reliquefaction" in text else "designed for about 18 bar gauge",
                                 "source": "Guide.pdf p.40"})
        done, probs = fc.judge(c, 1, verdicts)
        check("verdicts with quotes the sources hold are recorded - one found only by a fresh search too", not probs and done == len(verdicts), probs)
        check("a quote matches whatever its spacing (\"18bar\" is \"18 bar\")", fc.quote_in("designed for about 18bar gauge", [PIECES[0][2]]))
        kbx = os.path.join(tmp, "kb_rows", "search_index")
        os.makedirs(kbx)
        row = "IEC 60751 Pt100 table, alpha = 0.00385: 80.31 ohm at -50 degrees C; 100.00 at 0; 138.51 at 100; 175.86 at 200"
        io.open(os.path.join(kbx, "chunks.jsonl"), "w", encoding="utf-8").write(
            json.dumps({"text": "IEC 60751 names the Pt100 classes."}) + "\n" + json.dumps({"text": row}) + "\n")
        ix = object.__new__(fc.Index)
        ix.kbs = [(os.path.dirname(kbx), {})]
        check("a quote of a table row the ranking never brings up (mostly numbers) is still found word for word in the index",
              ix.holds("138.51 at 100; 175.86 at 200") and not ix.holds("175.86 at 250"))

        print("\n-- the approval, and the fixes")
        f = cs.proof_findings(c, cs.load(cs.paths(c, 1)["script"]))
        check("a claim judged not found or partly and still in the script is refused",
              sorted((x["rule"], x["screen"]) for x in f) == [("c_unproven", "s01"), ("c_unproven", "s02")], f)
        changes, asks = fc.fixes(c, 1)
        by_f = {(x["screen"], x["field"]): x["new"] for x in changes}
        check("fixes cuts the line found nowhere, keeps the others", by_f.get(("s01", "text")) ==
              "Type C tanks are pressure vessels designed for about 18 bar gauge.\nShort line", changes)
        check("... and rewrites the line found partly as the source says it",
              by_f.get(("s02", "text")) == "A semi-refrigerated ship cools the cargo, so its tanks can be lighter.\nWhy does it cool?", changes)
        script = cs.load(cs.paths(c, 1)["script"])
        ch, work = cs.build_changes(script, changes)
        check("... as a change list content_script propose understands", len(ch) == 2)
        cs.save(cs.paths(c, 1)["script"], work)
        check("once the change is applied, nothing holds the approval", cs.proof_findings(c, work) == [], cs.proof_findings(c, work))
        work["screens"][0]["text"] += "\nType C tanks are designed for about 40 bar gauge."
        cs.save(cs.paths(c, 1)["script"], work)
        f = cs.proof_findings(c, work)
        check("a line written after the check is judged again", [x["rule"] for x in f] == ["c_unchecked"] and "1 of" in f[0]["detail"], f)
        st = fc.load_store(c, 1)
        q = [cid for cid, r in st["claims"].items() if r["field"] == "feedback"]
        fc.judge(c, 1, [{"id": q[0], "verdict": "not_found", "fix": "cut"}])
        changes, asks = fc.fixes(c, 1)
        check("a question's answer or feedback is never changed by fixes, only listed for the person",
              not any(x["screen"] == "q01" for x in changes) and asks and asks[0]["screen"] == "q01", (changes, asks))
        work = cs.load(cs.paths(c, 1)["script"])
        work["screens"][0]["text"] += "\nThe example ship A carries 3,500 m3 of LPG at sea."
        cs.save(cs.paths(c, 1)["script"], work)
        st, _, _ = fc.prepare(c, 1)
        ex = next(cid for cid, r in st["claims"].items() if r["text"].startswith("The example ship A"))
        done, probs = fc.judge(c, 1, [{"id": ex, "verdict": "not_a_claim"}])
        check("a line set aside as no claim needs its why", done == 0 and "needs its why" in probs[0], probs)
        done, probs = fc.judge(c, 1, [{"id": ex, "verdict": "not_a_claim", "why": "an example made up for the task"}])
        s = fc.status(c, 1)
        check("... with it, it holds nothing and is listed for the person to glance at (GAS BASIC: the photo key A-F was "
              "judged a fact and cut)", done == 1 and any(t.startswith("The example ship A") for _, t, _ in s["set_aside"])
              and not any(t.startswith("The example ship A") for _, t, _ in s["unproven"]), s)
        st, _, _ = fc.prepare(c, 1)
        forty = next(cid for cid, r in st["claims"].items() if "40 bar" in r["text"])
        fc.judge(c, 1, [{"id": forty, "verdict": "not_found", "fix": "cut"}])
        buf_code = fc.main(["fixes", c, "--module", "1", "--apply"])
        check("attended, fixes --apply is refused: the operator sees the changes first", buf_code == 2)
        os.environ["NOVIKONTAS_AUTO_BUILD"] = "1"
        try:
            code = fc.main(["fixes", c, "--module", "1", "--apply"])
        finally:
            del os.environ["NOVIKONTAS_AUTO_BUILD"]
        after = cs.load(cs.paths(c, 1)["script"])
        check("an unattended build applies the cuts itself (nobody there to say yes)", code == 0
              and "40 bar" not in after["screens"][0]["text"] and "18 bar" in after["screens"][0]["text"]
              and not os.path.isfile(cs.paths(c, 1)["pending"]), after["screens"][0])
        check("... and every finding is said in Latvian and Russian too",
              all(cs.LABELS[lang].get(k) for lang in ("lv", "ru") for k in ("c_unchecked", "c_unproven")))

        print("\n-- a fix identical to the current line is no correction (2.133.1)")
        work = cs.load(cs.paths(c, 1)["script"])
        line = "Type C tanks are always painted bright orange."
        work["screens"][0]["text"] += "\n" + line
        cs.save(cs.paths(c, 1)["script"], work)
        st, _, _ = fc.prepare(c, 1)
        same = next(cid for cid, r in st["claims"].items() if r["text"] == line)
        notes = []
        done, probs = fc.judge(c, 1, [{"id": same, "verdict": "partly", "quote": "designed for about 18 bar gauge",
                                       "source": "Guide.pdf p.40", "fix": line}], notes=notes)
        check("judge records the verdict and says the fix repeats the line", done == 1 and not probs and notes and "no correction" in notes[0], (probs, notes))
        changes, asks = fc.fixes(c, 1)
        row = fc.load_store(c, 1)["claims"][same]
        check("fixes does not turn it into 'found / corrected from the source' - the agent's verdict stays",
              row["verdict"] == "partly" and row.get("by") == "fact-checker", row)
        check("... no change is proposed for it, and the line is still unproven",
              not any(line in str(x.get("new")) for x in changes)
              and any(t == line for _, t, _ in fc.status(c, 1)["unproven"]), (changes, fc.status(c, 1)["unproven"]))

        print("\n-- a figure's words are claims too (n2d, 2D kit)")
        sys.path.insert(0, os.path.join(os.path.dirname(HERE), "compile", "scripts"))
        import compile_module as cm
        figdir = fc.workspace.claude_path(c, "figures", cs.mid(1))
        os.makedirs(figdir, exist_ok=True)
        io.open(os.path.join(figdir, "s01.n2d.json"), "w", encoding="utf-8").write(json.dumps({
            "form": "steps", "say": "Type C tanks need no secondary barrier.",
            "steps": [{"line": 1, "is": "tank", "do": "Pressure vessel", "read": "18 bar"},
                      {"line": 2, "is": "valve", "do": "Open the valve", "tag": "Painted green on every ship"}]}))
        io.open(os.path.join(figdir, "s02.kit2d.json"), "w", encoding="utf-8").write(json.dumps({
            "parts": [{"id": "t1", "type": "tank", "label": "Cargo tank"}],
            "captions": [{"for": "t1", "text": "Ammonia attacks copper and zinc fittings"}]}))
        cs.save(os.path.join(cs.paths(c, 1)["dir"], "M01.build.json"),
                {"screens": {"s01": {"figure": "s01.n2d.json"}, "s02": {"figure": "s02.kit2d.json"}}})
        figs = [(sid, t) for _, sid, _, _, t in fc.figure_claims(c, 1)]
        check("an n2d figure's point, an action with its reading and a tag are claims; a short label is not",
              ("s01", "Type C tanks need no secondary barrier.") in figs and ("s01", "Pressure vessel - 18 bar") in figs
              and ("s01", "Painted green on every ship") in figs and not any("Open the valve" in t for _, t in figs), figs)
        check("... a 2D kit figure's caption is one; its part label is not",
              ("s02", "Ammonia attacks copper and zinc fittings") in figs and not any(t == "Cargo tank" for _, t in figs), figs)
        io.open(os.path.join(figdir, "s04.n2d.json"), "w", encoding="utf-8").write(json.dumps({
            "form": "steps", "say": "Cold stays cold", "steps": [{"line": 1, "is": "tank", "do": "Open"}]}))
        cs.save(os.path.join(cs.paths(c, 1)["dir"], "M01.build.json"),
                {"screens": {"s01": {"figure": "s01.n2d.json"}, "s02": {"figure": "s02.kit2d.json"},
                             "s04": {"figure": "s04.n2d.json", "figures": {"A": "s04.n2d.json"}}}})
        figs4 = [(sid, t) for _, sid, _, _, t in fc.figure_claims(c, 1)]
        check("a figure's say is always a claim, however short, and a compare's figures are read too (named twice, claimed once)",
              ("s04", "Cold stays cold") in figs4 and figs4.count(("s04", "Cold stays cold")) == 1, figs4)
        cs.save(os.path.join(cs.paths(c, 1)["dir"], "M01.build.json"),
                {"screens": {"s01": {"figure": "s01.n2d.json"}, "s02": {"figure": "s02.kit2d.json"}}})
        rec = fc.claims_of({"screens": [{"id": "a01", "kind": "activity", "title": "Measure", "record": [
            {"id": "ir", "ask": "Insulation resistance at 60 s", "kind": "number", "unit": "MOhm", "min": 1, "limit": ">= 1 MOhm"},
            {"id": "v", "ask": "Test voltage", "kind": "number", "unit": "V", "min": 450, "max": 550, "expected": 500},
            {"id": "note", "ask": "What I noticed", "kind": "text"}]}]})
        got = [(f, t) for _, _, f, _, t in rec]
        check("an activity's record limits and expected values are claims, a free-text field is not",
              ("record", "Insulation resistance at 60 s: limit >= 1 MOhm") in got
              and ("record", "Test voltage: limit 450 to 550 V") in got and ("record", "Test voltage: expected 500 V") in got
              and len(got) == 3, got)
        opt = fc.n2d_lines({"form": "options", "options": [{"name": "Type C"}, {"name": "Membrane"}],
                            "qualities": [{"name": "Secondary barrier", "values": [0, 3], "words": ["None", "Full"]}],
                            "x": {}, "steps": [{"line": 1, "tag": {"1": "Hull carries the load"}}]})
        amt = fc.n2d_lines({"form": "amounts", "x": {"name": "Time", "unit": "h"}, "y": {"name": "Pressure", "unit": "hPa"},
                            "series": [{"name": "Pressure", "pts": [[0, 1013], [3, 1009]]}], "steps": []})
        check("... an option's rating and a tag on an option read whole; a chart's measured points are one line",
              "Type C - Secondary barrier: None" in opt and "Membrane: Hull carries the load" in opt
              and "Pressure by Time: 0 h 1013 hPa, 3 h 1009 hPa" in amt, (opt, amt))
        tl = fc.n2d_lines({"form": "timeline", "events": [{"id": "a", "at": "08:10", "name": "Attachment opened"}],
                           "steps": [{"line": 1, "tag": {"a": "Invoice e-mail"}}]})
        gt = fc.n2d_lines({"form": "gantt", "tasks": [{"id": "d", "name": "Dock the ship", "days": 1},
                                                      {"id": "p", "name": "Paint hull", "days": 4, "after": "d"}], "steps": []})
        tr = fc.n2d_lines({"form": "tree", "unit": "days", "root": {"name": "Refit", "parts": [{"name": "Hull", "parts": [
            {"name": "Paint hull", "value": 4}]}]}, "steps": []})
        mx = fc.n2d_lines({"form": "matrix", "rows": ["Write the plan"], "cols": ["Project manager"], "cells": [["A"]],
                           "items": [{"id": "ph", "name": "Phishing", "at": ["Severe", "Likely"]}], "steps": []})
        check("... the new forms' facts are claims: an event's time, a task's days and order, a part's value, a cell, an item's place",
              "08:10: Attachment opened" in tl and "Attachment opened: Invoice e-mail" in tl
              and "Paint hull: 4 days, after Dock the ship" in gt and "Paint hull: 4 days" in tr
              and "Write the plan - Project manager: A" in mx and "Phishing: Severe, Likely" in mx, (tl, gt, tr, mx))
        pa = fc.n2d_lines({"form": "path", "things": [{"id": "p", "name": "Permit signed"}, {"id": "t", "name": "Atmosphere tested"}],
                           "steps": [{"line": 1, "go": "p>t"}]})
        cy = fc.n2d_lines({"form": "cycle", "stages": [{"id": "t", "name": "Cargo tank"}, {"id": "c", "name": "Compressor"},
                                                       {"id": "k", "name": "Condenser"}], "steps": []})
        check("... the order a figure draws is a claim: a path's chain (from its links, else its steps), a cycle's stages "
              "round (an enclosed-space path had the permit before the tests)",
              "Permit signed -> Atmosphere tested" in pa and "Cargo tank -> Compressor -> Condenser -> Cargo tank" in cy, (pa, cy))
        script = cs.load(cs.paths(c, 1)["script"])
        check("the script's approval is not held by the figures (the compile holds them)",
              "c_unchecked" not in [x["rule"] for x in cs.proof_findings(c, script)], cs.proof_findings(c, script))
        p = cm.figure_proof_problems(c, 1, script)
        check("the compile reports figure lines not judged", len(p) == 1 and "not judged" in p[0], p)
        st, _, _ = fc.prepare(c, 1)
        ids = {r["text"]: cid for cid, r in st["claims"].items() if r["field"] == "figure"}
        done, probs = fc.judge(c, 1, [
            {"id": ids["Type C tanks need no secondary barrier."], "verdict": "found", "quote": "They need no secondary barrier",
             "source": "Handout.pdf p.5"},
            {"id": ids["Pressure vessel - 18 bar"], "verdict": "found", "quote": "designed for about 18 bar gauge", "source": "Handout.pdf p.5"},
            {"id": ids["Ammonia attacks copper and zinc fittings"], "verdict": "found", "quote": "Ammonia attacks copper and zinc",
             "source": "Guide.pdf p.40"},
            {"id": ids["Painted green on every ship"], "verdict": "not_found", "fix": "cut"}])
        p = cm.figure_proof_problems(c, 1, script)
        check("a figure line found in no source is reported by the compile until the spec changes",
              not probs and len(p) == 1 and "Painted green on every ship" in p[0] and "not found" in p[0], (probs, p))
        changes, asks = fc.fixes(c, 1)
        check("... fixes lists it for the builder and proposes no script change for it",
              any(r["field"] == "figure" and r["screen"] == "s01" for r in asks) and not any(x["screen"] == "s01" and x["field"] == "figure"
                                                                                           for x in changes), (changes, asks))
        spec = json.load(io.open(os.path.join(figdir, "s01.n2d.json"), encoding="utf-8"))
        del spec["steps"][1]["tag"]
        io.open(os.path.join(figdir, "s01.n2d.json"), "w", encoding="utf-8").write(json.dumps(spec))
        check("... and once the spec no longer draws it, nothing is reported", cm.figure_proof_problems(c, 1, script) == [],
              cm.figure_proof_problems(c, 1, script))
        # SCMA M05 s09: a chart's "m³/h" read "mÂ³/h" - next's output went through a console that read it as cp1252
        spec["steps"][0]["read"] = "12 m³/h"
        io.open(os.path.join(figdir, "s01.n2d.json"), "w", encoding="utf-8").write(json.dumps(spec, ensure_ascii=False))
        import contextlib
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            fc.main(["next", c, "--module", "1"])
        rows = json.loads(buf.getvalue())
        flow = [r for r in rows if r["field"] == "figure" and "m³/h" in r["claim"]]
        check("a figure line with m³/h is read as UTF-8, and next prints it as ASCII JSON (no console turns it into mÂ³/h)",
              flow and buf.getvalue().isascii(), buf.getvalue()[:400])
        vf = os.path.join(tmp, "verdicts.json")
        io.open(vf, "w", encoding="utf-8-sig").write(json.dumps(
            [{"id": flow[0]["id"], "verdict": "not_a_claim", "why": "a made-up reading"}] if flow else [], ensure_ascii=False))
        check("... and judge reads a verdict file saved as UTF-8 with its mark (as a Windows tool writes it)",
              fc.main(["judge", c, "--module", "1", "--file", vf]) == 0)

        print("\n-- what is already proved is not judged again: an earlier verdict, the writer's quote")
        cold = "Semi-refrigerated ships cool the cargo and so carry lighter tanks."
        brass = "Brass fittings are never fitted where ammonia is carried, as it attacks copper and zinc."
        forty = "Type C tanks are designed for about 40 bar gauge."
        two = {"module": 2, "title": "Gas tankers 2", "operator_language": "en", "status": "draft", "screens": [
            {"id": "s01", "kind": "slide", "title": "Cold", "text": cold, "notes": "- Pairs.", "minutes": 3}]}
        cs.save(cs.paths(c, 2)["script"], two)
        st, _, _ = fc.prepare(c, 2)
        cid = next(k for k, r in st["claims"].items() if r["text"] == cold)
        check("a reworded line goes to the agent", not st["claims"][cid].get("verdict"), st["claims"][cid])
        fc.judge(c, 2, [{"id": cid, "verdict": "found", "quote": "A semi-refrigerated ship cools the cargo, so its tanks can be lighter",
                         "source": "Handout.pdf p.6"}])
        two["screens"] = [{"id": "s07", "kind": "slide", "title": "Cold", "points": ["- " + cold, brass, forty], "notes": "- Pairs.",
                           "minutes": 3, "quotes": {brass: "Ammonia attacks copper and zinc, so brass fittings are never used in ammonia service",
                                                    forty: "Type C tanks are designed for about 40 bar gauge"}}]
        cs.save(cs.paths(c, 2)["script"], two)
        before = io.open(fc.store_path(c, 2), encoding="utf-8").read()
        n = {}
        st, _, _ = fc.prepare(c, 2, counts=n, save=False)
        by = {r["text"]: r for r in st["claims"].values()}
        check("--dry writes nothing", io.open(fc.store_path(c, 2), encoding="utf-8").read() == before)
        check("the agent's verdict on the same words carries over to another screen and field kind (text -> points), with its quote",
              by[cold].get("verdict") == "found" and by[cold].get("by") == "reuse" and "semi-refrigerated" in by[cold]["quote"]
              and n["reused"] == 1, (by[cold], n))
        check("the writer's quote a passage holds word for word proves nothing by itself: the line goes to the fact-checker with "
              "that quote shown first (Gas Basic M01: an ammonia line and an airlock line shipped that nobody judged)",
              by[brass].get("by") != "writer quote" and by[brass]["passages"][0].get("from") == "the writer's quote"
              and by[brass]["passages"][0]["src"] == "Guide.pdf p.40" and n["writer"] == 1, (by[brass], n))
        legacy = fc.load_store(c, 2)
        bid = next(k for k, r in st["claims"].items() if r["text"] == brass)
        legacy.setdefault("claims", {})[bid] = dict(st["claims"][bid], verdict="found", by="writer quote",
                                                    quote="Ammonia attacks copper and zinc", source="Guide.pdf p.40")
        fc.save_store(c, 2, legacy)
        st2, _, _ = fc.prepare(c, 2, save=False)
        check("... and a line an earlier version proved on the writer's quote alone is judged again",
              not st2["claims"][bid].get("verdict"), st2["claims"][bid])
        check("... a writer's quote no passage holds is refused: the line goes to the agent with its passages",
              not by[forty].get("verdict") and by[forty].get("passages") and n["writer_refused"] == 1, (by[forty], n))
        two["screens"][0]["quotes"] = {forty: "Type C tanks are pressure vessels designed for about 18 bar gauge"}
        cs.save(cs.paths(c, 2)["script"], two)
        n = {}
        st, _, _ = fc.prepare(c, 2, counts=n, save=False)
        check("... and so is a real quote that does not hold the line's numbers (18 bar is no proof of 40 bar)",
              not next(r for r in st["claims"].values() if r["text"] == forty).get("verdict") and n["writer_refused"] == 1, n)
        st, _, _ = fc.prepare(c, 2)
        check("a line dropped from the script keeps its verdict in the store's history",
              any(r["text"] == cold and r["verdict"] == "found" for r in fc.load_store(c, 2).get("history", {}).values()),
              fc.load_store(c, 2).get("history"))
        os.remove(fc.shared_paths(c)[0])             # the shared store would carry these too: this part is about --reuse
        old = os.path.join(tmp, "old_M03.json")
        io.open(old, "w", encoding="utf-8").write(json.dumps({"claims": {
            "a": {"field": "text", "text": "Type C tanks are always painted bright orange.", "verdict": "found", "by": "fact-checker",
                  "quote": "Type C tanks are always painted bright orange", "source": "Handout.pdf p.5"},
            "b": {"field": "text", "text": "Ammonia tankers carry brass fittings in every cargo line.", "verdict": "found", "by": "fact-checker",
                  "quote": "Ammonia attacks copper and zinc", "source": "Guide.pdf p.40"},
            "c": {"field": "text", "text": "The example ship A carries 3,500 m3 of LPG at sea.", "verdict": "not_a_claim", "by": "fact-checker",
                  "why": "an example made up for the task"}}}))
        three = {"module": 3, "title": "Gas tankers 3", "operator_language": "en", "status": "draft", "screens": [
            {"id": "s01", "kind": "slide", "title": "Old", "text": "Type C tanks are always painted bright orange.\n"
             "The example ship A carries 3,500 m3 of LPG at sea.", "minutes": 3}]}
        cs.save(cs.paths(c, 3)["script"], three)
        n = {}
        st, _, _ = fc.prepare(c, 3, reuse=[old], counts=n)
        by = {r["text"]: r for r in st["claims"].values()}
        check("an old store named with --reuse carries its verdicts: a line set aside as no claim stays set aside",
              by["The example ship A carries 3,500 m3 of LPG at sea."].get("verdict") == "not_a_claim" and n["reused"] == 1, (by, n))
        check("... a found whose quote the sources no longer hold is not carried: the line is judged again",
              not by["Type C tanks are always painted bright orange."].get("verdict") and n["stale"] == 1, (by, n))

        print("\n-- a proved claim stays proved across modules, and who judged it is recorded")
        d = os.path.join(tmp, "course_d")
        os.makedirs(os.path.join(d, "working_claude", "script"))
        io.open(os.path.join(d, "working_claude", "kb_sources.json"), "w", encoding="utf-8").write(json.dumps({"knowledge_base": kb}))
        mod = lambda n, text: cs.save(cs.paths(d, n)["script"], {"module": n, "title": "M%d" % n, "operator_language": "en",
                                      "status": "draft", "screens": [{"id": "s01", "kind": "slide", "title": "T", "text": text,
                                                                      "notes": "- Pairs.", "minutes": 3}]})
        one = "Semi-refrigerated ships cool the cargo and so carry lighter tanks."
        mod(1, one)
        st, _, _ = fc.prepare(d, 1)
        cid = next(iter(st["claims"]))
        done, probs = fc.judge(d, 1, [{"id": cid, "verdict": "found", "quote": "its tanks can be lighter", "source": "Handout.pdf p.6"}])
        check("judge records who judged: the role the agent card set", done == 1 and fc.load_store(d, 1)["claims"][cid]["by"] == "fact-checker", probs)
        mod(2, one)
        n = {}
        st, _, _ = fc.prepare(d, 2, counts=n)
        r = next(iter(st["claims"].values()))
        check("the same sentence in another module is proved already (the shared store, no --reuse): not judged again",
              r.get("verdict") == "found" and r.get("by") == "reuse" and n["reused"] == 1, (r, n))
        mod(3, "Semi-refrigerated ships carry lighter tanks and cool the cargo.")
        st, _, _ = fc.prepare(d, 3)
        r = next(iter(st["claims"].values()))
        check("a line that only moves and trims a proved claim's words (no new word or number) is not re-opened",
              r.get("verdict") == "found" and r.get("by") == "reuse", r)
        for n_, text in ((4, "Semi-refrigerated ships cool the cargo and so carry lighter tanks at 5 bar."),
                         (5, "Semi-refrigerated ships cool the cargo and so carry heavier tanks."),
                         (6, "Semi-refrigerated ships never cool the cargo and so carry lighter tanks.")):
            mod(n_, text)
            st, _, _ = fc.prepare(d, n_)
            check("... but a new number, a new word or a new negation re-opens it: %s" % text[-24:],
                  not next(iter(st["claims"].values())).get("verdict"), st)
        os.environ.pop("NOVIKONTAS_AGENT_ROLE")
        try:
            mod(7, "Ammonia must never touch copper alloys such as brass on a gas tanker.")
            st, _, _ = fc.prepare(d, 7)
            cid7 = next(iter(st["claims"]))
            fc.judge(d, 7, [{"id": cid7, "verdict": "found", "quote": "Ammonia attacks copper and zinc", "source": "Guide.pdf p.40"}])
            check("a verdict given with no role is recorded as unstated, and a writer judging its own lines (--by writer) too",
                  fc.load_store(d, 7)["claims"][cid7]["by"] == "unstated"
                  and fc.judge(d, 7, [{"id": cid7, "verdict": "found", "quote": "Ammonia attacks copper and zinc"}], by="writer")[0] == 1
                  and fc.load_store(d, 7)["claims"][cid7]["by"] == "writer")
            check("... it counts as not judged (the checker has not looked), and the shared store never takes it",
                  fc.status(d, 7)["unchecked"] and not any("alloys" in r["text"] for r in fc.shared_rows(d)), fc.status(d, 7))
            mod(8, "Ammonia must never touch copper alloys such as brass on a gas tanker.")
            st, _, _ = fc.prepare(d, 8)
            check("prepare never carries a verdict whose judge was not the fact-checker, even from another module's store",
                  not next(iter(st["claims"].values())).get("verdict") or next(iter(st["claims"].values())).get("by") == "the words match",
                  st)
            st, _, _ = fc.prepare(d, 7)
            check("... and reopens such a verdict in its own module", not next(iter(st["claims"].values())).get("verdict")
                  or next(iter(st["claims"].values())).get("by") != "writer", st)
        finally:
            os.environ["NOVIKONTAS_AGENT_ROLE"] = "fact-checker"
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("\n%d passed, %d failed" % (len(PASS), len(FAIL)))
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
