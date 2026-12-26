# Table and Dialog Implementation Plan

**Goal:** a table filled by code and forms that open as dialogs, from the designer to the running app.

**Spec:** `docs/desenvolvimento/specs/2026-12-26-table-dialog-design.md`

## Review Focus

- `show()` called where it would freeze the window says what to use instead.
- Closing the window while a `def` method waits for a dialog ends the app.
- Enter and Esc act only on the dialog on top, never on the form or table behind it.
- A validation error in `on_click` keeps the dialog and what was typed.
- Changing one row of a long table does not redraw the others.

### Task 1: `core` — `ROOTS`, `Columns` type, specs of Table and Dialog, three Button props, `is_valid_name(name, root_type="Form")`

### Task 2: `designer` — `create_form(folder, name, type_name="Form")`, `generate_ui_module` with the root's class, columns in `set_props`

### Task 3: `runtime` — `table.py` (`TableView`), `Table`, `dialog.py` (`Dialog`, messages, keys), root box in `renderer.py`, `run()`

### Task 4: `studio` — `pick_columns`, Inspector, canvas, palette, File > New Dialog

### Task 5: guide, real app and Studio, documents
