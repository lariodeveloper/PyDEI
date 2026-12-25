# Inspector Editors Implementation Plan

**Goal:** pickers for color, font and spacing, and a property search.

**Spec:** `docs/desenvolvimento/specs/2026-12-25-inspector-editors-design.md`

## Review Focus

- The form is closed or the component deleted while a picker is open: nothing happens.
- Delete pressed in a picker or in the search does not delete the component.
- A side cleared or with text shows an error or becomes 0, never a crash.
- A color or font that is not in the list can still be typed.
- The search stays when another component is selected.

### Task 1: `ops.set_side(value, side, text) -> int | dict[str, int]`

### Task 2: `fonts.py` — `installed_fonts() -> dict[str, bool]` (name, is it a symbol font)

### Task 3: `pickers.py` — `pick_color(page, current) -> str | None`, `pick_font(page, current) -> str | None` (None: cancelled, "": automatic)

### Task 4: `palette.py` — `SearchBox`; `inspector.py` — the buttons, the sides and the search; Esc in `designer_window.py`

### Task 5: guide, real Studio, documents
