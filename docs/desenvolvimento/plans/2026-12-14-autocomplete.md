# Autocomplete Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Monaco asks pylsp (Jedi) for completions through the Studio, so `self.` in a form lists its components and `self.status.` lists the component's properties, with type and documentation for the selected item, within 500 ms p95.

**Architecture:** `index.html` registers a completion provider that posts `complete`/`resolve` to the Dart bridge, which forwards them as events. `EditorArea` turns them into `LanguageServer.request()` calls and posts back `answer`. `LanguageServer` warms Jedi up after the handshake, gives up cleanly when `initialize` fails, and is stopped before a sync that may replace packages.

**Tech Stack:** Python 3.12+/3.14, Flet 1.1.4, Monaco 0.58 in WebView2 (Flet extension in Dart), pylsp 1.15 + Jedi 0.20, python-lsp-jsonrpc.

**Spec:** `docs/desenvolvimento/specs/2026-12-14-autocomplete-design.md`

## Global Constraints

- Code, identifiers, commits and UI text in English; UI strings only in `pydei/studio/strings.py`. No new strings are expected.
- Commits are Lário Diniz's: no `Co-Authored-By` or other Claude attribution. Never `--no-verify`.
- `lsp.py` imports no Flet. No new dependencies.
- RNF-004: completion answered in ≤ 500 ms in 95% of requests.
- `COMPLETION_TIMEOUT = 5` (seconds) in `editor_area.py`.
- Warm-up document: `<root>/__pydei_warmup__.py`, text `"import os\nos."`, never written to disk, never in `_docs`.
- Test command: `env -u VIRTUAL_ENV uv run pytest -q -p no:cacheprovider` (the latency tests take about 30 s each). Lint: `uv run ruff check . && uv run ruff format --check .`
- A Dart change needs `uv run python scripts/build_client.py` (about 4 min). A JS-only change does not.

## Review Focus

- **An `answer` message has no `uri`:** in `index.html` it must be handled before the "closed document: ignore" guard, or no completion ever reaches Monaco. Checked by the manual verification in Task 5.
- **The warm-up document lives under the project root:** the fake server's "crash" rule matched any uri containing "crash", and test folders such as `test_crash_restarts…` would make the warm-up crash it. Task 3 narrows the rule to the file name `crash.py`.
- **Completion while pylsp restarts or after it gave up:** `request()` fails at once with `ServerStopped`; the editor must get `[]` right away, not after the 5 s timeout. Pinned by `test_complete_server_stopped_answers_empty` (Task 2).
- **A sync that fails after the server was stopped for it:** the server must come back once the sync loop ends, even though the environment is not ready, or the user loses completion until the next Run. Task 4 restarts it whenever it was stopped and the Studio is not closing. Checked manually in Task 5.
- **A completion asked for a tab closed meanwhile, or for a non-Python tab:** answered `[]` without calling the server. Pinned by `test_complete_non_python_or_unknown_answers_empty` (Task 2).

---

### Task 1: Completion bridge in the editor

**Files:**
- Modify: `packages/pydei-editor/src/pydei/editor/control.py`
- Modify: `packages/pydei-editor/src/pydei/editor/web/index.html`
- Modify: `packages/pydei-editor/flutter/pydei_editor/lib/src/extension.dart`
- Test: `packages/pydei-editor/tests/test_control.py`

**Interfaces:**
- Produces: `CodeEditor.on_complete` and `CodeEditor.on_resolve` (`ft.ControlEventHandler["CodeEditor"] | None`). Event `data` is the JSON of the page's message: `complete` → `{"type", "id", "uri", "line", "character"}` (0-based, UTF-16 column), `resolve` → `{"type", "id", "item"}` (the LSP item as the server sent it).
- Produces: `async CodeEditor.answer(id: int, result: Any) -> None` posting `{"type": "answer", "id": id, "result": result}`.

- [ ] **Step 1: Write the failing tests** in `test_control.py`

```python
def test_answer_posts(monkeypatch):
    sent = _posted(monkeypatch, lambda ed: ed.answer(7, [{"label": "status"}]))
    assert sent == {"type": "answer", "id": 7, "result": [{"label": "status"}]}


def test_on_complete_and_on_resolve_are_declared():
    def handler(e): ...

    editor = CodeEditor(on_complete=handler, on_resolve=handler)
    assert editor.on_complete is handler and editor.on_resolve is handler
    assert "on_complete" in CodeEditor.__doc__ and "on_resolve" in CodeEditor.__doc__
```

- [ ] **Step 2: Run them to see them fail**

Run: `env -u VIRTUAL_ENV uv run pytest -q -p no:cacheprovider packages/pydei-editor/tests/test_control.py`
Expected: the 2 new tests FAIL (`answer` missing, unknown keyword `on_complete`).

- [ ] **Step 3: Implement in `control.py`:** the two event fields, `answer()`, and the docstring lines for both events. Do it next to `on_edit` and `set_markers`.

- [ ] **Step 4: Run the tests**

Run: same command as Step 2.
Expected: all PASS.

- [ ] **Step 5: Dart.** In `extension.dart`, next to `case "edit":`, add `case "complete":` and `case "resolve":`. Each one calls `widget.control.triggerEvent(<type>, jsonEncode(msg))`.

- [ ] **Step 6: `index.html`.** Inside the `require` callback, add the following.
  - **Pending requests:** a `waiting` map from id to resolve function, and an `ask(message)` function that returns a Promise resolved by the matching `answer`.
  - **The `answer` branch:** it goes in the message listener **before** the `!docs[m.uri] && !docs[m.old_uri]` guard. It resolves `waiting[m.id]` and deletes it. An unknown id is ignored.
  - **`monaco.languages.registerCompletionItemProvider('python', {triggerCharacters: ['.'], provideCompletionItems, resolveCompletionItem})`:**
    - `provideCompletionItems` finds the doc uri whose `docs[uri].model === model` and asks `{type: 'complete', uri, line: position.lineNumber - 1, character: position.column - 1}`.
    - It returns `{suggestions}`. Each item keeps the LSP item as `lsp`, with:
      - `label`;
      - `kind`: `monaco.languages.CompletionItemKind[KINDS[item.kind]] ?? CompletionItemKind.Text`;
      - `insertText`: `item.insertText ?? item.label`;
      - `insertTextRules`: `InsertAsSnippet` when `insertTextFormat === 2`;
      - `sortText`, `filterText`, `detail`;
      - `range`: on the position's line, from `model.getWordUntilPosition(position).startColumn` to `.endColumn`.
    - `resolveCompletionItem(item)` asks `{type: 'resolve', item: item.lsp}`. With the answer it sets `item.detail = r.detail ?? item.detail`. It sets `item.documentation` to `{value: d}` when the documentation is a string `d`, and to `{value: d.value}` when it is `{kind, value}`. It returns the item.
  - **`KINDS`:** the LSP `CompletionItemKind` numbers map to Monaco names. Index 0 is empty:

    ```js
    const KINDS = ['', 'Text', 'Method', 'Function', 'Constructor', 'Field', 'Variable', 'Class',
      'Interface', 'Module', 'Property', 'Unit', 'Value', 'Enum', 'Keyword', 'Snippet', 'Color',
      'File', 'Reference', 'Folder', 'EnumMember', 'Constant', 'Struct', 'Event', 'Operator',
      'TypeParameter'];
    ```

  - Update the header comment that lists the messages: add `complete`, `resolve`, `answer`.

- [ ] **Step 7: Rebuild the client**

Run: `uv run python scripts/build_client.py`
Expected: it ends without errors, and `build/studio-client` is refreshed.

- [ ] **Step 8: Commit**

```bash
git add packages/pydei-editor
git commit -m "feat(editor): ask the host for completions (RF-016)"
```

### Task 2: EditorArea answers completions

**Files:**
- Modify: `packages/pydei-studio/src/pydei/studio/editor_area.py`
- Test: `packages/pydei-studio/tests/test_editor_area.py`

**Interfaces:**
- Consumes: Task 1's events and `CodeEditor.answer`. `LanguageServer.request(method, params) -> concurrent.futures.Future`, which fails with `lsp.ServerStopped`.
- Produces:
  - `COMPLETION_TIMEOUT = 5` (module level).
  - `async EditorArea._on_complete(e)` and `async EditorArea._on_resolve(e)`, wired as `on_complete` and `on_resolve` of the `CodeEditor`.

- [ ] **Step 1: Write the failing tests.**
  - Give `FakeEditor` an `answers: list` and an `async answer(id, result)` that appends `(id, result)`.
  - Add a `CompletingLsp(FakeLsp)` whose `request(method, params)` records `(method, params)` and returns a `Future` set by the test. A result of `None` means "never answered".
  - Each test opens a tab the way the existing `test_lsp_*` tests do, then awaits `area._on_complete(SimpleNamespace(data=json.dumps({...})))`.

```python
def test_complete_answers_the_items(tmp_path): ...
    # a .py tab; request result ["a", "b" items] → answers == [(1, items)]
    # and the request was ("textDocument/completion",
    #   {"textDocument": {"uri": uri}, "position": {"line": 2, "character": 5}})

def test_complete_list_becomes_items(tmp_path): ...
    # result {"isIncomplete": False, "items": items} → answers == [(1, items)]

def test_complete_non_python_or_unknown_answers_empty(tmp_path): ...
    # a .md tab, an unknown uri, and lsp None → answers == [(1, []), (2, []), (3, [])], no request made

def test_complete_timeout_answers_empty(tmp_path, monkeypatch): ...
    # monkeypatch.setattr(editor_area, "COMPLETION_TIMEOUT", 0.05); a never-answered future → [(1, [])]

def test_complete_server_stopped_answers_empty(tmp_path): ...
    # future.set_exception(ServerStopped()) → [(1, [])], answered in well under 1 s

def test_resolve_answers_resolved_or_original(tmp_path): ...
    # item {"label": "status"}; resolved {"label": "status", "detail": "Label"} → (1, resolved);
    # a failing future → (2, item)
```

- [ ] **Step 2: Run them to see them fail**

Run: `env -u VIRTUAL_ENV uv run pytest -q -p no:cacheprovider packages/pydei-studio/tests/test_editor_area.py`
Expected: the 6 new tests FAIL (no `_on_complete`).

- [ ] **Step 3: Implement.**
  - **`_on_complete`:**
    - When `lsp` is None, or `_tab_of(uri)` is None or is not Python (`_python(tab.path)`), it answers `[]`.
    - Otherwise it calls `asyncio.wait_for(asyncio.wrap_future(self.lsp.request(...)), COMPLETION_TIMEOUT)`.
    - On a dict it answers `result["items"]`; otherwise it answers `result or []`.
    - `except Exception` (timeout, `ServerStopped`, server errors) answers `[]`.
  - **`_on_resolve`:** the same wait on `completionItem/resolve` with `data["item"]`. On any failure, or when `lsp` is None, it answers the item unchanged.
  - Read `COMPLETION_TIMEOUT` from the module when the call happens, so the monkeypatch works.

- [ ] **Step 4: Run the tests**

Run: same command as Step 2.
Expected: all PASS.

- [ ] **Step 5: Commit**

```bash
git add packages/pydei-studio/src/pydei/studio/editor_area.py packages/pydei-studio/tests/test_editor_area.py
git commit -m "feat(studio): answer completions from the language server (RF-016)"
```

### Task 3: Warm-up, failed initialize, and the latency test

**Files:**
- Modify: `packages/pydei-studio/src/pydei/studio/lsp.py`
- Modify: `packages/pydei-studio/tests/fake_lsp.py`
- Test: `packages/pydei-studio/tests/test_lsp.py`

**Interfaces:**
- Produces:
  - `WARMUP_NAME = "__pydei_warmup__.py"` in `lsp.py`.
  - Property `LanguageServer.environment -> object`: the stamp `ensure()` last started with, or None.
- Behavior: after the server is ready (`run.ready = True` and the queued requests are sent), `_initialized` warms up:
  1. it sends `didOpen` for `(root / WARMUP_NAME).as_uri()` with text `"import os\nos."`, version 1;
  2. it asks for `textDocument/completion` at `{"line": 1, "character": 3}` with `run.endpoint.request`;
  3. in that future's done callback, it sends `didClose` for that uri, but only if `run is self._run` and the process still runs.

  The warm-up never goes through `self._docs`.
- Behavior: when `initialize` fails with an exception (a cancelled future is not a failure) and `run is self._run`, a new daemon thread runs `_give_up(run, exc)`. That function:
  1. sets `_wanted = False`;
  2. calls `stop()`, which kills the process, fails every pending request (queued ones included) with `ServerStopped`, and calls `on_reset`;
  3. calls `on_status(f"{TEXT['lsp_gave_up']}\n{exc}")`.

  `_give_up` runs on its own thread, so the reader thread is never asked to kill the process it reads from.

- [ ] **Step 1: Change the fake server (`fake_lsp.py`).**
  - Add the `--fail-init` flag: `initialize` gets the reply `{"jsonrpc": "2.0", "id": ..., "error": {"code": -32603, "message": "init failed"}}`.
  - `textDocument/completion` gets the reply `[]`.
  - The `didOpen` crash rule now matches only `uri.endswith("/crash.py")`.
  - Update the usage line.

- [ ] **Step 2: Keep the old tests about the user's documents.** In `test_lsp.py`, `_messages(log)` drops every message whose `params.textDocument.uri` ends with `WARMUP_NAME`, and `_raw(log)` keeps them all. Then write the failing tests:

```python
def test_warm_up_opens_asks_and_closes(tmp_path):
    server, log = _server(tmp_path)
    server.start()
    try:
        _ready(server)
        uri = (tmp_path / lsp.WARMUP_NAME).as_uri()

        def warm():
            return [m for m in _raw(log) if (m["params"] or {}).get("textDocument", {}).get("uri") == uri]

        assert _wait(lambda: [m["method"] for m in warm()] == [
            "textDocument/didOpen", "textDocument/completion", "textDocument/didClose"])
        opened = warm()[0]["params"]["textDocument"]
        assert opened["text"] == "import os\nos."
        assert warm()[1]["params"]["position"] == {"line": 1, "character": 3}
        assert server.text(uri) is None
        assert not (tmp_path / lsp.WARMUP_NAME).exists()
    finally:
        server.stop()


def test_failed_initialize_gives_up(tmp_path, quick):
    status: list[str] = []
    server, log = _server(tmp_path, "--fail-init", on_status=status.append)
    server.start()
    with pytest.raises(lsp.ServerStopped):
        server.request("test/echo", {}).result(5)  # queued before ready
    assert _wait(lambda: status)
    assert status[0].startswith(TEXT["lsp_gave_up"]) and "init failed" in status[0]
    time.sleep(0.3)  # several RESTART_DELAYs: no restart
    assert not server.is_running()
    assert _methods(log).count("initialize") == 1


def test_environment_is_what_ensure_started_with(tmp_path, quick):
    server, _ = _server(tmp_path)
    assert server.environment is None
    server.ensure(("a",))
    try:
        assert server.environment == ("a",)
    finally:
        server.stop()


def test_completion_latency(tmp_path):
    """RNF-004 (§19.4): completion within 500 ms in 95% of requests, after the warm-up."""
    # src/forms/f_ui.py: from pydei.runtime import Form / from pydei.runtime.components import Label, TextField
    #   class FUI(Form): status: Label; name: TextField
    # src/forms/f.py: from .f_ui import FUI / class F(FUI): def on_click(self, e):\n        self.<here>
    # LanguageServer(tmp_path, Path(sys.executable)); open f.py; one untimed request per text (.result(60));
    # 20 timed requests alternating "self." / "self.status." (server.change with the whole text before each,
    # position at the end of the last line); labels must hold "status" / "value" respectively;
    # assert sorted(times)[18] <= 0.5, times
```

- [ ] **Step 3: Run them to see them fail**

Run: `env -u VIRTUAL_ENV uv run pytest -q -p no:cacheprovider packages/pydei-studio/tests/test_lsp.py`
Expected:
- `test_warm_up_opens_asks_and_closes`, `test_failed_initialize_gives_up` and `test_environment_is_what_ensure_started_with` FAIL.
- `test_completion_latency` may already pass; it guards RNF-004 and does not drive the code.
- Every older test still PASSES with the fake's new crash rule.

- [ ] **Step 4: Implement** the warm-up, `_give_up` and `environment` in `lsp.py` as the Interfaces block says.

- [ ] **Step 5: Run the tests**

Run: same command as Step 3.
Expected: all PASS, `test_real_pylsp_completes` and `test_diagnostics_latency` included.

- [ ] **Step 6: Commit**

```bash
git add packages/pydei-studio/src/pydei/studio/lsp.py packages/pydei-studio/tests
git commit -m "feat(studio): warm Jedi up and give up on a failed initialize (RNF-004)"
```

### Task 4: Stop the language server before a sync that may replace packages

**Files:**
- Modify: `packages/pydei-studio/src/pydei/studio/main_window.py`
- Test: `packages/pydei-studio/tests/test_window.py`

**Interfaces:**
- Consumes: `LanguageServer.environment`, `is_running()` and `stop()` (Task 3); `_environment_stamp(root) -> tuple` (pyproject mtime, uv.lock mtime, pyvenv.cfg mtime).
- Produces: `must_stop_before_sync(started: tuple | None, now: tuple) -> bool`. It returns True when `started` is not None and `started[:2] != now[:2]`.

- [ ] **Step 1: Write the failing test**

```python
def test_must_stop_before_sync():
    assert not main_window.must_stop_before_sync(None, (1, 2, 3))
    assert not main_window.must_stop_before_sync((1, 2, 3), (1, 2, 9))  # only the venv was touched
    assert main_window.must_stop_before_sync((1, 2, 3), (5, 2, 3))  # pyproject.toml changed
    assert main_window.must_stop_before_sync((1, 2, 3), (1, None, 3))  # uv.lock changed (or went away)
```

- [ ] **Step 2: Run it to see it fail**

Run: `env -u VIRTUAL_ENV uv run pytest -q -p no:cacheprovider packages/pydei-studio/tests/test_window.py`
Expected: FAIL with `AttributeError: ... must_stop_before_sync`.

- [ ] **Step 3: Implement** `must_stop_before_sync`. Then, in `prepare_env`, set `stopped = False` next to `ready = False`, and before each `asyncio.to_thread(sync, ...)` (inside the `while`):
  - if `sync is recreate`, or `must_stop_before_sync(studio.lsp.environment if studio.lsp.is_running() else None, _environment_stamp(project.root))`, run `await asyncio.to_thread(studio.lsp.stop)` and set `stopped = True`.
  - After the loop, change the restart condition to `if (ready or stopped) and not studio.closing:`. A failed sync still brings the server back.

- [ ] **Step 4: Run the tests**

Run: same command as Step 2.
Expected: all PASS.

- [ ] **Step 5: Commit**

```bash
git add packages/pydei-studio/src/pydei/studio/main_window.py packages/pydei-studio/tests/test_window.py
git commit -m "fix(studio): stop the language server before a sync that may replace packages"
```

### Task 5: Full check and manual verification

**Files:** none, unless a check fails.

- [ ] **Step 1: Run the suite, lint and docs**

Run:
- `env -u VIRTUAL_ENV uv run pytest -q -p no:cacheprovider`
- `uv run ruff check . && uv run ruff format --check .`
- `uv run --group docs mkdocs build --strict`

Expected: all green. The known flake `test_sync_creates_working_venv` passes when run alone.

- [ ] **Step 2: Manual check in the Studio** (`uv run pydei-studio <hello project>`, `main_window.py`):
  1. typing `self.` lists `status`, `async_button`, …;
  2. `self.status.` lists `value`, `bold`, …;
  3. accepting a method inserts its parameters as a snippet;
  4. the selected item shows the detail panel (`pydei.runtime.components.Label`);
  5. nothing pops up inside a string;
  6. Ctrl+Space opens the list;
  7. kill pylsp, then ask for a completion: the list is empty and Monaco does not hang; after the restart, completion works again;
  8. touch `pyproject.toml` and Run: the sync runs with no "file in use" error, and completion comes back.

Expected: every item behaves as written. Fix anything that does not, with a test first when the cause is in Python.

- [ ] **Step 3: Refresh the graph**

Run: `graphify update .`
Expected: completes.
