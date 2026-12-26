# Copy/Paste and Multiple Selection Implementation Plan

**Goal:** copy, paste and act on several components at once in the designer.

**Spec:** `docs/desenvolvimento/specs/2026-12-25-copy-paste-design.md`

## Review Focus

- Pasting twice in a row puts the copies side by side, never one inside the other.
- A container and its child both selected: the child is copied, moved or deleted once.
- Dropping a selection between its own components keeps the order of the tree.
- An invalid value for one of the selected components changes none of them.
- Ctrl+C, Ctrl+V and Ctrl+D in a text field do not touch the form.

### Task 1: `designer/ops.py`

- `top_nodes(doc, ids) -> list[Node]`: tree order, without the form and without children of another one
- `remove_components(doc, ids)`, `move_components(doc, ids, parent_id, index)`: replace the single ones
- `paste_components(doc, nodes, parent_id, index, keep_events) -> list[Node]`
- `common_parent(doc, ids) -> Node | None`, `wrap_components(doc, ids, type_name) -> Node`
- `set_props(doc, name, values: dict[str, object])`: all or none

### Task 2: `studio/state.py` — `selected`, `toggle(id)`, `select_to(id)`, `copy()`, `cut()`, `paste()`, `duplicate()`, `wrap(type)`

### Task 3: `studio/inspector.py` — common properties of several components

### Task 4: `studio/keys.py`, `studio/component_menu.py`, design area, tree and window keys

### Task 5: guide, real Studio, documents
