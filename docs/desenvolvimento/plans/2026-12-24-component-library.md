# Component Library Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Turn the designer's palette into a library with icons, search and collapsible categories.

**Architecture:** A `Palette` class in `pydei/studio/palette.py` draws cards from `REGISTRY` and replaces `build_palette`. The drag protocol (`group`, `data="new:<type>"`) does not change.

**Spec:** `docs/desenvolvimento/specs/2026-12-24-component-library-design.md`

## Global Constraints

- UI strings only in `strings.py`; colours only as `ft.Colors.<role>`.
- `pydei.core` keeps 100% coverage and knows nothing about icons.
- Commits carry no Claude attribution.

## Review Focus

- **Delete while searching:** only text goes. `test_focus_on_the_search_is_typing`.
- **Esc outside the search:** nothing changes. `test_escape_clears_only_a_focused_search`.
- **Search with a collapsed category:** its matches are still shown. `test_search_opens_collapsed_categories`.
- **Component without an icon:** generic icon. `test_unknown_component_has_a_generic_icon`.

### Task 1: One category for the basic controls

- [x] `test_registry.py`: Label, Button and TextField are in "Basic Controls"; change `registry.py`.

### Task 2: `Palette`

**Produces:** `Palette(state)`, with `control`, `search: ft.TextField`, `shown: list[str]`, `toggle(category)`, `clear_search()`; `component_icon(type_name) -> ft.Icons`.

- [x] Tests in `test_palette.py`, then `palette.py`; remove `build_palette`.
- [x] `designer_window.py`: use `Palette`, Esc calls `clear_search()`, new titles.

### Task 3: Check and close

- [x] Whole Studio: screenshots in both themes, search, collapse, real drag to the form.
- [x] Suites on 3.14 and 3.12, coverage, docs, PR to `develop`.
