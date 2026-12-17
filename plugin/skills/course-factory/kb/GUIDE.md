# The knowledge base — read it, never write to it

Read this lane at **intake** (Stage 1) and whenever the course needs source material. Everything
here is done by one script, `kb/scripts/kb_tool.py`; run it, do not re-implement it.

## The search order: the online Knowledge Base first, then everywhere else

Every search for course material - a fact for the script, a claim to prove, a sub-topic's source, a figure - goes in
this order, and stops at the first step that answers it:

1. **The online Knowledge Base** - the NOVIKONTAS Knowledge Base, a Claude connector named "Knowledge Base"
   (`https://knowledge-base.waveskillpro.com/mcp`), read only, meant to hold the company's maritime books.
2. **The course's own knowledge base** - `kb_tool.py search` (below), built from `source_files`.
3. **The course libraries on `G:\`** - `course-visuals/scripts/subject_library.py find "<subject>" --course "<course>"`.
4. **The web**, under the rules for found sources.

Go on to the next step when the step cannot be reached, nothing matches, the Knowledge Base marks its answer
`coverage: "limited"`, or the passage does not say what is needed. A wrong hit is not an answer, and `coverage:
"adequate"` does not prove the best source was found - it only means the step answered.

**Step 1, by hand in the session (scripts cannot reach it).** The connector works only through Claude, with each
person's own sign-in; `kb_tool.py`, `fact_check.py` and `kb_coverage.py` are plain Python. So the agent searches and
saves, and the scripts read what was saved:

- `search_knowledge` with **English** words (the books are English; a Latvian or Russian query is refused when saved).
  Search by more than one phrasing, as below.
- Use only documents with `retrievalReady: true` (the rest are test uploads or failed ones). Skip a hit that holds
  only a heading (`Hierarchy: ... Node title: 1616`).
- **Open each hit before quoting it** - `read_document_node` - and save the node's own words, never the search's
  snippet. A figure: `read_document_asset`.
- Save what you read, one JSON file per batch, then
  `python kb/scripts/kb_tool.py online save --course <course> --file <file>`:

  ```json
  [{"query": "reliquefaction plant boil-off", "coverage": "adequate", "seconds": 2.1,
    "hits": [{"document": "<title as list_documents gives it>", "document_id": "<id>", "version": "<edition, e.g. 2018>",
              "node_id": "<node id>", "page": 212, "heading": "<chapter path>", "text": "<the node's words>",
              "retrievalReady": true}]},
   {"query": "airlock gastight doors", "outcome": "none"},
   {"query": "membrane tank secondary barrier", "outcome": "offline"}]
  ```

  Each passage is kept in `working_claude/kb_online/passages.json` with its document, edition, node id, page, text, the
  query and the date; each search with its outcome - **found** (a passage kept, coverage not limited), **none**,
  **limited** or **offline**. A hit not retrievalReady, a heading with no text, or one with no page or node is left
  out and said why. `"outcome": "none"` is how to say the hits did not say what was needed.
- Give the **edition** (`version`) from the document itself: an online book is checked against the course's own
  sources like any other ("which edition is current?"). The Knowledge Base's "Tanker Safety Guide" is the 1995 edition,
  which ICS TSG (Liquefied Gas) 2018 replaces. `online save` (and `online documents` with the `list_documents` answer)
  writes each such question; put it in the pop-up and record it with `decide` as below. A superseded online edition
  no longer answers a search.

**Steps 2 and on read the saved passages first.** `kb_tool.py search` looks in them before the knowledge base: a saved
passage holding at least half the query's words (and not limited) ends the search - "Step 1 - the online Knowledge
Base answers this: no further search"; otherwise the pack starts with why step 1 did not answer, then step 2's
extracts. `--local` leaves step 1 out. `kb_tool.py online check "<words>" --course <course>` says the same for one
query (exit 0 found, 1 go on); `online status` counts what was saved, the outcomes and the seconds a search.
`fact_check.py` shows a saved passage that answers a claim first and proves claims in it word for word;
`kb_coverage.py` counts it towards a sub-topic.

**Citing it:** `KB: <document> (<edition>) p.<page> node <node id>` - as the pack prints it. `kb_tool.py cites` and the
fact-check record accept it when the course saved that node on that page, and refuse it otherwise.

**No connector, or offline:** say it in one line - "The online Knowledge Base is not connected here: searching the
course's own sources (steps 2-4)" - and go on; record `"outcome": "offline"` when it could not be reached. Nothing
waits for it. A search with nothing saved says "the online Knowledge Base was not searched for this course" itself.

### Why it is built this way

- **The agent searches, the scripts read.** No service key and no call from Python: the connector is the person's own
  sign-in. If the Knowledge Base gets an API with a service key, `kb_online.py` is the one place to add the call.
- **Saved per course**, in `working_claude/kb_online/passages.json`, so a check run later, offline or by another agent
  proves against the same words, and the review sees where each fact came from.
- **Found = a kept passage, not limited, holding half the query's words.** The same share as a sub-topic's coverage
  (`kb_coverage.py`). The agent still judges that the passage says it; "none" records that it did not.
- **Steps 3 and 4 stay where they are** (the course libraries' `subject_library.py`, the web rules); the order only
  puts step 1 in front of them.
- **The agents reach the connector by inheriting the session's tools.** A connector's tool names carry an id that
  differs for every account (`mcp__<id>__search_knowledge`) and an agent's `tools:` list takes only exact names or a
  whole server, so `fact-checker` and `visual-sourcer` list no `tools:` and name what they must not use in
  `disallowedTools:` instead. This works for every colleague who has connected the Knowledge Base.

## Two kinds, told apart by their files

| Kind | How it is recognised | What is in it |
|---|---|---|
| **Course Source Processor** (the owner's tool, current) | `SOURCE_MANIFEST.json` and `sources/` at the top, usually with `COURSE_INDEX.md`, `NEEDS_ATTENTION.md`, `search_index/` | one folder per source with `document.md`, `metadata.json`, `tables/`, `images/`; a search index with every piece's page and position |
| **docling** (older courses) | `00_INDEX/SOURCE_MANIFEST.json` | one folder per source with `content.md`, `chunks.jsonl`, `source_metadata.json` |

`kb_tool.py detect <folder>` says which. **Never read a `document.md` or `content.md` whole** — some
are over a megabyte. Search, then read the pieces the search returns.

## At intake

**On a shared subject library's subject** (the Gas Library for every gas course; `intake.json` → *the
subject library*), `course-visuals/scripts/subject_library.py find "<subject>"` comes before this
lane's search: it searches this course's knowledge base together with the other courses' and adds the
cited facts, glossary and open conflicts. This lane is still how a course's own knowledge base is
found, recorded and searched in depth.

First find it — the operator gives a course folder, not a knowledge-base path:

```
python kb/scripts/kb_tool.py find <course folder>
```

It looks in the course folder, every sub-folder and one level up, recognises each knowledge base by
its files, never walks inside one, and **writes nothing**. One found: use it. Several: `--json` gives
a ready pop-up question, "which one is this course's?".

**None found: the factory makes one itself — unasked.**

```
python kb/scripts/kb_tool.py build <course folder> --course <course folder>
```

Two engines can make it; `--engine auto|factory|exe` (or `NOVIKONTAS_KB_ENGINE`; default `auto`) picks one:

- `exe` — the Course KB Builder program below. Needs only its `COURSE_KB_BUILDER` folder on this computer.
- `factory` — the factory's own builder, `kb/builder/kb_build.py`. It runs as a separate process and prints its
  progress. **What it needs it gets by itself, nothing asked:** PyMuPDF 1.24 or newer is installed with pip when it
  is missing, and the reading models for scanned pages (English, Latvian, Russian - about 11 MB in all, from the
  Tesseract project, checked against their checksums) are fetched into `%LOCALAPPDATA%\NOVIKONTAS\tessdata` the first
  time a scanned page needs one. With no network (or `NOVIKONTAS_OFFLINE=1`) the knowledge base is still made; the
  scanned pages it could not read are listed, with the files to put there.
- `auto` tries them in the order set by `ENGINE_ORDER` in `kb_tool.py` (today the `exe` first) and runs the
  first one that is available. Neither: exit 3, with both remedies in plain words. `find` names the one
  `build` would use.

With the `exe` engine it finds the **Course KB Builder** on this computer (the folder `COURSE_KB_BUILDER` with
`BUILD_KNOWLEDGE_BASE.exe` — Raivis Silkans's Course Source Processor): where `--builder` or
`NOVIKONTAS_KB_BUILDER` names it, else beside the course folder and up to four folders above it, then the
Desktop, Documents and the home folder, one folder deep. It runs it with no window on the course's
`source_files` (and the old course beside it), waits, says how many sources were read whole, with gaps or
not at all, and records the decision as `built`. No source file is changed: the builder writes its own
`KNOWLEDGE_BASE` folder beside the files it read, and remembers what it has read, so a second run reads
only what changed — run it again whenever a source file is added.

- **Start it in the background and go on with the intake.** A scanned book is read by OCR, a few seconds
  a page; the command prints the builder's progress about every half minute. `--timeout-min` (180) ends
  a run that takes longer; running it again continues where it stopped.
- **Tell the operator in one line** that the knowledge base is being made, and when it ends, the numbers
  it printed. What needs a look is in the knowledge base's own `NEEDS_ATTENTION.md`.
- Scanned pages are read in English. Latvian scans: the operator double-clicks `READ_LATVIAN_SCANS` beside
  the builder once; never switch it for them.

**The builder is not on this computer** (`build` exits 3): then the factory suggests making one. `find`
prints the suggestion ready to pass on in plain words (L25): what a knowledge base is, which of the
folder's files it would be built from (programme, model course, codes, old course, `source_files`), how
to get the builder, and what the course loses without it; `--json` carries it as `suggestion` with the
ready pop-up question. Never say the factory made one when it did not.

Record the answer once — no module starts without it (`scripts/course_gate.py`; `build` records `built`
itself):

```
python kb/scripts/kb_tool.py decision <course folder> --built "<the new KNOWLEDGE_BASE>"
python kb/scripts/kb_tool.py decision <course folder> --yes "<a knowledge base they point to>"
python kb/scripts/kb_tool.py decision <course folder> --declined "<their reason, in their words>"
```

A found one is recorded with `--yes` too. A declined knowledge base is allowed; the Stage 2 page keeps
showing it, and the facts are then searched in the source files themselves.

Then sort its sources:

```
python kb/scripts/kb_tool.py sources <knowledge base> --course <course folder>
```

It lists every source and sorts out what would otherwise be cited twice or cited in the wrong edition:

- **exact copies** (the same file in several folders) — cited once; no question;
- **the same document in two file formats** (`.doc` and `.docx`) — the newer format is cited; no question;
- **editions of one publication** (MARPOL 2022 beside an older MARPOL; an acronym beside the full
  title; a misspelt publisher) — each becomes **one pop-up question, "which edition is current?"**,
  written ready to ask in `<course>/working_claude/kb_sources.json`. Every question has a *"Different
  publications — keep all"* option, because two files can look alike and be two books.

`kb_sources.json` is rewritten only when what it holds changes — running `sources` again on an unchanged
knowledge base leaves the file (and its date) alone. A course with several knowledge bases keeps one entry
per knowledge base (`knowledge_bases`); a run on one never drops the others. The top level stays flat (the
union of all) for `decide`.

Put the edition questions into the intake pop-up with the others (`knowledge/intake.json`). Record
each answer:

```
python kb/scripts/kb_tool.py decide <course folder> --keep "<path of the current edition>"
python kb/scripts/kb_tool.py decide <course folder> --different <group id>
```

From then on **only the current edition is cited**, and a search leaves the other out.

## Finding material

```
python kb/scripts/kb_tool.py search <knowledge base> "<what you are looking for>" --course <course folder>
```

It first reads the online Knowledge Base's saved passages (step 1, above), then ranks the pieces with the knowledge
base's own index and writes a **retrieval pack** — the
matching extracts in the source's own words, each with its file and page — into
`<course>/working_claude/retrieval/`. Cite the file and page shown, never the pack. Search by more than one
phrasing: the equipment's other names, the abbreviation, the older term. A search that finds nothing
is a stated gap, and a stated gap is a good answer (L4).

Searching is a read: it writes only its own retrieval pack — never `kb_sources.json` or `intake.json` — and
an agent that must not touch the course at all adds `--stdout`, which prints the pack and writes nothing.
Do not run `sources` before every search; run it once per knowledge base.

## What never happens

- **Nothing is written inside the knowledge base** (L14). The owner's SEARCH program writes its packs
  into the knowledge base's own `retrieval/` folder; the factory writes into the course folder only,
  and refuses a course folder that sits inside the knowledge base.
- **No course folder is made up** (2.48.1). `--course` must be an existing master folder or its
  `course\` folder, outside the factory and outside every knowledge base or `knowledge_base*` folder.
  A wrong one stops with nothing written and names the folder it should have been. (Before, a wrong
  `--course` was taken as it was and created - packs landed in the factory repo and beside a knowledge base.)
- An IMO model course is a training requirement, never a source of fact (L22).
- A figure from the knowledge base - a textbook or publisher figure too - **is usable as it is** (owner, 2026-10-01;
  L33 revised): credit it where the source is known and list it in `factory-notes.md`. Its images are in each
  source's `images\` folder.
