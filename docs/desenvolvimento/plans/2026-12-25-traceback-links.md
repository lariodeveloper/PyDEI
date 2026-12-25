# Traceback Links Implementation Plan

**Goal:** open the file of a traceback line from the Console, by click or F4.

**Spec:** `docs/desenvolvimento/specs/2026-12-25-traceback-links-design.md`

## Review Focus

- A flood of tracebacks must keep the Console fast and within its line limit.
- A block that loses its lines with links to the limit goes back to plain text.
- A file that no longer exists: a message, no jump recorded for Alt+Left.

### Task 1: `tracebacks.py`, `test_tracebacks.py` — `split_links(text: str) -> list[tuple[str, tuple[Path, int] | None]]`, `last_link(lines: Iterable[str], wanted: Callable[[Path], bool]) -> tuple[Path, int] | None` (`lines` newest first)

### Task 2: `bottom_panel.py` — `on_link: Callable[[Path, int], Awaitable[None]]`, `lines_from_last() -> Iterator[str]`

### Task 3: `control.py`, `index.html`, `editor_area.py`, `main_window.py`, `strings.py`, guide
