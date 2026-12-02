# What a course is made from - the three inputs

## 1. Source files - `<master>\source_files\`

Everything the course may say. The knowledge base is built from this folder, every sub-folder, the moment the course
starts (`course_memory.py start`); nothing is cited that is not in it.

| Read | Formats |
|---|---|
| Whole, every word | `.pdf` (scanned pages too, with the reading models), `.docx`, `.pptx` (notes and hidden slides too), `.xlsx` (every sheet, as a table), `.md` (sections at its top headings), `.txt` |
| As a picture, found by its folder and name | `.jpg`, `.jpeg`, `.png`, `.webp` |
| Not read - listed in `KNOWLEDGE_BASE\SKIPPED_FILES.md` with the reason | `.doc`, `.ppt`, `.xls` (save in the new format), `.csv` (save as `.xlsx`), archives (unpack), video, audio, anything else; a file identical to another (read once); a file that could not be opened |

`source_files\` is the operator's and read only (L40). Public sources the factory researches itself go into
`<master>\course\found_sources\`, each section with its provenance line (URL, licence, date); the knowledge base reads
them beside `source_files\` (`kb_tool.py build --course`), named `found_sources/...`.

Name files so an operator recognises them: the programme with "programme" (or "programma") in its name, the model course
with "model course" and its number, the old course in a folder named "old course". Never put the factory's own files
there (`course\` is beside it, never inside).

## 2. The programme - `course\working_claude\programme.json`

Written at stage 2 from the approved programme document, word for word; the programme's language stays as it is.

```json
{"language": "English", "source": "source_files/Programme.pdf", "academic_hour_min": 45,
 "main_ilos": {"1": "<Main ILO, verbatim>"},
 "outcomes": {"1.1": "<the programme's own numbered outcome, verbatim>"},
 "topics": {"1": {"title": "<topic>", "theory": 6, "practical": 2, "ref": "<page>",
                  "subtopics": [{"ref": "1.1", "title": "<subtopic>"}]},
            "9": {"title": "Final assessment", "theory": 1, "practical": 0, "assessment": true}},
 "total_row": {"theory": 70, "practical": 10, "total": 80}}
```

Hours are academic hours (`academic_hour_min` minutes each); `total_row` is the programme's own total, and the topics add
up to it. A module is one topic.

## 3. The course plan - `course\working_claude\architecture.json`

Written at stage 2; the expert approves it as `to_review\ARCHITECTURE_REVIEW.html`.

```json
{"course": {"title": "<name>", "course_language": "English", "operator_language": "en", "course_type": "MANAGEMENT",
            "model_course": "IMO model course 7.02"},
 "main_ilos": [{"id": "1", "text": "<verbatim>", "ref": "p. 2"}],
 "modules": [{"module": 1, "title": "<topic>", "main_ilos": ["1"],
              "sub_ilos": [{"id": "1.1", "status": "original"},
                           {"id": "1.1.a", "status": "re-expressed", "programme_text": "<verbatim>", "text": "<new words>",
                            "why": "<why>", "ratified": {"by": "<expert>", "on": "<date>"}},
                           {"id": "1.1.b", "status": "added", "text": "<new>", "why": "<why>"}],
              "practicals": [{"task": "<what>", "equipment": "<what>", "minutes": 40}]}],
 "final_assessment": {"questions": 30, "pass_mark": "70 %", "graded": true},
 "approved": {"by": "<expert>", "on": "<date>", "ilo_map_hash": "<written by --approve>"}}
```

- Main ILOs are verbatim and never change. A Sub-ILO is `original` (the programme's words), `re-expressed` (new words,
  the programme's kept in `programme_text`) or `added`; a change stands only once the expert accepted it
  (`pedagogy_review.py accept`, or `accept-all` by the AI for the expert, which says so in `ratified.by`).
- When the programme is not English, each Main ILO, topic and kept Sub-ILO carries its English rendering (`text_en`,
  `topic_en`).
- The minutes per module come from `programme.json`; the plan never sets its own.
