# Keyboard Designer Implementation Plan

**Goal:** build a form without the mouse.

**Spec:** `docs/desenvolvimento/specs/2026-12-26-keyboard-designer-design.md`

## Review Focus

- Arrows in a text field, a list or a dialog never move the selection.
- A quick series of arrows loses no key and keeps the focus.
- A single mouse click on a card adds nothing, also right after an Enter elsewhere.
- Deleting or undoing leaves the arrows working from a component that exists.
- The selected line is always in sight, in a tree longer than its panel.

### Task 1: `designer/ops.py` — `slot_towards(doc, ids, direction) -> tuple[str, int] | None`

### Task 2: `studio/state.py` — `collapsed`, `visible()`, `toggle_collapsed(id)`, `navigate(key, extend)`, `move(direction)`, `add(type)`

### Task 3: `studio/tree.py` — `Tree`: focus, arrows to collapse, scrolling, labels, `press(e) -> bool`

### Task 4: `studio/palette.py`, `inspector.py`, `designer_window.py` — cards, F2, F6

### Task 5: guide, real Studio, documents
