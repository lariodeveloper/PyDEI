# Stop on Errors Implementation Plan

**Goal:** stop where an error left the user's code and show it under the line.

**Architecture:** debugpy's `userUnhandled` filter; the `Debugger` adds the error to `Stop`, and the editor draws it in a view zone.

**Spec:** `docs/desenvolvimento/specs/2026-12-25-debug-exceptions-design.md`

## Review Focus

- An error message with HTML or many lines.
- `exceptionInfo` refused: the stop still shows.
- Turning it off while the app starts or runs.
- The message must go when the app continues, and come back when its tab is shown again.

### Task 1: `debugger.py` — `Stop.error: str = ""`, `Debugger.set_exceptions(filters: Sequence[str])`; tests with the real debugpy

### Task 2: `control.py`, `index.html` — `set_current_line(uri, line=0, message=None)`

### Task 3: `debug_panel.py`, `debug_controls.py`, `strings.py` — checkbox, status, preference; guide
