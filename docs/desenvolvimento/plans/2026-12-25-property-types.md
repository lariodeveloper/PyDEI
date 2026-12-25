# Property Types Implementation Plan

**Goal:** size, spacing, appearance, typography and accessibility properties in the Core, the runtime and the designer.

**Spec:** `docs/desenvolvimento/specs/2026-12-25-property-types-design.md`

## Review Focus

- A form of 0.3 saved without changes stays byte-identical.
- User code sets a background on a component that had none: the screen changes, nothing moves.
- Clearing a value in the Inspector goes back to automatic, not to 0.
- A disabled or invisible container can still be selected in the designer.
- `red`, `-5` and `{"middle": 1}` give a clear error in the Inspector and in code.

### Task 1: Core — `Color`, `Spacing`, `COLOR_ROLES`, `PropSpec.minimum`, `spacing_sides(value) -> tuple[int, int, int, int]`, `check_value`, side order in `dumps`, the new properties

### Task 2: Designer — `ops.set_prop` reads the Inspector text of the new types; `prop_text(value) -> str`

### Task 3: Runtime — `build_control(node, children) -> tuple[ft.Control, ft.Control]` (control, box); `apply_prop(control, box, type_name, name, values)`; typed attributes; `set_up_window(page, root)`

### Task 4: Studio — design area (invisible, disabled, form background, no focus) and Inspector (automatic, categories Appearance and Accessibility)

### Task 5: Guide, real Studio and app check, documents
