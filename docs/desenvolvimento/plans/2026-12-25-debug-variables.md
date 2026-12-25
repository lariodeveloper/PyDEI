# Call Stack and Variables Implementation Plan

**Goal:** see the call stack and the variables of a paused app, in a Debug tab and on hover.

**Architecture:** `DebugPanel` asks the debugger through one async function and draws two lists; the tree is flat rows rebuilt from nodes that load on demand.

**Spec:** `docs/desenvolvimento/specs/2026-12-25-debug-variables-design.md`

## Global Constraints

- UI texts only in `strings.py`; the runtime change stays MIT-0 and adds no dependency.
- Commits without attribution trailers.

## Review Focus

- The app continues while variables are loading: nothing stale is drawn.
- An object that contains itself: only what the user opens is loaded.
- A `__repr__` of the user that raises or returns many lines.
- A password field must not leak through `print` or a log.
- Hover on something that doesn't exist in the frame: no popup, and the editor isn't left waiting.

### Task 1: Readable components — `components.py`, `test_components.py`

### Task 2: `DebugPanel` — `debug_panel.py`, `debugger.py` (`variablePresentation`), `test_debug_panel.py`, `test_debugger.py`

**Produces:** `DebugPanel(ask: Callable[..., Awaitable[dict | None]], on_frame: Callable[[Path, int], Awaitable[None]], on_text: Callable[[str, str], None])`, `control`, `async show(thread_id: int)`, `clear()`, `async evaluate(expression: str) -> str | None`

### Task 3: Hover — `control.py`, `web/index.html`, `editor_area.py`

### Task 4: Main window — `bottom_panel.py` (`show_tab(index)`, `debug_view`), `debug_controls.py`, `main_window.py`, guide
