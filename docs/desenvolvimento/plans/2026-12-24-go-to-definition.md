# Go to Definition Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** F12 / Ctrl+click goes to a symbol's definition in any file, and Alt+Left comes back.

**Architecture:** `index.html` registers a definition provider and an editor opener; Dart forwards their messages as `definition` and `goto` events. `EditorArea` asks pylsp, answers with locations plus the text of files that aren't open, opens targets as preview tabs and keeps the back history.

**Tech Stack:** Python 3.12+/3.14, Flet 1.1.4, Monaco 0.58 in WebView2 (Dart extension), pylsp + Jedi.

**Spec:** `docs/desenvolvimento/specs/2026-12-24-go-to-definition-design.md`

## Global Constraints

- Code, commits and UI text in English; no new strings expected. No new dependencies.
- Commits carry no Claude attribution. Never `--no-verify`.
- `definition` positions are 0-based (LSP); `goto` positions are 1-based (Monaco), columns in UTF-16.
- Tests: `env -u VIRTUAL_ENV uv run pytest -q -p no:cacheprovider`. Lint: `uv run ruff check . && uv run ruff format --check .`
- The Dart change needs `uv run python scripts/build_client.py`.

## Review Focus

- **Drive letter case:** pylsp says `c:`, tabs say `C:`; both must name one document. `test_definition_answers_location_and_text`, `test_definition_in_open_tab_has_no_text`.
- **Target that can't be read (not UTF-8, over 1 MB, gone):** still answered, with `text: null`; the jump shows the message and adds no history. `test_definition_unreadable_target_has_no_text`, `test_goto_that_fails_keeps_no_history`.
- **Origin preview tab replaced by the jump:** Alt+Left reopens it. `test_goto_and_back`.
- **F12 inside a library file:** asks the server although the file was never opened there. `test_library_file_is_read_only_and_not_sent_to_the_server`.
- **Server stopped or silent:** `[]`. `test_definition_failures_answer_empty`.

---

### Task 1: Editor bridge

**Files:** `packages/pydei-editor/src/pydei/editor/control.py`, `.../web/index.html`, `packages/pydei-editor/flutter/pydei_editor/lib/src/extension.dart`; test `packages/pydei-editor/tests/test_control.py`.

**Interfaces — Produces:** `CodeEditor.on_definition` (`{"id","uri","line","character"}`, answered through `answer(id, [{"uri","range","text"}])`) and `CodeEditor.on_goto` (`{"from": {"uri","line","column"}, "to": {"uri","line","column","length"}}`); `language_for("x.pyi") == "python"`.

- [ ] Failing tests: `test_on_definition_and_on_goto_are_declared` (as the `on_complete` one) and `("builtins.pyi", "python")` in `test_language_for`.
- [ ] Declare the events and `.pyi`; forward both messages in Dart; add provider, auxiliary models and opener to `index.html`.
- [ ] Tests pass; commit `feat(editor): ask the host for definitions and jumps (RF-016)`.

### Task 2: Studio

**Files:** `packages/pydei-studio/src/pydei/studio/editor_area.py`, `main_window.py`; tests `test_editor_area.py`, `test_lsp.py`.

**Interfaces — Consumes:** Task 1's events. **Produces:** `EditorArea.root: Path | None`, `async EditorArea.go_back() -> None`.

- [ ] Failing tests, in `test_editor_area.py`: those named in Review Focus, plus `test_venv_file_is_read_only` and `test_back_without_history_does_nothing`. In `test_lsp.py`: `test_real_pylsp_finds_component_definition` (`self.status` → `f_ui.py`, line of `status: Label`).
- [ ] Implement `_library(path)`, `_on_definition`, `_on_goto`, `_go`, `go_back`; `alt+left` in the editor's shortcuts and in `on_keyboard`; set `editor.root` in `main_window.py`.
- [ ] Tests pass; commit `feat(studio): go to definition and back (RF-016)`.

### Task 3: Real client and closing

- [ ] Rebuild the client and check, in the real client: same file, other file, library, Alt+Left, Ctrl+hover on a closed file.
- [ ] Full tests on 3.14 and 3.12, lint, coverage of core and designer.
- [ ] Update `docs/pendencias.md`, requirements §23, prototype spec §13, `TAREFAS02.md`; `graphify update .`; commit; PR to `develop`.
