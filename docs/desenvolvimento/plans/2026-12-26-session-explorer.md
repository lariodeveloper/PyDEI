# Session, Windows, Explorer and Tabs Implementation Plan

**Goal:** the Studio reopens as it was left, and the Explorer follows the disk and moves files.

**Spec:** `docs/desenvolvimento/specs/2026-12-26-session-explorer-design.md`

## Review Focus

- Damaged preferences: the Studio opens with the defaults.
- A window closed while maximized or minimized, and a monitor that is gone.
- A form whose second file cannot be moved: the first one goes back.
- A folder dropped on itself or on something inside it.
- The open form, with and without changes, in a folder that moves.

### Task 1: `designer/files.py` — `move(project, path, folder) -> list[tuple[Path, Path]]`

### Task 2: `studio/window_place.py` — `restore(window, prefs, name)`, `remember(window, prefs, name, event)`; both windows

### Task 3: `EditorArea` — `session()`, `restore_session(text)`, "(deleted)", typed preview

### Task 4: `StudioState.move_path`, Explorer drag and drop, `Explorer.check_disk()`

### Task 5: `main_window.py` — wiring; real Studio, guide, documents
