# resources/

Plugin-level assets shared by more than one skill.

- **`brand/`** - the Novikontas logo (dark and white), the NA pattern on light and on Navy, and the task-slide tablet
  render. `course-module-ui/knowledge/design-system.json` ships them into every module.
- **`course-patterns/`** - what finished courses taught the factory, one approved file per course
  (`course_memory.py`). Guidance for a later course, never a rule.

`resolve_asset.py` searches this directory as level 2 of the asset pipeline, so anything added here is reusable by
every course. Course content, photographs and uncleared figures never go here.
