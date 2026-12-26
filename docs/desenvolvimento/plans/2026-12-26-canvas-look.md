# Canvas Look Implementation Plan

**Goal:** a window frame, visible limits, resize handles, zoom, pan and a light or dark canvas.

**Spec:** `docs/desenvolvimento/specs/2026-12-26-canvas-look-design.md`

## Review Focus

- A component moved inside a Stack at 200% lands where it is dropped.
- Resizing a component with a margin does not add the margin to its size.
- Fast wheel turns end at the zoom shown in the toolbar.
- A handle never covers a whole small component.
- Undo after a resize keeps the zoom and restores both sizes at once.

### Task 1: `designer` — `ops.resize(doc, node_id, size: dict[str, int])`

### Task 2: `studio/canvas_view.py` — `CanvasView(prefs)`: `scale`, `show()`, `keep_size()`, `zoom_to(scale, at)`, `step()`, `fit()`, wheel, theme, toolbar `actions`

### Task 3: `studio/design_area.py` — drag position under zoom, name label, handles, frame

### Task 4: `studio/designer_window.py` — toolbar and keys

### Task 5: guide, real Studio, documents
