# Find and Replace in Files Implementation Plan

**Goal:** replace text across the project after seeing what changes, and search the text of the tabs.

**Spec:** `docs/desenvolvimento/specs/2026-12-26-find-replace-design.md`

## Review Focus

- A file edited between the preview and the click is not touched, and the others are.
- Two matches in one line, with emoji, CRLF and BOM.
- `$1` typed without the regex option is literal text.
- Only one of the files cannot be written: the others are, and the message names it.
- An open tab without changes: the replacement goes to the tab, not to the disk.

### Task 1: `designer/search.py` — `Match.start`/`Match.found`, `include`, `exclude` and `texts` in `search_project`, `replacement(found, template, regex)`, `replace_matches(text, matches, template, regex) -> str | None`, `replaceable(path)`

### Task 2: `EditorArea.unsaved_texts()`, `EditorArea.replace(path, matches, template, regex) -> bool`, `on_text`

### Task 3: `SearchPanel` — replace field, filters, preview, buttons, `refresh()`

### Task 4: `main_window.py` — wiring, Edit > Replace in Files (Ctrl+Shift+H); real Studio, guide, documents
