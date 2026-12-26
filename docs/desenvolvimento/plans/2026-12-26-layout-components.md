# Layout Components Implementation Plan

**Goal:** Grid, Stack, TabView and Tab, from the palette to the running app, with an overlaid insertion line in every container.

**Spec:** `docs/desenvolvimento/specs/2026-12-26-layout-components-design.md`

## Review Focus

- A component that leaves a Grid or a Stack keeps no property of it, and undo brings them back.
- A TabView never ends without tabs, whatever the command: delete, cut, drag, keyboard.
- Selecting something in a hidden tab, from the tree or by undo, shows that tab.
- A drop beside a container that is full of components is possible.
- No size in the canvas depends on the outline, the selection or the insertion line.

### Task 1: `core` — four specs, `ComponentSpec.child_props`, `node_props(type, parent_type)`, `can_contain(parent_type, child_type)`, `validate`

### Task 2: `designer` — `add_component(..., at=None)`, `place_components(doc, ids, dragged_id, stack_id, at)`, `add_tab(doc, tabview_id, index)`, rules in move, remove, paste and wrap, `slot_towards`

### Task 3: `runtime` — `build_control(node, children, fill_height, parent_type)`, tabs, component classes, `Row.scroll`

### Task 4: `studio` — `state.py` (shown tabs, places, `on_error`), `design_area.py` (overlay, drop), `component_menu.py`, `palette.py`, `inspector.py`

### Task 5: guide, real Studio against the app, documents
