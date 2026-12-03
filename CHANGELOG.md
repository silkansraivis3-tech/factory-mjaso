# Changelog

One line per change. Older history: git log before `factory-rework`.

- 3.0.0 (in progress, branch `factory-rework`): rework started; history, changelogs and phase reports removed; plan in `docs/REWORK_PLAN.md`; `plugin/run_tests.py` runs every test in parallel and prints only failures.
- 3.0.0 stream E (pipeline + review): the KB is built at course start (`course_memory.py start`), reads `.md`/`.txt`/`.xlsx` and lists every skipped file in `SKIPPED_FILES.md`; a declined KB counts only with no source file; the module skeleton lifts itself to the active share it is checked against; Sub-ILO proposals are a list the expert accepts or rejects (`pedagogy_review.py proposals/accept/reject`, `accept-all` for an AI standing in, recorded); one contact sheet a module (`walk_review.py sheet`/`sign-visual`, agent `visual-reviewer`); one-page `orchestration/GUIDE.md` + `INPUTS.md` and a short `build_course.js` replace the old workflow.
