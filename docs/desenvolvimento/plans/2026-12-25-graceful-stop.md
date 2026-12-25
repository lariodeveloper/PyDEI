# Graceful Stop Implementation Plan

**Goal:** Stop closes the app like the X does, and the client's errors reach the Console.

**Spec:** `docs/desenvolvimento/specs/2026-12-25-graceful-stop-design.md`

## Review Focus

- An app that refuses to close must still end, with a message.
- Stop pressed twice must not wait twice.
- An app paused in the debugger can't answer: don't wait.
- The Studio's window must not freeze while it closes the app.
- The same display error comes on every redraw: print it once.

### Task 1: `runner.py`, `test_runner.py` — `CLOSE_GRACE = 5.0`, `AppRunner.is_paused: Callable[[], bool]`, `stop()`; string `app_ended`

### Task 2: `debugger.py` sets `runner.is_paused`; `window.py` stops the app in a thread

### Task 3: runtime `app.py`, `test_app.py` — `report_display_errors(page: ft.Page) -> None`

### Task 4: check in the real Studio, guide, pending items
