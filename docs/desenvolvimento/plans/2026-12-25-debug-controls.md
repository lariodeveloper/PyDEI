# Debug Controls Implementation Plan

**Goal:** debug the app from the main window: start, pause, continue and step.

**Architecture:** `DebugControls` owns the `Debugger`, its buttons and status text, and drives `EditorArea`. Debugger callbacks come on other threads and are moved to the page's loop.

**Spec:** `docs/desenvolvimento/specs/2026-12-25-debug-controls-design.md`

## Global Constraints

- UI texts only in `strings.py`; lines are 1-based; commits without attribution trailers.

## Review Focus

- The app continues or ends while the stopped file is still opening: no highlight stays behind.
- A debugger answer that arrives after another toggle must not undo the toggle.
- Moving a breakpoint to where it landed must not send it again forever.
- Stop, Restart and closing the Studio while paused.
- Edits made while the environment is syncing: the app runs the saved text.

### Task 1: The current line in the editor

**Files:** `control.py`, `web/index.html`, `tests/test_control.py`

**Produces:** `CodeEditor.set_current_line(uri: str | None, line: int = 0)`; None removes it

### Task 2: `DebugControls`

**Files:** `debug_controls.py`, `editor_area.py`, `strings.py`, `tests/test_debug_controls.py`, `tests/test_editor_area.py`

**Produces:** `DebugControls(studio, page, editor, runner, refresh)` with `debugger`, `buttons`, `pause_button`, `continue_button`, `step_buttons`, `active`, `status() -> str`, `refresh()`, `async start()`, `sync_breakpoints()`, `edited(path)`; `EditorArea.on_edited: Callable[[Path], None]`

### Task 3: Main window

**Files:** `main_window.py`, `editor_area.py` (shortcuts), `strings.py`, guide pages

Check in the real Studio with `examples/notes`.
