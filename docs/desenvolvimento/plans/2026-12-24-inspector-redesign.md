# Inspector Redesign Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Properties by category, one editor per type, changed values in bold with a restore button, and `expand` working on the design canvas.

**Architecture:** `PropSpec` gains `category`. An `Inspector` class replaces `build_inspector`: it builds the editors when the selection changes and only updates them otherwise.

**Spec:** `docs/desenvolvimento/specs/2026-12-24-inspector-redesign-design.md`

## Global Constraints

- UI strings only in `strings.py`; colours only as `ft.Colors.<role>`.
- `pydei.core` keeps 100% coverage.
- Commits carry no Claude attribution.

## Review Focus

- **Blur that arrives after another component was selected:** the text goes to the component it was typed for. `test_late_blur_edits_the_old_component`.
- **Text typed in a field while another change arrives:** kept. `test_pending_text_survives_other_changes`.
- **Invalid number:** error in the field, form unchanged. `test_invalid_number_shows_an_error`.
- **`expand` where Flutter has no limit:** not applied on the canvas. `test_expand_only_where_it_fits`.

### Task 1: Property categories

- [x] `test_registry.py`: every property has one of `PROP_CATEGORIES`; `PropSpec.category: str = "General"`.

### Task 2: `Inspector(state, on_event_method)`

**Produces:** `control`, `editors: dict[str, ft.Control]`, `restore: dict[str, ft.IconButton]`, `titles: dict[str, ft.Text]`, `toggle(category)`; `section_header(title, opened, on_click)` in `palette.py`.

- [x] Tests in `test_inspector.py`, then the class; remove `build_inspector`.

### Task 3: `expand` on the canvas

- [x] Tests in `test_design_area.py`, then `design_area.py`.

### Task 4: Check and close

- [x] Real designer window in both themes: Tab, numbers, restore, expand.
- [x] Suites on 3.14 and 3.12, coverage, docs, PR to `develop`.
