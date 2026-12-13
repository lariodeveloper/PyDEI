# Designer and Editor Integration Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Creating an event in the designer (Inspector "Create"/"Open", double click on a component) adds the method if needed and lands the cursor on it in the editor, without ever losing unsaved editor text.

**Architecture:** `pydei.designer.code` gains text-level functions (`plan_method`, `find_method`), and `ensure_method` keeps working on disk through them. The Monaco bridge gains an `insert` message that edits a model without marking it saved. A new `pydei.studio.event_flow` module runs the flow:
1. if the `.py` tab is open, insert into its text; otherwise write the file on disk;
2. then bind the event and save the form;
3. then open the tab and reveal the method.

The Inspector and the design area call the flow through `Studio.open_event_method`.

**Tech Stack:** Python 3.12+, parso, Flet 1.1.4, Monaco 0.58 (served `index.html`), pytest.

**Spec:** `docs/desenvolvimento/specs/2026-12-13-designer-editor-design.md`

## Global Constraints

- `pydei.core` and `pydei.designer` never import `flet`. `pydei.designer` keeps 100% line and branch coverage.
- `ensure_method(path, class_name, method_name, is_async) -> bool` keeps its signature and byte-exact behaviour: the 12 data cases in `packages/pydei-designer/tests/data/code` still pass.
- **When the `.py` is open in a tab, the tab's text wins:**
  - the designer never writes that file on disk;
  - the insertion never marks the tab saved;
  - only the new lines are inserted.
- **Order:** code first, then the binding. If the code edit fails (`CodeEditError`, `OSError`), the form is neither changed nor saved.
- UI strings live only in `pydei/studio/strings.py`. They are in English.
- Commits carry no `Co-Authored-By` or other Claude attribution. Never `--no-verify`.
- Run tests with `env -u VIRTUAL_ENV uv run pytest ...`. An inherited `VIRTUAL_ENV` breaks `test_sync_creates_working_venv`.

## Review Focus

1. **Unfinished code in the open tab** (for example an unclosed paren in another method): the method may land in an odd place, but no line of the user's text is lost. Pinned by `test_insert_into_broken_buffer_keeps_every_line` (Task 3).
2. **Buffer without a final newline:** the insertion goes at the end of the document, starting with a newline, and the result equals what `ensure_method` would write. Pinned by the data-case equivalence test (Task 1) and `test_insert_at_end_of_buffer` (Task 3).
3. **The `.py` is open as a preview tab:** after the flow it is pinned, so opening another file does not replace it and drop the inserted method. Pinned by `test_preview_tab_gets_pinned` (Task 3).
4. **Double click on a component without events** (Column, Row, Text): nothing happens besides the selection. Double click on the Form uses `on_load`. Pinned by `test_default_event` (Task 3).
5. **The main window is not ready** (`studio.editor is None`) when the designer asks: no crash, nothing written. Guarded in `Studio.open_event_method` (Task 4). Checked by reading the code; there is no test, because it needs two windows.

---

### Task 1: Text-level method insertion in `pydei.designer.code`

**Files:**
- Modify: `packages/pydei-designer/src/pydei/designer/code.py`
- Modify: `packages/pydei-designer/src/pydei/designer/__init__.py` (export `MethodInsert`, `plan_method`, `find_method`)
- Test: `packages/pydei-designer/tests/test_code.py`

**Interfaces:**
- Produces:
  - `MethodInsert`: frozen dataclass `(line: int, text: str)`.
    - `line` is 1-based. `text` is inserted at the start of `line`.
    - When `line` is one past the last line of `split_lines(text)`, the insertion goes at the end of the document, and `text` then starts with a newline.
  - `plan_method(text: str, class_name: str, method_name: str, is_async: bool) -> MethodInsert | None`
    - Returns `None` if the class already has the method.
    - Raises `CodeEditError` for a missing class or a one-line class body, with the same messages as today, minus the file name. The disk wrapper adds the file name.
  - `find_method(text: str, class_name: str, method_name: str) -> tuple[int, int] | None`
    - Returns the 1-based line and 1-based column of the method's name, for example `def on_x` → the column of `o`.
    - Returns `None` when the class or the method is missing.
  - `ensure_method(path, class_name, method_name, is_async) -> bool`: unchanged contract, now built on `plan_method`.

- [ ] **Step 1: Write the failing tests** (add to `test_code.py`; helper `_apply(text, ins)` inserts `ins.text` at the start of line `ins.line` of `split_lines(text, keepends=True)`, or appends when past the end)

```python
@pytest.mark.parametrize("case", NAMES)
def test_plan_matches_ensure_method(case):
    before = (CASES / f"{case}.before.py").read_bytes().removeprefix(b"\xef\xbb\xbf").decode()
    after = (CASES / f"{case}.after.py").read_bytes().removeprefix(b"\xef\xbb\xbf").decode()
    ins = plan_method(before, "MainWindow", "on_button1_click", is_async=False)
    assert _apply(before, ins) == after

def test_plan_returns_none_when_method_exists():
    assert plan_method("class A:\n    def f(self, e):\n        pass\n", "A", "f", False) is None

def test_plan_without_final_newline_appends():
    ins = plan_method("class A:\n    pass", "A", "f", False)
    assert ins == MethodInsert(3, "\n\n    def f(self, event):\n        pass\n")

def test_plan_errors_name_no_file():
    with pytest.raises(CodeEditError, match="Class B not found"):
        plan_method("class A:\n    pass\n", "B", "f", False)
    with pytest.raises(CodeEditError, match="body on one line"):
        plan_method("class A: pass\n", "A", "f", False)

def test_find_method():
    text = "class A:\n    x = 1\n\n    async def on_x(self, event):\n        pass\n"
    assert find_method(text, "A", "on_x") == (4, 15)
    assert find_method(text, "A", "missing") is None
    assert find_method(text, "B", "on_x") is None
```

  Use the exact values the implementation produces for `test_plan_without_final_newline_appends`, if the line arithmetic differs by the trailing empty line of `split_lines`. Do not change the inserted text.

- [ ] **Step 2: Run to verify they fail**

  Run: `env -u VIRTUAL_ENV uv run pytest packages/pydei-designer/tests/test_code.py -q`

  Expected: FAIL with an ImportError on `plan_method`.

- [ ] **Step 3: Implement.**
  - Move the parse, find-class and insertion-point logic from `ensure_method` into `plan_method`.
  - `MethodInsert.line = last + 1`, where `last` is today's count of head lines.
  - When the head lacks a final newline, prefix the text with the newline.
  - `ensure_method` reads and decodes as today, calls `plan_method` (re-raising with `in {path.name}` appended), applies the insertion and writes `bom + result`.
  - `find_method` uses `iter_classdefs`/`iter_funcdefs` as `plan_method` does, so a nested class's method does not count. The column is `funcdef.name.start_pos[1] + 1`.

- [ ] **Step 4: Run designer tests and coverage**

  Run: `env -u VIRTUAL_ENV uv run pytest packages/pydei-designer --cov=pydei.designer --cov-branch --cov-fail-under=100 -q`

  Expected: all pass, coverage 100%.

- [ ] **Step 5: Commit**: `git commit -m "feat(designer): plan event methods on text"`

---

### Task 2: Editor bridge `insert_text`

**Files:**
- Modify: `packages/pydei-editor/src/pydei/editor/control.py`
- Modify: `packages/pydei-editor/src/pydei/editor/web/index.html`
- Test: `packages/pydei-editor/tests/test_control.py`

**Interfaces:**
- Produces: `async CodeEditor.insert_text(uri: str, line: int, text: str) -> None`. It posts `{"type": "insert", "uri", "line", "text"}`.

- [ ] **Step 1: Failing test**

```python
def test_insert_text_posts(monkeypatch):
    sent = _posted(monkeypatch, lambda ed: ed.insert_text("file:///a.py", 4, "x\n"))
    assert sent == {"type": "insert", "uri": "file:///a.py", "line": 4, "text": "x\n"}
```

- [ ] **Step 2: Run to verify it fails**

  Run: `env -u VIRTUAL_ENV uv run pytest packages/pydei-editor/tests/test_control.py -q`

  Expected: FAIL with an AttributeError.

- [ ] **Step 3: Implement.**
  - `insert_text` in `control.py`.
  - In `index.html`, add an `insert` branch next to `replace`, behind the same unknown-uri guard. It must not call `markSaved`, and must not set `replacing`: the change event marks the tab dirty.

```js
else if (m.type === 'insert') {
  const model = docs[m.uri].model;
  const n = model.getLineCount();
  const pos = m.line > n ? { lineNumber: n, column: model.getLineMaxColumn(n) }
                         : { lineNumber: m.line, column: 1 };
  model.pushEditOperations([], [{ range: monaco.Range.fromPositions(pos), text: m.text }], () => null);
}
```

- [ ] **Step 4: Run tests.** Expected: PASS. No client rebuild is needed, because `index.html` is served from the package.

- [ ] **Step 5: Commit**: `git commit -m "feat(editor): insert text without marking the document saved"`

---

### Task 3: Event flow (`pydei.studio.event_flow`) and state binding

**Files:**
- Create: `packages/pydei-studio/src/pydei/studio/event_flow.py`
- Modify:
  - `packages/pydei-studio/src/pydei/studio/state.py`: replace `create_event_handler` with `bind_event`;
  - `packages/pydei-studio/src/pydei/studio/editor_area.py`: add `text_of` and `insert`.
- Test:
  - Create `packages/pydei-studio/tests/test_event_flow.py`.
  - Modify `packages/pydei-studio/tests/test_state.py`: the three `create_event_handler` tests become `bind_event` tests.

**Interfaces:**
- Consumes: `plan_method`, `find_method`, `ensure_method`, `CodeEditError` (Task 1); `CodeEditor.insert_text` and `reveal` (Task 2).
- Produces:
  - `StudioState.bind_event(node_id: str, event: str, method_name: str) -> None`. Sets the binding and saves, only when `node.events.get(event) != method_name`.
  - `EditorArea.text_of(path: Path) -> str | None`. Awaits `editor.get_text(uri)` if a tab for `path` exists, else returns `None`.
  - `EditorArea.insert(path: Path, line: int, text: str) -> None`. Calls `editor.insert_text`, then `tabs.set_dirty(path, True)` and `_redraw()`.
  - `default_event(node_type: str) -> str | None`: the first entry of `get_spec(node_type).events`, or `None`.
  - `async open_event_method(state: StudioState, editor: EditorArea, node_id: str, event: str, method_name: str, is_async: bool) -> None`. It raises `CodeEditError`/`OSError` before binding anything.
    1. `path = user_path(state.form_path)`, `cls = user_class_name(state.form_path.stem)`.
    2. `text = await editor.text_of(path)`.
    3. **Tab open** (`text` is not None): `ins = plan_method(text, cls, method_name, is_async)`. If `ins`, call `await editor.insert(path, ins.line, ins.text)`. `created = ins is not None`.
    4. **Tab closed:** `created = ensure_method(path, cls, method_name, is_async)`.
    5. `state.bind_event(node_id, event, method_name)`.
    6. `await editor.open(path, preview=False)`. If the tab is still missing (open failed and showed why), return.
    7. `text = await editor.text_of(path)`; `line, col = find_method(text, cls, method_name)`.
    8. **Created:** reveal the `pass` on `line + 1`. The column is the 1-based index of the first non-blank character; the length is 4.
    9. **Already there:** reveal `(line, col, len(method_name))`.

- [ ] **Step 1: Failing tests** in `test_event_flow.py`.
  - Reuse the `state` fixture from `test_state.py` (copy it) and an `EditorArea` with a `FakeEditor` like `test_editor_area.py`.
  - The `FakeEditor` here also needs:
    - `insert_text`, which applies the line insertion to `docs[uri]` the way `_apply` does in Task 1;
    - `reveal`, which records `(uri, line, column, length)`.
  - Each test adds a Button with `state.apply(ops.add_component, "Button", col.id, 0)`, then calls `asyncio.run(...)` on the flow.

  | Test | Setup | Assertions |
  |---|---|---|
  | `test_open_dirty_tab_gets_method_disk_untouched` | open `main_window.py`, set the fake doc to text plus `"# mine\n"`, mark it dirty | the doc contains `# mine` and `def on_button1_click(self, event):`; the disk bytes are unchanged; the tab is dirty; `btn.events == {"on_click": "on_button1_click"}` |
  | `test_open_clean_tab_becomes_dirty` | open the tab clean | the disk is unchanged; the tab is dirty; the doc has the method |
  | `test_closed_file_written_and_opened` | no tab | the disk has the method; the tab is open and pinned; reveal targets the `pass` line with length 4 |
  | `test_method_only_in_buffer_just_navigates` | tab text already has `def on_button1_click` that is not on disk | no second `def`; the disk is unchanged; reveal targets the name |
  | `test_method_deleted_in_buffer_is_reinserted` | the method is on disk but absent from the tab text | the method is inserted into the doc; the disk is unchanged |
  | `test_missing_class_binds_nothing` | the tab text has no `MainWindow` class | `pytest.raises(CodeEditError)`; `btn.events == {}`; the form is not saved (`main_window.pydeiform` bytes unchanged) |
  | `test_insert_then_save_keeps_both` | dirty tab plus flow, then `await area.save()` | the disk has `# mine` and the method |
  | `test_insert_into_broken_buffer_keeps_every_line` | tab text has `foo(` unclosed inside another method of `MainWindow` | every original line is still in the doc, in order |
  | `test_insert_at_end_of_buffer` | tab text ends with no final newline | the doc ends with `        pass\n` |
  | `test_preview_tab_gets_pinned` | open as preview first | after the flow, `tab.preview is False` |
  | `test_default_event` | none | `default_event("Button") == "on_click"`, `default_event("Form") == "on_load"`, `default_event("TextField") == "on_change"`, `default_event("Column") is None` |

  Plus a `test_state.py` rewrite:
  - `test_bind_event_saves_once`: binding saves and clears `dirty`; binding the same name again leaves `dirty` untouched when the form was dirtied in between.
  - Drop `test_create_event_handler_keeps_binding_when_code_edit_fails`. Its replacement is `test_missing_class_binds_nothing`.

- [ ] **Step 2: Run to verify they fail**

  Run: `env -u VIRTUAL_ENV uv run pytest packages/pydei-studio/tests/test_event_flow.py packages/pydei-studio/tests/test_state.py -q`

  Expected: FAIL with an ImportError on `event_flow` and an AttributeError on `bind_event`.

- [ ] **Step 3: Implement** the Interfaces above. Remove `ensure_method` from `state.py`'s imports if it becomes unused.

- [ ] **Step 4: Run the studio tests.** Expected: all pass.

- [ ] **Step 5: Commit**: `git commit -m "feat(studio): event method flow that respects unsaved editor text"`

---

### Task 4: Wire the Inspector, the design area and the Studio; docs

**Files:**
- Modify:
  - `packages/pydei-studio/src/pydei/studio/window.py`: add `Studio.open_event_method`;
  - `inspector.py`;
  - `design_area.py`;
  - `designer_window.py`;
  - `strings.py`: add `"open": "Open"`.
- Docs:
  - `docs/pendencias.md`: remove the item "Ligação do evento é gravada mesmo se a edição do `.py` falhar", and add the deferred items found;
  - `docs/desenvolvimento/especificacao-tecnica-do-prototipo.md` §13: new item 26;
  - `docs/desenvolvimento/requisitos-do-projeto.md` §23.1: one sentence in the "Editor de código" row;
  - `TAREFAS02.md`: row 8 becomes "Concluída"; add task **8.1 "Identidade visual do Studio"** (row plus section).

**Interfaces:**
- Consumes: `open_event_method`, `default_event` (Task 3).
- Produces:
  - `async Studio.open_event_method(node_id, event, method_name, is_async) -> None`.
    - Returns at once if `self.editor is None`.
    - Calls the flow. On `CodeEditError`/`OSError`, calls `show_error(self.designer_page, TEXT["error"], str(exc))` and returns.
    - Then `main_page.window.to_front()`, guarded with `except (RuntimeError, TimeoutError)` like `show_designer`.
  - `build_inspector(state, on_event_method)` and `build_design_area(state, on_event_method)`. `on_event_method` is `async (node_id, event, method_name, is_async) -> None`.

- [ ] **Step 1: Inspector.**
  - Unbound event: "Create" keeps the dialog and calls `on_event_method(node.id, event, answer[0], answer[1])`.
  - Bound event: the button text is `TEXT["open"]`, and it calls `on_event_method(node.id, event, node.events[event], False)` with no dialog.

- [ ] **Step 2: Design area.**
  - The `framed` `GestureDetector` gets `on_double_tap`.
  - With `event = default_event(node.type)`: if it is `None`, just select.
  - Otherwise select, then `await on_event_method(node.id, event, node.events.get(event) or default_handler_name(node.name, event), False)`.

- [ ] **Step 3: `designer_window.py`** passes `studio.open_event_method` to both builders.

- [ ] **Step 4: Full suite, lint, docs**

  Run: `env -u VIRTUAL_ENV uv run pytest -q && uv run ruff check . && uv run ruff format --check . && uv run mkdocs build --strict`

  Expected: all green.

- [ ] **Step 5: Studio smoke.**
  - Run `uv run pydei-studio <copy of examples/hello>` for 40 s in the background: both windows open, with no traceback in the output.
  - Clicking Create, Open and double-click by hand is left to the user. Report it as not verified.

- [ ] **Step 6: Docs.** Make the docs changes listed above, then run `graphify update .`.

- [ ] **Step 7: Commits**

  ```bash
  git commit -m "feat(studio): open event methods from the Inspector and by double click"
  git commit -m "docs: close task 8 (designer and editor integration)"
  ```
