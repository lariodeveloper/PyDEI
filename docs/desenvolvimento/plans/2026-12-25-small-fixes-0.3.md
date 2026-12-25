# Small Fixes of 0.3 Implementation Plan

**Goal:** close six small items of `docs/pendencias.md`.

**Spec:** `docs/desenvolvimento/specs/2026-12-25-small-fixes-0.3-design.md`

## Review Focus

- An app that closes fast after being asked must still read "Process stopped".
- A second Stop must not wait for the first one's grace period.
- A search error of an old search must not replace a newer result.

### Task 1: `state.py` — `on_saved: Callable[[Path], None]`; `main_window.py` connects it to `DebugControls.edited`

### Task 2: `bottom_panel.py` — `async copy_all()`, `on_copy: Callable[[str], Awaitable[None]]`

### Task 3: `runner.py` — who ended the app is decided under a lock

### Task 4: `search_panel.py`
