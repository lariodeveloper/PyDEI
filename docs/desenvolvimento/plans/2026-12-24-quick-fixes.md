# Quick Fixes Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Fix the small pending items that lose code or leave the user without an answer.

**Architecture:** Independent fixes in existing Studio modules; no new modules.

**Tech Stack:** Python 3.12+/3.14, Flet 1.1.4, GitHub Actions.

**Spec:** `docs/desenvolvimento/specs/2026-12-24-quick-fixes-design.md`

## Global Constraints

- UI strings only in `pydei/studio/strings.py`; commits carry no Claude attribution.

## Review Focus

- **Deleting a folder** that holds a changed tab warns too. `test_delete_warns_about_unsaved_tabs`.
- **Editor that never answers a save:** the file on disk stays as it was. `test_save_without_an_answer_keeps_the_tab_dirty`.
- **Python gone from the .venv:** the Studio survives and can run again. `test_start_failure_is_reported`.
- **Windows theme change with Dark or Light chosen:** nothing changes. `test_system_theme_change`.

---

### Task 1: No lost code, no silent failures

**Files:** `explorer.py`, `editor_area.py`, `runner.py`, `strings.py` in `packages/pydei-studio/src/pydei/studio/`; tests `test_explorer.py` (new), `test_editor_area.py`, `test_runner.py`.

**Interfaces — Produces:** `EditorArea.dirty_within(paths: list[Path]) -> list[str]`.

- [x] Failing tests named in Review Focus; implement; commit.

### Task 2: System theme and event selection

**Files:** `window.py`, `main_window.py`, `event_flow.py`; tests `test_window.py`, `test_event_flow.py`.

**Interfaces — Produces:** `Studio.system_theme_changed() -> None`.

- [x] Failing tests `test_system_theme_change`, `test_selects_the_body_after_a_form_feed`; implement; stop the app in a thread; commit.

### Task 3: CI and closing

- [x] `ci.yml`; full tests on 3.14 and 3.12, coverage, lint; docs; PR to `develop`.
