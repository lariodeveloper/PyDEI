# Rename Forms Implementation Plan

**Goal:** rename a form with everything that names it, or nothing.

**Spec:** `docs/desenvolvimento/specs/2026-12-26-rename-forms-design.md`

## Review Focus

- A write that fails half way: every file is back, byte by byte.
- A dialog imported inside a method.
- `from .main_window import MainWindow as Main` and a local `Home` in `main.py`.
- Unsaved tabs, and a tab whose file also changed on disk.
- `main_form` with a comment on its line, or absent.

### Task 1: `designer/form_rename.py` — `check_form_name(folder, name)`, `plan_form_rename(project, form_path, new_name, texts=None) -> FormRename`, `rename_form(project, plan) -> Project`; `environment.set_main_form`

### Task 2: `designer/files.py` — `PartialDelete(FileOpError)` with `deleted`

### Task 3: Studio — `CodeSync.rename_form`, `StudioState.form_renamed`, `RunTargets.moved`, Explorer, Inspector

### Task 4: guide, real Studio, documents
