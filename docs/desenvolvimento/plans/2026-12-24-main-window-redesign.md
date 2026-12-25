# Main Window Redesign Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [x]`) syntax for tracking.

**Goal:** A denser Explorer with icons and context menus, a compact toolbar that chooses the file and the Python, and a resizable console.

**Architecture:** The Explorer keeps `list_tree` and draws fixed-height rows; `EditorArea.on_tabs` tells it what is open and changed. Logic without UI goes to `pydei.designer` (`set_project_python`) and `pydei.studio.environment` (`installed_pythons`, `venv_version`).

**Tech Stack:** Python 3.12+/3.14, Flet 1.1.4, uv.

**Spec:** `docs/desenvolvimento/specs/2026-12-24-main-window-redesign-design.md`

## Global Constraints

- `pydei.designer` never imports Flet and keeps 100% line and branch coverage.
- UI strings only in `pydei/studio/strings.py`; colours only as `ft.Colors.<role>`.
- Commits carry no Claude attribution.

## Review Focus

- **`pyproject.toml` with CRLF, BOM or comments:** only the `python` line changes. `test_set_project_python_keeps_the_rest`.
- **Active library tab:** the Explorer selection stays. `test_sync_ignores_library_files`.
- **Chosen file deleted:** Run goes back to `src/main.py`. `test_chosen_script_that_went_away`.
- **Generated file active (F12 on a component):** its form opens in the tree. `test_sync_opens_the_form_of_a_generated_file`.
- **Shortcut while Run is disabled:** ignored. Checked in the whole-Studio run.

---

### Task 1: Project Python

**Files:** `packages/pydei-designer/src/pydei/designer/environment.py`, `__init__.py`; `packages/pydei-studio/src/pydei/studio/environment.py`; their tests.

**Interfaces — Produces:** `set_project_python(root: Path, version: str) -> None` (raises `ProjectError`); `installed_pythons(uv: str = "uv") -> list[str]` (e.g. `["3.14", "3.12"]`); `venv_version(root: Path) -> str | None`.

- [x] Failing tests, implementation, commit.

### Task 2: Explorer

**Files:** `explorer.py`, `editor_area.py`; test `test_explorer.py`.

**Interfaces — Produces:** `EditorArea.on_tabs: Callable[[], None]`; `Explorer.sync() -> None`, `Explorer.on_refreshed: Callable[[], None]`, `Explorer.scripts: list[Path]`; `file_icon(name: str) -> ft.Icons`.

- [x] Failing tests, implementation, commit.

### Task 3: Bottom panel

**Files:** `bottom_panel.py`; test `test_bottom_panel.py`.

**Interfaces — Produces:** `BottomPanel.set_height(height: float) -> None`, `BottomPanel.limit: Callable[[], float]`, `BottomPanel.on_resized: Callable[[float], Awaitable[None]]`.

- [x] Failing tests, implementation, commit.

### Task 4: Toolbar and shortcuts

**Files:** `main_window.py`, `runner.py`, `editor_area.py`, `strings.py`; tests `test_runner.py`, `test_editor_area.py`.

**Interfaces — Produces:** `AppRunner.script: str = "src/main.py"`; `EditorArea.commands: dict[str, Callable[[], Awaitable[None]]]`.

- [x] Failing tests, implementation, commit.

### Task 5: Closing

- [x] Whole Studio on a temporary project, with screenshots in both themes.
- [x] Full tests on 3.14 and 3.12, coverage, lint; docs; PR to `develop`.
