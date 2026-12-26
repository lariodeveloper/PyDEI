# Events in Sync Implementation Plan

**Goal:** the form and its `.py` stay in step when names and events change.

**Spec:** `docs/desenvolvimento/specs/2026-12-26-events-sync-design.md`

## Review Focus

- A line with an emoji before the name: Monaco counts UTF-16 units, parso counts characters.
- CRLF and BOM files keep both after a rename.
- Another form opened, or the code edited, while the question is on screen.
- A method shared by two components when one of them is renamed.
- An `on_close` that raises, or is still asking when the X is clicked again.

### Task 1: `designer/code.py` — `NameEdit(line, column, length, text)`, `plan_rename(text, class_name, names)`, `apply_edits(text, edits)`, `rename_in_file(path, class_name, names)`, `form_methods(text, class_name) -> FormMethods | None`

### Task 2: `designer/ops.py` — `rename_component(doc, id, name, methods=None)`, `rename_method(doc, old, new)`, `check_component_name`

### Task 3: runtime and registry — `on_close`, `on_focus`, `on_blur`; `invoke`, `guard_close(page, method)`

### Task 4: `pydei-editor` — `edit_text(uri, edits)`; `EditorArea.edit`

### Task 5: `studio/code_sync.py` and `state.py` — questions, undo/redo of names

### Task 6: Inspector and designer window — menu, warning, triggers

### Task 7: guide, schema, real Studio, documents
