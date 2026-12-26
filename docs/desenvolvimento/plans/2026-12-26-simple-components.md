# Simple Components Implementation Plan

**Goal:** TextArea, CheckBox, Select and Image, from the palette to the running app.

**Spec:** `docs/desenvolvimento/specs/2026-12-26-simple-components-design.md`

## Review Focus

- A form from another person never makes the designer read outside `src/assets` or use the network.
- Changing `options`, in the Inspector or by code, never leaves a value that is not one of them.
- A value the user changed on screen is what the code reads, also when it is off or empty.
- Adding an image never replaces a file.
- Tab in the designer never lands on a control of the canvas.

### Task 1: `core` — `Options`, the four specs, `check_value`, `check_props(type_name, props) -> str | None`

### Task 2: `designer` — `ops.parse_options(text) -> list[str]`, `ops.set_props`; `images.py`: `list_images(root)`, `image_path(root, src) -> Path | None`, `add_image(root, source) -> str`

### Task 3: `runtime` — controls, values, events, component classes

### Task 4: `studio` — `design_area.py`, `palette.py`, `pickers.py` (`pick_options`, `pick_image`), `inspector.py`

### Task 5: guide, real Studio, documents
