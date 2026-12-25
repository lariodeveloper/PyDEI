# Breakpoints Implementation Plan

**Goal:** breakpoints in the editor's margin that follow edits and are remembered.

**Architecture:** `Breakpoints` (Python) is the source of truth; Monaco decorations track edits and report back.

**Spec:** `docs/desenvolvimento/specs/2026-12-25-breakpoints-design.md`

## Global Constraints

- `breakpoints.py` has no Flet import; UI texts only in `strings.py`.
- Lines are 1-based everywhere.
- Commits without attribution trailers.

## Review Focus

- A damaged preference must not stop the Studio from opening.
- Closing without saving must not leave marks shifted.
- Two marks that end on the same line become one.
- A file that shrinks on disk: marks past the end are clamped.
- Clicking a `def` in a file with a syntax error still marks.

### Task 1: `Breakpoints` and `body_line`

**Files:** `packages/pydei-studio/src/pydei/studio/breakpoints.py`, `tests/test_breakpoints.py`

**Produces:** `body_line(text: str, line: int) -> int`; `Breakpoints(root: Path)` with `files: dict[Path, list[int]]`, `get(path) -> list[int]`, `set(path, lines)`, `rename(old, new)`, `remove(paths)`, `dump() -> str`, `load(text: str)`

### Task 2: Editor control and page

**Files:** `control.py`, `web/index.html`, `extension.dart`, `tests/test_control.py`

**Produces:** `CodeEditor.set_breakpoints(uri, lines: list[int] | None)` (None: no margin), `CodeEditor.toggle_breakpoint()`, `on_breakpoint_click` {"uri", "line"}, `on_breakpoints_moved` {"uri", "lines"}

### Task 3: `EditorArea` and main window

**Files:** `editor_area.py`, `main_window.py`, `strings.py`, `tests/test_editor_area.py`

**Produces:** `EditorArea.breakpoints: Breakpoints | None`, `on_breakpoints: Callable[[], None]`, `toggle_breakpoint()`, `clear_breakpoints()`, `breakpoints_landed(path, lines)`

### Task 4: Real Studio, docs and PR

- Drive the real Studio: click, F9, edit above, undo, reload, rename, restart
- Guide, `docs/pendencias.md`, spec §13 item 41, `TAREFAS03.md`, PR to `develop`
